from django.db import models
from apps.core.models import TimeStampedModel


class Building(TimeStampedModel):
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="buildings")
    campus = models.ForeignKey("institutions.Campus", on_delete=models.CASCADE, related_name="buildings")
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=50)
    floors_count = models.PositiveSmallIntegerField(default=3)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["campus", "code"], name="uniq_building_code_per_campus"),
        ]

    def __str__(self):
        return f"{self.code} - {self.name}"


class HallLayout(TimeStampedModel):
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="hall_layouts")
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    rows = models.PositiveSmallIntegerField(default=5)
    columns = models.PositiveSmallIntegerField(default=6)
    benches_count = models.PositiveIntegerField(default=30)
    seats_per_bench = models.PositiveSmallIntegerField(default=2)
    layout_json = models.JSONField(default=dict, blank=True)
    is_template = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class ExaminationHall(TimeStampedModel):
    class HallStatus(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        MAINTENANCE = "MAINTENANCE", "Maintenance"
        INACTIVE = "INACTIVE", "Inactive"

    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="halls")
    campus = models.ForeignKey("institutions.Campus", on_delete=models.CASCADE, related_name="halls")
    building = models.ForeignKey(Building, on_delete=models.CASCADE, related_name="halls")
    active_layout = models.ForeignKey(HallLayout, on_delete=models.SET_NULL, null=True, blank=True, related_name="halls")

    hall_id = models.CharField(max_length=64, db_index=True)
    name = models.CharField(max_length=255)
    room_number = models.CharField(max_length=64)
    floor = models.CharField(max_length=32, default="Ground")
    rows = models.PositiveSmallIntegerField(default=5)
    columns = models.PositiveSmallIntegerField(default=6)
    benches_count = models.PositiveIntegerField(default=30)
    seats_per_bench = models.PositiveSmallIntegerField(default=2)
    max_capacity = models.PositiveIntegerField(default=60)
    available_capacity = models.PositiveIntegerField(default=60)
    accessible_seats_count = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=HallStatus.choices, default=HallStatus.ACTIVE, db_index=True)
    facilities_json = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["building", "room_number", "name"]
        constraints = [
            models.UniqueConstraint(fields=["institution", "hall_id"], name="uniq_hall_id_per_inst"),
        ]

    def __str__(self):
        return f"{self.hall_id} ({self.name})"

    def refresh_capacity_counts(self):
        seats = self.seats.filter(is_deleted=False)
        total = seats.count()
        avail = seats.filter(status__in=[Seat.SeatStatus.AVAILABLE, Seat.SeatStatus.RESERVED]).count()
        accessible = seats.filter(
            seat_type=Seat.SeatType.ACCESSIBLE,
            status__in=[Seat.SeatStatus.AVAILABLE, Seat.SeatStatus.RESERVED],
        ).count()
        self.max_capacity = total
        self.available_capacity = avail
        self.accessible_seats_count = accessible
        self.save(update_fields=["max_capacity", "available_capacity", "accessible_seats_count", "updated_at"])


class Bench(TimeStampedModel):
    hall = models.ForeignKey(ExaminationHall, on_delete=models.CASCADE, related_name="benches")
    bench_number = models.PositiveIntegerField()
    row_index = models.PositiveSmallIntegerField()
    col_index = models.PositiveSmallIntegerField()
    label = models.CharField(max_length=32)
    capacity = models.PositiveSmallIntegerField(default=2)

    class Meta:
        ordering = ["row_index", "col_index", "bench_number"]
        constraints = [
            models.UniqueConstraint(fields=["hall", "bench_number"], name="uniq_bench_per_hall"),
        ]

    def __str__(self):
        return f"{self.hall.hall_id} - {self.label}"


class Seat(TimeStampedModel):
    class SeatType(models.TextChoices):
        REGULAR = "REGULAR", "Regular"
        ACCESSIBLE = "ACCESSIBLE", "Accessible"
        RESERVED = "RESERVED", "Reserved"

    class SeatStatus(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        BLOCKED = "BLOCKED", "Blocked"
        DAMAGED = "DAMAGED", "Damaged"
        RESERVED = "RESERVED", "Reserved"
        INACTIVE = "INACTIVE", "Inactive"

    hall = models.ForeignKey(ExaminationHall, on_delete=models.CASCADE, related_name="seats")
    bench = models.ForeignKey(Bench, on_delete=models.CASCADE, related_name="seats")
    seat_number = models.CharField(max_length=32)
    row_index = models.PositiveSmallIntegerField()
    col_index = models.PositiveSmallIntegerField()
    position_in_bench = models.PositiveSmallIntegerField(default=1)
    label = models.CharField(max_length=32)
    seat_type = models.CharField(max_length=20, choices=SeatType.choices, default=SeatType.REGULAR)
    status = models.CharField(max_length=20, choices=SeatStatus.choices, default=SeatStatus.AVAILABLE, db_index=True)
    is_aisle_adjacent = models.BooleanField(default=False)

    class Meta:
        ordering = ["row_index", "col_index", "position_in_bench"]
        constraints = [
            models.UniqueConstraint(fields=["hall", "seat_number"], name="uniq_seat_number_per_hall"),
        ]

    def __str__(self):
        return f"{self.hall.hall_id}:{self.seat_number}"


class HallAvailability(TimeStampedModel):
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="hall_availabilities")
    hall = models.ForeignKey(ExaminationHall, on_delete=models.CASCADE, related_name="availabilities")
    date = models.DateField(db_index=True)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_available = models.BooleanField(default=True)
    reason = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        ordering = ["date", "start_time"]
