HEADER = """Flame Wave v1a (animacje.flameWave, R01): the fire scythe. 0.07-0.115: the right foot steps out wide, the weapon falls
out to the right, the left hand points into the cone. 0.155: loaded over the right knee, the left foot on its way.
0.19: it plants, the hips turn first, 0.225 the head comes round the right side at hip height. 0.26 (hit, release):
very low, the head cuts across the middle of the cone, left of the body from behind, the left arm thrown out to the
left. 0.30-0.37: the cut runs on past the left edge of the cone, still below the waist, the weight over the left knee.
0.48 rises, 0.6 the left foot steps back. Main keys = wand (FORWARD mount: the straight arm is the scythe's shaft);
variant staff (UPRIGHT mount: the shaft level in front of the hips). `run`: on the move the arms and the waist play it
alone. The staff is loaded behind the hips and comes round outside the right leg. Arms by ramiona2.py, then
tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.35, "hit": 0.26, "release": 0.26, "run": True}
RF = (1.12, -1.95, 0.35)
LF = (-1.1, -1.95, -0.7)
# weapon: grip, elevation, yaw, the left hand
W = [((1.6, 0.05, 0.2), 8, -90, (-0.35, 0.65, -1.35)), ((1.65, -0.1, 0.5), -4, -118, (-0.15, 0.55, -1.4)),
     ((1.7, -0.25, 0.6), -12, -130, (-0.2, 0.6, -1.4)), ((1.85, -0.35, 0.0), -15, -82, (-0.9, 0.6, -1.25)),
     ((1.45, -0.45, -1.0), -15, -33, (-1.75, 0.5, -0.45)), ((0.05, -0.45, -1.75), -12, 24, (-1.9, 0.4, 0.45)),
     ((-0.55, -0.4, -1.55), -9, 58, (-1.95, 0.5, 0.6)), ((-0.7, -0.3, -1.35), -8, 78, (-1.9, 0.55, 0.65)),
     ((0.1, 0.1, -1.45), 20, 52, (-1.75, 0.3, 0.35)), ((0.85, 0.1, -0.95), 28, 10, (-1.3, -0.05, 0.05))]
S = [((1.5, 0.05, 0.4), 40, -66, (-0.55, 0.75, -1.35)), ((1.4, -0.05, 0.75), 12, -90, (-0.5, 0.8, -1.4)),
     ((1.45, -0.1, 0.95), 4, -96, (-0.5, 0.8, -1.4)), ((1.65, -0.2, 0.45), 2, -70, (-0.95, 0.65, -1.25)),
     ((1.65, -0.3, -0.35), -3, -25, (-1.75, 0.5, -0.45)), ((0.95, -0.45, -1.1), -8, 27, (-1.9, 0.4, 0.45)),
     ((0.65, -0.45, -1.25), -6, 57, (-1.95, 0.5, 0.6)), ((0.5, -0.35, -1.2), -4, 76, (-1.9, 0.55, 0.65)),
     ((0.8, 0.05, -1.05), 34, 58, (-1.75, 0.3, 0.35)), ((1.05, 0.0, -0.8), 76, -10, (-1.3, -0.05, 0.05))]
ARMS = {'W': {'r': [(11.8, -58.7, -9.6, 52.4, -55.0, -33.9), (17.3, -81.7, -23.4, 37.7, -60.0, -54.3), (13.5, -89.7, -28.5, 32.6, -59.8, -59.1), (54.3, -58.0, -13.3, 0.8, -59.8, -42.3), (61.8, -16.1, 8.9, 3.8, -59.9, -59.8), (76.7, 14.9, 12.2, 0.2, -59.7, -59.8), (67.1, 73.8, 59.6, 0.3, -59.7, -59.1), (52.3, 86.9, 64.7, 0.2, -59.9, -42.6), (37.7, 30.1, 27.4, 44.7, -51.6, -48.1), (6.0, -3.5, 7.1, 55.7, -28.4, -41.9)], 'l': [(-1.6, 3.2, -0.1, 100.1, 0, 0), (-10.9, 5.5, -19.7, 121.1, 0, 0), (-14.2, 26.9, -41.0, 139.9, 0, 0), (-5.1, 70.8, -59.0, 139.7, 0, 0), (-6.3, 89.8, -76.5, 111.1, 0, 0), (5.7, 85.9, -55.6, 103.4, 0, 0), (24.2, 66.6, -36.8, 102.4, 0, 0), (26.3, 49.7, -28.3, 103.8, 0, 0), (-13.5, 54.8, -20.1, 103.4, 0, 0), (-28.0, 39.1, -9.0, 66.8, 0, 0)]}, 'S': {'r': [(-54.8, 63.3, 44.5, 51.6, 59.1, -46.7), (-82.9, 89.3, 29.6, 86.6, 59.9, -14.6), (-85.8, 89.0, 23.7, 91.0, 59.9, -18.3), (-83.9, 89.8, 24.1, 84.8, 60.0, -27.4), (-89.9, 85.8, 40.1, 83.8, 60.0, -35.4), (-89.9, 86.8, 64.1, 89.8, 60.0, -35.4), (-89.9, 73.8, 80.1, 88.8, 60.0, -45.4), (-89.9, 66.2, 92.5, 93.9, 59.9, -52.6), (-73.2, 57.4, 91.3, 83.9, 36.9, -55.7), (-33.2, 58.3, 44.5, 57.5, -8.3, -44.4)], 'l': [(-7.5, 15.6, 2.0, 111.6, 0, 0), (-14.9, 35.2, -4.8, 140.0, 0, 0), (1.2, 56.9, -24.8, 140.0, 0, 0), (-4.2, 74.9, -42.0, 139.9, 0, 0), (-6.3, 89.8, -76.5, 111.1, 0, 0), (5.7, 85.9, -55.6, 103.4, 0, 0), (24.2, 66.6, -36.8, 102.4, 0, 0), (26.3, 49.7, -28.3, 103.8, 0, 0), (-13.5, 54.8, -20.1, 103.4, 0, 0), (-28.0, 39.1, -9.0, 66.8, 0, 0)]}}


def put(arms, i):
    r, l = arms["r"][i], arms["l"][i]
    return {"rShoulder": list(r[:3]), "rElbow": [r[3], 0, 0], "rWrist": [r[4], 0, r[5]],
            "lShoulder": list(l[:3]), "lElbow": [l[3], 0, 0]}


def keys(w, arms):
    k = [
        (0.07, "the right foot in the air, the scythe falls to the right", "out",
         [0, -12, 0, -0.26], [-3, -20, 0], (0.95, -1.7, 0.3), (-0.4, -1.95, 0.0)),
        (0.115, "it lands wide", "in",
         [-3, -17, 0, -0.46], [-6, -27, 0], RF, (-0.42, -1.9, -0.05)),
        (0.155, "loaded over the right knee, the left foot on its way", "out",
         [-5, -20, 0, -0.55], [-9, -28, 0], RF, (-0.8, -1.7, -0.45)),
        (0.19, "the left foot plants, the hips turn first", "in",
         [-7, -8, 0, -0.6], [-12, -24, 0], RF, LF),
        (0.225, "the head comes round low", "linear",
         [-10, 2, 0, -0.7], [-14, -11, 0], RF, LF),
        (0.26, "HIT, RELEASE: the head cuts across the middle of the cone", "linear",
         [-11, 12, 3, -0.84], [-14, 8, 0], RF, LF),
        (0.30, "the cut runs on to the left edge", "linear",
         [-11, 17, 4, -0.82], [-12, 19, 0], RF, LF),
        (0.37, "the end of the arc, the weight over the left knee", "out",
         [-8, 19, 5, -0.74], [-8, 25, 0], RF, LF),
        (0.48, "rises, the head comes up in front", "inOut",
         [-5, 12, 3, -0.42], [-6, 15, 0], (0.95, -1.8, 0.3), LF),
        (0.6, "the left foot steps back", "inOut",
         [-2, 4, 1, -0.16], [-3, 5, 0], (0.55, -1.95, 0.1), (-0.6, -1.8, -0.3)),
    ]
    out = []
    for i, (t, n, e, ro, wa, ra, la) in enumerate(k):
        pose = {"root": ro, "waist": wa}
        sp = {"pose": pose, "arm": w[i][:3], "off": w[i][3], "rAnk": ra, "lAnk": la}
        if arms:
            pose.update(put(arms, i))
            del sp["arm"], sp["off"]
        out.append((t, n, e, sp))
    return out


KEYS = keys(W, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": keys(S, ARMS.get("S"))}]
