import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kowal  # noqa: E402
from kowal import fly, h, on  # noqa: E402

HEADER = """Hammer of Heaven v1a (animacje.hammerOfHeaven, R01): "the smith of the sky". 0.13: low, both fists on the shaft, the weight before the
knees. 0.19: the legs drive, the mace comes up late. 0.31: the top of the leap (1.7 studs), a body bent like a drawn bow, the mace up behind the head.
It hangs until 0.36 like the hammer of light over the circle and falls with it (SgCleric.sgcHammer: its last 0.18 s, faster and faster).
0.50 (hit, land): a wide straddle, both fists drive the mace into the ground ahead, a little to the left, where the player's camera sees it.
0.54 the weight goes on through the knees, 0.61 the ground throws the mace back, 0.68 it drops again, then the feet step home.
For maces and flails only (pool "hammer"). Arms by kowal.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.28, "hit": 0.5, "land": 0.5, "lock": True, "trail": (0.34, 0.52)}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
RW, LW = dict(at=(1.12, 0.12), out=30), dict(at=(-1.12, -0.2), out=38)
ROWS = [
    (0.025, "a breath", "linear", [-1, 0, 0, -0.06], [-3, 0, 0], (-1, 0), R0, L0),
    (0.05, "the knees give, the mace sinks", "linear", [-4, 0, 0, -0.2], [-9, 0, 0], (-4, 0), R0, L0),
    (0.13, "PICKS THE WEIGHT UP: low, both hands on the shaft before the knees", "out", [-13, 0, 0, -0.66], [-20, 0, 0], (-6, 0), R0, L0),
    (0.19, "the legs drive, the weight comes up late", "in", [-4, 0, 0, 0.0], [-10, 0, 0], (6, 0), dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)),
    (0.25, "up", "linear", [6, 0, 0, 1.15], [8, 0, 0], (14, 0), fly(1.15, 0.42, -1.75, 0.45), fly(1.15, -0.42, -1.75, 0.45)),
    (0.31, "TOP: a drawn bow, the mace up behind the head, the heels behind", "out", [13, 0, 0, 1.7], [20, 0, 0], (6, 0), fly(1.7, 0.55, -1.25, 1.0, 14), fly(1.7, -0.55, -1.25, 1.0, 14)),
    (0.36, "hangs under the hammer of light", "inOut", [14, 0, 0, 1.55], [24, 0, 0], (0, 0), fly(1.55, 0.6, -1.2, 1.05, 16), fly(1.55, -0.6, -1.2, 1.05, 16)),
    (0.41, "both fall: the belly pulls, the mace comes last", "in", [5, 4, 0, 0.95], [12, 4, 0], (-4, 0), fly(0.95, 0.75, -1.45, 0.65, 22), fly(0.95, -0.75, -1.45, 0.65, 22)),
    (0.44, "over the top", "linear", [-1, 9, 0, 0.5], [2, 6, 0], (-6, 0), fly(0.5, 0.92, -1.65, 0.3, 27), fly(0.5, -0.92, -1.65, 0.3, 27)),
    (0.47, "the feet reach for the ground", "linear", [-9, 14, 0, 0.0], [-12, 9, 0], (-6, 0), fly(0.0, 1.02, -1.7, 0.08, 31), fly(0.0, -1.02, -1.7, 0.08, 31)),
    (0.50, "HIT: a wide straddle, the mace in the ground before him", "linear", [-23, 18, 0, -0.84], [-32, 12, 0], (-6, 0), RW, LW),
    (0.54, "the weight goes on through the knees", "out", [-25, 19, 0, -0.88], [-35, 13, 0], (-8, 0), RW, LW),
    (0.61, "the ground throws the mace back", "out", [-18, 16, 0, -0.76], [-23, 11, 0], (0, 0), RW, LW),
    (0.68, "it drops again, he leans on it", "inOut", [-22, 17, 0, -0.88], [-29, 12, 0], (0, 0), RW, LW),
    (0.76, "drags it home, the right foot comes in", "inOut", [-11, 9, 0, -0.5], [-17, 7, 0], (0, 0), dict(air=(0.72, -1.52, 0.0), out=20), LW),
    (0.82, "right foot down", "linear", [-6, 4, 0, -0.26], [-10, 3, 0], (0, 0), R0, dict(air=(-0.85, -1.58, 0.0), out=22)),
    (0.92, "the left one follows", "inOut", [0, 0, 0, -0.03], [-2, 0, 0], (0, 0), R0, L0),
]
RIGHT = [h(0.0, -1.48, -0.2, 0, 4), h(-0.1, -1.3, -0.55, -10, 12), h(-0.6, -1.05, -0.9, -36, 14), h(-0.6, -0.95, -0.98, -38, 12), h(-0.65, 0.35, -1.28, 38, 4), h(-0.68, 1.15, -0.6, 75, 180), h(-0.68, 1.25, -0.4, 55, 180),
         h(-0.68, 1.2, -0.6, 84, 180), h(-0.72, 0.95, -0.9, 62, 20), h(-0.85, 0.12, -1.2, 8, 26), h(-0.88, -0.98, -0.78, -52, 28), h(-0.86, -0.96, -0.82, -46, 28), h(-0.98, -0.75, -0.8, -20, 26),
         h(-0.88, -0.94, -0.82, -44, 28), h(-0.88, -1.0, -0.7, -30, 20), h(-0.4, -1.2, -0.7, -14, 14), h(0.0, -1.4, -0.38, 14, 2)]
LEFT = [h(0.05, -1.48, -0.2), h(0.45, -1.2, -0.75), on(), on(), on(), on(), on(), on(), on(), on(), on(), on(), on(), on(), on(-.2), h(0.35, -1.2, -0.7), h(0.0, -1.45, -0.2)]
ARMS = {'r': [(-1.6, 4.0, 0.4, 25.4, -19.8, -0.1), (20.6, 12.8, 3.2, 37.5, -55.4, -0.1), (59.0, -37.2, -51.5, 0.0, -60.0, -43.4), (22.1, -49.1, -54.6, 0.0, -60.0, -33.3), (49.5, -74.5, -97.7, 0.0, -60.0, -9.5), (55.3, -125.8, -159.9, 0.0, -47.2, 2.0), (54.6, -143.6, -176.9, 0.0, -37.8, 1.7), (42.9, -138.2, -171.5, 0.0, -55.5, 1.3), (42.0, -120.2, -153.0, 0.0, -60.0, -3.3), (34.4, -89.4, -114.3, 0.0, -60.0, -30.1), (-18.7, -72.5, -97.5, 0.0, -60.0, -50.4), (-9.5, -74.9, -104.3, 0.0, -60.0, -50.0), (45.9, -81.7, -97.6, 0.0, -60.0, -32.3), (6.5, -77.6, -95.1, 0.0, -60.0, -32.2), (34.6, -56.3, -69.2, 0.0, -60.0, -13.5), (53.5, -10.2, -21.2, 0.0, -53.4, 5.8), (-5.5, 1.9, 0.2, 39.9, -18.4, -0.0)], 'l': [(-4.2, -0.5, 2.3, 24.6, 0.7, 0.0), (28.5, -10.0, 11.4, 27.8, 0.7, 0.1), (67.2, -31.4, 26.8, 0.5, -2.4, -0.4), (69.7, -42.7, 16.8, 0.0, -38.9, 7.9), (82.2, -38.6, 14.8, 1.1, -1.8, -0.2), (99.7, -39.6, 10.8, 0.4, -1.8, -0.4), (102.5, -38.0, 10.6, 0.7, -2.8, -0.4), (108.8, -39.7, 15.7, 0.3, -2.3, -0.6), (106.5, -38.1, 17.6, 0.2, -2.0, -0.5), (98.9, -35.5, 18.8, 0.3, -2.1, -0.4), (104.3, -33.6, 23.3, 0.1, -2.1, -0.5), (107.1, -35.0, 22.7, 0.1, -2.2, -0.6), (86.5, -30.3, 23.7, 0.6, -1.9, -0.5), (96.2, -29.8, 24.4, 0.5, -1.9, -0.5), (70.2, -25.7, 25.2, 0.6, -2.5, -0.4), (53.6, -10.4, 11.5, 0.0, -50.0, -3.5), (16.0, -1.5, 0.2, 0.0, -43.6, -0.6)]}
KEYS = kowal.keys(ROWS, ARMS)
