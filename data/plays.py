"""
Play definitions and matching matrix for Tecmo Bowl 2026.
"""
import random

# Offense plays (index 0-3)
OFFENSE_PLAYS = [
    {"name": "Run Left",   "short": "RUN L", "type": "run",  "direction": "left"},
    {"name": "Run Right",  "short": "RUN R", "type": "run",  "direction": "right"},
    {"name": "Pass Short", "short": "PASS S", "type": "pass", "distance": "short"},
    {"name": "Pass Long",  "short": "PASS L", "type": "pass", "distance": "long"},
]

# Defense plays (index 0-3)
DEFENSE_PLAYS = [
    {"name": "Stuff Left",  "short": "STF L", "counters": 0},  # counters Run Left
    {"name": "Stuff Right", "short": "STF R", "counters": 1},  # counters Run Right
    {"name": "Cover Short", "short": "CVR S", "counters": 2},  # counters Pass Short
    {"name": "Cover Long",  "short": "CVR L", "counters": 3},  # counters Pass Long
]


def check_match(offense_idx, defense_idx):
    """Return True if defense counters the offense play (defensive advantage)."""
    return DEFENSE_PLAYS[defense_idx]["counters"] == offense_idx


def yards_gained(offense_idx, defense_idx, offense_team, ball_yard_line):
    """
    Calculate yards gained based on play selection and team stats.
    Returns (yards: int, result_type: str)
    result_type in: 'run', 'completion', 'incomplete', 'sack', 'interception'
    """
    matched = check_match(offense_idx, defense_idx)
    play = OFFENSE_PLAYS[offense_idx]
    o_stats = offense_team.get("team_stats", {})
    speed   = o_stats.get("speed", 75)
    power   = o_stats.get("power", 75)
    passing = o_stats.get("passing", 75)
    overall = o_stats.get("overall", 75)

    stat_bonus = (overall - 75) // 5  # roughly -3 to +4

    if matched:
        # Defense wins big
        if play["type"] == "run":
            yards = random.randint(-5, 2) + stat_bonus
            return yards, "run"
        else:
            roll = random.random()
            if roll < 0.50:
                return -7 + stat_bonus, "sack"
            elif roll < 0.80:
                return 0, "incomplete"
            else:
                return random.randint(-15, -5), "interception"
    else:
        # Offense has advantage
        if play["type"] == "run":
            base = 4 + (speed - 75) // 8 + (power - 75) // 10
            yards = random.randint(base - 2, base + 8) + stat_bonus
            return max(-1, yards), "run"
        else:
            dist = play.get("distance", "short")
            if dist == "short":
                roll = random.random()
                if roll < 0.15:
                    return 0, "incomplete"
                base = 8 + (passing - 75) // 8
                return random.randint(base, base + 10) + stat_bonus, "completion"
            else:
                roll = random.random()
                if roll < 0.30:
                    return 0, "incomplete"
                if roll < 0.40:
                    return -15, "interception"
                base = 20 + (passing - 75) // 6
                return random.randint(base, base + 25) + stat_bonus, "completion"
