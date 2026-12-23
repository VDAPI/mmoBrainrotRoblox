HEADER = """Earthquake v1a "meteor" (animacje.earthquake, R01): a leap that ends in the ground. A coil low to the right (0.1), then he shoots
up with the sword over his head and the shield before him, the left knee high (0.34). He falls on his right knee: landing and
blow are the same moment (0.48), the sword sweeps down in a wide arc on his right and bites the earth beside him, the shield is
flung out high to the left. One long slant from the shield to the point; the body rides the tremor out and rises.
Solved by tools/anim/film/kin.py and shieldSweep/tarcza.py from v1a.spec.py."""
META = {"recover": 0.29, "hit": 0.48, "land": 0.48, "lock": True, "trail": (0.36, 0.52)}
import sys
sys.path.insert(0, "art/zespol/animacje/shieldSweep")
sys.path.insert(0, "art/zespol/animacje/earthquake")
from rozkrok import air  # noqa: E402
from tarcza import solve_keys  # noqa: E402

R0 = (0.34, -1.95, 0.0); L0 = (-0.34, -1.95, 0.0)
LF = (-0.6, -1.95, -0.85); RK = (0.45, -1.95, 1.0)
UP = (0, 1, 0)


HIT = {"root": (14, -4), "chest": (26, -14)}
KEYS = solve_keys([
    (0.05, "the knees give", "linear", {
        "root": (6, -5, -0.36), "chest": (13, -13), "arm": ((1.2, -0.3, -0.35), 2, -50), "flat": True,
        "shield": ((-1.0, 0.25, -0.85), 0, 62, UP), "rAnk": R0, "lAnk": L0}),
    (0.1, "a coil, low to the right", "out", {
        "root": (12, -10, -0.75), "chest": (26, -26), "arm": ((1.4, -0.45, 0.1), -8, -110), "flat": True,
        "shield": ((-0.55, 0.1, -1.35), 0, 35, UP), "rAnk": R0, "lAnk": L0}),
    (0.17, "off the ground, the arms pull him up", "in", {
        "root": (4, -6, 0.25), "chest": (4, -14), "arm": ((1.6, 1.1, -0.5), 40, -70), "flat": True,
        "shield": ((-0.7, 1.3, -1.35), 0, 35, UP), "rAnk": (0.34, -1.72, 0.06), "lAnk": (-0.34, -1.6, -0.1)}),
    (0.27, "climbing: the sword over the head, the left knee high", "out", air(1.8, {
        "root": (-4, -4), "chest": (-10, -12), "arm": ((1.0, 2.6, -0.1), 80, -90), "flat": True,
        "shield": ((-0.8, 1.6, -1.2), 10, 40, UP), "rAnk": (0.4, -1.7, 0.75), "lAnk": (-0.4, -1.15, -0.55)})),
    (0.35, "the top: arched, he hangs", "out", air(2.1, {
        "root": (-8, -4), "chest": (-18, -14), "arm": ((1.0, 2.6, 0.1), 62, -150), "flat": True,
        "shield": ((-0.85, 1.7, -1.1), 15, 45, UP), "rAnk": (0.42, -1.45, 1.0), "lAnk": (-0.45, -1.0, -0.7)})),
    (0.43, "falling, the sword swings out to the right", "in", air(0.9, {
        "root": (6, -4), "chest": (8, -12), "arm": ((1.9, 1.6, -0.4), 40, -88), "flat": True,
        "shield": ((-1.6, 1.3, -0.75), 0, 100, (.4, -.7, 0)), "rAnk": (0.45, -1.5, 1.0), "lAnk": (-0.55, -1.6, -0.8)})),
    (0.48, "HIT: on the right knee, the sword in the earth, the shield flung high", "linear", {
        **HIT, "root": (14, -4, -1.0), "arm": ((1.5, -0.98, -0.55), -24, -98), "flat": True,
        "shield": ((-1.85, 1.6, -0.1), 0, 160, (.6, -.8, 0)), "rAnk": RK, "lAnk": LF}),
    (0.54, "the tremor goes through him", "out", {
        "root": (18, -4, -1.04), "chest": (34, -16), "arm": ((1.5, -1.06, -0.55), -22, -98), "flat": True,
        "shield": ((-1.95, 1.3, 0.0), 0, 160, (.7, -.7, 0)), "rAnk": RK, "lAnk": LF}),
    (0.64, "he holds on to it", "inOut", {
        "root": (12, -4, -1.0), "chest": (22, -12), "arm": ((1.5, -0.98, -0.55), -24, -98), "flat": True,
        "shield": ((-1.95, 1.4, -0.05), 0, 155, (.7, -.7, 0)), "rAnk": RK, "lAnk": LF}),
    (0.69, "the shield comes down, he pushes off the knee", "linear", {
        "root": (10, -2, -0.82), "chest": (17, -8), "arm": ((1.55, -0.55, -0.55), -16, -82), "flat": True,
        "shield": ((-2.0, 0.85, -0.05), 0, 125, (.95, -.05, 0)), "rAnk": (0.44, -1.88, 0.8), "lAnk": LF}),
    (0.75, "up: the sword is torn out, the right foot comes in", "linear", {
        "root": (5, 0, -0.4), "chest": (8, -4), "arm": ((1.5, 0.0, -0.65), 4, -50), "flat": True,
        "shield": ((-1.7, 0.5, -0.1), 0, 100, (.5, .8, 0)), "rAnk": (0.4, -1.7, 0.4), "lAnk": LF}),
    (0.83, "back to the guard, the feet close", "linear", {
        "root": (0, 0, -0.06), "chest": (0, 0), "arm": ((1.05, 0.05, -0.85), 28, -4), "flat": True,
        "shield": ((-1.36, 0.42, -0.1), 0, 90, UP), "rAnk": R0, "lAnk": (-0.4, -1.8, -0.2)}),
])
