from unittest.mock import patch

import pytest
from errors import NotFound, ValidationError
from services import balance_service


@patch("services.balance_service.knight_repo.get_balance")
def test_get_balance_success(mock_get_balance):
    mock_get_balance.return_value = 150
    assert balance_service.get_balance(user_id=1) == 150   
  
@patch("services.balance_service.knight_repo.get_balance")
def test_get_balance_failure(mock_get_balance):
    mock_get_balance.return_value = None

    with pytest.raises(NotFound, match="Knight not found"):
        balance_service.get_balance(user_id=1)


@pytest.mark.parametrize("bad_amount", ["hello", 10.5, True, 0, -5, None])
def test_add_gold_failure_amount(bad_amount):
    with pytest.raises(ValidationError, match="Amount must be a positive integer"):
        balance_service.add_gold(user_id=1, amount = bad_amount)


@patch("services.balance_service.knight_repo.get_knight")
def test_add_gold_failure_knight(mock_get_knight):
    mock_get_knight.return_value = None

    with pytest.raises(NotFound, match="Knight not found"):
        balance_service.add_gold(user_id=1, amount = 5)


@patch("services.balance_service.knight_repo.add_gold")
@patch("services.balance_service.knight_repo.get_knight")
def test_add_gold_success(mock_get_knight, mock_add_gold):
    mock_get_knight.return_value = 30
    mock_add_gold.return_value = 50

    assert balance_service.add_gold(1, 20) == 50




@pytest.mark.parametrize("bad_amount", ["hello", 10.5, True, -5, None])
def test_spend_gold_failure_amount(bad_amount):
    with pytest.raises(ValidationError, match="Amount must be a non-negative integer"):
        balance_service.spend_gold(user_id=1, amount = bad_amount)


@patch("services.balance_service.knight_repo.get_balance")
def test_spend_gold_failure_knight(mock_get_balance):
    mock_get_balance.return_value = None

    with pytest.raises(NotFound, match="Knight not found"):
        balance_service.spend_gold(user_id=1, amount=20)


@patch("services.balance_service.knight_repo.spend_gold")
@patch("services.balance_service.knight_repo.get_balance")
def test_spend_gold_not_enough_gold(mock_get_balance, mock_spend_gold):
    mock_get_balance.return_value = 30
    mock_spend_gold.return_value = 30

    with pytest.raises(ValidationError, match="Not enough gold"):
        balance_service.spend_gold(user_id=1, amount=50)


@patch("services.balance_service.knight_repo.spend_gold")
@patch("services.balance_service.knight_repo.get_balance")
def test_spend_gold_success(mock_get_balance, mock_spend_gold):
    mock_get_balance.return_value = 50
    mock_spend_gold.return_value = 30

    assert balance_service.spend_gold(1, 20) == 30





