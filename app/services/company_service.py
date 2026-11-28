from errors import NotAllowed, ValidationError, NotFound
from extensions import db
from models import User
from repositories import company_repo, notification_repo, user_repo


def _knight_of(user: User):
    knight = company_repo.get_knight(user.id)
    if knight is None:
        raise NotAllowed("Only knights can use companies")
    return knight

def create_company(user: User, name: str, motto: str = ""):
    knight = _knight_of(user)
    name = (name or "").strip()

    if knight.company_id is not None:
        raise ValidationError("You are already in a company!")
    if not name or len(name) > 64:
        raise ValidationError("Company name must be 1-64 characters")
    if company_repo.company_name_taken(name):
        raise ValidationError("This company name is taken")

    company = company_repo.create_company(name, (motto or "").strip(), knight)
    db.session.commit()
    return company

def request_to_join(user: User, company_id: int):
    knight = _knight_of(user)
    company = company_repo.get_company(company_id)

    if company is None:
        raise ValidationError("Company not found")
    if knight.company_id is not None:
        raise ValidationError("Leave your company first")
    if company_repo.get_pending_request(knight.user_id) is not None:
        raise ValidationError("You already have a pending request")

    company_repo.create_request(knight.user_id, company.id)
    notification_repo.create_notification(
        user_id=company.leader_id,
        kind="company_request",
        text=f"{user.username} wants to join {company.name}.",
        link=f"/companies/{company.id}",
    )
    db.session.commit()

def decide_request(user: User, request_id: int, accept: bool):
    request = company_repo.get_request(request_id)
    if request is None or request.status != "pending":
        raise ValidationError("Request not found")

    company = company_repo.get_company(request.company_id)
    if company.leader_id != user.id:
        raise NotAllowed("Only the leader can decide")

    applicant = company_repo.get_knight(request.knight_id)
    if accept and applicant.company_id is None:
        company_repo.set_company(applicant, company.id)
        company_repo.decide_request(request, "accepted", user.id)
    else:
        company_repo.decide_request(request, "declined", user.id)
    db.session.commit()

def leave_company(user: User):
    knight = _knight_of(user)
    if knight.company_id is None:
        return

    company = company_repo.get_company(knight.company_id)
    if company.leader_id == knight.user_id:
        raise NotAllowed("The leader can't leave the company")

    company_repo.set_company(knight, None)
    db.session.commit()

def can_see_stats(viewer: User, target_user_id: int) -> bool:
    if viewer.id == target_user_id:
        return True
    viewer_knight = company_repo.get_knight(viewer.id)
    target_knight = company_repo.get_knight(target_user_id)
    return (
        viewer_knight is not None
        and target_knight is not None
        and viewer_knight.company_id is not None
        and viewer_knight.company_id == target_knight.company_id
    )

def company_page(user: User, company_id: int) -> dict:
    company = company_repo.get_company(company_id)
    if company is None:
        raise ValidationError("Company not found")

    viewer = company_repo.get_knight(user.id)
    is_member = viewer is not None and viewer.company_id == company.id
    is_leader = company.leader_id == user.id

    members = []
    for knight in company_repo.list_members(company.id):
        members.append({
            "name": user_repo.get_user(knight.user_id).username,
            "is_leader": knight.user_id == company.leader_id,
            "stats": knight.get_stats() if is_member else None,
        })

    requests = []
    if is_leader:
        for req in company_repo.list_pending_requests(company.id):
            requests.append({"id": req.id, "name": user_repo.get_user(req.knight_id).username})

    return {
        "company": company,
        "members": members,
        "requests": requests,
        "is_member": is_member,
        "is_leader": is_leader,
        "can_join": viewer is not None and viewer.company_id is None,
    }