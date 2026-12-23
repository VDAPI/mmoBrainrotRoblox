import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nova  # noqa: E402
from nova import h  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../divineIntervention"))
from zaslona import toes  # noqa: E402

HEADER = """Holy Nova v1b (animacje.holyNova, R01): "the heart bursts". No jump. 0.13: doubled over the light at the
heart, the left hand on the chest, the mace across the knees. 0.225: the hips go first. 0.30 (hit): a long wide lunge, the chest thrown forward and open,
both arms flung low behind, the mace far out at the right. 0.415 it draws in, the arms fall to the body, 0.48 a second beat, wider and
higher than the first. Then the feet come home. On the run the fold, the open chest and the arms carry it (`run`). For the mace only.
Arms by nova.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.25, "hit": 0.3, "run": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
L = dict(at=(-0.82, -0.86), out=22)
B1, B2, B3, B4, B5 = [-20, 8, 0, -0.36], [-24, 9, 0, -0.42], [-15, 7, 0, -0.36], [-26, 10, 0, -0.44], [-9, 4, 0, -0.36]
ROWS = [
    (0.03, "struck from within", "linear", [-3, 2, 0, -0.08], [-7, 2, 0], (-5, 0), R0, L0),
    (0.07, "folds, the knees give", "linear", [-8, 5, 0, -0.32], [-18, 6, 0], (-16, 0), R0, L0),
    (0.13, "FOLD: doubled over the light at the heart", "out", [-13, 9, 0, -0.58], [-31, 11, 0], (-28, 0), R0, L0),
    (0.20, "holds it in, the left foot already going", "inOut", [-16, 9, 0, -0.56], [-33, 11, 0], (-24, 0), R0, dict(air=(-0.42, -1.62, -0.3), out=8)),
    (0.225, "the right foot leaves", "in", [-17, 8, 0, -0.52], [-24, 9, 0], (-18, 0), dict(air=(0.4, -1.62, 0.3), out=8), dict(air=(-0.45, -1.58, -0.48), out=9)),
    (0.25, "the hips go first, the arms tear away", "linear", [-16, 6, 0, -0.42], [-4, 4, 0], (-4, 0), dict(air=(0.62, -1.42, 0.72), out=16), dict(air=(-0.64, -1.62, -0.66), out=16)),
    (0.30, "HIT: the chest bursts forward and open, the arms stream behind it", "linear", B1, [28, 4, 0], (14, 0), toes(B1, 0.9, 1.38, 24), L),
    (0.35, "the last inch", "out", B2, [34, 5, 0], (20, 0), toes(B2, 0.9, 1.38, 24), L),
    (0.415, "draws in, like a heart between two beats: the arms fall to the body", "inOut", B3, [8, 3, 0], (0, 0), toes(B3, 0.9, 1.38, 24), L),
    (0.48, "SECOND BEAT: wider and higher than the first", "inOut", B4, [35, 5, 0], (22, 0), toes(B4, 0.9, 1.38, 24), L),
    (0.57, "comes upright", "inOut", B5, [8, 2, 0], (4, 0), toes(B5, 0.9, 1.38, 24), L),
    (0.64, "the right foot comes home", "inOut", [-3, 1, 0, -0.24], [0, 0, 0], (0, 0), dict(air=(0.62, -1.38, 0.62), out=14), L),
    (0.71, "right down, the left one lifts", "linear", [0, 0, 0, -0.12], [-1, 0, 0], (0, 0), R0, dict(air=(-0.55, -1.66, -0.4), out=12)),
    (0.80, "stands", "inOut", [0, 0, 0, -0.01], [0, 0, 0], (0, 0), R0, L0),
]
RIGHT = [h(1.1, -0.1, -0.35, 12, 8), h(1.05, 0.0, -0.75, 0, 20), h(0.75, 0.05, -1.25, -14, 45), h(0.72, 0.05, -1.3, -16, 45), h(1.1, -0.1, -1.2, -22, 20), h(1.6, 0.0, -0.85, -18, -38),
         h(1.85, 0.1, 0.65, 2, -122), h(1.85, 0.12, 0.72, 6, -124), h(1.45, -0.29, 0.1, -27, -106), h(1.8, 0.34, 0.8, 22, -125), h(1.65, -0.1, 0.25, 0, -75), h(1.4, -0.15, -0.05, 4, -38), h(1.2, -0.12, -0.18, 10, -16), h(1.05, -0.12, -0.25, 18, -4)]
LEFT = [h(-1.0, -0.05, -0.35), h(-0.75, 0.2, -0.85), h(-0.1, 0.35, -1.3), h(-0.05, 0.35, -1.35), h(-0.65, 0.05, -1.3), h(-1.5, 0.05, -0.85),
        h(-2.05, 0.22, 0.25), h(-2.1, 0.22, 0.35), h(-1.44, -0.37, -0.15), h(-2.06, 0.3, 0.55), h(-1.6, -0.1, 0.2), h(-1.35, -0.15, 0.0), h(-1.15, -0.15, 0.0), h(-1.02, -0.15, 0.0)]
ARMS = {'r': [(-20.6, -2.0, 8.3, 56.8, -13.4, -2.0), (-33.5, -12.2, 22.5, 110.7, -48.0, -9.7), (-26.6, -39.8, 56.7, 144.7, -59.8, -25.8), (-18.6, -43.8, 56.7, 144.7, -59.8, -48.8), (-18.6, -38.8, 48.7, 118.7, -59.8, -37.8), (22.4, -30.8, 32.7, 33.7, -59.8, -59.8), (56.4, -88.8, 52.7, 0.7, -58.8, -8.8), (61.4, -87.8, 58.7, 2.7, -59.8, -0.8), (29.2, -97.1, 15.3, 0.0, -59.7, -7.5), (65.5, -80.6, 72.9, 5.3, -54.0, 2.3), (4.7, -78.7, 28.1, 43.0, -47.3, -2.4), (-17.3, -45.7, 16.1, 58.0, -33.3, -5.4), (-16.0, -20.1, 8.5, 45.8, -18.6, -4.8), (-8.0, -5.4, 2.8, 28.2, -2.3, -0.8)], 'l': [(-16.6, -24.1, -10.6, 53.4, 0.9, -0.1), (-11.6, -39.9, -37.4, 101.4, 1.4, -0.1), (37.7, -117.3, -70.4, 59.4, -0.7, 0.4), (8.7, -127.3, -97.4, 56.4, -1.7, -0.6), (1.7, -69.9, -89.1, 86.2, 0.5, 0.2), (-22.8, -15.7, -68.8, 83.3, 0.1, 0.3), (-44.6, 10.1, -68.4, 49.4, 0.4, -0.1), (-27.8, 18.9, -65.6, 45.6, -0.5, -0.0), (-8.2, 7.8, -16.7, 36.1, 1.0, -0.1), (6.8, 52.5, -49.6, 52.5, 1.4, -0.4), (-30.3, 39.6, -35.3, 63.6, 1.1, -0.4), (-29.7, 25.7, -18.6, 57.0, -0.3, -0.3), (-24.2, 21.0, -8.4, 42.5, 0.2, 0.2), (-14.2, 8.0, -2.4, 22.5, 0.2, 0.2)]}
KEYS = nova.keys(ROWS, ARMS)
