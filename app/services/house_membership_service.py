from errors import ForbiddenError, NotFoundError, ValidationError
from extensions import db
from models import House, User
from models.houses import REQUIRED_HEAD_APPROVALS
from repositories import house_repo, user_repo
from services import notification_service
from services.exile_service import send_to_wall

#check if user is active head of house_id, return house if yes, raise ForbiddenError if not
def _require_house_head(user: User, house_id: int) -> House: 
    if not user.is_authenticated or user.is_exiled or user.role != "noble":
        raise ForbiddenError("Only an active house head can perform this action")

    head_house = house_repo.get_active_head_house_for_user(user.id)
    if head_house is None or head_house.id != house_id:
        raise ForbiddenError("You are not the active head of this house")
    
    return head_house


def list_pending_nobles(head_user: User) -> list[User]:
    head_house = house_repo.get_active_head_house_for_user(head_user.id)
    if head_house is None:
        return []
    return user_repo.list_pending_nobles_for_house(head_house.id)


def decide_noble_membership(noble_id: int, head_user: User, accept: bool) -> User:
    noble = user_repo.get_user(noble_id)
    if noble is None or noble.role != "noble" or noble.house_id is None:
        raise NotFoundError("Noble membership request not found")

    house = _require_house_head(head_user, noble.house_id)

    if noble.house_status != "pending":
        raise ValidationError("This noble membership is already resolved")

    if accept:
        noble.house_status = "active"
        notification_service.create(
            user_id=noble.id,
            kind="house_membership",
            text=f"Lord {head_user.username} confirmed your membership in House {house.name}",
            link="/book",
        )
    else:
        noble.house_id = None
        noble.house_status = "active"
        send_to_wall(noble, exiled_by=head_user.id)

    db.session.commit()
    return noble


def list_pending_houses_for_head(head_user: User) -> list[dict]:
    approver_house = house_repo.get_active_head_house_for_user(head_user.id)
    if approver_house is None:
        return []

    items = []
    for house in house_repo.list_pending_houses():
        # Голова власного pending-дому не може голосувати за свій дім
        if house.head_user_id == head_user.id or house.id == approver_house.id:
            continue
        approvals_count = house_repo.count_house_approvals(house.id)
        already_approved = house_repo.has_user_approved_house(house.id, head_user.id)
        items.append({
            "house": house,
            "head_to_be": user_repo.get_user(house.head_user_id) if house.head_user_id else None,
            "approvals_count": approvals_count,
            "required_approvals": REQUIRED_HEAD_APPROVALS,
            "already_approved": already_approved,
        })
    return items

#approve a new house, only active heads of other houses can approve
def approve_new_house(house_id: int, approver_user: User) -> House:

    approver_house = house_repo.get_active_head_house_for_user(approver_user.id)
    if approver_house is None:
        raise ForbiddenError("Only active heads of other houses can approve a new house")

    target_house = house_repo.get_house(house_id)
    if target_house is None:
        raise NotFoundError("House not found")

    if target_house.status != "pending":
        raise ValidationError("This house is already active")

    if target_house.id == approver_house.id or target_house.head_user_id == approver_user.id:
        raise ForbiddenError("A house head cannot approve their own house")

    if house_repo.has_user_approved_house(target_house.id, approver_user.id):
        raise ValidationError("You have already approved this house")

    house_repo.add_house_approval(
        house_id=target_house.id,
        approver_user_id=approver_user.id,
        approver_house_id=approver_house.id,
    )
    db.session.flush()

    approvals_count = house_repo.count_house_approvals(target_house.id)
    if approvals_count >= REQUIRED_HEAD_APPROVALS:
        target_house.status = "active"
        if target_house.head_user_id is not None:
            head_to_be = user_repo.get_user(target_house.head_user_id)
            if head_to_be is not None:
                head_to_be.house_status = "active"
                notification_service.create(
                    user_id=head_to_be.id,
                    kind="house_approved",
                    text=f"House {target_house.name} received {REQUIRED_HEAD_APPROVALS} approvals and is now active",
                    link="/book",
                )

    db.session.commit()
    return target_house