from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from datetime import date, timedelta
from sqlalchemy import func
from .. import db
from ..models import Employee, Project, TimeEntry
from ..utils import admin_required

timelog_bp = Blueprint("timelog", __name__)


def _week_monday(d=None):
    """Return the Monday of the week containing date d."""
    d = d or date.today()
    return d - timedelta(days=d.weekday())


def _parse_week(week_str):
    try:
        return _week_monday(date.fromisoformat(week_str)) if week_str else _week_monday()
    except ValueError:
        return _week_monday()


@timelog_bp.route("/", methods=["GET", "POST"])
@login_required
def sheet():
    """Employee weekly timesheet — log hours per project."""
    employee = current_user.employee
    if not employee:
        flash("Your account is not linked to an employee record. Ask an admin to set this up.", "warning")
        return redirect(url_for("main.dashboard"))

    week_of = _parse_week(request.args.get("week"))
    week_end = week_of + timedelta(days=6)
    prev_week = week_of - timedelta(weeks=1)
    next_week = week_of + timedelta(weeks=1)
    is_current = week_of == _week_monday()

    # Build per-project allocation map for this employee
    allocated = {a.project_id: a.hours_allocated
                 for a in employee.assignments if a.project.status == "Active"}
    projects = [a.project for a in employee.assignments if a.project.status == "Active"]

    # Existing entries for this employee + week keyed by project_id
    existing = {
        e.project_id: e
        for e in TimeEntry.query.filter_by(employee_id=employee.id, week_of=week_of).all()
    }

    if request.method == "POST":
        capped_projects = []
        for project in projects:
            raw = request.form.get(f"hours_{project.id}", "").strip()
            notes = request.form.get(f"notes_{project.id}", "").strip()[:255] or None
            max_hours = allocated.get(project.id, 0)
            try:
                parsed = int(raw) if raw else 0
                hours = max(0, min(parsed, max_hours))
                if parsed > max_hours:
                    capped_projects.append(f"{project.name} (capped at {max_hours}h)")
            except ValueError:
                hours = 0

            if project.id in existing:
                existing[project.id].hours = hours
                existing[project.id].notes = notes
            elif hours > 0:
                db.session.add(TimeEntry(
                    employee_id=employee.id,
                    project_id=project.id,
                    week_of=week_of,
                    hours=hours,
                    notes=notes,
                ))

        db.session.commit()
        if capped_projects:
            flash("Hours saved, but some entries were capped at your allocation: " + ", ".join(capped_projects) + ".", "warning")
        else:
            flash("Hours saved.", "success")
        return redirect(url_for("timelog.sheet", week=week_of.isoformat()))

    # Last 8 weeks for history panel
    history_start = week_of - timedelta(weeks=7)
    history_entries = (
        TimeEntry.query
        .filter(
            TimeEntry.employee_id == employee.id,
            TimeEntry.week_of >= history_start,
            TimeEntry.week_of <= week_of,
        )
        .order_by(TimeEntry.week_of.desc())
        .all()
    )
    # Group by week
    history = {}
    for e in history_entries:
        history.setdefault(e.week_of, []).append(e)

    return render_template(
        "timelog/sheet.html",
        projects=projects,
        existing=existing,
        allocated=allocated,
        week_of=week_of,
        week_end=week_end,
        prev_week=prev_week,
        next_week=next_week,
        is_current=is_current,
        history=history,
    )


@timelog_bp.route("/reports")
@admin_required
def reports():
    """Admin view — hours logged per employee per project this week."""
    week_of = _parse_week(request.args.get("week"))
    week_end = week_of + timedelta(days=6)
    prev_week = week_of - timedelta(weeks=1)
    next_week = week_of + timedelta(weeks=1)

    employees = Employee.query.filter(Employee.deleted_at.is_(None)).order_by(Employee.name.asc()).all()
    entries = TimeEntry.query.filter_by(week_of=week_of).all()

    # {employee_id: {project_id: entry}}
    grid = {emp.id: {} for emp in employees}
    for e in entries:
        grid[e.employee_id][e.project_id] = e

    # Active projects that have at least one assignment
    active_projects = (
        Project.query
        .filter(Project.status == "Active", Project.deleted_at.is_(None))
        .order_by(Project.name.asc())
        .all()
    )

    # Per-employee weekly totals for last 8 weeks (for sparkline data)
    weekly_totals = {}
    for emp in employees:
        rows = (
            db.session.query(TimeEntry.week_of, func.sum(TimeEntry.hours))
            .filter(TimeEntry.employee_id == emp.id)
            .group_by(TimeEntry.week_of)
            .order_by(TimeEntry.week_of.desc())
            .limit(8)
            .all()
        )
        weekly_totals[emp.id] = {r[0]: r[1] for r in rows}

    return render_template(
        "timelog/reports.html",
        employees=employees,
        active_projects=active_projects,
        grid=grid,
        week_of=week_of,
        week_end=week_end,
        prev_week=prev_week,
        next_week=next_week,
        weekly_totals=weekly_totals,
    )


@timelog_bp.route("/capacity")
@admin_required
def capacity():
    """Capacity planning — current load vs. availability, and project runways."""
    employees = Employee.query.filter(Employee.deleted_at.is_(None)).order_by(Employee.name.asc()).all()
    active_projects = (
        Project.query
        .filter(Project.status == "Active", Project.deleted_at.is_(None))
        .order_by(Project.name.asc())
        .all()
    )

    four_weeks_ago = _week_monday() - timedelta(weeks=4)

    capacity_data = []
    for emp in employees:
        recent = [e.hours for e in emp.time_entries if e.week_of >= four_weeks_ago]
        avg_logged = round(sum(recent) / 4, 1) if recent else None
        free_hours = max(emp.availability_hours - emp.total_allocated_hours, 0)
        capacity_data.append({
            "employee": emp,
            "allocated": emp.total_allocated_hours,
            "avg_logged": avg_logged,
            "free_hours": free_hours,
            "pct": emp.utilization_pct,
        })

    runway_data = []
    for p in active_projects:
        if p.budget_hours:
            runway_data.append({
                "project": p,
                "logged": p.hours_logged,
                "remaining": p.budget_remaining,
                "weeks_left": p.weeks_of_budget,
                "projected_end": p.projected_end_date,
                "burn_rate": p.effective_burn_rate,
            })

    return render_template(
        "timelog/capacity.html",
        capacity_data=capacity_data,
        runway_data=runway_data,
    )
