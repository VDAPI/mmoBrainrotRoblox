import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pinningShot"))
from gwozdz import A, Bow, C, Crossbow, S, keys

HEADER = """Net Shot v1a (animacje.netShot, R13): the mortar. Two stamps into a wide squat with the
crossbow held in both hands at the belt: tall with the left knee up (0.14), the left foot stamps and the nose swings up (0.23), and the
body is already sinking under the weapon at the release (0.30, the nose 43 degrees up and straight ahead, never past plumb). The heavy
thunk sits him down a storey lower and lifts the nose (0.35); he holds the squat, then both arms follow the falling net down (0.57).
Main keys: the same stance with a bow held flat across the shot (74 degrees to the left), clear of the head and wide on the player's side. The crossbow variant is the one played (Hunter's crossbow pool).
Generated: tools/anim/film/kin.py build v1a.spec.py (arms and legs: ../pinningShot/gwozdz.py)."""
META = {"recover": 0.27, "release": 0.3, "hit": 0.3, "run": True}
MODE = "upright"
MAIN = "l"
R0, L0 = S(.34, 0, 4), S(-.34, 0, 4)
RF, LF = S(1.15, .06, 56), S(-1.0, -.45, 40)
ON = ("stock", -.36, -.06)

rows = [
 (0.06, "a small dip, the right foot leaves, the bow low", "out", (-4, -2, -.12), (-14, -7, 0), ("arm", -56, 2, 12), (14, 5, 0), (.45, .3, -.8), (1.2, .7, -.2), A(.6, -1.72, .2), S(-.34, 0, 6)),
 (0.14, "tall, the left knee up, the bow in front", "out", (-8, 0, .02), (-14, 0, 0), ("arm", 0, -20, 8), (-20, -52, 0), ("draw", .55, 0), (1.4, 1.1, -.5), S(1.0, .06, 50), A(-.8, -1.25, -.4, (-.5, .3, -1))),
 (0.23, "stamps wide, drawing low from the ribs", "in", (-10, 4, -.3), (-6, 3, 0), ("arm", 18, -26, 6), (-39, -74, 0), ("draw", .92, 0), (1.5, .9, -.3), RF, LF),
 (0.3, "RELEASE, sinking", "linear", (-10, 6, -.5), (-4, 5, 0), ("arm", 21, -26, 6), (-42, -76, 0), ("draw", 1.05, 0), (1.5, .8, -.2), RF, LF),
 (0.35, "the shot sits him down, the string hand springs out", "snap", (-12, 7, -.84), (-18, 11, 0), ("arm", 26, -18, 6), (-48, -76, 0), (1.35, .25, .4), (1.5, .7, .3), RF, LF),
 (0.45, "low and wide", "out", (-12, 3, -.82), (-20, 5, 0), ("arm", 14, -10, 6), (-36, -68, 0), (1.55, .1, .3), (1.5, .6, .3), RF, LF),
 (0.57, "the bow follows the net down", "inOut", (-10, -4, -.6), (-18, -12, 0), ("arm", -26, 4, 10), (5, -30, 0), (1.35, .1, -.1), (1.3, .7, .1), RF, LF),
 (0.65, "the left foot comes home", "inOut", (-6, -2, -.22), (-9, -5, 0), ("arm", -58, 5, 14), (12, 8, 0), (1.18, -.05, -.05), (1.15, .75, .1), A(.8, -1.8, .3), A(-.5, -1.72, -.35)),
 (0.73, "up", "inOut", (-2, 0, -.03), (-4, 0, 0), (-.92, -.06, -.45), (6, 0, 0), (1.05, -.08, 0), (1.05, .8, .1), R0, L0, .6),
]
LOOK = [(0, 0), (6, 0), (16, 0), (20, 0), (22, 0), (16, 0), (-4, 0), (0, 0), (0, 0)]
KEYS = keys(Bow(), rows, 3, LOOK)

print("== crossbow")
x = [
 (0.06, "a small dip, the right foot leaves, the nose low", "out", (-4, -2, -.14), (-8, -8, 0), (-.8, .0, -.8), (18, -5, 0), (.5, .15, -.7), (1.15, .7, 0), A(.6, -1.72, .2), S(-.34, 0, 6)),
 (0.14, "tall, the butt to the belt, the left knee up", "out", (0, 0, .02), (6, 0, 0), C(-.38, .72, -1.02), (-16, -14, 0), ON, C(1.3, .8, -.1), S(1.0, .06, 50), A(-.8, -1.25, -.4, (-.5, .3, -1))),
 (0.23, "stamps wide, the nose at the sky", "in", (4, 3, -.32), (14, 2, 0), C(-.34, .7, -1.02), (-40, -20, 0), ON, C(1.4, .8, .1), RF, LF),
 (0.3, "RELEASE, sinking", "linear", (5, 4, -.52), (16, 3, 0), C(-.34, .72, -1.06), (-43, -20, 0), ON, C(1.4, .8, .1), RF, LF),
 (0.35, "the shot sits him down", "snap", (3, 6, -.84), (8, 12, 0), C(-.36, .6, -.9), (-54, -20, 0), ON, C(1.4, .9, .3), RF, LF),
 (0.45, "low and wide", "out", (4, 3, -.82), (12, 4, 0), C(-.35, .7, -1.0), (-39, -20, 0), ON, C(1.4, .8, .1), RF, LF),
 (0.57, "the arms follow the net down", "inOut", (2, -5, -.62), (6, -15, 0), C(-.4, .8, -1.2), (16, -16, 0), ON, C(1.3, .8, -.1), RF, LF),
 (0.65, "the left foot comes home", "inOut", (0, -2, -.22), (1, -5, 0), C(-.9, .25, -.85), (13, -8, 0), C(.85, .3, -.45), C(1.2, .8, 0), A(.8, -1.8, .3), A(-.5, -1.72, -.35)),
 (0.73, "up", "inOut", (-2, 0, -.03), (-4, 0, 0), (-.95, -.08, -.42), (8, 0, 0), (1.03, -.08, -.05), (1.05, .8, .1), R0, L0, .6),
]
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": keys(Crossbow(), x, 3, LOOK, "forward")}]
