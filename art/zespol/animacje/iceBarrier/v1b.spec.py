import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bariera  # noqa: E402

HEADER = """Ice Barrier v1b (animacje.iceBarrier, R01): the roof of ice. 0.08: the weapon tips over into the left hand, the feet
part. 0.165: first hard angle: a level beam low before the thighs, deep in a straddle square to the player's camera. 0.28
(hit): the legs drive it up over the brow in both hands, the face under it. 0.345: the blow from above: the knees give, the
beam stays level over the head. 0.50: pushes back. 0.63-0.75: the left hand lets go, the feet step in one after the other.
Main keys = wand (FORWARD mount: a hand at either end, the body level); variant staff (UPRIGHT mount: its long end out to
the right, the body leaning under it). `run`: on the move the arms and the waist play it alone. No `smooth`: ice moves in
stops. Arms by bariera.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.33, "hit": 0.28, "run": True}
R = (0.88, -1.95, 0.35); L = (-0.88, -1.95, -0.35)
# in the body's frame: right, up, forward
S = [(((1.1, 0.15, 0.8), 60, 50), (-0.7, 0.4, 0.9)),
     (((0.9, -0.4, 1.05), 0, 90), 1.3),
     (((1.0, 1.0, 1.1), 0, 90), 1.7),
     (((1.05, 2.62, 0.5), 0, 90), 1.9),
     (((1.05, 2.17, 0.5), 0, 90), 1.9),
     (((1.05, 2.3, 0.5), 0, 90), 1.9),
     (((1.0, 0.9, 1.0), 40, 75), (-0.9, 0.9, 1.0)),
     (((1.1, 0.05, 0.75), 80, 10), (-1.1, 0.0, 0.4))]
W = [(((1.1, 0.2, 0.9), 20, 50), (-0.7, 0.4, 1.0)),
     (((0.72, -0.35, 1.1), 0, 90), 1.3),
     (((0.75, 0.95, 1.2), 0, 90), 1.3),
     (((0.72, 2.62, 0.58), 0, 90), 1.35),
     (((0.72, 2.17, 0.58), 0, 90), 1.35),
     (((0.72, 2.3, 0.58), 0, 90), 1.35),
     (((0.9, 0.9, 1.1), 10, 60), (-0.9, 0.9, 1.0)),
     (((1.1, 0.0, 0.65), 10, 0), (-1.1, 0.0, 0.4))]
# the arms' way up and back without a swing of the weapon: every key from its neighbour, seeds found by a search
NEAR = {"W": ((0, (-12, 31, 30, 78, -35, 42)), (1, (-8, 54, 78, 89, -52, -59)), (2, (15, 57, 111, 87, -52, -60)),
              (3, (13, 82, 145, 42, -26, 12)), (4, 3), (5, 4), (6, 5)),
        "S": ((3, (140, -30, 5, 5, -59, 59)), (2, 3), (1, 2), (4, 3), (5, 4), (6, 5))}
ARMS = {'W': {'r': [(-12, 31, 30, 78, -35, 46), (-8, 54, 78.5, 90.5, -53.5, -60), (16.5, 53.5, 110.5, 91.5, -52, -60), (9.5, 84.0, 146.5, 37.0, -25.5, 8.5), (9.0, 84.5, 149.5, 35.0, -24.5, 32.5), (8.5, 84.5, 149.5, 35.0, -25.5, 22.0), (11.5, 54.5, 85.5, 68.5, -60.0, -36.5), (7.6, -0.9, 8.7, 39.3, -35.8, -17.1)], 'l': [(-0.1, -9.8, 9.5, 89.1), (3.4, -22.3, -2.0, 94.6), (42.9, -21.8, 0.5, 92.6), (126.2, -1.4, 13.9, 34.0), (128.7, -3.4, 13.9, 39.0), (132.2, -5.4, 11.6, 30.6), (25.8, -1.3, 5.6, 93.4), (-18.3, 6.7, -4.5, 55.5)]}, 'S': {'r': [(3.1, -39.1, -34.6, 66.5, -59.6, 58.8), (17.0, 0.0, 18.0, 77.0, -60, 60), (61.0, -12.5, 8.5, 72.0, -60, 60), (141, -25.0, 4.5, 0, -60, 60), (148, -26.0, 8.5, 0, -60, 60), (144.5, -27.5, 5.5, 1.5, -60, 60), (74.0, -44.5, -37.0, 0.0, -60, 60), (-4.2, -73.1, -36.3, 34.9, -30.2, 44.5)], 'l': [(-8.5, -16.4, 2.0, 96.6), (67.0, 1.9, 56.4, 0.0), (93.5, 12.4, 56.4, 29.5), (149.0, 27.9, 36.4, 25.0), (159.0, 25.4, 35.4, 17.5), (160.0, 27.9, 36.9, 13.0), (28.3, 8.2, 22.1, 88.9), (-18.3, 6.7, -4.5, 55.5)]}}
ROWS = [
    (0.08, "the weapon tips over to the left hand, a step out", "out", [-3, 0, 0, -0.25], [-6, 0, 0],
     (0.65, -1.8, 0.2), (-0.5, -1.95, -0.1), (0, 0)),
    (0.165, "first hard angle: a level beam low before the thighs, deep in the knees", "out", [-10, -18, 0, -0.75], [-22, -4, 0], R, L, (-8, 0)),
    (0.225, "lifted from the legs", "linear", [-4, -22, 3, -0.45], [-8, -4, 3], R, L, (0, 0)),
    (0.28, "HIT: driven up over the brow, the legs behind it", "linear", [2, -24, 5, -0.12], [3, -4, 7], R, L, (16, 0)),
    (0.345, "the blow from above taken: elbows and knees give", "out", [-1, -24, 5, -0.57], [0, -4, 7], R, L, (18, 0)),
    (0.5, "and pushes back under the roof", None, [0, -23, 5, -0.46], [1, -4, 6], R, L, (14, 0)),
    (0.63, "the left hand lets go, the weapon comes down", None, [-2, -9, 0, -0.3], [-3, 0, 0], (0.6, -1.78, 0.2), L, (0, 0)),
    (0.75, "stands", None, [0, 0, 0, -0.05], [-1, 0, 0], (0.36, -1.95, 0.0), (-0.5, -1.82, -0.15), (0, 0)),
]
# the wand is short: both hands go up level, the body does not lean under it as under the staff's long end
LEVEL = [(t, n, e, [*r[:2], 0, r[3]], [*w[:2], 0], *rest) for t, n, e, r, w, *rest in ROWS]
KEYS = bariera.keys(LEVEL, bariera.turned(LEVEL, W), ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": bariera.keys(ROWS, bariera.turned(ROWS, S), ARMS.get("S"))}]
