from flask import Blueprint, request
from flask_login import current_user, login_required
from services import live_service

live_bp = Blueprint("live", __name__)


@live_bp.route("/live")
@login_required
def live():
    return live_service.get_state(
        current_user,
        battle_id=request.args.get("battle", type=int),
        tournament_id=request.args.get("tournament", type=int),
    )
