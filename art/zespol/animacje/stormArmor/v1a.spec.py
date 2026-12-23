import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import burza  # noqa: E402

HEADER = """Storm Armor v1a (animacje.stormArmor, R01): the yoke of the storm. 0.07-0.15: the weapon goes round the right side,
behind the back; 0.235: lifted over the nape, the body tall, both feet leaving the ground. 0.28 (hit): laid across the
shoulders like pauldrons, a fist at each shoulder, both feet stamp wide. 0.35: the weight sinks in; 0.47: the legs push up
under it, the chest out, the yoke tips from one shoulder to the other. 0.54-0.70: rolls off over the right shoulder.
Main keys = wand (FORWARD mount: behind the neck, its tip to the left fist); variant staff (UPRIGHT mount: its lower end in
the left fist, the head far out to the right). `run`: on the move the arms and the waist play it alone.
Arms by burza.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.3, "hit": 0.28, "run": True, "smooth": True}
R, L = dict(at=(1.02, -0.18), out=48), dict(at=(-1.02, -0.38), out=46)
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)
ROWS = [
    (0.07, "a dip, the weapon tips out to the right", None, [-2, -6, 0, -0.14], [-5, -10, 0], (0, 0), R0, L0),
    (0.145, "swung round the right side, the right foot leaves", None, [2, -6, 0, 0.0], [3, -14, 0], (4, 0), dict(air=(0.68, -1.76, 0.0), out=22), L0),
    (0.19, "past the shoulder, behind it", "linear", [3, -4, 0, 0.04], [6, -9, 0], (6, 0), dict(air=(0.84, -1.68, -0.06), out=30), dict(air=(-0.46, -1.8, -0.05), out=14)),
    (0.213, "up over the right shoulder", "linear", [4, -3, 0, 0.12], [8, -5, 0], (7, 0), dict(air=(0.88, -1.6, -0.1), out=36), dict(air=(-0.66, -1.62, -0.14), out=24)),
    (0.235, "lifted over the nape, the body tall", "linear", [4, -2, 0, 0.16], [9, -2, 0], (8, 0), dict(air=(0.88, -1.6, -0.1), out=40),
     dict(air=(-0.8, -1.58, -0.22), out=34)),
    (0.28, "HIT: laid on the shoulders, both feet planted", "linear", [-3, 2, 0, -0.38], [2, 0, 0], (0, 0), R, L),
    (0.35, "the weight sinks in", "out", [-7, 3, 0, -0.62], [-9, 0, -4], (0, 0), R, L),
    (0.47, "pushed up under it, the chest out", None, [2, 2, 0, -0.32], [9, 0, 4], (5, 0), R, L),
    (0.54, "the weapon leaves the shoulders", None, [1, 0, 0, -0.28], [5, -6, 0], (2, 0), R, L),
    (0.58, "rolls back off them", None, [0, -1, 0, -0.24], [2, -8, 0], (0, 0), R, dict(air=(-0.86, -1.72, -0.3), out=36)),
    (0.63, "comes round the right side", None, [0, -3, 0, -0.18], [0, -9, 0], (0, 0), R, dict(air=(-0.62, -1.76, -0.14), out=22)),
    (0.70, "and down", None, [-1, -3, 0, -0.1], [-2, -4, 0], (0, 0), dict(air=(0.62, -1.74, -0.05), out=20), L0),
    (0.77, "stands", None, [0, 0, 0, -0.04], [-1, 0, 0], (0, 0), R0, L0),
]
yoke = lambda y, z, x=0.92, s=0, yaw=-90: dict(hand=(x, y, z), elb=(1.52, 1.25, 0.1), aim=(s, yaw), c=True)
RS = [dict(hand=(1.35, 0.2, -0.15), aim=(74, -70)), dict(hand=(1.45, 0.6, 0.6), aim=(46, -72)), dict(hand=(1.38, 1.2, 0.9), aim=(28, -72)), dict(hand=(1.32, 1.72, 0.92), aim=(20, -76)),
      yoke(2.12, 0.75, 1.15, 14, -80), yoke(1.84, 0.6), yoke(1.8, 0.6), yoke(1.84, 0.6), yoke(1.8, 0.85, 1.2, 14, -75),
      dict(hand=(1.35, 1.15, 0.85), aim=(30, -70)), dict(hand=(1.45, 0.65, 0.5), aim=(48, -70)), dict(hand=(1.35, 0.2, -0.15), aim=(72, -65)), dict(hand=(1.12, 0.03, -0.6), aim=(83, 0))]
woke = lambda y, z, x=0.95, s=0, yaw=90: dict(hand=(x, y, z), elb=(1.52, 1.25, 0.1), aim=(s, yaw), c=True)
RW = [dict(hand=(1.45, 0.2, -0.5), aim=(20, -30)), dict(hand=(1.85, 1.0, 0.15), aim=(58, -20)), dict(hand=(1.7, 1.8, 0.5), aim=(62, 40)), dict(hand=(1.55, 2.1, 0.95), aim=(46, 80)),
      woke(2.1, 0.95, 1.2, 14), woke(1.84, 0.62), woke(1.8, 0.62), woke(1.84, 0.62), woke(2.05, 0.75, 1.35, 45),
      dict(hand=(1.8, 1.65, 0.4), aim=(66, 30)), dict(hand=(1.85, 1.0, 0.15), aim=(60, -12)), dict(hand=(1.55, 0.3, -0.2), aim=(30, -15)), dict(hand=(1.08, -0.06, -0.43), aim=(8, -8))]
lok = lambda y, z, x: dict(hand=(x, y, z), elb=(-1.52, 1.25, 0.1), c=True)
left = lambda x: [dict(hand=(-1.35, 0.15, -0.55)), dict(hand=(-1.9, 1.15, -0.1)), dict(hand=(-1.6, 1.85, 0.4)), dict(hand=(-1.35, 2.15, 0.72)), lok(2.15, 0.8, x - .15), lok(1.84, 0.6, x), lok(1.8, 0.6, x),
                  lok(1.84, 0.6, x), lok(1.9, 0.7, x - .25), dict(hand=(-1.75, 1.5, 0.3)), dict(hand=(-1.8, 0.85, 0.1)), dict(hand=(-1.45, 0.15, -0.15)), dict(hand=(-1.03, -0.1, -0.12))]
TWIST = 230  # the staff goes round behind the back in one unbroken turn of the shoulder
LS, LW = left(-0.92), left(-0.72)
ARMS = {'W': {'r': [(11.6, -15.8, 3.4, 61.1, -45.5, -2.8), (8.0, -39.3, 28.0, 96.5, -41.0, 0.5), (50.2, -60.7, 41.5, 112.9, -57.0, -3.1), (97.6, -19.2, 91.9, 84.8, -39.1, -6.2), (139.3, -31.8, 79.8, 89.8, -33.0, 1.3), (144.2, -9.7, 84.5, 131.9, -50.0, -4.1), (146.3, -8.0, 85.7, 131.0, -47.2, -3.3), (145.6, -13.1, 83.1, 129.6, -50.8, -6.6), (118.2, -29.3, 92.3, 91.9, -54.1, 8.1), (60.6, -64.8, 40.4, 100.1, -58.5, 9.2), (7.6, -61.8, 28.4, 111.1, -41.5, 5.2), (-18.6, -29.8, 21.5, 83.2, -28.0, 1.7), (-3.8, -8.3, 3.3, 39.9, -27.1, -3.9)], 'l': [(-26.0, 57.6, -9.8, 78.2, 1.6, 0.6), (8.0, 104.6, -35.8, 99.2, 0.6, 0.6), (45.4, 124.0, -36.7, 112.1, 1.3, 0.2), (72.6, 131.8, -30.5, 102.4, -1.1, -0.0), (71.8, 179.9, 2.5, 92.8, -0.4, -3.8), (36.6, 179.8, 76.8, 135.9, 0.0, -0.9), (34.3, 179.8, 77.1, 136.5, 0.5, -0.8), (36.6, 179.8, 76.8, 135.9, 0.0, -0.9), (39.8, 179.9, 72.5, 120.8, 0.6, -0.8), (43.6, 131.4, 16.1, 102.7, 0.4, 0.4), (-1.5, 115.3, -14.1, 104.4, -0.5, 0.3), (-24.7, 71.4, -12.1, 72.1, 1.2, -0.0), (-18.0, 42.4, 1.8, 38.1, -1.1, -0.2)]}, 'S': {'r': [(-86.0, 136.6, 7.2, 81.2, 14.6, 8.6), (-66.1, 215.9, -99.2, 83.5, 54.8, 4.7), (-14.1, 213.7, -108.1, 110.3, 59.9, 4.7), (24.9, 197.7, -107.1, 114.3, 59.9, 0.7), (33.1, 153.1, -120.3, 92.4, 59.8, 2.9), (41.0, 162.6, -93.8, 106.2, 59.6, 7.6), (37.6, 162.2, -94.8, 106.0, 59.5, 5.9), (39.6, 162.2, -94.8, 106.0, 59.5, 5.9), (20.1, 163.1, -108.3, 92.4, 59.8, 6.9), (-3.1, 201.7, -112.1, 108.3, 59.9, 6.7), (-43.1, 227.7, -111.1, 102.3, 53.9, 22.7), (-76.0, 200.6, -57.8, 85.2, 12.6, 19.6), (-56.7, 124.8, 22.4, 50.9, 12.4, -15.5)], 'l': [(-26.0, 57.6, -9.8, 78.2, 1.6, 0.6), (8.0, 104.6, -35.8, 99.2, 0.6, 0.6), (47.3, 124.3, -31.3, 111.2, 0.9, 0.1), (73.5, 131.8, -29.6, 101.6, -1.0, -0.1), (71.0, 179.4, 22.8, 93.1, -0.1, -3.2), (38.8, 179.9, 75.5, 126.8, 1.6, -0.8), (35.8, 178.9, 75.5, 128.8, 0.6, 0.2), (38.6, 179.8, 75.8, 126.9, 1.0, 0.1), (41.3, 175.8, 71.1, 113.5, -0.5, 0.2), (43.6, 131.4, 16.1, 102.7, 0.4, 0.4), (-1.5, 115.3, -14.1, 104.4, -0.5, 0.3), (-24.7, 71.4, -12.1, 72.1, 1.2, -0.0), (-18.0, 42.4, 1.8, 38.1, -1.1, -0.2)]}}
KEYS = burza.keys(ROWS, ARMS.get("W"))
VARIANTS = [{"weapon": "staff", "mode": "upright", "keys": burza.keys(ROWS, ARMS.get("S"))}]
