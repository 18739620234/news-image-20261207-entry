#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
make.fun entry -- "Sum up 7 December's world news in one image"

Run:   python main.py          ->  writes entry.png (1024 x 1024) to the current directory

Requirements: Python 3 standard library + Pillow (>= 10.1 recommended). No network access,
no external images or font files are needed; everything is drawn with PIL shapes.
The output is deterministic: no randomness, no timestamps, no metadata in the PNG.

The six stories below were all reported on Monday 7 December 2026 (all facts are
hard-coded; sources are listed in the README / sources file shipped with this entry):

  1. Thailand  - parliament opens a no-confidence debate against PM Anutin Charnvirakul and
                 17 ministers (debate Mon-Thu, votes on Friday)            [Reuters, AP, Xinhua]
  2. China     - Airshow China opens in Zhuhai; COMAC announces orders for 200+ jets
                 (C919 / C909)                                             [Reuters]
  3. France    - Vincent Bollore goes on trial in Paris on corruption charges tied to port
                 contracts in Togo and Guinea                              [Reuters, RFI]
  4. Malaysia  - begins a second round of repatriating 1,400+ Myanmar nationals from Lumut
                 despite rights groups' concerns                           [Reuters, Al Jazeera]
  5. UN        - launches a US$37 billion humanitarian appeal for 2027 (148 million people,
                 41 countries) as Ebola spreads in eastern Congo           [Reuters, UN OCHA]
  6. S. Korea  - LG Energy Solution halts production at all its plants worldwide after a
                 cyberattack; no restart date set                          [Reuters, AP, Korea Herald]
"""

from PIL import Image, ImageDraw, ImageFont

# --------------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------------
W = H = 1024            # final image size
SS = 3                  # supersampling factor for the illustrations (anti-aliasing)
OUTPUT = "entry.png"

PAPER = (244, 237, 219)
CARD = (251, 247, 236)
INK = (26, 26, 26)
BODY = (48, 46, 42)
RED = (170, 32, 32)
WHITE = (255, 255, 255)

MARGIN = 20
GAP = 12
CARD_W = 320
CARD_H = 410
ART_H = 188
GRID_TOP = 130

TITLE = "7 December 2026"
KICKER = "MONDAY  |  THE WORLD IN SIX STORIES"
FOOT_1 = "All six stories were reported on 7 December 2026."
FOOT_2 = "Sources: Reuters, AP, Al Jazeera, UN OCHA, Korea Herald, RFI, Xinhua"

STORIES = [
    {
        "tag": "THAILAND",
        "headline": "Thai MPs open no-confidence debate against PM Anutin",
        "blurb": "The prime minister and 17 ministers face four days of debate; votes are due Friday.",
        "art": "thailand",
    },
    {
        "tag": "CHINA",
        "headline": "China's biggest air show opens in Zhuhai",
        "blurb": "COMAC announces orders for more than 200 C919 and C909 jets; US Air Force officials attend.",
        "art": "airshow",
    },
    {
        "tag": "FRANCE",
        "headline": "Vincent Bollore goes on trial in Paris",
        "blurb": "The French media tycoon faces corruption charges over port deals in Togo and Guinea.",
        "art": "trial",
    },
    {
        "tag": "MALAYSIA / MYANMAR",
        "headline": "Malaysia sends 1,400+ Myanmar nationals home",
        "blurb": "A second round of returns goes ahead despite warnings from rights groups.",
        "art": "ship",
    },
    {
        "tag": "UNITED NATIONS",
        "headline": "UN appeals for $37 billion in aid for 2027",
        "blurb": "The appeal targets 148 million people in 41 countries as Ebola spreads in eastern Congo.",
        "art": "aid",
    },
    {
        "tag": "SOUTH KOREA",
        "headline": "LG Energy Solution halts all plants after cyberattack",
        "blurb": "The battery supplier to Tesla and GM has not said when production will resume.",
        "art": "battery",
    },
]


# --------------------------------------------------------------------------------------
# Fonts and text helpers
# --------------------------------------------------------------------------------------
_FONT_CACHE = {}

_FALLBACK_FONTS = (
    "DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/Library/Fonts/Arial.ttf",
    "C:\\Windows\\Fonts\\arial.ttf",
)


def get_font(size):
    """Scalable font. Pillow >= 10.1 ships one inside the library (no files needed)."""
    if size in _FONT_CACHE:
        return _FONT_CACHE[size]
    font = None
    try:
        font = ImageFont.load_default(size=size)
    except TypeError:                       # very old Pillow: look for a system TrueType font
        for path in _FALLBACK_FONTS:
            try:
                font = ImageFont.truetype(path, size)
                break
            except OSError:
                continue
        if font is None:
            font = ImageFont.load_default()
    _FONT_CACHE[size] = font
    return font


def text_width(font, s, bold):
    return font.getlength(s) + (2 if bold else 0)


def draw_text(d, xy, s, font, fill, bold=False, stroke=1):
    """Draw text; 'bold' is simulated with a thin stroke (the bundled font has one weight)."""
    if bold:
        d.text(xy, s, font=font, fill=fill, stroke_width=stroke, stroke_fill=fill)
    else:
        d.text(xy, s, font=font, fill=fill)


def wrap(font, text, max_w, bold):
    lines, cur = [], ""
    for word in text.split():
        trial = word if not cur else cur + " " + word
        if text_width(font, trial, bold) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit_text(text, max_w, max_h, size_hi, size_lo, bold):
    """Largest font size (size_hi..size_lo) whose wrapped text fits in max_w x max_h."""
    for size in range(size_hi, size_lo - 1, -1):
        font = get_font(size)
        lines = wrap(font, text, max_w, bold)
        line_h = int(size * 1.22)
        if len(lines) * line_h <= max_h:
            return font, lines, line_h
    font = get_font(size_lo)
    return font, wrap(font, text, max_w, bold), int(size_lo * 1.22)


def draw_lines(d, x, y, lines, font, line_h, fill, bold=False, center_w=None):
    for i, line in enumerate(lines):
        px = x
        if center_w is not None:
            px = x + (center_w - text_width(font, line, bold)) / 2
        draw_text(d, (px, y + i * line_h), line, font, fill, bold)
    return y + len(lines) * line_h


# --------------------------------------------------------------------------------------
# Supersampled drawing surface for the illustrations
# --------------------------------------------------------------------------------------
def lerp(c0, c1, t):
    return tuple(int(round(c0[i] + (c1[i] - c0[i]) * t)) for i in range(3))


class Art:
    """Draw in 1x coordinates; everything is rendered at SS x and then downsampled."""

    def __init__(self, w, h, bg=(255, 255, 255)):
        self.w, self.h = w, h
        self.img = Image.new("RGB", (w * SS, h * SS), bg)
        self.d = ImageDraw.Draw(self.img)

    def gradient(self, top, bottom, y0=0, y1=None):
        y1 = self.h if y1 is None else y1
        n = max(1, (y1 - y0) * SS - 1)
        for k, yy in enumerate(range(y0 * SS, y1 * SS)):
            self.d.line([(0, yy), (self.w * SS, yy)], fill=lerp(top, bottom, k / n))

    def rect(self, x0, y0, x1, y1, fill=None, outline=None, width=1):
        self.d.rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], fill=fill,
                         outline=outline, width=int(width * SS) if outline else 0)

    def rrect(self, x0, y0, x1, y1, r, fill=None, outline=None, width=1):
        self.d.rounded_rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], radius=r * SS,
                                 fill=fill, outline=outline,
                                 width=int(width * SS) if outline else 0)

    def ellipse(self, x0, y0, x1, y1, fill=None, outline=None, width=1):
        self.d.ellipse([x0 * SS, y0 * SS, x1 * SS, y1 * SS], fill=fill, outline=outline,
                       width=int(width * SS) if outline else 0)

    def circle(self, cx, cy, r, fill=None, outline=None, width=1):
        self.ellipse(cx - r, cy - r, cx + r, cy + r, fill, outline, width)

    def poly(self, pts, fill=None, outline=None, width=1):
        pts = [(x * SS, y * SS) for x, y in pts]
        self.d.polygon(pts, fill=fill)
        if outline:
            self.d.line(pts + [pts[0]], fill=outline, width=int(width * SS), joint="curve")

    def line(self, pts, fill, width=1):
        self.d.line([(x * SS, y * SS) for x, y in pts], fill=fill, width=int(width * SS),
                    joint="curve")

    def done(self):
        return self.img.resize((self.w, self.h), Image.LANCZOS)


# --------------------------------------------------------------------------------------
# Illustrations (one per story), all built from simple PIL shapes
# --------------------------------------------------------------------------------------
def art_thailand(a):
    a.gradient((190, 210, 232), (238, 226, 204))
    a.circle(268, 40, 22, fill=(250, 214, 120))
    a.rect(0, 150, a.w, a.h, fill=(150, 162, 140))
    a.rect(34, 140, 282, 152, fill=(214, 206, 190), outline=INK)
    # dome and spire behind the pediment
    a.ellipse(128, 28, 190, 90, fill=(196, 168, 88), outline=INK, width=1.2)
    a.line([(159, 30), (159, 10)], INK, 2)
    a.poly([(159, 10), (176, 15), (159, 21)], fill=RED)
    # colonnade
    a.rect(54, 96, 264, 130, fill=(238, 232, 216), outline=INK, width=1.2)
    for i in range(9):
        x = 63 + i * 22
        a.rect(x, 98, x + 9, 130, fill=(204, 196, 178), outline=(120, 112, 98))
    a.rect(48, 88, 270, 98, fill=(224, 216, 198), outline=INK, width=1.2)
    a.poly([(48, 88), (159, 56), (270, 88)], fill=(234, 226, 208), outline=INK, width=1.2)
    a.rect(44, 130, 274, 141, fill=(226, 218, 200), outline=INK, width=1.2)
    # the ballot paper with a big red cross ("no confidence")
    a.rrect(226, 14, 300, 100, 4, fill=WHITE, outline=INK, width=1.6)
    a.line([(240, 30), (286, 76)], RED, 9)
    a.line([(286, 30), (240, 76)], RED, 9)
    a.line([(238, 88), (288, 88)], (150, 150, 150), 2)


def art_airshow(a):
    a.gradient((88, 148, 214), (216, 234, 247))
    for (x0, y0, x1, y1) in ((12, 128, 96, 160), (50, 138, 130, 170), (214, 126, 306, 158),
                             (250, 142, 316, 172), (-10, 150, 60, 182)):
        a.ellipse(x0, y0, x1, y1, fill=(246, 249, 252))
    # two fighter jets with contrails
    for (jx, jy) in ((262, 24), (236, 50)):
        a.line([(jx - 120, jy + 3), (jx - 18, jy + 3)], WHITE, 3)
        a.line([(jx - 90, jy + 8), (jx - 18, jy + 8)], (236, 244, 250), 2)
        a.poly([(jx + 18, jy + 3), (jx - 14, jy - 11), (jx - 14, jy + 17)], fill=(70, 78, 92),
               outline=INK)
        a.poly([(jx - 4, jy + 3), (jx - 22, jy - 6), (jx - 22, jy + 12)], fill=(100, 110, 126))
    # airliner (side view, flying right)
    a.poly([(60, 82), (34, 40), (60, 40), (104, 80)], fill=(236, 236, 242), outline=INK)
    a.poly([(34, 40), (60, 40), (64, 50), (40, 50)], fill=RED)
    a.poly([(150, 84), (196, 58), (212, 58), (180, 88)], fill=(204, 208, 218), outline=INK)
    a.ellipse(44, 72, 270, 116, fill=WHITE, outline=INK, width=1.6)
    a.line([(70, 102), (252, 102)], RED, 3)
    for k in range(13):
        a.circle(96 + k * 11.5, 88, 2.4, fill=(80, 112, 156))
    a.poly([(246, 82), (260, 85), (256, 91), (240, 90)], fill=(60, 76, 100))
    a.poly([(132, 100), (84, 158), (122, 158), (196, 104)], fill=(218, 222, 230), outline=INK)
    a.ellipse(138, 114, 176, 132, fill=(172, 176, 186), outline=INK, width=1.2)
    a.ellipse(134, 118, 144, 128, fill=(110, 114, 124))


def art_trial(a):
    a.gradient((226, 222, 238), (242, 232, 214))
    gold, dark_gold = (214, 178, 80), (150, 120, 60)
    # scales of justice
    a.poly([(64, 178), (112, 178), (102, 162), (74, 162)], fill=dark_gold, outline=INK)
    a.rect(85, 54, 91, 164, fill=dark_gold, outline=INK)
    a.line([(34, 66), (142, 50)], dark_gold, 5)
    a.circle(88, 57, 7, fill=gold, outline=INK, width=1.2)
    for (cx, cy) in ((34, 66), (142, 50)):
        a.line([(cx, cy), (cx - 16, cy + 46)], INK, 1.4)
        a.line([(cx, cy), (cx + 16, cy + 46)], INK, 1.4)
    a.poly([(12, 112), (56, 112), (48, 126), (20, 126)], fill=gold, outline=INK, width=1.2)
    a.poly([(120, 96), (164, 96), (156, 110), (128, 110)], fill=gold, outline=INK, width=1.2)
    # port quay, containers and a gantry crane
    a.rect(176, 150, a.w, a.h, fill=(68, 108, 148))
    a.rect(176, 138, a.w, 152, fill=(140, 140, 144), outline=INK)
    colours = ((196, 70, 52), (52, 100, 170), (232, 150, 44), (60, 146, 96))
    for row in range(2):
        for col in range(5):
            x = 182 + col * 26
            y = 118 - row * 17
            if row == 1 and col in (0, 4):
                continue
            a.rect(x, y, x + 24, y + 16, fill=colours[(row * 3 + col) % 4], outline=INK)
    a.rect(250, 56, 256, 138, fill=(210, 64, 52), outline=INK)
    a.rect(298, 56, 304, 138, fill=(210, 64, 52), outline=INK)
    a.rect(226, 48, 310, 58, fill=(210, 64, 52), outline=INK, width=1.2)
    a.line([(270, 58), (270, 84)], INK, 1.4)
    a.line([(286, 58), (286, 84)], INK, 1.4)
    a.rect(262, 84, 294, 98, fill=(52, 100, 170), outline=INK)


def art_ship(a):
    a.gradient((204, 224, 238), (238, 240, 236), 0, 124)
    a.circle(40, 34, 18, fill=(250, 220, 140))
    a.gradient((70, 120, 160), (28, 68, 108), 124, a.h)
    # ship
    a.poly([(36, 104), (284, 104), (262, 140), (58, 140)], fill=(88, 96, 108), outline=INK, width=1.4)
    a.line([(46, 117), (274, 117)], RED, 4)
    a.rect(196, 68, 266, 104, fill=(204, 208, 214), outline=INK, width=1.2)
    a.rect(218, 50, 252, 68, fill=(220, 224, 230), outline=INK, width=1.2)
    a.rect(176, 58, 194, 104, fill=(60, 70, 90), outline=INK)
    a.rect(176, 58, 194, 66, fill=RED)
    for k in range(5):
        a.rect(204 + k * 12, 76, 211 + k * 12, 84, fill=(70, 100, 140))
    a.rect(222, 55, 248, 62, fill=(70, 100, 140))
    # people on deck (simple silhouettes)
    shirts = ((226, 120, 40), (46, 128, 150), (140, 140, 150), (190, 60, 60), (70, 90, 160))
    for k in range(13):
        x = 50 + k * 9.6
        c = shirts[k % 5]
        a.rrect(x - 3.4, 91, x + 3.4, 104, 2.5, fill=c, outline=INK, width=0.6)
        a.circle(x, 87, 3.2, fill=(66, 48, 40), outline=INK, width=0.6)
    # waves
    for r in range(5):
        y = 146 + r * 8
        pts = []
        for i in range(0, 321, 8):
            off = 2.4 if (i // 8 + r) % 2 == 0 else -2.4
            pts.append((i, y + off))
        a.line(pts, (116, 164, 198), 2)


def art_aid(a):
    a.gradient((204, 224, 244), (232, 240, 248))
    # globe
    a.circle(104, 96, 70, fill=(52, 112, 182), outline=INK, width=2)
    green = (86, 160, 98)
    a.poly([(70, 50), (96, 44), (112, 56), (100, 74), (88, 88), (94, 110), (80, 134),
            (70, 118), (74, 96), (60, 76)], fill=green)
    a.poly([(120, 60), (142, 58), (156, 76), (146, 98), (150, 118), (136, 140), (126, 118),
            (122, 92)], fill=green)
    a.ellipse(72, 26, 136, 166, outline=(214, 230, 248), width=1.2)
    a.line([(34, 96), (174, 96)], (214, 230, 248), 1.2)
    a.circle(142, 104, 5, fill=RED)
    a.circle(142, 104, 10, outline=RED, width=1.6)
    # virus particle (Ebola)
    import math
    vx, vy = 252, 56
    for k in range(14):
        ang = 2 * math.pi * k / 14
        x0, y0 = vx + 20 * math.cos(ang), vy + 20 * math.sin(ang)
        x1, y1 = vx + 30 * math.cos(ang), vy + 30 * math.sin(ang)
        a.line([(x0, y0), (x1, y1)], (150, 40, 40), 2)
        a.circle(x1, y1, 3, fill=(150, 40, 40))
    a.circle(vx, vy, 21, fill=(204, 64, 64), outline=INK, width=1.4)
    a.circle(vx - 6, vy - 6, 5, fill=(230, 120, 120))
    # stack of coins
    for i in range(5):
        yb = 176 - i * 9
        a.rect(214, yb - 9, 268, yb, fill=(200, 154, 36), outline=INK, width=1)
        a.ellipse(214, yb - 13, 268, yb - 5, fill=(242, 202, 72), outline=INK, width=1)


def art_battery(a):
    a.gradient((22, 30, 54), (42, 54, 90))
    for gx in range(10, a.w, 16):
        for gy in range(8, a.h, 16):
            a.circle(gx, gy, 1, fill=(64, 80, 118))
    steel = (172, 182, 202)
    a.rect(122, 38, 162, 52, fill=steel, outline=INK, width=1)
    a.rrect(70, 50, 214, 154, 10, fill=(36, 44, 62), outline=steel, width=3)
    for i in range(4):
        a.rect(82 + i * 34, 64, 82 + i * 34 + 26, 140, fill=(58, 70, 96))
    a.poly([(152, 58), (116, 112), (140, 112), (128, 148), (172, 92), (146, 92)],
           fill=(255, 214, 60), outline=INK, width=1)
    # padlock
    a.ellipse(216, 84, 258, 130, outline=(224, 228, 238), width=6)
    a.rrect(206, 112, 268, 162, 6, fill=(214, 60, 60), outline=INK, width=1.6)
    a.circle(237, 130, 6, fill=(60, 20, 20))
    a.rect(234, 132, 240, 148, fill=(60, 20, 20))
    # warning sign
    a.poly([(274, 16), (306, 70), (242, 70)], fill=(255, 190, 40), outline=INK, width=1.6)
    a.rect(271, 32, 277, 52, fill=INK)
    a.circle(274, 60, 3.4, fill=INK)


ART = {
    "thailand": art_thailand,
    "airshow": art_airshow,
    "trial": art_trial,
    "ship": art_ship,
    "aid": art_aid,
    "battery": art_battery,
}


# --------------------------------------------------------------------------------------
# Page layout
# --------------------------------------------------------------------------------------
def draw_masthead(d):
    # kicker line
    kf = get_font(17)
    kw = text_width(kf, KICKER, True)
    draw_text(d, ((W - kw) / 2, 16), KICKER, kf, RED, bold=True, stroke=0)
    # big date title
    size = 84
    while text_width(get_font(size), TITLE, True) > W - 80 and size > 40:
        size -= 2
    tf = get_font(size)
    tw = text_width(tf, TITLE, True)
    draw_text(d, ((W - tw) / 2, 28), TITLE, tf, INK, bold=True, stroke=2)
    # double rule
    d.rectangle([MARGIN, 118, W - MARGIN, 121], fill=INK)
    d.rectangle([MARGIN, 125, W - MARGIN, 126], fill=INK)


def draw_card(img, d, idx, story, x, y):
    d.rectangle([x, y, x + CARD_W, y + CARD_H], fill=CARD, outline=INK, width=2)

    # illustration
    art = Art(CARD_W - 3, ART_H, (255, 255, 255))
    ART[story["art"]](art)
    img.paste(art.done(), (x + 2, y + 2))
    d.line([(x, y + ART_H + 2), (x + CARD_W, y + ART_H + 2)], fill=INK, width=2)

    # numbered badge
    d.ellipse([x + 9, y + 9, x + 41, y + 41], fill=RED, outline=WHITE, width=2)
    nf = get_font(22)
    label = str(idx)
    bb = d.textbbox((0, 0), label, font=nf, stroke_width=1)
    d.text((x + 25 - (bb[0] + bb[2]) / 2, y + 25 - (bb[1] + bb[3]) / 2), label, font=nf,
           fill=WHITE, stroke_width=1, stroke_fill=WHITE)

    pad = 12
    inner_w = CARD_W - 2 * pad
    cy = y + ART_H + 10

    # tag
    tf = get_font(16)
    draw_text(d, (x + pad, cy), story["tag"], tf, RED, bold=True, stroke=0)
    cy += 24

    # headline (bold, up to 3 lines)
    hf, hlines, hlh = fit_text(story["headline"], inner_w, 3 * 31, 26, 21, True)
    cy = draw_lines(d, x + pad, cy, hlines, hf, hlh, INK, bold=True)
    cy += 4
    d.line([(x + pad, cy), (x + CARD_W - pad, cy)], fill=(150, 144, 130), width=1)
    cy += 7

    # blurb
    bottom = y + CARD_H - 8
    bf, blines, blh = fit_text(story["blurb"], inner_w, bottom - cy, 19, 15, False)
    draw_lines(d, x + pad, cy, blines, bf, blh, BODY)


def build():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle([5, 5, W - 6, H - 6], outline=INK, width=2)

    draw_masthead(d)

    for i, story in enumerate(STORIES):
        col, row = i % 3, i // 3
        x = MARGIN + col * (CARD_W + GAP)
        y = GRID_TOP + row * (CARD_H + GAP)
        draw_card(img, d, i + 1, story, x, y)

    # footer
    fy = GRID_TOP + 2 * CARD_H + GAP + 8
    d.rectangle([MARGIN, fy, W - MARGIN, fy + 1], fill=INK)
    ff = get_font(16)
    for k, line in enumerate((FOOT_1, FOOT_2)):
        lw = text_width(ff, line, False)
        d.text(((W - lw) / 2, fy + 8 + k * 21), line, font=ff, fill=BODY)
    return img


def main():
    img = build()
    # No metadata, fixed compression level -> byte-identical output on every run.
    img.save(OUTPUT, format="PNG", optimize=False, compress_level=6)
    print("wrote %s (%dx%d)" % (OUTPUT, img.width, img.height))


if __name__ == "__main__":
    main()
