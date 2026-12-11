import datetime
from collections import defaultdict
from django.db import transaction
from django.db.models import Q
from ortools.sat.python import cp_model

from apps.examinations.models import ExamSession
from apps.faculty.models import Faculty, FacultyAvailability, FacultyLeave
from apps.halls.models import ExaminationHall
from apps.notifications.services import notify_users
from apps.seating.models import SeatingAllocation
from .models import InvigilatorAssignment


def auto_assign_invigilators(session: ExamSession, prefer_cross_dept: bool = True) -> dict:
    """
    Assign faculty members to all utilized halls in `session` using OR-Tools CP-SAT.
    Hard constraints:
    - Faculty available & not on approved leave
    - No overlapping session duty at same date/time
    - Respect max_daily_workload and max_weekly_workload
    - Each utilized hall gets `session.required_invigilators` faculty
    Soft constraints:
    - Balance total duties across faculty
    - Respect preferred building code
    - Prefer cross-department invigilation when enabled
    """
    utilized_hall_ids = list(
        SeatingAllocation.objects.filter(exam_session=session, is_active=True)
        .values_list("hall_id", flat=True)
        .distinct()
    )
    if not utilized_hall_ids:
        halls = list(
            ExaminationHall.objects.filter(
                institution=session.institution, status=ExaminationHall.HallStatus.ACTIVE
            )[: max(1, (session.required_capacity // 30) + 1)]
        )
    else:
        halls = list(ExaminationHall.objects.select_related("building").filter(id__in=utilized_hall_ids))

    if not halls:
        return {"success": False, "error": "No active or utilized halls found for invigilation assignment."}

    req_per_hall = max(1, session.required_invigilators)
    total_needed = len(halls) * req_per_hall

    # Exclude faculty on approved leave on exam_date
    on_leave_ids = set(
        FacultyLeave.objects.filter(
            institution=session.institution,
            status=FacultyLeave.LeaveStatus.APPROVED,
            start_date__lte=session.exam_date,
            end_date__gte=session.exam_date,
        ).values_list("faculty_id", flat=True)
    )
    # Exclude explicitly unavailable faculty
    unavail_ids = set(
        FacultyAvailability.objects.filter(
            institution=session.institution,
            date=session.exam_date,
            is_available=False,
        ).values_list("faculty_id", flat=True)
    )
    # Exclude faculty with overlapping session duties
    overlapping_sessions = ExamSession.objects.filter(
        institution=session.institution, exam_date=session.exam_date
    ).filter(Q(start_time__lt=session.end_time) & Q(end_time__gt=session.start_time))

    busy_ids = set(
        InvigilatorAssignment.objects.filter(
            exam_session__in=overlapping_sessions,
            status__in=[InvigilatorAssignment.Status.ASSIGNED, InvigilatorAssignment.Status.ACCEPTED, InvigilatorAssignment.Status.COMPLETED],
        )
        .exclude(exam_session=session)
        .values_list("faculty_id", flat=True)
    )

    candidates = list(
        Faculty.objects.select_related("department").filter(
            institution=session.institution, is_available=True
        ).exclude(id__in=(on_leave_ids | unavail_ids | busy_ids))
    )

    # Check daily & weekly workload limits
    week_start = session.exam_date - datetime.timedelta(days=session.exam_date.weekday())
    week_end = week_start + datetime.timedelta(days=6)
    existing_active = InvigilatorAssignment.objects.filter(
        institution=session.institution,
        status__in=[InvigilatorAssignment.Status.ASSIGNED, InvigilatorAssignment.Status.ACCEPTED, InvigilatorAssignment.Status.COMPLETED],
    ).exclude(exam_session=session).select_related("exam_session")

    daily_counts: dict[str, int] = defaultdict(int)
    weekly_counts: dict[str, int] = defaultdict(int)
    total_counts: dict[str, int] = defaultdict(int)
    for a in existing_active:
        fid = str(a.faculty_id)
        total_counts[fid] += 1
        if a.exam_session.exam_date == session.exam_date:
            daily_counts[fid] += 1
        if week_start <= a.exam_session.exam_date <= week_end:
            weekly_counts[fid] += 1

    eligible_faculty = [
        f for f in candidates
        if daily_counts[str(f.id)] < f.max_daily_workload and weekly_counts[str(f.id)] < f.max_weekly_workload
    ]

    if len(eligible_faculty) < total_needed:
        return {
            "success": False,
            "error": f"Insufficient available faculty: need {total_needed} invigilators for {len(halls)} halls, found {len(eligible_faculty)} eligible faculty.",
            "needed": total_needed,
            "available": len(eligible_faculty),
        }

    # Build CP-SAT model
    model = cp_model.CpModel()
    x = {}
    for fi in range(len(eligible_faculty)):
        for hi in range(len(halls)):
            x[fi, hi] = model.NewBoolVar(f"inv_{fi}_{hi}")

    # Each faculty at most 1 hall in this session
    for fi in range(len(eligible_faculty)):
        model.AddAtMostOne([x[fi, hi] for hi in range(len(halls))])

    # Each hall gets exactly req_per_hall faculty
    for hi in range(len(halls)):
        model.Add(sum(x[fi, hi] for fi in range(len(eligible_faculty))) == req_per_hall)

    session_dept_id = session.subject.department_id if session.subject else None
    penalties = []
    for fi, fac in enumerate(eligible_faculty):
        base_load = total_counts[str(fac.id)]
        for hi, hall in enumerate(halls):
            cost = base_load * 20
            if prefer_cross_dept and session_dept_id and fac.department_id == session_dept_id:
                cost += 15
            if fac.preferred_building_code and hall.building.code != fac.preferred_building_code:
                cost += 5
            penalties.append(cost * x[fi, hi])

    model.Minimize(sum(penalties))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10.0
    status_code = solver.Solve(model)
    if status_code not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {"success": False, "error": f"Invigilator CP-SAT failed with status {solver.StatusName(status_code)}."}

    created = []
    user_ids_to_notify = []
    with transaction.atomic():
        InvigilatorAssignment.objects.filter(exam_session=session).exclude(
            status=InvigilatorAssignment.Status.COMPLETED
        ).delete()
        for hi, hall in enumerate(halls):
            hall_count = 0
            for fi, fac in enumerate(eligible_faculty):
                if solver.Value(x[fi, hi]) == 1:
                    role = (
                        InvigilatorAssignment.DutyRole.CHIEF
                        if hall_count == 0
                        else InvigilatorAssignment.DutyRole.INVIGILATOR
                    )
                    hall_count += 1
                    created.append(
                        InvigilatorAssignment(
                            institution=session.institution,
                            exam_session=session,
                            hall=hall,
                            faculty=fac,
                            role=role,
                            status=InvigilatorAssignment.Status.ASSIGNED,
                        )
                    )
                    if fac.user_id:
                        user_ids_to_notify.append(fac.user_id)
        InvigilatorAssignment.objects.bulk_create(created)

    if user_ids_to_notify:
        notify_users(
            institution=session.institution,
            user_ids=user_ids_to_notify,
            title="New Invigilation Duty Assigned",
            message=f"You have been assigned invigilation duty for {session.session_code} on {session.exam_date}.",
            category="FACULTY_DUTY",
            link="/invigilator/duties",
        )

    return {
        "success": True,
        "assigned_count": len(created),
        "halls_covered": len(halls),
        "solver_status": solver.StatusName(status_code),
    }
