from extensions import db
from models.battles import Battle, BattleRound
from sqlalchemy import func, select


def create_battle(challenger_id, opponent_id, discipline, tournament_id=None, gold_reward=0):
    battle = Battle(
        challenger_id=challenger_id,
        opponent_id=opponent_id,
        discipline=discipline,
        tournament_id=tournament_id,
        gold_reward=gold_reward,
    )
    db.session.add(battle)
    db.session.flush()
    return battle


def get_battle(battle_id):
    return db.session.get(Battle, battle_id)

def list_tournament_battles(tournament_id):
    return db.session.scalars(
        select(Battle).where(Battle.tournament_id == tournament_id).order_by(Battle.id)
    ).all()


def has_pending_between(knight_a_id, knight_b_id):
    battles = db.session.scalar(
        select(func.count(Battle.id)).where(
            Battle.status == "pending",
            ((Battle.challenger_id == knight_a_id) & (Battle.opponent_id == knight_b_id))
            | ((Battle.challenger_id == knight_b_id) & (Battle.opponent_id == knight_a_id))
        )
    )
    return battles > 0


def add_round(battle_id, round_no, result, winner_id):
    db.session.add(BattleRound(
        battle_id=battle_id,
        round_no=round_no,
        challenger_dice=result["challenger_dice"],
        opponent_dice=result["opponent_dice"],
        challenger_roll=result["challenger_roll"],
        opponent_roll=result["opponent_roll"],
        winner_id=winner_id,
    ))


def get_rounds(battle_id):
    return db.session.scalars(
        select(BattleRound).where(BattleRound.battle_id == battle_id).order_by(BattleRound.round_no)
    ).all()

def _with_knight(knight_id):
    return (Battle.challenger_id == knight_id) | (Battle.opponent_id == knight_id)


def count_wins(knight_id):
    return db.session.scalar(
        select(func.count(Battle.id)).where(
            Battle.status == "finished",
            Battle.winner_id == knight_id,
        )
    )


def count_losses(knight_id):
    return db.session.scalar(
        select(func.count(Battle.id)).where(
            Battle.status == "finished",
            _with_knight(knight_id),
            Battle.winner_id != knight_id,
        )
    )


def last_battles(knight_id, limit=10):
    return db.session.scalars(
        select(Battle)
        .where(Battle.status == "finished", _with_knight(knight_id))
        .order_by(Battle.finished_at.desc())
        .limit(limit)
    ).all()
