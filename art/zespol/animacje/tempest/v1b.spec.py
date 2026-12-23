import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nawalnica  # noqa: E402

HEADER = """Tempest v1b (animacje.tempest, R01): the thunder stamp. 0.17: gathers the storm low on the left. 0.26-0.35: the weight
goes onto the right leg, the left leg swings up level with the hips, both arms at the sky. 0.43: hangs there on one leg.
0.55 (hit): the whole weight comes down in one stamp: a very wide low squat, the left hand driven at the ground, the weapon
high on the other side. 0.62-0.72: braced under the falling bolts. 0.84-0.94: heaves up, the left hand drags the storm along.
Main keys = wand (FORWARD mount: prolongs the raised arm); variant staff (UPRIGHT mount: a tall pole beside the body).
Arms by nawalnica.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.55, "lock": True, "smooth": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
RL, LL = dict(at=(0.5, 0.05), out=40), dict(at=(-1.78, -0.15), out=50)
air = lambda x, y, z, k=None, o=14: dict(air=(x, y, z), out=o, **({"knee": k} if k else {}))
ROWS = [
    (0.04, "softens", None, [-2, 2, 0, -0.05], [-4, 3, 0], (0, 0), R0, L0),
    (0.08, "the knees give", None, [-4, 4, 1, -0.22], [-10, 6, 0], (0, 0), R0, L0),
    (0.17, "gathers it low on the left", None, [-10, 10, 6, -0.62], [-24, 14, 4], (4, 0), RL, L0),
    (0.26, "the weight goes onto the right leg, everything rises", None, [0, 0, -8, -0.12], [2, 0, -4], (14, 0), RL, air(-0.85, -1.5, -0.1)),
    (0.35, "the left leg swings up and out, the arms at the sky", "out", [4, -4, -20, 0.0], [10, -4, -8], (16, 0), RL, air(-1.95, -0.5, -0.2, None, 40)),
    (0.43, "hangs on one leg", "out", [5, -4, -25, 0.0], [13, -4, -10], (10, 0), RL, air(-1.98, -0.05, -0.2, None, 40)),
    (0.497, "the whole weight tips over", "in", [-4, -2, -4, -0.2], [-6, -4, 0], (0, 0), RL, air(-1.85, -1.05, -0.2, None, 44)),
    (0.55, "HIT: the stamp, the left hand drives the storm into the ground", "linear", [-12, -8, 13, -0.74], [-24, -14, 8], (0, 0), RL, LL),
    (0.62, "the ground takes it", "out", [-13, -8, 14, -0.78], [-27, -16, 9], (0, 0), RL, LL),
    (0.72, "braced under the falling bolts", None, [-12, -7, 12, -0.76], [-23, -12, 8], (4, 0), RL, LL),
    (0.84, "heaves up, the left hand drags the storm along", None, [-3, 0, 2, -0.42], [0, 6, 0], (8, 0), RL, LL),
    (0.94, "opens the chest under it, the left foot comes home", None, [2, 2, -4, -0.12], [8, 6, 0], (8, 0), RL, air(-0.85, -1.66, -0.12)),
    (1.05, "stands", None, [0, 0, 0, -0.05], [-1, 0, 0], (0, 0), R0, L0),
]
R = [
    dict(hand=(0.2, -1.35, -0.5), wand=(5, 0), staff=(78, 10), handS=(0.25, -1.2, -0.55)),
    dict(hand=(0.2, -1.25, -0.6), wand=(0, 10), staff=(72, 20), handS=(0.3, -1.1, -0.6)),
    dict(hand=(0.1, -1.0, -0.95), wand=(-20, 30), staff=(48, -60), handS=(0.5, -0.95, -0.5)),
    dict(hand=(1.0, -0.3, -0.95), wand=(35, -40), staff=(70, -80), handS=(0.9, -0.55, -0.55)),
    dict(hand=(1.0, 0.95, -0.4), wand=(68, -80), staff=(64, -86), handS=(0.95, -0.45, -0.45)),
    dict(hand=(1.0, 1.05, -0.2), wand=(62, -90), staff=(56, -88), handS=(0.9, -0.4, -0.45)),
    dict(hand=(1.2, 0.7, -0.3), wand=(66, -85), staff=(60, -75), handS=(1.0, -0.4, -0.4)),
    dict(hand=(1.3, 0.55, 0.3), wand=(62, -80), staff=(56, -50), handS=(1.05, -0.4, -0.2)),
    dict(hand=(1.3, 0.5, 0.35), wand=(58, -80), staff=(52, -50), handS=(1.05, -0.4, -0.2)),
    dict(hand=(1.3, 0.5, 0.3), wand=(62, -80), staff=(56, -50), handS=(1.05, -0.4, -0.2)),
    dict(hand=(1.2, 0.1, -0.7), wand=(60, -40), staff=(72, -60), handS=(1.0, -0.5, -0.5)),
    dict(hand=(0.9, -0.5, -0.9), wand=(35, -15), staff=(82, -70), handS=(0.9, -0.7, -0.5)),
    dict(hand=(0.16, -1.38, -0.5), wand=(8, -6), staff=(83, 0)),
]
L = [
    dict(hand=(-0.2, -1.43, -0.2)),
    dict(hand=(-0.3, -1.35, -0.3)),
    dict(hand=(-0.3, -1.25, -0.7)),
    dict(hand=(-0.9, -0.3, -1.05)),
    dict(hand=(-0.75, 1.2, -0.35)),
    dict(hand=(-0.6, 1.35, -0.1)),
    dict(hand=(-1.1, 0.2, -0.95)),
    dict(hand=(-0.95, -1.15, -0.3)),
    dict(hand=(-0.93, -1.2, -0.2)),
    dict(hand=(-0.95, -1.15, -0.25)),
    dict(hand=(-0.9, -0.3, -1.05)),
    dict(hand=(-1.05, 0.6, -0.75)),
    dict(hand=(-0.1, -1.46, -0.1)),
]
ARMS = {'W': {'r': [(8.0, -5.4, 7.3, 36.7, -33.7, -0.0), (15.2, 0.2, 12.6, 46.9, -47.9, 0.0), (55.6, 39.3, 47.1, 14.1, -60.0, 38.0), (89.4, -41.6, -4.7, 0.0, -48.7, 54.0), (148.9, -54.4, -21.2, 0.0, -60.0, 31.0), (153.3, -54.2, -23.7, 0.0, -60.0, 53.5), (138.2, -45.2, 20.3, 0.0, -60.0, 22.0), (112.6, -22.4, 66.3, 0.0, -54.8, 5.8), (109.4, -13.1, 76.0, 0.0, -55.7, -0.9), (107.1, -25.9, 67.9, 0.0, -53.4, -13.2), (72.9, -40.3, 26.9, 44.3, -57.0, -0.0), (28.1, -17.1, 39.9, 52.6, -54.5, 0.2), (6.3, -6.2, 3.7, 30.4, -27.6, -0.0)], 'l': [(-8.2, 3.0, -6.4, 35.5, 1.0, -0.0), (-0.3, 5.0, -8.7, 45.2, 1.2, -0.0), (44.6, 1.0, -2.4, 34.2, 0.8, -0.0), (36.7, 19.6, -19.4, 45.5, 1.1, -0.1), (91.7, 35.4, -34.2, 36.0, 0.7, -0.2), (100.9, 40.7, -32.4, 29.8, 0.5, -0.2), (76.7, 24.4, -34.1, 33.5, 0.7, -0.2), (53.2, 33.7, -35.6, 13.1, 0.1, -0.3), (49.5, 21.7, -46.3, 6.4, -0.3, -0.3), (35.8, 15.8, -50.7, 17.8, 0.4, -0.3), (30.5, -14.0, -57.4, 45.3, 1.1, -0.3), (45.0, -19.9, -82.4, 43.8, 0.9, -0.5), (-16.4, 1.5, -3.6, 33.1, 0.9, -0.0)]}, 'S': {'r': [(1.8, 10.9, 23.6, 51.7, -60.0, -23.3), (-2.3, 23.3, 43.5, 57.6, -60.0, -42.4), (-2.2, 10.8, 58.3, 53.6, 60.0, -56.1), (-36.3, -3.2, 101.1, 55.0, 60.0, -54.4), (-39.3, -28.9, 134.5, 71.4, 60.0, -49.8), (-38.3, -40.6, 150.5, 80.0, 60.0, -41.3), (-48.4, -37.0, 144.1, 80.4, 60.0, -12.6), (-48.3, -4.9, 120.9, 77.6, 60.0, -10.6), (-41.7, 0.8, 113.2, 79.7, 60.0, -17.3), (-35.3, -1.3, 101.6, 79.1, 60.0, -31.4), (-32.0, -6.0, 88.7, 56.6, 60.0, -59.8), (-14.6, -12.0, 64.0, 53.4, -44.7, -60.0), (15.7, -8.7, 3.0, 18.5, -40.2, -1.8)], 'l': [(-8.2, 3.0, -6.4, 35.5, 1.0, -0.0), (-0.3, 5.0, -8.7, 45.2, 1.2, -0.0), (44.6, 1.0, -2.4, 34.2, 0.8, -0.0), (36.7, 19.6, -19.4, 45.5, 1.1, -0.1), (91.7, 35.4, -34.2, 36.0, 0.7, -0.2), (100.9, 40.7, -32.4, 29.8, 0.5, -0.2), (76.7, 24.4, -34.1, 33.5, 0.7, -0.2), (53.2, 33.7, -35.6, 13.1, 0.1, -0.3), (49.5, 21.7, -46.3, 6.4, -0.3, -0.3), (35.8, 15.8, -50.7, 17.8, 0.4, -0.3), (30.5, -14.0, -57.4, 45.3, 1.1, -0.3), (45.0, -19.9, -82.4, 43.8, 0.9, -0.5), (-16.4, 1.5, -3.6, 33.1, 0.9, -0.0)]}}
KEYS = nawalnica.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": nawalnica.keys(ROWS, ARMS.get("S"))}]
