from errors import ValidationError
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from repositories import company_repo
from services import company_service

company_bp = Blueprint("companies", __name__)

@company_bp.route("/companies", methods=["GET"])
@login_required
def list_companies():
    return render_template("companies/list.html", companies=company_repo.list_companies())

@company_bp.route("/companies", methods=["POST"])
@login_required
def create_company():
    try:
        company = company_service.create_company(
            current_user, request.form.get("name"), request.form.get("motto")
        )
    except ValidationError as error:
        flash(str(error), "error")
        return redirect(url_for("companies.list_companies"))
    return redirect(url_for("companies.company", company_id=company.id))

@company_bp.route("/companies/<int:company_id>", methods=["GET"])
@login_required
def company(company_id):
    page = company_service.company_page(current_user, company_id)
    return render_template("companies/company.html", **page)

@company_bp.route("/companies/<int:company_id>/join", methods=["POST"])
@login_required
def join(company_id):
    try:
        company_service.request_to_join(current_user, company_id)
        flash("Request sent to the leader.", "success")
    except ValidationError as error:
        flash(str(error), "error")
    return redirect(url_for("companies.company", company_id=company_id))

@company_bp.route("/companies/leave", methods=["POST"])
@login_required
def leave():
    company_service.leave_company(current_user)
    return redirect(url_for("companies.list_companies"))

@company_bp.route("/companies/requests/<int:request_id>/<decision>", methods=["POST"])
@login_required
def decide(request_id, decision):
    company_service.decide_request(current_user, request_id, accept=(decision == "accept"))
    return redirect(request.referrer or url_for("companies.list_companies"))
