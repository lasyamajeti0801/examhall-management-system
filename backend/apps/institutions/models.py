from django.db import models
from apps.core.models import TimeStampedModel


class Institution(TimeStampedModel):
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=50, unique=True)
    logo_url = models.URLField(blank=True, default="")
    logo = models.ImageField(upload_to="institutions/logos/", null=True, blank=True)
    email = models.EmailField(blank=True, default="")
    phone = models.CharField(max_length=30, blank=True, default="")
    address = models.TextField(blank=True, default="")
    website = models.URLField(blank=True, default="")
    exam_regulations = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class Campus(TimeStampedModel):
    institution = models.ForeignKey(Institution, on_delete=models.CASCADE, related_name="campuses")
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=50)
    address = models.TextField(blank=True, default="")
    city = models.CharField(max_length=120, blank=True, default="")
    timezone = models.CharField(max_length=64, default="UTC")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["institution", "code"], name="uniq_campus_code_per_inst"),
        ]

    def __str__(self):
        return f"{self.institution.code} - {self.name}"


class SystemSetting(TimeStampedModel):
    institution = models.ForeignKey(
        Institution, on_delete=models.CASCADE, related_name="system_settings", null=True, blank=True
    )
    key = models.CharField(max_length=120)
    value = models.JSONField(default=dict)
    category = models.CharField(max_length=60, default="general")
    description = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["category", "key"]
        constraints = [
            models.UniqueConstraint(fields=["institution", "key"], name="uniq_setting_key_per_inst"),
        ]

    def __str__(self):
        scope = self.institution.code if self.institution else "GLOBAL"
        return f"[{scope}] {self.key}"
