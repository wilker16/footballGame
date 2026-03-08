"""
Tecmo Bowl 2026 — Main entry point.

Run with:  python main.py

Requirements: pip install pygame
"""
import sys
import pygame

from game import (GameState, FPS, SCREEN_W, SCREEN_H,
                  STATE_TITLE, STATE_TEAM_SELECT_P1, STATE_TEAM_SELECT_P2,
                  STATE_PLAY_SELECT, STATE_PLAY_EXECUTE, STATE_HALFTIME,
                  STATE_GAME_OVER)

from screens.title       import TitleScreen
from screens.team_select import TeamSelectScreen
from screens.play_select import PlaySelectScreen
from screens.gameplay    import GameplayScreen
from screens.halftime    import HalftimeScreen
from screens.game_over   import GameOverScreen


def main():
    pygame.init()
    pygame.display.set_caption("Tecmo Bowl 2026")
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    clock  = pygame.time.Clock()

    gs = GameState()

    # Screen registry — lazy so we can re-create on transitions
    current_screen = None
    prev_state = None

    def get_screen(state):
        if state == STATE_TITLE:
            return TitleScreen(gs)
        elif state == STATE_TEAM_SELECT_P1:
            return TeamSelectScreen(gs, player_num=1)
        elif state == STATE_TEAM_SELECT_P2:
            return TeamSelectScreen(gs, player_num=2)
        elif state == STATE_PLAY_SELECT:
            return PlaySelectScreen(gs)
        elif state == STATE_PLAY_EXECUTE:
            return GameplayScreen(gs)
        elif state == STATE_HALFTIME:
            return HalftimeScreen(gs)
        elif state == STATE_GAME_OVER:
            return GameOverScreen(gs)
        return None

    current_screen = get_screen(gs.state)
    prev_state = gs.state

    while True:
        dt = clock.tick(FPS) / 1000.0

        # Rebuild screen object when state changes
        if gs.state != prev_state:
            current_screen = get_screen(gs.state)
            prev_state = gs.state

        # Events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                # Escape always returns to title
                gs.state = STATE_TITLE
            if current_screen:
                current_screen.handle_event(event)

        # Update
        if current_screen:
            current_screen.update(dt)

        # Draw
        screen.fill((0, 0, 0))
        if current_screen:
            current_screen.draw(screen)

        pygame.display.flip()


if __name__ == "__main__":
    main()
