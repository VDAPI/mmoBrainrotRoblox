HEADER = """Order to Advance v1a "the signal" (animacje.advanceOrder): the commander halts the line and lets it go. Both arms rise, the weapon
point down over its place in the ground, the left hand flat up in the "ready" signal; at the hit (0.54) both fall at once: the weapon
is driven upright into the earth at the right, the left arm chops down at the enemy in a long left lunge. The weapon stays
in the ground like a post while the left arm is thrown forward a second time, the body after it.
The main keys carry a shield (its face turns to the player's camera); the variants (two-handed weapons, spears) have the bare hand.
Solved by tools/anim/film/kin.py and carnage/szal.py from v1a.spec.py."""
META = {"recover": 0.3, "hit": 0.54, "lock": True}
import sys
sys.path.insert(0, "art/zespol/animacje/carnage")
from szal import bastion, solve  # noqa: E402

# the arm out at the right with the knuckles down: the way the hand shows the flat of an upright blade to the camera
bastion.LIM = [(-130, 180), bastion.LIM[1], (-165, 165), *bastion.LIM[3:]]
bastion.STARTS += [[-70, 0, 85, 10, 0, 0, 0], [-60, 20, 95, 20, 0, -30, 0], [-75, 0, 125, 10, 0, 0, 0], [-40, -20, 80, 20, -20, -40, 0]]

R0, L0 = dict(at=(0.34, 0)), dict(at=(-0.34, 0))
R, L = dict(at=(0.65, 0.8), out=35), dict(at=(-0.5, -1.05), out=5)


def keys(shield):
    # the hilt far out at the right, so the player sees a post and the flat of the blade; longer blades stand at a slant
    y, el = (0.98, -76) if shield else (1.45, -67)
    post = {"rElb": (1.7, y + .15, 0.1), "flat": 1}
    down, sunk = ((2.2, y, 0.15), el, -80), ((2.2, y - .12, 0.15), el, -80)

    def face(el, yaw, fw=.4):
        return {"face": (el, yaw), "fw": fw} if shield else {}
    return solve([
        (0.11, "the knees give, both hands gather", "inOut", {
            "root": (5, 0, -0.26), "chest": (12, 0), "arm": ((1.5, 0.3, -0.7), 2, -60), "rElb": (1.7, 0.8, 0), "flat": .2,
            "left": (-0.95, 0.4, -0.75), "lElb": (-1.4, 0.7, 0), **face(0, 75), "rFoot": dict(air=(0.45, -1.8, 0.35)), "lFoot": L0, "look": (-4, 0)}),
        (0.25, "halt: both hands go up, the weapon turns point down", "linear", {
            "root": (-2, -8, -0.02), "chest": (-4, -10), "arm": ((2.05, 1.75, -0.1), -46, -85), "rElb": (1.7, 1.6, 0.1), "flat": .7,
            "left": (-1.2, 2.4, -0.45), "lElb": (-1.4, 1.9, -0.1), **face(0, 90), "rFoot": R, "lFoot": dict(air=(-0.36, -1.85, -0.1)), "look": (4, 0)}),
        (0.4, "held high on the back leg, the left knee up", "out", {
            "root": (-7, -12, 0.0), "chest": (-12, -20), "arm": ((1.75, 2.6, 0.2), -70, -80), "rElb": (1.5, 2.1, 0.2), "flat": .8,
            "left": (-1.15, 2.85, -0.15), "lElb": (-1.35, 2.2, 0.0), **face(5, 100), "rFoot": R, "lFoot": dict(air=(-0.48, -1.1, -0.6)), "look": (6, 0)}),
        (0.47, "both arms start to fall", "linear", {
            "root": (-2, -12, -0.12), "chest": (-3, -22), "arm": ((1.95, 2.3, 0.2), -73, -80), "rElb": (1.65, 1.9, 0.1), "flat": .8,
            "left": (-1.1, 2.55, -0.95), "lElb": (-1.25, 1.95, -0.5), **face(0, 95), "rFoot": R, "lFoot": dict(air=(-0.5, -1.35, -0.9)), "look": (3, 0)}),
        (0.54, "HIT: the weapon in the ground, the left arm falls at the enemy", "linear", {
            "root": (9, -12, -0.5), "chest": (16, -28), "arm": down, **post,
            "left": (-1.2, 0.95, -2.3), "lElb": (-1.0, 0.9, -1.2), **face(-15, 88), "rFoot": R, "lFoot": L}),
        (0.61, "the weight sinks after it", "out", {
            "root": (13, -12, -0.58), "chest": (24, -28), "arm": sunk, **post,
            "left": (-1.2, 0.72, -2.4), "lElb": (-1.0, 0.7, -1.25), **face(-15, 88), "rFoot": R, "lFoot": L}),
        (0.71, "the arm swings back low, the chest opens", "inOut", {
            "root": (0, -4, -0.36), "chest": (0, 10), "arm": sunk, **post,
            "left": (-1.85, 0.05, 0.55), "lElb": (-1.6, 0.6, 0.35), **face(0, 110), "rFoot": R, "lFoot": L, "look": (4, 0)}),
        (0.81, "FORWARD: thrown out again, the body after it", "in", {
            "root": (15, -14, -0.58), "chest": (28, -32), "arm": sunk, **post,
            "left": (-1.25, 0.85, -2.7), "lElb": (-1.0, 0.75, -1.45), **face(-15, 88), "rFoot": R, "lFoot": L, "look": (3, 0)}),
        (0.88, "held", "out", {
            "root": (15, -14, -0.6), "chest": (29, -33), "arm": sunk, **post,
            "left": (-1.25, 0.95, -2.7), "lElb": (-1.0, 0.8, -1.45), **face(-15, 88), "rFoot": R, "lFoot": L, "look": (3, 0)}),
        (0.94, "the weapon torn out of the ground", "linear", {
            "root": (9, -9, -0.42), "chest": (18, -22), "arm": ((2.05, 1.15, -0.2), -48, -72), "rElb": (1.65, 1.0, 0.1), "flat": .5,
            "left": (-1.15, 0.65, -1.7), "lElb": (-1.2, 0.7, -0.9), **face(-5, 87), "rFoot": dict(air=(0.6, -1.75, 0.65)), "lFoot": L, "look": (2, 0)}),
        (1.0, "the feet close", "linear", {
            "root": (5, -4, -0.24), "chest": (9, -12), "arm": ((1.65, 0.7, -0.6), -12, -58), "rElb": (1.6, 0.85, 0), "flat": .2,
            "left": (-1.05, 0.25, -0.95), "lElb": (-1.3, 0.6, -0.4), **face(0, 85), "rFoot": dict(air=(0.48, -1.8, 0.35)), "lFoot": L}),
    ], side=1)


KEYS = keys(True)
VARIANTS = [{"weapon": w, "keys": k, "recover": 0.3} for k in [keys(False)] for w in ("slash2h", "thrust")]
