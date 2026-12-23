HEADER = """Brutal Strike v1b "palkarz" (animacje.brutalStrike, R01): a level two-handed swing with the whole body, like a batter.
The greatsword is cocked behind the right shoulder and the left knee is drawn up; the left foot plants, the hips fire
before the arms and the blade is whipped flat through the target's chest: at the hit (0.3) it points at the target, the
right heel is off the ground. The weapon tears on round and wraps over the left shoulder, the body staggers after it.
Solved by tools/anim/film/kin.py from v1b.spec.py."""
META = {"recover": 0.28, "hit": 0.3, "trail": (0.2, 0.44), "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/brutalStrike")
from oburacz import hold  # noqa: E402  both hands on the grip, key after key

RA = (0.45, -1.95, 0.5); TOE = (0.45, -1.78, 0.42)
LA = (-0.34, -1.95, 0.0); FRONT = (-0.5, -1.95, -1.0)
KEYS = hold([
 (0.09, "cock: hands to the right shoulder", "out", {
   "pose": {"root": [2, -12, 0, -0.15], "waist": [4, -22, 0]},
   "arm": ((0.75, 1.1, -0.6), 65, -140), "rAnk": (0.43, -1.84, 0.36), "lAnk": LA}),
 (0.17, "windup: knee drawn up, blade behind the right shoulder", "inOut", {
   "pose": {"root": [9, -24, 0, -0.38], "waist": [6, -34, 0]},
   "arm": ((0.95, 1.4, -0.1), 38, -150), "rAnk": RA, "lAnk": (-0.35, -1.25, -0.6)}),
 (0.25, "the foot plants, the hips fire, the blade lags level at the right", "in", {
   "pose": {"root": [-4, 4, 0, -0.62], "waist": [0, -14, 0]},
   "arm": ((0.95, 0.75, -0.9), 6, -75), "rAnk": (0.45, -1.88, 0.46), "lAnk": FRONT}),
 (0.3, "HIT: flat through the chest, right heel off the ground", "linear", {
   "pose": {"root": [-8, 14, 0, -0.68], "waist": [-4, 0, 0]},
   "arm": ((0.15, 0.55, -1.45), 0, -6), "rAnk": TOE, "lAnk": FRONT}),
 (0.36, "the blade tears on round to the left", "linear", {
   "pose": {"root": [-7, 22, 0, -0.68], "waist": [-2, 14, 0]},
   "arm": ((-0.45, 0.75, -1.1), 14, 58), "rAnk": TOE, "lAnk": FRONT}),
 (0.38, "still turning, the hands rise", "linear", {
   "pose": {"root": [-6, 22, 0, -0.66], "waist": [-1, 16, 0]},
   "arm": ((-0.62, 0.8, -1.0), 22, 78), "rAnk": TOE, "lAnk": FRONT}),
 (0.4, "the hands climb to the left shoulder", "linear", {
   "pose": {"root": [-4, 23, 0, -0.64], "waist": [1, 20, 0]},
   "arm": ((-0.62, 1.0, -0.85), 27, 102), "rAnk": TOE, "lAnk": FRONT}),
 (0.44, "wrap: the weapon over the left shoulder", "out", {
   "pose": {"root": [-1, 24, 0, -0.6], "waist": [4, 26, 0]},
   "arm": ((-0.6, 1.35, -0.45), 32, 130), "rAnk": TOE, "lAnk": FRONT}),
 (0.52, "hold, chest heaving", "inOut", {
   "pose": {"root": [-3, 22, 0, -0.64], "waist": [0, 22, 0]},
   "arm": ((-0.55, 1.2, -0.5), 38, 122), "rAnk": TOE, "lAnk": FRONT}),
 (0.59, "the front foot steps back, the blade swings to the front high", "inOut", {
   "pose": {"root": [-3, 14, 0, -0.36], "waist": [-1, 12, 0]},
   "arm": ((-0.3, 0.95, -0.95), 55, 60), "rAnk": RA, "lAnk": (-0.4, -1.7, -0.48)}),
 (0.67, "the rear foot closes, the blade returns in front", "inOut", {
   "pose": {"root": [-2, 3, 0, -0.16], "waist": [-1, 0, 0]},
   "arm": ((0.15, 0.4, -1.05), 40, 5), "rAnk": (0.38, -1.8, 0.22), "lAnk": LA}),
])
