import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../tempest"))
import nawalnica  # noqa: E402

HEADER = """Thunderstorm v1a (animacje.firewall, R01): stirring the cloud. 0.13-0.29: the head of the weapon goes round once above the
mage, right - behind - left, the hips the other way. 0.36: tall for a moment, the left foot reaches out. 0.42 (hit): drops onto
the back leg, the weapon stops high beside the head, pointing up at the cloud over the target, the left hand up at it too.
0.50: the kick of the first bolt goes through the arms into the knees. 0.64: leans back in and pushes the cloud on. 0.71-0.87:
the feet come home one by one.
Main keys = wand (FORWARD mount: prolongs the arm); variant staff (UPRIGHT mount: its head circles opposite to the hand).
Arms by tempest/nawalnica.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.42, "smooth": True, "run": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
RB = dict(at=(0.74, 0.62), out=34)
LF = dict(at=(-0.5, -1.05), out=8)
air = lambda x, y, z, o=14: dict(air=(x, y, z), out=o)

ROWS = [
    (0.03, "softens", None, [-1, -1, 0, -0.04], [-1, -2, 0], (3, 0), air(0.42, -1.75, 0.08), L0),
    (0.06, "the knees give", None, [-2, -3, 0, -0.12], [-3, -4, 0], (8, 0), air(0.52, -1.62, 0.26), L0),
    (0.13, "the tip leans out to the right, the hips to the left", None, [-3, -4, 5, -0.34], [-6, -8, 4], (24, -4), RB, L0),
    (0.21, "round behind, the hips forward", None, [5, -4, 0, -0.28], [10, -6, 0], (34, 0), RB, L0),
    (0.29, "round on the left, the hips to the right", None, [2, -8, -6, -0.24], [4, -12, -6], (36, 4), RB, air(-0.42, -1.66, -0.3)),
    (0.36, "tall for a moment: the hand falls behind, the left foot reaches out", None, [2, -13, -3, -0.17], [3, -17, -4], (32, 2), RB, air(-0.5, -1.5, -0.8)),
    (0.42, "HIT: the head of the weapon stops at the cloud, the weight on the back leg", "in", [4, -18, -3, -0.5], [9, -22, -4], (20, 0), RB, LF),
    (0.5, "the kick of the bolt goes through the arms into the knees", "out", [6, -20, -5, -0.62], [13, -26, -6], (24, 0), RB, LF),
    (0.64, "leans back in and pushes the cloud on over the target", None, [1, -12, -2, -0.42], [3, -14, -2], (22, 0), RB, LF),
    (0.71, "the left foot comes back", None, [0, -8, -1, -0.28], [1, -9, -1], (14, 0), RB, air(-0.44, -1.58, -0.5)),
    (0.79, "then the right one", None, [-1, -3, 0, -0.14], [-2, -3, 0], (5, 0), air(0.58, -1.62, 0.34), L0),
    (0.87, "stands", None, [0, 0, 0, -0.03], [-1, 0, 0], (0, 0), R0, L0),
]
R = [
    dict(hand=(0.1, -1.35, -0.45), wand=(16, -10), staff=(83, -20), handS=(0.12, -1.15, -0.6)),
    dict(hand=(0.2, -1.15, -0.65), wand=(20, -25), staff=(77, -45), handS=(0.2, -0.85, -0.85)),
    dict(hand=(0.6, 0.0, -1.0), wand=(48, -80), staff=(58, -85), handS=(-0.05, -0.1, -1.05)),
    dict(hand=(0.45, 0.85, -0.7), wand=(58, -165), staff=(55, -170), handS=(0.35, 0.4, -0.95)),
    dict(hand=(0.88, 1.05, -0.1), wand=(56, 95), staff=(54, 95), handS=(1.1, 0.5, -0.08)),
    dict(hand=(0.9, 0.95, 0.3), wand=(56, 62), staff=(52, 62), handS=(1.0, 0.5, 0.42)),
    dict(hand=(0.6, 0.85, 0.65), wand=(46, 0), staff=(48, 2), handS=(0.4, 0.45, 0.85)),
    dict(hand=(0.6, 0.8, 0.75), wand=(66, 5), staff=(63, 5), handS=(0.45, 0.3, 0.75)),
    dict(hand=(0.7, 0.75, 0.3), wand=(40, 0), staff=(46, 2), handS=(0.55, 0.4, 0.75)),
    dict(hand=(0.8, 0.3, -0.25), wand=(44, 0), staff=(56, 4), handS=(0.75, 0.05, 0.3)),
    dict(hand=(0.6, -0.6, -0.6), wand=(28, -5), staff=(72, 2), handS=(0.65, -0.6, -0.35)),
    dict(hand=(0.22, -1.25, -0.6), wand=(14, -6), staff=(82, 0), handS=(0.3, -1.1, -0.5)),
]
L = [
    dict(hand=(-0.15, -1.42, -0.15)),
    dict(hand=(-0.4, -1.3, -0.3)),
    dict(hand=(-0.9, -0.75, -0.6)),
    dict(hand=(-1.2, -0.2, -0.4)),
    dict(hand=(-1.15, 0.05, -0.6)),
    dict(hand=(-0.8, 0.3, -1.0)),
    dict(hand=(-0.55, 0.75, -1.1)),
    dict(hand=(-0.53, 1.07, -0.77)),
    dict(hand=(-0.6, 0.7, -1.15)),
    dict(hand=(-0.7, 0.0, -1.15)),
    dict(hand=(-0.5, -1.0, -0.6)),
    dict(hand=(-0.12, -1.45, -0.08)),
]
ARMS = {'W': {'r': [(-4.9, -7.1, 0.1, 45.8, -22.9, -0.0), (1.2, -16.2, -5.8, 63.1, -39.3, -0.1), (33.3, -57.6, -58.3, 81.0, -60.0, -6.9), (72.0, -61.8, -55.0, 83.2, -60.0, 0.3), (122.0, -81.7, -19.7, 55.2, -42.6, -0.5), (111.0, -107.0, -25.5, 61.6, -40.0, -1.3), (59.1, 0.9, 119.9, 80.4, -43.0, 1.3), (60.6, 22.6, 127.8, 75.4, -55.0, 1.4), (57.4, -25.1, 99.5, 100.0, -58.5, 1.0), (31.3, -38.0, 59.5, 111.4, -60.0, -2.0), (-4.1, -20.5, 28.9, 101.6, -60.0, -6.8), (1.3, -7.4, 5.8, 49.7, -35.9, -0.0)], 'l': [(-18.5, 3.0, -6.2, 40.7, 1.1, -0.0), (-14.2, 11.5, -17.1, 49.5, 1.3, -0.1), (17.1, 36.5, -36.0, 62.5, 1.6, -0.3), (22.9, 53.3, -44.0, 67.7, 1.7, -0.4), (27.8, 53.5, -39.7, 65.3, 1.6, -0.4), (48.4, 41.6, -35.7, 62.8, 1.5, -0.3), (81.6, 29.2, -35.4, 40.1, 0.8, -0.2), (93.9, 35.2, -32.7, 44.4, 0.9, -0.2), (92.7, 27.0, -25.5, 31.7, 0.6, -0.2), (47.7, 29.2, -23.8, 58.0, 1.4, -0.2), (-9.2, 21.3, -19.4, 69.4, 1.8, -0.2), (-18.8, 2.0, -4.5, 35.6, 1.0, -0.0)]}, 'S': {'r': [(-4.1, 22.4, 21.2, 60.8, -60.0, -24.7), (-16.2, 47.3, 60.2, 66.9, -23.2, -60.0), (3.0, 55.3, 102.8, 76.0, 60.0, -43.4), (-15.0, 25.9, 129.1, 70.6, 60.0, -37.1), (-10.3, -29.3, 155.0, 54.7, 60.0, -45.7), (-15.2, -61.4, 164.8, 55.6, 60.0, -29.3), (2.7, -103.2, 180.0, 76.1, 56.1, -29.2), (7.1, -88.9, 180.0, 88.5, 60.0, -31.3), (-3.5, -110.7, 180.0, 80.5, 54.2, -28.5), (-7.9, -74.1, 154.0, 105.5, 50.3, -60.0), (-39.0, -17.1, 93.2, 102.7, -23.8, -60.0), (-15.7, 11.7, 29.2, 70.4, -60.0, -30.1)], 'l': [(-18.5, 3.0, -6.2, 40.7, 1.1, -0.0), (-14.2, 11.5, -17.1, 49.5, 1.3, -0.1), (17.1, 36.5, -36.0, 62.5, 1.6, -0.3), (22.9, 53.3, -44.0, 67.7, 1.7, -0.4), (27.8, 53.5, -39.7, 65.3, 1.6, -0.4), (48.4, 41.6, -35.7, 62.8, 1.5, -0.3), (81.6, 29.2, -35.4, 40.1, 0.8, -0.2), (93.9, 35.2, -32.7, 44.4, 0.9, -0.2), (92.7, 27.0, -25.5, 31.7, 0.6, -0.2), (47.7, 29.2, -23.8, 58.0, 1.4, -0.2), (-9.2, 21.3, -19.4, 69.4, 1.8, -0.2), (-18.8, 2.0, -4.5, 35.6, 1.0, -0.0)]}}
KEYS = nawalnica.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": nawalnica.keys(ROWS, ARMS.get("S"))}]
