import base64
from django.http import HttpResponse
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.audit.services import log_audit_event
from apps.core.mixins import TenantScopedMixin
from apps.core.permissions import IsAdminUserRole, RoleChoices
from apps.examinations.models import Examination
from .models import HallTicket
from .services import issue_hall_tickets_for_examination, render_hall_tickets_pdf, render_qr_png_bytes


class HallTicketSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    registration_number = serializers.CharField(source="student.registration_number", read_only=True)
    department_code = serializers.CharField(source="student.department.code", read_only=True)
    semester_number = serializers.IntegerField(source="student.semester_number", read_only=True)
    examination_name = serializers.CharField(source="examination.name", read_only=True)
    examination_code = serializers.CharField(source="examination.code", read_only=True)
    institution_name = serializers.CharField(source="institution.name", read_only=True)
    qr_image_base64 = serializers.SerializerMethodField()

    class Meta:
        model = HallTicket
        fields = [
            "id", "institution", "institution_name", "examination", "examination_name",
            "examination_code", "student", "student_name", "registration_number",
            "department_code", "semester_number", "ticket_number", "qr_token",
            "qr_image_base64", "status", "issued_at", "revoked_reason", "pdf_generated_at",
        ]

    def get_qr_image_base64(self, obj):
        png = render_qr_png_bytes(obj.qr_token)
        return "data:image/png;base64," + base64.b64encode(png).decode("ascii")


class HallTicketViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = HallTicket.objects.select_related("institution", "examination", "student", "student__department").all()
    serializer_class = HallTicketSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["ticket_number", "student__registration_number", "student__full_name", "examination__code"]
    filterset_fields = ["examination", "student", "status"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == RoleChoices.STUDENT:
            student = getattr(user, "student_profile", None)
            if not student:
                return qs.none()
            return qs.filter(student=student)
        return qs

    @action(detail=False, methods=["post"], url_path="generate-bulk", permission_classes=[IsAdminUserRole])
    def generate_bulk(self, request):
        exam_id = request.data.get("examination_id")
        exam = Examination.objects.filter(id=exam_id).first()
        if not exam:
            return Response({"detail": "Examination not found."}, status=status.HTTP_404_NOT_FOUND)
        student_ids = request.data.get("student_ids")
        res = issue_hall_tickets_for_examination(exam, student_ids=student_ids)
        log_audit_event(
            action="HALL_TICKETS_GENERATED",
            resource_type="Examination",
            resource_id=str(exam.id),
            actor=request.user,
            details=res,
            request=request,
        )
        return Response(res)

    @action(detail=True, methods=["get"], url_path="download-pdf")
    def download_pdf(self, request, pk=None):
        ticket = self.get_object()
        if ticket.status != HallTicket.Status.ACTIVE:
            return Response({"detail": f"Hall ticket is {ticket.status}."}, status=status.HTTP_400_BAD_REQUEST)
        pdf_bytes = render_hall_tickets_pdf([ticket])
        resp = HttpResponse(pdf_bytes, content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="{ticket.ticket_number}.pdf"'
        return resp

    @action(detail=False, methods=["get"], url_path="bulk-pdf", permission_classes=[IsAdminUserRole])
    def bulk_pdf(self, request):
        exam_id = request.query_params.get("examination")
        qs = self.get_queryset().filter(status=HallTicket.Status.ACTIVE)
        if exam_id:
            qs = qs.filter(examination_id=exam_id)
        tickets = list(qs[:100])
        if not tickets:
            return Response({"detail": "No active hall tickets found."}, status=status.HTTP_404_NOT_FOUND)
        pdf_bytes = render_hall_tickets_pdf(tickets)
        resp = HttpResponse(pdf_bytes, content_type="application/pdf")
        resp["Content-Disposition"] = 'attachment; filename="hall_tickets_bulk.pdf"'
        return resp

    @action(detail=True, methods=["post"], url_path="revoke", permission_classes=[IsAdminUserRole])
    def revoke(self, request, pk=None):
        ticket = self.get_object()
        ticket.status = HallTicket.Status.REVOKED
        ticket.revoked_reason = request.data.get("reason", "Revoked by administrator")
        ticket.save(update_fields=["status", "revoked_reason", "updated_at"])
        return Response(HallTicketSerializer(ticket).data)
