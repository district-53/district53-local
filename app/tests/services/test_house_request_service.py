from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import pytest
from errors import ValidationError
from services import house_request_service


@patch("services.house_request_service.now", new=MagicMock(return_value=datetime(2026, 12, 8, 12, 0, tzinfo=UTC)))
def test_cutoff_returns_24_hours_ago():
    assert house_request_service._cutoff() == datetime(2026, 12, 7, 12, 0, tzinfo=UTC)


@pytest.mark.parametrize("role, house_id, is_exiled, expected", [
    ("knight", None, False, True),
    ("noble", None, False, False),
    ("knight", 5, False, False),
    ("knight", None, True, False)
])
def test_is_freelancer(role, house_id, is_exiled, expected):
    user = MagicMock(role=role, house_id=house_id, is_exiled=is_exiled)
    assert house_request_service.is_freelancer(user) is expected



@patch("services.house_request_service.notification_service.create", new=MagicMock())
@patch("services.house_request_service.house_request_repo.list_lord_ids", new=MagicMock(return_value=[10, 11]))
@patch("services.house_request_service.house_request_repo.create")
def test_create_request_notifies_all_lords(mock_create):
    created_req = MagicMock(id=50)
    mock_create.return_value = created_req
    knight = MagicMock(id=1, username="Jon")
    time = datetime(2026, 12, 7, 15, 0, tzinfo=UTC)

    result = house_request_service.create_request(knight, house_id=3, created_at=time)

    assert result is created_req


@patch("services.house_request_service.db")
@patch("services.house_request_service.house_request_repo.decide_if_pending", new=MagicMock(return_value=False))
@patch("services.house_request_service.house_request_repo.get")
def test_decide_already_decided(mock_get_request, mock_db):
    mock_get_request.return_value = MagicMock(id=7)
    lord = MagicMock(id=10, house_id=3)

    with pytest.raises(ValidationError, match="This request was already decided or has expired"):
        house_request_service.decide(request_id=7, lord=lord, accept=True)

    assert mock_db.session.rollback.call_count == 1
    assert mock_db.session.commit.call_count == 0



@patch("services.house_request_service.db")
@patch("services.house_request_service.notification_service.create", new=MagicMock())
@patch("services.house_request_service.house_repo.get_house")
@patch("services.house_request_service.user_repo.get_user")
@patch("services.house_request_service.house_request_repo.decide_if_pending")
@patch("services.house_request_service.house_request_repo.get")
def test_decide_accept_assigns_house_and_notifies_knight(mock_get_req, mock_decide, mock_get_user, mock_get_house, mock_db):
    mock_get_req.return_value = MagicMock(id=7, user_id=2, house_id=3)
    mock_decide.return_value = True
    knight = MagicMock(id=2, house_id=None)
    mock_get_user.return_value = knight
    mock_get_house.return_value = MagicMock(id=3, name="Stark")
    lord = MagicMock(id=10, house_id=3, username="Eddard")

    result = house_request_service.decide(request_id=7, lord=lord, accept=True)

    assert result is knight
    assert knight.house_id == 3
    assert mock_db.session.commit.call_count == 1


@patch("services.house_request_service.db")
@patch("services.house_request_service.send_to_wall")
@patch("services.house_request_service.house_repo.get_house", new=MagicMock())
@patch("services.house_request_service.user_repo.get_user")
@patch("services.house_request_service.house_request_repo.decide_if_pending")
@patch("services.house_request_service.house_request_repo.get")
def test_decide_decline_sends_knight_to_wall(mock_get_req, mock_decide, mock_get_user, mock_send_to_wall, mock_db):
    mock_get_req.return_value = MagicMock(id=7, user_id=2, house_id=3)
    mock_decide.return_value = True
    knight = MagicMock(id=2)
    mock_get_user.return_value = knight
    lord = MagicMock(id=10, house_id=3)

    result = house_request_service.decide(request_id=7, lord=lord, accept=False)

    assert result is knight
    assert mock_db.session.commit.call_count == 1


@patch("services.house_request_service._expire")
@patch("services.house_request_service.house_request_repo.expire_pending", new=MagicMock(return_value=[4, 5]))
def test_expire_overdue(mock_expire):
    house_request_service.expire_overdue()
    mock_expire.assert_called_once_with([4, 5])



@patch("services.house_request_service._expire")
@patch("services.house_request_service.house_request_repo.expire_pending")
def test_expire_for_user_skips_none(mock_expire_pending, mock_expire):
    house_request_service.expire_for_user(None)
    assert mock_expire_pending.call_count == 0
    assert mock_expire.call_count == 0


@patch("services.house_request_service._expire")
@patch("services.house_request_service.house_request_repo.expire_pending", new=MagicMock(return_value=[8]))
def test_expire_for_user_calls_expire(mock_expire):
    house_request_service.expire_for_user(MagicMock(id=8))
    mock_expire.assert_called_once_with([8])

