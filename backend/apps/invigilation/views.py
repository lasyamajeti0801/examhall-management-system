import io
from django.http import HttpResponse
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.audit.services import log_audit_event
from apps.core.mixins import TenantScopedMixin
from apps.core.permissions import IsAdminUserRole, IsStaffMember, RoleChoices
from apps.examinations.models import ExamSession
from apps.faculty.models import Faculty
from .models import InvigilatorAssignment
from .serializers import InvigilatorAssignmentSerializer
from .services import auto_assign_invigilators


class InvigilatorAssignmentViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = InvigilatorAssignment.objects.select_related(
        "exam_session", "exam_session__subject", "hall", "faculty", "faculty__department"
    ).all()
    serializer_class = InvigilatorAssignmentSerializer
    permission_classes = [IsStaffMember]
    search_fields = ["faculty__full_name", "faculty__faculty_id", "hall__hall_id", "exam_session__session_code"]
    filterset_fields = ["exam_session", "hall", "faculty", "status", "role"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == RoleChoices.INVIGILATOR:
            fac = getattr(user, "faculty_profile", None)
            if fac:
                return qs.filter(faculty=fac)
            return qs.none()
        return qs

    @action(detail=False, methods=["post"], url_path="auto-assign", permission_classes=[IsAdminUserRole])
    def auto_assign(self, request):
        session_id = request.data.get("exam_session_id")
        session = ExamSession.objects.filter(id=session_id).first()
        if not session:
            return Response({"detail": "ExamSession not found."}, status=status.HTTP_404_NOT_FOUND)
        prefer_cross = bool(request.data.get("prefer_cross_dept", True))
        res = auto_assign_invigilators(session, prefer_cross_dept=prefer_cross)
        if not res.get("success"):
            return Response(res, status=status.HTTP_400_BAD_REQUEST)
        log_audit_event(
            action="INVIGILATORS_AUTO_ASSIGNED",
            resource_type="ExamSession",
            resource_id=str(session.id),
            actor=request.user,
            details=res,
            request=request,
        )
        return Response(res)

    @action(detail=True, methods=["post"], url_path="accept")
    def accept_duty(self, request, pk=None):
        assignment = self.get_object()
        assignment.status = InvigilatorAssignment.Status.ACCEPTED
        assignment.accepted_at = timezone.now()
        assignment.save(update_fields=["status", "accepted_at", "updated_at"])
        return Response(InvigilatorAssignmentSerializer(assignment).data)

    @action(detail=True, methods=["post"], url_path="substitute", permission_classes=[IsAdminUserRole])
    def substitute(self, request, pk=None):
        assignment = self.get_object()
        new_fac_id = request.data.get("faculty_id")
        new_fac = Faculty.objects.filter(id=new_fac_id, institution=assignment.institution).first()
        if not new_fac:
            return Response({"detail": "Substitute faculty not found."}, status=status.HTTP_404_NOT_FOUND)
        old_fac = assignment.faculty
        assignment.status = InvigilatorAssignment.Status.REPLACED
        assignment.save(update_fields=["status", "updated_at"])
        replacement = InvigilatorAssignment.objects.create(
            institution=assignment.institution,
            exam_session=assignment.exam_session,
            hall=assignment.hall,
            faculty=new_fac,
            role=assignment.role,
            status=InvigilatorAssignment.Status.ASSIGNED,
            is_substitute=True,
            replaced_faculty=old_fac,
            notes=request.data.get("reason", "Substitute assigned"),
        )
        return Response(InvigilatorAssignmentSerializer(replacement).data)

    @action(detail=False, methods=["get"], url_path="export-pdf")
    def export_pdf(self, request):
        qs = self.filter_queryset(self.get_queryset())[:500]
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=landscape(A4))
        styles = getSampleStyleSheet()
        elements = [Paragraph("ExamSphere - Invigilator Duty Roster", styles["Title"]), Spacer(1, 12)]
        data = [["Date", "Time", "Session", "Hall", "Faculty ID", "Faculty Name", "Dept", "Role", "Status"]]
        for a in qs:
            data.append([
                str(a.exam_session.exam_date),
                f"{a.exam_session.start_time.strftime('%H:%M')}-{a.exam_session.end_time.strftime('%H:%M')}",
                a.exam_session.session_code,
                a.hall.hall_id,
                a.faculty.faculty_id,
                a.faculty.full_name,
                a.faculty.department.code,
                a.role,
                a.status,
            ])
        tbl = Table(data, repeatRows=1)
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(tbl)
        doc.build(elements)
        buf.seek(0)
        resp = HttpResponse(buf.read(), content_type="application/pdf")
        resp["Content-Disposition"] = 'attachment; filename="invigilation_roster.pdf"'
        return resp
