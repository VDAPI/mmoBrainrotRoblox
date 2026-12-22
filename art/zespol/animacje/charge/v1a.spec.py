HEADER = """Charge v1a "taran" (animacje.charge, R01): a battering ram. The weapon is thrown back and trails behind the hips
all the way, the body leans at the target. A push off and one long flying stride, right leg first (0.15, the server
puts the body at the target), the legs scissor in the air and the left foot stamps down with the LEFT shoulder (behind
the shield) driven into the target at 0.3, when the damage lands. The body crushes in, bounces off and stands wide.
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
       "shield": ((-0.75, 0.55, -1.15), 0, 40), "rAnk": (0.36, -1.6, 0.1), "lAnk": (-0.36, -1.9, 0.75)}),
     (0.15, "EVENT: the flying stride, right leg first, the weapon trails", None, {
       "root": (30, -14, -0.1), "chest": (50, -34),
       "arm": a(((1.2, 0.15, 0.4), -10, -142), ((0.8, 0.12, -0.35), -6, -140)),
       "shield": ((-0.55, 0.65, -1.75), 0, 20), "rAnk": (0.36, -1.35, -1.35), "lAnk": (-0.36, -1.35, 1.35)}),
     (0.23, "the legs scissor, the left shoulder drops in", None, {
       "root": (32, -24, -0.3), "chest": (54, -50),
       "arm": a(((1.1, 0.15, 0.5), -12, -148), ((0.8, 0.08, -0.25), -8, -148)),
       "shield": ((-0.45, 0.65, -1.85), 0, 10), "rAnk": (0.44, -1.75, 0.6), "lAnk": (-0.4, -1.4, -0.6)}),
     (0.3, "CONTACT: the left foot stamps, the shoulder is in the target", "linear", {
       "root": (36, -32, -0.55), "chest": (60, -62),
       "arm": a(((0.95, 0.05, 0.5), -12, -154), ((0.8, -0.02, -0.2), -10, -156)),
       "shield": ((-0.42, 0.55, -2.25), 0, 0), "rAnk": RB, "lAnk": LF}),
     (0.35, "the crush: everything folds into it", "snap", {
       "root": (39, -34, -0.7), "chest": (64, -64),
       "arm": a(((0.95, -0.05, 0.4), -4, -160), ((0.75, -0.12, -0.2), -4, -160)),
       "shield": ((-0.42, 0.36, -2.3), 0, 0), "rAnk": RB, "lAnk": LF}),
     (0.45, "the bounce: thrown back onto wide legs", "back", {
       "root": (-3, -22, -0.42), "chest": (-6, -38),
       "arm": a(((1.35, -0.05, 0.35), -12, -140), ((0.75, 0.0, -0.5), -8, -118)),
       "shield": ((-0.65, 0.75, -1.0), 0, 8), "rAnk": RB, "lAnk": LF}),
     (0.56, "planted, the weapon comes round", None, {
       "root": (6, -14, -0.52), "chest": (10, -22),
       "arm": a(((1.4, -0.05, -0.35), 0, -80), ((0.6, 0.1, -0.85), 8, -65)),
       "shield": ((-0.75, 0.6, -0.95), 0, 25), "rAnk": RB, "lAnk": LF}),
     (0.67, "the feet close", None, {
       "root": (3, -4, -0.14), "chest": (4, -6),
       "arm": a(((1.05, 0.0, -0.75), 25, -20), ((0.4, 0.25, -1.0), 34, -10)),
       "shield": ((-0.9, 0.2, -0.75), 0, 60), "rAnk": (0.38, -1.8, 0.3), "lAnk": (-0.36, -1.92, -0.3)}),
    ]


def plain(ks):
    return [(t, n, e, {k: v for k, v in s.items() if k != "shield"}) for t, n, e, s in ks]


KEYS = solve_keys(keys(False), "shield")
BOTH = solve_keys(plain(keys(True)), "two")
VARIANTS = [{"weapon": "slash2h", "keys": BOTH}, {"weapon": "thrust", "keys": BOTH}]
