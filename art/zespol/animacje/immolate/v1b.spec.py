import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slup  # noqa: E402

HEADER = """Immolate v1b (animacje.immolate, R01): signed in ash. 0.045-0.09: falls into a long lunge, the left fingers low before
the front foot, the weapon up on the right. 0.16 (hit): one stroke from the ground to the sky: the trunk snaps upright, the
left arm above the head draws the pillar, the weapon sinks out to the right against it. 0.21: at full stretch on the back
toes. 0.27: held. 0.345-0.42: the seal: the fist torn down to the hip, the weight sinks into the lunge. 0.49-0.57: stands.
Main keys = wand (FORWARD mount: the arm stretched out low); variant staff (UPRIGHT mount: a slant out to the right).
`run`: on the move the arms and the waist play it alone.
Arms by slup.py (tempest/nawalnica.py), then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.2, "hit": 0.16, "run": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
RB, LF = dict(at=(0.62, 1.12), out=16), dict(at=(-0.5, -1.05), out=8)
air = lambda x, y, z, o=14: dict(air=(x, y, z), out=o)
ROWS = [
    (0.045, "falls forward, the left foot shoots out", "linear", [-8, -8, 0, -0.06], [-14, -6, 0], (0, 0), air(0.48, -1.45, 0.5, 16), air(-0.45, -1.48, -0.6)),
    (0.09, "low: the fingers at the ground before the front foot", "out", [-16, -18, 4, -0.62], [-33, -16, 6], (0, 0), RB, LF),
    (0.16, "HIT: the stroke from the ground to the sky, the trunk snaps upright", "linear", [3, -22, -5, -0.42], [5, -16, -4], (0, 0), RB, LF),
    (0.21, "further, up on the back toes", "out", [6, -25, -7, -0.31], [10, -19, -6], (0, 0), RB, LF),
    (0.27, "held: the arm closes into a fist", "inOut", [2, -19, -4, -0.42], [3, -13, -3], (0, 0), RB, LF),
    (0.345, "the seal: the fist torn down to the hip", "linear", [-5, -8, 2, -0.55], [-13, -4, 3], (0, 0), RB, LF),
    (0.42, "the weight sinks in", "out", [-6, -7, 3, -0.62], [-17, -3, 4], (0, 0), RB, LF),
    (0.49, "comes up, the back foot follows", "linear", [-3, -4, 1, -0.4], [-8, -2, 0], (0, 0), air(0.5, -1.42, 0.55, 14), LF),
    (0.57, "stands", "inOut", [-1, -1, 0, -0.03], [-3, -1, 0], (0, 0), air(0.38, -1.68, 0.06), air(-0.4, -1.68, -0.16)),
]
R = [
    dict(at=(1.3, 0.05, -0.4), atS=(1.1, -0.15, -0.45), wand=(25, -30), staff=(80, -60)),
    dict(at=(1.65, 0.6, 0.3), atS=(1.35, 0.1, -0.2), wand=(55, -70), staff=(66, -85)),
    dict(at=(1.85, 0.15, 0.5), atS=(1.6, 0.05, 0.4), wand=(-8, -80), staff=(40, -85)),
    dict(at=(1.8, 0.12, 0.55), atS=(1.58, 0.02, 0.42), wand=(-12, -85), staff=(34, -84)),
    dict(at=(1.85, 0.12, 0.5), atS=(1.62, 0.1, 0.25), wand=(-4, -76), staff=(32, -80)),
    dict(at=(1.4, 0.15, -0.7), atS=(1.45, 0.0, -0.55), wand=(15, -30), staff=(80, -75)),
    dict(at=(1.45, 0.0, -0.7), atS=(1.47, -0.05, -0.57), wand=(10, -30), staff=(82, -75)),
    dict(at=(1.25, -0.08, -0.6), wand=(10, -18), staff=(84, -50)),
    dict(at=(1.05, -0.12, -0.5), wand=(10, -5), staff=(84, 0)),
]
L = [
    dict(at=(-0.95, -0.55, -0.75)),
    dict(at=(-0.95, -1.5, -1.45)),
    dict(at=(-0.95, 2.4, -0.95)),
    dict(at=(-1.0, 2.72, -0.3)),
    dict(at=(-0.98, 2.6, -0.4)),
    dict(at=(-1.3, -0.1, -0.3), elb=(-0.4, -0.3, 0.6)),
    dict(at=(-1.3, -0.2, -0.15), elb=(-0.4, -0.3, 0.6)),
    dict(at=(-1.15, -0.25, -0.15)),
    dict(at=(-1.0, -0.2, -0.1)),
]
ARMS = {'W': {'r': [(-8.2, -18.7, -2.4, 74.8, -20.9, 0.1), (-2.4, -97.1, -12.6, 118.3, -60.0, 1.5), (54.8, -28.9, 18.6, 8.5, -60.0, -51.9), (55.4, -39.7, 5.7, 0.0, -60.0, -59.9), (41.6, -21.8, 34.3, 16.8, -60.0, -60.0), (10.1, -27.0, 8.7, 83.8, -60.0, -60.0), (7.4, -30.7, 9.9, 84.7, -60.0, -49.2), (-4.2, -14.9, 4.4, 82.2, -57.3, -7.4), (22.8, -2.8, 1.6, 0.0, -8.8, 0.0)], 'l': [(23.3, -13.3, -10.2, 0.0, -2.0, -0.4), (42.8, -16.2, -36.8, 0.0, -2.5, -0.6), (16.4, -14.8, -139.2, 32.6, 0.8, -0.9), (0.2, -6.2, -153.1, 3.0, 0.1, -0.8), (-14.0, 55.3, -170.3, 0.0, -2.3, -0.7), (-56.6, 41.2, -53.8, 88.6, 60.0, 12.2), (-68.1, 30.7, -51.1, 85.7, 60.0, -2.4), (-47.2, 10.2, -13.8, 77.2, 2.0, -0.1), (3.7, 6.2, -1.2, 0.0, -0.8, -0.1)]}, 'S': {'r': [(14.5, -10.6, -5.4, 39.7, -40.9, -5.1), (-37.1, -42.1, -132.3, 134.3, -60.0, 60.0), (-69.2, -92.7, -106.9, 80.1, 60.0, 25.5), (-88.2, -86.9, -119.5, 78.1, 60.0, 2.3), (-84.7, -91.1, -124.4, 79.3, 60.0, 8.4), (-48.2, -81.7, -98.5, 85.1, -7.9, 54.6), (-62.3, -75.5, -128.4, 88.4, 6.7, 42.5), (-15.4, -63.0, -43.7, 76.6, -60.0, 33.9), (19.8, -49.3, -17.2, 0.0, -21.8, 17.6)], 'l': [(23.3, -13.3, -10.2, 0.0, -2.0, -0.4), (42.8, -16.2, -36.8, 0.0, -2.5, -0.6), (16.4, -14.8, -139.2, 32.6, 0.8, -0.9), (0.2, -6.2, -153.1, 3.0, 0.1, -0.8), (-14.0, 55.3, -170.3, 0.0, -2.3, -0.7), (-56.6, 41.2, -53.8, 88.6, 60.0, 12.2), (-68.1, 30.7, -51.1, 85.7, 60.0, -2.4), (-47.2, 10.2, -13.8, 77.2, 2.0, -0.1), (3.7, 6.2, -1.2, 0.0, -0.8, -0.1)]}}
KEYS = slup.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": slup.keys(ROWS, ARMS.get("S"))}]
