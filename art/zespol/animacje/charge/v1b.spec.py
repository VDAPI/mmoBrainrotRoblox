HEADER = """Charge v1b "kopia" (animacje.charge, R01): a lancer's charge. The weapon is couched under the right arm, its point
comes down at the target while the body flies in one long flat leap, right knee first (0.15, the server puts the body at
the target). The right foot lands far in front and the hips drive the point home at 0.3, when the damage lands: a deep
lunge, one line from the rear heel to the point. The shove is held till 0.39, then the weapon comes back while the front leg pushes the body up and
the rear foot steps in. The flat of the blade faces the camera behind the player.
Variants: slash2h both hands on the grip, thrust (spears) a wide grip on the shaft.
Solved by tools/anim/film/kin.py and taran.py from v1b.spec.py."""
META = {"recover": 0.28, "hit": 0.15}
import sys
sys.path.insert(0, "art/zespol/animacje/charge")
from taran import solve_keys  # noqa: E402

LB = (-0.45, -1.88, 1.5); RF = (0.42, -1.95, -1.02)


def keys(kind):
    def a(one, both, spear):
        return {"one": one, "both": both, "spear": spear}[kind]
    return [
     (0.06, "coil: the weapon couched under the arm, the legs load", "out", {
       "root": (8, -10, -0.45), "chest": (18, -30),
       "arm": a(((0.95, 0.1, 0.05), 32, 0), ((0.5, 0.2, -0.75), 46, 0), ((0.8, 0.0, 0.1), 28, 5)),
       "shield": ((-0.6, 0.7, -1.1), 0, 15), "rAnk": (0.36, -1.75, -0.2), "lAnk": (-0.38, -1.95, 0.5)}),
     (0.15, "EVENT: the long flat leap, right knee first, the point comes down", None, {
       "root": (28, -12, 0.2), "chest": (42, -34),
       "arm": a(((0.95, 0.35, -0.15), 16, 0), ((0.5, 0.5, -1.1), 30, 0), ((0.8, 0.25, -0.15), 14, 5)),
       "shield": ((-0.5, 0.75, -1.6), 0, 10), "rAnk": (0.38, -0.85, -1.35), "lAnk": (-0.4, -1.05, 1.4)}),
     (0.23, "the point is on the target, the right foot reaches for the ground", None, {
       "root": (26, -10, -0.35), "chest": (40, -32),
       "arm": a(((0.95, 0.15, -0.3), 6, 0), ((0.5, 0.25, -1.1), 16, 0), ((0.8, 0.1, -0.2), 4, 5)),
       "shield": ((-0.55, 0.65, -1.55), 0, 12), "rAnk": (0.4, -1.6, -1.25), "lAnk": (-0.43, -1.75, 1.32)}),
     (0.3, "CONTACT: the foot stamps, the hips and the shoulder drive the point home", "linear", {
       "root": (22, 20, -0.76), "chest": (24, 34), "flat": True,
       "arm": a(((0.85, -0.1, -2.04), 0, 1), ((0.3, 0.0, -1.55), 9, 0), ((0.72, 0.0, -0.7), 8, 8)),
       "shield": ((-1.55, 0.3, -0.1), 0, 80), "rAnk": RF, "lAnk": LB}),
     (0.36, "the shove: deeper, behind the weapon", "snap", {
       "root": (25, 23, -0.86), "chest": (28, 38), "flat": True,
       "arm": a(((0.85, -0.16, -2.16), 2, 1), ((0.28, -0.1, -1.7), 12, 0), ((0.7, -0.15, -0.85), 11, 8)),
       "shield": ((-1.55, 0.2, 0.0), 0, 82), "rAnk": RF, "lAnk": LB}),
     (0.39, "held in the target", "linear", {
       "root": (25, 23, -0.87), "chest": (28, 37), "flat": True,
       "arm": a(((0.8, -0.22, -2.16), 4, -1), ((0.28, -0.1, -1.68), 12, 0), ((0.7, -0.15, -0.85), 11, 8)),
       "shield": ((-1.55, 0.2, 0.0), 0, 82), "rAnk": RF, "lAnk": LB}),
     (0.49, "the weapon pulled out, the front leg pushes the body up", None, {
       "root": (6, -4, -0.65), "chest": (8, -12), "flat": True,
       "arm": a(((1.0, 0.05, -0.7), 12, 0), ((0.4, 0.2, -0.95), 18, 0), ((0.75, 0.0, -0.25), 12, 5)),
       "shield": ((-0.95, 0.55, -0.85), 0, 40), "rAnk": RF, "lAnk": LB}),
     (0.56, "rising: the rear foot comes in, the front one still stands", None, {
       "root": (4, -7, -0.46), "chest": (5, -16), "flat": True,
       "arm": a(((1.0, 0.08, -0.5), 17, 0), ((0.35, 0.25, -0.95), 22, 0), ((0.72, 0.02, -0.3), 16, 5)),
       "shield": ((-0.85, 0.55, -0.92), 0, 34), "rAnk": RF, "lAnk": (-0.42, -1.7, 0.85)}),
     (0.62, "the front foot steps back in", None, {
       "root": (3, -6, -0.24), "chest": (4, -12), "flat": True,
       "arm": a(((1.0, 0.08, -0.5), 24, 0), ((0.27, 0.33, -1.0), 29, 0), ((0.62, 0.06, -0.42), 23, 5)),
       "shield": ((-0.85, 0.42, -0.88), 0, 45), "rAnk": (0.38, -1.75, -0.62), "lAnk": (-0.39, -1.95, 0.42)}),
     (0.67, "the feet close", None, {
       "root": (2, -4, -0.14), "chest": (3, -8),
       "arm": a(((0.98, 0.05, -0.6), 30, 0), ((0.2, 0.4, -1.05), 36, 0), ((0.55, 0.1, -0.5), 30, 5)),
       "shield": ((-0.9, 0.25, -0.75), 0, 60), "flat": True, "rAnk": (0.36, -1.95, -0.3), "lAnk": (-0.39, -1.95, 0.42)}),
    ]


def plain(ks):
    return [(t, n, e, {k: v for k, v in s.items() if k != "shield"}) for t, n, e, s in ks]


def lead(ks):
    """Both hands: the left one goes round the hips to the grip, not through them."""
    return [(0.03, "the left hand reaches for the grip", "linear", {
        "root": (4, -5, -0.22), "chest": (9, -8), "arm": ((0.75, 0.3, -0.95), 44, 0), "left": (-0.4, 0.15, -0.85),
        "rAnk": (0.35, -1.85, -0.1), "lAnk": (-0.36, -1.95, 0.25)}), *ks]


def spear(ks):
    """The spear is held side on, the left hand ahead on the shaft: the hips drive, the chest does not turn past it."""
    return [(t, n, e, {**s, "root": (s["root"][0], min(s["root"][1], -4), s["root"][2]),
                       "chest": (s["chest"][0], min(s["chest"][1], -22))}) for t, n, e, s in ks]


def turned(ks, by):
    """The sword in both hands: the chest squarer to the target in the run, so the left hand reaches the pommel."""
    return [(t, n, e, {**s, "chest": (s["chest"][0], s["chest"][1] * by)}) for t, n, e, s in ks]


KEYS = solve_keys(keys("one"), "shield")
VARIANTS = [{"weapon": "slash2h", "keys": solve_keys(lead(turned(plain(keys("both")), 0.4)), "two")},
            {"weapon": "thrust", "keys": solve_keys(plain(spear(keys("spear"))), "two", -0.95)}]
