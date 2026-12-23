HEADER = """Taunt v1a "no chodz!" (animacje.taunt, R01): the Warrior makes himself the biggest target on the field. A short coil, then the
arms burst wide open at the hit (0.20), the weapon far out to the right, the chest offered, the right foot stamped out to the side.
The left fist beats the chest twice, the weapon stays out at the side; then the arm is flung open again, chin up: come on, then.
The variants (two-handed weapons) are the same motion with a free left arm, stretched all the way; the main keys turn a shield's
face to the enemy instead.
Solved by tools/anim/film/kin.py and lastBastion/bastion.py from v1a.spec.py."""
META = {"recover": 0.3, "hit": 0.2, "lock": True}
import sys
sys.path.insert(0, "art/zespol/animacje/lastBastion")
from bastion import solve_keys  # noqa: E402

R0 = (0.34, -1.95, 0.0); L0 = (-0.34, -1.95, 0.0)
RF = (1.0, -1.95, -0.1); LF = (-0.62, -1.95, 0.1)
ON = {"rAnk": RF, "lAnk": LF}
OPEN = (1.6, 1.4, 0)  # the elbow of the arm stretched out


def keys(shield):
    def face(el, yaw, fw=.7):
        return {"face": (el, yaw), "fw": fw} if shield else {}
    # a shield lies along the forearm: to face the enemy the forearm stands up, the elbow out; a free arm is stretched
    def left(bare, board, elbow):
        return {"left": board if shield else bare, "lElb": (-1.5, 1.2, -0.1) if shield else elbow}
    return solve_keys([
        (0.06, "the knees give, the arms close in", "linear", {
            "root": (4, 0, -0.16), "chest": (8, 6), "arm": ((0.9, 0.12, -1.0), 24, 6), "flat": 0,
            "left": (-0.85, 0.1, -0.7), **face(0, 60), "rAnk": R0, "lAnk": L0}),
        (0.115, "coiled, the right foot off the ground", "out", {
            "root": (8, 6, -0.32), "chest": (22, 12), "arm": ((0.95, 0.2, -1.05), 20, -12), "flat": .1,
            "left": (-0.6, 0.4, -1.0), **face(0, 35), "rAnk": (0.6, -1.68, -0.1), "lAnk": (-0.45, -1.93, 0.05)}),
        (0.16, "bursting open", "linear", {
            "root": (1, 1, -0.2), "chest": (5, 4), "arm": ((1.7, 0.85, -0.85), 24, -48), "flat": .2,
            **left((-1.5, 0.95, -0.85), (-1.5, 1.2, -0.95), (-1.4, 0.9, 0)), **face(0, 30), "rAnk": (0.88, -1.75, -0.12), "lAnk": (-0.55, -1.95, 0.08)}),
        (0.2, "HIT: wide open, the foot stamps", "linear", {
            "root": (-6, -4, -0.24), "chest": (-10, -4), "arm": ((2.2, 1.4, -0.25), 26, -82), "flat": .3, "rElb": OPEN,
            **left((-2.25, 1.5, -0.3), (-1.85, 1.8, -0.55), (-1.55, 1.45, 0)), **face(0, 20), **ON}),
        (0.27, "wider still, the chest offered", "out", {
            "root": (-8, -4, -0.2), "chest": (-17, -4), "arm": ((2.2, 1.6, 0.05), 32, -88), "flat": .3, "rElb": OPEN,
            **left((-2.25, 1.72, 0.0), (-1.9, 1.95, -0.35), (-1.55, 1.6, 0.1)), **face(0, 20), **ON, "look": (4, 0)}),
        (0.35, "the fist on the chest", "in", {
            "root": (3, -4, -0.54), "chest": (9, -10), "arm": ((2.15, 0.98, -0.3), 18, -80), "flat": .3, "rElb": (1.6, 1.15, 0),
            "left": (-0.48, 0.85, -0.68), "lElb": (-0.95, 0.35, -0.45) if shield else (-1.45, 1.05, -0.3), **face(0, 0, .3), **ON}),
        (0.43, "flung back out", "out", {
            "root": (-4, -4, -0.22), "chest": (-8, 6), "arm": ((2.18, 1.35, -0.2), 26, -84), "flat": .3, "rElb": OPEN,
            **left((-1.95, 1.3, -0.55), (-1.75, 1.55, -0.7), (-1.55, 1.3, 0)), **face(0, 15), **ON}),
        (0.51, "once more, harder", "in", {
            "root": (5, -4, -0.64), "chest": (14, -12), "arm": ((2.1, 0.85, -0.4), 12, -78), "flat": .3, "rElb": (1.6, 1.0, -0.1),
            "left": (-0.48, 0.75, -0.77), "lElb": (-0.95, 0.35, -0.45) if shield else (-1.45, 0.95, -0.4), **face(0, 0, .3), **ON}),
        (0.6, "the arm flung open: come on, then", "out", {
            "root": (-4, -2, -0.2), "chest": (-10, 4), "arm": ((2.12, 1.42, -0.42), 34, -78), "flat": .3, "rElb": OPEN,
            **left((-2.05, 0.95, -0.6), (-1.85, 1.4, -0.7), (-1.55, 1.1, -0.1)), **face(0, 25), **ON, "look": (7, 0)}),
        (0.7, "the arms sink, the feet close", "inOut", {
            "root": (0, 0, -0.08), "chest": (0, 2), "arm": ((1.4, 0.15, -0.75), 22, -26), "flat": 0,
            "left": (-1.3, 0.1, -0.4), **face(0, 75), "rAnk": (0.65, -1.82, -0.05), "lAnk": (-0.45, -1.95, 0.05)}),
    ], tie=3, side=1)


KEYS = keys(True)
POSE = {t: sp["pose"] for t, _, _, sp in KEYS}
for to, of in ((0.27, 0.43), (0.35, 0.51)):  # both beats the same way: the solver tips the shield over on the first one
    for joint in ("lShoulder", "lElbow", "lWrist"):
        POSE[to][joint] = list(POSE[of][joint])
FREE = keys(False)
VARIANTS = [{"weapon": w, "keys": FREE, "recover": 0.3} for w in ("slash2h", "thrust")]
