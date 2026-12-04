from extensions import db

from models.utils import now


HOUSE_STATUSES = ("pending", "active")
REQUIRED_HEAD_APPROVALS = 3

class House(db.Model):
    __tablename__ = "houses"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True, nullable=False)
    motto = db.Column(db.Text, nullable=False, default="")
    sigil_id = db.Column(db.Integer, db.ForeignKey("pictures.id"))
    status = db.Column(db.Enum(*HOUSE_STATUSES, name="house_status"), nullable=False, default="pending")
    head_user_id = db.Column(db.Integer, db.ForeignKey("users.id", use_alter=True, name="fk_houses_head_user_id"), nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id", use_alter=True, name="fk_houses_created_by"))
    created_at = db.Column(db.DateTime(timezone=True), default=now, nullable=False)

    @property
    def is_active(self) -> bool:
        return self.status == "active"
