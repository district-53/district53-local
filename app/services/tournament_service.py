import random
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from errors import NotFound, ValidationError
from extensions import db
from models.knights import LEAGUES
from models.tournaments import DISCIPLINES, LEAGUE_GOLD_LIMITS
from models.utils import now
from repositories import (
    battle_repo,
    house_repo,
    inventory_repo,
    knight_repo,
    tournament_repo,
    user_repo,
)
from services import (
    balance_service, 
    battle_service, 
    inventory_service, 
    notification_service
) 

MAX_PARTICIPANTS = 4

def ensure_utc(dt):
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)
    
def mark_expired_tournaments():
    current_time = now()
    changed = False
    for tournament in tournament_repo.list_tournaments():
        if tournament.status == "open" and ensure_utc(tournament.starts_at) <= current_time:
            participant_ids = tournament_repo.list_participant_ids(tournament.id)
            tournament.status = "cancelled"
            participant_ids.append(tournament.created_by)
            for user_id in participant_ids:
                notification_service.create(
                    user_id=user_id,
                    kind="tournament",
                    text=f"Tournament {tournament.name} was cancelled due to not enough participants.",
                    link=f"/tournaments/{tournament.id}",
                )
            changed = True
    if changed:
        db.session.commit()


def join_message(user, tournament, knight, participant_ids):
    if tournament.status != "open":
        return "This tournament is no longer open for registration"
    if user is None or user.role != "knight" or user.is_exiled or knight is None:
        return "Only an active knight can join a tournament"
    if user.house_id is None:
        return "You must belong to a house to join"
    if user.id in participant_ids:
        return "You have already joined this tournament"
    if len(participant_ids) >= MAX_PARTICIPANTS:
        return "No free places left in this tournament"
    if knight.league != tournament.league:
        return f"Only {tournament.league} league knights can join this tournament"
    return None



def get_tournaments(user):
    mark_expired_tournaments()
    tournaments = tournament_repo.list_tournaments()
    viewer_knight = knight_repo.get_knight(user.id) if user is not None and user.role == "knight" else None
    result = []
    for tournament in tournaments:
        participant_ids = tournament_repo.list_participant_ids(tournament.id)
        free_places = MAX_PARTICIPANTS - len(participant_ids)
        is_joined = user is not None and user.id in participant_ids
        reason = join_message(user, tournament, viewer_knight, participant_ids)

        result.append({
            "tournament": tournament,
            "host_house": house_repo.get_house(tournament.host_house_id),
            "winner": user_repo.get_user(tournament.winner_id),
            "prize_item": inventory_repo.get_item(tournament.item_id) if tournament.item_id else None,
            "free_places": free_places,
            "max_places": MAX_PARTICIPANTS,
            "is_joined": is_joined,
            "can_join": reason is None,
            "join_reason": reason,
        })
    return result


def get_tournament_page(tournament_id, user=None):
    mark_expired_tournaments()
    tournament = tournament_repo.get_tournament(tournament_id)
    if tournament is None:
        raise NotFound("Tournament not found")

    participant_ids = tournament_repo.list_participant_ids(tournament.id)
    participants = user_repo.get_people(participant_ids)
    viewer_knight = knight_repo.get_knight(user.id) if user is not None and user.role == "knight" else None
    reason = join_message(user, tournament, viewer_knight, participant_ids)

    tournament_battles = battle_repo.list_tournament_battles(tournament.id)
    battles = []
    index = 1

    for battle in tournament_battles:
        battles.append({
            "match_no": index,
            "battle": battle,
            "challenger": user_repo.get_user(battle.challenger_id),
            "opponent": user_repo.get_user(battle.opponent_id),
            "winner": user_repo.get_user(battle.winner_id),
            "rounds": battle_repo.get_rounds(battle.id),
        })
        index+=1

    return {
        "tournament": tournament,
        "host_house": house_repo.get_house(tournament.host_house_id),
        "winner": user_repo.get_user(tournament.winner_id),
        "prize_item": inventory_repo.get_item(tournament.item_id) if tournament.item_id else None,
        "participants": participants,
        "max_places": MAX_PARTICIPANTS,
        "battles": battles,
        "is_joined": user is not None and user.id in participant_ids,
        "can_join": reason is None,
        "join_reason": reason,
    }


def join_tournament(user_id, tournament_id):
    user = user_repo.get_user(user_id)
    tournament = tournament_repo.get_tournament(tournament_id)

    if tournament is None:
        raise ValidationError("Tournament not found")

    knight = knight_repo.get_knight(user.id) if user is not None else None
    participant_ids = tournament_repo.list_participant_ids(tournament.id)

    reason = join_message(user, tournament, knight, participant_ids)
    if reason is not None:
        raise ValidationError(reason)
    
    tournament_repo.add_tournament_entry(tournament_id, user_id)

    notification_service.create(
        user_id=user_id,
        kind="tournament",
        text=f"You have joined the tournament {tournament.name}",
        link="/tournaments",
    )

    participant_ids.append(user.id)
    if len(participant_ids) == MAX_PARTICIPANTS:
        run_tournament(tournament, participant_ids)
    
    db.session.commit()





def create_tournament(creator_id, name, discipline, league, starts_at, gold_reward=0, item_id=None):
    creator = user_repo.get_user(creator_id)
    if creator is None or creator.role != "noble":
        raise ValidationError("Only a noble can create a tournament")

    name = (name or "").strip()
    if not name:
        raise ValidationError("Tournament name cannot be empty")

    if discipline not in DISCIPLINES:
        raise ValidationError("Invalid discipline")

    if league not in LEAGUES:
        raise ValidationError("Invalid league")

    if not isinstance(gold_reward, int) or isinstance(gold_reward, bool):
        raise ValidationError("Gold reward must be a whole number")

    if item_id is not None and inventory_repo.get_item(item_id) is None:
        raise ValidationError("Selected prize item does not exist")

    min_gold, max_gold = LEAGUE_GOLD_LIMITS[league]

    if item_id is not None:
        item = inventory_repo.get_item(item_id)
        if item is None:
            raise ValidationError("Selected prize item does not exist")
        if not (min_gold <= item.price <= max_gold):
            raise ValidationError(f"Prize item for {league} league must cost between {min_gold} and {max_gold} gold")
        
    if gold_reward != 0 and not (min_gold <= gold_reward <= max_gold):
        raise ValidationError(f"Gold reward for {league} league must be between {min_gold} and {max_gold}")

    if gold_reward == 0 and item_id is None:
        raise ValidationError("A tournament must have at least a gold reward or an item prize")
    
    starts_at = validate_date(starts_at)

    tournament = tournament_repo.create_tournament(
        name=name,
        discipline=discipline,
        league=league,
        host_house_id=creator.house_id,
        created_by=creator.id,
        starts_at=starts_at,
        gold_reward=gold_reward,
        item_id=item_id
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

    starts_at = starts_at.replace(tzinfo=ZoneInfo("Europe/Kyiv")).astimezone(UTC)

    now = datetime.now(UTC)
    if starts_at <= now:
        raise ValidationError("Tournament must start in the future")

    return starts_at


def grant_prize(tournament, winner_id):
    if tournament.gold_reward > 0:
        balance_service.add_gold(winner_id, tournament.gold_reward)
        notification_service.create(
            user_id=winner_id,
            kind="tournament",
            text=f"You received {tournament.gold_reward} gold coins for winning {tournament.name}!",
            link=f"/tournaments/{tournament.id}",
        )

    if tournament.item_id is not None:
        item, compensated = inventory_service.award_item(winner_id, tournament.item_id)
        if compensated:
            text = f"You already own {item.name}, so you received {item.price} gold coins for winning {tournament.name}!"
        else:
            text = f"You received {item.name} for winning {tournament.name}!"

        notification_service.create(
            user_id=winner_id,
            kind="tournament",
            text=text,
            link=f"/tournaments/{tournament.id}",
        )


def run_tournament(tournament, participant_ids):
    tournament.status = "running"
    random.shuffle(participant_ids)

    current_round_ids = participant_ids
    while len(current_round_ids) > 1:
        next_round_ids = []
        for i in range(0, len(current_round_ids), 2):
            knight1 = current_round_ids[i]
            knight2 = current_round_ids[i + 1]

            battle = battle_repo.create_battle(
                challenger_id=knight1,
                opponent_id=knight2,
                discipline=tournament.discipline,
                tournament_id=tournament.id,
            )
            battle_service.fight(battle)
            next_round_ids.append(battle.winner_id)

        current_round_ids = next_round_ids

    winner_id = current_round_ids[0]
    tournament.winner_id = winner_id
    tournament.status = "finished"

    winner = user_repo.get_user(winner_id)
    grant_prize(tournament, winner_id)

    for user_id in user_repo.list_all_user_ids(): 
        notification_service.create(
            user_id=user_id,
            kind="tournament",
            text=f"Tournament {tournament.name} has finished! Champion: Sir {winner.username}.",
            link=f"/tournaments/{tournament.id}",
        )
    
