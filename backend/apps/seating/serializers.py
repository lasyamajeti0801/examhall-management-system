from rest_framework import serializers
from .models import AllocationRun, AllocationVersion, SeatingAllocation


class AllocationRunSerializer(serializers.ModelSerializer):
    session_code = serializers.CharField(source="exam_session.session_code", read_only=True)
    triggered_by_name = serializers.CharField(source="triggered_by.full_name", read_only=True)

    class Meta:
        model = AllocationRun
        fields = [
            "id", "institution", "exam_session", "session_code", "strategy", "status", "solver_status",
            "total_students", "allocated_count", "unallocated_count", "halls_utilized",
            "total_available_seats", "vacant_seats", "utilization_percentage",
            "same_subject_adjacency_violations", "constraint_violations", "objective_score",
            "execution_time_ms", "random_seed", "diagnostics_json", "triggered_by",
            "triggered_by_name", "created_at",
        ]


class AllocationVersionSerializer(serializers.ModelSerializer):
    session_code = serializers.CharField(source="exam_session.session_code", read_only=True)

    class Meta:
        model = AllocationVersion
        fields = [
            "id", "institution", "exam_session", "session_code", "allocation_run",
            "version_number", "label", "is_active", "is_published",
            "is_emergency_version", "emergency_reason", "approved_by", "approved_at", "created_at",
        ]


class SeatingAllocationSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    registration_number = serializers.CharField(source="student.registration_number", read_only=True)
    department_code = serializers.CharField(source="student.department.code", read_only=True)
    department_name = serializers.CharField(source="student.department.name", read_only=True)
    section_name = serializers.CharField(source="student.section_name", read_only=True)
    requires_accessible_seat = serializers.BooleanField(source="student.requires_accessible_seat", read_only=True)
    hall_id_code = serializers.CharField(source="hall.hall_id", read_only=True)
    hall_name = serializers.CharField(source="hall.name", read_only=True)
    room_number = serializers.CharField(source="hall.room_number", read_only=True)
    bench_label = serializers.CharField(source="bench.label", read_only=True)
    seat_number = serializers.CharField(source="seat.seat_number", read_only=True)
    seat_label = serializers.CharField(source="seat.label", read_only=True)
    seat_type = serializers.CharField(source="seat.seat_type", read_only=True)
    row_index = serializers.IntegerField(source="seat.row_index", read_only=True)
    col_index = serializers.IntegerField(source="seat.col_index", read_only=True)
    position_in_bench = serializers.IntegerField(source="seat.position_in_bench", read_only=True)
    subject_code = serializers.CharField(source="subject.code", read_only=True)

    class Meta:
        model = SeatingAllocation
        fields = [
            "id", "institution", "exam_session", "allocation_version", "student",
            "student_name", "registration_number", "department_code", "department_name",
            "section_name", "requires_accessible_seat", "hall", "hall_id_code", "hall_name",
            "room_number", "bench", "bench_label", "seat", "seat_number", "seat_label",
            "seat_type", "row_index", "col_index", "position_in_bench", "subject",
            "subject_code", "is_active", "is_manual_override", "override_reason", "created_at",
        ]
