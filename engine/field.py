"""
Football field renderer — scrolling wide field.
All draw functions accept camera_x (world-space offset) so the viewport
can follow the ball carrier across a 120-yard field.
"""
import pygame
from game import SCREEN_W, SCREEN_H

# ── Field constants (world coordinates) ────────────────────────────────────────
HUD_H = 50
FIELD_TOP = HUD_H
FIELD_H = SCREEN_H - HUD_H           # 550 px tall

PX_PER_YARD = 20                      # pixels per yard (wide field)
EZ_YARDS    = 10                      # end zone depth
EZ_W        = EZ_YARDS * PX_PER_YARD  # 200 px
PLAY_W      = 100 * PX_PER_YARD       # 2000 px  (100-yard playing field)
PLAY_LEFT   = EZ_W                    # 200 (world x of left goal line)
PLAY_RIGHT  = PLAY_LEFT + PLAY_W      # 2200
TOTAL_W     = PLAY_RIGHT + EZ_W       # 2400 (total world width)

# ── Colors ─────────────────────────────────────────────────────────────────────
FIELD_GREEN    = (34,  120,  34)
FIELD_ALT      = (30,  110,  30)
EZ_LEFT_COLOR  = (180,  10,  10)
EZ_RIGHT_COLOR = (10,   40, 180)
LINE_WHITE     = (220, 220, 220)
HASH_COLOR     = (200, 200, 200)


# ── Coordinate helpers ─────────────────────────────────────────────────────────
def yard_to_x(yard):
    """Return world X for a 0-100 yard position."""
    return int(PLAY_LEFT + (yard / 100.0) * PLAY_W)


def x_to_yard(world_x):
    """Convert world X to yard position."""
    return (world_x - PLAY_LEFT) / PLAY_W * 100.0


def to_screen(world_x, camera_x):
    """Convert world X to screen X."""
    return int(world_x) - int(camera_x)


# ── Field drawing ──────────────────────────────────────────────────────────────
def draw_field(surface, possession, p1_team, p2_team, camera_x=0):
    cx = int(camera_x)

    # Fill entire visible area green first
    pygame.draw.rect(surface, FIELD_GREEN, (0, FIELD_TOP, SCREEN_W, FIELD_H))

    # Alternating 10-yard stripes
    for i in range(10):
        if i % 2 == 1:
            wx = PLAY_LEFT + i * (PLAY_W // 10)
            sx = wx - cx
            sw = PLAY_W // 10
            # Only draw if at least partially visible
            if sx < SCREEN_W and sx + sw > 0:
                pygame.draw.rect(surface, FIELD_ALT,
                                 (sx, FIELD_TOP, sw, FIELD_H))

    # End zones
    ez_l_color = p1_team["colors"][0] if p1_team else EZ_LEFT_COLOR
    ez_r_color = p2_team["colors"][0] if p2_team else EZ_RIGHT_COLOR
    lx = 0 - cx        # left end zone world x = 0
    rx = PLAY_RIGHT - cx
    pygame.draw.rect(surface, ez_l_color, (lx, FIELD_TOP, EZ_W, FIELD_H))
    pygame.draw.rect(surface, ez_r_color, (rx, FIELD_TOP, EZ_W, FIELD_H))

    # End zone team labels
    _font_ez = pygame.font.SysFont("Arial", 22, bold=True)
    if p1_team:
        lbl = _font_ez.render(p1_team["abbr"], True, (255, 255, 255))
        lx_center = lx + EZ_W // 2
        surface.blit(lbl, (lx_center - lbl.get_width() // 2,
                           FIELD_TOP + FIELD_H // 2 - lbl.get_height() // 2))
    if p2_team:
        lbl = _font_ez.render(p2_team["abbr"], True, (255, 255, 255))
        rx_center = rx + EZ_W // 2
        surface.blit(lbl, (rx_center - lbl.get_width() // 2,
                           FIELD_TOP + FIELD_H // 2 - lbl.get_height() // 2))

    # Yard lines every 10 yards (goal lines included)
    for i in range(11):
        wx = PLAY_LEFT + i * (PLAY_W // 10)
        sx = wx - cx
        if -5 <= sx <= SCREEN_W + 5:
            pygame.draw.line(surface, LINE_WHITE,
                             (sx, FIELD_TOP), (sx, FIELD_TOP + FIELD_H), 2)

    # Hash marks every 5 yards
    for i in range(21):
        wx = PLAY_LEFT + i * (PLAY_W // 20)
        sx = wx - cx
        if -5 <= sx <= SCREEN_W + 5:
            h1 = FIELD_TOP + int(FIELD_H * 0.35)
            h2 = FIELD_TOP + int(FIELD_H * 0.40)
            h3 = FIELD_TOP + int(FIELD_H * 0.60)
            h4 = FIELD_TOP + int(FIELD_H * 0.65)
            pygame.draw.line(surface, HASH_COLOR, (sx, h1), (sx, h2), 1)
            pygame.draw.line(surface, HASH_COLOR, (sx, h3), (sx, h4), 1)

    # Yard numbers
    _font_num = pygame.font.SysFont("Arial", 18, bold=True)
    for i in range(1, 10):
        yd = i * 10
        wx = PLAY_LEFT + i * (PLAY_W // 10)
        sx = wx - cx
        if -40 <= sx <= SCREEN_W + 40:
            label = str(yd) if yd <= 50 else str(100 - yd)
            txt = _font_num.render(label, True, LINE_WHITE)
            surface.blit(txt, (sx - txt.get_width() // 2, FIELD_TOP + 8))
            surface.blit(txt, (sx - txt.get_width() // 2,
                               FIELD_TOP + FIELD_H - txt.get_height() - 8))

    # Goal posts
    _draw_goalpost(surface, EZ_W // 2 - cx)          # left
    _draw_goalpost(surface, PLAY_RIGHT + EZ_W // 2 - cx)  # right


def _draw_goalpost(surface, screen_cx):
    if screen_cx < -40 or screen_cx > SCREEN_W + 40:
        return
    color = (255, 220, 0)
    pygame.draw.line(surface, color,
                     (screen_cx, FIELD_TOP + 20), (screen_cx, FIELD_TOP + 60), 4)
    pygame.draw.line(surface, color,
                     (screen_cx - 20, FIELD_TOP + 40), (screen_cx + 20, FIELD_TOP + 40), 4)


def draw_ball(surface, yard_line, side_frac=0.5, camera_x=0):
    """Draw the football at a given yard position."""
    wx = yard_to_x(yard_line)
    sx = wx - int(camera_x)
    if sx < -20 or sx > SCREEN_W + 20:
        return
    sy = int(FIELD_TOP + FIELD_H * side_frac)
    pygame.draw.ellipse(surface, (139, 69, 19), (sx - 8, sy - 5, 16, 10))
    pygame.draw.ellipse(surface, (200, 130, 60), (sx - 8, sy - 5, 16, 10), 1)
    pygame.draw.line(surface, (240, 230, 210), (sx - 3, sy), (sx + 3, sy), 1)


def draw_hud(surface, gs):
    """Scoreboard strip at the top (not affected by camera)."""
    pygame.draw.rect(surface, (10, 10, 10), (0, 0, SCREEN_W, HUD_H))
    pygame.draw.line(surface, (80, 80, 80), (0, HUD_H - 1), (SCREEN_W, HUD_H - 1))

    font  = pygame.font.SysFont("Arial", 20, bold=True)
    small = pygame.font.SysFont("Arial", 16)

    p1 = gs.p1_team
    p2 = gs.p2_team
    p1n = p1["abbr"] if p1 else "P1"
    p2n = p2["abbr"] if p2 else "P2"
    p1c = p1["colors"][0] if p1 else (100, 100, 200)
    p2c = p2["colors"][0] if p2 else (200, 100, 100)

    p1_sf = font.render(f"{p1n}  {gs.score[1]}", True, p1c)
    surface.blit(p1_sf, (10, 14))

    p2_sf = font.render(f"{gs.score[2]}  {p2n}", True, p2c)
    surface.blit(p2_sf, (SCREEN_W - p2_sf.get_width() - 10, 14))

    q_sf = font.render(f"Q{gs.quarter}  {gs.clock_display()}", True, (255, 255, 255))
    surface.blit(q_sf, (SCREEN_W // 2 - q_sf.get_width() // 2, 6))

    dd_str = f"{_ordinal(gs.down)} & {gs.yards_to_go}  |  {gs.yard_line_display()}"
    dd_sf = small.render(dd_str, True, (200, 200, 200))
    surface.blit(dd_sf, (SCREEN_W // 2 - dd_sf.get_width() // 2, 30))

    arr = "▶" if gs.possession == 1 else "◀"
    arr_c = p1c if gs.possession == 1 else p2c
    arr_sf = font.render(arr, True, arr_c)
    x_pos = SCREEN_W // 2 - 80 if gs.possession == 1 else SCREEN_W // 2 + 60
    surface.blit(arr_sf, (x_pos, 10))


def _ordinal(n):
    return {1: "1st", 2: "2nd", 3: "3rd", 4: "4th"}.get(n, f"{n}th")
