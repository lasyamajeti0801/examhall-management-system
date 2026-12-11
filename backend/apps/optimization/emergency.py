from django.db import transaction
from django.db.models import Max
from apps.examinations.models import ExamSession
from apps.halls.models import ExaminationHall, Seat
from apps.notifications.services import notify_users
from apps.seating.models import AllocationVersion, SeatingAllocation
from .engine import StudentItem, SeatItem, _build_adjacency_pairs, run_cpsat_optimization


def perform_emergency_reallocation(
    *,
    session: ExamSession,
    unavailable_hall_id: str,
    reason: str,
    user=None,
    auto_approve: bool = False,
) -> dict:
    """
    Reallocate ONLY students seated in `unavailable_hall_id`, preserving all unaffected
    seating assignments in other halls, and recording a new AllocationVersion.
    """
    with transaction.atomic():
        locked_session = ExamSession.objects.select_for_update().get(id=session.id)
        current_allocs = list(
            SeatingAllocation.objects.select_related("student", "student__department", "hall", "bench", "seat", "subject")
            .filter(exam_session=locked_session, is_active=True)
        )
        if not current_allocs:
            return {"success": False, "error": "No active allocations found for this session."}

        affected_allocs = [a for a in current_allocs if str(a.hall_id) == str(unavailable_hall_id)]
        unaffected_allocs = [a for a in current_allocs if str(a.hall_id) != str(unavailable_hall_id)]

        if not affected_allocs:
            return {"success": False, "error": "No students are currently seated in the specified hall."}

        occupied_seat_ids = {str(a.seat_id) for a in unaffected_allocs}
        candidate_halls = ExaminationHall.objects.filter(
            institution=locked_session.institution, status=ExaminationHall.HallStatus.ACTIVE
        ).exclude(id=unavailable_hall_id)

        free_seats_qs = (
            Seat.objects.select_related("hall", "bench")
            .filter(
                hall__in=candidate_halls,
                status__in=[Seat.SeatStatus.AVAILABLE, Seat.SeatStatus.RESERVED],
                is_deleted=False,
            )
            .exclude(id__in=occupied_seat_ids)
            .order_by("hall__hall_id", "row_index", "col_index", "position_in_bench")
        )

        free_seats = [
            SeatItem(
                id=str(se.id),
                hall_id=str(se.hall_id),
                bench_id=str(se.bench_id),
                row=se.row_index,
                col=se.col_index,
                pos=se.position_in_bench,
                seat_type=se.seat_type,
                is_accessible=(se.seat_type == Seat.SeatType.ACCESSIBLE),
                is_reserved=(se.seat_type == Seat.SeatType.RESERVED),
            )
            for se in free_seats_qs
        ]

        affected_students = [
            StudentItem(
                id=str(a.student_id),
                reg_no=a.student.registration_number,
                dept_id=str(a.student.department_id),
                section=a.student.section_name or "A",
                subject_id=str(a.subject_id or locked_session.subject_id or a.student.department_id),
                requires_accessible=a.student.requires_accessible_seat,
            )
            for a in affected_allocs
        ]

        new_pairs, status_name, _, diag = run_cpsat_optimization(
            affected_students, free_seats, {"same_subject": 100, "same_dept": 25, "same_section": 40}, 10.0, 42
        )
        if status_name not in ("OPTIMAL", "FEASIBLE") or len(new_pairs) != len(affected_students):
            return {
                "success": False,
                "error": diag.get("reason", "Could not reallocate affected students into remaining halls."),
                "affected_count": len(affected_students),
                "free_seats_count": len(free_seats),
            }

        max_ver = (
            AllocationVersion.objects.filter(exam_session=locked_session).aggregate(m=Max("version_number"))["m"] or 0
        )
        new_version = AllocationVersion.objects.create(
            institution=locked_session.institution,
            exam_session=locked_session,
            version_number=max_ver + 1,
            label=f"Emergency Reallocation v{max_ver + 1}",
            is_active=auto_approve,
            is_published=auto_approve,
            is_emergency_version=True,
            emergency_reason=reason,
            approved_by=user if auto_approve else None,
        )

        seat_obj_map = {str(se.id): se for se in free_seats_qs}
        subj_by_stu = {str(a.student_id): a.subject_id for a in affected_allocs}

        if auto_approve:
            SeatingAllocation.objects.filter(exam_session=locked_session, is_active=True).update(is_active=False)
            AllocationVersion.objects.filter(exam_session=locked_session).exclude(id=new_version.id).update(is_active=False)

        new_allocs = []
        # Clone unaffected allocations into new_version
        for ua in unaffected_allocs:
            new_allocs.append(
                SeatingAllocation(
                    institution=locked_session.institution,
                    exam_session=locked_session,
                    allocation_version=new_version,
                    student=ua.student,
                    hall=ua.hall,
                    bench=ua.bench,
                    seat=ua.seat,
                    subject=ua.subject,
                    is_active=auto_approve,
                    is_manual_override=ua.is_manual_override,
                    override_reason=ua.override_reason,
                )
            )
        # Add newly reallocated students
        for stu, seat_item in new_pairs:
            se = seat_obj_map[seat_item.id]
            new_allocs.append(
                SeatingAllocation(
                    institution=locked_session.institution,
                    exam_session=locked_session,
                    allocation_version=new_version,
                    student_id=stu.id,
                    hall=se.hall,
                    bench=se.bench,
                    seat=se,
                    subject_id=subj_by_stu.get(stu.id),
                    is_active=auto_approve,
                    is_manual_override=True,
                    override_reason=f"Emergency reallocation: {reason}",
                    overridden_by=user,
                )
            )
        SeatingAllocation.objects.bulk_create(new_allocs)

        # Notify affected student users if approved
        affected_user_ids = [a.student.user_id for a in affected_allocs if a.student.user_id]
        if affected_user_ids:
            notify_users(
                institution=locked_session.institution,
                user_ids=affected_user_ids,
                title="Emergency Exam Hall Update",
                message=f"Your seat for {locked_session.session_code} has been reassigned due to: {reason}. Check your updated hall & seat.",
                category="EMERGENCY",
                link="/student/seat-locator",
            )

        return {
            "success": True,
            "version_id": str(new_version.id),
            "version_number": new_version.version_number,
            "approved": auto_approve,
            "affected_students": len(affected_allocs),
            "preserved_students": len(unaffected_allocs),
        }
