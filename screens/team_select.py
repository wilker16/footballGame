"""
Team selection screen — P1 picks first, then P2.
Shows all 32 teams with overall rating.
"""
import pygame
from game import (STATE_TEAM_SELECT_P2, STATE_PLAY_SELECT, STATE_TEAM_SELECT_P1,
                  WHITE, BLACK, GOLD, GRAY, DARK_GRAY, GREEN, RED, SCREEN_W, SCREEN_H)
from data.teams import get_all_teams


ROWS_VISIBLE = 8
ROW_HEIGHT = 48
LIST_TOP = 130
LIST_LEFT = 60
LIST_W = SCREEN_W - 120


class TeamSelectScreen:
    """
    player_num = 1 or 2.  After P1 picks, state changes to TEAM_SELECT_P2 (same
    screen class re-instantiated).  After P2 picks, move to PLAY_SELECT.
    """

    def __init__(self, game_state, player_num):
        self.gs = game_state
        self.player_num = player_num
        self.teams = get_all_teams()
        self.selected = 0       # cursor index
        self.scroll = 0         # first visible team index
        self.confirmed = False

        self.font_title = pygame.font.SysFont("Arial", 40, bold=True)
        self.font_row   = pygame.font.SysFont("Arial", 22, bold=True)
        self.font_small = pygame.font.SysFont("Arial", 18)
        self.font_stat  = pygame.font.SysFont("Courier New", 17)

    # ── input ──────────────────────────────────────────────────────────────────
    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_UP, pygame.K_w):
            self._move(-1)
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self._move(1)
        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
            self._confirm()

    def _move(self, delta):
        self.selected = (self.selected + delta) % len(self.teams)
        # Scroll to keep selected visible
        if self.selected < self.scroll:
            self.scroll = self.selected
        elif self.selected >= self.scroll + ROWS_VISIBLE:
            self.scroll = self.selected - ROWS_VISIBLE + 1

    def _confirm(self):
        team = self.teams[self.selected]
        if self.player_num == 1:
            self.gs.p1_team = team
            self.gs.state = STATE_TEAM_SELECT_P2
        else:
            self.gs.p2_team = team
            self.gs.reset_for_new_game()
            self.gs.state = STATE_PLAY_SELECT

    # ── update ─────────────────────────────────────────────────────────────────
    def update(self, dt):
        pass

    # ── draw ───────────────────────────────────────────────────────────────────
    def draw(self, surface):
        surface.fill((15, 15, 25))

        # Header
        p_color = (100, 160, 255) if self.player_num == 1 else (255, 120, 80)
        title = self.font_title.render(
            f"PLAYER {self.player_num} — CHOOSE YOUR TEAM", True, p_color)
        surface.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 20))

        hint = self.font_small.render("UP/DOWN to scroll  •  ENTER to confirm", True, GRAY)
        surface.blit(hint, (SCREEN_W // 2 - hint.get_width() // 2, 76))

        # Column headers
        hdr_y = LIST_TOP - 26
        pygame.draw.line(surface, GRAY, (LIST_LEFT, hdr_y + 20), (LIST_LEFT + LIST_W, hdr_y + 20))
        hdr = self.font_small.render("TEAM                                       OVR  SPD  PWR  PAS", True, GRAY)
        surface.blit(hdr, (LIST_LEFT + 10, hdr_y))

        # Team rows
        for i, team in enumerate(self.teams[self.scroll: self.scroll + ROWS_VISIBLE]):
            idx = self.scroll + i
            y = LIST_TOP + i * ROW_HEIGHT
            selected = (idx == self.selected)

            # Row background
            if selected:
                bar_color = (50, 80, 50) if self.player_num == 1 else (80, 50, 50)
                pygame.draw.rect(surface, bar_color,
                                 (LIST_LEFT, y, LIST_W, ROW_HEIGHT - 2), border_radius=4)
                pygame.draw.rect(surface, GOLD,
                                 (LIST_LEFT, y, LIST_W, ROW_HEIGHT - 2), 2, border_radius=4)
            else:
                if i % 2 == 0:
                    pygame.draw.rect(surface, (25, 25, 35),
                                     (LIST_LEFT, y, LIST_W, ROW_HEIGHT - 2), border_radius=4)

            # Team color swatch
            c1, c2 = team["colors"]
            pygame.draw.rect(surface, c1, (LIST_LEFT + 8, y + 8, 22, 28), border_radius=3)
            pygame.draw.rect(surface, c2, (LIST_LEFT + 22, y + 8, 10, 28), border_radius=3)

            # Team name
            name_color = GOLD if selected else WHITE
            name_surf = self.font_row.render(team["name"], True, name_color)
            surface.blit(name_surf, (LIST_LEFT + 44, y + 12))

            # Stats
            ts = team["team_stats"]
            stats_str = (f"OVR:{team['overall']:2d}  "
                         f"SPD:{ts['speed']:2d}  "
                         f"PWR:{ts['power']:2d}  "
                         f"PAS:{ts['passing']:2d}")
            stat_color = GOLD if selected else (180, 180, 180)
            stat_surf = self.font_stat.render(stats_str, True, stat_color)
            surface.blit(stat_surf, (LIST_LEFT + LIST_W - stat_surf.get_width() - 10, y + 14))

        # Scrollbar
        total = len(self.teams)
        bar_h = int(ROWS_VISIBLE / total * (ROWS_VISIBLE * ROW_HEIGHT))
        bar_y = LIST_TOP + int(self.scroll / total * (ROWS_VISIBLE * ROW_HEIGHT))
        pygame.draw.rect(surface, GRAY, (LIST_LEFT + LIST_W + 6, LIST_TOP, 6, ROWS_VISIBLE * ROW_HEIGHT), border_radius=3)
        pygame.draw.rect(surface, GOLD, (LIST_LEFT + LIST_W + 6, bar_y, 6, bar_h), border_radius=3)

        # Preview panel for selected team at bottom
        self._draw_preview(surface, self.teams[self.selected])

    def _draw_preview(self, surface, team):
        panel_y = LIST_TOP + ROWS_VISIBLE * ROW_HEIGHT + 10
        panel_h = SCREEN_H - panel_y - 10
        if panel_h < 60:
            return
        pygame.draw.rect(surface, (25, 30, 40),
                         (LIST_LEFT, panel_y, LIST_W, panel_h), border_radius=6)
        pygame.draw.rect(surface, team["colors"][0],
                         (LIST_LEFT, panel_y, LIST_W, panel_h), 2, border_radius=6)

        name_sf = self.font_row.render(team["name"], True, GOLD)
        surface.blit(name_sf, (LIST_LEFT + 12, panel_y + 6))

        # Key players
        players = team.get("roster", [])[:6]
        col_w = LIST_W // 3
        for i, p in enumerate(players):
            col = i % 3
            row = i // 3
            px = LIST_LEFT + 12 + col * col_w
            py = panel_y + 32 + row * 22
            txt = f"{p['pos']} {p['name']}  OVR:{p['ovr']}"
            sf = self.font_small.render(txt, True, WHITE)
            surface.blit(sf, (px, py))
