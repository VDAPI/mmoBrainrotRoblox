import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bicie import beat, step
from muszka import A, Bow, C, Crossbow, E, S, keys

HEADER = """Heartseeker v1b (animacje.heartseeker, R01): "Sniper". The left leg shoots out long over the ground, the Hunter drops low over his
right heel, the knee wide out (0.07-0.2), and turns the chest side-on behind the bow, held aslant on the left of the body (0.33). The
full draw (0.5) is low and wide: the long leg on the ground, the wide knee, the whole bow aslant in sight. The aim (the loop 0.5-0.8) holds the breath: one
heartbeat of the chest and the elbow, the bow and the aim do not move. The arrow leaves at 0.8, the chest is thrown up and
the string hand flies back (0.86), he looks after the arrow over the lowered bow (1.08), the long leg comes back and he rises.
Main keys: the bow. Crossbow variant: the same seat, the stock at the cheek, the limbs aslant.
Generated: tools/anim/film/kin.py build v1b.spec.py (arms and legs: ../drawBead/muszka.py, the loop: bicie.py)."""
META = {"recover": 0.24, "loop": (0.5, 0.8), "run": True}
MODE = "upright"
MAIN = "l"
R0, L0 = S(.34, 0, 4), S(-.34, 0, 4)
RS = A(.64, -1.67, .95, (1, -.55, -.7))          # low over the right heel, the knee out on the ground
LS = A(-.92, -1.8, -1.7, (-1, .35, -.1))      # the left leg long along the ground, the foot lies on its side
W = -1.25
RD = A(.52, -1.46, .68, (.4, -.6, -1))

FULL = ((-14, -8, W), (-46, -4, 16), E(-.2, .5, -1.85), (0, -26, 0))   # the whole bow beside the body for the player's camera
rows = [
 (0.07, "the left foot shoots out", "linear", (0, -4, -.12), (-4, -10, 0), ("arm", -60, 4, 18), (14, 0, 0), (.7, .1, -.7), (1.2, .6, -.2), S(.42, .05, 14), A(-.6, -1.7, -.7, (-.2, .3, -1))),
 (0.14, "the right heel is up, he drops", "linear", (-2, -4, -.72), (-9, -13, 0), ("arm", -55, 2, 20), (18, -25, 0), C(.5, .7, -.85), C(1.35, .8, -.3), RD, A(-.8, -1.72, -1.25, (-.3, .8, -.5))),
 (0.2, "sits down on the right heel", "linear", (-4, -4, W), (-14, -16, 0), ("arm", -50, 0, 20), (24, -50, 0), C(.3, .8, -.9), C(1.4, .8, -.4), RS, LS),
 (0.33, "the bow flat over the long leg", "inOut", (-9, -6, W), (-34, -10, 11), E(-.25, .6, -1.7), (8, -32, 0), ("draw", .6, 0), C(1.8, 1.4, -.1), RS, LS),
 (0.5, "FULL DRAW", "inOut", *FULL, ("draw", 1.75, 0), C(2.2, 1.8, .2), RS, LS),
 (0.86, "thrown back", "out", (-16, 2, W), (-49, 8, 12), E(-.3, .8, -1.75), (-12, -28, 0), C(1.6, .75, .75), C(1.5, 1.2, .5), RS, LS),
 (0.95, "sits back on the heel", "out", (-15, -3, W), (-48, 2, 14), E(-.25, .62, -1.8), (0, -26, 0), C(2.15, 1.15, .7), C(1.5, 1.25, .35), RS, LS),
 (1.08, "looks after it", "inOut", (-11, -4, W), (-36, -6, 7), ("arm", -40, 0, 14), (14, -45, 0), C(1.8, .3, .4), C(1.4, .85, .2), RS, LS),
 (1.2, "the left foot comes back", "inOut", (-4, -8, -.9), (-14, -14, 0), ("arm", -55, 2, 16), (14, -20, 0), C(1.38, .05, .12), C(1.2, .7, .08), A(.55, -1.55, .78, (.3, -.6, -1)), A(-.62, -1.6, -1.0, (-.7, .5, -1))),
 (1.31, "up", "linear", (-2, -4, -.4), (-8, -6, 0), ("arm", -66, 4, 14), (12, -5, 0), C(1.2, -.03, .04), C(1.1, .7, .05), A(.38, -1.58, .32, (0, -.2, -1)), S(-.36, -.25, 5)),
 (1.4, "feet home", "inOut", (0, 0, -.03), (-3, 0, 0), (-.92, -.06, -.45), (6, 0, 0), (1.05, -.08, 0), (1.05, .8, .1), R0, L0, .6),
]
KEYS = beat(keys(Bow(), rows, 4, [(0, 0)] * len(rows), {.33: 8, .5: 13, .86: 7, .95: 9}), lean=3.5, pull=(.05, .05, .18))

ON = ("stock", -.36, -.06)
XF = ((-10, -8, W), (-30, -20, -4), E(0, 1.5, -1.35), (0, -60, 0), ON, C(1.45, 1.1, -.3))
x = [
 (0.07, "the left foot shoots out", "linear", (0, -4, -.12), (-3, -10, 0), (-.85, 0, -.85), (16, -6, 0), (.8, .1, -.5), (1.2, .6, -.1), S(.42, .05, 14), A(-.6, -1.7, -.7, (-.2, .3, -1))),
 (0.14, "the right heel is up, he drops", "linear", (-2, -4, -.72), (-6, -13, 0), C(-.72, .8, -1.1), (22, -15, 0), C(.4, .7, -.8), C(1.3, .85, -.3), RD, A(-.8, -1.72, -1.25, (-.3, .8, -.5))),
 (0.2, "sits down on the right heel", "linear", (-4, -4, W), (-10, -16, 0), C(-.6, .65, -1.12), (26, -25, 0), ON, C(1.3, .9, -.4), RS, LS),
 (0.33, "the crossbow over the long leg", "inOut", (-7, -6, W), (-20, -20, -2), E(0, 1.4, -1.45), (8, -55, 0), ON, C(1.4, 1.0, -.35), RS, LS),
 (0.5, "ON THE HEART", "inOut", *XF, RS, LS),
 (0.86, "thrown back", "out", (-13, 1, W), (-37, -5, -2), E(-.05, 1.75, -1.15), (-12, -60, 0), ON, C(1.45, 1.2, -.1), RS, LS),
 (0.95, "sits back on the heel", "out", (-11, -4, W), (-32, -13, -3), E(0, 1.6, -1.3), (-1, -60, 0), ON, C(1.45, 1.1, -.2), RS, LS),
 (1.08, "looks after it", "inOut", (-6, -4, W), (-16, -12, 0), C(-.55, .8, -1.12), (12, -25, 0), ON, C(1.35, 1.0, -.2), RS, LS),
 (1.2, "the left foot comes back", "inOut", (-4, -8, -.9), (-10, -14, 0), C(-.75, .5, -1.05), (16, -15, 0), C(.7, .5, -.6), C(1.25, .8, -.1), A(.55, -1.55, .78, (.3, -.6, -1)), A(-.62, -1.6, -1.0, (-.7, .5, -1))),
 (1.31, "up", "linear", (-2, -4, -.4), (-6, -6, 0), C(-.95, .15, -.75), (12, -5, 0), C(.9, .15, -.35), C(1.15, .8, 0), A(.38, -1.58, .32, (0, -.2, -1)), S(-.36, -.25, 5)),
 (1.4, "feet home", "inOut", (0, 0, -.03), (-2, 0, 0), (-.95, -.08, -.42), (8, 0, 0), (1.03, -.08, -.05), (1.05, .8, .1), R0, L0, .6),
]


def feet(out):
    step(out, .1, "r", A(.46, -1.52, .3, (.2, -.4, -1)))
    return step(out, 1.135, "l", A(-.84, -1.6, -1.42, (-1, .5, -.5)))


feet(KEYS)
print("== crossbow")
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": feet(beat(keys(Crossbow(), x, 4, [(0, 0)] * len(x), {.33: 5, .5: 14,  .86: 6}, "forward"), pull=(0, 0, 0)))}]
