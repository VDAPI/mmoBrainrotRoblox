import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pinningShot"))
from gwozdz import A, Bow, C, Crossbow, S, keys

HEADER = """Net Shot v1b (animacje.netShot, R13): the anchor. The crossbow is planted like a mortar: both hands
lift it (0.14), the right hand lets go and the whole body falls on the left knee beside it (0.22), and at the release (0.30) the butt
is rammed at the ground with the left arm, 44 degrees up at the target, the right leg wide, the right hand flung out. The kick goes into
the ground, not into the shoulder: the weapon hops (0.35) and drops back (0.45), then the nose sinks with the net and he pushes himself up.
He kneels on the LEFT knee, unlike Executioner's Bolt: the planted weapon stands beside that knee, on the player's side.
Main keys: the same fall with a bow, braced flat across the raised right knee, the chest bent over it, 38 degrees up. The crossbow variant is the one played (Hunter's crossbow pool).
Generated: tools/anim/film/kin.py build v1b.spec.py (arms and legs: ../pinningShot/gwozdz.py)."""
META = {"recover": 0.27, "release": 0.3, "hit": 0.3, "run": True}
MODE = "upright"
MAIN = "l"
R0, L0 = S(.34, 0, 4), S(-.34, 0, 4)
RF = S(1.1, -.68, 45)
RG = dict(RF, knee=(.5, 1, -.5))  # the thigh lies level: the shin upright, the sole flat
KN = (-.05, -1, -.5)
LK = A(-.5, -1.71, .78, KN)
ON = ("stock", -.36, -.06)

rows = [
 (0.06, "a small dip, the right foot leaves, the bow low", "out", (2, -2, -.1), (0, -7, 0), ("arm", -56, 4, 12), (12, 5, 0), (.5, .3, -.8), (1.2, .7, -.2), A(.55, -1.7, -.1), S(-.34, 0, 6)),
 (0.14, "the bow up over the brow, the right foot out", "out", (0, 0, .0), (0, 2, 0), ("arm", 24, -18, 8), (-40, -56, 0), ("draw", .55, 0), (1.4, 1.5, -.5), A(.95, -1.6, -.5, (.5, .1, -1)), A(-.36, -1.8, .15)),
 (0.22, "falling on the left knee, drawing", "in", (0, 0, -.45), (12, -12, 4), (-.5, .35, -1.25), (-38, -70, 0), ("draw", .6, 0), (1.4, .7, -.5), RF, A(-.45, -1.72, .5, (0, -.4, -1))),
 (0.3, "RELEASE: the knee hits the ground", "in", (0, 0, -1.06), (20, -28, 5), (-.55, -.5, -1.02), (-38, -74, 0), ("draw", .62, 0), (1.1, -.3, -1.0), RG, LK),
 (0.35, "the string hand thrown out", "snap", (0, 1, -1.0), (2, -24, 2), (-.62, -.28, -1.08), (-47, -74, 0), (1.45, .5, .2), (1.4, .6, .2), RG, LK),
 (0.45, "still, watching the net", "out", (0, 0, -1.06), (4, -28, 3), (-.6, -.5, -1.05), (-38, -72, 0), (1.5, .25, .1), (1.4, .5, .2), RG, LK),
 (0.56, "the bow sinks with the net", "inOut", (0, -5, -.85), (-2, -8, 0), (-.95, -.12, -1.25), (-6, -46, 0), (1.4, -.1, -.2), (1.3, .7, .1), RF, A(-.42, -1.68, .62, (0, -.4, -1))),
 (0.65, "pushes up off the right foot", "inOut", (0, -3, -.32), (-4, -7, 0), ("arm", -50, 5, 14), (10, -6, 0), (1.2, -.1, -.1), (1.15, .75, .1), A(.8, -1.8, -.35, (.35, .1, -1)), A(-.36, -1.78, .2)),
 (0.73, "up", "inOut", (0, 0, -.03), (-2, 0, 0), (-.92, -.06, -.45), (6, 0, 0), (1.05, -.08, 0), (1.05, .8, .1), R0, L0, .6),
]
LOOK = [(0, 0), (8, 0), (14, 0), (18, 0), (22, 0), (14, 0), (-4, 0), (0, 0), (0, 0)]
KEYS = keys(Bow(), rows, 3, LOOK)

print("== crossbow")
x = [
 (0.06, "a small dip, the right foot leaves", "out", (2, -2, -.12), (4, -6, 0), (-.85, .1, -.75), (4, -4, 0), (.55, .25, -.65), (1.15, .7, 0), A(.55, -1.7, -.1), S(-.34, 0, 6)),
 (0.14, "both hands lift it, the right foot out", "out", (0, 2, .0), (-14, 2, -4), C(-.62, 1.12, -1.1), (-28, -14, 0), ON, C(1.2, 1.2, -.4), A(.95, -1.6, -.5, (.5, .1, -1)), A(-.36, -1.8, .15)),
 (0.22, "falling, the right hand lets go", "in", (-2, -5, -.45), (-8, -16, -8), (-.98, .25, -.98), (-42, -5, 0), (.85, .85, -.7), C(1.4, 1.2, 0), RF, A(-.45, -1.72, .5, (0, -.4, -1))),
 (0.3, "RELEASE: the butt rammed into the ground", "in", (-4, -9, -1.07), (-14, -43, -18), (-1.0, -1.87, -.95), (-44, 0, 0), (1.5, .3, .3), C(1.5, 1.3, .4), RG, LK),
 (0.35, "the thunk: the weapon hops, the hand thrown up", "snap", (-6, -8, -1.0), (-22, -30, -12), (-1.0, -1.55, -.9), (-58, 0, 0), (1.45, 1.1, .6), C(1.5, 1.6, .5), RG, LK),
 (0.45, "the butt back on the ground, eyes on the net", "inOut", (-4, -9, -1.07), (-14, -42, -18), (-1.0, -1.86, -.95), (-43, 0, 0), (1.55, .65, .25), C(1.5, 1.4, .4), RG, LK),
 (0.56, "the nose sinks with the net", "inOut", (-2, -9, -.85), (-8, -24, -7), (-1.0, -.75, -.98), (6, 0, 0), (1.35, .0, -.3), C(1.3, .9, .1), RF, A(-.42, -1.68, .62, (0, -.4, -1))),
 (0.65, "pushes up off the right foot", "inOut", (-1, -3, -.32), (-4, -8, 0), (-.98, -.2, -.65), (10, 0, 0), (1.15, -.1, -.15), (1.15, .8, 0), A(.8, -1.8, -.35, (.35, .1, -1)), A(-.36, -1.78, .2)),
 (0.73, "up", "inOut", (0, 0, -.03), (-2, 0, 0), (-.95, -.08, -.42), (8, 0, 0), (1.03, -.08, -.05), (1.05, .8, .1), R0, L0, .6),
]
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": keys(Crossbow(), x, 3, LOOK, "forward")}]
