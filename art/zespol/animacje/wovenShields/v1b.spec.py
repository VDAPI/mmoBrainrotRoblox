import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../stormArmor"))
import burza  # noqa: E402

HEADER = """Woven Shields v1b (animacje.wovenShields, R01): the spindle. 0.055-0.10: the weapon is laid across the body like a
spindle; 0.10-0.19: the left hand winds the thread once round its end, the body sinking low. 0.28 (hit): the legs drive up
and the hand draws the thread straight up overhead, the body tall, bent along it; the weapon stays below as its other end.
0.35: stretched to the last inch. 0.42-0.50: the arm falls open to the left with a step and casts the cloth wide over the
party, the weapon swings upright. 0.60-0.72: settles, the foot comes back.
Main keys = wand (FORWARD mount: at the hit it opens low to the right); variant staff (UPRIGHT mount: aslant, its head low on
the left). `run`: on the move the arms and the waist play it alone.
Arms by splot.py (stormArmor/burza.py; the staff's arm followed key by key from the first), then tools/anim/film/kin.py from
v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.28, "run": True, "smooth": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
R, L = dict(at=(0.46, 0.06), out=12), dict(at=(-0.46, -0.08), out=12)
RT, LT = dict(at=(0.42, 0.0), out=10), dict(at=(-0.42, 0.0), out=10)
RF, LF = dict(air=(0.37, -1.95, 0.0), out=8), dict(air=(-0.37, -1.95, 0.0), out=8)  # tall: straight legs, flat soles
LW2 = dict(at=(-0.8, -0.3), out=24)
ROWS = [
    (0.055, "the weapon tips to the left", "linear", [-1, 2, 0, -0.08], [-2, 3, 1], (-4, 4), R0, L0),
    (0.10, "the weapon laid across like a spindle, the left hand over its end", None, [-3, 4, 0, -0.22], [-6, 6, 2], (-10, 8), RT, L0),
    (0.15, "round the front", None, [-6, 6, 1, -0.45], [-12, 8, 4], (-16, 10), RT, LT),
    (0.19, "under it: the thread wound on, the body low", None, [-8, 8, 2, -0.62], [-19, 10, 6], (-18, 12), RT, LT),
    (0.24, "the legs drive up, the hand draws the thread", "linear", [-2, 3, 0, -0.17], [-4, 4, 0], (5, 8), RT, LT),
    (0.28, "HIT: the thread drawn straight up overhead, the body tall", "linear", [0, 0, 0, 0.0], [5, -2, -9], (18, 8), RF, LF),
    (0.35, "stretched to the last inch", "out", [0, 0, 0, 0.0], [6, -3, -11], (20, 8), RF, LF),
    (0.42, "the arm falls open to the left, the left foot steps out", None, [-1, 4, 1, -0.12], [0, 4, 0], (10, 12), RT, dict(air=(-0.64, -1.68, -0.2), out=18)),
    (0.50, "the cloth cast wide over the party", None, [-3, 8, 2, -0.38], [-8, 10, 4], (0, 12), RT, LW2),
    (0.60, "settles", None, [-2, 5, 1, -0.3], [-6, 6, 2], (0, 5), RT, LW2),
    (0.72, "stands", None, [0, 0, 0, -0.05], [-1, 0, 0], (0, 0), R0, dict(air=(-0.46, -1.76, -0.1), out=12)),
]
rest = dict(hand=(1.25, 0.05, -0.62), aim=(83, 0))
RS = [dict(hand=(1.25, 0.25, -1.0), aim=(66, 48)), dict(hand=(1.0, 0.55, -1.2), aim=(16, 76)), dict(hand=(0.6, 0.4, -1.2), aim=(-8, 76)), dict(hand=(0.6, 0.25, -1.3), aim=(-18, 78)),
      dict(hand=(0.75, 0.6, -1.15), aim=(-28, 78)), dict(hand=(0.9, 0.85, -1.05), aim=(-36, 80)), dict(hand=(0.92, 0.85, -1.05), aim=(-38, 80)),
      dict(hand=(1.05, 0.6, -1.05), aim=(8, 68)), dict(hand=(1.2, 0.35, -0.95), aim=(58, 50)), dict(hand=(1.25, 0.15, -0.75), aim=(78, 20)), rest]
RW = [dict(hand=(1.0, 0.15, -0.8), aim=(14, 22)), dict(hand=(0.7, 0.4, -1.1), aim=(12, 60)), dict(hand=(0.45, 0.3, -1.25), aim=(-5, 72)), dict(hand=(0.4, 0.2, -1.35), aim=(-15, 75)),
      dict(hand=(1.05, 0.3, -1.05), aim=(-32, 10)), dict(hand=(1.65, 0.25, -0.35), aim=(-32, -72)), dict(hand=(1.7, 0.22, -0.3), aim=(-30, -75)),
      dict(hand=(1.65, 0.3, -0.45), aim=(-12, -60)), dict(hand=(1.5, 0.25, -0.65), aim=(12, -40)), dict(hand=(1.3, 0.1, -0.6), aim=(12, -22)), dict(hand=(1.08, -0.06, -0.43), aim=(8, -8))]
left = [dict(hand=(-1.0, 0.4, -0.8)), dict(hand=(-0.95, 1.0, -0.95)), dict(hand=(-1.0, 0.35, -1.45)), dict(hand=(-1.0, -0.45, -1.1)), dict(hand=(-1.15, 1.65, -0.95)), dict(hand=(-0.7, 3.0, -0.15)),
        dict(hand=(-0.65, 3.05, -0.1)), dict(hand=(-1.95, 2.1, -0.45)), dict(hand=(-2.1, 0.75, -0.75)), dict(hand=(-1.75, 0.3, -0.75)), dict(hand=(-1.05, -0.1, -0.25))]
LS = LW = left
ARMS = {'W': {'r': [(1.0, 12.7, 13.5, 56.3, -39.4, -2.4), (-1.4, 33.8, 39.4, 87.4, -60.0, -10.0), (2.0, 40.9, 66.5, 82.0, -59.9, -59.7), (1.6, 26.8, 78.4, 93.4, -60.0, -60.0), (19.6, 52.8, 51.4, 0.4, -60.0, -60.0), (38.6, -67.2, 6.4, 0.4, -60.0, -60.0), (42.6, -76.2, 0.4, 0.4, -60.0, -56.0), (35.0, -54.1, 18.2, 11.6, -59.7, -37.7), (-4.4, -66.2, 15.4, 79.4, -60.0, -9.0), (-19.8, -40.7, 9.2, 87.3, -49.9, -1.7), (-6.0, -9.3, 3.5, 44.3, -29.4, -5.4)], 'l': [(-1.8, -2.8, -0.8, 74.5, 0.9, -0.1), (22.3, -13.5, -1.5, 102.9, 1.8, -0.1), (58.1, -13.1, 3.4, 46.6, -1.4, 0.3), (37.1, -14.8, 2.2, 49.5, -0.1, -0.0), (67.5, 6.5, 3.3, 87.1, 1.6, -0.5), (136.8, 11.0, -2.4, 44.5, -0.8, 0.2), (140.5, 20.5, -1.7, 39.1, -1.4, 0.5), (102.3, 24.6, -23.8, 42.6, 1.6, -0.5), (63.2, 17.1, -16.8, 51.7, -0.7, -0.1), (24.8, 16.6, -15.9, 60.0, 0.6, -0.3), (-8.8, 15.2, -0.8, 31.5, -0.1, -0.0)]}, 'S': {'r': [(-41.6, 63.7, 62.6, 49.8, -2.6, -60.0), (-94.1, 88.7, 80.6, 54.3, 48.9, -60.0), (-120.1, 121.2, 69.1, 83.8, 59.9, -44.5), (-142.1, 138.2, 62.1, 105.3, 59.9, -31.5), (-152.1, 133.7, 82.6, 95.3, 59.9, -42.0), (-159.1, 130.2, 94.6, 78.8, 59.9, -54.5), (-162.1, 128.2, 96.6, 72.8, 59.9, -57.5), (-129.1, 113.2, 86.1, 80.8, 59.9, -25.5), (-117.1, 98.7, 60.1, 85.8, 30.4, 4.5), (-101.1, 92.7, 56.1, 86.3, 14.4, 7.5), (-82.6, 95.7, 51.6, 77.8, 12.4, -8.0)], 'l': [(-1.8, -2.8, -0.8, 74.5, 0.9, -0.1), (22.3, -13.5, -1.5, 102.9, 1.8, -0.1), (58.1, -13.1, 3.4, 46.6, -1.4, 0.3), (37.1, -14.8, 2.2, 49.5, -0.1, -0.0), (67.5, 6.5, 3.3, 87.1, 1.6, -0.5), (136.8, 11.0, -2.4, 44.5, -0.8, 0.2), (140.5, 20.5, -1.7, 39.1, -1.4, 0.5), (102.3, 24.6, -23.8, 42.6, 1.6, -0.5), (63.2, 17.1, -16.8, 51.7, -0.7, -0.1), (24.8, 16.6, -15.9, 60.0, 0.6, -0.3), (-8.8, 15.2, -0.8, 31.5, -0.1, -0.0)]}}
KEYS = burza.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": burza.keys(ROWS, ARMS.get("S"))}]
