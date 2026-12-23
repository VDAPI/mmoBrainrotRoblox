import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wyrok  # noqa: E402

HEADER = """Judgement v1b (animacje.judgement, R01): "the sentence falls". 0.09: coiled low to the left, the mace across the hips. 0.24: a
tucked hop, the open left hand high under the sword of light. 0.36 (hit, land): the left foot lands in front, the mace
is swept out level to the right, the palm comes down over the enemy. 0.36-0.49 the sword falls (Vfx/SgCleric) and the
palm goes down with it; at 0.49 the right knee touches the ground the mace head sinks and the hand holds the enemy down. Then he rises.
Arms by wyrok.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.24, "hit": 0.36, "land": 0.36, "lock": True, "trail": (0.18, 0.38)}
L = dict(at=(-0.75, -0.85), out=22)
LK = dict(at=(-0.75, -0.85), out=22, knee=(-0.3, 1, -1))
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
down = (0.3, -1, -0.5)
ROWS = [
    (0.02, "the knees give", "linear", [-1, 3, 0, -0.07], [-2, 4, 0], (0, 0), R0, L0),
    (0.045, "deeper", "linear", [-3, 8, 0, -0.24], [-5, 9, 0], (0, 0), R0, L0),
    (0.09, "COIL: low, wound to the left, the mace across the hips", "out", [-5, 16, 0, -0.5], [-10, 18, 0], (0, 0), R0, L0),
    (0.16, "off the ground, the left hand goes up", "in", [0, 10, 0, 0.18], [0, 10, 0], (12, 0), dict(air=(0.4, -1.66, 0.12)), dict(air=(-0.4, -1.6, 0.02))),
    (0.25, "ZENITH: tucked, the palm under the sword", "out", [4, -4, 0, 0.92], [8, -6, 0], (22, 0), dict(air=(0.44, -0.3, 0.62)), dict(air=(-0.5, -0.12, -0.3), out=14)),
    (0.31, "falling, the mace sweeps to the right", "linear", [0, -8, 0, 0.42], [0, -10, 0], (6, 0), dict(air=(0.5, -1.0, 0.75)), dict(air=(-0.64, -1.2, -0.62), out=18)),
    (0.36, "HIT: the left foot down, the mace level to the right, the palm over the enemy", "linear", [-1, -10, 0, -0.52], [-2, -12, 0], (0, 0),
     dict(air=(0.55, -1.55, 1.0), knee=down), L),
    (0.43, "the palm goes down with the sword", "inOut", [-3, -10, 0, -0.68], [-6, -12, 0], (-3, 0), dict(air=(0.55, -1.56, 0.98), knee=down), LK),
    (0.49, "THE SENTENCE: the knee on the ground, the enemy held down", "in", [-5, -12, 0, -1.02], [-17, -15, 0], (-8, 0), dict(air=(0.55, -1.72, 0.92), knee=down), LK),
    (0.59, "held down", "out", [-6, -12, 0, -1.04], [-19, -16, 0], (-8, 0), dict(air=(0.55, -1.72, 0.92), knee=down), LK),
    (0.67, "rises", "inOut", [-3, -6, 0, -0.48], [-5, -6, 0], (0, 0), dict(air=(0.46, -1.4, 0.42)), L),
    (0.72, "the front foot comes home", "inOut", [-1, -2, 0, -0.18], [-2, -2, 0], (0, 0), R0, dict(air=(-0.52, -1.76, -0.4), out=12)),
    (0.76, "stands", "inOut", [0, 0, 0, -0.005], [0, 0, 0], (0, 0), R0, L0),
]
RIGHT = [dict(hand=(0.9, -0.06, -0.45), aim=(8, 14)), dict(hand=(0.75, 0.0, -0.95), aim=(16, 30)), dict(hand=(0.25, 0.0, -1.2), aim=(0, 66)), dict(hand=(0.35, 0.35, -1.2), aim=(-8, 60)),
         dict(hand=(0.7, 1.05, -0.85), aim=(-24, 24)), dict(hand=(1.75, 0.72, -0.6), aim=(-12, -40)), dict(hand=(2.15, 0.35, 0.15), aim=(4, -92)),
         dict(hand=(2.15, 0.25, 0.2), aim=(6, -95)), dict(hand=(2.0, -0.62, 0.15), aim=(-20, -92)), dict(hand=(2.0, -0.68, 0.15), aim=(-20, -94)),
         dict(hand=(1.7, 0.05, -0.2), aim=(10, -60)), dict(hand=(1.25, 0.0, -0.45), aim=(16, -20)), dict(hand=(1.05, -0.02, -0.5), aim=(22, -4))]
LEFT = [dict(hand=(-1.1, 0.0, 0.05)), dict(hand=(-1.25, 0.1, 0.15)), dict(hand=(-1.45, 0.45, 0.35)), dict(hand=(-1.75, 1.6, -0.1), elb=(-1.7, 0.95, 0.1)), dict(hand=(-1.3, 3.7, -0.5)),
        dict(hand=(-1.2, 2.6, -1.35), elb=(-1.7, 1.95, -0.7), f=40), dict(hand=(-1.0, 1.1, -1.65), elb=(-1.2, 0.95, -0.95), f=15),
        dict(hand=(-1.05, 0.8, -1.65), elb=(-1.25, 0.65, -0.95), f=10), dict(hand=(-1.3, -0.55, -1.55), elb=(-1.5, 0.02, -0.9), f=0),
        dict(hand=(-1.3, -0.68, -1.55), elb=(-1.5, -0.08, -0.9), f=0), dict(hand=(-1.35, 0.1, -1.1), elb=(-1.6, 0.35, -0.5)),
        dict(hand=(-1.15, 0.0, -0.5)), dict(hand=(-1.0, -0.12, -0.15))]
ARMS = {'r': [(-14.7, 7.3, 0.3, 51.9, -26.4, 4.4), (-7.0, 10.7, 6.0, 73.9, -43.5, 11.4), (-1.4, 30.8, 12.8, 76.9, -60.0, 59.1), (28.1, 53.8, 23.6, 16.7, -54.6, 7.7), (32.4, 55.0, 15.3, 0.1, -59.7, 5.2), (52.1, -10.4, 12.5, 0.0, -59.8, -6.7), (68.6, -80.4, -11.2, 0.1, -60.0, -50.9), (71.6, -84.4, -11.2, 0.1, -60.0, -55.9), (55.6, -67.4, -7.2, 0.1, -60.0, -48.9), (55.6, -69.4, -10.2, 0.1, -60.0, -46.9), (14.2, -50.2, 9.7, 62.6, -59.6, -38.5), (-7.2, -18.7, 5.1, 62.4, -36.2, -5.4), (-1.4, -4.8, 2.4, 37.4, -13.7, -2.1)], 'l': [(-33.0, 22.8, -5.2, 60.9, 0.4, 0.3), (-43.0, 39.8, -9.2, 92.9, 0.4, 0.3), (-39.3, 55.6, -18.3, 133.6, 1.1, -0.4), (26.7, 38.4, -11.9, 101.0, -0.4, 0.3), (128.7, 29.3, 0.1, 25.4, -0.1, 0.7), (98.2, 14.8, -18.9, 44.5, 2.6, 1.8), (43.6, -14.8, -65.7, 66.2, 1.0, 1.1), (26.7, -3.4, -77.3, 81.6, 0.1, 0.6), (-11.4, 7.7, -62.4, 69.3, -0.4, -0.1), (-14.3, 6.2, -61.9, 66.7, -0.3, 0.3), (-16.2, 2.5, -53.2, 81.1, 1.1, 0.4), (-25.9, -1.4, -15.4, 68.9, 0.4, 0.5), (-12.4, 8.2, -0.7, 29.2, -1.0, 0.1)]}
KEYS = wyrok.keys(ROWS, ARMS, LEFT)
