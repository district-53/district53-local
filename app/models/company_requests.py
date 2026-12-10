from extensions import db

from models.utils import now

REQUEST_STATUS = ("pending", "accepted", "declined")

class CompanyRequest(db.Model):
    __tablename__ = "company_requests"

    id = db.Column(db.Integer, primary_key=True)
    knight_id = db.Column(db.Integer, db.ForeignKey("knights.user_id"), nullable=False)
    company_id = db.Column(db.Integer, db.ForeignKey("companies.id"), nullable=False)
    status = db.Column(
        db.Enum(*REQUEST_STATUS, name="company_request_status"),
        default="pending",
        nullable=False,
    )
    decided_by = db.Column(db.Integer, db.ForeignKey("knights.user_id"))
    created_at = db.Column(db.DateTime(timezone=True), default=now, nullable=False)
    decided_at = db.Column(db.DateTime(timezone=True))
