import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../stormArmor")]
import burza  # noqa: E402
import wieko  # noqa: E402

HEADER = """Deep Freeze v1a (animacje.deepFreeze, R01): the coffin lid. 0.07-0.24: opened wide: the left palm up beside the head, the
weapon back by the right hip, the weight on the right leg. 0.34 (hit): slammed shut: the flat palm comes down over the
weapon that swings out under it at the target, the heels knock together, the legs straight as an icicle. Still until 0.45.
0.50: sealed: the palm pressed down to the weapon. Still until 0.58. 0.70-0.80: thaws, the right foot steps back.
Main keys = wand (FORWARD mount); variant staff (UPRIGHT mount). `run`: on the move the arms and the waist play it alone.
Arms by wovenShields/splot.py (stormArmor/burza.py) and wieko.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in
Data/SkillMotions."""
META = {"recover": 0.28, "hit": 0.34, "run": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
R, L = dict(air=(0.24, -1.95, 0.05), out=-16), dict(air=(-0.26, -1.95, -0.05), out=30)
L1 = dict(air=(-0.28, -1.95, -0.04), out=16)
ROWS = [
    (0.07, "the hands part, the left foot leaves the ground", "linear", [-1, -4, 0, -0.08], [-2, -6, 0], (0, 0), R0, dict(air=(-0.55, -1.6, -0.05), out=12)),
    (0.18, "open: the lid straight up, the weapon down by the hip, on the right leg", "out", [2, -12, 0, -0.06], [4, -16, 5], (0, 0), R0, dict(air=(-1.05, -1.5, -0.1), out=25)),
    (0.24, "wide open, a little further", "inOut", [3, -15, 1, -0.08], [7, -19, 7], (0, 0), R0, dict(air=(-1.15, -1.42, -0.1), out=25)),
    (0.34, "HIT: shut: the lid down over the weapon, turned side on, the heels together, the legs straight as an icicle", "in", [-3, 17, 0, 0.0], [-4, 13, 0], (0, 0), R, L),
    (0.45, "nothing moves", "linear", [-3, 17, 0, 0.0], [-4, 13, 0], (0, 0), R, L),
    (0.50, "sealed: the lid pressed home, one hard notch down", "in", [-5, 18, 0, 0.0], [-9, 14, 0], (0, 0), R, L),
    (0.58, "nothing moves", "linear", [-5, 18, 0, 0.0], [-9, 14, 0], (0, 0), R, L),
    (0.70, "thaws", "inOut", [-1, 9, 0, -0.01], [-2, 7, 0], (0, 0), dict(air=(0.31, -1.68, 0.02), out=-4), L),
    (0.80, "stands", "inOut", [0, 0, 0, 0.0], [0, 0, 0], (0, 0), dict(air=(0.34, -1.95, 0.0), out=4), L1),
]
RS = [dict(hand=(1.25, 0.0, -0.05), aim=(60, 0)), dict(hand=(1.35, 0.15, 0.7), aim=(10, 5)), dict(hand=(1.35, 0.2, 0.85), aim=(4, 5)),
      dict(hand=(0.9, 0.12, -0.5), aim=(4, 38)), dict(hand=(0.9, 0.12, -0.5), aim=(4, 38)), dict(hand=(0.9, 0.18, -0.5), aim=(11, 38)),
      dict(hand=(0.9, 0.18, -0.5), aim=(11, 38)), dict(hand=(1.0, 0.0, -0.75), aim=(58, 12)), dict(hand=(1.12, 0.0, -0.55), aim=(84, 0))]
RW = [dict(hand=(1.35, 0.0, -0.3), aim=(-10, -5)), dict(hand=(1.6, 0.15, 0.4), aim=(-35, -10)), dict(hand=(1.6, 0.2, 0.55), aim=(-40, -10)),
      dict(hand=(0.3, 0.15, -1.25), aim=(-4, 32)), dict(hand=(0.3, 0.15, -1.25), aim=(-4, 32)), dict(hand=(0.3, 0.2, -1.25), aim=(3, 34)),
      dict(hand=(0.3, 0.2, -1.25), aim=(3, 34)), dict(hand=(0.75, 0.15, -1.1), aim=(15, 5)), dict(hand=(1.08, -0.06, -0.43), aim=(8, -8))]
LS = LW = [dict(hand=(-1.55, 0.75, -0.65)), dict(hand=(-1.7, 2.65, -0.15)), dict(hand=(-1.7, 2.7, 0.05)),
           dict(hand=(-1.42, 2.25, -0.7)), dict(hand=(-1.42, 2.25, -0.7)), dict(hand=(-1.35, 1.55, -0.95)), dict(hand=(-1.35, 1.55, -0.95)),
           dict(hand=(-1.45, 0.6, -0.8)), dict(hand=(-1.05, -0.05, -0.2))]
LID, UP = (-0.4, 0.12, -0.9), (-0.2, 0.95, -0.2)
FINGERS = [(-0.5, 0.1, -0.85), UP, UP, LID, LID, LID, LID, (-0.2, -0.6, -0.75), (0, -0.98, -0.2)]
LEFT = [(0, None), (1, 0), (2, 1), (3, 2), (4, 3), (5, 4), (6, 5), (8, None), (7, (6, 8))]
RIGHT = {"forward": [], "upright": [(1, 2), (4, 3), (5, 4), (6, 5)]}
ARMS = {'W': {'r': [(12.3, 10.4, 15.7, 22.2, -42.6, 6.1), (-3.4, 44.8, 26.4, 4.9, -45.0, 5.8), (-7.3, 58.6, 25.0, 1.1, -43.7, 4.6), (35.3, 2.4, -0.3, 19.2, -51.6, -4.9), (30.1, 1.9, -0.6, 29.6, -56.4, -4.7), (10.1, 2.5, -0.4, 66.4, -59.4, -0.5), (15.1, 2.0, -1.6, 60.8, -58.7, 3.0), (15.3, -11.5, -5.5, 42.9, -40.2, 2.9), (5.9, -8.1, 1.8, 23.5, -21.2, 1.7)], 'l': [(-11.2, 54.3, -31.2, 109.4, 0.9, 0.3), (159.8, 73.9, -18.7, 12.4, -0.8, -0.2), (178.0, 73.8, -17.7, 4.2, -0.9, -0.2), (109.8, 29.5, 26.8, 35.8, -0.6, 0.1), (98.8, 11.3, 12.8, 48.4, -1.1, 0.3), (72.0, -2.2, 13.3, 62.2, -0.9, 0.8), (70.0, -8.2, 6.3, 64.2, 1.1, -0.2), (25.0, 5.8, -5.2, 54.0, -0.2, -0.3), (-10.8, 13.1, -1.8, 30.7, 0.3, -0.1)]}, 'S': {'r': [(28.7, -38.4, -1.0, 0.1, -55.7, 19.6), (15.9, -32.5, 13.1, 0.7, -60.0, 59.8), (8.3, -81.8, -4.8, 24.3, 59.3, 58.6), (-35.6, -136.1, -9.6, 55.4, 59.9, 30.9), (-40.6, -153.1, -8.6, 59.4, 59.9, 13.9), (-40.6, -155.1, -8.6, 56.4, 50.9, 13.9), (-36.6, -141.1, -9.6, 53.4, 49.9, 26.9), (-11.7, -117.8, -29.8, 12.3, 24.3, 51.6), (17.9, -50.5, -15.9, 9.7, -33.0, 18.8)], 'l': [(-11.2, 54.3, -31.2, 109.4, 0.9, 0.3), (159.8, 73.9, -18.7, 12.4, -0.8, -0.2), (178.0, 73.8, -17.7, 4.2, -0.9, -0.2), (109.8, 29.5, 26.8, 35.8, -0.6, 0.1), (98.8, 11.3, 12.8, 48.4, -1.1, 0.3), (72.0, -2.2, 13.3, 62.2, -0.9, 0.8), (70.0, -8.2, 6.3, 64.2, 1.1, -0.2), (25.0, 5.8, -5.2, 54.0, -0.2, -0.3), (-10.8, 13.1, -1.8, 30.7, 0.3, -0.1)]}}


def keys(arms, mode):
    out = burza.keys(ROWS, arms)
    if arms:
        wieko.left(out, LW, FINGERS, LEFT)
        wieko.right(out, RS if mode == "upright" else RW, mode, RIGHT[mode])
    return out


KEYS = keys(ARMS.get("W"), "forward")
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": keys(ARMS.get("S"), "upright")}]
