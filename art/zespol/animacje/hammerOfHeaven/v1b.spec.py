import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kowal  # noqa: E402
from kowal import fly, h  # noqa: E402

HEADER = """Hammer of Heaven v1b (animacje.hammerOfHeaven, R01): "thrown after the hammer". 0.13: low on the right leg, one arm lets the mace swing far
back. 0.19: off the left foot, the right knee leads, the mace swings up behind the back. 0.31: the top of the leap, a hurdler with the
mace cocked behind the shoulder, the left hand reaching at the target. It hangs until 0.36 and falls with the hammer of light (SgCleric.sgcHammer:
its last 0.18 s, faster and faster). 0.50 (hit, land): all his weight on the bent right leg, the mace in the ground at the front right, the
left leg and the left arm one long slant against it. 0.54 sinks after it, 0.61 the ground throws the mace back, 0.68 it drops again, then he pushes himself home.
For maces and flails only (pool "hammer"). Arms by kowal.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.28, "hit": 0.5, "land": 0.5, "lock": True, "trail": (0.34, 0.52)}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
RW, LW = dict(at=(1.15, -0.35), out=48), dict(at=(-1.45, 0.3), out=28)
ROWS = [
    (0.025, "a breath", "linear", [-1, 0, 0, -0.06], [-3, 0, 0], (-1, 0), R0, L0),
    (0.05, "the weight goes to the right leg", "linear", [-3, -6, -3, -0.18], [-6, -8, -4], (-4, 0), R0, L0),
    (0.13, "SWINGS THE WEIGHT BACK: low, the mace far behind the right leg", "out", [-10, -20, -5, -0.55], [-18, -20, -5], (-4, 0), dict(at=(0.5, 0.25), out=20), L0),
    (0.19, "off the left foot, the right knee leads", "in", [-2, -16, 0, 0.0], [-2, -18, 0], (8, 0), fly(0.0, 0.45, -1.4, -0.1), dict(at=(-0.36, 0.0), out=6)),
    (0.25, "up, the mace swings out and up", "linear", [4, -16, 2, 0.95], [8, -22, 2], (10, 0), fly(0.95, 0.5, -0.95, -0.6), fly(0.95, -0.4, -1.7, 0.6)),
    (0.31, "TOP: one knee high, the mace far behind the shoulder", "out", [9, -18, 4, 1.45], [16, -26, 4], (4, 0), fly(1.45, 0.55, -0.85, -0.8), fly(1.45, -0.5, -1.45, 1.0)),
    (0.36, "hangs under the hammer of light", "inOut", [10, -18, 4, 1.32], [18, -28, 5], (0, 0), fly(1.32, 0.6, -0.9, -0.8), fly(1.32, -0.55, -1.4, 1.05)),
    (0.41, "both fall, the mace comes last", "in", [5, -10, 0, 0.8], [10, -18, 0], (-4, 0), fly(0.8, 0.85, -1.15, -0.75, 24), fly(0.8, -0.8, -1.5, 0.9, 20)),
    (0.44, "over the top", "linear", [0, -6, -4, 0.42], [2, -10, -8], (-6, 0), fly(0.42, 1.0, -1.45, -0.65, 32), fly(0.42, -0.95, -1.6, 0.7, 22)),
    (0.47, "the right foot reaches for the ground", "linear", [-5, -2, -9, -0.04], [-8, -4, -15], (-6, 0), fly(-0.04, 1.1, -1.65, -0.5, 38), fly(-0.04, -1.05, -1.7, 0.55, 24)),
    (0.50, "HIT: all his weight on the right leg, the mace in the ground", "linear", [-12, 2, -17, -0.68], [-20, 2, -26], (-6, 0), RW, LW),
    (0.54, "sinks after it", "out", [-14, 2, -19, -0.78], [-24, 2, -29], (-8, 0), RW, LW),
    (0.61, "the ground throws the mace back", "out", [-8, 2, -13, -0.62], [-14, 2, -19], (0, 0), RW, LW),
    (0.68, "it drops again", "inOut", [-11, 2, -15, -0.7], [-19, 2, -23], (0, 0), RW, LW),
    (0.76, "pushes himself up from the right leg", "inOut", [-5, 1, -6, -0.4], [-11, 1, -10], (0, 0), RW, dict(air=(-0.8, -1.5, 0.25), out=16)),
    (0.82, "left foot down, the right one leaves", "linear", [-3, 1, -2, -0.24], [-7, 1, -4], (0, 0), dict(air=(0.8, -1.52, -0.28), out=24), L0),
    (0.92, "home", "inOut", [0, 0, 0, -0.03], [-2, 0, 0], (0, 0), R0, L0),
]
RIGHT = [h(0.06, -1.47, -0.15, -2, -3), h(0.2, -1.4, -0.15, -14, -14), h(0.45, -1.1, 0.75, -62, -115), h(0.95, -0.85, 0.55, -40, -110), h(1.3, 0.25, 0.65, 5, -150), h(0.5, 1.35, 0.3, 25, -175), h(0.45, 1.35, 0.45, 5, -175),
         h(0.6, 1.36, 0.0, 50, -165), h(0.85, 1.1, -0.5, 74, -80), h(1.05, 0.35, -0.95, 24, -58), h(0.7, -0.84, -0.95, -38, -52), h(0.7, -0.82, -0.97, -34, -52), h(0.76, -0.74, -1.0, -20, -54),
         h(0.74, -0.77, -0.97, -32, -53), h(0.6, -1.1, -0.7, -24, -40), h(0.25, -1.3, -0.6, -8, -20), h(0.06, -1.42, -0.35, 14, -2)]
LEFT = [h(-0.02, -1.48, -0.15), h(0.05, -1.35, -0.4), h(0.3, -0.6, -1.3), h(0.45, -0.55, -1.3), h(0.6, -0.1, -1.36), h(0.0, 0.35, -1.44), h(-0.15, 0.35, -1.42), h(-0.4, 0.45, -1.35), h(-0.85, 0.6, -1.05), h(-1.15, 0.8, -0.4),
        h(-0.95, 1.1, 0.1), h(-0.9, 1.15, 0.15), h(-1.0, 0.95, 0.1), h(-1.0, 0.95, 0.1), h(-1.0, -0.35, -0.5), h(-0.5, -1.1, -0.4), h(-0.02, -1.45, -0.2)]
ARMS = {'r': [(-6.3, -3.2, 1.5, 30.8, -22.5, -0.0), (-3.0, -0.4, 13.0, 42.4, -44.0, 0.0), (9.2, 6.6, 37.2, 0.0, -60.0, 47.9), (18.8, -19.0, 37.7, 0.0, -60.0, 60.0), (171.9, 6.1, 85.8, 0.0, -60.0, -12.1), (174.3, 31.9, 39.7, 0.0, -42.6, -7.5), (180.0, 41.1, 40.4, 3.9, -29.4, -0.4), (166.6, 12.7, 24.4, 0.0, -57.2, -0.2), (148.2, -32.1, -2.3, 0.0, -60.0, 6.1), (137.5, 9.9, 35.6, 0.0, -60.0, -26.2), (158.5, 52.6, 81.8, 0.0, -60.0, -60.0), (150.9, 48.3, 71.1, 0.0, -60.0, -60.0), (126.8, 39.0, 82.4, 0.0, -60.0, -39.8), (137.0, 44.2, 82.0, 0.0, -60.0, -60.0), (57.2, 3.6, 47.5, 0.0, -60.0, -41.1), (43.3, -16.6, 8.1, 0.0, -40.1, -15.4), (-4.9, -2.5, 1.4, 36.3, -15.3, -0.0)], 'l': [(-7.6, 0.2, -0.4, 26.8, 0.8, 0.0), (-4.0, -2.0, 4.1, 46.5, 1.2, 0.0), (66.3, 9.3, -15.9, 34.5, 0.7, -0.1), (52.7, 4.2, -10.2, 29.2, 0.6, -0.1), (56.9, 4.3, -10.7, 26.6, 0.5, -0.1), (65.5, 15.5, -29.1, 29.2, 0.6, -0.2), (63.1, 18.2, -35.1, 32.6, 0.7, -0.2), (74.8, 17.7, -26.0, 30.4, 0.6, -0.2), (82.6, 26.1, -31.5, 30.4, 0.6, -0.2), (75.4, 48.7, -39.4, 36.6, 0.8, -0.3), (57.4, 66.2, -47.9, 36.1, 0.8, -0.4), (52.1, 70.4, -48.3, 33.1, 0.8, -0.4), (57.7, 67.2, -43.7, 51.6, 1.2, -0.4), (47.0, 69.4, -45.8, 51.5, 1.3, -0.4), (9.4, 38.3, -25.1, 82.1, 2.0, -0.3), (-13.3, 13.9, -13.3, 68.8, 1.8, -0.1), (-12.1, 0.3, -0.4, 33.9, 0.9, 0.0)]}
KEYS = kowal.keys(ROWS, ARMS)
