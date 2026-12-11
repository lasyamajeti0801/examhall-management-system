# Software Requirements Specification, UML & Algorithm Design — ExamSphere

## 1. Abstract & Introduction
**ExamSphere** is an enterprise-grade, multi-tenant, AI-powered Intelligent Exam Hall Management System designed for colleges and universities. It automates examination scheduling, constraint-based seating allocation, invigilator duty assignment, signed QR hall ticket issuance, live attendance verification, malpractice incident management, emergency hall reallocation, student grievances, and multi-format institutional reporting.

## 2. Problem Statement & Existing System Limitations
Traditional institutional examination operations rely on spreadsheets and manual hall assignments, leading to:
- Overlapping examination schedules for students enrolled in electives/supplementary papers.
- Same-subject or same-section students seated side-by-side, increasing academic integrity risks.
- Manual errors causing double-booked seats, exceeded hall capacities, or missed accessibility accommodations.
- Unbalanced faculty invigilation workloads and conflicts with approved leave.
- Lack of real-time attendance visibility and slow emergency hall reallocation during power/infrastructure outages.

## 3. Proposed System Objectives & Scope
- Enforce **100% hard constraint compliance** via Google OR-Tools CP-SAT and PostgreSQL partial unique constraints.
- Minimize same-subject and same-section seating adjacency via multi-objective optimization.
- Prevent timetable collisions via DSATUR graph coloring.
- Provide tamper-resistant HMAC-signed QR hall tickets and browser camera verification.
- Maintain strict multi-tenant institutional isolation and immutable audit logs.

## 4. Functional & Non-Functional Requirements
- **Functional**: Multi-role RBAC (Super Admin, Exam Admin, HOD, Invigilator, Student), Academic CRUD & bulk Excel/CSV import, Interactive Hall Layout Designer, Timetable Generator, CP-SAT Seating & Invigilation Solvers, Hall Ticket PDF/QR, Verification & Attendance, Malpractice Review Workflow, Emergency Reallocation, Grievances, Exam Assistant, 15 PDF/Excel/CSV Reports.
- **Non-Functional**: JWT Auth + TOTP 2FA + login rate limiting, <200ms standard API response times, atomic DB transactions with `select_for_update()`, WCAG-conscious light/dark UI, reproducible optimization seeds.

## 5. UML Diagrams

### Use Case Diagram
```mermaid
flowchart LR
    SA["Super Admin"] --> UC1["Manage Institutions & Global Settings"]
    EA["Exam Admin"] --> UC2["Manage Students, Faculty & Halls"]
    EA --> UC3["Generate Conflict-Free Timetable"]
    EA --> UC4["Run CP-SAT Seating & Invigilation"]
    EA --> UC5["Emergency Reallocation & Reports"]
    HOD["Head of Department"] --> UC6["Verify Eligibility & Dept Reports"]
    INV["Invigilator"] --> UC7["Scan QR & Mark Attendance"]
    INV --> UC8["Report Incidents & Completion"]
    STU["Student"] --> UC9["Download Hall Ticket & Locate Seat"]
    STU --> UC10["Submit Grievances & Ask Assistant"]
```

### Data Flow Diagram (Level 1)
```mermaid
flowchart LR
    Admin["Admin / HOD"] -->|CSV/XLSX & Config| Core["Academics & Hall Store (PostgreSQL)"]
    Core -->|Enrollments & Conflict Graph| Scheduler["DSATUR Timetable Engine"]
    Scheduler -->|Exam Sessions| Solver["OR-Tools CP-SAT Engine"]
    Core -->|Active Seats & Accessibility| Solver
    Solver -->|Atomic Allocations| Core
    Core -->|Signed Token| HT["Hall Ticket & QR Generator"]
    HT -->|PDF + QR| Student["Student Portal"]
    Student -->|Presents QR| Invig["Invigilator Scanner"]
    Invig -->|Verify & Check-in| Core
```

### Sequence Diagram: Seating Optimization & Emergency Reallocation
```mermaid
sequenceDiagram
    participant A as Exam Admin
    participant API as Django REST API
    participant SAT as OR-Tools CP-SAT
    participant DB as PostgreSQL
    participant WS as Channels WebSocket

    A->>API: POST /api/v1/optimization/run/
    API->>DB: Lock ExamSession (select_for_update)
    API->>DB: Load eligible registrations & active seats
    API->>SAT: Solve hard + soft adjacency constraints
    SAT-->>API: Optimal/Feasible assignments + metrics
    API->>DB: Create AllocationRun + Version + SeatingAllocations
    API-->>A: 200 OK (Run metrics & utilization)

    Note over A,WS: Hall Outage Emergency
    A->>API: POST /api/v1/optimization/emergency-reallocate/
    API->>DB: Partition affected vs unaffected seats
    API->>SAT: Reallocate ONLY affected students to free seats
    API->>DB: Save Emergency AllocationVersion
    API->>WS: Notify affected students
```

### Activity Diagram: QR Verification & Malpractice Workflow
```mermaid
flowchart TD
    S["Scan QR or Enter Reg No"] --> V{"Valid Signature & Active?"}
    V -- No --> ERR["Log INVALID / REVOKED"]
    V -- Yes --> H{"Correct Session & Hall?"}
    H -- No --> WH["Log WRONG_SESSION / WRONG_HALL"]
    H -- Yes --> DUP{"Already Checked In?"}
    DUP -- Yes --> AL["Return ALREADY_CHECKED_IN"]
    DUP -- No --> ATT["Mark PRESENT + Broadcast Live Update"]

    INC["Report Incident"] --> R1["REPORTED"] --> R2["UNDER_REVIEW"] --> R3["INVESTIGATION"] --> R4["RESOLVED or DISMISSED"]
```

## 6. Algorithm Explanation & Limitations
- **Timetable Generator**: Models subjects as graph vertices and shared eligible students as edges; applies DSATUR greedy graph coloring to assign the minimum non-conflicting `(date, slot)` pairs while enforcing total hall capacity.
- **Seating Optimization (CP-SAT)**: For smaller cohorts (`N*M <= 45,000` or single hall), solves a unified exact integer program. For large cohorts (500–10,000+ students), applies a two-stage decomposition: (1) minimum-hall selection & round-robin subject/accessibility distribution across halls, followed by (2) exact per-hall CP-SAT adjacency minimization over `(same_bench, horizontal, vertical)` neighbor pairs.
- **Limitations**: Large multi-hall problems respect a configurable per-solver time budget (`max_time_seconds`) and may terminate with `FEASIBLE` status rather than proving global `OPTIMAL` across all hall permutations.
