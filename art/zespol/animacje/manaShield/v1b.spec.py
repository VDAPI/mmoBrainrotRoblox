import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zaslona  # noqa: E402

HEADER = """Mana Shield v1b (animacje.manaShield, R01): the thought. 0.15: breathes in, the chest and both arms wide open. 0.21: the hands
sweep in, the feet close. 0.28 (hit): turned aside, the brow bowed to the head of the upright weapon: the mana flows
out of the mind. The staff is in both hands, one above the other; with the wand the left palm lies at the temple, the elbow out. Until 0.42 sinks a little deeper. 0.56: the head comes up. 0.67-0.78: lets go, stands.
Main keys = wand (FORWARD mount: upright before the brow); variant staff (UPRIGHT mount: almost on the ground, leaning away).
`run`: on the move the arms and the waist play it alone.
Arms by zaslona.py (tempest/nawalnica.py), then tools/anim/film/kin.py from the spec; joints as in Data/SkillMotions."""
META = {"recover": 0.28, "hit": 0.28, "smooth": True, "run": True}
air = lambda x, y, z, o=10: dict(air=(x, y, z), out=o)
R0, L0 = air(0.36, -1.948, 0.0, 6), air(-0.36, -1.948, 0.0, 6)
RT, LT = air(0.17, -1.92, -0.08, -14), air(-0.2, -1.92, 0.08, 26)
ROWS = [
    (0.06, "softens", None, [0, -3, 0, -0.03], [2, -3, 0], (4, 0), dict(at=(0.36, 0.0), out=6), air(-0.42, -1.84, 0.0)),
    (0.15, "breathes in: the chest and both arms wide open, the face up", None, [3, -8, 0, -0.02], [14, -8, 0], (18, 0), R0, air(-0.5, -1.93, 0.02, 12)),
    (0.21, "the hands sweep in, the feet close", None, [-1, 6, 0, -0.02], [2, 2, 0], (-4, 14), air(0.27, -1.76, -0.04, -4), air(-0.35, -1.8, 0.05, 18)),
    (0.28, "HIT: the weapon upright (staff: both hands on it, wand: the left palm at the temple), the brow bowed to its head, the feet closed", None, [-8, 22, 0, 0.02], [-13, 4, 0], (-38, 40), RT, LT),
    (0.42, "deeper in thought", None, [-9, 23, 0, 0.02], [-16, 5, 0], (-42, 42), RT, LT),
    (0.56, "the head comes up, the weapon rises with it", None, [1, 10, 0, 0.0], [4, 0, 0], (10, 8), RT, LT),
    (0.67, "lets go", None, [0, 3, 0, -0.02], [1, 2, 0], (2, 0), RT, air(-0.29, -1.84, 0.02, 14)),
    (0.78, "stands", None, [0, 0, 0, -0.01], [0, 0, 0], (0, 0), air(0.32, -1.89, 0.0), L0),
]
R = [
    dict(at=(1.3, 0.1, -0.35), wand=(20, -15), staff=(85, -40)),
    dict(at=(2.0, 0.7, 0.0), wand=(35, -60), staff=(72, -80)),
    dict(at=(1.1, 0.75, -1.1), wand=(65, 0), staff=(84, 0)),
    dict(at=(-0.55, 0.96, -1.37), atS=(-0.4, 0.5, -1.3), wand=(76, 34), staff=(76, 30)),
    dict(at=(-0.57, 0.93, -1.37), atS=(-0.42, 0.47, -1.32), wand=(76, 34), staff=(76, 30)),
    dict(at=(-0.1, 1.1, -1.2), atS=(-0.05, 0.7, -1.2), wand=(80, 10), staff=(83, 18)),
    dict(at=(0.8, 0.6, -0.95), wand=(50, 0), staff=(86, 0)),
    dict(at=(1.1, -0.0, -0.5), wand=(12, -6), staff=(84, 0)),
]
L = [
    dict(at=(-1.3, 0.1, -0.35)),
    dict(at=(-2.05, 0.9, 0.0)),
    dict(at=(-1.4, 1.1, -0.95)),
    dict(at=(-1.12, 2.28, -0.42), elb=(-1.5, 1.55, -0.12), onS=0.45),
    dict(at=(-1.18, 2.24, -0.47), elb=(-1.53, 1.52, -0.14), onS=0.45),
    dict(at=(-1.5, 1.5, -0.75), elb=(-1.45, 0.95, -0.05), onS=0.45),
    dict(at=(-1.1, 0.7, -1.0)),
    dict(at=(-1.05, -0.05, -0.3)),
]
ARMS = {'W': {'r': [(-8.8, -13.1, 8.9, 56.2, -28.9, 0.0), (33.6, -33.4, 19.6, 40.7, -52.4, -0.0), (3.9, -14.4, 3.4, 89.6, -29.2, 0.1), (64.3, 50.1, 14.5, 46.1, -16.9, -0.3), (96.5, 11.0, -21.5, 0.0, 2.6, -31.0), (72.3, 5.6, -27.6, 1.8, 1.3, -0.0), (-2.6, 1.1, -5.0, 88.4, -36.5, -0.1), (0.8, -6.7, 3.4, 37.5, -26.3, -0.0)], 'l': [(-29.0, 13.9, -18.0, 62.0, 1.7, -0.1), (7.6, 87.4, -42.4, 85.3, 2.2, -0.6), (16.3, 41.3, 43.9, 77.5, 1.8, 0.1), (120.0, 70.7, 16.1, 92.5, 6.4, 2.2), (120.4, 67.2, 12.3, 92.2, 7.4, 2.0), (30.6, -2.5, -39.9, 81.6, 4.5, 0.1), (10.1, 24.3, 26.0, 67.1, 1.6, 0.0), (-12.9, 1.8, -3.5, 38.6, 1.1, -0.0)]}, 'S': {'r': [(23.7, 6.8, 18.1, 0.0, -31.8, -19.3), (-37.9, 45.7, 58.4, 18.5, 60.0, -60.0), (-0.7, 38.6, 59.6, 54.9, -60.0, -60.0), (23.3, 119.0, 80.1, 0.0, -60.0, -57.6), (22.7, 119.5, 82.8, 0.0, -60.0, -56.3), (29.7, 109.3, 64.9, 0.0, -60.0, -60.0), (30.7, 73.8, 53.3, 0.0, -52.0, -47.6), (15.5, 38.0, 20.2, 0.0, -22.0, -22.6)], 'l': [(-29.0, 13.9, -18.0, 62.0, 1.7, -0.1), (7.6, 87.4, -42.4, 85.3, 2.2, -0.6), (16.3, 41.3, 43.9, 77.5, 1.8, 0.1), (21.0, 41.0, 90.8, 0.4, -2.0, -0.0), (12.6, 41.2, 92.7, 0.4, -1.9, -0.1), (22.7, 35.9, 80.4, 0.4, -2.0, -0.2), (10.0, 24.7, 26.4, 67.1, 1.6, 0.0), (-12.9, 1.8, -3.5, 38.6, 1.1, -0.0)]}}


def keys(arms, mode):
    out = zaslona.keys(ROWS, arms)
    if arms and mode == "upright":  # the hold and the rise go on from the hit's own arm, so the staff does not wobble
        zaslona.wieko.right(out, [dict(hand=a.get("atS", a["at"]), aim=a["staff"]) for a in R], mode, [(4, 3), (5, 4)])
    return out


KEYS = keys(ARMS.get("W"), "forward")
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": keys(ARMS.get("S"), "upright")}]
