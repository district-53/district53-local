import random

DISCIPLINES_STATS = {
    "joust": "strength",
    "melee": "constitution",
    "archery": "dexterity",
}

def ability_modifier(stat: int):
    score = max(1, min(30, round(stat / 5)))
    return (score - 10) // 2

def d20_roll(advantage: bool = False):
    first = random.randint(1, 20)
    second = random.randint(1, 20)
    if not advantage:
        return first
    return max(first, second)

def d20_round(challenger_stat, opponent_stat) -> dict:
    '''c = challenger, o = opponent'''
    c_advantage = challenger_stat - opponent_stat >= 30
    o_advantage = opponent_stat - challenger_stat >= 30

    c_roll = d20_roll(c_advantage)
    o_roll = d20_roll(o_advantage)
    c_total = c_roll + ability_modifier(challenger_stat)
    o_total = o_roll + ability_modifier(opponent_stat)
    
    challenger_crit = (c_roll == 20 and o_roll != 20) or (o_roll == 1 and c_roll != 1)
    opponent_crit = (o_roll == 20 and c_roll != 20) or (c_roll == 1 and o_roll != 1)

    if challenger_crit:
        winner = "challenger"
    elif opponent_crit:
        winner = "opponent"
    elif c_total > o_total:
        winner = "challenger"
    elif o_total > c_total:
        winner = "opponent"
    else:
        winner = None
    return {
        "challenger_dice": c_roll,
        "opponent_dice": o_roll,
        "challenger_roll": c_total,
        "opponent_roll": o_total,
        "winner": winner,
    }

def bo3_battle(challenger_stat, opponent_stat):
    rounds = []
    wins = {"challenger": 0, "opponent": 0}
    while max(wins.values()) < 2 and len(rounds) < 10:
        result = d20_round(challenger_stat, opponent_stat)
        rounds.append(result)
        if result["winner"]:
            wins[result["winner"]] += 1
    return rounds


