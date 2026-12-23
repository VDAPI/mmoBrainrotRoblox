HEADER = """Battle Cry v1b "follow me!" (animacje.battleCry, R01): the shout is thrown at the troops, not at the sky. The left hand goes to the
mouth like a horn, the left foot stamps forward at the hit (0.30) and the whole body leans after the voice, while the weapon is
waved high from side to side by the whole arm like a standard: up to the right, over to the left, back to the right, its flat
side to the player's camera all the way.
The main keys carry a shield beside the cheek; the variants (two-handed weapons) have the bare hand at the mouth.
Solved by tools/anim/film/kin.py and lastBastion/bastion.py from v1b.spec.py."""
META = {"recover": 0.3, "hit": 0.3, "lock": True}
import sys
sys.path.insert(0, "art/zespol/animacje/lastBastion")
import bastion  # noqa: E402
from bastion import solve_keys  # noqa: E402

_candidates, _lim = bastion.candidates, bastion.LIM


def candidates(pose, s, g, extra=()):
    """The left shoulder may turn further than bastion.LIM: the elbow of the horn is lifted out to the side (no shield)."""
    bastion.LIM = [(-90, 180), (-165, 165), (-165, 165), *_lim[3:]] if s == "l" and not g.get("face") else _lim
    return _candidates(pose, s, g, extra)


bastion.candidates = candidates

R0 = (0.34, -1.95, 0.0); L0 = (-0.34, -1.95, 0.0)
RF = (0.55, -1.95, 0.55); LF = (-0.5, -1.95, -0.95)
ON = {"rAnk": RF, "lAnk": LF}


def keys(shield):
    def horn(at=(-0.55, 1.75, -0.85), elbow=(-1.9, 1.75, -0.35), yaw=60):
        x, y, z = at = (at[0] - .12, at[1], at[2])
        out = {"left": (x - .15, y - .1, z) if shield else at, "lElb": elbow}
        return {**out, "face": (0, yaw), "fw": .4} if shield else out
    return solve_keys([
        (0.08, "the weight goes back", "linear", {
            "root": (-3, -8, -0.18), "chest": (2, -14), "arm": ((1.15, 0.0, -0.6), 22, -30), "flat": .2,
            **horn((-0.75, 0.7, -0.75), (-1.4, 0.7, -0.2)), "rAnk": (0.4, -1.88, 0.15), "lAnk": L0}),
        (0.18, "a deep breath: the weapon low at the right, the hand to the mouth", "out", {
            "root": (-6, -14, -0.32), "chest": (-10, -26), "arm": ((1.6, 0.05, -0.1), 4, -72), "flat": .3,
            **horn((-0.45, 1.6, -0.7)), "rAnk": RF, "lAnk": (-0.4, -1.8, -0.15), "look": (8, -8)}),
        (0.24, "the foot steps, the weapon swings up", "linear", {
            "root": (4, -4, -0.3), "chest": (4, -8), "arm": ((2.05, 0.95, -0.45), 20, -84), "flat": 0.3,
            **horn((-0.5, 1.75, -0.8)), "rAnk": RF, "lAnk": (-0.47, -1.68, -0.6)}),
        (0.272, "the foot comes down, the weapon still rising", "linear", {
            "root": (8, 0, -0.36), "chest": (13, -1), "arm": ((2.12, 1.25, -0.65), 38, -98), "flat": 0.5,
            **horn((-0.52, 1.7, -1.0), (-1.9, 1.7, -0.5)), "rAnk": RF, "lAnk": (-0.49, -1.76, -0.82), "look": (3, 4)}),
        (0.3, "HIT: the shout, the foot stamps, the weapon high", "linear", {
            "root": (12, 4, -0.42), "chest": (22, 6), "arm": ((2.12, 1.45, -0.75), 55, -118), "flat": 0.6,
            **horn((-0.55, 1.65, -1.2), (-1.9, 1.6, -0.6)), **ON, "look": (6, 8)}),
        (0.36, "the voice carries", "linear", {
            "root": (14, 5, -0.46), "chest": (26, 8), "arm": ((2.08, 1.6, -0.78), 68, -105), "flat": 0.6,
            **horn((-0.55, 1.6, -1.3), (-1.9, 1.55, -0.7)), **ON, "look": (5, 12)}),
        (0.435, "the weapon passes upright in front of the head", "linear", {
            "root": (13, 8, -0.44), "chest": (24, 13), "arm": ((1.9, 1.85, -0.8), 80, 20), "flat": 0.6,
            **horn((-0.6, 1.6, -1.2), (-1.9, 1.55, -0.6)), **ON, "look": (5, 19)}),
        (0.51, "waved over to the left", "out", {
            "root": (12, 10, -0.42), "chest": (20, 18), "arm": ((1.5, 2.1, -0.85), 48, 62), "flat": 0.6,
            **horn((-0.65, 1.6, -1.1), (-1.9, 1.6, -0.5)), **ON, "look": (5, 26)}),
        (0.59, "upright again", "in", {
            "root": (12, 4, -0.43), "chest": (21, 6), "arm": ((1.9, 1.85, -0.8), 80, 15), "flat": 0.6,
            **horn((-0.55, 1.62, -1.15), (-1.9, 1.6, -0.6)), **ON, "look": (5, 2)}),
        (0.67, "and back to the right, for the other flank", "linear", {
            "root": (12, -4, -0.42), "chest": (22, -8), "arm": ((2.1, 1.5, -0.75), 57, -118), "flat": 0.6,
            **horn((-0.45, 1.65, -1.2), (-1.9, 1.6, -0.75)), **ON, "look": (5, -22)}),
        (0.75, "held there, the chest lifts", "out", {
            "root": (9, -4, -0.36), "chest": (15, -8), "arm": ((2.12, 1.4, -0.7), 52, -120), "flat": 0.6,
            **horn((-0.5, 1.65, -1.05), (-1.9, 1.65, -0.6)), **ON, "look": (5, -14)}),
        (0.89, "the hand leaves the mouth, the feet close", "inOut", {
            "root": (3, 0, -0.14), "chest": (5, -3), "arm": ((1.4, 0.4, -0.7), 38, -34), "flat": .2,
            **horn((-0.95, 0.5, -0.6), (-1.35, 0.7, 0)), "rAnk": (0.42, -1.95, 0.25), "lAnk": (-0.42, -1.82, -0.4)}),
    ], tie=4, side=-1)


KEYS = keys(True)
FREE = keys(False)
VARIANTS = [{"weapon": w, "keys": FREE, "recover": 0.3} for w in ("slash2h", "thrust")]
