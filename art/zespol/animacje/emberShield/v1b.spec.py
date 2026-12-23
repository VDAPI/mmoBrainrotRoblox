import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oslona  # noqa: E402

HEADER = """Ember Shield v1b (animacje.emberShield, R01): the cloak of embers. 0.08: the hips wind left, the left hand takes the hem low
behind the hip. 0.16: swung out wide and up while the right foot goes back; 0.22: over the top, the hips turn first.
0.28 (hit): wrapped: the body turned right behind the left shoulder, the raised elbow at the target, the forearm across
under the chin, the weapon flung out behind on the right as a counterweight. 0.35: drawn tight, the back knee sinks.
0.415-0.57: the forearm opens from the elbow and throws the hem wide on the left. 0.67-0.76: the back foot steps in.
Main keys = wand (FORWARD mount: level, a long line to the right); variant staff (UPRIGHT mount: a steep slant up to the
right). `run`: on the move the arms and the waist play it alone.
Arms by oslona.py (the left one after the hit by lewa.py), then tools/anim/film/kin.py from v1b.spec.py; joints as in
Data/SkillMotions."""
META = {"recover": 0.31, "hit": 0.28, "run": True, "smooth": True}
RA = (0.34, -1.95, 0.0); LA = (-0.34, -1.95, 0.0)
R = (0.6, -1.95, 0.5); L = (-0.22, -1.95, -0.36)
S = [((1.2, 0.05, -0.65), 80, 0), ((1.48, 0.12, -0.25), 74, -45), ((1.52, 0.22, 0.3), 65, -72), ((1.3, 0.2, 0.7), 56, -85),
     ((1.25, 0.18, 0.78), 54, -88), ((1.28, 0.17, 0.72), 55, -87), ((1.4, 0.17, 0.5), 60, -80), ((1.52, 0.18, 0.2), 67, -68), ((1.3, 0.05, -0.3), 78, -40), ((1.12, 0.05, -0.62), 83, 0)]
W = [((1.0, 0.1, -0.9), 20, 20), ((1.4, 0.3, -0.65), 15, -25), ((1.75, 0.5, 0.15), 14, -72), ((1.85, 0.58, 0.92), 16, -112),
     ((1.84, 0.56, 1.0), 16, -116), ((1.84, 0.53, 0.94), 15, -112), ((1.84, 0.48, 0.75), 13, -102), ((1.8, 0.35, 0.4), 8, -85), ((1.35, 0.05, -0.2), 2, -40), ((1.1, -0.05, -0.45), 8, -8)]
ARMS = {'W': {'r': [(-25.9, -40.8, 26.5, 75.9, -19.2, -57.7), (-6.9, -48.8, 24.5, 68.9, -49.2, -59.7), (30.0, -41.2, 14.1, 42.9, -59.5, -59.1), (63.7, -86.9, -41.7, 9.3, -59.7, -59.2), (63.0, -118.2, -79.8, 0.7, -59.7, -59.7), (70.6, -110.3, -66.0, 0.5, -59.9, -59.3), (77.1, -67.0, -15.0, 0.1, -59.6, -59.2), (37.1, -46.2, 16.2, 35.3, -59.9, -59.7), (-2.2, -32.9, 13.6, 54.0, -45.9, -59.5), (-2.4, -9.2, 7.6, 41.0, -29.1, -25.6)], 'l': [(-11.5, 60.9, 5.7, 64.9, -8.5, 0.5), (55.4, 68.8, 23.4, 75.9, 10.8, -0.2), (121.6, 86.5, 37.2, 46.0, 0.3, -0.7), (173.6, 101.5, 42.2, 87.0, -0.7, 3.3), (179.6, 97.5, 32.2, 89.0, 2.3, 4.3), (137.6, 165.5, 31.2, 110.0, 23, 12), (42.6, 94.5, 45.2, 103.0, 25, 12), (-9.4, 96.5, 30.2, 97.0, 25, 1), (-25.4, 98.5, 27.2, 62.0, 24, -11), (-23.4, 107.5, 12.2, 32.0, 21, -12)]}, 'S': {'r': [(-60.1, -1.6, 35.4, 77.8, -12.3, -22.5), (-64.1, 15.4, 39.4, 67.8, 5.7, -34.5), (-74.9, 42.3, 70.6, 72.6, 38.3, -24.5), (-46.8, 39.1, 85.1, 70.0, 59.7, -51.2), (-42.0, 26.8, 104.8, 82.6, 60.0, -45.5), (-37.3, 25.3, 94.4, 82.5, 59.9, -55.2), (-35.8, 24.1, 88.1, 80.0, 48.7, -59.2), (-65.6, 17.8, 105.7, 77.6, 39.5, -24.2), (-52.8, 57.0, 50.3, 71.7, 1.1, -32.6), (-27.2, 63.9, 37.0, 50.3, -19.0, -38.5)], 'l': [(-11.5, 60.9, 5.7, 64.9, -8.5, 0.5), (55.4, 68.8, 23.4, 75.9, 10.8, -0.2), (121.6, 86.5, 37.2, 46.0, 0.3, -0.7), (173.6, 101.5, 42.2, 87.0, -0.7, 3.3), (179.6, 97.5, 32.2, 89.0, 2.3, 4.3), (137.6, 165.5, 31.2, 110.0, 23, 12), (42.6, 94.5, 45.2, 103.0, 25, 12), (-9.4, 96.5, 30.2, 97.0, 25, 1), (-25.4, 98.5, 27.2, 62.0, 24, -11), (-23.4, 107.5, 12.2, 32.0, 21, -12)]}}
ROWS = [
    (0.08, "the left hand takes the hem low behind the hip", None, [-2, 16, 0, -0.15], [-4, 20, 0],
     (-1.4, 0.05, 0.55), None, None, (0.4, -1.8, 0.1), LA, (0, 0)),
    (0.16, "swung out wide and up, the right foot goes back", None, [1, 6, 0, -0.1], [4, 10, 0],
     (-1.95, 1.7, 0.0), None, None, (0.54, -1.8, 0.38), (-0.34, -1.93, -0.15), (0, 0)),
    (0.22, "over the top, the hips turn first", "linear", [0, -18, 0, -0.2], [3, -8, 0],
     (-0.95, 2.35, -1.2), None, None, R, L, (0, 0)),
    (0.28, "HIT: wrapped, the raised elbow before the face, the weight on the back leg", "linear", [1, -32, 0, -0.4], [-3, -27, 0],
     (0.5, 1.5, -0.42), (-0.4, 1.4, -1.2), None, R, L, (0, 0)),
    (0.35, "drawn tight", "out", [-1, -37, 0, -0.55], [-9, -31, 0],
     (0.6, 1.2, -0.3), (-0.35, 1.25, -1.2), None, R, L, (0, 0)),
    (0.415, "the forearm opens forward from the elbow", None, [-1, -34, 0, -0.52], [-8, -28, 0],
     (0.15, 1.35, -1.25), (-0.5, 1.2, -1.15), None, R, L, (0, 0)),
    (0.48, "the hand leaves the shoulder and unfolds the hem", None, [-2, -28, 0, -0.44], [-7, -23, 0],
     (-0.75, 1.2, -1.6), None, None, R, L, (0, 0)),
    (0.57, "the hem falls, the hand lets it down in front", None, [-2, -18, 0, -0.32], [-5, -14, 0],
     (-1.45, 0.55, -1.05), None, None, R, L, (0, 0)),
    (0.67, "the back foot steps in", None, [-1, -5, 0, -0.18], [-3, -4, 0],
     (-1.3, 0.05, -0.5), None, None, (0.48, -1.78, 0.25), (-0.26, -1.95, -0.28), (0, 0)),
    (0.76, "stands", None, [0, 0, 0, -0.05], [-1, 0, 0],
     (-1.02, -0.1, -0.2), None, None, RA, (-0.34, -1.88, -0.1), (0, 0)),
]
KEYS = oslona.keys(ROWS, W, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": oslona.keys(ROWS, S, ARMS.get("S"))}]
