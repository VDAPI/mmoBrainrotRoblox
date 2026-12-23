import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../stormArmor"))
import burza  # noqa: E402

HEADER = """Seal Cage v1b (animacje.sealCage, R01): the chain. 0.065-0.205: a stride, the left hand thrown far out in front
for the chain, the weapon back. 0.34 (hit): the chain yanked down behind the hip, the elbow far back, leaning back against the braced right leg,
the weapon pinned on the circle. 0.42: held taut. 0.55: the chain staked down, the fist low beside the back foot.
0.69-0.80: lets go, the feet back one after the other.
Main keys = wand (FORWARD mount), variant staff (UPRIGHT mount). Arms by wovenShields/splot.py (stormArmor/burza.py), then
tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.34, "lock": True, "smooth": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
R, L = dict(at=(0.78, -1.02), out=2), dict(at=(-0.82, 0.72), out=48)
ROWS = [
    (0.065, "the weapon drops back, the left hand comes forward", "linear", [-1, -4, 0, -0.1], [-3, -6, 0], (-2, 0), R0, L0),
    (0.135, "the left hand flies out for the chain, the right foot strides", "linear", [-6, -14, 0, -0.16], [-12, -14, 0], (-6, 0), dict(air=(0.65, -1.6, -0.5), out=8), dict(at=(-0.42, 0.06), out=20)),
    (0.205, "the chain caught far in front, the weight thrown forward", None, [-10, -18, 0, -0.42], [-18, -18, 0], (-8, 0), R, dict(air=(-0.64, -1.55, 0.36), out=40)),
    (0.34, "HIT: yanked taut past the hip, leaning back against the braced leg, the weapon pinned on the circle", "in", [11, 18, 1, -0.24], [13, 18, 1], (0, 0), R, L),
    (0.42, "held taut", "out", [13, 20, 1, -0.32], [15, 20, 2], (0, 0), R, L),
    (0.55, "the chain staked down: the fist driven low beside the back foot", None, [7, 16, -4, -0.52], [3, 16, -9], (0, 0), R, L),
    (0.69, "lets go, comes up", None, [2, 7, 0, -0.2], [2, 5, 0], (0, 0), dict(air=(0.6, -1.64, -0.55), out=6), dict(air=(-0.62, -1.74, 0.42), out=30)),
    (0.8, "stands", None, [0, 0, 0, -0.05], [-1, 0, 0], (0, 0), dict(air=(0.4, -1.85, -0.12), out=6), dict(air=(-0.42, -1.84, 0.04), out=12)),
]
RS = [dict(hand=(1.35, 0.1, -0.5), aim=(85, 0)), dict(hand=(1.55, 0.25, 0.1), aim=(78, -40)), dict(hand=(1.55, 0.35, 0.35), aim=(68, -50)),
      dict(hand=(1.5, 0.1, -0.15), aim=(37, -25)), dict(hand=(1.5, 0.05, -0.1), aim=(35, -25)), dict(hand=(1.5, 0.1, -0.5), aim=(42, -25)),
      dict(hand=(1.35, 0.5, -0.9), aim=(66, -20)), dict(hand=(1.1, 0.0, -0.6), aim=(83, 0))]
RW = [dict(hand=(1.35, 0.1, -0.4), aim=(25, -20)), dict(hand=(1.55, 0.3, 0.2), aim=(45, -30)), dict(hand=(1.55, 0.45, 0.45), aim=(55, -40)),
      dict(hand=(1.65, 1.35, -1.1), aim=(20, -20)), dict(hand=(1.65, 1.35, -1.1), aim=(17, -20)), dict(hand=(1.6, 1.05, -1.25), aim=(24, -20)),
      dict(hand=(1.35, 0.45, -0.9), aim=(15, -12)), dict(hand=(1.08, -0.06, -0.43), aim=(8, -8))]
LS = LW = [dict(hand=(-1.0, 0.4, -0.8)), dict(hand=(-1.0, 1.1, -1.4)), dict(hand=(-1.15, 1.0, -2.1)),
           dict(hand=(-1.45, 0.05, 1.0), elb=(-1.0, 0.8, 1.35)), dict(hand=(-1.42, -0.03, 1.1), elb=(-1.0, 0.75, 1.45)), dict(hand=(-1.5, -0.4, 0.55)),
           dict(hand=(-1.4, 0.1, 0.0)), dict(hand=(-1.05, -0.1, -0.15))]
ARMS = {'W': {'r': [(-5.2, -14.9, 6.6, 62.7, -28.1, 0.4), (-20.7, -35.8, 13.3, 95.3, -8.7, 2.6), (-21.2, -64.2, 4.7, 122.1, -18.7, 3.5), (30.8, 10.8, 75.7, 0.1, -59.7, 59.5), (6.6, 10.7, 81.0, 0.0, -59.9, 59.6), (14.7, 27.9, 109.7, 0.4, -60.0, 60.0), (16.6, -22.3, 8.0, 56.0, -59.9, 42.6), (0.7, -8.1, 0.7, 35.4, -27.0, 7.0)], 'l': [(-27.0, 11.9, -4.5, 96.0, 1.1, 0.3), (5.0, 54.7, -40.2, 130.4, 0.8, -0.3), (33.2, 25.4, -87.0, 71.7, -0.7, -0.3), (-80.8, -37.6, -49.0, 70.7, -0.7, -0.3), (-86.8, -57.6, -38.0, 70.7, 0.3, -0.3), (-0.8, -18.8, -20.1, 7.9, -1.5, -0.3), (-30.0, 21.9, -20.5, 76.0, 1.1, 0.3), (-20.4, 7.7, -3.2, 42.9, -0.6, -0.2)]}, 'S': {'r': [(-25.7, 48.2, 45.7, 55.8, -22.3, -40.1), (-51.8, 18.2, 82.9, 82.9, 4.5, -31.3), (-38.8, -38.8, 128.9, 109.9, 25.5, -29.3), (-119.5, -36.9, 109.2, 71.5, 48.8, -30.0), (-133.6, -28.5, 107.1, 74.1, 50.7, -17.2), (-144.4, 53.8, 56.4, 113.9, 47.0, 6.8), (-102.5, 97.1, 47.2, 66.5, 58.8, 4.0), (-41.8, 91.2, 34.9, 48.9, 1.5, -30.3)], 'l': [(-27.0, 11.9, -4.5, 96.0, 1.1, 0.3), (5.0, 54.7, -40.2, 130.4, 0.8, -0.3), (33.2, 25.4, -87.0, 71.7, -0.7, -0.3), (-80.8, -37.6, -49.0, 70.7, -0.7, -0.3), (-86.8, -57.6, -38.0, 70.7, 0.3, -0.3), (-0.8, -18.8, -20.1, 7.9, -1.5, -0.3), (-30.0, 21.9, -20.5, 76.0, 1.1, 0.3), (-20.4, 7.7, -3.2, 42.9, -0.6, -0.2)]}}
KEYS = burza.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": burza.keys(ROWS, ARMS.get("S"))}]
