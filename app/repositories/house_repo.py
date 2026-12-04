from extensions import db
from models import User
from models import House
from sqlalchemy import func, select
from models.house_approval import HouseApproval

def list_houses(include_pending: bool = False):
    stmt = select(House)
    if not include_pending:
        stmt = stmt.where(House.status == "active")
    return db.session.scalars(stmt.order_by(House.name)).all()

def get_house(house_id):
    return db.session.get(House, house_id)

def create_house(name, motto, sigil_id=None, status="pending", head_user_id=None, created_by=None):
    house = House(name=name, motto=motto, sigil_id=sigil_id, status=status, head_user_id=head_user_id, created_by=created_by)
    db.session.add(house)
    db.session.flush()
    return house

def house_name_taken(name):
    return db.session.scalar(select(House.id).where(House.name == name)) is not None

def get_head_of_house(house_id: int) -> User | None:
    house = get_house(house_id)
    if house is None or house.head_user_id is None:
        return None
    return db.session.get(User, house.head_user_id)

def get_active_head_house_for_user(user_id: int) -> House | None: #return active house where user is approved as house head
    stmt = (
        select(House)
        .join(User, User.id == House.head_user_id)
        .where(
            House.head_user_id == user_id,
            House.status == "active",
            User.id == user_id,
            User.role == "noble",
            User.house_id == House.id,
            User.house_status == "active",
            User.is_exiled.is_(False),
        )
    )
    return db.session.scalar(stmt)

def list_pending_houses():
    stmt = select(House).where(House.status == "pending").order_by(House.created_at.asc())
    return db.session.scalars(stmt).all()

def has_user_approved_house(house_id: int, approver_user_id: int) -> bool:
    stmt = select(HouseApproval.id).where(
        HouseApproval.house_id == house_id,
        HouseApproval.approver_user_id == approver_user_id,
    )
    return db.session.scalar(stmt) is not None

def count_house_approvals(house_id: int) -> int:
    stmt = select(func.count(HouseApproval.id)).where(HouseApproval.house_id == house_id)
    return int(db.session.scalar(stmt) or 0)

def add_house_approval(house_id: int, approver_user_id: int, approver_house_id: int) -> HouseApproval:
    approval = HouseApproval(
        house_id=house_id,
        approver_user_id=approver_user_id,
        approver_house_id=approver_house_id,
    )
    db.session.add(approval)
    db.session.flush()
    return approval