from datetime import datetime, timezone
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from .. import db
from ..models import Employee, User, Credential
from ..forms import EmployeeForm, CredentialForm
from ..utils import admin_required

employees_bp = Blueprint("employees", __name__)


def _user_choices(exclude_employee_id=None):
    """Return [(0, '— None —'), ...] of users not already linked to an employee."""
    query = Employee.query.filter(Employee.user_id.isnot(None))
    if exclude_employee_id:
        query = query.filter(Employee.id != exclude_employee_id)
    linked_ids = [e.user_id for e in query.all()]
    available = User.query.filter(User.id.notin_(linked_ids)).order_by(User.username.asc()).all()
    return [(0, "— None —")] + [(u.id, u.username) for u in available]


@employees_bp.route("/")
@admin_required
def list():
    employees = Employee.query.filter(Employee.deleted_at.is_(None)).order_by(Employee.name.asc()).all()
    return render_template("employees/list.html", employees=employees)


@employees_bp.route("/<int:employee_id>")
@login_required
def detail(employee_id):
    employee = db.get_or_404(Employee, employee_id)
    if not current_user.is_admin():
        if not current_user.employee or current_user.employee.id != employee_id:
            flash("Access denied.", "danger")
            return redirect(url_for("main.dashboard"))
    form = CredentialForm()
    return render_template("employees/detail.html", employee=employee, form=form)


@employees_bp.route("/add", methods=["GET", "POST"])
@admin_required
def add():
    form = EmployeeForm()
    form.user_id.choices = _user_choices()

    if form.validate_on_submit():
        employee = Employee(
            name=form.name.data,
            position=form.position.data,
            skills=form.skills.data,
            availability_hours=form.availability_hours.data,
            hourly_rate=form.hourly_rate.data if form.hourly_rate.data is not None else None,
            user_id=form.user_id.data if form.user_id.data else None,
        )
        db.session.add(employee)
        db.session.commit()
        flash("Employee added.", "success")
        return redirect(url_for("employees.detail", employee_id=employee.id))
    elif request.method == "POST":
        flash("Please fix the errors below before saving.", "danger")

    return render_template("employees/form.html", form=form, edit_mode=False)


@employees_bp.route("/<int:employee_id>/edit", methods=["GET", "POST"])
@admin_required
def edit(employee_id):
    employee = db.get_or_404(Employee, employee_id)
    form = EmployeeForm(obj=employee)
    form.user_id.choices = _user_choices(exclude_employee_id=employee_id)

    if request.method == "GET":
        form.user_id.data = employee.user_id or 0
        form.hourly_rate.data = employee.hourly_rate

    if form.validate_on_submit():
        employee.name = form.name.data
        employee.position = form.position.data
        employee.skills = form.skills.data
        employee.availability_hours = form.availability_hours.data
        employee.hourly_rate = form.hourly_rate.data if form.hourly_rate.data is not None else None
        employee.user_id = form.user_id.data if form.user_id.data else None
        db.session.commit()
        flash("Employee updated.", "success")
        return redirect(url_for("employees.detail", employee_id=employee.id))
    elif request.method == "POST":
        flash("Please fix the errors below before saving.", "danger")

    return render_template("employees/form.html", form=form, edit_mode=True, employee=employee)


@employees_bp.route("/<int:employee_id>/delete", methods=["POST"])
@admin_required
def delete(employee_id):
    employee = db.get_or_404(Employee, employee_id)
    employee.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    flash(f'"{employee.name}" moved to archive. Restore from Admin → Archive.', "warning")
    return redirect(url_for("employees.list"))


@employees_bp.route("/<int:employee_id>/credentials/add", methods=["POST"])
@admin_required
def add_credential(employee_id):
    db.get_or_404(Employee, employee_id)
    form = CredentialForm()
    if form.validate_on_submit():
        cred = Credential(
            employee_id=employee_id,
            name=form.name.data,
            issued_date=form.issued_date.data or None,
            expiry_date=form.expiry_date.data or None,
        )
        db.session.add(cred)
        db.session.commit()
        flash("Credential added.", "success")
    return redirect(url_for("employees.detail", employee_id=employee_id))


@employees_bp.route("/<int:employee_id>/credentials/<int:credential_id>/delete", methods=["POST"])
@admin_required
def delete_credential(employee_id, credential_id):
    cred = db.get_or_404(Credential, credential_id)
    db.session.delete(cred)
    db.session.commit()
    flash("Credential removed.", "success")
    return redirect(url_for("employees.detail", employee_id=employee_id))
