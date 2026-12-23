import os
import sys

sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("pyroblast", "immolate", "divineIntervention", "windstep")]
import pozoga  # noqa: E402,F401  (the head upright)
import slup  # noqa: E402
import wiatr  # noqa: E402
import zaslona  # noqa: E402

HEADER = """Frozen Orb v1a (animacje.frozenOrb, R01): rolled over the ice.
0.06: the ball lifted in the left palm. 0.10-0.14: the left foot goes far back, the hand drops past the hip. 0.22: the backswing,
the left arm out behind, the chest turned with it. 0.30: the right foot plants, the hips drop, the hand comes past the knee.
0.38 (hit, release): the left hand lays the ball on the ice ahead of the right foot, the weapon arm high out on the right as the
counterweight. 0.46-0.57: the hand runs on along the line of the roll. 0.63-0.79: the left foot comes home, then the right.
`run`: on the move the arms and the waist play it alone.
Main keys = wand (FORWARD mount), variant staff (UPRIGHT mount).
Arms by immolate/slup.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.28, "hit": 0.38, "release": 0.38, "smooth": True, "run": True}
air = lambda x, y, z, k=None, o=10: dict(air=(x, y, z), out=o, **({"knee": k} if k else {}))
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
RF = dict(at=(0.42, -0.85), out=8)


def back(root, x=0.62, z=1.8, out=14):
    """The long left leg, the toes on one spot (zaslona.toes is for the right leg: mirrored)."""
    a = zaslona.toes([root[0], -root[1], -root[2], root[3]], x, z, out)["air"]
    return dict(air=(-a[0], a[1], a[2]), out=out)


ROWS = [
    (0.06, "the ball lifted in the left palm", None, [-1, -4, 0, -0.08], [-3, -6, 0], (-6, 0), R0, air(-0.45, -1.62, 0.45)),
    (0.14, "the left foot far back, the ball drops past the hip", None, [-6, 12, 2, -0.4], [-6, 12, 0], (-4, 0), R0, 0),
    (0.22, "BACKSWING: the ball high behind, the right foot on its way", None, [-14, 26, 0, -0.5], [-12, 26, 0], (-2, 0), air(0.42, -1.6, -0.5), 0),
    (0.30, "the right foot plants, the hips drop, the ball comes past the knee", None, [-28, 12, 5, -0.76], [-20, 10, 4], (-4, 0), RF, 0),
    (0.38, "RELEASE: the ball laid on the ice", None, [-40, -10, 8, -0.86], [-26, -14, 8], (-4, 0), RF, 0),
    (0.46, "the hand runs on after it, low", None, [-38, -14, 7, -0.84], [-22, -18, 7], (0, 0), RF, 0),
    (0.57, "still in the line of the roll", None, [-24, -12, 7, -0.66], [-16, -14, 4], (0, 0), RF, 0),
    (0.69, "the left foot comes home first", None, [-8, -4, 2, -0.3], [-8, -5, 0], (0, 0), RF, L0),
    (0.79, "stands", None, [0, 0, 0, -0.05], [-1, 0, 0], (0, 0), air(0.38, -1.78, -0.3), L0),
]
ROWS = [r if r[7] else (*r[:7], back(r[3])) for r in ROWS]
R = [
    dict(at=(1.2, 0.0, -0.45), wand=(10, -10), staff=(82, -20)),
    dict(at=(1.4, 0.05, -0.6), wand=(20, -20), staff=(70, -20)),
    dict(at=(1.45, 0.35, -1.0), wand=(26, -10), staff=(62, -10), atS=(1.4, 0.2, -0.9)),
    dict(at=(1.95, 0.35, -0.7), wand=(36, -45), staff=(54, -20), atS=(1.5, 0.15, -0.6)),
    dict(at=(2.05, 0.55, -0.35), wand=(42, -68), staff=(50, -53), atS=(1.38, 0.03, -0.21)),
    dict(at=(2.05, 0.6, -0.25), wand=(44, -70), staff=(51, -52), atS=(1.42, 0.08, -0.18)),
    dict(at=(1.85, 0.35, -0.35), wand=(34, -50), staff=(58, -34), atS=(1.6, 0.2, -0.3)),
    dict(at=(1.35, 0.0, -0.5), wand=(18, -20), staff=(74, -25)),
    dict(at=(1.15, -0.05, -0.45), wand=(12, -8), staff=(82, -10)),
]
L = [
    dict(at=(-0.95, 0.35, -0.85)),
    dict(at=(-1.45, -0.25, 0.15)),
    dict(at=(-1.55, 0.25, 1.25)),
    dict(at=(-1.3, -1.3, 0.0)),
    dict(at=(-1.0, -1.7, -1.7)),
    dict(at=(-0.8, -1.35, -2.25)),
    dict(at=(-0.75, -0.35, -2.05)),
    dict(at=(-1.0, -0.15, -1.0)),
    dict(at=(-1.05, -0.1, -0.2)),
]
ARMS = {'W': {'r': [(5.1, -0.9, 5.8, 45.1, -36.1, -0.0), (-30.2, -71.3, 23.0, 94.7, -32.3, 0.6), (-0.6, -114.3, 35.1, 83.7, -30.0, 0.7), (58.4, -94.7, 24.5, 0.0, -25.1, 0.2), (58.2, -112.8, -11.5, 32.9, -60.0, -15.8), (51.6, -106.3, -12.4, 50.2, -60.0, -34.3), (16.6, -62.2, -0.2, 97.0, -60.0, -18.8), (-9.7, -18.5, 5.8, 83.9, -41.1, 0.1), (-1.9, -9.3, 4.8, 39.5, -24.5, -0.0)], 'l': [(-21.8, 7.0, -4.0, 88.3, 2.2, -0.0), (-19.2, 17.5, -17.0, 68.6, 1.8, -0.1), (3.6, 44.0, -37.2, 65.7, 1.7, -0.3), (36.9, 12.3, -2.1, 0.4, -1.4, -0.3), (45.4, 18.4, -7.5, 63.4, 1.5, -0.1), (62.4, 14.5, -19.1, 60.9, 1.4, -0.2), (40.4, 13.5, -9.4, 90.4, 2.1, -0.1), (-5.2, 6.2, -5.5, 70.8, 1.8, -0.0), (-18.0, 1.9, -3.7, 40.9, 1.1, -0.0)]}, 'S': {'r': [(14.5, -10.7, 1.0, 35.5, -54.1, -1.7), (-54.3, -25.5, 67.1, 83.3, 1.8, -45.5), (-89.5, 19.7, 17.7, 52.0, 57.1, -8.3), (-79.5, -24.7, 68.0, 57.7, 60.0, -14.5), (-73.2, -41.5, 106.5, 85.4, 59.2, -7.9), (-56.3, -62.0, 136.4, 104.4, 51.1, -8.9), (-23.7, -20.9, 81.1, 102.4, 13.2, -60.0), (-8.9, 9.6, 35.9, 74.3, -60.0, -41.7), (7.1, -15.1, 3.0, 30.9, -45.0, -2.5)], 'l': [(-21.8, 7.0, -4.0, 88.3, 2.2, -0.0), (-19.2, 17.5, -17.0, 68.6, 1.8, -0.1), (3.6, 44.0, -37.2, 65.7, 1.7, -0.3), (36.9, 12.3, -2.1, 0.4, -1.4, -0.3), (45.4, 18.4, -7.5, 63.4, 1.5, -0.1), (62.4, 14.5, -19.1, 60.9, 1.4, -0.2), (40.4, 13.5, -9.4, 90.4, 2.1, -0.1), (-5.2, 6.2, -5.5, 70.8, 1.8, -0.0), (-18.0, 1.9, -3.7, 40.9, 1.1, -0.0)]}}
STEPS = [(0.03, "the feet stay on the ground", R0, dict(air=(-0.4, -1.86, 0.1))), (0.1, "the left foot goes back over the ground", R0, air(-0.55, -1.48, 0.95)),
         (0.52, "the toes stay on their spot", RF, dict(air=(-0.62, -1.57, 1.7), out=14)), (0.63, "the left foot passes over the ground", RF, air(-0.5, -1.42, 0.8))]


def keys(arms):
    k = slup.keys(ROWS, arms)
    return wiatr.between(k, STEPS) if arms else k


KEYS = keys(ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": keys(ARMS.get("S"))}]
