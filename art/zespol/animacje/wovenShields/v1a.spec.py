import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../stormArmor"))
import burza  # noqa: E402

HEADER = """Woven Shields v1a (animacje.wovenShields, R01): the stitch. 0.055-0.175: the weapon dips to the left like a needle and
goes through low before the body, the left hand crosses over it for the thread, the weight on the left foot. 0.225: drawn up
through the middle, the right foot strides out. 0.28 (hit): the thread pulled taut in one long slant, from the left hand low
on the left to the weapon high on the right, the whole body leaning along it in a wide side lunge. 0.35: stretched further;
0.48-0.53: the left palm turns up, gives its end away to the side and rests. 0.60-0.72: the feet come back one after the other.
Main keys = wand (FORWARD mount: on the outstretched arm); variant staff (UPRIGHT mount: the hand at the chest, the head out).
`run`: on the move the arms and the waist play it alone.
Arms by splot.py (stormArmor/burza.py), then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.28, "run": True, "smooth": True}
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
R, L = dict(at=(1.0, 0.45), out=50), dict(at=(-0.85, -0.35), out=30)
ROWS = [
    (0.055, "the weapon tips to the left", "linear", [-1, 3, 0, -0.08], [-3, 5, 1], (-3, 4), R0, L0),
    (0.10, "the weapon dips to the left like a needle, the left hand comes for the thread", None, [-3, 8, 2, -0.2], [-7, 12, 4], (-8, 10), R0, dict(air=(-0.62, -1.66, -0.25), out=20)),
    (0.175, "the needle goes through low on the left, the weight on the left foot", None, [-5, 12, 5, -0.48], [-10, 16, 8], (-10, 15), dict(air=(0.5, -1.52, 0.15), out=25), L),
    (0.225, "drawn up through the middle, the right foot strides", "linear", [-2, 4, -1, -0.32], [-2, 4, 0], (2, 5), dict(air=(0.85, -1.58, 0.36), out=42), L),
    (0.28, "HIT: the thread pulled taut from the low left hand to the high weapon", "linear", [2, -4, -9, -0.42], [5, -6, -9], (8, 0), R, L),
    (0.35, "stretched further", "out", [2, -5, -10, -0.52], [6, -8, -11], (9, 0), R, L),
    (0.48, "the left hand gives its end away", None, [-1, -2, -4, -0.36], [-2, 0, -5], (2, 8), R, L),
    (0.60, "comes up", None, [-1, 0, 0, -0.18], [-2, 0, 0], (0, 0), dict(air=(0.68, -1.6, 0.2), out=28), L),
    (0.72, "stands", None, [0, 0, 0, -0.05], [-1, 0, 0], (0, 0), R0, dict(air=(-0.46, -1.76, -0.1), out=12)),
]
RS = [dict(hand=(1.2, 0.3, -1.0), aim=(68, 45)), dict(hand=(0.75, 0.55, -1.15), aim=(44, 68)), dict(hand=(0.35, 0.3, -1.2), aim=(10, 74)), dict(hand=(0.95, 0.75, -1.15), aim=(72, 60)),
      dict(hand=(1.7, 1.05, -0.5), aim=(42, -84)), dict(hand=(1.78, 0.98, -0.45), aim=(38, -84)), dict(hand=(1.6, 0.6, -0.6), aim=(66, -72)),
      dict(hand=(1.4, 0.3, -0.6), aim=(78, -45)), dict(hand=(1.12, 0.03, -0.6), aim=(83, 0))]
RW = [dict(hand=(1.05, 0.15, -0.8), aim=(16, 20)), dict(hand=(0.85, 0.5, -1.1), aim=(20, 45)), dict(hand=(0.1, 0.1, -1.3), aim=(-5, 75)), dict(hand=(1.0, 1.35, -1.15), aim=(55, 30)),
      dict(hand=(2.45, 1.35, -0.15), aim=(46, -80)), dict(hand=(2.5, 1.2, -0.05), aim=(42, -80)), dict(hand=(1.75, 0.9, -0.5), aim=(50, -50)),
      dict(hand=(1.4, 0.2, -0.6), aim=(28, -20)), dict(hand=(1.08, -0.06, -0.43), aim=(8, -8))]
left = [dict(hand=(-1.0, 0.35, -0.8)), dict(hand=(-1.0, 0.75, -1.15)), dict(hand=(-0.75, 0.85, -1.35)), dict(hand=(-1.35, 0.4, -1.1)), dict(hand=(-1.65, 0.25, -0.35)),
        dict(hand=(-1.6, 0.25, -0.25)), dict(hand=(-1.95, 1.0, -0.95)), dict(hand=(-1.4, 0.35, -0.8)), dict(hand=(-1.05, -0.1, -0.25))]
LS = LW = left
ARMS = {'W': {'r': [(-6.7, 5.7, 12.5, 64.5, -36.9, 3.6), (-18.3, 0.2, 24.9, 107.2, -52.5, 10.6), (10.3, 44.8, 29.4, 65.9, -59.6, 26.5), (55.7, 25.2, 39.8, 68.6, -60.0, 60.0), (132.6, -12.2, 19.4, 0.4, -60.0, 54.0), (129.2, -19.1, 12.4, 0.2, -59.9, 58.4), (31.7, -38.8, -0.2, 94.6, -60.0, 60.0), (-6.5, -24.9, 6.2, 77.5, -40.2, 9.0), (-1.9, -8.9, 2.6, 37.3, -26.4, -2.2)], 'l': [(5.4, -2.5, 2.3, 64.2, 2.6, 0.1), (54.7, -14.2, 7.3, 46.7, 0.1, 0.0), (90.8, -21.8, 23.0, 15.3, -1.8, 0.6), (38.7, 7.8, -2.7, 41.7, 0.1, 0.0), (2.8, 34.2, -25.0, 26.3, 0.2, -0.4), (-4.6, 42.5, -27.7, 34.2, -0.4, 0.1), (44.3, 24.1, -34.5, 43.0, -1.4, 0.3), (-0.3, 16.8, -13.7, 72.7, 2.1, 0.0), (-11.7, 7.1, -2.5, 35.0, 0.6, 0.3)]}, 'S': {'r': [(-43.6, 58.7, 65.6, 55.8, 0.4, -58.0), (-57.2, 30.9, 123.7, 87.1, 41.4, -59.6), (-69.3, 2.7, 177.9, 96.0, 60.0, -39.1), (-41.8, 1.2, 171.4, 83.5, 60.0, -22.1), (-13.3, 14.2, 145.9, 105.0, 60.0, -2.1), (-12.8, 19.7, 146.4, 103.5, 60.0, 0.9), (-21.4, -16.5, 142.1, 103.1, 59.9, -21.9), (-41.6, 24.7, 70.1, 75.3, 6.4, -50.0), (-6.9, 49.7, 29.6, 33.3, -29.4, -34.1)], 'l': [(5.4, -2.5, 2.3, 64.2, 2.6, 0.1), (54.7, -14.2, 7.3, 46.7, 0.1, 0.0), (90.8, -21.8, 23.0, 15.3, -1.8, 0.6), (38.7, 7.8, -2.7, 41.7, 0.1, 0.0), (2.8, 34.2, -25.0, 26.3, 0.2, -0.4), (-4.6, 42.5, -27.7, 34.2, -0.4, 0.1), (44.3, 24.1, -34.5, 43.0, -1.4, 0.3), (-0.3, 16.8, -13.7, 72.7, 2.1, 0.0), (-11.7, 7.1, -2.5, 35.0, 0.6, 0.3)]}}


def give(keys):
    """0.48: the left forearm and hand roll until the palm lies up as far as the joints let it; the same pose again at 0.53."""
    i = next(n for n, k in enumerate(keys) if k[0] == 0.48)
    pose = keys[i][3]["pose"]
    at, a, b = burza.kin.grip(pose, "l"), list(pose["lShoulder"]), pose["lElbow"][0]

    def put(v):
        return {**pose, "lShoulder": v[:3], "lElbow": [v[3], 0, 0], "lWrist": v[4:]}

    def cost(v):
        p = put(v)
        m = burza.worlds(p)["lWrist"]
        return (4 * burza.d2(burza.kin.grip(p, "l"), at) - .25 * burza.ap(m, (1, 0, 0), 0)[1] + .15 * abs(burza.ap(m, (0, -1, 0), 0)[1])
                + 2 * burza.clip(p, "l", None) + 1e-5 * burza.d2(v[:3], a))

    v, _ = burza.descend(cost, [*a, b, 0, 0, 0], [*[(-180, 180)] * 3, (0, 145), *[(-55, 55)] * 3], (8, 4, 2, 1))
    pose.update(put(v))
    print("  palm up", round(burza.ap(burza.worlds(pose)["lWrist"], (1, 0, 0), 0)[1], 2), "hand", burza.kin.fmt(burza.kin.grip(pose, "l")), v)
    keys.insert(i + 1, (0.53, "held", "linear", {"pose": {j: list(x) for j, x in pose.items()}}))
    return keys


KEYS = give(burza.keys(ROWS, ARMS.get("W")))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": give(burza.keys(ROWS, ARMS.get("S")))}]
