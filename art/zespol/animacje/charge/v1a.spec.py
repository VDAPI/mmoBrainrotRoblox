HEADER = """Charge v1a "taran" (animacje.charge, R01): a battering ram. The weapon is thrown back and trails behind the hips
all the way, the body leans at the target. A push off and one long flying stride, right leg first (0.15, the server
puts the body at the target), the legs scissor in the air and the left foot stamps down with the LEFT shoulder (behind
the shield) driven into the target at 0.3, when the damage lands. The body crushes in, bounces off (the back
straightens over 0.35-0.47, not in one frame) and stands wide. The shield stays upright all the way.
Variant slash2h / thrust: both hands on the grip, a tail guard at the right hip, the bare shoulder is the ram.
Solved by tools/anim/film/kin.py and taran.py from v1a.spec.py."""
META = {"recover": 0.28, "hit": 0.15}
import sys
sys.path.insert(0, "art/zespol/animacje/charge")
from taran import solve_keys  # noqa: E402

RB = (0.5, -1.92, 1.4); LF = (-0.42, -1.95, -0.95)


def keys(two):
    def a(one, both):
        return both if two else one
    return [
     (0.06, "push off: the weapon swept out and back, the body falls forward", "out", {
       "root": (16, -8, -0.34), "chest": (30, -22),
       "arm": a(((1.45, -0.05, 0.0), -8, -100), ((0.75, 0.05, -0.75), 0, -85)),
       "shield": ((-0.75, 0.55, -1.15), 0, 40), "flat": not two, "rAnk": (0.36, -1.6, 0.1), "lAnk": (-0.36, -1.9, 0.75)}),
     (0.15, "EVENT: the flying stride, right leg first, the weapon trails", None, {
       "root": (30, -14, -0.1), "chest": (50, -34),
       "arm": a(((1.2, 0.15, 0.4), -10, -142), ((0.8, 0.12, -0.35), -6, -140)),
       "shield": ((-0.55, 0.65, -1.75), 0, 20), "rAnk": (0.36, -1.35, -1.35), "lAnk": (-0.36, -1.35, 1.35)}),
     (0.23, "the legs scissor, the left shoulder drops in", None, {
       "root": (32, -24, -0.3), "chest": (54, -50),
       "arm": a(((1.1, 0.15, 0.5), -12, -148), ((0.8, 0.08, -0.25), -8, -148)),
       "shield": ((-0.45, 0.65, -1.85), 0, 10), "rAnk": (0.44, -1.75, 0.6), "lAnk": (-0.4, -1.4, -0.6)}),
     (0.265, "the shield stays upright ahead of the shoulder", "linear", {
       "root": (34, -28, -0.42), "chest": (57, -56),
       "arm": a(((1.02, 0.1, 0.5), -12, -151), ((0.8, 0.03, -0.22), -9, -152)),
       "shield": ((-0.44, 0.6, -2.05), 0, 5), "rAnk": (0.47, -1.87, 1.05), "lAnk": (-0.41, -1.72, -0.8)}),
     (0.3, "CONTACT: the left foot stamps, the shoulder is in the target", "linear", {
       "root": (36, -32, -0.55), "chest": (60, -62),
       "arm": a(((0.95, 0.05, 0.5), -12, -154), ((0.8, -0.02, -0.2), -10, -156)),
       "shield": ((-0.42, 0.55, -2.25), 0, 0), "rAnk": RB, "lAnk": LF}),
     (0.35, "the crush: everything folds into it", "snap", {
       "root": (39, -34, -0.7), "chest": (64, -64),
       "arm": a(((0.95, -0.05, 0.4), -4, -160), ((0.75, -0.12, -0.2), -4, -160)),
       "shield": ((-0.42, 0.36, -2.3), 0, 0), "rAnk": RB, "lAnk": LF}),
     (0.38, "the target gives way: the shoulder comes off it, the hips still low", "in", {
       "root": (33, -32, -0.68), "chest": (54, -60),
       "arm": a(((1.02, -0.05, 0.4), -6, -156), ((0.75, -0.08, -0.25), -5, -154)),
       "shield": ((-0.46, 0.5, -2.1), 0, 2), "rAnk": RB, "lAnk": LF}),
     (0.44, "the bounce: the body rises, the shield still at the target", "linear", {
       "root": (6, -25, -0.5), "chest": (10, -44),
       "arm": a(((1.28, -0.05, 0.38), -10, -144), ((0.75, -0.02, -0.43), -7, -128)),
       "shield": ((-0.58, 0.68, -1.38), 0, 5), "rAnk": RB, "lAnk": LF}),
     (0.49, "thrown back onto wide legs", "out", {
       "root": (-3, -22, -0.42), "chest": (-6, -38),
       "arm": a(((1.35, -0.05, 0.32), -12, -138), ((0.75, 0.0, -0.5), -8, -118)),
       "shield": ((-0.65, 0.7, -1.05), 0, 8), "rAnk": RB, "lAnk": LF}),
     (0.58, "planted, the weapon comes round", None, {
       "root": (6, -14, -0.52), "chest": (10, -22),
       "arm": a(((1.4, -0.05, -0.35), 0, -80), ((0.6, 0.1, -0.85), 8, -65)),
       "shield": ((-0.75, 0.6, -0.95), 0, 25), "flat": not two, "rAnk": RB, "lAnk": LF}),
     (0.67, "the feet close", None, {
       "root": (3, -4, -0.14), "chest": (4, -6),
       "arm": a(((1.05, 0.0, -0.75), 25, -20), ((0.2, 0.4, -1.05), 34, -10)),
       "shield": ((-0.9, 0.2, -0.75), 0, 60), "flat": False, "rAnk": (0.38, -1.8, 0.3), "lAnk": (-0.36, -1.92, -0.3)}),
    ]


def flat(ks):
    """The flat to the player's camera, unless the key says otherwise (there the blade rolls on, between two flats)."""
    return [(t, n, e, {"flat": True, **s}) for t, n, e, s in ks]


def plain(ks):
    return [(t, n, e, {k: v for k, v in s.items() if k != "shield"}) for t, n, e, s in ks]


def lead(ks):
    """Both hands: the left one goes round the hips to the grip, not through them."""
    return [(0.03, "the left hand reaches for the grip", "linear", {
        "root": (8, -4, -0.18), "chest": (15, -11), "arm": ((0.8, 0.2, -0.95), 18, -35), "left": (-0.4, 0.15, -0.85), "flat": False,
        "rAnk": (0.35, -1.75, 0.05), "lAnk": (-0.35, -1.93, 0.38)}), *ks]


KEYS = solve_keys(flat(keys(False)), "shield")
BOTH = solve_keys(flat(lead(plain(keys(True)))), "two")
VARIANTS = [{"weapon": "slash2h", "keys": BOTH}, {"weapon": "thrust", "keys": BOTH}]
