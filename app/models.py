from . import db
from datetime import datetime, date, timezone, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False, default="employee")

    employee = db.relationship("Employee", back_populates="user", uselist=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_admin(self):
        return self.role == "admin"

    def __repr__(self):
        return f"<User {self.username}>"


class Client(db.Model):
    __tablename__ = "clients"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    contact_name = db.Column(db.String(150))
    contact_email = db.Column(db.String(150))
    contact_phone = db.Column(db.String(50))
    deleted_at = db.Column(db.DateTime, nullable=True)

    projects = db.relationship("Project", back_populates="client", cascade="all, delete-orphan")
    contacts = db.relationship("ClientContact", back_populates="client", cascade="all, delete-orphan",
                               order_by="ClientContact.name")

    def __repr__(self):
        return f"<Client {self.name}>"


class ClientContact(db.Model):
    __tablename__ = "client_contacts"

    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey("clients.id"), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(100))
    email = db.Column(db.String(150))
    phone = db.Column(db.String(50))

    client = db.relationship("Client", back_populates="contacts")

    def __repr__(self):
        return f"<ClientContact {self.name}>"


class Employee(db.Model):
    __tablename__ = "employees"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, unique=True)
    name = db.Column(db.String(150), nullable=False)
    position = db.Column(db.String(100))
    skills = db.Column(db.String(255))
    availability_hours = db.Column(db.Integer, nullable=False, default=40)
    hourly_rate = db.Column(db.Integer)  # $/hr
    deleted_at = db.Column(db.DateTime, nullable=True)

    user = db.relationship("User", back_populates="employee")
    assignments = db.relationship("Assignment", back_populates="employee", cascade="all, delete-orphan")
    credentials = db.relationship("Credential", back_populates="employee", cascade="all, delete-orphan",
                                  order_by="Credential.expiry_date")
    time_entries = db.relationship("TimeEntry", back_populates="employee", cascade="all, delete-orphan")
    admin_tasks = db.relationship("AdminTask", back_populates="assigned_to")

    @property
    def total_allocated_hours(self):
        return sum(a.hours_allocated for a in self.assignments)

    @property
    def utilization_pct(self):
        if not self.availability_hours:
            return 0
        return min(int(self.total_allocated_hours / self.availability_hours * 100), 100)

    def hours_logged_last_n_weeks(self, n=4):
        cutoff = date.today() - timedelta(weeks=n)
        return sum(e.hours for e in self.time_entries if e.week_of >= cutoff)

    def __repr__(self):
        return f"<Employee {self.name}>"


class Credential(db.Model):
    __tablename__ = "credentials"

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    issued_date = db.Column(db.Date)
    expiry_date = db.Column(db.Date)

    employee = db.relationship("Employee", back_populates="credentials")

    @property
    def is_expired(self):
        return bool(self.expiry_date and self.expiry_date < date.today())

    @property
    def expiring_soon(self):
        return bool(
            self.expiry_date
            and not self.is_expired
            and self.expiry_date <= date.today() + timedelta(days=90)
        )

    def __repr__(self):
        return f"<Credential {self.name}>"


class Project(db.Model):
    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey("clients.id"), nullable=False)

    # Identity
    project_number = db.Column(db.String(20), unique=True, nullable=True, index=True)
    name = db.Column(db.String(150), nullable=False)
    project_type = db.Column(db.String(100))
    location = db.Column(db.String(200))
    description = db.Column(db.Text)

    # Status & scheduling
    phase = db.Column(db.String(50), default="Schematic Design")
    status = db.Column(db.String(50), default="Active")
    priority = db.Column(db.String(50), default="Medium")
    start_date = db.Column(db.Date)
    deadline = db.Column(db.Date)

    # Fee & budget
    construction_cost = db.Column(db.Integer)   # est. construction cost ($)
    fee_budget = db.Column(db.Integer)          # architect's fee budget ($)
    budget_hours = db.Column(db.Integer)        # fee budget in hours

    deleted_at = db.Column(db.DateTime, nullable=True)

    client = db.relationship("Client", back_populates="projects")
    assignments = db.relationship("Assignment", back_populates="project", cascade="all, delete-orphan")
    schedules = db.relationship("Schedule", back_populates="project", cascade="all, delete-orphan")
    time_entries = db.relationship("TimeEntry", back_populates="project", cascade="all, delete-orphan")

    # ── Weekly allocation ────────────────────────────────────────────────────

    @property
    def weekly_hours(self):
        """Total hours/week currently allocated across all team members."""
        return sum(a.hours_allocated for a in self.assignments)

    @property
    def weekly_fee(self):
        """Approximate weekly fee spend based on employee billing rates."""
        return sum(
            a.hours_allocated * a.employee.hourly_rate
            for a in self.assignments
            if a.employee.hourly_rate
        )

    # ── Logged hours ─────────────────────────────────────────────────────────

    @property
    def hours_logged(self):
        """Total hours logged against this project by all team members."""
        return sum(e.hours for e in self.time_entries)

    @property
    def budget_remaining(self):
        if self.budget_hours is None:
            return None
        return max(self.budget_hours - self.hours_logged, 0)

    @property
    def budget_pct_used(self):
        if not self.budget_hours:
            return 0
        return min(int(self.hours_logged / self.budget_hours * 100), 100)

    @property
    def fee_earned(self):
        """Total fee earned based on logged hours × each employee's billing rate."""
        return sum(
            e.hours * e.employee.hourly_rate
            for e in self.time_entries
            if e.employee.hourly_rate
        )

    @property
    def fee_remaining(self):
        if self.fee_budget is None:
            return None
        return max(self.fee_budget - self.fee_earned, 0)

    @property
    def fee_pct_used(self):
        if not self.fee_budget:
            return 0
        return min(int(self.fee_earned / self.fee_budget * 100), 100)

    # ── Duration forecasting ─────────────────────────────────────────────────

    @property
    def actual_burn_rate(self):
        """Average hours/week logged over the project's life, or None if no data."""
        if not self.start_date or not self.time_entries:
            return None
        weeks_elapsed = max((date.today() - self.start_date).days / 7, 1)
        return round(self.hours_logged / weeks_elapsed, 1)

    @property
    def effective_burn_rate(self):
        """Use actual burn rate if available, otherwise fall back to allocation."""
        return self.actual_burn_rate or self.weekly_hours or None

    @property
    def projected_end_date(self):
        """Projected completion date based on remaining budget and burn rate."""
        remaining = self.budget_remaining
        burn = self.effective_burn_rate
        if remaining is None or not burn:
            return None
        weeks_left = remaining / burn
        return date.today() + timedelta(weeks=weeks_left)

    @property
    def weeks_of_budget(self):
        """Weeks of budget remaining at current burn rate."""
        remaining = self.budget_remaining
        burn = self.effective_burn_rate
        if remaining is None or not burn:
            return None
        return round(remaining / burn, 1)

    @property
    def display_name(self):
        return self.name

    def __repr__(self):
        return f"<Project {self.display_name}>"


class Assignment(db.Model):
    __tablename__ = "assignments"
    __table_args__ = (db.UniqueConstraint("employee_id", "project_id", name="uq_assignment_employee_project"),)

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)
    hours_allocated = db.Column(db.Integer, nullable=False, default=0)
    role = db.Column(db.String(100))
    date_assigned = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    employee = db.relationship("Employee", back_populates="assignments")
    project = db.relationship("Project", back_populates="assignments")

    def __repr__(self):
        return f"<Assignment {self.employee_id} → {self.project_id}>"


class Schedule(db.Model):
    __tablename__ = "schedules"

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)
    milestone = db.Column(db.String(150), nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    completion_status = db.Column(db.String(50), default="Not Started")

    project = db.relationship("Project", back_populates="schedules")

    def __repr__(self):
        return f"<Schedule {self.milestone}>"


class TimeEntry(db.Model):
    """Hours logged by an employee against a project for a given week."""
    __tablename__ = "time_entries"
    __table_args__ = (
        db.UniqueConstraint("employee_id", "project_id", "week_of", name="uq_time_entry"),
    )

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)
    week_of = db.Column(db.Date, nullable=False)   # always the Monday of the week
    hours = db.Column(db.Integer, nullable=False, default=0)
    notes = db.Column(db.String(255))

    employee = db.relationship("Employee", back_populates="time_entries")
    project = db.relationship("Project", back_populates="time_entries")

    def __repr__(self):
        return f"<TimeEntry {self.employee_id} / {self.project_id} / {self.week_of} = {self.hours}h>"


import calendar as _calendar


class AdminTask(db.Model):
    """Non-project administrative tasks — payroll, invoicing, BD, etc."""
    __tablename__ = "admin_tasks"

    CATEGORIES = [
        "Payroll",
        "Invoicing",
        "Business Development",
        "HR / Staffing",
        "Accounting",
        "Marketing",
        "Operations",
        "Legal / Compliance",
        "Other",
    ]

    RECURRENCES = ["None", "Weekly", "Bi-weekly", "Monthly", "Quarterly", "Annually"]

    id            = db.Column(db.Integer, primary_key=True)
    title         = db.Column(db.String(200), nullable=False)
    description   = db.Column(db.Text)
    category      = db.Column(db.String(100), nullable=False, default="Other")
    assigned_to_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=True)
    due_date      = db.Column(db.Date)
    priority      = db.Column(db.String(50), default="Medium")
    status        = db.Column(db.String(50), default="Pending")   # Pending | In Progress | Done
    recurrence    = db.Column(db.String(50), default="None")
    created_at    = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at  = db.Column(db.DateTime, nullable=True)
    deleted_at    = db.Column(db.DateTime, nullable=True)

    assigned_to = db.relationship("Employee", back_populates="admin_tasks")

    @property
    def is_overdue(self):
        return bool(self.due_date and self.due_date < date.today() and self.status != "Done")

    @property
    def days_until_due(self):
        if not self.due_date:
            return None
        return (self.due_date - date.today()).days

    def next_due_date(self):
        """Return the next due date based on recurrence, or None."""
        if not self.due_date or self.recurrence in (None, "None"):
            return None
        d = self.due_date
        if self.recurrence == "Weekly":
            return d + timedelta(weeks=1)
        if self.recurrence == "Bi-weekly":
            return d + timedelta(weeks=2)
        if self.recurrence == "Monthly":
            m, y = (d.month % 12) + 1, d.year + (1 if d.month == 12 else 0)
            return date(y, m, min(d.day, _calendar.monthrange(y, m)[1]))
        if self.recurrence == "Quarterly":
            m = d.month + 3
            y = d.year + (m - 1) // 12
            m = ((m - 1) % 12) + 1
            return date(y, m, min(d.day, _calendar.monthrange(y, m)[1]))
        if self.recurrence == "Annually":
            y = d.year + 1
            return date(y, d.month, min(d.day, _calendar.monthrange(y, d.month)[1]))
        return None

    def __repr__(self):
        return f"<AdminTask {self.title}>"
