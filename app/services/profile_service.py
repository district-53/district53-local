from errors import ValidationError
from extensions import db
from models import User
from repositories import battle_repo, knight_repo, picture_repo, user_repo


def update_profile(user: User, *, username, email, password, stats, photo):
    if username != user.username and user_repo.username_taken(username):
        raise ValidationError("This username is already taken.")
    if email != user.email and user_repo.email_taken(email):
        raise ValidationError("This email is already registered.")

    knight = knight_repo.get_knight(user.id)
    if knight is not None:
        knight.validate_stats(stats)

    picture = None
    try:
        if photo is not None:
            picture = picture_repo.save_picture(photo)
            user.photo_id = picture.id
        if knight:
            knight.set_stats(stats)
        user.username = username
        user.email = email
        if password:
            user.set_password(password)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

def change_avatar(user: User, photo):
    picture = None
    try:
        picture = picture_repo.save_picture(photo)
        user.photo_id = picture.id
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return picture

def battle_record(knight_id) -> dict:
    history = []
    for battle in battle_repo.last_battles(knight_id):
        if battle.challenger_id == knight_id:
            opponent_id = battle.opponent_id
        else:
            opponent_id = battle.challenger_id
        history.append({
            "opponent": user_repo.get_user(opponent_id).username,
            "discipline": battle.discipline,
            "result": "Win" if battle.winner_id == knight_id else "Loss",
            "date": battle.finished_at,
        })

    return {
        "wins": battle_repo.count_wins(knight_id),
        "losses": battle_repo.count_losses(knight_id),
        "history": history,
    }
