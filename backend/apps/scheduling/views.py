import datetime
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.models import Subject
from apps.audit.services import log_audit_event
from apps.core.permissions import IsAdminUserRole, RoleChoices
from apps.examinations.models import Examination
from apps.examinations.serializers import ExamSessionSerializer
from .services import generate_conflict_free_timetable


class GenerateTimetableView(APIView):
    permission_classes = [IsAdminUserRole]

    def post(self, request):
        exam_id = request.data.get("examination_id")
        exam = Examination.objects.filter(id=exam_id).first()
        if not exam:
            return Response({"detail": "Examination not found."}, status=status.HTTP_404_NOT_FOUND)
        if request.user.role != RoleChoices.SUPER_ADMIN and exam.institution_id != request.user.institution_id:
            return Response({"detail": "Cross-institution access denied."}, status=status.HTTP_403_FORBIDDEN)

        subject_ids = request.data.get("subject_ids") or list(
            Subject.objects.filter(institution=exam.institution).values_list("id", flat=True)
        )
        start_str = request.data.get("start_date") or str(exam.start_date)
        end_str = request.data.get("end_date") or str(exam.end_date)
        start_date = datetime.date.fromisoformat(start_str)
        end_date = datetime.date.fromisoformat(end_str)

        raw_slots = request.data.get("time_slots") or [
            {"start": "09:30", "end": "12:30"},
            {"start": "14:00", "end": "17:00"},
        ]
        time_slots = [
            (datetime.time.fromisoformat(s["start"]), datetime.time.fromisoformat(s["end"]))
            for s in raw_slots
        ]
        blocked_dates = [datetime.date.fromisoformat(d) for d in request.data.get("blocked_dates", [])]
        req_inv = int(request.data.get("required_invigilators", 2))

        result = generate_conflict_free_timetable(
            examination=exam,
            subject_ids=subject_ids,
            start_date=start_date,
            end_date=end_date,
            time_slots=time_slots,
            blocked_dates=blocked_dates,
            required_invigilators=req_inv,
        )
        if not result["success"]:
            return Response(result, status=status.HTTP_400_BAD_REQUEST)

        log_audit_event(
            action="TIMETABLE_GENERATED",
            resource_type="Examination",
            resource_id=str(exam.id),
            actor=request.user,
            institution=exam.institution,
            details={"sessions_created": result["sessions_created"], "slots_used": result["slots_used"]},
            request=request,
        )
        return Response({
            "success": True,
            "slots_used": result["slots_used"],
            "available_slots": result["available_slots"],
            "conflict_edges": result["conflict_edges"],
            "sessions_created": result["sessions_created"],
            "sessions": ExamSessionSerializer(result["sessions"], many=True).data,
        })
