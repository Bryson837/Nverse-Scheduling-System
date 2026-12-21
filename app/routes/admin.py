import io
import os
import sqlite3
from datetime import datetime, timezone, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, send_file, current_app
from flask_login import current_user
from .. import db
from ..models import User, Project, Client, Employee
from ..utils import admin_required

ARCHIVE_DAYS = 30

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/")
@admin_required
def panel():
    users = User.query.order_by(User.username.asc()).all()
    return render_template("admin/panel.html", users=users)


@admin_bp.route("/<int:user_id>/role", methods=["POST"])
@admin_required
def change_role(user_id):
    user = db.get_or_404(User, user_id)
    new_role = "admin" if user.role == "employee" else "employee"
    user.role = new_role
    db.session.commit()
    flash(f"{user.username} is now {new_role.capitalize()}.", "success")
    return redirect(url_for("admin.panel"))


# ── Archive ───────────────────────────────────────────────────────────────────

@admin_bp.route("/archive")
@admin_required
def archive():
    today = datetime.utcnow()
    cutoff = today - timedelta(days=ARCHIVE_DAYS)
    archived_projects  = Project.query.filter(Project.deleted_at.isnot(None)).order_by(Project.deleted_at.desc()).all()
    archived_clients   = Client.query.filter(Client.deleted_at.isnot(None)).order_by(Client.deleted_at.desc()).all()
    archived_employees = Employee.query.filter(Employee.deleted_at.isnot(None)).order_by(Employee.deleted_at.desc()).all()

    # Count how many are eligible for purge (for the button label)
    eligible = (
        Project.query.filter(Project.deleted_at < cutoff).count() +
        Client.query.filter(Client.deleted_at < cutoff).count() +
        Employee.query.filter(Employee.deleted_at < cutoff).count()
    )

    return render_template(
        "admin/archive.html",
        archived_projects=archived_projects,
        archived_clients=archived_clients,
        archived_employees=archived_employees,
        today=today,
        archive_days=ARCHIVE_DAYS,
        eligible_purge=eligible,
    )


@admin_bp.route("/archive/purge-old", methods=["POST"])
@admin_required
def purge_old():
    cutoff = datetime.utcnow() - timedelta(days=ARCHIVE_DAYS)
    purged = []
    for p in Project.query.filter(Project.deleted_at < cutoff).all():
        purged.append(f'project "{p.name}"')
        db.session.delete(p)
    for c in Client.query.filter(Client.deleted_at < cutoff).all():
        purged.append(f'client "{c.name}"')
        db.session.delete(c)
    for e in Employee.query.filter(Employee.deleted_at < cutoff).all():
        purged.append(f'employee "{e.name}"')
        db.session.delete(e)
    if purged:
        db.session.commit()
        flash(f"Permanently deleted {len(purged)} item(s): " + ", ".join(purged) + ".", "warning")
    else:
        flash("No items older than 30 days to purge.", "info")
    return redirect(url_for("admin.archive"))


@admin_bp.route("/archive/projects/<int:project_id>/restore", methods=["POST"])
@admin_required
def restore_project(project_id):
    project = db.get_or_404(Project, project_id)
    project.deleted_at = None
    db.session.commit()
    flash(f'"{project.name}" has been restored.', "success")
    return redirect(url_for("admin.archive"))


@admin_bp.route("/archive/projects/<int:project_id>/purge", methods=["POST"])
@admin_required
def purge_project(project_id):
    project = db.get_or_404(Project, project_id)
    db.session.delete(project)
    db.session.commit()
    flash(f'"{project.name}" permanently deleted.', "danger")
    return redirect(url_for("admin.archive"))


@admin_bp.route("/archive/clients/<int:client_id>/restore", methods=["POST"])
@admin_required
def restore_client(client_id):
    client = db.get_or_404(Client, client_id)
    client.deleted_at = None
    # Restore projects that were cascade-deleted with this client
    for project in client.projects:
        if project.deleted_at is not None:
            project.deleted_at = None
    db.session.commit()
    flash(f'"{client.name}" and their projects have been restored.', "success")
    return redirect(url_for("admin.archive"))


@admin_bp.route("/archive/clients/<int:client_id>/purge", methods=["POST"])
@admin_required
def purge_client(client_id):
    client = db.get_or_404(Client, client_id)
    db.session.delete(client)
    db.session.commit()
    flash(f'"{client.name}" permanently deleted.', "danger")
    return redirect(url_for("admin.archive"))


@admin_bp.route("/archive/employees/<int:employee_id>/restore", methods=["POST"])
@admin_required
def restore_employee(employee_id):
    employee = db.get_or_404(Employee, employee_id)
    employee.deleted_at = None
    db.session.commit()
    flash(f'"{employee.name}" has been restored.', "success")
    return redirect(url_for("admin.archive"))


@admin_bp.route("/archive/employees/<int:employee_id>/purge", methods=["POST"])
@admin_required
def purge_employee(employee_id):
    employee = db.get_or_404(Employee, employee_id)
    db.session.delete(employee)
    db.session.commit()
    flash(f'"{employee.name}" permanently deleted.', "danger")
    return redirect(url_for("admin.archive"))


# ── Backup ────────────────────────────────────────────────────────────────────

@admin_bp.route("/backup/download")
@admin_required
def backup_download():
    """Stream a safe online backup of the SQLite database as a file download."""
    import tempfile
    db_uri = current_app.config["SQLALCHEMY_DATABASE_URI"]
    db_path = os.path.normpath(db_uri.replace("sqlite:///", "", 1))

    # Use SQLite's online backup API — safe to run while the app is live
    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".db")
    os.close(tmp_fd)
    try:
        src = sqlite3.connect(db_path)
        dst = sqlite3.connect(tmp_path)
        src.backup(dst)
        src.close()
        dst.close()

        with open(tmp_path, "rb") as f:
            data = f.read()
    finally:
        os.unlink(tmp_path)

    buf = io.BytesIO(data)
    buf.seek(0)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    return send_file(
        buf,
        mimetype="application/octet-stream",
        as_attachment=True,
        download_name=f"nverse_backup_{timestamp}.db",
    )
