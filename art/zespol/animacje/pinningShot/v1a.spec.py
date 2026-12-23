import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gwozdz import A, Bow, C, Crossbow, S, keys

HEADER = """Pinning Shot v1a (animacje.pinningShot): from above. A quick dip (0.08) and a hop off both feet (0.14); at the top,
nearly a stud up with the legs tucked unevenly, the chest folds over the target and the arrow leaves steeply down at its feet
(0.28, about 32 degrees). The body falls after the arrow and lands wide on both feet, the bow hammering down (0.42) and held
low over the pin (0.5), the string hand high for balance; then up. No `run`: a jump plays whole. Crossbow: one-handed, held out
on the left where the player sees it (44 degrees down), the right hand up, the kick in the fall, the nose down on landing.
Generated: tools/anim/film/kin.py build v1a.spec.py (arms and legs: gwozdz.py)."""
META = {"recover": 0.22, "release": 0.28}
MODE = "upright"
MAIN = "l"
R0, L0 = S(.34, 0, 4), S(-.34, 0, 4)
RT, LT = A(.36, -1.72, .1), A(-.36, -1.72, .1)
RA, LA = A(.65, -.35, .6), A(-.45, -.45, -.6)
RD, LD = A(.62, -1.3, .55), A(-.48, -1.35, -.45)
RL, LL = S(.85, .35, 38), S(-.62, -.6, 14)

rows = [
 (0.035, "the knees give", "linear", (-4, -7, -.2), (-8, -15, 0), ("arm", -66, 5, 16), (12, 8, 0), (.6, .1, -.85), (1.2, .6, -.2), R0, L0),
 (0.08, "gathers: a deep dip, the arrow on the string", "out", (-8, -14, -.5), (-16, -30, 0), ("arm", -58, 8, 18), (16, 14, 0), (.1, .1, -1.15), (1.15, .4, -.3), R0, L0),
 (0.14, "off both feet, the bow comes up", "in", (-14, 0, .22), (-30, -4, 0), ("arm", -30, 8, 12), (2, 24, 0), (.25, 1.1, -1.0), (1.1, 1.5, -.2), RT, LT),
 (0.22, "rising, drawn, folding over the target", "out", (-20, -6, .8), (-50, -20, 0), ("arm", -50, 10, 4), (28, 30, 0), C(.3, 1.45, -.3), C(1.25, 1.75, .3), RA, LA),
 (0.28, "RELEASE at the top, steeply down", "out", (-22, -12, .9), (-54, -32, 0), ("arm", -63, 12, 2), (40, 32, 0), C(.45, 1.35, -.25), C(1.4, 1.8, .15), RA, LA),
 (0.31, "the string hand springs off", "out", (-22, -12, .82), (-52, -32, 0), ("arm", -64, 13, 2), (42, 32, 0), (1.15, 2.1, .35), (1.25, 2.0, .5), A(.65, -.6, .6), A(-.46, -.75, -.57)),
 (0.35, "falling after the arrow, the string hand thrown up", "linear", (-20, -12, .5), (-44, -30, 0), ("arm", -66, 16, 4), (46, 34, 0), (1.45, 2.6, .8), (1.1, 2.2, .7), RD, LD),
 (0.42, "LANDS wide on both feet, the bow hammers down", "in", (-14, -12, -.5), (-24, -36, 0), ("arm", -76, 14, 6), (52, 30, 0), (1.6, 1.9, .5), (1.4, 1.5, .3), RL, LL),
 (0.5, "held low over the pin", "out", (-14, -12, -.55), (-22, -36, 0), ("arm", -76, 14, 8), (50, 28, 0), (1.75, 1.5, .5), (1.4, 1.2, .3), RL, LL),
 (0.6, "up", "inOut", (-6, -4, -.2), (-10, -10, 0), ("arm", -70, 8, 16), (22, 10, 0), (1.3, .2, .2), (1.2, .7, .2), S(.48, .3, 15), A(-.38, -1.75, -.4)),
 (0.68, "feet home", "inOut", (-2, 0, -.04), (-3, 0, 0), (-.92, -.06, -.45), (6, 0, 0), (1.05, -.08, 0), (1.05, .8, .1), R0, L0, .6),
]
KEYS = keys(Bow(), rows, 4)

x = [
 (0.035, "the knees give", "linear", (-2, -7, -.2), (-3, -15, 0), (-1.15, .0, -.55), (10, 0, 0), (1.2, -.1, .2), (1.15, .65, .2), R0, L0),
 (0.08, "gathers: a deep dip, the crossbow out on the left", "out", (-4, -14, -.5), (-6, -30, 0), C(-1.5, .3, -.65), (12, 0, 0), (1.35, -.15, .55), (1.3, .5, .4), R0, L0),
 (0.14, "off both feet, the arms fly open", "in", (-3, 0, .22), (-4, -4, 0), C(-1.6, .5, -.9), (6, 0, 0), (1.6, .9, .1), (1.4, 1.0, .1), RT, LT),
 (0.22, "rising, folding over the target", "out", (-2, -6, .8), (-2, -20, 0), C(-1.6, .5, -.9), (32, 0, 0), C(1.75, 1.75, .2), C(1.45, 1.5, .1), RA, LA),
 (0.28, "RELEASE at the top, one-handed, steeply down", "out", (-2, -12, .9), (-2, -32, 0), C(-1.6, .5, -.9), (45, 0, 0), C(1.7, 2.0, .25), C(1.45, 1.6, .15), RA, LA),
 (0.35, "the kick throws the nose up in the fall", "out", (-2, -8, .5), (-2, -20, 0), C(-1.6, .5, -.9), (22, 0, 0), C(1.7, 2.0, .2), C(1.45, 1.6, .1), RD, LD),
 (0.42, "LANDS wide on both feet, the nose hammers down", "in", (-2, -12, -.55), (-2, -36, 0), C(-1.6, .5, -.9), (52, 0, 0), C(1.75, 1.75, .2), C(1.45, 1.5, .1), RL, LL),
 (0.5, "held low over the pin", "out", (-2, -12, -.57), (-2, -36, 0), C(-1.6, .5, -.9), (50, 0, 0), C(1.75, 1.45, .2), C(1.4, 1.3, .1), RL, LL),
 (0.6, "up", "inOut", (-4, -4, -.2), (-6, -10, 0), (-1.2, .0, -.65), (18, 0, 0), (1.4, .3, .1), (1.2, .7, .1), S(.55, .15, 15), A(-.42, -1.75, -.25)),
 (0.68, "feet home", "inOut", (-2, 0, -.04), (-3, 0, 0), (-.95, -.08, -.4), (8, 0, 0), (1.05, -.08, 0), (1.05, .8, .1), R0, L0, .6),
]
print("== crossbow")
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": keys(Crossbow(), x, 4, mode="forward")}]
