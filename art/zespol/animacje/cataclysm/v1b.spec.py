import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../tempest"))
import nawalnica  # noqa: E402
from nawalnica import burza, kin  # noqa: E402

_body = burza.body


def body(row):
    """The head held three quarters upright, however far the body tips."""
    pose = _body(row)
    pose["neck"][2] = 0
    tip = lambda z: kin.ap(kin.worlds({**{j: pose[j] for j in ("root", "waist")}, "neck": [*pose["neck"][:2], z]})["neck"], (1, 0, 0), 0)[1]
    pose["neck"][2] = .75 * min(range(-45, 46), key=lambda z: abs(tip(z)))
    return pose


burza.body = body

HEADER = """Cataclysm v1b (animacje.cataclysm, R01): the hauler. 0.11-0.20: winds up and casts a net over the circle. 0.28-0.38: hooked,
both arms spread to its edges. 0.46-0.54: turns side-on under the line, the left hand still holds it out, the right foot reaches back. 0.60 (hit): the
whole weight goes away from the enemies, the face stays on them; the weapon hauls over the right shoulder, its head at the
circle, the left hand jerks the line in. 0.74-0.81: a new bite (the left hand reaches out again) and a second, deeper heave as
the first rock falls. 0.92-1.1: the line slides off the shoulder, he turns back, the feet come home.
Main keys = wand (FORWARD mount); variant staff (UPRIGHT mount). Arms by tempest/nawalnica.py, then tools/anim/film/kin.py
from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.32, "hit": 0.6, "lock": True, "smooth": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
LF = lambda o: dict(at=(-0.6, -0.8), out=o)  # the left foot of the throw; it turns on the spot with the haul
RB = lambda o: dict(at=(0.8, 0.85), out=o)
air = lambda x, y, z, o=14: dict(air=(x, y, z), out=o)
ROWS = [
    (0.04, "softens", None, [-1, -4, 0, -0.06], [-2, -5, 0], (0, 0), R0, L0),
    (0.11, "winds up, the weapon goes back", None, [3, -14, 0, -0.2], [4, -20, 0], (0, 0), R0, air(-0.45, -1.7, -0.2)),
    (0.2, "steps in and casts", None, [-4, 0, 0, -0.18], [-4, 2, 0], (0, 0), R0, air(-0.6, -1.78, -0.75)),
    (0.28, "the line lands over the circle", "out", [-13, 12, 0, -0.42], [-18, 14, 0], (-4, 0), R0, LF(8)),
    (0.38, "hooked: hangs on the far edge", None, [-17, 12, 0, -0.52], [-24, 12, 0], (-4, 0), R0, LF(8)),
    (0.46, "the hips go first, the body turns under the line", None, [-6, -34, 0, -0.32], [-2, -14, 0], (0, 0), air(0.65, -1.45, 0.4, 40), LF(-5)),
    (0.54, "side-on, the line taut in the left hand, the right foot reaches away", "linear", [-8, -70, -3, -0.28], [-5, -14, -2], (0, 0), air(0.82, -1.75, 0.8, 80), LF(-20)),
    (0.6, "HIT: the whole weight goes away from them, the left hand jerks the line in", "linear", [-12, -82, -11, -0.46], [-10, -12, -9], (0, 0), RB(90), LF(-30)),
    (0.68, "strains", "out", [-14, -84, -13, -0.56], [-13, -12, -11], (-2, 0), RB(90), LF(-30)),
    (0.74, "a new bite: the left hand reaches back along the line", None, [-8, -78, -5, -0.4], [-4, -12, -3], (0, 0), RB(90), LF(-30)),
    (0.81, "the rock falls: second heave, deeper", "in", [-16, -86, -14, -0.64], [-16, -13, -12], (-2, 0), RB(90), LF(-30)),
    (0.87, "holds it", "out", [-16, -86, -15, -0.65], [-17, -13, -13], (-2, 0), RB(90), LF(-30)),
    (0.92, "lets the line slide off the shoulder", None, [-12, -68, -9, -0.5], [-13, -13, -8], (0, 0), RB(80), LF(-25)),
    (0.99, "lets go and turns back", None, [-7, -46, -3, -0.32], [-8, -12, -2], (0, 0), air(0.72, -1.5, 0.45, 60), LF(-15)),
    (1.05, "the left foot comes home", None, [-2, -14, 0, -0.14], [-3, -6, 0], (0, 0), R0, air(-0.45, -1.75, -0.3)),
    (1.1, "stands", None, [0, 0, 0, -0.03], [-1, 0, 0], (0, 0), R0, L0),
]
R = [
    dict(hand=(0.25, -1.36, -0.45), wand=(8, -10), staff=(78, -20), handS=(0.3, -1.2, -0.5)),
    dict(hand=(0.9, -0.6, 0.3), wand=(40, -80), staff=(66, -80), handS=(0.8, -0.8, 0.0)),
    dict(hand=(0.95, 0.6, -0.7), wand=(60, -40), staff=(68, -40), handS=(0.75, -0.3, -0.75)),
    dict(hand=(0.75, 0.2, -1.2), wand=(10, -16), staff=(40, -12), handS=(0.7, -0.6, -0.8)),
    dict(hand=(0.75, 0.15, -1.22), wand=(4, -14), staff=(36, -10), handS=(0.7, -0.65, -0.8)),
    dict(hand=(0.8, 0.4, -0.6), wand=(42, -4), staff=(58, -2), handS=(0.6, -0.35, -0.8)),
    dict(hand=(0.45, 0.75, 0.5), wand=(56, 15), staff=(50, 28), handS=(0.45, 0.15, 0.7)),
    dict(hand=(-0.65, 0.95, 0.2), wand=(34, 38), staff=(22, 28), handS=(-0.1, 0.55, 0.6)),
    dict(hand=(-0.65, 0.92, 0.24), wand=(36, 38), staff=(24, 28), handS=(-0.1, 0.52, 0.62)),
    dict(hand=(-0.5, 1.0, 0.1), wand=(28, 36), staff=(18, 28), handS=(-0.12, 0.5, 0.72)),
    dict(hand=(-0.65, 0.88, 0.3), wand=(42, 38), staff=(28, 28), handS=(-0.1, 0.52, 0.62)),
    dict(hand=(-0.65, 0.88, 0.3), wand=(42, 38), staff=(28, 28), handS=(-0.1, 0.52, 0.62)),
    dict(hand=(-0.15, 0.35, 1.0), wand=(52, 48), staff=(38, 28), handS=(0.25, 0.25, 0.95)),
    dict(hand=(0.8, -0.25, 0.65), wand=(66, 10), staff=(68, -8), handS=(0.85, -0.45, 0.4)),
    dict(hand=(0.45, -1.1, -0.4), wand=(30, -10), staff=(74, -20), handS=(0.4, -1.1, -0.4)),
    dict(hand=(0.16, -1.38, -0.5), wand=(8, -6), staff=(83, 0)),
]
L = [
    dict(hand=(-0.15, -1.42, -0.2)),
    dict(hand=(-0.3, -0.5, -1.2)),
    dict(hand=(-0.2, -0.3, -1.35)),
    dict(hand=(-0.75, 0.15, -1.15)),
    dict(hand=(-0.72, 0.1, -1.2)),
    dict(hand=(-0.55, 0.1, -1.25)),
    dict(hand=(-0.45, 0.0, -1.35)),
    dict(hand=(-0.8, -0.3, -0.85), elb=(-0.2, -0.5, -0.2)),
    dict(hand=(-0.8, -0.4, -0.72), elb=(-0.15, -0.53, -0.1)),
    dict(hand=(-0.6, -0.05, -1.25)),
    dict(hand=(-0.95, -0.5, -0.5), elb=(-0.25, -0.5, 0.05)),
    dict(hand=(-0.95, -0.55, -0.45), elb=(-0.25, -0.5, 0.05)),
    dict(hand=(-0.85, -0.75, -0.42)),
    dict(hand=(-0.6, -0.9, -0.35)),
    dict(hand=(-0.25, -1.35, -0.2)),
    dict(hand=(-0.1, -1.46, -0.1)),
]
ARMS = {'W': {'r': [(3.3, -1.9, 6.1, 37.6, -29.8, -0.0), (1.7, -60.1, 24.5, 93.4, -55.2, 0.4), (118.1, -86.9, -17.1, 14.4, -60.0, -44.6), (146.9, -140.0, -56.3, 0.0, -60.0, -41.8), (152.5, -142.5, -53.8, 0.0, -60.0, -42.2), (137.0, -103.3, -62.6, 44.5, -60.0, -58.8), (87.4, -61.3, 3.5, 104.9, -60.0, 3.0), (175.2, -43.0, 55.7, 66.7, -60.0, -31.5), (180.0, -42.8, 63.5, 61.6, -60.0, -60.0), (160.6, -44.6, 50.4, 71.7, -60.0, -60.0), (179.4, -37.2, 69.0, 63.6, -60.0, -60.0), (180.0, -34.1, 66.5, 67.9, -60.0, -53.0), (146.9, 31.4, 101.7, 100.3, -36.6, 1.3), (79.8, 15.2, 74.1, 0.0, 29.0, 60.0), (27.2, 9.0, 8.5, 0.4, 7.6, 60.0), (23.2, -5.8, 1.0, 0.0, -14.2, 17.8)], 'l': [(-15.2, 3.4, -6.9, 39.4, 1.1, -0.0), (17.7, 24.8, -28.6, 59.7, 1.5, -0.2), (53.8, 2.4, -4.1, 48.9, 1.1, -0.0), (92.5, 4.7, -4.3, 52.0, 1.1, -0.0), (102.9, 5.2, -4.1, 47.9, 1.0, -0.0), (59.6, 47.3, -30.4, 54.1, 1.3, -0.3), (55.0, 89.6, -13.8, 43.9, 1.0, -0.3), (-4.4, 138.5, 2.2, 76.7, 4.0, -1.4), (-22.1, 144.4, -2.1, 83.7, 4.5, -1.5), (41.1, 134.7, 23.5, 51.0, 1.1, -0.3), (-31.1, 150.5, -21.9, 78.4, 6.1, -1.7), (-34.9, 153.7, -24.5, 76.4, 10.6, -1.8), (-70.3, -0.9, -21.3, 77.3, 2.1, -0.2), (-40.1, 55.4, -36.3, 86.2, 2.4, -0.5), (-22.4, 8.3, -13.0, 50.5, 1.4, -0.1), (-16.4, 1.5, -3.6, 33.1, 0.9, -0.0)]}, 'S': {'r': [(-1.6, 14.5, 21.6, 53.3, -60.0, -25.8), (-42.4, 3.5, 60.9, 76.1, -18.8, -60.0), (-30.3, -4.8, 112.5, 78.4, 60.0, -49.3), (-46.4, -21.3, 124.9, 78.4, 60.0, -30.8), (-48.7, -23.9, 137.4, 75.4, 60.0, -17.7), (-48.5, 13.0, 178.8, 84.5, 60.0, -18.2), (8.5, -61.9, 166.4, 108.3, 31.1, -6.5), (47.6, -106.1, 112.5, 105.2, 45.5, -3.2), (48.5, -108.4, 105.5, 105.9, 45.0, -2.9), (29.6, -93.4, 126.6, 102.5, 35.6, -4.3), (49.2, -108.6, 101.5, 104.2, 49.0, -2.7), (68.2, -110.4, 69.2, 105.0, 48.9, -37.3), (56.5, -56.5, 72.6, 93.6, -47.7, -60.0), (-6.2, -11.6, 85.3, 87.3, -60.0, -60.0), (-15.8, 26.9, 36.4, 68.3, -60.0, -41.1), (15.8, -9.1, 2.8, 18.5, -40.2, -1.6)], 'l': [(-15.2, 3.4, -6.9, 39.4, 1.1, -0.0), (17.7, 24.8, -28.6, 59.7, 1.5, -0.2), (53.8, 2.4, -4.1, 48.9, 1.1, -0.0), (92.5, 4.7, -4.3, 52.0, 1.1, -0.0), (102.9, 5.2, -4.1, 47.9, 1.0, -0.0), (59.6, 47.3, -30.4, 54.1, 1.3, -0.3), (55.0, 89.6, -13.8, 43.9, 1.0, -0.3), (-4.4, 138.5, 2.2, 76.7, 4.0, -1.4), (-22.1, 144.4, -2.1, 83.7, 4.5, -1.5), (41.1, 134.7, 23.5, 51.0, 1.1, -0.3), (-31.1, 150.5, -21.9, 78.4, 6.1, -1.7), (-34.9, 153.7, -24.5, 76.4, 10.6, -1.8), (-70.3, -0.9, -21.3, 77.3, 2.1, -0.2), (-40.1, 55.4, -36.3, 86.2, 2.4, -0.5), (-22.4, 8.3, -13.0, 50.5, 1.4, -0.1), (-16.4, 1.5, -3.6, 33.1, 0.9, -0.0)]}}
KEYS = nawalnica.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": nawalnica.keys(ROWS, ARMS.get("S"))}]
