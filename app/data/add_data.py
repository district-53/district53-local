from datetime import timedelta
from pathlib import Path

from errors import DomainError
from extensions import db
from models import House, Item, User
from models.utils import now
from repositories import user_repo
from repositories.picture_repo import save_picture
from services import house_request_service
from sqlalchemy import select
from werkzeug.datastructures import FileStorage

HOUSES = [
    ("Stark",                   "Winter Is Coming"),
    ("Lannister",               "Hear Me Roar!"),
    ("Targaryen",               "Fire and Blood"),
    ("Baratheon",               "Ours Is the Fury"),
    ("Tyrell",                  "Growing Strong"),
    ("Mormont",                 "Here We Stand"),
    ("Tarth",                   ""),
    ("Selmy",                   ""),
    ("Hedge Knights",           "A knight's sword for hire"),
]

KNIGHTS = [
    ("Jaime Lannister",         "Lannister",            (88, 92, 80),               "white",                "jaime_lannister.png"),
    ("Loras Tyrell",            "Tyrell",               (65, 88, 60),               "regular",              "loras_tyrell.png"),
    ("Brienne Tarth",           "Tarth",                (90, 70, 85),               "regular",              "brienne_tarth.png"),
    ("Jorah Mormont",           "Mormont",              (75, 65, 80),               "regular",              "jorah_mormont.png"),
    ("Jon Snow",                "Stark",                (82, 80, 86),               "regular",              "jon_snow.png"),
    ("Barristan Selmy",         "Selmy",                (78, 90, 70),               "white",                "barristan_selmy.png"),
    ("Baelor Targaryen",        "Targaryen",            (85, 78, 82),               "regular",              "baelor_targaryen.png"),
    ("Duncan the Tall",         "Hedge Knights",        (95, 55, 92),               "regular",              "duncan_the_tall.png"),
    ("Daemon Targaryen",        "Targaryen",            (84, 91, 74),               "regular",              "daemon_targaryen.png"),
]

NOBLES = [
    ("Ned Stark",               "Stark",                "ned_stark.png"),
    ("Cersei Lannister",        "Lannister",            "cersei_lannister.png"),
    ("Olenna Tyrell",           "Tyrell",               "olenna_tyrell.png"),
    ("Viserys Targaryen",       "Targaryen",            None),
    ("Robert Baratheon",        "Baratheon",            None),
    ("Jeor Mormont",            "Mormont",              None),
    ("Selwyn Tarth",            "Tarth",                None),
    ("Arstan Selmy",            "Selmy",                None),
    ("Ser Eustace Osgrey",      "Hedge Knights",        None),
]

FREELANCERS = [
    ("Peter Claffey",           "Stark",                (70, 72, 74),               "peter_claffey.png",    1),
    ("Arlan Pennytree",         "Stark",                (60, 58, 66),               None,                   25),
    ("Lyonel Bracken",          "Lannister",            (77, 61, 70),               None,                   20),
]

ITEMS = [
    ("Longsword",               "weapon",                5,  -1,  -1),
    ("Valyrian Steel Sword",    "weapon",                7,   7, -10),
    ("War Hammer",              "weapon",               12,  -6,  -3),
    ("Longbow",                 "weapon",               -4,  12,  -5),
    ("Lance",                   "weapon",                9, -10,   4),
    ("Leather Armor",           "armor",                -3,   4,   2),
    ("Chain Mail",              "armor",                -1,  -3,   7),
    ("Plate Armor",             "armor",                -2, -10,  15),
    ("Wooden Shield",           "shield",               -1,  -1,   4),
    ("Kite Shield",             "shield",               -3,  -5,  11),
    ("Leather Cap",             "helmet",               -2,   2,   2),
    ("Great Helm",              "helmet",                0,  -6,   8),
]

ITEMS_DIR = Path(__file__).resolve().parent / "items"
SIGILS_DIR = Path(__file__).resolve().parent / "sigils"
PORTRAITS_DIR = Path(__file__).resolve().parent / "portraits"
PORTRAITS = {
    **{username: photo for username, _, _, _, photo in KNIGHTS if photo},
    **{username: photo for username, _, photo in NOBLES if photo},
    **{username: photo for username, _, _, photo, _ in FREELANCERS if photo},
}

def add_houses():
    existing = {house.name: house for house in db.session.scalars(select(House))}
    for name, motto in HOUSES:
        house = existing.get(name)
        if house is None:
            house = House(name=name, motto=motto, status="active")
            db.session.add(house)
        else:
            house.motto = motto
            house.status = "active"
    db.session.commit()

def add_sigils():
    for house in db.session.scalars(select(House)):
        if house.sigil_id:
            continue

        filename = house.name.lower().replace(" ", "_") + ".png"
        path = SIGILS_DIR / filename
        if not path.is_file():
            print(f"[seed] sigil missing for {house.name}: {path}")
            continue

        with path.open("rb") as stream:
            upload = FileStorage(stream=stream, filename=filename, content_type="image/png")
            try:
                picture = save_picture(upload)
            except DomainError as error:
                print(f"[seed] skipped sigil for {house.name}: {error.message}")
                continue

        house.sigil_id = picture.id
    db.session.commit()

def add_people():
    houses = {house.name: house for house in db.session.scalars(select(House))}

    for username, house_name, (strength, dexterity, constitution), knight_type, _photo in KNIGHTS:
        if user_repo.username_taken(username):
            continue
        house = houses[house_name]
        user_repo.create_user(
            username=username,
            email=username.lower().replace(" ", "_") + "@example.com",
            password=username.split()[-1].lower(),
            role="knight",
            house_id=house.id,
            house_status="active",
            stats={"strength": strength, "dexterity": dexterity, "constitution": constitution},
            knight_type=knight_type,
        )

    for username, house_name, _photo in NOBLES:
        house = houses[house_name]
        noble = user_repo.get_user_by_username(username)
        if noble is None:
            noble = user_repo.create_user(
                username=username,
                email=username.lower().replace(" ", "_") + "@example.com",
                password=username.split()[-1].lower(),
                role="noble",
                house_id=house.id,
                house_status="active",
            )
            db.session.flush()
        else:
            noble.role = "noble"
            noble.house_id = house.id
            noble.house_status = "active"
            noble.is_exiled = False

        #create a house head if it doesn't exist
        if house.head_user_id is None:
            house.head_user_id = noble.id
        if house.created_by is None:
            house.created_by = noble.id

    db.session.commit()

def ensure_house_heads():
    houses = db.session.scalars(select(House)).all()
    for house in houses:
        house.status = "active"
        if house.head_user_id is not None:
            head = db.session.get(User, house.head_user_id)
            if head is not None:
                head.house_id = house.id
                head.house_status = "active"
                continue

        noble_in_house = db.session.scalar(
            select(User).where(
                User.house_id == house.id,
                User.role == "noble",
                User.is_exiled.is_(False),
            )
        )
        if noble_in_house is not None:
            noble_in_house.house_status = "active"
            house.head_user_id = noble_in_house.id
            if house.created_by is None:
                house.created_by = noble_in_house.id

    db.session.commit()

def add_freelancers():
    houses = {house.name: house.id for house in db.session.scalars(select(House))}

    for username, house_name, (strength, dexterity, constitution), _photo, hours_ago in FREELANCERS:
        if user_repo.username_taken(username):
            continue
        user = user_repo.create_user(
            username=username,
            email=username.lower().replace(" ", "_") + "@example.com",
            password=username.split()[-1].lower(),
            role="knight",
            house_id=None,
            house_status="active",
            stats={"strength": strength, "dexterity": dexterity, "constitution": constitution},
        )
        house_request_service.create_request(
            user, houses[house_name], created_at=now() - timedelta(hours=hours_ago))
    db.session.commit()

def add_items():
    existing = {item.name: item for item in db.session.scalars(select(Item))}
    for name, slot, strength, dexterity, constitution in ITEMS:
        item = existing.get(name)
        if item is None:
            item = Item(name=name)
            db.session.add(item)
        item.slot = slot
        item.str = strength
        item.dex = dexterity
        item.con = constitution
    db.session.commit()

def add_portraits():
    for username, filename in PORTRAITS.items():
        user = user_repo.get_user_by_username(username)
        if user is None or user.photo_id:
            continue

        path = PORTRAITS_DIR / filename
        if not path.is_file():
            print(f"[seed] portrait missing for {username}: {path}")
            continue

        with path.open("rb") as stream:
            upload = FileStorage(stream=stream, filename=filename, content_type="image/png")
            try:
                picture = save_picture(upload, uploaded_by=user.id)
            except DomainError as error:
                print(f"[seed] skipped portrait for {username}: {error.message}")
                continue

        user.photo_id = picture.id
        db.session.commit()

def add_item_images():
    for item in db.session.scalars(select(Item)):
        if item.picture_id:
            continue

        filename = item.name.lower().replace(" ", "_") + ".png"     # "Kite Shield" -> kite_shield.png
        path = ITEMS_DIR / filename
        if not path.is_file():
            print(f"[seed] image missing for {item.name}: {path}")
            continue

        with path.open("rb") as stream:
            upload = FileStorage(stream=stream, filename=filename, content_type="image/png")
            try:
                picture = save_picture(upload)
            except DomainError as error:
                print(f"[seed] skipped image for {item.name}: {error.message}")
                continue

        item.picture_id = picture.id
    db.session.commit()

def seed():
    add_houses()
    add_sigils()
    add_people()
    ensure_house_heads()
    add_freelancers()
    add_items()
    add_portraits()
    add_item_images()
