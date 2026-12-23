import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muszka import A, Bow, bridge, C, Crossbow, E, S, keys, turn

HEADER = """Draw a Bead v1b (animacje.drawBead, R01): the ambush. The Hunter drops into a wide squat with the weapon low, its nose
on the ground in front of the prey (0.125), and lifts it up the prey's legs to the heart, the chest folded forward and the
eye on the line (0.25: the mark). There is no shot: the body sinks deeper behind the weapon, the head tilts onto it (0.45),
follows the prey from cover, about 20 degrees (0.62), holds the breath (0.77), then eases the weapon down, the nose level (0.83), and stands up (0.89).
Crossbow variant: limbs aslant. Main keys: the bow almost flat, the string half drawn, let down, never loosed.
The aim is all in the chest (no yaw or pitch of the root), so on the run the weapon still looks at the target.
Generated: tools/anim/film/kin.py build v1b.spec.py (the eye-line hold: muszka.py)."""
META = {"recover": 0.29, "hit": 0.25, "run": True}
MODE = "upright"
MAIN = "l"
R0, L0 = S(.34, 0, 4), S(-.34, 0, 4)
RF, LF = S(.84, 1.02, 34), S(-.72, -.74, 20)
RU, LU = A(.5, -1.7, .12, (.4, 0, -1)), A(-.5, -1.68, -.3, (-.35, 0, -1))

AIM = ((-20, -26, -2), E(-.25, 1.74, -1.1), (0, -74, 0))
rows = [
 (0.05, "drops", "linear", (0, 0, -.25), (-4, -10, 0), ("arm", -66, 4, 16), (14, 0, 0), (.7, .1, -.7), (1.2, .6, -.2), S(.42, .06, 14), LU),
 (0.125, "low, the bow along the ground", "out", (0, 0, -.64), (-14, -30, 0), ("arm", -54, 4, 20), (32, -50, 0), C(.25, .8, -.9), C(1.4, .8, -.4), RF, LF),
 (0.25, "UP THE LEGS TO THE HEART", "inOut", (0, 0, -.52), *AIM, ("draw", .5, 0), C(1.5, 1.6, -.2), RF, LF),
 (0.45, "sinks behind the bow", "inOut", (0, 0, -.74), *turn(AIM, -3), ("draw", .6, 0), C(1.5, 1.7, -.1), RF, LF),
 (0.62, "follows the prey, unseen", "inOut", (0, 0, -.75), *turn(AIM, 12), ("draw", .66, 0), C(1.5, 1.7, -.1), RF, LF),
 (0.77, "holds the breath", "linear", (0, 0, -.75), *turn(AIM, 14), ("draw", .66, 0), C(1.5, 1.7, -.1), RF, LF),
 (0.89, "rises", "inOut", (0, 0, -.35), (-12, -10, 0), ("arm", -50, 0, 24), (12, -25, 0), C(.35, .8, -.8), C(1.35, .7, -.2), S(.42, .06, 14), LU),
 (0.98, "feet home", "inOut", (0, 0, -.04), (-3, 0, 0), (-.92, -.06, -.45), (6, 0, 0), (1.05, -.08, 0), (1.05, .8, .1), R0, L0, .6),
]
LOOK = [(-6, 0), (-16, 0), (0, 0), (-3, -3), (-4, 12), (-4, 14), (0, 0), (0, 0)]
KEYS = keys(Bow(), rows, 2, LOOK, {.25: 3, .45: 16, .62: 17, .77: 17, .89: 4})

bridge(KEYS, .19, ("in", "out"), (26, 78), (RF, LF))
bridge(KEYS, .83, ("in", "out"), (40, 85), (RF, LF))

ON = ("stock", -.36, -.06)
XAIM = ((-15, -28, 4), E(-.17, 1.69, -1.0), (0, -48, 0))
x = [
 (0.05, "drops", "linear", (0, 0, -.25), (-3, -10, 0), (-.85, -.1, -.8), (20, -6, 0), (.8, .1, -.5), (1.2, .6, -.1), S(.42, .06, 14), LU),
 (0.125, "low, the nose on the ground before the prey", "out", (0, 0, -.64), (-8, -30, 0), C(-.62, .65, -1.1), (36, -35, 0), ON, C(1.3, .9, -.4), RF, LF),
 (0.25, "UP THE LEGS TO THE HEART", "inOut", (0, 0, -.52), *XAIM, ON, C(1.45, 1.5, -.35), RF, LF),
 (0.45, "sinks behind the stock", "inOut", (0, 0, -.74), *turn(XAIM, -3), ON, C(1.45, 1.5, -.35), RF, LF),
 (0.62, "follows the prey, unseen", "inOut", (0, 0, -.75), *turn(XAIM, 12), ON, C(1.45, 1.5, -.35), RF, LF),
 (0.77, "holds the breath", "linear", (0, 0, -.75), *turn(XAIM, 14), ON, C(1.45, 1.5, -.35), RF, LF),
 (0.89, "rises", "inOut", (0, 0, -.35), (-7, -10, 0), C(-.75, .6, -1.1), (18, -25, 0), ON, C(1.3, .85, -.2), S(.42, .06, 14), LU),
 (0.98, "feet home", "inOut", (0, 0, -.04), (-2, 0, 0), (-.95, -.08, -.42), (8, 0, 0), (1.03, -.08, -.05), (1.05, .8, .1), R0, L0, .6),
]
print("== crossbow")
X = keys(Crossbow(), x, 2, LOOK, {.25: 3, .45: 16, .62: 17, .77: 17, .89: 4}, "forward")
bridge(X, .19, ("in", "out"), (-6, 2), (RF, LF), "forward")
bridge(X, .83, ("in", "out"), (-3, 9), (RF, LF), "forward")
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": X}]
