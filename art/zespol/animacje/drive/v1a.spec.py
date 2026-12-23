import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "stormArrow"))
from burza import A, Bow, C, Crossbow, S, keys

HEADER = """Drive v1a (animacje.drive, R01): "the round-up". A short coil to the left (0.09), the right foot flies out and the whole body
falls over the bent right leg, the left one straight, while the weapon goes up and forward (0.30); RELEASE deep in that side lean, about 45 degrees up and never past
plumb (0.38). The string hand flies out wide (0.45), goes up on the right (0.53) and drives the herd over to the left in one big arc in
front of the head (0.62) and down (0.68), the body swinging from the right leg to the left one with it. Crossbow: both hands on the
stock at the shot, a small kick, then the same arc of the free hand.
Generated: tools/anim/film/kin.py build v1a.spec.py (arms and legs: ../stormArrow/burza.py)."""
META = {"recover": 0.25, "release": 0.38, "hit": 0.38, "run": True}
MODE = "upright"
MAIN = "l"
R0, L0 = S(.34, 0, 4), S(-.34, 0, 4)
RW, LW = S(1.0, .2, 48), S(-1.7, -.4, 14)

rows = [
 (0.04, "the knees give", "linear", (6, -2, -.07, -2), (2, -5, -5), ("arm", -66, 12, 12), (8, 3, 5), (.8, .2, -.6), (1.3, .8, -.1), A(.42, -1.72, .04), S(-.34, 0, 6)),
 (0.09, "coils low to the left, the bow low", "out", (12, -5, -.2, -4), (4, -10, -10), ("arm", -55, 20, 12), (12, 5, 10), (.4, .5, -.95), (1.35, .8, -.3), A(.55, -1.58, .1), S(-.34, 0, 8)),
 (0.2, "the right foot flies out, the bow rises, drawing", "inOut", (-12, 0, -.1, 4), (-34, 0, 6), ("arm", -10, 14, 10), (-24, 8, 0), C(.5, 1.5, -.75), C(1.45, 1.5, -.2), A(1.05, -1.6, .15, (.6, 0, -1)), A(-1.05, -1.72, -.28, (-.3, 0, -1))),
 (0.3, "full draw, falling over the right leg", "out", (-24, 2, -.42, 8), (-52, 4, 20), ("arm", 8, 12, 5), (-42, 6, 0), C(.6, 1.55, -.25), C(1.45, 1.9, .1), RW, LW),
 (0.38, "RELEASE", "inOut", (-26, 3, -.6, 11), (-56, 6, 28), ("arm", 13, 12, 3), (-46, 6, 0), C(.68, 1.55, -.12), C(1.45, 1.95, .1), RW, LW),
 (0.45, "the string hand flies out wide", "inOut", (-24, 3, -.7, 11), (-48, 6, 30), ("arm", 17, 18, 3), (-48, 6, 5), (2.4, .55, .2), (1.9, .5, .5), RW, LW),
 (0.53, "scoops from far right", "inOut", (-10, -2, -.68, 5), (-16, -8, 12), ("arm", 4, 32, 5), (-30, 0, 15), (2.25, 1.85, -.3), (1.9, 1.2, .1), RW, LW),
 (0.62, "THE SCOOP: the whole body swings to the left", "linear", (24, -6, -.66, -5), (42, -13, -10), ("arm", -10, 58, 6), (-18, 0, 40), (-.95, 2.2, -1.35), (1.2, 1.7, -1.2), RW, LW),
 (0.68, "gathered in", "out", (30, -5, -.6, -5), (52, -11, -10), ("arm", -14, 66, 8), (-14, 0, 46), (-1.6, 1.25, -1.05), (.3, 1.0, -1.6), RW, LW),
 (0.76, "the right foot follows home", "inOut", (8, -2, -.18, -2), (14, -5, -4), ("arm", -50, 25, 14), (8, 5, 10), (.45, .4, -.95), (1.2, .6, -.3), A(.6, -1.6, .1), A(-.85, -1.66, -.2)),
 (0.82, "feet home", "inOut", (1, 0, -.03), (2, 0, 0), (-.92, -.06, -.45), (6, 0, 0), (1.05, -.08, -.1), (1.05, .8, .1), R0, L0, .6),
]
LOOK = [(0, 0), (-5, 0), (5, 0), (16, 0), (20, 0), (20, 0), (6, 0), (-6, 0), (-6, 0), (0, 0), (0, 0)]
KEYS = keys(Bow(), rows, 4, LOOK)
ON = ("stock", -.36, -.06)
x = [
 (0.04, "the knees give", "linear", (6, -2, -.07, -2), (2, -5, -5), (-.9, -.05, -.65), (10, -2, 0), (.8, .05, -.5), (1.2, .7, 0), A(.42, -1.72, .04), S(-.34, 0, 6)),
 (0.09, "coils low to the left, the nose low", "out", (12, -5, -.2, -4), (4, -10, -10), (-.8, .0, -.85), (18, -5, 0), (.5, .15, -.8), (1.25, .7, -.2), A(.55, -1.58, .1), S(-.34, 0, 8)),
 (0.2, "the right foot flies out, the nose rises", "inOut", (0, 0, -.1, 4), (4, 0, 6), C(-.36, .75, -1.04), (-20, -18, 0), ON, C(1.35, .8, -.1), A(1.05, -1.6, .15, (.6, 0, -1)), A(-1.05, -1.72, -.28, (-.3, 0, -1))),
 (0.3, "falling over the right leg, the nose at the sky", "out", (3, 2, -.42, 8), (10, 4, 20), C(-.34, .78, -1.04), (-40, -20, 0), ON, C(1.4, .8, .1), RW, LW),
 (0.38, "RELEASE", "inOut", (3, 3, -.6, 11), (12, 5, 28), C(-.34, .8, -1.06), (-44, -20, 0), ON, C(1.4, .8, .1), RW, LW),
 (0.45, "the kick; the right hand flies out wide", "inOut", (-6, 3, -.7, 11), (-6, 8, 30), C(-.5, .9, -1.0), (-52, -12, 0), (2.4, .5, .15), (1.9, .5, .5), RW, LW),
 (0.53, "scoops from far right", "inOut", (-6, -2, -.68, 5), (-8, -8, 12), C(-.85, 1.0, -1.05), (-30, 0, 8), (2.25, 1.85, -.3), (1.9, 1.2, .1), RW, LW),
 (0.62, "THE SCOOP: the whole body swings to the left", "linear", (24, -6, -.66, -5), (42, -13, -10), C(-1.3, .95, -.85), (-10, 0, 28), (-.95, 2.2, -1.35), (1.2, 1.7, -1.2), RW, LW),
 (0.68, "gathered in", "out", (30, -5, -.6, -5), (52, -11, -10), C(-1.35, .95, -.8), (-6, 0, 34), (-1.6, 1.25, -1.05), (.3, 1.0, -1.6), RW, LW),
 (0.76, "the right foot follows home", "inOut", (8, -2, -.18, -2), (14, -5, -4), C(-1.0, .3, -.75), (10, 0, 10), (.45, .4, -.95), (1.2, .6, -.3), A(.6, -1.6, .1), A(-.85, -1.66, -.2)),
 (0.82, "feet home", "inOut", (1, 0, -.03), (2, 0, 0), (-.95, -.08, -.42), (8, 0, 0), (1.03, -.08, -.1), (1.05, .8, .1), R0, L0, .6),
]
print("== crossbow")
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": keys(Crossbow(), x, 4, LOOK, "forward")}]
