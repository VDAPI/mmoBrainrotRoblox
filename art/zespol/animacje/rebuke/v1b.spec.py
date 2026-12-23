import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zapora  # noqa: E402

HEADER = """Rebuke v1b (animacje.rebuke, R01): "away with you". 0.05-0.11: turned to the right, the left fist
crosses to the right side of the chest, the mace swings out to the right, the right foot is up. From 0.155 the hips
turn and the forearm opens. 0.20 (hit): the foot stamps and the back of the hand goes through the middle of the cone, shoulder
high, while the mace flies back as the counterweight. 0.27: the hand reaches the left edge of the cone: one long line
from the fist to the mace head. 0.40: he stands so; then both arms fall. `run`: on the move the arms and the waist carry it.
Arms by zapora.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.26, "hit": 0.2, "run": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)


def RF(root):  # the front foot
    return zapora.stand(root, "r", 0.5, -0.47, 10)


def LB(root):  # the back foot, turned out
    return zapora.stand(root, "l", -0.87, 0.5, 60)


ROWS = [
    (0.05, "the left hand crosses over, the mace swings out to the right", "linear", [1, -8, 0, -0.05], [1, -12, 0], (0, 0), R0, L0),
    (0.11, "WIND: turned to the right, the left fist at the right side of the chest, the right foot up", "out", [3, -20, 0, -0.06], [2, -27, 0], (0, 0),
     dict(air=(0.45, -1.2, -0.35), out=8), dict(air=(-0.7, -1.66, 0.3), out=40)),
    (0.155, "the hips turn, the forearm opens", "linear", [-2, -8, 0, -0.08], [-2, -10, 0], (0, 0), dict(air=(0.52, -1.4, -0.5), out=10), LB),
    (0.2, "HIT: the foot stamps, the back of the hand goes through the middle of the cone, the mace swings behind", "linear", [-8, 5, 0, -0.08], [-8, 5, 0], (0, 0), RF, LB),
    (0.27, "the arm runs out to the left edge, the mace flies out behind", "out", [-9, 13, 0, -0.07], [-8, 17, 0], (0, 0), RF, LB),
    (0.4, "stands so: gone", "inOut", [-8, 14, 0, -0.07], [-5, 19, 0], (0, 0), RF, LB),
    (0.48, "the arm falls, the mace swings back out", "inOut", [-3, 6, 0, -0.06], [-2, 6, 0], (0, 0), RF, dict(air=(-0.64, -1.62, 0.3), out=32)),
    (0.58, "stands", "inOut", [0, 0, 0, -0.02], [0, 0, 0], (0, 0), dict(air=(0.4, -1.76, -0.18), out=8), L0),
]
ROWS = [(*r[:6], *(f(r[3]) if callable(f) else f for f in r[6:8])) for r in ROWS]
RIGHT = [dict(hand=(1.25, 0.0, -0.35), aim=(14, -20)), dict(hand=(1.55, 0.1, 0.25), aim=(0, -75)), dict(hand=(1.5, 0.05, 0.35), aim=(-6, -115)),
         dict(hand=(1.32, 0.3, 0.62), aim=(-2, -146)), dict(hand=(1.05, 0.45, 0.6), aim=(10, -166)), dict(hand=(1.05, 0.4, 0.62), aim=(5, -168)),
         dict(hand=(1.45, 0.0, 0.25), aim=(-10, -100)), dict(hand=(1.15, -0.05, -0.25), aim=(8, -20))]
LEFT = [dict(hand=(-0.35, 0.45, -1.0)), dict(hand=(0.75, 0.95, -0.85), elb=(-0.25, 0.9, -1.0)), dict(hand=(0.05, 1.12, -1.5), elb=(-0.55, 1.0, -1.1)),
        dict(hand=(-1.3, 1.2, -1.45)), dict(hand=(-1.9, 1.35, -1.0)), dict(hand=(-1.98, 1.28, -0.85)),
        dict(hand=(-1.5, 0.3, -0.7)), dict(hand=(-1.05, -0.08, -0.2))]
ARMS = {'r': [(28.8, 0.9, 3.3, 5.4, -21.8, 2.8), (41.4, -36.5, -12.3, 1.2, -45.6, -1.5), (28.7, -101.4, -9.0, 1.1, -37.7, -10.4), (41.2, -141.7, 14.8, 0.1, -58.0, -8.4), (50.9, -179.5, 16.2, 0.0, -57.8, -11.4), (51.9, -179.5, 20.2, 0.0, -59.8, -18.4), (22.4, -100.5, 17.9, 5.9, -40.8, -4.1), (-4.5, -20.8, 4.5, 30.0, -17.6, -3.5)], 'l': [(1.0, -13.9, 5.2, 66.6, 1.3, -0.3), (45.0, -51.3, -18.2, 39.4, -1.2, 0.7), (58.7, -51.4, -32.9, 37.8, -1.1, -0.1), (66.4, -24.5, -33.5, 52.4, 0.6, 0.4), (85.4, -20.5, -31.5, 33.4, -0.4, 0.4), (82.9, -13.6, -25.9, 25.8, -0.7, 0.1), (18.4, -4.7, -20.8, 40.0, 0.4, 0.7), (-10.7, 3.9, -3.4, 29.8, 0.4, 0.5)]}
KEYS = zapora.keys(ROWS, ARMS, LEFT)
