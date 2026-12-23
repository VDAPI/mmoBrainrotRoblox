import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kolo  # noqa: E402
from kolo import h  # noqa: E402

HEADER = """Wheel of Fortune v1b (animacje.wheelOfFortune, R01): the capstan. The wheel lies flat and he shoves its bar round from the side.
0.14: turned to the right, both hands on the bar (right above left), the left foot dug in behind. 0.21-0.33: strain, the body sinks lower and
lower against it, the elbows bent. 0.38: it gives, the front foot leaves the ground. 0.50 (hit): shoved away: the foot lands far ahead, the
arms and the back leg long, one slope from the heel to the hands. 0.57-0.66: he is carried round with it to face the target, arms opening; 0.75 stands.
One set of keys for every weapon (mace = FORWARD, holy staff = UPRIGHT mount).
Arms by kolo.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.5, "lock": True, "smooth": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
L = dict(at=(-1.35, -0.3), out=-75)
R1, R2 = dict(at=(0.35, 0.3), out=80), dict(at=(1.12, 0.15), out=76)
ROWS = [
    (0.06, "turns to the bar, the left foot goes back", None, [-2, -24, 0, -0.06], [-3, -10, 0], (0, -30), dict(at=(0.36, 0.05), out=25), dict(air=(-0.6, -1.5, -0.1), out=-20)),
    (0.14, "HANDS ON: the bar taken before the chest, the drive foot dug in", None, [-14, -74, 0, -0.3], [-6, -14, 0], (-8, -75), R1, L),
    (0.21, "the shoulders go in", None, [-26, -80, 0, -0.42], [-12, -20, 0], (-18, -85), R1, L),
    (0.31, "STRAIN: lower and lower, the wheel creeps", None, [-37, -80, 0, -0.55], [-15, -24, 0], (-26, -85), R1, L),
    (0.38, "it gives, the front foot leaves the ground", None, [-38, -80, 0, -0.4], [-13, -25, 0], (-15, -80), dict(air=(0.6, -1.6, 0.25), out=78), L),
    (0.44, "the legs drive through", None, [-39, -78, 0, -0.25], [-10, -26, 0], (-8, -76), dict(air=(1.05, -1.7, 0.2), out=80), L),
    (0.50, "HIT: the wheel shoved away, one line from the heel to the hands", None, [-39, -76, 0, -0.18], [-8, -27, 0], (0, -66), R2, L),
    (0.57, "after it: the arms sweep round with the bar", None, [-29, -56, 0, -0.36], [-8, -4, 0], (6, -25), R2, L),
    (0.66, "it runs by itself, the body comes up and round", None, [-6, -18, 0, -0.3], [-2, 8, 0], (14, 0), dict(air=(0.9, -1.75, 0.1), out=45), dict(air=(-0.8, -1.5, -0.1), out=-10)),
    (0.71, "the right foot comes home", None, [-1, -5, 0, -0.12], [0, 3, 0], (10, 0), dict(air=(0.7, -1.62, 0.05), out=24), L0),
    (0.75, "stands", None, [0, 0, 0, -0.01], [0, 0, 0], (6, 0), R0, L0),
]
U = (32, 145)
RIGHT = [h(1.25, 0.25, -0.6, 20, -30), h(1.3, 0.9, 0.55, 52, -85, U), h(1.4, 0.85, 0.6, 55, -88, U), h(1.55, 0.75, 0.6, 56, -88, U), h(1.75, 0.95, 0.6, 54, -88, U),
         h(1.95, 1.2, 0.58, 50, -86, U), h(2.1, 1.35, 0.5, 48, -84, U), h(2.15, 1.3, -0.05, 50, -78, (35, 155)), h(1.8, 0.8, -0.65, 32, -48), h(1.45, 0.35, -0.75, 20, -25), h(1.15, 0.1, -0.6, 12, -10)]
LEFT = [h(-0.4, 0.4, -1.15), h(1.3, 0.05, -0.4), h(1.5, -0.05, -0.2), h(1.7, -0.2, -0.1), h(2.1, -0.15, -0.05),
        h(2.4, 0.0, 0.0), h(2.55, 0.1, -0.05), h(2.1, 0.3, -0.95), h(0.3, 0.85, -1.8), h(-0.8, 0.45, -1.2), h(-1.05, 0.0, -0.5)]
ARMS = {'r': [(43.7, 2.9, -7.3, 22.4, -41.0, 4.0), (34.7, 8.9, -6.3, 101.4, -60.0, -32.0), (42.9, 23.5, -0.9, 114.7, -60.0, -34.2), (71.7, 26.9, 3.7, 102.4, -60.0, -49.0), (107.7, 17.9, -2.3, 61.4, -60.0, -54.0), (147.3, 18.8, 1.9, 11.4, -59.9, -45.2), (153.7, 20.9, 2.7, 0.4, -60.0, -38.0), (152.6, 6.0, 14.8, 0.4, -60.0, -31.8), (71.3, -21.7, 24.0, 27.8, -59.9, -18.8), (17.3, -23.7, 7.0, 59.8, -55.9, -6.8), (5.3, -10.7, 4.0, 42.8, -35.9, -3.8)], 'l': [(-18.7, 3.5, 3.5, 88.9, 0.8, -0.1), (32.3, -20.6, 8.7, 52.2, -2.6, 0.1), (30.3, -31.6, -0.3, 80.2, 0.4, 0.1), (40.6, -47.3, -17.2, 87.9, 1.4, -0.2), (73.6, -43.3, -18.2, 49.9, 0.4, -0.2), (108.0, -43.9, -18.2, 3.8, -0.8, -0.2), (110.0, -41.9, -18.2, 1.8, -0.8, -0.2), (104.0, -49.9, -10.2, 2.8, -2.8, -0.2), (87.2, -28.3, 0.9, 5.0, -1.9, 0.1), (27.0, -10.3, -3.9, 45.5, -0.4, 0.0), (-0.2, -1.6, -4.3, 31.4, 1.0, 0.0)]}
KEYS = kolo.keys(ROWS, ARMS)
