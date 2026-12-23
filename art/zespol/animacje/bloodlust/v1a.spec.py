HEADER = """Bloodlust v1a "zacisk" (animacje.bloodlust, R06): fury pressed into the steel. The blade is laid across the belly, the left
palm flat against its side, and the Warrior curls over it: one deep breath in, then tighter still, the left foot off the
ground. At the hit (0.4) the foot stamps out into a wide low stance and the blade is thrust level in front of the chest,
elbows out, like an iron bar. The arms tremble under the strain until 0.5, two heaving breaths, then the blade comes back to its guard.
Solved by tools/anim/film/kin.py and lokcie.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.4, "lock": True}
import sys
sys.path.insert(0, "art/zespol/animacje/bloodlust")
from lokcie import solve, tremble  # noqa: E402

Y = -1.95
SIDE = -1
R0, L0 = (0.34, Y, 0.0), (-0.34, Y, 0.0)
R, L = (0.9, Y, 0.1), (-1.0, Y, -0.1)


def bar(x, y, z, el=0, yaw=90, reach=1.0, palm=0.12):
    """The weapon hand, and the left palm behind the blade's side `reach` studs along it, `palm` above its middle."""
    import kin
    d = kin.direction(el, yaw)
    return {"arm": ((x, y, z), el, yaw), "flat": True,
            "left": (x + d[0] * reach, y + d[1] * reach + palm, z + d[2] * reach + 0.1)}


KEYS = solve([
 (0.09, "the blade swings down across the body, the right foot goes out", "inOut", {
   "root": (5, 0, -0.1), "chest": (8, 4), "arm": ((0.85, 0.05, -1.0), 24, 40), "left": (-0.8, -0.05, -0.5),
   "rAnk": (0.65, -1.8, 0.05), "lAnk": L0, "look": (-6, 0)}),
 (0.18, "the left palm meets the flat of the blade, the body curls over it", "inOut", {
   "root": (12, 0, -0.32), "chest": (24, 0), **bar(0.55, 0.1, -1.0),
   "rAnk": R, "lAnk": L0, "look": (-22, 0)}),
 (0.26, "a deep breath in: the back and the shoulders swell", "inOut", {
   "root": (4, 0, -0.2), "chest": (8, 0), **bar(0.55, 0.32, -0.95),
   "rAnk": R, "lAnk": L0, "look": (-8, 0)}),
 (0.33, "crushed tight: the blade pressed to the belly, the left foot off the ground", "inOut", {
   "root": (16, -3, -0.42), "chest": (36, -4), **bar(0.55, -0.12, -0.98),
   "rAnk": R, "lAnk": (-0.7, -1.6, -0.1), "look": (-30, 0)}),
 (0.4, "HIT: the foot stamps wide, the blade is thrust out level, elbows out", "linear", {
   "root": (0, 0, -0.5), "chest": (-6, 0), **bar(0.5, 1.0, -1.4, palm=0.02),
   "rAnk": R, "lAnk": L, "look": (4, 0)}),
 (0.5, "the thrust runs out, the hips sink", "linear", {
   "root": (-1, 0, -0.66), "chest": (-6, 0), **bar(0.5, 0.98, -1.46, palm=0.02),
   "rAnk": R, "lAnk": L, "look": (8, 0)}),
 (0.6, "breath out: the shoulders heave down", "inOut", {
   "root": (5, 2, -0.76), "chest": (12, 4), **bar(0.52, 0.42, -1.2, -2, palm=0.04),
   "rAnk": R, "lAnk": L, "look": (0, 0)}),
 (0.69, "breath in, up again against the bar", "inOut", {
   "root": (-1, -2, -0.48), "chest": (-10, -4), **bar(0.5, 0.86, -1.25, 3, palm=0.02),
   "rAnk": R, "lAnk": L, "look": (6, 0)}),
 (0.78, "the palm lets go, the blade swings back to the front, the left foot in", "inOut", {
   "root": (3, 0, -0.26), "chest": (4, 0), "arm": ((0.75, 0.25, -1.1), 24, 42), "left": (-0.75, 0.05, -0.85),
   "rAnk": R, "lAnk": (-0.6, -1.8, -0.05)}),
 (0.85, "into the guard", "inOut", {
   "root": (1, 0, -0.08), "chest": (1, 0), "arm": ((0.98, 0.05, -0.75), 40, 8), "left": (-0.95, -0.1, -0.3),
   "rAnk": (0.6, -1.8, 0.05), "lAnk": L0}),
], side=SIDE, out=0.1, wide=0.85)
KEYS = tremble(KEYS, 0.4, 0.5, (0.433, 0.467))
