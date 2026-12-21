from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, current_user
from flask_wtf.csrf import CSRFProtect
from config import Config
import os

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to access this page."
login_manager.login_message_category = "info"
csrf = CSRFProtect()


def create_app():
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)

    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from . import models

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(models.User, int(user_id))

    # Register blueprints
    from .routes.auth import auth_bp
    from .routes.admin import admin_bp
    from .routes.main import main_bp
    from .routes.projects import projects_bp
    from .routes.employees import employees_bp
    from .routes.clients import clients_bp
    from .routes.timelog import timelog_bp
    from .routes.calendar import calendar_bp
    from .routes.tasks import tasks_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(main_bp)
    app.register_blueprint(projects_bp, url_prefix="/projects")
    app.register_blueprint(employees_bp, url_prefix="/employees")
    app.register_blueprint(clients_bp, url_prefix="/clients")
    app.register_blueprint(timelog_bp, url_prefix="/timelog")
    app.register_blueprint(calendar_bp, url_prefix="/calendar")
    app.register_blueprint(tasks_bp, url_prefix="/tasks")

    @app.context_processor
    def inject_nav_counts():
        if current_user.is_authenticated and current_user.is_admin():
            return dict(
                nav_projects=models.Project.query.filter(models.Project.deleted_at.is_(None)).count(),
                nav_employees=models.Employee.query.filter(models.Employee.deleted_at.is_(None)).count(),
                nav_clients=models.Client.query.filter(models.Client.deleted_at.is_(None)).count(),
                nav_archived=(
                    models.Project.query.filter(models.Project.deleted_at.isnot(None)).count() +
                    models.Employee.query.filter(models.Employee.deleted_at.isnot(None)).count() +
                    models.Client.query.filter(models.Client.deleted_at.isnot(None)).count()
                ),
                nav_tasks=models.AdminTask.query.filter(
                    models.AdminTask.deleted_at.is_(None),
                    models.AdminTask.status != "Done",
                ).count(),
            )
        if current_user.is_authenticated and current_user.employee:
            emp_id = current_user.employee.id
            return dict(
                nav_my_tasks=models.AdminTask.query.filter(
                    models.AdminTask.deleted_at.is_(None),
                    models.AdminTask.assigned_to_id == emp_id,
                    models.AdminTask.status != "Done",
                ).count(),
            )
        return {}

    with app.app_context():
        db.create_all()

    return app
