import datetime
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from apps.core.permissions import RoleChoices
from apps.examinations.models import Examination, ExaminationRegistration
from apps.hall_tickets.models import HallTicket
from apps.invigilation.models import InvigilatorAssignment
from apps.seating.models import SeatingAllocation

FAQ_ENTRIES = [
    (
        "how download hall ticket admit card",
        "You can download your PDF Hall Ticket from the 'Hall Ticket' page in the Student Portal, or via the Download PDF button next to your active examination.",
    ),
    (
        "examination instructions rules guidelines prohibited items",
        "Standard Exam Instructions: Carry your printed or digital Hall Ticket and Institution ID. Report 20 minutes early. Mobile phones, smartwatches, and unauthorized notes are prohibited.",
    ),
    (
        "submit grievance complaint wrong seat missing subject",
        "Go to the 'Grievances' section in your Student Portal, select the appropriate category (e.g., Incorrect Seating, Missing Subject), describe the issue, and submit for tracking.",
    ),
    (
        "qr verification fallback manual check in",
        "Invigilators can scan student Hall Ticket QR codes using the QR Scanner page or enter the student's registration number manually as a fallback.",
    ),
]


def answer_exam_query(user, question: str) -> dict:
    """
    Role-scoped deterministic & retrieval-based assistant.
    Strictly queries only authenticated records belonging to the asking user (or institution summaries for admins).
    """
    q = (question or "").strip()
    q_lower = q.lower()
    if not q:
        return {"answer": "Please enter a question about your examination schedule, hall, seat, hall ticket, or invigilation duty.", "source": "prompt"}

    today = datetime.date.today()
    tomorrow = today + datetime.timedelta(days=1)

    if user.role == RoleChoices.STUDENT:
        student = getattr(user, "student_profile", None)
        if not student:
            return {"answer": "Your user account is not linked to a student profile yet. Please contact the examination administrator.", "source": "auth_check"}

        # Seat / Hall queries
        if any(k in q_lower for k in ["seat", "hall", "bench", "room", "where"]):
            allocs = (
                SeatingAllocation.objects.select_related("exam_session", "exam_session__subject", "hall", "bench", "seat")
                .filter(student=student, is_active=True, exam_session__exam_date__gte=today)
                .order_by("exam_session__exam_date", "exam_session__start_time")[:5]
            )
            if not allocs:
                return {"answer": "No upcoming seating allocation was found for your account yet. Please check back once allocations are published.", "source": "database"}
            lines = [
                f"- {a.exam_session.exam_date} ({a.exam_session.start_time.strftime('%H:%M')}): "
                f"{a.exam_session.subject.code if a.exam_session.subject else a.exam_session.session_code} -> "
                f"Hall {a.hall.hall_id} ({a.hall.name}, Room {a.hall.room_number}), Bench {a.bench.label}, Seat {a.seat.seat_number}"
                for a in allocs
            ]
            return {"answer": "Here are your upcoming seat allocations:\n" + "\n".join(lines), "source": "database"}

        # Tomorrow / Next exam / Timetable queries
        if any(k in q_lower for k in ["tomorrow", "next", "when", "timetable", "schedule", "subject"]):
            regs_qs = ExaminationRegistration.objects.select_related("exam_session", "exam_session__subject").filter(
                student=student, is_eligible=True, is_approved=True
            )
            if "tomorrow" in q_lower:
                regs_qs = regs_qs.filter(exam_session__exam_date=tomorrow)
            else:
                regs_qs = regs_qs.filter(exam_session__exam_date__gte=today)
            regs = regs_qs.order_by("exam_session__exam_date", "exam_session__start_time")[:5]
            if not regs:
                msg = "You have no examinations scheduled for tomorrow." if "tomorrow" in q_lower else "You have no upcoming examinations scheduled."
                return {"answer": msg, "source": "database"}
            lines = [
                f"- {r.exam_session.exam_date} {r.exam_session.start_time.strftime('%H:%M')}-{r.exam_session.end_time.strftime('%H:%M')}: "
                f"{r.exam_session.subject.code if r.exam_session.subject else r.exam_session.session_code} "
                f"({r.exam_session.subject.name if r.exam_session.subject else r.exam_session.title})"
                for r in regs
            ]
            return {"answer": "Your scheduled examinations:\n" + "\n".join(lines), "source": "database"}

        # Hall ticket status
        if "hall ticket" in q_lower or "admit" in q_lower:
            tickets = HallTicket.objects.select_related("examination").filter(student=student, status=HallTicket.Status.ACTIVE)
            if tickets.exists():
                t_list = ", ".join(f"{t.ticket_number} ({t.examination.code})" for t in tickets)
                return {
                    "answer": f"You have active hall ticket(s): {t_list}. Visit the Hall Ticket page to download the PDF.",
                    "source": "database",
                }

    elif user.role in (RoleChoices.INVIGILATOR, RoleChoices.HOD):
        faculty = getattr(user, "faculty_profile", None)
        if faculty and any(k in q_lower for k in ["duty", "hall", "invigilat", "schedule", "assigned", "upcoming", "where"]):
            duties = (
                InvigilatorAssignment.objects.select_related("exam_session", "hall", "exam_session__subject")
                .filter(faculty=faculty, exam_session__exam_date__gte=today)
                .exclude(status=InvigilatorAssignment.Status.CANCELLED)
                .order_by("exam_session__exam_date", "exam_session__start_time")[:6]
            )
            if not duties:
                return {"answer": "You currently have no upcoming invigilation duties assigned.", "source": "database"}
            lines = [
                f"- {d.exam_session.exam_date} {d.exam_session.start_time.strftime('%H:%M')}: "
                f"Hall {d.hall.hall_id} ({d.hall.name}, Room {d.hall.room_number}) — Role: {d.role} [{d.status}]"
                for d in duties
            ]
            return {"answer": "Your upcoming invigilation duty schedule:\n" + "\n".join(lines), "source": "database"}

    # Institution exam instructions check
    if "instruction" in q_lower and user.institution_id:
        exam = Examination.objects.filter(institution_id=user.institution_id).order_by("-start_date").first()
        if exam and exam.instructions:
            return {"answer": f"Instructions for {exam.name}:\n{exam.instructions}", "source": "database"}

    # TF-IDF FAQ Retrieval fallback
    corpus = [item[0] for item in FAQ_ENTRIES]
    vec = TfidfVectorizer().fit_transform(corpus + [q_lower])
    sims = cosine_similarity(vec[-1], vec[:-1]).flatten()
    best_idx = int(sims.argmax())
    if sims[best_idx] >= 0.15:
        return {"answer": FAQ_ENTRIES[best_idx][1], "source": "faq_retrieval", "confidence": round(float(sims[best_idx]), 3)}

    return {
        "answer": (
            "I can help with your examination schedule, assigned hall & seat number, hall ticket downloads, "
            "invigilation duties, and examination instructions. Try asking: 'Where is my examination hall?' or 'When is my next examination?'"
        ),
        "source": "fallback",
    }
