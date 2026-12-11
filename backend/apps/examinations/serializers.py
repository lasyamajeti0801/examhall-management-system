from rest_framework import serializers
from .models import Examination, ExaminationRegistration, ExaminationType, ExamSession


class ExaminationTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExaminationType
        fields = ["id", "institution", "name", "code", "description", "created_at"]
        read_only_fields = ["id", "created_at"]


class ExaminationSerializer(serializers.ModelSerializer):
    exam_type_name = serializers.CharField(source="exam_type.name", read_only=True)
    academic_year_name = serializers.CharField(source="academic_year.name", read_only=True)
    semester_name = serializers.CharField(source="semester.name", read_only=True)
    sessions_count = serializers.IntegerField(source="sessions.count", read_only=True)

    class Meta:
        model = Examination
        fields = [
            "id", "institution", "exam_type", "exam_type_name", "academic_year",
            "academic_year_name", "semester", "semester_name", "name", "code",
            "start_date", "end_date", "status", "instructions", "created_by",
            "sessions_count", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_by", "created_at", "updated_at"]


class ExamSessionSerializer(serializers.ModelSerializer):
    examination_name = serializers.CharField(source="examination.name", read_only=True)
    subject_code = serializers.CharField(source="subject.code", read_only=True)
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    registered_count = serializers.IntegerField(source="registrations.count", read_only=True)
    allocated_count = serializers.SerializerMethodField()

    class Meta:
        model = ExamSession
        fields = [
            "id", "institution", "examination", "examination_name", "subject",
            "subject_code", "subject_name", "subjects", "title", "session_code",
            "exam_date", "start_time", "end_time", "duration_minutes",
            "required_capacity", "required_invigilators", "status", "is_locked",
            "registered_count", "allocated_count", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def get_allocated_count(self, obj):
        return obj.seating_allocations.filter(is_active=True).count()


class ExaminationRegistrationSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    registration_number = serializers.CharField(source="student.registration_number", read_only=True)
    department_code = serializers.CharField(source="student.department.code", read_only=True)
    subject_code = serializers.CharField(source="subject.code", read_only=True)
    session_code = serializers.CharField(source="exam_session.session_code", read_only=True)

    class Meta:
        model = ExaminationRegistration
        fields = [
            "id", "institution", "exam_session", "session_code", "student",
            "student_name", "registration_number", "department_code",
            "subject", "subject_code", "registration_type", "is_eligible", "is_approved", "created_at",
        ]
        read_only_fields = ["id", "created_at"]
