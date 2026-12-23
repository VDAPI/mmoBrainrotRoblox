import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zapora  # noqa: E402

HEADER = """Rebuke v1a (animacje.rebuke, R01): "the bar of the gate". 0.05-0.11: the mace comes up level
across the ribs, the left palm on its shaft below the head, the weight is on the right foot, set far back. From 0.155 the body tips
first. 0.20 (hit): the left foot stamps, the bar is shoved out level at the cone, the right leg is one long line with the back. 0.265: the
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
RIGHT = [dict(hand=(0.92, 0.1, -0.68), aim=(16, 34)), dict(hand=(0.6, 0.55, -0.6), aim=(5, 86)), dict(hand=(0.56, 0.6, -1.2), aim=(5, 88)),
         dict(hand=(0.5, 0.45, -2.0), aim=(5, 90)), dict(hand=(0.48, 0.2, -2.2), aim=(5, 91)), dict(hand=(0.5, 0.25, -1.86), aim=(5, 91)), dict(hand=(0.46, 0.12, -2.24), aim=(5, 91)),
         dict(hand=(0.8, 0.2, -1.5), aim=(12, 55)), dict(hand=(1.02, 0.0, -0.6), aim=(18, 8))]
LEFT = [dict(hand=(-0.75, 0.22, -0.75))] + [zapora.bar(r) for r in RIGHT[1:7]] + [dict(hand=(-0.9, 0.3, -1.45)), dict(hand=(-1.05, -0.05, -0.4))]
ARMS = {'r': [(15.0, 44.7, 18.5, 28.4, -31.8, -1.8), (-6.5, 85.5, 46.2, 60.3, -40.2, -1.8), (-0.4, 83.1, 68.1, 60.5, -45.6, 2.4), (4.6, 93.6, 94.6, 28.0, -28.9, 2.1), (4.5, 91.2, 102.4, 27.7, -26.8, 1.3), (4.2, 79.0, 91.1, 55.2, -41.3, -1.0), (8.5, 81.5, 107.2, 47.3, -36.2, 3.2), (24.0, 61.7, 52.5, 36.4, -39.8, 1.2), (9.6, 7.2, 6.2, 26.0, -15.5, -3.1)], 'l': [(-12.7, -8.6, -0.3, 64.2, 1.4, 0.1), (-11.6, -25.4, 9.3, 88.8, 1.8, 0.3), (18.4, -24.4, -3.7, 83.8, -0.2, 0.3), (75.8, -19.8, 0.0, 36.3, -0.8, -0.4), (91.6, -20.2, 2.9, 22.2, -0.8, -0.6), (65.8, -23.8, 0.0, 47.3, 1.2, -0.4), (91.3, -23.3, 2.5, 32.5, -0.9, -0.4), (40.4, -5.6, -2.4, 44.9, 0.0, 0.4), (-2.0, 0.5, -3.7, 29.3, 0.1, 0.1)]}
KEYS = zapora.keys(ROWS, ARMS, LEFT)
