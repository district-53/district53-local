from errors import DomainError
from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required
from services import house_request_service

house_requests_bp = Blueprint("house_requests", __name__)


@house_requests_bp.route("/house-requests")
@login_required
def list_requests():
    items = house_request_service.pending_for_lord(current_user)
    return render_template("house_requests/house_requests.html", requests=items)


@house_requests_bp.route("/house-requests/<int:request_id>/accept", methods=["POST"])
@login_required
def accept(request_id):
    return _decide(request_id, accept=True)


@house_requests_bp.route("/house-requests/<int:request_id>/decline", methods=["POST"])
@login_required
def decline(request_id):
    return _decide(request_id, accept=False)


def _decide(request_id, accept):
    try:
        knight = house_request_service.decide(request_id, current_user, accept)
        if accept:
            flash(f"{knight.username} is now sworn to your house")
        else:
            flash(f"{knight.username} was sent to the Wall")
    except DomainError as error:
        flash(error.message)
    return redirect(url_for("house_requests.list_requests"))
