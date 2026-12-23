import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bariera  # noqa: E402

HEADER = """Ice Barrier v1a (animacje.iceBarrier, R01): the wall of ice. 0.08: the weapon swings out to the right, the body coils
after it. 0.17: first hard angle: the weapon aslant before the chest, the right foot far back, the left one in the air, the
left hand reaching for the weapon. 0.28 (hit): slammed upright on the left, both hands braced on it, the left foot stamps
into a lunge, the body leans in from the right. 0.345: the knees take the blow, the weapon stands still. 0.50: holds.
0.63-0.75: the left hand lets go, the feet step in one after the other.
Main keys = wand (FORWARD mount: upright beside the face, the left hand on its middle); variant staff (UPRIGHT mount: its
butt on the ground). `run`: on the move the arms and the waist play it alone. No `smooth`: ice moves in stops.
Arms by bariera.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.33, "hit": 0.28, "run": True}
R = (0.88, -1.95, 0.62); L = (-0.72, -1.95, -0.72)
R0 = (0.5, -1.95, 0.25)
S = [(((1.5, 0.5, -0.65), 78, -85), (-0.7, 0.7, -0.9)),
     (((0.75, 0.6, -1.15), 45, 62), 0.9),
     (((0.1, 0.2, -1.4), 66, 82), 1.05),
     (((-0.15, 0.05, -1.32), 78, 95), 1.1),
     (((-0.15, 0.03, -1.28), 77, 95), 1.1),
     (((-0.15, 0.03, -1.28), 78, 95), 1.1),
     (((0.4, 0.05, -1.1), 82, 40), (-0.8, 0.7, -1.0)),
     (((1.0, 0.05, -0.75), 82, 0), (-1.1, 0.0, -0.4))]
W = [(((1.35, 0.9, -0.55), 50, -45), (-0.7, 0.7, -0.9)),
     (((0.7, 1.1, -1.2), 35, 55), 0.5),
     (((-0.1, 0.95, -1.45), 68, 75), 0.6),
     (((-0.4, 0.75, -1.35), 84, 80), 0.65),
     (((-0.4, 0.7, -1.25), 82, 80), 0.65),
     (((-0.35, 0.7, -1.25), 82, 80), 0.65),
     (((0.4, 0.35, -1.1), 50, 30), (-0.8, 0.6, -1.0)),
     (((1.0, 0.0, -0.6), 15, 0), (-1.1, 0.0, -0.4))]
NEAR = {"W": ((4, 3), (5, 4)), "S": ((2, 1), (3, 2), (4, 3), (5, 4), (6, 5), (7, 6))}  # the hold, solved from the hit
ARMS = {'W': {'r': [(43.5, -7.5, -12.7, 49.3, -48.0, -19.9), (28.9, 31.4, 55.6, 72.9, -59.9, -59.5), (62.0, 59.9, 47.3, 57.5, -50.0, -35.5), (66.3, 76.3, 50.6, 48.7, -34.0, -29.3), (64.3, 89.8, 58.6, 58.7, -46.0, -30.3), (65.8, 81.3, 53.1, 51.2, -40.0, -35.8), (19.2, 17.6, 7.9, 78.3, -39.4, -59.1), (1.5, -1.6, 5.9, 44.3, -29.5, -25.5)], 'l': [(-61.4, 20.5, 5.7, 129.6), (88.0, -25.5, 23.8, 4.2), (115.2, 10.5, 47.1, 8.9), (116.7, 11.7, 45.1, 19.8), (115.0, 9.4, 42.9, 34.4), (111.0, 8.9, 42.9, 28.4), (13.2, -18.5, -1.2, 93.1), (-17.0, 16.2, -0.9, 55.1)]}, 'S': {'r': [(22.1, -73.1, -60.6, 0.5, -59.6, 51.8), (-17.2, -55.9, -64.8, 65.1, 59.4, 58.4), (-12.2, -54.4, -75.8, 38.6, 59.9, 59.9), (-8.7, -51.9, -79.8, 26.1, 59.9, 59.9), (-5.7, -41.9, -83.8, 36.1, 59.9, 59.9), (-9.2, -47.9, -80.3, 29.6, 59.9, 59.9), (-25.7, -62.4, -69.8, 28.1, 34.9, 54.4), (-24.2, -89.9, -43.3, 33.6, 2.9, 45.4)], 'l': [(-61.4, 20.5, 5.7, 129.6), (83.2, -89.1, -37.0, 4.7), (98.7, -84.1, -37.0, 7.2), (99.5, -84.0, -36.3, 17.9), (96.0, -80.5, -32.3, 29.4), (89.5, -78.0, -32.3, 31.9), (23.1, -38.1, -33.4, 81.7), (-21.1, -26.9, -15.8, 52.4)]}}
ROWS = [
    (0.08, "the weapon swung out to the right, the body coils after it", "out", [2, -20, 0, -0.1], [4, -16, 0],
     R0, (-0.38, -1.85, -0.1), (0, 0)),
    (0.17, "first hard angle: aslant before the chest, the left hand comes for it, the left foot in the air", "inOut", [0, 6, 0, -0.15], [2, 6, 0],
     R, (-0.55, -1.6, -0.5), (0, 0)),
    (0.24, "driven down", "linear", [-3, 14, -4, -0.36], [-6, 12, -2], R, (-0.7, -1.9, -0.7), (0, 0)),
    (0.28, "HIT: slammed upright, both hands braced on it, the left foot stamps", "linear", [-5, 18, -7, -0.52], [-9, 15, -4],
     R, L, (0, 0)),
    (0.345, "the blow taken: the body sinks in behind it", "out", [-7, 19, -8, -0.63], [-12, 15, -4], R, L, (0, 0)),
    (0.5, "stands like a wall", None, [-5, 18, -7, -0.57], [-9, 15, -4], R, L, (0, 0)),
    (0.63, "the left hand lets go, rises", None, [-4, 6, -1, -0.35], [-5, 4, 0], (0.7, -1.78, 0.5), L, (0, 0)),
    (0.75, "stands", None, [0, 0, 0, -0.06], [-1, 0, 0], (0.36, -1.95, 0.0), (-0.45, -1.82, -0.25), (0, 0)),
]
KEYS = bariera.keys(ROWS, W, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": bariera.keys(ROWS, S, ARMS.get("S"))}]
