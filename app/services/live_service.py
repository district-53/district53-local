from repositories import battle_repo, knight_repo, notification_repo, tournament_repo


def get_state(user, battle_id=None, tournament_id=None):
    state = {
        "unread": notification_repo.count_unread(user.id),
        "gold": knight_repo.get_balance(user.id) if user.role == "knight" else None,
    }
    if battle_id:
        battle = battle_repo.get_battle(battle_id)
        state["battle"] = battle.status if battle else None
    if tournament_id:
        tournament = tournament_repo.get_tournament(tournament_id)
        state["tournament"] = tournament.status if tournament else None
    return state
