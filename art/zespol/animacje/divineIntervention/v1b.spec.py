import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../wheelOfFortune"))
import kolo  # noqa: E402
from kolo import h  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zaslona import toes  # noqa: E402

HEADER = """Divine Intervention v1b (animacje.divineIntervention, R01): the veil held up against the storm. 0.17: a step back, both hands take the
hem of a veil of light low by the right knee. 0.27-0.37: the legs drive, the hands sweep it up. 0.45 (hit): it stands: both hands high and ahead,
one slant from the back foot to the palms. 0.57: the enemy's blow falls on it, the elbows and knees give; 0.76: he pushes it back, farther than
before, and holds until 0.88; then the arms come down and the feet come home.
One set of keys for the mace, the scepter and the holy staff (the staff lies across like the veil's rail).
Arms by wheelOfFortune/kolo.py, the back foot by zaslona.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.45, "lock": True, "smooth": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
L = dict(at=(-0.68, -0.9), out=10)
UP = (-8, 88)  # the staff's head: the holy staff lies across like the veil's rail
ROWS = [
    (0.04, "starts to sink", None, [-1, -3, 0, -0.12], [-2, -3, 0], (-3, -3), R0, L0),
    (0.08, "the right foot steps back, he turns to the hem", None, [-2, -10, 0, -0.3], [-6, -10, 0], (-8, -8), dict(air=(0.52, -1.5, 0.75), out=12), L0),
    (0.17, "HEM: both hands take the veil low by the right knee", None, [-6, -18, -4, -0.58], [-20, -18, 0], (-18, -20), toes([-6, -18, -4, -0.58], 0.58, 1.45, 14), dict(at=(-0.45, -0.1), out=8)),
    (0.27, "the back foot drives, the hands sweep it up, the left foot flies", None, [-4, -8, 0, -0.45], [-8, -8, 0], (0, -8), toes([-4, -8, 0, -0.45], 0.58, 1.45, 14), dict(air=(-0.65, -1.55, -0.65), out=8)),
    (0.37, "over the shoulders", None, [-13, 0, 0, -0.36], [-2, 0, 0], (6, 0), toes([-13, 0, 0, -0.36], 0.58, 1.45, 14), dict(air=(-0.75, -1.72, -1.05), out=8)),
    (0.45, "HIT: stands against it: both hands high and ahead, the long back leg behind them", None, [-20, 0, 0, -0.38], [2, 0, 0], (12, 0), toes([-20, 0, 0, -0.38], 0.58, 1.45, 14), L),
    (0.57, "the blow falls on it: arms and knees give", None, [-5, 0, 0, -0.6], [6, 0, 0], (6, 0), toes([-5, 0, 0, -0.6], 0.58, 1.45, 14), L),
    (0.76, "he pushes it back, farther than before", None, [-26, 0, 0, -0.4], [-4, 0, 0], (12, 0), toes([-26, 0, 0, -0.4], 0.58, 1.45, 14), L),
    (0.88, "it stands", None, [-24, 0, 0, -0.41], [-4, 0, 0], (10, 0), toes([-24, 0, 0, -0.41], 0.58, 1.45, 14), L),
    (1.01, "the arms come down, the back foot comes home", None, [-6, 0, 0, -0.2], [0, 0, 0], (4, 0), dict(air=(0.5, -1.45, 0.65), out=12), L),
    (1.11, "the left one follows", None, [0, 0, 0, -0.06], [0, 0, 0], (0, 0), R0, dict(air=(-0.46, -1.8, -0.4), out=8)),
]
RIGHT = [h(1.18, -0.22, -0.2, -5, -10), h(1.35, -0.3, -0.3, -16, -20), h(1.5, -0.45, -0.4, -36, -20), h(1.6, 0.4, -0.95, 20, -45), h(1.45, 1.5, -1.25, 50, -30, up=(5, 75)), h(1.35, 1.85, -1.35, 60, 0, up=UP),
         h(1.55, 1.25, -0.7, 60, -10, up=(5, 75)), h(1.3, 1.6, -1.7, 48, 0, up=UP), h(1.3, 1.65, -1.65, 50, 0, up=UP), h(1.5, 0.5, -1.0, 25, -30), h(1.12, -0.05, -0.45, 12, -10)]
LEFT = [h(-0.9, -0.22, -0.4), h(-0.6, -0.3, -0.85), h(0.35, -0.6, -1.1), h(-0.6, 0.5, -1.5), h(-1.2, 1.55, -1.4), h(-1.3, 1.95, -1.35),
        h(-1.6, 1.3, -0.65), h(-1.25, 1.7, -1.75), h(-1.25, 1.75, -1.7), h(-1.45, 0.4, -1.0), h(-1.1, -0.1, -0.4)]
ARMS = {'r': [(-10.7, -5.3, 7.5, 48.5, -39.9, -5.4), (15.3, 4.7, 12.5, 36.5, -59.9, -10.4), (37.6, 61.8, 55.4, 0.4, -60.0, -34.0), (114.6, 76.8, 93.4, 0.4, -56.0, 19.0), (129.0, -14.8, 10.8, 0.5, -59.9, 59.8), (146.3, -39.3, -9.7, 0.1, -59.9, 59.5), (124.3, -59.3, -25.7, 0.1, -59.9, 59.5), (149.3, -45.3, -11.7, 0.1, -59.9, 57.5), (148.3, -44.2, -11.9, 0.3, -59.9, 59.6), (69.3, -56.2, -27.9, 0.3, -42.9, 10.6), (18.0, -9.8, 3.8, 6.5, -12.9, -3.2)], 'l': [(-4.7, 5.9, 2.2, 26.8, -0.2, 0.4), (3.3, 3.9, 6.2, 34.8, 1.8, 0.4), (34.3, -14.5, 11.5, 31.9, -2.2, -0.1), (25.4, 3.0, 3.3, 85.1, 2.3, 0.2), (81.1, 11.4, -4.9, 78.2, -1.2, -0.1), (118.4, 27.0, -2.7, 53.1, -0.7, 0.2), (56.3, 39.9, -9.8, 94.8, 0.8, 0.4), (123.4, 25.0, -2.7, 51.1, -1.7, 0.2), (127.4, 23.0, -2.7, 44.1, -0.7, 0.2), (14.1, 26.4, -1.9, 67.2, 1.8, -0.1), (-3.7, 13.3, -2.0, 31.8, 0.1, 0.2)]}
KEYS = kolo.keys(ROWS, ARMS)
