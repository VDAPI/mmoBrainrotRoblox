import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../meteor"))
import ciezar  # noqa: E402

HEADER = """Arcane Discharge v1b (animacje.arcaneDischarge, R01): the gates. 0.14-0.27: the mage opens up over the right leg,
both arms spread wide with the charges on them, the front foot off the ground. 0.33: the foot lands and the hips go first.
0.40 (hit / release): the arms swing shut in front and throw everything at the target, the open left palm beside the weapon, the
body one slant from the rear right foot to the hands. 0.46: the shot kicks the arms up, 0.54: pressed back down. 0.67: the
hands part, spent; 0.80 stands. Main keys = wand (FORWARD mount); variant staff (UPRIGHT mount: its head at the target).
Arms by meteor/ciezar.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.27, "hit": 0.4, "release": 0.4, "smooth": True, "run": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
RB = dict(at=(1.0, 0.85), out=34)
LF = dict(at=(-0.6, -0.95), out=10)
air = lambda x, y, z, k=None, o=10: dict(air=(x, y, z), out=o, **({"knee": k} if k else {}))
ROWS = [
    (0.06, "softens, the right foot steps out", None, [0, 0, 0, -0.08], [-4, 0, 0], (0, 0), air(0.6, -1.78, 0.15), L0),
    (0.14, "the arms rise and open", None, [3, 0, -3, -0.12], [6, 0, -2], (4, 0), RB, L0),
    (0.26, "wide open, hung over the right leg", None, [8, 0, -12, -0.22], [16, -4, -6], (6, 0), RB, air(-0.6, -1.5, -0.35)),
    (0.33, "the foot lands, the hips go first", None, [-2, 0, 0, -0.32], [12, -3, -4], (0, 0), RB, LF),
    (0.40, "HIT: the arms swing shut, everything thrown at the target", "in", [-15, 6, 10, -0.5], [-13, 8, 3], (0, 0), RB, LF),
    (0.46, "the shot kicks the arms up", "out", [-10, 6, 9, -0.46], [-8, 8, 3], (0, 0), RB, LF),
    (0.54, "pressed back down", None, [-17, 6, 12, -0.56], [-15, 9, 4], (0, 0), RB, LF),
    (0.67, "the hands part, spent", None, [-5, 0, 3, -0.3], [-10, 0, 0], (-4, 0), RB, air(-0.46, -1.68, -0.35)),
    (0.80, "stands", None, [0, 0, 0, -0.06], [-1, 0, 0], (0, 0), air(0.46, -1.82, 0.1), L0),
]
R = [
    dict(hand=(0.4, -1.3, -0.35), wand=(8, -20), staff=(78, -30), handS=(0.45, -1.15, -0.45)),
    dict(hand=(1.05, -0.7, -0.45), wand=(25, -60), staff=(72, -60), handS=(0.95, -0.8, -0.4)),
    dict(hand=(1.25, 0.55, -0.1), wand=(55, -70), staff=(66, -70), handS=(1.0, -0.6, -0.3)),
    dict(hand=(1.15, 0.4, -0.85), wand=(42, -40), staff=(64, -50), handS=(1.0, -0.55, -0.4)),
    dict(hand=(-0.62, 0.45, -1.2), wand=(18, 8), staff=(38, 12), handS=(0.2, -0.55, -0.6)),
    dict(hand=(-0.4, 0.65, -1.15), wand=(36, 9), staff=(50, 13), handS=(0.25, -0.45, -0.55)),
    dict(hand=(-0.62, 0.43, -1.21), wand=(15, 8), staff=(35, 12), handS=(0.2, -0.55, -0.62)),
    dict(hand=(0.25, -0.75, -1.05), wand=(10, 0), staff=(60, 4), handS=(0.4, -0.85, -0.7)),
    dict(hand=(0.16, -1.38, -0.5), wand=(8, -6), staff=(83, 0)),
]
L = [
    dict(hand=(-0.4, -1.3, -0.35)),
    dict(hand=(-1.1, -0.65, -0.5)),
    dict(hand=(-1.25, 0.6, -0.1)),
    dict(hand=(-1.3, 0.4, -0.5)),
    dict(hand=(0.0, 0.62, -1.3), handS=(-0.45, 0.45, -1.09)),
    dict(hand=(-0.05, 0.9, -1.1), handS=(-0.55, 0.62, -1.05)),
    dict(hand=(0.0, 0.58, -1.32), handS=(-0.45, 0.42, -1.1)),
    dict(hand=(-0.6, -0.9, -0.75)),
    dict(hand=(-0.15, -1.44, -0.12)),
]
ARMS = {'W': {'r': [(23.7, -16.4, 17.7, 0.0, -12.5, -51.4), (53.9, -27.1, 46.7, 0.0, -36.3, -60.0), (33.1, 35.3, 133.1, 19.7, -60.0, -60.0), (49.3, 47.0, 108.1, 11.4, -60.0, -49.8), (169.9, 86.0, 45.3, 0.0, -60.0, -34.8), (152.2, 61.3, 43.1, 0.0, -60.0, -60.0), (166.4, 79.1, 45.1, 0.0, -60.0, -60.0), (63.9, 42.2, 56.2, 0.0, -47.8, -60.0), (23.1, -4.2, 7.5, 0.0, -14.2, -19.9)], 'l': [(-5.8, 34.5, -3.3, 47.4, 1.2, -0.1), (15.6, 49.2, -19.3, 53.4, 1.3, -0.3), (58.2, 53.7, -34.6, 50.4, 1.2, -0.3), (72.1, 40.6, -31.4, 38.4, 0.8, -0.2), (113.2, -17.0, 11.3, 40.2, 0.8, 0.1), (115.7, -15.5, 10.1, 44.1, 0.9, 0.1), (113.9, -19.8, 13.0, 39.9, 0.8, 0.1), (18.5, 21.0, -14.4, 62.6, 1.5, -0.1), (-17.8, 2.6, -5.8, 36.7, 1.0, -0.0)]}, 'S': {'r': [(-2.5, -1.3, 27.5, 55.5, -60.0, -33.1), (-80.2, 54.6, 49.2, 37.6, 60.0, -21.6), (-115.8, 74.6, 32.3, 60.1, 60.0, -16.4), (-108.9, 102.1, 10.8, 68.8, 60.0, -15.2), (-139.8, 146.5, 21.5, 100.9, 60.0, 17.5), (-142.7, 150.3, 3.6, 105.9, 60.0, 2.0), (-141.1, 156.4, 2.5, 102.2, 60.0, 6.5), (-104.0, 123.0, 40.5, 59.7, 55.4, 5.0), (-35.1, 130.3, 14.2, 20.5, 20.0, -15.4)], 'l': [(-5.8, 34.5, -3.3, 47.4, 1.2, -0.1), (15.6, 49.2, -19.3, 53.4, 1.3, -0.3), (58.2, 53.7, -34.6, 50.4, 1.2, -0.3), (72.1, 40.6, -31.4, 38.4, 0.8, -0.2), (94.8, 0.3, 0.0, 70.5, 1.6, 0.0), (99.8, 3.5, -2.8, 59.3, 1.3, -0.0), (97.3, -2.1, 2.3, 70.8, 1.6, 0.0), (18.5, 21.0, -14.4, 62.6, 1.5, -0.1), (-17.8, 2.6, -5.8, 36.7, 1.0, -0.0)]}}
KEYS = ciezar.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": ciezar.keys(ROWS, ARMS.get("S"))}]
