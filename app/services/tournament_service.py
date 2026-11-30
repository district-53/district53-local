from datetime import UTC, datetime

from errors import ValidationError
from extensions import db
from models.tournaments import DISCIPLINES
from repositories import house_repo, knight_repo, tournament_repo, user_repo
from services import notification_service

MAX_PARTICIPANTS = 4

def get_tournaments(user):
    tournaments = tournament_repo.list_tournaments()
    result = []
    for tournament in tournaments:
        participant_ids = tournament_repo.list_participant_ids(tournament.id)
        free_places = MAX_PARTICIPANTS - len(participant_ids)
        is_joined = user is not None and user.id in participant_ids
        can_join = (
            user is not None
            and user.role == "knight"
            and user.house_id is not None
            and not user.is_exiled
            and tournament.status == "open"
            and not is_joined
            and free_places > 0
        )
        result.append({
            "tournament": tournament,
            "host_house": house_repo.get_house(tournament.host_house_id),
            "winner": user_repo.get_user(tournament.winner_id),
            "free_places": free_places,
            "max_places": MAX_PARTICIPANTS,
            "is_joined": is_joined,
            "can_join": can_join,
        })
    return result


def join_tournament(user_id, tournament_id):
    user = user_repo.get_user(user_id)
    tournament = tournament_repo.get_tournament(tournament_id)

    if user is None or user.role != "knight" or user.is_exiled or knight_repo.get_knight(user.id) is None:
        raise ValidationError("Only an active knight can join a tournament")

    if tournament is None:
        raise ValidationError("Tournament not found")

    if tournament.status != "open":
        raise ValidationError("This tournament is no longer open for registration")

    participant_ids = tournament_repo.list_participant_ids(tournament.id)

    if user.id in participant_ids:
        raise ValidationError("You have already joined this tournament")

    if len(participant_ids) >= MAX_PARTICIPANTS:
        raise ValidationError("No free places left in this tournament")

    tournament_repo.add_tournament_entry(tournament_id, user_id)

    notification_service.create(
        user_id=user_id,
        kind="tournament",
        text=f"You have joined the tournament {tournament.name}",
        link="/tournaments",
    )
    participant_ids.append(tournament.created_by)

    for participant_id in participant_ids:
        notification_service.create(
            user_id=participant_id,
            kind="tournament",
            text=f"Sir {user.username} joined the tournament {tournament.name}",
            link="/tournaments",
        )
    db.session.commit()





def create_tournament(creator_id, name, discipline, starts_at):
    creator = user_repo.get_user(creator_id)
    if creator is None or creator.role != "noble":
        raise ValidationError("Only a noble can create a tournament")

    name = (name or "").strip()
    if not name:
        raise ValidationError("Tournament name cannot be empty")

    if discipline not in DISCIPLINES:
        raise ValidationError("Invalid discipline")

    starts_at = validate_date(starts_at)

    tournament = tournament_repo.create_tournament(
        name=name,
        discipline=discipline,
        host_house_id=creator.house_id,
        created_by=creator.id,
        starts_at=starts_at
    )

    house = house_repo.get_house(creator.house_id)

    for user_id in user_repo.list_all_user_ids():
        if user_id == creator.id:
            continue
        notification_service.create(
            user_id=user_id,
            kind="tournament",
            text=f"{creator.username} of a noble house {house.name} announced a new {discipline} tournament: {tournament.name}!",
            link="/tournaments",
        )

    db.session.commit()
    return tournament



def validate_date(date_text):
    try:
        starts_at = datetime.fromisoformat(date_text)
    except (ValueError, TypeError):
        raise ValidationError("Incorrect date format")

    starts_at = starts_at.replace(tzinfo=UTC)

    now = datetime.now(UTC)
    if starts_at <= now:
        raise ValidationError("Tournament must start in the future")

    return starts_at
