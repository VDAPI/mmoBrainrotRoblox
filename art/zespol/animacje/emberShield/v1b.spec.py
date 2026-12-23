import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oslona  # noqa: E402

HEADER = """Ember Shield v1b (animacje.emberShield, R01): the cloak of embers. 0.08: the hips wind left, the left hand takes the hem low
behind the hip. 0.16: swung out wide at the height of the shoulder while the right foot goes back; 0.22: round the front, the hips turn first.
0.28 (hit): wrapped: the body turned right behind the left shoulder (hips 58 degrees), the raised elbow out to the left, where the player's
camera sees it, the forearm across before the chest, clear of the chin, the weapon flung out behind on the right as a counterweight. 0.35: drawn tight, the back knee sinks.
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
W = [((1.0, 0.1, -0.9), 20, 20), ((1.4, 0.3, -0.65), 15, -25), ((1.75, 0.5, 0.15), 14, -72), ((1.6, 0.52, 1.12), 16, -112),
     ((1.6, 0.4, 1.15), 16, -116), ((1.64, 0.42, 1.08), 15, -112), ((1.75, 0.45, 0.85), 13, -102), ((1.8, 0.35, 0.4), 8, -85), ((1.35, 0.05, -0.2), 2, -40), ((1.1, -0.05, -0.45), 8, -8)]
ARMS = {'W': {'r': [(-23.3, -38.3, 25.3, 70.0, -17.0, -59.3), (-1.1, -38.6, 21.4, 63.8, -51.3, -59.5), (51.9, -32.5, 3.5, 19.0, -58.1, -59.3), (72.3, -59.9, -25.4, 2.9, -58.9, -59.4), (70.3, -81.0, -48.8, 7.1, -59.9, -59.0), (73.8, -72.5, -34.7, 4.5, -59.8, -59.7), (74.6, -54.5, -7.0, 1.4, -58.2, -60.0), (39.1, -44.2, 8.2, 35.3, -59.9, -59.7), (-2.9, -33.2, 14.2, 56.3, -47.9, -59.7), (-2.4, -9.2, 7.6, 41.0, -29.1, -25.6)], 'l': [(-15.7, 24.7, -16.9, 65.8, -9.9, -0.0), (24.0, 35.0, -46.7, 85.7, -3.3, 0.4), (27.7, 38.6, -62.7, 86.3, -4.7, -0.5), (29.5, -6.7, -119.2, 137.3, 8.4, -2.3), (39.6, -5.3, -122.0, 139.5, 25, -7.3), (27.5, 47.7, -110.2, 104.2, 24.4, 1.9), (15.5, 60.7, -101.2, 92.2, 21.4, 6.9), (-26.5, 73.7, -84.2, 96.2, 24.4, 11.9), (-31.4, 31.6, -22.3, 77.9, 14.4, 11.9), (-23.4, 26.8, 0.0, 49.4, 3.9, 9.3)]}, 'S': {'r': [(-48.5, -6.0, 31.0, 64.9, -12.5, -26.1), (-44.5, 3.0, 41.0, 63.9, -17.5, -46.1), (-52.3, 51.5, 68.2, 57.2, 47.8, -45.0), (-37.4, 67.4, 74.0, 53.9, 60.0, -58.6), (-33.4, 51.4, 88.0, 69.9, 60.0, -59.6), (-36.3, 44.5, 90.2, 73.2, 59.8, -56.0), (-34.6, 37.5, 86.3, 70.6, 57.0, -58.9), (-56.9, 37.5, 90.2, 68.2, 43.2, -34.7), (-43.3, 54.0, 45.5, 63.9, -2.5, -37.8), (-18.6, 54.6, 35.1, 47.1, -27.5, -38.0)], 'l': [(-15.7, 24.7, -16.9, 65.8, -9.9, -0.0), (24.0, 35.0, -46.7, 85.7, -3.3, 0.4), (27.7, 38.6, -62.7, 86.3, -4.7, -0.5), (29.5, -6.7, -119.2, 137.3, 8.4, -2.3), (39.6, -5.3, -122.0, 139.5, 25, -7.3), (27.5, 47.7, -110.2, 104.2, 24.4, 1.9), (15.5, 60.7, -101.2, 92.2, 21.4, 6.9), (-26.5, 73.7, -84.2, 96.2, 24.4, 11.9), (-31.4, 31.6, -22.3, 77.9, 14.4, 11.9), (-23.4, 26.8, 0.0, 49.4, 3.9, 9.3)]}}
ROWS = [
    (0.08, "the left hand takes the hem low behind the hip", None, [-2, 16, 0, -0.15], [-4, 20, 0],
     (-1.4, 0.05, 0.55), None, None, (0.4, -1.8, 0.1), LA, (0, 0)),
    (0.16, "swung out wide, the right foot goes back", None, [1, 2, 0, -0.1], [4, 8, 0],
     (-2.0, 1.3, -0.15), None, None, (0.54, -1.8, 0.38), (-0.34, -1.93, -0.15), (0, 0)),
    (0.22, "round the front, the hips turn first", "linear", [0, -30, 0, -0.22], [1, -8, 0],
     (-1.35, 1.35, -1.55), None, None, R, L, (0, 0)),
    (0.28, "HIT: wrapped, the raised elbow before the face, the weight on the back leg", "linear", [1, -58, 0, -0.4], [-3, -16, 0],
     (0.35, 1.2, -0.85), (-0.45, 1.35, -1.35), None, R, L, (0, 0)),
    (0.35, "drawn tight", "out", [-1, -62, 0, -0.55], [-8, -16, 0],
     (0.42, 1.0, -0.82), (-0.38, 1.2, -1.35), None, R, L, (0, 0)),
    (0.415, "the forearm opens forward from the elbow", None, [-1, -56, 0, -0.52], [-7, -15, 0],
     (-0.1, 1.25, -1.75), (-0.5, 1.2, -1.25), None, R, L, (0, 0)),
    (0.48, "the hand leaves the shoulder and unfolds the hem", None, [-2, -42, 0, -0.44], [-6, -14, 0],
     (-0.9, 1.2, -1.75), None, None, R, L, (0, 0)),
    (0.57, "the hem falls, the hand lets it down in front", None, [-2, -24, 0, -0.32], [-5, -14, 0],
     (-1.45, 0.55, -1.05), None, None, R, L, (0, 0)),
    (0.67, "the back foot steps in", None, [-1, -5, 0, -0.18], [-3, -4, 0],
     (-1.3, 0.05, -0.5), None, None, (0.48, -1.78, 0.25), (-0.26, -1.95, -0.28), (0, 0)),
    (0.76, "stands", None, [0, 0, 0, -0.05], [-1, 0, 0],
     (-1.02, -0.1, -0.2), None, None, RA, (-0.34, -1.88, -0.1), (0, 0)),
]
KEYS = oslona.keys(ROWS, W, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": oslona.keys(ROWS, S, ARMS.get("S"))}]
