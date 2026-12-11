import datetime
import io
import pytest
from django.db import IntegrityError
from rest_framework.test import APIClient

from apps.academics.models import AcademicYear, Department, Subject
from apps.accounts.models import User
from apps.attendance.models import Attendance
from apps.core.permissions import RoleChoices
from apps.examinations.models import Examination, ExaminationRegistration, ExaminationType, ExamSession
from apps.faculty.models import Faculty, FacultyLeave
from apps.hall_tickets.models import HallTicket
from apps.hall_tickets.services import issue_hall_tickets_for_examination
from apps.halls.models import Building, ExaminationHall, Seat
from apps.halls.services import generate_hall_benches_and_seats
from apps.institutions.models import Campus, Institution
from apps.invigilation.services import auto_assign_invigilators
from apps.optimization.emergency import perform_emergency_reallocation
from apps.optimization.engine import execute_seating_allocation
from apps.scheduling.services import generate_conflict_free_timetable
from apps.seating.models import SeatingAllocation
from apps.students.models import Student, StudentSubjectRegistration


@pytest.fixture
def seed_base(db):
    inst = Institution.objects.create(name="Test University", code="TU-01")
    inst2 = Institution.objects.create(name="Other University", code="OU-02")
    campus = Campus.objects.create(institution=inst, name="Main", code="MAIN")
    campus2 = Campus.objects.create(institution=inst2, name="Other", code="OTH")
    bldg = Building.objects.create(institution=inst, campus=campus, name="Block A", code="BA")

    dept_cs = Department.objects.create(institution=inst, campus=campus, name="Computer Science", code="CSE")
    dept_ec = Department.objects.create(institution=inst, campus=campus, name="Electronics", code="ECE")
    dept_other = Department.objects.create(institution=inst2, campus=campus2, name="Physics", code="PHY")

    ay = AcademicYear.objects.create(
        institution=inst, name="2026-27", start_date=datetime.date(2026, 7, 1), end_date=datetime.date(2027, 5, 31)
    )
    etype = ExaminationType.objects.create(institution=inst, name="Semester End", code="SEM")

    admin = User.objects.create_user(
        email="admin@tu.edu", password="Password@123", full_name="Exam Admin", role=RoleChoices.EXAM_ADMIN, institution=inst
    )
    invig_user = User.objects.create_user(
        email="invig@tu.edu", password="Password@123", full_name="Invig One", role=RoleChoices.INVIGILATOR, institution=inst
    )
    stu_user = User.objects.create_user(
        email="stu@tu.edu", password="Password@123", full_name="Stu One", role=RoleChoices.STUDENT, institution=inst
    )
    other_admin = User.objects.create_user(
        email="admin@ou.edu", password="Password@123", full_name="Other Admin", role=RoleChoices.EXAM_ADMIN, institution=inst2
    )

    subj1 = Subject.objects.create(institution=inst, department=dept_cs, code="CS301", name="Algorithms")
    subj2 = Subject.objects.create(institution=inst, department=dept_ec, code="EC301", name="Signals")

    hall1 = ExaminationHall.objects.create(
        institution=inst, campus=campus, building=bldg, hall_id="H-101", name="Hall 101",
        room_number="101", rows=4, columns=4, seats_per_bench=2,
    )
    generate_hall_benches_and_seats(hall1)
    hall2 = ExaminationHall.objects.create(
        institution=inst, campus=campus, building=bldg, hall_id="H-102", name="Hall 102",
        room_number="102", rows=4, columns=4, seats_per_bench=2,
    )
    generate_hall_benches_and_seats(hall2)

    students = []
    for i in range(16):
        d = dept_cs if i % 2 == 0 else dept_ec
        st = Student.objects.create(
            institution=inst, campus=campus,
            user=stu_user if i == 0 else None,
            student_id=f"S-{i+1}", registration_number=f"REG{i+1:03d}",
            full_name=f"Student {i+1}", department=d, email=f"s{i+1}@tu.edu",
            is_eligible=True, requires_accessible_seat=(i == 0),
        )
        students.append(st)

    # Create 4 faculty
    faculty = []
    for i in range(4):
        fac = Faculty.objects.create(
            institution=inst, campus=campus,
            user=invig_user if i == 0 else None,
            faculty_id=f"F-{i+1}", full_name=f"Prof {i+1}",
            department=dept_cs if i % 2 == 0 else dept_ec,
            email=f"f{i+1}@tu.edu", max_daily_workload=2, max_weekly_workload=5,
        )
        faculty.append(fac)

    exam = Examination.objects.create(
        institution=inst, exam_type=etype, academic_year=ay, name="End Sem 2026", code="ES26",
        start_date=datetime.date.today(), end_date=datetime.date.today() + datetime.timedelta(days=5),
        status=Examination.Status.PUBLISHED,
    )
    session = ExamSession.objects.create(
        institution=inst, examination=exam, subject=subj1, session_code="ES26-S1",
        exam_date=datetime.date.today(), start_time=datetime.time(9, 30), end_time=datetime.time(12, 30),
        required_invigilators=1, status=ExamSession.Status.PUBLISHED,
    )
    for idx, st in enumerate(students):
        ExaminationRegistration.objects.create(
            institution=inst, exam_session=session, student=st,
            subject=subj1 if idx % 2 == 0 else subj2, is_eligible=True, is_approved=True,
        )

    return {
        "inst": inst, "inst2": inst2, "dept_cs": dept_cs, "dept_ec": dept_ec,
        "admin": admin, "invig_user": invig_user, "stu_user": stu_user, "other_admin": other_admin,
        "subj1": subj1, "subj2": subj2, "hall1": hall1, "hall2": hall2,
        "students": students, "faculty": faculty, "exam": exam, "session": session,
    }


@pytest.mark.django_db
def test_auth_and_tenant_isolation(seed_base):
    client = APIClient()
    # Login
    res = client.post("/api/v1/auth/login/", {"email": "admin@tu.edu", "password": "Password@123"}, format="json")
    assert res.status_code == 200
    token = res.data["access"]

    # Student cannot access admin optimization endpoint
    res_stu = client.post("/api/v1/auth/login/", {"email": "stu@tu.edu", "password": "Password@123"}, format="json")
    stu_client = APIClient()
    stu_client.credentials(HTTP_AUTHORIZATION=f"Bearer {res_stu.data['access']}")
    forbidden = stu_client.post("/api/v1/optimization/run/", {"exam_session_id": str(seed_base["session"].id)}, format="json")
    assert forbidden.status_code == 403

    # Cross-institution isolation
    other_res = client.post("/api/v1/auth/login/", {"email": "admin@ou.edu", "password": "Password@123"}, format="json")
    other_client = APIClient()
    other_client.credentials(HTTP_AUTHORIZATION=f"Bearer {other_res.data['access']}")
    stu_list = other_client.get("/api/v1/students/")
    assert stu_list.status_code == 200
    assert stu_list.data["count"] == 0


@pytest.mark.django_db
def test_cpsat_seating_constraints_and_accessible_seat(seed_base):
    session = seed_base["session"]
    run = execute_seating_allocation(session=session, strategy="ortools_cpsat", max_time_sec=5.0)
    assert run.status in ("OPTIMAL", "FEASIBLE")
    assert run.allocated_count == 16
    assert run.unallocated_count == 0
    assert run.constraint_violations == 0
    assert run.same_subject_adjacency_violations == 0

    # Verify accessible student got an accessible seat
    acc_stu = seed_base["students"][0]
    alloc = SeatingAllocation.objects.get(exam_session=session, student=acc_stu, is_active=True)
    assert alloc.seat.seat_type == Seat.SeatType.ACCESSIBLE

    # Verify DB unique constraint blocks duplicate seat assignment
    other_stu = seed_base["students"][1]
    with pytest.raises(IntegrityError):
        SeatingAllocation.objects.create(
            institution=seed_base["inst"],
            exam_session=session,
            allocation_version=alloc.allocation_version,
            student=other_stu,
            hall=alloc.hall,
            bench=alloc.bench,
            seat=alloc.seat,
            is_active=True,
        )


@pytest.mark.django_db
def test_edge_cases_zero_students_and_insufficient_capacity(seed_base):
    # Zero students
    empty_sess = ExamSession.objects.create(
        institution=seed_base["inst"], examination=seed_base["exam"], subject=seed_base["subj1"],
        session_code="ES26-EMPTY", exam_date=datetime.date.today() + datetime.timedelta(days=1),
        start_time=datetime.time(9, 30), end_time=datetime.time(12, 30),
    )
    run_empty = execute_seating_allocation(session=empty_sess, strategy="ortools_cpsat")
    assert run_empty.status == "INFEASIBLE"
    assert run_empty.allocated_count == 0

    # Damaged all seats -> zero capacity
    Seat.objects.filter(hall__in=[seed_base["hall1"], seed_base["hall2"]]).update(status=Seat.SeatStatus.DAMAGED)
    run_nocap = execute_seating_allocation(session=seed_base["session"], strategy="ortools_cpsat", force_overwrite=True)
    assert run_nocap.status == "INFEASIBLE"
    assert "No available seats" in run_nocap.diagnostics_json.get("reason", "")


@pytest.mark.django_db
def test_invigilator_leave_and_conflict_prevention(seed_base):
    session = seed_base["session"]
    execute_seating_allocation(session=session, strategy="ortools_cpsat")
    # Put first faculty on approved leave
    fac0 = seed_base["faculty"][0]
    FacultyLeave.objects.create(
        institution=seed_base["inst"], faculty=fac0,
        start_date=session.exam_date, end_date=session.exam_date,
        reason="Medical", status=FacultyLeave.LeaveStatus.APPROVED,
    )
    res = auto_assign_invigilators(session)
    assert res["success"] is True
    assert not session.invigilation_assignments.filter(faculty=fac0).exists()


@pytest.mark.django_db
def test_hall_ticket_qr_verification_and_duplicate_checkin(seed_base):
    session = seed_base["session"]
    execute_seating_allocation(session=session, strategy="ortools_cpsat")
    issue_hall_tickets_for_examination(seed_base["exam"])
    stu0 = seed_base["students"][0]
    ticket = HallTicket.objects.get(examination=seed_base["exam"], student=stu0)
    alloc = SeatingAllocation.objects.get(exam_session=session, student=stu0, is_active=True)

    client = APIClient()
    login_res = client.post("/api/v1/auth/login/", {"email": "invig@tu.edu", "password": "Password@123"}, format="json")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_res.data['access']}")

    # Valid scan
    scan1 = client.post("/api/v1/verification/scan/", {
        "qr_token": ticket.qr_token, "exam_session_id": str(session.id), "hall_id": str(alloc.hall_id), "mark_attendance": True
    }, format="json")
    assert scan1.status_code == 200
    assert scan1.data["valid"] is True
    assert scan1.data["status"] == "VALID"
    assert Attendance.objects.filter(exam_session=session, student=stu0, status="PRESENT").exists()

    # Duplicate check-in detection
    scan2 = client.post("/api/v1/verification/scan/", {
        "qr_token": ticket.qr_token, "exam_session_id": str(session.id), "hall_id": str(alloc.hall_id), "mark_attendance": True
    }, format="json")
    assert scan2.data["valid"] is False
    assert scan2.data["status"] == "ALREADY_CHECKED_IN"

    # Tampered QR detection
    scan_bad = client.post("/api/v1/verification/scan/", {
        "qr_token": ticket.qr_token + "tamper", "exam_session_id": str(session.id)
    }, format="json")
    assert scan_bad.data["valid"] is False
    assert scan_bad.data["status"] == "INVALID"


@pytest.mark.django_db
def test_emergency_hall_reallocation_preserves_unaffected(seed_base):
    session = seed_base["session"]
    execute_seating_allocation(session=session, strategy="ortools_cpsat")
    allocs_before = list(SeatingAllocation.objects.filter(exam_session=session, is_active=True))
    hall_ids_used = list({str(a.hall_id) for a in allocs_before})
    if len(hall_ids_used) >= 1:
        affected_hall = hall_ids_used[0]
        unaffected_before = {str(a.student_id): str(a.seat_id) for a in allocs_before if str(a.hall_id) != affected_hall}
        # Ensure hall2 has enough seats
        res = perform_emergency_reallocation(
            session=session, unavailable_hall_id=affected_hall, reason="Power failure", auto_approve=True
        )
        assert res["success"] is True
        allocs_after = list(SeatingAllocation.objects.filter(exam_session=session, is_active=True))
        assert len(allocs_after) == len(allocs_before)
        for a in allocs_after:
            assert str(a.hall_id) != affected_hall
            if str(a.student_id) in unaffected_before:
                assert str(a.seat_id) == unaffected_before[str(a.student_id)]


@pytest.mark.django_db
def test_graph_coloring_timetable_prevents_overlap(seed_base):
    stu0 = seed_base["students"][0]
    StudentSubjectRegistration.objects.create(institution=seed_base["inst"], student=stu0, subject=seed_base["subj1"])
    StudentSubjectRegistration.objects.create(institution=seed_base["inst"], student=stu0, subject=seed_base["subj2"])
    res = generate_conflict_free_timetable(
        examination=seed_base["exam"],
        subject_ids=[seed_base["subj1"].id, seed_base["subj2"].id],
        start_date=datetime.date.today() + datetime.timedelta(days=1),
        end_date=datetime.date.today() + datetime.timedelta(days=4),
        time_slots=[(datetime.time(9, 30), datetime.time(12, 30))],
    )
    assert res["success"] is True
    assert res["slots_used"] == 2
    s1, s2 = res["sessions"]
    assert s1.exam_date != s2.exam_date
