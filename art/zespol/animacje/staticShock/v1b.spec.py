HEADER = """Static Shock v1b (animacje.staticShock, R01): the fencer's touch. 0.05-0.145: the left foot steps back and wide, the body
sits on it like a spring, the weapon is drawn back in guard. 0.2: the front foot flies, the weapon goes before the body.
0.26 (hit): a low one-handed lunge, side on, the weapon touches straight at the target on the left of the body, the left
arm flung back. Until 0.34 nothing moves: the target is paralysed. 0.41: the mage springs off it, the weapon flies up,
the front foot hops back; 0.49: lands in guard with a short shiver. 0.62: settles, the left foot closes.
Main keys = wand (FORWARD mount: an arm's-length foil); variant staff (UPRIGHT mount: couched under the raised elbow).
`run`: on the move the arms and the waist play it alone.
Arms: barki.py (fireball/ramiona.py with a wider shoulder range: y to 170, so the staff arm keeps one way round between the
keys), then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.26, "hit": 0.26, "run": True}
RA = (0.34, -1.95, 0.0)
LB = (-0.72, -1.95, 0.6)
FRONT = (0.85, -1.95, -0.95)
# time, name, ease, root, waist, left hand, left wrist, right ankle, left ankle
BODY = [
    (0.05, "the left foot steps back, the hands come up", "linear",
     [1, -2, 0, -0.08], [1, -5, 0], (-1.15, 0.3, -0.45), 0, RA, (-0.5, -1.78, 0.25)),
    (0.095, "en garde, the weapon tips forward", "linear",
     [2, -4, 0, -0.2], [2, -11, 0], (-1.35, 1.1, -0.45), -10, RA, (-0.68, -1.86, 0.5)),
    (0.145, "on the back foot, sprung, the left arm rises", "out",
     [3, -5, 0, -0.32], [4, -14, 0], (-1.5, 1.5, 0.0), -20, (0.36, -1.9, -0.05), LB),
    (0.20, "the front foot flies, the arm goes first", "in",
     [-1, 6, 0, -0.36], [-2, 12, 0], (-1.7, 1.3, 0.45), -30, (0.62, -1.65, -0.6), LB),
    (0.26, "HIT: the lunge, a one-handed touch, side on", "linear",
     [-8, 17, 0, -0.55], [-6, 33, 0], (-1.9, 1.0, 0.75), -30, FRONT, LB),
    (0.34, "the touch holds", "linear",
     [-8.5, 17.5, 0, -0.57], [-6.5, 33.5, 0], (-1.9, 1.0, 0.78), -30, FRONT, LB),
    (0.41, "sprung off the target: the weapon flies up, the front foot hops back", "out",
     [6, 6, 0, -0.18], [8, 14, 0], (-1.75, 1.5, 0.3), -20, (0.6, -1.65, -0.45), LB),
    (0.49, "lands back in guard, a short shiver", "inOut",
     [-3, 3, 0, -0.32], [-5, 4, 0], (-1.4, 0.7, -0.5), 0, RA, LB),
    (0.555, "the weapon rights itself", "linear",
     [-1, 2, 0, -0.18], [-2, 2, 0], (-1.25, 0.3, -0.4), 0, RA, (-0.62, -1.84, 0.46)),
    (0.62, "settles, the left foot closes", "out",
     [-1, 1, 0, -0.1], [-2, 1, 0], (-1.1, 0.0, -0.2), 0, RA, (-0.5, -1.8, 0.3)),
]
W = [((1.1, 0.2, -0.65), 38, -3), ((1.17, 0.65, -0.8), 54, -10), ((1.2, 0.75, -0.6), 52, -12), ((0.8, 0.55, -1.4), 34, 0), ((0.15, 0.3, -2.1), 22, 4), ((0.13, 0.3, -2.12), 21, 4),
     ((1.0, 1.0, -1.1), 62, -10), ((1.2, 0.5, -0.8), 45, -5), ((1.15, 0.2, -0.65), 36, -2), ((1.1, 0.0, -0.45), 28, 0)]
S = [((1.2, 0.15, -0.55), 82, 0), ((1.28, 0.5, -0.35), 63, 2), ((1.32, 0.68, 0.05), 45, 5), ((1.2, 0.85, -0.6), 28, 3), ((0.98, 0.65, -1.2), 20, 8), ((0.96, 0.65, -1.22), 19, 8),
     ((1.28, 0.9, -0.3), 47, 2), ((1.2, 0.45, -0.65), 68, 0), ((1.18, 0.15, -0.6), 78, 0), ((1.1, -0.05, -0.5), 84, 0)]
ARMS = {'W': {'r': [(3.1, -0.4, 6.9, 54.9, -22.1, -23.6), (22.0, 1.0, 5.1, 74.1, -45.5, -25.4), (27.6, 1.1, 13.4, 77.8, -59.3, -59.8), (34.6, -19.5, 3.7, 63.4, -59.2, -60.0), (63.6, -58.7, -17.5, 31.6, -59.7, -59.9), (61.8, -64.6, -23.7, 33.5, -60.0, -59.9), (17.2, -29.1, 7.6, 89.8, -57.8, -56.5), (-18.7, -37.4, 14.7, 124.7, -50.5, -38.4), (-19.7, -19.7, 12.3, 87.5, -27.9, -30.8), (-19.4, -11.1, 9.8, 63.6, -12.0, -24.1)], 'l': [(-40.2, 31.6, -4.3, 92.8), (-21.3, 74.1, -16.1, 139.5), (37.9, 120.6, -11.4, 132.5), (30.7, 84.2, -14.3, 121.6), (50.8, 44.5, -14.4, 83.4), (50.9, 46.3, -13.3, 83.8), (35.5, 41.3, -17.5, 103.7), (-25.8, 35.2, -21.3, 130.1), (-36.3, 19.8, -11.8, 100.0), (-29.8, 13.1, -4.4, 65.0)]}, 'S': {'r': [(-3.3, -69.5, -34.7, 39.8, -38.5, 44.4), (-35.0, -62.1, -80.2, 83.9, 47.7, 57.2), (-27.5, -48.0, -92.6, 115.0, 59.6, 39.6), (-16.4, -73.5, -114.3, 135.4, 59.8, 16.0), (-9.1, -118.2, -113.4, 127.6, 59.1, 11.4), (-4.0, -122.9, -103.6, 127.3, 59.9, 19.6), (-21.8, -77.4, -97.0, 132.5, 58.9, 34.5), (-36.0, -56.3, -108.6, 117.1, 19.2, 51.6), (-50.0, -108.8, -53.8, 72.2, 1.1, 35.3), (-6.1, -72.2, -24.0, 37.5, -32.0, 27.0)], 'l': [(-40.2, 31.6, -4.3, 92.8), (-21.3, 74.1, -16.1, 139.5), (37.9, 120.6, -11.4, 132.5), (30.7, 84.2, -14.3, 121.6), (50.8, 44.5, -14.4, 83.4), (50.9, 46.3, -13.3, 83.8), (35.5, 41.3, -17.5, 103.7), (-25.8, 35.2, -21.3, 130.1), (-36.3, 19.8, -11.8, 100.0), (-29.8, 13.1, -4.4, 65.0)]}}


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
