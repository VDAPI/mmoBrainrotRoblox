import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kolo  # noqa: E402
from kolo import h  # noqa: E402

HEADER = """Wheel of Fortune v1b (animacje.wheelOfFortune, R01): the capstan. The wheel lies flat and he shoves its bar round from the side.
0.14: turned to the right, both hands on the bar (right above left), the left foot dug in behind. 0.21-0.33: strain, the body sinks lower and
lower against it, the elbows bent. 0.38: it gives, the front foot leaves the ground. 0.50 (hit): shoved away: the foot lands far ahead, one
slope from the heel to the hands, and he already turns with it. 0.57-0.66: both hands ride the rim on, one wide level arc across the front to
the far left, the trunk wound after them; 0.75 stands. The bar hand is low, so the mace lies level along the rim and a staff stands clear of the head.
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
    (0.50, "HIT: the wheel shoved away, one line from the heel to the hands", None, [-34, -66, 0, -0.22], [-10, -18, 0], (0, -50), R2, L),
    (0.57, "after it: the arms sweep round with the bar", None, [-18, -36, 0, -0.4], [-10, 14, 0], (4, -5), R2, L),
    (0.66, "it runs by itself, the body comes up and round", None, [-6, -2, 0, -0.32], [-6, 28, 0], (6, 0), dict(air=(0.9, -1.58, 0.1), out=45), dict(air=(-0.8, -1.5, -0.1), out=-10)),
    (0.71, "the right foot comes home", None, [-2, 2, 0, -0.14], [-2, 16, 0], (6, 0), dict(air=(0.7, -1.62, 0.05), out=24), L0),
    (0.75, "stands", None, [0, 0, 0, -0.01], [0, 0, 0], (6, 0), R0, L0),
]
RIGHT = [h(1.25, 0.3, -0.6, 20, -30), h(1.4, 0.5, 0.7, 28, -85, (52, 160)), h(1.55, 0.4, 0.75, 28, -88, (52, 160)), h(1.7, 0.3, 0.75, 28, -88, (52, 160)), h(1.9, 0.5, 0.75, 28, -88, (52, 160)),
         h(2.1, 0.65, 0.7, 28, -84, (52, 160)), h(2.25, 0.7, -0.1, 26, -78, (54, 165)), h(1.5, 0.75, -1.65, 25, -40, (62, 165)), h(-0.1, 0.8, -1.9, 22, 15, (68, 190)), h(0.35, 0.6, -1.5, 20, 5), h(0.95, 0.25, -0.95, 14, -5)]
LEFT = [h(-0.4, 0.4, -1.15), h(1.3, 0.05, -0.4), h(1.5, -0.05, -0.2), h(1.7, -0.2, -0.1), h(2.1, -0.15, -0.05),
        h(2.3, 0.0, -0.25), h(1.7, 0.2, -1.2), h(-0.2, 0.6, -1.95), h(-1.75, 0.75, -0.9), h(-1.6, 0.5, -0.8), h(-1.2, 0.1, -0.5)]
ARMS = {'r': [(40.9, 1.5, -9.9, 25.7, -41.0, 6.8), (42.0, 0.9, -0.5, 68.0, -59.9, -37.7), (59.6, 11.8, 2.4, 69.4, -60.0, -44.0), (70.6, 13.8, 5.4, 74.4, -60.0, -56.0), (105.6, 15.6, 2.4, 34.3, -59.8, -45.9), (122.0, 15.2, 0.8, 13.5, -59.9, -35.2), (130.3, 49.3, 20.7, 3.2, -58.1, -5.9), (136.0, 64.2, 42.8, 1.5, -58.9, 30.8), (99.0, 23.2, 20.8, 0.5, -59.9, -1.2), (50.3, -29.4, -35.8, 28.6, -57.4, 19.5), (39.4, -8.8, -7.8, 9.8, -35.3, 6.5)], 'l': [(-18.7, 3.5, 3.5, 88.9, 0.8, -0.1), (32.3, -20.6, 8.7, 52.2, -2.6, 0.1), (30.3, -31.6, -0.3, 80.2, 0.4, 0.1), (41.3, -45.9, -14.8, 87.2, 1.3, 0.5), (73.6, -43.3, -18.2, 49.9, 0.4, -0.2), (84.3, -36.9, -18.8, 40.2, -1.7, -0.5), (49.3, -13.6, -12.3, 86.2, 1.4, 0.1), (49.7, -9.3, -18.4, 77.4, 1.3, 0.4), (52.3, -8.6, -23.3, 50.2, -0.6, 0.1), (27.8, -8.6, -24.3, 46.4, 1.0, 0.0), (-8.0, -0.3, -11.9, 45.5, 0.6, 0.0)]}
KEYS = kolo.keys(ROWS, ARMS)
