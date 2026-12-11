# System Architecture — ExamSphere

## 1. High-Level Architecture

ExamSphere follows a decoupled, multi-tenant, event-driven client-server architecture:

```mermaid
flowchart TB
    subgraph Client ["Frontend (React 19 + TypeScript + Vite)"]
        UI["Shadcn UI + Tailwind CSS + Framer Motion"]
        State["TanStack Query + Auth/Theme Contexts"]
        Scanner["QR Scanner (html5-qrcode) + Recharts"]
        WSClient["WebSocket Client"]
    end

    subgraph Edge ["Reverse Proxy / Static Server"]
        Nginx["Nginx (HTTPS, Rate Limiting, Static/Media)"]
    end

    subgraph Backend ["Django 6 + DRF + Channels (ASGI/Uvicorn/Daphne)"]
        API["REST API (/api/v1/*) + OpenAPI/Swagger"]
        Auth["JWT Auth + RBAC + Tenant Isolation"]
        Opt["OR-Tools CP-SAT + Graph Coloring + Heuristics"]
        Docs["ReportLab PDF + OpenPyXL + QRCode"]
        Bot["Deterministic + TF-IDF Exam Assistant"]
        WS["Django Channels Consumers"]
    end

    subgraph Async ["Background Workers"]
        Celery["Celery Worker & Beat"]
    end

    subgraph Data ["Data & Messaging Layer"]
        PG[("PostgreSQL 18 (Primary Store)")]
        Redis[("Redis (Broker, Cache, Channel Layer)")]
    end

    UI --> State
    State --> Nginx
    Scanner --> State
    WSClient --> Nginx
    Nginx --> API
    Nginx --> WS
    API --> Auth
    API --> Opt
    API --> Docs
    API --> Bot
    API --> Celery
    API --> PG
    WS --> Redis
    Celery --> Redis
    Celery --> PG
    Opt --> PG
```

## 2. Core Modules & Responsibilities

| Layer | Module | Responsibility |
|---|---|---|
| Identity & Tenancy | `accounts`, `institutions` | Custom user model, 5 RBAC roles, JWT + TOTP 2FA, login throttling, tenant isolation |
| Academics | `academics`, `students`, `faculty` | Campuses, departments, courses, branches, semesters, sections, subjects, bulk import/export |
| Infrastructure | `halls` | Buildings, halls, interactive layouts, benches, seats (available/blocked/reserved/accessible) |
| Scheduling | `examinations`, `scheduling` | Exam sessions, registrations, graph-coloring / CP-SAT conflict-free timetable engine |
| AI Optimization | `optimization`, `seating`, `invigilation` | OR-Tools CP-SAT seating & invigilation engines + 5 baseline algorithms + emergency reallocation |
| Operations | `hall_tickets`, `verification`, `attendance`, `incidents` | Signed QR hall tickets, scanner verification, live attendance, malpractice workflow |
| Engagement | `grievances`, `notifications`, `assistant` | Student grievances, WebSocket/in-app/email alerts, authenticated exam chatbot |
| Governance | `analytics`, `reports`, `audit` | Real-time KPIs, predictive insights, 15 PDF/Excel/CSV reports, immutable audit logs |
