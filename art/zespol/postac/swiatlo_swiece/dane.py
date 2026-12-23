"""The numbers of the five candles (studs, degrees) and of their arc; no bpy. Order: left shoulder -> over the head ->
right shoulder as seen from behind."""
import math

FLAME = "#FFC070"  # one Neon part; Neon whitens it by itself towards the #FFC878 of the light
LIGHT = "#FFC878"

PLATE = ((0.34, -0.05, 0.10), (0.86, -0.02, 0.35), (1.0, 0.055, 0.55), (0.9, 0.06, 0.62), (0.52, 0.004, 0.95))
CUP = ((0.42, -0.11, 0.10), (0.8, -0.05, 0.35), (1.0, 0.09, 0.55), (0.88, 0.09, 0.62), (0.6, 0.004, 0.95))


def _dish(r, turn, prof=PLATE, seg=9, spike=0.07, ear=None):
    return {"r": r, "turn": turn, "prof": prof, "seg": seg, "spike": spike, "ear": ear}


def _paper(tile, at, length, blow, twist, w=0.17, seg=3):
    """A strip folded over the lip of the dish; `at` = the middle of one of the lip's straight edges, so it lies flat."""
    return {"tile": tile, "at": at, "len": length, "blow": blow, "twist": twist, "w": w, "seg": seg}


L4, L5 = (0.0, 0.3, 0.7, 1.0), (0.0, 0.16, 0.42, 0.74, 1.0)

# drips: (angle, start as a share of the rim, end height, width, thickness)
VARIANTS = {
    # b: thick pilgrims' candles, melted low on one side, wax hanging from under them
    "b": [
        dict(h=0.45, r=0.175, foot=0.10, rough=0.03, lean=(0.02, 0.01), melt=215, dip=0.24, seg=8, levels=L4,
             wick=(0.03, 0.01), flame=0.5, flick=(0.05, 0.0), tone=1, mark="",
             drips=[(215, 1, 0.07, 0.13, 0.05), (330, 1, 0.2, 0.1, 0.04), (90, 1, 0.13, 0.11, 0.045)],
             dish=_dish(0.31, 0.4, seg=8), paper=_paper(0, 258.96, 0.44, 0.05, 0.3)),
        dict(h=0.72, r=0.14, foot=0.02, rough=0.035, lean=(-0.05, 0.02), melt=20, dip=0.14, seg=9, levels=L5,
             wick=(-0.02, 0.02), flame=0.52, flick=(-0.05, 0.0), tone=2, mark="godziny",
             drips=[(20, 1, -0.045, 0.12, 0.045), (120, 1, 0.3, 0.1, 0.04), (205, 1, 0.04, 0.10, 0.04), (285, 1, 0.12, 0.11, 0.045)]),
        dict(h=0.9, r=0.155, foot=0.12, rough=0.03, lean=(0.03, 0.02), melt=232, dip=0.13, seg=8, levels=L4,
             wick=(0.02, -0.02), flame=0.58, flick=(0.04, 0.0), tone=0, mark="slonce",
             drips=[(232, 1, 0.20, 0.12, 0.045), (30, 1, 0.42, 0.1, 0.04), (140, 1, 0.12, 0.12, 0.05)],
             dish=_dish(0.31, 2.1, CUP, seg=8), paper=_paper(1, 303.96, 0.36, 0.05, 0.25, w=0.18)),
        dict(h=0.58, r=0.16, foot=0.02, rough=0.04, lean=(0.06, 0.0), melt=160, dip=0.2, seg=9, levels=L5,
             wick=(0.02, 0.02), flame=0.5, flick=(0.05, 0.0), tone=1, mark="",
             drips=[(160, 1, -0.045, 0.13, 0.05), (265, 1, 0.16, 0.11, 0.045), (350, 1, 0.05, 0.11, 0.045), (70, 1, 0.28, 0.1, 0.04)]),
        dict(h=0.64, r=0.135, foot=0.16, rough=0.03, lean=(-0.03, 0.01), melt=325, dip=0.16, seg=8, levels=L4,
             wick=(-0.03, 0.0), flame=0.5, flick=(-0.05, 0.0), tone=0, mark="",
             drips=[(325, 1, 0.1, 0.12, 0.045), (200, 1, 0.32, 0.1, 0.04), (90, 1, 0.18, 0.11, 0.045)],
             dish=_dish(0.29, 4.0, seg=8), paper=_paper(2, 303.96, 0.4, 0.05, -0.3)),
    ],
}

# The arc: where the flames stand (studs in the game's root frame: x right, y up, z back). A steep arch from shoulder to
# shoulder: from the game's camera (35 degrees down) a candle right behind the head hides it, so the third one stands high
# and close; the second and fourth clear the Iron Lord's horns.
FLAMES = ((-2.15, 1.36, 1.5), (-1.58, 3.12, 1.5), (0.03, 4.1, 1.05), (1.6, 3.1, 1.5), (2.1, 1.42, 1.4))
BOB, BOB_PERIOD, SWAY, SWAY_PERIOD, FOLLOW, TILT = 0.12, 3.6, 3, 5.2, 0.4, 12
GUST = dict(every=0.5, of=12, hold=0.48, glow=-0.9)  # one candle after another, once in six seconds


def seats(report):
    """The `at` of each piece: its flame on its place in the arc."""
    return [[x, round(y - r["plomien_nad_srodkiem"], 2), z] for (x, y, z), r in zip(FLAMES, report)]


def pose(i, seat, t, vx=0.0, vz=0.0):
    """Logic/LightMotion of a hover on a character moving at vx, vz (shares of a full run): x, y, z, pitch, roll, glow."""
    ph = i * 0.17
    y = seat[1] + BOB * math.sin(math.tau * (t / BOB_PERIOD - ph))
    roll = math.radians(SWAY) * math.sin(math.tau * (t / SWAY_PERIOD - ph)) + vx * math.radians(TILT)
    glow = 0.0
    if int(t // GUST["every"]) % GUST["of"] == i and t % GUST["every"] < GUST["hold"]:
        glow = GUST["glow"] * math.sin(math.pi * (t % GUST["every"]) / GUST["hold"]) ** 2
    return seat[0] - vx * FOLLOW, y, seat[2] - vz * FOLLOW, -vz * math.radians(TILT), roll, glow
