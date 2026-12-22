HEADER = """Fireball v1b (animacje.fireball, R01): the ball knocked out with the weapon's head. 0.10: the right foot draws back, the
left hand comes to the weapon. 0.20-0.29: the head sinks behind the right ankle and scoops up the fire, knees and chest
dragged down after the load. 0.335: the right foot stamps in and the hips turn first, the head still trails on the right.
0.38 (hit, release): the head swings up through the line and knocks the ball out, the hands together. 0.45: the swing runs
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
     ((1.2, -0.55, 0.05), -50, -110, (0.75, 0.1, -0.6)), ((1.25, -0.5, -0.12), -45, -98, (0.6, 0.18, -0.75)), ((1.3, -0.35, -0.4), -30, -75, (0.45, 0.25, -0.85)),
     ((0.2, 1.05, -1.05), 40, 5, -.25), ((0.35, 1.9, -1.1), 74, 30, (-1.3, 1.5, -0.95)),
     ((0.7, 0.8, -1.15), 45, 20, (-1.85, 1.0, -0.05)), ((0.8, 0.3, -1.05), 30, 5, (-1.5, 0.2, -0.3)),
     ((0.85, 0.1, -0.85), 25, 0, (-1.15, -0.05, -0.2))]
S = [((0.95, 0.3, -0.88), 38, -72, (0.15, 0.6, -0.9)), ((0.95, 0.45, -0.85), 2, -105, .25),
     ((0.95, 0.52, -0.82), -22, -120, .25), ((0.8, 0.5, -0.78), -20, -102, .25), ((0.6, 0.45, -1.05), -5, -85, .2),
     ((0.5, 0.42, -0.72), 50, 14, .4), ((0.55, 0.8, -0.95), 62, 60, (-1.3, 1.5, -0.95)),
     ((0.75, 0.35, -1.0), 62, 40, (-1.85, 1.0, -0.05)), ((0.85, 0.15, -0.95), 68, 25, (-1.5, 0.2, -0.3)),
     ((0.95, 0.05, -0.8), 76, 10, (-1.15, -0.05, -0.2))]
ARMS = {'W': {'r': [(48.4, -20.8, -32.5, 2.4, -40.5, 8.2), (25.9, -36.6, -32.6, 20.8, -59.9, -59.4), (4.2, -61.7, -47.5, 12.6, -55.9, -59.7), (6.1, -63.8, -46.6, 13.5, -56.2, -59.2), (19.0, -60.2, -42.8, 15.7, -58.3, -59.3), (70.1, -32.6, -66.9, 16.5, -57.5, -44.5), (88.4, -11.7, -5.7, 18.4, -58.0, -19.8), (28.9, -8.2, 16.9, 68.7, -60.0, -59.2), (1.9, -10.7, 5.7, 101.8, -60.0, -59.7), (2.3, -2.0, -1.3, 63.8, -35.8, -16.3)], 'l': [(11.5, -53.8, -19.9, 73.0), (-6.2, -56.3, -28.4, 115.2), (-6.5, -64.0, -47.8, 109.2), (-2.7, -56.8, -28.2, 110.5), (9.3, -64.7, -35.4, 93.7), (34.6, -80.3, -39.5, 58.6), (74.2, -48.2, -36.2, 3.1), (34.7, 31.7, -3.5, 91.5), (-30.0, 43.1, -8.3, 112.3), (-25.6, 28.0, -1.3, 63.5)]}, 'S': {'r': [(57.7, 58.1, 33.7, 0.3, -59.7, -59.9), (97.3, 75.2, 25.6, 0.6, -59.4, -59.4), (117.4, -13.9, -70.2, 0.8, 54.1, -59.8), (164.1, -64.7, -92.5, 50.2, 59.4, -15.0), (73.1, -4.6, -58.4, 15.7, -59.3, -59.8), (-39.8, 89.6, 82.2, 77.1, 59.8, -56.8), (-82.6, 66.1, 104.0, 75.8, 59.1, -22.1), (-53.8, 72.0, 71.3, 58.7, 59.9, -54.1), (-26.8, 34.0, 66.1, 98.3, -59.8, -59.8), (-1.9, 59.8, 39.2, 34.3, -40.1, -45.9)], 'l': [(9.0, -61.4, -31.1, 85.3), (49.1, -78.7, -41.6, 63.8), (30.5, -76.0, -54.8, 91.2), (39.3, -72.8, -30.2, 79.5), (23.9, -73.4, -47.9, 84.5), (64.6, -85.3, -24.5, 14.6), (75.3, -44.1, -32.6, 2.8), (34.7, 31.7, -3.5, 91.5), (-30.0, 43.1, -8.3, 112.3), (-25.6, 28.0, -1.3, 63.5)]}}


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
        (0.31, "the right foot passes", "in",
         [-10, -24, -6, -0.6], [-16, -31, 0], (0.68, -1.7, 0.0), LB),
        (0.335, "the right foot stamps in, the hips turn, the head still drags", "linear",
         [-7, -12, -4, -0.6], [-12, -26, 0], FRONT, LB),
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
