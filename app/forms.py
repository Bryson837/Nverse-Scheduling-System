from flask_wtf import FlaskForm
from wtforms import (
    StringField, PasswordField, SubmitField, SelectField,
    DateField, IntegerField, TextAreaField,
)
from wtforms.validators import DataRequired, Length, EqualTo, Optional, NumberRange, Email, ValidationError

PROJECT_PHASES = [
    ("Pre-Design", "Pre-Design"),
    ("Schematic Design", "Schematic Design (SD)"),
    ("Design Development", "Design Development (DD)"),
    ("Construction Documents", "Construction Documents (CD)"),
    ("Bidding", "Bidding / Negotiation"),
    ("Construction Administration", "Construction Administration (CA)"),
    ("Completed", "Completed"),
]

PROJECT_TYPES = [
    ("", "— Select type —"),
    ("Commercial", "Commercial"),
    ("Residential", "Residential"),
    ("Institutional", "Institutional"),
    ("Mixed-Use", "Mixed-Use"),
    ("Interior", "Interior"),
    ("Industrial", "Industrial"),
    ("Landscape / Site", "Landscape / Site"),
    ("Historic Preservation", "Historic Preservation"),
    ("Other", "Other"),
]

CONTACT_ROLES = [
    ("Owner", "Owner"),
    ("Owner's Rep", "Owner's Rep"),
    ("General Contractor", "General Contractor"),
    ("Project Manager", "Project Manager"),
    ("Civil Engineer", "Civil Engineer"),
    ("Structural Engineer", "Structural Engineer"),
    ("MEP Engineer", "MEP Engineer"),
    ("Other", "Other"),
]

def _safe_strip(val):
    return val.strip() if isinstance(val, str) else val

_strip = [_safe_strip]


class LoginForm(FlaskForm):
    username = StringField("Username", filters=_strip, validators=[DataRequired(), Length(min=3, max=100)])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Log In")


class RegistrationForm(FlaskForm):
    username = StringField("Username", filters=_strip, validators=[DataRequired(), Length(min=3, max=100)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8, message="Password must be at least 8 characters.")])
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match.")]
    )
    submit = SubmitField("Create Account")


class ChangeRoleForm(FlaskForm):
    role = SelectField(
        "Role",
        choices=[("admin", "Admin"), ("employee", "Employee")],
        validators=[DataRequired()],
    )
    submit = SubmitField("Update Role")


class EmployeeForm(FlaskForm):
    user_id = SelectField("Linked User Account", coerce=int)
    name = StringField("Full Name", filters=_strip, validators=[DataRequired(), Length(max=150)])
    position = StringField("Position / Title", filters=_strip, validators=[Optional(), Length(max=100)])
    skills = StringField("Skills", filters=_strip, validators=[Optional(), Length(max=255)])
    availability_hours = IntegerField(
        "Weekly Hours Available",
        validators=[DataRequired(), NumberRange(min=0, max=168)],
        default=40,
    )
    hourly_rate = IntegerField(
        "Billing Rate ($/hr)",
        validators=[Optional(), NumberRange(min=0)],
    )
    submit = SubmitField("Save Employee")


class ClientForm(FlaskForm):
    name = StringField("Company / Client Name", filters=_strip, validators=[DataRequired(), Length(max=150)])
    contact_name = StringField("Primary Contact Name", filters=_strip, validators=[Optional(), Length(max=150)])
    contact_email = StringField("Primary Contact Email", filters=_strip, validators=[Optional(), Email(), Length(max=150)])
    contact_phone = StringField("Primary Contact Phone", filters=_strip, validators=[Optional(), Length(max=50)])
    submit = SubmitField("Save Client")


class ClientContactForm(FlaskForm):
    name = StringField("Contact Name", filters=_strip, validators=[DataRequired(), Length(max=150)])
    role = SelectField("Role", choices=CONTACT_ROLES)
    email = StringField("Email", filters=_strip, validators=[Optional(), Email(), Length(max=150)])
    phone = StringField("Phone", filters=_strip, validators=[Optional(), Length(max=50)])
    submit = SubmitField("Add Contact")


class ProjectForm(FlaskForm):
    client_id = SelectField("Client", coerce=int, validators=[DataRequired()])
    project_number = StringField("Project Number", filters=_strip, validators=[Optional(), Length(max=20)])
    name = StringField("Project Name", filters=_strip, validators=[DataRequired(), Length(max=150)])
    project_type = SelectField("Project Type", choices=PROJECT_TYPES, validators=[Optional()])
    location = StringField("Location / Address", filters=_strip, validators=[Optional(), Length(max=200)])
    description = TextAreaField("Description / Scope Notes", filters=_strip, validators=[Optional(), Length(max=2000)])
    phase = SelectField("Current Phase", choices=PROJECT_PHASES, validators=[DataRequired()])
    start_date = DateField("Start Date", validators=[Optional()], format="%Y-%m-%d")
    deadline = DateField("Deadline", validators=[Optional()], format="%Y-%m-%d")
    priority = SelectField(
        "Priority",
        choices=[("Low", "Low"), ("Medium", "Medium"), ("High", "High")],
        validators=[DataRequired()],
    )
    status = SelectField(
        "Status",
        choices=[("Active", "Active"), ("On Hold", "On Hold"), ("Completed", "Completed")],
        validators=[DataRequired()],
    )
    construction_cost = IntegerField(
        "Est. Construction Cost ($)",
        validators=[Optional(), NumberRange(min=0)],
    )
    fee_budget = IntegerField(
        "Architect's Fee Budget ($)",
        validators=[Optional(), NumberRange(min=0)],
    )
    budget_hours = IntegerField(
        "Fee Budget (hours)",
        validators=[Optional(), NumberRange(min=0)],
    )
    submit = SubmitField("Save Project")

    def validate_deadline(self, field):
        if field.data and self.start_date.data and field.data < self.start_date.data:
            raise ValidationError("Deadline cannot be before the start date.")


class AssignmentForm(FlaskForm):
    employee_id = SelectField("Employee", coerce=int, validators=[DataRequired()])
    hours_allocated = IntegerField(
        "Hours Allocated per Week",
        validators=[DataRequired(), NumberRange(min=1)],
        default=20,
    )
    role = StringField("Role on Project", filters=_strip, validators=[Optional(), Length(max=100)])
    submit = SubmitField("Assign Employee")


class ScheduleForm(FlaskForm):
    milestone = StringField("Milestone", filters=_strip, validators=[DataRequired(), Length(max=150)])
    due_date = DateField("Due Date", validators=[DataRequired()], format="%Y-%m-%d")
    completion_status = SelectField(
        "Status",
        choices=[
            ("Not Started", "Not Started"),
            ("In Progress", "In Progress"),
            ("Complete", "Complete"),
        ],
        validators=[DataRequired()],
    )
    submit = SubmitField("Save Milestone")


class AdminTaskForm(FlaskForm):
    title = StringField("Task Title", filters=_strip, validators=[DataRequired(), Length(max=200)])
    category = SelectField("Category", validators=[DataRequired()])
    description = TextAreaField("Notes / Description", filters=_strip, validators=[Optional(), Length(max=2000)])
    assigned_to_id = SelectField("Assign To", coerce=int)
    due_date = DateField("Due Date", validators=[Optional()], format="%Y-%m-%d")
    priority = SelectField(
        "Priority",
        choices=[("Low", "Low"), ("Medium", "Medium"), ("High", "High")],
        validators=[DataRequired()],
    )
    recurrence = SelectField(
        "Recurrence",
        choices=[("None", "Does not repeat"), ("Weekly", "Weekly"),
                 ("Bi-weekly", "Every 2 weeks"), ("Monthly", "Monthly"),
                 ("Quarterly", "Quarterly"), ("Annually", "Annually")],
        validators=[DataRequired()],
    )
    submit = SubmitField("Save Task")


class CredentialForm(FlaskForm):
    name = StringField("Credential / License", filters=_strip, validators=[DataRequired(), Length(max=150)])
    issued_date = DateField("Issue Date", validators=[Optional()], format="%Y-%m-%d")
    expiry_date = DateField("Expiry Date", validators=[Optional()], format="%Y-%m-%d")
    submit = SubmitField("Add Credential")

    def validate_expiry_date(self, field):
        if field.data and self.issued_date.data and field.data < self.issued_date.data:
            raise ValidationError("Expiry date cannot be before the issue date.")
