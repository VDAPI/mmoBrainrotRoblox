import math
HEADER = """Flame Wave v1b (animacje.flameWave, R01): the ember kick. 0.09: the right foot swings back off the ground, the hips
wind right, the staff is lifted. 0.165: the staff is planted on the right, the sole scrapes the embers up beside the
standing leg. 0.215: the knee drives up. 0.26 (hit, release): the body leans back and right on its prop, the right
sole and the left palm shove the wave out together, forward and to the left of the body from behind. 0.33: leg and
palm sweep on to the left, over the cone. 0.45: the foot stamps down in front and the weight drops on it, 0.6 it steps
back. The left foot never moves. Main keys = wand (FORWARD mount: wound to the left shoulder, thrown open to the right
at the hit, tip low); variant staff (UPRIGHT mount: its foot stays on one spot from 0.165 to 0.45). `run`: on the move
the arms and the waist play it alone. Arms by ramiona2.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in
Data/SkillMotions."""
META = {"recover": 0.35, "hit": 0.26, "release": 0.26, "run": True}
LA = (-0.34, -1.95, 0.0)
BASE = (1.25, -2.12, -0.05)


def planted(el, yaw):
    """The staff's foot stands on BASE."""
    e, y = math.radians(el), math.radians(yaw)
    d = (-math.cos(e) * math.sin(y), math.sin(e), -math.cos(e) * math.cos(y))
    return tuple(BASE[i] + 2.02 * d[i] for i in range(3)), el, yaw


OUT = (-0.35, 0.35, -0.87)  # the left palm faces the cone
W = [((0.75, 0.75, -1.0), 48, 45, (-1.25, 0.3, 0.6)), ((0.45, 0.8, -1.05), 34, 66, (-1.45, 0.2, 0.6)),
     ((1.35, 0.65, -1.0), 14, 12, (-1.45, 0.6, -0.5)), ((1.95, 0.45, -0.5), -14, -34, (-1.2, 1.0, -1.1)),
     ((2.0, 0.45, -0.3), -14, -38, (-1.6, 1.05, -0.85)), ((1.65, 0.05, -0.75), -4, -14, (-1.7, 0.55, -0.6)),
     ((1.0, 0.05, -0.85), 18, 0, (-1.25, 0.0, -0.1))]
S = [((1.4, 0.4, -0.2), 80, -45, (-1.25, 0.3, 0.6)), (*planted(80, -50), (-1.45, 0.2, 0.6)),
     (*planted(77, -55), (-1.45, 0.6, -0.5)), (*planted(72, -60), (-1.2, 1.0, -1.1)),
     (*planted(72, -60), (-1.6, 1.05, -0.85)), (*planted(77, -48), (-1.7, 0.55, -0.6)),
     ((1.1, -0.05, -0.65), 82, -10, (-1.25, 0.0, -0.1))]
ARMS = {'W': {'r': [(39.7, 76.2, 45.2, 65.3, -44.7, -3.8), (30.0, 90.0, 64.3, 64.7, -59.3, -18.5), (29.0, 62.5, 72.4, 19.8, -60.0, -59.1), (9.6, 19.9, 67.5, 0.2, -59.9, -59.4), (-5.2, -18.1, 73.9, 16.8, -59.9, -59.8), (-3.2, -52.1, 51.9, 87.8, -59.9, -59.8), (8.0, -8.9, 8.0, 50.0, -34.6, -43.2)], 'l': [(-32.7, 77.7, -42.1, 2.6, 0, 0), (-3.9, 87.0, -44.6, 9.0, 0, 0), (-28.2, 83.0, 36.3, 101.8, -3, -20), (-6.4, 89.9, 70.6, 22.3, 0.2, -49.8), (17.7, 88.6, 67.8, 7.8, -1.0, -45.8), (9.9, 49.4, 38.5, 105.5, 0, 0), (-27.5, 43.4, -1.8, 69.0, 0, 0)]}, 'S': {'r': [(-5.2, 31.3, 60.4, 85.4, -60.0, -59.9), (-4.5, 34.5, 46.6, 47.1, -37.7, -47.2), (5.5, 14.3, 38.5, 29.6, -48.8, -42.1), (16.1, -4.4, 38.4, 7.4, -52.4, -35.9), (4.8, -29.6, 43.7, 14.1, -46.7, -40.0), (-12.9, -65.1, 40.5, 77.2, -59.4, -53.5), (-4.2, -11.4, 5.8, 59.8, -58.9, -6.8)], 'l': [(-32.7, 77.7, -42.1, 2.6, 0, 0), (-3.9, 87.0, -44.6, 9.0, 0, 0), (-28.2, 83.0, 36.3, 101.8, -3, -20), (-6.4, 89.9, 70.6, 22.3, 0.2, -49.8), (17.7, 88.6, 67.8, 7.8, -1.0, -45.8), (9.9, 49.4, 38.5, 105.5, 0, 0), (-27.5, 43.4, -1.8, 69.0, 0, 0)]}}


def put(arms, i):
    r, l = arms["r"][i], arms["l"][i]
    return {"rShoulder": list(r[:3]), "rElbow": [r[3], 0, 0], "rWrist": [r[4], 0, r[5]],
            "lShoulder": list(l[:3]), "lElbow": [l[3], 0, 0], "lWrist": [l[4], 0, l[5]]}


def keys(w, arms):
    k = [
        (0.09, "the right foot draws back, the hips wind right", "out",
         [-8, -22, 2, -0.24], [-7, -16, 0], (0.6, -1.4, 1.05)),
        (0.165, "the sole scrapes the embers up beside the standing leg", "inOut",
         [-4, -6, -1, -0.3], [-6, -16, -3], (0.42, -1.9, 0.1)),
        (0.215, "the knee drives up", "in",
         [1, 4, -2, -0.22], [0, -14, -4], (0.1, -1.3, -1.0)),
        (0.26, "HIT, RELEASE: the sole and the left palm shove the wave out", "linear",
         [8, 12, -2, -0.12], [3, -10, -5], (-0.25, -0.8, -1.65)),
        (0.33, "the leg sweeps on to the left", "out",
         [9, 19, -2, -0.14], [5, 0, -5], (-0.7, -0.75, -1.5)),
        (0.45, "the foot stamps down in front, the weight drops on it", "in",
         [-8, 10, -1, -0.56], [-10, 6, -2], (0.3, -1.95, -1.05)),
        (0.6, "steps back", "inOut",
         [-2, 3, 0, -0.14], [-3, 3, 0], (0.34, -1.8, -0.3)),
    ]
    out = []
    for i, (t, n, e, ro, wa, ra) in enumerate(k):
        pose = {"root": ro, "waist": wa}
        sp = {"pose": pose, "arm": w[i][:3], "off": w[i][3], "rAnk": ra, "lAnk": LA}
        if t in (0.215, 0.26, 0.33):
            sp["palm"] = OUT
        if arms:
            pose.update(put(arms, i))
            del sp["arm"], sp["off"]
            sp.pop("palm", None)
        out.append((t, n, e, sp))
    return out


KEYS = keys(W, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": keys(S, ARMS.get("S"))}]
