import math
HEADER = """Flame Wave v1b (animacje.flameWave, R01): the ember kick. 0.09: the right foot swings back off the ground, the hips wind
right, the staff is lifted. 0.165: the staff is planted on the right, the sole scrapes the embers up beside the standing
leg. 0.215: the knee drives up. 0.26 (hit, release): the body leans back on its prop, the right sole and the left palm shove
the wave out together, forward and to the left of the body from behind. 0.33: leg and palm sweep on to the left, over the
cone. 0.45: the foot stamps down in front and the weight follows, 0.6 it steps back. The left foot never moves.
Main keys = wand (FORWARD mount: wound to the left shoulder, thrown open to the right at the hit); variant staff (UPRIGHT
mount: its foot stays on one spot from 0.165 to 0.45). `run`: on the move the arms and the waist play it alone.
Arms by fireball/ramiona.py (30 draws), then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.35, "hit": 0.26, "release": 0.26, "run": True}
LA = (-0.34, -1.95, 0.0)
BASE = (1.5, -2.2, -0.35)


def planted(el, yaw):
    """The staff's foot stands on BASE."""
    e, y = math.radians(el), math.radians(yaw)
    d = (-math.cos(e) * math.sin(y), math.sin(e), -math.cos(e) * math.cos(y))
    return tuple(BASE[i] + 2.02 * d[i] for i in range(3)), el, yaw


W = [((0.75, 0.75, -1.0), 48, 45, (-1.25, 0.3, 0.6)), ((0.35, 0.95, -1.05), 38, 72, (-1.45, 0.25, 0.7)),
     ((1.35, 0.9, -1.0), 28, 15, (-1.5, 0.95, -0.5)), ((1.8, 0.95, -0.65), 16, -4, (-1.05, 1.75, -1.05)),
     ((1.95, 1.0, -0.4), 14, -14, (-1.65, 1.7, -0.7)), ((1.6, 0.4, -0.85), 14, -4, (-1.8, 0.95, -0.5)),
     ((1.0, 0.1, -0.85), 22, 0, (-1.25, 0.0, -0.1))]
S = [((1.45, 0.5, -0.35), 78, -45, (-1.25, 0.3, 0.6)), ((*planted(84, -20)[0],), 84, -20, (-1.45, 0.25, 0.7)),
     (*planted(82, 0), (-1.5, 0.95, -0.5)), (*planted(76, 5), (-1.05, 1.75, -1.05)),
     (*planted(74, 5), (-1.65, 1.7, -0.7)), (*planted(80, 0), (-1.8, 0.95, -0.5)),
     ((1.1, -0.05, -0.75), 82, 0, (-1.25, 0.0, -0.1))]
ARMS = {'W': {'r': [(43.6, 75.6, 48.8, 57.0, -38.2, -29.9), (35.8, 89.3, 59.4, 67.4, -56.0, -0.9), (41.0, 36.0, 37.3, 36.7, -54.3, 59.5), (19.3, 10.3, 45.6, 37.7, -60.0, 59.7), (-3.3, -36.9, 60.3, 66.3, -59.8, 59.7), (-10.8, -45.7, 27.7, 99.3, -54.9, 59.6), (-0.9, -5.4, -2.0, 64.1, -36.4, 21.8)], 'l': [(-25.5, 86.9, -46.3, 2.9), (-8.0, 89.3, -51.2, 12.0), (-26.8, 69.7, -40.2, 133.6), (62.3, -33.8, -41.2, 42.5), (85.5, -36.8, -47.9, 3.7), (25.1, 35.6, -15.5, 105.9), (-28.4, 32.8, -6.0, 68.4)]}, 'S': {'r': [(5.1, 41.1, 57.9, 67.5, -59.7, -59.8), (36.0, 33.5, 34.7, 0.5, -36.8, -29.4), (30.0, 16.9, 24.3, 1.5, -43.0, -20.5), (29.1, -22.0, 5.4, 4.0, -55.2, 7.3), (27.0, -61.0, 0.7, 3.6, -49.7, 23.9), (-2.3, -50.0, 18.1, 63.4, -59.0, -23.2), (14.4, -4.7, 8.3, 35.4, -53.0, -8.8)], 'l': [(-25.5, 86.9, -46.3, 2.9), (-8.0, 89.3, -51.2, 12.0), (-26.8, 69.7, -40.2, 133.6), (62.3, -33.8, -41.2, 42.5), (85.5, -36.8, -47.9, 3.7), (25.1, 35.6, -15.5, 105.9), (-28.4, 32.8, -6.0, 68.4)]}}


def put(arms, i):
    r, l = arms["r"][i], arms["l"][i]
    return {"rShoulder": list(r[:3]), "rElbow": [r[3], 0, 0], "rWrist": [r[4], 0, r[5]],
            "lShoulder": list(l[:3]), "lElbow": [l[3], 0, 0]}


def keys(w, arms):
    k = [
        (0.09, "the right foot draws back, the hips wind right", "out",
         [-8, -22, 4, -0.22], [-7, -16, 0], (0.6, -1.4, 1.05)),
        (0.165, "the sole scrapes the embers up beside the standing leg", "inOut",
         [-4, -6, 3, -0.26], [-6, -16, 0], (0.42, -1.9, 0.1)),
        (0.215, "the knee drives up", "in",
         [2, 4, 2, -0.16], [0, -14, 0], (0.1, -1.3, -1.0)),
        (0.26, "HIT, RELEASE: the sole and the left palm shove the wave out", "linear",
         [10, 12, 2, -0.06], [3, -10, 0], (-0.25, -0.75, -1.65)),
        (0.33, "the leg sweeps on to the left", "out",
         [12, 20, 1, -0.08], [5, 0, 0], (-0.7, -0.65, -1.5)),
        (0.45, "the foot stamps down in front, the weight follows", "in",
         [-7, 10, 0, -0.36], [-8, 8, 0], (0.25, -1.95, -0.95)),
        (0.6, "steps back", "inOut",
         [-2, 3, 0, -0.12], [-3, 3, 0], (0.34, -1.8, -0.3)),
    ]
    out = []
    for i, (t, n, e, ro, wa, ra) in enumerate(k):
        pose = {"root": ro, "waist": wa}
        sp = {"pose": pose, "arm": w[i][:3], "off": w[i][3], "rAnk": ra, "lAnk": LA}
        if arms:
            pose.update(put(arms, i))
            del sp["arm"], sp["off"]
        out.append((t, n, e, sp))
    return out


KEYS = keys(W, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": keys(S, ARMS.get("S"))}]
