from errors import DomainError
from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required
from services import house_membership_service, house_request_service

house_requests_bp = Blueprint("house_requests", __name__)


@house_requests_bp.route("/house-requests")
@login_required
def list_requests():
    items = house_request_service.pending_for_lord(current_user)
    pending_nobles = house_membership_service.list_pending_nobles(current_user)
    pending_houses = house_membership_service.list_pending_houses_for_head(current_user)

    return render_template("house_requests/house_requests.html", requests=items, pending_nobles=pending_nobles, pending_houses=pending_houses)


@house_requests_bp.route("/house-requests/<int:request_id>/accept", methods=["POST"])
@login_required
def accept(request_id):
    return _decide_knight(request_id, accept=True)


@house_requests_bp.route("/house-requests/<int:request_id>/decline", methods=["POST"])
@login_required
def decline(request_id):
    return _decide_knight(request_id, accept=False)


@house_requests_bp.route("/house-requests/nobles/<int:noble_id>/accept", methods=["POST"])
@login_required
def accept_noble(noble_id):
    return _decide_noble(noble_id, accept=True)


@house_requests_bp.route("/house-requests/nobles/<int:noble_id>/decline", methods=["POST"])
@login_required
def decline_noble(noble_id):
    return _decide_noble(noble_id, accept=False)


@house_requests_bp.route("/house-requests/houses/<int:house_id>/approve", methods=["POST"])
@login_required
def approve_house(house_id):
    try:
        house = house_membership_service.approve_new_house(house_id, current_user)
        if house.status == "active":
            flash(f"House {house.name} is now active!")
        else:
            flash(f"You approved House {house.name}")
    except DomainError as error:
        flash(error.message)
    return redirect(url_for("house_requests.list_requests"))


def _decide_knight(request_id, accept):
    try:
        knight = house_request_service.decide(request_id, current_user, accept)
        if accept:
            flash(f"{knight.username} is now sworn to your house")
        else:
            flash(f"{knight.username} was sent to the Wall")
    except DomainError as error:
        flash(error.message)
    return redirect(url_for("house_requests.list_requests"))


def _decide_noble(noble_id, accept):
    try:
        noble = house_membership_service.decide_noble_membership(noble_id, current_user, accept)
        if accept:
            flash(f"{noble.username} is now a confirmed noble of your house")
        else:
            flash(f"{noble.username} was sent to the Wall")
    except DomainError as error:
        flash(error.message)
    return redirect(url_for("house_requests.list_requests"))
