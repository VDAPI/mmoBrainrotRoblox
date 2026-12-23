import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ciezar  # noqa: E402

HEADER = """Meteor v1a (animacje.meteor, R01): the hook in the sky. 0.13: low, both hands on the weapon, the eyes on the sky. 0.23-0.31:
throws the hook up and stands on the toes, it bites. 0.4-0.5: hangs on it with the whole weight, the feet swing forward, the
sky does not give. 0.6 (hit): it breaks loose and he sits down with it, leaning back, both hands still up on the weapon.
0.77: one more tug, the weapon down to the lap. 0.86: holds. 0.98-1.09: rises, the feet come home one by one.
Main keys = wand (FORWARD mount: both fists over the head); variant staff (UPRIGHT mount: a pole held hand over hand).
Arms by ciezar.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.6, "lock": True, "smooth": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
RF, LF = dict(at=(0.55, -0.62), out=16), dict(at=(-0.62, -1.2), out=16)
air = lambda x, y, z, o=14, k=None: dict(air=(x, y, z), out=o, **({"knee": k} if k else {}))

ROWS = [
    (0.045, "softens, the left hand goes to the weapon", None, [-2, -3, 0, -0.07], [-4, -6, 0], (6, 0), R0, L0),
    (0.13, "low, both hands on the weapon at the right hip, the eyes on the sky", None, [-8, -10, -2, -0.5], [-18, -24, 0], (26, 0), R0, L0),
    (0.23, "throws the hook up", "in", [0, 6, 0, -0.02], [2, -12, 0], (38, 6), R0, L0),
    (0.31, "on the toes: it bites into the sky", "out", [3, 12, 0, 0.24], [9, -14, 0], (40, 8), air(0.4, -1.68, 0.1), air(-0.36, -1.66, 0.02)),
    (0.4, "hangs on it with the whole weight, the sky does not give", "out", [8, 18, 0, 0.14], [12, -16, 0], (36, 8), air(0.45, -1.62, -0.25), air(-0.45, -1.4, -0.7)),
    (0.5, "still nothing, only the body sinks, the feet find the ground", None, [12, 22, 0, -0.1], [14, -18, 0], (34, 8), RF, air(-0.58, -1.7, -1.1)),
    (0.6, "HIT: it breaks loose, he sits down with it", "in", [17, 26, 0, -0.78], [16, -18, 0], (22, 8), RF, LF),
    (0.67, "the weight sinks in", "out", [20, 26, 0, -0.84], [18, -18, 0], (24, 8), RF, LF),
    (0.77, "one more tug: the weapon torn down to the lap", "in", [6, 20, 0, -0.8], [-10, -14, 0], (12, 4), RF, LF),
    (0.86, "holds", "out", [4, 18, 0, -0.82], [-13, -14, 0], (8, 2), RF, LF),
    (0.98, "rises, the left foot comes back", None, [-1, 6, 0, -0.35], [-5, 2, 0], (4, 0), RF, air(-0.48, -1.7, -0.5)),
    (1.09, "stands", None, [0, 0, 0, -0.05], [-1, 0, 0], (0, 0), air(0.4, -1.82, -0.06), L0),
]
R = [
    dict(hand=(0.1, -1.3, -0.55), wand=(14, 0), staff=(80, 0), handS=(0.3, -1.1, -0.55)),
    dict(hand=(-0.1, -1.0, -0.8), wand=(20, -40), staff=(76, -20), handS=(0.1, -0.8, -0.8)),
    dict(hand=(-0.6, 0.2, -1.1), wand=(60, 0), staff=(80, 20), handS=(-0.4, -0.2, -0.95)),
    dict(hand=(-0.85, 1.0, -0.6), wand=(78, 15), staff=(74, 25), handS=(-0.55, -0.05, -0.95)),
    dict(hand=(-0.95, 0.95, -0.7), wand=(74, 25), staff=(71, 28), handS=(-0.58, -0.1, -0.95)),
    dict(hand=(-1.0, 0.9, -0.8), wand=(70, 28), staff=(68, 30), handS=(-0.6, -0.15, -0.95)),
    dict(hand=(-1.0, 0.7, -0.85), wand=(66, 30), staff=(64, 32), handS=(-0.6, -0.3, -0.95)),
    dict(hand=(-1.0, 0.65, -0.85), wand=(64, 30), staff=(62, 32), handS=(-0.6, -0.35, -0.95)),
    dict(hand=(-0.7, -0.75, -0.9), wand=(20, 20), staff=(65, 35), handS=(-0.08, -0.64, -0.8)),
    dict(hand=(-0.7, -0.85, -0.85), wand=(14, 20), staff=(62, 35), handS=(-0.08, -0.68, -0.78)),
    dict(hand=(0.0, -1.0, -0.8), wand=(18, 0), staff=(72, 5), handS=(0.15, -0.88, -0.9)),
    dict(hand=(0.16, -1.36, -0.5), wand=(10, -4), staff=(83, 0)),
]
L = [
    dict(hand=(0.2, -1.2, -0.7), handS=(0.3, -0.9, -0.9)),
    dict(on=-0.25, onS=0.35),
    dict(on=-0.3, onS=0.45),
    dict(on=-0.32, onS=0.45),
    dict(on=-0.32, onS=0.45),
    dict(on=-0.32, onS=0.45),
    dict(on=-0.32, onS=0.45),
    dict(on=-0.32, onS=0.45),
    dict(on=-0.3, onS=0.45),
    dict(on=-0.3, onS=0.45),
    dict(hand=(-0.1, -1.1, -0.8)),
    dict(hand=(-0.1, -1.45, -0.15)),
]
ARMS = {'W': {'r': [(3.2, 7.9, 4.2, 47.9, -31.1, -0.0), (17.6, 9.1, -23.9, 71.8, -39.8, -0.2), (66.4, -12.6, -51.9, 49.6, -60.0, -3.8), (53.4, -79.4, -142.0, 23.0, -60.0, 8.0), (47.9, -90.8, -139.6, 0.0, -59.1, 1.2), (53.1, -82.6, -125.9, 0.0, -59.1, 1.0), (59.2, -66.2, -102.8, 0.0, -57.2, 0.9), (60.0, -37.5, -72.6, 12.6, -60.0, -18.0), (35.6, 10.7, -17.9, 48.2, -60.0, -0.3), (39.1, 11.1, -18.6, 42.7, -59.9, -0.2), (8.8, -8.0, -1.2, 70.1, -54.8, -0.1), (2.4, -4.7, 4.4, 36.8, -28.2, -0.0)], 'l': [(4.6, -23.0, -11.7, 47.5, 1.2, 0.0), (62.4, -58.3, 0.6, 0.4, -3.0, -0.5), (66.6, -74.2, -25.6, 27.1, 0.5, 0.1), (58.9, -83.5, -39.4, 74.9, 1.6, 0.1), (53.9, -89.6, -48.9, 62.6, 1.3, -0.0), (51.9, -74.9, -30.3, 59.6, 1.3, 0.1), (49.5, -67.5, -18.8, 47.7, 1.1, 0.1), (41.2, -69.8, -19.8, 50.0, 1.1, 0.1), (60.8, -79.8, -16.1, 0.0, -2.0, -0.0), (61.8, -66.3, -4.5, 0.0, -2.4, -0.5), (45.0, -37.7, -23.7, 0.0, -60.0, 0.4), (11.5, -19.3, -5.4, 0.0, -44.3, -1.1)]}, 'S': {'r': [(-75.0, 111.3, 42.4, 64.4, 17.3, -12.9), (-125.8, 180.0, 29.6, 72.7, 38.7, 9.5), (-131.7, 180.0, 34.4, 73.8, 60.0, 22.7), (-125.4, 180.0, 34.0, 72.3, 60.0, 22.8), (-116.5, 180.0, 36.5, 81.1, 60.0, 22.9), (-101.6, 180.0, 34.6, 75.7, 60.0, 16.8), (-72.5, 135.3, 59.6, 70.4, 60.0, -11.2), (-100.7, 54.2, 161.5, 74.0, 60.0, 18.1), (-66.0, 4.6, 175.8, 79.6, 52.7, -14.5), (-64.7, 4.6, 179.1, 78.0, 53.7, -14.1), (-30.6, 49.1, 70.4, 61.5, 3.9, -60.0), (16.7, 36.8, 20.9, 0.0, -23.4, -22.9)], 'l': [(4.1, 18.1, 28.8, 63.8, 1.6, 0.1), (15.9, 30.7, 88.4, 0.2, -2.2, -0.3), (13.2, 33.8, 94.2, 0.2, -2.3, -0.3), (11.6, 33.5, 91.1, 0.2, -2.2, -0.3), (3.9, 30.8, 83.5, 0.0, -2.2, -0.3), (-2.1, 31.1, 77.4, 0.0, -2.2, -0.3), (-24.5, 37.3, 67.8, 0.0, -2.5, -0.3), (-30.0, 38.5, 64.2, 0.0, -2.4, -0.3), (21.4, 26.4, 85.4, 0.2, -2.5, -0.3), (18.1, 27.8, 86.4, 0.3, -2.3, -0.4), (2.0, 24.6, 21.3, 54.8, 1.4, 0.0), (-15.4, 1.6, -3.6, 34.6, 1.0, -0.0)]}}
KEYS = ciezar.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": ciezar.keys(ROWS, ARMS.get("S"))}]
