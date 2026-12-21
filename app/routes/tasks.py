from datetime import datetime, timezone, date
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from .. import db
from ..models import AdminTask, Employee
from ..forms import AdminTaskForm
from ..utils import admin_required

tasks_bp = Blueprint("tasks", __name__)


def _employee_choices():
    employees = Employee.query.filter(Employee.deleted_at.is_(None)).order_by(Employee.name.asc()).all()
    return [(0, "— Unassigned —")] + [(e.id, e.name) for e in employees]


def _category_choices():
    return [(c, c) for c in AdminTask.CATEGORIES]


@tasks_bp.route("/")
@login_required
def list():
    if current_user.is_admin():
        tasks = (
            AdminTask.query
            .filter(AdminTask.deleted_at.is_(None))
            .order_by(AdminTask.due_date.asc().nullslast(), AdminTask.priority.desc())
            .all()
        )
    else:
        employee = current_user.employee
        if not employee:
            flash("Your account is not linked to an employee record.", "warning")
            return redirect(url_for("main.dashboard"))
        tasks = (
            AdminTask.query
            .filter(
                AdminTask.deleted_at.is_(None),
                AdminTask.assigned_to_id == employee.id,
            )
            .order_by(AdminTask.due_date.asc().nullslast())
            .all()
        )
    return render_template("tasks/list.html", tasks=tasks, today=date.today())


@tasks_bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    employee = current_user.employee
    if not current_user.is_admin() and not employee:
        flash("Your account is not linked to an employee record.", "warning")
        return redirect(url_for("main.dashboard"))

    form = AdminTaskForm()
    form.category.choices = _category_choices()

    if current_user.is_admin():
        form.assigned_to_id.choices = _employee_choices()
    else:
        # Employees can only assign tasks to themselves
        form.assigned_to_id.choices = [(employee.id, employee.name)]

    if form.validate_on_submit():
        assigned_id = form.assigned_to_id.data if current_user.is_admin() else employee.id
        task = AdminTask(
            title=form.title.data,
            category=form.category.data,
            description=form.description.data or None,
            assigned_to_id=assigned_id or None,
            due_date=form.due_date.data,
            priority=form.priority.data,
            recurrence=form.recurrence.data,
            status="Pending",
        )
        db.session.add(task)
        db.session.commit()
        flash("Task created.", "success")
        return redirect(url_for("tasks.list"))
    elif request.method == "POST":
        flash("Please fix the errors below.", "danger")

    return render_template("tasks/form.html", form=form, edit_mode=False)


@tasks_bp.route("/<int:task_id>/edit", methods=["GET", "POST"])
@login_required
def edit(task_id):
    task = db.get_or_404(AdminTask, task_id)
    employee = current_user.employee

    if not current_user.is_admin():
        if not employee or task.assigned_to_id != employee.id:
            flash("You can only edit your own tasks.", "danger")
            return redirect(url_for("tasks.list"))

    form = AdminTaskForm(obj=task)
    form.category.choices = _category_choices()

    if current_user.is_admin():
        form.assigned_to_id.choices = _employee_choices()
        if request.method == "GET":
            form.assigned_to_id.data = task.assigned_to_id or 0
    else:
        form.assigned_to_id.choices = [(employee.id, employee.name)]
        if request.method == "GET":
            form.assigned_to_id.data = employee.id

    if form.validate_on_submit():
        task.title = form.title.data
        task.category = form.category.data
        task.description = form.description.data or None
        task.assigned_to_id = form.assigned_to_id.data if current_user.is_admin() else employee.id
        task.due_date = form.due_date.data
        task.priority = form.priority.data
        task.recurrence = form.recurrence.data
        db.session.commit()
        flash("Task updated.", "success")
        return redirect(url_for("tasks.list"))
    elif request.method == "POST":
        flash("Please fix the errors below.", "danger")

    return render_template("tasks/form.html", form=form, edit_mode=True, task=task)


@tasks_bp.route("/<int:task_id>/status", methods=["POST"])
@login_required
def set_status(task_id):
    task = db.get_or_404(AdminTask, task_id)

    # Employees can only update tasks assigned to them
    if not current_user.is_admin():
        employee = current_user.employee
        if not employee or task.assigned_to_id != employee.id:
            flash("Access denied.", "danger")
            return redirect(url_for("tasks.list"))

    new_status = request.form.get("status")
    if new_status not in ("Pending", "In Progress", "Done"):
        flash("Invalid status.", "danger")
        return redirect(url_for("tasks.list"))

    task.status = new_status

    if new_status == "Done":
        task.completed_at = datetime.now(timezone.utc)
        # Auto-create next recurrence
        next_due = task.next_due_date()
        if next_due:
            next_task = AdminTask(
                title=task.title,
                category=task.category,
                description=task.description,
                assigned_to_id=task.assigned_to_id,
                due_date=next_due,
                priority=task.priority,
                recurrence=task.recurrence,
                status="Pending",
            )
            db.session.add(next_task)
            flash(f'"{task.title}" complete. Next occurrence scheduled for {next_due.strftime("%b %d, %Y")}.', "success")
        else:
            flash(f'"{task.title}" marked complete.', "success")
    else:
        task.completed_at = None
        flash("Status updated.", "success")

    db.session.commit()
    return redirect(url_for("tasks.list"))


@tasks_bp.route("/<int:task_id>/delete", methods=["POST"])
@login_required
def delete(task_id):
    task = db.get_or_404(AdminTask, task_id)

    if not current_user.is_admin():
        employee = current_user.employee
        if not employee or task.assigned_to_id != employee.id:
            flash("You can only delete your own tasks.", "danger")
            return redirect(url_for("tasks.list"))

    task.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    flash(f'"{task.title}" deleted.', "warning")
    return redirect(url_for("tasks.list"))
