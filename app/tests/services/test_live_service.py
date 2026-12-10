from unittest.mock import MagicMock, patch

import pytest
from services import live_service


@pytest.mark.parametrize("role, expected_gold", [("knight", 30), ("noble", None)])
@patch("services.live_service.knight_repo.get_balance", new=MagicMock(return_value=30))
@patch("services.live_service.notification_repo.count_unread", new=MagicMock(return_value=2))
def test_get_state_basic(role, expected_gold):
    user = MagicMock(id=1, role=role)

    assert live_service.get_state(user) == {"unread": 2, "gold": expected_gold}


@patch("services.live_service.tournament_repo.get_tournament", new=MagicMock(return_value=MagicMock(status="running")))
@patch("services.live_service.battle_repo.get_battle", new=MagicMock(return_value=MagicMock(status="finished")))
@patch("services.live_service.knight_repo.get_balance", new=MagicMock(return_value=30))
@patch("services.live_service.notification_repo.count_unread", new=MagicMock(return_value=0))
def test_get_state_with_battle_and_tournament():
    user = MagicMock(id=1, role="knight")

    state = live_service.get_state(user, battle_id=5, tournament_id=3)

    assert state["battle"] == "finished"
    assert state["tournament"] == "running"


@patch("services.live_service.battle_repo.get_battle", new=MagicMock(return_value=None))
@patch("services.live_service.notification_repo.count_unread", new=MagicMock(return_value=0))
def test_get_state_missing_battle():
    user = MagicMock(id=1, role="noble")

    assert live_service.get_state(user, battle_id=404)["battle"] is None
