import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../meteor"))
import ciezar  # noqa: E402

HEADER = """Thunder Strike v1b (animacje.thunderStrike, R01): the lightning rod. 0.12-0.19 MARK: turned left,
the weapon on a straight arm names the target. 0.31: both hands lift it to the sky, the left knee with it, the face follows.
0.42 (hit): steps left and rams the rod down at arm's length, the whole weight on it, one slant from the right foot to the
fists. 0.5-0.7: leans on it. 0.8: lets go with the left hand and rises. The bolt falls 0.5 s after the hit, he is up again.
Main keys = wand (FORWARD mount: both fists drive it down, the tip stays in the sky); variant staff (UPRIGHT mount: a mast,
its foot on the ground). `run`: on the move the arms and the waist play it alone.
Arms by meteor/ciezar.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.23, "hit": 0.42, "run": True, "smooth": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
LF = dict(at=(-0.85, -0.65), out=24)
RB = dict(at=(0.62, 0.55), out=40)
air = lambda x, y, z, o=14, k=None: dict(air=(x, y, z), out=o, **({"knee": k} if k else {}))

ROWS = [
    (0.05, "the right foot slides back", None, [0, 14, 0, -0.04], [0, 9, 0], (0, 0), air(0.45, -1.66, 0.25, 20), L0),
    (0.12, "MARK: the weapon names the target", None, [-5, 36, 0, -0.16], [-5, 22, 0], (0, 0), RB, L0),
    (0.19, "holds the mark", None, [-6, 37, 0, -0.17], [-6, 23, 0], (0, 0), RB, L0),
    (0.31, "both hands lift the rod to the sky, the left knee with it", None, [7, 12, -5, 0.02], [10, 6, -4], (12, 0), RB, air(-0.6, -1.05, -0.6, 10)),
    (0.375, "falls", "linear", [-4, 20, 2, -0.16], [-5, 14, 5], (4, 0), RB, air(-0.8, -1.5, -0.7, 20)),
    (0.42, "HIT: rams the rod down at arm's length", "linear", [-14, 28, 4, -0.5], [-14, 23, 11], (0, 0), RB, LF),
    (0.5, "leans on it", "out", [-17, 29, 5, -0.62], [-18, 24, 12], (0, 0), RB, LF),
    (0.7, "holds the rod", None, [-16, 29, 5, -0.58], [-16, 24, 12], (0, 0), RB, LF),
    (0.8, "pulls it out and rises", None, [-6, 8, 4, -0.24], [-8, 4, 3], (0, 0), RB, air(-0.6, -1.65, -0.5, 10)),
    (0.84, "the right foot comes back", "linear", [-3, 11, 1, -0.13], [-4, 6, 1], (0, 0), air(0.5, -1.6, 0.32, 18), L0),
    (0.9, "stands", None, [0, 4, 0, -0.03], [-1, 2, 0], (0, 0), R0, L0),
]
R = [
    dict(hand=(0.05, -1.05, -0.85), wand=(10, 0), staff=(74, 0), handS=(0.25, -0.9, -0.8)),
    dict(hand=(-0.55, 0.2, -1.25), wand=(8, 14), staff=(50, 10), handS=(-0.45, -0.35, -1.0)),
    dict(hand=(-0.55, 0.2, -1.3), wand=(8, 14), staff=(48, 10), handS=(-0.45, -0.35, -1.03)),
    dict(hand=(-0.95, 0.95, -0.55), wand=(82, 0), staff=(84, 0), handS=(-0.85, 0.35, -0.8)),
    dict(hand=(-1.2, 0.6, -0.3), wand=(76, 30), staff=(84, 0), handS=(-1.1, 0.0, -0.6)),
    dict(hand=(-1.36, -0.3, 0.05), wand=(66, 38), staff=(81, 0), handS=(-1.2, -0.93, 0.02)),
    dict(hand=(-1.36, -0.4, 0.05), wand=(60, 38), staff=(81, 0), handS=(-1.1, -0.85, 0.14)),
    dict(hand=(-1.36, -0.38, 0.05), wand=(62, 38), staff=(81, 0), handS=(-1.13, -0.93, 0.1)),
    dict(hand=(-0.3, -0.95, -0.85), wand=(45, 0), staff=(82, 0), handS=(-0.3, -0.9, -0.85)),
    dict(hand=(-0.1, -1.1, -0.75), wand=(32, 0), staff=(82, 0), handS=(-0.05, -1.02, -0.75)),
    dict(hand=(0.1, -1.25, -0.6), wand=(18, 0), staff=(83, 0), handS=(0.15, -1.1, -0.6)),
]
L = [
    dict(hand=(-0.3, -1.3, 0.2)),
    dict(hand=(-0.75, -1.0, 0.65)),
    dict(hand=(-0.75, -1.0, 0.68)),
    dict(on=-0.28, onS=0.32),
    dict(on=-0.28, onS=0.32),
    dict(on=-0.28, onS=0.55),
    dict(on=-0.28, onS=0.55),
    dict(on=-0.28, onS=0.55),
    dict(hand=(-0.35, -1.1, -0.75)),
    dict(hand=(-0.25, -1.25, -0.55)),
    dict(hand=(-0.12, -1.4, -0.3)),
]
ARMS = {'W': {'r': [(13.4, -22.9, 2.0, 54.8, -58.0, -0.1), (14.2, -123.3, -100.4, 0.0, -60.0, -60.0), (13.8, -125.0, -101.3, 0.0, -60.0, -60.0), (71.7, -77.3, -121.3, 31.5, -60.0, -0.2), (82.2, -40.6, -89.7, 65.6, -60.0, 1.2), (73.3, 12.6, -28.9, 53.2, -25.1, -0.2), (76.4, -8.5, -47.2, 48.3, -23.0, -0.0), (74.7, -3.7, -42.8, 49.4, -22.9, -0.0), (16.8, -4.4, -17.2, 67.9, -25.0, -0.1), (4.6, -14.5, -7.4, 63.8, -29.9, -0.0), (-2.3, -7.4, 3.4, 53.3, -31.9, -0.0)], 'l': [(-38.7, 10.9, -19.0, 57.2, 1.5, -0.1), (-22.8, -6.3, -51.4, 46.3, 1.3, -0.3), (-13.9, -3.4, -48.8, 43.5, 1.2, -0.3), (69.3, -21.3, 31.5, 42.2, 0.9, 0.2), (74.2, -24.9, 32.9, 46.8, 1.0, 0.2), (73.1, -18.0, 26.4, 29.3, 0.6, 0.1), (95.4, -22.9, 19.9, 1.1, -1.6, -0.3), (93.8, -22.6, 20.2, 1.6, -1.4, -0.2), (18.2, 10.6, -4.2, 52.7, 1.3, -0.0), (0.2, 2.6, -3.4, 50.4, 1.3, -0.0), (-12.6, 1.7, -3.0, 40.5, 1.1, -0.0)]}, 'S': {'r': [(-23.8, 24.0, 54.9, 60.8, -30.6, -60.0), (-24.3, 16.6, 93.6, 76.9, 60.0, -55.2), (-38.3, 3.1, 118.5, 82.9, 60.0, -29.2), (-39.8, 61.5, 128.9, 79.4, 60.0, -31.0), (-11.6, 84.1, 112.9, 49.1, 60.0, -60.0), (39.7, 120.6, 87.1, 0.0, -45.5, -42.0), (124.8, 136.6, 97.7, 17.8, -60.0, 33.0), (90.3, 84.1, 51.2, 0.0, -57.7, 1.3), (60.3, 57.9, 44.5, 0.0, -59.3, -26.2), (0.3, 30.9, 38.8, 62.1, -60.0, -42.3), (-8.9, 16.0, 25.2, 65.1, -60.0, -27.3)], 'l': [(-38.7, 10.9, -19.0, 57.2, 1.5, -0.1), (4.0, 22.6, -32.8, 46.5, 1.2, -0.2), (17.6, 44.6, -13.4, 43.7, 1.1, -0.2), (-17.1, 31.8, 89.4, 0.0, -2.2, -0.2), (-13.7, 32.0, 102.8, 0.0, -2.1, -0.3), (-14.7, 34.7, 98.8, 0.0, -2.2, -0.2), (-5.2, 34.3, 102.7, 0.0, -1.8, -0.0), (2.0, 36.6, 100.0, 0.2, -2.0, -0.1), (-8.0, 68.4, 50.2, 52.7, 1.2, 0.1), (-1.9, 28.9, 13.5, 50.5, 1.3, -0.0), (-12.6, 1.7, -3.0, 40.5, 1.1, -0.0)]}}


def settled(rows, arms, first=5, last=10):
    """The staff from the hit on: each key's right arm solved from the key before (the hit from the
    fall), so the rod comes down upright and stands still."""
    out = {k: list(v) for k, v in arms.items()}
    kin, bodies = ciezar.kin, ciezar.burza.bodies(rows)
    names = ["rShoulder", "rElbow", "rWrist"]
    for i in range(first, last + 1):
        f, at, near = kin.chain(bodies[i], names), R[i], out["r"][i - 1]
        sh = kin.ap(kin.worlds(bodies[i])["waist"], (.95, 1.37, 0))
        hand, want = [a + b for a, b in zip(sh, at["handS"])], kin.direction(*at["staff"])

        def cost(p):
            m = f([p[:3], [p[3]], [p[4], 0, p[5]]])
            return kin.d2(kin.ap(m, (.96, -.16, -.01)), hand) + 2 * kin.d2(kin.ap(m, (0, 1, 0), 0), want) + 1e-6 * kin.d2(p, near)

        lim = [(-180, 180)] * 3 + [(0, 145), (-60, 60), (-60, 60)]
        out["r"][i] = tuple(round(v, 1) for v in kin.descend(cost, list(near), lim, (16, 8, 4, 2, 1, .5, .25))[0])
    return out


def grasped(rows, arms, first=5, last=7):
    """The left fist onto the shaft of the settled rod (the solver only knew the arm from before settled())."""
    out = {k: list(v) for k, v in arms.items()}
    kin, bodies = ciezar.kin, ciezar.burza.bodies(rows)
    names = ["lShoulder", "lElbow", "lWrist"]
    for i in range(first, last + 1):
        near = out["l"][i - 1 if i > first else i]
        f, at = kin.chain(bodies[i], names), ciezar.left(rows, L, out["r"], "upright")[i]["handS"]
        sh = kin.ap(kin.worlds(bodies[i])["waist"], (-.95, 1.37, 0))
        hand = [a + b for a, b in zip(sh, at)]

        def cost(p):
            return kin.d2(kin.ap(f([p[:3], [p[3]], [p[4], 0, p[5]]]), (-.96, -.16, -.01)), hand) + 2e-6 * kin.d2(p, near)

        lim = [(-180, 180)] * 3 + [(0, 145), (-60, 60), (-60, 60)]
        out["l"][i] = tuple(round(v, 1) for v in kin.descend(cost, list(near), lim, (4, 2, 1, .5, .25))[0])
    return out


KEYS = ciezar.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": ciezar.keys(ROWS, grasped(ROWS, settled(ROWS, ARMS["S"])) if ARMS else None)}]
