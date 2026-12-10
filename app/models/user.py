from extensions import db, login_manager
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from models.utils import now

ROLES = ("commonfolk", "knight", "noble")
HOUSE_MEMBERSHIP_STATUSES = ("pending", "active")

class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(32), unique=True, nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum(*ROLES, name="user_role"), nullable=False)
    photo_id = db.Column(db.Integer, db.ForeignKey("pictures.id"))
    house_id = db.Column(db.Integer, db.ForeignKey("houses.id"))
    house_status = db.Column(db.Enum(*HOUSE_MEMBERSHIP_STATUSES, name="house_membership_status"), nullable=False, default="active")
    is_exiled = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=now)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_house_member_active(self) -> bool:
        return self.house_id is not None and self.house_status == "active" and not self.is_exiled

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
