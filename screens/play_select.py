"""
Pre-snap play selection screen (Tecmo-style simultaneous selection).
P1 always uses keys 1-4 (left panel).
P2 always uses keys 7-8-9-0 (right panel).
Each player sees plays appropriate to their current role (offense/defense).
"""
import pygame
from game import (STATE_PLAY_EXECUTE, WHITE, BLACK, GOLD, GRAY, GREEN,
                  SCREEN_W, SCREEN_H)
from data.plays import OFFENSE_PLAYS, DEFENSE_PLAYS, check_match


CARD_W = 160
CARD_H = 80
GAP = 20

P1_KEYS = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2, pygame.K_4: 3}
P2_KEYS = {pygame.K_7: 0, pygame.K_8: 1, pygame.K_9: 2, pygame.K_0: 3}


class PlaySelectScreen:
    """
    Left panel = P1 (always). Right panel = P2 (always).
    P1 uses 1-4; P2 uses 7-8-9-0.
    Plays shown depend on each player's current role (offense or defense).
    """

    def __init__(self, game_state):
        self.gs = game_state
        self.p1_choice    = None
        self.p2_choice    = None
        self.p1_confirmed = False
        self.p2_confirmed = False

        self.font_big = pygame.font.SysFont("Arial", 32, bold=True)
        self.font_med = pygame.font.SysFont("Arial", 22, bold=True)
        self.font_sm  = pygame.font.SysFont("Arial", 18)
        self.font_key = pygame.font.SysFont("Courier New", 28, bold=True)

    # ── input ──────────────────────────────────────────────────────────────────
    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        key = event.key
        if not self.p1_confirmed and key in P1_KEYS:
            self.p1_choice = P1_KEYS[key]
            self.p1_confirmed = True
        elif not self.p2_confirmed and key in P2_KEYS:
            self.p2_choice = P2_KEYS[key]
            self.p2_confirmed = True
        self._check_both_confirmed()

    def _check_both_confirmed(self):
        if not (self.p1_confirmed and self.p2_confirmed):
            return
        gs = self.gs
        # Map each player's choice to offense/defense slot
        if gs.possession == 1:
            # P1 = offense, P2 = defense
            gs.offense_play  = self.p1_choice
            gs.defense_play  = self.p2_choice
        else:
            # P2 = offense, P1 = defense
            gs.offense_play  = self.p2_choice
            gs.defense_play  = self.p1_choice
        gs.defense_matched = check_match(gs.offense_play, gs.defense_play)
        gs.state = STATE_PLAY_EXECUTE

    # ── update ─────────────────────────────────────────────────────────────────
    def update(self, dt):
        pass

    # ── draw ───────────────────────────────────────────────────────────────────
    def draw(self, surface):
        surface.fill((10, 10, 20))

        gs = self.gs
        p1_team = gs.p1_team
        p2_team = gs.p2_team
        p1_color = p1_team["colors"][0] if p1_team else (60, 100, 200)
        p2_color = p2_team["colors"][0] if p2_team else (200, 60, 60)

        # P1's role determines which play list they see
        p1_plays = OFFENSE_PLAYS if gs.possession == 1 else DEFENSE_PLAYS
        p2_plays = DEFENSE_PLAYS if gs.possession == 1 else OFFENSE_PLAYS
        p1_role  = "OFFENSE" if gs.possession == 1 else "DEFENSE"
        p2_role  = "DEFENSE" if gs.possession == 1 else "OFFENSE"

        # Title bar
        pygame.draw.rect(surface, (20, 20, 30), (0, 0, SCREEN_W, 60))
        title = self.font_big.render("CALL YOUR PLAY", True, GOLD)
        surface.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 14))

        # HUD mini-scoreboard
        self._draw_mini_hud(surface)

        # Left panel = P1
        self._draw_panel(surface, "P1", p1_role, p1_plays,
                         self.p1_choice, self.p1_confirmed,
                         p1_color, left=True, key_labels=["1","2","3","4"])

        # Right panel = P2
        self._draw_panel(surface, "P2", p2_role, p2_plays,
                         self.p2_choice, self.p2_confirmed,
                         p2_color, left=False, key_labels=["7","8","9","0"])

        # Keys legend
        leg = self.font_sm.render("P1: keys 1 2 3 4    P2: keys 7 8 9 0", True, GRAY)
        surface.blit(leg, (SCREEN_W // 2 - leg.get_width() // 2, SCREEN_H - 30))

    def _draw_mini_hud(self, surface):
        gs = self.gs
        p1 = gs.p1_team
        p2 = gs.p2_team
        txt = (f"{p1['abbr'] if p1 else 'P1'}  {gs.score[1]}  —  "
               f"{gs.score[2]}  {p2['abbr'] if p2 else 'P2'}   "
               f"Q{gs.quarter}  {gs.clock_display()}   "
               f"{_ord(gs.down)} & {gs.yards_to_go}")
        sf = self.font_sm.render(txt, True, (200, 200, 200))
        surface.blit(sf, (SCREEN_W // 2 - sf.get_width() // 2, 62))

    def _draw_panel(self, surface, player_label, role, plays,
                    choice, confirmed, team_color, left, key_labels):
        panel_w = SCREEN_W // 2 - 20
        panel_x = 10 if left else SCREEN_W // 2 + 10
        panel_y = 90
        panel_h = SCREEN_H - 140

        pygame.draw.rect(surface, (20, 25, 35),
                         (panel_x, panel_y, panel_w, panel_h), border_radius=8)
        pygame.draw.rect(surface, team_color,
                         (panel_x, panel_y, panel_w, panel_h), 2, border_radius=8)

        hdr = self.font_big.render(f"{player_label}  {role}", True, team_color)
        surface.blit(hdr, (panel_x + panel_w // 2 - hdr.get_width() // 2,
                           panel_y + 12))

        for i, play in enumerate(plays):
            cy = panel_y + 80 + i * (CARD_H + GAP)
            cx = panel_x + panel_w // 2 - CARD_W // 2

            pygame.draw.rect(surface, (30, 35, 45),
                             (cx, cy, CARD_W, CARD_H), border_radius=6)
            pygame.draw.rect(surface, (60, 60, 80),
                             (cx, cy, CARD_W, CARD_H), 2, border_radius=6)

            key_sf = self.font_key.render(key_labels[i], True, GOLD)
            surface.blit(key_sf, (cx + 10, cy + CARD_H // 2 - key_sf.get_height() // 2))

            name_sf = self.font_med.render("???", True, GRAY)
            surface.blit(name_sf, (cx + 44, cy + CARD_H // 2 - name_sf.get_height() // 2))

        status   = "LOCKED IN" if confirmed else "Select..."
        st_color = (80, 220, 80) if confirmed else (160, 160, 160)
        st_sf = self.font_sm.render(status, True, st_color)
        surface.blit(st_sf, (panel_x + panel_w // 2 - st_sf.get_width() // 2,
                             panel_y + panel_h - 30))


def _ord(n):
    return {1: "1st", 2: "2nd", 3: "3rd", 4: "4th"}.get(n, f"{n}th")
