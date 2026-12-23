import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import palm  # noqa: E402

HEADER = """Counterspell v1a (animacje.counterspell, R01): "Enough!". 0.085: the shoulders turn left, the
weapon stands upright, the left palm is drawn back to the ribs, the front foot lifts. 0.16 (release): the foot stamps, the
body turns side on and the open left palm (fingers up) shoots out at the caster's face; the weapon snaps down level beside
the hip and fires. 0.20-0.27: a stop, the palm pressed a little further. 0.335: the spell is put out: the hand is wrenched
down past the hip, the knees give, the weapon comes up. 0.41: straightens.
Main keys = wand (FORWARD mount); variant staff (UPRIGHT mount). `run`: on the move the arms and the waist play it alone.
Arms by palm.py (stormArmor/burza.py), then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.2, "release": 0.16, "run": True}
RB, LF = dict(at=(0.5, 0.4), out=48), dict(at=(-0.44, -0.55), out=2)
ROWS = [
    (0.085, "windup: the palm drawn to the shoulder, the weapon upright, the front foot up", "out", [2, 12, 0, -0.06], [3, 20, 0], (0, 0),
     dict(at=(0.42, 0.2), out=30), dict(air=(-0.42, -1.66, -0.3), out=4)),
    (0.16, "RELEASE: stamp, the palm stops the caster, the weapon snaps level under it", "in", [-1, -20, 0, -0.03], [0, -32, 0], (0, 0), RB, LF),
    (0.20, "pressed a hand further", "out", [-3, -21, 0, -0.06], [-4, -33, 0], (0, 0), RB, LF),
    (0.27, "the stop: nothing moves", "linear", [-4, -21, 0, -0.07], [-5, -33, 0], (0, 0), RB, LF),
    (0.335, "snuffed: the hand wrenched down past the hip", "inOut", [-3, 2, 3, -0.4], [-9, 14, 4], (0, 0), RB, LF),
    (0.41, "straightens", "inOut", [0, 1, 0, -0.1], [-3, 4, 0], (0, 0), dict(at=(0.42, 0.2), out=24), dict(at=(-0.36, -0.2), out=4)),
]
L = [dict(hand=(-1.3, 0.85, -0.1), elb=(-1.35, 0.8, 0.7)), dict(hand=(-1.5, 1.95, -1.8)), dict(hand=(-1.52, 1.98, -1.9)), dict(hand=(-1.52, 1.95, -1.9)),
     dict(hand=(-1.45, -0.42, -0.32)), dict(hand=(-1.12, -0.12, -0.15))]
WRIST = [30, "up", "up", "up", -15, 0]
RS = [dict(hand=(1.45, 0.45, -0.55), aim=(76, -30)), dict(hand=(1.55, 0.65, 0.45), aim=(24, -20)), dict(hand=(1.55, 0.6, 0.4), aim=(20, -20)), dict(hand=(1.55, 0.58, 0.4), aim=(19, -20)),
      dict(hand=(1.4, 0.25, -0.35), aim=(46, -14)), dict(hand=(1.15, 0.0, -0.55), aim=(76, 0))]
RW = [dict(hand=(1.5, 0.95, -0.35), aim=(75, -10)), dict(hand=(1.6, 0.65, -0.1), aim=(20, -8)), dict(hand=(1.6, 0.62, -0.15), aim=(16, -8)), dict(hand=(1.6, 0.6, -0.15), aim=(15, -8)),
      dict(hand=(1.4, 0.3, -0.5), aim=(35, -5)), dict(hand=(1.12, 0.0, -0.4), aim=(14, -5))]
ARMS = {'W': {'r': [(-20.5, -130.9, 20.2, 126.5, -15.2, -9.0), (21.6, 44.6, 42.1, 51.0, -50.9, -1.0), (30.1, 56.1, 48.3, 40.4, -51.5, 1.8), (21.6, 46.6, 45.1, 59.0, -56.9, 1.0), (-36.4, -63.4, 23.1, 103.0, -17.9, 12.0), (-21.4, -14.4, 7.1, 64.0, -24.9, -4.0)], 'l': [(-17.9, -13.1, -47.4, 101.4, 0.9, 0.4), (28.7, 19.6, -105.0, 37.1, -0.7, -0.4), (7.3, 20.1, -114.5, 14.9, -0.6, -0.3), (10.3, 20.1, -114.5, 13.9, -1.6, -0.3), (-10.9, -23.8, -33.1, 51.2, -0.7, -0.4), (-15.2, -14.8, -9.7, 38.0, 0.2, 0.5)]}, 'S': {'r': [(-92.7, 41.4, 27.7, 82.2, 18.4, -13.9), (-106.9, 115.0, 54.4, 79.4, 59.9, -31.2), (-107.9, 121.0, 50.4, 79.4, 59.9, -31.2), (-109.9, 122.0, 50.4, 80.4, 59.9, -29.2), (-87.9, 74.0, 14.4, 82.4, 33.9, -26.2), (-55.9, 98.4, 29.0, 60.0, 6.8, -24.0)], 'l': [(-17.9, -13.1, -47.4, 101.4, 0.9, 0.4), (28.7, 19.6, -105.0, 37.1, -0.7, -0.4), (7.3, 20.1, -114.5, 14.9, -0.6, -0.3), (10.3, 20.1, -114.5, 13.9, -1.6, -0.3), (-10.9, -23.8, -33.1, 51.2, -0.7, -0.4), (-15.2, -14.8, -9.7, 38.0, 0.2, 0.5)]}}
KEYS = palm.keys(ROWS, ARMS.get("W"), WRIST, L)
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": palm.keys(ROWS, ARMS.get("S"), WRIST, L)}]
