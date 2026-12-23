import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../meteor"))
import ciezar  # noqa: E402

HEADER = """Thunder Strike v1a (animacje.thunderStrike, R01): the battery commander. 0.12-0.19 MARK: side on, the left arm level at
the target, the weapon low behind. 0.31: the arm goes straight up, the front foot leaves the ground: wait for it.
0.42 (hit): FIRE! the arm chops down past the target line, some 45 degrees down on the screen, the weight drops into the step, the
weapon flies up behind: one slant from its tip to the fingers. 0.5-0.7: sinks after it and holds. 0.8-0.9: rises. The bolt falls 0.5 s after the hit.
Main keys = wand (FORWARD mount: prolongs the thrown back arm); variant staff (UPRIGHT mount: a slanted mast at the right side).
`run`: on the move the arms and the waist play it alone.
Arms by meteor/ciezar.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.23, "hit": 0.42, "run": True, "smooth": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
RB = dict(at=(0.5, 0.75), out=48)
LF = dict(at=(-0.45, -1.15), out=4)
air = lambda x, y, z, o=14, k=None: dict(air=(x, y, z), out=o, **({"knee": k} if k else {}))

ROWS = [
    (0.05, "the right foot slides back", None, [0, -16, 0, -0.04], [0, -8, 0], (0, 0), air(0.42, -1.68, 0.25, 28), L0),
    (0.12, "MARK: side on, the left hand names the target", None, [2, -42, 0, -0.14], [2, -14, 0], (0, 0), RB, L0),
    (0.19, "holds the mark", None, [2, -44, 0, -0.15], [3, -15, 0], (0, 0), RB, L0),
    (0.31, "the arm goes up: wait for it", None, [6, -48, 4, 0.04], [8, -16, 4], (10, 0), RB, air(-0.42, -1.6, -0.35, 4)),
    (0.375, "falls into the step, the arm starts down", "linear", [-4, -46, 0, -0.2], [0, -16, 0], (4, 0), RB, air(-0.44, -1.6, -0.95, 4)),
    (0.42, "HIT: FIRE! the arm chops down, the weapon flies up behind", "linear", [-14, -46, 0, -0.56], [-10, -16, 0], (0, 0), RB, LF),
    (0.5, "the weight sinks after it", "out", [-17, -45, 0, -0.64], [-13, -16, 0], (-2, 0), RB, LF),
    (0.7, "holds the cut", None, [-15, -45, 0, -0.62], [-11, -16, 0], (0, 0), RB, LF),
    (0.8, "pushes back off the front foot", None, [-5, -26, 0, -0.26], [-4, -10, 0], (0, 0), dict(at=(0.5, 0.75), out=30), air(-0.4, -1.65, -0.6, 5)),
    (0.84, "the right foot comes back", "linear", [-2, -16, 0, -0.13], [-2, -6, 0], (0, 0), air(0.44, -1.6, 0.42, 18), L0),
    (0.9, "stands", None, [0, -5, 0, -0.03], [-1, -2, 0], (0, 0), R0, L0),
]
R = [
    dict(hand=(0.5, -1.25, -0.2), wand=(2, -55), staff=(80, -20), handS=(0.3, -1.1, -0.5)),
    dict(hand=(0.6, -1.0, 0.55), wand=(-18, -118), staff=(86, -110), handS=(0.85, -0.8, 0.05)),
    dict(hand=(0.6, -1.0, 0.6), wand=(-20, -122), staff=(86, -110), handS=(0.85, -0.8, 0.05)),
    dict(hand=(0.55, -1.15, 0.6), wand=(-30, -135), staff=(62, -115), handS=(0.8, -0.95, 0.15)),
    dict(hand=(0.9, -0.5, 0.75), wand=(5, -140), staff=(58, -120), handS=(0.85, -0.55, 0.2)),
    dict(hand=(0.85, 0.5, 0.75), wand=(42, -130), staff=(54, -120), handS=(0.85, -0.25, 0.2)),
    dict(hand=(0.8, 0.65, 0.72), wand=(50, -130), staff=(54, -120), handS=(0.85, -0.25, 0.2)),
    dict(hand=(0.8, 0.6, 0.74), wand=(47, -130), staff=(54, -120), handS=(0.85, -0.25, 0.2)),
    dict(hand=(0.8, -0.7, 0.4), wand=(15, -115), staff=(64, -120), handS=(0.7, -0.8, 0.0)),
    dict(hand=(0.6, -1.05, 0.05), wand=(12, -80), staff=(72, -80), handS=(0.55, -0.98, -0.2)),
    dict(hand=(0.3, -1.3, -0.35), wand=(8, -40), staff=(80, -30), handS=(0.3, -1.1, -0.45)),
]
L = [
    dict(hand=(-0.15, -0.9, -0.9)),
    dict(hand=(-0.05, 0.12, -1.45)),
    dict(hand=(-0.05, 0.12, -1.47)),
    dict(hand=(-0.1, 1.46, -0.15)),
    dict(hand=(-0.15, 0.8, -1.22)),
    dict(hand=(-0.47, -1.23, -0.78)),
    dict(hand=(-0.54, -1.19, -0.78)),
    dict(hand=(-0.5, -1.2, -0.8)),
    dict(hand=(-0.12, -0.8, -1.1)),
    dict(hand=(-0.12, -1.1, -0.8)),
    dict(hand=(-0.12, -1.35, -0.4)),
]
ARMS = {'W': {'r': [(23.7, -25.2, 15.5, 0.0, -22.4, -60.0), (30.5, -28.1, 38.6, 0.0, -60.0, -59.4), (29.7, -28.6, 38.8, 0.0, -60.0, -59.7), (19.1, -45.5, 28.1, 0.0, -60.0, -48.6), (68.8, -58.3, 18.6, 0.0, -60.0, -60.0), (116.2, -49.9, 33.1, 0.0, -60.0, -60.0), (121.9, -61.6, 30.2, 0.0, -60.0, -60.0), (117.8, -66.0, 24.0, 0.0, -60.0, -60.0), (22.9, -81.1, 3.5, 55.2, -60.0, -60.0), (-12.2, -60.4, 3.5, 81.3, -55.0, 0.2), (-8.7, -32.8, -0.8, 54.9, -37.2, 0.0)], 'l': [(-1.2, 16.8, -15.8, 67.6, 1.7, -0.1), (50.2, 2.8, -62.6, 36.3, 0.8, -0.4), (41.3, -4.2, -73.7, 30.9, 0.6, -0.4), (9.8, -33.6, -170.4, 32.0, 0.9, -1.1), (21.9, -7.2, -120.3, 33.4, 0.8, -0.7), (17.5, -0.0, -39.9, 4.2, -0.1, -0.2), (23.6, 11.6, -37.3, 12.2, 0.3, -0.2), (28.6, 18.1, -33.0, 9.0, 0.1, -0.2), (21.8, 16.9, -23.4, 54.6, 1.3, -0.2), (2.4, 10.5, -13.4, 54.5, 1.4, -0.1), (-12.4, 3.7, -6.1, 45.6, 1.2, -0.0)]}, 'S': {'r': [(-15.9, 35.7, 29.5, 69.2, -60.0, -34.3), (-43.8, 23.8, 75.8, 73.4, 8.5, -50.5), (-79.8, 22.5, 112.3, 72.5, 28.6, -12.7), (-120.1, -4.5, 154.4, 47.5, 57.7, 18.4), (-66.6, -41.4, 179.0, 79.1, 60.0, 10.9), (-0.3, -3.1, 92.2, 95.3, 60.0, -56.6), (-19.4, -15.1, 133.2, 87.5, 60.0, -10.4), (-24.0, -13.4, 131.4, 93.1, 60.0, -12.8), (-24.4, -4.9, 59.3, 86.1, -1.9, -60.0), (-13.7, -9.0, 34.0, 78.3, -60.0, -47.6), (-17.7, 13.7, 28.1, 72.9, -60.0, -33.1)], 'l': [(-1.2, 16.8, -15.8, 67.6, 1.7, -0.1), (50.2, 2.8, -62.6, 36.3, 0.8, -0.4), (41.3, -4.2, -73.7, 30.9, 0.6, -0.4), (9.8, -33.6, -170.4, 32.0, 0.9, -1.1), (21.9, -7.2, -120.3, 33.4, 0.8, -0.7), (17.5, -0.0, -39.9, 4.2, -0.1, -0.2), (23.6, 11.6, -37.3, 12.2, 0.3, -0.2), (28.6, 18.1, -33.0, 9.0, 0.1, -0.2), (21.8, 16.9, -23.4, 54.6, 1.3, -0.2), (2.4, 10.5, -13.4, 54.5, 1.4, -0.1), (-12.4, 3.7, -6.1, 45.6, 1.2, -0.0)]}}
KEYS = ciezar.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": ciezar.keys(ROWS, ARMS.get("S"))}]
