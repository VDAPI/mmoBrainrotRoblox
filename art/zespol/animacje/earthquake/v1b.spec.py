HEADER = """Earthquake v1b "dwie góry" (animacje.earthquake, R01): both fists into the ground. He squats, jumps tucked like a ball with the
sword and the shield thrown up in a wide V (0.34), opens the legs in the air and lands in a broad straddle, driving the sword
hand and the shield's corner into the earth on both sides at the same moment (hit and land 0.48). The recoil throws his chest up
once, he leans on both again, then rises.
Solved by tools/anim/film/kin.py and shieldSweep/tarcza.py from v1b.spec.py."""
META = {"recover": 0.29, "hit": 0.48, "land": 0.48, "lock": True, "trail": (0.36, 0.52)}
import sys
sys.path.insert(0, "art/zespol/animacje/shieldSweep")
sys.path.insert(0, "art/zespol/animacje/earthquake")
from rozkrok import air, legs  # noqa: E402
from tarcza import solve_keys  # noqa: E402

R0 = (0.34, -1.95, 0.0); L0 = (-0.34, -1.95, 0.0)
RW = (1.05, -1.95, -0.1); LW = (-1.05, -1.95, -0.1)
UP = (0, 1, 0)


KEYS = legs(solve_keys([
    (0.05, "the knees give", "linear", {
        "root": (6, 0, -0.4), "chest": (15, 0), "arm": ((1.1, -0.35, -0.5), 8, -10), "flat": True,
        "shield": ((-1.35, 0.05, -0.35), 0, 85, UP), "toe": 0, "rAnk": R0, "lAnk": L0}),
    (0.1, "a squat, the arms low", "out", {
        "root": (12, 0, -0.8), "chest": (30, 0), "arm": ((1.2, -0.6, -0.7), 5, -20), "flat": True,
        "shield": ((-1.35, -0.3, -0.6), 0, 80, UP), "toe": 0, "rAnk": R0, "lAnk": L0}),
    (0.17, "off the ground, the arms fly up", "in", {
        "root": (2, 0, 0.3), "chest": (2, 0), "arm": ((1.5, 1.2, -0.7), 50, -40), "flat": True,
        "shield": ((-1.55, 1.2, -0.7), 0, 90, (.3, -.3, .8)), "toe": 0, "rAnk": (0.36, -1.66, 0.05), "lAnk": (-0.36, -1.66, 0.05)}),
    (0.27, "tucked: the knees at the chest, sword and shield a wide V", "out", air(1.9, {
        "root": (4, 0), "chest": (2, 0), "arm": ((1.8, 2.3, -0.4), 72, -100), "flat": True,
        "shield": ((-1.8, 2.05, -0.3), 0, 160, (.5, -.8, 0)), "toe": 20, "rAnk": (0.5, -1.0, 0.05), "lAnk": (-0.5, -1.0, 0.05)})),
    (0.35, "the top", "out", air(2.2, {
        "root": (0, 0), "chest": (-10, 0), "arm": ((1.75, 2.35, -0.15), 68, -120), "flat": True,
        "shield": ((-1.8, 2.1, -0.15), 0, 164, (.5, -.8, 0)), "toe": 28, "rAnk": (0.6, -0.95, 0.15), "lAnk": (-0.6, -0.95, 0.15)})),
    (0.43, "falling, the legs open", "in", air(0.9, {
        "root": (8, 0), "chest": (14, 0), "arm": ((2.0, 1.35, -0.6), 28, -95), "flat": True,
        "shield": ((-1.75, 1.3, -0.7), 0, 110, (.4, -.4, .6)), "toe": 30, "rAnk": (0.95, -1.6, 0.0), "lAnk": (-0.95, -1.6, 0.0)})),
    (0.48, "HIT: a broad straddle, both fists in the ground", "linear", {
        "root": (18, 0, -1.15), "chest": (42, 0), "arm": ((1.45, -1.4, -0.85), -12, -98), "flat": True,
        "shield": ((-1.75, -1.3, -0.3), 0, 128, (.3, .8, .3)), "toe": 42, "rAnk": RW, "lAnk": LW}),
    (0.55, "the recoil throws the chest up", "out", {
        "root": (8, 0, -0.65), "chest": (14, 0), "arm": ((1.6, -0.55, -0.8), -10, -97), "flat": True,
        "shield": ((-1.8, -0.35, -0.35), 0, 124, (.3, .8, .3)), "toe": 42, "rAnk": RW, "lAnk": LW}),
    (0.65, "he leans on both again", "inOut", {
        "root": (16, 0, -1.08), "chest": (38, 0), "arm": ((1.45, -1.25, -0.85), -13, -98), "flat": True,
        "shield": ((-1.75, -1.1, -0.3), 0, 128, (.3, .8, .3)), "toe": 42, "rAnk": RW, "lAnk": LW}),
    (0.75, "up, the right foot comes in", "in", {
        "root": (6, 0, -0.35), "chest": (12, 0), "arm": ((1.45, -0.15, -0.8), 6, -48), "flat": True,
        "shield": ((-1.5, -0.1, -0.4), 0, 105, (0, .8, .4)), "toe": 25, "rAnk": (0.6, -1.7, 0), "lAnk": LW}),
    (0.83, "back to the guard, the feet close", "linear", {
        "root": (0, 0, -0.06), "chest": (0, 0), "arm": ((1.05, 0.05, -0.85), 28, -4), "flat": True,
        "shield": ((-1.36, 0.42, -0.1), 0, 90, UP), "toe": 0, "rAnk": R0, "lAnk": (-0.55, -1.75, 0)}),
]))
