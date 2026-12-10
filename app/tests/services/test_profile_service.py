from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import pytest
from errors import ValidationError
from services import profile_service


@patch("services.profile_service.user_repo.username_taken", new=MagicMock(return_value=True))
def test_update_profile_username_taken():
    user = MagicMock(username="old_name", email="a@gmail.com")

    with pytest.raises(ValidationError, match="This username is already taken."):
        profile_service.update_profile(user, username="new_name", email="a@gmail.com", password=None, stats={}, photo=None)


@patch("services.profile_service.user_repo.email_taken", new=MagicMock(return_value=True))
@patch("services.profile_service.user_repo.username_taken")
def test_update_profile_email_taken(mock_username_taken):
    user = MagicMock(username="same_name", email="old@gmail.com")

    with pytest.raises(ValidationError, match="This email is already registered."):
        profile_service.update_profile(user, username="same_name", email="new@gmail.com", password=None, stats={}, photo=None)

    assert mock_username_taken.call_count == 0


@patch("services.profile_service.db")
@patch("services.profile_service.picture_repo.save_picture")
@patch("services.profile_service.knight_repo.get_knight")
@patch("services.profile_service.user_repo.email_taken", new=MagicMock(return_value=False))
@patch("services.profile_service.user_repo.username_taken", new=MagicMock(return_value=False))
def test_update_profile_knight_full_update_success(mock_get_knight, mock_save_picture, mock_db):
    user = MagicMock(id=1, username="old", email="old@gmail.com")
    knight = MagicMock()
    mock_get_knight.return_value = knight
    mock_save_picture.return_value = MagicMock(id=77)
    photo = MagicMock()
    stats = {"strength": 10}

    profile_service.update_profile(user, username="new", email="new@gmail.com", password="secret", stats=stats, photo=photo)

    assert user.photo_id == 77
    assert user.username == "new"
    assert user.email == "new@gmail.com"
    assert mock_db.session.commit.call_count == 1
    assert mock_db.session.rollback.call_count == 0



@patch("services.profile_service.db")
@patch("services.profile_service.picture_repo.save_picture", new=MagicMock())
@patch("services.profile_service.knight_repo.get_knight", new=MagicMock(return_value=None))
def test_update_profile_non_knight_minimal_update_without_photo_or_password(mock_db):
    user = MagicMock(id=2, username="jon", email="jon@gmail.com")

    profile_service.update_profile(user, username="jon", email="jon@gmail.com", password="", stats=None, photo=None)
    assert mock_db.session.commit.call_count == 1


@patch("services.profile_service.db")
@patch("services.profile_service.picture_repo.save_picture")
@patch("services.profile_service.knight_repo.get_knight", new=MagicMock(return_value=None))
def test_update_profile_rolls_back_on_error(mock_save_picture, mock_db):
    user = MagicMock(id=2, username="jon", email="jon@gmail.com")
    mock_save_picture.side_effect = RuntimeError("Disk full")

    with pytest.raises(RuntimeError, match="Disk full"):
        profile_service.update_profile(user, username="jon", email="jon@gmail.com", password=None, stats=None, photo=MagicMock())

    assert mock_db.session.commit.call_count == 0
    assert mock_db.session.rollback.call_count == 1


@patch("services.profile_service.db")
@patch("services.profile_service.picture_repo.save_picture")
def test_change_avatar_success(mock_save_picture, mock_db):
    user = MagicMock(id=1)
    pic = MagicMock(id=88)
    mock_save_picture.return_value = pic
    photo = MagicMock()

    result = profile_service.change_avatar(user, photo)

    assert result is pic
    assert user.photo_id == 88
    assert mock_db.session.commit.call_count == 1
    assert mock_db.session.rollback.call_count == 0


@patch("services.profile_service.db")
@patch("services.profile_service.picture_repo.save_picture")
def test_change_avatar_rolls_back_on_error(mock_save_picture, mock_db):
    user = MagicMock(id=1)
    mock_save_picture.side_effect = RuntimeError("S3 timeout")

    with pytest.raises(RuntimeError, match="S3 timeout"):
        profile_service.change_avatar(user, MagicMock())

    assert mock_db.session.commit.call_count == 0
    assert mock_db.session.rollback.call_count == 1


@patch("services.profile_service.battle_repo.count_losses", new=MagicMock(return_value=1))
@patch("services.profile_service.battle_repo.count_wins", new=MagicMock(return_value=4))
@patch("services.profile_service.user_repo.get_user")
@patch("services.profile_service.battle_repo.last_battles")
def test_battle_record_builds_history_for_challenger_and_opponent(mock_last_battles, mock_get_user):
    t1 = datetime(2026, 12, 6, 14, 0, tzinfo=UTC)
    t2 = datetime(2026, 12, 7, 19, 30, tzinfo=UTC)

    b1 = MagicMock(challenger_id=1, opponent_id=2, discipline="joust", winner_id=1, finished_at=t1)
    b2 = MagicMock(challenger_id=3, opponent_id=1, discipline="melee", winner_id=3, finished_at=t2)
    mock_last_battles.return_value = [b1, b2]

    mock_get_user.side_effect = [MagicMock(username="Jaime"), MagicMock(username="Sandor")]

    result = profile_service.battle_record(knight_id=1)

    assert result == {
        "wins": 4,
        "losses": 1,
        "history": [
            {"opponent": "Jaime", "discipline": "joust", "result": "Win", "date": t1},
            {"opponent": "Sandor", "discipline": "melee", "result": "Loss", "date": t2},
        ],
    }
