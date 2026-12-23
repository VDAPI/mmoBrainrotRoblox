import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wyrok  # noqa: E402

HEADER = """Judgement v1a (animacje.judgement, R01): "the guilty one". 0.08: a dip, the left hand drawn to the hip. 0.24: the hop, the mace
straight at the sky where the sword of light forms. 0.33: it comes down before the body. 0.36 (hit, land): both feet planted very wide, back upright, the
left arm stabs out at the enemy, the mace falling past the right side. 0.36-0.49 the sword falls (Vfx/SgCleric): the arm
follows it down and at 0.49 the mace knocks on the ground beside him like a judge's gavel, the knees giving. A held breath, then the feet step home.
Arms by wyrok.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.25, "hit": 0.36, "land": 0.36, "lock": True, "trail": (0.24, 0.5)}
R, L = dict(at=(1.05, 0.12), out=34), dict(at=(-1.05, -0.12), out=24)
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
ROWS = [
    (0.02, "the knees give", "linear", [-1, 2, 0, -0.07], [-2, 2, 0], (1, 0), R0, L0),
    (0.04, "deeper", "linear", [-2, 4, 0, -0.2], [-4, 5, 0], (2, 0), R0, L0),
    (0.08, "GATHER: a dip, wound to the left, the left hand to the hip", "out", [-4, 8, 0, -0.42], [-8, 10, 0], (4, 0), R0, L0),
    (0.15, "off the ground, the mace goes up", "in", [2, 2, 0, 0.18], [4, 2, 0], (14, 0), dict(air=(0.4, -1.66, 0.12)), dict(air=(-0.38, -1.62, 0.05))),
    (0.24, "ZENITH: the mace at the sky, the chest open, one knee up", "out", [6, 4, 0, 0.95], [12, 8, 0], (24, 0), dict(air=(0.42, -0.88, 0.32)), dict(air=(-0.46, -0.5, -0.1))),
    (0.30, "falling, the feet open, the mace tips over to the right", "in", [2, -4, 0, 0.55], [3, -4, 0], (6, 0), dict(air=(0.82, -1.22, 0.16), out=20), dict(air=(-0.82, -1.18, -0.12), out=16)),
    (0.33, "the mace comes down before the body, never level at the side", "linear", [0, -11, 0, 0.15], [0, -12, 0], (3, 0), dict(air=(0.92, -1.56, 0.14), out=27), dict(air=(-0.92, -1.56, -0.12), out=20)),
    (0.36, "HIT: planted wide, the arm at the guilty one", "linear", [-2, -18, 0, -0.26], [-3, -20, 0], (0, 0), R, L),
    (0.43, "the sword falls, the arm goes down with it", "inOut", [-2, -18, 0, -0.32], [-3, -20, 2], (-2, 0), R, L),
    (0.49, "THE GAVEL: the mace knocks on the ground, the knees give", "in", [-6, -18, 0, -0.74], [-9, -22, -5], (-5, 0), R, L),
    (0.57, "held", "out", [-5, -17, 0, -0.62], [-6, -20, -4], (-3, 0), R, L),
    (0.605, "the mace comes off the ground", "in", [-4, -13, 0, -0.45], [-5, -15, -2], (-2, 0), dict(air=(0.88, -1.62, -0.06), out=26), L),
    (0.64, "the right foot comes in", "out", [-2, -8, 0, -0.26], [-3, -9, 0], (0, 0), dict(air=(0.72, -1.6, 0.0), out=18), L),
    (0.70, "then the left", "inOut", [-1, -3, 0, -0.12], [-1, -3, 0], (0, 0), R0, dict(air=(-0.66, -1.62, -0.1), out=14)),
    (0.75, "stands", "inOut", [0, 0, 0, -0.005], [0, 0, 0], (0, 0), R0, L0),
]
RIGHT = [dict(hand=(1.08, -0.08, -0.22), aim=(12, -5)), dict(hand=(1.2, 0.0, -0.45), aim=(24, -10)), dict(hand=(1.35, 0.25, -0.7), aim=(50, -10)), dict(hand=(1.35, 1.9, -0.7), aim=(76, -20)), dict(hand=(1.3, 3.55, -0.2), aim=(84, -60)),
         dict(hand=(1.6, 2.35, -0.8), aim=(45, -35)), dict(hand=(1.65, 1.0, -0.75), aim=(-5, -45)), dict(hand=(1.6, 0.05, 0.3), aim=(-42, -92)), dict(hand=(1.75, 0.2, 0.2), aim=(-14, -92)),
         dict(hand=(1.55, -0.45, 0.0), aim=(-66, -95)), dict(hand=(1.5, -0.38, 0.0), aim=(-58, -92)), dict(hand=(1.55, -0.27, -0.18), aim=(-43, -80)), dict(hand=(1.32, -0.12, -0.26), aim=(-26, -56)),
         dict(hand=(1.2, 0.0, -0.45), aim=(10, -15)), dict(hand=(1.05, -0.02, -0.5), aim=(22, -4))]
LEFT = [dict(hand=(-1.1, -0.13, 0.05)), dict(hand=(-1.25, -0.1, 0.1)), dict(hand=(-1.45, -0.1, 0.25)), dict(hand=(-1.5, 0.55, 0.3)), dict(hand=(-1.5, 1.35, 0.35)), dict(hand=(-1.4, 1.45, -0.55)), dict(hand=(-1.36, 1.2, -1.25)),
        dict(hand=(-1.3, 0.92, -1.85)), dict(hand=(-1.3, 0.74, -1.85)), dict(hand=(-1.3, 0.05, -1.8)), dict(hand=(-1.3, 0.18, -1.8)),
        dict(hand=(-1.23, 0.28, -1.45)), dict(hand=(-1.15, 0.35, -1.1)), dict(hand=(-1.15, 0.05, -0.5)), dict(hand=(-1.0, -0.12, -0.15))]
ARMS = {'r': [(-21.8, -12.8, 5.9, 49.9, -12.5, -5.3), (-29.6, -29.8, 9.8, 78.2, -17.7, -2.9), (-32.7, -62.4, 12.3, 113.5, -17.9, 8.8), (54.3, -32.4, 13.3, 82.5, -59.9, -59.2), (144.5, -67.4, -13.0, 0.0, -60.0, -59.5), (108.5, -63.4, -31.0, 0.0, -60.0, -52.5), (56.2, -59.7, -39.2, 0.1, -60.0, -44.4), (21.5, -85.4, -26.0, 0.0, -60.0, -59.5), (41.5, -86.4, -37.0, 0.0, -60.0, -17.5), (-28.5, -125.4, -40.0, 0.0, -60.0, -59.5), (-9.4, -110.7, -38.2, 0.0, -60.0, -59.4), (17.5, -89.4, -35.0, 0.0, -60.0, -36.5), (32.8, -48.5, -12.2, 4.1, -59.9, -9.6), (4.0, -9.9, 3.2, 43.6, -35.7, 2.7), (3.6, -4.9, 2.0, 27.1, -8.9, -0.1)], 'l': [(-23.1, 5.1, -6.1, 39.5, -0.2, 0.5), (-32.4, 18.1, -14.0, 63.2, -0.4, -0.1), (-33.9, 33.9, -26.1, 83.1, -0.1, 0.1), (-45.3, 55.6, -46.9, 84.8, 0.9, -0.1), (-41.9, 48.9, -42.1, 90.1, -0.1, 0.1), (-33.4, 46.2, -38.8, 119.0, 1.5, -0.1), (-1.5, 32.5, -47.0, 96.4, 0.8, 0.2), (25.7, 24.9, -56.3, 63.4, -1.0, 0.0), (26.5, 25.5, -53.0, 62.4, -0.2, 0.2), (15.9, 30.1, -46.1, 50.5, -0.2, -0.5), (17.5, 25.5, -45.0, 52.4, -1.2, 0.2), (1.0, 30.7, -32.9, 81.5, -0.4, 0.0), (-13.8, 21.5, -19.4, 92.4, 0.7, -0.1), (-24.0, 15.7, -8.0, 67.5, 1.0, 0.5), (-10.4, 6.2, -0.9, 25.7, -0.2, -0.3)]}
KEYS = wyrok.keys(ROWS, ARMS, LEFT)
