HEADER = """Static Shock v1b (animacje.staticShock, R01, reworked after R09): the fencer's touch. 0.05-0.145: the left foot steps
straight back behind the right one, the body turns side on and sits on it like a spring, the left arm rises behind. 0.2: the
front foot flies, the weapon goes before the body. 0.26 (hit): a one-handed lunge in full profile to the player's camera:
the weapon level at the target, the left arm high behind the head, the feet far apart on one line. Until 0.34 nothing
moves: the target is paralysed. 0.41: the mage springs off it, the weapon flies up, the front foot hops back; 0.49: lands
in guard with a short shiver. 0.62: settles, the left foot closes.
Main keys = wand (FORWARD mount: an arm's-length foil); variant staff (UPRIGHT mount: level at the hip).
`run`: on the move the arms and the waist play it alone.
Arms: barki.py (fireball/ramiona.py with a wider shoulder range: y to 170, so the staff arm keeps one way round between the
keys), then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.26, "hit": 0.26, "run": True}
RA = (0.34, -1.95, 0.0)
LB = (0.05, -1.95, 1.15)
FRONT = (0.0, -1.95, -1.45)
# time, name, ease, root, waist, left hand, left wrist, right ankle, left ankle
BODY = [
    (0.05, "the left foot goes back, the hands come up", "linear",
     [1, 8, 0, -0.12], [1, 6, 0], (-1.2, 0.35, -0.2), 0, RA, (-0.3, -1.78, 0.45)),
    (0.095, "en garde, side on, the weapon tips forward", "linear",
     [2, 16, 1, -0.3], [2, 14, 0], (-1.5, 0.9, 0.35), -10, RA, (-0.1, -1.85, 0.95)),
    (0.145, "on the back foot, sprung, the left arm rises behind", "out",
     [2, 22, 5, -0.42], [3, 18, 2], (-1.25, 1.45, 1.05), -20, (0.33, -1.88, -0.15), LB),
    (0.20, "the front foot flies, the arm goes first", "in",
     [0, 34, 0, -0.42], [0, 27, 0], (-0.45, 2.0, 1.4), -30, (0.15, -1.65, -0.9), LB),
    (0.26, "HIT: the lunge, side on, a one-handed touch, the left arm high behind", "linear",
     [-1, 47, -8, -0.52], [0, 34, -3], (0.55, 2.25, 1.35), -30, FRONT, LB),
    (0.34, "the touch holds", "linear",
     [-1, 47.5, -8.5, -0.53], [0, 34.5, -3], (0.55, 2.25, 1.36), -30, FRONT, LB),
    (0.41, "sprung off the target: the weapon flies up, the front foot hops back", "out",
     [3, 30, 6, -0.38], [6, 20, 3], (-0.7, 1.8, 1.25), -20, (0.2, -1.65, -0.7), LB),
    (0.49, "lands back in guard, a short shiver", "inOut",
     [-3, 18, 0, -0.42], [-5, 12, 0], (-1.4, 0.8, 0.3), 0, RA, LB),
    (0.555, "the weapon rights itself, the left foot comes in", "linear",
     [-1, 9, 0, -0.24], [-2, 6, 0], (-1.3, 0.3, -0.1), 0, RA, (-0.15, -1.8, 0.7)),
    (0.62, "settles, the left foot closes", "out",
     [-1, 3, 0, -0.1], [-2, 2, 0], (-1.1, 0.0, -0.2), 0, RA, (-0.32, -1.82, 0.25)),
]
W = [((1.1, 0.2, -0.65), 38, -3), ((1.05, 0.45, -0.95), 42, -3), ((0.95, 0.3, -0.95), 32, 0), ((0.35, 0.4, -1.6), 18, 2), ((-0.25, 0.35, -2.1), 6, 4), ((-0.26, 0.35, -2.11), 6, 4),
     ((0.45, 0.95, -1.5), 62, -5), ((0.9, 0.4, -1.0), 42, -3), ((1.1, 0.2, -0.65), 36, -2), ((1.1, 0.0, -0.45), 28, 0)]
S = [((1.2, 0.15, -0.55), 82, 0), ((1.25, 0.3, -0.5), 55, 0), ((1.3, 0.25, -0.2), 22, 2), ((1.05, 0.2, -0.9), 6, 5), ((0.95, 0.05, -1.25), -4, 13), ((0.94, 0.05, -1.26), -4, 13),
     ((1.1, 0.5, -0.9), 38, 3), ((1.2, 0.3, -0.7), 66, 0), ((1.18, 0.15, -0.6), 78, 0), ((1.1, -0.05, -0.5), 84, 0)]
ARMS = {'W': {'r': [(-24.2, -14.6, -1.9, 76.6, -16.5, 54.6), (-28.6, -32.2, -0.6, 111.4, -45.1, 59.5), (-30.8, -44.6, 2.6, 99.2, -43.7, 59.7), (9.8, -55.3, -17.1, 73.0, -59.9, 59.6), (63.6, -121.3, -55.3, 4.0, -59.8, -59.5), (62.8, -121.6, -54.7, 5.5, -60.0, -59.9), (21.7, -41.9, -16.7, 89.4, -59.1, 59.1), (-31.7, -22.6, -9.5, 128.9, -47.6, 59.9), (-35.0, -14.0, -2.9, 96.6, -22.9, 58.1), (-21.0, -5.2, 0.3, 60.8, -9.0, 33.4)], 'l': [(-35.5, 12.2, -6.3, 96.3), (-16.5, 44.5, -18.6, 131.9), (62.7, 69.7, -35.4, 123.3), (106.4, 63.4, -38.2, 84.5), (137.7, 61.3, -37.6, 37.8), (150.4, 39.6, -41.6, 37.8), (110.9, 55.3, -10.6, 103.2), (-26.2, 60.9, -29.7, 139.8), (-42.4, 23.9, -15.8, 107.2), (-27.3, 4.5, -5.6, 63.9)]}, 'S': {'r': [(-65.3, 87.8, 22.2, 75.0, -3.1, -17.8), (-99.9, 94.2, -14.1, 105.7, 9.7, -38.8), (-62.6, 129.3, -61.6, 78.6, 26.4, -47.0), (-51.0, 169.0, -66.6, 87.0, 60.0, -9.7), (-35.7, 168.9, -80.8, 89.0, 59.8, -6.9), (-37.7, 169.4, -86.6, 90.4, 59.9, -11.6), (-79.8, 161.1, -70.2, 77.8, 59.1, -30.3), (-99.9, 94.9, -7.7, 108.0, 2.7, -14.8), (-92.0, 119.0, 11.1, 100.6, -0.9, -3.9), (-50.5, 106.7, 21.3, 56.1, -1.8, -15.4)], 'l': [(-35.5, 12.2, -6.3, 96.3), (-16.5, 44.5, -18.6, 131.9), (62.7, 69.7, -35.4, 123.3), (106.4, 63.4, -38.2, 84.5), (137.7, 61.3, -37.6, 37.8), (150.4, 39.6, -41.6, 37.8), (110.9, 55.3, -10.6, 103.2), (-26.2, 60.9, -29.7, 139.8), (-42.4, 23.9, -15.8, 107.2), (-27.3, 4.5, -5.6, 63.9)]}}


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
