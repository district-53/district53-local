from errors import AlreadyRegistered, ValidationError
from extensions import db
from models import House, Knight, User
from models.user import ROLES
from repositories import exile_repo, house_repo, picture_repo, user_repo
from services import house_membership_service, house_request_service
from services.exile_service import hash_ip

def auth (username, password, ip) -> User | None:
    user = user_repo.get_user_by_username(username)
    if user is None or not user.check_password(password):
        return None
    exile_repo.record_ip(user.id, hash_ip(ip))
    db.session.commit()
    return user

def create_new_house(*, name, motto, sigil, status="pending", head_user_id=None, created_by=None) -> House:
    validate_new_house(name=name, motto=motto, sigil=sigil)
    picture = picture_repo.save_picture(sigil)
    return house_repo.create_house(
        name=name,
        motto=motto,
        sigil_id=picture.id,
        status=status,
        head_user_id=head_user_id,
        created_by=created_by,
    )

def validate_new_house(*, name, motto, sigil):
    if not name:
        raise ValidationError("House name is required")
    if house_repo.house_name_taken(name):
        raise ValidationError("This house already exists")
    if not motto:
        raise ValidationError("House motto is required")
    if sigil is None:
        raise ValidationError("You must upload a house sigil")


def reg (*, role, username, email, password, house_id, is_new_house, name, motto, sigil, stats, photo, ip) -> User:
    if role not in ROLES:
        raise ValidationError("Unknown role")
    if not username:
        raise ValidationError("Username is required")
    if not email:
        raise ValidationError("Email is required")

    existing = user_repo.get_user_by_username(username)
    if existing and existing.email == email:
        raise AlreadyRegistered("You already have an account")
    if existing:
        raise ValidationError("This username already taken")
    if user_repo.email_taken(email):
        raise ValidationError("This email already registered")

    if role in ("noble", "knight") and photo is None:
        raise ValidationError("You must upload a portrait")

    target_house = None
    if role == "noble":
        if is_new_house:
            validate_new_house(name=name, motto=motto, sigil=sigil)
        else:
            if house_id is None:
                raise ValidationError("Choose or create a house")
            target_house = house_repo.get_house(house_id)
            if target_house is None or not target_house.is_active:
                raise ValidationError("Choose an active house")
    elif role == "knight":
        if house_id is None:
            raise ValidationError("Choose house")
        target_house = house_repo.get_house(house_id)
        if target_house is None or not target_house.is_active:
            raise ValidationError("Choose an active house")
        Knight.validate_stats(stats)
    else:
        house_id = None

    if role != "knight":
        stats = None

    requested_house_id = None
    user_house_id = None
    user_house_status = "active"


    #noble can create a new house, or join an existing house in pending status
    if role == "knight":
        requested_house_id = target_house.id
    elif role == "noble" and not is_new_house:
        user_house_id = target_house.id
        user_house_status = "pending"

    house = None
    picture = None
    try:
        if photo is not None:
            picture = picture_repo.save_picture(photo)

        #create a new house, and set the user as head-to-be with pending status
        if role == "noble" and is_new_house:
            house = create_new_house(name=name, motto=motto, sigil=sigil, status="pending")
            user_house_id = house.id
            user_house_status = "pending"

        user = user_repo.create_user(
            username=username,
            email=email,
            password=password,
            role=role,
            house_id=user_house_id,
            house_status=user_house_status,
            photo_id=picture.id if picture else None,
            stats=stats,
        )

        if picture is not None and picture.uploaded_by is None:
            picture.uploaded_by = user.id

        if house is not None:
            house.created_by = user.id
            house.head_user_id = user.id  # head-to-be

        if requested_house_id is not None:
            house_request_service.create_request(user, requested_house_id)

        exile_repo.record_ip(user.id, hash_ip(ip))
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return user


