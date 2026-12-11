import datetime
import networkx as nx
from django.db import transaction
from apps.academics.models import Subject
from apps.examinations.models import Examination, ExaminationRegistration, ExamSession
from apps.halls.models import ExaminationHall
from apps.students.models import StudentSubjectRegistration


def generate_conflict_free_timetable(
    *,
    examination: Examination,
    subject_ids: list,
    start_date: datetime.date,
    end_date: datetime.date,
    time_slots: list[tuple[datetime.time, datetime.time]],
    blocked_dates: list[datetime.date] | None = None,
    required_invigilators: int = 2,
):
    """
    Generate conflict-free ExamSessions using Graph Coloring (DSATUR).
    Nodes = Subjects. Edge between two subjects if any eligible student is registered for both.
    Colors = Available (date, time_slot) pairs respecting total hall capacity.
    """
    blocked_set = set(blocked_dates or [])
    available_slots = []
    cur = start_date
    while cur <= end_date:
        if cur not in blocked_set and cur.weekday() != 6:  # Exclude Sundays & blocked dates
            for st, et in time_slots:
                available_slots.append((cur, st, et))
        cur += datetime.timedelta(days=1)

    if not available_slots:
        return {"success": False, "error": "No available date/time slots between start_date and end_date.", "sessions": []}

    subjects = list(Subject.objects.filter(institution=examination.institution, id__in=subject_ids))
    if not subjects:
        return {"success": False, "error": "No valid subjects found.", "sessions": []}

    total_hall_capacity = sum(
        ExaminationHall.objects.filter(
            institution=examination.institution, status=ExaminationHall.HallStatus.ACTIVE
        ).values_list("available_capacity", flat=True)
    )

    # Build student enrollment map per subject
    subj_students: dict[str, set] = {str(s.id): set() for s in subjects}
    regs = StudentSubjectRegistration.objects.filter(
        institution=examination.institution,
        subject_id__in=[s.id for s in subjects],
        is_approved=True,
        student__is_eligible=True,
    ).values_list("subject_id", "student_id")
    for sub_id, stu_id in regs:
        subj_students[str(sub_id)].add(stu_id)

    # Build conflict graph
    G = nx.Graph()
    for s in subjects:
        G.add_node(str(s.id), subject=s, count=len(subj_students[str(s.id)]))

    s_ids = [str(s.id) for s in subjects]
    for i in range(len(s_ids)):
        for j in range(i + 1, len(s_ids)):
            if subj_students[s_ids[i]] & subj_students[s_ids[j]]:
                G.add_edge(s_ids[i], s_ids[j])

    coloring = nx.coloring.greedy_color(G, strategy="DSATUR")
    num_colors = (max(coloring.values()) + 1) if coloring else 0

    if num_colors > len(available_slots):
        return {
            "success": False,
            "error": (
                f"Infeasible timetable: conflict graph requires at least {num_colors} distinct slots, "
                f"but only {len(available_slots)} non-blocked slots exist."
            ),
            "required_slots": num_colors,
            "available_slots": len(available_slots),
            "sessions": [],
        }

    # Verify per-slot aggregate hall capacity
    slot_capacity_used: dict[int, int] = {}
    for sid, color in coloring.items():
        slot_capacity_used[color] = slot_capacity_used.get(color, 0) + G.nodes[sid]["count"]

    if total_hall_capacity > 0:
        for color, used in slot_capacity_used.items():
            if used > total_hall_capacity:
                return {
                    "success": False,
                    "error": f"Slot {color + 1} requires {used} seats, exceeding total hall capacity ({total_hall_capacity}).",
                    "sessions": [],
                }

    created_sessions = []
    with transaction.atomic():
        for s in subjects:
            color = coloring[str(s.id)]
            exam_date, start_t, end_t = available_slots[color]
            dur = int((datetime.datetime.combine(exam_date, end_t) - datetime.datetime.combine(exam_date, start_t)).total_seconds() // 60)
            session_code = f"{examination.code}-{s.code}"
            session, _ = ExamSession.objects.update_or_create(
                institution=examination.institution,
                session_code=session_code,
                defaults={
                    "examination": examination,
                    "subject": s,
                    "title": f"{s.code} - {s.name}",
                    "exam_date": exam_date,
                    "start_time": start_t,
                    "end_time": end_t,
                    "duration_minutes": dur,
                    "required_capacity": len(subj_students[str(s.id)]),
                    "required_invigilators": required_invigilators,
                    "status": ExamSession.Status.DRAFT,
                },
            )
            # Register eligible students
            for stu_id in subj_students[str(s.id)]:
                ExaminationRegistration.objects.get_or_create(
                    exam_session=session,
                    student_id=stu_id,
                    defaults={
                        "institution": examination.institution,
                        "subject": s,
                        "is_eligible": True,
                        "is_approved": True,
                    },
                )
            created_sessions.append(session)

    return {
        "success": True,
        "slots_used": num_colors,
        "available_slots": len(available_slots),
        "conflict_edges": G.number_of_edges(),
        "sessions_created": len(created_sessions),
        "sessions": created_sessions,
    }
