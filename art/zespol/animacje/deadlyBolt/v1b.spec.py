import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pinningShot"))
from gwozdz import A, Bow, C, Crossbow, S, keys

HEADER = """Executioner's Bolt v1b (animacje.deadlyBolt, R01): the sentence from above. A low gather (0.09), then the Hunter rises on
his toes and sweeps the crossbow straight up over his head like a headsman's axe (0.24); the nose sinks onto the target (0.37)
and hangs there, the straight body tipping over it. At the release (0.5) the crossbow is high beside the face, 13 degrees
down, the limbs on edge like a blade. A short kick (0.545), then the axe falls: the left foot steps out and stamps, the whole body
drops with the weapon (0.67), held over the condemned (0.8). Then up. Main keys: the same with a bow.
The crossbow variant is the one played (Hunter's crossbow pool).
Generated: tools/anim/film/kin.py build v1b.spec.py (arms and legs: ../pinningShot/gwozdz.py)."""
META = {"recover": 0.28, "release": 0.5, "lock": True}
MODE = "upright"
MAIN = "l"
R0, L0 = S(.34, 0, 4), S(-.34, 0, 4)
RS, LS = S(.44, .6, 8), S(-.4, .1, 6)   # both feet a little behind the hips: straight legs stand on the toes
LF, LA = S(-.44, -1.0, 8), A(-.42, -1.5, -.5)   # the step the blow falls on

rows = [
 (0.04, "the knees give", "linear", (-3, -3, -.1), (-6, -8, 0), ("arm", -72, 4, 14), (8, 5, 0), (.9, .1, -.4), (1.1, .75, 0), S(.38, .2, 6), S(-.36, .04, 5)),
 (0.09, "gathers low", "out", (-6, -8, -.35), (-14, -16, 0), ("arm", -62, 8, 18), (14, 10, 0), (.3, .2, -.95), (1.2, .6, -.2), RS, LS),
 (0.24, "rises, the bow swept up over the head", "inOut", (-14, 2, .0), (-30, 12, 0), ("arm", 30, 4, 8), (-55, 20, 0), C(-.1, 2.0, -.8), C(1.1, 2.1, -.3), RS, LS),
 (0.37, "on the toes, drawn, the arrow sinks onto the target", "inOut", (-24, -6, .12), (-50, -2, 0), ("arm", -18, 4, 4), (9, 30, 0), C(.62, 1.75, -.3), C(1.4, 2.25, .2), RS, LS),
 (0.46, "hangs over the target", "out", (-26, -8, .13), (-55, -5, 0), ("arm", -20, 4, 3), (10, 30, 0), C(.68, 1.75, -.2), C(1.4, 2.3, .3), RS, LS),
 (0.5, "RELEASE", "linear", (-26, -8.5, .13), (-56, -5.5, 0), ("arm", -20, 4, 3), (10, 30, 0), C(.7, 1.75, -.18), C(1.4, 2.3, .33), RS, LS),
 (0.545, "a short kick", "snap", (-27, -5, .1), (-60, 0, 0), ("arm", -12, 6, 6), (3, 32, 0), C(1.15, 1.9, .1), C(1.5, 2.25, .3), RS, LS),
 (0.6, "tips over, the left foot lifts", "in", (-9, -9, -.02), (-18, -8, 0), ("arm", -30, 8, 7), (16, 24, 0), C(1.35, 1.8, .2), C(1.45, 1.9, .3), RS, LA),
 (0.67, "the left foot STAMPS, the bow falls like an axe", "in", (-14, -8, -.4), (-30, -24, 0), ("arm", -56, 10, 8), (34, 16, 0), C(1.5, 1.5, .3), C(1.4, 1.4, .3), RS, LF),
 (0.78, "held over the condemned", "out", (-14, -7, -.38), (-28, -20, 0), ("arm", -58, 10, 9), (32, 16, 0), C(1.45, 1.1, .2), C(1.4, 1.2, .2), RS, LF),
 (0.89, "pushes off the front foot", "in", (-5, -2, -.16), (-8, -6, 0), ("arm", -64, 6, 14), (16, 8, 0), C(1.3, .5, 0), C(1.25, .9, .1), S(.4, .3, 6), A(-.38, -1.72, -.42)),
 (0.98, "up, feet home", "inOut", (-2, 0, -.03), (-4, 0, 0), (-.92, -.06, -.45), (6, 0, 0), (1.05, -.08, 0), (1.05, .8, .1), R0, L0, .6),
]
LOOK = [(0, 0), (-8, 0)] + [(0, 0)] * 10
KEYS = keys(Bow(), rows, 5, LOOK)

ON = ("stock", -.36, -.06)
x = [
 (0.04, "the knees give", "linear", (-3, -3, -.1), (-6, -8, 0), (-.88, .02, -.72), (12, -8, 0), (.85, .1, -.45), (1.15, .7, 0), S(.38, .2, 6), S(-.36, .04, 5)),
 (0.09, "gathers low, both hands on the stock", "out", (-6, -8, -.38), (-10, -18, 0), C(-.5, .5, -1.14), (22, -20, 0), ON, C(1.2, .8, -.2), RS, LS),
 (0.24, "rises, the crossbow swept up like an axe", "inOut", (-6, 2, .0), (-10, 12, 0), C(-.35, 2.05, -.95), (-72, -60, 0), ON, C(1.2, 1.95, -.5), RS, LS),
 (0.37, "on the toes, the nose sinks onto the target", "inOut", (-6, -6, .12), (-10, 0, 0), C(-.32, 2.1, -1.02), (12, -75, 0), ON, C(1.3, 2.0, -.4), RS, LS),
 (0.46, "hangs over the target", "out", (-6, -8, .13), (-10, -3, 0), C(-.32, 2.12, -1.02), (13, -75, 0), ON, C(1.3, 2.05, -.4), RS, LS),
 (0.5, "RELEASE", "linear", (-6, -8.5, .13), (-10, -4, 0), C(-.32, 2.12, -1.02), (13, -75, 0), ON, C(1.3, 2.05, -.4), RS, LS),
 (0.545, "a short kick", "snap", (-7, -5, .1), (-12, 4, 0), C(-.34, 2.12, -1.0), (2, -75, 0), ON, C(1.3, 2.0, -.35), RS, LS),
 (0.6, "tips over, the left foot lifts", "in", (-9, -9, -.02), (-18, -8, 0), C(-.36, 1.75, -1.12), (14, -65, 0), ON, C(1.3, 1.7, -.35), RS, LA),
 (0.67, "the left foot STAMPS, the crossbow falls like an axe", "in", (-10, -8, -.42), (-12, -24, 0), C(-.4, .95, -1.15), (38, -50, 0), ON, C(1.3, 1.1, -.3), RS, LF),
 (0.8, "held over the condemned", "out", (-10, -7, -.4), (-12, -20, 0), C(-.42, .85, -1.12), (34, -45, 0), ON, C(1.3, 1.0, -.2), RS, LF),
 (0.89, "pushes off the front foot", "in", (-5, -2, -.16), (-8, -6, 0), C(-.9, .3, -.9), (16, -15, 0), C(.75, .4, -.5), C(1.25, .8, -.1), S(.4, .3, 6), A(-.38, -1.72, -.42)),
 (0.98, "up, feet home", "inOut", (-2, 0, -.03), (-4, 0, 0), (-.95, -.08, -.42), (8, 0, 0), (1.03, -.08, -.05), (1.05, .8, .1), R0, L0, .6),
]
print("== crossbow")
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": keys(Crossbow(), x, 5, LOOK, "forward")}]
