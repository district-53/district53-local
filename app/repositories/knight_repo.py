from extensions import db
from models import Knight
from sqlalchemy import select, update


def get_knight(user_id):
    return db.session.get(Knight, user_id)

def get_balance(user_id):
    return db.session.scalar(
        select(Knight.gold_balance).where(Knight.user_id == user_id)
    )

def add_gold(user_id, sum):
    knight = get_knight(user_id)
    knight.gold_balance += sum
    db.session.flush()
    return knight.gold_balance


def spend_gold(user_id, amount):
    knight = get_knight(user_id)
    db.session.execute(
        update(Knight)
        .where(Knight.user_id == user_id, Knight.gold_balance >= amount)
        .values(gold_balance=Knight.gold_balance - amount)
    )
    db.session.flush()
    db.session.refresh(knight)
    return knight.gold_balance
