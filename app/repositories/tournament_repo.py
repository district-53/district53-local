from extensions import db
from models.tournaments import Tournament, TournamentEntry
from sqlalchemy import func, select


def get_tournament(tournament_id):
    return db.session.get(Tournament, tournament_id)


def list_tournaments():
    return db.session.scalars(select(Tournament).order_by(Tournament.starts_at)).all()


def create_tournament(name, discipline, league, host_house_id, created_by, starts_at, gold_reward=0, item_id=None):
    tournament = Tournament(
        name=name,
        discipline=discipline,
        league=league,
        gold_reward=gold_reward,
        item_id=item_id,
        host_house_id=host_house_id,
        created_by=created_by,
        starts_at=starts_at,
    )
    db.session.add(tournament)
    db.session.flush()
    return tournament


def add_tournament_entry(tournament_id, knight_id):
    entry = TournamentEntry(
        tournament_id=tournament_id,
        knight_id=knight_id,
    )
    db.session.add(entry)
    db.session.flush()
    return entry


def list_participant_ids(tournament_id):
    return db.session.scalars(select(TournamentEntry.knight_id).where(TournamentEntry.tournament_id == tournament_id)).all()


def count_entries(tournament_id):
    return db.session.scalar(select(func.count(TournamentEntry.id)).where(TournamentEntry.tournament_id == tournament_id))
