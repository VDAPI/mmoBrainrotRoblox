import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../stormArmor"))
import burza  # noqa: E402

HEADER = """Seal Cage v1a (animacje.sealCage, R01): the gate. 0.065-0.205: both arms and the left foot swing wide open. 0.34
(hit): the foot stamps in front and the two wings slam shut, the left hand landing on the weapon, held slanting across the
front. 0.42: pressed shut. 0.52: the bolt drops: the weapon tipped level across the gate. 0.68-0.80: up, the foot back.
Main keys = wand (FORWARD mount), variant staff (UPRIGHT mount). Arms by wovenShields/splot.py (stormArmor/burza.py), then
tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.34, "lock": True, "smooth": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
R, L = dict(at=(0.42, 0.25), out=38), dict(at=(-0.62, -1.15), out=4)
ROWS = [
    (0.065, "the hands part, the knees give", "linear", [1, -3, 0, -0.12], [1, -4, 0], (0, 0), R0, L0),
    (0.135, "the gate opens: both arms sweep out, the left foot lifts to the side", "linear", [3, -8, -3, -0.12], [6, -7, -2], (2, 0), dict(at=(0.4, 0.1), out=25), dict(air=(-0.85, -1.6, -0.05), out=30)),
    (0.205, "wide open on the right leg, the left foot up", None, [5, -10, -6, -0.1], [11, -10, -4], (4, 0), R, dict(air=(-1.15, -1.3, -0.25), out=35)),
    (0.34, "HIT: the foot stamps in front, the two wings of the gate slam shut on the weapon", "in", [-7, 12, 0, -0.55], [-13, 12, 2], (-6, 0), R, L),
    (0.42, "pressed shut", "out", [-8, 14, 0, -0.58], [-16, 14, 2], (-7, 0), R, L),
    (0.52, "the bolt drops: the weapon tipped level across the gate", None, [-8, 14, 0, -0.58], [-15, 10, 3], (-6, 0), R, L),
    (0.68, "comes up, the foot leaves", None, [-1, 4, 0, -0.16], [-4, 2, 0], (0, 0), dict(at=(0.4, 0.12), out=22), dict(air=(-0.5, -1.62, -0.6), out=8)),
    (0.8, "stands", None, [0, 0, 0, -0.05], [-1, 0, 0], (0, 0), R0, dict(air=(-0.4, -1.85, -0.12), out=6)),
]
RS = [dict(hand=(1.35, 0.3, -0.7), aim=(82, -20)), dict(hand=(1.8, 0.4, -0.2), aim=(84, 0)), dict(hand=(2.05, 0.65, 0.15), aim=(80, 60)),
      dict(hand=(0.3, 0.35, -1.3), aim=(38, 80)), dict(hand=(0.2, 0.2, -1.3), aim=(34, 82)), dict(hand=(0.45, 0.42, -1.38), aim=(6, 82)),
      dict(hand=(0.95, 0.25, -0.95), aim=(80, 40)), dict(hand=(1.1, 0.0, -0.6), aim=(83, 0))]
RW = [dict(hand=(1.35, 0.25, -0.7), aim=(20, -25)), dict(hand=(2.05, 0.95, -0.35), aim=(38, -60)), dict(hand=(2.35, 1.6, 0.05), aim=(48, -85)),
      dict(hand=(0.0, 0.7, -1.3), aim=(24, 72)), dict(hand=(-0.05, 0.55, -1.3), aim=(20, 75)), dict(hand=(-0.05, 0.45, -1.3), aim=(-2, 80)),
      dict(hand=(0.9, 0.2, -1.0), aim=(35, 10)), dict(hand=(1.08, -0.06, -0.43), aim=(8, -8))]
OPEN = [dict(hand=(-1.35, 0.3, -0.7)), dict(hand=(-2.0, 0.95, -0.35)), dict(hand=(-2.35, 1.55, 0.05))]
END = [dict(hand=(-1.1, 0.35, -0.9)), dict(hand=(-1.03, -0.1, -0.25))]
LS = OPEN + [dict(hand=(-0.6, 1.1, -1.35)), dict(hand=(-0.65, 0.9, -1.35)), dict(hand=(-0.72, 0.54, -1.5))] + END
LW = OPEN + [dict(hand=(-0.65, 1.0, -1.48)), dict(hand=(-0.7, 0.8, -1.48)), dict(hand=(-0.75, 0.48, -1.42))] + END
ARMS = {'W': {'r': [(28.3, -17.8, -0.3, 30.8, -41.3, 4.9), (73.9, -25.7, 15.9, 20.0, -59.8, -6.6), (113.6, -14.2, 23.4, 0.4, -60.0, 7.0), (37.6, 53.8, 64.4, 71.4, -60.0, -60.0), (35.6, 52.8, 63.4, 71.4, -60.0, -60.0), (14.6, 77.8, 91.4, 48.4, -60.0, -60.0), (12.6, 0.8, 5.4, 58.4, -31.0, -11.0), (-0.0, -8.2, 1.3, 36.2, -26.9, 3.8)], 'l': [(-13.7, 26.4, -13.3, 74.2, 1.4, 0.1), (11.0, 62.8, -41.2, 68.9, 1.4, -0.7), (67.3, 66.4, -45.3, 26.2, -1.6, 0.1), (111.3, 13.4, 49.7, 16.2, -0.6, 0.1), (106.3, 13.2, 53.7, 18.8, -0.3, -0.1), (85.3, -8.6, 28.7, 23.2, -1.6, 0.1), (9.7, 5.3, 3.2, 65.5, 1.8, -0.5), (-14.0, 4.8, -2.2, 38.9, -0.6, 0.3)]}, 'S': {'r': [(-11.7, 63.4, 51.7, 23.2, -5.6, -59.9), (-83.5, 96.1, 39.2, 45.5, 44.8, -19.0), (-117.0, 124.6, 10.2, 65.2, 47.6, -21.4), (-153.0, 179.6, 32.2, 108.2, 59.6, -8.4), (-143.5, 179.1, 30.2, 102.5, 59.8, -13.0), (-160.7, 159.5, 46.5, 115.9, 59.8, -23.1), (-93.7, 138.5, 37.5, 67.9, 27.8, -3.1), (-49.5, 109.1, 29.2, 48.5, 8.8, -22.0)], 'l': [(-15.7, 23.4, -16.3, 76.2, 0.4, 0.1), (-13.3, 46.6, -71.0, 68.1, 2.3, -0.4), (-16.7, 40.2, -96.3, 29.8, -1.3, -0.1), (-30.2, -78.0, -148.6, 38.3, -1.3, -0.1), (1.1, -115.9, -115.4, 32.3, -0.4, 0.8), (7.1, -108.9, -99.4, 30.3, -1.4, -0.2), (-19.9, -43.9, -55.4, 70.3, 0.6, -0.2), (-20.1, -36.9, -9.1, 40.5, -0.2, -0.5)]}}
KEYS = burza.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": burza.keys(ROWS, ARMS.get("S"))}]
