import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pinningShot"))
from gwozdz import A, Bow, C, Crossbow, S, keys

HEADER = """Executioner's Bolt v1a (animacje.deadlyBolt, R01): the sentence on one knee. A heavy drop on the right knee, the eyes and
the thumb on the bolt (0.16), the bolt pressed home (0.23), the crossbow slowly up to the cheek (0.36) and dead still, the head
laid on the stock. At the release (0.5) the crossbow lies level at the target; one short hard kick through the back (0.54),
back on the line (0.66), and only now the head lifts off the stock and the weapon sinks, the eyes still on the target (0.8). Then up.
The front foot stands flat, the right knee and toes lie on the ground. Main keys: the same with a bow.
The crossbow variant is the one played (Hunter's crossbow pool).
Generated: tools/anim/film/kin.py build v1a.spec.py (arms and legs: ../pinningShot/gwozdz.py)."""
META = {"recover": 0.26, "release": 0.5, "lock": True}
MODE = "upright"
MAIN = "l"
R0, L0 = S(.34, 0, 4), S(-.34, 0, 4)
K = A(.42, -1.69, .98, (0.05, -1, -.35))   # kneeling: the knee and the toes on the ground
RK = A(.4, -1.55, .62, (0.05, -.5, -1))
LK, LU = S(-.42, -1.05, 10), A(-.4, -1.5, -.75)

rows = [
 (0.035, "the weight goes over to the left", "linear", (-3, -2, -.06), (-6, -4, 0), ("arm", -72, 4, 14), (8, 5, 0), (.9, .1, -.4), (1.1, .75, 0), A(.36, -1.76, .22), S(-.34, 0, 6)),
 (0.07, "the left foot goes out, the arrow taken", "linear", (-6, -4, -.1), (-12, -8, 0), ("arm", -62, 8, 18), (14, 10, 0), (.5, .3, -.8), (1.2, .7, -.1), RK, LU),
 (0.16, "DROPS on the right knee, the arrow on the string", "in", (-12, -8, -.94), (-26, -18, 0), ("arm", -48, 6, 14), (16, 12, 0), C(.1, .85, -.95), C(1.2, .9, -.3), K, LK),
 (0.23, "the knee settles", "out", (-18, -4, -.92), (-36, -10, 0), ("arm", -34, 4, 10), (8, 14, 0), C(.1, 1.1, -.95), C(1.2, 1.2, -.2), K, LK),
 (0.36, "the slow draw to the cheek", "inOut", (-25, 1, -.92), (-52, 0, 0), ("arm", -24, 0, 4), (0, 14, 0), C(.62, 1.62, -.35), C(1.5, 1.75, .25), K, LK),
 (0.46, "dead still", "out", (-26, 1, -.93), (-56, 1, 0), ("arm", -24, 0, 3), (0, 14, 0), C(.68, 1.62, -.25), C(1.5, 1.75, .35), K, LK),
 (0.5, "RELEASE", "linear", (-26, 1, -.93), (-57, 1, 0), ("arm", -24, 0, 3), (0, 14, 0), C(.7, 1.62, -.22), C(1.5, 1.75, .38), K, LK),
 (0.54, "a short kick", "snap", (-29, 6, -.94), (-61, 11, 0), ("arm", -18, 3, 6), (-5, 16, 0), C(1.05, 1.7, .1), C(1.55, 1.75, .4), K, LK),
 (0.66, "back on the line, the hand stays open behind", "inOut", (-25, 0, -.92), (-54, -1, 0), ("arm", -25, 2, 4), (2, 14, 0), C(1.3, 1.55, .3), C(1.5, 1.5, .3), K, LK),
 (0.8, "the bow sinks, the eyes stay on the target", "inOut", (-18, 0, -.86), (-36, 0, 0), ("arm", -46, 4, 10), (16, 12, 0), C(1.4, .9, .1), C(1.3, 1.2, .2), K, LK),
 (0.88, "pushes off the front foot", "in", (-8, -4, -.42), (-14, -4, 0), ("arm", -62, 6, 14), (16, 8, 0), C(1.3, .5, 0), C(1.25, .9, .1), A(.4, -1.58, .5), LK),
 (0.935, "the left foot comes back", "linear", (-5, -2, -.17), (-9, -2, 0), ("arm", -70, 5, 14), (10, 4, 0), C(1.2, .15, 0), C(1.15, .8, .1), S(.36, .18, 6), A(-.38, -1.72, -.5)),
 (0.99, "up, feet home", "inOut", (-2, 0, -.03), (-4, 0, 0), (-.92, -.06, -.45), (6, 0, 0), (1.05, -.08, 0), (1.05, .8, .1), R0, L0, .6),
]
LOOK = [(0, 0), (0, 0), (-18, 0)] + [(0, 0)] * 10


def cheek(out):
    """The head laid on the stock while he aims; it lifts off only once the target is dead."""
    for t, _, _, sp in out:
        sp["pose"]["neck"][2] = {.23: 4, .36: 11, .46: 13, .5: 13, .54: 9, .66: 5}.get(t, 0)
        x, y, z = sp["pose"]["lHip"]  # the thigh lies level: always the same way of writing it, or the foot kicks out
        if x > 90:
            sp["pose"]["lHip"] = [180 - x, (y + 360) % 360 - 180, (z + 360) % 360 - 180]
    return out


KEYS = cheek(keys(Bow(), rows, 6, LOOK))

ON = ("stock", -.36, -.06)
G = C(-.28, 1.5, -1.12)
x = [
 (0.035, "the weight goes over to the left", "linear", (-3, -2, -.06), (-6, -4, 0), (-.92, .0, -.68), (10, -5, 0), (.9, .1, -.4), (1.15, .7, 0), A(.36, -1.76, .22), S(-.34, 0, 6)),
 (0.07, "the left foot goes out, the crossbow swings in", "linear", (-6, -4, -.1), (-10, -8, 0), (-.8, .15, -.95), (14, -10, 0), (.55, .25, -.85), (1.2, .6, 0), RK, LU),
 (0.16, "DROPS on the right knee, the thumb on the bolt", "in", (-10, -8, -.94), (-16, -18, 0), C(-.55, .55, -1.05), (10, -20, 0), ("stock", -.12, .14), C(1.05, .9, -.6), K, LK),
 (0.23, "the bolt pressed home", "out", (-12, -4, -.92), (-20, -10, 0), C(-.5, .8, -1.08), (6, -26, 0), ("stock", -.14, .14), C(1.2, 1.0, -.45), K, LK),
 (0.36, "slowly up to the cheek", "inOut", (-16, 0, -.92), (-28, -2, 0), G, (1, -34, 0), ON, C(1.4, 1.35, -.2), K, LK),
 (0.46, "dead still", "out", (-16, 0, -.93), (-29, -3, 0), G, (0, -35, 0), ON, C(1.4, 1.35, -.2), K, LK),
 (0.5, "RELEASE", "linear", (-16, 0, -.93), (-29, -3, 0), G, (0, -35, 0), ON, C(1.4, 1.35, -.2), K, LK),
 (0.54, "a short hard kick", "snap", (-19, 7, -.94), (-37, 15, 0), C(-.28, 1.55, -.96), (-13, -35, 0), ON, C(1.4, 1.4, .0), K, LK),
 (0.66, "back on the line", "inOut", (-15, 0, -.92), (-28, 1, 0), G, (0, -34, 0), ON, C(1.4, 1.3, -.2), K, LK),
 (0.8, "the crossbow sinks, the eyes stay on the target", "inOut", (-12, 0, -.86), (-20, 1, 0), C(-.55, .85, -1.15), (16, -20, 0), ON, C(1.3, 1.0, -.1), K, LK),
 (0.88, "pushes off the front foot", "in", (-8, -4, -.42), (-14, -4, 0), C(-.95, .35, -.95), (14, -10, 0), C(.7, .5, -.6), C(1.25, .8, -.1), A(.4, -1.58, .5), LK),
 (0.935, "the left foot comes back", "linear", (-5, -2, -.17), (-9, -2, 0), C(-.95, .1, -.7), (11, -5, 0), C(.9, .15, -.35), C(1.15, .8, 0), S(.36, .18, 6), A(-.38, -1.72, -.5)),
 (0.99, "up, feet home", "inOut", (-2, 0, -.03), (-4, 0, 0), (-.95, -.08, -.42), (8, 0, 0), (1.03, -.08, -.05), (1.05, .8, .1), R0, L0, .6),
]
print("== crossbow")
LOOKX = [(0, 0), (0, 0), (-22, 6), (-10, 3)] + [(0, 0)] * 10
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": cheek(keys(Crossbow(), x, 6, LOOKX, "forward"))}]
