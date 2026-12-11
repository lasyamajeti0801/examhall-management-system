from rest_framework import serializers
from .models import InvigilatorAssignment


class InvigilatorAssignmentSerializer(serializers.ModelSerializer):
    faculty_name = serializers.CharField(source="faculty.full_name", read_only=True)
    faculty_code = serializers.CharField(source="faculty.faculty_id", read_only=True)
    department_code = serializers.CharField(source="faculty.department.code", read_only=True)
    hall_id_code = serializers.CharField(source="hall.hall_id", read_only=True)
    hall_name = serializers.CharField(source="hall.name", read_only=True)
    room_number = serializers.CharField(source="hall.room_number", read_only=True)
    session_code = serializers.CharField(source="exam_session.session_code", read_only=True)
    exam_date = serializers.DateField(source="exam_session.exam_date", read_only=True)
    start_time = serializers.TimeField(source="exam_session.start_time", read_only=True)
    end_time = serializers.TimeField(source="exam_session.end_time", read_only=True)
    subject_name = serializers.CharField(source="exam_session.subject.name", read_only=True)

    class Meta:
        model = InvigilatorAssignment
        fields = [
            "id", "institution", "exam_session", "session_code", "exam_date",
            "start_time", "end_time", "subject_name", "hall", "hall_id_code",
            "hall_name", "room_number", "faculty", "faculty_name", "faculty_code",
            "department_code", "role", "status", "accepted_at", "is_substitute",
            "replaced_faculty", "notes", "created_at",
        ]
        read_only_fields = ["id", "created_at"]
