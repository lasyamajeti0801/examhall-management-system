from rest_framework import serializers
from .models import OptimizationConfiguration


class OptimizationConfigurationSerializer(serializers.ModelSerializer):
    class Meta:
        model = OptimizationConfiguration
        fields = [
            "id", "institution", "name", "strategy",
            "weight_same_subject_adj", "weight_same_dept_adj", "weight_same_section_adj",
            "weight_hall_balance", "weight_minimize_halls",
            "max_time_seconds", "random_seed", "is_default", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
