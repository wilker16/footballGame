"""
Halftime summary screen.
"""
import pygame
from game import STATE_PLAY_SELECT, WHITE, BLACK, GOLD, GRAY, SCREEN_W, SCREEN_H


class HalftimeScreen:
    DISPLAY_TIME = 6.0

    def __init__(self, game_state):
        self.gs = game_state
        self.timer = self.DISPLAY_TIME
        self.font_big  = pygame.font.SysFont("Arial", 56, bold=True)
        self.font_med  = pygame.font.SysFont("Arial", 36, bold=True)
        self.font_sm   = pygame.font.SysFont("Arial", 22)
        self.blink = True
        self.blink_t = 0.0

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
            self.gs.state = STATE_PLAY_SELECT

    def update(self, dt):
        self.timer -= dt
        self.blink_t += dt
        if self.blink_t >= 0.5:
            self.blink_t = 0
            self.blink = not self.blink
        if self.timer <= 0:
            self.gs.state = STATE_PLAY_SELECT

    def draw(self, surface):
        surface.fill((10, 10, 20))

        ht = self.font_big.render("HALFTIME", True, GOLD)
        surface.blit(ht, (SCREEN_W // 2 - ht.get_width() // 2, 100))

        # Score
        gs = self.gs
        p1 = gs.p1_team
        p2 = gs.p2_team
        p1n = p1["name"] if p1 else "Player 1"
        p2n = p2["name"] if p2 else "Player 2"
        p1c = p1["colors"][0] if p1 else (100, 160, 255)
        p2c = p2["colors"][0] if p2 else (255, 120, 80)

        score_str = f"{gs.score[1]}  —  {gs.score[2]}"
        sc = self.font_big.render(score_str, True, WHITE)
        surface.blit(sc, (SCREEN_W // 2 - sc.get_width() // 2, 200))

        p1_sf = self.font_med.render(p1n, True, p1c)
        surface.blit(p1_sf, (SCREEN_W // 2 - sc.get_width() // 2 - p1_sf.get_width() - 20, 200))

        p2_sf = self.font_med.render(p2n, True, p2c)
        surface.blit(p2_sf, (SCREEN_W // 2 + sc.get_width() // 2 + 20, 200))

        # 2nd half info
        info = self.font_sm.render(
            "2ND HALF  ·  Possession switches  ·  2 more quarters", True, GRAY)
        surface.blit(info, (SCREEN_W // 2 - info.get_width() // 2, 310))

        if self.blink:
            cont = self.font_med.render("PRESS ENTER TO CONTINUE", True, WHITE)
            surface.blit(cont, (SCREEN_W // 2 - cont.get_width() // 2, 420))

        remaining = self.font_sm.render(
            f"(Auto-continues in {max(0, int(self.timer))}s)", True, (100, 100, 100))
        surface.blit(remaining, (SCREEN_W // 2 - remaining.get_width() // 2, 480))
