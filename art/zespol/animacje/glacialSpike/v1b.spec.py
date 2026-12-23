import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../iceBarrier"))
import bariera  # noqa: E402

HEADER = """Glacial Spike v1b (animacje.glacialSpike, R01): the spear out of the ground. 0.18 (the loop, castTime): down
on the right knee, the weapon out at the right hip, its head a little up and out, past the shoulder in the player's sight, the open left hand low over the ice in front. The loop (0.08 s) only
strains by a degree. The shot leaves at the loop's end (0.26); 0.29 the legs fire first, 0.33 the body is tall over the
front leg, the weapon up the line of the target from below, the left arm flung wide; 0.41 the right knee drives up under
it; 0.51 the foot comes down, then the left one steps back.
Main keys = wand (FORWARD mount), variant staff (UPRIGHT mount, ends at the right shoulder).
Arms by oszczep.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.27, "loop": (0.18, 0.26), "smooth": True, "run": True}
R0 = (0.34, -1.95, 0.0); L0 = (-0.34, -1.95, 0.0)
R = (0.6, -1.9, 0.95); L = (-0.6, -1.95, -0.85)
ARMS = {'W': {'r': [(-38.4, 7.2, 15.0, 96.2, -34.0, 17.7), (-29.5, -8.3, 36.9, 121.5, -56.1, 58.6), (-29.5, -8.3, 36.9, 121.5, -56.1, 58.6), (-29.5, -8.3, 36.9, 121.5, -56.1, 58.6), (-34.8, -27.4, 35.8, 137.1, -59.3, 59.7), (84.0, 14.0, 47.4, 0.0, -59.7, -42.1), (125.4, 53.9, 74.5, 0.1, -59.6, -10.0), (107.1, 41.8, 50.1, 0.1, -59.8, -59.4), (29.1, -6.5, 2.7, 48.1, -55.5, -59.0), (0.3, -0.5, 3.3, 47.2, -32.5, -21.3)], 'l': [(-16.5, 10.7, -4.6, 114.5), (-32.7, 69.4, 2.1, 134.2), (-32.7, 69.4, 2.1, 134.2), (-32.7, 69.4, 2.1, 134.2), (-22.2, 27.5, -3.3, 130.3), (7.7, 27.6, 1.4, 89.4), (10.3, 12.8, -17.3, 76.9), (-42.6, 43.8, -12.8, 118.4), (-35.6, 23.2, 0.9, 77.0), (-20.6, 18.8, 1.2, 39.6)]}, 'S': {'r': [(-13.7, -76.5, -31.0, 76.4, -59.9, 59.9), (2.5, -84.5, -19.0, 96.5, -60, 60), (2.5, -84.5, -19.0, 96.5, -60, 60), (2.5, -84.5, -19.0, 96.5, -60, 60), (-4.4, -116.3, -62.3, 139.1, -12.7, 53.4), (34.8, -119.9, -76.0, 139.6, 60.0, 35.7), (100.8, -78.9, -34.4, 139.7, 60.0, 2.3), (-3.4, -67.4, -129.2, 140.0, 59.1, 23.0), (-52.4, -66.1, -93.6, 92.2, 28.2, 44.2), (-29.1, -77.1, -37.7, 53.9, -17.5, 40.5)], 'l': [(-16.5, 10.7, -4.6, 114.5), (-32.7, 69.4, 2.1, 134.2), (-32.7, 69.4, 2.1, 134.2), (-32.7, 69.4, 2.1, 134.2), (-22.2, 27.5, -3.3, 130.3), (7.7, 27.6, 1.4, 89.4), (10.3, 12.8, -17.3, 76.9), (-42.6, 43.8, -12.8, 118.4), (-35.6, 23.2, 0.9, 77.0), (-20.6, 18.8, 1.2, 39.6)]}}
SAME = (1, 2, 3)  # the loop: one pair of arms, only the body strains
AS, AW = (1.6, -0.22, 0.66), (1.45, -0.25, 0.3)
P = (-0.95, -0.15, -1.3)
B = ([-6, -18, 0, -1.12], [-8, -22, 0])
# (t, name, ease, root, waist, right ankle, left ankle, staff ((grip, elevation, yaw), left hand), wand (same))
T = [
    (0.09, "the right foot slides back, the body drops", None, [-4, -9, 0, -0.55], [-4, -12, 0], (0.55, -1.8, 0.55), (-0.5, -1.8, -0.5),
     (((1.4, -0.1, 0.05), 45, -10), (-0.75, 0.3, -1.2)), (((1.2, -0.2, 0.0), 14, 0), (-0.75, 0.3, -1.2))),
    (0.18, "KNEEL: the weapon level at the right hip, the left hand low over the ice in front", None, *B, R, L,
     ((AS, 24, -14), P), ((AW, 12, -13), P)),
    (0.22, "strain", None, [-6.4, -18.5, 0, -1.13], [-8.8, -22.8, 0], R, L, ((AS, 24, -14), P), ((AW, 12, -13), P)),
    (0.26, "the loop closes", None, *B, R, L, ((AS, 24, -14), P), ((AW, 12, -13), P)),
    (0.29, "the legs fire first", None, [-9, -4, 0, -0.75], [-6, -4, 0], (0.6, -1.85, 0.85), L,
     (((1.2, 0.5, 0.25), 20, 0), (-1.15, 0.2, -1.0)), (((1.4, 0.35, -0.5), 14, 0), (-1.15, 0.2, -1.0))),
    (0.33, "ERUPTS: tall over the front leg, the weapon up the line of the target", None, [-7, 14, 0, -0.32], [2, 22, 0], (0.55, -1.55, 0.35), L,
     (((0.95, 1.4, -0.2), 33, 0), (-1.7, 0.6, 0.0)), (((0.55, 0.7, -2.05), 18, 3), (-1.7, 0.6, 0.0))),
    (0.41, "the right knee drives up under it", None, [2, 18, 0, -0.27], [8, 26, 0], (0.42, -1.3, -0.55), L,
     (((0.85, 1.55, -0.4), 42, 0), (-1.65, 0.75, 0.35)), (((0.2, 1.6, -1.9), 32, 5), (-1.65, 0.75, 0.35))),
    (0.51, "the right foot comes down", None, [-5, 8, 0, -0.32], [-3, 12, 0], (0.45, -1.95, -0.55), L,
     (((1.0, 1.0, -0.65), 48, 0), (-1.4, 0.4, 0.05)), (((0.4, 1.1, -1.6), 26, 0), (-1.4, 0.4, 0.05))),
    (0.61, "the left foot steps back", None, [-3, 3, 0, -0.18], [-3, 4, 0], (0.42, -1.95, -0.45), (-0.42, -1.75, -0.4),
     (((1.05, 0.4, -0.75), 62, 0), (-1.1, 0.0, -0.15)), (((0.8, 0.35, -1.1), 16, 0), (-1.1, 0.0, -0.15))),
    (0.70, "stands", None, [0, 0, 0, -0.05], [-1, 0, 0], (0.36, -1.85, -0.12), L0,
     (((0.95, 0.05, -0.6), 80, 0), (-0.98, -0.1, -0.1)), (((0.95, 0.05, -0.6), 14, 0), (-0.98, -0.1, -0.1))),
]


def make(name):
    c = 7 if name == "S" else 8
    return bariera.keys([r[:7] + ((0, 0, 1),) for r in T], [r[c] for r in T], ARMS.get(name))


KEYS = make("W")
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": make("S")}]
