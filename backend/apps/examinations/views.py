from django.db import transaction
from django.db.models import Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.audit.services import log_audit_event
from apps.core.mixins import TenantScopedMixin
from apps.core.permissions import IsAdminOrReadOnly, IsAdminUserRole, RoleChoices
from apps.students.models import Student, StudentSubjectRegistration
from .models import Examination, ExaminationRegistration, ExaminationType, ExamSession
from .serializers import (
    ExaminationRegistrationSerializer,
    ExaminationSerializer,
    ExaminationTypeSerializer,
    ExamSessionSerializer,
)


class ExaminationTypeViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = ExaminationType.objects.all()
    serializer_class = ExaminationTypeSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["name", "code"]


class ExaminationViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = Examination.objects.select_related("exam_type", "academic_year", "semester").all()
    serializer_class = ExaminationSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["name", "code"]
    filterset_fields = ["exam_type", "academic_year", "semester", "status"]
    ordering_fields = ["start_date", "name", "status"]

    def perform_create(self, serializer):
        user = self.request.user
        kwargs = {"created_by": user}
        if user.role != RoleChoices.SUPER_ADMIN:
            kwargs["institution"] = user.institution
        serializer.save(**kwargs)

    @action(detail=True, methods=["post"], url_path="publish", permission_classes=[IsAdminUserRole])
    def publish(self, request, pk=None):
        exam = self.get_object()
        exam.status = Examination.Status.PUBLISHED
        exam.save(update_fields=["status", "updated_at"])
        exam.sessions.filter(status__in=[ExamSession.Status.DRAFT, ExamSession.Status.APPROVED]).update(
            status=ExamSession.Status.PUBLISHED
        )
        log_audit_event(
            action="EXAMINATION_PUBLISHED",
            resource_type="Examination",
            resource_id=str(exam.id),
            actor=request.user,
            request=request,
        )
        return Response(ExaminationSerializer(exam).data)

    @action(detail=True, methods=["post"], url_path="update-status", permission_classes=[IsAdminUserRole])
    def update_status(self, request, pk=None):
        exam = self.get_object()
        new_status = request.data.get("status")
        if new_status not in dict(Examination.Status.choices):
            return Response({"detail": "Invalid status."}, status=status.HTTP_400_BAD_REQUEST)
        exam.status = new_status
        exam.save(update_fields=["status", "updated_at"])
        return Response(ExaminationSerializer(exam).data)


class ExamSessionViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = ExamSession.objects.select_related("examination", "subject").prefetch_related("subjects").all()
    serializer_class = ExamSessionSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["session_code", "title", "subject__code", "subject__name", "examination__name"]
    filterset_fields = ["examination", "subject", "exam_date", "status", "is_locked"]
    ordering_fields = ["exam_date", "start_time", "session_code"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == RoleChoices.STUDENT:
            student = getattr(user, "student_profile", None)
            if student:
                return qs.filter(registrations__student=student).distinct()
            return qs.filter(status__in=[ExamSession.Status.PUBLISHED, ExamSession.Status.ONGOING, ExamSession.Status.COMPLETED])
        return qs

    @action(detail=True, methods=["post"], url_path="auto-register-students", permission_classes=[IsAdminUserRole])
    def auto_register_students(self, request, pk=None):
        """
        Automatically register eligible students enrolled in the session's subject(s)
        or specified department/semester filters.
        """
        session = self.get_object()
        subj_ids = list(session.subjects.values_list("id", flat=True))
        if session.subject_id and session.subject_id not in subj_ids:
            subj_ids.append(session.subject_id)

        created_count = 0
        with transaction.atomic():
            if subj_ids:
                regs = StudentSubjectRegistration.objects.select_related("student", "subject").filter(
                    institution=session.institution,
                    subject_id__in=subj_ids,
                    is_approved=True,
                    student__is_eligible=True,
                    student__account_status=Student.AccountStatus.ACTIVE,
                )
                for reg in regs:
                    _, created = ExaminationRegistration.objects.get_or_create(
                        exam_session=session,
                        student=reg.student,
                        defaults={
                            "institution": session.institution,
                            "subject": reg.subject,
                            "registration_type": reg.registration_type,
                            "is_eligible": True,
                            "is_approved": True,
                        },
                    )
                    if created:
                        created_count += 1
            else:
                students = Student.objects.filter(
                    institution=session.institution,
                    is_eligible=True,
                    account_status=Student.AccountStatus.ACTIVE,
                )
                for stu in students:
                    _, created = ExaminationRegistration.objects.get_or_create(
                        exam_session=session,
                        student=stu,
                        defaults={"institution": session.institution, "is_eligible": True, "is_approved": True},
                    )
                    if created:
                        created_count += 1

            session.required_capacity = session.registrations.filter(is_eligible=True, is_approved=True).count()
            session.save(update_fields=["required_capacity", "updated_at"])

        return Response({"registered_added": created_count, "total_registered": session.required_capacity})

    @action(detail=True, methods=["post"], url_path="validate-conflicts", permission_classes=[IsAdminUserRole])
    def validate_conflicts(self, request, pk=None):
        """Check overlapping student exams or capacity issues for this session."""
        session = self.get_object()
        student_ids = list(session.registrations.values_list("student_id", flat=True))
        overlapping_sessions = ExamSession.objects.filter(
            institution=session.institution,
            exam_date=session.exam_date,
        ).exclude(id=session.id).exclude(status=ExamSession.Status.CANCELLED).filter(
            Q(start_time__lt=session.end_time) & Q(end_time__gt=session.start_time)
        )
        conflicts = []
        for other in overlapping_sessions:
            shared = ExaminationRegistration.objects.filter(
                exam_session=other, student_id__in=student_ids
            ).count()
            if shared > 0:
                conflicts.append({
                    "session_id": str(other.id),
                    "session_code": other.session_code,
                    "shared_students": shared,
                })
        return Response({"has_conflicts": len(conflicts) > 0, "conflicts": conflicts})


class ExaminationRegistrationViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = ExaminationRegistration.objects.select_related("exam_session", "student", "student__department", "subject").all()
    serializer_class = ExaminationRegistrationSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["student__registration_number", "student__full_name", "exam_session__session_code"]
    filterset_fields = ["exam_session", "student", "subject", "is_eligible", "is_approved", "registration_type"]
