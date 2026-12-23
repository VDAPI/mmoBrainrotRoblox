import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../pyroblast"))
import pozoga  # noqa: E402  (the head upright, tempest/nawalnica.py arms)
from pozoga import burza, kin  # noqa: E402

HEADER = """Ball Lightning v1b (animacje.ballLightning, R01): the boulder. 0.14: the left hand winds the ball up over the belly, the right foot goes
far back. 0.23: side on, coiled low behind it, the left arm folded against the load, the weapon braced behind (the staff's butt on
the ground). 0.31: the hips shove first, the arm still gives. 0.38 (release): the lowest and longest shove, the left arm straight
at the target, one line from the back foot to the palm. 0.46: the ball rolls away; 0.57: with nothing left to lean on the mage
falls a step after it, the right foot passes. 0.68-0.78: gathers, stands.
Main keys = wand (FORWARD mount), variant staff (UPRIGHT mount).
Arms by pyroblast/pozoga.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.28, "hit": 0.38, "release": 0.38, "smooth": True, "run": True}
air = lambda x, y, z, k=None, o=10: dict(air=(x, y, z), out=o, **({"knee": k} if k else {}))
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
RB, LF = dict(at=(0.7, 1.62), out=24), dict(at=(-0.6, -0.95), out=10)
ROWS = [
    (0.06, "softens, the right foot goes back", None, [-2, -6, 0, -0.05], [-6, -8, 0], (0, 0), air(0.52, -1.3, 0.4), L0),
    (0.14, "the left hand winds the ball up", None, [-3, -18, 0, -0.42], [-8, -18, 0], (-8, 0), RB, air(-0.5, -1.7, -0.45)),
    (0.23, "COILED behind the load", None, [-4, -30, -2, -0.6], [-6, -26, 0], (0, 0), RB, LF),
    (0.31, "the hips shove, the arm still gives", None, [-24, -20, 2, -0.7], [-14, -16, 0], (0, 0), RB, LF),
    (0.38, "RELEASE: the longest, lowest shove, one line from the back foot to the palm", None, [-36, -10, 4, -0.84], [-22, -8, 2], (0, 0), RB, LF),
    (0.46, "the ball rolls out of the palm", None, [-31, -8, 3, -0.74], [-18, -6, 1], (0, 0), RB, LF),
    (0.57, "falls a step after it", None, [-16, 0, 0, -0.44], [-14, 0, 0], (0, 0), air(0.5, -1.5, 0.3), LF),
    (0.68, "gathers", None, [-5, 0, 0, -0.24], [-7, 0, 0], (0, 0), dict(at=(0.4, -0.15), out=8), air(-0.42, -1.72, -0.35)),
    (0.78, "stands", None, [0, 0, 0, -0.05], [-1, 0, 0], (0, 0), R0, L0),
]


def plant(i, el, yaw, butt=(1.4, -2.1, 1.3), long=2.02):
    """The staff's butt stays at one place on the ground: the hand's offset from its shoulder."""
    m = kin.worlds(burza.body(ROWS[i]))["waist"]
    sh, d = kin.ap(m, (.95, 1.37, 0)), kin.direction(el, yaw)
    return dict(handS=tuple(butt[k] + long * d[k] - sh[k] for k in range(3)), staff=(el, yaw))


R = [
    dict(hand=(0.35, -1.2, -0.45), wand=(4, -20), staff=(76, -20), handS=(0.4, -1.0, -0.55)),
    dict(hand=(0.7, -1.0, -0.4), wand=(10, -45), staff=(66, -30), handS=(0.55, -0.95, -0.4)),
    dict(hand=(0.7, -0.98, 0.62), wand=(-14, -94), **plant(2, 62, -20)),
    dict(hand=(0.6, -0.85, 0.9), wand=(-30, -102), **plant(3, 54, -12)),
    dict(hand=(0.54, -0.73, 1.06), wand=(-40, -105), **plant(4, 46, -6)),
    dict(hand=(0.55, -0.78, 1.0), wand=(-36, -104), **plant(5, 50, -8)),
    dict(hand=(0.75, -1.1, 0.25), wand=(0, -70), staff=(68, -20), handS=(0.75, -0.9, -0.45)),
    dict(hand=(0.5, -1.15, -0.55), wand=(16, -20), staff=(76, -20), handS=(0.45, -1.0, -0.65)),
    dict(hand=(0.2, -1.36, -0.45), wand=(12, -8), staff=(80, -10), handS=(0.25, -1.1, -0.75)),
]
L = [
    dict(hand=(-0.1, -1.0, -0.8)),
    dict(hand=(0.4, -0.25, -1.15)),
    dict(hand=(0.35, -0.55, -0.65)),
    dict(hand=(0.1, -0.35, -0.95)),
    dict(hand=(-0.15, -0.1, -1.44)),
    dict(hand=(-0.2, -0.05, -1.44)),
    dict(hand=(-0.45, -0.3, -1.25)),
    dict(hand=(-0.4, -1.05, -0.7)),
    dict(hand=(-0.12, -1.42, -0.2)),
]
ARMS = {'W': {'r': [(0.6, -7.4, 6.3, 62.3, -50.8, -0.0), (15.1, -10.4, 7.3, 66.2, -60.0, -0.1), (23.0, -21.1, 30.0, 30.4, -60.0, 8.5), (38.1, -22.8, 29.1, 0.0, -60.0, 9.0), (31.4, -31.8, 15.7, 0.0, -58.8, 10.3), (22.0, -43.7, 14.8, 10.2, -60.0, 14.7), (11.0, -72.6, -4.9, 55.0, -56.0, -0.1), (12.6, -23.6, 6.6, 56.3, -41.5, 0.0), (-1.7, -9.3, 4.8, 40.6, -25.8, -0.0)], 'l': [(1.8, 9.2, -8.7, 67.2, 1.7, -0.1), (40.6, 9.5, -10.0, 73.0, 1.7, -0.1), (-13.5, 22.6, -5.5, 109.9, 2.8, -0.2), (37.6, 24.7, -12.4, 99.8, 2.4, -0.2), (118.5, 16.4, -9.7, 37.7, 0.7, -0.1), (112.1, 14.4, -9.5, 36.8, 0.7, -0.1), (69.3, 9.3, -12.2, 55.3, 1.3, -0.1), (6.9, 10.7, -12.2, 61.3, 1.5, -0.1), (-16.7, 2.2, -4.5, 40.0, 1.1, -0.0)]}, 'S': {'r': [(-10.5, 28.1, 46.1, 69.7, -60.0, -49.8), (-15.0, 38.6, 55.0, 69.9, -60.0, -60.0), (12.8, 70.0, 61.4, 0.0, -57.7, -51.4), (-4.0, 9.2, 45.1, 68.5, -60.0, -38.3), (-6.0, -38.4, 14.3, 77.2, -60.0, -23.9), (2.4, -55.9, 6.4, 60.2, -60.0, -15.3), (16.3, 7.8, 56.6, 50.0, -60.0, -60.0), (3.2, 19.6, 47.6, 55.9, -60.0, -52.1), (6.8, 26.3, 31.8, 43.1, -60.0, -36.0)], 'l': [(1.8, 9.2, -8.7, 67.2, 1.7, -0.1), (40.6, 9.5, -10.0, 73.0, 1.7, -0.1), (-13.5, 22.6, -5.5, 109.9, 2.8, -0.2), (37.6, 24.7, -12.4, 99.8, 2.4, -0.2), (118.5, 16.4, -9.7, 37.7, 0.7, -0.1), (112.1, 14.4, -9.5, 36.8, 0.7, -0.1), (69.3, 9.3, -12.2, 55.3, 1.3, -0.1), (6.9, 10.7, -12.2, 61.3, 1.5, -0.1), (-16.7, 2.2, -4.5, 40.0, 1.1, -0.0)]}}
KEYS = pozoga.nawalnica.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": pozoga.nawalnica.keys(ROWS, ARMS.get("S"))}]
