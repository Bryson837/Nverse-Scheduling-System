from datetime import datetime, timezone
from flask import Blueprint, render_template, redirect, url_for, flash
from .. import db
from ..models import Client, ClientContact, Project
from ..forms import ClientForm, ClientContactForm
from ..utils import admin_required

clients_bp = Blueprint("clients", __name__)


@clients_bp.route("/")
@admin_required
def list():
    clients = Client.query.filter(Client.deleted_at.is_(None)).order_by(Client.name.asc()).all()
    return render_template("clients/list.html", clients=clients)


@clients_bp.route("/<int:client_id>")
@admin_required
def detail(client_id):
    client = db.get_or_404(Client, client_id)
    form = ClientContactForm()
    return render_template("clients/detail.html", client=client, form=form)


@clients_bp.route("/add", methods=["GET", "POST"])
@admin_required
def add():
    form = ClientForm()
    if form.validate_on_submit():
        client = Client(
            name=form.name.data,
            contact_name=form.contact_name.data,
            contact_email=form.contact_email.data,
            contact_phone=form.contact_phone.data,
        )
        db.session.add(client)
        db.session.commit()
        flash("Client added.", "success")
        return redirect(url_for("clients.detail", client_id=client.id))
    return render_template("clients/form.html", form=form, edit_mode=False)


@clients_bp.route("/<int:client_id>/edit", methods=["GET", "POST"])
@admin_required
def edit(client_id):
    client = db.get_or_404(Client, client_id)
    form = ClientForm(obj=client)
    if form.validate_on_submit():
        client.name = form.name.data
        client.contact_name = form.contact_name.data
        client.contact_email = form.contact_email.data
        client.contact_phone = form.contact_phone.data
        db.session.commit()
        flash("Client updated.", "success")
        return redirect(url_for("clients.detail", client_id=client.id))
    return render_template("clients/form.html", form=form, edit_mode=True, client=client)


@clients_bp.route("/<int:client_id>/delete", methods=["POST"])
@admin_required
def delete(client_id):
    client = db.get_or_404(Client, client_id)
    now = datetime.now(timezone.utc)
    client.deleted_at = now
    # Cascade soft-delete to the client's projects
    for project in client.projects:
        if project.deleted_at is None:
            project.deleted_at = now
    db.session.commit()
    flash(f'"{client.name}" and their projects moved to archive. Restore from Admin → Archive.', "warning")
    return redirect(url_for("clients.list"))


@clients_bp.route("/<int:client_id>/contacts/add", methods=["POST"])
@admin_required
def add_contact(client_id):
    db.get_or_404(Client, client_id)
    form = ClientContactForm()
    if form.validate_on_submit():
        contact = ClientContact(
            client_id=client_id,
            name=form.name.data,
            role=form.role.data,
            email=form.email.data or None,
            phone=form.phone.data or None,
        )
        db.session.add(contact)
        db.session.commit()
        flash("Contact added.", "success")
    return redirect(url_for("clients.detail", client_id=client_id))


@clients_bp.route("/<int:client_id>/contacts/<int:contact_id>/delete", methods=["POST"])
@admin_required
def delete_contact(client_id, contact_id):
    contact = db.get_or_404(ClientContact, contact_id)
    db.session.delete(contact)
    db.session.commit()
    flash("Contact removed.", "success")
    return redirect(url_for("clients.detail", client_id=client_id))
