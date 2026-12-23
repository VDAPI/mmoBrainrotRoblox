HEADER = """Static Shock v1a (animacje.staticShock, R01, reworked after R09): the spark off the fingers. 0.1-0.18: the weapon
forward, the left hand cocked behind the ear, the front foot up, the right foot planted far back, the body leaning away.
0.215: the hips and the falling foot go first. 0.26 (hit): the foot stamps, the whole body turns side on and falls towards
the target: one slanting line from the straight left hand through the trunk to the weapon trailing low behind (earthed).
Until 0.34 nothing moves: the shock holds. 0.4: it bites back, the hand is yanked off as if burnt and the body jolts up;
0.46 and 0.52: two weaker twitches, down and up. 0.63: settles.
Main keys = wand (FORWARD mount); variant staff (UPRIGHT mount). `run`: on the move the arms and the waist play it alone.
Arms: barki.py (fireball/ramiona.py with a wider shoulder range), then tools/anim/film/kin.py from v1a.spec.py; joints as in
Data/SkillMotions."""
META = {"recover": 0.25, "hit": 0.26, "run": True}
RA = (0.36, -1.95, 0.0); LA = (-0.34, -1.95, 0.0)
FRONT = (-0.75, -1.95, -1.3)
RB = (0.7, -1.95, 1.1)
# time, name, ease, root, waist, left hand, left wrist, right ankle, left ankle
BODY = [
    (0.06, "the left hand comes up past the chest, the right foot goes back", "linear",
     [2, 4, 0, -0.12], [2, 10, 0], (-1.25, 0.8, -0.4), -10, (0.45, -1.78, 0.45), LA),
    (0.10, "windup: the weapon forward, the left hand cocked behind the ear, the right foot far back", "out",
     [4, 8, -3, -0.28], [4, 20, 0], (-1.35, 1.55, 0.25), -20, (0.62, -1.86, 0.9), (-0.36, -1.75, -0.1)),
    (0.18, "charged: the body leans away, the hand draws further back", "inOut",
     [6, 8, -8, -0.4], [6, 28, -4], (-1.2, 1.75, 0.75), -35, RB, (-0.42, -1.6, -0.4)),
    (0.215, "the hips and the falling foot go first, the arms pass each other", "in",
     [0, -12, 4, -0.42], [0, -8, 3], (-1.6, 1.5, -0.7), -20, RB, (-0.58, -1.68, -0.85)),
    (0.26, "HIT: stamp, side on, one slanting line from the fingers to the weapon", "linear",
     [-4, -35, 15, -0.5], [-2, -35, 12], (-1.05, 1.05, -2.5), 0, RB, FRONT),
    (0.34, "the shock holds: nothing moves", "linear",
     [-4, -35.5, 15.5, -0.51], [-2, -35, 12.5], (-1.05, 1.03, -2.5), 0, RB, FRONT),
    (0.40, "it bites back: the hand yanked off, the body jolted up", "out",
     [6, -10, -4, -0.36], [9, -8, -3], (-1.3, 1.5, -0.35), -40, RB, (-0.5, -1.65, -0.75)),
    (0.46, "shaken off: down", "inOut",
     [-4, -10, -3, -0.38], [-8, -16, 0], (-1.5, 0.25, -0.75), 30, RB, (-0.42, -1.95, -0.4)),
    (0.52, "and up again, weaker", "inOut",
     [3, -5, 2, -0.2], [3, -8, 0], (-1.4, 0.9, -0.6), -25, (0.55, -1.8, 0.55), (-0.42, -1.95, -0.4)),
    (0.63, "settles", "inOut",
     [-1, -2, 0, -0.1], [-2, -4, 0], (-1.1, 0.0, -0.3), 0, RA, (-0.37, -1.85, -0.18)),
]
W = [((1.2, 0.25, -0.75), 40, 0), ((1.35, 0.6, -1.0), 50, -5), ((1.3, 0.75, -1.15), 50, -3), ((1.6, 0.4, 0.0), 20, -80), ((0.95, 0.2, 1.2), -25, -145), ((0.95, 0.2, 1.21), -25, -145),
     ((1.65, 0.7, 0.3), 50, -85), ((1.6, 0.3, 0.1), 35, -60), ((1.55, 0.45, -0.1), 48, -50), ((1.15, 0.0, -0.4), 28, -10)]
S = [((1.2, 0.15, -0.7), 84, 0), ((1.35, 0.35, -0.85), 80, -10), ((1.35, 0.4, -0.95), 72, -20), ((1.45, 0.35, 0.05), 40, -120), ((0.85, 0.35, 0.65), 0, 180), ((0.85, 0.35, 0.66), 0, 180),
     ((1.6, 0.4, 0.2), 55, -100), ((1.5, 0.1, 0.0), 64, -75), ((1.45, 0.2, -0.15), 74, -60), ((1.1, -0.05, -0.55), 82, 0)]
ARMS = {'W': {'r': [(-15.5, -31.1, 17.8, 74.1, -19.9, -45.2), (-4.4, -60.0, 28.5, 108.8, -52.8, -52.5), (9.9, -59.4, 36.1, 109.7, -60.0, -59.2), (10.4, -61.2, -1.3, 64.9, -59.5, -59.5), (14.1, -97.7, -15.0, 0.3, -59.9, -60.0), (13.0, -96.4, -14.2, 0.8, -60.0, -59.8), (-4.8, -64.1, 11.6, 118.8, -59.8, -59.5), (-10.7, -52.4, 10.7, 114.7, -56.5, -45.4), (-13.5, -47.5, 11.8, 94.6, -37.4, -30.1), (-8.9, -10.1, 8.3, 55.2, -15.2, -28.6)], 'l': [(-21.5, 10.2, -5.3, 115.3), (31.4, 29.4, -10.5, 123.0), (52.7, 45.7, -7.4, 104.3), (69.5, 80.9, 9.6, 112.0), (128.7, 46.3, -24.6, 33.8), (133.4, 40.6, -26.6, 32.8), (22.9, 62.4, 0.6, 135.5), (-14.2, 93.2, -0.4, 80.8), (-28.7, 55.4, -12.9, 138.5), (-31.7, 33.8, -1.7, 67.3)]}, 'S': {'r': [(-34.6, 24.7, 39.2, 70.9, -36.1, -39.6), (-46.8, -25.6, 90.9, 97.1, -11.2, -59.8), (-32.6, -55.1, 140.0, 114.8, 45.1, -54.1), (-44.5, 4.9, 72.0, 81.4, 59.8, -29.7), (-23.9, 26.0, 27.9, 82.6, 59.8, -14.0), (-20.1, 25.0, 24.4, 79.3, 59.9, -17.7), (-37.3, -13.8, 99.0, 96.1, 59.5, -56.7), (-33.0, 9.0, 76.1, 91.1, 10.8, -59.4), (-25.7, 30.5, 44.3, 53.6, -18.7, -59.7), (-1.1, 34.3, 23.2, 45.3, -49.0, -24.8)], 'l': [(-21.5, 10.2, -5.3, 115.3), (31.4, 29.4, -10.5, 123.0), (52.7, 45.7, -7.4, 104.3), (69.5, 80.9, 9.6, 112.0), (128.7, 46.3, -24.6, 33.8), (133.4, 40.6, -26.6, 32.8), (22.9, 62.4, 0.6, 135.5), (-14.2, 93.2, -0.4, 80.8), (-28.7, 55.4, -12.9, 138.5), (-31.7, 33.8, -1.7, 67.3)]}}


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
    return [key(i, t, n, e, w[i], ro, wa, off, wr, ra, la, arms) for i, (t, n, e, ro, wa, off, wr, ra, la) in enumerate(BODY)]


KEYS = keys(W, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": keys(S, ARMS.get("S"))}]
