import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../wheelOfFortune"))
import kolo  # noqa: E402
from kolo import h  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zaslona import toes  # noqa: E402

HEADER = """Divine Intervention v1a (animacje.divineIntervention, R01): the curtain pulled out of the sky. 0.16: a coil, the hands low beside the
knees, eyes to the sky. 0.34: a leap, the left hand takes the edge of a curtain of light high overhead,
the right one at the head, so that the holy staff stays steep and never lies over the body. 0.45 (hit): he hangs on it 1.4 studs over the
ground, left knee high, chest open, and it runs down past him: the hands pass in front of the body and part below the shoulders. 0.57: still in the
air. 0.77: he lands in a long stride and holds its hem to the ground between the party and the enemy until 0.90; then the feet come home.
One set of keys for the mace, the scepter and the holy staff.
Arms by wheelOfFortune/kolo.py, the back foot by zaslona.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.45, "lock": True, "smooth": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
L = dict(at=(-0.7, -0.8), out=12)
ROWS = [
    (0.04, "starts to sink", None, [-1, 0, 0, -0.12], [-3, 0, 0], (2, 0), R0, L0),
    (0.08, "the knees give", None, [-3, 0, 0, -0.35], [-6, 0, 0], (4, 0), R0, L0),
    (0.16, "COIL: low over the feet, the hands down beside the knees, eyes to the sky", None, [-9, 0, 0, -0.66], [-14, 0, 0], (16, 0), R0, L0),
    (0.21, "the legs drive", None, [-5, 0, 0, -0.26], [-6, 0, 0], (24, 0), R0, L0),
    (0.25, "the legs throw him up, the hands fly up the front", None, [-2, 0, 0, 0.12], [2, 0, 0], (28, 0), dict(air=(0.32, -1.66, 0.12)), dict(air=(-0.32, -1.6, 0.08))),
    (0.34, "GRASP: both hands take the curtain high in the sky, the whole body long", None, [6, 0, 0, 1.0], [12, 0, 0], (30, 0), dict(air=(0.3, -0.85, 0.5)), dict(air=(-0.34, -0.72, 0.3))),
    (0.395, "it gives: the hands come down the front", None, [7, 6, 0, 1.3], [6, 4, 0], (18, 0), dict(air=(0.32, -0.45, 0.72)), dict(air=(-0.42, -0.1, -0.35), knee=(-0.1, 0.4, -1))),
    (0.45, "HIT: he hangs on it, left knee high, the chest open: the curtain runs down past him", None, [13, 10, 0, 1.42], [12, 8, 0], (8, 0), dict(air=(0.34, -0.1, 1.0)), dict(air=(-0.46, 0.27, -0.78), knee=(-0.1, 1, -1))),
    (0.57, "still in the air: it runs through his hands", None, [7, 10, 0, 1.25], [7, 6, 0], (0, 0), dict(air=(0.4, -0.42, 0.85)), dict(air=(-0.52, -0.05, -0.82), knee=(-0.1, 0.8, -1))),
    (0.68, "sinks with it", None, [-4, 8, 0, 0.3], [-6, 4, 0], (-6, 0), dict(air=(0.62, -1.38, 0.85), out=20), dict(air=(-0.62, -1.35, -0.7), out=10)),
    (0.77, "DOWN: lands in a stride, the hem pressed to the ground", None, [-10, 6, 0, -0.42], [-18, 2, 0], (-6, 0), toes([-10, 6, 0, -0.42], 0.72, 1.3, 18), L),
    (0.90, "holds it there, eyes on the enemy", None, [-12, 6, 0, -0.42], [-19, 2, 0], (0, 0), toes([-12, 6, 0, -0.42], 0.72, 1.3, 18), L),
    (1.02, "lets go, the right foot comes home", None, [-3, 2, 0, -0.22], [-4, 0, 0], (0, 0), dict(air=(0.52, -1.5, 0.6), out=14), L),
    (1.11, "the left one follows", None, [0, 0, 0, -0.06], [-1, 0, 0], (0, 0), R0, dict(air=(-0.46, -1.8, -0.35), out=8)),
]
RIGHT = [h(1.15, -0.25, -0.2, 0, -8), h(1.3, -0.4, -0.35, -15, -15), h(1.4, -0.7, -0.35, -36, -10), h(1.35, -0.2, -0.85, -10, -8), h(1.2, 1.0, -1.15, 25, -10), h(1.92, 2.8, -0.52, 49, -16, up=(40, 150)), h(1.45, 2.55, -1.1, 40, -30), h(1.8, 1.65, -0.55, 5, -55),
         h(1.75, 1.45, -0.6, 0, -50), h(1.6, 0.35, -0.8, -15, -35), h(1.45, -0.5, -0.95, -34, -15), h(1.5, -0.55, -0.92, -34, -18), h(1.3, -0.25, -0.65, -10, -15), h(1.1, -0.1, -0.35, 8, -8)]
LEFT = [h(-1.1, -0.22, -0.2), h(-1.2, -0.3, -0.35), h(-1.3, -0.8, -0.3), h(-1.2, -0.2, -0.85), h(-1.05, 1.0, -1.15), h(-1.25, 3.6, -0.5), h(-1.45, 2.55, -1.1), h(-1.75, 1.65, -0.5),
        h(-1.7, 1.45, -0.55), h(-1.6, 0.4, -0.85), h(-1.55, -0.4, -1.05), h(-1.6, -0.45, -1.05), h(-1.25, -0.3, -0.65), h(-1.08, -0.15, -0.3)]
ARMS = {'r': [(-21.3, -11.4, 7.7, 54.6, -28.9, -6.4), (-7.0, -14.3, 12.1, 51.5, -50.4, -12.0), (-4.6, -5.1, 21.9, 51.0, -59.7, -22.6), (18.4, -3.1, 15.9, 42.0, -59.7, -13.6), (55.7, 1.6, 16.7, 28.6, -59.9, -12.4), (38.0, 34.7, 96.1, 23.5, -59.4, -48.0), (81.7, 1.6, 36.7, 0.6, -54.9, -0.4), (39.3, -56.7, 21.7, 0.2, -46.1, 4.1), (38.6, -53.0, 18.8, 0.4, -47.0, -2.8), (38.6, -32.0, 17.8, 2.4, -50.0, -17.8), (40.7, 1.4, 28.1, 5.0, -56.4, -25.7), (40.7, 3.6, 32.7, 4.6, -55.9, -30.4), (18.7, -13.4, 8.7, 27.6, -49.9, -8.4), (-5.3, -8.9, 3.8, 39.8, -25.6, -3.4)], 'l': [(-9.4, 17.6, -2.7, 30.8, -0.3, 0.1), (-14.4, 15.6, -6.7, 51.8, 1.7, 0.1), (-1.4, 20.6, -6.7, 34.8, 0.7, 0.1), (10.6, 11.6, -2.7, 42.8, -0.3, 0.1), (22.2, 7.1, 3.2, 68.7, 1.3, -0.1), (108.2, 12.1, -1.8, 30.7, -1.7, 0.9), (70.2, 8.1, -1.8, 5.7, -0.7, -0.1), (34.0, 12.8, -9.7, 0.2, -1.9, -0.2), (36.1, 9.5, -11.4, 0.5, -1.4, 0.2), (46.0, 6.8, -9.7, 3.2, 0.1, -0.2), (54.0, 7.8, -9.7, 8.2, 1.1, -0.2), (54.0, 9.8, -9.7, 10.2, 0.1, -0.2), (28.2, 8.1, -5.8, 0.7, 0.3, -0.1), (11.1, 5.5, -3.4, 1.5, 0.6, 0.2)]}
KEYS = kolo.keys(ROWS, ARMS)
