from flask import Blueprint, render_template, jsonify, url_for
from flask_login import login_required, current_user
from ..models import Project, Schedule, AdminTask

calendar_bp = Blueprint("calendar", __name__)

# Colour palette — matches the app's Bootstrap 5 subtle palette
_COLORS = {
    "deadline":       "#ef4444",   # red    — project deadline
    "start":          "#22c55e",   # green  — project start
    "milestone_done": "#94a3b8",   # grey   — complete milestone
    "milestone_wip":  "#3b82f6",   # blue   — in-progress milestone
    "milestone_new":  "#64748b",   # slate  — not started milestone
    "task":           "#8b5cf6",   # purple — admin task due date
    "task_overdue":   "#dc2626",   # deep red — overdue admin task
}


@calendar_bp.route("/")
@login_required
def view():
    return render_template("calendar/view.html")


@calendar_bp.route("/events")
@login_required
def events():
    """Return FullCalendar-compatible JSON events."""
    if current_user.is_admin():
        projects = Project.query.filter(Project.deleted_at.is_(None)).all()
        milestones = Schedule.query.join(Project).filter(Project.deleted_at.is_(None)).all()
    else:
        employee = current_user.employee
        if not employee:
            return jsonify([])
        projects = [a.project for a in employee.assignments]
        ids = {p.id for p in projects}
        milestones = Schedule.query.filter(Schedule.project_id.in_(ids)).all() if ids else []

    out = []

    for p in projects:
        detail_url = url_for("projects.detail", project_id=p.id)
        label = f"{p.project_number} — {p.name}" if p.project_number else p.name

        if p.start_date:
            out.append({
                "id": f"start-{p.id}",
                "title": f"▶ {label}",
                "start": p.start_date.isoformat(),
                "allDay": True,
                "color": _COLORS["start"],
                "url": detail_url,
                "extendedProps": {"type": "start", "project": label},
            })

        if p.deadline:
            out.append({
                "id": f"deadline-{p.id}",
                "title": f"⚑ {label}",
                "start": p.deadline.isoformat(),
                "allDay": True,
                "color": _COLORS["deadline"],
                "url": detail_url,
                "extendedProps": {"type": "deadline", "project": label},
            })

    for m in milestones:
        if m.completion_status == "Complete":
            color = _COLORS["milestone_done"]
        elif m.completion_status == "In Progress":
            color = _COLORS["milestone_wip"]
        else:
            color = _COLORS["milestone_new"]

        out.append({
            "id": f"milestone-{m.id}",
            "title": f"● {m.milestone}",
            "start": m.due_date.isoformat(),
            "allDay": True,
            "color": color,
            "url": url_for("projects.detail", project_id=m.project_id),
            "extendedProps": {
                "type": "milestone",
                "project": m.project.name,
                "status": m.completion_status,
            },
        })

    # Admin tasks — due dates (only pending/in-progress, not done)
    if current_user.is_admin():
        admin_tasks = AdminTask.query.filter(
            AdminTask.deleted_at.is_(None),
            AdminTask.status != "Done",
            AdminTask.due_date.isnot(None),
        ).all()
    else:
        employee = current_user.employee
        admin_tasks = (
            AdminTask.query.filter(
                AdminTask.deleted_at.is_(None),
                AdminTask.status != "Done",
                AdminTask.due_date.isnot(None),
                AdminTask.assigned_to_id == employee.id,
            ).all()
            if employee else []
        )

    for t in admin_tasks:
        color = _COLORS["task_overdue"] if t.is_overdue else _COLORS["task"]
        out.append({
            "id": f"task-{t.id}",
            "title": f"☑ {t.title}",
            "start": t.due_date.isoformat(),
            "allDay": True,
            "color": color,
            "url": url_for("tasks.list"),
            "extendedProps": {
                "type": "task",
                "category": t.category,
                "assignee": t.assigned_to.name if t.assigned_to else None,
            },
        })

    return jsonify(out)
