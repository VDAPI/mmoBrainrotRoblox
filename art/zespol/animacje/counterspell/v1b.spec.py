import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import palm  # noqa: E402

HEADER = """Counterspell v1b (animacje.counterspell, R01): the conductor's cut-off. 0.085: tall on
the left foot, both arms crossed before the chest, the weapon over the left shoulder. 0.16 (release): the arms are cut apart
to both sides, the weapon sweeps through the line of the target and fires, both feet drop into a wide squat. 0.215: the
sweep runs out to the right, the body opens after it. Until 0.29: silence, nothing moves. 0.395: the arms sink.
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
L = [dict(hand=(-0.12, 1.1, -1.22)), dict(hand=(-2.3, 1.05, -0.5)), dict(hand=(-2.2, 1.05, -0.75)), dict(hand=(-2.2, 1.03, -0.75)), dict(hand=(-1.35, -0.05, -0.2))]
WRIST = [0, 20, 40, 40, 0]
RS = [dict(hand=(0.35, 0.85, -1.05), aim=(56, 60)), dict(hand=(2.2, 1.0, -0.2), aim=(8, 8)), dict(hand=(1.95, 0.98, 0.65), aim=(14, -30)), dict(hand=(1.95, 0.95, 0.7), aim=(14, -32)),
      dict(hand=(1.35, 0.05, -0.55), aim=(66, -20))]
RW = [dict(hand=(0.2, 1.0, -1.15), aim=(30, 80)), dict(hand=(1.9, 1.0, -0.85), aim=(4, 5)), dict(hand=(2.3, 0.95, -0.3), aim=(4, -40)), dict(hand=(2.3, 0.95, -0.3), aim=(4, -40)),
      dict(hand=(1.3, 0.05, -0.5), aim=(14, -15))]
ARMS = {'W': {'r': [(8.9, 36.5, 34.1, 94.7, -60.0, 2.8), (8.8, 1.4, 84.2, 64.1, -59.9, 6.5), (12.0, 62.9, 85.5, 0.0, -59.9, 6.3), (12.9, 64.1, 85.0, 0.7, -60.0, 8.7), (6.8, -11.6, 9.2, 46.1, -36.9, -7.5)], 'l': [(79.7, -67.0, -15.9, 4.0, -0.4, 0.7), (51.5, 18.9, -58.5, 38.4, 1.4, -0.6), (34.4, 50.1, -80.4, 40.4, 1.4, -0.1), (21.4, 58.6, -84.7, 48.8, 0.8, 0.3), (-21.3, 44.1, -12.1, 56.6, 1.3, -0.3)]}, 'S': {'r': [(-121.2, 166.8, 39.0, 82.8, 59.3, 8.9), (-140.9, 61.0, 49.4, 65.4, 59.9, -40.2), (-159.5, 75.1, 67.2, 85.5, 59.8, -18.0), (-148.9, 83.0, 50.4, 86.4, 59.9, -35.2), (-51.2, 83.4, 45.2, 44.1, 37.1, -39.5)], 'l': [(79.7, -67.0, -15.9, 4.0, -0.4, 0.7), (51.5, 18.9, -58.5, 38.4, 1.4, -0.6), (34.4, 50.1, -80.4, 40.4, 1.4, -0.1), (21.4, 58.6, -84.7, 48.8, 0.8, 0.3), (-21.3, 44.1, -12.1, 56.6, 1.3, -0.3)]}}
KEYS = palm.keys(ROWS, ARMS.get("W"), WRIST)
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": palm.keys(ROWS, ARMS.get("S"), WRIST)}]
