HEADER = """Brutal Strike v1a "kowal" (animacje.brutalStrike, R01): a smith's two-handed blow from over the LEFT shoulder.
The weight sinks onto the back (right) leg, the greatsword is hauled over the left shoulder and the left knee comes up;
then the left foot stamps, the hips and the waist unwind first and the blade comes over and down to the right: at the hit
(0.3) it points at the target, both hands on the grip. It crashes on past the right knee, stops dead, jolts, and is
heaved back up. Solved by tools/anim/film/kin.py from v1a.spec.py."""
META = {"recover": 0.27, "hit": 0.3, "trail": (0.22, 0.4), "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/brutalStrike")
from oburacz import hold  # noqa: E402  both hands on the grip, key after key

RA = (0.45, -1.95, 0.5); LA = (-0.34, -1.95, 0.0)
FRONT = (-0.45, -1.95, -1.05)
KEYS = hold([
 (0.1, "heave: both hands up to the left shoulder, weight onto the right leg", "out", {
   "pose": {"root": [3, 10, 0, -0.25], "waist": [4, 24, 0]},
   "arm": ((-0.3, 1.2, -0.6), 60, 120), "rAnk": (0.43, -1.84, 0.36), "lAnk": LA}),
 (0.2, "windup: blade behind the left shoulder, left knee up", "inOut", {
   "pose": {"root": [11, 16, 0, -0.42], "waist": [6, 24, 0]},
   "arm": ((-0.42, 1.38, -0.42), 38, 138), "rAnk": RA, "lAnk": (-0.4, -1.2, -0.65)}),
 (0.26, "hips first: the blade comes over", "in", {
   "pose": {"root": [-4, 4, 0, -0.45], "waist": [2, 12, 0]},
   "arm": ((-0.15, 1.75, -0.95), 68, 75), "rAnk": RA, "lAnk": (-0.43, -1.62, -1.0)}),
 (0.28, "the arms follow, blade falling", "linear", {
   "pose": {"root": [-10, -1, 0, -0.6], "waist": [-5, 0, 0]},
   "arm": ((0.12, 1.15, -1.35), 32, 14), "rAnk": RA, "lAnk": (-0.45, -1.8, -1.05)}),
 (0.3, "HIT: stamp, the blade points at the target, going down-right", "linear", {
   "pose": {"root": [-15, -6, 0, -0.75], "waist": [-12, -12, 0]},
   "arm": ((0.4, 0.4, -1.5), -8, -8), "rAnk": RA, "lAnk": FRONT}),
 (0.37, "follow-through: past the right knee, dead stop", "snap", {
   "pose": {"root": [-20, -14, 0, -0.88], "waist": [-20, -28, 0]},
   "arm": ((1.0, -0.45, -1.0), -18, -52), "rAnk": RA, "lAnk": FRONT}),
 (0.5, "jolt and hold, the weight stays down", "back", {
   "pose": {"root": [-16, -12, 0, -0.78], "waist": [-15, -24, 0]},
   "arm": ((0.95, -0.25, -1.05), -13, -46), "rAnk": RA, "lAnk": FRONT}),
 (0.58, "the front foot steps back", "inOut", {
   "pose": {"root": [-8, -7, 0, -0.42], "waist": [-8, -14, 0]},
   "arm": ((0.6, 0.1, -1.05), 10, -20), "rAnk": RA, "lAnk": (-0.38, -1.7, -0.5)}),
 (0.66, "the rear foot closes, the blade heaved up", "inOut", {
   "pose": {"root": [-3, -3, 0, -0.16], "waist": [-3, -6, 0]},
   "arm": ((0.25, 0.4, -1.05), 32, 0), "rAnk": (0.38, -1.8, 0.22), "lAnk": LA}),
])
