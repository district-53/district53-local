from zoneinfo import ZoneInfo

from errors import ValidationError
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from models.knights import LEAGUES
from models.tournaments import DISCIPLINES, LEAGUE_GOLD_LIMITS
from repositories import inventory_repo
from services import tournament_service

tournaments_bp = Blueprint("tournaments", __name__)

@tournaments_bp.app_template_filter("kyiv_time")
def kyiv_time_filter(dt):
    return dt.astimezone(ZoneInfo("Europe/Kyiv")).strftime("%d %b %Y, %H:%M")

def render_tournaments_page(form_data=None, form_open=False):
    form_data = form_data or {}
    selected_league = form_data.get("league")
    if selected_league not in LEAGUES:
        selected_league = LEAGUES[0]

    min_gold, max_gold = LEAGUE_GOLD_LIMITS[selected_league]
    filtered_items = [
        item for item in inventory_repo.list_items()
        if min_gold <= item.price <= max_gold
    ]
    
    items = tournament_service.get_tournaments(current_user)
    return render_template(
        "tournaments/tournaments.html",
        tournaments=items,
        disciplines=DISCIPLINES,
        leagues=LEAGUES,
        gold_limits=LEAGUE_GOLD_LIMITS,
        selected_league=selected_league,
        catalogue_items=filtered_items,
        form_data=form_data,
        form_open=form_open,
    )

@tournaments_bp.route("/tournaments")
@login_required
def list_tournaments():
    if request.args.get("league") in LEAGUES:
        return render_tournaments_page(form_data=request.args, form_open=True)
    return render_tournaments_page()


@tournaments_bp.route("/tournaments/create", methods=["POST"])
@login_required
def create_tournament():
    name = request.form.get("name", "").strip()
    discipline = request.form.get("discipline", "")
    league = request.form.get("league", "")
    starts_date = request.form.get("starts_date", "")
    starts_hour = request.form.get("starts_hour", "")
    starts_minute = request.form.get("starts_minute", "")
    starts_at = f"{starts_date}T{starts_hour}:{starts_minute}" if starts_date else ""

    gold = request.form.get("gold_reward", "0").strip()
    item_id = request.form.get("item_id", "").strip()

    try:
        gold_reward = int(gold) if gold else 0
        item_id = int(item_id) if item_id else None
    except ValueError:
        flash("Invalid prize values", "error")
        return render_tournaments_page(form_data=request.form, form_open=True)

    try:
        tournament_service.create_tournament(
            current_user.id,
            name,
            discipline,
            league,
            starts_at,
            gold_reward=gold_reward,
            item_id=item_id
        )
        flash("Tournament created!", "success")
        return redirect(url_for("tournaments.list_tournaments"))
    except ValidationError as err:
        flash(str(err), "error")
        return render_tournaments_page(form_data=request.form, form_open=True)




@tournaments_bp.route("/tournaments/<int:tournament_id>/join", methods=["POST"])
@login_required
def join_tournament(tournament_id):
    try:
        tournament_service.join_tournament(current_user.id, tournament_id)
        flash("You have joined the tournament!", "success")
    except ValidationError as err:
        flash(str(err), "error")

    return redirect(url_for("tournaments.list_tournaments"))


@tournaments_bp.route("/tournaments/<int:tournament_id>")
@login_required
def view_tournament(tournament_id):
    page = tournament_service.get_tournament_page(tournament_id, current_user)
    return render_template("tournaments/tournament_detail.html", **page)