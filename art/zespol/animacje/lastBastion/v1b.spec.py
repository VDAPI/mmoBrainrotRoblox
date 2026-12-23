HEADER = """Last Bastion v1b "dach" (animacje.lastBastion, R01): the Warrior builds a roof of steel. The weapon swings up over the right
shoulder (0.12), the left foot stamps forward and the blade slams down across the body, hand high on the right, point low on
the left, the left forearm braced behind it (hit 0.18). An unseen blow rocks him (0.42): the knees take it, the feet do not move, and he
shoves it back (0.60). Nothing gets through. With a shield the blade lies on its face.
One set of keys for every weapon. Solved by tools/anim/film/kin.py and bastion.py from v1b.spec.py."""
META = {"recover": 0.3, "hit": 0.18, "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/lastBastion")
from bastion import solve_keys  # noqa: E402

R0 = (0.34, -1.95, 0.0); L0 = (-0.34, -1.95, 0.0)
RB = (0.78, -1.95, 0.7); LF = (-0.6, -1.95, -0.85)
ON = (2.0, (0.05, -0.05, 0.44))
RE, LE, FACE = (1.7, 1.6, 0.0), (-1.4, 0.8, 0.0), (15, -10)


def roof(root, chest, hand, el, yaw, **more):
    return {"root": root, "chest": chest, "arm": (hand, el, yaw), "rElb": RE, "lElb": LE, "on": ON, "face": FACE,
            "rAnk": RB, "lAnk": LF, **more}


KEYS = solve_keys([
    (0.07, "the weapon starts up on the right, the weight goes back", "linear", {
        "root": (-1, -5, -0.08), "chest": (-2, -10), "arm": ((1.25, 0.75, -0.8), 35, 5), "rElb": (1.4, 0.8, -0.1),
        "left": (-0.95, 0.4, -0.7), "lElb": (-1.3, 0.7, -0.1), "face": (0, 60), "rAnk": (0.5, -1.9, 0.25), "lAnk": L0}),
    (0.125, "high over the shoulder, the left foot up", "out", {
        "root": (-4, -10, -0.1), "chest": (-8, -18), "arm": ((1.3, 1.9, -0.75), 25, 40), "rElb": (1.7, 1.7, 0),
        "left": (-0.85, 0.9, -0.9), "lElb": (-1.4, 0.8, -0.1), "face": FACE, "rAnk": RB, "lAnk": (-0.5, -1.45, -0.6)}),
    (0.18, "HIT: the roof slams shut, the left foot stamps", "linear", roof((8, -4, -0.42), (10, -6), (1.15, 1.75, -0.75), -22, 74)),
    (0.24, "the stance bites", "out", roof((10, -4, -0.58), (14, -6), (1.15, 1.6, -0.78), -24, 75)),
    (0.38, "ready for it", "inOut", roof((8, -4, -0.5), (10, -6), (1.15, 1.72, -0.78), -23, 74)),
    (0.44, "an unseen blow: the knees take it, the feet stay", "out", roof((-6, -10, -0.9), (-9, -20), (1.2, 1.35, -0.5), -14, 82)),
    (0.48, "it holds", "linear", roof((-5, -10, -0.92), (-8, -20), (1.2, 1.34, -0.52), -14, 82)),
    (0.6, "and he shoves it back", "inOut", roof((13, 0, -0.34), (17, 4), (1.05, 1.95, -1.05), -24, 68)),
    (0.76, "still standing", "inOut", roof((9, -2, -0.5), (11, -2), (1.12, 1.74, -0.88), -23, 72)),
    (0.87, "the roof opens", "inOut", {
        "root": (2, 0, -0.2), "chest": (3, -2), "arm": ((1.2, 1.05, -0.95), 8, 35), "rElb": (1.5, 1.0, -0.1),
        "left": (-1.0, 0.55, -0.6), "lElb": (-1.3, 0.8, 0), "face": (0, 60), "rAnk": RB, "lAnk": (-0.5, -1.75, -0.5)}),
    (0.95, "the feet close", "linear", {
        "root": (0, 0, -0.05), "chest": (0, -2), "arm": ((1.05, 0.25, -0.75), 22, 8), "rElb": (1.1, 0.7, 0.1),
        "left": (-1.0, 0.1, -0.3), "face": (0, 80), "rAnk": (0.45, -1.8, 0.3), "lAnk": (-0.36, -1.95, -0.05)}),
])
