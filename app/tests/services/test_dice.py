from unittest.mock import patch

import pytest
from services import dice


@pytest.mark.parametrize("stat, expected", [
    (50, 0),
    (90, 4),
    (10, -4),
    (-30, -5),
    (200, 10)
])
def test_ability_modifier(stat, expected):
    assert dice.ability_modifier(stat) == expected



@pytest.mark.parametrize("advantage, rolls, expected", [
    (False, [7, 15], 7),
    (True, [7, 15], 15)
])
@patch("services.dice.random.randint")
def test_d20_roll(mock_randint, advantage, rolls, expected):
    mock_randint.side_effect = rolls
    assert dice.d20_roll(advantage=advantage) == expected



@pytest.mark.parametrize("challenger_stat, opponent_stat, rolls, expected_winner", [
    (10, 90, [20, 15], "challenger"),
    (90, 10, [1, 5], "opponent"),
    (50, 50, [20, 20], None),
    (90, 50, [12, 14], "challenger"),
    (50, 90, [10, 11], "opponent")
])
@patch("services.dice.d20_roll")
def test_d20_round(mock_roll, challenger_stat, opponent_stat, rolls, expected_winner):
    mock_roll.side_effect = rolls

    result = dice.d20_round(challenger_stat=challenger_stat, opponent_stat=opponent_stat)

    assert result["winner"] == expected_winner
    assert result["challenger_dice"] == rolls[0]
    assert result["opponent_dice"] == rolls[1]



@patch("services.dice.d20_round")
def test_bo3_battle_stops_at_two_wins(mock_round):
    mock_round.side_effect = [
        {"winner": "challenger"},
        {"winner": None},
        {"winner": "challenger"},
        {"winner": "opponent"}
    ]

    dice.bo3_battle(challenger_stat=60, opponent_stat=50)

    assert mock_round.call_count == 3




@patch("services.dice.d20_round", return_value={"winner": None})
def test_bo3_battle_stops_at_max_10_rounds_on_draws(mock_round):
    dice.bo3_battle(challenger_stat=50, opponent_stat=50)

    assert mock_round.call_count == 10
