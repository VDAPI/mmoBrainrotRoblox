import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../pyroblast"))
import pozoga  # noqa: E402  (the head upright, tempest/nawalnica.py arms)

HEADER = """Ball Lightning v1a (animacje.ballLightning, R01): the unloading. 0.15: the ball catches on the weapon's head and drags it up. 0.25:
hoisted high on the right, the mage sags back under it, leaning away from it, the right foot hangs, the left palm steadies it. 0.325: the
whole body tips over with the load. 0.38 (release): the right foot stamps out wide, the body reaches out as far as it goes, the weapon's
head hands the ball over towards the target, the left palm drops from over the head and shoves it down. 0.46-0.56: relieved of the weight the weapon springs up, the palm still
follows the slow ball. 0.67-0.77: rises, stands.
Main keys = wand (FORWARD mount), variant staff (UPRIGHT mount).
Arms by pyroblast/pozoga.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.28, "hit": 0.38, "release": 0.38, "smooth": True, "run": True}
air = lambda x, y, z, k=None, o=10: dict(air=(x, y, z), out=o, **({"knee": k} if k else {}))
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
RF, LB = dict(at=(1.0, -0.5), out=22), dict(at=(-0.85, 0.3), out=24)
UP = (0.45, 0.6, -1)
ROWS = [
    (0.06, "softens, the left foot steps out", None, [-2, 3, 0, -0.05], [-6, 3, 0], (0, 0), R0, air(-0.6, -1.62, -0.02, o=12)),
    (0.15, "the ball catches on the head and drags the weapon up", None, [2, 4, 2, -0.42], [-2, 2, 0], (8, -4), dict(at=(0.4, 0.0), out=12), LB),
    (0.25, "HOISTED: sags back under the load, away from it", None, [8, 0, 9, -0.36], [13, -10, 6], (12, -4), air(0.92, -1.12, -0.3, UP, 22), LB),
    (0.325, "the whole body tips over with it", None, [-4, 6, 3, -0.22], [2, 2, 1], (6, 0), air(1.0, -1.5, -0.5, UP, 22), LB),
    (0.38, "RELEASE: reached out as far as it goes, the palm rolls the ball off the head", None, [-26, 8, -3, -0.3], [-17, 4, -3], (0, 0), RF, LB),
    (0.46, "the weapon springs up, the palm follows the ball", None, [-20, 7, -2, -0.27], [-11, 4, -2], (0, 0), RF, LB),
    (0.56, "watches it roll", None, [-9, 4, 0, -0.24], [-6, 2, 0], (0, 0), RF, LB),
    (0.67, "the right foot comes home", None, [-3, 0, 0, -0.2], [-5, 0, 0], (0, 0), air(0.6, -1.7, -0.22, o=14), LB),
    (0.77, "stands", None, [0, 0, 0, -0.05], [-1, 0, 0], (0, 0), R0, air(-0.42, -1.72, -0.05)),
]
R = [
    dict(hand=(0.3, -1.2, -0.5), wand=(0, -12), staff=(74, -20), handS=(0.35, -1.0, -0.6)),
    dict(hand=(0.95, -0.6, -0.65), wand=(28, -45), staff=(66, -55), handS=(0.9, -0.6, -0.5)),
    dict(hand=(0.9, 0.75, -0.55), wand=(70, -65), staff=(70, -75), handS=(1.05, -0.2, -0.35)),
    dict(hand=(0.75, 0.85, -0.85), wand=(56, -15), staff=(62, -40), handS=(1.05, -0.25, -0.4)),
    dict(hand=(0.75, 0.45, -1.1), wand=(22, -16), staff=(40, -14), handS=(1.0, -0.45, -0.45)),
    dict(hand=(0.8, 0.5, -1.05), wand=(42, -18), staff=(54, -18), handS=(1.0, -0.4, -0.45)),
    dict(hand=(0.7, 0.05, -1.1), wand=(44, -16), staff=(64, -24), handS=(0.95, -0.5, -0.5)),
    dict(hand=(0.45, -0.9, -0.75), wand=(20, -12), staff=(72, -20), handS=(0.5, -0.8, -0.7)),
    dict(hand=(0.2, -1.36, -0.45), wand=(12, -8), staff=(78, -10), handS=(0.25, -1.1, -0.75)),
]
L = [
    dict(hand=(0.0, -1.1, -0.7)),
    dict(hand=(0.45, -0.4, -1.05)),
    dict(hand=(0.3, 0.75, -1.05)),
    dict(hand=(-0.05, 0.75, -1.15)),
    dict(hand=(-0.35, -0.28, -1.31)),
    dict(hand=(-0.4, -0.58, -1.22)),
    dict(hand=(-0.44, -0.55, -1.2)),
    dict(hand=(-0.4, -1.0, -0.75)),
    dict(hand=(-0.12, -1.42, -0.2)),
]
ARMS = {'W': {'r': [(2.7, -18.7, 6.1, 59.9, -54.9, -0.0), (33.6, -51.2, 1.9, 53.8, -60.0, 37.8), (89.9, -62.3, -23.0, 20.7, -60.0, 36.2), (130.9, -75.9, -24.5, 0.0, -60.0, 28.6), (139.4, -88.7, -20.5, 0.0, -60.0, 48.2), (135.4, -58.4, -3.4, 0.0, -60.0, 40.5), (90.7, -36.3, -3.5, 30.1, -60.0, 35.5), (12.5, -16.0, 10.6, 73.7, -58.0, 0.0), (-1.7, -9.3, 4.8, 40.6, -25.8, -0.0)], 'l': [(-1.6, -2.3, 3.0, 64.4, 1.6, 0.0), (17.7, -18.6, 15.4, 77.3, 1.9, 0.2), (60.4, -4.9, 6.3, 61.3, 1.4, 0.1), (90.2, -4.4, 4.5, 53.3, 1.2, 0.0), (87.2, 2.8, -2.8, 51.3, 1.1, -0.0), (65.5, 2.6, -3.8, 46.7, 1.1, -0.0), (48.5, 5.1, -8.7, 50.0, 1.2, -0.1), (5.0, 11.3, -12.2, 63.1, 1.6, -0.1), (-16.7, 2.2, -4.5, 40.0, 1.1, -0.0)]}, 'S': {'r': [(-8.4, 15.1, 45.2, 66.8, -60.0, -53.0), (-38.8, 1.8, 82.2, 56.4, 60.0, -59.5), (-64.8, -8.9, 105.3, 74.6, 60.0, -42.3), (-54.6, -43.0, 132.8, 76.2, 60.0, -36.4), (-39.7, -43.2, 143.1, 77.7, 60.0, -25.9), (-35.9, -33.8, 126.5, 74.3, 60.0, -37.8), (-40.4, -8.7, 104.8, 61.6, 60.0, -50.0), (-29.7, 22.2, 73.2, 75.5, -5.9, -60.0), (6.4, 29.1, 33.4, 41.2, -60.0, -38.9)], 'l': [(-1.6, -2.3, 3.0, 64.4, 1.6, 0.0), (17.7, -18.6, 15.4, 77.3, 1.9, 0.2), (60.4, -4.9, 6.3, 61.3, 1.4, 0.1), (90.2, -4.4, 4.5, 53.3, 1.2, 0.0), (87.2, 2.8, -2.8, 51.3, 1.1, -0.0), (65.5, 2.6, -3.8, 46.7, 1.1, -0.0), (48.5, 5.1, -8.7, 50.0, 1.2, -0.1), (5.0, 11.3, -12.2, 63.1, 1.6, -0.1), (-16.7, 2.2, -4.5, 40.0, 1.1, -0.0)]}}
KEYS = pozoga.nawalnica.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": pozoga.nawalnica.keys(ROWS, ARMS.get("S"))}]
