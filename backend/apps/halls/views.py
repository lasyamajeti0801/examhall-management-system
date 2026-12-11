from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.mixins import TenantScopedMixin
from apps.core.permissions import IsAdminOrReadOnly, IsAdminUserRole
from .models import Bench, Building, ExaminationHall, HallAvailability, HallLayout, Seat
from .serializers import (
    BenchSerializer,
    BuildingSerializer,
    ExaminationHallSerializer,
    HallAvailabilitySerializer,
    HallLayoutSerializer,
    SeatSerializer,
)
from .services import generate_hall_benches_and_seats


class BuildingViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = Building.objects.select_related("campus").all()
    serializer_class = BuildingSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["name", "code"]
    filterset_fields = ["campus"]


class HallLayoutViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = HallLayout.objects.all()
    serializer_class = HallLayoutSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["name", "description"]
    filterset_fields = ["is_template"]


class ExaminationHallViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = ExaminationHall.objects.select_related("campus", "building", "active_layout").all()
    serializer_class = ExaminationHallSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["hall_id", "name", "room_number", "building__name", "building__code"]
    filterset_fields = ["campus", "building", "status"]
    ordering_fields = ["hall_id", "name", "available_capacity", "max_capacity"]

    def perform_create(self, serializer):
        super().perform_create(serializer)
        generate_hall_benches_and_seats(serializer.instance, serializer.instance.active_layout)

    @action(detail=True, methods=["get"], url_path="layout-detail")
    def layout_detail(self, request, pk=None):
        hall = self.get_object()
        benches = hall.benches.prefetch_related("seats").all()
        return Response({
            "hall": ExaminationHallSerializer(hall).data,
            "benches": BenchSerializer(benches, many=True).data,
        })

    @action(detail=True, methods=["post"], url_path="regenerate-seats", permission_classes=[IsAdminUserRole])
    def regenerate_seats(self, request, pk=None):
        hall = self.get_object()
        rows = request.data.get("rows")
        columns = request.data.get("columns")
        spb = request.data.get("seats_per_bench")
        if rows:
            hall.rows = int(rows)
        if columns:
            hall.columns = int(columns)
        if spb:
            hall.seats_per_bench = int(spb)
        hall.save()

        layout = hall.active_layout
        layout_json = request.data.get("layout_json")
        if layout_json is not None:
            if not layout:
                layout = HallLayout.objects.create(
                    institution=hall.institution,
                    name=f"{hall.hall_id} Custom Layout",
                    rows=hall.rows,
                    columns=hall.columns,
                    seats_per_bench=hall.seats_per_bench,
                    benches_count=hall.rows * hall.columns,
                    layout_json=layout_json,
                    is_template=False,
                )
                hall.active_layout = layout
                hall.save(update_fields=["active_layout"])
            else:
                layout.rows = hall.rows
                layout.columns = hall.columns
                layout.seats_per_bench = hall.seats_per_bench
                layout.layout_json = layout_json
                layout.save()

        generate_hall_benches_and_seats(hall, layout)
        benches = hall.benches.prefetch_related("seats").all()
        return Response({
            "hall": ExaminationHallSerializer(hall).data,
            "benches": BenchSerializer(benches, many=True).data,
        })

    @action(detail=True, methods=["patch"], url_path="update-seat", permission_classes=[IsAdminUserRole])
    def update_seat(self, request, pk=None):
        hall = self.get_object()
        seat_id = request.data.get("seat_id")
        seat = Seat.objects.filter(id=seat_id, hall=hall).first()
        if not seat:
            return Response({"detail": "Seat not found in this hall."}, status=status.HTTP_404_NOT_FOUND)
        if "status" in request.data:
            seat.status = request.data["status"]
        if "seat_type" in request.data:
            seat.seat_type = request.data["seat_type"]
        seat.save()
        hall.refresh_capacity_counts()
        return Response({"seat": SeatSerializer(seat).data, "hall": ExaminationHallSerializer(hall).data})


class HallAvailabilityViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = HallAvailability.objects.select_related("hall").all()
    serializer_class = HallAvailabilitySerializer
    permission_classes = [IsAdminOrReadOnly]
    filterset_fields = ["hall", "date", "is_available"]
