from extensions import db

from models.utils import now


class HouseApproval(db.Model):
    __tablename__ = "house_approvals"
    __table_args__ = (db.UniqueConstraint("house_id", "approver_user_id", name="uq_house_approval_house_approver"),)

    id = db.Column(db.Integer, primary_key=True)
    house_id = db.Column(db.Integer, db.ForeignKey("houses.id", ondelete="CASCADE"), nullable=False)
    approver_user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    approver_house_id = db.Column(db.Integer, db.ForeignKey("houses.id", ondelete="CASCADE"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=now, nullable=False)
