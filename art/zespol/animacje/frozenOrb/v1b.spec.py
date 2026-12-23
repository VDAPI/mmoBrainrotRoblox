import os
import sys

sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("pyroblast", "immolate", "windstep")]
import pozoga  # noqa: E402,F401  (the head upright)
import slup  # noqa: E402
import wiatr  # noqa: E402

HEADER = """Frozen Orb v1b (animacje.frozenOrb, R01): the slap shot.
0.06-0.14: turns to the left, the feet step out wide one after the other, the weapon climbs on the left. 0.22: the top of the
swing, tall. 0.30: the hips turn, the back goes down, the head falls to the ice on the left. 0.38 (hit, release): the head skims
the ice straight at the target, the back almost level, the left arm thrown up behind (with the staff: low and out to the side, clear of the shaft). 0.46: it goes on after the ball.
0.57-0.78: comes up, still pointing down the line, the feet gather. `run`: on the move the arms and the waist play it alone.
Main keys = wand (FORWARD mount), variant staff (UPRIGHT mount).
Arms by immolate/slup.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.28, "hit": 0.38, "release": 0.38, "smooth": True, "run": True}
air = lambda x, y, z, k=None, o=10: dict(air=(x, y, z), out=o, **({"knee": k} if k else {}))
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
RF, LF = dict(at=(1.0, -0.42), out=18), dict(at=(-1.1, -0.62), out=22)
ROWS = [
    (0.06, "turns to the left, the right foot steps out", None, [0, 10, 0, -0.1], [-2, 14, 0], (0, 0), air(0.72, -1.62, -0.25), L0),
    (0.14, "the left foot goes after it, the weapon climbs on the left", None, [2, 22, 4, -0.2], [0, 26, 0], (0, 0), RF, air(-0.85, -1.66, -0.45, o=20)),
    (0.22, "TOP of the swing, tall on wide legs", None, [0, 28, 5, -0.22], [-2, 32, 4], (-2, 0), RF, LF),
    (0.30, "the hips turn, the back goes down, the head falls to the ice", None, [-26, 22, 3, -0.3], [-20, 24, 2], (-6, 0), RF, LF),
    (0.38, "RELEASE: the head skims the ice behind the ball, back level, legs long", None, [-46, 8, -1, -0.36], [-28, 14, 0], (-4, 0), RF, LF),
    (0.46, "it goes on after the ball", None, [-42, 4, -2, -0.34], [-23, 10, 0], (0, 0), RF, LF),
    (0.57, "comes up, still pointing down the line", None, [-22, 2, -1, -0.26], [-13, 4, 0], (0, 0), RF, LF),
    (0.68, "the feet gather", None, [-5, 0, 0, -0.16], [-4, -2, 0], (0, 0), RF, air(-0.55, -1.72, -0.25, o=14)),
    (0.78, "stands", None, [0, 0, 0, -0.03], [-1, 0, 0], (0, 0), air(0.5, -1.8, -0.12), L0),
]
R = [
    dict(at=(0.7, 0.2, -0.95), wand=(24, 40), staff=(68, 20), atS=(0.95, 0.15, -0.95)),
    dict(at=(-0.05, 0.9, -1.15), wand=(48, 80), staff=(58, 75), atS=(0.15, 0.5, -1.22)),
    dict(at=(-0.6, 1.2, -0.95), wand=(42, 112), staff=(40, 90), atS=(0.0, 0.62, -1.24)),
    dict(at=(-0.95, -0.5, -1.2), wand=(-30, 82), staff=(-8, 72), atS=(0.0, -0.4, -1.25)),
    dict(at=(-0.45, -1.0, -1.75), wand=(-20, 14), staff=(-12, 20), atS=(0.6, -0.75, -1.3)),
    dict(at=(-0.3, -0.7, -1.95), wand=(-9, 6), staff=(-2, 10), atS=(0.7, -0.5, -1.35)),
    dict(at=(0.35, 0.05, -1.75), wand=(8, 4), staff=(32, 4), atS=(0.95, -0.1, -1.3)),
    dict(at=(1.05, 0.05, -0.95), wand=(12, 0), staff=(68, -4), atS=(1.2, 0.0, -0.9)),
    dict(at=(1.1, -0.02, -0.5), wand=(12, -4), staff=(80, -10)),
]
L = [
    dict(at=(-1.2, 0.3, -0.6)),
    dict(at=(-1.6, 0.8, -0.35)),
    dict(at=(-1.75, 0.95, 0.35)),
    dict(at=(-2.0, 0.25, -0.1)),
    dict(at=(-1.8, 1.0, 0.05), atS=(-1.95, -0.45, 0.25)),
    dict(at=(-1.8, 1.05, 0.0), atS=(-1.9, -0.35, 0.2)),
    dict(at=(-1.75, 0.45, -0.1)),
    dict(at=(-1.3, 0.05, -0.1)),
    dict(at=(-1.05, -0.1, -0.1)),
]
ARMS = {'W': {'r': [(-19.9, 7.9, 10.4, 83.4, -36.7, -0.0), (-1.6, 3.3, 18.4, 117.3, -60.0, -27.7), (34.3, 25.7, 37.4, 90.1, -60.0, -60.0), (73.9, 67.7, 41.9, 0.0, -60.0, -19.1), (120.8, 92.1, 62.9, 0.0, -39.5, -7.5), (121.2, 93.9, 59.9, 0.0, -38.6, 0.2), (95.4, 58.2, 49.1, 0.0, -49.6, -44.0), (45.8, 9.2, 15.6, 0.0, -25.5, -46.7), (21.6, -2.5, 9.8, 0.0, -8.7, -34.1)], 'l': [(16.7, -1.9, 3.5, 48.4, 1.2, 0.0), (57.1, -3.3, 6.0, 31.8, 0.7, 0.0), (46.1, 1.5, -1.9, 71.3, 1.7, -0.0), (24.5, 19.6, -9.7, 97.4, 2.3, -0.2), (11.5, 89.5, -39.1, 64.2, 1.7, -0.5), (11.2, 86.1, -45.5, 58.2, 1.6, -0.5), (-19.2, 74.6, -31.8, 94.6, 2.5, -0.6), (-45.5, 20.8, -23.6, 78.1, 2.1, -0.3), (-20.4, 1.8, -3.8, 38.4, 1.1, -0.0)]}, 'S': {'r': [(-20.7, 26.0, 36.4, 65.0, -60.0, -46.0), (-106.2, 135.6, 48.3, 79.5, 50.0, 1.8), (-117.7, 139.0, 45.7, 95.4, 52.5, -0.4), (-103.1, 162.0, 29.4, 90.8, 60.0, -11.8), (-136.1, 175.5, -1.0, 103.2, 60.0, -3.7), (-142.6, 180.0, -8.1, 106.7, 60.0, -7.3), (-112.8, 152.8, 25.5, 70.3, 60.0, 7.3), (-8.6, 75.3, 49.3, 11.7, 0.7, -60.0), (14.9, 41.1, 21.9, 0.0, -23.0, -27.5)], 'l': [(16.7, -1.9, 3.5, 48.4, 1.2, 0.0), (57.1, -3.3, 6.0, 31.8, 0.7, 0.0), (46.1, 1.5, -1.9, 71.3, 1.7, -0.0), (24.5, 19.6, -9.7, 97.4, 2.3, -0.2), (46.1, 42.6, -6.1, 0.5, -1.9, -0.5), (37.7, 49.0, -7.7, 0.0, -2.1, -0.5), (-19.2, 74.6, -31.8, 94.6, 2.5, -0.6), (-45.5, 20.8, -23.6, 78.1, 2.1, -0.3), (-20.4, 1.8, -3.8, 38.4, 1.1, -0.0)]}}
STEPS = [(0.03, "the feet stay on the ground", dict(air=(0.5, -1.8, -0.1)), L0), (0.34, "the feet stay where they are", RF, LF), (0.62, "the left foot lifts off", RF, air(-0.95, -1.7, -0.55, o=20))]


def keys(arms):
    k = slup.keys(ROWS, arms)
    return wiatr.between(k, STEPS) if arms else k


KEYS = keys(ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": keys(ARMS.get("S"))}]
