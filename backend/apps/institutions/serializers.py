from rest_framework import serializers
from .models import Institution, Campus, SystemSetting


class CampusSerializer(serializers.ModelSerializer):
    institution_name = serializers.CharField(source="institution.name", read_only=True)

    class Meta:
        model = Campus
        fields = [
            "id", "institution", "institution_name", "name", "code",
            "address", "city", "timezone", "is_active", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class InstitutionSerializer(serializers.ModelSerializer):
    campuses_count = serializers.IntegerField(source="campuses.count", read_only=True)

    class Meta:
        model = Institution
        fields = [
            "id", "name", "code", "logo_url", "logo", "email", "phone",
            "address", "website", "exam_regulations", "is_active",
            "campuses_count", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class SystemSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemSetting
        fields = ["id", "institution", "key", "value", "category", "description", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]
