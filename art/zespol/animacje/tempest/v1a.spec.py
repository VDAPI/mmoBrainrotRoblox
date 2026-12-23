import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nawalnica  # noqa: E402

HEADER = """Tempest v1a (animacje.tempest, R01): hung on the lightning. 0.16: sinks, the left hand low, the eyes on the sky. 0.24-0.31:
springs, the left hand closes on a bolt above. 0.45: drawn up by it, the body limp and curled, the legs trailing. 0.55 (hit):
the line snaps taut 1.6 studs up, one slant from the left hand to the feet, the weapon thrown at the target. 0.64: hangs in
the current. 0.71-0.78: tears it down out of the sky, both feet stamp into a low lunge, the left fist at the hip, the weapon
strikes at the target again. 0.97-1.05: rises, the feet come home.
Main keys = wand (FORWARD mount: prolongs the arm); variant staff (UPRIGHT mount: upright on the way, its head at the target).
Arms by nawalnica.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.55, "lock": True, "smooth": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
RC, LC = dict(at=(0.62, 0.1), out=26), dict(at=(-0.5, -0.05), out=22)
RL, LL = RC, dict(at=(-0.86, -1.0), out=16)
air = lambda x, y, z, k=None, o=14: dict(air=(x, y, z), out=o, **({"knee": k} if k else {}))


def hang(side, lift, roll, apart=0.24, long=1.9, back=0.0):
    """A foot below a body that hangs `lift` studs up, tipped by `roll` degrees: in the body's own line, `back` behind it."""
    r, x = math.radians(roll), apart if side == "r" else -apart
    return dict(air=(x * math.cos(r) + long * math.sin(r), lift + x * math.sin(r) - long * math.cos(r), back), out=8)


ROWS = [
    (0.035, "softens", None, [-1, -2, 0, -0.03], [-3, -3, 0], (4, 0), air(0.42, -1.84, 0.03), L0),
    (0.07, "the knees give, the right foot steps out", None, [-2, -4, 0, -0.13], [-6, -6, 0], (4, 0), air(0.54, -1.7, 0.08), L0),
    (0.16, "sinks, the eyes already on the sky, the left hand low", None, [-9, -10, -4, -0.66], [-22, -14, 0], (16, 0), RC, LC),
    (0.24, "springs after the bolt", "in", [0, 0, 2, -0.02], [2, 2, 2], (28, 10), RC, LC),
    (0.31, "the left hand closes on it, the feet leave the ground", "linear", [2, 4, 9, 0.42], [8, 6, 5], (30, 14), hang("r", 0.42, 9, 0.3, 1.8, 0.1), hang("l", 0.42, 9, 0.3, 1.75, 0.2)),
    (0.45, "drawn up by it, the legs trail", "out", [-8, 6, 16, 0.95], [-14, 8, 4], (24, 14), hang("r", 0.95, 20, 0.3, 1.3, 0.75), hang("l", 0.95, 16, 0.26, 1.0, 0.7)),
    (0.55, "HIT: the line snaps taut, sky - hand - body, the weapon sends it at the target", "in", [7, -2, 24, 1.6], [16, -6, 8], (4, 0), hang("r", 1.6, 30, 0.28, 1.91, 0.15), hang("l", 1.6, 18, 0.3, 1.88, 0.35)),
    (0.64, "hangs in the current", "out", [9, -3, 26, 1.68], [19, -8, 9], (4, 0), hang("r", 1.68, 33, 0.28, 1.9, 0.08), hang("l", 1.68, 18, 0.32, 1.84, 0.4)),
    (0.71, "tears it down out of the sky", "in", [-3, 2, 6, 0.75], [-4, 2, 0], (-6, 0), hang("r", 0.75, 8, 0.45, 1.7, 0.35), air(-0.72, -0.85, -0.7)),
    (0.78, "both feet stamp, the fist at the hip, the weapon strikes", "linear", [-9, -4, 0, -0.58], [-16, 14, 0], (0, 0), RL, LL),
    (0.86, "the weight sinks in", "out", [-10, -4, 0, -0.68], [-19, 16, 0], (0, 0), RL, LL),
    (0.97, "rises, the left foot comes back", None, [-3, -2, 0, -0.3], [-6, 5, 0], (0, 0), RC, air(-0.55, -1.72, -0.4)),
    (1.05, "stands", None, [0, 0, 0, -0.05], [-1, 0, 0], (0, 0), air(0.42, -1.86, 0.02), L0),
]
R = [
    dict(hand=(0.25, -1.38, -0.42), wand=(8, -15), staff=(78, -30), handS=(0.35, -1.2, -0.5)),
    dict(hand=(0.4, -1.3, -0.45), wand=(5, -25), staff=(72, -50), handS=(0.5, -1.1, -0.5)),
    dict(hand=(1.0, -1.0, -0.1), wand=(-20, -70), staff=(52, -80), handS=(0.65, -0.8, -0.45)),
    dict(hand=(1.1, -0.9, -0.2), wand=(5, -60), staff=(66, -80), handS=(0.85, -0.8, -0.4)),
    dict(hand=(1.15, -0.85, -0.2), wand=(0, -60), staff=(66, -75), handS=(1.0, -0.75, -0.35)),
    dict(hand=(1.15, -0.8, 0.3), wand=(10, -80), staff=(58, -80), handS=(0.95, -0.75, -0.25)),
    dict(hand=(1.05, 0.2, -0.95), wand=(8, -12), staff=(42, -18), handS=(1.05, -0.35, -0.45)),
    dict(hand=(1.05, 0.3, -0.95), wand=(14, -12), staff=(46, -18), handS=(1.05, -0.3, -0.45)),
    dict(hand=(1.0, 0.65, -0.75), wand=(62, -10), staff=(68, -10), handS=(1.0, -0.3, -0.45)),
    dict(hand=(1.3, -0.35, -0.7), wand=(8, -10), staff=(36, -8), handS=(1.0, -0.6, -0.45)),
    dict(hand=(1.3, -0.5, -0.6), wand=(2, -10), staff=(30, -8), handS=(1.0, -0.7, -0.35)),
    dict(hand=(0.4, -1.0, -0.8), wand=(12, 0), staff=(58, 0), handS=(0.6, -0.95, -0.6)),
    dict(hand=(0.16, -1.38, -0.5), wand=(8, -6), staff=(83, 0)),
]
L = [
    dict(hand=(-0.25, -1.42, -0.25)),
    dict(hand=(-0.4, -1.3, -0.4)),
    dict(hand=(-0.35, -1.35, -0.45)),
    dict(hand=(-0.5, 0.5, -1.2)),
    dict(hand=(-0.55, 1.25, -0.5)),
    dict(hand=(-0.55, 0.95, -0.55)),
    dict(hand=(-1.12, 1.04, 0.0)),
    dict(hand=(-1.12, 1.04, 0.1)),
    dict(hand=(-0.75, 0.85, -0.85)),
    dict(hand=(-1.0, -0.9, -0.1)),
    dict(hand=(-1.0, -0.9, 0.25)),
    dict(hand=(-0.55, -1.25, 0.05)),
    dict(hand=(-0.1, -1.46, -0.1)),
]
ARMS = {'W': {'r': [(4.7, -10.7, 4.1, 34.9, -27.7, -0.0), (11.6, -15.4, 4.6, 41.1, -39.9, -0.0), (69.8, -28.8, 15.1, 0.0, -60.0, -9.6), (46.1, -39.8, 29.8, 0.0, -49.6, 0.4), (34.4, -43.2, 31.8, 0.0, -56.9, 6.0), (35.7, -88.1, 7.9, 0.0, -46.8, -12.3), (18.2, 48.6, 54.8, 0.0, -60.0, 24.1), (21.6, 48.9, 53.3, 0.0, -60.0, 19.4), (74.8, 31.3, 98.5, 44.0, -60.0, 5.8), (43.6, 17.7, 84.8, 10.8, -44.3, 2.8), (43.1, 18.0, 82.5, 0.0, -36.6, 0.3), (18.3, -4.0, 18.2, 58.2, -55.3, 0.1), (6.3, -6.2, 3.7, 30.4, -27.6, -0.0)], 'l': [(-8.5, 4.3, -10.0, 34.0, 0.9, -0.1), (-5.0, 10.5, -16.8, 44.7, 1.2, -0.1), (22.6, 11.2, -11.2, 33.8, 0.8, -0.1), (78.1, 8.8, -10.7, 49.8, 1.1, -0.1), (122.9, 5.3, -2.8, 36.9, 0.7, -0.0), (121.0, 2.5, -1.3, 75.2, 1.6, -0.0), (151.6, 22.2, -8.3, 11.4, -0.4, -0.1), (155.2, 17.9, -6.2, 9.7, -0.5, -0.1), (107.6, 19.0, -13.9, 45.2, 0.9, -0.1), (11.6, 26.2, -30.6, 57.3, 1.5, -0.2), (-0.6, 23.1, -40.9, 53.8, 1.4, -0.3), (-22.6, 18.1, -24.0, 54.2, 1.4, -0.2), (-16.4, 1.5, -3.6, 33.1, 0.9, -0.0)]}, 'S': {'r': [(2.8, 4.9, 20.8, 50.0, -60.0, -26.1), (-69.8, 96.8, 41.4, 49.0, 37.9, -8.5), (-112.1, 79.2, 77.9, 31.8, 60.0, 51.3), (-78.7, 61.3, 44.8, 48.7, 60.0, -4.6), (-63.3, 49.7, 31.9, 41.2, 60.0, -27.4), (-66.9, 54.7, 42.5, 55.7, 60.0, 13.9), (-122.4, 10.8, 136.3, 72.5, 60.0, -2.9), (-111.0, -11.1, 144.4, 78.3, 60.0, -23.1), (-54.5, -29.7, 131.9, 67.9, 60.0, -34.6), (-54.3, -13.3, 111.8, 62.1, 60.0, -53.1), (-52.2, 6.8, 88.0, 48.1, 60.0, -60.0), (-7.7, 28.0, 53.7, 39.0, -60.0, -60.0), (15.7, -8.7, 3.0, 18.5, -40.2, -1.8)], 'l': [(-8.5, 4.3, -10.0, 34.0, 0.9, -0.1), (-5.0, 10.5, -16.8, 44.7, 1.2, -0.1), (22.6, 11.2, -11.2, 33.8, 0.8, -0.1), (78.1, 8.8, -10.7, 49.8, 1.1, -0.1), (122.9, 5.3, -2.8, 36.9, 0.7, -0.0), (121.0, 2.5, -1.3, 75.2, 1.6, -0.0), (151.6, 22.2, -8.3, 11.4, -0.4, -0.1), (155.2, 17.9, -6.2, 9.7, -0.5, -0.1), (107.6, 19.0, -13.9, 45.2, 0.9, -0.1), (11.6, 26.2, -30.6, 57.3, 1.5, -0.2), (-0.6, 23.1, -40.9, 53.8, 1.4, -0.3), (-22.6, 18.1, -24.0, 54.2, 1.4, -0.2), (-16.4, 1.5, -3.6, 33.1, 0.9, -0.0)]}}
KEYS = nawalnica.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": nawalnica.keys(ROWS, ARMS.get("S"))}]
