from django.conf import settings
from django.db import models
from django.db.models import Q
from apps.core.models import TimeStampedModel


class AllocationRun(TimeStampedModel):
    class Strategy(models.TextChoices):
        SEQUENTIAL = "sequential", "Sequential"
        RANDOM = "random", "Random (Seeded)"
        ROUND_ROBIN = "round_robin", "Round Robin"
        DEPT_ALTERNATE = "department_alternate", "Department Alternate"
        GREEDY = "greedy", "Greedy Heuristic"
        ORTOOLS_CPSAT = "ortools_cpsat", "OR-Tools CP-SAT"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        RUNNING = "RUNNING", "Running"
        OPTIMAL = "OPTIMAL", "Optimal"
        FEASIBLE = "FEASIBLE", "Feasible"
        INFEASIBLE = "INFEASIBLE", "Infeasible"
        FAILED = "FAILED", "Failed"

    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="allocation_runs")
    exam_session = models.ForeignKey("examinations.ExamSession", on_delete=models.CASCADE, related_name="allocation_runs")
    strategy = models.CharField(max_length=32, choices=Strategy.choices, default=Strategy.ORTOOLS_CPSAT)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    solver_status = models.CharField(max_length=64, blank=True, default="")

    total_students = models.PositiveIntegerField(default=0)
    allocated_count = models.PositiveIntegerField(default=0)
    unallocated_count = models.PositiveIntegerField(default=0)
    halls_utilized = models.PositiveIntegerField(default=0)
    total_available_seats = models.PositiveIntegerField(default=0)
    vacant_seats = models.PositiveIntegerField(default=0)
    utilization_percentage = models.FloatField(default=0.0)
    same_subject_adjacency_violations = models.PositiveIntegerField(default=0)
    constraint_violations = models.PositiveIntegerField(default=0)
    objective_score = models.FloatField(default=0.0)
    execution_time_ms = models.FloatField(default=0.0)
    random_seed = models.IntegerField(default=42)
    diagnostics_json = models.JSONField(default=dict, blank=True)
    triggered_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.exam_session.session_code} [{self.strategy}] - {self.status}"


class AllocationVersion(TimeStampedModel):
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="allocation_versions")
    exam_session = models.ForeignKey("examinations.ExamSession", on_delete=models.CASCADE, related_name="allocation_versions")
    allocation_run = models.ForeignKey(AllocationRun, on_delete=models.SET_NULL, null=True, blank=True, related_name="versions")
    version_number = models.PositiveIntegerField(default=1)
    label = models.CharField(max_length=120, default="Initial Allocation")
    is_active = models.BooleanField(default=True, db_index=True)
    is_published = models.BooleanField(default=False, db_index=True)
    is_emergency_version = models.BooleanField(default=False)
    emergency_reason = models.TextField(blank=True, default="")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-version_number"]
        constraints = [
            models.UniqueConstraint(fields=["exam_session", "version_number"], name="uniq_alloc_version_per_session"),
        ]

    def __str__(self):
        return f"{self.exam_session.session_code} v{self.version_number} ({self.label})"


class SeatingAllocation(TimeStampedModel):
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="seating_allocations")
    exam_session = models.ForeignKey("examinations.ExamSession", on_delete=models.CASCADE, related_name="seating_allocations")
    allocation_version = models.ForeignKey(AllocationVersion, on_delete=models.CASCADE, related_name="allocations")
    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="seating_allocations")
    hall = models.ForeignKey("halls.ExaminationHall", on_delete=models.CASCADE, related_name="seating_allocations")
    bench = models.ForeignKey("halls.Bench", on_delete=models.CASCADE, related_name="seating_allocations")
    seat = models.ForeignKey("halls.Seat", on_delete=models.CASCADE, related_name="seating_allocations")
    subject = models.ForeignKey("academics.Subject", on_delete=models.SET_NULL, null=True, blank=True)

    is_active = models.BooleanField(default=True, db_index=True)
    is_manual_override = models.BooleanField(default=False)
    override_reason = models.TextField(blank=True, default="")
    overridden_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ["hall", "seat__row_index", "seat__col_index", "seat__position_in_bench"]
        constraints = [
            models.UniqueConstraint(
                fields=["exam_session", "seat"],
                condition=Q(is_active=True, is_deleted=False),
                name="uniq_active_seat_per_session",
            ),
            models.UniqueConstraint(
                fields=["exam_session", "student"],
                condition=Q(is_active=True, is_deleted=False),
                name="uniq_active_student_per_session",
            ),
        ]

    def __str__(self):
        return f"{self.student.registration_number} -> {self.hall.hall_id}:{self.seat.seat_number}"
