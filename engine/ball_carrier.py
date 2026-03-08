"""
Ball carrier entity — the human-controlled offensive player.
"""
import pygame
from engine.field import FIELD_TOP, FIELD_H, PLAY_RIGHT, TOTAL_W, yard_to_x, x_to_yard
from engine.sprite import draw_player

CARRIER_RADIUS = 12


class BallCarrier:
    """
    The player with the ball. Controlled by the offense player.
    controls: 'wasd' for P1 offense, 'arrows' for P2 offense.
    """

    def __init__(self, start_yard, team, controls="wasd"):
        self.yard = float(start_yard)
        self.y = float(FIELD_TOP + FIELD_H // 2)
        self.team = team
        self.controls = controls
        self.color = team["colors"][0]
        self.outline = team["colors"][1]

        spd_stat = team["team_stats"].get("speed", 75)
        # ~100–160 px/s at 20 px/yard scale
        self.max_speed = 100 + (spd_stat - 70) * (60 / 29)

        self.tackled  = False
        self.scored   = False
        self.has_ball = True
        self.is_frozen = False   # True while pass is in the air

    @property
    def x(self):
        return yard_to_x(self.yard)

    @x.setter
    def x(self, val):
        self.yard = x_to_yard(val)

    def update(self, dt, keys, direction, play_type):
        if self.tackled or self.scored or self.is_frozen:
            return

        dx, dy = 0, 0
        if self.controls == "wasd":
            if keys[pygame.K_w]: dy = -1
            if keys[pygame.K_s]: dy =  1
            if keys[pygame.K_a]: dx = -1
            if keys[pygame.K_d]: dx =  1
        else:
            if keys[pygame.K_UP]:    dy = -1
            if keys[pygame.K_DOWN]:  dy =  1
            if keys[pygame.K_LEFT]:  dx = -1
            if keys[pygame.K_RIGHT]: dx =  1

        if dx != 0 and dy != 0:
            dx *= 0.707
            dy *= 0.707

        new_x = self.x + dx * self.max_speed * dt
        new_y = self.y + dy * self.max_speed * dt

        new_x = max(0, min(TOTAL_W, new_x))
        new_y = max(FIELD_TOP + 5, min(FIELD_TOP + FIELD_H - 5, new_y))

        self.x = new_x
        self.y = new_y

        if direction == 1 and self.yard >= 100:
            self.scored = True
        elif direction == -1 and self.yard <= 0:
            self.scored = True

    def get_current_yards(self, start_yard, direction):
        if direction == 1:
            return self.yard - start_yard
        else:
            return start_yard - self.yard

    def draw(self, surface, camera_x=0, label="QB"):
        sx = int(self.x) - int(camera_x)
        sy = int(self.y)
        if sx < -20 or sx > surface.get_width() + 20:
            return
        moving = self.has_ball and not self.is_frozen and not self.tackled
        draw_player(surface, sx, sy, self.color, self.outline, label,
                    moving=moving)
        # Ball indicator
        if self.has_ball:
            pygame.draw.circle(surface, (200, 120, 20), (sx + 8, sy - 8), 5)
            pygame.draw.circle(surface, (140, 80, 10), (sx + 8, sy - 8), 5, 1)
