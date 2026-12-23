import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bariera  # noqa: E402

HEADER = """Ice Barrier v1a (animacje.iceBarrier, R01): the wall of ice. 0.08: the weapon swings out to the right, the body coils
after it. 0.17: first hard angle: the weapon aslant before the chest, the right foot far back, the left one in the air, the
left hand reaching for the weapon; it stands there until 0.215,
then snaps. 0.28 (hit): slammed upright on the left, both hands braced on it, the left foot stamps
into a lunge, the body leans in from the right. 0.345: the knees take the blow, the weapon stands still. 0.50: holds.
0.63-0.75: the left hand lets go, the feet step in one after the other.
Main keys = wand (FORWARD mount: upright beside the face, the left hand on its middle); variant staff (UPRIGHT mount: its
butt on the ground). `run`: on the move the arms and the waist play it alone. No `smooth`: ice moves in stops.
Arms by bariera.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.33, "hit": 0.28, "run": True}
R = (0.88, -1.95, 0.62); L = (-0.72, -1.95, -0.72)
R0 = (0.5, -1.95, 0.25)
S = [(((1.35, 0.5, -1.0), 76, -40), (-0.7, 0.7, -0.9)),
     (((0.75, 0.6, -1.15), 45, 62), 0.9),
     (((0.73, 0.56, -1.17), 46, 63), 0.92),
     (((-0.15, 0.05, -1.32), 78, 95), 1.1),
     (((-0.15, 0.03, -1.28), 77, 95), 1.1),
     (((-0.15, 0.03, -1.28), 78, 95), 1.1),
     (((0.65, 0.05, -1.3), 78, 10), (-0.8, 0.7, -1.0)),
     (((1.3, 0.05, -0.75), 78, -80), (-1.1, 0.0, -0.4))]
W = [(((1.35, 0.9, -0.55), 50, -45), (-0.7, 0.7, -0.9)),
     (((0.7, 1.1, -1.2), 35, 55), 0.5),
     (((0.68, 1.07, -1.22), 36, 56), 0.52),
     (((-0.4, 0.75, -1.35), 84, 80), 0.65),
     (((-0.4, 0.7, -1.25), 82, 80), 0.65),
     (((-0.35, 0.7, -1.25), 82, 80), 0.65),
     (((0.4, 0.35, -1.1), 50, 30), (-0.8, 0.6, -1.0)),
     (((1.0, 0.0, -0.6), 15, 0), (-1.1, 0.0, -0.4))]
NEAR = {"W": ((4, 3), (5, 4)), "S": ((2, 1), (3, 2), (4, 3), (5, 4), (6, 5), (7, (-0.5, -85.6, -34.8, 34, -46.6, 33.1)))}  # the hold, solved from the hit
ARMS = {'W': {'r': [(43.5, -7.5, -12.7, 49.3, -48.0, -19.9), (26.8, 28.3, 54.4, 76.4, -60.0, -59.9), (29.3, 29.2, 55.8, 75.5, -59.6, -59.7), (66.3, 76.3, 50.6, 48.7, -34.0, -29.3), (65.3, 91.8, 60.6, 55.2, -43.5, -33.8), (65.8, 81.3, 53.6, 50.7, -39.5, -38.8), (19.2, 17.6, 7.9, 78.3, -39.4, -59.1), (1.5, -1.6, 5.9, 44.3, -29.5, -25.5)], 'l': [(-61.4, 20.5, 5.7, 129.6), (88.4, -87.1, -37.0, 2.6), (90.3, -11.8, 37.6, 3.1), (116.7, 11.7, 45.1, 19.8), (115.5, 11.4, 43.9, 33.9), (114.5, 10.9, 43.9, 25.4), (13.2, -18.5, -1.2, 93.1), (-17.0, 16.2, -0.9, 55.1)]}, 'S': {'r': [(19.1, -65.1, -62.6, 0.5, -59.6, 59.8), (-17.2, -55.9, -64.8, 65.1, 59.4, 58.4), (-19.7, -59.4, -69.8, 65.1, 59.9, 52.9), (-19.2, -47.9, -83.8, 36.1, 59.9, 50.4), (-7.2, -39.4, -84.8, 40.1, 59.9, 58.9), (-9.7, -45.9, -81.3, 33.1, 59.9, 59.9), (-30.7, -72.9, -75.3, 36.6, 36.9, 57.4), (1.0, -88.1, -36.3, 30.5, -46.1, 35.6)], 'l': [(-61.4, 20.5, 5.7, 129.6), (83.2, -89.1, -37.0, 4.7), (88.2, -88.1, -37.0, 1.7), (104.7, -85.6, -36.5, 11.7), (100.7, -84.1, -34.5, 24.2), (98.2, -82.1, -34.5, 21.7), (25.9, -38.4, -32.1, 78.9), (-17.0, 16.7, -0.9, 54.6)]}}
ROWS = [
    (0.08, "the weapon swung out to the right, the body coils after it", "out", [2, -20, 0, -0.1], [4, -16, 0],
     R0, (-0.38, -1.85, -0.1), (0, 0)),
    (0.17, "first hard angle: aslant before the chest, the left hand comes for it, the left foot in the air", "inOut", [0, 6, 0, -0.15], [2, 6, 0],
     R, (-0.55, -1.6, -0.5), (0, 0)),
    (0.215, "and it stands there: the first stop", "out", [-0.5, 7, -0.5, -0.19], [1, 7, 0], R, (-0.58, -1.62, -0.54), (0, 0)),
    (0.28, "HIT: slammed upright, both hands braced on it, the left foot stamps", "linear", [-5, 18, -7, -0.52], [-9, 15, -4],
     R, L, (0, 0)),
    (0.345, "the blow taken: the body sinks in behind it", "out", [-7, 19, -8, -0.63], [-12, 15, -4], R, L, (0, 0)),
    (0.5, "stands like a wall", None, [-5, 18, -7, -0.57], [-9, 15, -4], R, L, (0, 0)),
    (0.63, "the left hand lets go, rises", None, [-4, 6, -1, -0.35], [-5, 4, 0], (0.7, -1.78, 0.5), L, (0, 0)),
    (0.75, "stands", None, [0, 0, 0, -0.06], [-1, 0, 0], (0.36, -1.95, 0.0), (-0.45, -1.82, -0.25), (0, 0)),
]
KEYS = bariera.keys(ROWS, W, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": bariera.keys(ROWS, S, ARMS.get("S"))}]
