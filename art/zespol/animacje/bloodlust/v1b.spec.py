HEADER = """Bloodlust v1b "zryw" (animacje.bloodlust, R06): fury torn up out of the ground. The blade sinks low behind the right leg,
the left fist reaches across to the right knee as if it took hold of a chain; a breath, then deeper. At the hit (0.4) the
whole body uncoils to the left: the left foot stamps ahead and the clenched fist is ripped up over the shoulder, the blade
low and wide on the other side. Until 0.5 the chest opens further and the arms tremble; then the fist is wrung down and dropped.
Solved by tools/anim/film/kin.py and lokcie.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.4, "lock": True}
import sys
sys.path.insert(0, "art/zespol/animacje/bloodlust")
from lokcie import solve, tremble  # noqa: E402

Y = -1.95
SIDE = -1
R0, L0 = (0.34, Y, 0.0), (-0.34, Y, 0.0)
R, L = (0.7, Y, 0.4), (-0.75, Y, -0.6)

KEYS = solve([
 (0.09, "the blade sinks to the right, the right foot goes back", "inOut", {
   "root": (4, -6, -0.12), "chest": (8, -12), "arm": ((1.25, 0.0, -0.65), 6, -45), "left": (-0.75, 0.0, -0.75),
   "rAnk": (0.55, -1.8, 0.2), "lAnk": L0, "look": (-8, 0)}),
 (0.18, "coiled: the left fist takes hold down by the right knee", "inOut", {
   "root": (14, -18, -0.42), "chest": (32, -32), "arm": ((1.4, -0.3, 0.1), -10, -85), "flat": True,
   "left": (0.45, -0.25, -1.1), "rAnk": R, "lAnk": L0, "look": (-22, 0)}),
 (0.25, "a breath: the back swells", "inOut", {
   "root": (9, -16, -0.3), "chest": (20, -28), "arm": ((1.45, -0.15, 0.1), -10, -85), "flat": True,
   "left": (0.4, -0.05, -1.15), "rAnk": R, "lAnk": L0, "look": (-12, 0)}),
 (0.31, "deeper, the left foot off the ground", "inOut", {
   "root": (16, -20, -0.5), "chest": (38, -36), "arm": ((1.35, -0.4, 0.2), -10, -92), "flat": True,
   "left": (0.45, -0.45, -1.1), "rAnk": R, "lAnk": (-0.5, -1.55, -0.3), "look": (-28, 0)}),
 (0.4, "HIT: torn loose, the foot stamps, the fist over the shoulder, the blade low and wide", "linear", {
   "root": (-3, 8, -0.32), "chest": (-12, 16), "arm": ((1.65, 0.1, 0.0), -18, -80), "flat": True,
   "clear": True, "left": (-1.55, 1.7, -0.1), "rAnk": R, "lAnk": L, "look": (6, 0)}),
 (0.5, "strained to the end: the chest wide open to the left, the fist shaking", "linear", {
   "root": (-6, 14, -0.24), "chest": (-21, 27), "arm": ((1.7, 0.2, 0.1), -20, -84), "flat": True,
   "clear": True, "left": (-1.62, 1.62, 0.18), "rAnk": R, "lAnk": L, "look": (10, 0)}),
 (0.61, "the fist is wrung down, the body sinks behind it", "inOut", {
   "root": (5, 4, -0.56), "chest": (14, 2), "arm": ((1.55, -0.2, -0.05), -16, -78), "flat": True,
   "clear": True, "left": (-1.12, 0.64, -0.82), "rAnk": R, "lAnk": L, "look": (0, 0)}),
 (0.7, "a heavy breath, the fist still clenched", "inOut", {
   "root": (0, 6, -0.28), "chest": (-3, 8), "arm": ((1.5, 0.0, -0.05), -14, -76), "flat": True,
   "left": (-1.1, 1.2, -0.78), "rAnk": R, "lAnk": L, "look": (3, 0)}),
 (0.78, "the fist opens and falls, the blade comes round to the front", "inOut", {
   "root": (2, 0, -0.18), "chest": (3, 0), "arm": ((1.25, 0.05, -0.75), 12, -36), "flat": True, "hang": True, "left": (-1.1, 0.2, -0.65),
   "rAnk": R, "lAnk": (-0.5, -1.8, -0.35)}),
 (0.85, "into the guard", "inOut", {
   "root": (1, 0, -0.07), "chest": (1, 0), "arm": ((1.02, 0.05, -0.75), 38, -4), "left": (-1.0, -0.1, -0.25),
   "rAnk": (0.48, -1.8, 0.18), "lAnk": L0}),
], side=SIDE, out=0.25)
KEYS = tremble(KEYS, 0.4, 0.5, (0.433, 0.467), 3)
