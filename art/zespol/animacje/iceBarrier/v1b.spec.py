import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bariera  # noqa: E402

HEADER = """Ice Barrier v1b (animacje.iceBarrier, R01): the roof of ice. 0.08: the weapon tips over into the left hand, the feet
part. 0.165: first hard angle: a level beam low before the thighs, deep in a straddle square to the player's camera. 0.28
(hit): the legs drive it up before the brow, the trunk leans back under it, the face turned up to it. 0.345: the blow from
above: the knees give, the beam stays up. 0.50: pushes back. 0.63-0.75: the left hand lets go, the feet step in one after
the other. The arms cannot reach over the crown, so the lean back is what lifts the beam off the face.
Main keys = wand (FORWARD mount: aslant, the left fist and the wand's head high and out to the left, clear of the head from
behind); variant staff (UPRIGHT mount: level, its long end out to the right). `run`: on the move the arms and the waist play
it alone. No `smooth`: ice moves in stops. Arms by bariera.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in
Data/SkillMotions."""
META = {"recover": 0.33, "hit": 0.28, "run": True}
R = (0.88, -1.95, 0.35); L = (-0.88, -1.95, -0.35)
# in the body's frame: right, up, forward
S = [(((1.35, 0.15, 0.95), 62, 5), (-0.7, 0.4, 0.9)),
     (((0.9, -0.4, 1.05), 0, 90), 1.3),
     (((1.0, 1.0, 1.1), 0, 90), 1.7),
     (((1.29, 2.55, 0.01), -1, 98), 1.92),
     (((1.29, 2.10, 0.01), -1, 98), 1.92),
     (((1.29, 2.21, 0.01), -1, 98), 1.92),
     (((1.0, 0.9, 1.0), 40, 75), (-0.9, 0.9, 1.0)),
     (((1.3, 0.05, 0.75), 78, -80), (-1.1, 0.0, 0.4))]
W = [(((1.1, 0.2, 0.9), 20, 50), (-0.7, 0.4, 1.0)),
     (((0.72, -0.35, 1.1), 0, 90), 1.3),
     (((0.55, 0.95, 1.2), 6, 90), 1.15),
     (((-0.08, 2.38, -0.06), 10, 102), 1.05),
     (((-0.08, 1.93, -0.06), 10, 102), 1.05),
     (((-0.08, 2.04, -0.06), 10, 102), 1.05),
     (((0.9, 0.9, 1.1), 10, 60), (-0.9, 0.9, 1.0)),
     (((1.1, 0.0, 0.65), 10, 0), (-1.1, 0.0, 0.4))]
# the arms' way up and back without a swing of the weapon: every key from its neighbour, seeds found by a search
NEAR = {"W": ((0, (-12, 31, 30, 78, -35, 42)), (1, (-8, 54, 78, 89, -52, -59)), (2, (15, 57, 111, 87, -52, -60)),
              (3, (0, 129, 127, 16, -53, 40)), (4, 3), (5, 4), (6, 5)),
        "S": ((3, (133, -18, 5, 0, -60, 60)), (2, (61, -12.5, 8.5, 72, -60, 60)), (1, (17, 0, 18, 77, -60, 60)), (4, 3), (5, 4), (6, 5))}
ARMS = {'W': {'r': [(-12, 31, 30, 78, -35, 46), (-8, 54, 78.5, 90.5, -53.5, -60), (21.0, 55.5, 99.0, 92.5, -56.5, -60), (0.0, 127.0, 129.5, 13.5, -50.5, 19.5), (-0.5, 127.0, 129.5, 13.5, -51.0, 24.5), (-0.5, 127.0, 129.5, 13.5, -51.0, 18.5), (13.0, 65.0, 69.5, 56.0, -60.0, 60.0), (4.5, -0.8, 4.1, 43.3, -37.2, 6.6)], 'l': [(-0.1, -9.8, 9.5, 89.1), (2.9, -22.3, -2.0, 95.1), (56.3, -32.5, -6.2, 84.5), (139.2, -33.6, -6.1, 19.6), (140.7, -34.1, -6.1, 18.1), (142.2, -33.1, -6.1, 14.6), (27.7, -9.4, -9.7, 90.3), (-18.3, 6.7, -4.5, 55.5)]}, 'S': {'r': [(33.1, -87.1, -50.6, 0.5, -59.6, 55.8), (16.5, 0, 18, 77, -60, 60), (44.0, -18.0, 3.0, 94.5, -60, 60), (132, -24.5, 0.5, 0, -60, 60), (132.5, -24.5, 0.5, 1, -60, 60), (130.5, -24.5, 1.5, 3, -60, 60), (74.0, -43.5, -36.0, 0, -60, 60.0), (38.2, -45.8, -11.8, 0.6, -47.0, 1.0)], 'l': [(-8.5, -16.4, 2.0, 96.6), (24.8, -81.3, -31.9, 69.2), (34.3, -57.0, -17.2, 102.0), (129.5, 21.9, 40.4, 35.5), (131.5, 23.4, 40.4, 35.0), (134.5, 22.9, 40.4, 30.0), (24.5, 7.4, 22.4, 93.0), (-18.3, 6.7, -4.5, 55.5)]}}
ROWS = [
    (0.08, "the weapon tips over to the left hand, a step out", "out", [-3, 0, 0, -0.25], [-6, 0, 0],
     (0.65, -1.8, 0.2), (-0.5, -1.95, -0.1), (0, 0)),
    (0.165, "first hard angle: a level beam low before the thighs, deep in the knees", "out", [-10, -18, 0, -0.75], [-22, -4, 0], R, L, (-8, 0)),
    (0.225, "lifted from the legs", "linear", [-4, -22, 3, -0.45], [-8, -4, 3], R, L, (0, 0)),
    (0.28, "HIT: driven up over the brow, the legs behind it", "linear", [5, -24, 4, -0.12], [17, -4, 5], R, L, (22, -20, 1)),
    (0.345, "the blow from above taken: elbows and knees give", "out", [5, -24, 4, -0.57], [17, -4, 5], R, L, (24, -20, 1)),
    (0.5, "and pushes back under the roof", None, [5, -23, 4, -0.46], [17, -4, 5], R, L, (22, -19, 1)),
    (0.63, "the left hand lets go, the weapon comes down", None, [-2, -9, 0, -0.3], [-3, 0, 0], (0.6, -1.78, 0.2), L, (0, 0)),
    (0.75, "stands", None, [0, 0, 0, -0.05], [-1, 0, 0], (0.36, -1.95, 0.0), (-0.5, -1.82, -0.15), (0, 0)),
]
KEYS = bariera.keys(ROWS, bariera.turned(ROWS, W), ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": bariera.keys(ROWS, bariera.turned(ROWS, S), ARMS.get("S"))}]
