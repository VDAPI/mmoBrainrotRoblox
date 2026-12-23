import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strumien  # noqa: E402

HEADER = """Arcane Torrent v1b (animacje.arcaneTorrent, R01): the spyglass, the beam sighted along the weapon at the eye. 0.10: the
weapon upright before the face, the left foot goes back. 0.19: it tips over the left shoulder. 0.25 (hit): the weapon
snaps level into the line of the eye, the body narrow, side on, the right shoulder to the target. The loop (0.25-0.95):
the beam bends the mage back like a bow (0.36, the head of the weapon 4 degrees up), he is caught by the back leg (0.50),
presses it down again (0.63), a small shiver (0.85). Then the weapon rises off the line and the left foot steps in.
Main keys = wand (FORWARD mount), variant staff (UPRIGHT mount). The right hand leads; the left holds the staff over its shoulder, or braces the wand arm at the elbow.
The `move` variants (5B, the mage walks under the beam) have no root and no legs: only the waist and the arms play.
The channel may cut the loop at any point and jump to its end, so the poses at 0.50 and 0.75 are close to the loop's end.
Arms by strumien.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.25, "loop": (0.25, 0.95), "lock": True, "smooth": True}
HIT, END = 2, 8
R0 = (0.34, -1.95, 0.0); L0 = (-0.34, -1.95, 0.0)
R = (0.7, -1.95, -0.7); L = (-0.65, -1.95, 0.55)
ARMS = {'W': {'r': [(0.5, 3.0, -16, 117.5, -53.5, -8.5), (22.1, -31.3, -80.0, 81.3, -59.9, -59.6), (-3.4, -40.3, -108.5, 92.8, -59.9, -59.6), (-2.9, -46.3, -120.5, 97.3, -59.9, -59.6), (-3.4, -40.8, -110.5, 92.8, -59.9, -59.6), (0.1, -40.3, -103.0, 84.8, -59.9, -59.6), (-2.9, -44.3, -106.5, 86.8, -59.9, -59.6), (-1.9, -41.3, -110.5, 94.8, -59.9, -59.6), (-3.4, -40.3, -108.5, 92.8, -59.9, -59.6), (24.1, -28.8, -56.5, 75.3, -59.9, -59.6), (5.6, -11.9, -13.9, 76.7, -52, -43.9), (-0.5, 0, 0, 54.5, -40.5, -1.5)], 'l': [(27.5, -38.0, 3.5, 52.0), (31, -72.5, -24.5, 82), (89.6, -46.9, 16.8, 0.5), (91.6, -48.9, 20.8, 3.5), (90.1, -47.9, 16.8, 0.5), (88.1, -45.4, 16.8, 0.5), (89.1, -45.9, 16.8, 0.5), (90.1, -48.4, 16.8, 1.0), (89.6, -46.9, 16.8, 0.5), (74.6, -44.4, 16.8, 0.0), (16.6, -25.4, 0.3, 52.0), (-12, -6.0, 0.5, 46)]}, 'S': {'r': [(-18.5, 46.5, 49, 93.5, -60, -60), (32.3, 72.6, 67.2, 72.0, 59.9, -58.2), (39.3, 41.1, 55.2, 88.0, 59.9, -34.7), (49.8, 30.6, 47.7, 87.0, 59.9, -40.2), (43.8, 38.6, 48.7, 87.5, 59.9, -39.7), (41.8, 53.6, 57.7, 80.5, 59.9, -39.7), (42.3, 48.6, 57.7, 82.0, 59.9, -38.2), (41.8, 40.1, 55.7, 88.0, 59.9, -35.2), (39.3, 41.1, 55.2, 88.0, 59.9, -34.7), (-0.7, 60.6, 79.2, 86.0, 59.9, -50.7), (-12.0, 47.5, 49.0, 79.2, -59.7, -59.9), (-2.5, 3.5, 1.5, 55.5, -60, -2)], 'l': [(25.6, -35.6, 5.9, 54.0), (-21.0, -45.5, -19.0, 126), (44.6, -63.1, -32.1, 105.0), (62.1, -70.6, -31.6, 85.5), (51.1, -67.1, -33.1, 99.5), (36.6, -55.6, -33.1, 116.5), (39.1, -56.6, -33.6, 111.5), (46.6, -63.6, -32.1, 103.5), (44.6, -63.1, -32.1, 105.0), (-10.4, -83.1, -26.6, 75.0), (-17.4, -62.6, -44.1, 76.5), (-14.4, -5.1, 0.9, 49.5)]}, 'WM': {'r': [(19.0, 9.5, -16.5, 99.0, -53.0, -9.5), (26.1, -46.7, -85.8, 20.5, -35.2, -60), (-6.4, -53.7, -87.8, 16.0, -35.7, -59.0), (-5.9, -49.7, -88.3, 17.5, -33.7, -60.0), (-5.9, -53.2, -87.3, 16.5, -35.7, -60.0), (-4.9, -55.2, -88.8, 14.5, -35.7, -55.5), (-5.4, -54.7, -88.8, 15.0, -35.7, -54.5), (-5.4, -52.2, -87.8, 17.0, -35.7, -60.0), (-6.4, -53.7, -87.8, 16.0, -35.7, -59.0), (42.6, -52.2, -75.3, 6.5, -31.7, -60), (32.5, -10.0, -16.5, 28.9, -32.0, -50.6), (5, 0, 0, 44.5, -36.5, -1.5)], 'l': [(20, -24.5, 12.0, 62.5), (9.5, -66.3, -34.9, 102.0), (16.5, -68.3, -33.9, 88.0), (10.0, -66.8, -34.4, 101.0), (13.0, -67.3, -33.9, 93.0), (17.0, -69.3, -35.9, 85.0), (16.0, -68.8, -35.4, 88.0), (15.0, -67.8, -32.9, 91.5), (16.5, -68.3, -33.9, 88.0), (5.5, -84.3, -38.9, 82.0), (-25.0, -56.3, -38.9, 81.0), (-10, -6.0, 0.5, 42.5)]}, 'SM': {'r': [(55, 21.5, -2, 0, -60, -8.5), (100.1, 72.5, 11.2, 3.8, -59.6, -60.0), (58.1, 85.0, 54.2, 66.5, 59.8, -55.7), (58.1, 89.5, 55.2, 68.5, 55.3, -55.7), (58.1, 86.0, 54.2, 66.5, 59.3, -55.7), (58.1, 88.5, 59.2, 66.0, 59.8, -55.7), (58.1, 88.0, 57.7, 66.0, 59.8, -55.7), (58.1, 87.5, 56.2, 66.5, 59.3, -55.7), (58.1, 85.0, 54.2, 66.5, 59.8, -55.7), (74.3, 96.3, 46.2, 0.6, -60, -60.0), (16.8, 72.3, 49.2, 27.5, -60, -60), (-4.5, 3.5, 1.5, 57.0, -59.0, -2)], 'l': [(20, -24.5, 12.0, 62.5), (24.5, -122.5, 20.0, 118.5), (56.5, -75.5, -100.0, 140), (56.5, -87.5, -100.0, 140), (56.5, -80.0, -100.5, 140), (56.5, -75.0, -100.5, 140), (56.5, -76.0, -100.0, 140), (56.5, -78.5, -100.0, 140), (56.5, -75.5, -100.0, 140), (-33.9, -99.5, -60.4, 88.4), (-47.4, -75.5, -63.9, 82.4), (-10, -6.0, 0.5, 42.5)]}}
# (t, name, ease, root, waist, right ankle, left ankle, (staff grip, elevation), (wand grip, elevation))
SL, WL = -0.95, (0.0, -0.36, 0.62)
T = [
    (0.10, "gather: the weapon swept up before the face, the left foot goes back", "out", [2, 18, 0, 0.02], [4, 14, 0],
     R0, (-0.55, -1.7, 0.4), (0.3, 0.85, -0.95), 78, (0.3, 1.2, -1.0), 65),
    (0.19, "tips over the left shoulder into the line of the target", "in", [0, 30, 2, -0.1], [2, 24, 0],
     (0.48, -1.8, -0.5), L, (-0.6, 1.4, -0.75), 24, (-0.4, 1.6, -0.95), 26),
    (0.25, "HIT: the beam breaks out along the line of the eye", "in", [0, 38, 7, -0.24], [2, 31, 4],
     R, L, (-0.78, 1.45, -0.75), -3, (-0.5, 1.55, -1.1), -3),
    (0.36, "the beam shoves the shoulders back, the head of the weapon kicks up", None, [1, 41, 14, -0.38], [4, 34, 9],
     R, L, (-0.8, 1.5, -0.52), 1, (-0.52, 1.6, -0.9), 2),
    (0.50, "caught", None, [0, 38, 8, -0.26], [2, 31, 5], R, L, (-0.78, 1.45, -0.72), -3, (-0.5, 1.55, -1.07), -2),
    (0.63, "pressed back onto the line", None, [-1, 35, 2, -0.17], [0, 29, 0], R, L, (-0.76, 1.41, -0.88), -5, (-0.48, 1.52, -1.2), -5),
    (0.75, "held", None, [0, 37, 6, -0.22], [1, 31, 3], R, L, (-0.78, 1.44, -0.78), -3, (-0.5, 1.54, -1.12), -3),
    (0.85, "a shiver", None, [0, 39, 8, -0.26], [2, 32, 5], R, L, (-0.78, 1.46, -0.7), -2, (-0.5, 1.56, -1.05), -1.5),
    (0.95, "the loop closes", None, [0, 38, 7, -0.24], [2, 31, 4], R, L, (-0.78, 1.45, -0.75), -3, (-0.5, 1.55, -1.1), -3),
    (1.08, "the beam dies: the weapon rises off the line", None, [1, 24, 2, -0.12], [2, 18, 0],
     R, L, (-0.3, 1.2, -1.05), 40, (-0.2, 1.3, -1.1), 35),
    (1.2, "the left foot steps in", None, [0, 12, 0, -0.08], [0, 6, 0],
     R, (-0.45, -1.75, 0.2), (0.55, 0.7, -1.05), 72, (0.5, 0.6, -1.0), 30),
    (1.33, "stands", None, [0, 0, 0, -0.03], [-1, 0, 0], (0.38, -1.88, -0.15), L0, (0.95, 0.05, -0.55), 82, (0.95, 0.1, -0.65), 12),
]
FREE = [(-0.55, 0.8, -0.75), (-0.8, 0.5, -0.6), (-0.9, 0.0, -0.4)]  # the left hand off the weapon: first and last two keys
WALK, WALK_AIM = (0.47, 0.28, 0.27), (0, -9)  # the staff of a walking mage: nearer the body, only the waist turns


def make(name):
    walk = name.endswith("M")
    rows = [(t, n, e, None if walk else root, [w[0], max(-34, min(34, w[1] * 1.3)), w[2]] if walk else w, r, l, (0, 0))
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
