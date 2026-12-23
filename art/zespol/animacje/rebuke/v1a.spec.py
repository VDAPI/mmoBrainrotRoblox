import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zapora  # noqa: E402

HEADER = """Rebuke v1a (animacje.rebuke, R01): "the bar of the gate". 0.05-0.11: the mace comes up level
across the ribs, the left palm on its shaft below the head, the weight is on the right foot, set far back. From 0.155 the body tips
first. 0.20 (hit): the left foot stamps, the bar is shoved out at the cone, the right elbow wide, the right leg is one long line with the back. 0.265: the
arms run out. 0.30: they resist, the elbows give; 0.37: the second shove, the longest reach. Then he stands up and the
left hand lets go. `run`: on the move the arms and the waist carry the shove.
Arms by zapora.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.26, "hit": 0.2, "run": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
def RB(root):  # the back foot, turned out
    return zapora.stand(root, "r", 0.72, 1.02, 68)


def LF(root):  # the front foot
    return zapora.stand(root, "l", -0.45, -0.6, 10)


ROWS = [
    (0.05, "the knees give, the mace comes up across, the right foot leaves the ground", "linear", [3, -4, 0, -0.1], [3, -6, 0], (0, 0),
     dict(air=(0.5, -1.55, 0.4), out=30), L0),
    (0.11, "LOAD: the bar drawn to the ribs, the weight on the back leg, the left foot up", "out", [8, -8, 0, -0.2], [9, -8, 0], (0, 0),
     RB, dict(air=(-0.4, -1.55, -0.25), out=8)),
    (0.155, "the whole body tips into the push", "linear", [-9, -4, 0, -0.18], [0, -4, 0], (0, 0), RB, dict(air=(-0.44, -1.62, -0.55), out=10)),
    (0.2, "HIT: the bar is shoved out, the left foot stamps, the body is one line behind it", "linear", [-24, 0, 0, -0.18], [-6, 0, 0], (0, 0), RB, LF),
    (0.265, "the arms run out, all the weight on the bar", "out", [-32, 2, 0, -0.2], [-9, 1, 0], (0, 0), RB, LF),
    (0.3, "they resist: the elbows give a little", "inOut", [-30, 1, 0, -0.19], [-6, 0, 0], (0, 0), RB, LF),
    (0.37, "and are heaved off: the second shove, the longest reach", "out", [-37, 3, 0, -0.21], [-11, 1, 0], (0, 0), RB, LF),
    (0.47, "the push ends, the left hand lets go", "inOut", [-14, 1, 0, -0.14], [-4, 0, 0], (0, 0), dict(air=(0.6, -1.45, 0.72), out=46), LF),
    (0.56, "stands", "inOut", [-1, 0, 0, -0.03], [-1, 0, 0], (0, 0), R0, dict(air=(-0.38, -1.76, -0.2), out=8)),
]
ROWS = [(*r[:6], *(f(r[3]) if callable(f) else f for f in r[6:8])) for r in ROWS]
E = dict(elb=(2.0, 0.85, -0.75))  # the right elbow wide: from behind it reads as a push
RIGHT = [dict(hand=(1.0, 0.1, -0.68), aim=(16, 34)), dict(hand=(0.75, 0.62, -0.6), aim=(8, 84)), dict(hand=(0.8, 0.8, -1.1), aim=(10, 86), **E),
         dict(hand=(0.85, 0.95, -1.75), aim=(10, 88), **E), dict(hand=(0.82, 0.78, -1.95), aim=(10, 88), **E), dict(hand=(0.85, 0.82, -1.62), aim=(10, 88), **E), dict(hand=(0.8, 0.72, -2.02), aim=(10, 88), **E),
         dict(hand=(0.95, 0.4, -1.4), aim=(16, 55)), dict(hand=(1.02, 0.0, -0.6), aim=(18, 8))]
LEFT = [dict(hand=(-0.75, 0.22, -0.75))] + [dict(zapora.bar(r, 0.85), elb=(-1.1, 0.3, -0.85)) for r in RIGHT[1:7]] + [dict(hand=(-0.9, 0.3, -1.45)), dict(hand=(-1.05, -0.05, -0.4))]
ARMS = {'r': [(13.0, 43.6, 20.2, 29.2, -30.4, -0.4), (-11.4, 73.8, 49.4, 68.9, -37.0, -1.2), (-2.6, 50.2, 73.9, 95.4, -48.2, -3.3), (25.0, 38.7, 96.5, 100.2, -46.2, 1.4), (35.6, 30.8, 98.4, 108.9, -47.0, -0.2), (28.3, 18.1, 88.2, 126.2, -53.7, -1.5), (44.0, 28.6, 100.7, 114.2, -49.4, 2.3), (10.9, 36.7, 51.9, 76.3, -49.1, -5.3), (1.7, 6.3, 6.0, 40.8, -21.9, -2.4)], 'l': [(-13.0, -21.3, -8.2, 63.4, 0.8, -0.3), (4.2, -58.0, -24.7, 75.1, 0.4, 0.6), (25.2, -65.7, -44.8, 77.3, 1.1, -0.7), (54.7, -105.4, -80.5, 55.9, -1.5, 0.1), (54.7, -125.1, -96.3, 50.4, -1.0, -0.0), (45.0, -105.9, -79.8, 66.6, -0.7, -0.3), (42.6, -132.0, -108.5, 50.8, -1.2, -0.9), (16.9, -45.9, -49.1, 51.5, 0.8, 0.5), (-8.6, -23.0, -10.9, 34.7, -0.0, 0.1)]}
KEYS = zapora.keys(ROWS, ARMS, LEFT)
