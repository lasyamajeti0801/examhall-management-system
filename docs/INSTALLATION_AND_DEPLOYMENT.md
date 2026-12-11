# Installation, User Manual & Deployment Guide — ExamSphere

## 1. Prerequisites
- **Windows / Linux Local**: Python 3.11–3.13, Node.js 20+, PostgreSQL 16–18 (running on `localhost:5432`), optional Redis 7+
- **Docker**: Docker Engine + Docker Compose v2

## 2. Local Windows (PowerShell) Setup
1. **Create PostgreSQL Database**:
   ```powershell
   psql -U postgres -c "CREATE DATABASE examsphere;"
   ```
2. **Backend Setup**:
   ```powershell
   Copy-Item .env.example .env
   python -m venv backend\.venv
   .\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
   cd backend
   .\.venv\Scripts\python.exe manage.py makemigrations
   .\.venv\Scripts\python.exe manage.py migrate
   .\.venv\Scripts\python.exe manage.py seed_demo_data
   .\.venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000
   ```
3. **Frontend Setup**:
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
4. Open `http://localhost:5173` (API Docs at `http://localhost:8000/api/docs/`).

## 3. Docker Production Deployment
```bash
cp .env.example .env
docker compose up --build -d
docker compose exec backend python manage.py seed_demo_data
```
Access the unified Nginx portal at `http://localhost`.

## 4. Development Demo Accounts
All seeded accounts share the development password `ExamSphere@2026`:
- **Super Admin**: `superadmin@examsphere.local`
- **Exam Admin**: `admin@examsphere.local`
- **HOD (CSE)**: `hod.cse@examsphere.local`
- **Invigilator**: `invigilator@examsphere.local`
- **Student**: `student@examsphere.local`

## 5. User Manual Highlights
- **Administrators**: Manage Institutions/Departments/Students/Faculty -> Design Hall Layouts (`Halls & Layout Designer`) -> Generate Timetables (`Exams & Timetable`) -> Run CP-SAT (`AI Seating Optimization`) -> Assign Faculty (`Invigilators & Workload`) -> Issue Tickets (`Hall Tickets`) -> Download 15 PDF/Excel/CSV Reports (`Reports Center`).
- **Invigilators**: Accept assigned duties -> Open `QR Scanner & Verify` to scan student tickets or verify manually -> Mark exceptions in `Attendance Marking` -> Submit `Incident Reporting` or `Completion Report`.
- **Students**: View `Exam Timetable`, download PDF `Hall Ticket & QR`, locate hall/bench/seat in `Seat Locator`, submit `Grievances`, or query the `Exam Assistant`.
