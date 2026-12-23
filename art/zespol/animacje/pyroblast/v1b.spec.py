import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pozoga  # noqa: E402

HEADER = """Pyroblast v1b (animacje.pyroblast, R01): the cannon. 0.13-0.20: the fire ball is squeezed between both hands at the right side, the left one out past
the right shoulder, the body wound round it over the back leg, the weapon's head out to the right. Loop 0.20-0.28: only a strain of a degree or two. The ball leaves at
the loop's end (0.28): 0.30 the hips fire, 0.335 both hands and the weapon thrust at the target; 0.41 the recoil hurls the mage back
off the feet, the arms thrown up, the front leg kicked out; 0.50 the back foot catches the weight; 0.63-0.75 pushes up, stands.
Main keys = wand (FORWARD mount), variant staff (UPRIGHT mount).
Arms by pozoga.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.28, "loop": (0.2, 0.28), "smooth": True, "run": True}
air = lambda x, y, z, k=None, o=10: dict(air=(x, y, z), out=o, **({"knee": k} if k else {}))
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
RH, LH = dict(at=(0.62, 0.8), out=35), dict(at=(-0.5, -0.85), out=4)
RB = dict(at=(0.55, 1.25), out=16)
HOLD = 2
STRAIN = ([-0.5, -1.0, 0.4, -0.02], [-0.8, -1.0, 0], {"r": (0,) * 6, "l": (0, 0, 0, 1.5, 0, 0)})
ROWS = [
    (0.06, "the hands part round a spark, the right foot slides back", None, [-3, -8, 0, -0.14], [-6, -8, 0], (0, 0), air(0.5, -1.5, 0.35), L0),
    (0.13, "drawn to the right hip", None, [-2, -22, -2, -0.4], [-5, -20, 0], (0, 0), RH, air(-0.44, -1.75, -0.5)),
    (0.20, "HOLD: the ball squeezed between the hands at the right hip, the weight on the back leg", None, [6, -37, -5, -0.56], [-6, -33, -4], (0, 0), RH, LH),
    (0.30, "the legs and hips fire", None, [-2, -18, -2, -0.52], [-8, -16, -1], (0, 0), RH, LH),
    (0.335, "FIRED: both hands and the weapon at the target", None, [-12, 4, 3, -0.4], [-12, 6, 3], (0, 0), RH, LH),
    (0.41, "RECOIL: hurled back off the feet, the arms thrown up", None, [17, 2, 0, 0.1], [20, 2, 0], (0, 0), air(0.5, -1.55, 0.8), air(-0.5, -1.2, -1.25)),
    (0.50, "the back foot catches it, the front one drags home", None, [-5, -14, 0, -0.45], [-16, -10, 0], (0, 0), RB, dict(at=(-0.5, -0.9), out=4)),
    (0.63, "pushes up again", None, [-3, -6, 0, -0.34], [-7, -4, 0], (0, 0), dict(at=(0.5, 0.7), out=16), dict(at=(-0.4, -0.3), out=6)),
    (0.75, "stands", None, [0, 0, 0, -0.06], [-1, 0, 0], (0, 0), air(0.38, -1.66, 0.12), L0),
]
R = [
    dict(hand=(0.35, -1.0, -0.6), wand=(16, -10), staff=(74, -20)),
    dict(hand=(0.85, -0.95, -0.1), wand=(24, -40), staff=(56, -45)),
    dict(hand=(1.0, -0.9, -0.05), wand=(28, -50), staff=(46, -52)),
    dict(hand=(0.95, -0.8, -0.35), wand=(24, -38), staff=(42, -42)),
    dict(hand=(0.65, -0.15, -1.25), wand=(14, -14), staff=(27, 0), handS=(0.9, -0.9, -0.28)),
    dict(hand=(0.95, 0.8, -0.6), wand=(66, -35), staff=(72, -40), handS=(0.95, 0.1, -0.6)),
    dict(hand=(1.1, -0.3, -0.7), wand=(40, -40), staff=(64, -55), handS=(0.95, -0.5, -0.5)),
    dict(hand=(0.6, -0.95, -0.6), wand=(24, -15), staff=(74, -30)),
    dict(hand=(0.2, -1.36, -0.45), wand=(12, -8), staff=(76, -10), handS=(0.25, -1.1, -0.75)),
]
L = [
    dict(hand=(0.2, -0.7, -0.85)),
    dict(hand=(0.85, -0.4, -0.4)),
    dict(hand=(1.45, 0.2, 0.5)),
    dict(hand=(1.1, -0.05, -0.3)),
    dict(hand=(-0.25, 0.2, -1.42)),
    dict(hand=(-0.95, 0.95, -0.5)),
    dict(hand=(-0.8, -0.2, -1.1)),
    dict(hand=(-0.45, -1.1, -0.5)),
    dict(hand=(-0.12, -1.42, -0.15)),
]
ARMS = {'W': {'r': [(-0.3, 1.0, 10.9, 80.3, -54.4, -0.0), (2.9, -12.0, 24.3, 72.6, -40.7, 0.1), (10.9, 12.5, 36.0, 61.0, -40.6, 0.2), (22.1, -9.9, 24.4, 68.5, -54.5, 0.1), (102.2, 9.4, 37.8, 0.0, -60.0, 60.0), (53.1, 30.2, 78.4, 26.9, -60.0, 60.0), (69.8, -22.3, 9.6, 50.9, -60.0, 5.5), (8.9, -13.6, 15.2, 72.8, -46.6, 0.1), (-1.7, -9.3, 4.8, 40.6, -25.8, -0.0)], 'l': [(1.3, 1.7, -0.7, 88.4, 2.2, 0.0), (6.9, -19.5, 8.1, 99.4, 2.4, 0.2), (105.4, -32.2, 6.0, 3.0, -1.2, -0.1), (39.7, -34.6, 12.4, 85.8, 2.0, 0.3), (98.5, -1.9, 1.2, 36.5, 0.7, 0.0), (79.6, 19.0, -23.5, 41.6, 0.9, -0.2), (51.6, 26.7, -40.1, 53.0, 1.3, -0.3), (-8.8, 19.0, -18.7, 66.5, 1.7, -0.2), (-19.6, 2.3, -4.6, 41.4, 1.1, -0.0)]}, 'S': {'r': [(-8.6, 36.5, 48.1, 66.9, -60.0, -53.0), (-69.0, 72.2, 62.7, 41.8, 60.0, -35.6), (-65.7, 74.8, 70.3, 43.9, 60.0, -60.0), (-50.6, 42.1, 82.4, 53.4, 60.0, -60.0), (-73.4, 26.1, 85.1, 57.9, 60.0, -43.4), (-58.7, -37.4, 138.4, 77.8, 60.0, -59.6), (-23.5, 15.3, 103.7, 66.3, 60.0, -52.9), (-15.6, 29.3, 59.4, 58.9, -26.5, -60.0), (6.4, 31.6, 34.7, 39.0, -60.0, -41.5)], 'l': [(1.3, 1.7, -0.7, 88.4, 2.2, 0.0), (6.9, -19.5, 8.1, 99.4, 2.4, 0.2), (105.4, -32.2, 6.0, 3.0, -1.2, -0.1), (39.7, -34.6, 12.4, 85.8, 2.0, 0.3), (98.5, -1.9, 1.2, 36.5, 0.7, 0.0), (79.6, 19.0, -23.5, 41.6, 0.9, -0.2), (51.6, 26.7, -40.1, 53.0, 1.3, -0.3), (-8.8, 19.0, -18.7, 66.5, 1.7, -0.2), (-19.6, 2.3, -4.6, 41.4, 1.1, -0.0)]}}
KEYS = pozoga.keys(ROWS, ARMS.get("W"), HOLD, STRAIN, META["loop"])
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": pozoga.keys(ROWS, ARMS.get("S"), HOLD, STRAIN, META["loop"])}]
