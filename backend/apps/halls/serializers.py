from rest_framework import serializers
from .models import Bench, Building, ExaminationHall, HallAvailability, HallLayout, Seat


class BuildingSerializer(serializers.ModelSerializer):
    campus_name = serializers.CharField(source="campus.name", read_only=True)

    class Meta:
        model = Building
        fields = ["id", "institution", "campus", "campus_name", "name", "code", "floors_count", "created_at"]
        read_only_fields = ["id", "created_at"]


class HallLayoutSerializer(serializers.ModelSerializer):
    class Meta:
        model = HallLayout
        fields = [
            "id", "institution", "name", "description", "rows", "columns",
            "benches_count", "seats_per_bench", "layout_json", "is_template", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class SeatSerializer(serializers.ModelSerializer):
    bench_label = serializers.CharField(source="bench.label", read_only=True)

    class Meta:
        model = Seat
        fields = [
            "id", "hall", "bench", "bench_label", "seat_number", "row_index",
            "col_index", "position_in_bench", "label", "seat_type", "status", "is_aisle_adjacent",
        ]
        read_only_fields = ["id"]


class BenchSerializer(serializers.ModelSerializer):
    seats = SeatSerializer(many=True, read_only=True)

    class Meta:
        model = Bench
        fields = ["id", "hall", "bench_number", "row_index", "col_index", "label", "capacity", "seats"]


class ExaminationHallSerializer(serializers.ModelSerializer):
    building_name = serializers.CharField(source="building.name", read_only=True)
    building_code = serializers.CharField(source="building.code", read_only=True)
    campus_name = serializers.CharField(source="campus.name", read_only=True)

    class Meta:
        model = ExaminationHall
        fields = [
            "id", "institution", "campus", "campus_name", "building", "building_name",
            "building_code", "active_layout", "hall_id", "name", "room_number", "floor",
            "rows", "columns", "benches_count", "seats_per_bench", "max_capacity",
            "available_capacity", "accessible_seats_count", "status", "facilities_json",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "max_capacity", "available_capacity", "accessible_seats_count", "created_at", "updated_at"]


class HallAvailabilitySerializer(serializers.ModelSerializer):
    hall_name = serializers.CharField(source="hall.name", read_only=True)

    class Meta:
        model = HallAvailability
        fields = ["id", "institution", "hall", "hall_name", "date", "start_time", "end_time", "is_available", "reason"]
