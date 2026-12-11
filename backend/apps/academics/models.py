from django.db import models
from apps.core.models import TimeStampedModel


class AcademicYear(TimeStampedModel):
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="academic_years")
    name = models.CharField(max_length=50)
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False)

    class Meta:
        ordering = ["-start_date"]
        constraints = [
            models.UniqueConstraint(fields=["institution", "name"], name="uniq_academic_year_per_inst"),
        ]

    def __str__(self):
        return f"{self.name} ({self.institution.code})"


class Department(TimeStampedModel):
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="departments")
    campus = models.ForeignKey("institutions.Campus", on_delete=models.SET_NULL, null=True, blank=True, related_name="departments")
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=50)
    hod_name = models.CharField(max_length=255, blank=True, default="")
    hod_email = models.EmailField(blank=True, default="")

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["institution", "code"], name="uniq_dept_code_per_inst"),
        ]

    def __str__(self):
        return f"{self.code} - {self.name}"


class Course(TimeStampedModel):
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="courses")
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name="courses")
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=50)
    duration_years = models.PositiveSmallIntegerField(default=4)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["institution", "code"], name="uniq_course_code_per_inst"),
        ]

    def __str__(self):
        return f"{self.code} - {self.name}"


class Branch(TimeStampedModel):
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="branches")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="branches")
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=50)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["course", "code"], name="uniq_branch_code_per_course"),
        ]

    def __str__(self):
        return f"{self.course.code} / {self.code}"


class Semester(TimeStampedModel):
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="semesters")
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name="semesters")
    number = models.PositiveSmallIntegerField()
    name = models.CharField(max_length=64)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False)

    class Meta:
        ordering = ["academic_year", "number"]
        constraints = [
            models.UniqueConstraint(fields=["academic_year", "number"], name="uniq_semester_per_ay"),
        ]

    def __str__(self):
        return f"{self.academic_year.name} - {self.name}"


class Section(TimeStampedModel):
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="sections")
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="sections")
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name="sections")
    name = models.CharField(max_length=20)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["branch", "semester", "name"], name="uniq_section_per_branch_sem"),
        ]

    def __str__(self):
        return f"{self.branch.code} S{self.semester.number}-{self.name}"


class Subject(TimeStampedModel):
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="subjects")
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name="subjects")
    code = models.CharField(max_length=50, db_index=True)
    name = models.CharField(max_length=255)
    semester_number = models.PositiveSmallIntegerField(default=1)
    credits = models.PositiveSmallIntegerField(default=3)
    exam_duration_minutes = models.PositiveIntegerField(default=180)
    is_practical = models.BooleanField(default=False)
    max_marks = models.PositiveIntegerField(default=100)

    class Meta:
        ordering = ["code"]
        constraints = [
            models.UniqueConstraint(fields=["institution", "code"], name="uniq_subject_code_per_inst"),
        ]

    def __str__(self):
        return f"{self.code} - {self.name}"
