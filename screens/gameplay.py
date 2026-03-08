"""
Real-time play execution screen for Tecmo Bowl 2026.
Features: scrolling field, camera tracking, receivers, pass throwing.
"""
import math
import pygame

from game import (STATE_PLAY_SELECT, STATE_HALFTIME, STATE_GAME_OVER,
                  WHITE, BLACK, GOLD, GREEN, RED, SCREEN_W, SCREEN_H,
                  QUARTER_SECONDS, NUM_QUARTERS)
from engine.field import (draw_field, draw_ball, draw_hud,
                          FIELD_TOP, FIELD_H, PLAY_LEFT, PLAY_RIGHT,
                          TOTAL_W, PX_PER_YARD,
                          yard_to_x, x_to_yard)
from engine.ball_carrier import BallCarrier
from engine.defenders import DefenderGroup
from engine.sprite import draw_player
from data.plays import OFFENSE_PLAYS


RESULT_DISPLAY   = 2.5
TD_DISPLAY       = 3.0
AUTO_SWAP_SECS   = 2.5    # auto-swap defender control interval
BALL_FLIGHT_SPD  = 400.0  # px/s for thrown pass
WR_RADIUS        = 10


class Receiver:
    """Auto-routing receiver. Runs a predetermined route during pass plays."""

    def __init__(self, start_yard, y_frac, team, direction, route_yards):
        self.yard       = float(start_yard)
        self.y          = float(FIELD_TOP + FIELD_H * y_frac)
        self.team       = team
        self.direction  = direction
        self.route_yards = route_yards
        self.start_yard  = float(start_yard)
        self.color   = team["colors"][0]
        self.outline = team["colors"][1]

        spd_stat = team["team_stats"].get("speed", 75)
        # yards/sec = px/s / px_per_yard
        self.speed_yds = (100 + (spd_stat - 70) * (60 / 29)) / PX_PER_YARD

    @property
    def x(self):
        return yard_to_x(self.yard)

    def yards_run(self):
        return abs(self.yard - self.start_yard)

    def update(self, dt):
        if self.yards_run() < self.route_yards:
            self.yard += self.direction * self.speed_yds * dt
            self.yard = max(0.0, min(100.0, self.yard))

    def draw(self, surface, camera_x=0):
        sx = int(self.x) - int(camera_x)
        sy = int(self.y)
        if sx < -20 or sx > SCREEN_W + 20:
            return
        draw_player(surface, sx, sy, self.color, self.outline, "WR",
                    moving=True, scale=0.85)


class Lineman:
    """A single offensive or defensive lineman. Purely visual/atmospheric."""

    RADIUS = 9
    # 5 OL and 4 DL y-fracs (centered on the field)
    OL_YFRAC = [0.36, 0.42, 0.50, 0.58, 0.64]
    DL_YFRAC = [0.38, 0.44, 0.56, 0.62]

    def __init__(self, yard, y_frac, team, role, rush_dir=0):
        self.yard     = float(yard)
        self.y        = float(FIELD_TOP + FIELD_H * y_frac)
        self.color    = team["colors"][0]
        self.outline  = team["colors"][1]
        self.role     = role       # "OL" or "DL"
        self.rush_dir = rush_dir
        spd           = team["team_stats"].get("speed", 75)
        self.speed    = 55 + (spd - 70) * (25 / 29)  # ~55-80 px/s
        self.active   = False
        self.blocked  = False      # set each frame by OL collision check
        self.block_target = None   # OL: nearest DL to block

    @property
    def x(self):
        return yard_to_x(self.yard)

    def update(self, dt, carrier):
        if not self.active:
            return
        if self.role == "OL":
            # Move toward assigned block target (nearest DL)
            if self.block_target is None:
                return
            dx = self.block_target.x - self.x
            dy = self.block_target.y - self.y
            dist = math.hypot(dx, dy)
            if dist < 18:
                return   # engaged — hold position
            move = min(self.speed * dt, dist)
            self.yard += (dx / dist * move) / PX_PER_YARD
            self.y    += dy / dist * move
        elif self.role == "DL":
            # Rush QB/carrier; slow to 30% if blocked by an OL
            spd = self.speed * (0.3 if self.blocked else 1.0)
            dx = carrier.x - self.x
            dy = carrier.y - self.y
            dist = math.hypot(dx, dy)
            if dist > 5:
                move = min(spd * dt, dist)
                self.yard += (dx / dist * move) / PX_PER_YARD
                self.y    += dy / dist * move

    def draw(self, surface, camera_x=0):
        sx = int(self.x) - int(camera_x)
        sy = int(self.y)
        if sx < -20 or sx > SCREEN_W + 20:
            return
        moving = self.active and self.role == "DL"
        draw_player(surface, sx, sy, self.color, self.outline, self.role,
                    moving=moving, scale=0.8)


class GameplayScreen:

    def __init__(self, game_state):
        self.gs = game_state
        self.camera_x = 0.0
        self.phase = "snap"
        self.result_timer = 0.0
        self.swap_timer   = 0.0
        self.result_msg   = ""
        self.result_color = WHITE

        # Pass/run state
        self.play_type    = "run"
        self.receivers    = []
        self.pass_thrown  = False
        self.ball_in_air  = False
        self.ball_wx      = 0.0   # world x of flying ball
        self.ball_wy      = 0.0
        self.ball_tgt_wx  = 0.0
        self.ball_tgt_wy  = 0.0
        self.ball_tgt_yard = 0.0
        self.ball_tgt_yfrac = 0.5
        # Handoff state (run plays)
        self.qb           = None  # visual QB dict {yard, y, color, outline}
        self.handoff_done = True
        # QB drop-back (pass plays): QB auto-retreats for this many seconds after snap
        self.qb_drop_timer = 0.0
        # Linemen
        self.linemen      = []

        self.font_big = pygame.font.SysFont("Arial", 48, bold=True)
        self.font_med = pygame.font.SysFont("Arial", 28, bold=True)
        self.font_sm  = pygame.font.SysFont("Arial", 18)

        self._setup_play()

    # ── setup ──────────────────────────────────────────────────────────────────
    def _setup_play(self):
        gs = self.gs
        self.start_yard = float(gs.ball_yard_line)
        self.direction  = 1 if gs.possession == 1 else -1

        if gs.possession == 1:
            carrier_ctrl  = "wasd"
            defender_ctrl = "arrows"
        else:
            carrier_ctrl  = "arrows"
            defender_ctrl = "wasd"

        o_team  = gs.offense_team()
        d_team  = gs.defense_team()
        matched = gs.defense_matched

        self.play_type = OFFENSE_PLAYS[gs.offense_play]["type"]

        self.pass_thrown = False
        self.ball_in_air = False
        self.qb          = None
        self.handoff_done = True
        self.qb_drop_timer = 0.0

        if self.play_type == "pass":
            # QB is the carrier — starts at LOS, drops back after snap
            self.carrier = BallCarrier(
                start_yard=self.start_yard, team=o_team, controls=carrier_ctrl)
            self.carrier.is_frozen = True   # frozen until drop-back done
            self.qb_drop_timer = 0.6        # seconds of auto drop-back
            dist = OFFENSE_PLAYS[gs.offense_play].get("distance", "short")
            route_short = 12 if dist == "short" else 28
            route_long  = route_short + 10
            self.receivers = [
                Receiver(self.start_yard, 0.22, o_team, self.direction, route_short),
                Receiver(self.start_yard, 0.78, o_team, self.direction, route_long),
            ]
        else:
            # RB carrier starts 3 yards behind LOS; QB stands at LOS
            rb_yard = self.start_yard - self.direction * 3
            self.carrier = BallCarrier(
                start_yard=rb_yard, team=o_team, controls=carrier_ctrl)
            self.carrier.has_ball = False
            self.carrier.is_frozen = True   # frozen until handoff
            self.handoff_done = False
            self.qb = {
                "yard": self.start_yard,
                "y":    float(FIELD_TOP + FIELD_H * 0.5),
                "color":   o_team["colors"][0],
                "outline": o_team["colors"][1],
            }
            self.receivers = [
                Receiver(self.start_yard, 0.22, o_team, self.direction, 5),
                Receiver(self.start_yard, 0.78, o_team, self.direction, 5),
            ]

        # Defenders
        self.defenders = DefenderGroup(
            start_yard=self.start_yard, offense_direction=self.direction,
            team=d_team, matched=matched, controls=defender_ctrl)

        # Linemen — OL at LOS, DL 1 yard across the LOS
        self.linemen = []
        ol_yard = self.start_yard
        dl_yard = self.start_yard + self.direction * 1
        for yf in Lineman.OL_YFRAC:
            self.linemen.append(Lineman(ol_yard, yf, o_team, "OL"))
        for yf in Lineman.DL_YFRAC:
            self.linemen.append(Lineman(dl_yard, yf, d_team, "DL",
                                        rush_dir=-self.direction))

        self.phase = "snap"
        self.result_timer = 0.0
        self.swap_timer   = AUTO_SWAP_SECS

        self._update_camera()

    # ── input ──────────────────────────────────────────────────────────────────
    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return

        hike_key  = pygame.K_SPACE  if self.gs.possession == 1 else pygame.K_RETURN
        throw_key = pygame.K_SPACE  if self.gs.possession == 1 else pygame.K_RETURN

        if self.phase == "snap" and event.key == hike_key:
            self.phase = "live"
            for ln in self.linemen:
                ln.active = True

        elif self.phase == "live" and event.key == throw_key:
            if self.play_type == "pass" and not self.pass_thrown:
                # Allow throw to interrupt drop-back early
                if self.qb_drop_timer > 0:
                    self.qb_drop_timer = 0
                    self.carrier.is_frozen = False
                self._throw_pass()

    # ── update ─────────────────────────────────────────────────────────────────
    def update(self, dt):
        self._update_camera()
        if self.phase == "snap":
            pass
        elif self.phase == "live":
            self._update_live(dt)
        elif self.phase == "result":
            self._update_result(dt)
        elif self.phase == "td":
            self._update_td(dt)

    def _update_camera(self):
        # Track QB until handoff, then track carrier
        if self.qb is not None:
            focus_x = yard_to_x(self.qb["yard"])
        else:
            focus_x = self.carrier.x
        target = focus_x - SCREEN_W // 2
        self.camera_x = max(0.0, min(float(TOTAL_W - SCREEN_W), target))

    def _update_live(self, dt):
        keys = pygame.key.get_pressed()

        # ── QB drop-back (pass plays) ───────────────────────────────────────
        if self.qb_drop_timer > 0:
            self.qb_drop_timer -= dt
            # Auto-retreat: move QB backward 2 yards/s
            retreat = 2.0 * dt          # yards per step
            self.carrier.yard -= self.direction * retreat
            if self.qb_drop_timer <= 0:
                self.carrier.is_frozen = False  # player takes control

        # ── Handoff animation (run plays) ────────────────────────────────────
        if not self.handoff_done:
            qb_x = yard_to_x(self.qb["yard"])
            dx = qb_x - self.carrier.x
            dy = self.qb["y"] - self.carrier.y
            dist = math.hypot(dx, dy)
            if dist < 15:
                self.handoff_done = True
                self.carrier.has_ball = True
                self.carrier.is_frozen = False
                self.qb = None
            else:
                move = min(self.carrier.max_speed * dt, dist)
                self.carrier.yard += (dx / dist * move) / PX_PER_YARD
                self.carrier.y    += dy / dist * move

        # ── Ball carrier / flying ball ───────────────────────────────────────
        if self.ball_in_air:
            self._update_ball_in_air(dt)
        else:
            self.carrier.update(dt, keys, self.direction, self.play_type)

        # ── Receivers ────────────────────────────────────────────────────────
        for r in self.receivers:
            r.update(dt)

        # ── OL / DL blocking ─────────────────────────────────────────────────
        ol_list = [ln for ln in self.linemen if ln.role == "OL"]
        dl_list = [ln for ln in self.linemen if ln.role == "DL"]

        # Reset blocked state
        for dl in dl_list:
            dl.blocked = False

        # Assign each OL its nearest DL; mark DL blocked if OL is on top of them
        for ol in ol_list:
            if not dl_list:
                break
            nearest = min(dl_list, key=lambda dl: math.hypot(dl.x - ol.x, dl.y - ol.y))
            ol.block_target = nearest
            dist = math.hypot(nearest.x - ol.x, nearest.y - ol.y)
            if dist < 20:
                nearest.blocked = True

        for ln in self.linemen:
            ln.update(dt, self.carrier)

        # ── Defenders: pass coverage vs. run pursuit ─────────────────────────
        self.defenders.update(dt, keys, self.carrier,
                              play_type=self.play_type,
                              ball_in_air=self.ball_in_air,
                              receivers=self.receivers)

        # Auto-swap defender
        self.swap_timer -= dt
        if self.swap_timer <= 0:
            self.defenders.swap_to_nearest(self.carrier)
            self.swap_timer = AUTO_SWAP_SECS

        # Game clock ticks only while ball is live
        self.gs.clock -= dt
        if self.gs.clock < 0:
            self.gs.clock = 0.0

        # Tackle check (only if carrier has ball)
        if self.carrier.has_ball and self.defenders.check_any_tackle(self.carrier):
            self.carrier.tackled = True
            self._end_play()
            return

        # Touchdown
        if self.carrier.scored:
            self._touchdown()
            return

    def _update_ball_in_air(self, dt):
        dx = self.ball_tgt_wx - self.ball_wx
        dy = self.ball_tgt_wy - self.ball_wy
        dist = math.hypot(dx, dy)
        if dist < 8:
            # Catch!
            self.ball_in_air = False
            # Teleport carrier to receiver catch position
            self.carrier.yard = self.ball_tgt_yard
            self.carrier.y    = self.ball_tgt_wy
            self.carrier.has_ball = True
            self.carrier.is_frozen = False
            # Check touchdown immediately after catch
            if (self.direction == 1 and self.carrier.yard >= 100) or \
               (self.direction == -1 and self.carrier.yard <= 0):
                self.carrier.scored = True
        else:
            move = min(BALL_FLIGHT_SPD * dt, dist)
            self.ball_wx += dx / dist * move
            self.ball_wy += dy / dist * move

    def _throw_pass(self):
        """Offense player throws to the furthest receiver in play direction."""
        if not self.receivers:
            return
        best = max(self.receivers,
                   key=lambda r: r.yard * self.direction)
        self.ball_in_air     = True
        self.pass_thrown     = True
        self.ball_wx         = float(self.carrier.x)
        self.ball_wy         = float(self.carrier.y)
        self.ball_tgt_wx     = float(best.x)
        self.ball_tgt_wy     = float(best.y)
        self.ball_tgt_yard   = float(best.yard)
        self.ball_tgt_yfrac  = (best.y - FIELD_TOP) / FIELD_H
        self.carrier.has_ball  = False
        self.carrier.is_frozen = True  # QB stands in pocket

    def _end_play(self):
        gs = self.gs
        yards = self.carrier.get_current_yards(self.start_yard, self.direction)
        yards = int(round(yards))

        result = gs.advance_play(yards)
        self.result_msg, self.result_color = self._result_message(yards, result)
        self.phase = "result"
        self.result_timer = RESULT_DISPLAY

    def _touchdown(self):
        self.gs.score_touchdown()
        self.gs.flip_possession()
        self.gs.ball_yard_line = 20
        self.gs.down = 1
        self.gs.yards_to_go = 10
        self.result_msg   = "TOUCHDOWN!"
        self.result_color = GOLD
        self.phase = "td"
        self.result_timer = TD_DISPLAY

    def _result_message(self, yards, result):
        if result == "first_down":
            return f"+{yards} yds — FIRST DOWN!", (80, 220, 80)
        elif result == "turnover_downs":
            return "TURNOVER ON DOWNS", (255, 80, 80)
        elif result == "safety":
            return "SAFETY! +2", (255, 80, 80)
        elif yards > 0:
            return f"+{yards} yards", WHITE
        elif yards == 0:
            return "No gain", (200, 200, 100)
        else:
            return f"{yards} yards (loss)", (255, 100, 100)

    def _update_result(self, dt):
        self.result_timer -= dt
        if self.result_timer <= 0:
            self._advance_or_end()

    def _update_td(self, dt):
        self.result_timer -= dt
        if self.result_timer <= 0:
            self._advance_or_end()

    def _advance_or_end(self):
        gs = self.gs
        if gs.clock <= 0:
            game_over = gs.advance_quarter()
            if game_over:
                gs.state = STATE_GAME_OVER
                return
            if gs.quarter == 3:
                gs.state = STATE_HALFTIME
                return
        gs.state = STATE_PLAY_SELECT

    # ── draw ───────────────────────────────────────────────────────────────────
    def draw(self, surface):
        cx = self.camera_x
        draw_field(surface, self.gs.possession,
                   self.gs.p1_team, self.gs.p2_team, cx)
        draw_hud(surface, self.gs)

        # Linemen drawn first (behind other players)
        for ln in self.linemen:
            ln.draw(surface, cx)
        self.defenders.draw(surface, cx)
        for r in self.receivers:
            r.draw(surface, cx)
        # Draw visual QB on run plays before handoff
        if self.qb is not None:
            self._draw_qb(surface, cx)
        carrier_label = "RB" if self.play_type == "run" else "QB"
        self.carrier.draw(surface, cx, label=carrier_label)
        if self.qb is not None:
            draw_ball(surface, self.qb["yard"],
                      (self.qb["y"] - FIELD_TOP) / FIELD_H, cx)
        elif not self.ball_in_air:
            draw_ball(surface, self.carrier.yard,
                      (self.carrier.y - FIELD_TOP) / FIELD_H, cx)

        # Flying ball override
        if self.ball_in_air:
            bsx = int(self.ball_wx) - int(cx)
            bsy = int(self.ball_wy)
            pygame.draw.ellipse(surface, (139, 69, 19),
                                (bsx - 7, bsy - 4, 14, 9))
            pygame.draw.ellipse(surface, (200, 130, 60),
                                (bsx - 7, bsy - 4, 14, 9), 1)

        if self.phase == "snap":
            self._draw_hike_prompt(surface)
        elif self.phase == "live":
            self._draw_play_timer(surface)
        elif self.phase in ("result", "td"):
            self._draw_result_banner(surface)

    def _draw_qb(self, surface, camera_x):
        sx = int(yard_to_x(self.qb["yard"])) - int(camera_x)
        sy = int(self.qb["y"])
        if -20 <= sx <= SCREEN_W + 20:
            draw_player(surface, sx, sy,
                        self.qb["color"], self.qb["outline"], "QB",
                        moving=False)
            # Ball on QB before handoff
            pygame.draw.circle(surface, (200, 120, 20), (sx + 8, sy - 8), 5)
            pygame.draw.circle(surface, (140, 80, 10), (sx + 8, sy - 8), 5, 1)

    def _draw_hike_prompt(self, surface):
        key_name  = "SPACE" if self.gs.possession == 1 else "ENTER"
        off_p     = self.gs.offense_player()
        msg = f"P{off_p}  ▶  PRESS {key_name} TO HIKE"
        overlay = pygame.Surface((SCREEN_W, 60), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 170))
        surface.blit(overlay, (0, SCREEN_H // 2 - 30))
        sf = self.font_med.render(msg, True, GOLD)
        surface.blit(sf, (SCREEN_W // 2 - sf.get_width() // 2,
                          SCREEN_H // 2 - sf.get_height() // 2))

    def _draw_play_timer(self, surface):
        # Pass prompt
        if self.play_type == "pass" and not self.pass_thrown:
            key = "SPACE" if self.gs.possession == 1 else "ENTER"
            ps = self.font_sm.render(f"{key} = THROW", True, (180, 220, 255))
            surface.blit(ps, (SCREEN_W - ps.get_width() - 10, FIELD_TOP + 30))

        # Controls reminder
        if self.gs.possession == 1:
            ctrl = "P1 offense: WASD    P2 defense: ARROWS"
        else:
            ctrl = "P2 offense: ARROWS    P1 defense: WASD"
        c_sf = self.font_sm.render(ctrl, True, (130, 130, 130))
        surface.blit(c_sf, (SCREEN_W // 2 - c_sf.get_width() // 2, SCREEN_H - 22))

    def _draw_result_banner(self, surface):
        overlay = pygame.Surface((SCREEN_W, 80), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        surface.blit(overlay, (0, SCREEN_H // 2 - 40))
        sf = self.font_big.render(self.result_msg, True, self.result_color)
        surface.blit(sf, (SCREEN_W // 2 - sf.get_width() // 2,
                          SCREEN_H // 2 - sf.get_height() // 2))
