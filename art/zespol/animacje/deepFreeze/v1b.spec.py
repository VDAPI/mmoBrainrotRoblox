import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../stormArmor")]
import burza  # noqa: E402
import wieko  # noqa: E402

HEADER = """Deep Freeze v1b (animacje.deepFreeze, R01): the breath of frost. 0.07-0.15: down on the right leg, the cupped left
hand at the lips. 0.25: breathes in: leaning back, the chest open, the front foot off the ground. 0.34 (hit): blows the
frost off the palm at the target: tipped far over the left leg, the right one straight out behind. 0.42-0.52: frozen on
one leg. 0.64-0.82: the leg comes down, stands.
Main keys = wand (FORWARD mount); variant staff (UPRIGHT mount). `run`: on the move the arms and the waist play it alone.
Arms by wovenShields/splot.py (stormArmor/burza.py) and wieko.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in
Data/SkillMotions."""
META = {"recover": 0.28, "hit": 0.34, "run": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
R1 = dict(air=(0.34, -1.95, 0.0), out=4)
RB, LF = dict(at=(0.42, 0.4), out=22), dict(at=(-0.2, -0.4), out=6)
ROWS = [
    (0.07, "the hand comes up, the right foot goes back", "linear", [-2, 0, 0, -0.1], [-3, 0, 0], (0, 0), dict(air=(0.42, -1.55, 0.25), out=18), L0),
    (0.15, "down on the right leg, the cupped hand at the lips", "out", [4, -6, 0, -0.26], [0, -8, 0], (-6, 0), RB, dict(air=(-0.32, -1.75, -0.4), out=6)),
    (0.25, "breathes in: rises, the chest wide open, the front foot off the ground", "inOut", [11, -10, 0, -0.06], [16, -9, 0], (12, 0), RB, dict(air=(-0.32, -1.45, -0.8), out=6)),
    (0.34, "HIT: blown off the palm at the target, tipped over the left leg, the right one straight out behind", "in", [-26, 0, 0, -0.1], [-21, 0, 0], (0, 0), dict(air=(0.56, -0.8, 1.73), out=10), LF),
    (0.42, "frozen on one leg while the breath runs out", "out", [-28, 1, 0, -0.1], [-23, 1, 0], (0, 0), dict(air=(0.57, -0.72, 1.76), out=10), LF),
    (0.52, "still", "linear", [-28, 1, 0, -0.1], [-23, 1, 0], (0, 0), dict(air=(0.57, -0.72, 1.76), out=10), LF),
    (0.64, "the leg comes down", "inOut", [-10, 0, 0, -0.18], [-9, 0, 0], (0, 0), dict(air=(0.42, -1.4, 0.6), out=12), LF),
    (0.74, "comes up", "inOut", [-2, 0, 0, -0.02], [-3, 0, 0], (0, 0), dict(air=(0.34, -1.8, 0.05), out=4), dict(air=(-0.32, -1.86, -0.2), out=6)),
    (0.82, "stands", "inOut", [0, 0, 0, 0.0], [0, 0, 0], (0, 0), R1, dict(air=(-0.34, -1.95, 0.0), out=4)),
]
RS = [dict(hand=(1.35, 0.0, -0.4), aim=(82, -10)), dict(hand=(1.55, 0.1, 0.0), aim=(80, -30)), dict(hand=(1.6, 0.15, 0.1), aim=(78, -30)),
      dict(hand=(1.6, 0.25, -0.7), aim=(68, -20)), dict(hand=(1.6, 0.2, -0.75), aim=(66, -20)), dict(hand=(1.6, 0.2, -0.75), aim=(66, -20)),
      dict(hand=(1.4, 0.05, -0.6), aim=(74, -15)), dict(hand=(1.2, 0.0, -0.55), aim=(82, -5)), dict(hand=(1.12, 0.0, -0.55), aim=(84, 0))]
RW = [dict(hand=(1.35, 0.1, -0.4), aim=(20, -20)), dict(hand=(1.6, 0.25, 0.0), aim=(45, -40)), dict(hand=(1.65, 0.3, 0.05), aim=(50, -40)),
      dict(hand=(1.85, 0.5, -0.9), aim=(25, -20)), dict(hand=(1.85, 0.45, -0.95), aim=(22, -20)), dict(hand=(1.85, 0.45, -0.95), aim=(22, -20)),
      dict(hand=(1.5, 0.1, -0.7), aim=(18, -15)), dict(hand=(1.2, 0.0, -0.5), aim=(12, -10)), dict(hand=(1.08, -0.06, -0.43), aim=(8, -8))]
LS = LW = [dict(hand=(-0.95, 0.8, -0.9)), dict(hand=(-0.55, 1.4, -1.05), elb=(-1.4, 0.8, -0.6)), dict(hand=(-0.65, 1.8, -0.75), elb=(-1.55, 1.2, -0.3)),
           dict(hand=(-0.95, 1.1, -2.25)), dict(hand=(-0.95, 1.05, -2.35)), dict(hand=(-0.95, 1.05, -2.35)),
           dict(hand=(-1.25, 0.5, -1.2)), dict(hand=(-1.15, 0.1, -0.55)), dict(hand=(-1.05, -0.05, -0.2))]
CUP, OPEN = (0.4, 0.55, -0.7), (0.05, 0.4, -0.9)
FINGERS = [(0.2, 0.2, -0.95), CUP, CUP, OPEN, OPEN, OPEN, (-0.1, -0.2, -0.95), (0, -0.8, -0.6), (0, -0.98, -0.2)]
LEFT = [(0, None), (1, 0), (2, 1), (3, 2), (4, 3), (5, 4), (6, 5), (8, None), (7, (6, 8))]
RIGHT = {"forward": [], "upright": []}
ARMS = {'W': {'r': [(-15.2, -26.2, 7.7, 69.1, -28.7, 7.5), (-14.0, -39.3, 14.0, 87.5, -30.0, 3.5), (-3.7, -22.2, 17.4, 55.9, -26.6, 1.5), (12.6, -64.8, 8.4, 105.1, -50.5, -0.8), (12.4, -67.5, 7.1, 107.1, -53.3, 0.8), (12.3, -67.7, 7.3, 104.9, -51.4, 0.4), (-2.4, -27.4, 12.3, 79.8, -40.3, 0.1), (-8.7, -12.8, 5.7, 59.8, -34.3, 0.9), (3.4, -8.0, 3.3, 26.8, -22.4, -4.0)], 'l': [(-9.7, -3.6, -10.3, 109.2, -0.6, 0.1), (23.7, -27.4, -60.3, 100.6, 0.1, 0.6), (11.0, -33.2, -77.2, 86.9, 0.4, 0.3), (17.3, -54.9, -143.5, 52.9, 0.4, -0.3), (13.3, -66.9, -147.5, 40.9, -1.6, -0.3), (14.1, -65.2, -147.2, 43.1, -0.8, -0.7), (-10.4, -11.9, -70.8, 92.3, -0.1, -0.2), (-25.9, -19.2, -24.2, 70.1, -0.8, 0.3), (-21.7, -5.6, -5.3, 46.2, -0.6, 0.1)]}, 'S': {'r': [(-31.2, 42.8, 33.7, 50.1, -13.7, -31.5), (-73.5, 71.1, 45.2, 67.5, 18.8, -23.0), (-57.0, 118.7, 7.1, 38.5, 43.6, -33.0), (-118.0, 110.7, 3.1, 96.5, 17.6, 28.0), (-118.0, 111.7, -3.9, 96.5, 20.6, 28.0), (-118.0, 110.7, -0.9, 96.5, 19.6, 29.0), (-90.0, 115.7, 23.1, 78.5, 11.6, 5.0), (-52.5, 93.1, 33.2, 55.5, 3.8, -21.0), (-27.2, 65.8, 30.7, 48.1, -18.7, -32.5)], 'l': [(-9.7, -3.6, -10.3, 109.2, -0.6, 0.1), (23.7, -27.4, -60.3, 100.6, 0.1, 0.6), (11.0, -33.2, -77.2, 86.9, 0.4, 0.3), (17.3, -54.9, -143.5, 52.9, 0.4, -0.3), (13.3, -66.9, -147.5, 40.9, -1.6, -0.3), (14.1, -65.2, -147.2, 43.1, -0.8, -0.7), (-10.4, -11.9, -70.8, 92.3, -0.1, -0.2), (-25.9, -19.2, -24.2, 70.1, -0.8, 0.3), (-21.7, -5.6, -5.3, 46.2, -0.6, 0.1)]}}


def keys(arms, mode):
    out = burza.keys(ROWS, arms)
    if arms:
        wieko.left(out, LW, FINGERS, LEFT)
        wieko.right(out, RS if mode == "upright" else RW, mode, RIGHT[mode])
    return out


KEYS = keys(ARMS.get("W"), "forward")
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": keys(ARMS.get("S"), "upright")}]
