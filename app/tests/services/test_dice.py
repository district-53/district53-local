from unittest.mock import patch
from services import dice


def test_ability_modifier():
    assert dice.ability_modifier(50) == 0   
    assert dice.ability_modifier(90) == 4    
    assert dice.ability_modifier(10) == -4
    assert dice.ability_modifier(-30) == -5   


@patch("services.dice.d20_roll")
def test_d20_round_critical_hit(mock_roll):
    mock_roll.side_effect = [20, 15]
    result = dice.d20_round(challenger_stat=10, opponent_stat=90)

    assert result["winner"] == "challenger"
    assert result["challenger_dice"] == 20
    assert result["opponent_dice"] == 15


@patch("services.dice.d20_roll")
def test_d20_round_critical_fail(mock_roll):
    mock_roll.side_effect = [1, 5]
    result = dice.d20_round(challenger_stat=90, opponent_stat=10)

    assert result["winner"] == "opponent"
    assert result["challenger_dice"] == 1
    assert result["opponent_dice"] == 5


@patch("services.dice.d20_roll")
def test_d20_round_both_critical_hit(mock_roll):
    mock_roll.side_effect = [20, 20]
    result = dice.d20_round(challenger_stat=50, opponent_stat=50)

    assert result["winner"] is None
    assert result["challenger_dice"] == 20
    assert result["opponent_dice"] == 20