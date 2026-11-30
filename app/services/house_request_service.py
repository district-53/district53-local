from datetime import timedelta

from errors import NotAllowed, ValidationError
from extensions import db
from models import User
from models.utils import now
from repositories import house_repo, house_request_repo, user_repo
from services import notification_service
from services.exile_service import send_to_wall, to_exile

REQUEST_TTL = timedelta(hours=24)

def _cutoff():
    return now() - REQUEST_TTL


def is_freelancer(user) -> bool:
    return user.role == "knight" and user.house_id is None and not user.is_exiled



def create_request(knight: User, house_id: int, created_at=None):
    request = house_request_repo.create(knight.id, house_id, created_at=created_at)
    for lord_id in house_request_repo.list_lord_ids(house_id):
        notification_service.create(
            user_id=lord_id,
            kind="house_request",
            text=f"{knight.username} ask to serve your house",
            link="/house-requests",
        )
    return request



def pending_for_lord(lord: User) -> list[dict]:
    expire_overdue()

    deadline_base = now()
    result = []
    for request, knight_user, knight in house_request_repo.list_pending_by_house(lord.house_id, _cutoff()):
        left = request.created_at + REQUEST_TTL - deadline_base
        result.append({
            "request": request,
            "person": knight_user,
            "knight": knight,
            "stats": knight.get_stats(),
            "hours_left": max(int(left.total_seconds() // 3600), 0),
        })
    return result


def decide(request_id: int, lord: User, accept: bool):
    request = house_request_repo.get(request_id)
    if accept:
        status = "accepted"
    else:
        status = "declined"
    if not house_request_repo.decide_if_pending(request.id, lord.house_id, status, lord.id, _cutoff()):
        db.session.rollback()
        raise ValidationError("This request was already decided or has expired")

    knight = user_repo.get_user(request.user_id)
    house = house_repo.get_house(request.house_id)
    if accept:
        knight.house_id = request.house_id
        notification_service.create(
            user_id=knight.id,
            kind="house_request",
            text=f"Lord {lord.username} accepted you into House {house.name}",
            link="/book",
        )
    else:
        send_to_wall(knight, exiled_by=lord.id)
    db.session.commit()
    return knight



def expire_overdue():
    _expire(house_request_repo.expire_pending(_cutoff()))


def expire_for_user(user: User):
    if user is None:
        return
    _expire(house_request_repo.expire_pending(_cutoff(), user.id))


def _expire(user_ids):
    for user_id in user_ids:
        send_to_wall(user_repo.get_user(user_id), exiled_by=None)
    db.session.commit()
