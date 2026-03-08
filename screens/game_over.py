"""
Game over / final score screen.
"""
import pygame
from game import STATE_TITLE, WHITE, BLACK, GOLD, RED, GRAY, SCREEN_W, SCREEN_H


class GameOverScreen:

    def __init__(self, game_state):
        self.gs = game_state
        self.font_big  = pygame.font.SysFont("Arial", 64, bold=True)
        self.font_med  = pygame.font.SysFont("Arial", 36, bold=True)
        self.font_sm   = pygame.font.SysFont("Arial", 22)
        self.blink = True
        self.blink_t = 0.0

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
            self.gs.state = STATE_TITLE

    def update(self, dt):
        self.blink_t += dt
        if self.blink_t >= 0.5:
            self.blink_t = 0
            self.blink = not self.blink

    def draw(self, surface):
        surface.fill((5, 5, 15))

        gs = self.gs
        p1 = gs.p1_team
        p2 = gs.p2_team
        s1 = gs.score[1]
        s2 = gs.score[2]

        if s1 > s2:
            winner = p1
            winner_num = 1
        elif s2 > s1:
            winner = p2
            winner_num = 2
        else:
            winner = None
            winner_num = 0

        # Final Score header
        fs = self.font_big.render("FINAL SCORE", True, GOLD)
        surface.blit(fs, (SCREEN_W // 2 - fs.get_width() // 2, 60))

        # Team names and scores
        p1n = p1["name"] if p1 else "Player 1"
        p2n = p2["name"] if p2 else "Player 2"
        p1c = p1["colors"][0] if p1 else (100, 160, 255)
        p2c = p2["colors"][0] if p2 else (255, 120, 80)

        # Score box
        box_y = 160
        pygame.draw.rect(surface, (20, 20, 30), (80, box_y, SCREEN_W - 160, 140), border_radius=12)
        pygame.draw.rect(surface, GOLD, (80, box_y, SCREEN_W - 160, 140), 2, border_radius=12)

        p1_sf = self.font_med.render(p1n, True, p1c)
        surface.blit(p1_sf, (100, box_y + 20))
        s1_sf = self.font_big.render(str(s1), True, p1c)
        surface.blit(s1_sf, (100, box_y + 60))

        dash = self.font_big.render("—", True, WHITE)
        surface.blit(dash, (SCREEN_W // 2 - dash.get_width() // 2, box_y + 60))

        p2_sf = self.font_med.render(p2n, True, p2c)
        surface.blit(p2_sf, (SCREEN_W - 100 - p2_sf.get_width(), box_y + 20))
        s2_sf = self.font_big.render(str(s2), True, p2c)
        surface.blit(s2_sf, (SCREEN_W - 100 - s2_sf.get_width(), box_y + 60))

        # Winner announcement
        if winner:
            wc = winner["colors"][0]
            wn = winner["name"]
            win_str = f"🏆  {wn}  WINS!"
            w_sf = self.font_med.render(win_str, True, wc)
            surface.blit(w_sf, (SCREEN_W // 2 - w_sf.get_width() // 2, 340))

            p_str = f"PLAYER {winner_num} IS VICTORIOUS"
            p_sf = self.font_sm.render(p_str, True, GOLD)
            surface.blit(p_sf, (SCREEN_W // 2 - p_sf.get_width() // 2, 390))
        else:
            tie_sf = self.font_med.render("IT'S A TIE!", True, WHITE)
            surface.blit(tie_sf, (SCREEN_W // 2 - tie_sf.get_width() // 2, 340))

        # Play again
        if self.blink:
            again = self.font_sm.render("PRESS ENTER TO PLAY AGAIN", True, WHITE)
            surface.blit(again, (SCREEN_W // 2 - again.get_width() // 2, 480))

        # Patriots note if they played
        ne_played = (p1 and p1["abbr"] == "NE") or (p2 and p2["abbr"] == "NE")
        if ne_played:
            note = self.font_sm.render(
                "NE Patriots — Overall 97  |  The Dynasty", True, (150, 150, 150))
            surface.blit(note, (SCREEN_W // 2 - note.get_width() // 2, 540))
