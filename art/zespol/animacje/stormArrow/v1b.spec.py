import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from burza import A, Bow, C, Crossbow, S, keys

HEADER = """Storm Arrow v1b (animacje.stormArrow, R01): "the eye of the storm". Winds up low to the right (0.08), then one full turn to the
left on the left foot with both arms wide, the bow climbing in a spiral from the hip to over the head (0.17-0.35): the Hunter is the
eye, the bow the storm. A small hop and a dead stop in a very wide, low straddle (0.43); he draws sinking back over the
right leg (0.52). RELEASE level at the target (0.58), and the shot throws the chest back, the string hand flies out to the right
(0.63), held (0.76), feet home. The root ends at yaw 360 (SkillPose unwinds it). Crossbow: the same spiral with one hand, both hands at the stop, a kick.
Generated: tools/anim/film/kin.py build v1b.spec.py (arms, legs and the spin: burza.py)."""
META = {"recover": 0.3, "release": 0.58, "lock": True}
MODE = "upright"
MAIN = "l"
R0, L0 = S(.34, 0, 4), S(-.34, 0, 4)
P = S(-.1, .02, 6)                      # the pivot
RW, LW = S(1.05, 1.1, 48), S(-.78, -.8, 12)   # the wide stop

rows = [
 (0.08, "winds up to the right, low", "out", (-30, -6, -.45), (-60, -14, 0), ("arm", -50, -25, 20), (10, 10, -25), (1.3, .5, .4), (1.3, .9, .3), S(.55, .3, 20), S(-.25, 0, 4)),
 (0.17, "THE SPIN opens, the arms fly wide", "linear", (0, -4, -.3), (10, -8, 0), ("arm", -10, 65, 6), (0, 10, 65), (2.1, 1.0, .1), (1.5, 1.2, .1), A(.85, -1.55, .2, (.4, 0, -1)), P),
 (0.26, "the back to the prey, rising", "linear", (0, 0, -.1), (12, -2, 0), ("arm", 30, 48, 5), (-33, 5, 48), (2.1, 1.35, .1), (1.5, 1.4, .1), A(.75, -1.4, .3, (.4, 0, -1)), P),
 (0.305, "the bow leads the turn, clear of the head", "linear", (-3, 1, .08), (0, 1, 0), ("arm", 42, 12, 8), (-42, 0, 12), (1.9, 1.6, .1), (1.5, 1.55, .1), A(.8, -1.37, .4, (.45, 0, -1)), A(-.2, -1.72, -.05, (-.1, 0, -1))),
 (0.35, "the bow swings up over the head", "linear", (-6, 2, .22), (-10, 4, 0), ("arm", 58, 15, 8), (-58, 0, 15), (1.6, 1.9, 0), (1.5, 1.7, 0), A(.85, -1.35, .5, (.5, 0, -1)), A(-.3, -1.6, -.15, (-.2, 0, -1))),
 (0.43, "THE STOP: both feet slam down wide", "out", (-34, 0, -.45), (-56, 6, 6), ("arm", 6, 8, 5), (-14, 12, 0), C(.45, 1.65, -.5), C(1.4, 1.8, .1), RW, LW),
 (0.52, "drawn, sinks back over the right leg", "inOut", (-36, 3, -.53), (-62, 10, 10), ("arm", -22, 13, 3), (0, 14, 0), C(.62, 1.65, -.1), C(1.4, 2.1, -.25), RW, LW),
 (0.58, "RELEASE", "linear", (-36, 4, -.6), (-64, 11, 12), ("arm", -22, 13, 2), (0, 14, 0), C(.78, 1.65, .0), C(1.45, 2.05, -.2), RW, LW),
 (0.63, "the shot throws him back", "out", (-38, 7, -.73), (-70, 17, 17), ("arm", -6, 13, 3), (-8, 14, 0), C(2.2, 1.9, -.4), C(1.5, 1.65, -.2), RW, LW),
 (0.76, "held over the bent leg", "inOut", (-36, 5, -.65), (-66, 12, 13), ("arm", -22, 13, 4), (2, 12, 0), C(2.2, 1.75, -.4), C(1.5, 1.6, -.2), RW, LW),
 (0.87, "rises", "inOut", (-20, 0, -.2), (-30, 0, 2), ("arm", -52, 6, 14), (10, 8, 0), C(1.5, .6, .1), C(1.3, .9, .1), S(.55, .55, 24), A(-.42, -1.72, -.5)),
 (0.95, "feet home", "inOut", (-2, 0, -.03), (-4, 0, 0), (-.92, -.06, -.45), (6, 0, 0), (1.05, -.08, 0), (1.05, .8, .1), R0, L0, .6),
]
TURN = {.17: 88, .26: 200, .305: 252, .35: 305}
TURN.update({r[0]: 360 for r in rows if r[0] > .4})
KEYS = keys(Bow(), rows, 6, turns=TURN)

ON = ("stock", -.36, -.06)
x = [
 (0.08, "winds up to the right, low", "out", (-30, -6, -.45), (-50, -14, 0), (-1.1, .0, -.4), (10, 0, 20), (1.2, .5, .1), (1.3, .9, .2), S(.55, .3, 20), S(-.25, 0, 4)),
 (0.17, "THE SPIN opens, the arms fly wide", "linear", (0, -4, -.3), (10, -8, 0), C(-1.7, 1.0, -.9), (-15, 0, 20), (2.1, 1.0, .1), (1.5, 1.2, .1), A(.85, -1.55, .2, (.4, 0, -1)), P),
 (0.26, "the back to the prey, rising", "linear", (0, 0, -.1), (12, -2, 0), C(-1.6, 1.8, -.9), (-60, 0, 30), (2.1, 1.35, .1), (1.5, 1.4, .1), A(.75, -1.4, .3, (.4, 0, -1)), P),
 (0.35, "the crossbow swings up", "linear", (-6, 2, .22), (-10, 4, 0), C(-1.2, 1.5, -1.2), (-60, 0, 10), (1.6, 1.7, -.2), (1.5, 1.7, 0), A(.85, -1.35, .5, (.5, 0, -1)), A(-.3, -1.6, -.15, (-.2, 0, -1))),
 (0.43, "THE STOP: both feet slam down wide", "out", (-28, 0, -.45), (-36, 6, 6), C(-.68, 1.25, -1.04), (-14, -20, 0), ON, C(1.4, 1.4, -.1), RW, LW),
 (0.52, "sinks back over the right leg", "inOut", (-30, 3, -.53), (-38, 9, 10), C(-.6, 1.25, -1.07), (0, -20, 0), ON, C(1.4, 1.4, -.1), RW, LW),
 (0.58, "RELEASE", "linear", (-30, 4, -.6), (-38, 10, 12), C(-.6, 1.25, -1.07), (0, -20, 0), ON, C(1.4, 1.4, -.1), RW, LW),
 (0.63, "the kick throws him back", "out", (-34, 7, -.73), (-46, 18, 17), C(-.58, 1.4, -.95), (-20, -20, 0), ON, C(1.4, 1.5, 0), RW, LW),
 (0.76, "back on the line", "inOut", (-30, 5, -.65), (-38, 11, 13), C(-.6, 1.2, -1.07), (3, -20, 0), ON, C(1.4, 1.3, -.1), RW, LW),
 (0.87, "rises", "inOut", (-16, 0, -.2), (-20, 0, 2), C(-.9, .5, -.95), (14, -8, 0), C(.75, .5, -.5), C(1.25, .8, 0), S(.55, .55, 24), A(-.42, -1.72, -.5)),
 (0.95, "feet home", "inOut", (-2, 0, -.03), (-4, 0, 0), (-.95, -.08, -.42), (8, 0, 0), (1.03, -.08, -.05), (1.05, .8, .1), R0, L0, .6),
]
print("== crossbow")
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": keys(Crossbow(), x, 6, turns=TURN, mode="forward")}]
