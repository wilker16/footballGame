"""
Shared sprite-drawing utilities.
Draws a simple animated player figure (head + body + running legs)
using only pygame primitives — no image files required.
"""
import math
import pygame


def draw_player(surface, sx, sy, color, outline, label,
                moving=False, highlight=False, scale=1.0):
    """
    Draw an animated player at screen position (sx, sy).

    moving   — if True, legs animate (running cycle driven by wall-clock time)
    highlight — yellow border on the body circle (active defender)
    scale    — 1.0 = normal, 0.8 = smaller (linemen / WR)
    """
    t = pygame.time.get_ticks() / 1000.0  # seconds

    body_r  = int(12 * scale)
    head_r  = int(6  * scale)
    leg_len = int(10 * scale)

    # Shadow
    pygame.draw.circle(surface, (0, 0, 0),
                       (sx + 2, sy + 2), body_r)

    # Body
    pygame.draw.circle(surface, color, (sx, sy), body_r)
    border = (255, 220, 0) if highlight else outline
    pygame.draw.circle(surface, border, (sx, sy), body_r,
                       3 if highlight else 2)

    # Helmet / head (above body)
    hx, hy = sx, sy - body_r - head_r + 2
    pygame.draw.circle(surface, color,    (hx, hy), head_r)
    pygame.draw.circle(surface, outline,  (hx, hy), head_r, 2)

    # Legs (below body)
    leg_y0 = sy + body_r - 3
    if moving:
        angle = math.sin(t * 10) * 0.5   # oscillate ±0.5 rad
    else:
        angle = 0.0

    # Left leg
    lx = sx + int(math.sin(-angle) * leg_len)
    ly = leg_y0 + int(math.cos(-angle) * leg_len * 0.7)
    pygame.draw.line(surface, outline, (sx, leg_y0), (lx, ly), max(1, int(3 * scale)))

    # Right leg
    rx = sx + int(math.sin(angle) * leg_len)
    ry = leg_y0 + int(math.cos(angle) * leg_len * 0.7)
    pygame.draw.line(surface, outline, (sx, leg_y0), (rx, ry), max(1, int(3 * scale)))

    # Label on body
    font_size = max(7, int(10 * scale))
    font = pygame.font.SysFont("Arial", font_size, bold=True)
    lbl = font.render(label, True, (255, 255, 255))
    surface.blit(lbl, (sx - lbl.get_width() // 2,
                        sy - lbl.get_height() // 2))
