import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bicie import beat, step
from muszka import A, Bow, C, Crossbow, E, S, keys

HEADER = """Heartseeker v1a (animacje.heartseeker, R01): "Silence". The bow goes up over the brow while the Hunter sinks on the right,
then on the left knee (0.07-0.28); from up there it comes slowly down as the string is drawn, to a full draw with the chest side-on
and the back leaning like a second bow (0.5). The aim (the loop 0.5-0.8) is dead still but for one heartbeat: the chest opens
and the string elbow pulls a little further, the bow and the aim do not move. The arrow leaves at 0.8; only then everything lets
go (0.86), the arms stay wide open behind the arrow (0.93-1.08), the left foot comes under and he rises.
Main keys: the bow (upright, level at the target). Crossbow variant: the nose high, then down onto the line, the stock at the cheek.
Generated: tools/anim/film/kin.py build v1a.spec.py (arms and legs: ../drawBead/muszka.py, the loop: bicie.py)."""
META = {"recover": 0.24, "loop": (0.5, 0.8), "run": True}
MODE = "upright"
MAIN = "l"
R0, L0 = S(.34, 0, 4), S(-.34, 0, 4)
RK, LK = A(.4, -1.64, .97, (.55, -1, -.35)), A(-.4, -1.64, .92, (-.55, -1, -.35))

FULL = ((-34, 3, -.95), (-64, 6, 0), E(-.38, .5, -1.8), (0, 16, 0))
rows = [
 (0.07, "the right foot goes back", "linear", (-4, -4, -.05), (-8, -4, 0), ("arm", -40, 4, 20), (10, -20, 0), (.8, .2, -.6), (1.2, .7, 0), A(.37, -1.42, .6, (0, -.4, -1)), A(-.35, -1.68, .12, (0, -.2, -1))),
 (0.17, "the right knee is down, the bow rises", "inOut", (-10, 2, -.8), (-20, 4, 0), ("arm", 12, 6, 20), (-30, 15, 0), C(.4, 1.9, -.75), C(1.35, 1.8, -.2), RK, A(-.37, -1.56, .6, (-.1, -.5, -1))),
 (0.28, "both knees, the bow above the brow", "out", (-20, 6, -.95), (-42, 12, 0), ("arm", 34, 6, 10), (-55, 20, 0), C(.4, 2.0, -.7), C(1.4, 2.0, 0), RK, LK),
 (0.5, "FULL DRAW", "inOut", *FULL, (.05, .66, .42), C(1.5, 1.95, .4), RK, LK),
 (0.86, "everything lets go", "out", (-36, 8, -.96), (-70, 14, 0), ("arm", -20, 3, 4), (-6, 18, 0), C(1.6, 1.75, .5), C(1.5, 1.6, .3), RK, LK),
 (0.93, "the arms wide open", "out", (-36, 6, -.96), (-70, 11, 0), ("arm", -24, 6, 3), (2, 16, 0), C(2.1, 1.75, .4), C(1.5, 1.6, .25), RK, LK),
 (1.08, "stays so", "inOut", (-34, 4, -.95), (-68, 7, 0), ("arm", -28, 6, 3), (6, 14, 0), C(2.08, 1.55, .35), C(1.5, 1.45, .2), RK, LK),
 (1.15, "the hips lift, the left foot is free", "in", (-24, 0, -.62), (-48, 0, 0), ("arm", -40, 6, 6), (10, 12, 0), C(1.8, 1.1, .2), C(1.4, 1.2, .15), RK, A(-.42, -1.44, .5, (-.1, -.1, -1))),
 (1.22, "the left foot comes under", "out", (-14, -4, -.6), (-28, -4, 0), ("arm", -50, 4, 10), (14, 10, 0), C(1.5, .5, .1), C(1.3, .9, .1), RK, S(-.42, -.62, 8)),
 (1.32, "up", "linear", (-6, -4, -.3), (-10, -4, 0), ("arm", -66, 4, 14), (12, 5, 0), C(1.2, .15, 0), C(1.15, .8, .1), A(.37, -1.55, .5, (0, -.3, -1)), S(-.36, -.1, 5)),
 (1.4, "feet home", "inOut", (-2, 0, -.03), (-4, 0, 0), (-.92, -.06, -.45), (6, 0, 0), (1.05, -.08, 0), (1.05, .8, .1), R0, L0, .6),
]
KEYS = beat(keys(Bow(), rows, 3, [(0, 0)] * len(rows), {.28: 4, .5: 6, }))

ON = ("stock", -.36, -.06)
G = C(-.5, 1.5, -1.05)
XF = ((-20, 3, -.95), (-34, 4, 0), G, (0, -60, 0), ON, C(1.45, 1.6, -.1))
x = [
 (0.07, "the right foot goes back", "linear", (-4, -4, -.05), (-8, -4, 0), (-.85, .15, -.9), (12, -5, 0), (.75, .1, -.5), (1.2, .7, 0), RK if 0 else A(.37, -1.42, .6, (0, -.4, -1)), A(-.35, -1.68, .12, (0, -.2, -1))),
 (0.17, "the right knee is down, the crossbow rises", "inOut", (-10, 2, -.8), (-14, 0, 0), C(-.55, 1.1, -1.1), (12, -30, 0), ON, C(1.3, 1.1, -.4), RK, A(-.37, -1.56, .6, (-.1, -.5, -1))),
 (0.28, "both knees, the nose high", "out", (-16, 6, -.95), (-26, 10, 0), C(-.5, 1.6, -1.0), (-16, -50, 0), ON, C(1.4, 1.4, -.2), RK, LK),
 (0.5, "ON THE HEART", "inOut", *XF, RK, LK),
 (0.86, "the kick", "out", (-24, 9, -.96), (-42, 17, 0), C(-.52, 1.55, -.85), (-13, -58, 0), ON, C(1.45, 1.5, .05), RK, LK),
 (0.95, "back on the line", "inOut", (-21, 4, -.96), (-36, 6, 0), G, (-2, -58, 0), ON, C(1.45, 1.5, -.1), RK, LK),
 (1.08, "stays so", "inOut", (-20, 3, -.95), (-34, 4, 0), C(-.5, 1.35, -1.08), (4, -50, 0), ON, C(1.4, 1.35, -.1), RK, LK),
 (1.15, "the hips lift, the left foot is free", "in", (-16, 0, -.62), (-27, 0, 0), C(-.55, 1.1, -1.1), (10, -38, 0), ON, C(1.35, 1.2, -.1), RK, A(-.42, -1.44, .5, (-.1, -.1, -1))),
 (1.22, "the left foot comes under", "out", (-12, -4, -.6), (-20, -4, 0), C(-.6, .8, -1.12), (15, -25, 0), ON, C(1.3, 1.0, -.1), RK, S(-.42, -.62, 8)),
 (1.32, "up", "linear", (-6, -4, -.3), (-10, -4, 0), C(-.95, .15, -.75), (12, -5, 0), C(.9, .15, -.35), C(1.15, .8, 0), A(.37, -1.55, .5, (0, -.3, -1)), S(-.36, -.1, 5)),
 (1.4, "feet home", "inOut", (-2, 0, -.03), (-4, 0, 0), (-.95, -.08, -.42), (8, 0, 0), (1.03, -.08, -.05), (1.05, .8, .1), R0, L0, .6),
]


def feet(out):
    step(out, .115, "l", A(-.36, -1.52, .32, (0, -.4, -1)))
    return step(out, 1.183, "l", A(-.44, -1.6, -.15, (-.1, .1, -1)))


feet(KEYS)
print("== crossbow")
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": feet(beat(keys(Crossbow(), x, 3, [(0, 0)] * len(x), {.28: 4, .5: 11,  .86: 7, .95: 6}, "forward"), pull=(0, 0, 0)))}]
