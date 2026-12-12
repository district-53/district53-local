from unittest.mock import MagicMock, patch

import pytest
from errors import AlreadyRegistered, ValidationError
from services import auth_service


@patch("services.auth_service.db")
@patch("services.auth_service.exile_repo.record_ip")
@patch("services.auth_service.user_repo.get_user_by_username")
def test_auth_user_not_found(mock_get_user, mock_record_ip, mock_db):
    mock_get_user.return_value = None

    result = auth_service.auth("ghost", "1234", "127.0.0.1")

    assert result is None
    assert mock_record_ip.call_count == 0
    assert mock_db.session.commit.call_count == 0


@patch("services.auth_service.db")
@patch("services.auth_service.exile_repo.record_ip")
@patch("services.auth_service.user_repo.get_user_by_username")
def test_auth_wrong_password(mock_get_user, mock_record_ip, mock_db):
    user = MagicMock()
    user.check_password.return_value = False
    mock_get_user.return_value = user

    result = auth_service.auth("arthur", "wrong_pass", "127.0.0.1")

    assert result is None
    assert mock_record_ip.call_count == 0
    assert mock_db.session.commit.call_count == 0


@patch("services.auth_service.db")
@patch("services.auth_service.hash_ip", return_value="hashed_127")
@patch("services.auth_service.exile_repo.record_ip")
@patch("services.auth_service.user_repo.get_user_by_username")
def test_auth_success(mock_get_user, mock_record_ip, mock_hash_ip, mock_db):
    user = MagicMock(id=7)
    user.check_password.return_value = True
    mock_get_user.return_value = user

    result = auth_service.auth("arthur", "secret", "127.0.0.1")

    assert result == user
    mock_hash_ip.assert_called_once_with("127.0.0.1")
    mock_record_ip.assert_called_once_with(7, "hashed_127")
    assert mock_db.session.commit.call_count == 1



@pytest.mark.parametrize("bad_name", ["", None])
def test_create_new_house_empty_name(bad_name):
    with pytest.raises(ValidationError, match="House name is required"):
        auth_service.create_new_house(name=bad_name, motto="Winter is Coming", sigil=MagicMock())


@patch("services.auth_service.house_repo.house_name_taken", new=MagicMock(return_value=True))
def test_create_new_house_name_taken():
    with pytest.raises(ValidationError, match="This house already exists"):
        auth_service.create_new_house(name="Stark", motto="Winter is Coming", sigil=MagicMock())


@pytest.mark.parametrize("bad_motto", ["", None])
@patch("services.auth_service.house_repo.house_name_taken", new=MagicMock(return_value=False))
def test_create_new_house_empty_motto(bad_motto):
    with pytest.raises(ValidationError, match="House motto is required"):
        auth_service.create_new_house(name="Stark", motto=bad_motto, sigil=MagicMock())


@patch("services.auth_service.house_repo.house_name_taken", new=MagicMock(return_value=False))
def test_create_new_house_missing_sigil():
    with pytest.raises(ValidationError, match="You must upload a house sigil"):
        auth_service.create_new_house(name="Stark", motto="Winter is Coming", sigil=None)


@patch("services.auth_service.house_repo.create_house")
@patch("services.auth_service.picture_repo.save_picture")
@patch("services.auth_service.house_repo.house_name_taken", return_value=False)
def test_create_new_house_success(mock_taken, mock_save_pic, mock_create_house):
    fake_sigil = MagicMock()
    mock_save_pic.return_value = MagicMock(id=55)
    expected_house = MagicMock(id=10, name="Stark")
    mock_create_house.return_value = expected_house

    result = auth_service.create_new_house(name="Stark", motto="Winter is Coming", sigil=fake_sigil)

    assert result == expected_house
    mock_save_pic.assert_called_once_with(fake_sigil)
    mock_create_house.assert_called_once_with(
        name="Stark", motto="Winter is Coming", sigil_id=55, status="pending", head_user_id=None, created_by=None,
    )





VALID_DATA = {
    "role": "commonfolk",
    "username": "jon_snow",
    "email": "jon@gmail.com",
    "password": "jon",
    "house_id": None,
    "is_new_house": False,
    "name": None,
    "motto": None,
    "sigil": None,
    "stats": None,
    "photo": None,
    "ip": "10.0.0.1",
}


@pytest.mark.parametrize("field, bad_value, error_text", [
    ("role", "unlnown_role", "Unknown role"),
    ("username", "", "Username is required"),
    ("email", "", "Email is required"),
])
def test_reg_basic_validation_errors(field, bad_value, error_text):
    data = VALID_DATA.copy()
    data[field] = bad_value

    with pytest.raises(ValidationError, match=error_text):
        auth_service.reg(**data)


@patch("services.auth_service.user_repo.get_user_by_username")
def test_reg_already_registered(mock_get_user):
    mock_get_user.return_value = MagicMock(email="jon@gmail.com")

    with pytest.raises(AlreadyRegistered, match="You already have an account"):
        auth_service.reg(**VALID_DATA)


@patch("services.auth_service.user_repo.get_user_by_username")
def test_reg_username_taken(mock_get_user):
    mock_get_user.return_value = MagicMock(email="other@gmail.com")

    with pytest.raises(ValidationError, match="This username already taken"):
        auth_service.reg(**VALID_DATA)


@patch("services.auth_service.user_repo.email_taken", new=MagicMock(return_value=True))
@patch("services.auth_service.user_repo.get_user_by_username", new=MagicMock(return_value=None))
def test_reg_email_taken():
    with pytest.raises(ValidationError, match="This email already registered"):
        auth_service.reg(**VALID_DATA)


@patch("services.auth_service.user_repo.email_taken", new=MagicMock(return_value=False))
@patch("services.auth_service.user_repo.get_user_by_username", new=MagicMock(return_value=None))
def test_reg_noble_without_photo():
    data = VALID_DATA.copy()
    data["role"] = "noble"
    data["photo"] = None

    with pytest.raises(ValidationError, match="You must upload a portrait"):
        auth_service.reg(**data)


@patch("services.auth_service.house_repo.get_house", new=MagicMock(return_value=None))
@patch("services.auth_service.user_repo.email_taken", new=MagicMock(return_value=False))
@patch("services.auth_service.user_repo.get_user_by_username", new=MagicMock(return_value=None))
def test_reg_noble_house_not_found():
    data = VALID_DATA.copy()
    data["role"] = "noble"
    data["photo"] = MagicMock()
    data["is_new_house"] = False
    data["house_id"] = 4

    with pytest.raises(ValidationError, match="Choose an active house"):
        auth_service.reg(**data)


@patch("services.auth_service.db")
@patch("services.auth_service.hash_ip", new=MagicMock(return_value="hashed_ip"))
@patch("services.auth_service.exile_repo.record_ip", new=MagicMock())
@patch("services.auth_service.user_repo.create_user")
@patch("services.auth_service.picture_repo.save_picture")
@patch("services.auth_service.create_new_house")
@patch("services.auth_service.validate_new_house", new=MagicMock())
@patch("services.auth_service.user_repo.email_taken", new=MagicMock(return_value=False))
@patch("services.auth_service.user_repo.get_user_by_username", new=MagicMock(return_value=None))
def test_reg_noble_creates_new_house_success(mock_create_house, mock_save_pic, mock_create_user, mock_db):
    new_house = MagicMock(id=12, created_by=None)
    mock_create_house.return_value = new_house
    mock_save_pic.return_value = MagicMock(id=34, uploaded_by=None)
    created_user = MagicMock(id=1)
    mock_create_user.return_value = created_user

    data = VALID_DATA.copy()
    data["role"] = "noble"
    data["photo"] = MagicMock()
    data["is_new_house"] = True
    data["name"] = "Stark"
    data["motto"] = "Winter is Coming"
    data["sigil"] = MagicMock()

    result = auth_service.reg(**data)

    assert result == created_user
    assert new_house.created_by == 1
    assert mock_db.session.commit.call_count == 1


@patch("services.auth_service.house_repo.get_house", new=MagicMock(return_value=None))
@patch("services.auth_service.user_repo.email_taken", new=MagicMock(return_value=False))
@patch("services.auth_service.user_repo.get_user_by_username", new=MagicMock(return_value=None))
def test_reg_knight_house_not_found():
    data = VALID_DATA.copy()
    data["role"] = "knight"
    data["photo"] = MagicMock()
    data["house_id"] = 50

    with pytest.raises(ValidationError, match="Choose an active house"):
        auth_service.reg(**data)


@patch("services.auth_service.db")
@patch("services.auth_service.hash_ip", new=MagicMock(return_value="hashed_ip"))
@patch("services.auth_service.exile_repo.record_ip", new=MagicMock())
@patch("services.auth_service.house_request_service.create_request")
@patch("services.auth_service.user_repo.create_user")
@patch("services.auth_service.picture_repo.save_picture")
@patch("services.auth_service.Knight.validate_starting_stats")
@patch("services.auth_service.house_repo.get_house")
@patch("services.auth_service.user_repo.email_taken", new=MagicMock(return_value=False))
@patch("services.auth_service.user_repo.get_user_by_username", new=MagicMock(return_value=None))
def test_reg_knight_success(mock_get_house, mock_validate_stats, mock_save_pic, mock_create_user, mock_create_req, mock_db):
    mock_get_house.return_value = MagicMock(id=5)
    mock_save_pic.return_value = MagicMock(id=40, uploaded_by=None)
    created_user = MagicMock(id=202)
    mock_create_user.return_value = created_user

    data = VALID_DATA.copy()
    data["role"] = "knight"
    data["photo"] = MagicMock()
    data["house_id"] = 5
    data["stats"] = {"strength": 5}

    result = auth_service.reg(**data)

    assert result == created_user
    mock_validate_stats.assert_called_once_with({"strength": 5})
    mock_create_req.assert_called_once_with(created_user, 5)
    assert mock_db.session.commit.call_count == 1


@patch("services.auth_service.db")
@patch("services.auth_service.hash_ip", new=MagicMock(return_value="hashed"))
@patch("services.auth_service.exile_repo.record_ip")
@patch("services.auth_service.user_repo.create_user")
@patch("services.auth_service.user_repo.email_taken", new=MagicMock(return_value=False))
@patch("services.auth_service.user_repo.get_user_by_username", new=MagicMock(return_value=None))
def test_reg_rolls_back_on_error(mock_create_user, mock_record_ip, mock_db):
    mock_create_user.return_value=MagicMock(id=1)
    mock_record_ip.side_effect=RuntimeError("DB error")
    with pytest.raises(RuntimeError, match="DB error"):
        auth_service.reg(**VALID_DATA)

    assert mock_db.session.rollback.call_count == 1
    assert mock_db.session.commit.call_count == 0
