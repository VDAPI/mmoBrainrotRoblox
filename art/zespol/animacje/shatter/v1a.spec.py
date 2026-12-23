import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../immolate"))
import slup  # noqa: E402

HEADER = """Shatter v1a (animacje.shatter, R01): the ice pick. 0.06-0.14: the left foot goes back, the weapon swings over the right
shoulder, the right knee up. 0.185: hangs there. 0.225: the hips turn first, the head goes over the top. 0.26 (hit): the right
foot stamps, the body turned side on (right shoulder to the target), both hands drive the head of the weapon down into the ice
past the left side of the body. 0.33: stuck, nothing moves but the knees. 0.39: the wrench: the weapon torn out up to the
right, the left hand lets go: it breaks. 0.46: settles. 0.53-0.67: the feet come home one after the other.
Main keys = wand (FORWARD mount, the left fist under the right one); variant staff (UPRIGHT mount, the left hand at the butt).
`run`: on the move the arms and the waist play it alone.
Arms by immolate/slup.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.25, "hit": 0.26, "run": True}
R0 = dict(at=(0.36, 0.0), out=6)
LB = dict(at=(-0.58, 0.98), out=45)
RF = dict(at=(0.42, -1.08), out=-8)
air = lambda x, y, z, o=14, **k: dict(air=(x, y, z), out=o, **k)
ROWS = [
    (0.06, "the left foot goes back, the weapon comes up", "linear", [1, -8, 0, 0.04], [2, -10, 0], (0, 0), R0, air(-0.45, -1.35, 0.1, 25)),
    (0.14, "the pick over the right shoulder, the right knee up", "out", [8, -14, -3, 0.0], [10, -20, 0], (0, 0), air(0.6, -1.0, -0.65, knee=(0.1, 1, -1)), LB),
    (0.185, "hangs there, a little further back", "inOut", [10, -17, -3, 0.02], [13, -23, 0], (0, 0), air(0.62, -0.92, -0.7, knee=(0.1, 1, -1)), LB),
    (0.225, "the hips turn first, the head of the pick goes over", "in", [-4, 14, -4, -0.2], [-3, 4, -3], (0, 0), air(0.5, -1.45, -1.05, 0), LB),
    (0.26, "HIT: the right foot stamps, the pick bites", "linear", [-10, 29, -6, -0.5], [-12, 31, -5], (0, 0), RF, LB),
    (0.33, "stuck in the ice: nothing moves", "out", [-11, 29, -6, -0.54], [-13, 31, -5], (0, 0), RF, LB),
    (0.39, "the wrench: it breaks", "in", [0, 16, 0, -0.5], [4, -28, 0], (0, 0), RF, LB),
    (0.46, "settles", "out", [1, 14, 0, -0.45], [5, -30, 0], (0, 0), RF, LB),
    (0.53, "the right foot comes back", "linear", [0, 5, 0, -0.3], [1, -18, 0], (0, 0), air(0.42, -1.5, -0.6, 4), LB),
    (0.6, "the left foot follows", "linear", [0, 0, 0, -0.02], [0, -6, 0], (0, 0), dict(at=(0.36, -0.1), out=6), air(-0.42, -1.5, 0.15, 20)),
    (0.67, "stands", "inOut", [0, 0, 0, 0.0], [-1, 0, 0], (0, 0), air(0.36, -1.948, 0.0, 6), air(-0.36, -1.948, 0.0, 6)),
]
R = [
    dict(at=(1.05, 0.7, -0.7), wand=(60, -20), staff=(80, 0)),
    dict(at=(0.8, 1.85, -0.4), wand=(40, 190), staff=(45, 175)),
    dict(at=(0.8, 1.9, -0.3), wand=(30, 190), staff=(38, 175)),
    dict(at=(0.4, 1.4, -1.35), atS=(0.35, 1.02, -0.95), wand=(66, 12), staff=(78, -40)),
    dict(at=(-0.7, 0.42, -1.5), atS=(-0.8, 0.35, -1.05), wand=(-14, 8), staff=(-12, 1)),
    dict(at=(-0.7, 0.38, -1.5), atS=(-0.8, 0.31, -1.05), wand=(-14, 8), staff=(-12, 1)),
    dict(at=(1.45, 0.75, -0.7), atS=(1.6, 0.45, -0.6), wand=(48, -58), staff=(62, -45)),
    dict(at=(1.55, 0.8, -0.6), atS=(1.62, 0.48, -0.5), wand=(52, -62), staff=(66, -48)),
    dict(at=(1.4, 0.4, -0.65), wand=(40, -42), staff=(70, -45)),
    dict(at=(1.15, 0.08, -0.55), wand=(24, -20), staff=(78, -25)),
    dict(at=(1.0, -0.1, -0.5), wand=(10, -5), staff=(84, 0)),
]
L = [
    dict(at=(-0.2, 0.5, -0.9)),
    dict(on=0.35, onS=-0.55),
    dict(on=0.35, onS=-0.55),
    dict(on=-0.2, onS=-0.7),
    dict(on=-0.25, onS=-0.8),
    dict(on=-0.25, onS=-0.8),
    dict(at=(-0.9, 0.7, -0.9)),
    dict(at=(-1.3, 0.75, -0.6)),
    dict(at=(-1.3, 0.35, -0.5)),
    dict(at=(-1.15, -0.05, -0.38)),
    dict(at=(-1.0, -0.2, -0.3)),
]
ARMS = {'W': {'r': [(9.9, 5.4, -5.2, 73.5, -26.0, -0.1), (64.1, 0.7, -34.5, 47.2, 6.8, -0.0), (65.0, -35.3, -70.5, 18.5, 26.7, -0.1), (83.4, -27.5, -60.1, 49.8, -60.0, 60.0), (13.3, -31.8, -100.4, 80.8, -60.0, 50.6), (15.9, -28.6, -100.6, 84.0, -60.0, 48.4), (34.3, -32.0, -33.3, 76.8, -60.0, 51.0), (36.6, -32.3, -25.7, 75.5, -60.0, 28.0), (10.6, -23.0, -9.0, 82.5, -53.4, -0.0), (4.8, -13.5, -1.4, 42.3, -23.0, -0.0), (20.4, -5.1, -0.2, 0.0, -9.3, 0.1)], 'l': [(50.5, -25.3, -2.2, 0.0, -60.0, 42.2), (106.3, -40.9, 11.0, 0.3, -2.3, -0.6), (103.6, -34.7, 15.0, 0.1, -2.2, -0.6), (98.3, -38.8, 20.8, 0.0, -2.1, -0.7), (93.2, -35.3, 21.8, 0.4, -2.1, -0.6), (94.6, -31.6, 26.3, 0.4, -2.0, -0.5), (-15.0, 8.2, 0.0, 123.7, 3.1, -0.0), (-39.0, 49.0, 21.2, 142.4, 3.7, -0.8), (-48.4, 59.8, -13.2, 115.6, 3.1, -0.9), (-14.5, 4.4, -8.9, 39.2, 1.1, -0.0), (11.2, 0.4, -1.3, 0.0, -1.9, -0.3)]}, 'S': {'r': [(-27.1, 77.9, 66.4, 54.9, 2.5, -60.0), (-30.7, 91.1, 119.6, 24.1, 60.0, -47.1), (-50.9, 75.1, 133.5, 23.7, 60.0, -18.2), (-16.7, 43.3, 162.9, 99.2, 60.0, -14.3), (18.1, 84.4, 74.4, 56.7, 60.0, -33.8), (5.6, 86.1, 84.6, 58.8, 60.0, -19.2), (-54.9, 22.7, 110.3, 71.6, 60.0, -34.6), (-56.1, 35.8, 100.4, 62.5, 60.0, -36.5), (-97.3, 114.0, 51.5, 53.3, 60.0, 10.9), (-44.9, 140.3, 15.4, 21.8, 36.1, -12.5), (-2.7, 89.3, 23.0, 0.2, 2.8, -27.7)], 'l': [(5.0, -40.7, -8.2, 59.6, 1.5, 0.1), (80.9, -56.7, -18.9, 0.2, -2.3, -0.6), (78.0, -68.4, -34.5, 0.0, -2.1, -0.5), (63.0, -92.6, -25.2, 0.0, -2.3, -0.2), (-11.3, -43.1, 3.7, 120.3, 3.0, 0.5), (-14.1, -44.3, 1.4, 123.5, 3.1, 0.5), (-15.0, 8.2, 0.0, 123.7, 3.1, -0.0), (-39.0, 49.0, 21.2, 142.4, 3.7, -0.8), (-48.4, 59.8, -13.2, 115.6, 3.1, -0.9), (-14.5, 4.4, -8.9, 39.2, 1.1, -0.0), (11.2, 0.4, -1.3, 0.0, -1.9, -0.3)]}}
for arm in (a for k in ARMS.values() for a in k.values()):
    arm[5] = arm[4]  # stuck: the arms do not move, only the knees give
KEYS = slup.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": slup.keys(ROWS, ARMS.get("S"))}]
