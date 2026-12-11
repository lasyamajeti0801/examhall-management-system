from rest_framework import serializers
from .models import AcademicYear, Branch, Course, Department, Section, Semester, Subject


class AcademicYearSerializer(serializers.ModelSerializer):
    class Meta:
        model = AcademicYear
        fields = ["id", "institution", "name", "start_date", "end_date", "is_current", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]


class DepartmentSerializer(serializers.ModelSerializer):
    campus_name = serializers.CharField(source="campus.name", read_only=True)
    students_count = serializers.IntegerField(source="students.count", read_only=True)
    faculty_count = serializers.IntegerField(source="faculty_members.count", read_only=True)

    class Meta:
        model = Department
        fields = [
            "id", "institution", "campus", "campus_name", "name", "code",
            "hod_name", "hod_email", "students_count", "faculty_count", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class CourseSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = Course
        fields = ["id", "institution", "department", "department_name", "name", "code", "duration_years", "created_at"]
        read_only_fields = ["id", "created_at"]


class BranchSerializer(serializers.ModelSerializer):
    course_name = serializers.CharField(source="course.name", read_only=True)

    class Meta:
        model = Branch
        fields = ["id", "institution", "course", "course_name", "name", "code", "created_at"]
        read_only_fields = ["id", "created_at"]


class SemesterSerializer(serializers.ModelSerializer):
    academic_year_name = serializers.CharField(source="academic_year.name", read_only=True)

    class Meta:
        model = Semester
        fields = [
            "id", "institution", "academic_year", "academic_year_name",
            "number", "name", "start_date", "end_date", "is_current", "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class SectionSerializer(serializers.ModelSerializer):
    branch_name = serializers.CharField(source="branch.name", read_only=True)
    semester_name = serializers.CharField(source="semester.name", read_only=True)

    class Meta:
        model = Section
        fields = ["id", "institution", "branch", "branch_name", "semester", "semester_name", "name", "created_at"]
        read_only_fields = ["id", "created_at"]


class SubjectSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    department_code = serializers.CharField(source="department.code", read_only=True)

    class Meta:
        model = Subject
        fields = [
            "id", "institution", "department", "department_name", "department_code",
            "code", "name", "semester_number", "credits", "exam_duration_minutes",
            "is_practical", "max_marks", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
