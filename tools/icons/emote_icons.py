# Symbolic emote icons (2026-12-14, owner: the old icons showed a whole character in a pose and could not be read from
# afar). One big symbol per emote, thick dark outline, flat colours with one cel-shade tone, own colour per emote, on
# a dark navy tile with a soft glow of that colour. Drawn as SVG and rasterised with cairosvg; no AI.
#   python tools/icons/emote_icons.py <out_dir> [--svg] [--only emote_wave,emote_nod]
# Writes <out_dir>/emote_<id>.png (1024x1024, opaque tile) -> copy to Graphics\tylko_2d\kosmetyki\ and run
# `import_ui.py --only kosmetyki` (an opaque PNG is taken as a tile, the cells keep their place in the shop atlas).
import argparse
import math
import os
import sys

import cairosvg

SIZE = 1024
BG = "#141C26"
INK = "#1E130D"  # outline and feature colour
OUT = 26  # outline width on each side of a shape
SHADE = 0.22  # cel shade: black over the lower right half of every filled shape


# ------------------------------------------------------------------------------------------------ shapes
# Element kinds: ("p", d, fill) filled path, ("c", cx, cy, r, fill) circle, ("e", cx, cy, rx, ry, fill, rot) ellipse,
# ("s", d, colour, width) stroke with round caps, ("t", x, y, size, text, fill) bold text, ("g", transform, [..]) group,
# ("f", d, colour, width) feature line (no outline, no shade), ("ff", d, fill) feature fill, ("h", d, fill, alpha)
# highlight drawn above the shade.
def rr(x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    return (f"M{x + r:.1f} {y:.1f} H{x + w - r:.1f} A{r:.1f} {r:.1f} 0 0 1 {x + w:.1f} {y + r:.1f} "
            f"V{y + h - r:.1f} A{r:.1f} {r:.1f} 0 0 1 {x + w - r:.1f} {y + h:.1f} H{x + r:.1f} "
            f"A{r:.1f} {r:.1f} 0 0 1 {x:.1f} {y + h - r:.1f} V{y + r:.1f} A{r:.1f} {r:.1f} 0 0 1 {x + r:.1f} {y:.1f} Z")


def circ(cx, cy, r):
    return f"M{cx - r:.1f} {cy:.1f} a{r:.1f} {r:.1f} 0 1 0 {2 * r:.1f} 0 a{r:.1f} {r:.1f} 0 1 0 {-2 * r:.1f} 0 Z"


def poly(pts):
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + " Z"


def line(pts):
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def star(cx, cy, r_out, r_in, n=4, rot=0.0):
    pts = []
    for i in range(n * 2):
        a = math.radians(rot) + math.pi * i / n - math.pi / 2
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return poly(pts)


def sparkle(cx, cy, r, fill="#FFFFFF"):
    return ("p", star(cx, cy, r, r * 0.3), fill)


def drop(cx, cy, r, fill):
    """Teardrop pointing up, round part centred at (cx, cy)."""
    return ("p", f"M{cx:.1f} {cy - 2.1 * r:.1f} C{cx + 0.4 * r:.1f} {cy - 1.3 * r:.1f} {cx + r:.1f} {cy - 0.7 * r:.1f} "
                 f"{cx + r:.1f} {cy:.1f} A{r:.1f} {r:.1f} 0 0 1 {cx - r:.1f} {cy:.1f} "
                 f"C{cx - r:.1f} {cy - 0.7 * r:.1f} {cx - 0.4 * r:.1f} {cy - 1.3 * r:.1f} {cx:.1f} {cy - 2.1 * r:.1f} Z",
            fill)


def g(transform, items):
    return ("g", transform, items)


def finger(x, base, length, angle, fill, w=54):
    return g(f"rotate({angle} {x} {base})", [("p", rr(x - w / 2, base - length, w, length + 40, w / 2), fill)])


def open_hand(fill):
    """Open hand, palm towards the viewer, fingers up, palm centre at (0, 0); about 300 x 440."""
    return [
        g("rotate(-48 -92 70)", [("p", rr(-124, -80, 62, 180, 31), fill)]),
        finger(-80, -30, 170, -14, fill),
        finger(-26, -30, 205, -4, fill),
        finger(27, -30, 190, 5, fill),
        finger(80, -30, 140, 15, fill),
        ("p", rr(-108, -60, 216, 200, 74), fill),
    ]


def fist(fill):
    """Clenched fist seen from the front, knuckles up, centre (0, 0); about 240 x 260."""
    items = [("p", rr(-115, -70, 230, 210, 70), fill)]
    for x in (-80, -27, 27, 80):
        items.append(("c", x, -72, 36, fill))
    items.append(("p", rr(-112, 20, 165, 60, 30), fill))
    for x in (-53, 0, 53):
        items.append(("f", line([(x, -95), (x, -10)]), INK, 12))
    return items


def figure_head(x, y, fill, r=74):
    return ("c", x, y, r, fill)


def limb(pts, fill, w=84):
    return ("s", line(pts), fill, w)


def snowflake(cx, cy, r, colour, w, branch=True):
    items = []
    for i in range(6):
        a = math.radians(60 * i - 90)
        ex, ey = cx + r * math.cos(a), cy + r * math.sin(a)
        items.append(("s", line([(cx, cy), (ex, ey)]), colour, w))
        if branch:
            bx, by = cx + 0.58 * r * math.cos(a), cy + 0.58 * r * math.sin(a)
            for s in (-1, 1):
                b = a + s * math.radians(42)
                items.append(("s", line([(bx, by), (bx + 0.32 * r * math.cos(b), by + 0.32 * r * math.sin(b))]),
                              colour, w * 0.8))
    return items


def arrow_head(tip, angle_deg, size, fill):
    a = math.radians(angle_deg)
    bx, by = tip[0] - size * math.cos(a), tip[1] - size * math.sin(a)
    px, py = -math.sin(a) * size * 0.7, math.cos(a) * size * 0.7
    return ("p", poly([tip, (bx + px, by + py), (bx - px, by - py)]), fill)


def note(x, y, fill, flag=True, s=1.0):
    """Eighth note: head centre (x, y)."""
    items = [("e", x, y, 62 * s, 46 * s, fill, -22), ("s", line([(x + 52 * s, y - 14 * s), (x + 52 * s, y - 250 * s)]), fill, 30 * s)]
    if flag:
        items.append(("s", f"M{x + 52 * s:.1f} {y - 250 * s:.1f} C{x + 120 * s:.1f} {y - 200 * s:.1f} {x + 150 * s:.1f} "
                           f"{y - 150 * s:.1f} {x + 110 * s:.1f} {y - 80 * s:.1f}", fill, 30 * s))
    return items


# ------------------------------------------------------------------------------------------------ the 29 emotes
def emote_wave():
    c = "#F2D98A"
    arcs = [("s", f"M{730 + 50 * i} {300 - 20 * i} A{120 + 60 * i} {120 + 60 * i} 0 0 1 {730 + 50 * i} {560 + 20 * i}", c, 34)
            for i in range(2)]
    arcs += [("s", f"M{294 - 50 * i} {300 - 20 * i} A{120 + 60 * i} {120 + 60 * i} 0 0 0 {294 - 50 * i} {560 + 20 * i}", c, 34)
             for i in range(2)]
    return c, arcs + [g("translate(500 600) rotate(-12) scale(1.15)", open_hand(c))]


def emote_point():
    c, gold = "#EDE3C8", "#F2C14E"
    hand = [
        ("p", rr(-150, -100, 230, 200, 76), c),
        ("p", rr(20, -100, 250, 60, 30), c),  # index finger
        ("p", rr(-40, -42, 150, 58, 29), c),  # thumb on top of the fist
        ("f", line([(-60, 20), (60, 20)]), INK, 12),
        ("f", line([(-70, 62), (50, 62)]), INK, 12),
    ]
    chev = [("s", line([(780, 420), (860, 500), (780, 580)]), gold, 64)]
    return c, [g("translate(330 510) scale(1.45)", hand)] + chev


def emote_nod():
    c = "#4FD16A"
    return c, [("s", line([(290, 540), (450, 700), (750, 340)]), c, 130),
               ("h", line([(300, 520), (450, 670)]), "#FFFFFF", 0)]


def emote_headshake():
    c = "#FF8A2A"
    return c, [("s", line([(320, 320), (704, 704)]), c, 130), ("s", line([(704, 320), (320, 704)]), c, 130)]


def emote_laugh():
    c = "#FFC93C"
    tear = "#8FD3FF"
    return c, [
        drop(230, 470, 46, tear), drop(794, 470, 46, tear),
        ("c", 512, 520, 300, c),
        ("f", "M370 470 Q420 395 470 470", INK, 30),
        ("f", "M554 470 Q604 395 654 470", INK, 30),
        ("ff", "M350 560 Q512 585 674 560 Q650 760 512 760 Q374 760 350 560 Z", "#3A1A10"),
        ("ff", "M382 572 Q512 592 642 572 Q638 610 512 615 Q386 610 382 572 Z", "#FFFFFF"),
        ("ff", "M440 735 Q512 680 584 735 Q548 760 512 760 Q476 760 440 735 Z", "#FF8FA8"),
        ("h", "M330 400 Q360 300 450 260", "#FFFFFF", 0.0),
    ]


def emote_clap():
    c = "#E8C25A"
    left = [g("scale(-1 1)", open_hand(c))]
    burst = []
    for a in (-90, -55, -125, -20, -160):
        r = math.radians(a)
        burst.append(("s", line([(512 + 230 * math.cos(r), 330 + 230 * math.sin(r)),
                                 (512 + 330 * math.cos(r), 330 + 330 * math.sin(r))]), "#FFE9A8", 34))
    return c, burst + [g("translate(415 620) rotate(22) scale(0.95)", left),
                       g("translate(609 620) rotate(-22) scale(0.95)", open_hand(c))]


def emote_shrug():
    c = "#D8C8A0"
    return c, [
        g("translate(280 640) rotate(-70) scale(1.0)", open_hand(c)),
        g("translate(744 640) rotate(70) scale(-1.0 1.0)", open_hand(c)),
        ("t", 512, 500, 380, "?", "#FFFFFF"),
    ]


def emote_bow():
    c = "#C9A45C"
    return c, [
        limb([(500, 610), (460, 870)], c), limb([(500, 610), (560, 870)], c),
        limb([(500, 610), (700, 540)], c, 96),
        limb([(690, 550), (700, 720)], c),
        limb([(660, 545), (540, 455), (430, 440)], c),
        figure_head(790, 580, c),
    ]


def emote_salute():
    steel, gold = "#C8D0DA", "#F2C14E"
    return steel, [
        ("p", poly([(512, 130), (566, 215), (566, 640), (458, 640), (458, 215)]), steel),
        ("p", rr(482, 690, 60, 170, 24), "#8A5A3A"),
        ("p", rr(340, 630, 344, 68, 34), gold),
        ("c", 512, 885, 50, gold),
        ("f", line([(512, 230), (512, 600)]), "#7D8794", 16),
        sparkle(600, 250, 70),
    ]


def emote_kneel():
    c = "#9FC3E8"
    return c, [
        limb([(470, 600), (430, 820), (290, 830)], c),
        limb([(470, 600), (650, 600), (660, 840)], c),
        limb([(470, 610), (500, 380)], c, 96),
        limb([(505, 400), (600, 500), (650, 580)], c),
        figure_head(545, 285, c),
    ]


def emote_cheer():
    c = "#FFD24A"
    rays = []
    for a in range(-180, 1, 30):
        r = math.radians(a)
        rays.append(("s", line([(512 + 210 * math.cos(r), 390 + 210 * math.sin(r)),
                                (512 + 300 * math.cos(r), 390 + 300 * math.sin(r))]), "#FFE9A8", 30))
    return c, rays + [
        sparkle(250, 230, 50), sparkle(790, 220, 44),
        ("p", rr(440, 470, 144, 420, 50), c),
        g("translate(512 400)", fist(c)),
    ]


def emote_ponder():
    c = "#B8A8E8"
    cloud = [("c", x, y, r, c) for x, y, r in ((410, 440, 150), (560, 380, 170), (690, 470, 140), (520, 540, 150),
                                              (380, 560, 110), (660, 580, 110))]
    return c, cloud + [
        ("c", 300, 720, 60, c), ("c", 220, 830, 38, c),
        ("ff", circ(420, 500, 34), "#FFFFFF"), ("ff", circ(530, 500, 34), "#FFFFFF"), ("ff", circ(640, 500, 34), "#FFFFFF"),
    ]


def emote_sit():
    fire, log = "#FF9F3A", "#8A5A3A"
    return fire, [
        g("rotate(-18 512 790)", [("p", rr(260, 750, 504, 86, 43), log)]),
        g("rotate(18 512 790)", [("p", rr(260, 750, 504, 86, 43), log)]),
        ("p", "M512 220 C600 340 720 420 700 600 C690 700 610 760 512 760 C414 760 334 700 324 600 C310 470 420 430 440 330 "
              "C470 380 490 400 500 420 C520 360 520 300 512 220 Z", fire),
        ("p", "M512 470 C560 540 620 580 610 660 C600 720 560 750 512 750 C464 750 424 720 414 660 C406 600 470 570 512 470 Z",
         "#FFE066"),
    ]


def emote_beckon():
    c, arrow = "#D9894A", "#FFD9A8"
    return c, [
        ("s", "M860 260 C900 460 760 560 600 560", arrow, 48),
        arrow_head((555, 560), 180, 110, arrow),
        g("translate(360 600) rotate(-14) scale(1.12)", open_hand(c)),
    ]


def emote_facepalm():
    c, skin = "#A88AD8", "#E8D2B8"
    return c, [
        ("c", 540, 580, 270, c),
        ("f", line([(450, 640), (510, 640)]), INK, 24),
        ("f", "M470 740 Q540 720 610 740", INK, 24),
        g("translate(470 420) rotate(78) scale(0.95)", open_hand(skin)),
    ]


def emote_stretch():
    c = "#8FD3FF"
    return c, [
        limb([(512, 600), (440, 860)], c), limb([(512, 600), (584, 860)], c),
        limb([(512, 600), (512, 370)], c, 96),
        limb([(512, 390), (380, 190)], c), limb([(512, 390), (644, 190)], c),
        figure_head(512, 285, c),
        ("s", "M290 250 Q300 180 340 140", "#E0F4FF", 26), ("s", "M734 250 Q724 180 684 140", "#E0F4FF", 26),
    ]


def emote_lookout():
    brass = "#D9B060"
    scope = [
        ("p", rr(170, 455, 190, 114, 22), brass),
        ("p", rr(340, 432, 210, 160, 24), brass),
        ("p", rr(530, 400, 280, 224, 28), brass),
        ("e", 812, 512, 46, 112, "#9FD8FF", 0),
        ("f", line([(360, 445), (360, 579)]), "#8A6A30", 14),
        ("f", line([(550, 415), (550, 609)]), "#8A6A30", 14),
        ("f", line([(700, 405), (700, 619)]), "#8A6A30", 14),
    ]
    return brass, [g("translate(512 512) rotate(-32) scale(1.2) translate(-512 -512)", scope), sparkle(840, 200, 64)]


def emote_flex():
    c = "#F29A4A"
    return c, [
        ("s", line([(240, 690), (580, 690)]), c, 170),
        ("c", 430, 600, 125, c),
        ("s", line([(590, 690), (660, 420)]), c, 170),
        ("p", rr(540, 170, 250, 240, 84), c),
        ("f", line([(580, 260), (750, 260)]), INK, 14),
        ("f", line([(580, 320), (750, 320)]), INK, 14),
        ("s", line([(330, 380), (300, 320)]), "#FFD9A8", 30), ("s", line([(430, 350), (430, 280)]), "#FFD9A8", 30),
        ("s", line([(530, 380), (560, 320)]), "#FFD9A8", 30),
    ]


def emote_sad():
    c = "#6FB4F0"
    return c, [
        ("c", 512, 520, 300, c),
        ("f", line([(360, 400), (460, 360)]), INK, 26), ("f", line([(664, 400), (564, 360)]), INK, 26),
        ("ff", circ(420, 470, 34), INK), ("ff", circ(604, 470, 34), INK),
        ("f", "M400 680 Q512 590 624 680", INK, 30),
        drop(410, 600, 40, "#CDEBFF"),
    ]


def emote_heart():
    c = "#FF6FA0"
    return c, [
        ("p", "M512 830 C170 610 170 300 380 280 C460 272 500 330 512 360 C524 330 564 272 644 280 C854 300 854 610 512 830 Z", c),
        ("h", rr(330, 360, 70, 130, 35), "#FFFFFF", 0.75),
        sparkle(810, 250, 60), sparkle(220, 760, 44),
    ]


def emote_joy():
    c = "#FFE38A"
    conf = []
    cols = ["#FF8AC8", "#5CC0FF", "#9BE86A", "#FFB347", "#B8A8E8"]
    spots = [(220, 260, 20), (800, 230, -30), (180, 560, 45), (850, 560, 10), (300, 820, -20), (740, 830, 35),
             (512, 140, 0), (512, 900, 60)]
    for i, (x, y, a) in enumerate(spots):
        conf.append(g(f"rotate({a} {x} {y})", [("p", rr(x - 30, y - 18, 60, 36, 8), cols[i % len(cols)])]))
    return c, conf + [
        ("s", "M250 380 C200 330 270 290 230 230", "#FF8AC8", 22), ("s", "M780 380 C840 330 760 300 810 330", "#5CC0FF", 22),
        ("p", star(512, 520, 300, 140, 8, 22.5), c),
        ("p", star(512, 520, 150, 70, 8), "#FFF6CC"),
    ]


def _crescent(cx, cy, r, cx2, cy2, r2):
    d = math.hypot(cx2 - cx, cy2 - cy)
    a = (r * r - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(r * r - a * a)
    ux, uy = (cx2 - cx) / d, (cy2 - cy) / d
    px, py = cx + a * ux, cy + a * uy
    p1 = (px + h * -uy, py + h * ux)
    p2 = (px - h * -uy, py - h * ux)
    return (f"M{p1[0]:.1f} {p1[1]:.1f} A{r} {r} 0 1 1 {p2[0]:.1f} {p2[1]:.1f} "
            f"A{r2} {r2} 0 0 0 {p1[0]:.1f} {p1[1]:.1f} Z")


def emote_nap():
    c = "#9FB8D8"
    return c, [
        ("p", _crescent(430, 570, 270, 560, 470, 230), c),
        ("t", 640, 470, 150, "Z", "#FFFFFF"),
        ("t", 745, 340, 190, "Z", "#FFFFFF"),
        ("t", 600, 270, 110, "z", "#FFFFFF"),
    ]


def emote_meditate():
    c = "#B8E0FF"
    petal = "M0 0 C70 -80 70 -230 0 -330 C-70 -230 -70 -80 0 0 Z"
    back = [g(f"translate(512 720) rotate({a})", [("p", petal, "#8CC6F0")]) for a in (-68, -36, 36, 68)]
    front = [g(f"translate(512 720) rotate({a}) scale(0.95)", [("p", petal, c)]) for a in (-18, 18)]
    rays = [("s", line([(512 + dx, 300), (512 + dx * 1.4, 180)]), "#E8F6FF", 24) for dx in (-90, 0, 90)]
    return c, rays + back + front + [
        g("translate(512 720)", [("p", petal, "#E0F2FF")]),
        ("p", "M300 760 Q512 700 724 760 Q512 840 300 760 Z", "#6FA8D8"),
    ]


def emote_jig():
    gold, boot = "#E8C25A", "#9A6A40"
    boot_shape = ("p", "M-70 -200 H70 V60 Q160 60 210 110 Q240 150 200 170 H-90 Q-100 100 -70 60 Z", boot)
    return gold, [
        ("s", "M300 830 Q400 760 500 830", "#E8D2B8", 30), ("s", "M370 900 Q450 850 530 900", "#E8D2B8", 26),
        g("translate(430 560) rotate(-18) scale(1.15)", [boot_shape,
                                                         ("f", line([(-70, -150), (70, -150)]), "#6A4428", 16)]),
        *note(700, 440, gold, s=1.05),
    ]


def emote_dance():
    c = "#FF8AC8"
    return c, [
        ("s", "M300 760 C200 640 300 520 420 520", "#FFD0E8", 30),
        ("s", "M730 760 C850 680 820 540 700 500", "#FFD0E8", 30),
        limb([(500, 690), (480, 870)], c), limb([(560, 690), (640, 790), (580, 830)], c),
        ("p", poly([(470, 540), (570, 540), (670, 710), (380, 710)]), c),
        limb([(520, 560), (520, 360)], c, 96),
        limb([(520, 380), (360, 320)], c), limb([(520, 380), (690, 290)], c),
        figure_head(530, 260, c),
    ]


def emote_dance2():
    c = "#5CC0FF"
    notes = [
        ("e", 380, 700, 75, 55, c, -22), ("e", 650, 640, 75, 55, c, -22),
        ("s", line([(440, 680), (440, 330)]), c, 34), ("s", line([(710, 620), (710, 270)]), c, 34),
        ("p", poly([(424, 300), (726, 240), (726, 320), (424, 380)]), c),
    ]
    waves = [("s", "M200 300 Q240 260 200 220", "#C8EAFF", 26), ("s", "M820 520 Q860 480 820 440", "#C8EAFF", 26),
             ("s", "M180 420 Q230 360 180 300", "#C8EAFF", 26), ("s", "M850 650 Q900 590 850 530", "#C8EAFF", 26)]
    return c, waves + [g("rotate(-8 512 512)", notes)]


def emote_dance3():
    c, skin, gold = "#9BE86A", "#F2E6C8", "#F2C14E"
    jingles = []
    for a in range(0, 360, 60):
        r = math.radians(a + 30)
        jingles.append(("e", 512 + 255 * math.cos(r), 450 + 255 * math.sin(r), 38, 30, gold, a + 30))
    return c, [
        ("s", "M440 650 C400 760 480 820 420 920", c, 40), ("s", "M580 650 C640 760 560 820 640 910", "#C8F5A8", 40),
        ("c", 512, 450, 260, c),
        ("c", 512, 450, 190, skin),
    ] + jingles


def emote_s1_breath():
    c = "#CFE3F2"
    cloud = [("c", x, y, r, c) for x, y, r in ((400, 520, 170), (560, 450, 190), (690, 560, 150), (520, 620, 160))]
    flake = [("f", d, "#4F8CC4", w) for _, d, _, w in snowflake(545, 530, 130, None, 18)]
    return c, cloud + [sparkle(230, 330, 46), sparkle(830, 330, 40), sparkle(260, 760, 34)] + flake


def emote_s1_brushfrost():
    c = "#A9C8E8"
    small = []
    for x, y, r in ((760, 330, 46), (840, 480, 36), (780, 620, 40), (880, 720, 28)):
        small += snowflake(x, y, r, "#DCEBFA", 16, branch=False)
    return c, [("s", "M180 760 C320 900 620 880 760 760", "#FFFFFF", 30)] + snowflake(430, 480, 250, c, 52) + small


EMOTES = {name: fn for name, fn in globals().items() if name.startswith("emote_") and callable(fn)}


# ------------------------------------------------------------------------------------------------ SVG
def _shape(el, mode):
    """SVG of one element for a layer: out (dark outline), fill, shade (black, clipped by the group), feat, high."""
    k = el[0]
    if k == "g":
        inner = "".join(_shape(e, mode) for e in el[2])
        return f'<g transform="{el[1]}">{inner}</g>' if inner else ""
    feat = k in ("f", "ff")
    if mode == "feat":
        if k == "f":
            return f'<path d="{el[1]}" fill="none" stroke="{el[2]}" stroke-width="{el[3]}" stroke-linecap="round" stroke-linejoin="round"/>'
        if k == "ff":
            return f'<path d="{el[1]}" fill="{el[2]}"/>'
        return ""
    if mode == "high":
        if k == "h" and el[3] > 0:
            return f'<path d="{el[1]}" fill="{el[2]}" opacity="{el[3]}"/>'
        return ""
    if feat or k == "h":
        return ""
    dark = mode in ("out", "shade")
    col = INK if mode == "out" else "#000000"
    extra = 2 * OUT if mode == "out" else 0
    if k == "s":
        c = col if dark else el[2]
        return (f'<path d="{el[1]}" fill="none" stroke="{c}" stroke-width="{el[3] + extra}" stroke-linecap="round" '
                f'stroke-linejoin="round"/>')
    if k == "t":
        _, x, y, size, text, fill = el
        c = col if dark else fill
        stroke = f' stroke="{INK}" stroke-width="{extra}" stroke-linejoin="round"' if mode == "out" else ""
        return (f'<text x="{x}" y="{y + size * 0.36:.1f}" font-family="DejaVu Sans" font-weight="bold" font-size="{size}" '
                f'text-anchor="middle" fill="{c}"{stroke}>{text}</text>')
    if k == "c":
        _, cx, cy, r, fill = el
        d = circ(cx, cy, r)
    elif k == "e":
        _, cx, cy, rx, ry, fill, rot = el
        body = f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx}" ry="{ry}" transform="rotate({rot} {cx:.1f} {cy:.1f})"'
        if mode == "out":
            return body + f' fill="{INK}" stroke="{INK}" stroke-width="{extra}"/>'
        return body + f' fill="{col if dark else fill}"/>'
    else:
        _, d, fill = el
    if mode == "out":
        return f'<path d="{d}" fill="{INK}" stroke="{INK}" stroke-width="{extra}" stroke-linejoin="round"/>'
    return f'<path d="{d}" fill="{col if dark else fill}"/>'


def svg(name):
    colour, items = EMOTES[name]()
    layers = {m: "".join(_shape(e, m) for e in items) for m in ("out", "fill", "shade", "feat", "high")}
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}" viewBox="0 0 {SIZE} {SIZE}">
<defs>
  <radialGradient id="bg" cx="50%" cy="50%" r="60%"><stop offset="0" stop-color="#22303F"/><stop offset="1" stop-color="{BG}"/></radialGradient>
  <radialGradient id="glow" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="{colour}" stop-opacity="0.42"/>
    <stop offset="0.55" stop-color="{colour}" stop-opacity="0.14"/><stop offset="1" stop-color="{colour}" stop-opacity="0"/></radialGradient>
  <clipPath id="half"><path d="M{SIZE} 0 L{SIZE} {SIZE} L0 {SIZE} Z"/></clipPath>
</defs>
<rect width="{SIZE}" height="{SIZE}" fill="url(#bg)"/>
<circle cx="512" cy="512" r="470" fill="url(#glow)"/>
<g>{layers["out"]}</g>
<g>{layers["fill"]}</g>
<g clip-path="url(#half)" opacity="{SHADE}">{layers["shade"]}</g>
<g>{layers["high"]}</g>
<g>{layers["feat"]}</g>
</svg>"""


def main():
    ap = argparse.ArgumentParser(description="Symboliczne ikony emotek (SVG -> PNG 1024).")
    ap.add_argument("out")
    ap.add_argument("--svg", action="store_true", help="zapisz też pliki .svg")
    ap.add_argument("--only", help="lista nazw po przecinku (emote_wave,emote_nod)")
    a = ap.parse_args()
    names = sorted(EMOTES) if not a.only else a.only.split(",")
    os.makedirs(a.out, exist_ok=True)
    for name in names:
        if name not in EMOTES:
            sys.exit(f"nieznana emotka {name}")
        text = svg(name)
        if a.svg:
            with open(os.path.join(a.out, name + ".svg"), "w", encoding="utf-8") as f:
                f.write(text)
        cairosvg.svg2png(bytestring=text.encode("utf-8"), write_to=os.path.join(a.out, name + ".png"),
                         output_width=SIZE, output_height=SIZE)
    print(f"{len(names)} ikon -> {a.out}")


if __name__ == "__main__":
    main()
