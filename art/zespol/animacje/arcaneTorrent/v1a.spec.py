import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strumien  # noqa: E402

HEADER = """Arcane Torrent v1a (animacje.arcaneTorrent, R01): the braced torrent, a fire hose held at the left hip. 0.10: the
weapon crosses to the left hip, the right foot flies back. 0.19: still high over the back leg, the left foot in the air, then the body drops.
0.25 (hit): the left foot stamps in a long low stride and both hands drive the weapon level over the bent knee. The loop
(0.25-0.95): the beam shoves the mage back (0.36, the trunk upright, the head of the weapon 12 degrees up), he catches it
(0.50), leans into it (0.63), a small shiver (0.85). Then the weapon rises and the feet step in one after the other.
Main keys = wand (FORWARD mount), variant staff (UPRIGHT mount). The right hand leads, the left holds the shaft (the wand: the fist) behind it.
The `move` variants (5B, the mage walks under the beam) have no root and no legs: only the waist and the arms play.
The channel may cut the loop at any point and jump to its end, so the poses at 0.50 and 0.75 are close to the loop's end.
Arms by strumien.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.25, "loop": (0.25, 0.95), "lock": True, "smooth": True}
HIT, END, CALM = 2, 8, (4,)
R0 = (0.34, -1.95, 0.0); L0 = (-0.34, -1.95, 0.0)
R = (1.0, -1.95, 0.64); L = (-0.95, -1.95, -0.65)
ARMS = {'W': {'r': [(-5.0, -10.0, -19.0, 73.0, -31.5, -48.0), (8.5, -44.0, -63.3, 0, 5.8, 52.2), (20.0, -50.5, -94.8, 0.0, 2.3, 59.7), (6.5, -46.5, -88.8, 0.0, 8.8, 59.7), (18.0, -50.0, -93.8, 0.0, 2.8, 59.7), (30.0, -48.0, -100.8, 0.0, 0.8, 59.7), (21.0, -51.0, -95.8, 0.0, 0.8, 59.7), (18.5, -50.5, -94.8, 0.0, 2.3, 59.7), (20.0, -50.5, -94.8, 0.0, 2.3, 59.7), (39.0, -42.0, -85.8, 0, -5.7, 59.7), (43.5, -28.0, -45.8, 0, -18.2, 59.7), (-0.5, 0, 0, 54.5, -40.5, -1.5)], 'l': [(24, -25.5, 10.5, 41.5), (25.5, -49.0, -5.0, 39.0), (33.5, -43.5, -4.0, 68.0), (21.0, -40.5, -4.0, 80.5), (33.5, -43.0, -4.0, 67.5), (28.0, -41.0, -4.5, 81.0), (31.5, -43.0, -4.0, 71.0), (32.5, -43.0, -4.0, 69.0), (33.5, -43.5, -4.0, 68.0), (26.5, -50.4, -4.1, 68.3), (-14.0, -29.4, -11.1, 101.3), (-15.0, -1.4, 2.4, 50.3)]}, 'S': {'r': [(10.5, 58.0, 24, 48.0, -60, -60), (30.6, 97.8, 45.6, 10.6, 59.9, -58.6), (15.6, 103.8, 75.1, 37.1, 59.9, -41.1), (25.1, 107.8, 69.6, 27.1, 59.9, -35.6), (16.1, 102.8, 73.6, 37.1, 59.9, -40.1), (24.6, 103.8, 78.1, 39.6, 59.9, -56.6), (19.1, 103.8, 76.1, 37.6, 59.9, -45.6), (16.6, 103.8, 76.1, 37.6, 59.9, -40.6), (15.6, 103.8, 75.1, 37.1, 59.9, -41.1), (3.6, 117.3, 80.6, 29.1, 59.9, -57.1), (-0.9, 60.5, 50.8, 64.3, -60, -59.9), (-2.5, 3.5, 1.5, 55.5, -60, -2)], 'l': [(24, -26.0, 10.0, 41.5), (-41, -47.0, 6.5, 85.5), (-56.0, -25.0, -6.5, 127.5), (-62, -12.0, -2.5, 140.0), (-52, -27.0, -9.0, 126.0), (-49, -33.0, -9.5, 125.0), (-51, -29.0, -9.0, 126.0), (-53.0, -26.0, -9.0, 128.5), (-56.0, -25.0, -6.5, 127.5), (-19.4, -57.6, -14.1, 76.5), (-20.4, -33.1, -22.6, 105.5), (-12, -6.0, 0.5, 46)]}, 'WM': {'r': [(10, -5.5, -20.5, 53.5, -28.5, -32.5), (12.2, -31.0, -53.2, 0, 2.0, 1.9), (17.7, -44.0, -62.7, 0.0, -11.0, 1.4), (6.7, -31.0, -60.7, 0.0, 2.5, 3.4), (16.7, -44.0, -62.7, 0.0, -11.0, 1.9), (23.2, -44.5, -66.7, 0.0, -13.0, -0.1), (18.2, -44.5, -63.2, 0.0, -11.5, 0.9), (16.7, -43.5, -62.7, 0.0, -10.5, 1.9), (17.7, -44.0, -62.7, 0.0, -11.0, 1.4), (37.2, -29.0, -55.7, 0, -9.0, -0.1), (42.3, -15.7, -27.7, 2, -19.5, 0.7), (5, 0, 0, 44.5, -36.5, -1.5)], 'l': [(20.8, -12.0, 15.7, 36.3), (7.5, -44.5, -5.0, 43.5), (42.0, -29.5, 0, 13.5), (-0.2, -28.0, 0.7, 56.3), (42.0, -29.5, 0, 12.5), (46.0, -27.5, 0, 15.5), (42.3, -28.5, 0.7, 14.3), (41.8, -28.5, 0.7, 12.3), (42.0, -29.5, 0, 13.5), (31.8, -37.5, 0.7, 27.3), (-10.2, -25.5, -6.8, 78.3), (-12.7, -5.5, 0.7, 46.3)]}, 'SM': {'r': [(8, 63, 26.5, 54, -60, -60), (43.3, 40.2, -11.5, 12.9, -60, -52.8), (35.8, 37.2, -7.5, 19.9, -60.0, -59.8), (39.3, 39.2, -13.5, 18.4, -59.0, -59.8), (37.3, 36.7, -8.5, 17.4, -60.0, -59.8), (37.3, 42.7, -2.5, 22.4, -60.0, -59.8), (34.8, 39.2, -6.0, 22.9, -60.0, -59.8), (35.3, 37.7, -8.5, 21.4, -60.0, -59.8), (35.8, 37.2, -7.5, 19.9, -60.0, -59.8), (35.8, 54.7, 10.5, 15.9, -60, -46.8), (46.0, 53.7, 29.3, 0.2, -59.1, -29.7), (-4.5, 3.5, 1.5, 57.0, -59.0, -2)], 'l': [(21, -29, 3, 39.5), (-17.0, -61.0, 17.5, 41.5), (-18.0, -56.0, 16.0, 46.0), (-34.7, -62.2, 23.7, 62.2), (-20.2, -56.2, 16.7, 48.2), (-15.7, -54.2, 14.2, 44.7), (-16.2, -56.2, 15.2, 44.2), (-20.2, -58.2, 16.2, 48.2), (-18.0, -56.0, 16.0, 46.0), (8.3, -52.2, 13.7, 18.2), (-11.7, -25.2, -5.8, 79.7), (-10, -6.0, 0.5, 42.5)]}}
# (t, name, ease, root, waist, right ankle, left ankle, (staff grip, elevation), (wand grip, elevation))
SL, WL = -0.95, (-0.1, -0.12, 0.3)
T = [
    (0.10, "gather: the weapon crosses to the left hip, the right foot flies out behind", "out", [0, 10, 0, -0.12], [2, 18, 0],
     (0.75, -1.65, 0.45), L0, (0.1, 0.4, -0.95), 50, (0.2, 0.5, -0.9), 35),
    (0.19, "coiled over the back leg, the weapon drawn back, the left foot in the air", "inOut", [4, 17, -1, -0.25], [5, 34, 0],
     R, (-0.85, -1.7, -0.45), (-0.72, 0.4, -0.45), 24, (-0.6, 0.4, -0.65), 18),
    (0.25, "HIT: the left foot stamps, the beam breaks out from the hip over the bent knee", "in", [-8, 18, -3, -0.65], [-8, 34, -3],
     R, L, (-0.75, 0.22, -0.88), 5, (-0.78, 0.35, -1.0), 4),
    (0.36, "the beam shoves back: elbows and knees give, the head kicks up", None, [2, 21, 0, -0.74], [3, 35, 2],
     R, L, (-0.75, 0.38, -0.35), 13, (-0.76, 0.48, -0.5), 12),
    (0.50, "caught", None, [-7, 18, -3, -0.66], [-7, 34, -2], R, L, (-0.75, 0.23, -0.85), 5.5, (-0.78, 0.36, -0.97), 4.5),
    (0.63, "leans into it", None, [-14, 15, -4, -0.58], [-15, 32, -5], R, L, (-0.75, 0.2, -1.0), 3, (-0.8, 0.31, -1.12), 2),
    (0.75, "held", None, [-9, 17, -3, -0.63], [-9, 34, -3], R, L, (-0.75, 0.22, -0.9), 4.5, (-0.78, 0.34, -1.02), 3.5),
    (0.85, "a shiver", None, [-7, 18, -3, -0.67], [-7, 34, -2], R, L, (-0.75, 0.24, -0.84), 6, (-0.78, 0.36, -0.96), 5),
    (0.95, "the loop closes", None, [-8, 18, -3, -0.65], [-8, 34, -3], R, L, (-0.75, 0.22, -0.88), 5, (-0.78, 0.35, -1.0), 4),
    (1.08, "the beam dies: the weight falls forward, the weapon rises", None, [-7, 13, -2, -0.48], [-8, 20, -2],
     R, L, (-0.45, 0.45, -1.0), 35, (-0.4, 0.4, -1.05), 24),
    (1.2, "the right foot steps in", None, [-3, 6, 0, -0.24], [-3, 6, 0],
     (0.6, -1.75, 0.35), (-0.9, -1.95, -0.55), (0.55, 0.55, -1.05), 70, (0.45, 0.35, -1.0), 24),
    (1.33, "stands", None, [0, 0, 0, -0.03], [-1, 0, 0], R0, (-0.42, -1.87, -0.12), (0.95, 0.05, -0.55), 82, (0.95, 0.1, -0.65), 12),
]
FREE = [(-0.6, 0.35, -0.75), (-0.8, 0.5, -0.6), (-0.9, 0.0, -0.4)]  # the left hand off the weapon: first and last two keys
WALK, WALK_AIM = (0.6, 0.2, 0.4), (8, -8)  # the staff of a walking mage: nearer the body, only the waist turns


def make(name):
    walk = name.endswith("M")
    rows = [(t, n, e, None if walk else root, [w[0], max(-34, min(34, w[1])), w[2]] if walk else w, r, l, (0, 0))
            for t, n, e, root, w, r, l, *_ in T]
    col = []
    for i, (*_, sg, sel, wg, wel) in enumerate(T):
        free = {0: 0, len(T) - 2: 1, len(T) - 1: 2}.get(i)
        if name == "SM" and free is None:
            col.append(((tuple(a + b for a, b in zip(sg, WALK)), sel + WALK_AIM[0], WALK_AIM[1]), SL))
        elif name[0] == "S":
            col.append(((sg, sel, 0), SL if free is None else FREE[free]))
        else:
            col.append(((wg, wel, 0), tuple(a + b for a, b in zip(wg, WL)) if free is None else FREE[free]))
    return strumien.keys(rows, col, ARMS.get(name))


KEYS = make("W")
VARIANTS = strumien.variants(make)
