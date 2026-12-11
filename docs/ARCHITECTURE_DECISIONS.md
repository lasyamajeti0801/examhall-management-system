# Architecture Decisions — ExamSphere

## ADR-001: Multi-Tenant Institutional Isolation
- **Context**: Multiple institutions and campuses must share a single deployment while maintaining strict data isolation.
- **Decision**: Every tenant-owned domain model carries a foreign key to `Institution` (directly or via parent relationship like `Department -> Institution`, `Campus -> Institution`). A shared DRF permission + queryset scoping mixin (`TenantScopedMixin`) filters querysets by `request.user.institution_id` unless the user holds the `SUPER_ADMIN` role.
- **Consequences**: Cross-institution leakage is prevented at the ORM query layer and view permission layer, never solely on the frontend.

## ADR-002: Database Engine & Local Verification Strategy
- **Context**: Production and development target PostgreSQL 18 (running locally as `postgresql-x64-18`) with Docker Compose providing PostgreSQL + Redis in containerized deployments.
- **Decision**: Use `psycopg` (v3) with PostgreSQL as the primary database configured via `.env`. Provide a `USE_SQLITE_FOR_TESTS` / explicit settings switch only when PostgreSQL credentials are absent during isolated unit test runs, while ensuring all database constraints, migrations, and acceptance tests run against PostgreSQL when credentials are configured.

## ADR-003: Google OR-Tools CP-SAT for Seating & Timetable Optimization
- **Context**: Seating allocation and invigilator assignment require strict hard-constraint guarantees (zero double-booked seats, capacity limits, accessibility compliance, blocked seat exclusion) alongside multi-objective soft optimization (minimizing adjacent same-subject or same-section students, balancing halls).
- **Decision**: Implement a modular `optimization` engine offering:
  1. `ortools_cpsat`: Google OR-Tools CP-SAT solver with configurable weights, time limits, and infeasibility diagnostics.
  2. Baselines: `sequential`, `random` (seeded), `round_robin`, `department_alternate`, and `greedy`.
  All strategies run through a unified interface returning structured `OptimizationResult` metrics and saving `AllocationRun` + `AllocationVersion` + `SeatingAllocation` records inside atomic database transactions with row-level locks (`select_for_update`).

## ADR-004: Signed Opaque QR Verification Tokens
- **Context**: Hall ticket QR codes must not leak personal student PII if scanned by third-party readers, and must resist tampering.
- **Decision**: QR payloads encode an opaque signed token generated with Django's `TimestampSigner` / HMAC-SHA256 bound to `hall_ticket_id`, `institution_id`, and `ticket_code`. Verification validates signature integrity, ticket status (`ACTIVE`, not `REVOKED`), student eligibility, session timing, and allocated hall, logging every scan in `QRVerificationLog`.

## ADR-005: Real-Time Channels & Background Celery with Graceful Local Mode
- **Context**: Redis/Celery/Channels power async optimization, bulk imports, and live WebSockets. On Windows developer setups without Redis running locally, synchronous fallback (`CELERY_TASK_ALWAYS_EAGER=True` + `InMemoryChannelLayer` when `REDIS_URL` is unreachable or disabled) keeps local development and tests working seamlessly, while Docker Compose and production run full Redis + Celery + Daphne/Uvicorn ASGI.

## ADR-006: Deterministic AI Assistant with Optional Retrieval
- **Context**: Core examination assistant features must work without paid LLM APIs and never fabricate schedules or leak another student's data.
- **Decision**: Implement a role-aware, authenticated query & intent-routing assistant backed by PostgreSQL ORM queries (for personal timetable, seat/hall lookup, invigilation duties, hall ticket download link, and exam instructions) plus TF-IDF/keyword FAQ matching via scikit-learn/deterministic scoring.
