"""
Defender entities — one human-controlled, rest AI.
Pass coverage: last 2 AI defenders shadow receivers instead of rushing QB.
"""
import math
import pygame
from engine.field import (FIELD_TOP, FIELD_H, TOTAL_W,
                           yard_to_x, x_to_yard)
from engine.sprite import draw_player

DEF_RADIUS = 11


class Defender:
    def __init__(self, yard, y_frac, team, is_human=False, controls="arrows"):
        self.yard = float(yard)
        self.y = float(FIELD_TOP + FIELD_H * y_frac)
        self.team = team
        self.is_human = is_human
        self.controls = controls
        self.color   = team["colors"][0]
        self.outline = team["colors"][1]

        spd_stat = team["team_stats"].get("speed", 75)
        self.max_speed = 85 + (spd_stat - 70) * (40 / 29)

    @property
    def x(self):
        return yard_to_x(self.yard)

    @x.setter
    def x(self, val):
        self.yard = x_to_yard(val)

    def update(self, dt, keys, target, matched, coverage=False):
        if self.is_human:
            self._update_human(dt, keys)
        else:
            self._update_ai(dt, target, matched, coverage)

    def _update_human(self, dt, keys):
        dx, dy = 0, 0
        if self.controls == "arrows":
            if keys[pygame.K_UP]:    dy = -1
            if keys[pygame.K_DOWN]:  dy =  1
            if keys[pygame.K_LEFT]:  dx = -1
            if keys[pygame.K_RIGHT]: dx =  1
        else:
            if keys[pygame.K_w]: dy = -1
            if keys[pygame.K_s]: dy =  1
            if keys[pygame.K_a]: dx = -1
            if keys[pygame.K_d]: dx =  1

        if dx != 0 and dy != 0:
            dx *= 0.707
            dy *= 0.707

        new_x = self.x + dx * self.max_speed * dt
        new_y = self.y + dy * self.max_speed * dt
        new_x = max(0, min(TOTAL_W, new_x))
        new_y = max(FIELD_TOP + 5, min(FIELD_TOP + FIELD_H - 5, new_y))
        self.x = new_x
        self.y = new_y

    def _update_ai(self, dt, target, matched, coverage=False):
        tx, ty = target.x, target.y
        dx = tx - self.x
        dy = ty - self.y
        dist = math.hypot(dx, dy)
        if dist < 1:
            return

        if coverage:
            # Shadow receiver: match their position with slight lag
            spd = self.max_speed * 0.95
            # Stay within 12px — don't overshoot
            if dist < 12:
                return
        else:
            spd = self.max_speed * (1.4 if matched else 0.9)

        move = min(spd * dt, dist)
        ratio = move / dist
        new_x = self.x + dx * ratio
        new_y = self.y + dy * ratio
        new_x = max(0, min(TOTAL_W, new_x))
        new_y = max(FIELD_TOP + 5, min(FIELD_TOP + FIELD_H - 5, new_y))
        self.x = new_x
        self.y = new_y

    def check_tackle(self, carrier):
        dist = math.hypot(self.x - carrier.x, self.y - carrier.y)
        return dist < DEF_RADIUS + 12

    def draw(self, surface, highlight=False, camera_x=0, label="D"):
        sx = int(self.x) - int(camera_x)
        sy = int(self.y)
        if sx < -20 or sx > surface.get_width() + 20:
            return
        draw_player(surface, sx, sy, self.color, self.outline, label,
                    moving=True, highlight=highlight)


class DefenderGroup:
    def __init__(self, start_yard, offense_direction, team, matched, controls="arrows"):
        self.matched  = matched
        self.team     = team
        self.controls = controls

        # Matched → close up (8–14 yds ahead of LOS)
        # Unmatched → far back (18–26 yds ahead)
        if matched:
            near, far = 8, 14
        else:
            near, far = 18, 26

        los = start_yard
        if offense_direction == 1:
            positions = [
                (los + near, 0.35),   # LB – rushes QB/carrier
                (los + near, 0.50),   # LB
                (los + near, 0.65),   # LB
                (los + far,  0.20),   # CB – covers outside WR
                (los + far,  0.80),   # CB – covers outside WR
            ]
        else:
            positions = [
                (los - near, 0.35),
                (los - near, 0.50),
                (los - near, 0.65),
                (los - far,  0.20),
                (los - far,  0.80),
            ]

        self.defenders = []
        for i, (yard, y_frac) in enumerate(positions):
            yard = max(0.0, min(100.0, float(yard)))
            d = Defender(yard, y_frac, team,
                         is_human=(i == 0), controls=controls)
            self.defenders.append(d)

        self.human_idx = 0

    @property
    def human(self):
        return self.defenders[self.human_idx]

    def swap_to_nearest(self, carrier):
        best, best_dist = 0, float("inf")
        for i, d in enumerate(self.defenders):
            dist = math.hypot(d.x - carrier.x, d.y - carrier.y)
            if dist < best_dist:
                best_dist = dist
                best = i
        self.human_idx = best
        for i, d in enumerate(self.defenders):
            d.is_human = (i == self.human_idx)

    def update(self, dt, keys, carrier, play_type="run",
               ball_in_air=False, receivers=None):
        """
        On pass plays (before throw): last 2 non-human defenders cover receivers.
        On run plays or after ball thrown: all AI defenders chase carrier.
        """
        # Build coverage map: CB indices 3 and 4 cover receivers on pass plays
        coverage_map = {}
        if play_type == "pass" and not ball_in_air and receivers:
            # Assign CBs (indices 3, 4) to cover receivers
            for cb_idx, recv in zip([3, 4], receivers):
                if cb_idx != self.human_idx:
                    coverage_map[cb_idx] = recv

        for i, d in enumerate(self.defenders):
            if d.is_human:
                d.update(dt, keys, carrier, self.matched, coverage=False)
            elif i in coverage_map:
                d.update(dt, keys, coverage_map[i], self.matched, coverage=True)
            else:
                d.update(dt, keys, carrier, self.matched, coverage=False)

    def check_any_tackle(self, carrier):
        return any(d.check_tackle(carrier) for d in self.defenders)

    def draw(self, surface, camera_x=0):
        labels = ["LB", "LB", "LB", "CB", "CB"]
        for i, d in enumerate(self.defenders):
            lbl = labels[i] if i < len(labels) else "D"
            d.draw(surface, highlight=(i == self.human_idx),
                   camera_x=camera_x, label=lbl)
