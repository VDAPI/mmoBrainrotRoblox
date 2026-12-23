import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lanca import L0, R0, air, keys, on  # noqa: E402

HEADER = """Lightning Lance v1a (animacje.lightningLance, R01): the mage is the lance. 0.10-0.17: reared up on the right leg like
a pitcher, the left knee high, the weapon drawn back at the ribs. 0.215: the left foot comes down in front, the body topples over it.
0.26 (hit): one straight level line from the right foot in the air behind through the back to the weapon at the target.
0.31: stretched a last bit, held to 0.4. 0.5-0.62: the right leg swings under the body, stands.
Main keys = wand (FORWARD mount: prolongs the arm); variant staff (UPRIGHT mount: level over the right shoulder, the hand and its head clear of the face).
`run`: on the move the arms and the waist play it alone.
Arms by lanca.py (tempest/nawalnica.py), then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.26, "hit": 0.26, "smooth": True, "run": True}
RB, LF = on(0.36, 0.0, 16), on(-0.2, -0.5, 4)
back = (0.15, -1, 0.1)
ROWS = [
    (0.05, "the weight goes onto the right leg", None, [2, -6, 0, -0.08], [3, -6, 0], (0, 0), RB, air(-0.36, -1.7, -0.2)),
    (0.11, "reared up, the left knee high, the weapon back at the ribs", "out", [8, -14, -4, -0.06], [12, -18, -2], (0, 0), RB, air(-0.3, -1.05, -0.65)),
    (0.17, "hangs there", "linear", [10, -16, -5, -0.08], [15, -22, -2], (0, 0), RB, air(-0.3, -0.98, -0.72)),
    (0.215, "the left foot strikes the ground, the body topples over it", "in", [-8, -2, 0, -0.2], [-10, -4, 0], (0, 0), on(0.36, 0.2, 10), LF),
    (0.238, "pushes off the right foot, the arm goes first", "linear", [-20, 5, 3, -0.12], [-22, 5, 4], (0, 0), air(0.4, -1.25, 1.05, (0.1, -0.6, -0.5)), LF),
    (0.26, "HIT: one level line, foot - back - weapon", "linear", [-30, 10, 7, -0.04], [-32, 12, 8], (0, 0), air(0.42, -0.45, 1.8, back), LF),
    (0.31, "stretched to the end", "out", [-33, 11, 8, -0.06], [-34, 13, 8], (0, 0), air(0.42, -0.25, 1.82, back), LF),
    (0.4, "held", None, [-30, 10, 7, -0.05], [-32, 12, 8], (0, 0), air(0.42, -0.4, 1.8, back), LF),
    (0.5, "the right leg swings under the body", None, [-12, 4, 0, -0.18], [-16, 4, 0], (0, 0), air(0.4, -1.28, 0.8), LF),
    (0.58, "the right foot stands", None, [-3, 0, 0, -0.1], [-5, 0, 0], (0, 0), R0, air(-0.32, -1.82, -0.25)),
    (0.64, "stands", None, [0, 0, 0, -0.04], [-1, 0, 0], (0, 0), R0, L0),
]
R = [
    dict(hand=(0.35, -1.2, -0.2), wand=(12, -5), staff=(76, -10), handS=(0.35, -1.2, -0.45)),
    dict(hand=(0.5, -0.8, 0.45), wand=(10, -4), staff=(45, -10), handS=(0.5, -0.75, 0.3)),
    dict(hand=(0.5, -0.7, 0.6), wand=(8, -3), staff=(30, -5), handS=(0.5, -0.65, 0.45)),
    dict(hand=(0.65, -0.1, 0.15), wand=(6, 0), staff=(14, 0), handS=(0.45, -0.7, 0.2)),
    dict(hand=(0.55, 0.4, -0.75), wand=(2, 2), staff=(6, 2), handS=(0.85, 0.0, 0.2)),
    dict(hand=(0.35, 0.55, -1.25), wand=(2, 2), staff=(2, 0), handS=(1.02, 0.07, 0.38)),
    dict(hand=(0.35, 0.6, -1.25), wand=(3, 2), staff=(3, 0), handS=(1.06, 0.12, 0.33)),
    dict(hand=(0.35, 0.55, -1.25), wand=(2, 2), staff=(2, 0), handS=(1.02, 0.07, 0.38)),
    dict(hand=(0.25, -0.7, -1.1), wand=(8, 0), staff=(35, 0), handS=(0.4, -0.8, -0.5)),
    dict(hand=(0.2, -1.2, -0.7), wand=(8, -3), staff=(66, 0), handS=(0.35, -1.1, -0.5)),
    dict(hand=(0.16, -1.38, -0.5), wand=(8, -6), staff=(83, 0)),
]
L = [
    dict(hand=(-0.3, -1.1, -0.8)),
    dict(hand=(-0.2, -0.1, -1.4)),
    dict(hand=(-0.2, 0.05, -1.42)),
    dict(hand=(-0.7, -0.6, -1.0)),
    dict(hand=(-1.15, -0.5, 0.35)),
    dict(hand=(-0.5, -0.1, 1.35)),
    dict(hand=(-0.5, 0.05, 1.38)),
    dict(hand=(-0.5, -0.05, 1.36)),
    dict(hand=(-0.6, -0.9, 0.8)),
    dict(hand=(-0.35, -1.35, 0.2)),
    dict(hand=(-0.1, -1.46, -0.1)),
]
ARMS = {'W': {'r': [(-35.9, -5.4, 17.6, 74.7, -30.2, 0.1), (-51.2, -86.1, 115.3, 97.4, -0.7, -1.9), (-43.0, -92.2, 128.6, 94.1, 9.7, -2.4), (-14.4, -101.0, 69.6, 141.2, -29.8, -0.0), (41.6, -10.8, 98.3, 58.9, -60.0, 60.0), (30.3, 27.1, 134.4, 3.3, -60.0, 57.1), (33.0, 26.0, 137.3, 0.0, -60.0, 53.3), (27.7, 28.0, 135.4, 0.0, -60.0, 60.0), (80.2, 56.7, 73.3, 9.3, -60.0, 2.7), (42.3, 1.1, 9.1, 0.0, -26.4, -3.3), (6.3, -6.2, 3.7, 30.4, -27.6, -0.0)], 'l': [(-2.2, 10.7, -15.8, 49.6, 1.3, -0.1), (32.1, 14.9, -27.6, 44.8, 1.1, -0.2), (35.0, 16.3, -32.6, 41.1, 1.0, -0.2), (38.7, 16.8, -24.5, 55.5, 1.3, -0.2), (20.1, 47.6, -42.9, 64.6, 1.7, -0.4), (11.4, 60.4, -42.5, 39.1, 1.1, -0.3), (2.0, 46.1, -54.4, 32.6, 1.0, -0.3), (-5.2, 46.5, -55.0, 37.3, 1.1, -0.3), (-33.7, 34.5, -39.2, 57.7, 1.6, -0.3), (-29.4, 8.3, -16.1, 46.4, 1.3, -0.1), (-16.4, 1.5, -3.6, 33.1, 0.9, -0.0)]}, 'S': {'r': [(-12.8, 18.7, 22.7, 54.0, -60.0, -27.9), (-111.1, 74.2, 21.2, 104.2, -22.6, -53.1), (-124.1, 61.3, 42.7, 106.3, -31.8, -54.1), (-104.2, 98.7, 31.8, 105.4, 34.0, -39.6), (-138.8, 71.1, 21.1, 98.2, 48.8, -27.0), (-103.0, 23.7, 51.4, 73.6, 49.7, -21.7), (-109.0, 0.7, 79.7, 67.3, 56.1, -6.2), (-109.7, 10.8, 70.6, 73.5, 50.3, -11.6), (-50.2, 10.9, 115.3, 81.5, 60.0, -46.6), (-46.8, 59.0, 57.5, 59.1, 12.3, -50.5), (13.8, 43.4, 22.3, 0.0, -20.1, -25.2)], 'l': [(-2.2, 10.7, -15.8, 49.6, 1.3, -0.1), (32.1, 14.9, -27.6, 44.8, 1.1, -0.2), (35.0, 16.3, -32.6, 41.1, 1.0, -0.2), (38.7, 16.8, -24.5, 55.5, 1.3, -0.2), (20.1, 47.6, -42.9, 64.6, 1.7, -0.4), (11.4, 60.4, -42.5, 39.1, 1.1, -0.3), (2.0, 46.1, -54.4, 32.6, 1.0, -0.3), (-5.2, 46.5, -55.0, 37.3, 1.1, -0.3), (-33.7, 34.5, -39.2, 57.7, 1.6, -0.3), (-29.4, 8.3, -16.1, 46.4, 1.3, -0.1), (-16.4, 1.5, -3.6, 33.1, 0.9, -0.0)]}}
KEYS = keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": keys(ROWS, ARMS.get("S"))}]
