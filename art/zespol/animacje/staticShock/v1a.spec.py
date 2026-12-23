HEADER = """Static Shock v1a (animacje.staticShock, R01): the spark off the fingers. 0.1-0.18: the weapon forward, the left hand cocked
behind the ear, the front foot up, the right foot already planted back. 0.215: the hips and the falling foot go first.
0.26 (hit): the foot stamps and the arms swap in two frames: the left arm shoots out straight at the target, the weapon
is thrown up and back to the right like a lightning rod, one slanting line through the body. Until 0.34 nothing moves:
the shock holds. 0.4: it bites back, the hand is yanked off as if burnt and the body jolts up; 0.46 and 0.52: two weaker
twitches, down and up. 0.63: settles.
Main keys = wand (FORWARD mount); variant staff (UPRIGHT mount). `run`: on the move the arms and the waist play it alone.
Arms: barki.py (fireball/ramiona.py with a wider shoulder range), then tools/anim/film/kin.py from v1a.spec.py; joints as in
Data/SkillMotions."""
META = {"recover": 0.25, "hit": 0.26, "run": True}
RA = (0.36, -1.95, 0.0); LA = (-0.34, -1.95, 0.0)
FRONT = (-0.45, -1.95, -0.85)
RB = (0.42, -1.95, 0.45)
# time, name, ease, root, waist, left hand, left wrist, right ankle, left ankle
BODY = [
    (0.06, "the left hand comes up past the chest, the right foot goes back", "linear",
     [2, 4, 0, -0.08], [2, 10, 0], (-1.25, 0.8, -0.4), -10, (0.4, -1.8, 0.25), LA),
    (0.10, "windup: the weapon forward, the left hand cocked behind the ear, the right foot steps back", "out",
     [4, 8, 0, -0.16], [4, 20, 0], (-1.35, 1.65, 0.25), -20, RB, (-0.36, -1.7, -0.1)),
    (0.18, "charged: the hand draws further back", "inOut",
     [6, 12, 2, -0.24], [6, 28, 0], (-1.4, 1.95, 0.75), -35, RB, (-0.38, -1.55, -0.3)),
    (0.215, "the hips and the falling foot go first, the arms pass each other", "in",
     [-3, -8, 0, -0.3], [0, -8, 0], (-1.6, 1.65, -0.55), -20, RB, (-0.42, -1.68, -0.62)),
    (0.26, "HIT: stamp, the arms swap, two fingers at the target", "linear",
     [-12, -15, 0, -0.42], [-6, -35, 0], (-0.85, 1.05, -2.2), 0, RB, FRONT),
    (0.34, "the shock holds: nothing moves", "linear",
     [-12.5, -15.5, 0, -0.43], [-6.5, -35, 0], (-0.85, 1.05, -2.23), 0, RB, FRONT),
    (0.40, "it bites back: the hand yanked off, the body jolted up", "out",
     [7, -6, 4, -0.08], [9, -8, 0], (-1.35, 1.7, -0.35), -40, RB, (-0.42, -1.65, -0.6)),
    (0.46, "shaken off: down", "inOut",
     [-4, -10, -4, -0.24], [-8, -16, 0], (-1.5, 0.35, -0.75), 30, RB, (-0.4, -1.95, -0.35)),
    (0.52, "and up again, weaker", "inOut",
     [3, -5, 2, -0.12], [3, -8, 0], (-1.4, 0.95, -0.6), -25, (0.39, -1.82, 0.22), (-0.4, -1.95, -0.35)),
    (0.63, "settles", "inOut",
     [-1, -2, 0, -0.08], [-2, -4, 0], (-1.1, 0.0, -0.3), 0, RA, (-0.37, -1.85, -0.18)),
]
W = [((1.2, 0.25, -0.75), 40, 0), ((1.35, 0.7, -1.0), 50, -5), ((1.3, 0.85, -1.15), 58, -3), ((1.75, 0.7, -0.05), 48, -72), ((1.4, 0.7, 1.2), 40, -140), ((1.4, 0.7, 1.22), 40, -141),
     ((1.65, 0.95, 0.1), 68, -80), ((1.6, 0.45, 0.1), 40, -60), ((1.6, 0.5, -0.1), 52, -55), ((1.15, 0.0, -0.4), 28, -10)]
S = [((1.2, 0.15, -0.7), 84, 0), ((1.35, 0.4, -0.85), 82, -10), ((1.3, 0.5, -0.95), 78, -5), ((1.6, 0.35, -0.1), 70, -95), ((1.5, 0.35, 0.75), 52, -162), ((1.5, 0.35, 0.77), 52, -163),
     ((1.5, 0.45, 0.1), 75, -90), ((1.5, 0.15, 0.0), 64, -75), ((1.45, 0.2, -0.15), 74, -60), ((1.1, -0.05, -0.55), 82, 0)]
ARMS = {'W': {'r': [(-12.2, -30.0, 17.1, 68.4, -18.0, -46.9), (0.5, -59.4, 28.1, 95.7, -46.1, -59.1), (8.9, -71.4, 30.1, 99.7, -53.0, -56.2), (9.3, -65.5, 5.7, 100.8, -59.7, -59.4), (20.9, -100.6, -5.5, 72.8, -59.5, -59.5), (27.8, -101.4, -5.8, 65.8, -60.0, -59.2), (7.1, -59.7, 11.3, 90.8, -40.8, -59.5), (-12.0, -54.3, 9.7, 116.9, -51.4, -50.1), (-7.5, -50.5, 9.8, 85.6, -31.4, -35.1), (-7.9, -10.1, 8.3, 52.2, -13.2, -29.6)], 'l': [(-22.1, 7.8, -13.2, 112.9), (34.4, 24.9, -12.0, 126.2), (85.7, 24.7, -7.4, 87.3), (55.3, 84.8, -14.8, 112.7), (56.7, 40.9, -48.4, 76.4), (52.3, 31.0, -66.4, 72.6), (32.7, 38.1, -28.9, 139.4), (-12.9, 94.7, 2.6, 75.9), (-31.4, 57.9, -27.8, 139.2), (-30.7, 33.8, -1.7, 65.3)]}, 'S': {'r': [(-35.6, 26.7, 39.2, 69.9, -33.1, -39.6), (-45.8, -8.6, 69.9, 78.1, -11.2, -55.8), (-52.8, -32.6, 90.1, 85.7, 5.9, -59.1), (-33.3, -4.9, 78.7, 86.9, 22.9, -59.4), (-32.0, -8.0, 79.3, 75.6, 59.3, -28.8), (-28.3, -13.4, 77.8, 79.4, 59.8, -34.1), (-46.8, 18.2, 58.5, 70.7, 10.5, -59.3), (-13.2, 4.6, 45.5, 82.0, -59.7, -60.0), (-11.6, 14.5, 35.1, 51.5, -54.9, -52.0), (11.0, 22.2, 15.6, 31.5, -48.3, -15.8)], 'l': [(-22.1, 7.8, -13.2, 112.9), (34.4, 24.9, -12.0, 126.2), (85.7, 24.7, -7.4, 87.3), (55.3, 84.8, -14.8, 112.7), (56.7, 40.9, -48.4, 76.4), (52.3, 31.0, -66.4, 72.6), (32.7, 38.1, -28.9, 139.4), (-12.9, 94.7, 2.6, 75.9), (-31.4, 57.9, -27.8, 139.2), (-30.7, 33.8, -1.7, 65.3)]}}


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
