from django.conf import settings
from django.db import models
from apps.core.models import TimeStampedModel


class Student(TimeStampedModel):
    class AccountStatus(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        SUSPENDED = "SUSPENDED", "Suspended"
        GRADUATED = "GRADUATED", "Graduated"
        INACTIVE = "INACTIVE", "Inactive"

    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="students")
    campus = models.ForeignKey("institutions.Campus", on_delete=models.SET_NULL, null=True, blank=True, related_name="students")
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="student_profile")

    student_id = models.CharField(max_length=64, db_index=True)
    registration_number = models.CharField(max_length=64, db_index=True)
    roll_number = models.CharField(max_length=64, blank=True, default="")
    full_name = models.CharField(max_length=255)
    photo = models.ImageField(upload_to="students/photos/", null=True, blank=True)

    department = models.ForeignKey("academics.Department", on_delete=models.CASCADE, related_name="students")
    course = models.ForeignKey("academics.Course", on_delete=models.SET_NULL, null=True, blank=True, related_name="students")
    branch = models.ForeignKey("academics.Branch", on_delete=models.SET_NULL, null=True, blank=True, related_name="students")
    academic_year = models.ForeignKey("academics.AcademicYear", on_delete=models.SET_NULL, null=True, blank=True, related_name="students")
    year_of_study = models.PositiveSmallIntegerField(default=1)
    semester = models.ForeignKey("academics.Semester", on_delete=models.SET_NULL, null=True, blank=True, related_name="students")
    semester_number = models.PositiveSmallIntegerField(default=1)
    section = models.ForeignKey("academics.Section", on_delete=models.SET_NULL, null=True, blank=True, related_name="students")
    section_name = models.CharField(max_length=20, blank=True, default="A")

    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True, default="")
    is_eligible = models.BooleanField(default=True, db_index=True)
    eligibility_remarks = models.TextField(blank=True, default="")
    requires_accessible_seat = models.BooleanField(default=False, db_index=True)
    accessibility_needs = models.TextField(blank=True, default="")
    account_status = models.CharField(max_length=20, choices=AccountStatus.choices, default=AccountStatus.ACTIVE)

    class Meta:
        ordering = ["registration_number", "full_name"]
        constraints = [
            models.UniqueConstraint(fields=["institution", "registration_number"], name="uniq_student_reg_per_inst"),
            models.UniqueConstraint(fields=["institution", "student_id"], name="uniq_student_id_per_inst"),
        ]
        indexes = [
            models.Index(fields=["institution", "department", "semester_number"]),
        ]

    def __str__(self):
        return f"{self.registration_number} - {self.full_name}"


class StudentSubjectRegistration(TimeStampedModel):
    class RegType(models.TextChoices):
        REGULAR = "REGULAR", "Regular"
        SUPPLEMENTARY = "SUPPLEMENTARY", "Supplementary"

    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="subject_registrations")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="subject_registrations")
    subject = models.ForeignKey("academics.Subject", on_delete=models.CASCADE, related_name="student_registrations")
    semester_number = models.PositiveSmallIntegerField(default=1)
    registration_type = models.CharField(max_length=20, choices=RegType.choices, default=RegType.REGULAR)
    is_approved = models.BooleanField(default=True)

    class Meta:
        ordering = ["student", "subject"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "subject", "semester_number", "registration_type"],
                name="uniq_student_subject_sem_type",
            ),
        ]

    def __str__(self):
        return f"{self.student.registration_number} -> {self.subject.code} ({self.registration_type})"
