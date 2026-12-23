import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../immolate"))
import slup  # noqa: E402

HEADER = """Shatter v1b (animacje.shatter, R01): snapped over the knee. 0.06-0.14: turns side on, the left foot steps under the
body, the weapon lifted across the brow in both hands. 0.2: higher, on one leg. 0.26 (hit): the hands slam it down and the
right knee drives up: they meet, the head of the weapon to the target. 0.31: bends over it. 0.365: it gives: the hands fly
apart, the foot stamps wide (0.44). 0.54-0.69: turns back, the feet come home one after the other.
Main keys = wand (FORWARD mount, slanted up over the knee so that it shows beside the body from behind); variant staff
(UPRIGHT mount, level across the thigh). `run`: on the move the arms and the waist play it alone.
Arms by immolate/slup.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.25, "hit": 0.26, "run": True}

LB = dict(at=(0.02, -0.42), out=-50)
RW = dict(at=(1.05, 0.25), out=60)
air = lambda x, y, z, o=14, **k: dict(air=(x, y, z), out=o, **k)
UP = dict(air=(1.12, -0.62, 0.05), out=66, knee=(0.95, 0.9, -0.4))
ROWS = [
    (0.06, "turns off the target, the left foot steps under the body", "linear", [0, -26, 0, 0.06], [2, -10, 0], (0, 0), dict(at=(0.4, 0.1), out=30), air(-0.2, -1.5, -0.3, -20)),
    (0.14, "side on, the weapon lifted level over the brow", "out", [5, -64, 0, -0.04], [10, -10, 0], (0, 0), air(0.62, -1.6, 0.35, 60), LB),
    (0.2, "higher still, on one leg", "inOut", [7, -66, 0, 0.0], [14, -11, 0], (0, 0), air(0.68, -1.4, 0.3, 64), LB),
    (0.26, "HIT: the weapon and the knee meet", "in", [-1, -66, 0, -0.03], [-12, -22, 0], (0, 0), UP, LB),
    (0.31, "bends over it", "out", [-2, -66, 0, -0.08], [-16, -22, 0], (0, 0), UP, LB),
    (0.365, "it gives: the hands fly apart, the foot goes down", "in", [2, -56, 0, -0.24], [4, 4, 0], (0, 0), air(1.02, -1.6, 0.35, 64), LB),
    (0.44, "stamped wide", "out", [0, -52, 0, -0.36], [3, 6, 0], (0, 0), RW, LB),
    (0.54, "comes up, the right foot comes back", "linear", [0, -26, 0, -0.1], [0, 0, 0], (0, 0), air(0.62, -1.55, 0.05, 30), LB),
    (0.62, "turns to the target, the left foot follows", "linear", [0, -6, 0, 0.0], [0, 0, 0], (0, 0), dict(at=(0.36, 0.0), out=6), air(-0.22, -1.5, -0.25, 0)),
    (0.69, "stands", "inOut", [0, 0, 0, 0.0], [-1, 0, 0], (0, 0), air(0.36, -1.948, 0.0, 6), air(-0.36, -1.948, 0.0, 6)),
]
R = [
    dict(at=(1.15, 0.7, -0.35), wand=(20, 20), staff=(55, 14)),
    dict(at=(1.05, 1.9, 0.3), atS=(1.15, 1.55, 0.5), wand=(14, 10), staff=(-4, 34)),
    dict(at=(1.0, 2.05, 0.35), atS=(1.15, 1.68, 0.55), wand=(14, 10), staff=(-3, 34)),
    dict(at=(1.36, 0.64, 0.05), atS=(1.32, 0.86, 0.55), wand=(56, -48), staff=(4, 20)),
    dict(at=(1.37, 0.58, 0.05), atS=(1.32, 0.82, 0.55), wand=(56, -50), staff=(5, 20)),
    dict(at=(1.75, 0.85, 0.3), atS=(1.65, 0.45, 0.15), wand=(34, -60), staff=(56, -60)),
    dict(at=(1.8, 0.7, 0.3), atS=(1.7, 0.4, 0.15), wand=(32, -66), staff=(62, -66)),
    dict(at=(1.5, 0.25, -0.15), wand=(20, -38), staff=(74, -54)),
    dict(at=(1.15, 0.0, -0.45), wand=(13, -14), staff=(82, -30)),
    dict(at=(1.0, -0.12, -0.5), wand=(10, -5), staff=(84, 0)),
]
L = [
    dict(on=0.9, onS=0.9),
    dict(on=1.05, onS=1.1),
    dict(on=1.05, onS=1.1),
    dict(on=0.95, onS=1.1),
    dict(on=0.95, onS=1.1),
    dict(at=(-0.45, 1.3, -1.45)),
    dict(at=(-0.75, 1.2, -1.5)),
    dict(at=(-0.95, 0.4, -0.9)),
    dict(at=(-0.98, -0.05, -0.5)),
    dict(at=(-1.0, -0.2, -0.3)),
]
ARMS = {'W': {'r': [(4.3, 45.7, 32.3, 74.6, -57.1, 0.1), (10.2, 88.4, 98.1, 44.1, -51.6, 0.6), (7.0, 111.6, 99.5, 0.0, -28.7, 0.5), (74.6, 91.9, 58.0, 0.0, -14.1, -10.5), (68.4, 64.0, 28.6, 14.7, -14.8, 0.2), (64.8, 13.0, 29.5, 21.2, -60.0, -11.9), (56.8, -8.4, 20.4, 34.2, -60.0, -26.1), (8.3, -13.4, 6.5, 61.6, -49.7, -0.0), (9.9, -8.1, 2.2, 26.1, -22.9, -0.0), (20.1, -5.1, -0.2, 0.0, -9.0, 0.2)], 'l': [(73.6, -11.8, 21.7, 0.1, -2.2, -0.6), (107.0, -10.8, 7.4, 0.4, -2.0, -0.5), (105.0, -9.5, 6.4, 0.2, -2.2, -0.6), (105.5, -16.3, 9.5, 0.2, -2.2, -0.5), (110.2, -17.3, 10.6, 0.3, -2.1, -0.5), (12.3, 34.0, -3.0, 120.3, 2.9, -0.3), (20.2, 47.0, -8.6, 114.9, 2.8, -0.5), (-40.6, 26.6, -12.9, 101.6, 2.6, -0.3), (-4.2, 1.1, -2.4, 30.6, 0.8, -0.0), (11.2, -0.2, -1.4, 0.0, -1.8, -0.3)]}, 'S': {'r': [(-59.1, 103.0, 74.2, 50.2, 60.0, -54.0), (-122.5, 133.5, 67.0, 31.9, 60.0, -60.0), (-115.8, 128.5, 70.5, 23.6, 60.0, -60.0), (-122.4, 145.9, 64.4, 48.1, 60.0, -60.0), (-131.9, 163.2, 51.3, 63.0, 60.0, -58.1), (-88.5, 132.4, 38.1, 55.7, 60.0, -2.0), (-93.6, 128.9, 34.7, 54.5, 60.0, 2.5), (-67.7, 120.2, 28.7, 38.5, 47.9, -11.4), (8.3, 58.5, 26.7, 0.0, -11.2, -34.1), (17.8, 34.2, 14.0, 0.0, -22.6, -15.6)], 'l': [(88.5, -20.3, 24.2, 0.1, -2.2, -0.5), (29.6, -30.7, 11.7, 85.5, 2.1, 0.2), (38.1, -25.5, 12.9, 73.9, 1.8, 0.2), (7.3, -29.1, 10.1, 103.6, 2.5, 0.3), (5.9, -34.0, 7.6, 111.6, 2.7, 0.4), (12.3, 34.0, -3.0, 120.3, 2.9, -0.3), (20.2, 47.0, -8.6, 114.9, 2.8, -0.5), (-40.6, 26.6, -12.9, 101.6, 2.6, -0.3), (-4.2, 1.1, -2.4, 30.6, 0.8, -0.0), (11.2, -0.2, -1.4, 0.0, -1.8, -0.3)]}}
KEYS = slup.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": slup.keys(ROWS, ARMS.get("S"))}]
