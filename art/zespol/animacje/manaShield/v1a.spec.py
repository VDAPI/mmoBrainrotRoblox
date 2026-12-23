import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zaslona  # noqa: E402

HEADER = """Mana Shield v1a (animacje.manaShield, R01): the veil. 0.12: coils low, the left palm down by the thighs. 0.205: unwinds,
the palm paints the edge of an oval out wide to the left. 0.28 (hit): the oval stands: the open palm braces it at arm's length out on the left,
the weapon passed behind the hips, the feet closed, the slim body leaning back like a drawn bow. 0.50-0.62: the palm closes
the oval across the face and seals it over the heart. 0.70-0.78: the feet step out one after the other.
Main keys = wand (FORWARD mount: prolongs the lowered right arm); variant staff (UPRIGHT mount: a slant behind the hips).
`run`: on the move the arms and the waist play it alone.
Arms by zaslona.py (tempest/nawalnica.py), then tools/anim/film/kin.py from the spec; joints as in Data/SkillMotions."""
META = {"recover": 0.28, "hit": 0.28, "smooth": True, "run": True}
air = lambda x, y, z, o=14: dict(air=(x, y, z), out=o)
R0, L0 = air(0.36, -1.948, 0.0, 6), air(-0.36, -1.948, 0.0, 6)
RL = dict(at=(0.22, -0.05), out=16)
R, L = air(0.2, -1.9, -0.06, 16), air(-0.12, -1.93, 0.12, 30)
ROWS = [
    (0.06, "softens, the right foot lifts", None, [-1, -5, 0, -0.06], [-3, -6, 0], (-4, 0), air(0.32, -1.82, -0.04), dict(at=(-0.36, 0.0), out=6)),
    (0.12, "coils low to the right over the closing right foot, the palm by the right hip", None, [-5, -14, -3, -0.26], [-12, -16, -4], (-12, -10), RL, dict(at=(-0.36, 0.0), out=10)),
    (0.205, "unwinds, the palm out wide to the left", None, [-1, -2, -4, -0.1], [-2, -4, -2], (-4, 10), dict(at=(0.21, -0.05), out=16), air(-0.36, -1.72, 0.12, 26)),
    (0.28, "HIT: the palm braces the veil out on the left, the staff behind the hips, the feet closed, the body one slim bow", None, [4, 8, -5, 0.03], [9, 2, 10], (2, 0), R, L),
    (0.38, "the veil stands, the bow draws a little further", None, [5, 9, -5, 0.04], [12, 3, 12], (4, 0), R, L),
    (0.50, "the palm closes the oval across the face", None, [2, 2, -2, 0.02], [2, -2, 2], (0, 0), R, L),
    (0.62, "and seals it over the heart", None, [-1, -4, 0, -0.02], [-5, -8, 0], (-8, 0), R, L),
    (0.70, "lets go, the left foot steps out", None, [0, -1, 0, -0.02], [-2, -2, 0], (0, 0), R, air(-0.27, -1.8, 0.06)),
    (0.78, "stands", None, [0, 0, 0, -0.01], [0, 0, 0], (0, 0), air(0.33, -1.88, 0.0, 6), L0),
]
R_ = [
    dict(at=(1.2, 0.0, -0.4), wand=(5, -10), staff=(80, -20)),
    dict(at=(1.45, 0.15, 0.0), wand=(-10, -40), staff=(58, -60)),
    dict(at=(1.55, 0.15, 0.4), atS=(1.35, 0.2, 0.4), wand=(-20, -60), staff=(35, -75)),
    dict(at=(1.4, 0.15, 0.6), atS=(1.1, 0.2, 0.68), wand=(-15, -80), staff=(16, -82)),
    dict(at=(1.4, 0.18, 0.62), atS=(1.1, 0.22, 0.7), wand=(-12, -82), staff=(14, -82)),
    dict(at=(1.45, 0.1, 0.4), atS=(1.25, 0.2, 0.5), wand=(-15, -65), staff=(28, -76)),
    dict(at=(1.4, 0.05, 0.0), wand=(-10, -40), staff=(55, -60)),
    dict(at=(1.25, 0.0, -0.3), wand=(0, -20), staff=(75, -30)),
    dict(at=(1.1, -0.05, -0.45), wand=(8, -8), staff=(84, 0)),
]
L_ = [
    dict(at=(-0.9, 0.1, -0.7)),
    dict(at=(-0.35, 0.05, -1.1)),
    dict(at=(-1.7, 0.9, -1.05)),
    dict(at=(-1.5, 1.8, -0.74)),
    dict(at=(-1.52, 1.78, -0.68)),
    dict(at=(-0.35, 1.9, -1.2)),
    dict(at=(-0.35, 0.7, -1.05)),
    dict(at=(-0.8, 0.1, -0.65)),
    dict(at=(-1.0, -0.1, -0.15)),
]
FINGERS = [(0, -0.9, -0.4), (0.6, -0.6, -0.5), (-0.7, 0.3, -0.6), (0.1, 0.97, -0.1), (0.1, 0.97, -0.1), (0.35, 0.9, -0.1), (0.8, 0.3, -0.4), (0, -0.8, -0.5), (0, -1, 0)]
ORDER = [(0, None), (1, 0), (2, 0), (3, 2), (4, 3), (5, 4), (6, 5), (8, None), (7, (6, 8))]
R, L = R_, L_
ARMS = {'W': {'r': [(5.6, 0.6, 6.4, 42.5, -39.1, -0.0), (-3.7, -8.5, 0.1, 78.5, -60.0, 60.0), (-20.6, -57.1, 22.4, 69.0, -60.0, 55.1), (-3.7, -80.0, 36.7, 22.8, -43.1, -0.0), (-6.0, -86.6, 39.3, 30.7, -45.8, 0.0), (-10.6, -62.9, 25.6, 43.0, -49.6, 0.0), (-4.0, -27.5, 9.8, 51.3, -51.9, -0.0), (-4.4, -17.7, 6.3, 45.4, -39.0, -0.0), (4.7, -8.2, 3.0, 27.0, -23.6, -0.0)], 'l': [(-19.4, 2.5, -2.1, 66.8, 1.7, -0.0), (-14.0, -3.9, 3.5, 80.9, 2.0, 0.1), (26.3, 27.5, -23.9, 57.7, 1.4, -0.2), (91.3, -3.1, 2.8, 37.4, 0.7, 0.0), (101.8, -5.1, 2.9, 13.8, -0.1, -0.0), (89.9, -12.5, 11.8, 25.6, 0.4, 0.1), (3.5, -19.5, 6.8, 86.3, 2.1, 0.2), (-6.7, -2.8, 4.8, 51.8, 1.3, 0.0), (-15.2, 0.7, -1.6, 32.6, 0.9, 0.0)]}, 'S': {'r': [(14.5, -10.7, 1.1, 33.1, -53.6, -1.6), (-22.8, 10.8, 56.4, 98.2, -60.0, -60.0), (-58.4, -36.8, 47.5, 87.8, -46.4, -60.0), (-48.1, 30.5, -14.0, 19.1, 60.0, -60.0), (-55.4, 43.6, -25.8, 32.8, 60.0, -60.0), (-51.5, 45.7, 0.6, 34.4, 60.0, -50.5), (-11.5, 22.8, 30.5, 29.8, -21.7, -60.0), (15.1, 18.5, 20.0, 0.0, -26.9, -28.3), (13.9, -9.0, 2.9, 15.0, -34.9, -1.8)], 'l': [(-19.4, 2.5, -2.1, 66.8, 1.7, -0.0), (-14.0, -3.9, 3.5, 80.9, 2.0, 0.1), (26.3, 27.5, -23.9, 57.7, 1.4, -0.2), (91.3, -3.1, 2.8, 37.4, 0.7, 0.0), (101.8, -5.1, 2.9, 13.8, -0.1, -0.0), (89.9, -12.5, 11.8, 25.6, 0.4, 0.1), (3.5, -19.5, 6.8, 86.3, 2.1, 0.2), (-6.7, -2.8, 4.8, 51.8, 1.3, 0.0), (-15.2, 0.7, -1.6, 32.6, 0.9, 0.0)]}}


def keys(arms, mode):
    out = zaslona.keys(ROWS, arms)
    if arms:
        zaslona.wieko.left(out, [dict(hand=a["at"]) for a in L_], FINGERS, ORDER)
    return out


KEYS = keys(ARMS.get("W"), "forward")
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": keys(ARMS.get("S"), "upright")}]
