from unittest.mock import MagicMock, patch

import pytest
from errors import NotAllowed, NotFound, ValidationError
from models.items import ITEM_SLOTS
from services import inventory_service


@pytest.mark.parametrize("role, knight_in_db", [
    ("noble", MagicMock()),
    ("knight", None)
])
@patch("services.inventory_service.knight_repo.get_knight")
def test_get_knight_not_allowed(mock_get_knight, role, knight_in_db):
    mock_get_knight.return_value = knight_in_db
    user = MagicMock(id=1, role=role)

    with pytest.raises(NotAllowed, match="Only knights have an inventory"):
        inventory_service.get_knight(user)


@patch("services.inventory_service.knight_repo.get_knight")
def test_get_knight_success(mock_get_knight):
    knight = MagicMock(user_id=1)
    mock_get_knight.return_value = knight
    user = MagicMock(id=1, role="knight")

    assert inventory_service.get_knight(user) is knight


@patch("services.inventory_service.inventory_repo.get_item")
@patch("services.inventory_service.inventory_repo.get_equipment")
def test_get_slots_fills_equipped_and_leaves_others_none(mock_get_equipment, mock_get_item):
    first_slot = ITEM_SLOTS[0]
    sword = MagicMock(id=10, name="Valyrian Blade")
    mock_get_equipment.return_value = [MagicMock(slot=first_slot, item_id=10)]
    mock_get_item.return_value = sword

    result = inventory_service.get_slots(knight_id=1)

    expected = {slot: None for slot in ITEM_SLOTS}
    expected[first_slot] = sword
    assert result == expected


@patch("services.inventory_service.inventory_repo.get_item", new=MagicMock(return_value=None))
@patch("services.inventory_service.get_knight", new=MagicMock(return_value=MagicMock(user_id=1)))
def test_buy_item_not_found():
    with pytest.raises(NotFound, match="No such item in the armory"):
        inventory_service.buy_item(MagicMock(id=1), item_id=50)


@patch("services.inventory_service.inventory_repo.owns_item", new=MagicMock(return_value=True))
@patch("services.inventory_service.inventory_repo.get_item", new=MagicMock(return_value=MagicMock(id=5)))
@patch("services.inventory_service.get_knight", new=MagicMock(return_value=MagicMock(user_id=1)))
def test_buy_item_already_owned():
    with pytest.raises(ValidationError, match="You already own this item"):
        inventory_service.buy_item(MagicMock(id=1), item_id=5)


@patch("services.inventory_service.db")
@patch("services.inventory_service.inventory_repo.add_owned_item")
@patch("services.inventory_service.balance_service.spend_gold")
@patch("services.inventory_service.inventory_repo.owns_item", new=MagicMock(return_value=False))
@patch("services.inventory_service.inventory_repo.get_item")
@patch("services.inventory_service.get_knight", new=MagicMock(return_value=MagicMock(user_id=1)))
def test_buy_item_rolls_back_on_error(mock_get_item, mock_spend_gold, mock_add_owned, mock_db):
    mock_get_item.return_value = MagicMock(id=5, price=100)
    mock_spend_gold.side_effect = ValidationError("Not enough gold")

    with pytest.raises(ValidationError, match="Not enough gold"):
        inventory_service.buy_item(MagicMock(id=1), item_id=5)

    assert mock_add_owned.call_count == 0
    assert mock_db.session.commit.call_count == 0
    assert mock_db.session.rollback.call_count == 1



@patch("services.inventory_service.db")
@patch("services.inventory_service.inventory_repo.add_owned_item", new=MagicMock())
@patch("services.inventory_service.balance_service.spend_gold", new=MagicMock())
@patch("services.inventory_service.inventory_repo.owns_item", new=MagicMock(return_value=False))
@patch("services.inventory_service.inventory_repo.get_item")
@patch("services.inventory_service.get_knight", new=MagicMock(return_value=MagicMock(user_id=1)))
def test_buy_item_success(mock_get_item, mock_db):
    item = MagicMock(id=5, price=300)
    mock_get_item.return_value = item

    result = inventory_service.buy_item(MagicMock(id=1), item_id=5)

    assert result is item
    assert mock_db.session.commit.call_count == 1



@patch("services.inventory_service.inventory_repo.get_item", new=MagicMock(return_value=None))
@patch("services.inventory_service.get_knight", new=MagicMock(return_value=MagicMock(user_id=1)))
def test_equip_item_not_found():
    with pytest.raises(NotFound, match="No such item in the armory"):
        inventory_service.equip(MagicMock(id=1), item_id=50)


@patch("services.inventory_service.inventory_repo.owns_item", new=MagicMock(return_value=False))
@patch("services.inventory_service.inventory_repo.get_item", new=MagicMock(return_value=MagicMock(id=5)))
@patch("services.inventory_service.get_knight", new=MagicMock(return_value=MagicMock(user_id=1)))
def test_equip_item_not_owned():
    with pytest.raises(NotAllowed, match="You must buy this item before equipping it"):
        inventory_service.equip(MagicMock(id=1), item_id=5)



@patch("services.inventory_service.db")
@patch("services.inventory_service.inventory_repo.equip")
@patch("services.inventory_service.inventory_repo.owns_item", new=MagicMock(return_value=True))
@patch("services.inventory_service.inventory_repo.get_item")
@patch("services.inventory_service.get_knight", new=MagicMock(return_value=MagicMock(user_id=1)))
def test_equip_item_success(mock_get_item, mock_repo_equip, mock_db):
    slot = ITEM_SLOTS[0]
    item = MagicMock(id=5, slot=slot)
    mock_get_item.return_value = item

    result = inventory_service.equip(MagicMock(id=1), item_id=5)

    assert result is item
    assert mock_db.session.commit.call_count == 1



@patch("services.inventory_service.db")
@patch("services.inventory_service.inventory_repo.unequip")
@patch("services.inventory_service.get_knight", new=MagicMock(return_value=MagicMock(user_id=1)))
def test_unequip_slot(mock_repo_unequip, mock_db):
    slot = ITEM_SLOTS[0]

    inventory_service.unequip(MagicMock(id=1), slot=slot)
    assert mock_db.session.commit.call_count == 1


