import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gwozdz import A, Bow, C, Crossbow, S, keys

HEADER = """Pinning Shot v1b (animacje.pinningShot): the nail. The left knee drives up and the bow rises over the target like a hammer
(0.15), then the whole body falls into a long step on the left foot and folds over the front knee: the arrow leaves steeply
down (0.28, about 35 degrees). The bow hand drives on towards the ground, the string hand flies back to shoulder height (0.35), held (0.45), feet
home. On the run the chest still folds. Crossbow: both hands on it, a short kick (0.33), then the nose drives down (0.39).
Generated: tools/anim/film/kin.py build v1b.spec.py (arms and legs: gwozdz.py)."""
META = {"recover": 0.24, "release": 0.28, "run": True}
MODE = "upright"
MAIN = "l"
R0, L0 = S(.34, 0, 4), S(-.34, 0, 4)
RF, LF = S(.92, 1.45, 30), S(-.45, -1.15, 4)

rows = [
 (0.07, "the left knee drives up, the bow swings up", "out", (-10, 2, .0), (-20, 4, 0), ("arm", -30, 8, 25), (-6, 14, 0), (.15, .95, -.95), (1.15, 1.2, -.3), R0, A(-.4, -1.4, -.55)),
 (0.15, "TALL: the bow high over the target, half drawn", "out", (-16, 6, .1), (-34, 12, 0), ("arm", 2, 10, 6), (-28, 20, 0), (.35, 1.75, -.55), (1.1, 2.1, .2), S(.4, .15, 15), A(-.45, -1.1, -.95)),
 (0.22, "falls onto the front foot, the bow swings down, drawn", "in", (-20, -4, -.2), (-44, -16, 0), ("arm", -36, 10, 2), (12, 30, 0), C(.3, 1.45, -.3), C(1.25, 1.75, .3), S(.46, .8, 20), A(-.45, -1.75, -1.1)),
 (0.28, "RELEASE: folded over the front knee, steeply down", "out", (-22, -14, -0.47), (-48, -44, 0), ("arm", -66, 12, 2), (42, 32, 0), C(.45, 1.35, -.25), C(1.4, 1.8, .15), RF, LF),
 (0.31, "the string hand springs off", "linear", (-21, -15, -0.5), (-44, -46, 0), ("arm", -71, 16, 3), (48, 40, 0), (1.05, 1.1, -.1), (1.35, 1.35, .3), RF, LF),
 (0.35, "the bow hand drives the nail home, the string hand whips straight back", "linear", (-20, -16, -0.53), (-40, -48, 0), ("arm", -78, 20, 4), (56, 50, 0), (1.3, 1.65, .95), (1.15, 1.2, .8), RF, LF),
 (0.45, "held, leaning on it", "inOut", (-20, -15, -0.51), (-40, -46, 0), ("arm", -78, 20, 6), (54, 48, 0), (1.4, 1.5, .9), (1.15, 1.05, .75), RF, LF),
 (0.57, "comes back up", "inOut", (-8, -6, -.22), (-16, -14, 0), ("arm", -70, 8, 16), (20, 12, 0), (1.3, .3, .3), (1.2, .7, .2), S(.42, .5, 18), A(-.42, -1.72, -.5)),
 (0.65, "feet home", "inOut", (-2, 0, -.04), (-3, 0, 0), (-.92, -.06, -.45), (6, 0, 0), (1.05, -.08, 0), (1.05, .8, .1), R0, L0, .6),
]
KEYS = keys(Bow(), rows, 3)

ST = ("stock", -.42, -.06)
x = [
 (0.07, "the left knee drives up, the crossbow swings up", "out", (0, 2, .0), (0, 4, 0), (-.7, .5, -1.05), (-6, 6, 0), (.4, .6, -.85), (1.2, 1.0, -.2), R0, A(-.4, -1.4, -.55)),
 (0.15, "TALL: the crossbow high over the target", "out", (2, 6, 0.1), (5, 12, 0), C(-.32, .95, -1.1), (-26, 0, 0), ST, C(1.3, .8, -.1), S(.4, .15, 15), A(-.45, -1.1, -.95)),
 (0.22, "falls onto the front foot, the nose swings down", "in", (2, -4, -0.2), (5, -16, 0), C(-.42, 1.0, -1.2), (18, 0, 0), ST, C(1.3, .8, -.1), S(.46, .8, 20), A(-.45, -1.75, -1.1)),
 (0.28, "RELEASE: folded over the front knee, steeply down", "out", (2, -14, -0.47), (-5, -38, 0), C(-.53, 1.1, -1.3), (42, 15, 0), ST, C(1.3, .8, -.1), RF, LF),
 (0.33, "a short kick up the arms", "out", (2, -10, -0.48), (-5, -30, 0), C(-.53, 1.1, -1.3), (26, 15, 0), ST, C(1.3, .8, -.1), RF, LF),
 (0.39, "the nose drives the nail home", "in", (2, -16, -0.53), (-5, -38, 0), C(-.53, 1.1, -1.3), (50, 15, 0), ST, C(1.3, .8, -.1), RF, LF),
 (0.47, "held, leaning on it", "inOut", (2, -15, -0.51), (-5, -38, 0), C(-.53, 1.1, -1.3), (48, 15, 0), ST, C(1.3, .8, -.1), RF, LF),
 (0.58, "comes back up", "inOut", (-6, -6, -.22), (-8, -14, 0), (-1.05, .1, -.95), (16, 2, 0), (.7, .15, -.8), (1.2, .7, .0), S(.42, .5, 18), A(-.42, -1.72, -.5), .2),
 (0.66, "feet home", "inOut", (-2, 0, -.04), (-3, 0, 0), (-.92, -.08, -.4), (8, 0, 0), (1.02, -.1, -.1), (1.05, .75, .1), R0, L0, .6),
]
print("== crossbow")
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": keys(Crossbow(), x, 3, mode="forward")}]
