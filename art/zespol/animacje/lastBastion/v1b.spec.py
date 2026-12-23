HEADER = """Last Bastion v1b "dach" (animacje.lastBastion, R01): the Warrior builds a roof of steel. The weapon swings up over the right
shoulder (0.12), the left foot stamps into a low, wide squat and the blade slams down across the brow, hand high on the right, point a little lower
on the left, the left forearm braced behind it (hit 0.18). An unseen blow rocks him (0.42): the knees take it, the feet do not move, and he
shoves it back (0.60). Nothing gets through. With a shield the blade lies on its face.
One set of keys for every weapon. Solved by tools/anim/film/kin.py and bastion.py from v1b.spec.py."""
META = {"recover": 0.3, "hit": 0.18, "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/lastBastion")
from bastion import solve_keys  # noqa: E402

R0 = (0.34, -1.95, 0.0); L0 = (-0.34, -1.95, 0.0)
RB = (0.85, -1.95, 0.55); LF = (-0.8, -1.95, -0.5)
ON = (2.1, (-0.05, -0.3, 0.5))
RE, LE, FACE = (1.7, 1.6, 0.0), (-1.4, 0.7, -0.2), (15, -10)


def roof(root, chest, hand, el, yaw, **more):
    return {"root": root, "chest": chest, "arm": (hand, el, yaw), "rElb": RE, "lElb": LE, "on": ON, "face": FACE, "fw": .6, "flat": .06,
            "rAnk": RB, "lAnk": LF, **more}


KEYS = solve_keys([
    (0.07, "the weapon starts up on the right, the weight goes back", "linear", {
        "root": (-1, -5, -0.08), "chest": (-2, -10), "arm": ((1.25, 0.75, -0.8), 35, 5), "rElb": (1.4, 0.8, -0.1),
        "left": (-0.95, 0.4, -0.7), "lElb": (-1.3, 0.7, -0.1), "face": (0, 60), "rAnk": (0.5, -1.9, 0.25), "lAnk": L0}),
    (0.125, "high over the shoulder, the left foot up", "out", {
        "root": (-4, -10, -0.1), "chest": (-8, -18), "arm": ((1.3, 2.2, -0.7), 32, 40), "rElb": (1.7, 1.7, 0),
        "left": (-0.85, 0.9, -0.9), "lElb": (-1.4, 0.8, -0.1), "face": FACE, "rAnk": RB, "lAnk": (-0.65, -1.45, -0.4)}),
    (0.18, "HIT: the roof slams shut, the left foot stamps", "linear", roof((7, -4, -0.57), (8, -6), (1.15, 2.08, -0.72), -12, 74)),
    (0.24, "the stance bites", "out", roof((9, -4, -0.73), (12, -6), (1.15, 1.92, -0.76), -14, 75)),
    (0.38, "ready for it", "inOut", roof((7, -4, -0.64), (8, -6), (1.15, 2.05, -0.75), -13, 74)),
    (0.44, "an unseen blow: the knees take it, the feet stay", "out", roof((-6, -10, -0.97), (-9, -20), (1.2, 1.5, -0.5), -7, 82, on=(2.1, (0, -0.2, 0.32)))),
    (0.48, "it holds", "linear", roof((-5, -10, -0.99), (-8, -20), (1.2, 1.48, -0.52), -7, 82, on=(2.1, (0, -0.2, 0.32)))),
    (0.6, "and he shoves it back", "inOut", roof((12, 0, -0.44), (15, 4), (1.05, 2.25, -1.0), -14, 68)),
    (0.76, "still standing", "inOut", roof((8, -2, -0.62), (9, -2), (1.12, 2.06, -0.84), -13, 72)),
    (0.87, "the roof opens", "inOut", {
        "root": (2, 0, -0.2), "chest": (3, -2), "arm": ((1.2, 1.05, -0.95), 8, 35), "rElb": (1.5, 1.0, -0.1),
        "left": (-1.0, 0.55, -0.6), "lElb": (-1.3, 0.8, 0), "face": (0, 60), "rAnk": RB, "lAnk": (-0.6, -1.75, -0.3)}),
    (0.95, "the feet close", "linear", {
        "root": (0, 0, -0.05), "chest": (0, -2), "arm": ((1.05, 0.25, -0.75), 22, 8), "rElb": (1.1, 0.7, 0.1),
        "left": (-1.0, 0.1, -0.3), "face": (0, 80), "rAnk": (0.45, -1.8, 0.3), "lAnk": (-0.36, -1.95, -0.05)}),
], tie=1)
