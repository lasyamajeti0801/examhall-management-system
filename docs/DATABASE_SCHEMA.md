# Database Schema & ER Diagram — ExamSphere

## 1. Entity-Relationship Overview

```mermaid
erDiagram
    Institution ||--o{ Campus : has
    Institution ||--o{ User : employs_or_enrolls
    Institution ||--o{ Department : contains
    Institution ||--o{ AcademicYear : defines
    Campus ||--o{ Building : contains
    Building ||--o{ ExaminationHall : houses
    ExaminationHall ||--o{ HallLayout : uses
    ExaminationHall ||--o{ Bench : contains
    Bench ||--o{ Seat : contains
    Department ||--o{ Course : offers
    Course ||--o{ Branch : has
    Branch ||--o{ Section : has
    Department ||--o{ Student : enrolls
    Department ||--o{ Faculty : employs
    Department ||--o{ Subject : teaches
    AcademicYear ||--o{ Semester : contains
    ExaminationType ||--o{ Examination : classifies
    Examination ||--o{ ExamSession : schedules
    ExamSession ||--o{ ExaminationRegistration : registers
    Student ||--o{ ExaminationRegistration : enrolls_in
    ExamSession ||--o{ AllocationRun : optimizes
    AllocationRun ||--o{ AllocationVersion : snapshots
    AllocationVersion ||--o{ SeatingAllocation : contains
    Student ||--o{ SeatingAllocation : assigned_to
    Seat ||--o{ SeatingAllocation : occupies
    ExamSession ||--o{ InvigilatorAssignment : staffs
    Faculty ||--o{ InvigilatorAssignment : assigned_to
    ExaminationHall ||--o{ InvigilatorAssignment : monitors
    Student ||--o{ HallTicket : issued
    HallTicket ||--o{ QRVerificationLog : verified_by
    SeatingAllocation ||--o| Attendance : tracks
    Student ||--o{ MalpracticeIncident : involved_in
    Student ||--o{ Grievance : submits
    User ||--o{ Notification : receives
    User ||--o{ AuditLog : triggers
```

## 2. Database Integrity Guarantees

1. **Tenant Isolation**: Every domain model references `institution` directly or through an indexed parent FK; cross-tenant assignments are rejected at both DB and serializer/service layers.
2. **No Double Seat Booking**: `SeatingAllocation` enforces `UniqueConstraint(fields=["exam_session", "seat"], condition=Q(is_active=True), name="uniq_active_seat_per_session")` and `UniqueConstraint(fields=["exam_session", "student"], condition=Q(is_active=True), name="uniq_active_student_per_session")`.
3. **No Duplicate Exam Registration**: `ExaminationRegistration` enforces `UniqueConstraint(fields=["exam_session", "student"], name="uniq_student_exam_session_reg")`.
4. **No Duplicate Attendance**: `Attendance` enforces `UniqueConstraint(fields=["exam_session", "student"], name="uniq_attendance_student_session")`.
5. **Concurrency Safety**: Critical allocation, emergency reallocation, and verification workflows execute inside `transaction.atomic()` with `select_for_update()` locking.
6. **Soft Deletion & Auditing**: Core academic and operational records retain `created_at`, `updated_at`, `is_deleted`, and `deleted_at` alongside immutable `AuditLog` entries.
