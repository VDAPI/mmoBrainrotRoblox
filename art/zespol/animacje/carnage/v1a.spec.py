HEADER = """Carnage v1a "wings" (animacje.carnage): the Warrior turns into a beast. Both hands scoop the fury in from the sides and press
it to the belly, the body curls over it; at the hit (0.4) the arms are flung down and back like wings, the head thrust ahead,
the hips low between wide feet. Then it prowls: the left foot creeps forward, the shoulders roll, the blade trails behind.
The main keys carry a shield on the left arm; the variants (two-handed weapons) have the left hand bare.
Solved by tools/anim/film/kin.py and szal.py from v1a.spec.py."""
META = {"recover": 0.3, "hit": 0.4, "lock": True}
import sys
sys.path.insert(0, "art/zespol/animacje/carnage")
from szal import solve  # noqa: E402

R0, L0 = dict(at=(0.34, 0)), dict(at=(-0.34, 0))
R, L = dict(at=(0.95, 0.6), out=25), dict(at=(-0.9, -0.45), out=15)
L2 = dict(at=(-0.8, -1.1), out=10)


def keys(shield):
    def face(el, yaw, fw=.5):
        return {"face": (el, yaw), "fw": fw} if shield else {}
    return solve([
        (0.08, "the arms open to the sides, the right foot goes out", "inOut", {
            "root": (3, 0, -0.06), "chest": (5, 0), "arm": ((1.6, 0.25, -0.55), 14, -50),
            "left": (-1.55, 0.3, -0.5), **face(0, 60), "rFoot": dict(air=(0.65, -1.42, 0.25)), "lFoot": L0}),
        (0.17, "scooping: wide and forward, a breath in", "inOut", {
            "root": (0, 0, -0.2), "chest": (2, 0), "arm": ((1.55, 0.6, -0.95), 10, -62), "flat": .35, "rElb": (1.6, 0.8, -0.2),
            "left": (-1.55, 0.8, -1.0), "lElb": (-1.6, 0.8, -0.2), **face(0, 40), "rFoot": R, "lFoot": L0, "look": (4, 0)}),
        (0.25, "drawn in to the belly", "linear", {
            "root": (10, 0, -0.36), "chest": (28, 0), "arm": ((1.0, 0.2, -1.3), 6, -66), "flat": .35, "rElb": (1.6, 0.5, -0.4),
            "left": (-0.7, 0.25, -1.35), "lElb": (-1.6, 0.5, -0.4), **face(0, 20), "rFoot": R, "lFoot": L0, "look": (-12, 0)}),
        (0.33, "curled tight over it, the left foot off the ground", "out", {
            "root": (20, 0, -0.55), "chest": (54, 0), "arm": ((0.7, -0.2, -1.25), 4, -72), "flat": .35, "rElb": (1.6, 0.2, -0.7),
            "left": (-0.4, -0.2, -1.3), "lElb": (-1.6, 0.2, -0.7), **face(0, 10), "rFoot": R, "lFoot": dict(air=(-0.65, -1.55, -0.1)),
            "look": (-34, 0)}),
        (0.365, "thrown open", "linear", {
            "root": (22, 0, -0.55), "chest": (54, 0), "arm": ((1.25, -0.15, -0.9), 2, -90), "flat": .25, "rElb": (1.6, 0.7, -0.7),
            "left": (-1.3, 0.05, -0.8), "lElb": (-1.6, 0.7, -0.7), **face(0, 55), "rFoot": R, "lFoot": dict(air=(-0.8, -1.7, -0.3)),
            "look": (-18, 0)}),
        (0.4, "HIT: the wings flung down and back, the head ahead, the foot stamps", "linear", {
            "root": (24, 0, -0.62), "chest": (54, 0), "arm": ((1.55, -0.2, -0.35), -6, -106), "flat": .3, "rElb": (1.7, 0.8, -0.5),
            "left": (-2.1, 0.25, -0.45), "lElb": (-1.6, 0.45, -0.8), **face(0, 95), "rFoot": R, "lFoot": L}),
        (0.49, "further back still, lower", "out", {
            "root": (26, 0, -0.68), "chest": (58, 0), "arm": ((1.6, -0.1, -0.15), -8, -114), "flat": .3, "rElb": (1.7, 0.85, -0.3),
            "left": (-1.95, 0.4, -0.1), "lElb": (-1.6, 0.5, -0.6), **face(0, 105), "rFoot": R, "lFoot": L, "look": (3, 0)}),
        (0.59, "prowling: the left foot creeps ahead, the right shoulder drops", "inOut", {
            "root": (20, -10, -0.52), "chest": (48, -20), "arm": ((1.55, -0.2, 0.1), -4, -122), "flat": .3, "rElb": (1.7, 0.6, -0.2),
            "left": (-1.6, 0.05, -0.95), "lElb": (-1.7, 0.75, -0.8), **face(0, 75), "rFoot": R, "lFoot": dict(air=(-0.85, -1.62, -0.7))}),
        (0.71, "the weight comes over it, low, the other shoulder leads", "inOut", {
            "root": (24, 10, -0.66), "chest": (56, 20), "arm": ((1.6, -0.25, -0.7), -2, -92), "flat": .3, "rElb": (1.7, 0.7, -0.8),
            "left": (-1.7, 0.1, 0.1), "lElb": (-1.5, 0.6, -0.2), **face(0, 100), "rFoot": R, "lFoot": L2}),
        (0.89, "up into the guard", "inOut", {
            "root": (3, 0, -0.07), "chest": (6, 0), "arm": ((1.2, 0.05, -0.75), 24, -20),
            "left": (-1.15, 0.0, -0.35), **face(0, 80), "rFoot": dict(at=(0.5, 0.15)), "lFoot": dict(air=(-0.42, -1.75, -0.2))}),
    ], side=-1)


KEYS = keys(True)
VARIANTS = [{"weapon": w, "keys": k, "recover": 0.3} for k in [keys(False)] for w in ("slash2h", "thrust")]
