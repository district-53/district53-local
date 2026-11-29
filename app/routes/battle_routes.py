from errors import DomainError
from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required
from services import battle_service


battle_bp = Blueprint("battle", __name__)


@battle_bp.route("/battles/<int:battle_id>")
@login_required
def view_battle(battle_id):
    page = battle_service.battle_page(current_user, battle_id)
    return render_template("battles/battle.html", **page)

@battle_bp.route("/battles/<int:battle_id>/accept", methods=["POST"])
@login_required
def accept(battle_id):
    try:
        battle_service.accept(current_user, battle_id)
    except DomainError as error:
        flash(error.message)
    return redirect(url_for("battle.view_battle", battle_id=battle_id))


@battle_bp.route("/battles/<int:battle_id>/decline", methods=["POST"])
@login_required
def decline(battle_id):
    try:
        battle_service.decline(current_user, battle_id)
        flash("Duel declined")
    except DomainError as error:
        flash(error.message)
    return redirect(url_for("battle.view_battle", battle_id=battle_id))