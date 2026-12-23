HEADER = """Fireball v1b (animacje.fireball, R01): the ball knocked out with the weapon's head. 0.10: the right foot draws back, the
left hand comes to the weapon. 0.20-0.29: the head sinks behind the right ankle and scoops up the fire, knees and chest
dragged down after the load. 0.32: the right foot stamps in and the hips turn first, the head still trails on the right, 0.35 it comes
round the right side.
0.38 (hit, release): the head swings up through the line to the left of the head and knocks the ball out, the hands together. 0.45: the swing runs
on over the left shoulder, the left hand lets go, the chest is thrown open. 0.55: the recoil tears the front foot off the
ground, 0.65 it lands behind and the knees take the weight, 0.75 rises.
Main keys = wand (FORWARD mount: an underhand swing, the left palm feeds the fire); variant staff (UPRIGHT mount: both
hands on the shaft from 0.20 to the hit). `run`: on the move the arms and the waist play it alone.
Arms by ramiona.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.31, "hit": 0.38, "release": 0.38, "run": True}
RA = (0.34, -1.95, 0.0); LA = (-0.34, -1.95, 0.0)
LB = (-0.5, -1.95, 0.25)
RBACK = (0.75, -1.95, 0.65)
FRONT = (0.6, -1.95, -0.65)
# weapon: grip, elevation, yaw, the left hand (distance along the weapon, or a point of its own)
W = [((0.95, 0.0, -0.8), 5, -25, (0.1, 0.4, -0.95)), ((1.2, -0.45, -0.1), -35, -75, (0.55, 0.3, -0.75)),
     ((1.2, -0.55, 0.05), -50, -110, (0.75, 0.1, -0.6)), ((1.25, -0.5, -0.12), -45, -98, (0.6, 0.18, -0.75)), ((1.3, -0.3, -0.45), -28, -72, (0.45, 0.3, -0.9)),
     ((1.05, 0.25, -1.0), 2, -30, (0.2, 0.65, -1.2)), ((0.0, 1.1, -1.35), 38, 28, -.25), ((0.35, 1.9, -1.1), 74, 30, (-1.3, 1.5, -0.95)),
     ((0.7, 0.8, -1.15), 45, 20, (-1.85, 1.0, -0.05)), ((0.8, 0.3, -1.05), 30, 5, (-1.5, 0.2, -0.3)),
     ((0.85, 0.1, -0.85), 25, 0, (-1.15, -0.05, -0.2))]
S = [((0.95, 0.3, -0.88), 38, -72, (0.15, 0.6, -0.9)), ((0.95, 0.45, -0.85), 2, -105, .25),
     ((0.95, 0.52, -0.82), -22, -120, .25), ((0.8, 0.5, -0.78), -20, -102, .25), ((0.65, 0.45, -1.0), -10, -84, .2),
     ((0.7, 0.45, -0.85), 45, -75, .3), ((0.85, 0.6, -0.6), 45, 32, .5), ((0.55, 0.8, -0.95), 62, 60, (-1.3, 1.5, -0.95)),
     ((0.75, 0.35, -1.0), 62, 40, (-1.85, 1.0, -0.05)), ((0.85, 0.15, -0.95), 68, 25, (-1.5, 0.2, -0.3)),
     ((0.95, 0.05, -0.8), 76, 10, (-1.15, -0.05, -0.2))]
# ramiona.py; the staff arms with 80 draws and 36 candidates a key instead of 30 and 14 (straighter path of the head)
ARMS = {'W': {'r': [(48.4, -20.8, -32.5, 2.4, -40.5, 8.2), (25.9, -36.6, -32.6, 20.8, -59.9, -59.4), (4.2, -61.7, -47.5, 12.6, -55.9, -59.7), (6.1, -63.8, -46.6, 13.5, -56.2, -59.2), (19.7, -58.9, -45.7, 18.3, -59.8, -59.3), (54.1, -41.6, -50.9, 8.5, -59.5, -59.5), (93.5, 2.4, -37.7, 6.5, -59.4, -10.1), (98.8, 9.5, 15.0, 1.6, -52.0, -17.0), (29.1, -4.3, -2.9, 67.8, -59.9, 59.4), (4.0, 6.4, -13.0, 100.6, -60.0, 59.7), (3.1, 0.8, -6.9, 61.8, -35.0, 18.6)], 'l': [(11.5, -53.8, -19.9, 73.0), (-6.2, -56.3, -28.4, 115.2), (-6.5, -64.0, -47.8, 109.2), (-2.7, -56.8, -28.2, 110.5), (8.6, -62.6, -40.5, 97.1), (28.1, -46.8, -29.8, 86.0), (32.9, -89.4, -50.6, 52.2), (73.2, -53.0, -40.8, 3.1), (35.6, 28.8, -9.0, 90.8), (-31.9, 40.4, -19.2, 113.3), (-26.7, 23.8, -3.0, 64.4)]}, 'S': {'r': [(58.1, 52.1, 28.7, 0.1, -59.2, -59.9), (84.3, -52.5, -101.9, 5.1, -60.0, -59.9), (139.9, -40.0, -87.9, 20.4, 59.8, -37.2), (63.3, -39.2, -98.7, 1.2, -59.5, -59.6), (46.2, 89.7, 54.6, 51.5, 59.3, -59.0), (-31.6, 79.9, 110.0, 64.4, 59.1, -14.1), (-57.8, 56.3, 118.6, 90.1, 59.6, -51.0), (-82.7, 52.4, 118.7, 76.4, 59.6, -20.6), (-54.1, 66.6, 76.9, 63.4, 59.6, -53.7), (-39.8, 39.2, 96.5, 92.4, 12.6, -59.9), (-31.9, 76.3, 49.3, 52.3, -7.3, -49.2)], 'l': [(12.3, -55.0, -20.1, 85.0), (38.1, -76.2, -44.6, 71.7), (36.3, -72.9, -40.9, 88.1), (28.5, -64.8, -34.3, 93.7), (33.0, -89.9, -54.0, 64.2), (75.0, -88.8, -34.2, 17.2), (77.0, -75.8, -14.8, 6.1), (76.3, -38.3, -26.4, 2.6), (35.7, 33.4, 0.6, 90.9), (-32.0, 43.1, -9.6, 114.2), (-29.1, 14.8, -5.7, 66.3)]}}


def put(arms, i):
    """The angles ramiona.py found for both arms at key i."""
    r, l = arms["r"][i], arms["l"][i]
    return {"rShoulder": list(r[:3]), "rElbow": [r[3], 0, 0], "rWrist": [r[4], 0, r[5]],
            "lShoulder": list(l[:3]), "lElbow": [l[3], 0, 0]}


def keys(w, arms):
    k = [
        (0.10, "both hands take the weapon, the right foot draws back", "out",
         [-3, -10, 0, -0.25], [-6, -14, 0], (0.55, -1.84, 0.35), (-0.45, -1.9, 0.15)),
        (0.20, "the head sinks behind the right ankle and scoops up the fire", "inOut",
         [-10, -26, -6, -0.52], [-16, -28, 0], RBACK, LB),
        (0.29, "deepest: the load hangs on the head", "out",
         [-12, -32, -7, -0.6], [-18, -34, 0], RBACK, LB),
        (0.30, "the right foot passes", "in",
         [-10, -24, -6, -0.6], [-16, -31, 0], (0.68, -1.7, 0.0), LB),
        (0.32, "the right foot stamps in, the hips turn, the head still drags", "linear",
         [-7, -12, -4, -0.6], [-12, -26, 0], FRONT, LB),
        (0.348, "the hips pull the head round the right side", "linear",
         [-4, -8, -1, -0.5], [-6, -20, 0], FRONT, LB),
        (0.38, "HIT, RELEASE: the head knocks the ball up and out", "linear",
         [1, -2, 2, -0.35], [1, -12, 0], FRONT, LB),
        (0.45, "the swing runs on over the left shoulder, the chest thrown open", "out",
         [12, 12, 4, -0.22], [15, 14, 0], FRONT, LB),
        (0.55, "the recoil tears the front foot off the ground", "inOut",
         [9, 10, 5, -0.44], [2, 10, 0], (0.52, -1.62, -0.4), LB),
        (0.65, "it lands behind, the weight sinks onto both legs", "in",
         [-3, 4, 1, -0.45], [-9, 5, 0], (0.45, -1.95, 0.0), LB),
        (0.75, "rises", "inOut",
         [-1, 1, 0, -0.14], [-4, 2, 0], (0.45, -1.95, 0.0), LB),
    ]
    out = []
    for i, (t, n, e, ro, wa, ra, la) in enumerate(k):
        pose = {"root": ro, "waist": wa}
        sp = {"pose": pose, "arm": w[i][:3], ("off" if isinstance(w[i][3], tuple) else "both"): w[i][3], "rAnk": ra, "lAnk": la}
        if arms:
            pose.update(put(arms, i))
            del sp["arm"]
            sp.pop("off", None)
            sp.pop("both", None)
        out.append((t, n, e, sp))
    return out


KEYS = keys(W, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": keys(S, ARMS.get("S"))}]
