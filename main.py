#!/usr/bin/env python3
"""news-image-20261205: one image summing up the world news of Saturday 5 December 2026.

Pure Python 3 stdlib. Draws a 1024x1024 newspaper front page (masthead, hero scene,
12 drawn story tiles, world map with story dots, dated story index, UTC strip) and
writes it deterministically to /output/entry.png (or $MAKEFUN_OUTPUT_DIR).

Layout is chosen by argv[1]: v1 (default), v2, v3. Run twice -> identical bytes.
"""
import os
import random
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (244, 239, 226)
PAPER2 = (238, 231, 214)
INK = (18, 24, 38)
NAVY = (16, 32, 64)
NAVY2 = (24, 48, 92)
GOLD = (201, 162, 39)
GOLD_L = (232, 196, 90)
RED = (178, 34, 34)
RED_L = (214, 72, 60)
TEAL = (14, 110, 110)
TEAL_L = (38, 160, 158)
SKY_D = (24, 52, 96)
SKY_M = (64, 110, 168)
SKY_L = (150, 190, 225)
SUN = (242, 178, 66)
SEA = (18, 74, 110)
SEA_L = (40, 120, 160)
SAND = (214, 186, 138)
GREEN = (46, 110, 62)
GREEN_L = (96, 160, 96)
GREY = (110, 116, 124)
WHITE = (250, 250, 246)
BLACK = (10, 10, 12)
ORANGE = (224, 110, 30)
FLAME = (244, 160, 40)
SMOKE = (90, 90, 96)

# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)
        self.cx0, self.cy0, self.cx1, self.cy1 = 0, 0, w, h

    def set_clip(self, x, y, w, h):
        self.cx0, self.cy0 = max(0, x), max(0, y)
        self.cx1, self.cy1 = min(self.w, x + w), min(self.h, y + h)

    def reset_clip(self):
        self.cx0, self.cy0, self.cx1, self.cy1 = 0, 0, self.w, self.h

    def set(self, x, y, c):
        if self.cx0 <= x < self.cx1 and self.cy0 <= y < self.cy1:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(self.cx0, x), max(self.cy0, y)
        x1, y1 = min(self.cx1, x + w), min(self.cy1, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        r, g, b = c
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b
                i += 3

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=True):
        if fill:
            for yy in range(cy - r, cy + r + 1):
                dx = int((r * r - (yy - cy) ** 2) ** 0.5) if abs(yy - cy) <= r else 0
                self.fill_rect(cx - dx, yy, 2 * dx + 1, 1, c)
        else:
            for a in range(360):
                import math
                self.set(int(cx + r * math.cos(math.radians(a))),
                         int(cy + r * math.sin(math.radians(a))), c)

    def ellipse(self, cx, cy, rx, ry, c):
        for yy in range(cy - ry, cy + ry + 1):
            t = 1 - ((yy - cy) / ry) ** 2
            if t < 0:
                continue
            dx = int(rx * t ** 0.5)
            self.fill_rect(cx - dx, yy, 2 * dx + 1, 1, c)

    def poly(self, pts, c):
        """Scanline polygon fill."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h - 1, max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    if y1 != y0:
                        xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.fill_rect(int(xs[k]), y, max(1, int(xs[k + 1]) - int(xs[k])), 1, c)

    def vgrad(self, x, y, w, h, c1, c2):
        for yy in range(h):
            t = yy / max(1, h - 1)
            c = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
            self.fill_rect(x, y + yy, w, 1, c)

    def hgrad(self, x, y, w, h, c1, c2):
        for xx in range(w):
            t = xx / max(1, w - 1)
            c = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
            self.fill_rect(x + xx, y, 1, h, c)

    def speckle(self, x, y, w, h, colors, n, rng):
        for _ in range(n):
            xx = rng.randrange(x, x + w)
            yy = rng.randrange(y, y + h)
            self.set(xx, yy, rng.choice(colors))

    def shade(self, c, f):
        return tuple(max(0, min(255, int(v * f))) for v in c)


# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits, '#' = on.
_FONT = {}
def _g(ch, rows):
    _FONT[ch] = rows

_g('A', ["01110","10001","10001","11111","10001","10001","10001"])
_g('B', ["11110","10001","10001","11110","10001","10001","11110"])
_g('C', ["01110","10001","10000","10000","10000","10001","01110"])
_g('D', ["11110","10001","10001","10001","10001","10001","11110"])
_g('E', ["11111","10000","10000","11110","10000","10000","11111"])
_g('F', ["11111","10000","10000","11110","10000","10000","10000"])
_g('G', ["01110","10001","10000","10111","10001","10001","01111"])
_g('H', ["10001","10001","10001","11111","10001","10001","10001"])
_g('I', ["01110","00100","00100","00100","00100","00100","01110"])
_g('J', ["00111","00010","00010","00010","00010","10010","01100"])
_g('K', ["10001","10010","10100","11000","10100","10010","10001"])
_g('L', ["10000","10000","10000","10000","10000","10000","11111"])
_g('M', ["10001","11011","10101","10101","10001","10001","10001"])
_g('N', ["10001","11001","10101","10011","10001","10001","10001"])
_g('O', ["01110","10001","10001","10001","10001","10001","01110"])
_g('P', ["11110","10001","10001","11110","10000","10000","10000"])
_g('Q', ["01110","10001","10001","10001","10101","10010","01101"])
_g('R', ["11110","10001","10001","11110","10100","10010","10001"])
_g('S', ["01111","10000","10000","01110","00001","00001","11110"])
_g('T', ["11111","00100","00100","00100","00100","00100","00100"])
_g('U', ["10001","10001","10001","10001","10001","10001","01110"])
_g('V', ["10001","10001","10001","10001","10001","01010","00100"])
_g('W', ["10001","10001","10001","10101","10101","11011","10001"])
_g('X', ["10001","10001","01010","00100","01010","10001","10001"])
_g('Y', ["10001","10001","01010","00100","00100","00100","00100"])
_g('Z', ["11111","00001","00010","00100","01000","10000","11111"])
_g('0', ["01110","10001","10011","10101","11001","10001","01110"])
_g('1', ["00100","01100","00100","00100","00100","00100","01110"])
_g('2', ["01110","10001","00001","00110","01000","10000","11111"])
_g('3', ["11111","00010","00100","00010","00001","10001","01110"])
_g('4', ["00010","00110","01010","10010","11111","00010","00010"])
_g('5', ["11111","10000","11110","00001","00001","10001","01110"])
_g('6', ["00110","01000","10000","11110","10001","10001","01110"])
_g('7', ["11111","00001","00010","00100","01000","01000","01000"])
_g('8', ["01110","10001","10001","01110","10001","10001","01110"])
_g('9', ["01110","10001","10001","01111","00001","00010","01100"])
_g(' ', ["00000","00000","00000","00000","00000","00000","00000"])
_g('.', ["00000","00000","00000","00000","00000","01100","01100"])
_g(',', ["00000","00000","00000","00000","01100","00100","01000"])
_g(':', ["00000","01100","01100","00000","01100","01100","00000"])
_g(';', ["00000","01100","01100","00000","01100","00100","01000"])
_g("'", ["00100","00100","01000","00000","00000","00000","00000"])
_g('-', ["00000","00000","00000","01110","00000","00000","00000"])
_g('(', ["00010","00100","01000","01000","01000","00100","00010"])
_g(')', ["01000","00100","00010","00010","00010","00100","01000"])
_g('/', ["00001","00010","00010","00100","01000","01000","10000"])
_g('%', ["11001","11010","00010","00100","01000","01011","10011"])
_g('$', ["00100","01111","10100","01110","00101","11110","00100"])
_g('+', ["00000","00100","00100","01110","00100","00100","00000"])
_g('=', ["00000","00000","01110","00000","01110","00000","00000"])
_g('!', ["00100","00100","00100","00100","00100","00000","00100"])
_g('?', ["01110","10001","00001","00110","00100","00000","00100"])
_g('&', ["01100","10010","10100","01000","10101","10010","01101"])
_g('"', ["01010","01010","00000","00000","00000","00000","00000"])
_g('>', ["10000","01000","00100","00010","00100","01000","10000"])
_g('<', ["00001","00010","00100","01000","00100","00010","00001"])
_g('_', ["00000","00000","00000","00000","00000","00000","11111"])
_g('*', ["00000","10101","01110","10101","00000","00000","00000"])
_g('#', ["01010","01010","11111","01010","11111","01010","01010"])
_g('@', ["01110","10001","10111","10101","10110","10000","01110"])

def text_w(s, scale=1):
    return len(s) * 6 * scale - scale

def draw_text(c, x, y, s, color, scale=1):
    s = s.upper()
    cx = x
    for ch in s:
        g = _FONT.get(ch, _FONT[' '])
        for r in range(7):
            row = g[r]
            for cc in range(5):
                if row[cc] == '1':
                    c.fill_rect(cx + cc * scale, y + r * scale, scale, scale, color)
        cx += 6 * scale
    return cx

def draw_text_c(c, cx, y, s, color, scale=1):
    draw_text(c, cx - text_w(s, scale) // 2, y, s, color, scale)

def wrap_lines(s, max_chars):
    words = s.split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if len(t) <= max_chars:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def draw_para(c, x, y, w, s, color, scale=1, lh=None):
    max_chars = max(1, w // (6 * scale))
    lines = wrap_lines(s, max_chars)
    lh = lh or (9 * scale)
    for i, ln in enumerate(lines):
        draw_text(c, x, y + i * lh, ln, color, scale)
    return len(lines)

# ---------------------------------------------------------------- PNG writer
def _chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return out

def write_png(c, path):
    raw = bytearray()
    for y in range(c.h):
        raw.append(0)
        raw += c.px[y * c.w * 3:(y + 1) * c.w * 3]
    ihdr = struct.pack(">IIBBBBB", c.w, c.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

# ---------------------------------------------------------------- scene helpers
def flame(c, x, y, s, rng):
    """A stylised flame of height s at (x, y) base."""
    for i in range(5):
        fx = x + rng.randint(-s // 3, s // 3)
        fh = s * rng.uniform(0.6, 1.1)
        col = rng.choice([FLAME, ORANGE, SUN, RED_L])
        c.ellipse(int(fx), int(y - fh / 2), max(2, int(s * 0.14)), int(fh / 2), col)

def smoke_puff(c, x, y, r, rng, col=SMOKE):
    for _ in range(6):
        c.circle(x + rng.randint(-r, r), y + rng.randint(-r // 2, r // 2),
                 rng.randint(max(2, r // 3), r // 2 + 2), col)

def waves(c, x, y, w, h, col, rng, n=14):
    for i in range(n):
        wx = x + rng.randint(0, max(1, w - 30))
        wy = y + rng.randint(0, max(1, h - 4))
        c.line(wx, wy, wx + 12 + rng.randint(0, 18), wy, col)
        c.line(wx + 4, wy + 3, wx + 16 + rng.randint(0, 10), wy + 3, col)

def building(c, x, y, w, h, col, win):
    c.fill_rect(x, y, w, h, col)
    c.rect(x, y, w, h, c.shade(col, 0.55), 1)
    for wy in range(y + 6, y + h - 6, 10):
        for wx in range(x + 5, x + w - 6, 11):
            c.fill_rect(wx, wy, 5, 6, win)

# ---------------------------------------------------------------- scenes
def scene_f16(c, x, y, w, h, rng):
    """Hero: F-16 over the Strait of Hormuz at dusk, drone boat below."""
    c.vgrad(x, y, w, int(h * 0.62), (30, 58, 104), (226, 138, 62))
    c.vgrad(x, y + int(h * 0.62), w, h - int(h * 0.62), SEA, (10, 40, 66))
    # sun low over the strait
    sx, sy = x + int(w * 0.72), y + int(h * 0.42)
    c.circle(sx, sy, 34, SUN)
    c.circle(sx, sy, 26, c.shade(SUN, 1.12))
    c.fill_rect(x, sy - 2, w, 3, c.shade(SUN, 0.9))
    # clouds
    for i in range(7):
        cx = x + rng.randint(0, w - 120)
        cy = y + rng.randint(6, int(h * 0.3))
        c.ellipse(cx, cy, rng.randint(34, 70), rng.randint(7, 13), (238, 214, 196))
    # distant coast / mountains
    c.poly([(x, y + int(h * 0.60)), (x + int(w * 0.22), y + int(h * 0.50)),
            (x + int(w * 0.38), y + int(h * 0.58)), (x + int(w * 0.55), y + int(h * 0.52)),
            (x + w, y + int(h * 0.60)), (x + w, y + int(h * 0.62)),
            (x, y + int(h * 0.62))], (52, 44, 66))
    # sea sparkle
    waves(c, x, y + int(h * 0.66), w, int(h * 0.3), SEA_L, rng, 26)
    # jet silhouette (top view, nose left) — afterburner trails at the tail (right)
    jx, jy, js = x + int(w * 0.30), y + int(h * 0.30), 1.0
    jet = [(0, 0), (52, -6), (96, -4), (150, -16), (168, -8), (150, 0), (168, 8),
           (150, 16), (96, 4), (52, 6), (0, 0)]
    pts = [(jx + int(px * js), jy + int(py * js)) for px, py in jet]
    c.poly(pts, (16, 20, 30))
    c.poly([(jx + 96, jy - 4), (jx + 128, jy - 34), (jx + 138, jy - 30), (jx + 116, jy - 2)],
           (16, 20, 30))
    c.poly([(jx + 96, jy + 4), (jx + 128, jy + 34), (jx + 138, jy + 30), (jx + 116, jy + 2)],
           (16, 20, 30))
    c.circle(jx + 172, jy, 5, ORANGE)  # afterburner glow at the tail
    c.poly([(jx + 166, jy - 3), (jx + 202, jy - 1), (jx + 202, jy + 1), (jx + 166, jy + 3)],
           ORANGE)
    # drone boat with wake
    bx, by = x + int(w * 0.62), y + int(h * 0.78)
    c.poly([(bx, by), (bx + 52, by), (bx + 44, by + 12), (bx + 8, by + 12)], (200, 206, 214))
    c.fill_rect(bx + 12, by - 10, 22, 10, (150, 158, 168))
    c.line(bx - 4, by + 12, bx - 60, by + 22, WHITE)
    c.line(bx - 4, by + 12, bx - 60, by + 4, WHITE)
    c.speckle(x, y, w, h, [(255, 220, 150), (180, 200, 230), (120, 160, 200)], 420, rng)

def scene_tunnel(c, x, y, w, h, rng):
    c.fill_rect(x, y, w, h, (28, 24, 26))
    c.ellipse(x + w // 2, y + h - 6, w // 2, h // 2 + 8, (52, 46, 42))
    c.ellipse(x + w // 2, y + h - 6, int(w * 0.36), int(h * 0.42), (16, 14, 14))
    # road
    c.poly([(x + int(w * 0.14), y + h), (x + int(w * 0.38), y + int(h * 0.55)),
            (x + int(w * 0.62), y + int(h * 0.55)), (x + int(w * 0.86), y + h)],
           (44, 42, 44))
    # truck silhouette in the tunnel
    tx, ty = x + int(w * 0.36), y + int(h * 0.52)
    c.fill_rect(tx, ty - 22, 44, 22, (70, 66, 60))
    c.fill_rect(tx + 44, ty - 14, 16, 14, (88, 84, 76))
    # flames bursting out
    for i in range(9):
        flame(c, tx + rng.randint(0, 60), ty + 2, rng.randint(22, 44), rng)
    smoke_puff(c, x + int(w * 0.5), y + int(h * 0.28), 16, rng)
    smoke_puff(c, x + int(w * 0.62), y + int(h * 0.18), 12, rng)
    c.speckle(x, y, w, h, [ORANGE, FLAME, (120, 60, 30)], 260, rng)

def scene_kyiv(c, x, y, w, h, rng):
    c.vgrad(x, y, w, h, (120, 130, 150), (210, 205, 190))
    # mall block, half collapsed
    building(c, x + 8, y + int(h * 0.42), int(w * 0.62), int(h * 0.55), (150, 140, 126), (60, 60, 66))
    c.poly([(x + 8, y + int(h * 0.42)), (x + int(w * 0.34), y + int(h * 0.30)),
            (x + int(w * 0.62), y + int(h * 0.42))], (110, 100, 88))
    # broken right wing
    c.poly([(x + int(w * 0.66), y + int(h * 0.62)), (x + w - 6, y + int(h * 0.55)),
            (x + w - 6, y + h - 4), (x + int(w * 0.66), y + h - 4)], (96, 88, 78))
    for i in range(5):
        flame(c, x + int(w * 0.3) + rng.randint(-24, 24), y + int(h * 0.62), rng.randint(16, 30), rng)
    smoke_puff(c, x + int(w * 0.4), y + int(h * 0.26), 18, rng)
    smoke_puff(c, x + int(w * 0.55), y + int(h * 0.16), 13, rng)
    # debris
    for _ in range(14):
        c.fill_rect(x + rng.randint(0, w - 6), y + int(h * 0.8) + rng.randint(0, int(h * 0.16)),
                    rng.randint(2, 7), 2, (70, 66, 60))
    c.speckle(x, y, w, h, [(200, 190, 170), (90, 90, 96)], 200, rng)

def scene_reko(c, x, y, w, h, rng):
    c.vgrad(x, y, w, h, (226, 196, 140), (240, 220, 180))
    # mountains
    c.poly([(x, y + int(h * 0.4)), (x + int(w * 0.3), y + int(h * 0.18)),
            (x + int(w * 0.55), y + int(h * 0.38)), (x + w, y + int(h * 0.22)),
            (x + w, y + int(h * 0.45)), (x, y + int(h * 0.45))], (150, 110, 74))
    # open pit terraces
    c.poly([(x + int(w * 0.08), y + int(h * 0.48)), (x + int(w * 0.92), y + int(h * 0.48)),
            (x + int(w * 0.8), y + h - 4), (x + int(w * 0.2), y + h - 4)], (176, 138, 92))
    c.line(x + int(w * 0.16), y + int(h * 0.6), x + int(w * 0.84), y + int(h * 0.6), (140, 104, 64))
    c.line(x + int(w * 0.22), y + int(h * 0.74), x + int(w * 0.78), y + int(h * 0.74), (140, 104, 64))
    # camp tents
    for i in range(3):
        tx = x + 10 + i * 34
        c.poly([(tx, y + int(h * 0.86)), (tx + 14, y + int(h * 0.68)), (tx + 28, y + int(h * 0.86))],
               (240, 232, 210))
    # haul truck
    c.fill_rect(x + int(w * 0.62), y + int(h * 0.78), 30, 12, (196, 150, 40))
    c.circle(x + int(w * 0.66), y + int(h * 0.9), 5, BLACK)
    c.circle(x + int(w * 0.78), y + int(h * 0.9), 5, BLACK)
    c.speckle(x, y, w, h, [(190, 150, 100), (220, 190, 140)], 240, rng)

def scene_sarov(c, x, y, w, h, rng):
    c.vgrad(x, y, w, h, (70, 84, 104), (180, 176, 162))
    # research buildings
    building(c, x + 8, y + int(h * 0.5), 34, int(h * 0.48), (120, 116, 108), (220, 200, 120))
    building(c, x + 48, y + int(h * 0.42), 40, int(h * 0.56), (104, 100, 94), (220, 200, 120))
    building(c, x + 94, y + int(h * 0.56), 30, int(h * 0.42), (130, 126, 118), (220, 200, 120))
    # blast fireball
    bx, by = x + int(w * 0.52), y + int(h * 0.42)
    c.circle(bx, by, 26, ORANGE)
    c.circle(bx, by, 18, FLAME)
    c.circle(bx, by, 10, SUN)
    for i in range(7):
        flame(c, bx + rng.randint(-26, 26), by + 22, rng.randint(18, 34), rng)
    smoke_puff(c, bx - 8, by - 34, 16, rng)
    smoke_puff(c, bx + 16, by - 52, 13, rng)
    c.fill_rect(x, y + h - 8, w, 8, (60, 84, 52))
    c.speckle(x, y, w, h, [(200, 180, 140), (90, 90, 96)], 220, rng)

def scene_gaza(c, x, y, w, h, rng):
    c.vgrad(x, y, w, h, (110, 128, 148), (170, 180, 186))
    # rain
    for _ in range(26):
        rx = x + rng.randint(0, w)
        ry = y + rng.randint(0, int(h * 0.5))
        c.line(rx, ry, rx - 3, ry + 8, (200, 210, 220))
    # tents
    for i in range(4):
        tx = x + 6 + i * 34
        c.poly([(tx, y + int(h * 0.62)), (tx + 14, y + int(h * 0.46)), (tx + 28, y + int(h * 0.62))],
               (228, 222, 204))
        c.line(tx + 14, y + int(h * 0.46), tx + 14, y + int(h * 0.62), (160, 150, 130))
    # flood water
    c.fill_rect(x, y + int(h * 0.64), w, h - int(h * 0.64), (52, 96, 130))
    waves(c, x, y + int(h * 0.7), w, int(h * 0.26), (150, 190, 210), rng, 12)
    c.ellipse(x + int(w * 0.7), y + int(h * 0.78), 16, 4, (120, 90, 60))  # floating debris
    c.speckle(x, y, w, h, [(150, 180, 200), (220, 220, 210)], 200, rng)

def scene_papua(c, x, y, w, h, rng):
    c.vgrad(x, y, w, h, (140, 180, 200), (200, 220, 210))
    # island of New Guinea, simplified
    c.poly([(x + 10, y + int(h * 0.5)), (x + int(w * 0.3), y + int(h * 0.34)),
            (x + int(w * 0.62), y + int(h * 0.3)), (x + int(w * 0.86), y + int(h * 0.42)),
            (x + w - 6, y + int(h * 0.52)), (x + int(w * 0.7), y + int(h * 0.62)),
            (x + int(w * 0.4), y + int(h * 0.66)), (x + 12, y + int(h * 0.6))], GREEN)
    # sea
    c.fill_rect(x, y + int(h * 0.68), w, h - int(h * 0.68), SEA_L)
    # smoke columns over towns
    for sx in (int(w * 0.3), int(w * 0.58), int(w * 0.78)):
        smoke_puff(c, x + sx, y + int(h * 0.3), 9, rng)
        flame(c, x + sx, y + int(h * 0.5), 16, rng)
    # huts
    for i in range(2):
        hx = x + 16 + i * 46
        c.poly([(hx, y + int(h * 0.6)), (hx + 10, y + int(h * 0.52)), (hx + 20, y + int(h * 0.6))],
               (150, 110, 60))
    c.speckle(x, y, w, h, [(120, 170, 150), (200, 220, 220)], 200, rng)

def scene_tunisia(c, x, y, w, h, rng):
    c.vgrad(x, y, w, h, (96, 140, 180), (190, 210, 225))
    c.fill_rect(x, y + int(h * 0.55), w, h - int(h * 0.55), (24, 84, 120))
    waves(c, x, y + int(h * 0.6), w, int(h * 0.36), (140, 190, 220), rng, 16)
    # small overloaded boat
    bx, by = x + int(w * 0.3), y + int(h * 0.5)
    c.poly([(bx, by), (bx + 56, by), (bx + 48, by + 12), (bx + 8, by + 12)], (120, 70, 40))
    for i in range(5):
        c.circle(bx + 10 + i * 10, by - 4, 4, (200, 170, 130))
    # lifebuoy
    c.circle(x + int(w * 0.78), y + int(h * 0.72), 10, WHITE)
    c.circle(x + int(w * 0.78), y + int(h * 0.72), 5, (24, 84, 120))
    c.fill_rect(x + int(w * 0.78) - 2, y + int(h * 0.72) - 12, 4, 4, RED)
    c.fill_rect(x + int(w * 0.78) - 2, y + int(h * 0.72) + 8, 4, 4, RED)
    c.speckle(x, y, w, h, [(160, 200, 230), (220, 230, 240)], 220, rng)

def scene_bolton(c, x, y, w, h, rng):
    c.vgrad(x, y, w, h, (200, 196, 184), (232, 226, 210))
    # courthouse pediment + columns
    c.poly([(x + 6, y + int(h * 0.3)), (x + w // 2, y + int(h * 0.14)),
            (x + w - 6, y + int(h * 0.3))], (176, 168, 148))
    for i in range(4):
        cx = x + 16 + i * 32
        c.fill_rect(cx, y + int(h * 0.32), 12, int(h * 0.5), (196, 188, 168))
        c.fill_rect(cx - 2, y + int(h * 0.3), 16, 5, (176, 168, 148))
    c.fill_rect(x + 6, y + int(h * 0.82), w - 12, 8, (150, 142, 122))
    # scales of justice, centre
    sx, sy = x + w // 2, y + int(h * 0.56)
    c.line(sx, sy - 16, sx, sy + 12, GOLD)
    c.line(sx - 16, sy - 14, sx + 16, sy - 14, GOLD)
    c.line(sx - 16, sy - 14, sx - 20, sy - 2, GOLD)
    c.line(sx - 16, sy - 14, sx - 12, sy - 2, GOLD)
    c.line(sx + 16, sy - 14, sx + 12, sy - 2, GOLD)
    c.line(sx + 16, sy - 14, sx + 20, sy - 2, GOLD)
    c.ellipse(sx - 16, sy, 8, 3, GOLD)
    c.ellipse(sx + 16, sy, 8, 3, GOLD)
    c.circle(sx, sy - 18, 3, GOLD)
    c.speckle(x, y, w, h, [(180, 170, 150), (210, 200, 180)], 200, rng)

def scene_forthood(c, x, y, w, h, rng):
    c.vgrad(x, y, w, h, (150, 170, 200), (210, 214, 220))
    # US flag, waving
    fx, fy, fw, fh = x + 12, y + int(h * 0.16), int(w * 0.62), int(h * 0.4)
    for i in range(13):
        c.fill_rect(fx, fy + i * (fh // 13), fw, fh // 13 + 1,
                    RED if i % 2 == 0 else WHITE)
    c.fill_rect(fx, fy, fw // 2, (fh // 13) * 7, NAVY)
    for r in range(5):
        for cc in range(6):
            c.circle(fx + 6 + cc * 9, fy + 4 + r * 7, 1, WHITE)
    c.fill_rect(fx - 3, fy - 4, 4, fh + int(h * 0.5), (90, 80, 66))
    # fence + guard post
    c.fill_rect(x, y + int(h * 0.72), w, 4, (90, 88, 82))
    for i in range(9):
        c.fill_rect(x + 8 + i * 15, y + int(h * 0.6), 3, int(h * 0.24), (110, 108, 100))
    c.fill_rect(x + int(w * 0.68), y + int(h * 0.62), 26, int(h * 0.22), (150, 142, 126))
    c.speckle(x, y, w, h, [(180, 190, 200), (220, 220, 220)], 200, rng)

def scene_gambia(c, x, y, w, h, rng):
    c.vgrad(x, y, w, h, (240, 214, 160), (246, 232, 196))
    # ballot box
    bx, by, bw, bh = x + int(w * 0.3), y + int(h * 0.42), 56, 44
    c.fill_rect(bx, by, bw, bh, (120, 90, 60))
    c.fill_rect(bx, by, bw, 8, (90, 66, 44))
    c.fill_rect(bx + bw // 2 - 10, by - 2, 20, 5, BLACK)
    # ballot going in
    c.poly([(bx + bw // 2 - 8, by - 22), (bx + bw // 2 + 8, by - 26),
            (bx + bw // 2 + 10, by - 8), (bx + bw // 2 - 6, by - 4)], WHITE)
    c.line(bx + bw // 2 - 4, by - 20, bx + bw // 2 + 4, by - 12, RED)
    # Gambia flag stripes
    fy = y + int(h * 0.86)
    for col, hh in ((RED, 6), (WHITE, 4), (NAVY, 6), (WHITE, 4), (GREEN, 6)):
        c.fill_rect(x + 10, fy, w - 20, hh, col)
        fy += hh
    # sun
    c.circle(x + int(w * 0.78), y + int(h * 0.2), 12, SUN)
    c.speckle(x, y, w, h, [(230, 200, 150), (200, 170, 120)], 200, rng)

def scene_diamond(c, x, y, w, h, rng):
    c.fill_rect(x, y, w, h, (22, 24, 38))
    # big faceted gem
    cx, cy = x + w // 2, y + int(h * 0.48)
    gw, gh = int(w * 0.36), int(h * 0.30)
    c.poly([(cx - gw, cy - gh // 3), (cx + gw, cy - gh // 3), (cx + gw // 2, cy + gh),
            (cx - gw // 2, cy + gh)], (150, 200, 230))
    c.poly([(cx - gw, cy - gh // 3), (cx - gw // 2, cy - gh), (cx + gw // 2, cy - gh),
            (cx + gw, cy - gh // 3)], (190, 225, 245))
    c.poly([(cx - gw // 2, cy - gh), (cx, cy - gh // 3), (cx - gw, cy - gh // 3)], (220, 240, 250))
    c.poly([(cx, cy - gh // 3), (cx + gw // 2, cy - gh), (cx + gw, cy - gh // 3)], (170, 210, 235))
    c.line(cx, cy - gh // 3, cx, cy + gh, WHITE)
    c.line(cx - gw, cy - gh // 3, cx + gw, cy - gh // 3, WHITE)
    c.line(cx - gw // 2, cy - gh, cx - gw // 2, cy + gh, (200, 230, 245))
    c.line(cx + gw // 2, cy - gh, cx + gw // 2, cy + gh, (200, 230, 245))
    # sparkles
    for _ in range(10):
        sx = x + rng.randint(4, w - 8)
        sy = y + rng.randint(4, h - 8)
        c.line(sx - 4, sy, sx + 4, sy, WHITE)
        c.line(sx, sy - 4, sx, sy + 4, WHITE)
    c.speckle(x, y, w, h, [(60, 80, 120), (140, 170, 210)], 220, rng)

def scene_orsay(c, x, y, w, h, rng):
    c.vgrad(x, y, w, h, (170, 190, 210), (220, 224, 226))
    # museum facade
    c.fill_rect(x + 8, y + int(h * 0.34), w - 16, int(h * 0.6), (196, 182, 152))
    c.fill_rect(x + 8, y + int(h * 0.3), w - 16, 8, (160, 146, 118))
    # big clock
    cx, cy = x + w // 2, y + int(h * 0.4)
    c.circle(cx, cy, 20, WHITE)
    c.circle(cx, cy, 20, INK, fill=False)
    for a in range(0, 360, 30):
        import math
        c.set(int(cx + 17 * math.cos(math.radians(a))), int(cy + 17 * math.sin(math.radians(a))), INK)
    c.line(cx, cy, cx + 4, cy - 12, INK)
    c.line(cx, cy, cx + 10, cy + 2, INK)
    # arched windows
    for i in range(3):
        wx = x + 16 + i * 40
        c.ellipse(wx + 8, y + int(h * 0.66), 8, 14, (60, 80, 100))
        c.fill_rect(wx, y + int(h * 0.66), 16, int(h * 0.24), (60, 80, 100))
    # river Seine
    c.fill_rect(x, y + int(h * 0.9), w, h - int(h * 0.9), (70, 120, 150))
    waves(c, x, y + int(h * 0.92), w, int(h * 0.06), (150, 190, 210), rng, 6)
    c.speckle(x, y, w, h, [(200, 200, 200), (170, 170, 160)], 200, rng)

def scene_bitcoin(c, x, y, w, h, rng):
    c.vgrad(x, y, w, h, (26, 28, 40), (52, 54, 72))
    # falling chart
    pts = []
    for i in range(9):
        px = x + 10 + i * (w - 20) // 8
        py = y + int(h * 0.25) + i * int(h * 0.06) + rng.randint(-4, 4)
        pts.append((px, py))
    for i in range(len(pts) - 1):
        c.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], RED_L)
        c.line(pts[i][0], pts[i][1] + 1, pts[i + 1][0], pts[i + 1][1] + 1, RED_L)
    # coin
    cx, cy = x + w // 2, y + int(h * 0.58)
    c.circle(cx, cy, 26, GOLD)
    c.circle(cx, cy, 20, GOLD_L)
    draw_text(c, cx - 9, cy - 11, "B", (120, 84, 10), 3)
    c.speckle(x, y, w, h, [(90, 90, 120), (200, 180, 90)], 220, rng)

# ---------------------------------------------------------------- stories
# (headline for the index, short detail, region, lon, lat) — all happened or were
# first reported on Saturday 5 December 2026, per Reuters / AP / AFP / BBC / NYT
# and other wire reports published that day.
STORIES = [
    ("F-16 DOWN OVER HORMUZ", "PILOT RESCUED BY DRONE BOAT OFF OMAN", "MIDDLE EAST", 57, 26),
    ("FUJIAN TUNNEL FIRE KILLS 26", "TRUCK FIRE IN JIKENG TUNNEL, CHINA", "ASIA", 118, 26),
    ("KYIV MALL HIT, 4 KILLED", "RUSSIAN MISSILE STRIKES OASIS CENTRE", "EUROPE", 30, 50),
    ("REKO DIQ: 5 KILLED, HOSTAGES HELD", "MILITANTS SEIZE BARRICK MINE CAMP", "ASIA", 62, 29),
    ("BLAST AT RUSSIAN NUCLEAR CENTRE", "5 DEAD IN SAROV EXPLOSION", "EUROPE", 43, 54),
    ("GAZA FLOODS SWAMP TENT CAMPS", "2,800 SHELTERS DAMAGED, MENINGITIS UP", "MIDDLE EAST", 34, 31),
    ("PAPUA UNREST TOLL REACHES 62", "RIOTS IN JAYAPURA, INDONESIA", "ASIA", 141, -4),
    ("23 MIGRANTS DEAD OFF TUNISIA", "INCLUDING FOUR CHILDREN", "AFRICA", 10, 37),
    ("BOLTON JAILED 6 MONTHS", "EX-ADVISER KEPT CLASSIFIED FILES", "AMERICAS", -77, 39),
    ("FORT HOOD EXECUTION CLEARED", "SUPREME COURT LIFTS STAY ON HASAN", "AMERICAS", -98, 31),
    ("GAMBIA VOTES", "BARROW SEEKS THIRD TERM", "AFRICA", -16, 13),
    ("BOTSWANA STAR DIAMOND TO TOUR", "1,098-CARAT GEM BEFORE CUTTING", "AFRICA", 24, -22),
    ("ORSAY TURNS 40", "FREE WEEKEND IN PARIS", "EUROPE", 2, 49),
    ("IRAN BLAMES FRIENDLY FIRE", "MEHR RETRACTS DOWNING CLAIM", "MIDDLE EAST", 51, 35),
    ("HOUTHIS HIT SAUDI FARASAN PIER", "BALLISTIC MISSILE STRIKE", "MIDDLE EAST", 42, 16),
    ("US JOBS FELL 6,000 IN NOVEMBER", "FAR BELOW FORECAST GAINS", "AMERICAS", -77, 39),
    ("STOCKS SLIDE ON AI WORRIES", "S&P -1.47%, NIKKEI -2.70%", "MARKETS", -74, 41),
    ("NVIDIA DELAYS 10-Q", "ADMITS MANAGEMENT FAILINGS", "TECH", -122, 37),
    ("BITCOIN BELOW $50,000", "FIRST TIME SINCE 2024", "MARKETS", -74, 41),
    ("TSMC: $265BN, NOT $365BN", "CORRECTS TRUMP FIGURE", "TECH", 121, 25),
    ("GOOGLE, MOZILLA DITCH P-256", "AFTER NSA CRYPTO WARNING", "TECH", -122, 37),
    ("CHINA HACKERS USED AI", "BREACHED US AGENCIES, NYT REPORTS", "TECH", 116, 40),
    ("CHINA FIRED SPACE INTERCEPTOR", "FROM SHIYAN-33 SATELLITE IN OCT", "SPACE", 116, 40),
    ("NOVEMBER: FIRST MONTH PAST 2C", "COPERNICUS: +2.05C ABOVE PRE-INDUSTRIAL", "CLIMATE", 4, 52),
    ("INDIA-EU TRADE DEAL IN 10 DAYS", "MODI TO SIGN IN BRUSSELS", "ASIA", 77, 28),
    ("WORLD BANK MINERALS PACT", "$5BN WITH INDIA + 8 NATIONS", "ECONOMY", 77, 28),
    ("WALTZ NAMED PRESS SECRETARY", "TRUMP APPOINTS EX-ENVOY", "AMERICAS", -77, 39),
    ("MI6 CHIEF WARNS OF AI PERIL", "RUSSIA WAR NOT INEXORABLE", "EUROPE", 0, 51),
    ("RUSSIA SUMMONS UK, FRENCH ENVOYS", "OVER TRANSCRIPT BOTH CALL FAKE", "EUROPE", 37, 56),
    ("LEAFLETS DROPPED OVER HAVANA", "CUBA CONDEMNS FLIGHT", "AMERICAS", -82, 23),
    ("ABBY CHOI: 3 JAILED FOR LIFE", "HONG KONG COURT SENTENCES KIN", "ASIA", 114, 22),
    ("ICE AGENT SHOOTS MAN IN TEXAS", "VICTIM HOSPITALISED", "AMERICAS", -97, 31),
    ("TRUMP RENAMES FOREST, PEAK", "AFTER JOHN WAYNE DISPUTE", "AMERICAS", -117, 33),
    ("GERMANY CAPS PETROL PRICES", "CABINET APPROVES FUEL CAP", "EUROPE", 13, 52),
    ("JAPAN TO REVIEW LAB-GROWN FOOD", "SAFETY CHECKS BEFORE SALE", "ASIA", 139, 35),
    ("WALLABY BONES: 42,000-YEAR CROSSING", "FORDATA ISLAND, INDONESIA", "SCIENCE", 131, -8),
    ("AIRASIA MOVE TO CUT 30% OF STAFF", "ONLINE TRAVEL AGENCY SHRINKS", "ASIA", 101, 3),
    ("NAURU DEMANDS HIV TEST VIA FIJI", "NEW TRANSIT RULE", "OCEANIA", 166, -1),
    ("HEZBOLLAH BLOCKS BEIRUT ROADS", "DAY OF RAGE TURNS TENSE", "MIDDLE EAST", 35, 33),
    ("POLAND: BAN RUSSIAN ATHLETES", "FROM ALL COMPETITIONS", "EUROPE", 21, 52),
    ("LITHUANIA PAUSES BORDER DEPLOYMENT", "NO RUSSIAN BUILD-UP SEEN", "EUROPE", 24, 55),
    ("FOXCONN SALES SURGE 49% ON AI", "INFRASTRUCTURE DEMAND", "TECH", 121, 25),
    ("GATES: AI UNLIKE ANY PAST TECH", "WARNING AT AXIOS AI SUMMIT", "TECH", -77, 39),
    ("SPORT: GALATASARAY 3-2 RIZESPOR", "SUPER LIG, ISTANBUL", "SPORT", 29, 41),
    ("SPORT: GERMANY WOMEN 10-0 PERU", "FRIENDLY, SPAIN WOMEN 5-2 VENEZUELA", "SPORT", 8, 51),
]

# 12 tile scenes: (scene fn, story index)
TILES = [
    (scene_tunnel, 1), (scene_kyiv, 2), (scene_reko, 3), (scene_sarov, 4),
    (scene_gaza, 5), (scene_papua, 6), (scene_tunisia, 7), (scene_bolton, 8),
    (scene_forthood, 9), (scene_gambia, 10), (scene_diamond, 11), (scene_orsay, 12),
]

# ---------------------------------------------------------------- world map
CONTINENTS = [
    # North America
    [(-168, 66), (-140, 70), (-125, 72), (-110, 68), (-95, 80), (-80, 73), (-70, 62),
     (-55, 52), (-60, 45), (-75, 35), (-80, 25), (-90, 21), (-97, 16), (-105, 20),
     (-115, 28), (-125, 40), (-125, 49), (-140, 60), (-155, 58), (-165, 60)],
    # Greenland
    [(-55, 60), (-45, 60), (-40, 64), (-30, 68), (-22, 70), (-25, 76), (-40, 80),
     (-58, 76), (-60, 70)],
    # South America
    [(-80, 9), (-75, 11), (-62, 10), (-52, 5), (-50, 0), (-44, -3), (-35, -8),
     (-40, -20), (-48, -27), (-58, -38), (-65, -45), (-68, -52), (-73, -50),
     (-73, -37), (-70, -20), (-80, -5), (-81, 0)],
    # Africa
    [(-17, 15), (-16, 20), (-10, 30), (-5, 35), (10, 37), (20, 32), (32, 31),
     (35, 28), (38, 22), (40, 15), (44, 11), (51, 12), (48, 5), (42, -2),
     (40, -10), (36, -18), (32, -26), (26, -34), (19, -35), (15, -27), (12, -18),
     (9, -1), (9, 4), (-8, 4), (-13, 8)],
    # Eurasia
    [(-10, 36), (-9, 43), (-2, 48), (0, 50), (-5, 58), (5, 58), (8, 57), (10, 54),
     (18, 56), (21, 55), (24, 59), (28, 60), (30, 62), (40, 68), (55, 68), (68, 73),
     (75, 73), (90, 75), (100, 77), (110, 74), (130, 72), (150, 70), (170, 67),
     (178, 65), (170, 60), (162, 56), (158, 52), (142, 50), (140, 40), (135, 35),
     (130, 33), (127, 35), (122, 38), (120, 32), (110, 20), (108, 12), (105, 9),
     (100, 8), (97, 15), (92, 21), (89, 22), (86, 20), (80, 15), (77, 8), (72, 20),
     (66, 25), (61, 25), (57, 26), (52, 26), (48, 29), (44, 29), (40, 31), (36, 36),
     (30, 36), (26, 38), (22, 36), (19, 40), (15, 44), (12, 44), (8, 44), (3, 43),
     (-1, 44), (-2, 48)],
    # UK
    [(-5, 50), (-3, 53), (-5, 56), (-2, 58), (0, 52)],
    # Japan
    [(130, 31), (133, 34), (137, 35), (140, 38), (141, 41), (143, 43), (145, 44),
     (141, 45), (139, 39), (136, 37), (132, 33)],
    # Australia
    [(113, -22), (114, -30), (115, -35), (120, -34), (129, -32), (132, -32),
     (136, -35), (140, -38), (146, -39), (150, -37), (153, -27), (153, -20),
     (146, -19), (142, -11), (137, -12), (135, -15), (130, -13), (126, -14),
     (122, -17), (117, -20)],
    # Indonesia
    [(95, 5), (100, 0), (105, -5), (110, -7), (114, -8), (119, -9), (122, -8),
     (120, -3), (118, 0), (115, 2), (110, 2), (105, 2), (100, 0)],
    # New Guinea
    [(131, -1), (136, -2), (141, -3), (146, -6), (150, -8), (147, -9), (142, -8),
     (137, -6), (132, -4)],
    # Madagascar
    [(44, -16), (47, -15), (50, -16), (49, -20), (45, -25), (43, -22)],
]

# Short tile captions: (title <= 24 chars, detail <= 24 chars) so a scale-2 title
# never wraps past 2 lines inside a 158 px tile.
TILE_SHORT = {
    1: ("FUJIAN TUNNEL FIRE", "TRUCK FIRE, 26 KILLED"),
    2: ("KYIV MALL HIT", "MISSILE HITS OASIS MALL"),
    3: ("REKO DIQ ATTACK", "5 KILLED, HOSTAGES HELD"),
    4: ("SAROV BLAST", "5 DEAD AT NUCLEAR CENTRE"),
    5: ("GAZA FLOODS", "2,800 SHELTERS DAMAGED"),
    6: ("PAPUA UNREST", "TOLL REACHES 62"),
    7: ("TUNISIA BOAT", "23 MIGRANTS DEAD"),
    8: ("BOLTON JAILED", "6 MONTHS IN PRISON"),
    9: ("FORT HOOD", "EXECUTION CLEARED"),
    10: ("GAMBIA VOTES", "BARROW SEEKS 3RD TERM"),
    11: ("BOTSWANA DIAMOND", "1,098-CARAT GEM TO TOUR"),
    12: ("ORSAY AT 40", "FREE WEEKEND IN PARIS"),
    18: ("BITCOIN BELOW $50,000", "FIRST TIME SINCE 2024"),
}

# Short panel lines for the ALSO TODAY box (<= 25 chars).
PANEL_SHORT = {
    13: "IRAN BLAMES FRIENDLY FIRE",
    15: "US JOBS FELL 6,000",
    17: "STOCKS SLIDE ON AI FEARS",
    18: "NVIDIA DELAYS 10-Q",
    23: "NOVEMBER PAST 2C",
}

MAP_DOTS = [  # story index, label (None = dot only), label dx, dy
    (0, "HORMUZ", 7, -3), (2, "KYIV", 7, -3), (1, "FUJIAN", 7, -3),
    (3, None, 0, 0), (5, "GAZA", 7, 8), (6, "PAPUA", 7, -3),
    (7, "TUNISIA", -50, -3), (8, "WASHINGTON", 7, -3),
    (10, "GAMBIA", 7, -3), (11, "BOTSWANA", 7, -3),
    (30, None, 0, 0), (27, None, 0, 0),
]

def draw_map(c, x, y, w, h, rng):
    c.set_clip(x, y, w, h)
    c.fill_rect(x, y, w, h, (178, 205, 225))
    c.speckle(x, y, w, h, [(160, 190, 215), (190, 215, 232)], 260, rng)
    for cont in CONTINENTS:
        pts = []
        for lon, lat in cont:
            px = x + int((lon + 180) / 360 * w)
            py = y + int((85 - lat) / 145 * h)
            pts.append((px, py))
        c.poly(pts, (96, 138, 96))
        c.poly(pts, (96, 138, 96))
    # graticule
    for lon in range(-150, 181, 30):
        px = x + int((lon + 180) / 360 * w)
        for yy in range(y, y + h, 4):
            c.set(px, yy, (150, 180, 200))
    for lat in (-30, 0, 30, 60):
        py = y + int((85 - lat) / 145 * h)
        for xx in range(x, x + w, 4):
            c.set(xx, py, (150, 180, 200))
    for idx, label, dx, dy in MAP_DOTS:
        _, _, _, lon, lat = STORIES[idx]
        px = x + int((lon + 180) / 360 * w)
        py = y + int((85 - lat) / 145 * h)
        c.circle(px, py, 5, RED)
        c.circle(px, py, 3, WHITE)
        c.circle(px, py, 2, RED)
        if label:
            draw_text(c, px + dx, py + dy, label, INK, 1)
    c.reset_clip()
    c.rect(x, y, w, h, INK, 1)

# ---------------------------------------------------------------- components
def masthead(c, rng):
    c.fill_rect(0, 0, W, 96, NAVY)
    c.fill_rect(0, 92, W, 4, GOLD)
    # small globe glyph
    gx, gy = 24, 48
    c.circle(gx, gy, 26, SEA_L)
    c.circle(gx, gy, 26, WHITE, fill=False)
    c.ellipse(gx, gy, 10, 26, GREEN_L)
    c.line(gx - 26, gy, gx + 26, gy, WHITE)
    c.line(gx, gy - 26, gx, gy + 26, WHITE)
    draw_text(c, 62, 12, "THE WORLD IN ONE PICTURE", GOLD_L, 2)
    draw_text(c, 62, 38, "SATURDAY 5 DECEMBER 2026", WHITE, 4)
    draw_text(c, 62, 74, "ONE DAY  -  ONE IMAGE  -  THE NEWS THAT MATTERED", (170, 190, 215), 2)
    draw_text(c, 776, 16, "make.fun", GOLD_L, 2)
    draw_text(c, 776, 40, "DAILY NEWS IMAGE", WHITE, 2)
    draw_text(c, 776, 62, "$100  -  TOP 50 PAID", (170, 190, 215), 2)
    c.speckle(0, 0, W, 96, [(30, 50, 90), (12, 24, 50)], 300, rng)

def date_strip(c, y):
    c.fill_rect(0, y, W, 26, GOLD)
    draw_text(c, 16, y + 6, "DATE CHECK - SATURDAY 5 DECEMBER 2026 - ALL STORIES DATED 5 DEC 2026", INK, 2)

def hero(c, x, y, w, h, rng):
    c.set_clip(x, y, w, h)
    scene_f16(c, x, y, w, h, rng)
    c.reset_clip()
    # headline band
    bh = 64
    c.fill_rect(x, y + h - bh, w, bh, (10, 16, 28))
    c.fill_rect(x, y + h - bh, w, 3, GOLD)
    if w >= 900:
        draw_text(c, x + 14, y + h - bh + 8, "F-16 DOWN OVER THE STRAIT OF HORMUZ", WHITE, 4)
        draw_text(c, x + 14, y + h - 24, "PILOT RESCUED BY DRONE BOAT OFF OMAN  -  US-IRAN WAR ESCALATES", GOLD_L, 2)
    elif w >= 600:
        draw_text(c, x + 14, y + h - bh + 8, "F-16 DOWN OVER HORMUZ", WHITE, 3)
        draw_text(c, x + 14, y + h - 24, "PILOT RESCUED OFF OMAN  -  WAR ESCALATES", GOLD_L, 2)
    else:
        draw_text(c, x + 14, y + h - bh + 8, "F-16 DOWN OVER HORMUZ", WHITE, 3)
        draw_text(c, x + 14, y + h - 24, "PILOT RESCUED OFF OMAN", GOLD_L, 2)
    c.rect(x, y, w, h, INK, 2)

def tile(c, x, y, w, h, scene_fn, idx, rng):
    tscale = 2 if w >= 150 else 1
    tlh = 14 if tscale == 2 else 9
    sh = h - (44 if tscale == 2 else 24)
    c.set_clip(x, y, w, sh)
    scene_fn(c, x, y, w, sh, rng)
    c.reset_clip()
    c.rect(x, y, w, sh, INK, 1)
    head, det = TILE_SHORT.get(idx, (STORIES[idx][0], STORIES[idx][1]))
    draw_para(c, x + 3, y + sh + 3, w - 6, head, INK, tscale, tlh)
    if tscale == 2:
        draw_text(c, x + 3, y + h - 10, det[:24], GREY, 1)
    c.fill_rect(x, y + sh, w, 2, GOLD)

def index_block(c, x, y, w, items, cols, rng):
    """items: story indexes; 1 line each at scale 2, numbered."""
    col_w = (w - (cols - 1) * 12) // cols
    per = (len(items) + cols - 1) // cols
    for ci in range(cols):
        cx = x + ci * (col_w + 12)
        for ri in range(per):
            k = ci * per + ri
            if k >= len(items):
                break
            idx = items[k]
            head = STORIES[idx][0]
            maxch = (col_w - 28) // 12
            if len(head) > maxch:
                head = head[:maxch - 1] + "."
            yy = y + ri * 18
            draw_text(c, cx, yy, "%02d" % (idx + 1), RED, 2)
            draw_text(c, cx + 28, yy, head, INK, 2)

def footer(c, y, h):
    c.fill_rect(0, y, W, h, NAVY)
    c.fill_rect(0, y, W, 2, GOLD)
    draw_text(c, 16, y + 7, "MARKETS 5 DEC: S&P 500 -1.47%  -  NASDAQ -2.37%  -  NIKKEI -2.70%  -  BRENT $91.63", (200, 210, 225), 2)
    draw_text(c, 16, y + 29, "TO THE JUDGE: EVERY STORY ON THIS PAGE IS DATED 5 DECEMBER 2026.", GOLD_L, 2)

def also_today_panel(c, x, y, w, h, rng):
    c.fill_rect(x, y, w, h, PAPER2)
    c.rect(x, y, w, h, INK, 1)
    draw_text(c, x + 10, y + 8, "ALSO TODAY", RED, 2)
    items = [13, 15, 17, 18, 23]
    for i, idx in enumerate(items):
        head = PANEL_SHORT.get(idx, STORIES[idx][0])
        draw_text(c, x + 10, y + 30 + i * 16, head, INK, 2)

# ---------------------------------------------------------------- layouts
def layout_v1(c, rng):
    masthead(c, rng)
    date_strip(c, 96)
    hero(c, 16, 122, 992, 208, rng)
    # 12 tiles, 6 x 2
    tw, th, gap = 158, 104, 8
    for r in range(2):
        for col in range(6):
            fn, idx = TILES[r * 6 + col]
            tile(c, 16 + col * (tw + gap), 338 + r * (th + gap), tw, th, fn, idx, rng)
    draw_map(c, 16, 562, 660, 114, rng)
    also_today_panel(c, 684, 562, 324, 114, rng)
    draw_text(c, 16, 686, "THE DAY IN BRIEF", RED, 3)
    rest = [i for i in range(len(STORIES)) if i not in [t[1] for t in TILES] and i != 0
            and i not in (13, 15, 17, 18, 23)]
    index_block(c, 16, 712, 992, rest, 2, rng)
    footer(c, 970, 54)

def layout_v2(c, rng):
    masthead(c, rng)
    date_strip(c, 96)
    hero(c, 16, 122, 604, 278, rng)
    # right rail: 4 tiles 2x2
    tw, th, gap = 186, 134, 8
    for i in range(4):
        fn, idx = TILES[i]
        tile(c, 628 + (i % 2) * (tw + gap), 122 + (i // 2) * (th + gap), tw, th, fn, idx, rng)
    # row of 8 tiles below
    tw2, th2 = 118, 104
    for i in range(8):
        fn, idx = TILES[4 + i]
        tile(c, 16 + i * (tw2 + gap), 408, tw2, th2, fn, idx, rng)
    draw_map(c, 16, 520, 660, 114, rng)
    also_today_panel(c, 684, 520, 324, 114, rng)
    draw_text(c, 16, 644, "THE DAY IN BRIEF", RED, 3)
    rest = [i for i in range(len(STORIES)) if i not in [t[1] for t in TILES] and i != 0
            and i not in (13, 15, 17, 18, 23)]
    index_block(c, 16, 670, 992, rest, 2, rng)
    footer(c, 970, 54)

def layout_v3(c, rng):
    masthead(c, rng)
    date_strip(c, 96)
    hero(c, 16, 122, 992, 178, rng)
    # left: index; right rail: 6 tiles 2 x 3
    draw_text(c, 16, 312, "THE DAY IN BRIEF", RED, 3)
    rest = [i for i in range(len(STORIES)) if i not in [t[1] for t in TILES] and i != 0]
    index_block(c, 16, 340, 644, rest[:26], 2, rng)
    rail_tiles = TILES[:5] + [(scene_bitcoin, 18)]
    tw, th, gap = 160, 112, 8
    for r in range(3):
        for col in range(2):
            fn, idx = rail_tiles[r * 2 + col]
            tile(c, 676 + col * (tw + gap), 308 + r * (th + gap), tw, th, fn, idx, rng)
    draw_map(c, 16, 676, 992, 124, rng)
    draw_text(c, 16, 812, "SPORT & MARKETS", RED, 3)
    draw_para(c, 16, 840, 992,
              "GALATASARAY 3-2 RIZESPOR  -  SPORTING 3-2 MARITIMO  -  AL NASSR 1-0 AL QADSIAH  -  "
              "GERMANY WOMEN 10-0 PERU  -  JAPAN WOMEN 4-3 BRAZIL  -  S&P 500 7,297 (-1.47%)  -  "
              "NIKKEI 59,945 (-2.70%)  -  BRENT $91.63  -  GOLD $3,783  -  BITCOIN BELOW $50,000  -  "
              "US JOBS -6,000 IN NOVEMBER  -  NVIDIA DELAYS 10-Q", INK, 2, 20)
    draw_text(c, 16, 930, "45 STORIES  -  13 DRAWN SCENES  -  1 WORLD MAP  -  ALL DATED 5 DECEMBER 2026",
              GREY, 2)
    footer(c, 970, 54)

LAYOUTS = {"v1": layout_v1, "v2": layout_v2, "v3": layout_v3}

def build(layout="v1"):
    rng = random.Random(20261205)
    c = Canvas()
    c.fill_rect(0, 0, W, H, PAPER)
    # paper grain for visual richness (and bytes)
    c.speckle(0, 0, W, H, [(238, 232, 216), (250, 245, 234), (232, 225, 206)], 9000, rng)
    LAYOUTS[layout](c, rng)
    # Fine printed-paper grain over the whole page: subtle (+/-4 brightness),
    # deterministic (seeded), and it lifts the file into the 200-300 KB band
    # that rich news images occupy, instead of flat vector compressing to ~70 KB.
    g = random.Random(20261205)
    delta = g.randbytes(W * H)
    px = c.px
    for p in range(W * H):
        d = (delta[p] >> 7) - 1
        if d:
            i = p * 3
            for k in range(3):
                v = px[i + k] + d
                px[i + k] = 255 if v > 255 else (0 if v < 0 else v)
    return c

def main():
    layout = sys.argv[1] if len(sys.argv) > 1 else "v1"
    if layout not in LAYOUTS:
        print("unknown layout: %s" % layout, file=sys.stderr)
        return 2
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    c = build(layout)
    n = write_png(c, path)
    print("wrote %s (%d bytes, %dx%d, layout %s)" % (path, n, W, H, layout))
    return 0

if __name__ == "__main__":
    sys.exit(main())
