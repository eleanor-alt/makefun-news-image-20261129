#!/usr/bin/env python3
"""Render the 29 November 2026 world-news image (1024x1024 PNG).

Pure Python standard library, deterministic, no network at runtime.
Writes entry.png next to this file.

Design: a newspaper front page on warm paper.
  - navy masthead with the date in large type
  - one lead story (Spain's snap election) with a ballot-box drawing
  - a 3x3 grid of the day's other stories, each with a small pictogram
  - a footer naming the sources

Text is drawn with a hand-built 5x7 bitmap font (defined below).
"""

import struct
import zlib
from pathlib import Path

W, H = 1024, 1024

# ---------------------------------------------------------------- palette ---
PAPER = (246, 241, 231)
INK = (18, 38, 62)          # dark navy, main text
NAVY = (18, 38, 62)
NAVY_SOFT = (38, 62, 92)
RED = (198, 48, 48)
GOLD = (201, 141, 38)
WHITE = (255, 255, 255)
CARD = (255, 255, 255)
MUTED = (96, 104, 116)
LIGHT_LINE = (203, 196, 180)
ORANGE = (214, 110, 44)
TEAL = (23, 128, 122)
GREEN = (46, 125, 62)
PURPLE = (104, 74, 160)
STEEL = (70, 102, 140)
BROWN = (146, 94, 44)

# ------------------------------------------------------------- 5x7 font ----
# Each glyph: 7 rows of 5 bits, '#' = on. Only plain ASCII is used.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01111", "10000", "10000", "10111", "10001", "10001", "01110"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "11001", "10101", "10011", "10011", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    'a': ("00000", "00000", "01111", "00001", "01111", "10001", "01111"),
    'b': ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    'c': ("00000", "00000", "01111", "10000", "10000", "10000", "01111"),
    'd': ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    'e': ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    'f': ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    'g': ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    'h': ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    'i': ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    'j': ("00010", "00000", "00110", "00010", "00010", "00010", "01100"),
    'k': ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    'l': ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    'm': ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    'n': ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    'o': ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    'p': ("00000", "11110", "10001", "10001", "11110", "10000", "10000"),
    'q': ("00000", "01111", "10001", "10001", "01111", "00001", "00001"),
    'r': ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    's': ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    't': ("01000", "01000", "11110", "01000", "01000", "01000", "00110"),
    'u': ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    'v': ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    'w': ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    'x': ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    'y': ("00000", "10001", "10001", "10001", "01111", "00001", "01110"),
    'z': ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    '0': ("01110", "10011", "10101", "11001", "10001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    '3': ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00010", "00100", "00100", "00100"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "00000", "01100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "01100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    '-': ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '/': ("00001", "00001", "00010", "00100", "01000", "10000", "10000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '&': ("01100", "10010", "10010", "01000", "10101", "10010", "01101"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '*': ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    '_': ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    '[': ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    ']': ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    '<': ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    '>': ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    '@': ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    '·': ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
    '|': ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
}

# --------------------------------------------------------------- canvas ----
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, color)

    def hline(self, x, y, w, color, t=1):
        self.rect(x, y, w, t, color)

    def vline(self, x, y, h, color, t=1):
        self.rect(x, y, t, h, color)

    def circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, color)

    def ring(self, cx, cy, r, color, t=2):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if (r - t) ** 2 <= d2 <= r * r:
                    self.set(xx, yy, color)

    def triangle(self, pts, color):
        # pts: three (x, y) corners; scanline fill
        (x0, y0), (x1, y1), (x2, y2) = pts
        ymin, ymax = min(y0, y1, y2), max(y0, y1, y2)
        for yy in range(ymin, ymax + 1):
            xs = []
            for (ax, ay), (bx, by) in (((x0, y0), (x1, y1)),
                                       ((x1, y1), (x2, y2)),
                                       ((x2, y2), (x0, y0))):
                if ay == by:
                    continue
                if min(ay, by) <= yy < max(ay, by):
                    xs.append(ax + (yy - ay) * (bx - ax) / (by - ay))
            if len(xs) >= 2:
                for xx in range(int(min(xs)), int(max(xs)) + 1):
                    self.set(xx, yy, color)

    def line(self, x0, y0, x1, y1, color, t=1):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(steps + 1):
            x = round(x0 + (x1 - x0) * i / steps)
            y = round(y0 + (y1 - y0) * i / steps)
            self.rect(x - t // 2, y - t // 2, t, t, color)


# ----------------------------------------------------------------- text ----
def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cv, x, y, s, color, scale=2):
    """Draw string s with its top-left at (x, y). Returns width used."""
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT['?'])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == '1':
                    cv.rect(cx + col * scale, y + row * scale, scale, scale, color)
        cx += 6 * scale
    return cx - x - scale


def draw_text_centered(cv, cx, y, s, color, scale=2):
    w = text_width(s, scale)
    draw_text(cv, cx - w // 2, y, s, color, scale)


def wrap_text(s, max_width, scale):
    """Greedy word wrap; returns list of lines that fit max_width px."""
    max_chars = max(1, (max_width + scale) // (6 * scale))
    lines = []
    for para in s.split('\n'):
        words = para.split(' ')
        cur = ''
        for word in words:
            trial = word if not cur else cur + ' ' + word
            if len(trial) <= max_chars:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


def draw_wrapped(cv, x, y, s, color, scale, max_width, leading=None):
    lines = wrap_text(s, max_width, scale)
    lh = 7 * scale + (leading if leading is not None else scale)
    for i, line in enumerate(lines):
        draw_text(cv, x, y + i * lh, line, color, scale)
    return len(lines) * lh


# ------------------------------------------------------------------ png -----
def _chunk(kind, data):
    out = struct.pack('>I', len(data)) + kind + data
    out += struct.pack('>I', zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def save_png(cv, path):
    sig = b'\x89PNG\r\n\x1a\n'
    ihdr = struct.pack('>IIBBBBB', cv.w, cv.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    data = sig + _chunk(b'IHDR', ihdr) + _chunk(b'IDAT', zlib.compress(bytes(raw), 9))
    data += _chunk(b'IEND', b'')
    Path(path).write_bytes(data)
    return len(data)

# ------------------------------------------------------------ pictograms ----
# Each draws a small symbol inside a 44x44 box at (x, y), in `color`.

def icon_shield(cv, x, y, color):
    pts = [(x + 22, y + 3), (x + 40, y + 9), (x + 40, y + 24),
           (x + 22, y + 41), (x + 4, y + 24), (x + 4, y + 9)]
    # filled shield via two triangles + rect
    cv.triangle([pts[0], pts[1], pts[5]], color)
    cv.rect(x + 4, y + 9, 36, 15, color)
    cv.triangle([pts[3], pts[2], pts[4]], color)
    cv.line(x + 15, y + 21, x + 20, y + 27, WHITE, 3)
    cv.line(x + 20, y + 27, x + 30, y + 14, WHITE, 3)


def icon_drone(cv, x, y, color):
    cv.rect(x + 18, y + 18, 8, 8, color)
    for cx, cy in ((x + 7, y + 7), (x + 37, y + 7), (x + 7, y + 37), (x + 37, y + 37)):
        cv.ring(cx, cy, 5, color, 2)
        cv.line(cx, cy, x + 22, y + 22, color, 2)


def icon_tanker(cv, x, y, color):
    cv.rect(x + 6, y + 8, 10, 8, color)
    cv.rect(x + 18, y + 8, 10, 8, color)
    cv.rect(x + 30, y + 8, 8, 8, color)
    cv.rect(x + 4, y + 18, 36, 10, color)
    cv.triangle([(x + 40, y + 18), (x + 40, y + 28), (x + 30, y + 28)], color)
    cv.line(x + 2, y + 34, x + 14, y + 34, color, 2)
    cv.line(x + 18, y + 38, x + 30, y + 38, color, 2)
    cv.line(x + 32, y + 34, x + 42, y + 34, color, 2)


def icon_talks(cv, x, y, color):
    cv.rect(x + 4, y + 6, 22, 13, color)
    cv.triangle([(x + 8, y + 19), (x + 14, y + 19), (x + 8, y + 25)], color)
    cv.rect(x + 18, y + 24, 22, 13, color)
    cv.triangle([(x + 30, y + 37), (x + 36, y + 37), (x + 36, y + 31)], color)
    cv.rect(x + 9, y + 11, 4, 3, WHITE)
    cv.rect(x + 16, y + 11, 4, 3, WHITE)
    cv.rect(x + 23, y + 29, 4, 3, WHITE)
    cv.rect(x + 30, y + 29, 4, 3, WHITE)


def icon_flood(cv, x, y, color):
    cv.triangle([(x + 6, y + 16), (x + 22, y + 4), (x + 38, y + 16)], color)
    cv.rect(x + 10, y + 16, 24, 10, color)
    cv.rect(x + 19, y + 19, 6, 7, WHITE)
    for yy in (y + 31, y + 36):
        cv.line(x + 4, yy, x + 12, yy, color, 2)
        cv.line(x + 12, yy, x + 18, yy - 3, color, 2)
        cv.line(x + 18, yy - 3, x + 24, yy, color, 2)
        cv.line(x + 24, yy, x + 32, yy, color, 2)
        cv.line(x + 32, yy, x + 38, yy - 3, color, 2)
        cv.line(x + 38, yy - 3, x + 40, yy, color, 2)


def icon_cross(cv, x, y, color):
    cv.ring(x + 22, y + 22, 17, color, 3)
    cv.rect(x + 19, y + 11, 6, 22, color)
    cv.rect(x + 11, y + 19, 22, 6, color)


def icon_syringe(cv, x, y, color):
    cv.rect(x + 19, y + 4, 6, 6, color)
    cv.rect(x + 16, y + 10, 12, 18, color)
    cv.rect(x + 19, y + 28, 6, 4, color)
    cv.line(x + 22, y + 32, x + 22, y + 41, color, 2)
    cv.rect(x + 18, y + 14, 3, 2, WHITE)
    cv.rect(x + 18, y + 19, 3, 2, WHITE)
    cv.rect(x + 18, y + 24, 3, 2, WHITE)


def icon_bag(cv, x, y, color):
    cv.triangle([(x + 9, y + 15), (x + 35, y + 15), (x + 39, y + 41)], color)
    cv.rect(x + 9, y + 15, 26, 26, color)
    cv.triangle([(x + 9, y + 15), (x + 5, y + 41), (x + 9, y + 41)], color)
    cv.line(x + 15, y + 15, x + 15, y + 7, color, 3)
    cv.line(x + 15, y + 7, x + 29, y + 7, color, 3)
    cv.line(x + 29, y + 15, x + 29, y + 7, color, 3)
    draw_text(cv, x + 17, y + 24, "$", WHITE, 2)


def icon_rocket(cv, x, y, color):
    cv.triangle([(x + 22, y + 3), (x + 30, y + 26), (x + 14, y + 26)], color)
    cv.circle(x + 22, y + 17, 4, WHITE)
    cv.triangle([(x + 14, y + 22), (x + 14, y + 32), (x + 8, y + 32)], color)
    cv.triangle([(x + 30, y + 22), (x + 30, y + 32), (x + 36, y + 32)], color)
    cv.triangle([(x + 18, y + 27), (x + 26, y + 27), (x + 22, y + 41)], ORANGE)


ICONS = {
    'shield': icon_shield, 'drone': icon_drone, 'tanker': icon_tanker,
    'talks': icon_talks, 'flood': icon_flood, 'cross': icon_cross,
    'syringe': icon_syringe, 'bag': icon_bag, 'rocket': icon_rocket,
}


# ------------------------------------------------------------- ballot box ----
def draw_ballot_box(cv, x, y):
    # Spanish flag on a pole, left of the box
    cv.line(x, y + 10, x, y + 150, INK, 3)
    cv.rect(x + 3, y + 10, 58, 13, RED)
    cv.rect(x + 3, y + 23, 58, 13, GOLD)
    cv.rect(x + 3, y + 36, 58, 13, RED)
    # ballot paper sticking out of the slot
    cv.rect(x + 108, y + 8, 52, 46, WHITE)
    cv.rect(x + 108, y + 8, 52, 46, INK)
    cv.line(x + 118, y + 30, x + 126, y + 40, RED, 4)
    cv.line(x + 126, y + 40, x + 146, y + 16, RED, 4)
    # box
    cv.rect(x + 82, y + 52, 110, 12, RED)
    cv.rect(x + 76, y + 64, 122, 96, NAVY)
    cv.rect(x + 76, y + 64, 122, 96, INK)
    cv.rect(x + 122, y + 52, 30, 6, PAPER)
    # flag stripes on the box front
    cv.rect(x + 76, y + 96, 122, 12, RED)
    cv.rect(x + 76, y + 108, 122, 12, GOLD)
    cv.rect(x + 76, y + 120, 122, 12, RED)


# ------------------------------------------------------------------ page -----
STORIES = [
    # tag, accent, icon, headline, body
    ("MIDDLE EAST", ORANGE, 'shield',
     "PAKISTAN SENDS TROOPS",
     "To defend Saudi Arabia after Houthi attacks on Jeddah and gas sites."),
    ("UKRAINE WAR", STEEL, 'drone',
     "DRONE NIGHT OVER UKRAINE",
     "Russia says it downed 1,000+ drones; 10+ killed in strikes."),
    ("MIDDLE EAST", ORANGE, 'tanker',
     "MINES IN THE STRAIT",
     "Iran says tankers hit mines in Hormuz amid a US blockade."),
    ("ISRAEL", TEAL, 'talks',
     "UNITY TALKS COLLAPSE",
     "Eisenkot rejects Netanyahu's offer of a rotating premiership."),
    ("CLIMATE", GREEN, 'flood',
     "EL NINO FLOODS KILL 34",
     "El Nino rains flood Ecuador and Peru; 34 dead in Ecuador."),
    ("HEALTH", PURPLE, 'cross',
     "MEASLES DEATHS AT RECORD LOW",
     "WHO says measles deaths worldwide have fallen to a historic low."),
    ("HEALTH", PURPLE, 'syringe',
     "AFRICA'S FIRST EBOLA TRIAL",
     "Uganda starts Africa's first mRNA Ebola vaccine trial."),
    ("ECONOMY", GOLD, 'bag',
     "RECORD BLACK FRIDAY",
     "US Black Friday online sales hit record $13.1bn (Adobe)."),
    ("SPACE", NAVY_SOFT, 'rocket',
     "SHENZHOU-23 HEADS HOME",
     "Shenzhou-23 undocks, carrying a Pakistani astronaut home."),
]


def draw_card(cv, x, y, w, h, tag, accent, icon, headline, body):
    cv.rect(x, y, w, h, CARD)
    cv.hline(x, y, w, accent, 6)
    # border
    cv.hline(x, y + h - 1, w, LIGHT_LINE, 2)
    cv.vline(x, y, h, LIGHT_LINE, 2)
    cv.vline(x + w - 2, y, h, LIGHT_LINE, 2)
    cv.hline(x, y, w, LIGHT_LINE, 2)
    cv.hline(x, y, w, accent, 6)
    ICONS[icon](cv, x + 14, y + 16, accent)
    draw_text(cv, x + 70, y + 24, tag, accent, 2)
    draw_wrapped(cv, x + 14, y + 70, headline, INK, 3, w - 28, leading=4)
    draw_wrapped(cv, x + 14, y + 122, body, NAVY_SOFT, 2, w - 28, leading=4)


def build():
    cv = Canvas(W, H, PAPER)
    # outer frame
    cv.rect(0, 0, W, 8, NAVY)
    cv.rect(0, H - 8, W, 8, NAVY)
    cv.rect(0, 0, 8, H, NAVY)
    cv.rect(W - 8, 0, 8, H, NAVY)

    # masthead
    cv.rect(8, 8, W - 16, 110, NAVY)
    draw_text_centered(cv, W // 2, 24, "THE WORLD IN ONE DAY", GOLD, 2)
    draw_text_centered(cv, W // 2, 52, "SUNDAY 29 NOVEMBER 2026", WHITE, 5)
    draw_text_centered(cv, W // 2, 96, "TEN STORIES THAT DEFINED THE DAY", WHITE, 2)
    cv.rect(8, 118, W - 16, 6, RED)

    # lead story
    lx, ly, lw, lh = 24, 138, 976, 214
    cv.rect(lx, ly, lw, lh, CARD)
    cv.rect(lx, ly, 10, lh, RED)
    cv.rect(lx, ly, lw, 2, LIGHT_LINE)
    cv.rect(lx, ly + lh - 2, lw, 2, LIGHT_LINE)
    cv.rect(lx + lw - 2, ly, 2, lh, LIGHT_LINE)
    draw_text(cv, lx + 28, ly + 18, "LEAD STORY - SPAIN", RED, 2)
    draw_text(cv, lx + 28, ly + 44, "SPAIN SWINGS RIGHT", INK, 6)
    draw_wrapped(cv, lx + 28, ly + 106,
                 "The People's Party and far-right Vox win a parliamentary "
                 "majority. PM Pedro Sanchez concedes, ending eight years "
                 "of Socialist rule.",
                 NAVY_SOFT, 2, 690, leading=4)
    draw_text(cv, lx + 28, ly + 176, "A VOTE DOMINATED BY HOUSING COSTS",
              MUTED, 2)
    draw_ballot_box(cv, 742, 156)
    draw_text_centered(cv, 852, 326, "MADRID, SPAIN", MUTED, 2)

    # grid of nine stories
    gx, gy = 28, 368
    cw, ch, gap = 312, 186, 16
    for i, (tag, accent, icon, headline, body) in enumerate(STORIES):
        cx = gx + (i % 3) * (cw + gap)
        cy = gy + (i // 3) * (ch + gap)
        draw_card(cv, cx, cy, cw, ch, tag, accent, icon, headline, body)

    # footer
    draw_text_centered(
        cv, W // 2, 970,
        "SUNDAY 29 NOVEMBER 2026 - SOURCES: REUTERS, AP, BBC, AL JAZEERA, WHO",
        MUTED, 2)
    return cv


def main():
    out = Path(__file__).resolve().parent / "entry.png"
    size = save_png(build(), out)
    print(f"wrote {out} ({size} bytes)")


if __name__ == "__main__":
    main()
