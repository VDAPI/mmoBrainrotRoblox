HEADER = """Intercept v1b "podpora" (animacje.intercept, R01): a slide under the blow, then a human prop. He drops, throws the left leg
forward and at 0.15, when the server moves the body, slides low on the right knee, leaning back under the shield held across like
a beam, the sword dragging behind as a brake. The left foot bites (0.26), the right leg drives him up and forward: one slanted
line from the back heel to the shield, like a strut under a falling wall (0.37). It takes the blow, holds, and he steps back.
Solved by tools/anim/film/kin.py and oslona.py from v1b.spec.py."""
META = {"recover": 0.28, "hit": 0.15}
import sys
sys.path.insert(0, "art/zespol/animacje/intercept")
from oslona import solve, sword  # noqa: E402

UP = (0, 1, 0); BEAM = (-1, 0.1, 0); STRUT = (-.95, -.9, .3)
RK = dict(kneel=(0.78, -0.12), ank=(0.85, 0.75)); LF = dict(at=(-0.55, -1.05), out=12, knee=(-0.25, 1, -1))
RB = dict(air=(0.58, -1.52, 1.55), knee=(.2, -.2, -1)); SKY = (-.2, 1, -.3)
KEYS = solve([
    (0.045, "drops, the shield comes across", "linear", {
        "root": (4, -8, -0.55), "chest": (14, -16), "arm": ((1.38, -0.35, -0.3), -4, -55), "flat": True,
        "shield": ((-1.05, 0.65, -1.15), 5, 20, (-.6, .8, 0)), "rFoot": dict(at=(0.38, 0.0)), "lFoot": dict(air=(-0.4, -1.63, -0.5), knee=(0, .6, -1))}),
    (0.095, "the left leg shoots forward", "linear", {
        "root": (-10, -14, -0.95), "chest": (-4, -20), "arm": sword((1.45, -0.75, 0.0), -95, .15), "flat": True,
        "shield": ((-0.95, 1.05, -1.2), 10, -5, BEAM), "rFoot": dict(kneel=(0.7, -0.1), ank=(0.75, 0.75)), "lFoot": dict(air=(-0.48, -1.86, -1.2), knee=SKY)}),
    (0.15, "HIT: the slide, low and leaning back under the shield", "out", {
        "root": (-22, -18, -1.12), "chest": (-24, -22), "arm": sword((1.4, -0.85, 0.65), -124), "flat": True,
        "shield": ((-0.95, 1.25, -0.7), 14, -12, BEAM), "rFoot": RK, "lFoot": dict(air=(-0.52, -1.82, -1.72), knee=SKY)}),
    (0.21, "still sliding", "linear", {
        "root": (-18, -16, -1.14), "chest": (-17, -20), "arm": sword((1.4, -0.85, 0.6), -124), "flat": True,
        "shield": ((-0.95, 1.2, -0.8), 14, -12, BEAM), "rFoot": RK, "lFoot": dict(air=(-0.53, -1.83, -1.6), knee=SKY)}),
    (0.265, "the left foot bites, the shield sinks under the weight", "in", {
        "root": (8, -12, -1.13), "chest": (22, -18), "arm": sword((1.42, -0.95, 0.3), -118), "flat": True,
        "shield": ((-0.95, 0.6, -1.55), 8, -5, BEAM), "rFoot": RK, "lFoot": LF}),
    (0.37, "driven up: one line from the back heel to the shield", "back", {
        "root": (26, -10, -0.55), "chest": (36, -14), "arm": ((1.3, -0.4, 0.05), -4, -148), "flat": True,
        "shield": ((-0.84, 1.38, -2.2), 10, -12, STRUT), "rFoot": RB, "lFoot": LF}),
    (0.47, "the blow lands on it, he gives a little", "out", {
        "root": (24, -11, -0.8), "chest": (46, -18), "arm": ((1.3, -0.65, 0.0), -2, -145), "flat": True,
        "shield": ((-0.88, 0.7, -2.32), 10, -10, STRUT), "rFoot": RB, "lFoot": LF}),
    (0.61, "and pushes back", "inOut", {
        "root": (26, -10, -0.58), "chest": (35, -14), "arm": ((1.3, -0.45, 0.05), -4, -146), "flat": True,
        "shield": ((-0.84, 1.3, -2.22), 10, -12, STRUT), "rFoot": RB, "lFoot": LF}),
    (0.74, "the back foot comes in, the shield goes down outside", "inOut", {
        "root": (12, -3, -0.35), "chest": (16, -4), "arm": ((1.45, -0.1, -0.35), -8, -72), "flat": True,
        "shield": ((-1.45, 0.95, -0.95), 5, 50, UP), "rFoot": dict(air=(0.45, -1.52, 0.65)), "lFoot": LF}),
    (0.87, "back to the guard, the feet close", "inOut", {
        "root": (0, 0, -0.08), "chest": (0, 0), "arm": ((1.05, 0.05, -0.85), 24, -6), "flat": True,
        "shield": ((-1.36, 0.42, -0.1), 0, 90, UP), "rFoot": dict(at=(0.36, 0.0)), "lFoot": dict(at=(-0.4, -0.25))}),
])
