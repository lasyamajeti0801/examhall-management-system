from rest_framework import serializers
from .models import Faculty, FacultyAvailability, FacultyLeave


class FacultySerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    department_code = serializers.CharField(source="department.code", read_only=True)
    campus_name = serializers.CharField(source="campus.name", read_only=True)
    assigned_duties_count = serializers.IntegerField(source="invigilation_assignments.count", read_only=True)

    class Meta:
        model = Faculty
        fields = [
            "id", "institution", "campus", "campus_name", "user", "faculty_id",
            "full_name", "department", "department_name", "department_code",
            "designation", "email", "phone", "is_available",
            "max_daily_workload", "max_weekly_workload", "preferred_building_code",
            "assigned_duties_count", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class FacultyAvailabilitySerializer(serializers.ModelSerializer):
    faculty_name = serializers.CharField(source="faculty.full_name", read_only=True)

    class Meta:
        model = FacultyAvailability
        fields = [
            "id", "institution", "faculty", "faculty_name", "date",
            "start_time", "end_time", "is_available", "notes", "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class FacultyLeaveSerializer(serializers.ModelSerializer):
    faculty_name = serializers.CharField(source="faculty.full_name", read_only=True)

    class Meta:
        model = FacultyLeave
        fields = [
            "id", "institution", "faculty", "faculty_name", "start_date",
            "end_date", "reason", "status", "approved_by", "created_at",
        ]
        read_only_fields = ["id", "approved_by", "created_at"]
