import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from burza import A, Bow, C, Crossbow, S, keys

HEADER = """Storm Arrow v1a (animacje.stormArrow, R01): "the lightning rod". A low gather (0.08), then one arm throws the bow straight
up to the sky while the other hand drops back (0.2) and he waits for the bolt (0.27, when sghStormCall strikes the bow hand). It
strikes: the knees and the elbow buckle (0.31), he takes it and stands up again (0.35). The bow comes down with a step in the air (0.44) and
the storm is driven into one long, straight lunge on the left foot with a full draw (0.5). RELEASE level at the target (0.58);
only then the string hand is flung up and back (0.63), held (0.75), a push off the front foot, feet home.
Crossbow: the same with one hand up, both hands on it in the lunge, a kick after the shot.
Generated: tools/anim/film/kin.py build v1a.spec.py (arms and legs: burza.py)."""
META = {"recover": 0.3, "release": 0.58, "lock": True}
MODE = "upright"
MAIN = "l"
R0, L0 = S(.34, 0, 4), S(-.34, 0, 4)
RT, LT = S(.36, .3, 10), S(-.3, .12, 6)
RL, LL = A(.62, -1.57, 1.58, (.15, -.2, -1)), S(-.4, -1.35, 4)

rows = [
 (0.08, "gathers low, the bow swings back", "out", (-8, -8, -.4), (-20, -20, 4), ("arm", -74, 10, 10), (10, 0, 10), (.7, .1, -.8), (1.25, .7, -.1), RT, LT),
 (0.2, "THE ROD: one arm throws the bow up to the sky", "linear", (-10, 4, .08), (-20, 9, 3), ("arm", 80, 25, 5, 55, 180), (0, 180, 55), (1.55, .05, .35), (1.3, .7, .3), RT, LT),
 (0.27, "waits for the bolt", "linear", (-10, 5, .1), (-22, 12, 4), ("arm", 82, 25, 3, 55, 180), (0, 180, 55), (1.6, .1, .4), (1.35, .75, .3), RT, LT),
 (0.31, "THE BOLT strikes: the body buckles", "out", (-8, -8, -.42), (-16, -8, 2), ("arm", 76, 20, 30, 55, 180), (0, 180, 55), (1.5, .5, .1), (1.4, .9, .1), RT, LT),
 (0.35, "takes it, stands up again", "out", (-12, 2, .0), (-24, 8, 3), ("arm", 80, 25, 8, 55, 180), (0, 180, 55), (1.45, .5, .2), (1.35, .9, .2), RT, LT),
 (0.44, "the bow comes down, the left foot flies out", "linear", (-18, -3, -.05), (-40, 0, 2), ("arm", 15, 14, 14), (-30, 15, 0), C(.5, 1.5, -.7), C(1.4, 1.6, 0), S(.4, .5, 14), A(-.4, -1.5, -.75)),
 (0.5, "THE LONG LUNGE, full draw", "in", (-28, -10, -.62), (-58, -18, 0), ("arm", -26, 6, 4), (0, 16, 0), C(.6, 1.6, -.1), C(1.4, 1.95, .4), RL, LL),
 (0.58, "RELEASE", "inOut", (-30, -12, -.7), (-60, -20, 0), ("arm", -26, 6, 3), (0, 16, 0), C(.72, 1.6, 0), C(1.4, 1.95, .45), RL, LL),
 (0.63, "the string hand is flung up and back", "out", (-34, -9, -.72), (-66, -14, 0), ("arm", -22, 6, 3), (-4, 16, 0), C(2.15, 2.15, .15), C(1.5, 1.7, .1), RL, LL),
 (0.75, "held, looks after the arrow", "inOut", (-32, -9, -.7), (-62, -13, 0), ("arm", -26, 6, 4), (3, 14, 0), C(2.2, 2.05, .15), C(1.5, 1.65, .1), RL, LL),
 (0.86, "pushes back off the front foot", "inOut", (-10, -3, -.25), (-20, -6, 0), ("arm", -58, 6, 14), (12, 8, 0), C(1.4, .6, 0), C(1.25, .9, .1), S(.42, .7, 14), A(-.4, -1.72, -.55)),
 (0.95, "feet home", "inOut", (-2, 0, -.03), (-4, 0, 0), (-.92, -.06, -.45), (6, 0, 0), (1.05, -.08, 0), (1.05, .8, .1), R0, L0, .6),
]
LOOK = [(-10, 0), (22, 4), (25, 4), (8, 0), (20, 2), (5, 0)] + [(0, 0)] * 6
KEYS = keys(Bow(), rows, 7, LOOK)

ON = ("stock", -.36, -.06)
x = [
 (0.08, "gathers low", "out", (-8, -8, -.4), (-16, -20, 4), (-1.1, .1, -.45), (8, 0, 20), (.6, .1, -.7), (1.2, .7, -.1), RT, LT),
 (0.2, "THE ROD: one arm throws the crossbow up, nose to the sky", "linear", (-10, 4, .08), (-20, 9, 3), C(-.95, 2.3, -.75), (-85, 0, 10), (1.55, .05, .35), (1.3, .7, .3), RT, LT),
 (0.27, "waits for the bolt", "linear", (-10, 5, .1), (-22, 12, 4), C(-.95, 2.35, -.7), (-85, 0, 10), (1.6, .1, .4), (1.35, .75, .3), RT, LT),
 (0.31, "THE BOLT strikes: the body buckles", "out", (-8, -8, -.42), (-16, -8, 2), C(-.95, 2.0, -.8), (-80, 0, 10), (1.5, .5, .1), (1.4, .9, .1), RT, LT),
 (0.35, "takes it, stands up again", "out", (-12, 2, .0), (-24, 8, 3), C(-.95, 2.3, -.75), (-84, 0, 10), (1.45, .5, .2), (1.35, .9, .2), RT, LT),
 (0.44, "the nose comes down, the left foot flies out", "linear", (-14, -3, -.05), (-22, 0, 2), C(-.8, 1.6, -1.1), (-40, 0, 0), (.9, 1.2, -.7), C(1.4, 1.3, -.1), S(.4, .5, 14), A(-.4, -1.5, -.75)),
 (0.5, "THE LONG LUNGE", "in", (-18, -10, -.62), (-26, -18, 0), C(-.62, 1.25, -1.15), (0, -20, 0), ON, C(1.35, 1.3, -.1), RL, LL),
 (0.58, "RELEASE", "inOut", (-18, -12, -.7), (-26, -20, 0), C(-.62, 1.27, -1.15), (0, -20, 0), ON, C(1.35, 1.35, -.1), RL, LL),
 (0.63, "the kick", "out", (-20, -6, -.74), (-32, -6, 0), C(-.62, 1.4, -1.08), (-18, -20, 0), ON, C(1.4, 1.4, 0), RL, LL),
 (0.75, "back on the line", "inOut", (-18, -9, -.7), (-26, -15, 0), C(-.62, 1.2, -1.15), (3, -18, 0), ON, C(1.35, 1.2, -.1), RL, LL),
 (0.86, "pushes back off the front foot", "inOut", (-10, -3, -.25), (-14, -6, 0), C(-.9, .5, -.95), (14, -8, 0), C(.75, .5, -.5), C(1.25, .8, 0), S(.42, .7, 14), A(-.4, -1.72, -.55)),
 (0.95, "feet home", "inOut", (-2, 0, -.03), (-4, 0, 0), (-.95, -.08, -.42), (8, 0, 0), (1.03, -.08, -.05), (1.05, .8, .1), R0, L0, .6),
]
print("== crossbow")
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": keys(Crossbow(), x, 7, LOOK, "forward")}]
