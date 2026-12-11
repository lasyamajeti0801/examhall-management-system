import datetime
import random
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.academics.models import AcademicYear, Branch, Course, Department, Section, Semester, Subject
from apps.accounts.models import User
from apps.attendance.models import Attendance
from apps.core.permissions import RoleChoices
from apps.examinations.models import Examination, ExaminationRegistration, ExaminationType, ExamSession
from apps.faculty.models import Faculty, FacultyAvailability
from apps.grievances.models import Grievance
from apps.hall_tickets.services import issue_hall_tickets_for_examination
from apps.halls.models import Building, ExaminationHall, HallLayout, Seat
from apps.halls.services import generate_hall_benches_and_seats
from apps.incidents.models import MalpracticeIncident
from apps.institutions.models import Campus, Institution, SystemSetting
from apps.invigilation.services import auto_assign_invigilators
from apps.notifications.models import Announcement, Notification
from apps.optimization.engine import execute_seating_allocation
from apps.optimization.models import OptimizationConfiguration
from apps.students.models import Student, StudentSubjectRegistration


class Command(BaseCommand):
    help = "Seed realistic synthetic demo dataset (1 institution, 2 campuses, 6 depts, 1000 students, 80 faculty, 30 halls, 50 subjects)."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Clear existing seeded institution data before re-seeding.")
        parser.add_argument("--students", type=int, default=1000, help="Number of synthetic students (default 1000).")

    def handle(self, *args, **options):
        num_students = options["students"]
        rng = random.Random(42)

        if options["reset"]:
            self.stdout.write("Resetting existing ExamSphere demo data...")
            Institution.objects.filter(code="EXU-MAIN").delete()
            User.objects.filter(email="superadmin@examsphere.local").delete()

        with transaction.atomic():
            # 1. Institution & 2 Campuses
            inst, created = Institution.objects.get_or_create(
                code="EXU-MAIN",
                defaults={
                    "name": "Apex Institute of Technology & Sciences",
                    "email": "exams@apexinst.edu",
                    "phone": "+91-80-4000-1200",
                    "address": "100 Academic Avenue, Tech Park Corridor",
                    "website": "https://examsphere.local",
                    "exam_regulations": (
                        "1. Bring valid Hall Ticket and Student ID Card.\n"
                        "2. Arrive 20 minutes before session start.\n"
                        "3. Smart devices and unauthorized materials are prohibited."
                    ),
                },
            )
            if not created and not options["reset"]:
                self.stdout.write(self.style.WARNING("Demo dataset already exists. Run with --reset to recreate."))
                return

            campus_north, _ = Campus.objects.get_or_create(
                institution=inst, code="NORTH",
                defaults={"name": "North Innovation Campus", "city": "Bengaluru", "address": "Block A-F, North Sector"},
            )
            campus_south, _ = Campus.objects.get_or_create(
                institution=inst, code="SOUTH",
                defaults={"name": "South Engineering Campus", "city": "Bengaluru", "address": "Block G-J, South Sector"},
            )

            # 2. 6 Departments
            dept_specs = [
                ("CSE", "Computer Science & Engineering", campus_north, "Dr. Kavita Rao"),
                ("ECE", "Electronics & Communication", campus_north, "Dr. Rajesh Menon"),
                ("MECH", "Mechanical Engineering", campus_south, "Dr. Suresh Iyer"),
                ("CIVIL", "Civil Engineering", campus_south, "Dr. Meenakshi Nair"),
                ("IT", "Information Technology", campus_north, "Dr. Vikram Joshi"),
                ("AI", "Artificial Intelligence & Data Science", campus_north, "Dr. Ananya Sen"),
            ]
            departments = []
            for code, name, camp, hod in dept_specs:
                d, _ = Department.objects.get_or_create(
                    institution=inst, code=code,
                    defaults={"name": name, "campus": camp, "hod_name": hod, "hod_email": f"hod.{code.lower()}@examsphere.local"},
                )
                departments.append(d)

            # Academic Year & Semester
            ay, _ = AcademicYear.objects.get_or_create(
                institution=inst, name="2026-2027",
                defaults={"start_date": datetime.date(2026, 7, 1), "end_date": datetime.date(2027, 5, 31), "is_current": True},
            )
            sem5, _ = Semester.objects.get_or_create(
                institution=inst, academic_year=ay, number=5,
                defaults={"name": "Semester 5", "is_current": True},
            )

            # Courses, Branches, Sections
            branches = {}
            for d in departments:
                course, _ = Course.objects.get_or_create(
                    institution=inst, code=f"BTECH-{d.code}",
                    defaults={"department": d, "name": f"B.Tech {d.name}", "duration_years": 4},
                )
                br, _ = Branch.objects.get_or_create(
                    institution=inst, course=course, code=d.code,
                    defaults={"name": d.name},
                )
                Section.objects.get_or_create(institution=inst, branch=br, semester=sem5, name="A")
                Section.objects.get_or_create(institution=inst, branch=br, semester=sem5, name="B")
                branches[d.code] = (course, br)

            # 3. 50 Subjects across 6 departments
            subjects = []
            subj_titles = [
                "Data Structures & Algorithms", "Operating Systems", "Database Management Systems",
                "Computer Networks", "Machine Learning", "Artificial Intelligence",
                "Digital Signal Processing", "Microprocessors", "VLSI Design", "Embedded Systems",
                "Thermodynamics", "Fluid Mechanics", "Strength of Materials", "CAD/CAM",
                "Structural Analysis", "Geotechnical Engineering", "Cloud Computing", "Cybersecurity",
                "Software Engineering", "Compiler Design",
            ]
            for idx in range(50):
                d = departments[idx % len(departments)]
                base_title = subj_titles[idx % len(subj_titles)]
                code = f"{d.code}{301 + idx}"
                s, _ = Subject.objects.get_or_create(
                    institution=inst, code=code,
                    defaults={
                        "department": d,
                        "name": f"{base_title} {((idx // len(subj_titles)) + 1)}",
                        "semester_number": 5,
                        "credits": 4 if idx % 3 else 3,
                        "exam_duration_minutes": 180,
                    },
                )
                subjects.append(s)

            # 4. Demo Accounts for Every Role
            demo_pw = "ExamSphere@2026"
            super_admin, _ = User.objects.get_or_create(
                email="superadmin@examsphere.local",
                defaults={"full_name": "System Super Admin", "role": RoleChoices.SUPER_ADMIN, "is_staff": True, "is_superuser": True, "is_email_verified": True},
            )
            super_admin.set_password(demo_pw)
            super_admin.save()

            exam_admin, _ = User.objects.get_or_create(
                email="admin@examsphere.local",
                defaults={"full_name": "Dr. Arvind Kulkarni (Exam Controller)", "role": RoleChoices.EXAM_ADMIN, "institution": inst, "campus": campus_north, "is_email_verified": True},
            )
            exam_admin.set_password(demo_pw)
            exam_admin.save()

            hod_user, _ = User.objects.get_or_create(
                email="hod.cse@examsphere.local",
                defaults={"full_name": "Dr. Kavita Rao (HOD CSE)", "role": RoleChoices.HOD, "institution": inst, "campus": campus_north, "department": departments[0], "is_email_verified": True},
            )
            hod_user.set_password(demo_pw)
            hod_user.save()

            invig_user, _ = User.objects.get_or_create(
                email="invigilator@examsphere.local",
                defaults={"full_name": "Prof. Rohan Verma", "role": RoleChoices.INVIGILATOR, "institution": inst, "campus": campus_north, "department": departments[0], "is_email_verified": True},
            )
            invig_user.set_password(demo_pw)
            invig_user.save()

            stu_user, _ = User.objects.get_or_create(
                email="student@examsphere.local",
                defaults={"full_name": "Aarav Sharma", "role": RoleChoices.STUDENT, "institution": inst, "campus": campus_north, "department": departments[0], "is_email_verified": True},
            )
            stu_user.set_password(demo_pw)
            stu_user.save()

            # 5. 80 Faculty Members
            first_names = ["Rohan", "Priya", "Amit", "Sneha", "Karthik", "Divya", "Vikram", "Neha", "Sanjay", "Pooja"]
            last_names = ["Verma", "Nair", "Patel", "Reddy", "Iyer", "Sharma", "Menon", "Gupta", "Bhat", "Das"]
            designations = ["Professor", "Associate Professor", "Assistant Professor"]
            faculty_list = []
            for i in range(80):
                dept = departments[i % len(departments)]
                fname = f"Prof. {first_names[i % len(first_names)]} {last_names[(i // 10) % len(last_names)]}"
                if i == 0:
                    fname = "Prof. Rohan Verma"
                fac = Faculty.objects.create(
                    institution=inst,
                    campus=dept.campus,
                    user=invig_user if i == 0 else None,
                    faculty_id=f"FAC-{1001 + i}",
                    full_name=fname,
                    department=dept,
                    designation=designations[i % len(designations)],
                    email=f"faculty{i+1}@examsphere.local" if i > 0 else "invigilator@examsphere.local",
                    phone=f"+91-98000{10000 + i}",
                    is_available=True,
                    max_daily_workload=2,
                    max_weekly_workload=6,
                )
                faculty_list.append(fac)

            # 6. Buildings & 30 Examination Halls (with layout templates, blocked & accessible seats)
            b_main, _ = Building.objects.get_or_create(institution=inst, campus=campus_north, code="AB", defaults={"name": "Academic Block A", "floors_count": 4})
            b_eng, _ = Building.objects.get_or_create(institution=inst, campus=campus_south, code="EB", defaults={"name": "Engineering Block B", "floors_count": 4})

            layout_tpl, _ = HallLayout.objects.get_or_create(
                institution=inst, name="Standard 5x4 Dual-Bench (40 Seats)",
                defaults={
                    "description": "5 rows x 4 columns with aisle column 3 skipped, accessible seats in row 1, and 2 blocked seats.",
                    "rows": 5, "columns": 5, "benches_count": 20, "seats_per_bench": 2,
                    "layout_json": {
                        "aisles": [3],
                        "accessible_seats": ["R1C1S1", "R1C2S1"],
                        "blocked_seats": ["R5C5S2"],
                        "damaged_seats": ["R5C4S2"],
                    },
                    "is_template": True,
                },
            )

            halls = []
            for i in range(30):
                bldg = b_main if i < 18 else b_eng
                hall = ExaminationHall.objects.create(
                    institution=inst,
                    campus=bldg.campus,
                    building=bldg,
                    active_layout=layout_tpl,
                    hall_id=f"HALL-{bldg.code}-{101 + i}",
                    name=f"Examination Hall {101 + i}",
                    room_number=f"{bldg.code}{101 + i}",
                    floor=f"Floor {(i % 3) + 1}" if i > 4 else "Ground",
                    rows=5,
                    columns=5,
                    seats_per_bench=2,
                )
                generate_hall_benches_and_seats(hall, layout_tpl)
                halls.append(hall)

            # 7. 1,000 Students & Subject Registrations
            s_first = ["Aarav", "Ananya", "Vivaan", "Diya", "Aditya", "Ishaan", "Meera", "Kabir", "Riya", "Arjun"]
            s_last = ["Sharma", "Kapoor", "Malhotra", "Joshi", "Rao", "Pillai", "Kulkarni", "Bose", "Agarwal", "Singh"]
            students_to_create = []
            for i in range(num_students):
                dept = departments[i % len(departments)]
                course, br = branches[dept.code]
                is_first = i == 0
                students_to_create.append(
                    Student(
                        institution=inst,
                        campus=dept.campus,
                        user=stu_user if is_first else None,
                        student_id=f"STU-2026-{i+1:04d}",
                        registration_number=f"REG2026{i+1:04d}",
                        roll_number=f"R{i+1:04d}",
                        full_name="Aarav Sharma" if is_first else f"{s_first[i % 10]} {s_last[(i // 10) % 10]} #{i+1}",
                        department=dept,
                        course=course,
                        branch=br,
                        academic_year=ay,
                        year_of_study=3,
                        semester=sem5,
                        semester_number=5,
                        section_name="A" if i % 2 == 0 else "B",
                        email="student@examsphere.local" if is_first else f"stu{i+1}@examsphere.local",
                        phone=f"+91-97000{10000 + i}",
                        is_eligible=(i % 40 != 39),  # ~2.5% ineligible for realism
                        eligibility_remarks="Attendance shortage" if (i % 40 == 39) else "",
                        requires_accessible_seat=(i % 50 == 5),
                        accessibility_needs="Wheelchair accessible ground-level desk" if (i % 50 == 5) else "",
                    )
                )
            students = Student.objects.bulk_create(students_to_create)

            # Map departments to subjects
            dept_subjects = {d.id: [s for s in subjects if s.department_id == d.id] for d in departments}
            sub_regs = []
            for stu in students:
                for subj in dept_subjects[stu.department_id][:3]:
                    sub_regs.append(
                        StudentSubjectRegistration(
                            institution=inst, student=stu, subject=subj, semester_number=5, is_approved=True
                        )
                    )
            StudentSubjectRegistration.objects.bulk_create(sub_regs)

            # 8. Examination Types, Examination, & Multi-Subject Sessions
            etype_sem, _ = ExaminationType.objects.get_or_create(
                institution=inst, code="SEM_END", defaults={"name": "Semester End Examination"}
            )
            ExaminationType.objects.get_or_create(institution=inst, code="MIDTERM", defaults={"name": "Midterm Examination"})
            ExaminationType.objects.get_or_create(institution=inst, code="REG", defaults={"name": "Regular Examination"})
            ExaminationType.objects.get_or_create(institution=inst, code="SUPP", defaults={"name": "Supplementary Examination"})
            ExaminationType.objects.get_or_create(institution=inst, code="INT", defaults={"name": "Internal Assessment"})
            ExaminationType.objects.get_or_create(institution=inst, code="PRAC", defaults={"name": "Practical Examination"})

            today = datetime.date.today()
            exam = Examination.objects.create(
                institution=inst,
                exam_type=etype_sem,
                academic_year=ay,
                semester=sem5,
                name="End-Semester Examinations Dec 2026",
                code="ESE-2026",
                start_date=today,
                end_date=today + datetime.timedelta(days=10),
                status=Examination.Status.PUBLISHED,
                created_by=exam_admin,
            )

            # Create 4 sessions: 1 completed (historical), 1 today (ongoing/ready for QR & seating), 2 upcoming
            session_configs = [
                ("ESE-S1-HIST1", today - datetime.timedelta(days=3), ExamSession.Status.COMPLETED, 0),
                ("ESE-S2-HIST2", today - datetime.timedelta(days=2), ExamSession.Status.COMPLETED, 1),
                ("ESE-S3-HIST3", today - datetime.timedelta(days=1), ExamSession.Status.COMPLETED, 2),
                ("ESE-S4-TODAY", today, ExamSession.Status.ONGOING, 0),
                ("ESE-S5-NEXT", today + datetime.timedelta(days=2), ExamSession.Status.PUBLISHED, 1),
            ]
            created_sessions = []
            for scode, dt, st, subj_slot in session_configs:
                sess = ExamSession.objects.create(
                    institution=inst,
                    examination=exam,
                    subject=dept_subjects[departments[0].id][subj_slot % len(dept_subjects[departments[0].id])],
                    title=f"Combined Core Exam Slot ({scode})",
                    session_code=scode,
                    exam_date=dt,
                    start_time=datetime.time(9, 30),
                    end_time=datetime.time(12, 30),
                    duration_minutes=180,
                    required_invigilators=2,
                    status=st,
                )
                # Register eligible students with their department's subject for this slot
                ex_regs = []
                for stu in students:
                    if not stu.is_eligible:
                        continue
                    d_subjs = dept_subjects[stu.department_id]
                    chosen_subj = d_subjs[subj_slot % len(d_subjs)]
                    ex_regs.append(
                        ExaminationRegistration(
                            institution=inst,
                            exam_session=sess,
                            student=stu,
                            subject=chosen_subj,
                            is_eligible=True,
                            is_approved=True,
                        )
                    )
                ExaminationRegistration.objects.bulk_create(ex_regs)
                sess.required_capacity = len(ex_regs)
                sess.save(update_fields=["required_capacity"])
                created_sessions.append(sess)

            # Run optimization & invigilation on TODAY session and historical sessions
            for sess in created_sessions[:4]:
                execute_seating_allocation(session=sess, strategy="ortools_cpsat", max_time_sec=10.0, user=exam_admin)
                auto_assign_invigilators(sess)

            # Seed historical attendance for completed sessions
            for hist_sess in created_sessions[:3]:
                from apps.seating.models import SeatingAllocation
                allocs = list(SeatingAllocation.objects.filter(exam_session=hist_sess, is_active=True)[:200])
                atts = []
                for idx, a in enumerate(allocs):
                    atts.append(
                        Attendance(
                            institution=inst,
                            exam_session=hist_sess,
                            student=a.student,
                            hall=a.hall,
                            seat=a.seat,
                            status=Attendance.Status.ABSENT if idx % 14 == 0 else Attendance.Status.PRESENT,
                            marked_via=Attendance.MarkedVia.QR,
                            marked_by=invig_user,
                        )
                    )
                Attendance.objects.bulk_create(atts)

            # Issue Hall Tickets
            issue_hall_tickets_for_examination(exam)

            # Sample Availability, Incidents, Grievances, Notifications, Settings, Opt Config
            FacultyAvailability.objects.create(
                institution=inst, faculty=faculty_list[1], date=today + datetime.timedelta(days=2),
                start_time=datetime.time(9, 0), end_time=datetime.time(13, 0), is_available=False, notes="Medical conference",
            )
            MalpracticeIncident.objects.create(
                institution=inst, exam_session=created_sessions[2], student=students[12],
                hall=halls[0], incident_type="Unauthorized Notes",
                description="Handwritten formula sheet found near desk during inspection.",
                reported_by=invig_user, status=MalpracticeIncident.ReviewStatus.UNDER_REVIEW,
            )
            Grievance.objects.create(
                institution=inst, student=students[0], category=Grievance.Category.ACCESSIBILITY,
                subject_title="Confirm ground-floor hall access for upcoming exams",
                description="Requesting confirmation of ground floor seating for all remaining sessions.",
                priority=Grievance.Priority.MEDIUM, status=Grievance.Status.IN_PROGRESS, assigned_to=exam_admin,
            )
            Notification.objects.create(
                institution=inst, recipient=stu_user, title="Hall Tickets Published",
                message="Your Hall Ticket for End-Semester Examinations Dec 2026 (ESE-2026) is ready to download.",
                category=Notification.Category.HALL_TICKET, link="/student/hall-ticket",
            )
            Announcement.objects.create(
                institution=inst, title="ESE-2026 Seating & Hall Tickets Live",
                message="Students and faculty can now view allocated halls, seats, and invigilation rosters.",
                target_roles=["STUDENT", "INVIGILATOR", "HOD"], created_by=exam_admin,
            )
            OptimizationConfiguration.objects.get_or_create(
                institution=inst, name="Balanced Anti-Cheating CP-SAT",
                defaults={"strategy": "ortools_cpsat", "is_default": True},
            )
            SystemSetting.objects.get_or_create(
                institution=inst, key="exam_hours",
                defaults={"value": {"start": "08:30", "end": "18:00"}, "category": "scheduling", "description": "Allowed exam hours"},
            )

        self.stdout.write(self.style.SUCCESS(
            f"Seeded ExamSphere demo data: 1 institution, 2 campuses, 6 depts, {num_students} students, 80 faculty, 30 halls, 50 subjects."
        ))
