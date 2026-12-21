from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user
from datetime import date
from sqlalchemy import func
from .. import db
from ..models import Project, Employee, Assignment, Schedule

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("auth.login"))


@main_bp.route("/dashboard")
@login_required
def dashboard():
    if current_user.is_admin():
        projects = Project.query.filter(Project.deleted_at.is_(None)).order_by(Project.name.asc()).all()
        employees = Employee.query.filter(Employee.deleted_at.is_(None)).order_by(Employee.name.asc()).all()
        upcoming = (
            Schedule.query
            .filter(Schedule.due_date >= date.today())
            .order_by(Schedule.due_date.asc())
            .limit(5)
            .all()
        )
        total_hours = db.session.scalar(func.sum(Assignment.hours_allocated)) or 0

        phase_order = [
            "Pre-Design", "Schematic Design", "Design Development",
            "Construction Documents", "Bidding", "Construction Administration", "Completed",
        ]
        phase_counts = {phase: sum(1 for p in projects if p.phase == phase) for phase in phase_order}

        return render_template(
            "main/dashboard.html",
            projects=projects,
            employees=employees,
            upcoming=upcoming,
            total_hours=total_hours,
            phase_counts=phase_counts,
        )

    # Employee view — only show their own data
    employee = current_user.employee
    assignments = employee.assignments if employee else []
    upcoming = []
    if employee and assignments:
        project_ids = [a.project_id for a in assignments]
        upcoming = (
            Schedule.query
            .filter(Schedule.project_id.in_(project_ids), Schedule.due_date >= date.today())
            .order_by(Schedule.due_date.asc())
            .limit(5)
            .all()
        )
    return render_template(
        "main/dashboard.html",
        assignments=assignments,
        upcoming=upcoming,
    )
