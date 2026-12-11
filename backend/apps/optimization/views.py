from rest_framework import status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import log_audit_event
from apps.core.mixins import TenantScopedMixin
from apps.core.permissions import IsAdminUserRole, RoleChoices
from apps.examinations.models import ExamSession
from apps.seating.serializers import AllocationRunSerializer
from .emergency import perform_emergency_reallocation
from .engine import compare_strategies_for_session, execute_seating_allocation
from .models import OptimizationConfiguration
from .serializers import OptimizationConfigurationSerializer


class OptimizationConfigurationViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = OptimizationConfiguration.objects.all()
    serializer_class = OptimizationConfigurationSerializer
    permission_classes = [IsAdminUserRole]


class RunSeatingAllocationView(APIView):
    permission_classes = [IsAdminUserRole]

    def post(self, request):
        session_id = request.data.get("exam_session_id")
        session = ExamSession.objects.filter(id=session_id).first()
        if not session:
            return Response({"detail": "ExamSession not found."}, status=status.HTTP_404_NOT_FOUND)
        if request.user.role != RoleChoices.SUPER_ADMIN and session.institution_id != request.user.institution_id:
            return Response({"detail": "Cross-institution access denied."}, status=status.HTTP_403_FORBIDDEN)

        strategy = request.data.get("strategy", "ortools_cpsat")
        weights = request.data.get("weights") or {
            "same_subject": int(request.data.get("weight_same_subject_adj", 100)),
            "same_dept": int(request.data.get("weight_same_dept_adj", 25)),
            "same_section": int(request.data.get("weight_same_section_adj", 40)),
        }
        max_time_sec = float(request.data.get("max_time_seconds", 15.0))
        seed = int(request.data.get("random_seed", 42))
        force_overwrite = bool(request.data.get("force_overwrite", False))

        try:
            run = execute_seating_allocation(
                session=session,
                strategy=strategy,
                weights=weights,
                max_time_sec=max_time_sec,
                seed=seed,
                user=request.user,
                force_overwrite=force_overwrite,
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)

        log_audit_event(
            action="SEATING_OPTIMIZATION_RUN",
            resource_type="AllocationRun",
            resource_id=str(run.id),
            actor=request.user,
            institution=session.institution,
            details={"strategy": strategy, "status": run.status, "allocated": run.allocated_count},
            request=request,
        )
        return Response(AllocationRunSerializer(run).data, status=status.HTTP_200_OK)


class CompareAlgorithmsView(APIView):
    permission_classes = [IsAdminUserRole]

    def post(self, request):
        session_id = request.data.get("exam_session_id")
        session = ExamSession.objects.filter(id=session_id).first()
        if not session:
            return Response({"detail": "ExamSession not found."}, status=status.HTTP_404_NOT_FOUND)
        if request.user.role != RoleChoices.SUPER_ADMIN and session.institution_id != request.user.institution_id:
            return Response({"detail": "Cross-institution access denied."}, status=status.HTTP_403_FORBIDDEN)

        seed = int(request.data.get("random_seed", 42))
        max_time = float(request.data.get("max_time_seconds", 10.0))
        comparison = compare_strategies_for_session(session, seed=seed, max_time_sec=max_time)
        return Response({"exam_session": str(session.id), "session_code": session.session_code, "results": comparison})


class EmergencyReallocateView(APIView):
    permission_classes = [IsAdminUserRole]

    def post(self, request):
        session_id = request.data.get("exam_session_id")
        hall_id = request.data.get("unavailable_hall_id")
        reason = (request.data.get("reason") or "").strip()
        auto_approve = bool(request.data.get("auto_approve", False))
        if not session_id or not hall_id or not reason:
            return Response(
                {"detail": "exam_session_id, unavailable_hall_id, and reason are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        session = ExamSession.objects.filter(id=session_id).first()
        if not session:
            return Response({"detail": "ExamSession not found."}, status=status.HTTP_404_NOT_FOUND)
        if request.user.role != RoleChoices.SUPER_ADMIN and session.institution_id != request.user.institution_id:
            return Response({"detail": "Cross-institution access denied."}, status=status.HTTP_403_FORBIDDEN)

        result = perform_emergency_reallocation(
            session=session,
            unavailable_hall_id=hall_id,
            reason=reason,
            user=request.user,
            auto_approve=auto_approve,
        )
        if not result.get("success"):
            return Response(result, status=status.HTTP_400_BAD_REQUEST)

        log_audit_event(
            action="EMERGENCY_HALL_REALLOCATION",
            resource_type="ExamSession",
            resource_id=str(session.id),
            actor=request.user,
            institution=session.institution,
            details=result,
            request=request,
        )
        return Response(result)
