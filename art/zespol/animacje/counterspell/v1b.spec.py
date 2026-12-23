import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import palm  # noqa: E402

HEADER = """Counterspell v1b (animacje.counterspell, R01): the conductor's cut-off. 0.085: tall on
the left foot, both arms crossed before the chest, the weapon over the left shoulder. 0.16 (release): the arms are cut apart
to both sides, the weapon sweeps through the line of the target and fires, both feet drop into a wide squat. 0.215: the
left hand is cut down below the chest, the weapon stops a little right of the target, the body opens after it. Until 0.29: silence, nothing moves. 0.395: the arms sink.
Main keys = wand (FORWARD mount); variant staff (UPRIGHT mount). `run`: on the move the arms and the waist play it alone.
Arms by palm.py (stormArmor/burza.py), then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.21, "release": 0.16, "run": True}
RB, LF = dict(at=(1.05, 0.15), out=42), dict(at=(-0.95, 0.05), out=42)
ROWS = [
    (0.085, "windup: both arms crossed on the chest, tall on the left foot", "out", [2, 8, 2, 0.02], [-6, 16, 0], (0, 0),
     dict(air=(0.55, -1.62, 0.0), out=12), dict(at=(-0.4, 0.0), out=12)),
    (0.16, "RELEASE: both arms cut apart, the weapon through the target, both feet wide", "in", [-3, 0, 0, -0.34], [-2, 2, 0], (0, 0), RB, LF),
    (0.215, "the cut runs out to the sides", "out", [-2, -10, 0, -0.44], [5, -24, 0], (0, 0), RB, LF),
    (0.29, "silence: held", "linear", [-2, -11, 0, -0.45], [5, -25, 0], (0, 0), RB, LF),
    (0.395, "the arms sink", "inOut", [0, -2, 0, -0.16], [-2, -3, 0], (0, 0), dict(at=(0.55, 0.0), out=14), dict(at=(-0.5, 0.0), out=14)),
]
L = [dict(hand=(-0.12, 1.1, -1.22)), dict(hand=(-2.25, 0.9, -0.6)), dict(hand=(-1.95, 0.5, -0.9)), dict(hand=(-1.95, 0.48, -0.9)), dict(hand=(-1.35, -0.05, -0.2))]
WRIST = [0, 20, 40, 40, 0]
RS = [dict(hand=(0.35, 0.85, -1.05), aim=(56, 50)), dict(hand=(2.2, 1.0, -0.2), aim=(8, -28)), dict(hand=(1.95, 0.98, 0.65), aim=(14, -30)), dict(hand=(1.95, 0.95, 0.7), aim=(14, -32)),
      dict(hand=(1.35, 0.05, -0.55), aim=(66, -20))]
RW = [dict(hand=(0.2, 1.0, -1.15), aim=(30, 80)), dict(hand=(1.9, 1.0, -0.85), aim=(4, 5)), dict(hand=(2.3, 0.95, -0.35), aim=(5, -16)), dict(hand=(2.3, 0.95, -0.35), aim=(5, -16)),
      dict(hand=(1.3, 0.05, -0.5), aim=(14, -15))]
ARMS = {'W': {'r': [(8.9, 36.5, 34.1, 94.7, -60.0, 2.8), (8.8, 1.4, 84.2, 64.1, -59.9, 6.5), (7.2, 62.7, 85.9, 11.0, -53.9, 2.1), (7.8, 61.4, 85.2, 17.1, -56.9, 3.5), (6.8, -11.6, 9.2, 46.1, -36.9, -7.5)], 'l': [(79.7, -67.0, -15.9, 4.0, -0.4, 0.7), (47.8, 23.1, -48.1, 41.9, 1.3, -0.9), (12.2, 70.9, -49.7, 68.2, 1.7, 0.3), (7.7, 71.3, -54.8, 68.5, 0.8, -0.5), (-22.7, 42.2, -12.8, 58.3, 0.3, -0.4)]}, 'S': {'r': [(-125.7, 177.5, 23.5, 90.9, 59.8, 7.9), (-155.9, 49.0, 61.4, 89.4, 59.9, -21.2), (-165.9, 73.0, 75.4, 85.4, 59.9, -8.2), (-160.6, 77.0, 68.3, 87.4, 59.8, -15.9), (-51.2, 83.4, 45.2, 44.1, 37.1, -39.5)], 'l': [(79.7, -67.0, -15.9, 4.0, -0.4, 0.7), (47.8, 23.1, -48.1, 41.9, 1.3, -0.9), (12.2, 70.9, -49.7, 68.2, 1.7, 0.3), (7.7, 71.3, -54.8, 68.5, 0.8, -0.5), (-22.7, 42.2, -12.8, 58.3, 0.3, -0.4)]}}
KEYS = palm.keys(ROWS, ARMS.get("W"), WRIST)
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": palm.keys(ROWS, ARMS.get("S"), WRIST)}]
