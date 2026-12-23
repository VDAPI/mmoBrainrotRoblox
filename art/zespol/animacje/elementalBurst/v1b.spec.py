import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../stormArmor"))
import burza  # noqa: E402

HEADER = """Elemental Burst v1b (animacje.elementalBurst, R01): the dart. 0.055-0.115: the weapon leans in and the left hand picks
the element off its head. 0.20-0.28: carried back over the left shoulder, the body leans back on the left foot, the front
knee comes up. 0.335: the right foot lands, the elbow leads. 0.38 (hit, release): the left arm whips over the top straight
at the target, the body one slant from the lifted back foot to the hand. 0.45: the arm runs on down in front, the back leg
swings up behind. 0.57: caught on the front foot. 0.68: the front foot steps back.
Main keys = wand (FORWARD mount: held low by the right hip); variant staff (UPRIGHT mount: stands by the right foot, the
body goes past it). `run`: on the move the arms and the waist play it alone.
Arms by wovenShields/splot.py (stormArmor/burza.py), then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.38, "release": 0.38, "run": True, "smooth": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
R, L = dict(at=(0.5, -0.75), out=8), dict(at=(-0.52, 0.12), out=34)
ROWS = [
    (0.055, "the weapon leans in, the left hand rises", "linear", [-1, -3, 0, -0.03], [0, -5, 0], (6, 0), dict(air=(0.36, -1.84, 0.0), out=6), dict(air=(-0.4, -1.8, 0.05), out=12)),
    (0.115, "the weapon's head tips in, the left hand picks the spark off it", None, [-1, -6, 0, -0.08], [2, -10, 0], (12, 0), R0, dict(air=(-0.46, -1.68, 0.12), out=22)),
    (0.20, "carried back over the left shoulder, the weight on the back foot", None, [3, 16, 5, -0.24], [8, 18, 5], (2, 0), dict(air=(0.42, -1.6, -0.3), out=8), L),
    (0.28, "drawn as far as it goes, the front knee up", None, [5, 24, 7, -0.3], [11, 24, 6], (2, 0), dict(air=(0.44, -1.42, -0.5), out=8), L),
    (0.335, "the front foot lands, the hips turn, the elbow leads", "linear", [-2, 6, -2, -0.3], [6, 14, -2], (0, 0), R, dict(air=(-0.74, -1.52, 0.26), out=34)),
    (0.38, "HIT, RELEASE: the left arm whips over the top, straight at the target", "linear", [-13, -12, -9, -0.36], [-10, -18, -10], (0, 0), R, dict(air=(-1.0, -1.5, 0.75), out=30)),
    (0.45, "the arm runs on down across the body, the back foot dragged off the ground", "out", [-18, -18, -9, -0.44], [-17, -24, -9], (0, 0), R, dict(air=(-1.0, -1.32, 0.93), out=26)),
    (0.56, "caught on the front foot", None, [-8, -10, -3, -0.34], [-9, -12, -3], (0, 0), R, dict(air=(-0.68, -1.52, 0.32), out=20)),
    (0.68, "the front foot steps back", None, [-2, -2, 0, -0.1], [-3, -3, 0], (0, 0), dict(air=(0.42, -1.76, -0.3), out=8), L0),
]
RS = [dict(hand=(1.08, 0.08, -0.7), aim=(76, 25)), dict(hand=(0.95, 0.25, -0.95), aim=(66, 48)), dict(hand=(1.2, 0.0, -0.8), aim=(78, 10)), dict(hand=(1.3, -0.1, -0.75), aim=(80, 10)), dict(hand=(1.3, -0.12, -0.75), aim=(82, -20)),
      dict(hand=(1.45, -0.12, -0.65), aim=(80, -45)), dict(hand=(1.58, -0.12, -0.55), aim=(77, -55)), dict(hand=(1.45, -0.06, -0.6), aim=(79, -45)), dict(hand=(1.12, 0.03, -0.6), aim=(83, 0))]
RW = [dict(hand=(0.9, 0.2, -0.8), aim=(28, 14)), dict(hand=(0.55, 0.9, -1.1), aim=(55, 35)), dict(hand=(1.3, 0.35, -0.85), aim=(28, -30)), dict(hand=(1.5, 0.1, -0.5), aim=(14, -50)), dict(hand=(1.55, 0.05, -0.35), aim=(5, -48)),
      dict(hand=(1.65, -0.05, 0.1), aim=(-5, -40)), dict(hand=(1.55, 0.0, 0.4), aim=(-8, -50)), dict(hand=(1.4, 0.0, 0.0), aim=(0, -40)), dict(hand=(1.08, -0.06, -0.43), aim=(8, -8))]
LS = [dict(hand=(-0.95, 0.55, -1.15)), dict(hand=(-0.2, 1.95, -1.15)), dict(hand=(-1.6, 2.35, 0.1), elb=(-1.65, 1.65, 0.0)), dict(hand=(-1.6, 2.45, 0.35), elb=(-1.65, 1.7, 0.3)), dict(hand=(-1.5, 2.5, 0.05), elb=(-1.5, 1.85, -0.2)),
      dict(hand=(-0.85, 1.5, -2.3)), dict(hand=(-0.35, 0.45, -2.35)), dict(hand=(-0.5, -0.05, -1.4)), dict(hand=(-1.0, -0.1, -0.3))]
LW = LS
ARMS = {'W': {'r': [(23.3, 21.4, 5.7, 29.2, -23.6, 5.1), (47.1, 45.8, 15.8, 47.1, -38.8, -0.7), (-6.7, -67.2, 12.4, 67.9, -46.6, 5.5), (1.0, -95.8, 31.6, 41.5, -40.8, 2.4), (-19.0, -80.8, 27.6, 90.5, -59.8, -7.6), (-24.0, -37.8, 36.6, 121.5, -59.8, -21.6), (-35.0, -43.1, 35.9, 138.9, -59.8, -0.5), (-27.0, -26.1, 10.9, 106.9, -59.8, -0.5), (-3.6, -3.8, 2.8, 49.2, -32.7, -2.9)], 'l': [(11.3, 10.5, 2.5, 63.9, 1.8, -0.1), (75.3, -7.5, 18.5, 65.9, -0.2, -0.1), (124.5, 0.5, 1.3, 19.1, -1.4, -0.5), (127.8, 1.9, 9.3, 6.4, -0.8, -0.2), (132.5, 22.5, -13.7, 20.1, 0.6, -0.5), (92.3, 38.5, -23.5, 20.9, -1.2, -0.1), (51.3, 42.5, -13.5, 53.9, -0.2, -0.1), (13.3, 6.6, 4.2, 59.6, -0.4, -0.5), (-21.2, 5.1, -2.1, 48.9, 0.3, 0.1)]}, 'S': {'r': [(33.3, -8.6, -6.3, 11.2, -54.6, 13.1), (47.7, -14.4, -24.0, 0.1, -59.7, 34.6), (17.3, -40.6, 16.7, 0.2, -43.6, -10.9), (-18.7, -11.8, 24.7, 4.8, -12.3, -39.1), (-61.6, 30.2, 53.7, 77.7, -6.8, -32.8), (-48.6, 61.5, 115.1, 57.1, 31.7, -47.2), (-32.6, 67.5, 119.1, 52.1, 36.7, -57.2), (-53.6, 58.5, 92.1, 59.1, 24.7, -32.2), (-45.6, 81.2, 47.7, 59.7, -2.8, -32.8)], 'l': [(11.3, 10.5, 2.5, 63.9, 1.8, -0.1), (75.3, -7.5, 18.5, 65.9, -0.2, -0.1), (124.5, 0.5, 1.3, 19.1, -1.4, -0.5), (127.8, 1.9, 9.3, 6.4, -0.8, -0.2), (132.5, 22.5, -13.7, 20.1, 0.6, -0.5), (92.3, 38.5, -23.5, 20.9, -1.2, -0.1), (51.3, 42.5, -13.5, 53.9, -0.2, -0.1), (13.3, 6.6, 4.2, 59.6, -0.4, -0.5), (-21.2, 5.1, -2.1, 48.9, 0.3, 0.1)]}}
KEYS = burza.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": burza.keys(ROWS, ARMS.get("S"))}]
