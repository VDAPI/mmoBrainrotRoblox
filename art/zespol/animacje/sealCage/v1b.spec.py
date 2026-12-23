import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../stormArmor"))
import burza  # noqa: E402

HEADER = """Seal Cage v1b (animacje.sealCage, R01): the chain. 0.065-0.205: a stride, the left hand thrown far out in front
for the chain, the weapon back. 0.34 (hit): the chain yanked taut past the hip, leaning back against the braced right leg,
the weapon pinned on the circle. 0.42: held taut. 0.55: the chain staked down, the fist low beside the back foot.
0.69-0.80: lets go, the feet back one after the other.
Main keys = wand (FORWARD mount), variant staff (UPRIGHT mount). Arms by wovenShields/splot.py (stormArmor/burza.py), then
tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.34, "lock": True, "smooth": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
R, L = dict(at=(0.78, -1.02), out=2), dict(at=(-0.74, 0.32), out=58)
ROWS = [
    (0.065, "the weapon drops back, the left hand comes forward", "linear", [-1, -4, 0, -0.1], [-3, -6, 0], (-2, 0), R0, L0),
    (0.135, "the left hand flies out for the chain, the right foot strides", "linear", [-6, -14, 0, -0.16], [-12, -14, 0], (-6, 0), dict(air=(0.65, -1.6, -0.5), out=8), dict(at=(-0.42, 0.06), out=20)),
    (0.205, "the chain caught far in front, the weight thrown forward", None, [-10, -18, 0, -0.42], [-18, -18, 0], (-8, 0), R, dict(air=(-0.6, -1.5, 0.22), out=40)),
    (0.34, "HIT: yanked taut past the hip, leaning back against the braced leg, the weapon pinned on the circle", "in", [13, 18, 3, -0.32], [15, 18, 4], (0, 0), R, L),
    (0.42, "held taut", "out", [15, 20, 4, -0.4], [17, 20, 5], (0, 0), R, L),
    (0.55, "the chain staked down: the fist driven low beside the back foot", None, [7, 16, -4, -0.52], [3, 16, -9], (0, 0), R, L),
    (0.69, "lets go, comes up", None, [2, 7, 0, -0.2], [2, 5, 0], (0, 0), dict(air=(0.6, -1.64, -0.55), out=6), dict(at=(-0.7, 0.25), out=42)),
    (0.8, "stands", None, [0, 0, 0, -0.05], [-1, 0, 0], (0, 0), dict(air=(0.4, -1.85, -0.12), out=6), dict(air=(-0.42, -1.84, 0.04), out=12)),
]
RS = [dict(hand=(1.35, 0.1, -0.5), aim=(85, 0)), dict(hand=(1.55, 0.25, 0.1), aim=(78, -40)), dict(hand=(1.55, 0.35, 0.35), aim=(68, -50)),
      dict(hand=(1.6, 0.75, -0.75), aim=(40, -25)), dict(hand=(1.6, 0.7, -0.75), aim=(38, -25)), dict(hand=(1.55, 0.5, -0.9), aim=(44, -25)),
      dict(hand=(1.35, 0.5, -0.9), aim=(66, -20)), dict(hand=(1.1, 0.0, -0.6), aim=(83, 0))]
RW = [dict(hand=(1.35, 0.1, -0.4), aim=(25, -20)), dict(hand=(1.55, 0.3, 0.2), aim=(45, -30)), dict(hand=(1.55, 0.45, 0.45), aim=(55, -40)),
      dict(hand=(1.65, 1.35, -1.1), aim=(20, -20)), dict(hand=(1.65, 1.35, -1.1), aim=(17, -20)), dict(hand=(1.6, 1.05, -1.25), aim=(24, -20)),
      dict(hand=(1.35, 0.45, -0.9), aim=(15, -12)), dict(hand=(1.08, -0.06, -0.43), aim=(8, -8))]
LS = LW = [dict(hand=(-1.0, 0.4, -0.8)), dict(hand=(-1.0, 1.1, -1.4)), dict(hand=(-1.15, 1.0, -2.1)),
           dict(hand=(-1.95, 1.05, 0.7)), dict(hand=(-2.0, 0.95, 0.8)), dict(hand=(-1.6, -0.45, 0.45)),
           dict(hand=(-1.4, 0.1, 0.0)), dict(hand=(-1.05, -0.1, -0.15))]
ARMS = {'W': {'r': [(-5.2, -14.9, 6.6, 62.7, -28.1, 0.4), (-20.7, -35.8, 13.3, 95.3, -8.7, 2.6), (-21.2, -64.2, 4.7, 122.1, -18.7, 3.5), (34.3, 6.2, 66.3, 0.3, -59.7, 59.6), (7.6, 9.7, 73.0, 0.0, -59.9, 59.6), (14.7, 27.9, 109.7, 0.4, -60.0, 60.0), (16.6, -22.3, 8.0, 56.0, -59.9, 42.6), (0.7, -8.1, 0.7, 35.4, -27.0, 7.0)], 'l': [(-27.2, 13.8, -1.3, 96.1, 1.3, -0.5), (3.6, 53.1, -18.4, 130.3, 2.4, -0.5), (62.8, 51.8, -28.3, 72.1, -0.7, -0.5), (51.8, 25.3, -14.2, 55.4, -0.1, 0.3), (63.8, 20.3, -14.2, 34.4, 0.9, 0.3), (14.0, 37.9, -4.5, 12.0, -1.9, 0.3), (-27.1, 32.5, -13.8, 76.0, 1.2, -0.4), (-20.4, 7.7, -3.2, 42.9, -0.6, -0.2)]}, 'S': {'r': [(-60.4, 99.8, 39.4, 51.9, 14.0, -19.2), (-97.5, 107.1, 35.2, 79.5, 13.8, 11.0), (-135.4, 108.8, 24.4, 108.9, 27.0, 26.8), (-122.4, 45.8, 66.4, 98.9, 60.0, -8.2), (-125.4, 36.8, 73.4, 99.9, 60.0, -8.2), (-154.4, 81.8, 36.4, 116.9, 60.0, 0.8), (-103.7, 112.2, 31.7, 71.8, 56.7, 1.9), (-47.4, 112.8, 27.4, 42.9, 12.0, -22.2)], 'l': [(-27.2, 13.8, -1.3, 96.1, 1.3, -0.5), (3.6, 53.1, -18.4, 130.3, 2.4, -0.5), (62.8, 51.8, -28.3, 72.1, -0.7, -0.5), (51.8, 25.3, -14.2, 55.4, -0.1, 0.3), (63.8, 20.3, -14.2, 34.4, 0.9, 0.3), (14.0, 37.9, -4.5, 12.0, -1.9, 0.3), (-27.1, 32.5, -13.8, 76.0, 1.2, -0.4), (-20.4, 7.7, -3.2, 42.9, -0.6, -0.2)]}}
KEYS = burza.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": burza.keys(ROWS, ARMS.get("S"))}]
