# ExamSphere — AI-Powered Intelligent Exam Hall Management System

ExamSphere is a full-stack, multi-tenant, production-oriented examination operations platform built with **React + TypeScript + Tailwind CSS**, **Django + DRF + Channels + Celery**, **PostgreSQL**, and **Google OR-Tools CP-SAT**.

## Key Capabilities
- **Multi-Tenant RBAC**: Strict institutional isolation for Super Admin, Examination Administrator, Head of Department, Invigilator, and Student roles.
- **AI Optimization Engine**: Google OR-Tools CP-SAT seating allocation minimizing same-subject and same-section adjacency while enforcing accessibility, blocked seats, and capacity constraints—plus 5 baseline algorithms (`sequential`, `random`, `round_robin`, `department_alternate`, `greedy`) for comparative evaluation.
- **Graph-Coloring Timetable Generator**: DSATUR conflict-graph scheduler eliminating overlapping student examinations.
- **Intelligent Invigilator Assignment**: CP-SAT faculty duty assignment respecting leave approvals, overlapping sessions, and daily/weekly workload caps.
- **Digital Hall Tickets & QR Verification**: ReportLab PDF hall tickets with HMAC-signed opaque QR tokens, browser camera scanning, duplicate check-in protection, and live WebSocket attendance updates.
- **Emergency Hall Reallocation**: Relocates only affected students from an unavailable hall while preserving unaffected seating assignments and version history.
- **Reports & Analytics**: 15 PDF/Excel/CSV reports, real-time administrative dashboard, and aggregate predictive resource insights.

## Documentation
- [System Architecture](docs/SYSTEM_ARCHITECTURE.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [SRS, UML & Algorithm Design](docs/SRS_AND_UML.md)
- [Architecture Decisions](docs/ARCHITECTURE_DECISIONS.md)
- [Installation & Deployment Guide](docs/INSTALLATION_AND_DEPLOYMENT.md)
- [Implementation Status](docs/IMPLEMENTATION_STATUS.md)
- [Known Limitations](docs/KNOWN_LIMITATIONS.md)
