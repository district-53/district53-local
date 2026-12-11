from errors import NotAllowed, NotFound, ValidationError
from extensions import db
from flask import current_app
from models.knights import MAX_STAT
from models.tournaments import DISCIPLINES
from models.utils import now
from repositories import battle_repo, knight_repo, user_repo
from services import balance_service, dice, inventory_service, notification_service


def has_gold_for_duel(knight_id, amount):
    return knight_repo.get_balance(knight_id) >= amount

def can_challenge(viewer, target):
    if viewer.role != "knight" or target.role != "knight":
        return False
    if viewer.id == target.id:
        return False
    if viewer.house_id is not None and viewer.house_id == target.house_id:
        return False
    if viewer.house_id is None or target.house_id is None:
        return False
    reward = current_app.config["BATTLE_GOLD_REWARD"]
    if not has_gold_for_duel(viewer.id, reward) or not has_gold_for_duel(target.id, reward):
        return False
    return not battle_repo.has_pending_between(viewer.id, target.id)


def challenge_knight(challenger, opponent_id, discipline):
    if discipline not in DISCIPLINES:
        raise ValidationError("Unknown discipline")
    reward = current_app.config["BATTLE_GOLD_REWARD"]
    if not has_gold_for_duel(challenger.id, reward):
        raise ValidationError(f"You need at least {reward} gold to duel")

    opponent = user_repo.get_user(opponent_id)
    if (opponent is None or knight_repo.get_knight(challenger.id) is None or knight_repo.get_knight(opponent.id) is None or not can_challenge(challenger, opponent)):
        raise ValidationError("You cannot challenge this knight")

    battle = battle_repo.create_battle(
        challenger_id=challenger.id,
        opponent_id=opponent.id,
        discipline=discipline,
        gold_reward=reward,
    )
    notification_service.create(
        user_id=opponent.id,
        kind="challenge",
        text=f"{challenger.username} challenged you to a {discipline} duel for {battle.gold_reward} gold!",
        link=f"/battles/{battle.id}"
    )
    db.session.commit()
    return battle

def pending_battle(user, battle_id):
    battle = battle_repo.get_battle(battle_id)
    if battle is None:
        raise NotFound("No such duel")
    if battle.opponent_id != user.id:
        raise NotAllowed("You're not challenged knight!")
    if battle.status != "pending":
        raise ValidationError("This duel has already finished")
    return battle

def accept(user, battle_id):
    battle = pending_battle(user, battle_id)
    if not has_gold_for_duel(battle.challenger_id, battle.gold_reward) or not has_gold_for_duel(battle.opponent_id, battle.gold_reward):
        raise ValidationError(f"Both knights need at least {battle.gold_reward} gold for this duel")
    battle.status = "accepted"
    fight(battle)
    db.session.commit()
    return battle

def decline(user, battle_id):
    battle = pending_battle(user, battle_id)
    battle.status = "declined"
    battle.finished_at = now()
    notification_service.create(
        user_id=battle.challenger_id,
        kind="challenge",
        text=f"{user.username} declined your {battle.discipline} duel.",
        link=f"/battles/{battle.id}",
    )
    db.session.commit()

def fight(battle):
    battle_stat = dice.DISCIPLINES_STATS[battle.discipline]
    challenger_stat = inventory_service.mod_stats(knight_repo.get_knight(battle.challenger_id))[battle_stat]
    opponent_stat = inventory_service.mod_stats(knight_repo.get_knight(battle.opponent_id))[battle_stat]

    wins = {"challenger": 0, "opponent": 0}
    round_no = 1

    for result in dice.bo3_battle(challenger_stat, opponent_stat):
        winner_id = None
        if result["winner"] == "challenger":
            winner_id = battle.challenger_id
            wins["challenger"] += 1
        elif result["winner"] == "opponent":
            winner_id = battle.opponent_id
            wins["opponent"] += 1
        battle_repo.add_round(battle.id, round_no, result, winner_id)
        round_no += 1

    battle.winner_id = battle.challenger_id if wins["challenger"] > wins["opponent"] else battle.opponent_id
    battle.status = "finished"
    battle.finished_at = now()

    winner_knight = knight_repo.get_knight(battle.winner_id)
    stats = winner_knight.get_stats()
    old_stat = stats[battle_stat]
    stats[battle_stat] = min(MAX_STAT, old_stat + 1)
    winner_knight.set_stats(stats)
    stat_gained = stats[battle_stat] > old_stat

    loser_id = battle.opponent_id if battle.winner_id == battle.challenger_id else battle.challenger_id
    battle.gold_reward = min(battle.gold_reward, knight_repo.get_balance(loser_id))
    if battle.gold_reward > 0:
        balance_service.spend_gold(loser_id, battle.gold_reward)
        balance_service.add_gold(battle.winner_id, battle.gold_reward)

    if battle.tournament_id is None:
        winner = user_repo.get_user(battle.winner_id)
        stat_bonus = f" and +1 {battle_stat}" if stat_gained else ""
        
        notification_service.create(
            user_id=battle.winner_id,
            kind="challenge",
            text=f"{winner.username} won the {battle.discipline} duel, {battle.gold_reward} gold{stat_bonus}!",
            link=f"/battles/{battle.id}",
        )
        notification_service.create(
            user_id=loser_id,
            kind="challenge",
            text=f"{winner.username} won the {battle.discipline} duel and {battle.gold_reward} gold!",
            link=f"/battles/{battle.id}",
        )

def battle_page(viewer, battle_id):
    battle = battle_repo.get_battle(battle_id)
    if battle is None:
        raise NotFound("No such duel")
    challenger = user_repo.get_user(battle.challenger_id)
    opponent = user_repo.get_user(battle.opponent_id)
    return {
        "battle": battle,
        "challenger": challenger,
        "opponent": opponent,
        "stat_name": dice.DISCIPLINES_STATS[battle.discipline],
        "rounds": battle_repo.get_rounds(battle.id),
        "can_answer": battle.status == "pending" and viewer.id == battle.opponent_id,
    }
