import base64
import io
import uuid
import qrcode
from django.conf import settings
from django.core.signing import Signer
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from apps.examinations.models import Examination, ExaminationRegistration
from apps.seating.models import SeatingAllocation
from apps.students.models import Student
from .models import HallTicket


def generate_signed_qr_token(ticket_number: str, institution_id: str, student_id: str, examination_id: str) -> str:
    """Create a tamper-proof opaque signed QR token without exposing PII directly."""
    signer = Signer(salt=settings.QR_SIGNING_SALT)
    payload = f"{ticket_number}|{institution_id}|{student_id}|{examination_id}"
    return signer.sign(payload)


def verify_signed_qr_token(token: str) -> dict | None:
    signer = Signer(salt=settings.QR_SIGNING_SALT)
    try:
        raw = signer.unsign(token.strip())
        ticket_number, inst_id, stu_id, exam_id = raw.split("|")
        return {
            "ticket_number": ticket_number,
            "institution_id": inst_id,
            "student_id": stu_id,
            "examination_id": exam_id,
        }
    except Exception:
        return None


def issue_hall_tickets_for_examination(examination: Examination, student_ids: list | None = None) -> dict:
    """Issue HallTickets for all eligible students registered in any session of `examination`."""
    regs_qs = ExaminationRegistration.objects.filter(
        exam_session__examination=examination,
        is_eligible=True,
        is_approved=True,
        student__is_eligible=True,
        student__account_status=Student.AccountStatus.ACTIVE,
    )
    if student_ids:
        regs_qs = regs_qs.filter(student_id__in=student_ids)

    eligible_student_ids = list(regs_qs.values_list("student_id", flat=True).distinct())
    issued = 0
    for stu_id in eligible_student_ids:
        existing = HallTicket.objects.filter(examination=examination, student_id=stu_id).first()
        if existing:
            continue
        t_num = f"HT-{examination.code}-{uuid.uuid4().hex[:8].upper()}"
        token = generate_signed_qr_token(
            t_num, str(examination.institution_id), str(stu_id), str(examination.id)
        )
        HallTicket.objects.create(
            institution=examination.institution,
            examination=examination,
            student_id=stu_id,
            ticket_number=t_num,
            qr_token=token,
            status=HallTicket.Status.ACTIVE,
        )
        issued += 1
    return {"issued": issued, "total_eligible": len(eligible_student_ids)}


def render_qr_png_bytes(token: str) -> bytes:
    qr = qrcode.QRCode(version=2, box_size=6, border=2)
    qr.add_data(token)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def render_hall_tickets_pdf(tickets: list[HallTicket]) -> bytes:
    """Generate a multi-page or single-page professional PDF containing one Hall Ticket per page."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=15 * mm, bottomMargin=15 * mm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("HTTitle", parent=styles["Title"], textColor=colors.HexColor("#1e3a8a"), fontSize=16)
    elements = []

    for idx, ticket in enumerate(tickets):
        stu = ticket.student
        exam = ticket.examination
        inst = ticket.institution

        if idx > 0:
            from reportlab.platypus import PageBreak
            elements.append(PageBreak())

        elements.append(Paragraph(f"{inst.name}", title_style))
        elements.append(Paragraph(f"<b>EXAMINATION HALL TICKET — {exam.name} ({exam.code})</b>", styles["Heading3"]))
        elements.append(Spacer(1, 8))

        qr_bytes = render_qr_png_bytes(ticket.qr_token)
        qr_img = RLImage(io.BytesIO(qr_bytes), width=32 * mm, height=32 * mm)

        info_data = [
            ["Ticket No:", ticket.ticket_number, "Reg. No:", stu.registration_number],
            ["Student Name:", stu.full_name, "Roll No:", stu.roll_number or "-"],
            ["Department:", f"{stu.department.name} ({stu.department.code})", "Semester:", f"Semester {stu.semester_number}"],
            ["Status:", ticket.status, "Accessible Seat:", "Required" if stu.requires_accessible_seat else "Standard"],
        ]
        info_tbl = Table(info_data, colWidths=[28 * mm, 55 * mm, 28 * mm, 40 * mm])
        info_tbl.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f5f9")),
            ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f1f5f9")),
        ]))

        header_grid = Table([[info_tbl, qr_img]], colWidths=[152 * mm, 35 * mm])
        header_grid.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
        elements.append(header_grid)
        elements.append(Spacer(1, 12))

        # Session schedule + allocated hall & seat
        regs = (
            ExaminationRegistration.objects.select_related("exam_session", "exam_session__subject", "subject")
            .filter(exam_session__examination=exam, student=stu, is_eligible=True, is_approved=True)
            .order_by("exam_session__exam_date", "exam_session__start_time")
        )
        alloc_map = {
            a.exam_session_id: a
            for a in SeatingAllocation.objects.select_related("hall", "bench", "seat").filter(
                exam_session__examination=exam, student=stu, is_active=True
            )
        }

        sched_data = [["Date", "Time", "Subject Code", "Subject Name", "Hall", "Bench / Seat"]]
        for r in regs:
            sess = r.exam_session
            subj = r.subject or sess.subject
            alloc = alloc_map.get(sess.id)
            hall_str = f"{alloc.hall.hall_id} ({alloc.hall.room_number})" if alloc else "Pending Allocation"
            seat_str = f"{alloc.bench.label} / {alloc.seat.seat_number}" if alloc else "-"
            sched_data.append([
                str(sess.exam_date),
                f"{sess.start_time.strftime('%H:%M')} - {sess.end_time.strftime('%H:%M')}",
                subj.code if subj else sess.session_code,
                (subj.name if subj else sess.title)[:32],
                hall_str,
                seat_str,
            ])
        sched_tbl = Table(sched_data, repeatRows=1, colWidths=[24 * mm, 28 * mm, 26 * mm, 48 * mm, 32 * mm, 28 * mm])
        sched_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#94a3b8")),
        ]))
        elements.append(sched_tbl)
        elements.append(Spacer(1, 14))

        elements.append(Paragraph("<b>Examination Instructions:</b>", styles["Heading4"]))
        for line in exam.instructions.splitlines():
            if line.strip():
                elements.append(Paragraph(line.strip(), styles["Normal"]))
        elements.append(Spacer(1, 20))
        elements.append(Paragraph("Controller of Examinations (Authorized Signature): ________________________", styles["Normal"]))

        ticket.pdf_generated_at = timezone.now()
        ticket.save(update_fields=["pdf_generated_at"])

    doc.build(elements)
    buf.seek(0)
    return buf.read()
