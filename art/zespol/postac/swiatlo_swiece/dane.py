"""The numbers of the five candles (studs, degrees) and of their arc; no bpy. Order: left shoulder -> over the head ->
right shoulder as seen from behind."""
import math

FLAME, CORE, FLAME_ALPHA = "#FFA840", "#FFF0C4", 0.35
LIGHT = "#FFC878"

PLATE = ((0.34, -0.05, 0.10), (0.86, -0.02, 0.35), (1.0, 0.055, 0.55), (0.9, 0.06, 0.62), (0.52, 0.004, 0.95))
CUP = ((0.42, -0.11, 0.10), (0.8, -0.05, 0.35), (1.0, 0.09, 0.55), (0.88, 0.09, 0.62), (0.6, 0.004, 0.95))


def _dish(r, turn, prof=PLATE, seg=9, spike=0.07, ear=None):
    return {"r": r, "turn": turn, "prof": prof, "seg": seg, "spike": spike, "ear": ear}


def _paper(tile, at, r, z, length, blow, twist, w=0.17, seg=4):
    return {"tile": tile, "at": at, "r": r, "z": z, "len": length, "blow": blow, "twist": twist, "w": w, "seg": seg}


L4, L5 = (0.0, 0.3, 0.7, 1.0), (0.0, 0.16, 0.42, 0.74, 1.0)

# drips: (angle, start as a share of the rim, end height, width, thickness)
VARIANTS = {
    # a: thin church tapers in chamber candlesticks
    "a": [
        dict(h=0.62, r=0.085, foot=0.25, rough=0.02, lean=(0.03, 0), melt=200, dip=0.08, seg=7, levels=L4, wick=(0.02, 0.01),
             flame=0.34, flick=(0.03, 0), tone=0, mark="",
             drips=[(200, 1, 0.16, 0.07, 0.03), (320, 1, 0.34, 0.06, 0.026)],
             dish=_dish(0.22, 0.4, ear=180, seg=8), paper=_paper(0, 60, 0.2, 0.0, 0.42, 0.05, 0.4)),
        dict(h=0.86, r=0.08, foot=0.1, rough=0.02, lean=(-0.05, 0.02), melt=40, dip=0.1, seg=8, levels=L5, wick=(0.02, 0),
             flame=0.36, flick=(-0.03, 0), tone=1, mark="",
             drips=[(40, 1, 0.3, 0.07, 0.03), (150, 1, 0.52, 0.06, 0.03), (280, 1, -0.14, 0.07, 0.03), (90, .6, -0.08, .06, .03)]),
        dict(h=0.9, r=0.09, foot=0.2, rough=0.02, lean=(0.0, 0.03), melt=270, dip=0.09, seg=7, levels=L4, wick=(0, 0.02),
             flame=0.4, flick=(0.02, 0), tone=0, mark="",
             drips=[(270, 1, 0.2, 0.08, 0.03), (70, 1, 0.4, 0.07, 0.03)],
             dish=_dish(0.24, 2.1, seg=9), paper=_paper(1, 270, 0.22, 0.0, 0.5, 0.06, 0.3)),
        dict(h=0.7, r=0.082, foot=0.1, rough=0.02, lean=(0.05, 0.02), melt=140, dip=0.1, seg=8, levels=L5, wick=(-0.02, 0),
             flame=0.35, flick=(0.03, 0), tone=2, mark="",
             drips=[(140, 1, 0.2, 0.07, 0.03), (250, 1, 0.4, 0.06, 0.03), (20, 1, -0.16, 0.07, 0.03), (310, .7, -0.07, .06, .03)]),
        dict(h=0.5, r=0.088, foot=0.25, rough=0.02, lean=(-0.03, 0), melt=330, dip=0.08, seg=7, levels=L4, wick=(0.02, 0),
             flame=0.34, flick=(-0.03, 0), tone=1, mark="",
             drips=[(330, 1, 0.12, 0.07, 0.03), (100, 1, 0.26, 0.06, 0.026)],
             dish=_dish(0.22, 4.0, ear=0, seg=8), paper=_paper(2, 120, 0.2, 0.0, 0.4, 0.05, -0.4)),
    ],
    # b: thick pilgrims' candles, melted low on one side, wax hanging from under them
    "b": [
        dict(h=0.45, r=0.175, foot=0.10, rough=0.03, lean=(0.02, 0.01), melt=215, dip=0.24, seg=8, levels=L4,
             wick=(0.03, 0.01), flame=0.5, flick=(0.05, 0.0), tone=1, mark="",
             drips=[(215, 1, 0.07, 0.13, 0.05), (330, 1, 0.2, 0.1, 0.04), (90, 1, 0.13, 0.11, 0.045)],
             dish=_dish(0.31, 0.4, seg=8), paper=_paper(0, 255, 0.3, -0.01, 0.46, 0.06, 0.35, seg=3)),
        dict(h=0.72, r=0.14, foot=0.02, rough=0.035, lean=(-0.05, 0.02), melt=20, dip=0.14, seg=9, levels=L5,
             wick=(-0.02, 0.02), flame=0.52, flick=(-0.05, 0.0), tone=2, mark="godziny",
             drips=[(20, 1, -0.17, 0.12, 0.045), (120, 1, 0.3, 0.1, 0.04), (205, 1, -0.10, 0.10, 0.04), (285, 1, 0.12, 0.11, 0.045)]),
        dict(h=0.9, r=0.155, foot=0.12, rough=0.03, lean=(0.03, 0.02), melt=232, dip=0.13, seg=8, levels=L4,
             wick=(0.02, -0.02), flame=0.58, flick=(0.04, 0.0), tone=0, mark="slonce",
             drips=[(232, 1, 0.20, 0.12, 0.045), (30, 1, 0.42, 0.1, 0.04), (140, 1, 0.12, 0.12, 0.05)],
             dish=_dish(0.31, 2.1, CUP, seg=8), paper=_paper(1, 75, 0.3, -0.01, 0.44, 0.06, 0.3, w=0.18, seg=3)),
        dict(h=0.58, r=0.16, foot=0.02, rough=0.04, lean=(0.06, 0.0), melt=160, dip=0.2, seg=9, levels=L5,
             wick=(0.02, 0.02), flame=0.5, flick=(0.05, 0.0), tone=1, mark="",
             drips=[(160, 1, -0.2, 0.13, 0.05), (265, 1, 0.16, 0.11, 0.045), (350, 1, -0.09, 0.11, 0.045), (70, 1, 0.28, 0.1, 0.04)]),
        dict(h=0.64, r=0.135, foot=0.16, rough=0.03, lean=(-0.03, 0.01), melt=325, dip=0.16, seg=8, levels=L4,
             wick=(-0.03, 0.0), flame=0.5, flick=(-0.05, 0.0), tone=0, mark="",
             drips=[(325, 1, 0.1, 0.12, 0.045), (200, 1, 0.32, 0.1, 0.04), (90, 1, 0.18, 0.11, 0.045)],
             dish=_dish(0.29, 4.0, seg=8), paper=_paper(2, 300, 0.3, -0.01, 0.42, 0.06, -0.35, seg=3)),
    ],
}

# The arc: the flames stand on a circle round a point at the nape, behind every hat, cape and horn.
RADIUS, CENTRE_Y, BACK = 1.9, 1.5, 1.4  # studs in the game's root frame (y up, z back)
ANGLES = (-94, -46, 1, 48, 92)  # from straight up, to the character's right
DEEP = (0.0, 0.1, 0.25, 0.1, 0.0)
BOB, BOB_PERIOD, SWAY, SWAY_PERIOD, FOLLOW, TILT = 0.12, 3.6, 3, 5.2, 0.55, 12
GUST = dict(every=0.5, of=12, hold=0.48, glow=-0.9)  # one candle after another, once in six seconds


def seats(report):
    """The `at` of each piece: its flame on the circle."""
    out = []
    for a, deep, r in zip(ANGLES, DEEP, report):
        up = r["plomien_nad_srodkiem"]
        out.append([round(RADIUS * math.sin(math.radians(a)), 2),
                    round(CENTRE_Y + RADIUS * math.cos(math.radians(a)) - up, 2), BACK + deep])
    return out


def pose(i, seat, t):
    """Logic/LightMotion of a hover, standing: (x, y, z, roll), glow."""
    ph = i * 0.17
    y = seat[1] + BOB * math.sin(math.tau * (t / BOB_PERIOD - ph))
    roll = math.radians(SWAY) * math.sin(math.tau * (t / SWAY_PERIOD - ph))
    glow = 0.0
    if int(t // GUST["every"]) % GUST["of"] == i and t % GUST["every"] < GUST["hold"]:
        glow = GUST["glow"] * math.sin(math.pi * (t % GUST["every"]) / GUST["hold"]) ** 2
    return seat[0], y, seat[2], roll, glow
