"""
Game state machine and shared game state for Tecmo Bowl 2026.
"""

# Game states
STATE_TITLE = "title"
STATE_TEAM_SELECT_P1 = "team_select_p1"
STATE_TEAM_SELECT_P2 = "team_select_p2"
STATE_PLAY_SELECT = "play_select"
STATE_PLAY_EXECUTE = "play_execute"
STATE_HALFTIME = "halftime"
STATE_GAME_OVER = "game_over"

SCREEN_W = 800
SCREEN_H = 600
FPS = 60
QUARTER_SECONDS = 180  # 3 minutes
NUM_QUARTERS = 4

# Colors
BLACK    = (0,   0,   0)
WHITE    = (255, 255, 255)
GREEN    = (34,  139, 34)
DARK_GREEN = (0, 100, 0)
RED      = (200, 0,   0)
GOLD     = (255, 215, 0)
GRAY     = (120, 120, 120)
DARK_GRAY= (40,  40,  40)
YELLOW   = (255, 255, 0)
BROWN    = (139, 69,  19)
LIGHT_BLUE = (100, 180, 255)


class GameState:
    """Central shared game state passed between screens."""

    def __init__(self):
        self.state = STATE_TITLE

        # Teams chosen by each player
        self.p1_team = None  # dict from teams.py
        self.p2_team = None

        # Which player has possession (1 or 2)
        self.possession = 1

        # Score
        self.score = {1: 0, 2: 0}

        # Quarter and clock
        self.quarter = 1
        self.clock = QUARTER_SECONDS  # seconds remaining in quarter

        # Down & distance
        self.down = 1
        self.yards_to_go = 10
        self.ball_yard_line = 20  # yards from own end zone (0–100)

        # Which offense/defense plays were selected this snap
        self.offense_play = None
        self.defense_play = None

        # Whether the play resulted in a matched defense (defensive advantage)
        self.defense_matched = False

        # Yards gained on the current play (set by gameplay screen)
        self.yards_gained = 0

    def reset_for_new_game(self):
        self.possession = 1
        self.score = {1: 0, 2: 0}
        self.quarter = 1
        self.clock = QUARTER_SECONDS
        self.down = 1
        self.yards_to_go = 10
        self.ball_yard_line = 20

    def offense_player(self):
        """Return 1 or 2 indicating which player is on offense."""
        return self.possession

    def defense_player(self):
        return 2 if self.possession == 1 else 1

    def offense_team(self):
        return self.p1_team if self.possession == 1 else self.p2_team

    def defense_team(self):
        return self.p2_team if self.possession == 1 else self.p1_team

    def advance_play(self, yards_gained):
        """Update down/distance/field position after a play."""
        self.yards_gained = yards_gained
        self.ball_yard_line += yards_gained if self.possession == 1 else -yards_gained

        # Clamp
        self.ball_yard_line = max(0, min(100, self.ball_yard_line))

        # Touchdown
        if (self.possession == 1 and self.ball_yard_line >= 100) or \
           (self.possession == 2 and self.ball_yard_line <= 0):
            return "touchdown"

        # Safety
        if (self.possession == 1 and self.ball_yard_line <= 0) or \
           (self.possession == 2 and self.ball_yard_line >= 100):
            return "safety"

        # First down?
        if yards_gained >= self.yards_to_go:
            self.down = 1
            self.yards_to_go = 10
            return "first_down"

        self.yards_to_go -= yards_gained
        self.down += 1

        if self.down > 4:
            # Turnover on downs
            self.flip_possession()
            self.down = 1
            self.yards_to_go = 10
            return "turnover_downs"

        return "normal"

    def flip_possession(self):
        self.possession = 2 if self.possession == 1 else 1
        # Flip yard line perspective
        self.ball_yard_line = 100 - self.ball_yard_line

    def score_touchdown(self):
        self.score[self.possession] += 7  # TD + PAT

    def score_safety(self):
        defender = self.defense_player()
        self.score[defender] += 2
        self.flip_possession()
        self.ball_yard_line = 20

    def advance_quarter(self):
        """Returns True if game is over."""
        self.quarter += 1
        self.clock = QUARTER_SECONDS
        if self.quarter > NUM_QUARTERS:
            return True
        # Flip possession at halftime
        if self.quarter == 3:
            self.flip_possession()
        return False

    def clock_display(self):
        m = int(self.clock) // 60
        s = int(self.clock) % 60
        return f"{m}:{s:02d}"

    def yard_line_display(self):
        yl = self.ball_yard_line
        if yl <= 50:
            return f"Own {yl}"
        else:
            return f"Opp {100 - yl}"
