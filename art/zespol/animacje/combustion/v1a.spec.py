import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "../stormArmor"), os.path.join(HERE, "../counterspell")]
import burza  # noqa: E402
import palm  # noqa: E402

HEADER = """Combustion v1a (animacje.combustion, R01): the embers crushed. 0.055-0.115: the left foot strides, the open left hand
finds the fire that burns on the target. 0.195: held over it, a little further. 0.23: the hips go back first. 0.26 (hit): the
fire crushed in the fist: hand torn to the temple, knee up to the elbow, the whole left side clenched on the straight right
leg. 0.32: squeezed tighter. 0.40: stamped out wide, the hand thrown open: it bursts. 0.51-0.61: comes up.
Main keys = wand (FORWARD mount, up on the right); variant staff (UPRIGHT mount, a prop on the right).
`run`: on the move the arms and the waist play it alone.
Arms by wovenShields/splot.py (stormArmor/burza.py), the open palm by counterspell/palm.py, then tools/anim/film/kin.py from
v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.25, "hit": 0.26, "run": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
R, L = dict(at=(0.5, 0.4), out=40), dict(at=(-0.62, -1.05), out=8)
STOMP = dict(at=(-1.0, -0.3), out=40)
ROWS = [
    (0.055, "the left hand comes up, the right foot goes out", "linear", [-1, -6, 0, -0.08], [-2, -8, 0], (0, 0), dict(air=(0.45, -1.72, 0.2), out=25), L0),
    (0.115, "the open hand finds the fire on the target, the left foot forward", "out", [-6, -22, 0, -0.34], [-10, -24, 0], (0, 0), R, L),
    (0.195, "held over it, a little further", "inOut", [-9, -26, 0, -0.46], [-15, -28, 0], (0, 0), R, L),
    (0.23, "the hips go back first, the hand still trails", "in", [0, -6, -3, -0.28], [-2, -10, -2], (0, 0), R, dict(air=(-0.65, -1.6, -0.75), out=12)),
    (0.26, "HIT: the fire crushed in the fist, the whole left side clenched, the knee up to the elbow", "linear", [5, 8, -10, 0.0], [-3, 10, 3], (0, 0), R, dict(air=(-1.05, -0.72, -0.5), out=30, knee=(-0.9, 0.9, -0.8))),
    (0.32, "squeezed tighter", "out", [3, 11, -10, -0.12], [-10, 13, 9], (0, 0), R, dict(air=(-1.08, -0.72, -0.48), out=30, knee=(-0.9, 0.9, -0.8))),
    (0.40, "stamped out: the foot down wide, the hand thrown open", "in", [-4, 0, 3, -0.5], [-8, 0, 3], (0, 0), R, STOMP),
    (0.51, "comes up", "inOut", [-1, 0, 0, -0.24], [-3, 0, 0], (0, 0), R, STOMP),
    (0.61, "stands", "inOut", [0, 0, 0, -0.06], [-1, 0, 0], (0, 0), R0, dict(air=(-0.5, -1.78, -0.1), out=14)),
]
RS = [dict(hand=(1.3, 0.1, -0.45), aim=(84, -20)), dict(hand=(1.5, 0.2, 0.2), aim=(66, -35)), dict(hand=(1.5, 0.25, 0.25), aim=(60, -32)), dict(hand=(1.6, 0.15, 0.05), aim=(76, -62)),
      dict(hand=(1.7, 0.12, -0.1), aim=(79, -65)), dict(hand=(1.7, 0.1, -0.1), aim=(80, -62)), dict(hand=(1.7, 0.05, -0.2), aim=(78, -62)),
      dict(hand=(1.35, 0.0, -0.4), aim=(76, -50)), dict(hand=(1.12, 0.0, -0.55), aim=(84, 0))]
RW = [dict(hand=(1.3, 0.15, -0.4), aim=(20, -25)), dict(hand=(1.6, 0.35, 0.3), aim=(24, -45)), dict(hand=(1.6, 0.35, 0.3), aim=(24, -48)), dict(hand=(1.7, 0.45, 0.2), aim=(40, -70)),
      dict(hand=(1.8, 0.65, -0.05), aim=(58, -90)), dict(hand=(1.8, 0.6, -0.05), aim=(60, -90)), dict(hand=(1.75, 0.2, -0.2), aim=(35, -80)),
      dict(hand=(1.4, 0.05, -0.4), aim=(28, -45)), dict(hand=(1.08, -0.06, -0.43), aim=(8, -8))]
LS = LW = [dict(hand=(-1.15, 0.5, -0.8)), dict(hand=(-1.35, 1.25, -1.95)), dict(hand=(-1.3, 1.25, -2.2)), dict(hand=(-1.5, 1.45, -1.35)),
           dict(hand=(-0.9, 1.78, -0.42), elb=(-1.7, 1.1, -0.45)), dict(hand=(-0.9, 1.55, -0.5), elb=(-1.65, 0.85, -0.5)), dict(hand=(-2.05, 0.55, -0.5)),
           dict(hand=(-1.6, 0.2, -0.4)), dict(hand=(-1.05, -0.1, -0.2))]
WRIST = [20, "up", "up", 30, -30, -35, 25, 10, 0]
ARMS = {'W': {'r': [(2.3, -11.8, 2.7, 57.8, -37.3, 0.9), (3.2, -14.3, 17.7, 99.3, -59.8, 1.5), (4.4, -13.0, 17.2, 109.2, -59.8, -3.5), (-13.8, -64.3, 8.7, 120.3, -59.8, 1.5), (-11.6, -120.0, 6.2, 112.2, -34.8, 1.5), (0.5, -132.9, 6.2, 88.5, -30.2, 1.0), (-0.1, -85.5, -4.9, 83.7, -53.0, -0.2), (-14.5, -45.9, -0.8, 77.5, -32.2, 5.0), (3.0, -8.4, 0.8, 31.2, -25.3, 6.2)], 'l': [(-34.7, 21.4, -26.3, 103.2, 1.4, 0.1), (36.0, 37.1, -79.8, 59.6, 0.3, -0.3), (52.5, 24.2, -93.5, 30.0, -0.6, 0.5), (39.3, 3.4, -67.3, 61.2, 0.4, 0.1), (31.3, -15.6, -45.3, 109.2, 1.4, 0.1), (35.5, -34.8, -53.5, 109.0, -0.6, 0.5), (17.0, 53.1, -45.8, 95.6, 0.3, -0.3), (-15.7, 40.4, -19.3, 80.2, 0.4, 0.1), (-16.7, 21.4, -0.3, 41.2, -0.6, 0.1)]}, 'S': {'r': [(-18.9, 51.5, 42.7, 51.3, -26.6, -42.6), (-40.7, 36.4, 92.7, 76.2, 23.4, -55.9), (-39.6, 16.3, 134.3, 90.1, 43.8, -41.3), (-66.9, -2.5, 107.7, 84.3, 21.4, -26.6), (-75.7, -4.6, 52.7, 64.2, 17.4, -17.9), (-65.6, 4.5, 29.1, 49.1, 27.7, -17.2), (-72.0, 40.7, 47.0, 54.9, 39.5, -7.6), (-56.9, 60.5, 42.7, 64.3, 12.4, -24.6), (-22.9, 58.5, 30.7, 47.3, -22.6, -32.6)], 'l': [(-34.7, 21.4, -26.3, 103.2, 1.4, 0.1), (36.0, 37.1, -79.8, 59.6, 0.3, -0.3), (52.5, 24.2, -93.5, 30.0, -0.6, 0.5), (39.3, 3.4, -67.3, 61.2, 0.4, 0.1), (31.3, -15.6, -45.3, 109.2, 1.4, 0.1), (35.5, -34.8, -53.5, 109.0, -0.6, 0.5), (17.0, 53.1, -45.8, 95.6, 0.3, -0.3), (-15.7, 40.4, -19.3, 80.2, 0.4, 0.1), (-16.7, 21.4, -0.3, 41.2, -0.6, 0.1)]}}


def keys(arms):
    out, last = burza.keys(ROWS, arms), None
    for i, ((*_, sp), w) in enumerate(zip(out, WRIST)):
        if arms and w == "up":
            last = palm.show(sp["pose"], LW[i]["hand"], last or arms["l"][i])
        elif arms:
            sp["pose"]["lWrist"] = [w, 0, 0]
    return out


KEYS = keys(ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": keys(ARMS.get("S"))}]
