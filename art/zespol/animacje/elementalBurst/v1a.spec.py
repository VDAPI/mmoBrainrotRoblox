import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../stormArmor"))
import burza  # noqa: E402

HEADER = """Elemental Burst v1a (animacje.elementalBurst, R01): the splash. 0.06-0.18: the weapon tips over to the left and dips low
beside the left knee, its other end high on the right, the weight on the left foot. 0.27: deepest, the element gathers
between the weapon's head and the left palm, the right foot leaves the ground. 0.335: the right foot steps, the hips turn
first. 0.38 (hit, release): a backhand from low left throws it forward and up, the left arm flung open to the side. 0.46:
the splash runs on up to the right, the chest open; 0.57: the weight comes back down. 0.67: the front foot steps back.
Main keys = wand (FORWARD mount: the arm straight at the target); variant staff (UPRIGHT mount: the hand before the hip).
`run`: on the move the arms and the waist play it alone.
Arms by wovenShields/splot.py (stormArmor/burza.py), then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.38, "release": 0.38, "run": True, "smooth": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
R, L = dict(at=(0.55, -0.62), out=10), dict(at=(-0.62, 0.08), out=30)
ROWS = [
    (0.06, "the weapon tips over to the left", "linear", [-1, 3, 0, -0.03], [-2, 5, 0], (-4, 6), dict(air=(0.37, -1.84, 0.0), out=6), dict(air=(-0.42, -1.78, 0.02), out=12)),
    (0.115, "and down, the left hand opens", None, [-3, 9, 2, -0.18], [-5, 11, 2], (-9, 14), R0, dict(air=(-0.54, -1.66, 0.06), out=22)),
    (0.18, "it dips low on the left, the weight goes on the left foot", None, [-6, 16, 5, -0.42], [-10, 16, 4], (-14, 22), R0, L),
    (0.27, "deepest: the element gathers between its head and the left palm", None, [-8, 22, 7, -0.6], [-14, 19, 6], (-18, 24), dict(air=(0.4, -1.56, 0.06), out=8), L),
    (0.335, "the right foot steps, the hips turn first, the weapon still drags low", "linear", [-6, 8, 2, -0.42], [-9, 14, 3], (-6, 10), dict(air=(0.52, -1.66, -0.5), out=9), L),
    (0.38, "HIT, RELEASE: splashed forward and up, the left arm opens", "linear", [-8, 4, -2, -0.3], [-3, 6, -3], (0, 0), R, L),
    (0.46, "the splash runs on up to the right, the chest open, the back heel up", "linear", [-3, -8, -5, -0.16], [5, -14, -8], (4, 0), R, dict(air=(-0.6, -1.66, 0.2), out=26)),
    (0.57, "the weight comes back down", None, [-3, -8, -2, -0.36], [-1, -12, -4], (0, 0), R, L),
    (0.67, "the front foot steps back", None, [-1, -2, 0, -0.1], [-2, -3, 0], (0, 0), dict(air=(0.42, -1.76, -0.28), out=8), L0),
]
RS = [dict(hand=(1.05, 0.1, -0.75), aim=(74, 40)), dict(hand=(0.88, 0.28, -0.95), aim=(38, 58)), dict(hand=(0.7, 0.38, -0.95), aim=(-5, 69)), dict(hand=(0.55, 0.28, -0.92), aim=(-24, 68)), dict(hand=(0.8, 0.22, -0.95), aim=(2, 52)),
      dict(hand=(0.9, 0.25, -1.2), aim=(36, 14)), dict(hand=(1.45, 0.65, -0.85), aim=(60, -40)), dict(hand=(1.6, 0.4, -0.45), aim=(58, -72)), dict(hand=(1.12, 0.03, -0.6), aim=(83, 0))]
RW = [dict(hand=(0.95, -0.05, -0.75), aim=(12, 14)), dict(hand=(0.55, 0.05, -1.15), aim=(-4, 42)), dict(hand=(0.0, -0.1, -1.3), aim=(-24, 60)), dict(hand=(-0.25, -0.35, -1.2), aim=(-31, 61)), dict(hand=(0.25, -0.05, -1.45), aim=(-12, 38)),
      dict(hand=(0.55, 0.9, -1.85), aim=(30, 12)), dict(hand=(1.65, 1.5, -1.0), aim=(50, -42)), dict(hand=(1.95, 0.8, -0.5), aim=(32, -65)), dict(hand=(1.08, -0.06, -0.43), aim=(8, -8))]
LS = [dict(hand=(-1.12, 0.0, -0.4)), dict(hand=(-1.35, 0.1, -0.75)), dict(hand=(-1.6, -0.1, -1.0)), dict(hand=(-1.7, -0.3, -0.95)), dict(hand=(-1.75, -0.2, -0.75)), dict(hand=(-2.15, 0.95, 0.05)),
      dict(hand=(-2.2, 1.25, 0.25)), dict(hand=(-2.0, 0.55, 0.1)), dict(hand=(-1.1, -0.1, -0.1))]
LW = LS
ARMS = {'W': {'r': [(19.7, 6.6, 6.7, 10.6, -14.9, -3.4), (38.7, 32.6, 18.7, 4.6, -39.9, -1.4), (51.7, 52.6, 30.0, 0.1, -59.7, 3.6), (56.3, 30.7, 12.3, 0.1, -59.9, -11.5), (63.3, 33.7, 21.3, 0.1, -59.9, 2.5), (103.3, 21.7, 12.3, 0.1, -59.9, 3.5), (114.3, 21.4, 17.7, 0.2, -59.6, -5.9), (101.3, 1.7, 38.3, 0.1, -59.9, -29.5), (22.3, -1.6, 4.7, 5.2, -16.6, -11.9)], 'l': [(0.7, -22.4, -13.0, 30.1, 0.3, 0.6), (23.7, -26.4, -25.0, 37.1, 0.3, 0.6), (63.5, -31.5, -23.7, 12.1, -0.4, -0.5), (75.5, -34.5, -19.7, 8.1, -1.4, -0.5), (39.7, -18.4, -31.0, 23.1, 1.3, -0.4), (16.7, 40.0, -57.9, 57.0, 1.6, -0.3), (8.6, 55.1, -74.9, 15.5, -1.6, 0.4), (-18.3, 60.0, -64.9, 38.0, 0.6, -0.3), (-25.3, 29.0, -5.9, 45.0, 1.6, 0.7)]}, 'S': {'r': [(-60.6, 109.0, 34.3, 60.4, 6.8, -28.9), (-90.5, 132.1, 37.2, 82.5, 37.8, -32.0), (-114.9, 136.0, 63.4, 115.4, 55.9, -12.2), (-104.9, 129.0, 68.4, 121.4, 59.9, -8.2), (-113.9, 128.0, 67.4, 104.4, 59.9, -8.2), (-115.9, 141.0, 46.4, 86.4, 59.9, 8.8), (-113.9, 154.0, 34.4, 69.4, 59.9, 12.8), (-118.9, 139.0, 23.4, 76.4, 59.9, 22.8), (-59.5, 114.1, 36.2, 54.5, 12.8, -20.0)], 'l': [(0.7, -22.4, -13.0, 30.1, 0.3, 0.6), (23.7, -26.4, -25.0, 37.1, 0.3, 0.6), (63.5, -31.5, -23.7, 12.1, -0.4, -0.5), (75.5, -34.5, -19.7, 8.1, -1.4, -0.5), (39.7, -18.4, -31.0, 23.1, 1.3, -0.4), (16.7, 40.0, -57.9, 57.0, 1.6, -0.3), (8.6, 55.1, -74.9, 15.5, -1.6, 0.4), (-18.3, 60.0, -64.9, 38.0, 0.6, -0.3), (-25.3, 29.0, -5.9, 45.0, 1.6, 0.7)]}}
KEYS = burza.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": burza.keys(ROWS, ARMS.get("S"))}]
