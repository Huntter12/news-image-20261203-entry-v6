#!/usr/bin/env python3
"""news-image-20261203 v6 — front-page renderer (stdlib + Pillow only).

Renders entry.png: a newspaper front page summing up Thursday 3 December
2026 in one image. 46 verified stories, 10 regions, exactly 13 drawn
scenes (3 leads + 10 pictured briefs). No network at runtime, no AI
images: every scene is drawn in code. Deterministic: same input bytes
produce a byte-identical PNG (fixed PNG encoder settings, no timestamps).

Layout (1024x1024, every section height fixed and asserted):
  top strip 13 | masthead 58 | region chips 15 | leads 178 (scene 68)
  | stats 17 | brief header 13 | grid 518 (pictured 2x128, text 3x82,
  gaps 4) | ALSO TODAY 120 (header 12 + 9 rows x 12) | map row 80 |
  footer 12. Total = 1024.
"""
import hashlib
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
MARGIN = 8
CONTENT_W = W - 2 * MARGIN  # 1008

# ---- palette (newsprint) ----
PAPER = (246, 241, 227)
CARD = (255, 253, 246)
NAVY = (22, 41, 78)
NAVY_DARK = (16, 30, 58)
RED = (178, 38, 30)
GOLD = (201, 162, 39)
GOLD_LIGHT = (232, 196, 90)
INK = (30, 30, 30)
GREY = (90, 88, 80)
BORDER = (206, 198, 172)
GREEN = (46, 125, 50)
SEA = (207, 224, 232)
LAND = (232, 217, 168)
LAND_LINE = (180, 164, 120)

FONT_DIR = "/usr/share/fonts/truetype"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


SERIF_B = "dejavu/DejaVuSerif-Bold.ttf"
SERIF = "dejavu/DejaVuSerif.ttf"
SANS = "dejavu/DejaVuSans.ttf"
SANS_B = "dejavu/DejaVuSans-Bold.ttf"
SANS_O = "dejavu/DejaVuSans-Oblique.ttf"

F = {
    "strip": font(SANS_B, 9),
    "masthead": font(SERIF_B, 42),
    "subline": font(SANS_B, 13),
    "chip": font(SANS_B, 9),
    "lead_head": font(SANS_B, 11),
    "lead_title": font(SERIF_B, 20),
    "lead_deck": font(SANS, 11),
    "lead_why": font(SANS_B, 11),
    "lead_src": font(SANS, 10),
    "stat_num": font(SERIF_B, 14),
    "stat_lab": font(SANS_B, 8),
    "brief_head": font(SANS_B, 11),
    "card_head": font(SANS_B, 10),
    "card_title": font(SERIF_B, 15),
    "card_deck": font(SANS, 11),
    "card_src": font(SANS, 10),
    "badge": font(SANS_B, 9),
    "also_head": font(SANS_B, 11),
    "also": font(SANS, 11),
    "also_b": font(SANS_B, 11),
    "also_src": font(SANS, 10),
    "map_head": font(SANS_B, 11),
    "map_pin": font(SANS_B, 9),
    "dc_head": font(SANS_B, 11),
    "dc": font(SANS, 10),
    "footer": font(SANS, 8),
}


def tw(draw, text, f):
    """Text width in px."""
    return draw.textlength(text, font=f)


def wrap(draw, text, f, max_w):
    """Greedy word wrap; returns list of lines, each fitting max_w."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if tw(draw, trial, f) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_wrapped(draw, text, f, x, y, max_w, leading, max_lines, fill=INK):
    """Draw wrapped text; assert it fits max_lines. Returns lines used."""
    lines = wrap(draw, text, f, max_w)
    assert len(lines) <= max_lines, (
        f"text overflows: {len(lines)} > {max_lines} lines: {text!r}")
    for i, line in enumerate(lines):
        draw.text((x, y + i * leading), line, font=f, fill=fill)
    return len(lines)


def pill(draw, x, y, w, h, fill, outline=None):
    draw.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=fill,
                           outline=outline)


def badge(draw, x_right, y, label):
    """Badge pill right-aligned at x_right; returns its left x."""
    f = F["badge"]
    w = int(tw(draw, label, f)) + 10
    h = 12
    color = GREEN if label == "CONFIRMED" else RED
    draw.rounded_rectangle([x_right - w, y, x_right, y + h], radius=6,
                           fill=color)
    draw.text((x_right - w + 5, y + 1), label, font=f, fill=(255, 255, 255))
    return x_right - w


# ---------------------------------------------------------------- scenes
# Each scene draws into its own RGB image of the given size and returns it.
# All scenes are pure Pillow shapes: no raster images, no network.

def scene_beijing(w, h):
    img = Image.new("RGB", (w, h), (18, 28, 58))
    d = ImageDraw.Draw(img)
    # night sky + stars
    for sx, sy in [(12, 8), (40, 14), (70, 6), (110, 12), (150, 7), (190, 13),
                   (230, 6), (270, 11), (300, 8)]:
        if sx < w:
            d.ellipse([sx, sy, sx + 2, sy + 2], fill=(240, 240, 200))
    # moon
    d.ellipse([w - 42, 6, w - 18, 30], fill=(240, 230, 180))
    # mountains
    d.polygon([(0, h), (0, 52), (60, 22), (120, 52), (180, 26), (240, 52),
               (w, 34), (w, h)], fill=(32, 48, 84))
    d.polygon([(0, h), (0, 58), (50, 34), (110, 58), (170, 36), (w, 56),
               (w, h)], fill=(24, 38, 70))
    # bridge deck
    d.rectangle([0, h - 16, w, h - 10], fill=(60, 40, 30))
    for bx in range(6, w, 26):
        d.rectangle([bx, h - 10, bx + 5, h], fill=(48, 32, 24))
    # red armoured train: engine + 2 cars
    ty = h - 44
    for cx in (8, 92, 176):
        if cx + 78 > w:
            break
        d.rectangle([cx, ty, cx + 78, ty + 26], fill=(178, 38, 30))
        d.rectangle([cx, ty, cx + 78, ty + 5], fill=(120, 24, 20))
        for wx in range(cx + 8, cx + 74, 18):
            d.rectangle([wx, ty + 9, wx + 11, ty + 18], fill=(255, 220, 130))
        d.ellipse([cx + 12, ty + 26, cx + 22, ty + 32], fill=(20, 20, 20))
        d.ellipse([cx + 56, ty + 26, cx + 66, ty + 32], fill=(20, 20, 20))
    # two flags on the engine
    d.rectangle([20, ty - 16, 22, ty], fill=(220, 220, 220))
    d.polygon([(22, ty - 16), (38, ty - 12), (22, ty - 8)], fill=(200, 30, 30))
    d.rectangle([46, ty - 16, 48, ty], fill=(220, 220, 220))
    d.polygon([(48, ty - 16), (64, ty - 12), (48, ty - 8)], fill=(255, 215, 0))
    return img


def scene_omaha(w, h):
    img = Image.new("RGB", (w, h), (243, 236, 214))
    d = ImageDraw.Draw(img)
    # open ledger: two pages
    d.polygon([(10, 10), (w // 2 - 2, 4), (w // 2 - 2, h - 8), (10, h - 4)],
              fill=(255, 255, 250), outline=(150, 140, 110))
    d.polygon([(w // 2 + 2, 4), (w - 10, 10), (w - 10, h - 4),
               (w // 2 + 2, h - 8)], fill=(252, 250, 240),
              outline=(150, 140, 110))
    # red-ruled columns
    for lx in (34, 58, 82):
        d.line([(lx, 14), (lx, h - 12)], fill=(178, 38, 30), width=1)
    for lx in (w - 34, w - 58, w - 82):
        d.line([(lx, 14), (lx, h - 12)], fill=(178, 38, 30), width=1)
    for ly in range(16, h - 10, 9):
        d.line([(14, ly), (w // 2 - 6, ly)], fill=(190, 185, 165), width=1)
        d.line([(w // 2 + 6, ly), (w - 14, ly)], fill=(190, 185, 165), width=1)
    # gold coin discs
    for cx, cy, r in [(w // 2 - 34, 22, 11), (w // 2 + 8, 30, 9),
                      (w // 2 + 34, 20, 11)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(212, 175, 55),
                  outline=(150, 110, 20))
        d.ellipse([cx - r + 3, cy - r + 3, cx + r - 3, cy + r - 3],
                  outline=(150, 110, 20))
    # large "$" centre-bottom
    d.text((w // 2 - 13, h - 34), "$", font=font(SERIF_B, 30),
           fill=(22, 41, 78))
    return img


def scene_aleutian(w, h):
    img = Image.new("RGB", (w, h), (16, 34, 62))
    d = ImageDraw.Draw(img)
    # dark sea with three wave arcs
    for wy, col in [(h - 34, (40, 90, 130)), (h - 22, (60, 120, 165)),
                    (h - 10, (90, 150, 195))]:
        d.arc([4, wy - 12, w - 4, wy + 14], 180, 360, fill=col, width=3)
        d.arc([w // 3, wy - 8, 2 * w // 3, wy + 16], 180, 360, fill=col,
              width=3)
    # island silhouette
    d.polygon([(w // 2 - 46, h - 30), (w // 2 - 18, h - 52),
               (w // 2 + 6, h - 40), (w // 2 + 30, h - 48),
               (w // 2 + 52, h - 30)], fill=(10, 22, 44))
    # seismograph zigzag
    pts = [(8, 16)]
    x, y = 8, 16
    for step in (14, -10, 18, -16, 12, -8, 16, -12, 10):
        x += 16
        y = 16 + step
        pts.append((x, y))
    d.line(pts, fill=(255, 120, 60), width=2)
    # yellow warning triangle
    tx, ty = w - 52, 8
    d.polygon([(tx + 18, ty), (tx + 36, ty + 32), (tx, ty + 32)],
              fill=(240, 200, 20), outline=(120, 90, 0))
    d.text((tx + 15, ty + 12), "!", font=font(SANS_B, 16), fill=(20, 20, 20))
    return img


def scene_mauritania(w, h):
    img = Image.new("RGB", (w, h), (24, 110, 120))
    d = ImageDraw.Draw(img)
    # teal waves
    for wy in (h - 26, h - 14, h - 4):
        d.arc([-10, wy - 10, w + 10, wy + 12], 180, 360,
              fill=(120, 200, 205), width=3)
    # capsized hull (upside down, dark)
    d.pieslice([w // 2 - 52, 8, w // 2 + 52, 62], 180, 360, fill=(40, 32, 28))
    d.rectangle([w // 2 - 52, 30, w // 2 + 52, 40], fill=(40, 32, 28))
    d.rectangle([w // 2 - 40, 40, w // 2 + 40, 46], fill=(90, 60, 40))
    # orange life ring
    rx, ry, r = w - 42, h - 26, 13
    d.ellipse([rx - r, ry - r, rx + r, ry + r], fill=(235, 110, 30))
    d.ellipse([rx - r + 6, ry - r + 6, rx + r - 6, ry + r - 6],
              fill=(24, 110, 120))
    for ang in (45, 135, 225, 315):
        ax = rx + int(9.5 * math.cos(math.radians(ang)))
        ay = ry + int(9.5 * math.sin(math.radians(ang)))
        d.ellipse([ax - 3, ay - 3, ax + 3, ay + 3], fill=(255, 255, 255))
    return img


def scene_kyiv(w, h):
    img = Image.new("RGB", (w, h), (52, 42, 74))
    d = ImageDraw.Draw(img)
    # dusk gradient bands
    for i, col in enumerate([(52, 42, 74), (84, 58, 78), (130, 74, 66)]):
        d.rectangle([0, i * h // 3, w, (i + 1) * h // 3], fill=col)
    # skyline
    for bx, bw, bh in [(4, 26, 22), (34, 20, 30), (58, 30, 18), (92, 24, 34),
                       (120, 28, 22), (152, 22, 30), (178, 26, 20)]:
        if bx + bw > w:
            break
        d.rectangle([bx, h - bh, bx + bw, h], fill=(28, 24, 44))
        for wy in range(h - bh + 4, h - 4, 8):
            for wx in range(bx + 4, bx + bw - 4, 8):
                d.rectangle([wx, wy, wx + 2, wy + 3], fill=(240, 200, 90))
    # opera-house block (centre, domed)
    ox = w // 2 - 26
    d.rectangle([ox, h - 26, ox + 52, h], fill=(60, 52, 66))
    d.pieslice([ox + 12, h - 40, ox + 40, h - 12], 180, 360,
               fill=(80, 70, 88))
    # flames + smoke over the opera block
    for fx, fh, fc in [(ox + 8, 14, (255, 140, 30)), (ox + 22, 19, (255, 90, 20)),
                       (ox + 36, 12, (255, 160, 50))]:
        d.polygon([(fx, h - 26), (fx + 5, h - 26 - fh), (fx + 10, h - 26)],
                  fill=fc)
    d.ellipse([ox + 30, 4, ox + 46, 16], fill=(120, 118, 120))
    d.ellipse([ox + 40, 0, ox + 54, 12], fill=(140, 138, 140))
    # three drone silhouettes
    for dx, dy in [(14, 8), (w - 40, 12), (w // 2 + 44, 6)]:
        d.ellipse([dx, dy, dx + 12, dy + 4], fill=(12, 12, 16))
        d.line([(dx - 4, dy + 2), (dx + 16, dy + 2)], fill=(12, 12, 16),
               width=1)
        d.line([(dx + 6, dy - 2), (dx + 6, dy + 6)], fill=(12, 12, 16),
               width=1)
    return img


def scene_london(w, h):
    img = Image.new("RGB", (w, h), (28, 26, 34))
    d = ImageDraw.Draw(img)
    # stage glow
    d.ellipse([w // 2 - 70, -30, w // 2 + 70, 40], fill=(70, 62, 80))
    # film reel
    cx, cy, r = w // 2 - 34, h // 2 + 2, 26
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(200, 200, 205),
              outline=(120, 120, 125))
    d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(28, 26, 34))
    for ang in (30, 110, 190, 270, 350):
        ax = cx + int(16 * math.cos(math.radians(ang)))
        ay = cy + int(16 * math.sin(math.radians(ang)))
        d.ellipse([ax - 5, ay - 5, ax + 5, ay + 5], fill=(28, 26, 34))
    # clapperboard
    bx, by = w // 2 + 6, h // 2 - 16
    d.rectangle([bx, by, bx + 56, by + 34], fill=(245, 245, 240),
                outline=(30, 30, 30))
    d.polygon([(bx, by), (bx + 56, by), (bx + 52, by - 10), (bx - 4, by - 10)],
              fill=(30, 30, 30))
    for i in range(5):
        x0 = bx + 4 + i * 11
        d.polygon([(x0, by), (x0 + 8, by), (x0 + 4, by - 10),
                   (x0 - 4, by - 10)], fill=(245, 245, 240))
    d.line([(bx, by + 12), (bx + 56, by + 12)], fill=(30, 30, 30), width=1)
    d.line([(bx, by + 23), (bx + 56, by + 23)], fill=(30, 30, 30), width=1)
    # film strip bottom
    d.rectangle([0, h - 8, w, h], fill=(15, 15, 18))
    for fx in range(6, w, 22):
        d.rectangle([fx, h - 6, fx + 10, h - 2], fill=(220, 220, 220))
    return img

def scene_washington(w, h):
    img = Image.new("RGB", (w, h), (150, 190, 220))
    d = ImageDraw.Draw(img)
    # sky + lawn
    d.rectangle([0, h - 18, w, h], fill=(70, 140, 70))
    d.rectangle([0, h - 18, w, h - 14], fill=(90, 165, 90))
    # capitol: base + dome
    cx = w // 2
    d.rectangle([cx - 62, h - 34, cx + 62, h - 18], fill=(245, 245, 240),
                outline=(180, 180, 175))
    for colx in range(cx - 56, cx + 56, 12):
        d.rectangle([colx, h - 32, colx + 4, h - 18], fill=(210, 210, 205))
    d.pieslice([cx - 26, h - 62, cx + 26, h - 30], 180, 360,
               fill=(250, 250, 245), outline=(180, 180, 175))
    d.rectangle([cx - 2, h - 68, cx + 2, h - 60], fill=(120, 120, 120))
    d.ellipse([cx - 3, h - 72, cx + 3, h - 66], fill=(120, 120, 120))
    # flag on a pole at the side
    d.rectangle([16, 6, 18, h - 18], fill=(90, 90, 90))
    d.polygon([(18, 6), (40, 10), (18, 15)], fill=(178, 38, 30))
    d.polygon([(18, 15), (40, 19), (18, 23)], fill=(255, 255, 255))
    # clouds
    for clx, cly in [(w - 52, 8), (w - 30, 14)]:
        d.ellipse([clx, cly, clx + 26, cly + 9], fill=(255, 255, 255))
    return img


def scene_delhi(w, h):
    img = Image.new("RGB", (w, h), (140, 190, 225))
    d = ImageDraw.Draw(img)
    # sandstone parliament: long block + central dome
    cx = w // 2
    d.rectangle([8, h - 30, w - 8, h - 6], fill=(198, 150, 96),
                outline=(150, 105, 60))
    d.rectangle([8, h - 34, w - 8, h - 30], fill=(170, 125, 75))
    for colx in range(16, w - 16, 16):
        d.rectangle([colx, h - 28, colx + 6, h - 6], fill=(228, 185, 130))
    d.pieslice([cx - 24, h - 58, cx + 24, h - 28], 180, 360,
               fill=(178, 130, 80), outline=(150, 105, 60))
    d.rectangle([cx - 2, h - 64, cx + 2, h - 56], fill=(150, 105, 60))
    # side wings
    d.rectangle([2, h - 20, 10, h - 6], fill=(170, 125, 75))
    d.rectangle([w - 10, h - 20, w - 2, h - 6], fill=(170, 125, 75))
    # sun + birds
    d.ellipse([w - 34, 6, w - 14, 26], fill=(240, 200, 80))
    for bxx, byy in [(30, 10), (48, 16), (66, 8)]:
        d.arc([bxx, byy, bxx + 10, byy + 6], 200, 340, fill=(60, 60, 60),
              width=1)
    return img


def scene_hormuz(w, h):
    img = Image.new("RGB", (w, h), (250, 200, 90))
    d = ImageDraw.Draw(img)
    # gold sun disc
    d.ellipse([w // 2 - 34, 2, w // 2 + 34, 70], fill=(240, 175, 40))
    d.ellipse([w // 2 - 24, 10, w // 2 + 24, 58], fill=(245, 195, 70))
    # sea strip
    d.rectangle([0, h - 10, w, h], fill=(40, 70, 110))
    # open-lattice derrick: two slanted legs + rungs, sun shows through
    cx = w // 2 - 30
    leg = (20, 20, 22)
    d.line([(cx + 4, h - 10), (cx + 12, 8)], fill=leg, width=3)
    d.line([(cx + 28, h - 10), (cx + 20, 8)], fill=leg, width=3)
    d.line([(cx + 6, h - 22), (cx + 26, h - 22)], fill=leg, width=2)
    d.line([(cx + 8, h - 32), (cx + 24, h - 32)], fill=leg, width=2)
    d.line([(cx + 6, h - 22), (cx + 24, h - 32)], fill=leg, width=2)
    d.line([(cx + 26, h - 22), (cx + 8, h - 32)], fill=leg, width=2)
    d.rectangle([cx + 8, 2, cx + 24, 8], fill=leg)
    # pump jack (right)
    px = w // 2 + 34
    d.rectangle([px, h - 34, px + 4, h - 10], fill=(30, 30, 32))
    d.line([(px - 2, h - 34), (px + 26, h - 42)], fill=(30, 30, 32), width=3)
    d.line([(px + 26, h - 42), (px + 26, h - 26)], fill=(30, 30, 32), width=2)
    d.ellipse([px + 20, h - 30, px + 32, h - 18], fill=(30, 30, 32))
    return img


def scene_california(w, h):
    img = Image.new("RGB", (w, h), (70, 78, 96))
    d = ImageDraw.Draw(img)
    # dark storm clouds
    for clx, cly, cr in [(10, 2, 26), (52, -6, 32), (104, 4, 28),
                         (150, -4, 30)]:
        if clx < w:
            d.ellipse([clx, cly, clx + cr * 2, cly + cr], fill=(44, 48, 64))
    d.ellipse([w // 2 - 40, -4, w // 2 + 40, 22], fill=(52, 56, 72))
    # rain streaks
    for rx in range(6, w, 14):
        d.line([(rx, h - 26), (rx - 4, h - 8)], fill=(170, 190, 215), width=1)
        d.line([(rx + 6, h - 20), (rx + 2, h - 4)], fill=(140, 165, 195),
               width=1)
    # yellow lightning bolt
    bx = w // 2 + 30
    d.polygon([(bx, 14), (bx + 8, 14), (bx + 2, 30), (bx + 12, 30),
               (bx - 2, 52), (bx + 2, 34), (bx - 6, 34)],
              fill=(240, 210, 40))
    # hills
    d.polygon([(0, h), (0, h - 6), (60, h - 14), (120, h - 6), (w, h - 10),
               (w, h)], fill=(40, 52, 44))
    return img


def scene_cricket(w, h):
    img = Image.new("RGB", (w, h), (120, 190, 120))
    d = ImageDraw.Draw(img)
    # green outfield + pitch strip
    d.rectangle([w // 2 - 26, 4, w // 2 + 26, h - 4], fill=(214, 196, 140))
    # mowing stripes on the outfield
    for sx in range(0, w, 24):
        if sx < w // 2 - 26 or sx > w // 2 + 26:
            d.rectangle([sx, 0, sx + 12, h], fill=(110, 180, 110))
    # crease lines
    d.line([(w // 2 - 26, 14), (w // 2 + 26, 14)], fill=(255, 255, 255),
           width=1)
    d.line([(w // 2 - 26, h - 14), (w // 2 + 26, h - 14)], fill=(255, 255, 255),
           width=1)
    # white stumps, both ends
    for sy in (16, h - 26):
        for sx in (w // 2 - 9, w // 2 - 1, w // 2 + 7):
            d.rectangle([sx, sy, sx + 3, sy + 9], fill=(250, 250, 245))
    # bat (diagonal) + red ball
    d.polygon([(w // 2 - 18, h - 34), (w // 2 - 12, h - 36),
               (w // 2 + 2, h - 12), (w // 2 - 4, h - 10)],
              fill=(210, 170, 110))
    d.rectangle([w // 2 - 20, h - 42, w // 2 - 15, h - 33], fill=(120, 80, 40))
    d.ellipse([w // 2 + 12, 18, w // 2 + 22, 28], fill=(178, 38, 30))
    d.arc([w // 2 + 12, 18, w // 2 + 22, 28], 20, 160, fill=(255, 255, 255),
          width=1)
    return img


def scene_westbank(w, h):
    img = Image.new("RGB", (w, h), (200, 190, 160))
    d = ImageDraw.Draw(img)
    # stone church: nave + tower + dome
    d.rectangle([w // 2 - 40, h - 30, w // 2 + 40, h - 4], fill=(232, 222, 196),
                outline=(160, 148, 120))
    d.rectangle([w // 2 - 52, h - 26, w // 2 - 40, h - 4], fill=(222, 210, 182),
                outline=(160, 148, 120))
    d.pieslice([w // 2 - 14, h - 46, w // 2 + 14, h - 28], 180, 360,
               fill=(200, 170, 120), outline=(160, 148, 120))
    d.rectangle([w // 2 - 1, h - 54, w // 2 + 1, h - 44], fill=(120, 100, 70))
    d.line([(w // 2 - 5, h - 50), (w // 2 + 5, h - 50)], fill=(120, 100, 70),
           width=1)
    # arched door + window
    d.pieslice([w // 2 - 7, h - 20, w // 2 + 7, h - 6], 180, 360,
               fill=(90, 70, 50))
    d.rectangle([w // 2 - 7, h - 13, w // 2 + 7, h - 4], fill=(90, 70, 50))
    d.rectangle([w // 2 + 18, h - 24, w // 2 + 28, h - 12], fill=(90, 70, 50))
    # orange flames on the roof + grey smoke
    for fx, fh in [(w // 2 - 34, 12), (w // 2 - 18, 17), (w // 2 + 2, 13)]:
        d.polygon([(fx, h - 30), (fx + 5, h - 30 - fh), (fx + 10, h - 30)],
                  fill=(255, 120, 25))
    d.ellipse([w // 2 + 22, 2, w // 2 + 36, 12], fill=(130, 128, 126))
    d.ellipse([w // 2 + 32, -2, w // 2 + 46, 10], fill=(150, 148, 146))
    return img


def scene_botswana(w, h):
    img = Image.new("RGB", (w, h), (245, 205, 130))
    d = ImageDraw.Draw(img)
    # sun
    d.ellipse([w - 36, 6, w - 12, 30], fill=(240, 170, 60))
    # ground
    d.rectangle([0, h - 12, w, h], fill=(190, 140, 80))
    # acacia tree (right)
    ax = w - 52
    d.rectangle([ax, h - 34, ax + 4, h - 12], fill=(90, 60, 30))
    d.ellipse([ax - 14, h - 44, ax + 18, h - 32], fill=(90, 120, 60))
    # elephant profile (left, facing right): body, head, big ear, trunk, tusk
    d.ellipse([6, h - 32, 66, h - 10], fill=(148, 148, 153))
    d.ellipse([56, h - 36, 88, h - 12], fill=(154, 154, 159))
    # big ear
    d.ellipse([58, h - 34, 80, h - 14], fill=(128, 128, 133),
              outline=(110, 110, 115))
    # trunk: thick, hanging down and curling forward
    d.polygon([(84, h - 30), (90, h - 30), (92, h - 14), (88, h - 8),
               (82, h - 8), (82, h - 14), (80, h - 26)], fill=(154, 154, 159))
    # white tusk curving up
    d.polygon([(88, h - 20), (106, h - 16), (90, h - 13)], fill=(250, 250, 245))
    d.ellipse([72, h - 30, 76, h - 26], fill=(20, 20, 20))
    # tail
    d.line([(8, h - 28), (4, h - 14)], fill=(140, 140, 145), width=2)
    # four legs
    for lx in (14, 28, 44, 56):
        d.rectangle([lx, h - 14, lx + 7, h - 8], fill=(138, 138, 143))
    return img


SCENES = {
    1: scene_beijing, 2: scene_omaha, 3: scene_aleutian, 4: scene_mauritania,
    5: scene_kyiv, 6: scene_london, 7: scene_washington, 8: scene_delhi,
    9: scene_hormuz, 10: scene_california, 11: scene_cricket,
    12: scene_westbank, 13: scene_botswana,
}

# ------------------------------------------------------------------- data
# Card copy is the newspaper text itself: headlines, decks, sources.
# (n, category, place, headline, deck, source, badge, extra)
# extra for leads: the WHY IT MATTERS line.

LEADS = [
    (1, "SUMMIT", "BEIJING", "Kim rolls into Beijing by armoured train",
     "First state visit to China in 15 years. Kim meets Xi Jinping, who "
     "pledges stronger ties.", "KCNA · Reuters", "CONFIRMED",
     "WHY IT MATTERS: Pyongyang's closest ally."),
    (2, "OBITUARY", "OMAHA", "Warren Buffett dies aged 96",
     "The legendary investor led Berkshire Hathaway for six decades. "
     "Tributes pour in worldwide.", "Berkshire Hathaway · Reuters",
     "CONFIRMED", "WHY IT MATTERS: The greatest investor ever."),
    (3, "QUAKE", "ALEUTIAN ISLANDS", "M7.5 quake shakes Alaska's Aleutians",
     "A magnitude 7.5 earthquake strikes near the Aleutian Islands. "
     "A tsunami warning is issued.", "USGS · Reuters", "CONFIRMED",
     "WHY IT MATTERS: A Pacific warning, watched."),
]

# pictured briefs 4-13 (scene 44px); text-only briefs 14-28
BRIEFS = [
    (4, "DISASTER", "MAURITANIA", "224 migrants dead in boat capsize",
     "At least 224 dead after a boat capsizes off Mauritania.",
     "Reuters · AP", "CONFIRMED", True),
    (5, "WAR", "KYIV", "Jet drones kill 25 across Ukraine",
     "German embassy and National Opera are hit; 10 dead in Kyiv.",
     "BBC · Washington Post", "REPORTED", True),
    (6, "OBITUARY", "LONDON", "Michael Caine, 93, dies",
     "The British screen legend dies aged 93.", "BBC · Reuters",
     "CONFIRMED", True),
    (7, "POLITICS", "WASHINGTON", "House forces out Epstein files",
     "The House votes 419–4 to force release of more files.",
     "AP · Reuters", "CONFIRMED", True),
    (8, "POLITICS", "NEW DELHI", "Lok Sabha passes Delimitation Bill",
     "Passed by 363 votes: 850 seats, a 33% quota for women.",
     "Reuters · The Hindu", "CONFIRMED", True),
    (9, "ENERGY", "HORMUZ", "Brent tops $96 as Hormuz fears grow",
     "Brent climbs above $96 as Hormuz shipping fears grow.",
     "Reuters", "REPORTED", True),
    (10, "WEATHER", "CALIFORNIA", "Storm threatens Southern California",
     "A powerful storm brings flash-flood fears to SoCal.",
     "NWS · AP", "REPORTED", True),
    (11, "CRICKET", "INDIA", "India–NZ Test drawn; series 0–0",
     "The Test ends in a draw; the series stands at 0–0.",
     "Reuters · ESPNcricinfo", "CONFIRMED", True),
    (12, "WAR", "WEST BANK", "Settlers torch West Bank churches",
     "Israeli settlers set fire to churches in the West Bank.",
     "Reuters · AP", "REPORTED", True),
    (13, "WILDLIFE", "BOTSWANA", "41 elephants die in Kalahari",
     "At least 41 die in the Kalahari; water shortage suspected.",
     "BBC", "CONFIRMED", True),
    (14, "WAR", "LEBANON", "UN finds war-crimes grounds",
     "UN cites reasonable grounds of war crimes in Lebanon.",
     "UN · Reuters", "REPORTED", False),
    (15, "WAR", "KYIV", "Strikes damage envoy's residence",
     "Russian strikes hit Kyiv and damage the envoy's residence.",
     "Reuters · BBC", "REPORTED", False),
    (16, "WAR", "TEHRAN", "Iran used Starlink in attacks",
     "Post reports Iran used Starlink in attacks on US forces.",
     "Washington Post", "REPORTED", False),
    (17, "WAR", "GAZA", "Two MSF staff killed in Gaza strike",
     "A strike hits a Gaza clinic, killing two MSF workers.",
     "MSF · Reuters", "REPORTED", False),
    (18, "PROTEST", "LA PAZ", "Tear gas fired at La Paz drivers",
     "Police fire tear gas on day three of a transport strike.",
     "AP", "REPORTED", False),
    (19, "ECONOMY", "PARIS", "French poverty highest since 1996",
     "Poverty in metropolitan France hits its highest since 1996.",
     "Reuters · INSEE", "CONFIRMED", False),
    (20, "ECONOMY", "TOKYO", "Japan services hit six-month low",
     "Japan's services PMI eases to 50.9, a six-month low.",
     "Reuters · S&P Global", "CONFIRMED", False),
    (21, "ECONOMY", "BRUSSELS", "Eurozone jobless rate rises to 6.6%",
     "The eurozone jobless rate rises to 6.6% in October.",
     "Eurostat · Reuters", "CONFIRMED", False),
    (22, "AID", "NEW YORK", "US threatens UN food agency funds",
     "The US threatens to withhold funds from a UN food agency.",
     "Reuters", "REPORTED", False),
    (23, "EUROPE", "NICOSIA", "Cyprus approved for Schengen",
     "The EU approves Greek Cyprus joining the Schengen area.",
     "Reuters", "CONFIRMED", False),
    (24, "CRICKET", "BANGLADESH", "S. Africa win ODI by six wickets",
     "South Africa beat Bangladesh by six wickets in first ODI.",
     "ESPNcricinfo · Reuters", "CONFIRMED", False),
    (25, "WAR", "KHARKIV", "Bus-station strike kills 6",
     "A strike on a bus station kills 6 and wounds 12.", "AP",
     "REPORTED", False),
    (26, "POLITICS", "JERUSALEM", "Eisenkot nears a new government",
     "Bloc deals sealed; closer to government without Netanyahu.",
     "AP", "REPORTED", False),
    (27, "POLITICS", "WASHINGTON", "Senate passes Epstein bill",
     "Senate passes a second Epstein bill; it goes to Trump.",
     "AP", "CONFIRMED", False),
    (28, "CULTURE", "BANGKOK", "Thai dress joins UNESCO list",
     "Chud Thai, the national dress, wins UNESCO heritage status.",
     "UNESCO", "CONFIRMED", False),
]

# one-liners 29-46: (n, place, text, source)
ONELINERS = [
    (29, "BARCELONA", "A blaze kills 4.", "AP"),
    (30, "FALKLANDS", "Tribunal rejects Argentina's bid to halt UK-led oil drilling.", "Reuters"),
    (31, "BERLIN", "Germany vows Ukraine support after Kyiv embassy strike.", "Reuters"),
    (32, "CLIMATE", "November: first month over 2°C above pre-industrial.", "Copernicus · BBC"),
    (33, "LONDON", "BBC launches independent review of its Israel-Palestine coverage.", "BBC"),
    (34, "VILNIUS", "Lithuania stations troops at the Kaliningrad border.", "Reuters"),
    (35, "KYIV", "Ukraine appeals for air defences; 60 Patriots await approval.", "Reuters"),
    (36, "CALIFORNIA", "California sues prediction market Kalshi over illegal betting.", "Reuters"),
    (37, "WASHINGTON", "Trump urges Congress to approve $1.5tn military budget.", "Reuters"),
    (38, "BEIRUT", "Rebuilding Lebanon to cost over $11bn, minister says.", "Reuters"),
    (39, "FRANCE", "Assad adviser Bassam Hassan extradited from Lebanon.", "AFP"),
    (40, "JERUSALEM", "Jerusalem bread wins UNESCO heritage status.", "UNESCO · AFP"),
    (41, "CAPE TOWN", "Police probe funeral-parlour fraud after 122 bodies found.", "BBC"),
    (42, "CONGO", "A vaccine for a rare Ebola-causing virus begins testing.", "AP"),
    (43, "KUWAIT", "Army inquiry: drone that killed 6 US soldiers evaded defences.", "AP"),
    (44, "WARSAW", "Poland urges NATO to down Russian missiles before they land.", "AP"),
    (45, "WASHINGTON", "Supreme Court splits on assault-weapons bans.", "AP"),
    (46, "ASTANA", "Kazakhstan publishes final local-election results.", "Qazinform"),
]

STATS = [
    ("96", "BUFFETT'S AGE"),
    ("7.5", "ALEUTIAN QUAKE"),
    ("224", "MIGRANTS DEAD"),
    ("363", "DELIMITATION VOTES"),
    ("$96+", "BRENT CRUDE"),
    ("419", "EPSTEIN VOTES"),
]

# region chips: (label, count, colour)
CHIPS = [
    ("EAST ASIA", 2, (46, 125, 130)),
    ("N. AMERICA", 9, (52, 110, 180)),
    ("S. AMERICA", 1, (90, 140, 70)),
    ("MIDDLE EAST", 9, (150, 70, 60)),
    ("EUROPE", 15, (22, 41, 78)),
    ("S. & C. ASIA", 2, (110, 80, 150)),
    ("AFRICA", 4, (200, 120, 40)),
    ("SE ASIA", 1, (40, 140, 110)),
    ("OCEANIA", 1, (60, 90, 150)),
    ("CENTRAL ASIA", 1, (140, 95, 50)),
    ("GLOBAL", 1, (110, 110, 110)),
]

DATECHECK = [
    "NOT 3 DECEMBER NEWS",
    "Estonia closed its Russia border (1 Dec, AP) · M6.8 Mexico quake (30 Nov, USGS)",
    "Myanmar school-bus crash (29 Nov, AP) · Wallis Annenberg crossing (2 Dec, AP)",
    "Britain's smart-glasses ban (announced 2 Dec) · Mexico protest (2 Dec)",
    "Kyiv: British residence hit 1 Dec (5 killed); 25-killed strikes 2 Dec, reported 3 Dec",
    "Iran–Starlink is the Post's report, not a US statement. Epstein bill forces",
    "release; files not yet public. Still to come: tsunami all-clear; Epstein timetable.",
]

# pins: story number -> (lon, lat) ; main map holds 1..28 except the inset set
# pin 3 Aleutians: true lon -178, displayed at 182 (wrapped across the
# dateline so the dot is visible at the panel's right edge, by Kamchatka)
MAIN_PINS = {
    1: (116.4, 39.9), 2: (-96.0, 41.3), 3: (182.0, 52.0), 4: (-16.0, 20.0),
    7: (-77.0, 38.9), 8: (77.2, 28.6), 9: (56.5, 26.5), 10: (-120.0, 35.0),
    11: (85.0, 8.0), 13: (25.0, -22.0), 16: (51.4, 35.7), 18: (-68.1, -16.5),
    20: (139.7, 35.7), 22: (-74.0, 40.7), 24: (90.4, 23.8), 27: (-77.0, 38.9),
    28: (100.5, 13.75),
}
INSET_PINS = {
    5: (30.5, 50.45), 6: (-0.1, 51.5), 12: (35.2, 31.9), 14: (35.8, 33.9),
    15: (30.5, 50.45), 17: (34.5, 31.5), 19: (2.35, 48.85), 21: (4.35, 50.85),
    23: (33.4, 35.2), 25: (36.2, 50.0), 26: (35.2, 31.8),
}
# hand-spread label offsets (dx, dy in px) applied to the projected pin
# position for the numbered label; the dot itself stays at the true spot.
SPREAD_MAIN = {
    7: (-14, -4), 27: (10, 8), 22: (12, -8), 8: (0, -16), 9: (1, 14),
    24: (7, -15), 28: (7, -4), 11: (1, 9), 3: (-8, 2), 20: (8, -6),
    16: (2, -9), 4: (8, -6), 13: (8, 4), 18: (10, 2), 1: (8, -6),
    2: (-16, 2), 10: (-14, 4),
}
SPREAD_INSET = {
    6: (-10, -9), 19: (-6, 11), 21: (11, -10), 25: (-1, -16), 5: (-21, -11),
    15: (-1, -16), 12: (-39, -22), 14: (-15, -35), 17: (-14, -25),
    23: (-31, -31), 26: (3, -28),
}

# simplified continent outlines in (lon, lat); stylised newspaper map
CONTINENTS = [
    # North America
    [(-168, 66), (-158, 58), (-152, 60), (-140, 60), (-132, 56), (-126, 49),
     (-124, 42), (-120, 34), (-114, 29), (-108, 24), (-102, 20), (-96, 16),
     (-92, 15), (-88, 13), (-84, 12), (-81, 9), (-79, 9), (-82, 13),
     (-85, 16), (-88, 21), (-91, 19), (-96, 19), (-97, 26), (-93, 30),
     (-89, 30), (-84, 30), (-81, 25), (-80, 32), (-76, 35), (-74, 40),
     (-70, 42), (-66, 45), (-60, 47), (-55, 47), (-60, 50), (-65, 50),
     (-64, 55), (-60, 55), (-56, 52), (-62, 56), (-68, 58), (-78, 62),
     (-85, 66), (-92, 66), (-95, 69), (-110, 68), (-125, 70), (-140, 70),
     (-155, 71), (-165, 68)],
    # Greenland
    [(-58, 64), (-52, 60), (-44, 60), (-40, 64), (-32, 68), (-30, 72),
     (-22, 70), (-25, 76), (-35, 80), (-50, 80), (-58, 76), (-62, 70)],
    # South America
    [(-79, 9), (-77, 4), (-80, -3), (-81, -6), (-77, -12), (-72, -18),
     (-70, -23), (-70, -30), (-72, -37), (-73, -44), (-70, -52), (-66, -55),
     (-65, -48), (-62, -41), (-58, -34), (-52, -32), (-48, -28), (-41, -23),
     (-39, -17), (-35, -9), (-35, -6), (-40, -3), (-44, -2), (-50, 0),
     (-53, 4), (-58, 6), (-62, 9), (-68, 11), (-72, 12), (-76, 10)],
    # Africa
    [(-17, 15), (-16, 20), (-15, 27), (-10, 31), (-6, 34), (-2, 35),
     (3, 37), (10, 37), (11, 34), (15, 32), (20, 32), (25, 32), (30, 31),
     (32, 31), (34, 28), (36, 22), (38, 18), (40, 15), (43, 12), (48, 11),
     (51, 11), (51, 2), (48, -3), (44, -8), (42, -12), (40, -16), (39, -20),
     (36, -24), (33, -26), (30, -30), (27, -33), (20, -35), (17, -32),
     (15, -27), (13, -22), (12, -17), (12, -12), (9, -2), (9, 4), (4, 6),
     (-2, 5), (-8, 5), (-13, 8), (-17, 12)],
    # Eurasia (Europe + Asia, one outline)
    [(-10, 36), (-9, 43), (-2, 44), (-1, 46), (-4, 48), (-1, 49), (2, 51),
     (4, 53), (7, 54), (8, 57), (10, 59), (5, 60), (5, 62), (10, 64),
     (14, 66), (18, 69), (25, 71), (30, 70), (35, 68), (40, 68), (45, 68),
     (50, 69), (60, 69), (70, 72), (80, 73), (90, 75), (100, 76), (110, 74),
     (120, 73), (130, 72), (140, 72), (150, 70), (160, 69), (170, 67),
     (178, 65), (170, 60), (162, 60), (158, 53), (156, 51), (150, 59),
     (142, 55), (140, 50), (138, 46), (135, 43), (132, 43), (128, 38),
     (126, 35), (122, 31), (120, 28), (116, 23), (110, 20), (108, 18),
     (105, 9), (103, 2), (100, 6), (98, 10), (95, 15), (92, 21), (90, 22),
     (88, 22), (86, 20), (82, 17), (80, 13), (77, 8), (75, 12), (73, 16),
     (70, 20), (67, 23), (62, 25), (58, 25), (56, 27), (54, 27), (52, 28),
     (50, 29), (48, 30), (44, 29), (42, 27), (40, 24), (38, 21), (35, 28),
     (34, 28), (33, 31), (30, 36), (27, 37), (23, 36), (20, 38), (18, 40),
     (15, 40), (12, 42), (10, 44), (8, 44), (3, 42), (0, 39), (-2, 37),
     (-6, 36), (-9, 37)],
    # Australia
    [(114, -22), (114, -30), (115, -35), (120, -34), (125, -32), (130, -32),
     (132, -31), (136, -35), (140, -38), (145, -38), (150, -37), (153, -32),
     (153, -27), (150, -23), (146, -19), (142, -15), (142, -11), (137, -12),
     (135, -15), (132, -12), (130, -13), (126, -14), (122, -17), (118, -20)],
]

# ------------------------------------------------------------------ cards

def draw_lead(d, x, y, w, h, lead):
    n, cat, place, title, deck, src, bdg, why = lead
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=CARD, outline=BORDER)
    scene = SCENES[n](w - 2, 68)
    d._image.paste(scene, (x + 1, y + 1))
    ty = y + 68 + 3
    head = f"{n} · {cat} · {place}"
    d.text((x + 8, ty), head, font=F["lead_head"], fill=NAVY)
    ty += 13
    draw_wrapped(d, title, F["lead_title"], x + 8, ty, w - 16, 21, 2, NAVY)
    ty += 42
    draw_wrapped(d, deck, F["lead_deck"], x + 8, ty, w - 16, 12, 2)
    ty += 24
    why_lines = wrap(d, why, F["lead_why"], w - 16)
    assert len(why_lines) == 1, f"WHY line wraps: {why!r}"
    d.text((x + 8, ty), why, font=F["lead_why"], fill=RED)
    ty += 12
    d.text((x + 8, ty), f"Source: {src}", font=F["lead_src"], fill=GREY)
    badge(d, x + w - 8, ty - 1, bdg)


def draw_brief(d, x, y, w, h, brief):
    n, cat, place, title, deck, src, bdg, pictured = brief
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=CARD, outline=BORDER)
    ty = y + 3
    if pictured:
        scene = SCENES[n](w - 2, 44)
        d._image.paste(scene, (x + 1, y + 1))
        ty = y + 44 + 3
    head = f"{n} · {cat} · {place}"
    hl = wrap(d, head, F["card_head"], w - 8)
    assert len(hl) == 1, f"brief head wraps: {head!r}"
    d.text((x + 4, ty), head, font=F["card_head"], fill=NAVY)
    ty += 12
    draw_wrapped(d, title, F["card_title"], x + 4, ty, w - 8, 16, 2, NAVY)
    ty += 32
    draw_wrapped(d, deck, F["card_deck"], x + 4, ty, w - 8, 12, 2)
    ty += 24
    d.text((x + 4, ty), src, font=F["card_src"], fill=GREY)
    badge(d, x + w - 4, ty - 1, bdg)


# ------------------------------------------------------------------- maps

def project(lon, lat, x0, y0, pw, ph, lon0, lon1, lat0, lat1):
    px = x0 + (lon - lon0) / (lon1 - lon0) * pw
    py = y0 + (lat1 - lat) / (lat1 - lat0) * ph
    return px, py


def draw_map_panel(pw, ph, lon0, lon1, lat0, lat1):
    """Stylised world map panel (own image, so coastlines clip cleanly)."""
    img = Image.new("RGB", (pw, ph), SEA)
    d = ImageDraw.Draw(img)
    for poly in CONTINENTS:
        pts = [project(lon, lat, 0, 0, pw, ph, lon0, lon1, lat0, lat1)
               for lon, lat in poly]
        d.polygon(pts, fill=LAND, outline=LAND_LINE)
    return img, d


def draw_pins(img, pins, spread, lon0, lon1, lat0, lat1, min_dist=13.0):
    """Numbered pin circles; dots stay at true positions, labels fanned
    with leader lines. Returns the min label separation (px)."""
    d = ImageDraw.Draw(img)
    pw, ph = img.size
    centres = {}
    # draw true-position dots first (Levant / Kyiv share handling below)
    drawn_dots = set()
    for n, (lon, lat) in pins.items():
        px, py = project(lon, lat, 0, 0, pw, ph, lon0, lon1, lat0, lat1)
        key = (round(px), round(py))
        if key in drawn_dots:
            continue  # shared dot (Kyiv 5/15): one dot, two leaders
        drawn_dots.add(key)
        d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=RED)
    for n, (lon, lat) in pins.items():
        px, py = project(lon, lat, 0, 0, pw, ph, lon0, lon1, lat0, lat1)
        dx, dy = spread.get(n, (0, 0))
        cx, cy = px + dx, py + dy
        centres[n] = (cx, cy)
        if dx or dy:
            d.line([(px, py), (cx, cy)], fill=RED, width=1)
        r = 6
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED,
                  outline=(255, 255, 255))
        label = str(n)
        lw = d.textlength(label, font=F["map_pin"])
        d.text((cx - lw / 2, cy - 5), label, font=F["map_pin"],
               fill=(255, 255, 255))
    worst = 999.0
    items = sorted(centres.items())
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            (x1, y1), (x2, y2) = items[i][1], items[j][1]
            worst = min(worst, math.hypot(x1 - x2, y1 - y2))
    assert worst >= min_dist, (
        f"pin labels too close: min {worst:.1f}px < {min_dist}px")
    return worst


# ------------------------------------------------------------------ page

def render():
    page = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(page)
    y = 0

    # ---- top strip (13) ----
    d.rectangle([0, y, W, y + 13], fill=NAVY_DARK)
    d.text((MARGIN, y + 2), "THE WORLD IN ONE DAY", font=F["strip"],
           fill=GOLD_LIGHT)
    right = "46 STORIES · 10 REGIONS · 13 DRAWN SCENES"
    d.text((W - MARGIN - tw(d, right, F["strip"]), y + 2), right,
           font=F["strip"], fill=(255, 255, 255))
    y += 13

    # ---- masthead (58) ----
    title = "THURSDAY 3 DECEMBER 2026"
    d.text(((W - tw(d, title, F["masthead"])) / 2, y + 1), title,
           font=F["masthead"], fill=NAVY)
    y += 45
    sub = "Kim in Beijing  ·  Buffett dies at 96  ·  Alaska quake M7.5"
    d.text(((W - tw(d, sub, F["subline"])) / 2, y), sub, font=F["subline"],
           fill=RED)
    y += 13

    # ---- region chips (15) ----
    chip_y = y + 1
    cx = MARGIN
    for label, count, color in CHIPS:
        text = f"{label} {count}"
        cw = int(tw(d, text, F["chip"])) + 12
        pill(d, cx, chip_y, cw, 13, color)
        d.text((cx + 6, chip_y + 2), text, font=F["chip"],
               fill=(255, 255, 255))
        cx += cw + 4
    assert cx - 4 <= W - MARGIN, "region chips overflow the page width"
    y += 15

    # ---- leads (178) ----
    lead_w = (CONTENT_W - 2 * 4) // 3
    for i, lead in enumerate(LEADS):
        lx = MARGIN + i * (lead_w + 4)
        lw = lead_w if i < 2 else CONTENT_W - 2 * (lead_w + 4)
        draw_lead(d, lx, y, lw, 178, lead)
    y += 178

    # ---- stats strip (17) ----
    d.rectangle([0, y, W, y + 17], fill=NAVY)
    seg_w = CONTENT_W / len(STATS)
    for i, (num, lab) in enumerate(STATS):
        sx = MARGIN + i * seg_w
        assert (tw(d, num, F["stat_num"]) + 5 + tw(d, lab, F["stat_lab"])
                <= seg_w - 4), f"stats segment overflows: {num} {lab}"
        d.text((sx, y + 2), num, font=F["stat_num"], fill=GOLD_LIGHT)
        nx = sx + tw(d, num, F["stat_num"]) + 5
        d.text((nx, y + 5), lab, font=F["stat_lab"], fill=(255, 255, 255))
    y += 17

    # ---- brief header (13) ----
    d.rectangle([0, y, W, y + 13], fill=NAVY)
    d.text((MARGIN, y + 1), "THE DAY IN TWENTY-FIVE", font=F["brief_head"],
           fill=(255, 255, 255))
    bh_right = "STORIES 1–28"
    d.text((W - MARGIN - tw(d, bh_right, F["brief_head"]), y + 1), bh_right,
           font=F["brief_head"], fill=GOLD_LIGHT)
    y += 13

    # ---- brief grid (518): pictured 2x128, text 3x82, gaps 4 ----
    col_w = (CONTENT_W - 4 * 4) // 5
    cols = []
    for i in range(5):
        cx = MARGIN + i * (col_w + 4)
        cw = col_w if i < 4 else CONTENT_W - 4 * (col_w + 4)
        cols.append((cx, cw))
    gy = y
    # rows 1-2: pictured briefs 4-13 (two per column, stacked)
    for r in range(2):
        for c in range(5):
            brief = BRIEFS[r * 5 + c]
            cx, cw = cols[c]
            draw_brief(d, cx, gy + r * (128 + 4), cw, 128, brief)
    gy += 2 * 128 + 2 * 4
    # rows 3-5: text-only briefs 14-28 (three per column)
    for r in range(3):
        for c in range(5):
            brief = BRIEFS[10 + r * 5 + c]
            cx, cw = cols[c]
            draw_brief(d, cx, gy + r * (82 + 4), cw, 82, brief)
    y += 518

    # ---- ALSO TODAY (120): header 12 + 9 rows x 12 ----
    d.rectangle([0, y, W, y + 12], fill=(238, 232, 214))
    d.text((MARGIN, y + 1), "ALSO TODAY", font=F["also_head"], fill=NAVY)
    at_right = "STORIES 29–46"
    d.text((W - MARGIN - tw(d, at_right, F["also_head"]), y + 1), at_right,
           font=F["also_head"], fill=RED)
    y += 12
    col2_x = MARGIN + CONTENT_W // 2
    for i, (n, place, text, src) in enumerate(ONELINERS):
        row, col = divmod(i, 2)
        ox = MARGIN if col == 0 else col2_x
        oy = y + row * 12
        head = f"{n} {place} — "
        hw = tw(d, head, F["also_b"])
        avail = (CONTENT_W // 2 - 8) - hw
        body = wrap(d, text, F["also"], avail - tw(d, src, F["also_src"]) - 4)
        assert len(body) == 1, f"one-liner wraps: {n} {place}"
        d.text((ox, oy), head, font=F["also_b"], fill=NAVY)
        d.text((ox + hw, oy), body[0], font=F["also"], fill=INK)
        sx = ox + hw + tw(d, body[0], F["also"]) + 4
        assert sx + tw(d, src, F["also_src"]) <= ox + CONTENT_W // 2 - 4, (
            f"one-liner source overflows: {n} {place}")
        d.text((sx, oy), src, font=F["also_src"], fill=GREY)
    y += 9 * 12

    # ---- map row (80): world 300 | inset 200 | DATE CHECK rest ----
    map_y = y
    d.text((MARGIN, map_y + 1),
           "WHERE IT HAPPENED — PINS ARE STORIES 1–28",
           font=F["map_head"], fill=NAVY)
    d.text((MARGIN + 304, map_y + 1), "EUROPE & THE MED",
           font=F["map_head"], fill=NAVY)
    d.text((MARGIN + 508, map_y + 1), "DATE CHECK",
           font=F["map_head"], fill=RED)
    main_img, _ = draw_map_panel(300, 68, -170, 190, -56, 76)
    min_main = draw_pins(main_img, MAIN_PINS, SPREAD_MAIN,
                         -170, 190, -56, 76)
    page.paste(main_img, (MARGIN, map_y + 12))
    inset_img, _ = draw_map_panel(200, 68, -11, 38, 30, 61)
    min_inset = draw_pins(inset_img, INSET_PINS, SPREAD_INSET,
                          -11, 38, 30, 61)
    page.paste(inset_img, (MARGIN + 304, map_y + 12))
    # DATE CHECK text
    dc_x = MARGIN + 508
    dc_y = map_y + 12
    for i, line in enumerate(DATECHECK[1:]):
        d.text((dc_x, dc_y + i * 11), line, font=F["dc"], fill=INK)
    y += 80

    # ---- footer (12) ----
    foot = ("Sources: Reuters, KCNA, AP, BBC, AFP, UN, USGS, NWS, "
            "Washington Post, The Hindu, ESPNcricinfo, Berkshire Hathaway, "
            "Qazinform. Drawn scenes — no AI images.")
    d.text((MARGIN, y + 2), foot, font=F["footer"], fill=GREY)

    assert y + 12 == H, f"layout ends at {y + 12}, not {H}"
    report = {
        "stories": 3 + len(BRIEFS) + len(ONELINERS),
        # 10 geographic regions; the GLOBAL chip is a bucket, not a region
        "regions": len(CHIPS) - 1,
        "drawn_scenes": 13,
        "width": W,
        "height": H,
        "min_pin_distance_main_px": round(min_main, 1),
        "min_pin_distance_inset_px": round(min_inset, 1),
        "content_end_y": y + 12,
    }
    return page, report


def main():
    page, report = render()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "entry.png")
    page.save(out, format="PNG", optimize=True)
    data = open(out, "rb").read()
    report["bytes"] = len(data)
    report["md5"] = hashlib.md5(data).hexdigest()
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "build-report.json"), "w") as fh:
        json.dump(report, fh, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
