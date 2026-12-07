from datetime import date
from unittest.mock import MagicMock, patch

import pytest
from errors import ValidationError
from services import spy_service


@pytest.mark.parametrize("viewer, knight, stats_visible, expected", [
    (MagicMock(id=1, role="knight"), MagicMock(user_id=2), False, True),
    (MagicMock(id=1, role="noble"), MagicMock(user_id=2), False, False),
    (MagicMock(id=1, role="knight"), MagicMock(user_id=1), False, False),
    (MagicMock(id=1, role="knight"), MagicMock(user_id=2), True, False)
])
def test_can_reveal(viewer, knight, stats_visible, expected):
    assert spy_service.can_reveal(viewer, knight, stats_visible) is expected



@pytest.mark.parametrize("viewer, knight, target_house_id, expected", [
    (MagicMock(id=1, role="noble", house_id=99), MagicMock(user_id=2, knight_type="black"), 10, True),
    (MagicMock(id=2, role="knight", house_id=10), MagicMock(user_id=2, knight_type="black"), 10, True),
    (MagicMock(id=1, role="commomfolk", house_id=None), MagicMock(user_id=2, knight_type="white"), 10, True),
    (MagicMock(id=1, role="knight", house_id=10), MagicMock(user_id=2, knight_type="black"), 10, True),
    (MagicMock(id=1, role="commomfolk", house_id=None), MagicMock(user_id=2, knight_type="black"), 10, False)
])
def test_can_see_stats_success(viewer, knight, target_house_id, expected):
    assert spy_service.can_see_stats(viewer, knight, target_house_id) is expected


@patch("services.spy_service.gossip_repo.is_revealed")
@patch("services.spy_service.knight_repo.get_knight")
def test_can_see_stats_same_company(mock_get_knight, mock_is_revealed):
    viewer = MagicMock(id=1, role="knight", house_id=10)
    knight = MagicMock(user_id=2, knight_type="black", company_id=5)
    mock_get_knight.return_value = MagicMock(company_id=5)

    assert spy_service.can_see_stats(viewer, knight, target_house_id=20) is True



@pytest.mark.parametrize("revealed, expected", [(True, True), (False, False)])
@patch("services.spy_service.gossip_repo.is_revealed")
@patch("services.spy_service.knight_repo.get_knight")
def test_can_see_stats_gossip_key(mock_get_knight, mock_is_revealed, revealed, expected):
    viewer = MagicMock(id=1, role="knight", house_id=None)
    knight = MagicMock(user_id=2, knight_type="black", company_id=5)
    mock_get_knight.return_value = MagicMock(company_id=100)  
    mock_is_revealed.return_value = revealed

    assert spy_service.can_see_stats(viewer, knight, target_house_id=None) is expected




@patch("services.spy_service.db")
@patch("services.spy_service._new_gossip_key")
@patch("services.spy_service.gossip_repo.has_used_today", new=MagicMock(return_value=True))
@patch("services.spy_service.knight_repo.get_knight")
@patch("services.spy_service.today", new=MagicMock(return_value=date(2026, 12, 7)))
def test_get_or_create_daily_gossip_returns_existing(mock_get_knight, mock_new_key, mock_db):
    mock_get_knight.return_value = MagicMock(gossip_key="GOSP-AAAA1111", key_date=date(2026, 12, 7))

    result = spy_service.get_or_create_daily_gossip(knight_id=5)

    assert result == {
        "key": "GOSP-AAAA1111",
        "date": date(2026, 12, 7),
        "used_today": True,
    }
    assert mock_new_key.call_count == 0
    assert mock_db.session.commit.call_count == 0



@pytest.mark.parametrize("old_date, old_key", [(date(2026, 12, 6), "GOSP-OLD00000"), (date(2026, 12, 7), None)])
@patch("services.spy_service.db")
@patch("services.spy_service._new_gossip_key", new=MagicMock(return_value="GOSP-NEW00000"))
@patch("services.spy_service.gossip_repo.has_used_today", new=MagicMock(return_value=False))
@patch("services.spy_service.knight_repo.get_knight")
@patch("services.spy_service.today", new=MagicMock(return_value=date(2026, 12, 7)))
def test_get_or_create_daily_gossip_generates_new(mock_get_knight, mock_db, old_date, old_key):
    knight = MagicMock(gossip_key=old_key, key_date=old_date)
    mock_get_knight.return_value = knight

    result = spy_service.get_or_create_daily_gossip(knight_id=5)

    assert knight.gossip_key == "GOSP-NEW00000"
    assert mock_db.session.commit.call_count == 1
    assert result == {
        "key": "GOSP-NEW00000",
        "date": date(2026, 12, 7),
        "used_today": False,
    }


@pytest.mark.parametrize("viewer, viewer_knight", [
    (MagicMock(id=1, role="noble"), MagicMock()),
    (MagicMock(id=1, role="knight"), None)
])
@patch("services.spy_service.knight_repo.get_knight")
def test_use_gossip_key_only_knights(mock_get_knight, viewer, viewer_knight):
    mock_get_knight.return_value = viewer_knight

    with pytest.raises(ValidationError, match="Only knights can use gossip keys"):
        spy_service.use_gossip_key(viewer, target_id=2, entered_key="GOSP-1")


@patch("services.spy_service.knight_repo.get_knight", new=MagicMock(return_value=MagicMock()))
def test_use_gossip_key_self_target():
    viewer = MagicMock(id=1, role="knight")

    with pytest.raises(ValidationError, match="You already know your own stats"):
        spy_service.use_gossip_key(viewer, target_id=1, entered_key="GOSP-1")
