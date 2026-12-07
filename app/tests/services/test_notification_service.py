from unittest.mock import MagicMock, patch

import pytest
from errors import ValidationError
from services import notification_service


def test_create_unknown_kind():
    with pytest.raises(ValidationError, match="Unknown kind"):
        notification_service.create(user_id=1, kind="Unknown kind", text="", link="")

@pytest.mark.parametrize("empty_text", ["", "   ", "\n\t"])
def test_create_empty_text(empty_text):
    valid_kind = "house_request"
    with pytest.raises(ValidationError, match="Notification text cannot be empty"):
        notification_service.create(user_id=1, kind=valid_kind, text=empty_text, link="/")


@patch("services.notification_service.notification_repo.create_notification")
def test_create_success(mock_create):
    valid_kind = "house_request"
    mock_create.return_value = {"id": 10}
    assert notification_service.create(user_id=1, kind=valid_kind, text="text", link="/") == {"id": 10}




@patch("services.notification_service.notification_repo.list_by_user")
def test_get_inbox(mock_list):
    mock_list.return_value = ["1", "2"]
    assert notification_service.get_inbox(user_id=1) == ["1", "2"]


@patch("services.notification_service.notification_repo.count_unread")
def test_get_unread_count(mock_count):
    mock_count.return_value = 3
    assert notification_service.get_unread_count(user_id=1) == 3





@patch("services.notification_service.notification_repo.get_notification")
def test_mark_read_empty_notification(empty_notification):
    empty_notification.return_value = None
    with pytest.raises(ValidationError, match="Notification not found"):
        notification_service.mark_read(notification_id=1, user_id=1)


@patch("services.notification_service.notification_repo.get_notification")
def test_mark_read_wrong_user(mock_get_notification):
    mock_get_notification.return_value = MagicMock(user_id=2, is_read=False)

    with pytest.raises(ValidationError, match="Notification not found"):
        notification_service.mark_read(notification_id=10, user_id=1)


@patch("services.notification_service.db")
@patch("services.notification_service.notification_repo.mark_as_read")
@patch("services.notification_service.notification_repo.get_notification")
def test_mark_read_already_read(mock_get_notification, mock_mark, mock_db):
    mock_get_notification.return_value = MagicMock(user_id=1, is_read=True)

    notification_service.mark_read(notification_id=10, user_id=1)

    assert mock_mark.call_count == 0
    assert mock_db.session.commit.call_count == 0



@patch("services.notification_service.db")
@patch("services.notification_service.notification_repo.mark_as_read")
@patch("services.notification_service.notification_repo.get_notification")
def test_mark_read_success(mock_get_notification, mock_mark, mock_db):
    mock_get_notification.return_value = MagicMock(user_id=1, is_read=False)

    notification_service.mark_read(notification_id=10, user_id=1)

    assert mock_mark.call_count == 1
    assert mock_db.session.commit.call_count == 1


@patch("services.notification_service.db")
@patch("services.notification_service.notification_repo.mark_all_as_read")
def test_mark_all_read_success(mock_mark_all_as_read, mock_db):
    notification_service.mark_all_read(user_id=1)

    assert mock_mark_all_as_read.call_count == 1
    assert mock_db.session.commit.call_count == 1

