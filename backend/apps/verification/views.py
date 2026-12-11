from django.db import transaction
from rest_framework import serializers, status, viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.attendance.models import Attendance
from apps.core.mixins import TenantScopedMixin
from apps.core.permissions import IsStaffMember, RoleChoices
from apps.examinations.models import ExaminationRegistration, ExamSession
from apps.hall_tickets.models import HallTicket
from apps.hall_tickets.services import verify_signed_qr_token
from apps.notifications.services import broadcast_realtime_event
from apps.seating.models import SeatingAllocation
from apps.students.models import Student
from .models import QRVerificationLog


class QRVerificationLogSerializer(serializers.ModelSerializer):
    ticket_number = serializers.CharField(source="hall_ticket.ticket_number", read_only=True)
    student_name = serializers.CharField(source="hall_ticket.student.full_name", read_only=True)
    registration_number = serializers.CharField(source="hall_ticket.student.registration_number", read_only=True)
    hall_id_code = serializers.CharField(source="hall.hall_id", read_only=True)
    session_code = serializers.CharField(source="exam_session.session_code", read_only=True)

    class Meta:
        model = QRVerificationLog
        fields = [
            "id", "hall_ticket", "ticket_number", "student_name", "registration_number",
            "exam_session", "session_code", "hall", "hall_id_code",
            "scanned_by", "registration_number_entered", "status", "message", "scanned_at",
        ]


class VerifyHallTicketView(APIView):
    """
    Staff/Invigilator verification endpoint supporting signed QR tokens or manual registration numbers.
    Automatically records attendance upon VALID verification when `mark_attendance=True`.
    """
    permission_classes = [IsStaffMember]

    def post(self, request):
        qr_token = (request.data.get("qr_token") or "").strip()
        reg_number = (request.data.get("registration_number") or "").strip()
        session_id = request.data.get("exam_session_id")
        hall_id = request.data.get("hall_id")
        mark_attendance = bool(request.data.get("mark_attendance", True))

        if not qr_token and not reg_number:
            return Response({"detail": "Provide qr_token or registration_number."}, status=status.HTTP_400_BAD_REQUEST)

        session = ExamSession.objects.select_related("examination").filter(id=session_id).first() if session_id else None
        institution = request.user.institution or (session.institution if session else None)

        ticket = None
        student = None

        if qr_token:
            decoded = verify_signed_qr_token(qr_token)
            if not decoded:
                if institution:
                    QRVerificationLog.objects.create(
                        institution=institution,
                        exam_session=session,
                        hall_id=hall_id,
                        scanned_by=request.user,
                        scanned_token_preview=qr_token[:80],
                        status=QRVerificationLog.VerificationStatus.INVALID,
                        message="Invalid or tampered QR signature.",
                    )
                return Response({
                    "valid": False,
                    "status": QRVerificationLog.VerificationStatus.INVALID,
                    "message": "Invalid or tampered hall ticket QR code.",
                }, status=status.HTTP_200_OK)

            ticket = HallTicket.objects.select_related("student", "student__department", "examination").filter(
                ticket_number=decoded["ticket_number"]
            ).first()
            if not ticket:
                return Response({
                    "valid": False,
                    "status": QRVerificationLog.VerificationStatus.INVALID,
                    "message": "Hall ticket record does not exist.",
                })
            student = ticket.student
            institution = ticket.institution
        else:
            stu_qs = Student.objects.select_related("department").filter(registration_number=reg_number)
            if request.user.role != RoleChoices.SUPER_ADMIN and request.user.institution_id:
                stu_qs = stu_qs.filter(institution_id=request.user.institution_id)
            student = stu_qs.first()
            if not student:
                return Response({
                    "valid": False,
                    "status": QRVerificationLog.VerificationStatus.INVALID,
                    "message": f"No student found with registration number '{reg_number}'.",
                })
            institution = student.institution
            if session:
                ticket = HallTicket.objects.filter(examination=session.examination, student=student).first()
            else:
                ticket = HallTicket.objects.filter(student=student).order_by("-issued_at").first()

        # Tenant isolation check
        if request.user.role != RoleChoices.SUPER_ADMIN and institution.id != request.user.institution_id:
            return Response({"detail": "Cross-institution verification denied."}, status=status.HTTP_403_FORBIDDEN)

        def _log_and_reply(v_status: str, message: str, valid: bool = False, extra: dict | None = None):
            QRVerificationLog.objects.create(
                institution=institution,
                hall_ticket=ticket,
                exam_session=session,
                hall_id=hall_id,
                scanned_by=request.user,
                scanned_token_preview=qr_token[:80],
                registration_number_entered=reg_number or student.registration_number,
                status=v_status,
                message=message,
            )
            payload = {
                "valid": valid,
                "status": v_status,
                "message": message,
                "student": {
                    "id": str(student.id),
                    "full_name": student.full_name,
                    "registration_number": student.registration_number,
                    "department": student.department.code,
                    "semester": student.semester_number,
                },
                "ticket_number": ticket.ticket_number if ticket else None,
            }
            if extra:
                payload.update(extra)
            return Response(payload)

        if ticket and ticket.status == HallTicket.Status.REVOKED:
            return _log_and_reply(QRVerificationLog.VerificationStatus.REVOKED, f"Hall ticket revoked: {ticket.revoked_reason}")
        if ticket and ticket.status == HallTicket.Status.EXPIRED:
            return _log_and_reply(QRVerificationLog.VerificationStatus.INVALID, "Hall ticket has expired.")
        if not student.is_eligible or student.account_status != Student.AccountStatus.ACTIVE:
            return _log_and_reply(QRVerificationLog.VerificationStatus.NOT_ELIGIBLE, "Student is not eligible for examination.")

        if session:
            if ticket and ticket.examination_id != session.examination_id:
                return _log_and_reply(QRVerificationLog.VerificationStatus.WRONG_SESSION, "Hall ticket belongs to a different examination.")
            reg = ExaminationRegistration.objects.filter(exam_session=session, student=student, is_eligible=True, is_approved=True).first()
            if not reg:
                return _log_and_reply(QRVerificationLog.VerificationStatus.WRONG_SESSION, "Student is not registered for this examination session.")

            alloc = SeatingAllocation.objects.select_related("hall", "bench", "seat").filter(
                exam_session=session, student=student, is_active=True
            ).first()
            if hall_id and alloc and str(alloc.hall_id) != str(hall_id):
                return _log_and_reply(
                    QRVerificationLog.VerificationStatus.WRONG_HALL,
                    f"Wrong hall! Student is allocated to {alloc.hall.hall_id} ({alloc.seat.seat_number}).",
                    extra={"allocated_hall": alloc.hall.hall_id, "allocated_seat": alloc.seat.seat_number},
                )

            with transaction.atomic():
                existing_att = Attendance.objects.select_for_update().filter(exam_session=session, student=student).first()
                if existing_att and existing_att.status in [Attendance.Status.PRESENT, Attendance.Status.LATE]:
                    return _log_and_reply(
                        QRVerificationLog.VerificationStatus.ALREADY_CHECKED_IN,
                        f"Already checked in at {existing_att.marked_at.strftime('%H:%M:%S')}.",
                        extra={
                            "allocated_hall": alloc.hall.hall_id if alloc else None,
                            "allocated_seat": alloc.seat.seat_number if alloc else None,
                        },
                    )
                if mark_attendance:
                    Attendance.objects.update_or_create(
                        exam_session=session,
                        student=student,
                        defaults={
                            "institution": institution,
                            "hall": alloc.hall if alloc else None,
                            "seat": alloc.seat if alloc else None,
                            "status": Attendance.Status.PRESENT,
                            "marked_via": Attendance.MarkedVia.QR if qr_token else Attendance.MarkedVia.MANUAL,
                            "marked_by": request.user,
                        },
                    )
                    broadcast_realtime_event(
                        f"inst_{institution.id}",
                        "attendance_update",
                        {"exam_session_id": str(session.id), "student_id": str(student.id), "status": "PRESENT"},
                    )

            return _log_and_reply(
                QRVerificationLog.VerificationStatus.VALID,
                "Valid hall ticket. Attendance marked as PRESENT." if mark_attendance else "Valid hall ticket.",
                valid=True,
                extra={
                    "allocated_hall": alloc.hall.hall_id if alloc else None,
                    "allocated_hall_name": alloc.hall.name if alloc else None,
                    "allocated_bench": alloc.bench.label if alloc else None,
                    "allocated_seat": alloc.seat.seat_number if alloc else None,
                },
            )

        return _log_and_reply(QRVerificationLog.VerificationStatus.VALID, "Hall ticket signature verified.", valid=True)


class PublicVerifyHallTicketView(APIView):
    """
    Authorized public verification check (returns validity status, examination code, and institution name
    without exposing sensitive student email/phone/private records).
    """
    permission_classes = [AllowAny]

    def post(self, request):
        token = (request.data.get("qr_token") or "").strip()
        ticket_number = (request.data.get("ticket_number") or "").strip()
        ticket = None
        if token:
            decoded = verify_signed_qr_token(token)
            if not decoded:
                return Response({"valid": False, "status": "INVALID", "message": "Invalid QR token signature."})
            ticket = HallTicket.objects.select_related("institution", "examination").filter(
                ticket_number=decoded["ticket_number"]
            ).first()
        elif ticket_number:
            ticket = HallTicket.objects.select_related("institution", "examination").filter(
                ticket_number=ticket_number
            ).first()
        else:
            return Response({"detail": "Provide qr_token or ticket_number."}, status=status.HTTP_400_BAD_REQUEST)

        if not ticket:
            return Response({"valid": False, "status": "INVALID", "message": "Hall ticket not found."})

        is_valid = ticket.status == HallTicket.Status.ACTIVE and ticket.student.is_eligible
        return Response({
            "valid": is_valid,
            "status": ticket.status,
            "ticket_number": ticket.ticket_number,
            "institution": ticket.institution.name,
            "examination": ticket.examination.name,
            "issued_at": ticket.issued_at,
            "message": "Authentic Active Hall Ticket" if is_valid else f"Ticket status: {ticket.status}",
        })


class QRVerificationLogViewSet(TenantScopedMixin, viewsets.ReadOnlyModelViewSet):
    queryset = QRVerificationLog.objects.select_related("hall_ticket", "hall_ticket__student", "exam_session", "hall").all()
    serializer_class = QRVerificationLogSerializer
    permission_classes = [IsStaffMember]
    filterset_fields = ["exam_session", "hall", "status"]
