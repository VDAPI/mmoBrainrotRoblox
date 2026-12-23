import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import burza  # noqa: E402

HEADER = """Storm Armor v1b (animacje.stormArmor, R01): the storm bursts out. 0.09-0.14: curls up round the charge, the arms closed
over the chest, the staff across the body. 0.20: the legs shoot out. 0.28 (hit): off the ground, legs and arms thrown wide
into a star, the fists down and out where the arcs leap to them, the chest open. 0.37: hangs in the storm. 0.53: lands
heavy in a wide squat, fists low; 0.59: the knees take it. 0.70-0.77: rises, the feet step in.
Main keys = wand (FORWARD mount: prolongs the right arm); variant staff (UPRIGHT mount: upright beside the thrown arm).
`run`: on the move the arms and the waist play it alone.
Arms by burza.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.28, "run": True, "smooth": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
R, L = dict(at=(0.9, -0.2), out=42), dict(at=(-0.9, -0.38), out=40)
up = lambda x, y, z, k=None: dict(air=(x, y, z), out=10, **({"knee": k} if k else {}))
ROWS = [
    (0.04, "the knees give", None, [-3, 3, 0, -0.16], [-6, 4, 0], (-4, 0), R0, L0),
    (0.09, "coils: the arms close over the chest", None, [-8, 8, 0, -0.45], [-17, 10, 0], (-14, 0), R0, L0),
    (0.14, "deepest, curled round the charge", None, [-10, 10, 0, -0.6], [-25, 12, 0], (-28, 0), R0, L0),
    (0.20, "the legs shoot out", "linear", [-2, -4, 0, 0.12], [-4, -2, 0], (0, 0), up(0.46, -1.66, 0.1), up(-0.46, -1.64, 0.12)),
    (0.28, "HIT: off the ground, the chest bursts open, the fists thrown down and out", "linear", [2, -12, 0, 0.8], [15, -4, 0], (4, 0),
     up(1.0, -0.9, 0.12), up(-0.84, -0.62, 0.38)),
    (0.37, "hangs in the storm", "out", [3, -12, 0, 0.95], [18, -4, 0], (8, 0), up(1.05, -0.74, 0.1), up(-0.86, -0.4, 0.42)),
    (0.46, "falls", "in", [2, -12, 0, 0.35], [4, -2, 0], (2, 0), up(0.66, -1.5, 0.2), up(-0.66, -1.45, 0.05)),
    (0.53, "lands heavy on both feet", "linear", [-6, -10, 0, -0.5], [-10, 0, 0], (0, 0), R, L),
    (0.59, "the knees take it", "out", [-8, -8, 0, -0.66], [-13, 0, 0], (0, 0), R, L),
    (0.70, "rises, a foot steps in", None, [-2, -3, 0, -0.27], [-3, 0, 0], (0, 0), dict(at=(0.9, -0.2), out=42), up(-0.52, -1.68, -0.08)),
    (0.77, "stands", None, [0, 0, 0, -0.04], [-1, 0, 0], (0, 0), R0, L0),
]
RS = [dict(hand=(1.05, 0.05, -0.75), aim=(82, 30)), dict(hand=(0.6, 0.7, -0.85), aim=(70, 60), c=True), dict(hand=(0.4, 0.62, -0.9), aim=(64, 70), c=True), dict(hand=(1.4, 0.5, -0.7), aim=(76, -40)),
      dict(hand=(2.0, 1.1, 0.22), aim=(83, -88), elb=(1.42, 1.75, 0.15)), dict(hand=(2.08, 1.35, 0.27), aim=(80, -90), elb=(1.45, 1.95, 0.2)), dict(hand=(1.9, 0.75, 0.1), aim=(78, -85), elb=(1.4, 1.35, 0.05)),
      dict(hand=(1.7, -0.2, -0.3), aim=(66, -80)), dict(hand=(1.65, -0.4, -0.35), aim=(68, -78)), dict(hand=(1.55, 0.0, -0.4), aim=(80, -70)),
      dict(hand=(1.12, 0.02, -0.6), aim=(83, 0))]
RW = [dict(hand=(1.0, 0.0, -0.6), aim=(20, 10)), dict(hand=(0.5, 0.75, -0.85), aim=(50, 60), c=True), dict(hand=(0.25, 0.65, -0.9), aim=(50, 75), c=True), dict(hand=(1.4, 0.4, -0.8), aim=(10, 0)),
      dict(hand=(1.95, 1.08, 0.25), aim=(18, -78)), dict(hand=(2.05, 1.35, 0.3), aim=(24, -82)), dict(hand=(1.88, 0.7, 0.1), aim=(4, -65)),
      dict(hand=(1.7, -0.3, -0.3), aim=(-25, -45)), dict(hand=(1.65, -0.5, -0.35), aim=(-20, -40)), dict(hand=(1.35, -0.2, -0.45), aim=(-5, -20)),
      dict(hand=(1.08, -0.08, -0.4), aim=(8, -8))]
LS = [dict(hand=(-1.0, 0.1, -0.55)), dict(hand=(-0.05, 1.05, -0.8), c=True), dict(hand=(0.3, 1.15, -0.75), c=True), dict(hand=(-1.3, 0.5, -0.9)), dict(hand=(-1.98, 1.1, 0.25)),
      dict(hand=(-2.08, 1.38, 0.3)), dict(hand=(-1.85, 0.7, 0.1)), dict(hand=(-1.7, -0.3, -0.3)), dict(hand=(-1.65, -0.5, -0.35)),
      dict(hand=(-1.3, -0.2, -0.35)), dict(hand=(-1.03, -0.1, -0.12))]
LW = LS
ARMS = {'W': {'r': [(-19.8, -0.6, 5.0, 72.5, -23.7, 4.4), (2.6, 39.8, 16.4, 90.4, -40.0, -1.0), (17.2, 56.4, 20.0, 64.5, -28.7, -2.6), (22.2, 8.7, 20.4, 38.7, -45.6, 3.3), (36.7, -50.4, 16.1, 10.8, -38.1, -0.1), (45.4, -48.9, 19.6, 4.7, -36.5, -0.6), (44.3, -35.6, 21.5, 0.6, -46.6, -2.1), (41.2, -15.3, 20.4, 4.7, -59.6, 3.3), (26.8, -21.7, 16.2, 30.7, -59.7, 0.6), (13.1, -14.9, 9.2, 31.5, -44.8, -1.6), (4.4, -7.9, 3.6, 24.7, -20.5, -4.6)], 'l': [(-17.4, -24.9, -17.9, 72.5, 2.4, 0.4), (17.8, -74.0, -38.6, 74.3, -0.3, -0.1), (28.6, -107.9, -58.8, 46.3, -1.1, -0.2), (-30.2, -24.0, -52.6, 70.3, -0.3, -0.1), (-74.2, -3.0, -38.6, 37.3, -0.3, -0.1), (-86.7, -4.6, -44.3, 39.2, 0.4, 0.1), (-70.5, -2.2, -42.5, 49.7, -0.0, 0.3), (-41.5, -4.2, -40.5, 49.7, 1.0, 0.3), (-31.9, 0.1, -38.2, 50.5, 1.0, -0.4), (-23.2, 0.3, -18.7, 54.3, 0.7, -0.2), (-20.2, -4.0, -3.6, 39.3, -0.3, -0.1)]}, 'S': {'r': [(-61.6, 107.5, 37.1, 57.1, 6.7, -18.2), (-115.3, 179.9, 33.3, 80.3, 47.5, 3.5), (-73.7, 92.5, 113.0, 57.4, 59.4, -31.4), (-81.6, 84.2, 64.7, 55.7, 39.2, -3.8), (-56.8, 90.0, 15.2, 13.6, 54.2, -24.8), (-62.8, 94.0, 11.2, 17.6, 59.2, -24.8), (-62.4, 100.2, 10.2, 17.0, 59.5, -10.1), (-69.6, 112.2, 10.4, 31.2, 54.9, 14.1), (-95.3, 137.9, -15.7, 74.3, 31.5, 19.5), (-71.6, 80.2, 36.7, 56.7, 26.2, -5.8), (-42.6, 87.9, 35.2, 51.6, -1.0, -30.4)], 'l': [(-17.4, -24.9, -17.9, 72.5, 2.4, 0.4), (17.8, -74.0, -38.6, 74.3, -0.3, -0.1), (28.6, -107.9, -58.8, 46.3, -1.1, -0.2), (-30.2, -24.0, -52.6, 70.3, -0.3, -0.1), (-74.2, -3.0, -38.6, 37.3, -0.3, -0.1), (-86.7, -4.6, -44.3, 39.2, 0.4, 0.1), (-70.5, -2.2, -42.5, 49.7, -0.0, 0.3), (-41.5, -4.2, -40.5, 49.7, 1.0, 0.3), (-31.9, 0.1, -38.2, 50.5, 1.0, -0.4), (-23.2, 0.3, -18.7, 54.3, 0.7, -0.2), (-20.2, -4.0, -3.6, 39.3, -0.3, -0.1)]}}
KEYS = burza.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": burza.keys(ROWS, ARMS.get("S"))}]
