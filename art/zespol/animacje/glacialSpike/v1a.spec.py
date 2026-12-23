import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../iceBarrier"))
import bariera  # noqa: E402

HEADER = """Glacial Spike v1a (animacje.glacialSpike, R01): the javelin. 0.18 (the loop, castTime): side on, the
weight on the back leg, the weapon level over the right shoulder with its head at the target, the straight left hand as the
sight; the spear of ice hangs between the two hands. The loop (0.08 s) only strains by a degree. The shot leaves at the
loop's end (0.26); 0.285 the hips and the elbow lead, 0.325 thrown over the front leg, the left arm swung back; 0.40
through, the back foot off the ground; 0.50 it catches the weight, then the feet step in one after the other.
Main keys = wand (FORWARD mount, a long arm), variant staff (UPRIGHT mount, thrown from the shoulder, elbow high).
Arms by oszczep.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.27, "loop": (0.18, 0.26), "smooth": True, "run": True}
R0 = (0.34, -1.95, 0.0); L0 = (-0.34, -1.95, 0.0)
R = (0.7, -1.87, 0.95); L = (-0.4, -1.95, -0.95)
ARMS = {'W': {'r': [(-23.5, 3.6, 22.6, 132.9, -59.9, 59.2), (1.0, 46.1, 107.0, 83.5, -59.6, 51.2), (1.0, 46.1, 107.0, 83.5, -59.6, 51.2), (1.0, 46.1, 107.0, 83.5, -59.6, 51.2), (6, 46, 130, 45, -60, 56), (-19, 29, 130, 0, -60, 60), (-17.1, 23.0, 129.4, 0.1, -59.5, 59.2), (104.5, 50.4, 44.5, 0.5, -59.8, 59.0), (22.7, -7.6, -20.3, 45.2, -45.2, 59.6), (2.8, 0.3, -4.0, 45.8, -34.2, 20.0)], 'l': [(-11.5, 10.7, -12.6, 110.5), (65.6, 48.2, -15.0, 38.2), (65.6, 48.2, -15.0, 38.2), (65.6, 48.2, -15.0, 38.2), (27.6, 39.4, 4.4, 118.8), (-22.7, 55.2, 1.6, 133.6), (-14.9, 79.4, 0.4, 137.0), (-72.5, 35.9, -3.0, 124.0), (-37.3, 3.7, 1.2, 81.2), (-23.5, 6.9, -0.1, 43.2)]}, 'S': {'r': [(-12.2, -56.9, -33.7, 88.3, -59.9, 59.8), (84.3, -60.1, -61.7, 89.3, 59.4, 59.8), (84.3, -60.1, -61.7, 89.3, 59.4, 59.8), (84.3, -60.1, -61.7, 89.3, 59.4, 59.8), (123.1, -21.6, 0.2, 98.5, 59.4, 45.8), (124.3, -26.0, 11.9, 110.3, 59.7, 4.6), (122.1, -43.6, 20.2, 118.5, 57.4, 20.8), (18.0, -117.7, -103.3, 139.5, 59.1, 42.1), (-41.6, -56.2, -86.0, 103.2, 8.7, 59.5), (-4.2, -74.2, -32.4, 20.3, -17.8, 41.1)], 'l': [(-11.5, 10.7, -12.6, 110.5), (65.6, 48.2, -15.0, 38.2), (65.6, 48.2, -15.0, 38.2), (65.6, 48.2, -15.0, 38.2), (27.6, 39.4, 4.4, 118.8), (-22.7, 55.2, 1.6, 133.6), (-14.9, 79.4, 0.4, 137.0), (-72.5, 35.9, -3.0, 124.0), (-37.3, 3.7, 1.2, 81.2), (-23.5, 6.9, -0.1, 43.2)]}}
SAME = (1, 2, 3)  # the loop: one pair of arms, only the body strains
AS, AW = (0.9, 1.52, 1.45), (1.35, 1.57, 0.65)
P = (-0.37, 1.55, -1.95)
B = ([8, -36, -6, -0.45], [6, -30, -4])
# (t, name, ease, root, waist, right ankle, left ankle, staff ((grip, elevation, yaw), left hand), wand (same))
T = [
    (0.09, "the right foot flies back, the weapon rises past the shoulder", None, [2, -16, -2, -0.18], [2, -14, 0], (0.6, -1.7, 0.6), L0,
     (((1.45, 0.5, 0.15), 58, -8), (-0.6, 0.9, -1.2)), (((1.25, 1.0, 0.1), 45, 0), (-0.6, 0.9, -1.2))),
    (0.18, "COCKED: the weapon level over the right shoulder, the left hand sights the target", None, *B, R, L,
     ((AS, 9, 0), P), ((AW, 10, 0), P)),
    (0.22, "strain", None, [8.3, -36.5, -6, -0.45], [6.5, -31, -4], R, L,
     ((AS, 9.5, 0), P), ((AW, 10.7, 0), P)),
    (0.26, "the loop closes", None, *B, R, L, ((AS, 9, 0), P), ((AW, 10, 0), P)),
    (0.285, "the hips first, the elbow leads", None, [-3, -14, -3, -0.42], [-2, -8, -2], R, L,
     (((1.1, 1.72, 0.45), 7, 2), (-0.95, 1.3, -1.2)), (((1.38, 1.9, -0.25), 8, 2), (-0.95, 1.3, -1.2))),
    (0.325, "THROWN: the arm long across the line of the target", None, [-13, 12, 2, -0.48], [-14, 23, 0], (0.65, -1.8, 0.9), L,
     (((0.45, 1.42, -1.05), 4, 3), (-1.6, 0.55, 0.2)), (((0.35, 1.4, -2.2), -2, 12), (-1.6, 0.55, 0.2))),
    (0.40, "through, down to the left", None, [-18, 16, 3, -0.56], [-18, 29, 0], (0.6, -1.4, 0.7), L,
     (((0.25, 1.1, -1.1), -4, 6), (-1.55, 0.7, 0.5)), (((0.0, 1.0, -2.4), -10, 15), (-1.55, 0.7, 0.5))),
    (0.50, "the back foot catches the weight", None, [-10, 6, 1, -0.4], [-10, 14, 0], (0.45, -1.95, -0.5), L,
     (((1.15, 0.95, -0.6), 40, 0), (-1.1, 0.2, 0.1)), (((0.3, 0.7, -1.95), 0, 8), (-1.1, 0.2, 0.1))),
    (0.60, "the front foot steps back", None, [-4, 2, 0, -0.2], [-4, 5, 0], (0.42, -1.95, -0.4), (-0.36, -1.75, -0.4),
     (((1.05, 0.4, -0.72), 62, 0), (-1.0, 0.0, -0.2)), (((0.75, 0.2, -1.0), 15, 0), (-1.0, 0.0, -0.2))),
    (0.70, "stands", None, [0, 0, 0, -0.05], [-1, 0, 0], (0.36, -1.85, -0.12), L0,
     (((0.95, 0.05, -0.6), 80, 0), (-0.98, -0.1, -0.1)), (((0.95, 0.05, -0.6), 14, 0), (-0.98, -0.1, -0.1))),
]


def make(name):
    c = 7 if name == "S" else 8
    return bariera.keys([r[:7] + ((0, 0, 1),) for r in T], [r[c] for r in T], ARMS.get(name))


KEYS = make("W")
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": make("S")}]
