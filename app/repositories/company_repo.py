from extensions import db
from models import Company, CompanyRequest, Knight
from models.utils import now
from sqlalchemy import select


def list_companies():
    return db.session.scalars(select(Company).order_by(Company.name)).all()

def get_company(company_id):
    return db.session.get(Company, company_id)

def company_name_taken(name):
    return db.session.scalar(select(Company.id).where(Company.name == name)) is not None

def create_company(name, motto, leader):
    company = Company(name=name, motto=motto, leader_id=leader.user_id)
    db.session.add(company)
    db.session.flush()
    leader.company_id = company.id
    return company

def list_members(company_id):
    return db.session.scalars(
        select(Knight).where(Knight.company_id == company_id)
    ).all()

def set_company(knight, company_id):
    knight.company_id = company_id

def create_request(knight_id, company_id):
    request = CompanyRequest(knight_id=knight_id, company_id=company_id)
    db.session.add(request)
    db.session.flush()
    return request

def get_request(request_id):
    return db.session.get(CompanyRequest, request_id)

def get_pending_request(knight_id):
    return db.session.scalar(
        select(CompanyRequest).where(
            CompanyRequest.knight_id == knight_id,
            CompanyRequest.status == "pending",
        )
    )

def list_pending_requests(company_id):
    return db.session.scalars(
        select(CompanyRequest)
        .where(
            CompanyRequest.company_id == company_id,
            CompanyRequest.status == "pending",
        )
        .order_by(CompanyRequest.created_at)
    ).all()

def decide_request(request, status, leader_id):
    request.status = status
    request.decided_by = leader_id
    request.decided_at = now()

def get_knight(user_id):
    return db.session.get(Knight, user_id)
