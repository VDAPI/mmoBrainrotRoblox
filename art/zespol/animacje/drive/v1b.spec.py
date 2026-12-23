import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "stormArrow"))
from burza import A, Bow, C, Crossbow, S, keys

HEADER = """Drive v1b (animacje.drive, R01): "the stamp". A dip (0.09), then he rises tall on the left leg with the right knee pulled up and
out while the weapon goes up and forward (0.31); RELEASE on one leg, about 54 degrees up and never past plumb (0.38). At once the right foot
stamps down in front and both arms are flung wide and low (0.46), a wall that sinks in (0.53): the beaters scaring the game. Then the
ring closes: both arms meet in front (0.63) and haul in to the belt as the weight rocks back (0.71). Crossbow: both hands on the stock
at the shot and again when the ring closes.
Generated: tools/anim/film/kin.py build v1b.spec.py (arms and legs: ../stormArrow/burza.py)."""
META = {"recover": 0.25, "release": 0.38, "hit": 0.38, "run": True}
MODE = "upright"
MAIN = "l"
R0, L0 = S(.34, 0, 4), S(-.34, 0, 4)
RF, LF = S(1.0, -.62, 22), S(-.5, .3, 16)

rows = [
 (0.04, "the knees give", "linear", (-3, -2, -.08), (-8, -6, 0), ("arm", -66, 6, 12), (10, 3, 0), (.85, .1, -.55), (1.3, .75, -.1), S(.34, 0, 5), A(-.42, -1.68, .16)),
 (0.09, "dips, the bow low", "out", (-6, -5, -.27), (-16, -12, 0), ("arm", -55, 10, 12), (12, 5, 0), (.45, .3, -.85), (1.35, .7, -.2), S(.34, 0, 6), S(-.5, .3, 16)),
 (0.2, "rises on the left leg, the right knee comes up", "inOut", (-14, 0, -.05), (-36, 2, 0), ("arm", -5, 10, 10), (-28, 5, 0), C(.5, 1.5, -.7), C(1.45, 1.6, -.1), A(.7, -1.45, -.2, (.6, 0, -1)), LF),
 (0.31, "tall on one leg, full draw", "out", (-22, 4, .0), (-52, 8, 0), ("arm", 18, 8, 5), (-50, 5, 0), C(.6, 1.55, -.2), C(1.45, 1.9, .1), A(.92, -1.14, -.42, (.9, 0, -.8)), LF),
 (0.38, "RELEASE, the knee at its highest", "inOut", (-22, 6, .02), (-54, 12, 0), ("arm", 22, 8, 3), (-54, 5, 0), C(.68, 1.55, -.1), C(1.45, 1.95, .1), A(1.0, -.86, -.58, (1, .3, -.7)), LF),
 (0.46, "THE STAMP: arms flung wide", "inOut", (-2, -8, -.5), (-2, -16, 0), ("arm", -12, 76, 5), (-18, 0, 50), (2.3, .7, 0), (1.8, .6, .4), RF, LF),
 (0.53, "the wall of arms sinks in", "out", (0, -9, -.57), (0, -20, 0), ("arm", -20, 82, 4), (-10, 0, 56), (2.3, .5, .05), (1.8, .5, .4), RF, LF),
 (0.63, "THE RING CLOSES at arms' length", "inOut", (0, -5, -.55), (0, -14, 0), ("arm", -22, 12, 20), (-10, 40, 0), (.3, .75, -1.55), (1.3, .7, -.6), RF, LF),
 (0.71, "hauled in to the belt, the weight rocks back", "out", (0, 8, -.57), (0, 13, 0), ("arm", -36, 14, 50), (0, 40, 0), (.95, .6, -.75), (1.8, .75, .3), RF, LF),
 (0.77, "the front foot comes home", "inOut", (0, 1, -.16), (0, 2, 0), ("arm", -58, 8, 25), (8, 10, 0), (.95, .1, -.5), (1.25, .7, .1), A(.65, -1.7, -.3), A(-.42, -1.67, .15)),
 (0.82, "up", "inOut", (0, 0, -.03), (0, 0, 0), (-.92, -.06, -.45), (6, 0, 0), (1.05, -.08, -.1), (1.05, .8, .1), R0, L0, .6),
]
LOOK = [(0, 0), (-5, 0), (5, 0), (20, 0), (24, 0), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0)]
KEYS = keys(Bow(), rows, 4, LOOK)
ON = ("stock", -.36, -.06)
x = [
 (0.04, "the knees give", "linear", (-3, -2, -.08), (-5, -6, 0), (-.9, -.05, -.65), (10, -2, 0), (.85, .05, -.5), (1.2, .7, 0), S(.34, 0, 5), A(-.42, -1.68, .16)),
 (0.09, "dips, the nose low", "out", (-6, -5, -.27), (-10, -12, 0), (-.8, .0, -.85), (18, -5, 0), (.5, .15, -.75), (1.2, .7, 0), S(.34, 0, 6), S(-.5, .3, 16)),
 (0.2, "rises on the left leg, the right knee comes up", "inOut", (0, 0, -.05), (4, 2, 0), C(-.36, .9, -1.04), (-26, -18, 0), ON, C(1.35, .9, -.1), A(.7, -1.45, -.2, (.6, 0, -1)), LF),
 (0.31, "tall on one leg, the nose at the sky", "out", (2, 4, .0), (8, 7, 0), C(-.34, .95, -1.04), (-46, -20, 0), ON, C(1.4, .9, .0), A(.92, -1.14, -.42, (.9, 0, -.8)), LF),
 (0.38, "RELEASE, the knee at its highest", "inOut", (2, 6, .02), (10, 10, 0), C(-.34, .97, -1.06), (-52, -20, 0), ON, C(1.4, .9, .0), A(1.0, -.86, -.58, (1, .3, -.7)), LF),
 (0.46, "THE STAMP: arms flung wide", "inOut", (-2, -8, -.5), (-2, -16, 0), C(-1.95, .95, -.65), (-6, 0, 15), (2.3, .7, 0), (1.8, .6, .4), RF, LF),
 (0.53, "the wall of arms sinks in", "out", (0, -9, -.57), (0, -20, 0), C(-1.95, .9, -.7), (0, 0, 20), (2.3, .5, .05), (1.8, .5, .4), RF, LF),
 (0.63, "THE RING CLOSES at arms' length", "inOut", (0, -5, -.55), (0, -14, 0), C(-.4, .8, -1.1), (2, -18, 0), ON, C(1.4, .8, -.2), RF, LF),
 (0.71, "hauled in to the belt, the weight rocks back", "out", (0, 8, -.57), (0, 13, 0), C(-.42, .65, -.95), (0, -18, 0), ON, C(1.4, .7, .1), RF, LF),
 (0.77, "the front foot comes home", "inOut", (0, 1, -.16), (0, 2, 0), C(-.85, .25, -.8), (10, -8, 0), C(.9, .25, -.4), C(1.25, .7, .1), A(.65, -1.7, -.3), A(-.42, -1.67, .15)),
 (0.82, "up", "inOut", (0, 0, -.03), (0, 0, 0), (-.95, -.08, -.42), (8, 0, 0), (1.03, -.08, -.1), (1.05, .8, .1), R0, L0, .6),
]
print("== crossbow")
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": keys(Crossbow(), x, 4, LOOK, "forward")}]
