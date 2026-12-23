import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slup  # noqa: E402

HEADER = """Immolate v1b (animacje.immolate, R01): signed in ash. 0.045-0.09: falls into a long lunge and turns side-on, the left
fingers low before the front foot. 0.125: the hand passes straight up before the face. 0.16 (hit): one plumb stroke from the
ground to the sky: 80 degrees side-on, the left arm stands above the head, the weapon sinks back behind the hip. 0.21: at
full stretch. 0.27: held. 0.305: down the same line. 0.345-0.42: the seal: the fist at the hip, the weight sinks in. 0.49-0.57: stands.
The turn is shared by the hips and the waist, so on the move (hips at the walk) the shoulders still turn and the face stays ahead.
Main keys = wand (FORWARD mount: the arm stretched out low behind); variant staff (UPRIGHT mount: a slant up and back).
`run`: on the move the arms and the waist play it alone.
Arms by slup.py (tempest/nawalnica.py), then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.2, "hit": 0.16, "run": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
RB, LF = dict(at=(0.62, 1.12), out=16), dict(at=(-0.5, -1.05), out=8)
RT, LT = dict(at=(0.62, 1.12), out=36), dict(at=(-0.5, -1.05), out=0)  # both feet pivot with the turned hips
air = lambda x, y, z, o=14: dict(air=(x, y, z), out=o)
ROWS = [
    (0.045, "falls forward, the left foot shoots out", "linear", [-8, -10, 0, -0.06], [-14, -12, 0], (0, 0), air(0.48, -1.45, 0.5, 16), air(-0.45, -1.48, -0.6)),
    (0.09, "low, turning side-on: the fingers at the ground before the front foot", "linear", [-14, -22, 4, -0.62], [-30, -30, 6], (0, 0), RT, LT),
    (0.125, "the hand goes straight up before the face", "linear", [-5, -34, 0, -0.52], [-12, -34, 1], (0, 0), RT, LT),
    (0.16, "HIT: the stroke from the ground to the sky, the whole body side-on under it", "linear", [2, -45, -4, -0.40], [4, -35, -4], (0, 0), RT, LT),
    (0.21, "further, up on the back toes", "out", [4, -47, -6, -0.31], [8, -35, -6], (0, 0), RT, LT),
    (0.27, "held: the arm closes into a fist", "inOut", [2, -42, -4, -0.42], [3, -35, -3], (0, 0), RT, LT),
    (0.305, "straight down again before the chest", "linear", [-1, -32, -1, -0.48], [-4, -29, 0], (0, 0), RT, LT),
    (0.345, "the seal: the fist torn down to the hip", "linear", [-5, -24, 2, -0.55], [-13, -20, 3], (0, 0), RT, LT),
    (0.42, "the weight sinks in", "out", [-6, -20, 3, -0.62], [-17, -14, 4], (0, 0), RT, LT),
    (0.49, "comes up, the back foot follows", "linear", [-3, -9, 1, -0.4], [-8, -7, 0], (0, 0), air(0.5, -1.42, 0.55, 14), LF),
    (0.57, "stands", "inOut", [-1, -2, 0, -0.03], [-3, -1, 0], (0, 0), air(0.38, -1.68, 0.06), air(-0.4, -1.68, -0.16)),
]
R = [
    dict(at=(1.3, 0.05, -0.2), atS=(1.1, -0.15, -0.35), wand=(20, -40), staff=(80, -80)),
    dict(at=(1.4, 0.3, 0.7), atS=(1.5, 0.05, 0.5), wand=(20, -100), staff=(68, -160)),
    dict(at=(1.2, -0.05, 1.05), atS=(1.4, 0.1, 0.9), wand=(5, -140), staff=(56, -165)),
    dict(at=(0.9, -0.3, 1.3), atS=(1.38, 0.12, 1.06), wand=(-10, -165), staff=(47, -165)),
    dict(at=(0.85, -0.3, 1.35), atS=(1.38, 0.15, 1.08), wand=(-14, -168), staff=(43, -165)),
    dict(at=(0.95, -0.28, 1.3), atS=(1.42, 0.12, 1.02), wand=(-8, -160), staff=(45, -163)),
    dict(at=(1.25, -0.15, 0.85), atS=(1.45, 0.1, 0.65), wand=(0, -120), staff=(62, -150)),
    dict(at=(1.45, 0.0, 0.1), atS=(1.62, 0.0, 0.15), wand=(5, -70), staff=(80, -110)),
    dict(at=(1.45, -0.1, -0.1), atS=(1.6, -0.05, 0.0), wand=(5, -55), staff=(84, -95)),
    dict(at=(1.25, -0.08, -0.45), wand=(10, -25), staff=(84, -50)),
    dict(at=(1.05, -0.12, -0.5), wand=(10, -5), staff=(84, 0)),
]
L = [
    dict(at=(-0.75, -0.45, -0.85)),
    dict(at=(-0.32, -1.3, -1.6)),
    dict(at=(-0.12, 0.85, -1.6)),
    dict(at=(-0.15, 2.65, -0.95)),
    dict(at=(-0.12, 2.75, -0.7)),
    dict(at=(-0.15, 2.6, -0.8)),
    dict(at=(-0.45, 1.0, -1.35)),
    dict(at=(-1.15, -0.05, -0.75), elb=(-0.5, -0.3, 0.45)),
    dict(at=(-1.15, -0.15, -0.6), elb=(-0.5, -0.3, 0.5)),
    dict(at=(-1.12, -0.25, -0.3)),
    dict(at=(-1.0, -0.2, -0.1)),
]
ARMS = {'W': {'r': [(-9.1, -19.1, -4.2, 74.5, -25.2, 0.1), (-16.3, -64.5, -4.0, 109.2, -60.0, 8.9), (-6.5, -66.0, -30.6, 78.6, -60.0, 0.2), (-2.9, -84.8, -29.4, 54.6, -53.3, -0.3), (-1.8, -87.0, -28.2, 53.3, -52.5, -0.3), (-1.5, -83.0, -28.0, 58.1, -57.4, -0.3), (-0.5, -58.2, -16.3, 65.8, -60.0, -23.6), (5.5, -28.7, -3.8, 75.6, -60.0, -55.4), (2.0, -25.9, 0.6, 83.2, -60.0, -37.3), (-1.6, -9.6, -0.3, 80.0, -57.8, -0.1), (23.5, -1.8, 1.6, 0.0, -9.4, 0.1)], 'l': [(24.1, 25.1, 8.6, 0.4, -1.8, -0.4), (50.5, 45.0, 12.9, 0.9, -1.5, -0.3), (-6.3, 69.2, 0.2, 145.0, 12.0, -1.9), (165.4, 30.8, -9.7, 2.1, -1.6, -0.2), (150.9, 23.4, -8.6, 17.8, -0.1, -0.1), (168.1, 18.9, -5.9, 6.8, -0.8, -0.1), (4.5, 101.1, -70.8, 145.0, 26.0, 1.7), (-54.6, 73.0, -58.5, 82.0, 60.0, 5.2), (-68.2, 52.9, -55.0, 88.6, 60.0, -7.4), (-49.4, 9.7, -14.3, 76.9, 2.1, -0.1), (3.1, 6.7, -1.2, 0.0, -0.8, -0.1)]}, 'S': {'r': [(18.4, -10.2, -8.2, 33.8, -37.6, -4.6), (-6.9, -24.7, 30.4, 95.1, -10.8, -60.0), (21.2, -4.8, 26.5, 61.3, -60.0, -60.0), (48.7, 37.5, 45.6, 0.0, -60.0, -60.0), (52.0, 27.3, 33.8, 0.0, -60.0, -52.6), (50.5, 33.9, 43.9, 0.0, -60.0, -60.0), (13.7, 13.9, 38.2, 60.2, -60.0, -60.0), (2.5, 18.9, 53.3, 66.8, -35.6, -60.0), (-10.7, 6.7, 58.6, 82.1, -19.0, -55.2), (-5.0, 20.2, 31.3, 74.7, -60.0, -32.8), (22.4, 26.4, 13.8, 0.0, -24.8, -13.0)], 'l': [(24.1, 25.1, 8.6, 0.4, -1.8, -0.4), (50.5, 45.0, 12.9, 0.9, -1.5, -0.3), (-6.3, 69.2, 0.2, 145.0, 12.0, -1.9), (165.4, 30.8, -9.7, 2.1, -1.6, -0.2), (150.9, 23.4, -8.6, 17.8, -0.1, -0.1), (168.1, 18.9, -5.9, 6.8, -0.8, -0.1), (4.5, 101.1, -70.8, 145.0, 26.0, 1.7), (-54.6, 73.0, -58.5, 82.0, 60.0, 5.2), (-68.2, 52.9, -55.0, 88.6, 60.0, -7.4), (-49.4, 9.7, -14.3, 76.9, 2.1, -0.1), (3.1, 6.7, -1.2, 0.0, -0.8, -0.1)]}}
KEYS = slup.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": slup.keys(ROWS, ARMS.get("S"))}]
