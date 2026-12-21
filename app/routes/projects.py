import json
from datetime import date, datetime, timezone, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from .. import db
from ..models import Project, Client, Employee, Assignment, Schedule
from ..forms import ProjectForm, AssignmentForm, ScheduleForm
from ..utils import admin_required

projects_bp = Blueprint("projects", __name__)


@projects_bp.route("/")
@login_required
def list():
    projects = Project.query.filter(Project.deleted_at.is_(None)).order_by(Project.name.asc()).all()
    # Track which projects the current employee is assigned to for visual highlighting
    assigned_ids = set()
    if not current_user.is_admin() and current_user.employee:
        assigned_ids = {a.project_id for a in current_user.employee.assignments}
    return render_template("projects/list.html", projects=projects, today=date.today(),
                           assigned_ids=assigned_ids)


@projects_bp.route("/<int:project_id>")
@login_required
def detail(project_id):
    project = db.get_or_404(Project, project_id)
    return render_template("projects/detail.html", project=project)


@projects_bp.route("/add", methods=["GET", "POST"])
@admin_required
def add():
    form = ProjectForm()
    form.client_id.choices = [(c.id, c.name) for c in Client.query.order_by(Client.name.asc()).all()]

    if not form.client_id.choices:
        flash("Add a client before creating a project.", "warning")
        return redirect(url_for("clients.add"))

    if form.validate_on_submit():
        num = form.project_number.data or None
        if num and Project.query.filter_by(project_number=num).first():
            form.project_number.errors.append("This project number is already in use.")
        else:
            project = Project(
                client_id=form.client_id.data,
                project_number=num,
                name=form.name.data,
                project_type=form.project_type.data or None,
                location=form.location.data or None,
                description=form.description.data or None,
                phase=form.phase.data,
                start_date=form.start_date.data,
                deadline=form.deadline.data,
                priority=form.priority.data,
                status=form.status.data,
                construction_cost=form.construction_cost.data,
                fee_budget=form.fee_budget.data,
                budget_hours=form.budget_hours.data,
            )
            db.session.add(project)
            db.session.commit()
            flash("Project created.", "success")
            return redirect(url_for("projects.detail", project_id=project.id))

    return render_template("projects/form.html", form=form, edit_mode=False)


@projects_bp.route("/<int:project_id>/edit", methods=["GET", "POST"])
@admin_required
def edit(project_id):
    project = db.get_or_404(Project, project_id)
    form = ProjectForm(obj=project)
    form.client_id.choices = [(c.id, c.name) for c in Client.query.order_by(Client.name.asc()).all()]

    if form.validate_on_submit():
        num = form.project_number.data or None
        conflict = Project.query.filter_by(project_number=num).first() if num else None
        if conflict and conflict.id != project.id:
            form.project_number.errors.append("This project number is already in use.")
        else:
            project.client_id = form.client_id.data
            project.project_number = num
            project.name = form.name.data
            project.project_type = form.project_type.data or None
            project.location = form.location.data or None
            project.description = form.description.data or None
            project.phase = form.phase.data
            project.start_date = form.start_date.data
            project.deadline = form.deadline.data
            project.priority = form.priority.data
            project.status = form.status.data
            project.construction_cost = form.construction_cost.data
            project.fee_budget = form.fee_budget.data
            project.budget_hours = form.budget_hours.data
            db.session.commit()
            flash("Project updated.", "success")
            return redirect(url_for("projects.detail", project_id=project.id))

    return render_template("projects/form.html", form=form, edit_mode=True, project=project)


@projects_bp.route("/<int:project_id>/delete", methods=["POST"])
@admin_required
def delete(project_id):
    project = db.get_or_404(Project, project_id)
    project.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    flash(f'"{project.name}" moved to archive. It can be restored from Admin → Archive.', "warning")
    return redirect(url_for("projects.list"))


@projects_bp.route("/<int:project_id>/assign", methods=["GET", "POST"])
@admin_required
def assign(project_id):
    project = db.get_or_404(Project, project_id)
    form = AssignmentForm()

    assigned_ids = [a.employee_id for a in project.assignments]
    available = Employee.query.filter(
        Employee.deleted_at.is_(None),
        Employee.id.notin_(assigned_ids),
    ).order_by(Employee.name.asc()).all()
    form.employee_id.choices = [(e.id, e.name) for e in available]
    # Build capacity map {str(emp_id): [allocated, available]} for JS tojson
    capacity = {str(e.id): [e.total_allocated_hours, e.availability_hours] for e in available}

    if not form.employee_id.choices:
        flash("All employees are already assigned to this project.", "info")
        return redirect(url_for("projects.detail", project_id=project_id))

    if form.validate_on_submit():
        emp = db.get_or_404(Employee, form.employee_id.data)
        requested = form.hours_allocated.data
        free_hours = emp.availability_hours - emp.total_allocated_hours
        if requested > free_hours:
            flash(
                f"Cannot assign {requested}h/wk — {emp.name} only has "
                f"{max(free_hours, 0)}h available (capacity {emp.availability_hours}h, "
                f"already allocated {emp.total_allocated_hours}h).",
                "danger",
            )
            return render_template("projects/assign.html", form=form, project=project,
                                   capacity=capacity, available=available)
        assignment = Assignment(
            employee_id=form.employee_id.data,
            project_id=project_id,
            hours_allocated=requested,
            role=form.role.data,
        )
        db.session.add(assignment)
        db.session.commit()
        flash("Employee assigned.", "success")
        return redirect(url_for("projects.detail", project_id=project_id))

    return render_template("projects/assign.html", form=form, project=project,
                           capacity=capacity, available=available)


@projects_bp.route("/<int:project_id>/assignments/<int:assignment_id>/remove", methods=["POST"])
@admin_required
def remove_assignment(project_id, assignment_id):
    assignment = db.get_or_404(Assignment, assignment_id)
    db.session.delete(assignment)
    db.session.commit()
    flash("Assignment removed.", "success")
    return redirect(url_for("projects.detail", project_id=project_id))


@projects_bp.route("/<int:project_id>/milestones/add", methods=["GET", "POST"])
@admin_required
def add_milestone(project_id):
    project = db.get_or_404(Project, project_id)
    form = ScheduleForm()

    if form.validate_on_submit():
        milestone = Schedule(
            project_id=project_id,
            milestone=form.milestone.data,
            due_date=form.due_date.data,
            completion_status=form.completion_status.data,
        )
        db.session.add(milestone)
        db.session.commit()
        flash("Milestone added.", "success")
        return redirect(url_for("projects.detail", project_id=project_id))

    return render_template("projects/milestone_form.html", form=form, project=project)


@projects_bp.route("/<int:project_id>/milestones/<int:milestone_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_milestone(project_id, milestone_id):
    project = db.get_or_404(Project, project_id)
    milestone = db.get_or_404(Schedule, milestone_id)
    form = ScheduleForm(obj=milestone)

    if form.validate_on_submit():
        milestone.milestone = form.milestone.data
        milestone.due_date = form.due_date.data
        milestone.completion_status = form.completion_status.data
        db.session.commit()
        flash("Milestone updated.", "success")
        return redirect(url_for("projects.detail", project_id=project_id))

    return render_template("projects/milestone_form.html", form=form, project=project,
                           edit_mode=True, milestone=milestone)


@projects_bp.route("/<int:project_id>/milestones/<int:milestone_id>/toggle", methods=["POST"])
@admin_required
def toggle_milestone(project_id, milestone_id):
    milestone = db.get_or_404(Schedule, milestone_id)
    cycle = {"Not Started": "In Progress", "In Progress": "Complete", "Complete": "Not Started"}
    milestone.completion_status = cycle.get(milestone.completion_status, "In Progress")
    db.session.commit()
    return redirect(url_for("projects.detail", project_id=project_id))


@projects_bp.route("/<int:project_id>/milestones/<int:milestone_id>/delete", methods=["POST"])
@admin_required
def delete_milestone(project_id, milestone_id):
    milestone = db.get_or_404(Schedule, milestone_id)
    db.session.delete(milestone)
    db.session.commit()
    flash("Milestone deleted.", "success")
    return redirect(url_for("projects.detail", project_id=project_id))


@projects_bp.route("/gantt")
@login_required
def gantt():
    projects = (
        Project.query
        .filter(Project.deleted_at.is_(None))
        .order_by(Project.name.asc())
        .all()
    )

    today = date.today()
    tasks = []

    PRIORITY_CLASS = {"High": "gantt-high", "Medium": "gantt-medium", "Low": "gantt-low"}
    STATUS_CLASS = {"Active": "", "On Hold": "gantt-hold", "Completed": "gantt-done"}

    for p in projects:
        start = p.start_date or today
        # Fallback end: deadline, projected end, or start + 60 days
        end = p.deadline or p.projected_end_date or (start + timedelta(days=60))
        if end <= start:
            end = start + timedelta(days=1)

        custom_class = STATUS_CLASS.get(p.status, "") or PRIORITY_CLASS.get(p.priority, "")

        tasks.append({
            "id": f"p{p.id}",
            "name": p.name,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "progress": p.budget_pct_used if p.budget_hours else 0,
            "custom_class": custom_class,
        })

        # Add milestones as child rows (no dependency arrows — keep it clean)
        for ms in p.schedules:
            ms_end = ms.due_date
            ms_start = ms_end - timedelta(days=1)
            ms_class = "gantt-ms-done" if ms.completion_status == "Complete" else "gantt-ms"
            tasks.append({
                "id": f"ms{ms.id}",
                "name": f"◆ {ms.milestone}",
                "start": ms_start.isoformat(),
                "end": ms_end.isoformat(),
                "progress": 100 if ms.completion_status == "Complete" else 0,
                "custom_class": ms_class,
            })

    return render_template(
        "projects/gantt.html",
        tasks_json=json.dumps(tasks),
        projects=projects,
        today=today,
    )
