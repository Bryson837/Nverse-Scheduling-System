# Nverse Scheduling System

Internal project scheduling and workload management for **Nverse Architects** — a small architecture firm tracking projects, team capacity, time, and deadlines.

---

## Features

- **Project management** — full CRUD with AIA project phases (SD, DD, CD, Bidding, CA), project numbers, budget hours, construction cost, type, and location
- **Client management** — client records with multiple contacts per client
- **Employee management** — capacity tracking, credentials/license expiry, billing rates
- **Team assignments** — assign employees to projects with weekly hour allocations; workload bars show utilization at a glance
- **Milestone tracking** — per-project milestones with status (Not Started / In Progress / Complete) and due dates
- **Time logging** — weekly timesheets per employee; 8-week history view
- **Capacity planning** — admin view showing each employee's average logged hours vs. allocation and project runway (budget remaining ÷ burn rate)
- **Duration forecasting** — projects with budget hours + time entries show a projected end date based on actual burn rate
- **Calendar** — FullCalendar view of project starts, deadlines, and milestones; color-coded by type and status
- **Role-based access** — Admins have full access; Employees see only their own assignments and milestones
- **Admin-only registration** — no public sign-up; admins create accounts from the User Management panel

---

## Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3 / Flask |
| Database | SQLite via SQLAlchemy 2.x |
| Auth | Flask-Login + Werkzeug password hashing |
| Forms | Flask-WTF (CSRF protected globally) |
| UI | Bootstrap 5 + Bootstrap Icons |
| Calendar | FullCalendar 6.1 (CDN) |

---

## Quick Start

### 1. Clone and create a virtual environment

```bash
git clone <repo-url>
cd nverse-scheduling-system
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment (optional)

Copy `.env.example` to `.env` and set a strong `SECRET_KEY` before deploying:

```bash
cp .env.example .env
```

### 4. Run the app

```bash
flask run
```

The app creates the SQLite database automatically on first run at `instance/nverse.db`.  
Visit `http://localhost:5000`.

### 5. Seed test data (recommended for first run)

```bash
python seed.py
```

Creates three accounts with realistic architecture firm data — projects, milestones, assignments, credentials, and four weeks of time entries. All dates are relative to today so the calendar shows events immediately.

| Username | Password | Role |
|----------|----------|------|
| `admin` | `admin123` | Admin — Principal Architect (full access) |
| `sarah` | `sarah123` | Employee — Senior Architect |
| `tom` | `tom123` | Employee — CAD Technician |

**To reseed from scratch:** stop the app, delete `instance/nverse.db`, then run `python seed.py` again.

---

## Project Structure

```
nverse-scheduling-system/
├── app/
│   ├── __init__.py          # App factory — registers blueprints, context processors
│   ├── models.py            # SQLAlchemy models (User, Employee, Client, Project, ...)
│   ├── forms.py             # WTForms form classes
│   ├── utils.py             # admin_required decorator
│   ├── routes/
│   │   ├── auth.py          # /login  /logout  /register
│   │   ├── admin.py         # /admin/  — user management
│   │   ├── main.py          # /  — dashboard
│   │   ├── projects.py      # /projects/  — CRUD, assignments, milestones
│   │   ├── employees.py     # /employees/  — CRUD, credentials
│   │   ├── clients.py       # /clients/  — CRUD, contacts
│   │   ├── timelog.py       # /timelog/  — timesheet, reports, capacity
│   │   └── calendar.py      # /calendar/  — FullCalendar JSON events
│   ├── templates/
│   │   ├── base.html        # Sidebar layout, topbar, flash messages, mobile nav
│   │   ├── macros.html      # Reusable Jinja2 badge macros
│   │   ├── auth/
│   │   ├── admin/
│   │   ├── main/            # Dashboard
│   │   ├── projects/        # List, detail, form, assign, milestone form
│   │   ├── employees/       # List, detail, form
│   │   ├── clients/         # List, detail, form
│   │   ├── timelog/         # sheet.html, reports.html, capacity.html
│   │   └── calendar/        # view.html
│   └── static/
│       └── css/main.css     # Sidebar, stat cards, table cards, utility styles
├── config.py                # Config class with SECRET_KEY enforcement
├── app.py                   # Entry point (flask run)
├── seed.py                  # Realistic test data with relative dates
├── .env.example             # Environment variable reference
└── requirements.txt
```

---

## User Roles

| Role | Capabilities |
|------|-------------|
| **Admin** | Full CRUD on projects, employees, clients, assignments, milestones, credentials, contacts. User management. Time reports and capacity planning. |
| **Employee** | Dashboard with own assignments and upcoming milestones. View assigned project details. Weekly timesheet. Calendar (own projects only). |

Clients do **not** log in — they are records linked to projects.

---

## Data Model Overview

**User ↔ Employee** are separate models. `User` handles authentication; `Employee` represents the worker (position, capacity, billing rate). Linked via an optional `user_id` FK on `Employee`. Admins can exist without being employees; employees can exist before they have logins.

**Cascade deletes:**
- Deleting a **Client** → removes all linked Projects (which cascade further)
- Deleting a **Project** → removes all Assignments, Milestones, and TimeEntries
- Deleting an **Employee** → removes all Assignments, Credentials, and TimeEntries

**Duration forecasting** works when a project has `budget_hours` set and at least one week of logged time. Burn rate = total hours logged ÷ weeks since start. Projected end = today + (hours remaining ÷ burn rate).

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `SECRET_KEY` | `dev-secret-key-change-in-production` | Flask session secret — **must be changed in production** |
| `SQLALCHEMY_DATABASE_URI` | `sqlite:///nverse.db` | Database connection string |

The app raises a `RuntimeError` at startup if `SECRET_KEY` is left at the default value when `FLASK_ENV=production`.
# Nverse-Scheduling-System
