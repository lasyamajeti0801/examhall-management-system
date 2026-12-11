from django.conf import settings
from django.db import models
from apps.core.models import TimeStampedModel


class ExaminationType(TimeStampedModel):
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="examination_types")
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=40)
    description = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["institution", "code"], name="uniq_exam_type_code_per_inst"),
        ]

    def __str__(self):
        return f"{self.name} ({self.code})"


class Examination(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        APPROVED = "APPROVED", "Approved"
        PUBLISHED = "PUBLISHED", "Published"
        ONGOING = "ONGOING", "Ongoing"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="examinations")
    exam_type = models.ForeignKey(ExaminationType, on_delete=models.PROTECT, related_name="examinations")
    academic_year = models.ForeignKey("academics.AcademicYear", on_delete=models.PROTECT, related_name="examinations")
    semester = models.ForeignKey("academics.Semester", on_delete=models.SET_NULL, null=True, blank=True, related_name="examinations")
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=64)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT, db_index=True)
    instructions = models.TextField(
        default="1. Carry your printed/digital Hall Ticket and valid Institution ID.\n"
                "2. Report to the examination hall at least 20 minutes prior to the start time.\n"
                "3. Electronic gadgets, smartwatches, and unauthorized notes are strictly prohibited."
    )
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ["-start_date", "name"]
        constraints = [
            models.UniqueConstraint(fields=["institution", "code"], name="uniq_exam_code_per_inst"),
        ]

    def __str__(self):
        return f"{self.code} - {self.name}"


class ExamSession(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        APPROVED = "APPROVED", "Approved"
        PUBLISHED = "PUBLISHED", "Published"
        ONGOING = "ONGOING", "Ongoing"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="exam_sessions")
    examination = models.ForeignKey(Examination, on_delete=models.CASCADE, related_name="sessions")
    subject = models.ForeignKey("academics.Subject", on_delete=models.PROTECT, related_name="exam_sessions", null=True, blank=True)
    subjects = models.ManyToManyField("academics.Subject", related_name="multi_exam_sessions", blank=True)
    title = models.CharField(max_length=255, blank=True, default="")
    session_code = models.CharField(max_length=64, db_index=True)
    exam_date = models.DateField(db_index=True)
    start_time = models.TimeField()
    end_time = models.TimeField()
    duration_minutes = models.PositiveIntegerField(default=180)
    required_capacity = models.PositiveIntegerField(default=0)
    required_invigilators = models.PositiveSmallIntegerField(default=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT, db_index=True)
    is_locked = models.BooleanField(default=False)

    class Meta:
        ordering = ["exam_date", "start_time"]
        constraints = [
            models.UniqueConstraint(fields=["institution", "session_code"], name="uniq_session_code_per_inst"),
        ]

    def __str__(self):
        subj = self.subject.code if self.subject else (self.title or self.session_code)
        return f"{self.session_code} ({subj} @ {self.exam_date})"


class ExaminationRegistration(TimeStampedModel):
    class RegType(models.TextChoices):
        REGULAR = "REGULAR", "Regular"
        SUPPLEMENTARY = "SUPPLEMENTARY", "Supplementary"

    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="exam_registrations")
    exam_session = models.ForeignKey(ExamSession, on_delete=models.CASCADE, related_name="registrations")
    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="exam_registrations")
    subject = models.ForeignKey("academics.Subject", on_delete=models.PROTECT, related_name="session_registrations", null=True, blank=True)
    registration_type = models.CharField(max_length=20, choices=RegType.choices, default=RegType.REGULAR)
    is_eligible = models.BooleanField(default=True, db_index=True)
    is_approved = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["student__registration_number"]
        constraints = [
            models.UniqueConstraint(fields=["exam_session", "student"], name="uniq_student_exam_session_reg"),
        ]

    def __str__(self):
        return f"{self.student.registration_number} -> {self.exam_session.session_code}"
