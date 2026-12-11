from django.db import models
from apps.core.models import TimeStampedModel


class OptimizationConfiguration(TimeStampedModel):
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="optimization_configs")
    name = models.CharField(max_length=120)
    strategy = models.CharField(max_length=32, default="ortools_cpsat")
    weight_same_subject_adj = models.IntegerField(default=100)
    weight_same_dept_adj = models.IntegerField(default=25)
    weight_same_section_adj = models.IntegerField(default=40)
    weight_hall_balance = models.IntegerField(default=15)
    weight_minimize_halls = models.IntegerField(default=10)
    max_time_seconds = models.PositiveIntegerField(default=15)
    random_seed = models.IntegerField(default=42)
    is_default = models.BooleanField(default=False)

    class Meta:
        ordering = ["-is_default", "name"]

    def __str__(self):
        return f"{self.name} ({self.strategy})"
