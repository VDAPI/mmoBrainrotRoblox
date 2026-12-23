import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../stormArmor"))
import burza  # noqa: E402

HEADER = """Combustion v1b (animacje.combustion, R01): the linstock. A gunner lights the charge that is already there. 0.06-0.12: side
on, the left leg planted straight far behind, the weapon raised high like a slow match. 0.19: held above the fuse, the front
foot feels its way out. 0.26 (hit): the weapon lowered level at the target at arm's length, the body leaning well away from
it on stiff legs. 0.31: the touch holds. 0.35-0.42: it goes off: the weapon kicked up, the mage ducks behind the left
forearm. 0.51: looks over the arm; 0.62: stands.
Main keys = wand (FORWARD mount, on the outstretched arm); variant staff (UPRIGHT mount, level at the ribs).
`run`: on the move the arms and the waist play it alone.
Arms by wovenShields/splot.py (stormArmor/burza.py), then tools/anim/film/kin.py from v1b.spec.py; joints as in
Data/SkillMotions."""
META = {"recover": 0.25, "hit": 0.26, "run": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
R = dict(at=(-0.25, -0.9), out=4)


def back(y):
    """The left foot behind on a straight leg (y: its ankle, so the sole stands on the ground)."""
    return dict(air=(0.0, y, 1.22), out=105)


ROWS = [
    (0.06, "side on, the left foot goes back, the weapon rises", "linear", [2, 12, 0, -0.08], [2, 12, 0], (0, 0), R0, dict(air=(-0.22, -1.5, 0.55), out=50)),
    (0.12, "the weapon high like a gunner's match, the left leg planted straight behind", "out", [5, 28, 2, -0.14], [5, 24, 0], (0, 0), dict(air=(0.22, -1.68, -0.25), out=2), back(-1.77)),
    (0.19, "held above the fuse, the front foot feels its way out", "inOut", [7, 36, 4, -0.18], [8, 26, 5], (0, 0), dict(air=(-0.05, -1.68, -0.65), out=2), back(-1.84)),
    (0.26, "HIT: the match lowered to the fuse at arm's length, on stiff legs, the body leaning away", "in", [9, 38, 6, -0.22], [14, 24, 10], (0, 0), R, back(-1.83)),
    (0.31, "the touch holds", "linear", [9, 38, 6.5, -0.23], [15, 24, 11], (0, 0), R, back(-1.83)),
    (0.35, "it goes off: the weapon kicked up first", "in", [4, 31, 4, -0.32], [4, 18, 7], (-1, 0), R, back(-1.75)),
    (0.42, "ducks deep behind the arm", "out", [-2, 20, 0, -0.56], [-12, 8, 0], (-4, 0), R, back(-1.64)),
    (0.51, "looks over the arm, the front foot comes back", "inOut", [1, 12, 1, -0.3], [-5, 6, 1], (0, 0), dict(air=(0.1, -1.72, -0.5), out=4), back(-1.68)),
    (0.62, "stands", "inOut", [0, 3, 0, -0.07], [-1, 2, 0], (0, 0), R0, dict(air=(-0.32, -1.58, 0.25), out=22)),
]
RS = [dict(hand=(1.2, 0.35, -0.8), aim=(82, 0)), dict(hand=(1.05, 0.95, -1.1), aim=(76, 0)), dict(hand=(0.95, 1.2, -1.2), aim=(60, 5)),
      dict(hand=(0.95, 0.3, -1.0), aim=(-4, 14)), dict(hand=(0.95, 0.28, -1.0), aim=(-6, 14)), dict(hand=(1.15, 0.45, -0.85), aim=(30, 2)), dict(hand=(1.45, 0.6, -0.5), aim=(66, -40)),
      dict(hand=(1.35, 0.2, -0.6), aim=(74, -25)), dict(hand=(1.12, 0.0, -0.55), aim=(84, 0))]
RW = [dict(hand=(1.05, 0.4, -0.9), aim=(45, 0)), dict(hand=(0.8, 1.6, -1.6), aim=(80, 0)), dict(hand=(0.45, 1.9, -1.75), aim=(75, 5)),
      dict(hand=(0.15, 0.75, -1.65), aim=(6, 6)), dict(hand=(0.15, 0.72, -1.63), aim=(3, 6)), dict(hand=(0.75, 0.95, -1.45), aim=(38, -8)), dict(hand=(1.5, 0.9, -0.6), aim=(70, -30)),
      dict(hand=(1.35, 0.35, -0.7), aim=(40, -20)), dict(hand=(1.08, -0.06, -0.43), aim=(8, -8))]
LS = LW = [dict(hand=(-1.15, 0.3, -0.3)), dict(hand=(-1.45, 0.4, 0.4)), dict(hand=(-1.6, 0.5, 0.7)), dict(hand=(-1.45, 0.45, 0.95)),
           dict(hand=(-1.45, 0.45, 0.95)), dict(hand=(-1.55, 0.95, 0.3)), dict(hand=(-0.95, 1.55, -0.7), elb=(-1.65, 1.05, -0.25)),
           dict(hand=(-1.3, 0.95, -0.7)), dict(hand=(-1.08, -0.05, -0.1))]
ARMS = {'W': {'r': [(-23.0, -31.4, 6.8, 88.2, -23.3, 5.2), (48.5, -51.2, 10.5, 86.7, -60.0, -0.7), (79.5, -47.2, 7.5, 39.7, -60.0, 4.3), (41.3, -70.3, -15.5, 0.5, -59.9, -13.4), (37.7, -67.4, -12.3, 0.6, -59.9, -18.4), (21.7, -58.4, 11.7, 66.6, -59.9, -59.4), (7.7, -119.4, 5.7, 128.6, -59.9, 6.6), (-27.3, -56.4, 11.7, 107.6, -36.9, 3.6), (-13.5, -14.2, 3.5, 50.7, -28.0, -1.7)], 'l': [(-6.0, -16.1, -10.5, 63.0, 1.1, 0.3), (1.7, -11.4, -23.3, 62.6, 0.1, 0.6), (15.7, -14.4, -32.3, 56.6, -0.9, -0.4), (-0.3, -3.4, -40.3, 80.6, 0.1, -0.4), (-3.4, -5.3, -46.2, 83.9, -0.6, -0.2), (4.3, -27.3, -83.5, 88.5, 2.1, -0.4), (38.3, -84.5, -126.5, 80.9, -1.2, -0.1), (12.6, -18.3, -56.2, 98.9, 0.4, -0.2), (-27.3, -10.4, -7.3, 53.6, 0.1, -0.4)]}, 'S': {'r': [(-85.6, 92.0, 26.3, 85.4, 8.8, -9.9), (-144.6, 83.3, 23.3, 114.1, 44.8, 2.7), (-140.9, 57.9, 55.6, 101.4, 59.9, 10.4), (-146.6, -10.7, 149.3, 89.1, 59.8, 1.7), (-146.9, -16.1, 149.6, 88.4, 59.9, -4.6), (-131.6, 1.3, 123.3, 78.1, 59.8, 9.7), (-143.8, 38.2, 31.9, 100.9, 59.5, 15.7), (-93.6, 79.0, 30.3, 89.4, 18.8, -0.9), (-55.6, 106.0, 24.3, 60.4, 0.8, -16.9)], 'l': [(-6.0, -16.1, -10.5, 63.0, 1.1, 0.3), (1.7, -11.4, -23.3, 62.6, 0.1, 0.6), (15.7, -14.4, -32.3, 56.6, -0.9, -0.4), (-0.3, -3.4, -40.3, 80.6, 0.1, -0.4), (-3.4, -5.3, -46.2, 83.9, -0.6, -0.2), (4.3, -27.3, -83.5, 88.5, 2.1, -0.4), (38.3, -84.5, -126.5, 80.9, -1.2, -0.1), (12.6, -18.3, -56.2, 98.9, 0.4, -0.2), (-27.3, -10.4, -7.3, 53.6, 0.1, -0.4)]}}
KEYS = burza.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": burza.keys(ROWS, ARMS.get("S"))}]
