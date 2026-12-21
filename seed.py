"""
Seed script — populate the database with realistic test data.

Usage:
    python seed.py

To reseed from scratch, delete instance/nverse.db first then run again.
"""
from datetime import date, timedelta
from app import create_app, db
from app.models import (
    User, Employee, Credential, Client, ClientContact,
    Project, Assignment, Schedule, TimeEntry, AdminTask,
)

app = create_app()

today = date.today()

def d(offset_days):
    """Return a date relative to today."""
    return today + timedelta(days=offset_days)

with app.app_context():
    if User.query.count() > 0:
        print("Database already contains data. Skipping seed.")
        print("To reseed: delete instance/nverse.db and run again.")
        raise SystemExit(0)

    # ------------------------------------------------------------------
    # Users
    # ------------------------------------------------------------------
    admin = User(username="admin", role="admin")
    admin.set_password("admin123")

    user_sarah = User(username="sarah", role="employee")
    user_sarah.set_password("sarah123")

    user_tom = User(username="tom", role="employee")
    user_tom.set_password("tom123")

    db.session.add_all([admin, user_sarah, user_tom])
    db.session.flush()

    # ------------------------------------------------------------------
    # Employees
    # ------------------------------------------------------------------
    alex = Employee(
        user_id=admin.id,
        name="Alex Rivera",
        position="Principal Architect",
        skills="Project Management, Client Relations, Revit, AutoCAD",
        availability_hours=40,
        hourly_rate=150,
    )
    sarah = Employee(
        user_id=user_sarah.id,
        name="Sarah Chen",
        position="Senior Architect",
        skills="Revit, AutoCAD, Structural Design, 3D Modeling",
        availability_hours=40,
        hourly_rate=110,
    )
    tom = Employee(
        user_id=user_tom.id,
        name="Tom Wallace",
        position="CAD Technician",
        skills="AutoCAD, Drafting, Construction Documents",
        availability_hours=32,
        hourly_rate=75,
    )
    db.session.add_all([alex, sarah, tom])
    db.session.flush()

    # ------------------------------------------------------------------
    # Credentials
    # ------------------------------------------------------------------
    db.session.add_all([
        Credential(employee_id=alex.id, name="AIA Membership",
                   issued_date=date(2020, 6, 1), expiry_date=d(365)),
        Credential(employee_id=alex.id, name="LEED AP BD+C",
                   issued_date=date(2019, 3, 15), expiry_date=d(730)),
        Credential(employee_id=sarah.id, name="AIA Membership",
                   issued_date=date(2021, 9, 1), expiry_date=d(60)),   # expiring soon
        Credential(employee_id=sarah.id, name="NCIDQ Certificate",
                   issued_date=date(2022, 1, 10), expiry_date=d(500)),
        Credential(employee_id=tom.id, name="AutoCAD Certified User",
                   issued_date=date(2023, 5, 20), expiry_date=d(400)),
    ])

    # ------------------------------------------------------------------
    # Clients
    # ------------------------------------------------------------------
    greenfield = Client(
        name="Greenfield Properties",
        contact_name="James Whitfield",
        contact_email="james@greenfieldprops.com",
        contact_phone="(919) 555-0142",
    )
    durham_city = Client(
        name="Durham City Council",
        contact_name="Priya Mehta",
        contact_email="p.mehta@durhamcity.gov",
        contact_phone="(919) 555-0201",
    )
    summit = Client(
        name="Summit Commercial Group",
        contact_name="Derek Okafor",
        contact_email="d.okafor@summitcg.com",
        contact_phone="(984) 555-0317",
    )
    db.session.add_all([greenfield, durham_city, summit])
    db.session.flush()

    # ------------------------------------------------------------------
    # Client contacts
    # ------------------------------------------------------------------
    db.session.add_all([
        ClientContact(client_id=greenfield.id, name="Lisa Huang",
                      role="Project Manager", email="l.huang@greenfieldprops.com",
                      phone="(919) 555-0188"),
        ClientContact(client_id=durham_city.id, name="Marcus Bell",
                      role="Facilities Director", email="m.bell@durhamcity.gov",
                      phone="(919) 555-0233"),
        ClientContact(client_id=summit.id, name="Rachel Torres",
                      role="CFO", email="r.torres@summitcg.com"),
    ])

    # ------------------------------------------------------------------
    # Projects
    # ------------------------------------------------------------------
    eastwood = Project(
        client_id=greenfield.id,
        project_number="2024-001",
        name="Eastwood Mixed-Use Development",
        description=(
            "4-story mixed-use building with ground-floor retail and 32 residential units. "
            "Located in the Eastwood corridor, Durham NC."
        ),
        phase="DD",
        project_type="Multi-Family Residential",
        location="Durham, NC",
        start_date=d(-120),
        deadline=d(180),
        construction_cost=4_200_000,
        budget_hours=1200,
        priority="High",
        status="Active",
    )
    library = Project(
        client_id=durham_city.id,
        project_number="2024-002",
        name="Durham North Library Renovation",
        description=(
            "Full interior renovation of the North Branch library including ADA upgrades, "
            "new reading room, and modernised HVAC."
        ),
        phase="CD",
        project_type="Civic / Institutional",
        location="Durham, NC",
        start_date=d(-90),
        deadline=d(75),
        construction_cost=850_000,
        budget_hours=480,
        priority="Medium",
        status="Active",
    )
    summit_hq = Project(
        client_id=summit.id,
        project_number="2025-001",
        name="Summit HQ Office Fit-Out",
        description="Office tenant improvement for 12,000 sq ft headquarters space.",
        phase="SD",
        project_type="Commercial Office",
        location="Raleigh, NC",
        start_date=d(-14),
        deadline=d(240),
        construction_cost=1_100_000,
        budget_hours=600,
        priority="Medium",
        status="Active",
    )
    parkview = Project(
        client_id=greenfield.id,
        project_number="2023-004",
        name="Parkview Office Fit-Out",
        description="Office tenant improvement for 8,500 sq ft space, 3rd floor, Parkview Tower.",
        phase="Completed",
        project_type="Commercial Office",
        location="Durham, NC",
        start_date=d(-400),
        deadline=d(-60),
        construction_cost=620_000,
        budget_hours=320,
        priority="Low",
        status="Completed",
    )
    db.session.add_all([eastwood, library, summit_hq, parkview])
    db.session.flush()

    # ------------------------------------------------------------------
    # Assignments
    # ------------------------------------------------------------------
    db.session.add_all([
        Assignment(employee_id=alex.id,  project_id=eastwood.id,  hours_allocated=15, role="Project Manager"),
        Assignment(employee_id=sarah.id, project_id=eastwood.id,  hours_allocated=25, role="Lead Architect"),
        Assignment(employee_id=tom.id,   project_id=eastwood.id,  hours_allocated=20, role="CAD Technician"),
        Assignment(employee_id=alex.id,  project_id=library.id,   hours_allocated=10, role="Principal"),
        Assignment(employee_id=sarah.id, project_id=library.id,   hours_allocated=15, role="Design Architect"),
        Assignment(employee_id=tom.id,   project_id=library.id,   hours_allocated=12, role="Documentation"),
        Assignment(employee_id=alex.id,  project_id=summit_hq.id, hours_allocated=8,  role="Principal"),
        Assignment(employee_id=sarah.id, project_id=summit_hq.id, hours_allocated=20, role="Lead Architect"),
    ])

    # ------------------------------------------------------------------
    # Milestones
    # ------------------------------------------------------------------
    db.session.add_all([
        # Eastwood — DD phase, active
        Schedule(project_id=eastwood.id, milestone="Schematic Design Complete",
                 due_date=d(-60), completion_status="Complete"),
        Schedule(project_id=eastwood.id, milestone="Design Development Submission",
                 due_date=d(30),  completion_status="In Progress"),
        Schedule(project_id=eastwood.id, milestone="Construction Documents",
                 due_date=d(90),  completion_status="Not Started"),
        Schedule(project_id=eastwood.id, milestone="Permit Submission",
                 due_date=d(120), completion_status="Not Started"),
        Schedule(project_id=eastwood.id, milestone="Bid Phase Complete",
                 due_date=d(150), completion_status="Not Started"),

        # Library — CD phase, deadline approaching
        Schedule(project_id=library.id, milestone="Existing Conditions Survey",
                 due_date=d(-80), completion_status="Complete"),
        Schedule(project_id=library.id, milestone="Schematic Design Approval",
                 due_date=d(-30), completion_status="Complete"),
        Schedule(project_id=library.id, milestone="Construction Documents",
                 due_date=d(20),  completion_status="In Progress"),
        Schedule(project_id=library.id, milestone="Permit Filing",
                 due_date=d(50),  completion_status="Not Started"),

        # Summit HQ — early SD phase
        Schedule(project_id=summit_hq.id, milestone="Programming & SD Kickoff",
                 due_date=d(7),   completion_status="In Progress"),
        Schedule(project_id=summit_hq.id, milestone="Schematic Design Complete",
                 due_date=d(60),  completion_status="Not Started"),
        Schedule(project_id=summit_hq.id, milestone="DD Submission",
                 due_date=d(120), completion_status="Not Started"),
    ])

    # ------------------------------------------------------------------
    # Time entries (last 4 weeks so burn-rate calculations work)
    # ------------------------------------------------------------------
    def week_monday(offset_weeks=0):
        mon = today - timedelta(days=today.weekday())
        return mon - timedelta(weeks=offset_weeks)

    time_entries = [
        # Week -3
        TimeEntry(employee_id=alex.id,  project_id=eastwood.id,  week_of=week_monday(3), hours=14),
        TimeEntry(employee_id=sarah.id, project_id=eastwood.id,  week_of=week_monday(3), hours=24),
        TimeEntry(employee_id=tom.id,   project_id=eastwood.id,  week_of=week_monday(3), hours=18),
        TimeEntry(employee_id=alex.id,  project_id=library.id,   week_of=week_monday(3), hours=9),
        TimeEntry(employee_id=sarah.id, project_id=library.id,   week_of=week_monday(3), hours=14),
        TimeEntry(employee_id=tom.id,   project_id=library.id,   week_of=week_monday(3), hours=11),
        # Week -2
        TimeEntry(employee_id=alex.id,  project_id=eastwood.id,  week_of=week_monday(2), hours=15),
        TimeEntry(employee_id=sarah.id, project_id=eastwood.id,  week_of=week_monday(2), hours=25),
        TimeEntry(employee_id=tom.id,   project_id=eastwood.id,  week_of=week_monday(2), hours=20),
        TimeEntry(employee_id=alex.id,  project_id=library.id,   week_of=week_monday(2), hours=10),
        TimeEntry(employee_id=sarah.id, project_id=library.id,   week_of=week_monday(2), hours=16),
        TimeEntry(employee_id=tom.id,   project_id=library.id,   week_of=week_monday(2), hours=12),
        TimeEntry(employee_id=alex.id,  project_id=summit_hq.id, week_of=week_monday(2), hours=6),
        TimeEntry(employee_id=sarah.id, project_id=summit_hq.id, week_of=week_monday(2), hours=18),
        # Week -1
        TimeEntry(employee_id=alex.id,  project_id=eastwood.id,  week_of=week_monday(1), hours=16),
        TimeEntry(employee_id=sarah.id, project_id=eastwood.id,  week_of=week_monday(1), hours=26),
        TimeEntry(employee_id=tom.id,   project_id=eastwood.id,  week_of=week_monday(1), hours=19),
        TimeEntry(employee_id=alex.id,  project_id=library.id,   week_of=week_monday(1), hours=10),
        TimeEntry(employee_id=sarah.id, project_id=library.id,   week_of=week_monday(1), hours=15),
        TimeEntry(employee_id=tom.id,   project_id=library.id,   week_of=week_monday(1), hours=13),
        TimeEntry(employee_id=alex.id,  project_id=summit_hq.id, week_of=week_monday(1), hours=8),
        TimeEntry(employee_id=sarah.id, project_id=summit_hq.id, week_of=week_monday(1), hours=20),
    ]
    db.session.add_all(time_entries)

    # ------------------------------------------------------------------
    # Admin Tasks
    # ------------------------------------------------------------------
    db.session.add_all([
        AdminTask(
            title="Run payroll",
            category="Payroll",
            description="Process bi-weekly payroll through QuickBooks.",
            assigned_to_id=alex.id,
            due_date=d(4),
            priority="High",
            recurrence="Bi-weekly",
            status="Pending",
        ),
        AdminTask(
            title="Send invoice — Greenfield Properties (Eastwood)",
            category="Invoicing",
            description="Invoice for DD phase progress billing. Reference contract §4.2.",
            assigned_to_id=alex.id,
            due_date=d(2),
            priority="High",
            recurrence="Monthly",
            status="Pending",
        ),
        AdminTask(
            title="Send invoice — Durham City Council (Library)",
            category="Invoicing",
            assigned_to_id=alex.id,
            due_date=d(2),
            priority="High",
            recurrence="Monthly",
            status="Pending",
        ),
        AdminTask(
            title="Follow up — Summit HQ proposal",
            category="Business Development",
            description="Check in with Derek Okafor on contract execution timeline.",
            assigned_to_id=alex.id,
            due_date=d(7),
            priority="Medium",
            recurrence="None",
            status="In Progress",
        ),
        AdminTask(
            title="Renew professional liability insurance",
            category="Legal / Compliance",
            description="Annual renewal due. Get quotes from at least two brokers.",
            assigned_to_id=alex.id,
            due_date=d(45),
            priority="High",
            recurrence="Annually",
            status="Pending",
        ),
        AdminTask(
            title="File quarterly estimated taxes",
            category="Accounting",
            description="Q2 estimated payment due to IRS and NC DOR.",
            assigned_to_id=alex.id,
            due_date=d(30),
            priority="High",
            recurrence="Quarterly",
            status="Pending",
        ),
        AdminTask(
            title="Update firm portfolio / website",
            category="Marketing",
            description="Add Parkview project photos and update project list on website.",
            assigned_to_id=sarah.id,
            due_date=d(21),
            priority="Low",
            recurrence="None",
            status="Pending",
        ),
        AdminTask(
            title="Back up project files to cloud",
            category="Operations",
            description="Ensure all active project folders are synced to SharePoint.",
            assigned_to_id=tom.id,
            due_date=d(7),
            priority="Medium",
            recurrence="Monthly",
            status="Pending",
        ),
    ])

    db.session.commit()

    print("Seed complete!")
    print()
    print("  Login credentials:")
    print("  admin / admin123  — Principal Architect (full access)")
    print("  sarah / sarah123  — Senior Architect")
    print("  tom   / tom123    — CAD Technician")
    print()
    print("  Projects seeded with start/deadline dates relative to today.")
    print("  Open the calendar to see milestones and deadlines this month.")
