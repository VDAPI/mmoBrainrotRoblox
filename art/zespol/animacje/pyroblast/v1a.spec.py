import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pozoga  # noqa: E402

HEADER = """Pyroblast v1a (animacje.pyroblast, R01): the hammer thrower. 0.13-0.20: the fire ball swells on the left palm and drags the long left arm out to the side;
the body hangs against its weight over the right knee, the left leg long, the weapon up on the other side: one slant from the ball
to the weapon's head. Loop 0.20-0.28: only a strain of about a degree. The ball leaves at the loop's end (0.28): 0.30 the hips snap
round, the arm still trails; 0.337 slung long at the target; 0.41 its pull takes the body off the ground, the legs change over;
0.49 lands in a long low lunge, the arm still pointing after the ball, the weapon high behind; 0.62-0.75 uncoils, the feet come home.
Main keys = wand (FORWARD mount), variant staff (UPRIGHT mount).
Arms by pozoga.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.28, "loop": (0.2, 0.28), "smooth": True, "run": True}
air = lambda x, y, z, k=None, o=10: dict(air=(x, y, z), out=o, **({"knee": k} if k else {}))
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
RH, LH = dict(at=(0.42, 0.15), out=20), dict(at=(-1.3, 0.3), out=50)
LF = dict(at=(-0.5, -0.95), out=4)
HOLD = 2
STRAIN = ([0.2, 0.5, -0.5, -0.01], [0.2, 0.5, -0.4], {"r": (0,) * 6, "l": (0, 0, 0, 0.8, 0, 0)})
ROWS = [
    (0.06, "a spark before the chest, the left foot goes wide", None, [-3, 2, 0, -0.13], [-6, 0, 0], (0, 0), R0, air(-0.75, -1.55, 0.1)),
    (0.13, "it swells and swings out to the left, the body starts to give way to it", None, [-1, 8, -5, -0.34], [-2, 8, -3], (0, 0), RH, LH),
    (0.20, "HOLD: the ball drags the long left arm out, the body hangs against it over the right knee", None, [1, 14, -16, -0.46], [3, 14, -11], (0, 0), RH, LH),
    (0.30, "the hips snap round, the arm still trails", None, [-3, 0, -9, -0.44], [-4, 6, -6], (0, 0), RH, LH),
    (0.337, "THROWN: the whole body unwound, the arm slung long at the target", None, [-12, -20, 4, -0.42], [-14, -18, 4], (0, 0), RH, dict(at=(-1.1, 0.15), out=20)),
    (0.41, "it drags the body off the ground after it, the legs change over", None, [-17, -26, 3, -0.02], [-16, -22, 0], (0, 0), air(0.6, -1.5, 0.75), air(-0.62, -1.4, -0.65)),
    (0.49, "the left foot catches it far in front, the arm still after the ball, the weapon high behind", None, [-20, -28, 0, -0.57], [-20, -24, 0], (0, 0), dict(at=(0.62, 1.05), out=20), LF),
    (0.62, "uncoils over the front knee", None, [-9, -14, 0, -0.32], [-10, -10, 0], (0, 0), air(0.46, -1.6, 0.4), dict(at=(-0.45, -0.6), out=6)),
    (0.75, "stands", None, [0, -2, 0, -0.06], [-1, -2, 0], (0, 0), R0, air(-0.36, -1.75, -0.12)),
]
R = [
    dict(hand=(0.35, -1.2, -0.5), wand=(20, -10), staff=(80, -15)),
    dict(hand=(0.9, -0.6, -0.7), wand=(26, -35), staff=(70, -50)),
    dict(hand=(1.25, 0.25, -0.45), wand=(38, -55), staff=(56, -65), handS=(1.0, -0.4, -0.5)),
    dict(hand=(1.35, 0.05, -0.2), wand=(34, -65), staff=(58, -70), handS=(1.05, -0.45, -0.35)),
    dict(hand=(1.3, -0.1, 0.45), wand=(30, -90), staff=(60, -85), handS=(1.1, -0.45, 0.05)),
    dict(hand=(1.0, 0.45, 0.85), wand=(44, -115), staff=(62, -100), handS=(1.0, -0.4, 0.3)),
    dict(hand=(1.0, 0.65, 0.8), wand=(50, -110), staff=(68, -95), handS=(0.95, -0.35, 0.3)),
    dict(hand=(0.9, -0.8, 0.1), wand=(26, -60), staff=(76, -60), handS=(0.65, -0.95, -0.2)),
    dict(hand=(0.2, -1.36, -0.45), wand=(12, -8), staff=(76, -10), handS=(0.25, -1.1, -0.75)),
]
L = [
    dict(hand=(0.0, -0.5, -0.95)),
    dict(hand=(-1.1, -0.35, -0.6)),
    dict(hand=(-1.42, -0.32, 0.1)),
    dict(hand=(-1.44, -0.25, -0.12)),
    dict(hand=(0.08, 0.38, -1.42)),
    dict(hand=(0.0, 0.25, -1.45)),
    dict(hand=(0.1, -0.55, -1.28)),
    dict(hand=(0.2, -1.2, -0.6)),
    dict(hand=(-0.12, -1.42, -0.15)),
]
ARMS = {'W': {'r': [(-0.8, -17.1, 7.5, 61.8, -31.9, 0.1), (42.1, -46.3, 14.8, 51.9, -60.0, 43.9), (139.1, -129.0, -27.5, 0.0, -60.0, 11.4), (118.4, -118.8, -31.5, 0.0, -60.0, 9.4), (91.8, -95.6, -26.3, 0.0, -59.8, -6.3), (105.3, -86.0, 7.4, 0.0, -60.0, -20.9), (117.1, -73.3, 21.4, 0.0, -60.0, -16.2), (10.5, -50.0, 8.5, 82.0, -52.5, 0.2), (-1.7, -5.3, 4.8, 40.6, -25.8, -0.0)], 'l': [(8.4, -1.9, 1.0, 93.6, 2.3, 0.0), (25.8, 27.6, -19.1, 64.9, 1.6, -0.2), (24.4, 42.3, -17.0, 35.4, 0.9, -0.2), (39.7, 48.9, -26.9, 33.5, 0.8, -0.3), (111.2, 19.7, -13.5, 32.3, 0.6, -0.1), (106.5, 30.7, -22.1, 32.5, 0.6, -0.1), (64.7, 20.3, -29.9, 49.0, 1.1, -0.2), (10.3, 2.2, -2.3, 56.1, 1.4, -0.0), (-19.9, 2.6, -5.0, 41.4, 1.1, -0.0)]}, 'S': {'r': [(7.4, -3.5, 18.7, 51.5, -60.0, -21.3), (-33.5, 1.1, 90.0, 42.7, 60.0, -60.0), (-26.4, -55.9, 125.6, 74.3, 60.0, -52.6), (-39.2, -38.7, 124.4, 73.0, 60.0, -38.1), (-44.6, -3.5, 115.8, 73.2, 60.0, -17.9), (-33.7, -9.8, 115.1, 76.9, 60.0, -21.4), (-5.4, -5.6, 100.0, 78.1, 60.0, -48.0), (-12.2, 10.2, 57.3, 74.7, -31.6, -59.4), (5.9, 35.9, 35.0, 39.5, -60.0, -41.9)], 'l': [(8.4, -1.9, 1.0, 93.6, 2.3, 0.0), (25.8, 27.6, -19.1, 64.9, 1.6, -0.2), (24.4, 42.3, -17.0, 35.4, 0.9, -0.2), (39.7, 48.9, -26.9, 33.5, 0.8, -0.3), (111.2, 19.7, -13.5, 32.3, 0.6, -0.1), (106.5, 30.7, -22.1, 32.5, 0.6, -0.1), (64.7, 20.3, -29.9, 49.0, 1.1, -0.2), (10.3, 2.2, -2.3, 56.1, 1.4, -0.0), (-19.9, 2.6, -5.0, 41.4, 1.1, -0.0)]}}
KEYS = pozoga.keys(ROWS, ARMS.get("W"), HOLD, STRAIN, META["loop"])
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": pozoga.keys(ROWS, ARMS.get("S"), HOLD, STRAIN, META["loop"])}]
