HEADER = """Carnage v1b "unleashed" (animacje.carnage): the Warrior gathers all the fury in the left fist and drives it into the ground. He
rears up on the right leg, the fist by the head, the blade low; at the hit (0.4) the whole body drops, the fist strikes the
ground ahead and the blade stands up behind like a scorpion's tail. Down on three limbs he heaves once more against the
ground, the head up at the enemy, then tears himself loose and rises.
The main keys carry a shield (its rim strikes the ground); the variants (two-handed weapons) have the left fist bare.
Solved by tools/anim/film/kin.py and szal.py from v1b.spec.py."""
META = {"recover": 0.3, "hit": 0.4, "lock": True}
import sys
sys.path.insert(0, "art/zespol/animacje/carnage")
from szal import solve  # noqa: E402

R0, L0 = dict(at=(0.34, 0)), dict(at=(-0.34, 0))
R, L = dict(at=(1.0, 1.25), out=25), dict(at=(-1.05, -0.65), out=20)


def keys(shield):
    def face(el, yaw, fw=.5):
        return {"face": (el, yaw), "fw": fw} if shield else {}
    ground = (-1.0, -1.3, -1.5) if shield else (-1.2, -1.96, -1.45)
    gElb = (-1.6, -0.9, -1.0) if shield else (-1.45, -1.0, -1.2)
    return solve([
        (0.09, "the knees give, the fist closes, the right foot goes back", "inOut", {
            "root": (5, 4, -0.07), "chest": (10, 8), "arm": ((1.35, 0.1, -0.5), 8, -48),
            "left": (-0.95, 0.35, -0.75), "lElb": (-1.4, 0.7, 0), **face(0, 50), "rFoot": dict(air=(0.55, -1.4, 0.35)), "lFoot": L0,
            "look": (-6, 0)}),
        (0.18, "the fist drawn up beside the head, the weight back", "inOut", {
            "root": (-2, 12, -0.2), "chest": (-4, 24), "arm": ((1.55, 0.05, -0.55), -4, -78), "flat": .15,
            "left": (-1.35, 1.75, -0.1), "lElb": (-1.6, 1.2, 0.3), **face(0, 60), "rFoot": R, "lFoot": dict(air=(-0.45, -1.8, -0.1))}),
        (0.27, "reared up on the right leg, everything wound up", "out", {
            "root": (-6, 16, -0.1), "chest": (-14, 32), "arm": ((1.5, 0.0, -0.75), -8, -88), "flat": .15,
            "left": (-1.4, 2.15, 0.15), "lElb": (-1.75, 1.6, 0.4), **face(10, 60), "rFoot": R, "lFoot": dict(air=(-0.65, -1.15, -0.55)),
            "look": (4, 0)}),
        (0.345, "falling on the enemy", "linear", {
            "root": (24, 2, -0.52), "chest": (46, -2), "arm": ((1.65, 0.25, -0.5), 16, -86), "flat": .15,
            "left": (-0.85, 0.1, -1.75), "lElb": (-1.5, 0.6, -1.1), **face(0, 45), "rFoot": R, "lFoot": dict(air=(-0.95, -1.5, -0.6)),
            "look": (-10, 0)}),
        (0.4, "HIT: the fist strikes the ground, the blade stands up behind", "linear", {
            "root": (38, -6, -0.88), "chest": (70, -28), "arm": ((1.6, 0.25, -0.45), 48, -84), "flat": .15, "rElb": (1.6, -0.2, -0.7),
            "left": ground, "lElb": gElb, **face(0, 95, .8), "rFoot": R, "lFoot": L, "look": (-14, 0)}),
        (0.47, "the shoulders sink over it, the blade whips up", "out", {
            "root": (40, -8, -0.89), "chest": (73, -34), "arm": ((1.55, 0.35, -0.35), 60, -95), "flat": .15, "rElb": (1.6, -0.2, -0.6),
            "left": ground, "lElb": gElb, **face(0, 95, .8), "rFoot": R, "lFoot": L, "look": (-8, 0)}),
        (0.58, "heaving against the ground, the back rises", "inOut", {
            "root": (35, -2, -0.85), "chest": (67, -24), "arm": ((1.65, -0.1, -0.5), 24, -80), "flat": .15, "rElb": (1.6, -0.2, -0.7),
            "left": ground, "lElb": gElb, **face(0, 92, .8), "rFoot": R, "lFoot": L, "look": (2, 0)}),
        (0.68, "down once more, ready to spring", "inOut", {
            "root": (40, -8, -0.89), "chest": (73, -34), "arm": ((1.55, 0.35, -0.4), 62, -92), "flat": .15, "rElb": (1.6, -0.2, -0.6),
            "left": ground, "lElb": gElb, **face(0, 95, .8), "rFoot": R, "lFoot": L, "look": (-4, 0)}),
        (0.79, "torn loose, rising", "inOut", {
            "root": (16, 0, -0.55), "chest": (32, 0), "arm": ((1.6, 0.05, -0.8), 26, -62), "flat": .1,
            "left": (-1.2, -0.3, -1.1), "lElb": (-1.6, 0.3, -0.7), **face(0, 65), "rFoot": R, "lFoot": L, "look": (0, 0)}),
        (0.9, "into the guard", "inOut", {
            "root": (3, 0, -0.07), "chest": (5, 0), "arm": ((1.15, 0.05, -0.75), 26, -14),
            "left": (-1.1, 0.0, -0.4), **face(0, 80), "rFoot": dict(at=(0.45, 0.2)), "lFoot": dict(air=(-0.45, -1.75, -0.2))}),
    ], side=-1)


KEYS = keys(True)
VARIANTS = [{"weapon": w, "keys": k, "recover": 0.3} for k in [keys(False)] for w in ("slash2h", "thrust")]
