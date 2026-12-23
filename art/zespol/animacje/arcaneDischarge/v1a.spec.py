import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../meteor"))
import ciezar  # noqa: E402

HEADER = """Arcane Discharge v1a (animacje.arcaneDischarge, R01): the recoil. 0.14: both arms reach out for the orbiting charges.
0.26-0.34: they are crushed into the right hip, the whole body curled up over them. 0.40 (hit / release): the body bursts open,
the weapon fires from the hip at the target, the left arm is flung off, the front foot leaves the ground. 0.47: the kick
throws the mage back over the rear leg, the weapon up. 0.68: the front foot stamps down again, 0.80 stands.
Main keys = wand (FORWARD mount); variant staff (UPRIGHT mount: its head at the target).
Arms by meteor/ciezar.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.27, "hit": 0.4, "release": 0.4, "smooth": True, "run": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
RB = dict(at=(0.55, 0.55), out=30)
LF = dict(at=(-0.42, -0.15), out=10)
air = lambda x, y, z, k=None, o=10: dict(air=(x, y, z), out=o, **({"knee": k} if k else {}))
ROWS = [
    (0.06, "softens, the right foot goes back", None, [0, -4, 0, -0.08], [2, -3, 0], (0, 0), air(0.45, -1.8, 0.2), L0),
    (0.14, "both arms reach out for the charges", None, [2, -10, 0, -0.1], [8, -8, 0], (0, 0), RB, LF),
    (0.26, "crushes them into the right hip", None, [-8, -22, 0, -0.55], [-20, -22, 0], (-4, 0), RB, LF),
    (0.34, "curled up over them, the tightest", None, [-10, -26, 0, -0.6], [-25, -27, 0], (-4, 0), RB, LF),
    (0.37, "the hips spring first, the arms still loaded", "in", [-1, -8, -4, -0.42], [-9, -9, -2], (-2, 0), RB, air(-0.5, -1.76, -0.4)),
    (0.40, "HIT: bursts open, fires from the hip", "linear", [11, 4, -10, -0.3], [9, 9, -5], (0, 0), RB, air(-0.64, -1.62, -0.85)),
    (0.47, "the kick throws the mage back", "out", [19, 8, -10, -0.4], [18, 14, -5], (0, 0), RB, air(-0.8, -1.2, -1.35)),
    (0.57, "hangs over the rear leg", None, [15, 6, -8, -0.42], [13, 12, -4], (0, 0), RB, air(-0.72, -1.45, -1.15)),
    (0.68, "the front foot stamps down", None, [0, 0, 0, -0.3], [-6, 2, 0], (0, 0), RB, dict(at=(-0.45, -0.4), out=10)),
    (0.80, "stands", None, [0, 0, 0, -0.06], [-1, 0, 0], (0, 0), air(0.42, -1.84, 0.12), L0),
]
R = [
    dict(hand=(0.35, -1.3, -0.4), wand=(8, -20), staff=(78, -30), handS=(0.4, -1.15, -0.5)),
    dict(hand=(1.05, -0.7, -0.6), wand=(15, -45), staff=(70, -60), handS=(0.85, -0.85, -0.5)),
    dict(hand=(0.45, -1.0, 0.15), wand=(5, -12), staff=(34, -10), handS=(0.4, -1.05, 0.25)),
    dict(hand=(0.4, -0.85, 0.4), wand=(0, -6), staff=(26, -6), handS=(0.4, -0.95, 0.4)),
    dict(hand=(0.35, -0.95, -0.35), wand=(8, 2), staff=(25, 2), handS=(0.4, -1.0, 0.15)),
    dict(hand=(0.05, -0.6, -1.2), wand=(20, 13), staff=(26, 13), handS=(0.35, -0.95, -0.25)),
    dict(hand=(0.3, -0.05, -1.15), wand=(50, 10), staff=(48, 14), handS=(0.5, -0.8, 0.0)),
    dict(hand=(0.35, -0.2, -1.1), wand=(40, 6), staff=(50, 10), handS=(0.5, -0.85, -0.05)),
    dict(hand=(0.45, -0.95, -0.85), wand=(18, 0), staff=(62, 0), handS=(0.45, -1.05, -0.4)),
    dict(hand=(0.16, -1.38, -0.5), wand=(8, -6), staff=(83, 0)),
]
L = [
    dict(hand=(-0.6, -1.2, -0.45)),
    dict(hand=(-1.15, -0.25, -0.75)),
    dict(hand=(0.75, -0.7, -0.45)),
    dict(hand=(1.1, -0.7, 0.0)),
    dict(hand=(0.1, -0.7, -0.8)),
    dict(hand=(-1.3, -0.1, -0.65)),
    dict(hand=(-1.2, 0.8, 0.1)),
    dict(hand=(-1.3, 0.55, 0.0)),
    dict(hand=(-0.95, -0.95, -0.2)),
    dict(hand=(-0.15, -1.44, -0.12)),
]
ARMS = {'W': {'r': [(-6.9, -14.8, 8.1, 49.5, -36.4, 0.0), (35.5, -11.5, 28.1, 29.0, -60.0, -2.2), (-24.4, -1.6, 36.4, 95.6, -30.3, 0.1), (-33.7, -14.1, 56.6, 103.5, -16.2, 0.0), (-23.4, -0.9, 30.3, 99.9, -55.0, 0.1), (19.0, 10.7, 25.7, 39.7, -60.0, 31.6), (13.3, -4.1, 36.2, 60.9, -60.0, 60.0), (11.6, -6.5, 34.3, 64.1, -60.0, 48.6), (18.4, -4.3, 19.6, 57.4, -51.4, 0.1), (6.3, -6.2, 3.7, 30.4, -27.6, -0.0)], 'l': [(-9.5, 16.0, -25.1, 45.2, 1.2, -0.2), (29.2, 35.3, -49.0, 49.1, 1.3, -0.3), (18.6, -8.0, 5.1, 88.3, 2.1, 0.1), (40.5, -14.9, 18.2, 64.4, 1.5, 0.2), (-4.5, 3.3, -1.4, 94.3, 2.4, -0.0), (23.4, 6.6, -42.4, 35.7, 0.9, -0.2), (52.4, -0.2, -67.8, 38.8, 0.8, -0.4), (40.8, 11.3, -66.4, 46.0, 1.1, -0.4), (-1.6, 31.6, -34.4, 55.7, 1.4, -0.3), (-17.8, 2.6, -5.7, 36.7, 1.0, -0.0)]}, 'S': {'r': [(-7.5, 10.7, 26.8, 54.9, -60.0, -33.5), (-9.5, 16.9, 46.7, 43.8, -60.0, -60.0), (-66.0, 54.6, 75.9, 76.2, -3.1, -56.3), (-121.9, 93.9, 88.5, 83.0, 23.1, -6.9), (-125.3, 45.4, 125.3, 80.4, 35.6, -5.1), (-141.2, 29.0, 130.5, 77.0, 54.9, -5.0), (-155.0, 22.5, 101.8, 104.6, 12.7, -7.3), (-124.9, 23.4, 74.3, 99.0, 9.3, -34.9), (-33.6, 28.5, 52.6, 66.9, -36.5, -60.0), (-12.8, 73.1, 26.8, 20.1, -7.1, -31.8)], 'l': [(-9.5, 16.0, -25.1, 45.2, 1.2, -0.2), (29.2, 35.3, -49.0, 49.1, 1.3, -0.3), (18.6, -8.0, 5.1, 88.3, 2.1, 0.1), (40.5, -14.9, 18.2, 64.4, 1.5, 0.2), (-4.5, 3.3, -1.4, 94.3, 2.4, -0.0), (23.4, 6.6, -42.4, 35.7, 0.9, -0.2), (52.4, -0.2, -67.8, 38.8, 0.8, -0.4), (40.8, 11.3, -66.4, 46.0, 1.1, -0.4), (-1.6, 31.6, -34.4, 55.7, 1.4, -0.3), (-17.8, 2.6, -5.7, 36.7, 1.0, -0.0)]}}
KEYS = ciezar.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": ciezar.keys(ROWS, ARMS.get("S"))}]
