HEADER = """Fireball v1a (animacje.fireball, R01): the smith's heave. 0.10: the ball kindles over the left palm. 0.20-0.28: it grows
heavy, the hand sinks behind the left hip and drags the shoulders, the knees and the head down after it, the weapon holds
the other side. 0.33: the left foot stamps in and the hips turn first, the hand still low. 0.38 (hit, release): the left
arm heaves it up and out from below, the weapon thrown out to the right as a counterweight. 0.43: the arm runs on
after the ball, up and forward, the back heel comes up, and at once falls down in front (0.51). 0.59: spent, the weight falls through onto the front knee and the back foot catches it.
0.72: rises, the front foot steps back.
Main keys = wand (FORWARD mount); variant staff (UPRIGHT mount: a pole on the right side). `run`: on the move the arms
and the waist play it alone.
Arms by ramiona.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.33, "hit": 0.38, "release": 0.38, "run": True}
RA = (0.34, -1.95, 0.0); LA = (-0.34, -1.95, 0.0)
RB = (0.5, -1.95, 0.35)
LBACK = (-0.6, -1.88, 0.72)
FRONT = (-0.5, -1.95, -0.6)
# weapon: grip, elevation, yaw
W = [((1.2, 0.1, -0.5), 20, 0), ((1.25, 0.1, -0.52), 16, -4), ((1.3, 0.1, -0.55), 12, -8), ((1.3, 0.1, -0.5), 8, -10), ((1.4, 0.12, -0.4), 5, -18), ((1.45, 0.15, -0.2), 0, -35),
     ((1.75, 0.35, 0.35), -10, -75), ((1.72, 0.45, 0.42), -5, -78), ((1.6, 0.2, 0.2), 0, -62), ((1.5, 0.0, 0.0), 0, -45), ((1.1, -0.05, -0.4), 10, -10)]
S = [((1.2, 0.05, -0.6), 86, 0), ((1.25, 0.02, -0.62), 85, 0), ((1.3, 0.0, -0.65), 84, 0), ((1.2, 0.05, -0.65), 82, 0), ((1.3, 0.02, -0.55), 79, -20), ((1.4, 0.0, -0.45), 74, -45),
     ((1.5, 0.15, 0.05), 62, -60), ((1.48, 0.2, 0.12), 60, -63), ((1.44, 0.1, -0.1), 63, -52), ((1.4, 0.0, -0.3), 68, -40), ((1.1, -0.05, -0.6), 82, 0)]
ARMS = {'W': {'r': [(-36.8, -20.1, 4.0, 82.7, -19.0, 60.0), (-38.3, -51.9, 15.0, 77.8, -14.5, 59.4), (-24.0, -86.1, 33.3, 54.5, -6.0, 37.5), (-3.6, -88.7, 40.0, 3.6, 13.6, 21.2), (-22.3, -88.9, 36.8, 52.6, -12.5, 59.4), (-31.0, -78.4, 31.8, 84.9, -43.4, 59.6), (56.8, -29.9, 10.2, 0.1, -59.6, 59.7), (60.5, -40.9, -18.9, 0.6, -59.5, 60.0), (3.7, -27.7, 1.1, 76.4, -60.0, 59.4), (-24.9, -40.0, 7.0, 102.1, -51.3, 59.0), (-16.3, -2.8, -3.7, 72.6, -35.1, 33.1)], 'l': [(36.5, -20.8, -0.2, 55.3), (13.4, -8.8, 9.5, 64.4), (0.0, -1.5, -1.6, 57.8), (-16.5, 24.9, -5.6, 98.5), (-16.2, 24.0, -3.7, 77.8), (-15.9, 2.2, -11.8, 62.0), (117.5, 22.1, -26.1, 44.1), (127.4, 73.5, -8.7, 18.5), (64.9, 41.1, -30.3, 67.0), (-15.6, 16.8, -31.4, 117.5), (-32.1, -5.4, -11.4, 74.5)]}, 'S': {'r': [(-35.5, -13.4, 30.7, 89.6, -46.6, -24.5), (-37.2, -48.7, 38.4, 83.4, -34.0, -35.9), (-39.3, -57.3, 49.1, 53.8, 9.8, -46.9), (-52.6, -27.7, 29.0, 18.6, 56.6, -27.8), (-64.3, -56.9, 65.8, 67.6, 27.5, -32.6), (-59.9, -48.5, 84.2, 91.2, 13.5, -38.3), (-59.6, 21.1, 107.0, 83.8, 39.1, -30.1), (-40.8, 69.0, 74.3, 50.7, 57.9, -51.1), (-32.8, 23.0, 86.7, 93.0, 14.9, -57.3), (-24.7, -24.9, 58.9, 114.5, -43.9, -59.9), (-27.3, 55.0, 43.5, 65.9, -30.1, -34.4)], 'l': [(36.5, -20.8, -0.2, 55.3), (13.4, -8.8, 9.5, 64.4), (0.0, -1.5, -1.6, 57.8), (-16.5, 24.9, -5.6, 98.5), (-16.2, 24.0, -3.7, 77.8), (-15.9, 2.2, -11.8, 62.0), (117.5, 22.1, -26.1, 44.1), (127.4, 73.5, -8.7, 18.5), (64.9, 41.1, -30.3, 67.0), (-15.6, 16.8, -31.4, 117.5), (-32.1, -5.4, -11.4, 74.5)]}}


def put(arms, i):
    """The angles ramiona.py found for both arms at key i."""
    r, l = arms["r"][i], arms["l"][i]
    return {"rShoulder": list(r[:3]), "rElbow": [r[3], 0, 0], "rWrist": [r[4], 0, r[5]],
            "lShoulder": list(l[:3]), "lElbow": [l[3], 0, 0]}


def key(i, t, name, ease, arm, root, waist, off, wrist, rank, lank, arms):
    pose = {"root": root, "waist": waist, "lWrist": [wrist, 0, 0]}
    sp = {"pose": pose, "arm": arm, "off": off, "rAnk": rank, "lAnk": lank}
    if arms:
        pose.update(put(arms, i))
        del sp["arm"], sp["off"]
    return (t, name, ease, sp)


def keys(w, arms):
    k = [
        (0.10, "the ball kindles over the left palm", "out",
         [-3, 8, 0, -0.2], [-4, 8, 0], (-0.85, 0.75, -1.05), 40, (0.44, -1.88, 0.22), LA),
        (0.145, "the left foot goes back under the weight", "in",
         [-4, 15, 3, -0.33], [-6, 15, 0], (-1.15, 0.25, -0.6), 40, RB, (-0.48, -1.72, 0.35)),
        (0.20, "it grows heavy: the hand sinks past the thigh, the body sags and winds after it", "out",
         [-6, 24, 7, -0.5], [-8, 24, 0], (-1.3, -0.35, 0.15), 40, RB, LBACK),
        (0.28, "deepest: the whole weight hangs behind the left hip", "out",
         [-8, 32, 9, -0.62], [-10, 32, 0], (-1.35, -0.15, 0.85), 30, RB, LBACK),
        (0.305, "the left foot passes", "in",
         [-8, 20, 6, -0.6], [-8, 25, 0], (-1.4, -0.35, 0.45), 30, RB, (-0.55, -1.72, 0.0)),
        (0.33, "the left foot stamps in, the hips turn, the hand still drags low", "linear",
         [-6, 6, 3, -0.55], [-6, 16, 0], (-1.3, -0.4, -0.1), 30, RB, FRONT),
        (0.38, "HIT, RELEASE: heaved up and out, one line from the back foot to the hand", "linear",
         [-13, -14, -3, -0.34], [3, -20, 0], (-1.0, 2.0, -1.75), 0, RB, FRONT),
        (0.43, "the arm runs on after the ball, up and forward, the back heel up", "out",
         [-12, -21, -4, -0.26], [6, -30, 0], (-1.05, 2.2, -1.95), -10, (0.5, -1.82, 0.38), FRONT),
        (0.51, "and falls straight on with its weight, down in front", "linear",
         [-14, -15, -1, -0.42], [-7, -20, 0], (-1.15, 1.0, -2.1), 0, (0.49, -1.77, 0.26), FRONT),
        (0.59, "spent: the weight falls through onto the front knee, the back foot catches it", "out",
         [-15, -8, 3, -0.58], [-18, -8, 0], (-0.95, -0.1, -1.35), 10, (0.48, -1.72, 0.12), FRONT),
        (0.72, "rises, the front foot steps back", "inOut",
         [-5, -2, 0, -0.18], [-6, -3, 0], (-1.05, -0.05, -0.45), 0, (0.42, -1.95, 0.0), (-0.4, -1.8, -0.3)),
    ]
    return [key(i, t, n, e, w[i], ro, wa, off, wr, ra, la, arms) for i, (t, n, e, ro, wa, off, wr, ra, la) in enumerate(k)]


KEYS = keys(W, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": keys(S, ARMS.get("S"))}]
