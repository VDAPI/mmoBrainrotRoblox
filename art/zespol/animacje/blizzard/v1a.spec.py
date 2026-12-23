import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zamiec  # noqa: E402

HEADER = """Blizzard v1a (animacje.blizzard, R01): the wind takes him. Three gusts, each wider than the one before.
0.15: a small sway left. 0.38: carried far to the right, the left foot in the air. 0.55 (hit): the gale tears across the
circle, weapon and arms stream out to the left. 0.71: the wind turns over his head. 0.82: the widest gust, down to the right.
0.96-1.06: rises, the feet come home.
Main keys = wand (FORWARD mount: prolongs the arm); variant staff (UPRIGHT mount: level across the chest).
Arms by meteor/ciezar.py, feet by zamiec.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.55, "lock": True, "smooth": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
RK, LK = dict(at=(1.15, 0.3), out=28), dict(at=(-1.1, -0.3), out=30)
air = lambda x, y, z, o=14, k=None: dict(air=(x, y, z), out=o, **({"knee": k} if k else {}))

ROWS = [
    (0.06, "softens", None, [-1, 5, 2, -0.12], [-5, 6, 2], (0, 0), R0, L0),
    (0.15, "the first breath of wind: a small sway to the left", None, [-3, 12, 7, -0.3], [-8, 14, 6], (0, 0), air(0.62, -1.52, 0.1), L0),
    (0.26, "it turns: carried to the right, the right foot plants wide", None, [-3, -10, -8, -0.42], [-6, -14, -7], (0, 0), RK, air(-0.55, -1.52, -0.02)),
    (0.38, "leans far to the right, the wind behind him", None, [-2, -24, -17, -0.5], [-3, -30, -12], (0, 0), RK, air(-0.95, -1.45, -0.15)),
    (0.47, "the hips go first, the left foot falls", None, [-5, 4, 0, -0.42], [-8, -8, 0], (0, 0), RK, air(-1.08, -1.68, -0.3)),
    (0.55, "HIT: the gale tears across the circle, both arms stream out to the left", "linear", [0, 13, 15, -0.45], [0, 16, 14], (0, 0), RK, LK),
    (0.61, "it drags him on", "out", [0, 16, 18, -0.5], [0, 20, 17], (0, 0), RK, LK),
    (0.71, "the wind turns over his head", None, [3, 6, 2, -0.3], [8, 6, 0], (10, 0), RK, LK),
    (0.82, "the widest gust: down to the right", None, [-5, -26, -20, -0.62], [-12, -28, -16], (0, 0), RK, LK),
    (0.89, "holds against it", "out", [-5, -28, -21, -0.64], [-13, -30, -17], (0, 0), RK, LK),
    (0.96, "rises, the left foot comes home", None, [-3, -8, -6, -0.35], [-7, -10, -5], (0, 0), RK, air(-0.7, -1.5, -0.12)),
    (1.02, "the right foot follows", None, [-1, -2, -1, -0.16], [-4, -2, -1], (0, 0), air(0.6, -1.6, 0.08), L0),
    (1.06, "stands", None, [0, 0, 0, -0.02], [-2, 0, 0], (0, 0), R0, L0),
]
R = [
    dict(hand=(0.1, -1.2, -0.7), wand=(5, 10), staff=(78, 20), handS=(0.15, -1.1, -0.6)),
    dict(hand=(-0.35, -0.95, -0.85), wand=(5, 40), staff=(56, 55), handS=(0.05, -0.95, -0.7)),
    dict(hand=(0.6, -0.95, -0.75), wand=(5, -40), staff=(60, -40), handS=(0.55, -0.9, -0.5)),
    dict(hand=(1.25, -0.25, 0.1), wand=(15, -95), staff=(38, -92), handS=(0.95, -0.75, 0.15)),
    dict(hand=(0.75, -0.5, -1.0), wand=(12, -30), staff=(30, -15), handS=(0.6, -0.9, -0.4)),
    dict(hand=(-1.0, 0.05, -0.9), wand=(12, 74), staff=(20, 74), handS=(-0.1, -0.4, -0.9)),
    dict(hand=(-1.1, 0.15, -0.8), wand=(18, 82), staff=(24, 80), handS=(-0.15, -0.35, -0.9)),
    dict(hand=(0.25, 1.15, -0.6), wand=(70, 60), staff=(66, 45), handS=(0.4, -0.4, -0.9)),
    dict(hand=(1.3, -0.15, 0.15), wand=(14, -100), staff=(26, -95), handS=(0.95, -0.75, 0.2)),
    dict(hand=(1.3, -0.2, 0.2), wand=(8, -104), staff=(20, -98), handS=(0.95, -0.75, 0.25)),
    dict(hand=(0.8, -0.95, -0.5), wand=(5, -50), staff=(56, -70), handS=(0.7, -0.9, -0.3)),
    dict(hand=(0.35, -1.25, -0.5), wand=(5, -15), staff=(75, -30), handS=(0.3, -1.1, -0.5)),
    dict(hand=(0.15, -1.3, -0.5), wand=(5, -4), staff=(80, -10), handS=(0.15, -1.15, -0.55)),
]
L = [
    dict(hand=(-0.2, -1.35, -0.3)),
    dict(hand=(-0.9, -1.0, -0.3)),
    dict(hand=(0.05, -1.15, -0.75)),
    dict(hand=(0.9, -0.4, -0.85)),
    dict(hand=(-0.1, -0.4, -1.25)),
    dict(hand=(-1.3, 0.55, 0.0)),
    dict(hand=(-1.25, 0.7, 0.05)),
    dict(hand=(-0.5, 1.3, -0.4)),
    dict(hand=(0.75, 0.3, -1.05)),
    dict(hand=(0.9, 0.1, -0.95)),
    dict(hand=(0.1, -1.0, -0.9)),
    dict(hand=(-0.1, -1.3, -0.5)),
    dict(hand=(-0.1, -1.42, -0.2)),
]
FEET = [(0.03, R0, L0), (0.11, None, L0), (0.205, None, dict(at=(-0.36, 0), out=10)), (0.32, RK, None), (0.425, RK, None), (0.51, RK, None), (0.66, RK, LK), (0.765, RK, LK),
        (0.925, RK, None), (0.99, None, L0)]
ARMS = {'W': {'r': [(12.0, -1.5, 5.5, 48.5, -49.2, -0.0), (32.4, 12.7, 4.6, 50.0, -60.0, 6.9), (42.5, -11.9, 2.8, 38.1, -60.0, 33.7), (106.0, -30.6, 0.1, 0.0, -60.0, 60.0), (80.0, -55.9, -31.6, 3.6, -60.0, 46.0), (122.2, -49.2, -68.3, 0.0, -60.0, 58.2), (121.5, -36.1, -49.1, 0.0, -60.0, 53.3), (150.4, -66.3, -31.1, 0.0, -60.0, 53.5), (127.9, 1.8, 24.0, 0.1, -60.0, 57.1), (126.2, 2.7, 24.2, 0.0, -60.0, 59.1), (65.4, -20.2, 14.0, 0.0, -46.6, 20.0), (4.7, -11.8, 9.6, 50.5, -44.8, 0.0), (-1.7, -4.7, 4.3, 49.4, -40.6, -0.0)], 'l': [(-10.9, 5.4, -8.3, 48.7, 1.3, -0.0), (10.5, 3.5, -43.5, 52.2, 1.3, -0.2), (7.2, -0.2, 0.5, 53.1, 1.3, 0.0), (40.8, 6.7, 6.0, 65.0, 1.5, 0.0), (44.5, 10.2, 3.0, 62.7, 1.5, -0.0), (110.5, 26.2, -18.2, 46.3, 0.9, -0.1), (122.6, 18.0, -10.2, 41.7, 0.8, -0.1), (121.7, 13.1, -7.4, 38.2, 0.7, -0.1), (73.1, 32.9, -1.7, 61.6, 1.4, -0.1), (67.6, 13.2, -16.6, 63.2, 1.5, -0.1), (14.8, 0.4, -0.2, 57.3, 1.4, 0.0), (-5.9, 2.0, -2.9, 48.9, 1.3, -0.0), (-16.0, 1.9, -3.6, 40.4, 1.1, -0.0)]}, 'S': {'r': [(-8.5, 24.8, 32.2, 65.4, -60.0, -36.1), (-39.5, 52.2, 69.3, 73.4, -4.7, -60.0), (-106.4, 109.4, 49.5, 61.0, 54.3, 0.5), (-125.9, 110.9, 29.0, 75.7, 60.0, 2.0), (-96.9, 104.1, 40.3, 74.0, 60.0, -12.9), (-123.6, 143.6, 45.2, 90.1, 60.0, -4.4), (-126.5, 139.4, 47.2, 88.5, 60.0, 5.1), (-118.6, 108.1, 51.7, 71.9, 59.5, -1.8), (-141.6, 112.0, 32.7, 85.6, 60.0, 15.1), (-140.4, 115.8, 27.0, 87.1, 60.0, 9.1), (-99.5, 115.7, 17.0, 57.6, 60.0, 6.0), (-74.8, 102.8, 40.1, 65.5, 22.3, -11.1), (-9.5, 22.4, 24.7, 63.5, -60.0, -29.1)], 'l': [(-10.9, 5.4, -8.3, 48.7, 1.3, -0.0), (10.5, 3.5, -43.5, 52.2, 1.3, -0.2), (7.2, -0.2, 0.5, 53.1, 1.3, 0.0), (40.8, 6.7, 6.0, 65.0, 1.5, 0.0), (44.5, 10.2, 3.0, 62.7, 1.5, -0.0), (110.5, 26.2, -18.2, 46.3, 0.9, -0.1), (122.6, 18.0, -10.2, 41.7, 0.8, -0.1), (121.7, 13.1, -7.4, 38.2, 0.7, -0.1), (73.1, 32.9, -1.7, 61.6, 1.4, -0.1), (67.6, 13.2, -16.6, 63.2, 1.5, -0.1), (14.8, 0.4, -0.2, 57.3, 1.4, 0.0), (-5.9, 2.0, -2.9, 48.9, 1.3, -0.0), (-16.0, 1.9, -3.6, 40.4, 1.1, -0.0)]}}
KEYS = zamiec.ground(zamiec.keys(ROWS, ARMS.get("W")), FEET)
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": zamiec.ground(zamiec.keys(ROWS, ARMS.get("S")), FEET)}]
