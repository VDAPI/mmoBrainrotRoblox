import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wyrok  # noqa: E402

HEADER = """Judgement v1a (animacje.judgement, R01): "the guilty one". 0.08: a dip, the left hand drawn to the hip. 0.24: the hop, the mace
straight at the sky where the sword of light forms. 0.36 (hit, land): both feet planted very wide, back upright, the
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
    (0.36, "HIT: planted wide, the arm at the guilty one", "linear", [-2, -18, 0, -0.26], [-3, -20, 0], (0, 0), R, L),
    (0.43, "the sword falls, the arm goes down with it", "inOut", [-2, -18, 0, -0.32], [-3, -20, 2], (-2, 0), R, L),
    (0.49, "THE GAVEL: the mace knocks on the ground, the knees give", "in", [-6, -18, 0, -0.74], [-9, -22, -5], (-5, 0), R, L),
    (0.57, "held", "out", [-5, -17, 0, -0.62], [-6, -20, -4], (-3, 0), R, L),
    (0.64, "the right foot comes in", "inOut", [-2, -8, 0, -0.26], [-3, -9, 0], (0, 0), dict(air=(0.72, -1.6, 0.0), out=18), L),
    (0.70, "then the left", "inOut", [-1, -3, 0, -0.12], [-1, -3, 0], (0, 0), R0, dict(air=(-0.66, -1.62, -0.1), out=14)),
    (0.75, "stands", "inOut", [0, 0, 0, -0.005], [0, 0, 0], (0, 0), R0, L0),
]
RIGHT = [dict(hand=(1.08, -0.08, -0.22), aim=(12, -5)), dict(hand=(1.2, 0.0, -0.45), aim=(24, -10)), dict(hand=(1.35, 0.25, -0.7), aim=(50, -10)), dict(hand=(1.35, 1.9, -0.7), aim=(76, -20)), dict(hand=(1.3, 3.55, -0.2), aim=(84, -60)),
         dict(hand=(1.95, 2.5, -0.2), aim=(35, -80)), dict(hand=(1.6, 0.05, 0.3), aim=(-42, -92)), dict(hand=(1.75, 0.2, 0.2), aim=(-14, -92)),
         dict(hand=(1.55, -0.45, 0.0), aim=(-66, -95)), dict(hand=(1.5, -0.38, 0.0), aim=(-58, -92)), dict(hand=(1.55, -0.05, -0.15), aim=(-25, -50)),
         dict(hand=(1.2, 0.0, -0.45), aim=(10, -15)), dict(hand=(1.05, -0.02, -0.5), aim=(22, -4))]
LEFT = [dict(hand=(-1.1, -0.13, 0.05)), dict(hand=(-1.25, -0.1, 0.1)), dict(hand=(-1.45, -0.1, 0.25)), dict(hand=(-1.5, 0.55, 0.3)), dict(hand=(-1.5, 1.35, 0.35)), dict(hand=(-1.4, 1.45, -0.55)),
        dict(hand=(-1.3, 0.92, -1.85)), dict(hand=(-1.3, 0.74, -1.85)), dict(hand=(-1.3, 0.05, -1.8)), dict(hand=(-1.3, 0.18, -1.8)),
        dict(hand=(-1.15, 0.35, -1.1)), dict(hand=(-1.15, 0.05, -0.5)), dict(hand=(-1.0, -0.12, -0.15))]
ARMS = {'r': [(-21.8, -12.8, 5.9, 49.9, -12.5, -5.3), (-29.6, -29.8, 9.8, 78.2, -17.7, -2.9), (-32.7, -62.4, 12.3, 113.5, -17.9, 8.8), (54.3, -32.4, 13.3, 82.5, -59.9, -59.2), (143.2, -62.7, -11.2, 0.1, -60.0, -59.4), (105.3, -65.4, 1.3, 0.5, -59.9, -59.2), (26.2, -75.7, -19.2, 0.1, -60.0, -59.4), (41.8, -85.0, -35.4, 0.2, -59.9, -21.9), (-28.2, -124.6, -40.3, 0.4, -60.0, -60.0), (-7.8, -108.7, -38.2, 0.1, -60.0, -59.4), (40.8, -32.0, 0.6, 0.2, -59.9, 15.1), (4.0, -9.9, 3.2, 43.6, -35.7, 2.7), (1.8, -4.6, 1.7, 32.4, -12.0, 1.0)], 'l': [(-23.1, 5.1, -6.1, 39.5, -0.2, 0.5), (-32.7, 16.5, -14.5, 62.9, 0.8, -0.1), (-35.0, 30.7, -28.9, 82.5, 0.6, -0.0), (-45.7, 53.5, -47.5, 83.9, 0.8, -0.1), (-42.6, 48.0, -42.8, 90.2, 0.2, -0.5), (-33.0, 45.7, -38.9, 118.5, 1.6, 0.0), (23.4, 24.0, -58.8, 64.2, -0.8, -0.5), (21.0, 21.7, -59.9, 62.5, -0.4, -0.0), (9.0, 25.7, -52.9, 52.5, -0.4, 0.0), (11.0, 19.7, -51.9, 52.5, -1.4, 0.0), (-15.1, 15.1, -30.1, 90.5, 1.8, 0.5), (-24.7, 10.1, -10.8, 67.2, 0.3, 0.5), (-12.4, 8.2, -0.7, 29.2, -1.0, 0.1)]}
KEYS = wyrok.keys(ROWS, ARMS, LEFT)
