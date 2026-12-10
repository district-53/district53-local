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
    ("Martell",                 "Unbowed, Unbent, Unbroken"),
    ("Greyjoy",                 "We Do Not Sow"),
    ("Mormont",                 "Here We Stand"),
    ("Tarth",                   ""),
    ("Selmy",                   ""),
    ("Hedge Knights",           "A knight's sword for hire"),
]

KNIGHTS = [
    ("Jaime Lannister",         "Lannister",            (86, 95, 82),               "white",                "jaime_lannister.webp"),
    ("Loras Tyrell",            "Tyrell",               (66, 89, 64),               "regular",              "loras_tyrell.webp"),
    ("Brienne Tarth",           "Tarth",                (91, 72, 88),               "regular",              "brienne_tarth.webp"),
    ("Jorah Mormont",           "Mormont",              (78, 64, 82),               "regular",              "jorah_mormont.webp"),
    ("Jon Snow",                "Stark",                (75, 81, 80),               "regular",              "jon_snow.webp"),
    ("Barristan Selmy",         "Selmy",                (82, 93, 78),               "white",                "barristan_selmy.webp"),
    ("Baelor Targaryen",        "Targaryen",            (85, 80, 82),               "regular",              "baelor_targaryen.webp"),
    ("Duncan the Tall",         "Hedge Knights",        (95, 54, 93),               "regular",              "duncan_the_tall.webp"),
    ("Daemon Targaryen",        "Targaryen",            (84, 91, 76),               "regular",              "daemon_targaryen.webp"),
    ("Oberyn Martell",          "Martell",              (78, 96, 76),               "regular",              "oberyn_martell.webp"),
    ("Victarion Greyjoy",       "Greyjoy",              (89, 58, 86),               "regular",              "victarion_greyjoy.webp"),
    ("Thoros of Myr",           "Hedge Knights",        (72, 74, 76),               "regular",              "thoros_of_myr.webp"),
    ("Beric Dondarrion",        "Hedge Knights",        (68, 76, 62),               "regular",              "beric_dondarrion.webp"),
    ("Theon Greyjoy",           "Greyjoy",              (45, 76, 38),               "regular",              "theon_greyjoy.webp"),
    ("Dickon Tarly",            "Tyrell",               (52, 46, 50),               "regular",              "dickon_tarly.webp"),
    ("Waymar Royce",            "Stark",                (48, 52, 45),               "regular",              "waymar_royce.webp"),
    ("Podrick Payne",           "Lannister",            (44, 48, 52),               "regular",              "podrick_payne.webp"),
    ("Lancel Lannister",        "Lannister",            (42, 46, 40),               "regular",              "lancel_lannister.webp"),
]


NOBLES = [
    ("Ned Stark",               "Stark",                "ned_stark.webp"),
    ("Cersei Lannister",        "Lannister",            "cersei_lannister.webp"),
    ("Tyrion Lannister",        "Lannister",            "tyrion_lannister.webp"),
    ("Daenerys Targaryen",      "Targaryen",            "daenerys_targaryen.webp"),
    ("Robert Baratheon",        "Baratheon",            "robert_baratheon.webp"),
    ("Olenna Tyrell",           "Tyrell",               "olenna_tyrell.webp"),
    ("Doran Martell",           "Martell",              "doran_martell.webp"),
    ("Lyanna Mormont",          "Mormont",              "lyanna_mormont.webp"),
]

FREELANCERS = [
    ("Peter Claffey",           "Stark",                (70, 72, 74),               "peter_claffey.webp",    1),
    ("Arlan Pennytree",         "Stark",                (60, 58, 66),               None,                   25),
    ("Lyonel Bracken",          "Lannister",            (77, 61, 70),               None,                   20),
]

ITEMS = [
    ("Dagger",                   "weapon",  1,  2, -1,  10),
    ("Longsword",                "weapon",  3,  1, -1,  15),
    ("Longbow",                  "weapon", -2,  9, -2,  30),
    ("Lance",                    "weapon",  8, -3,  1,  35),
    ("War Hammer",               "weapon",  9, -3,  1,  60),
    ("Valyrian Steel Sword",     "weapon",  8,  8,  0, 100),

    ("Leather Armor",            "armor",  -1,  2,  2,  15),
    ("Chain Mail",               "armor",   0, -2,  8,  35),
    ("Plate Armor",              "armor",   1, -4, 14,  65),
    ("Castleforged Plate",       "armor",   2, -1, 15, 100),
      
    ("Wooden Shield",            "shield", -1, -1,  4,  10),
    ("Heater Shield",            "shield",  0,  1,  5,  35),
    ("Kite Shield",              "shield",  0, -2, 11,  55),
    ("Tower Shield",             "shield",  2, -4, 16,  85),

    ("Leather Cap",              "helmet", -1,  2,  1,  10),
    ("Steel Halfhelm",           "helmet",  0,  0,  5,  30),
    ("Great Helm",               "helmet",  1, -3, 11,  55),
    ("Visored Knight Helm",      "helmet",  2,  0, 12,  85),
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

        filename = house.name.lower().replace(" ", "_") + ".webp"
        path = SIGILS_DIR / filename
        if not path.is_file():
            print(f"[seed] sigil missing for {house.name}: {path}")
            continue

        with path.open("rb") as stream:
            upload = FileStorage(stream=stream, filename=filename, content_type="image/webp")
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
    for name, slot, strength, dexterity, constitution, price in ITEMS:
        item = existing.get(name)
        if item is None:
            item = Item(name=name)
            db.session.add(item)
        item.slot = slot
        item.str = strength
        item.dex = dexterity
        item.con = constitution
        item.price = price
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
            upload = FileStorage(stream=stream, filename=filename, content_type="image/webp")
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

        filename = item.name.lower().replace(" ", "_") + ".webp"     # "Kite Shield" -> kite_shield.webp
        path = ITEMS_DIR / filename
        if not path.is_file():
            print(f"[seed] image missing for {item.name}: {path}")
            continue

        with path.open("rb") as stream:
            upload = FileStorage(stream=stream, filename=filename, content_type="image/webp")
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
