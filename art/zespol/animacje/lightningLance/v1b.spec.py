import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lanca import L0, R0, air, keys, on, spots  # noqa: E402

HEADER = """Lightning Lance v1b (animacje.lightningLance, R01): earthed. 0.10: rises, the left palm up in front. 0.17: drops, the
right leg shoots out to the side. 0.215: the left palm slams on the ground and takes the current out of it. 0.26 (hit): the current runs up
the left arm, across the shoulders and out of the right one: the weapon shoots out level at the target, from a low tripod.
0.31: the current kicks the hips and the weapon up, sinks back by 0.42. 0.52-0.66: pushes off the hand, the feet come home one by one.
Main keys = wand (FORWARD mount: prolongs the arm); variant staff (UPRIGHT mount: level over the right shoulder, clear of the ribs).
`run`: on the move the arms and the waist play it alone.
Arms by lanca.py (tempest/nawalnica.py), then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.26, "hit": 0.26, "smooth": True, "run": True}
RF, LF = on(1.7, 0.3, 50), on(-0.6, -0.7, 20)
ROWS = [
    (0.045, "the knees give", None, [-2, -2, 0, -0.1], [-3, -4, 0], (0, 0), R0, L0),
    (0.1, "rises, the palm up in front", "out", [4, -8, 2, 0.04], [8, -14, 0], (0, 0), air(0.55, -1.6, -0.1), air(-0.38, -1.78, -0.12)),
    (0.165, "drops, the right leg shoots out to the side", "in", [-6, -8, 5, -0.38], [-12, -10, 8], (0, 0), air(1.2, -1.6, 0.15, None, 40), air(-0.5, -1.64, -0.5, None, 16)),
    (0.215, "the palm slams on the ground", "linear", [-24, -2, 8, -0.85], [-34, 0, 40], (0, 0), RF, LF),
    (0.26, "HIT: ground - palm - shoulders - weapon", "linear", [-24, 2, 8, -0.86], [-34, 7, 43], (0, 0), RF, LF),
    (0.31, "the current kicks", "out", [-25, 3, 9, -0.79], [-34, 9, 47], (0, 0), RF, LF),
    (0.42, "held", None, [-24, 2, 8, -0.86], [-34, 7, 43], (0, 0), RF, LF),
    (0.51, "pushes off the hand", None, [-9, 1, 4, -0.45], [-16, 3, 10], (0, 0), air(1.1, -1.42, 0.15, None, 36), LF),
    (0.59, "the right foot is home, the left one steps back", None, [-3, 0, 0, -0.16], [-5, 0, 0], (0, 0), R0, air(-0.4, -1.68, -0.28)),
    (0.66, "stands", None, [0, 0, 0, -0.04], [-1, 0, 0], (0, 0), R0, L0),
]
R = [
    dict(hand=(0.3, -1.3, -0.3), wand=(10, -5), staff=(78, -10), handS=(0.35, -1.2, -0.45)),
    dict(hand=(0.5, -0.9, 0.3), wand=(20, -10), staff=(62, -20), handS=(0.5, -0.8, 0.0)),
    dict(hand=(0.55, -0.7, 0.4), wand=(14, -8), staff=(40, -15), handS=(0.55, -0.7, 0.2)),
    dict(hand=(1.0, -0.15, 0.2), wand=(8, -4), staff=(15, -4), handS=(0.95, -0.3, 0.2)),
    dict(hand=(0.75, -0.3, -1.2), wand=(4, 2), staff=(5, 5), handS=(1.18, -0.12, 0.17)),
    dict(hand=(0.75, -0.24, -1.22), wand=(6, 2), staff=(7, 5), handS=(1.2, -0.08, 0.1)),
    dict(hand=(0.75, -0.3, -1.2), wand=(4, 2), staff=(5, 5), handS=(1.18, -0.12, 0.17)),
    dict(hand=(0.4, -0.6, -1.1), wand=(12, 0), staff=(40, 0), handS=(0.45, -0.75, -0.5)),
    dict(hand=(0.25, -1.2, -0.7), wand=(10, -4), staff=(70, 0), handS=(0.35, -1.1, -0.5)),
    dict(hand=(0.16, -1.38, -0.5), wand=(8, -6), staff=(83, 0)),
]
L = [
    dict(hand=(-0.25, -1.3, -0.5)),
    dict(hand=(-0.35, 0.9, -1.05)),
    dict(hand=(-0.4, 0.1, -1.35)),
    dict(spot=(-1.5, -2.0, -0.1)),
    dict(spot=(-1.5, -2.0, -0.1)),
    dict(spot=(-1.5, -2.0, -0.1)),
    dict(spot=(-1.5, -2.0, -0.1)),
    dict(hand=(-0.55, -1.15, -0.5)),
    dict(hand=(-0.35, -1.35, -0.2)),
    dict(hand=(-0.1, -1.46, -0.1)),
]
L = spots(ROWS, L)
ARMS = {'W': {'r': [(-13.0, -4.4, 11.0, 58.0, -29.5, 0.0), (-58.3, -67.2, 75.9, 95.2, -4.4, -0.0), (-53.7, -55.6, 47.6, 106.1, -5.6, 0.5), (-33.2, -68.8, 8.7, 104.5, -32.0, 0.7), (91.4, -49.1, 8.0, 0.0, -60.0, -19.2), (86.1, -46.9, 16.1, 0.0, -60.0, -24.5), (91.8, -28.7, 28.0, 0.0, -60.0, -15.6), (72.4, -0.1, 18.6, 22.7, -60.0, -5.4), (16.5, -4.3, 7.7, 45.5, -44.1, -0.0), (6.3, -6.2, 3.7, 30.4, -27.6, -0.0)], 'l': [(-1.7, 31.8, 2.7, 45.3, 1.2, -0.1), (91.4, 36.1, 1.8, 44.1, 0.9, -0.1), (85.9, 16.0, -17.3, 46.2, 1.0, -0.1), (46.8, 18.0, -17.1, 36.4, 0.8, -0.1), (58.8, 7.3, -15.4, 29.6, 0.6, -0.1), (78.3, 2.4, -14.5, 8.2, -0.3, -0.1), (58.8, 7.3, -15.4, 29.6, 0.6, -0.1), (22.1, 15.1, -21.8, 53.9, 1.3, -0.2), (-12.6, 8.0, -13.4, 46.4, 1.2, -0.1), (-16.4, 1.5, -3.6, 33.1, 0.9, -0.0)]}, 'S': {'r': [(-2.3, 8.3, 22.7, 55.2, -60.0, -24.5), (-97.6, 84.3, 30.2, 103.1, 12.1, -32.7), (-106.6, 89.0, 52.6, 102.0, 29.2, -2.1), (-84.3, 58.3, 53.4, 78.6, 57.8, -4.0), (-65.7, 71.7, 15.1, 58.2, 60.0, -33.7), (-64.8, 86.4, 2.6, 62.3, 60.0, -24.7), (-66.7, 104.7, -6.8, 58.7, 60.0, -18.1), (-110.7, 129.6, 29.8, 77.3, 60.0, 13.3), (-76.7, 110.8, 34.8, 61.2, 27.9, -14.3), (11.0, 49.9, 23.8, 0.0, -16.8, -27.5)], 'l': [(-1.7, 31.8, 2.7, 45.3, 1.2, -0.1), (91.4, 36.1, 1.8, 44.1, 0.9, -0.1), (85.9, 16.0, -17.3, 46.2, 1.0, -0.1), (46.8, 18.0, -17.1, 36.4, 0.8, -0.1), (58.8, 7.3, -15.4, 29.6, 0.6, -0.1), (78.3, 2.4, -14.5, 8.2, -0.3, -0.1), (58.8, 7.3, -15.4, 29.6, 0.6, -0.1), (22.1, 15.1, -21.8, 53.9, 1.3, -0.2), (-12.6, 8.0, -13.4, 46.4, 1.2, -0.1), (-16.4, 1.5, -3.6, 33.1, 0.9, -0.0)]}}
KEYS = keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": keys(ROWS, ARMS.get("S"))}]
