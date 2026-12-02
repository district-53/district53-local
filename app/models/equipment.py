from extensions import db

from models.items import ITEM_SLOTS


class PurchasedItem(db.Model):
    __tablename__ = "purchased_items"

    knight_id = db.Column(db.Integer, db.ForeignKey("knights.user_id"), primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey("items.id"), primary_key=True)


class Equipment(db.Model):
    __tablename__ = "equipment"

    knight_id = db.Column(db.Integer, db.ForeignKey("knights.user_id"), primary_key=True)
    slot = db.Column(db.Enum(*ITEM_SLOTS, name="item_slot"), primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey("items.id"), nullable=False)
