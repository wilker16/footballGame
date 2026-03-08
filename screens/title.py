"""
Title screen for Tecmo Bowl 2026.
"""
import pygame
from game import (STATE_TEAM_SELECT_P1, WHITE, BLACK, GOLD, DARK_GRAY,
                  SCREEN_W, SCREEN_H, RED)


class TitleScreen:
    def __init__(self, game_state):
        self.gs = game_state
        self.font_big = pygame.font.SysFont("Arial", 72, bold=True)
        self.font_med = pygame.font.SysFont("Arial", 36, bold=True)
        self.font_sm  = pygame.font.SysFont("Arial", 22)
        self.blink_timer = 0
        self.blink_on = True

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.gs.state = STATE_TEAM_SELECT_P1

    def update(self, dt):
        self.blink_timer += dt
        if self.blink_timer >= 0.5:
            self.blink_timer = 0
            self.blink_on = not self.blink_on

    def draw(self, surface):
        surface.fill(BLACK)

        # Retro grid background
        for x in range(0, SCREEN_W, 40):
            pygame.draw.line(surface, (20, 20, 20), (x, 0), (x, SCREEN_H))
        for y in range(0, SCREEN_H, 40):
            pygame.draw.line(surface, (20, 20, 20), (0, y), (SCREEN_W, y))

        # Title
        title = self.font_big.render("TECMO BOWL", True, GOLD)
        surface.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 120))

        year = self.font_med.render("2026", True, WHITE)
        surface.blit(year, (SCREEN_W // 2 - year.get_width() // 2, 210))

        # Subtitle
        sub = self.font_sm.render("2-PLAYER  |  2025 NFL ROSTERS  |  4 QUARTERS", True, (160, 160, 160))
        surface.blit(sub, (SCREEN_W // 2 - sub.get_width() // 2, 280))

        # Blink prompt
        if self.blink_on:
            prompt = self.font_med.render("PRESS ENTER TO START", True, WHITE)
            surface.blit(prompt, (SCREEN_W // 2 - prompt.get_width() // 2, 380))

        # Controls hint
        controls = [
            "P1 OFFENSE: WASD + SPACE",
            "P2 DEFENSE: ARROWS + ENTER",
            "PLAY SELECT — P1: 1 2 3 4   P2: 7 8 9 0",
        ]
        for i, line in enumerate(controls):
            txt = self.font_sm.render(line, True, (120, 120, 120))
            surface.blit(txt, (SCREEN_W // 2 - txt.get_width() // 2, 470 + i * 26))

        # Patriots banner
        banner = self.font_sm.render("NE PATRIOTS: THE DYNASTY CONTINUES", True, RED)
        surface.blit(banner, (SCREEN_W // 2 - banner.get_width() // 2, 560))
