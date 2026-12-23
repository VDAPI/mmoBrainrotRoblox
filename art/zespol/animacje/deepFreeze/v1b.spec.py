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
    (0.15, "down on the right leg, the cupped hand at the lips", "out", [7, -6, 0, -0.26], [3, -8, 0], (-6, 0), RB, dict(air=(-0.32, -1.75, -0.4), out=6)),
    (0.25, "breathes in: rises, the chest wide open, the front foot off the ground", "inOut", [15, -10, 0, -0.06], [21, -11, 0], (12, 0), RB, dict(air=(-0.32, -1.45, -0.8), out=6)),
    (0.34, "HIT: blown off the palm at the target, tipped over the left leg, the right one straight out behind", "in", [-26, 0, 0, -0.1], [-21, 0, 0], (0, 0), dict(air=(0.56, -0.8, 1.73), out=10), LF),
    (0.42, "frozen on one leg while the breath runs out", "out", [-28, 1, 0, -0.1], [-23, 1, 0], (0, 0), dict(air=(0.57, -0.72, 1.76), out=10), LF),
    (0.52, "still", "linear", [-28, 1, 0, -0.1], [-23, 1, 0], (0, 0), dict(air=(0.57, -0.72, 1.76), out=10), LF),
    (0.64, "the leg comes down", "inOut", [-10, 0, 0, -0.18], [-9, 0, 0], (0, 0), dict(air=(0.42, -1.4, 0.6), out=12), LF),
    (0.74, "comes up", "inOut", [-2, 0, 0, -0.02], [-3, 0, 0], (0, 0), dict(air=(0.34, -1.8, 0.05), out=4), dict(air=(-0.32, -1.86, -0.2), out=6)),
    (0.82, "stands", "inOut", [0, 0, 0, 0.0], [0, 0, 0], (0, 0), R1, dict(air=(-0.34, -1.95, 0.0), out=4)),
]
RS = [dict(hand=(1.35, 0.0, -0.4), aim=(82, -10)), dict(hand=(1.6, 0.15, 0.15), aim=(78, -45)), dict(hand=(1.75, 0.35, 0.4), aim=(66, -70)),
      dict(hand=(1.6, 0.25, -0.7), aim=(68, -20)), dict(hand=(1.6, 0.2, -0.75), aim=(66, -20)), dict(hand=(1.6, 0.2, -0.75), aim=(66, -20)),
      dict(hand=(1.4, 0.05, -0.6), aim=(74, -15)), dict(hand=(1.2, 0.0, -0.55), aim=(82, -5)), dict(hand=(1.12, 0.0, -0.55), aim=(84, 0))]
RW = [dict(hand=(1.35, 0.1, -0.4), aim=(20, -20)), dict(hand=(1.7, 0.4, 0.15), aim=(45, -55)), dict(hand=(1.95, 0.75, 0.35), aim=(48, -75)),
      dict(hand=(1.85, 0.5, -0.9), aim=(25, -20)), dict(hand=(1.85, 0.45, -0.95), aim=(22, -20)), dict(hand=(1.85, 0.45, -0.95), aim=(22, -20)),
      dict(hand=(1.5, 0.1, -0.7), aim=(18, -15)), dict(hand=(1.2, 0.0, -0.5), aim=(12, -10)), dict(hand=(1.08, -0.06, -0.43), aim=(8, -8))]
LS = LW = [dict(hand=(-0.95, 0.8, -0.9)), dict(hand=(-0.55, 1.4, -1.05), elb=(-1.4, 0.8, -0.6)), dict(hand=(-0.65, 1.8, -0.75), elb=(-1.55, 1.2, -0.3)),
           dict(hand=(-1.4, 1.2, -2.0)), dict(hand=(-1.42, 1.15, -2.08)), dict(hand=(-1.42, 1.15, -2.08)),
           dict(hand=(-1.25, 0.5, -1.2)), dict(hand=(-1.15, 0.1, -0.55)), dict(hand=(-1.05, -0.05, -0.2))]
CUP, OPEN = (0.4, 0.55, -0.7), (0.05, 0.4, -0.9)
FINGERS = [(0.2, 0.2, -0.95), CUP, CUP, OPEN, OPEN, OPEN, (-0.1, -0.2, -0.95), (0, -0.8, -0.6), (0, -0.98, -0.2)]
LEFT = [(0, None), (1, 0), (2, 1), (3, 2), (4, 3), (5, 4), (6, 5), (8, None), (7, (6, 8))]
RIGHT = {"forward": [], "upright": []}
ARMS = {'W': {'r': [(-15.3, -28.4, 10.7, 69.6, -28.9, -5.4), (-6.4, -49.4, 16.3, 92.8, -46.3, 0.1), (23.3, -33.7, 20.3, 56.9, -56.4, -1.6), (12.9, -64.7, 7.9, 105.0, -50.8, 0.4), (12.4, -67.5, 7.1, 106.1, -52.3, 0.8), (12.4, -67.5, 7.1, 106.1, -52.3, 0.8), (-2.4, -27.4, 12.3, 79.8, -40.3, 0.1), (-0.2, -12.2, 6.0, 44.8, -27.7, -2.1), (5.6, -8.5, 1.4, 22.4, -19.5, 3.0)], 'l': [(-9.7, -3.6, -10.3, 109.2, -0.6, 0.1), (23.7, -27.4, -60.3, 100.6, 0.1, 0.6), (11.0, -33.2, -77.2, 86.9, 0.4, 0.3), (17.3, -54.9, -143.5, 52.9, 0.4, -0.3), (13.3, -66.9, -147.5, 40.9, -1.6, -0.3), (14.1, -65.2, -147.2, 43.1, -0.8, -0.7), (-10.4, -11.9, -70.8, 92.3, -0.1, -0.2), (-25.9, -19.2, -24.2, 70.1, -0.8, 0.3), (-21.7, -5.6, -5.3, 46.2, -0.6, 0.1)]}, 'S': {'r': [(-31.2, 42.8, 33.7, 50.1, -13.7, -31.5), (-80.5, 77.1, 36.2, 69.5, 25.8, -22.0), (-73.0, 107.7, 7.1, 51.5, 59.6, -36.0), (-119.0, 110.7, 2.1, 96.5, 19.6, 28.0), (-118.0, 111.7, -3.9, 96.5, 20.6, 28.0), (-118.0, 110.7, -0.9, 96.5, 19.6, 29.0), (-86.0, 113.7, 24.1, 72.5, 13.6, 4.0), (-28.2, 63.8, 33.7, 44.1, -10.7, -31.5), (12.9, 18.9, 14.8, 15.5, -34.2, -15.3)], 'l': [(-9.7, -3.6, -10.3, 109.2, -0.6, 0.1), (23.7, -27.4, -60.3, 100.6, 0.1, 0.6), (11.0, -33.2, -77.2, 86.9, 0.4, 0.3), (17.3, -54.9, -143.5, 52.9, 0.4, -0.3), (13.3, -66.9, -147.5, 40.9, -1.6, -0.3), (14.1, -65.2, -147.2, 43.1, -0.8, -0.7), (-10.4, -11.9, -70.8, 92.3, -0.1, -0.2), (-25.9, -19.2, -24.2, 70.1, -0.8, 0.3), (-21.7, -5.6, -5.3, 46.2, -0.6, 0.1)]}}


def keys(arms, mode):
    out = burza.keys(ROWS, arms)
    if arms:
        wieko.left(out, LW, FINGERS, LEFT)
        wieko.right(out, RS if mode == "upright" else RW, mode, RIGHT[mode])
    return out


KEYS = keys(ARMS.get("W"), "forward")
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": keys(ARMS.get("S"), "upright")}]
