import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from niebo import Bow, Crossbow, keys

HEADER = """Arrow Rain v1b (animacje.arrowRain, R04): the counterweight. Both hands carry the nocked bow up over the forehead
(0.09-0.15), high and narrow, the left knee rising with them; then everything opens at once: the bow pushed at the sky, the
string hand pulled down to the ribs, the left leg kicked straight out in front while the body lies back on the right leg.
At the release (0.30) the left foot is in the air. The leg comes down as a stamp (0.50) and the string hand drops with
it, the way the arrows fall. Crossbow variant: the same kick, the stock driven into the shoulder.
Generated: tools/anim/film/kin.py build v1b.spec.py (arms: ../piercingArrow/ramie.py, niebo.py)."""
META = {"recover": 0.3, "hit": 0.3, "release": 0.3, "run": True}
MODE = "upright"
MAIN = "l"
R0, L0 = (0.34, -1.95, 0.0), (-0.34, -1.95, 0.0)
RS = (0.3, -1.95, 0.12)  # the standing foot
LK = (-0.36, -1.2, -0.45)
LX = (-0.62, -0.7, -1.5)  # the kick
LT = (-0.42, -1.95, -0.6)  # the stamp

# bow: (elevation of the upper arm, yaw, elbow bend), (-elevation of the shot, 0, 0)
rows = [
 (0.09, "both hands lift the nocked bow", "out", (-2, 0, -0.06), (-6, 0), (-12, -4, 18), (-34, 0, 0), (0.15, 1.15, -0.95), (1.2, 1.1, -0.3), (0.32, -1.85, 0.06), (-0.34, -1.75, -0.1), 0.2),
 (0.16, "over the forehead, narrow and tall, the left knee up", "inOut", (-2, -2, 0.0), (-8, 0), (34, -8, 6), (-68, 0, 0), (0.1, 1.95, -0.8), (1.2, 1.9, -0.4), RS, LK),
 (0.22, "opening: the leg goes out, the bow at the sky", "in", (-3, 10, -0.12), (-20, 14), (38, -4, 3), (-70, 0, 0), (0.6, 1.75, -0.2), (1.35, 1.4, 0.2), RS, (-0.5, -0.9, -1.05)),
 (0.27, "full draw, lying back on the right leg", "out", (-3, 20, -0.24), (-30, 27), (36, -3, 1), (-68, 0, 0), (0.95, 0.85, 0.5), (1.4, 0.65, 0.85), RS, LX),
 (0.3, "RELEASE: the left leg out against the bow", "inOut", (-3, 23, -0.27), (-32, 30), (37, -3, 0), (-68, 0, 0), (1.02, 0.66, 0.64), (1.4, 0.5, 0.92), RS, LX),
 (0.36, "the arms fly apart", "snap", (-3, 22, -0.24), (-35, 29), (36, 4, 0), (-67, 0, 0), (1.72, 1.1, 1.15), (1.35, 0.9, 0.9), RS, (-0.62, -0.75, -1.45)),
 (0.5, "the stamp: the foot and the string hand drop together", "inOut", (-4, -7, -0.38), (-18, -11), (-8, 8, 4), (-26, 0, 0), (0.95, -0.25, -0.45), (1.2, 0.45, 0.05), RS, LT),
 (0.62, "rising out of the stamp", "inOut", (-3, -1, -0.14), (-12, -2), (-42, 8, 12), (0, 0, 0), (1.05, -0.05, -0.15), (1.1, 0.75, 0.2), RS, (-0.38, -1.8, -0.35), 0.3),
 (0.74, "feet home", "inOut", (-1, 0, -0.04), (-4, 0), (-72, 4, 16), (8, 0, 0), (1.05, -0.08, 0.0), (1.05, 0.8, 0.1), R0, L0, 0.6),
]
LOOK = [(8, 0), (25, 0), (30, 0), (30, 0), (32, 0), (30, 0), (5, 0), (0, 0), (0, 0)]
KEYS = keys(Bow(), rows, 4, LOOK)

print("== crossbow")
H = Crossbow()
P = (0.62, 1.42, -0.46)
xrows = [
 (0.09, "both hands lift the crossbow", "out", (-4, 0, -0.06), (-10, 0), (-0.35, 0.85, -1.2), (0, 0, 0), (0.15, 0.85, -0.95), (1.15, 0.8, -0.2), (0.32, -1.85, 0.06), (-0.34, -1.75, -0.1), 0.2),
 (0.15, "over the forehead, narrow and tall, the left knee up", "inOut", (-6, -3, 0.0), (-16, -2), (-0.1, 1.75, -1.25), (-35, 0, 0), (0.15, 1.6, -1.05), (1.25, 1.45, -0.4), RS, LK),
 (0.22, "the leg goes out, the stock comes to the shoulder", "in", (-12, 8, -0.12), (-24, 12), (0.05, 1.8, -1.05), (-42, 0, 0), (0.25, 1.6, -0.85), (1.3, 1.3, -0.2), RS, (-0.44, -0.9, -1.05)),
 H.braced(0.27, "lying back on the right leg", "out", (-14, 18, -0.24), (-30, 25), P, (-50, 0, 0), (1.3, 1.1, 0.1), RS, LX),
 H.braced(0.3, "RELEASE: the left leg out against the crossbow", "inOut", (-14, 20, -0.27), (-30, 27), P, (-52, 0, 0), (1.3, 1.05, 0.1), RS, LX),
 H.braced(0.36, "the kick", "snap", (-14, 21, -0.3), (-36, 30), P, (-62, 0, 0), (1.3, 1.15, 0.2), RS, (-0.5, -0.7, -1.45), -0.06),
 (0.5, "the stamp: the foot and the nose drop together", "inOut", (-10, -6, -0.34), (-18, -8), (-0.2, 0.7, -1.45), (8, 0, 0), (0.35, 0.55, -1.1), (1.15, 0.6, -0.2), RS, LT),
 (0.62, "rising out of the stamp", "inOut", (-7, -1, -0.14), (-12, -2), (-0.5, 0.35, -1.15), (12, 0, 0), (0.75, 0.15, -0.5), (1.15, 0.7, 0.1), RS, (-0.38, -1.8, -0.35), 0.3),
 (0.74, "feet home", "inOut", (-2, 0, -0.04), (-5, 0), (-0.92, -0.08, -0.4), (8, 0, 0), (1.02, -0.1, -0.12), (1.05, 0.75, 0.1), R0, L0, 0.6),
]
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": keys(H, xrows, 4, LOOK, "forward")}]
