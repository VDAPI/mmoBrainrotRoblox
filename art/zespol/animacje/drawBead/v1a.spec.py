import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muszka import A, Bow, C, Crossbow, E, S, keys, turn

HEADER = """Draw a Bead v1a (animacje.drawBead, R01): the cheek on the stock. The left foot steps in and both hands take the
weapon low (0.11); one hard move brings it up onto the line of the eye, the right elbow high out to the side (0.25: the
mark). There is no shot: the body stays tall and quiet, the head goes down sideways onto the stock (0.42), the whole upper
body swings slowly to the left with the prey (0.62), the breath is held (0.78), and only then the weapon is eased down (0.89).
Crossbow variant: limbs on edge beside the face. Main keys: the bow canted left, the string half drawn, let down, never loosed.
The aim is all in the chest (no yaw or pitch of the root), so on the run the weapon still looks at the target.
Generated: tools/anim/film/kin.py build v1a.spec.py (the eye-line hold: muszka.py)."""
META = {"recover": 0.28, "hit": 0.25, "run": True}
MODE = "upright"
MAIN = "l"
R0, L0 = S(.34, 0, 4), S(-.34, 0, 4)
RF, LF = S(.4, .42, 24), S(-.3, -.42, 0)
RU, LU = A(.4, -1.74, .3), A(-.32, -1.74, -.3)

AIM = ((-15, -14, 6), E(-.02, 1.8, -1.15), (0, -50, 0))
rows = [
 (0.05, "the knees give, the arrow taken", "linear", (0, 0, -.1), (-6, -4, 0), ("arm", -66, 4, 16), (10, 0, 0), (.75, .2, -.6), (1.2, .7, -.1), S(.36, .06, 6), A(-.34, -1.8, -.2)),
 (0.11, "steps in, the bow low", "inOut", (0, 0, -.16), (-12, -6, 0), ("arm", -46, -2, 24), (16, -20, 0), C(.3, .85, -.85), C(1.4, .8, -.3), RU, LF),
 (0.25, "ON THE EYE", "out", (0, 0, -.02), *AIM, ("draw", .5, 0), C(1.5, 1.75, -.2), RF, LF),
 (0.42, "the cheek goes down to the arrow", "inOut", (0, 0, -.06), *AIM, ("draw", .6, 0), C(1.5, 1.8, -.1), RF, LF),
 (0.62, "follows the prey", "inOut", (0, 0, -.08), *turn(AIM, 5), ("draw", .68, 0), C(1.5, 1.8, -.05), RF, LF),
 (0.78, "breath held", "linear", (0, 0, -.09), *turn(AIM, 5), ("draw", .68, 0), C(1.5, 1.8, -.05), RF, LF),
 (0.89, "eased down", "inOut", (0, 0, -.09), (-10, -5, 0), ("arm", -50, 0, 24), (12, -15, 0), C(.35, .8, -.8), C(1.35, .7, -.2), RU, LU),
 (0.98, "feet home", "inOut", (0, 0, -.03), (-3, 0, 0), (-.92, -.06, -.45), (6, 0, 0), (1.05, -.08, 0), (1.05, .8, .1), R0, L0, .6),
]
LOOK = [(0, 0), (-3, 0), (0, 0), (-4, 0), (-4, 10), (-4, 10), (0, 0), (0, 0)]
KEYS = keys(Bow(), rows, 2, [(p, y / 2) for p, y in LOOK], {.25: 2, .42: 18, .62: 20, .78: 20, .89: 5})

ON = ("stock", -.36, -.06)
XAIM = ((-15, -8, 0), E(-.1, 2.0, -1.27), (0, -82, 0))
x = [
 (0.05, "the knees give", "linear", (0, 0, -.1), (-3, -4, 0), (-.9, .05, -.75), (14, -4, 0), (.8, .15, -.5), (1.2, .7, 0), S(.36, .06, 6), A(-.34, -1.8, -.2)),
 (0.11, "steps in, both hands on the stock", "inOut", (0, 0, -.16), (-6, -6, 0), C(-.6, .85, -1.15), (22, -30, 0), ON, C(1.3, .95, -.4), RU, LF),
 (0.25, "ON THE EYE", "out", (0, 0, -.02), *XAIM, ON, C(1.5, 1.8, -.3), RF, LF),
 (0.42, "the cheek laid on the stock", "inOut", (0, 0, -.06), *XAIM, ON, C(1.5, 1.85, -.3), RF, LF),
 (0.62, "follows the prey", "inOut", (0, 0, -.08), *turn(XAIM, 10), ON, C(1.5, 1.85, -.3), RF, LF),
 (0.78, "breath held", "linear", (0, 0, -.09), *turn(XAIM, 10), ON, C(1.5, 1.85, -.3), RF, LF),
 (0.89, "eased down", "inOut", (0, 0, -.09), (-7, -4, 0), C(-.72, .7, -1.15), (14, -30, 0), ON, C(1.3, .9, -.2), RU, LU),
 (0.98, "feet home", "inOut", (0, 0, -.03), (-2, 0, 0), (-.95, -.08, -.42), (8, 0, 0), (1.03, -.08, -.05), (1.05, .8, .1), R0, L0, .6),
]
print("== crossbow")
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": keys(Crossbow(), x, 2, LOOK, {.25: 2, .42: 18, .62: 20, .78: 20, .89: 5}, "forward")}]
