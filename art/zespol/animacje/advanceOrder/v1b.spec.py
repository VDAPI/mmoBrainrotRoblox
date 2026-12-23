HEADER = """Order to Advance v1b "after me!" (animacje.advanceOrder): the officer turns to his own men and leads them himself. The left foot steps
out and the whole body turns back over the left shoulder, the arm thrown wide to call the line (0.12-0.32); then he whips round to the enemy, the
right foot stamps far ahead and the weapon comes down over the top into the ground in front of him (hit 0.54). The blade
rips out along the ground and straight at the enemy with the whole body behind it, low over the front knee, the left arm a wing behind.
The main keys carry a shield; the variants (two-handed weapons, spears) have the bare hand.
Solved by tools/anim/film/kin.py and carnage/szal.py from v1b.spec.py."""
META = {"recover": 0.3, "hit": 0.54, "lock": True}
import sys
sys.path.insert(0, "art/zespol/animacje/carnage")
from szal import solve  # noqa: E402

R0, L0 = dict(at=(0.34, 0)), dict(at=(-0.34, 0))
R, L = dict(at=(0.9, -1.2), out=12), dict(at=(-1.1, 0.7), out=50)


def keys(shield):
    # the point just in the ground: longer blades strike flatter
    el = -22 if shield else -15

    def face(el, yaw, fw=.4):
        return {"face": (el, yaw), "fw": fw} if shield else {}
    return solve([
        (0.1, "the left foot steps out, the shoulders start round", "inOut", {
            "root": (2, 14, -0.14), "chest": (4, 28), "arm": ((1.0, 0.9, -1.1), 58, -20), "rElb": (1.5, 0.9, -0.2),
            "left": (-1.65, 0.7, 0.0), "lElb": (-1.5, 0.8, 0.3), **face(0, 135), "rFoot": R0, "lFoot": dict(air=(-0.7, -1.75, 0.25)), "look": (0, 45)}),
        (0.21, "turned to his men, the arm thrown wide to them, the weapon high", "out", {
            "root": (-4, 36, -0.12), "chest": (-8, 68), "arm": ((0.6, 2.55, -0.85), 80, -70), "rElb": (0.8, 1.9, -1.1), "flat": .3,
            "left": (-1.8, 1.6, 1.0), "lElb": (-1.3, 1.3, 0.8), **face(0, -165), "rFoot": dict(at=(0.4, -0.05)), "lFoot": L, "look": (4, 130)}),
        (0.33, "after me! the arm rakes them in", "inOut", {
            "root": (-2, 28, -0.3), "chest": (-3, 56), "arm": ((0.8, 2.45, -0.8), 74, -80), "rElb": (1.0, 1.8, -0.9), "flat": .3,
            "left": (-1.95, 0.9, 0.0), "lElb": (-1.5, 0.8, 0.5), **face(0, 150), "rFoot": dict(air=(0.45, -1.75, -0.2)), "lFoot": L, "look": (3, 105)}),
        (0.43, "whipped round to the enemy, the right knee high, the weapon over the top", "linear", {
            "root": (-4, 6, -0.06), "chest": (-8, 6), "arm": ((1.05, 2.75, -0.3), 78, 30), "rElb": (1.35, 2.0, -0.2), "flat": .8,
            "left": (-1.9, 1.1, -0.5), "lElb": (-1.6, 1.0, 0.1), **face(0, 115), "rFoot": dict(air=(0.6, -1.05, -0.8)), "lFoot": L}),
        (0.49, "falling", "linear", {
            "root": (8, 8, -0.32), "chest": (16, 12), "arm": ((0.8, 1.7, -1.5), 32, 38), "rElb": (1.3, 1.5, -0.8), "flat": .2,
            "left": (-1.85, 1.3, -1.0), "lElb": (-1.6, 1.0, -0.2), **face(0, 95), "rFoot": dict(air=(0.75, -1.5, -1.0)), "lFoot": L}),
        (0.54, "HIT: the weapon into the ground ahead, the right foot stamps", "linear", {
            "root": (24, 8, -0.66), "chest": (40, 14), "arm": ((0.3, -0.98, -1.45), el, 38), "rElb": (0.9, -0.2, -1.3), "flat": .3,
            "left": (-1.3, 1.2, -2.0), "lElb": (-1.35, 1.0, -1.1), **face(0, 90), "rFoot": R, "lFoot": L, "look": (6, 0)}),
        (0.61, "the weight goes in after it", "out", {
            "root": (27, 8, -0.72), "chest": (46, 16), "arm": ((0.25, -1.05, -1.45), el, 40), "rElb": (0.9, -0.3, -1.3), "flat": .3,
            "left": (-1.3, 1.15, -2.1), "lElb": (-1.35, 0.95, -1.2), **face(0, 90), "rFoot": R, "lFoot": L, "look": (6, 0)}),
        (0.72, "FORWARD: along the ground and out at the enemy, the whole body behind the point", "inOut", {
            "root": (20, 14, -0.45), "chest": (38, 24), "arm": ((0.2, 0.15, -1.95), 5, 10), "rElb": (0.7, 0.2, -1.6), "flat": .5,
            "left": (-2.0, 0.25, -1.1), "lElb": (-1.6, 0.4, -0.5), **face(0, 100), "rFoot": R, "lFoot": L, "look": (3, 0)}),
        (0.86, "still pushing, one line from the back foot to the point", "out", {
            "root": (29, 12, -0.62), "chest": (55, 14), "arm": ((0.15, 0.1, -2.4), 6, 4), "rElb": (0.7, 0.2, -1.7), "flat": .5,
            "left": (-2.05, 0.2, -1.4), "lElb": (-1.6, 0.4, -0.8), **face(0, 100), "rFoot": R, "lFoot": L, "look": (4, 0)}),
        (0.98, "back into the guard, the feet close", "inOut", {
            "root": (6, 4, -0.24), "chest": (12, 8), "arm": ((0.95, 0.5, -1.2), 22, 6), "rElb": (1.2, 0.8, -0.3), "flat": .1,
            "left": (-1.4, 0.3, 0.1), "lElb": (-1.4, 0.7, 0.1), **face(0, 115), "rFoot": dict(at=(0.55, -0.55)), "lFoot": dict(air=(-0.6, -1.78, 0.2))}),
    ], side=1)


KEYS = keys(True)
VARIANTS = [{"weapon": w, "keys": k, "recover": 0.3} for k in [keys(False)] for w in ("slash2h", "thrust")]
