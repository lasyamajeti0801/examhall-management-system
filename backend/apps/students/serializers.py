from rest_framework import serializers
from .models import Student, StudentSubjectRegistration


class StudentSubjectRegistrationSerializer(serializers.ModelSerializer):
    subject_code = serializers.CharField(source="subject.code", read_only=True)
    subject_name = serializers.CharField(source="subject.name", read_only=True)

    class Meta:
        model = StudentSubjectRegistration
        fields = [
            "id", "institution", "student", "subject", "subject_code", "subject_name",
            "semester_number", "registration_type", "is_approved", "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class StudentSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    department_code = serializers.CharField(source="department.code", read_only=True)
    campus_name = serializers.CharField(source="campus.name", read_only=True)
    course_name = serializers.CharField(source="course.name", read_only=True)
    branch_name = serializers.CharField(source="branch.name", read_only=True)
    registered_subjects = StudentSubjectRegistrationSerializer(source="subject_registrations", many=True, read_only=True)

    class Meta:
        model = Student
        fields = [
            "id", "institution", "campus", "campus_name", "user",
            "student_id", "registration_number", "roll_number", "full_name", "photo",
            "department", "department_name", "department_code", "course", "course_name",
            "branch", "branch_name", "academic_year", "year_of_study", "semester",
            "semester_number", "section", "section_name", "email", "phone",
            "is_eligible", "eligibility_remarks", "requires_accessible_seat",
            "accessibility_needs", "account_status", "registered_subjects",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
