HEADER = """Taunt v1b "bicie w tarcze" (animacje.taunt, R01): the oldest challenge there is. The weapon is swung up beside the right shoulder
and banged down across the body on the shield's upper rim three times (0.20, 0.36, 0.52), the knees give with every blow, the last one with
the left foot stamped ahead and the whole body behind it; then the weapon springs off and the Warrior leans at the enemy.
The variants (two-handed weapons) slap the flat of the blade into the raised left palm in the same beat.
Solved by tools/anim/film/kin.py and lastBastion/bastion.py from v1b.spec.py."""
META = {"recover": 0.3, "hit": 0.2, "lock": True}
import sys
sys.path.insert(0, "art/zespol/animacje/lastBastion")
from bastion import solve_keys  # noqa: E402

R0 = (0.34, -1.95, 0.0); L0 = (-0.34, -1.95, 0.0)
RF = (0.85, -1.95, 0.2); LF = (-0.7, -1.95, -0.1); LS = (-0.75, -1.95, -0.75)
ON = {"rAnk": RF, "lAnk": LF}


def keys(shield):
    # `y` lowers a two-handed weapon, so the palm reaches the blade
    y = 0 if shield else -.22

    # the left hand: behind an upright board, or an open palm under the blade
    def left(x, y, z):
        return ({"left": (x, y, z), "lElb": (-1.35, 0.55, -0.35), "face": (4, 15), "fw": .6} if shield
                else {"left": (x + .1, y + .1, z - .1), "lElb": (-1.35, 0.35, -0.3)})

    def struck(x, y, z):
        return left(x, y, z) if shield else {"on": (1.5, (0, -.12, .05)), "lElb": (-1.45, 0.4, -0.5)}
    down = 14 if shield else 6
    # each blow rests on the shield (in the palm) for a frame before it springs off
    blow1 = {"root": (4, 2, -0.42), "chest": (10, 6), "arm": ((0.35, 1.12 + y, -1.25), down, 84), "flat": .8,
             **struck(-1.2, 0.5, -1.05), **ON}
    blow2 = {"root": (4, 2, -0.46), "chest": (11, 6), "arm": ((0.35, 1.08 + y, -1.28), down, 84), "flat": .8,
             **struck(-1.2, 0.46, -1.08), **ON}
    blow3 = {"root": (9, 0, -0.84), "chest": (22, 4), "arm": ((0.35, 0.72 + y, -1.5), down - 2, 84), "flat": .8,
             **struck(-1.2, 0.08, -1.3), "rAnk": RF, "lAnk": LS}
    return solve_keys([
        (0.06, "the shield comes up, the weapon rises", "linear", {
            "root": (1, 0, -0.1), "chest": (3, 2), "arm": ((0.98, 0.6, -1.0), 48, 8), "flat": 0,
            **left(-1.0, 0.35, -0.75), "rAnk": R0, "lAnk": L0}),
        (0.13, "high beside the right shoulder, on the toes", "out", {
            "root": (-3, 2, 0.0), "chest": (-5, 4), "arm": ((1.25, 1.6 + y, -0.7), 84, -40), "flat": .3,
            **left(-1.15, 0.8, -1.05), "rAnk": (0.65, -1.75, 0.1), "lAnk": (-0.5, -1.95, 0)}),
        (0.2, "HIT: banged on the rim, the right foot stamps", "in", blow1),
        (0.235, "it lies there", "linear", blow1),
        (0.295, "it springs off", "inOut", {
            "root": (-1, 2, -0.16), "chest": (-1, 5), "arm": ((1.12, 1.45 + y, -0.85), 82, -20), "flat": .3,
            **left(-1.15, 0.75, -1.05), **ON}),
        (0.36, "BANG", "in", blow2),
        (0.375, "it lies there", "linear", blow2),
        (0.45, "the highest swing, the left foot lifts", "out", {
            "root": (-4, 0, -0.08), "chest": (-8, 2), "arm": ((1.3, 1.8 + y, -0.6), 82, -50), "flat": .3,
            **left(-1.1, 0.9, -1.0), "rAnk": RF, "lAnk": (-0.68, -1.58, -0.5)}),
        (0.52, "BANG, the foot stamps ahead, the whole body behind it", "in", blow3),
        (0.54, "it lies there", "linear", blow3),
        (0.61, "leaning at them over the shield: well?", "out", {
            "root": (6, -2, -0.56), "chest": (16, -4), "arm": ((0.95, 0.85, -1.25), 34, 30), "flat": .1,
            **left(-1.2, 0.35, -1.15), "rAnk": RF, "lAnk": LS, "look": (5, 0)}),
        (0.7, "back to the guard, the feet close", "inOut", {
            "root": (1, 0, -0.14), "chest": (2, 0), "arm": ((1.0, 0.2, -0.85), 24, 5), "flat": 0,
            **left(-1.05, 0.12, -0.6), "rAnk": (0.55, -1.95, 0.12), "lAnk": (-0.5, -1.8, -0.35)}),
    ], tie=3, side=1)


KEYS = keys(True)
FREE = keys(False)
VARIANTS = [{"weapon": w, "keys": FREE, "recover": 0.3} for w in ("slash2h", "thrust")]
