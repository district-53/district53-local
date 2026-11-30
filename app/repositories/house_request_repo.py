from extensions import db
from models.house_requests import HouseRequest
from models.knights import Knight
from models.user import User
from models.utils import now
from sqlalchemy import select, update


def create(user_id, house_id, created_at=None):
    request = HouseRequest(user_id=user_id, house_id=house_id, status="pending")
    if created_at is not None:
        request.created_at = created_at
    db.session.add(request)
    db.session.flush()
    return request


def decide_if_pending(request_id, house_id, status, decided_by, newer_than) -> bool:
    result = db.session.execute(
        update(HouseRequest)
        .where(
            HouseRequest.id == request_id,
            HouseRequest.house_id == house_id,
            HouseRequest.status == "pending",
            HouseRequest.created_at > newer_than,
        )
        .values(status=status, decided_by=decided_by, decided_at=now())
    )
    return result.rowcount == 1


def expire_pending(older_than, user_id=None) -> list[int]:
    query = (
        update(HouseRequest)
        .where(HouseRequest.status == "pending", HouseRequest.created_at <= older_than)
        .values(status="declined", decided_at=now())
        .returning(HouseRequest.user_id)
    )
    if user_id is not None:
        query = query.where(HouseRequest.user_id == user_id)
    return list(db.session.scalars(query))


def get(request_id):
    return db.session.get(HouseRequest, request_id)


def list_pending_by_house(house_id, newer_than):
    return db.session.execute(
        select(HouseRequest, User, Knight)
        .join(User, User.id == HouseRequest.user_id)
        .join(Knight, Knight.user_id == HouseRequest.user_id)
        .where(
            HouseRequest.house_id == house_id,
            HouseRequest.status == "pending",
            HouseRequest.created_at > newer_than,
        )
        .order_by(HouseRequest.created_at)
    ).all()


def list_lord_ids(house_id) -> list[int]:
    return list(db.session.scalars(
        select(User.id).where(
            User.role == "noble",
            User.house_id == house_id,
            User.is_exiled.is_(False),
        )
    ))
