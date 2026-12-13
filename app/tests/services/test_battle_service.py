from datetime import UTC, datetime
from unittest.mock import MagicMock, call, patch

import pytest
from errors import NotAllowed, NotFound, ValidationError
from services import battle_service


@pytest.mark.parametrize("viewer, target, expected", [
    (MagicMock(id=1, role="noble", house_id=10), MagicMock(id=2, role="knight", house_id=20), False),
    (MagicMock(id=1, role="knight", house_id=10), MagicMock(id=2, role="peasant", house_id=20), False),
    (MagicMock(id=1, role="knight", house_id=10), MagicMock(id=1, role="knight", house_id=10), False),
    (MagicMock(id=1, role="knight", house_id=10), MagicMock(id=2, role="knight", house_id=10), False),
    (MagicMock(id=1, role="knight", house_id=None), MagicMock(id=2, role="knight", house_id=20), False),
    (MagicMock(id=1, role="knight", house_id=10), MagicMock(id=2, role="knight", house_id=None), False)
])
@patch("services.battle_service.battle_repo.has_pending_between")
def test_can_challenge_basic_rules(mock_has_pending, viewer, target, expected):
    assert battle_service.can_challenge(viewer, target) is expected



@pytest.mark.parametrize("has_pending, expected", [(True, False), (False, True)])
@patch("services.battle_service.current_app", new=MagicMock(config={"BATTLE_GOLD_REWARD": 10}))
@patch("services.battle_service.has_gold_for_duel", new=MagicMock(return_value=True))
@patch("services.battle_service.battle_repo.has_pending_between")
def test_can_challenge_checks_pending(mock_has_pending, has_pending, expected):
    viewer = MagicMock(id=1, role="knight", house_id=10)
    target = MagicMock(id=2, role="knight", house_id=20)
    mock_has_pending.return_value = has_pending

    assert battle_service.can_challenge(viewer, target) is expected



def test_challenge_knight_unknown_discipline():
    challenger = MagicMock(id=1)

    with pytest.raises(ValidationError, match="Unknown discipline"):
        battle_service.challenge_knight(challenger, opponent_id=2, discipline="invalid")


@patch("services.battle_service.current_app", new=MagicMock(config={"BATTLE_GOLD_REWARD": 10}))
@patch("services.battle_service.has_gold_for_duel", new=MagicMock(return_value=True))
@patch("services.battle_service.can_challenge", new=MagicMock(return_value=False))
@patch("services.battle_service.knight_repo.get_knight", new=MagicMock(return_value=MagicMock()))
@patch("services.battle_service.user_repo.get_user", new=MagicMock(return_value=MagicMock(id=2)))
def test_challenge_knight_not_allowed():
    challenger = MagicMock(id=1)

    with pytest.raises(ValidationError, match="You cannot challenge this knight"):
        battle_service.challenge_knight(challenger, opponent_id=2, discipline="joust")

@patch("services.battle_service.current_app", new=MagicMock(config={"BATTLE_GOLD_REWARD": 10}))
@patch("services.battle_service.has_gold_for_duel", new=MagicMock(return_value=True))
@patch("services.battle_service.db")
@patch("services.battle_service.notification_service.create")
@patch("services.battle_service.battle_repo.create_battle")
@patch("services.battle_service.can_challenge", new=MagicMock(return_value=True))
@patch("services.battle_service.knight_repo.get_knight", new=MagicMock(return_value=MagicMock()))
@patch("services.battle_service.user_repo.get_user")
def test_challenge_knight_success(mock_get_user, mock_create_battle, mock_notify, mock_db):
    challenger = MagicMock(id=1, username="Jaime")
    opponent = MagicMock(id=2)
    mock_get_user.return_value = opponent
    battle = MagicMock(id=77)
    mock_create_battle.return_value = battle

    result = battle_service.challenge_knight(challenger, opponent_id=2, discipline="joust")

    assert result is battle
    assert mock_db.session.commit.call_count == 1
    assert mock_create_battle.call_args.kwargs["gold_reward"] == 10



@patch("services.battle_service.battle_repo.get_battle", new=MagicMock(return_value=None))
def test_pending_battle_not_found():
    with pytest.raises(NotFound, match="No such duel"):
        battle_service.pending_battle(MagicMock(id=2), battle_id=10)


@patch("services.battle_service.battle_repo.get_battle")
def test_pending_battle_wrong_opponent(mock_get_battle):
    mock_get_battle.return_value = MagicMock(opponent_id=2, status="pending")

    with pytest.raises(NotAllowed, match="You're not challenged knight!"):
        battle_service.pending_battle(MagicMock(id=99), battle_id=10)

@patch("services.battle_service.battle_repo.get_battle")
def test_pending_battle_already_finished(mock_get_battle):
    mock_get_battle.return_value = MagicMock(opponent_id=2, status="finished")

    with pytest.raises(ValidationError, match="This duel has already finished"):
        battle_service.pending_battle(MagicMock(id=2), battle_id=10)

@patch("services.battle_service.battle_repo.get_battle")
def test_pending_battle_success(mock_get_battle):
    battle = MagicMock(opponent_id=2, status="pending")
    mock_get_battle.return_value = battle

    assert battle_service.pending_battle(MagicMock(id=2), battle_id=10) is battle



@patch("services.battle_service.has_gold_for_duel", new=MagicMock(return_value=True))
@patch("services.battle_service.db")
@patch("services.battle_service.fight", new=MagicMock())
@patch("services.battle_service.pending_battle")
def test_accept_duel(mock_pending, mock_db):
    battle = MagicMock(id=10, status="pending")
    mock_pending.return_value = battle
    user = MagicMock(id=2)

    result = battle_service.accept(user, battle_id=10)

    assert result is battle
    assert battle.status == "accepted"
    assert mock_db.session.commit.call_count == 1



@patch("services.battle_service.db")
@patch("services.battle_service.notification_service.create", new=MagicMock())
@patch("services.battle_service.now", new=MagicMock(return_value=datetime(2026, 12, 7, 20, 0, tzinfo=UTC)))
@patch("services.battle_service.pending_battle")
def test_decline_duel(mock_pending, mock_db):
    battle = MagicMock(id=10, challenger_id=1, discipline="melee", status="pending")
    mock_pending.return_value = battle
    user = MagicMock(id=2, username="Sandor")

    battle_service.decline(user, battle_id=10)

    assert battle.status == "declined"
    assert mock_db.session.commit.call_count == 1



@patch("services.battle_service.notification_service.create")
@patch("services.battle_service.user_repo.get_user")
@patch("services.battle_service.now", new=MagicMock(return_value=datetime(2026, 12, 7, 21, 0, tzinfo=UTC)))
@patch("services.battle_service.battle_repo.add_round")
@patch("services.battle_service.dice.bo3_battle")
@patch("services.battle_service.inventory_service.mod_stats", new=MagicMock(return_value={"strength": 10, "constitution": 10, "agility": 10}))
@patch("services.battle_service.knight_repo.get_knight", new=MagicMock(return_value=MagicMock(**{"get_stats.side_effect": lambda: {"strength": 10, "constitution": 10, "agility": 10}})))
@patch("services.battle_service.knight_repo.get_balance", new=MagicMock(return_value=0))
def test_fight_challenger_wins(mock_bo3, mock_add_round, mock_get_user, mock_notify):
    battle = MagicMock(id=5, challenger_id=1, opponent_id=2, discipline="melee", gold_reward=0, tournament_id=None)
    mock_bo3.return_value = [
        {"winner": "draw"},
        {"winner": "challenger"},
        {"winner": "challenger"},
    ]
    mock_get_user.return_value = MagicMock(username="Arthur")

    battle_service.fight(battle)

    assert battle.winner_id == 1
    assert battle.status == "finished"
    assert battle.finished_at == datetime(2026, 12, 7, 21, 0, tzinfo=UTC)
    assert mock_add_round.call_args_list == [
        call(5, 1, {"winner": "draw"}, None),
        call(5, 2, {"winner": "challenger"}, 1),
        call(5, 3, {"winner": "challenger"}, 1),
    ]
    assert mock_notify.call_count == 2




@patch("services.battle_service.notification_service.create", new=MagicMock())
@patch("services.battle_service.user_repo.get_user")
@patch("services.battle_service.now", new=MagicMock(return_value=datetime(2026, 12, 7, 21, 0, tzinfo=UTC)))
@patch("services.battle_service.battle_repo.add_round")
@patch("services.battle_service.dice.bo3_battle")
@patch("services.battle_service.inventory_service.mod_stats", new=MagicMock(return_value={"strength": 10, "constitution": 10, "agility": 10}))
@patch("services.battle_service.knight_repo.get_knight", new=MagicMock(return_value=MagicMock(**{"get_stats.side_effect": lambda: {"strength": 10, "constitution": 10, "agility": 10}})))
@patch("services.battle_service.knight_repo.get_balance", new=MagicMock(return_value=0))
def test_fight_opponent_wins(mock_bo3, mock_add_round, mock_get_user):
    battle = MagicMock(id=6, challenger_id=1, opponent_id=2, discipline="joust", gold_reward=0)
    mock_bo3.return_value = [
        {"winner": "opponent"},
        {"winner": "opponent"},
    ]
    mock_get_user.return_value = MagicMock(username="Jon")

    battle_service.fight(battle)

    assert battle.winner_id == 2
    assert battle.status == "finished"
    assert mock_add_round.call_args_list == [
        call(6, 1, {"winner": "opponent"}, 2),
        call(6, 2, {"winner": "opponent"}, 2),
    ]




@patch("services.battle_service.battle_repo.get_battle", new=MagicMock(return_value=None))
def test_battle_page_not_found():
    with pytest.raises(NotFound, match="No such duel"):
        battle_service.battle_page(MagicMock(id=1), battle_id=404)



@pytest.mark.parametrize("status, viewer_id, expected_can_answer", [
    ("pending", 2, True),
    ("pending", 1, False),
    ("finished", 2, False)
])
@patch("services.battle_service.battle_repo.get_rounds", new=MagicMock(return_value=["r1", "r2"]))
@patch("services.battle_service.dice.DISCIPLINES_STATS", new={"melee": "strength"})
@patch("services.battle_service.user_repo.get_user")
@patch("services.battle_service.battle_repo.get_battle")
def test_battle_page_success(mock_get_battle, mock_get_user, status, viewer_id, expected_can_answer):
    battle = MagicMock(id=10, challenger_id=1, opponent_id=2, discipline="melee", status=status)
    mock_get_battle.return_value = battle
    challenger = MagicMock(id=1)
    opponent = MagicMock(id=2)
    mock_get_user.side_effect = [challenger, opponent]

    result = battle_service.battle_page(MagicMock(id=viewer_id), battle_id=10)

    assert result == {
        "battle": battle,
        "challenger": challenger,
        "opponent": opponent,
        "stat_name": "strength",
        "rounds": ["r1", "r2"],
        "can_answer": expected_can_answer,
    }


@pytest.mark.parametrize("reward, loser_balance, expected", [
    (10, 50, 10),
    (10, 3, 3),
    (10, 0, 0),
])
@patch("services.battle_service.balance_service.add_gold")
@patch("services.battle_service.balance_service.spend_gold")
@patch("services.battle_service.knight_repo.get_balance")
@patch("services.battle_service.notification_service.create", new=MagicMock())
@patch("services.battle_service.user_repo.get_user", new=MagicMock(return_value=MagicMock(username="Arthur")))
@patch("services.battle_service.now", new=MagicMock())
@patch("services.battle_service.battle_repo.add_round", new=MagicMock())
@patch("services.battle_service.dice.bo3_battle", new=MagicMock(return_value=[{"winner": "challenger"}, {"winner": "challenger"}]))
@patch("services.battle_service.inventory_service.mod_stats", new=MagicMock(return_value={"strength": 10, "constitution": 10, "agility": 10}))
@patch("services.battle_service.knight_repo.get_knight", new=MagicMock(return_value=MagicMock(**{"get_stats.side_effect": lambda: {"strength": 10, "constitution": 10, "agility": 10}})))
def test_fight_winner_takes_gold(mock_get_balance, mock_spend, mock_add, reward, loser_balance, expected):
    battle = MagicMock(id=7, challenger_id=1, opponent_id=2, discipline="melee", gold_reward=reward)
    mock_get_balance.return_value = loser_balance

    battle_service.fight(battle)

    assert battle.gold_reward == expected
    mock_get_balance.assert_called_once_with(2)
    if expected > 0:
        mock_spend.assert_called_once_with(2, expected)
        mock_add.assert_called_once_with(1, expected)
    else:
        mock_spend.assert_not_called()
        mock_add.assert_not_called()


@patch("services.battle_service.has_gold_for_duel", new=MagicMock(return_value=False))
@patch("services.battle_service.current_app", new=MagicMock(config={"BATTLE_GOLD_REWARD": 10}))
def test_can_challenge_not_enough_gold():
    viewer = MagicMock(id=1, role="knight", house_id=10)
    target = MagicMock(id=2, role="knight", house_id=20)

    assert battle_service.can_challenge(viewer, target) is False


@patch("services.battle_service.has_gold_for_duel", new=MagicMock(return_value=False))
@patch("services.battle_service.current_app", new=MagicMock(config={"BATTLE_GOLD_REWARD": 10}))
def test_challenge_knight_not_enough_gold():
    with pytest.raises(ValidationError, match="You need at least 10 gold to duel"):
        battle_service.challenge_knight(MagicMock(id=1), opponent_id=2, discipline="joust")


@patch("services.battle_service.fight")
@patch("services.battle_service.has_gold_for_duel", new=MagicMock(return_value=False))
@patch("services.battle_service.pending_battle")
def test_accept_not_enough_gold(mock_pending, mock_fight):
    mock_pending.return_value = MagicMock(id=10, challenger_id=1, opponent_id=2, gold_reward=10, status="pending")

    with pytest.raises(ValidationError, match="Both knights need at least 10 gold for this duel"):
        battle_service.accept(MagicMock(id=2), battle_id=10)
    mock_fight.assert_not_called()

@pytest.mark.parametrize("old_stat, new_stat", [(10, 11), (100, 100)])
@patch("services.battle_service.notification_service.create", new=MagicMock())
@patch("services.battle_service.user_repo.get_user", new=MagicMock(return_value=MagicMock(username="Arthur")))
@patch("services.battle_service.now", new=MagicMock())
@patch("services.battle_service.battle_repo.add_round", new=MagicMock())
@patch("services.battle_service.dice.bo3_battle", new=MagicMock(return_value=[{"winner": "challenger"}, {"winner": "challenger"}]))
@patch("services.battle_service.inventory_service.mod_stats", new=MagicMock(return_value={"strength": 10, "dexterity": 10, "constitution": 10}))
@patch("services.battle_service.knight_repo.get_balance", new=MagicMock(return_value=0))
@patch("services.battle_service.knight_repo.get_knight")
def test_fight_winner_gains_stat(mock_get_knight, old_stat, new_stat):
    winner = MagicMock()
    winner.get_stats.return_value = {"strength": 10, "dexterity": 10, "constitution": old_stat}
    mock_get_knight.return_value = winner
    battle = MagicMock(id=8, challenger_id=1, opponent_id=2, discipline="melee", gold_reward=0, tournament_id=None)

    battle_service.fight(battle)

    assert winner.set_stats.call_args.args[0]["constitution"] == new_stat
