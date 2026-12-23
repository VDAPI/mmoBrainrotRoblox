import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../stormArmor"))
import burza  # noqa: E402

HEADER = """Combustion v1b (animacje.combustion, R01): the linstock. A gunner lights the charge that is already there. 0.06-0.12: the
right foot steps back and out, both legs wide astride, the weapon held out to the right like a slow match. 0.19: swung round
over the fuse, the front foot feels its way out. 0.26 (hit): the head of the weapon put down low in front, its other end up behind
the right shoulder; the body leans away, the left forearm is up before the face, the face turned from the target. 0.31: the touch
holds. 0.35-0.42: it goes off: the weapon kicked up, the mage ducks deep. 0.51: looks over the arm; 0.62: stands.
Main keys = wand (FORWARD mount, low across the body); variant staff (UPRIGHT mount, head down, butt over the right shoulder).
`run`: on the move the arms and the waist play it alone.
Arms by wovenShields/splot.py (stormArmor/burza.py), then tools/anim/film/kin.py from v1b.spec.py; joints as in
Data/SkillMotions."""
META = {"recover": 0.25, "hit": 0.26, "run": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
R, L = dict(at=(0.85, 0.6), out=55), dict(at=(-0.6, -0.95), out=8)
ROWS = [
    (0.06, "the right foot steps back and out, the match tips out to the right", "linear", [2, -6, 0, -0.1], [2, -6, 0], (0, 0), dict(air=(0.62, -1.62, 0.35), out=35), L0),
    (0.12, "astride the charge, the match held out to the right, the left hand already up", "out", [4, -8, 0, -0.26], [5, -10, 0], (0, 0), R, dict(air=(-0.5, -1.66, -0.3), out=8)),
    (0.155, "on the way over", "linear", [4.5, -6, 0.5, -0.27], [5.5, -1, 1], (0, -3), R, dict(air=(-0.55, -1.66, -0.52), out=8)),
    (0.19, "swung round over the fuse, the front foot feels its way out", "inOut", [5, -4, 1, -0.28], [6, 8, 2], (0, -6), R, dict(air=(-0.58, -1.72, -0.75), out=8)),
    (0.26, "HIT: the match put down to the fuse, the body leaning away, the face turned from it", "in", [8, 6, 3, -0.34], [10, 30, 5], (0, -24), R, L),
    (0.31, "the touch holds", "linear", [8, 6, 3, -0.36], [12, 30, 6], (0, -28), R, L),
    (0.35, "it goes off: the weapon kicked up first", "in", [4, 3, 3, -0.42], [4, 18, 4], (-4, -22), R, L),
    (0.42, "ducks deep behind the arm", "out", [-2, -4, 2, -0.66], [-14, 0, 2], (-8, -14), R, L),
    (0.51, "looks over the arm, the front foot comes back", "inOut", [0, -3, 1, -0.36], [-6, 0, 1], (0, 0), R, dict(air=(-0.5, -1.74, -0.5), out=8)),
    (0.62, "stands", "inOut", [0, 0, 0, -0.07], [-1, 0, 0], (0, 0), dict(air=(0.5, -1.72, 0.2), out=20), L0),
]
RS = [dict(hand=(1.48, 0.18, -0.4), aim=(79, -40)), dict(hand=(1.55, 0.36, 0.08), aim=(62, -56)), dict(hand=(1.42, 0.4, 0.05), aim=(40, -30)), dict(hand=(1.3, 0.6, -0.3), aim=(16, 0)),
      dict(hand=(1.28, 0.85, -0.3), aim=(-38, 44)), dict(hand=(1.28, 0.82, -0.3), aim=(-40, 44)), dict(hand=(1.25, 0.7, -0.3), aim=(0, 20)), dict(hand=(1.62, 0.55, -0.05), aim=(58, -38)),
      dict(hand=(1.62, 0.22, -0.42), aim=(81, -42)), dict(hand=(1.12, 0.0, -0.55), aim=(84, 0))]
RW = [dict(hand=(1.35, 0.4, -0.6), aim=(40, -40)), dict(hand=(1.75, 1.25, -0.55), aim=(50, -55)), dict(hand=(1.45, 1.32, -0.9), aim=(36, -32)), dict(hand=(1.05, 1.2, -1.2), aim=(18, -5)),
      dict(hand=(-0.2, 0.45, -0.95), aim=(-20, 40)), dict(hand=(-0.2, 0.43, -0.95), aim=(-21, 40)), dict(hand=(0.55, 0.65, -1.3), aim=(15, -5)), dict(hand=(1.6, 1.0, -0.65), aim=(60, -55)),
      dict(hand=(1.4, 0.35, -0.55), aim=(40, -35)), dict(hand=(1.08, -0.06, -0.43), aim=(8, -8))]
LS = LW = [dict(hand=(-1.25, 0.45, -0.7)), dict(hand=(-1.5, 0.95, -0.75)), dict(hand=(-1.55, 1.1, -0.65)), dict(hand=(-1.6, 1.25, -0.5)), dict(hand=(-1.0, 1.95, -0.5), elb=(-1.7, 1.35, -0.05)),
           dict(hand=(-0.98, 1.95, -0.5), elb=(-1.7, 1.37, -0.05)), dict(hand=(-0.95, 1.85, -0.6), elb=(-1.7, 1.25, -0.1)), dict(hand=(-0.95, 1.55, -0.75), elb=(-1.65, 1.05, -0.25)),
           dict(hand=(-1.3, 0.95, -0.7)), dict(hand=(-1.08, -0.05, -0.1))]
ARMS = {'W': {'r': [(14.6, -23.4, -5.7, 55.8, -33.3, -4.9), (78.6, -38.2, -11.6, 25.4, -60.0, -23.0), (77.1, -37.7, -18.1, 12.9, -60.0, -31.0), (75.6, -37.2, -24.6, 0.4, -60.0, -39.0), (23.6, -31.2, -33.6, 0.4, -60.0, -60.0), (21.6, -31.2, -33.6, 0.4, -60.0, -60.0), (44.6, -42.2, -23.6, 20.4, -60.0, -58.0), (52.1, -77.9, -15.4, 78.3, -59.4, -59.2), (-9.4, -39.2, 2.4, 103.4, -50.0, -14.0), (-8.6, -8.8, 2.8, 49.2, -31.7, -1.9)], 'l': [(-28.3, 30.8, -14.7, 93.2, 2.6, 0.5), (-7.7, 58.4, -16.3, 116.2, 1.4, 0.1), (10.3, 48.2, 0.0, 108.5, 1.0, 0.1), (28.4, 38.0, 16.3, 100.8, 0.6, 0.0), (108.4, 15.0, 40.3, 9.8, -1.4, 1.0), (128.0, 45.9, 66.9, 8.9, -1.8, 0.5), (150.7, 76.8, 64.3, 39.2, -0.4, 0.5), (122.2, 123.9, 11.4, 98.6, 0.5, -0.0), (-8.9, 29.9, 9.4, 137.6, 1.6, 0.3), (-33.2, 21.6, -3.5, 60.6, -0.6, -0.3)]}, 'S': {'r': [(-34.7, 74.4, 43.7, 28.2, 26.4, -45.9), (-93.5, 113.3, 20.2, 69.5, 57.1, -9.0), (-108.6, 78.3, 65.3, 94.1, 59.8, -5.3), (-120.6, 77.3, 94.3, 106.1, 59.8, -0.3), (-145.5, 56.1, 147.2, 119.5, 59.8, -12.0), (-147.6, 58.3, 150.3, 119.1, 59.8, -11.3), (-136.6, 79.3, 100.3, 118.1, 58.8, -2.3), (-144.6, 72.3, 30.3, 101.1, 59.8, 11.7), (-99.1, 95.4, 32.8, 73.8, 30.7, 8.3), (-26.6, 70.8, 32.2, 42.3, -11.6, -33.0)], 'l': [(-28.3, 30.8, -14.7, 93.2, 2.6, 0.5), (-7.7, 58.4, -16.3, 116.2, 1.4, 0.1), (10.3, 48.2, 0.0, 108.5, 1.0, 0.1), (28.4, 38.0, 16.3, 100.8, 0.6, 0.0), (108.4, 15.0, 40.3, 9.8, -1.4, 1.0), (128.0, 45.9, 66.9, 8.9, -1.8, 0.5), (150.7, 76.8, 64.3, 39.2, -0.4, 0.5), (122.2, 123.9, 11.4, 98.6, 0.5, -0.0), (-8.9, 29.9, 9.4, 137.6, 1.6, 0.3), (-33.2, 21.6, -3.5, 60.6, -0.6, -0.3)]}}
KEYS = burza.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": burza.keys(ROWS, ARMS.get("S"))}]
