import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slup  # noqa: E402

HEADER = """Immolate v1a (animacje.immolate, R01): the pillar torn out. 0.045: a short hop turned right, the left hand comes over.
0.09: lands low and wide, both hands on the weapon at the ground. 0.16 (hit): the legs and the back tear it out of the
ground: the weapon high at the sky, the trunk thrown back from it. 0.21: higher still. 0.29: it tips, the weight goes under
it. 0.37-0.44: the verdict: slammed down, the left hand presses with it. 0.495-0.57: comes up, the feet come home.
Main keys = wand (FORWARD mount: prolongs the raised arm, the left hand under the fist, struck down at the target's side);
variant staff (UPRIGHT mount: both hands on the shaft, then planted upright beside the body).
`run`: on the move the arms and the waist play it alone.
Arms by slup.py (tempest/nawalnica.py), then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.2, "hit": 0.16, "run": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
RB, LB = dict(at=(0.74, 0.4), out=50), dict(at=(-0.5, -0.35), out=12)
air = lambda x, y, z, o=14: dict(air=(x, y, z), out=o)
ROWS = [
    (0.045, "drops onto the weapon, the left hand comes over", "linear", [-3, -16, 0, -0.05], [-9, -14, 0], (0, 0), air(0.56, -1.52, 0.2, 40), air(-0.45, -1.56, -0.18)),
    (0.09, "low: both hands on the shaft, the weight in the knees", "out", [-8, -34, -6, -0.7], [-18, -28, -4], (0, 0), RB, LB),
    (0.16, "HIT: the pillar torn out of the ground with the legs and the back", "linear", [4, -30, 14, -0.06], [8, -16, 9], (0, 0), RB, LB),
    (0.21, "higher still, the trunk thrown back from it", "out", [6, -31, 17, -0.08], [12, -17, 12], (0, 0), RB, LB),
    (0.29, "it tips, the weight goes under it", "inOut", [1, -26, 9, -0.17], [0, -15, 5], (0, 0), RB, LB),
    (0.37, "the verdict: slammed down, the left hand presses with it", "in", [-6, -10, -2, -0.54], [-14, -12, 0], (0, 0), RB, LB),
    (0.44, "the whole weight on it", "out", [-8, -8, -3, -0.66], [-18, -10, 0], (0, 0), RB, LB),
    (0.495, "comes up, the right foot off the ground", "linear", [-4, -5, -1, -0.36], [-9, -6, 0], (0, 0), air(0.55, -1.5, 0.2, 34), LB),
    (0.57, "stands, the feet come home", "inOut", [-1, -2, 0, -0.03], [-3, -2, 0], (0, 0), air(0.4, -1.68, 0.06, 14), air(-0.38, -1.74, -0.06)),
]
R = [
    dict(at=(1.05, -0.2, -0.45), wand=(20, -20), staff=(78, -70)),
    dict(at=(1.15, -0.55, -0.4), atS=(1.15, -0.28, -0.4), wand=(0, -70), staff=(42, -90)),
    dict(at=(0.72, 2.25, -0.15), atS=(0.61, 1.5, -0.2), wand=(74, -80), staff=(66, -138)),
    dict(at=(0.66, 2.35, -0.15), atS=(0.55, 1.57, -0.16), wand=(80, -90), staff=(70, -140)),
    dict(at=(0.72, 2.25, -0.15), atS=(0.8, 1.2, -0.35), wand=(58, -75), staff=(62, -112)),
    dict(at=(1.75, 0.1, -0.7), atS=(1.45, 0.02, -0.5), wand=(-10, -48), staff=(86, -80)),
    dict(at=(1.75, -0.12, -0.75), atS=(1.45, 0.0, -0.5), wand=(-16, -48), staff=(86, -80)),
    dict(at=(1.3, -0.15, -0.7), atS=(1.25, -0.06, -0.55), wand=(0, -26), staff=(84, -50)),
    dict(at=(1.0, -0.12, -0.5), wand=(10, -5), staff=(84, 0)),
]
L = [
    dict(at=(-0.5, -0.5, -0.9)),
    dict(at=(0.84, -0.52, -0.8), onS=-0.38),
    dict(at=(0.32, 1.68, -0.5), onS=-0.8),
    dict(at=(0.28, 1.75, -0.5), onS=-0.8),
    dict(at=(0.32, 1.68, -0.5), onS=-0.8),
    dict(at=(-1.15, -0.45, -1.1)),
    dict(at=(-1.2, -0.7, -0.95)),
    dict(at=(-1.1, -0.5, -0.65)),
    dict(at=(-1.0, -0.25, -0.35)),
]
ARMS = {'W': {'r': [(38.3, 10.3, -3.3, 0.0, -6.4, 0.3), (46.5, -32.6, -57.8, 0.0, -27.4, -0.3), (59.4, -93.9, -89.3, 32.8, -60.0, -60.0), (57.9, -103.0, -94.7, 24.4, -60.0, -31.0), (23.7, -99.5, -131.1, 17.3, -60.0, -60.0), (72.9, -70.9, -45.5, 0.0, -60.0, -42.7), (74.3, -40.1, -9.3, 0.0, -60.0, -60.0), (48.1, -9.7, 9.4, 0.0, -35.7, -60.0), (24.0, -1.1, -0.3, 0.0, -9.9, 0.1)], 'l': [(20.4, 18.7, 9.2, 0.0, -2.3, -0.4), (12.1, 12.0, 43.4, 48.8, 1.2, 0.2), (3.7, 35.8, 93.7, 0.2, -2.0, -0.2), (-8.4, 38.0, 91.5, 0.0, -2.3, -0.3), (-14.0, 26.1, 106.0, 0.0, -9.3, 4.8), (1.6, 48.3, 6.8, 54.6, 1.4, -0.1), (7.7, 32.8, -2.1, 41.1, 1.1, -0.1), (17.9, 6.3, -7.0, 4.6, -0.0, -0.1), (11.4, 0.1, -2.2, 0.0, -1.9, -0.3)]}, 'S': {'r': [(17.5, 82.9, 38.9, 0.0, -10.3, -35.7), (-39.0, 105.0, 94.8, 41.1, 60.0, -29.8), (-28.1, 39.9, 118.9, 84.8, 60.0, -4.2), (-25.2, 49.2, 99.0, 79.5, 60.0, -18.2), (7.1, 48.9, 79.5, 90.6, 55.3, -60.0), (-8.3, 17.1, 69.6, 98.8, -47.6, -55.5), (-6.5, -8.8, 72.6, 122.8, -51.0, -58.0), (-8.0, 17.7, 34.1, 80.5, -60.0, -32.7), (22.3, 34.0, 14.7, 0.0, -24.8, -14.0)], 'l': [(12.3, 52.5, 18.9, 0.0, -2.4, -0.4), (-2.6, 41.6, 61.0, 3.1, -0.2, 0.3), (-39.9, 65.3, 47.7, 0.0, -12.6, 1.4), (-16.5, 42.1, 58.8, 0.0, -1.9, -0.1), (7.2, 33.1, 58.9, 0.0, -25.5, 5.8), (2.0, 40.0, 0.6, 54.5, 1.4, -0.1), (7.7, 32.8, -2.1, 41.1, 1.1, -0.1), (17.9, 6.3, -7.0, 4.6, -0.0, -0.1), (11.4, 0.1, -2.2, 0.0, -1.9, -0.3)]}}
KEYS = slup.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": slup.keys(ROWS, ARMS.get("S"))}]
