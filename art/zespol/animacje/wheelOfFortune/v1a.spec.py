import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kolo  # noqa: E402
from kolo import h  # noqa: E402

HEADER = """Wheel of Fortune v1a (animacje.wheelOfFortune, R01): the great wheel stands before him. 0.14: a wide, low stance, the left hand on the rim
at eleven o'clock, the right at five. 0.14-0.33: strain, the whole body hangs in it and sinks, the hands barely creep. 0.38: it gives, the legs
drive and the trunk rolls over. 0.50 (hit): thrown round: right hand at one, left at eight, the right leg long. 0.57: the hands fly on after
the rim; 0.66-0.75: it runs by itself, he looks up at it, the feet come home one by one.
One set of keys for every weapon (mace = FORWARD, holy staff = UPRIGHT mount).
Arms by kolo.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.5, "lock": True, "smooth": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
R, L = dict(at=(1.22, 0.15), out=34), dict(at=(-1.05, -0.2), out=30)
ROWS = [
    (0.06, "the hands go to the rim, the right foot steps out", None, [0, 0, -2, -0.12], [0, -4, -2], (6, 0), dict(air=(0.75, -1.62, 0.08), out=20), L0),
    (0.14, "GRIP: left hand at eleven, right at five, low in the knees", None, [-3, -6, -8, -0.5], [-4, -10, -8], (10, 6), R, dict(air=(-0.8, -1.55, -0.12), out=20)),
    (0.21, "the weight goes in", None, [-4, -8, -10, -0.68], [-7, -12, -10], (8, 6), R, L),
    (0.31, "STRAIN: it hardly moves, the whole body hangs in it", None, [-6, -8, -13, -0.84], [-10, -11, -13], (4, 6), R, L),
    (0.38, "it gives: the legs drive, the wheel starts to run", None, [-3, -2, 0, -0.62], [-4, 0, 0], (2, 2), R, L),
    (0.44, "faster", None, [-2, 5, 7, -0.5], [-3, 8, 7], (2, 0), R, L),
    (0.50, "HIT: thrown round: right hand at one, left at eight", None, [-2, 10, 15, -0.42], [-3, 14, 15], (8, 0), R, L),
    (0.57, "the hands fly on after the rim", None, [-3, 16, 19, -0.56], [-6, 22, 19], (14, 0), R, L),
    (0.66, "it runs by itself, the body comes up", None, [0, 4, 5, -0.28], [2, 6, 4], (22, 0), R, dict(air=(-0.85, -1.62, -0.15), out=22)),
    (0.71, "the right foot comes home", None, [0, 2, 2, -0.12], [1, 3, 2], (18, 0), dict(air=(0.75, -1.62, 0.05), out=16), L0),
    (0.75, "stands", None, [0, 0, 0, -0.01], [1, 0, 0], (12, 0), R0, L0),
]
RIGHT = [h(1.25, 0.0, -0.6, 8, -20), h(1.5, -0.18, -0.85, -2, -50), h(1.6, -0.28, -0.85, -4, -56), h(1.7, -0.25, -0.85, -2, -60), h(1.95, 0.3, -0.85, 14, -68),
         h(2.0, 1.25, -0.8, 42, -76), h(1.75, 2.1, -0.6, 68, -80), h(1.3, 2.3, -0.7, 78, -70), h(1.6, 1.05, -0.9, 32, -40), h(1.4, 0.5, -0.85, 20, -25), h(1.15, 0.1, -0.6, 12, -10)]
LEFT = [h(-1.25, 0.5, -0.8), h(-0.8, 2.5, -0.9), h(-0.85, 2.3, -0.95), h(-1.1, 2.1, -1.0), h(-1.75, 1.4, -1.0),
        h(-1.95, 0.55, -0.95), h(-1.7, -0.3, -0.9), h(-1.0, -0.8, -1.0), h(-1.25, -0.1, -0.8), h(-1.15, -0.1, -0.45), h(-1.05, -0.12, -0.2)]
ARMS = {'r': [(12.3, -15.8, 1.3, 45.3, -48.7, 2.6), (39.0, -70.1, -61.5, 16.0, -57.9, 48.3), (35.6, -87.3, -84.0, 1.0, -50.9, 59.6), (33.6, -81.3, -96.0, 23.0, -59.9, 59.6), (51.6, -122.3, -72.0, 6.0, -59.9, 29.6), (74.6, -144.3, -61.0, 10.0, -59.9, 6.6), (92.3, -118.7, -12.8, 0.1, -52.8, -2.7), (94.1, -108.2, 8.2, 1.9, -54.0, -0.9), (74.3, -40.4, 15.3, 9.5, -59.9, -9.2), (18.0, -30.4, 6.7, 59.2, -59.4, -9.7), (7.6, -10.2, 3.9, 36.2, -32.8, -3.6)], 'l': [(-9.7, 21.4, -6.3, 81.2, 0.4, 0.1), (130.6, 38.2, -18.0, 33.1, -1.7, 0.1), (134.8, 47.9, -26.7, 16.4, -0.8, -0.2), (112.3, 60.9, -32.8, 15.8, -1.2, -0.6), (89.3, 39.9, -8.8, 54.8, 0.8, -0.6), (65.3, 24.9, 5.2, 50.8, 0.8, 0.4), (64.3, 13.9, 11.2, 11.8, -0.2, 0.4), (53.8, -5.1, 17.3, 0.4, -1.8, -0.2), (23.6, 1.7, -4.2, 31.9, -0.6, -0.2), (-4.7, 1.6, -6.7, 43.5, 0.1, -0.2), (-0.4, -4.3, -4.2, 11.9, -1.6, -0.2)]}
KEYS = kolo.keys(ROWS, ARMS)
