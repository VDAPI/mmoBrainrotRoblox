import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oslona  # noqa: E402

HEADER = """Ember Shield v1a (animacje.emberShield, R01): the wall of embers. 0.08: a short hop, the weapon lifted. 0.165: both
feet stamp wide, the weapon knocks on the ground, the left hand scoops at the ground between the knees. 0.225: the fire is
torn up from under the feet. 0.28 (hit): the left forearm stands upright as a wall before the face, the palm to the mage,
the body low behind it in a deep straddle square to the player's camera. 0.35: the legs push the wall up over the brow, the hand above the head.
0.50: it settles before the chest. 0.63-0.74: rises, the feet step in one after the other.
Main keys = wand (FORWARD mount: held low beside the right knee, its tip near the ground); variant staff (UPRIGHT mount: planted
upright from the stamp on). `run`: on the move the arms and the waist play it alone.
Arms by oslona.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.33, "hit": 0.28, "run": True, "smooth": True}
R = (0.85, -1.95, 0.42); L = (-0.88, -1.95, -0.48)  # square to the player's camera
P = ((1.6, 0.05, -0.35), 87, 0)  # the planted staff
S = [((1.5, 0.3, -0.45), 86, 0), ((1.57, 0.12, -0.38), 87, 0), P, P, P, P, P, ((1.45, 0.08, -0.45), 86, 0), ((1.15, 0.05, -0.62), 83, 0)]
W = [((1.4, 0.5, -0.7), 8, -12), ((1.6, 0.3, -0.75), -24, -12), ((1.55, -0.3, -0.85), -48, -15), ((1.6, -0.45, -0.7), -48, -20),
     ((1.6, -0.5, -0.6), -50, -25), ((1.62, -0.4, -0.55), -50, -28), ((1.5, -0.2, -0.5), -32, -24),
     ((1.3, -0.05, -0.45), -8, -25), ((1.1, -0.05, -0.45), 8, -8)]
ARMS = {'W': {'r': [(24.5, -0.9, 28.1, 22.1, -45.8, -59.2), (17.5, 56.7, 72.6, 0.6, -59.8, -59.8), (-19.9, 71.4, 92.3, 0.1, -59.9, -60.0), (-13.9, 75.4, 73.3, 0.1, -59.9, -60.0), (-15.9, 77.4, 63.3, 0.1, -59.9, -60.0), (-15.2, 77.3, 49.4, 0.4, -60.0, -60.0), (25.8, 40.3, 51.4, 0.4, -60.0, -60.0), (10.1, -14.2, 16.2, 43.3, -57.9, -59.7), (9.8, -8.4, 10.8, 18.3, -18.9, -52.8)], 'l': [(-8.4, 6.5, -16.3, 48.6, 13.3, -0.9), (19.0, 24.8, 4.1, 24.1, 7.3, 0.7), (30.5, 36.5, 30.6, 22.1, -7.1, 16.9), (27.7, 33.7, 16.5, 118.5, -17.1, 23.6), (137.6, -25.2, -14.0, 49.8, -8.8, 8.4), (149.6, -42.2, -14.0, 25.8, -4.8, 6.4), (51.8, 17.9, -6.8, 108.8, -19.5, 18.6), (-21.4, 17.8, -6.9, 95.3, -6.2, 1.0), (-25.6, 6.2, -3.2, 54.2, -4.7, -0.2)]}, 'S': {'r': [(-7.9, 4.2, 31.5, 47.9, -49.2, -31.7), (-16.5, -0.9, 56.1, 87.1, -40.8, -45.2), (2.8, -61.9, 81.7, 138.5, 8.6, -59.8), (-3.2, -17.9, 101.7, 118.5, 6.6, -59.8), (-13.4, 0.5, 101.7, 104.6, 4.3, -59.9), (-29.4, 38.5, 74.7, 61.6, 1.3, -55.9), (-20.4, -2.5, 81.7, 96.6, -20.7, -58.9), (-22.7, 15.1, 50.9, 74.5, -40.7, -44.9), (-1.8, 31.9, 26.9, 41.1, -44.9, -29.5)], 'l': [(-8.4, 6.5, -16.3, 48.6, 13.3, -0.9), (19.0, 24.8, 4.1, 24.1, 7.3, 0.7), (30.5, 36.5, 30.6, 22.1, -7.1, 16.9), (27.7, 33.7, 16.5, 118.5, -17.1, 23.6), (137.6, -25.2, -14.0, 49.8, -8.8, 8.4), (149.6, -42.2, -14.0, 25.8, -4.8, 6.4), (51.8, 17.9, -6.8, 108.8, -19.5, 18.6), (-21.4, 17.8, -6.9, 95.3, -6.2, 1.0), (-25.6, 6.2, -3.2, 54.2, -4.7, -0.2)]}}
IN = (0.2, 0.1, 1)  # the palm towards the mage
ROWS = [
    (0.08, "a short hop, the weapon lifted, the left hand open", None, [2, -4, 0, 0.12], [3, 4, 0],
     (-1.35, 0.35, -0.55), None, None, (0.55, -1.68, 0.15), (-0.58, -1.66, -0.18), (0, 0)),
    (0.125, "falling", None, [-5, -12, 0, -0.32], [-12, 0, 0],
     (-1.05, -0.4, -1.0), None, None, (0.74, -1.82, 0.32), (-0.78, -1.81, -0.38), (-10, 0)),
    (0.165, "both feet stamp wide, the butt knocks, the left hand scoops at the ground", "in", [-13, -20, 0, -0.78], [-28, 0, 0],
     (-0.45, -1.25, -1.3), None, (0.3, 1, 0), R, L, (-25, 0)),
    (0.225, "the fire is torn up from under the feet", "linear", [-9, -20, 0, -0.8], [-16, -3, 0],
     (-0.75, 0.4, -1.65), None, IN, R, L, (-8, 0)),
    (0.28, "HIT: the forearm stands as a wall before the face, the body low behind it", "linear", [-6, -20, 0, -0.78], [-11, -4, 0],
     (-0.58, 1.72, -1.4), (-0.85, 0.78, -1.12), IN, R, L, (-2, 0)),
    (0.35, "the wall rises on, the legs push it up", "out", [-2, -18, 0, -0.48], [-2, -4, 0],
     (-0.64, 2.3, -0.98), (-0.88, 1.38, -0.88), IN, R, L, (2, 0)),
    (0.50, "and settles: the hand sinks down before the chest", None, [-5, -14, 0, -0.62], [-8, -2, 0],
     (-0.85, 1.05, -1.4), (-1.1, 0.35, -0.8), IN, R, L, (0, 0)),
    (0.63, "rises, the right foot steps in", None, [-2, -6, 0, -0.3], [-3, 0, 0],
     (-1.15, 0.2, -0.8), None, None, (0.55, -1.78, 0.2), (-0.84, -1.95, -0.46), (0, 0)),
    (0.74, "the left foot follows", None, [0, 0, 0, -0.06], [-1, 0, 0],
     (-1.05, -0.08, -0.2), None, None, (0.36, -1.95, 0.0), (-0.52, -1.82, -0.18), (0, 0)),
]
KEYS = oslona.keys(ROWS, W, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": oslona.keys(ROWS, S, ARMS.get("S"))}]
