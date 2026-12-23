HEADER = """Last Bastion v1a "kotwica" (animacje.lastBastion, R01): the Warrior anchors himself. Both hands lift the weapon by the pommel, the
feet leave the ground (0.12), then the weapon is driven point first into the earth and both feet stamp down wide (hit 0.18).
He leans on it, elbows out, chin over the hands, and grows heavier with every breath; at the end he wrenches it out.
Two-handed blades and spears hold the hands higher and the weapon at a slant, so the point goes in as deep as a sword's.
The left foot stands back from the blade, so the player sees the whole blade; a shield stands up and left of the hilt.
Solved by tools/anim/film/kin.py and bastion.py from v1a.spec.py."""
META = {"recover": 0.29, "hit": 0.18, "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/lastBastion")
from bastion import solve_keys  # noqa: E402

R0 = (0.34, -1.95, 0.0); L0 = (-0.34, -1.95, 0.0)
RF = (1.2, -1.95, -0.3); LF = (-0.6, -1.95, 0.3)
POM = (-0.36, (0, 0, 0))


def keys(hit, el, up, up_el):
    x, y, z = hit
    down = (x, y - 0.14, z)  # once the point is in the ground, the weapon does not move
    rel, lel = (0.7, 1.5, -0.6), (-1.8, 1.05, -0.45)
    plate = (90 + el, 10)  # a shield stands before the blade, side by side with it, so the hilt stays in sight
    planted = {"flat": .8, "arm": (down, el, 4), "rElb": rel, "on": POM, "lElb": lel, "face": plate, "rAnk": RF, "lAnk": LF}
    return solve_keys([
        (0.06, "both hands take the grip, the knees give", "linear", {
            "root": (2, 0, -0.12), "chest": (4, 10), "flat": 0, "arm": ((0.2, 0.75, -1.15), 5, 14), "rElb": (1.4, 0.8, -0.5),
            "on": POM, "lElb": (-1.4, 0.7, -0.2), "face": (0, 50), "rAnk": R0, "lAnk": L0}),
        (0.12, "the weapon high, point down, the feet off the ground", "out", {
            "root": (-4, 0, 0.14), "chest": (-8, 22), "flat": .3, "arm": (up, up_el, 10), "rElb": (1.3, 1.9, -0.8),
            "on": POM, "lElb": (-1.8, 1.6, -0.6), "face": (90 + up_el, 15), "rAnk": (0.9, -1.6, -0.2), "lAnk": (-0.55, -1.5, 0.15)}),
        (0.18, "HIT: driven into the earth, both feet stamp wide", "in", {
            "root": (6, 6, -0.5), "chest": (12, 20), "flat": .8, "arm": (hit, el, 4), "rElb": rel,
            "on": POM, "lElb": lel, "face": plate, "rAnk": RF, "lAnk": LF}),
        (0.25, "the whole weight goes down after it", "out", {"root": (9, 6, -0.6), "chest": (20, 22), **planted}),
        (0.36, "he lets it carry him", "in", {"root": (5, 6, -0.5), "chest": (12, 22), **planted}),
        (0.48, "a breath: the chest rises over the hands, the chin up", "out", {
            "root": (1, 8, -0.24), "chest": (5, 25), **planted, "look": (8, 0)}),
        (0.71, "heavier again", "inOut", {"root": (7, 6, -0.6), "chest": (16, 21), **planted}),
        (0.82, "wrenched out", "in", {
            "root": (-2, 0, -0.16), "chest": (-4, 20), "flat": .1, "arm": ((-0.1, 1.1, -1.25), -32, 8), "rElb": (1.2, 1.4, -0.7),
            "on": POM, "lElb": (-1.5, 0.9, -0.2), "face": (0, 60), "rAnk": (0.95, -1.75, -0.2), "lAnk": LF}),
        (0.89, "the left hand lets go, the weapon swings up in front", "linear", {
            "root": (0, 0, -0.08), "chest": (0, 10), "flat": 0, "arm": ((0.5, 0.75, -1.25), -4, 6), "rElb": (1.25, 0.9, -0.4),
            "left": (-0.75, 0.75, -0.8), "lElb": (-1.4, 0.75, 0), "face": (0, 70), "rAnk": (0.5, -1.93, -0.12), "lAnk": (-0.52, -1.75, 0.18)}),
        (0.96, "back to the guard, the feet close", "linear", {
            "root": (0, 0, -0.04), "chest": (0, 2), "flat": 0, "arm": ((0.92, 0.2, -0.85), 18, 3), "rElb": (1.05, 0.7, 0.1),
            "left": (-1.0, 0.2, -0.4), "face": (0, 80), "rAnk": (0.38, -1.95, 0), "lAnk": (-0.4, -1.88, 0.06)}),
    ], tie=4, side=-1)


KEYS = keys((-0.62, 0.82, -1.08), -76, (-0.25, 1.65, -1.05), -50)
LONG = keys((-0.6, 1.08, -1.1), -65, (-0.25, 1.75, -1.0), -38)
VARIANTS = [{"weapon": w, "keys": LONG, "recover": 0.29} for w in ("slash2h", "thrust")]
