import hmac
from unittest.mock import MagicMock, patch

import pytest
from errors import NotAllowed
from services import exile_service


@patch("services.exile_service.current_app", new=MagicMock(config={"SECRET_KEY": "secret"}))
def test_hash_ip_returns_hmac_sha256():
    result = exile_service.hash_ip("192.168.1.1")
    expected = hmac.new(b"secret", b"192.168.1.1", "sha256").hexdigest()

    assert result == expected


@pytest.mark.parametrize("viewer, target, expected", [
    (MagicMock(role="noble", house_id=1), MagicMock(role="knight", house_id=1, is_exiled=False), True),
    (MagicMock(role="knight", house_id=1), MagicMock(role="knight", house_id=1, is_exiled=False), False),
    (MagicMock(role="noble", house_id=1), MagicMock(role="noble", house_id=1, is_exiled=False), False),
    (MagicMock(role="noble", house_id=1), MagicMock(role="knight", house_id=2, is_exiled=False), False),
    (MagicMock(role="noble", house_id=1), MagicMock(role="knight", house_id=1, is_exiled=True), False),
])
def test_can_exile(viewer, target, expected):
    assert exile_service.can_exile(viewer, target) is expected



@patch("services.exile_service.db")
@patch("services.exile_service.exile_repo.create_exile_record")
@patch("services.exile_service.user_repo.get_user")
def test_to_exile_already_exiled(mock_get_user, mock_create_record, mock_db):
    mock_get_user.return_value = MagicMock(id=5, is_exiled=True)
    lord = MagicMock(id=1, role="noble", house_id=10)

    exile_service.to_exile(target_id=5, exiled_by=lord)

    assert mock_create_record.call_count == 0
    assert mock_db.session.commit.call_count == 0


@patch("services.exile_service.user_repo.get_user", new=MagicMock(return_value=None))
def test_to_exile_target_not_found():
    lord = MagicMock(id=1, role="noble", house_id=10)

    with pytest.raises(NotAllowed):
        exile_service.to_exile(target_id=52, exiled_by=lord)


@patch("services.exile_service.can_exile", new=MagicMock(return_value=False))
@patch("services.exile_service.user_repo.get_user")
def test_to_exile_not_allowed(mock_get_user):
    mock_get_user.return_value = MagicMock(id=5, is_exiled=False)
    lord = MagicMock(id=1)

    with pytest.raises(NotAllowed):
        exile_service.to_exile(target_id=5, exiled_by=lord)


@patch("services.exile_service.db")
@patch("services.exile_service.exile_repo.create_exile_record")
@patch("services.exile_service.can_exile", new=MagicMock(return_value=True))
@patch("services.exile_service.user_repo.get_user")
def test_to_exile_success(mock_get_user, mock_create_record, mock_db):
    target = MagicMock(id=5, is_exiled=False)
    mock_get_user.return_value = target
    lord = MagicMock(id=1)

    exile_service.to_exile(target_id=5, exiled_by=lord)

    assert target.is_exiled is True
    mock_create_record.assert_called_once_with(user_id=5, exiled_by=1)
    assert mock_db.session.commit.call_count == 1


@patch("services.exile_service.exile_repo.create_exile_record", new=MagicMock())
def test_send_to_wall():
    user = MagicMock(id=12, is_exiled=False)

    exile_service.send_to_wall(user=user, exiled_by=None)

    assert user.is_exiled is True


@patch("services.exile_service.exile_repo.is_ip_blocked")
@patch("services.exile_service.current_app", new=MagicMock())
def test_is_exiled_user_true(mock_ip_blocked):
    user = MagicMock(is_exiled=True)

    assert exile_service.is_exiled(user, "some_hash") is True
    assert mock_ip_blocked.call_count == 0


@patch("services.exile_service.exile_repo.is_ip_blocked", new=MagicMock(return_value=True))
@patch("services.exile_service.current_app", new=MagicMock(config={"EXILE_SWITCH": False}))
def test_is_exiled_switch_off():
    user = MagicMock(is_exiled=False)

    assert exile_service.is_exiled(user, "banned_hash") is False


@pytest.mark.parametrize("ip_blocked, expected", [(True, True), (False, False)])
@patch("services.exile_service.exile_repo.is_ip_blocked")
@patch("services.exile_service.current_app", new=MagicMock(config={"EXILE_SWITCH": True}))
def test_is_exiled_switch_on_checks_ip(mock_ip_blocked, ip_blocked, expected):
    mock_ip_blocked.return_value = ip_blocked

    assert exile_service.is_exiled(None, "some_hash") is expected
