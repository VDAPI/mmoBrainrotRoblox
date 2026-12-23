HEADER = """Flame Wave v1a (animacje.flameWave, R01): the fire scythe. 0.07-0.115: the right foot steps out wide, the weapon falls
out to the right, the left hand points into the cone. 0.155: loaded over the right knee, the left foot on its way. 0.19:
it plants, the hips turn first, 0.225 the head comes round the right side at hip height. 0.26 (hit, release): very low, the
head cuts across the middle of the cone, left of the body from behind, the left arm thrown out to the left. 0.30-0.37:
the cut runs on past the left edge of the cone, the weight over the left knee. 0.48 rises, 0.6 the left foot steps back.
Main keys = wand (FORWARD mount: the straight arm is the scythe's shaft); variant staff (UPRIGHT mount: the shaft level
in front of the hips). `run`: on the move the arms and the waist play it alone.
Arms by fireball/ramiona.py (80 draws and 36 candidates a key), then tools/anim/film/kin.py from v1a.spec.py; joints as
in Data/SkillMotions."""
META = {"recover": 0.35, "hit": 0.26, "release": 0.26, "run": True}
RF = (1.12, -1.95, 0.35)
LF = (-1.1, -1.95, -0.7)
# weapon: grip, elevation, yaw, the left hand
W = [((1.6, 0.05, 0.2), 8, -90, (-0.35, 0.65, -1.35)), ((1.65, -0.1, 0.5), -4, -118, (-0.15, 0.55, -1.4)),
     ((1.7, -0.25, 0.6), -12, -130, (-0.2, 0.6, -1.4)), ((1.85, -0.35, 0.0), -15, -82, (-0.9, 0.6, -1.25)),
     ((1.45, -0.45, -1.0), -15, -33, (-1.75, 0.5, -0.45)), ((0.05, -0.45, -1.75), -12, 24, (-1.9, 0.4, 0.45)),
     ((-0.55, -0.3, -1.6), -5, 58, (-1.95, 0.5, 0.6)), ((-0.7, 0.05, -1.35), 7, 80, (-1.9, 0.55, 0.65)),
     ((0.2, 0.3, -1.4), 30, 50, (-1.75, 0.3, 0.35)), ((0.85, 0.1, -0.95), 28, 10, (-1.3, -0.05, 0.05))]
S = [((1.1, -0.05, -0.95), 18, -72, (-0.55, 0.75, -1.35)), ((1.15, -0.15, -1.05), 8, -88, (-0.5, 0.8, -1.4)),
     ((1.2, -0.2, -1.1), 2, -98, (-0.5, 0.8, -1.4)), ((1.35, -0.25, -0.95), 2, -58, (-0.95, 0.65, -1.25)),
     ((1.25, -0.35, -1.0), -4, -14, (-1.75, 0.5, -0.45)), ((0.9, -0.45, -1.1), -8, 27, (-1.9, 0.4, 0.45)),
     ((0.65, -0.4, -1.25), -4, 57, (-1.95, 0.5, 0.6)), ((0.5, -0.1, -1.2), 6, 78, (-1.9, 0.55, 0.65)),
     ((0.85, 0.15, -1.0), 42, 55, (-1.75, 0.3, 0.35)), ((1.0, 0.0, -0.8), 72, 15, (-1.3, -0.05, 0.05))]
ARMS = {'W': {'r': [(11.8, -58.7, -9.6, 52.4, -55.0, -33.9), (16.5, -81.4, -23.1, 37.7, -58.1, -57.1), (13.6, -89.7, -29.0, 32.8, -59.3, -59.8), (54.7, -57.7, -12.9, 0.4, -60.0, -42.6), (64.6, -20.5, 3.6, 0.4, -58.6, -55.1), (77.1, -3.7, -7.5, 0.0, -60.0, -59.0), (80.5, 17.8, -7.7, 0.0, -59.9, 59.8), (75.8, 86.1, 53.9, 0.9, -59.7, 59.5), (25.2, 23.2, 6.1, 74.0, -57.4, 59.7), (9.6, 3.0, -5.3, 50.1, -26.2, 51.7)], 'l': [(-2.1, 10.1, 16.6, 99.8), (-10.2, 7.1, 2.4, 121.1), (-16.9, 21.4, -18.4, 139.7), (-8.2, 69.2, -45.5, 139.9), (-7.1, 90.0, -79.0, 111.6), (7.2, 87.6, -49.5, 103.5), (24.9, 69.9, -27.3, 103.3), (26.6, 49.7, -27.4, 103.9), (-14.9, 53.9, -24.0, 104.1), (-27.4, 39.9, -8.7, 66.0)]}, 'S': {'r': [(11.4, 81.1, 44.8, 29.8, 59.1, -59.8), (30.6, 86.0, 48.8, 22.3, 59.5, -59.9), (39.8, 84.5, 50.0, 21.6, 60.0, -60.0), (-29.3, 73.9, 75.7, 78.2, 59.4, -25.2), (-74.1, 36.9, 119.6, 95.4, 59.5, -21.7), (-68.9, -78.7, -101.6, 98.4, 59.8, -1.5), (-51.8, -76.3, -79.9, 96.5, 59.6, 15.3), (-48.3, -55.0, -84.2, 106.1, 57.2, 18.4), (-40.0, -65.6, -71.5, 98.1, 26.2, 45.6), (-0.9, -81.5, -36.7, 24.4, -24.1, 49.7)], 'l': [(-7.1, 16.8, 7.3, 111.5), (-14.9, 35.2, -4.8, 140.0), (2.1, 58.6, -31.5, 139.9), (-0.9, 77.7, -57.7, 139.9), (-7.1, 90.0, -79.0, 111.6), (7.2, 87.6, -49.5, 103.5), (24.9, 69.9, -27.3, 103.3), (26.6, 49.7, -27.4, 103.9), (-14.9, 53.9, -24.0, 104.1), (-27.4, 39.9, -8.7, 66.0)]}}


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
