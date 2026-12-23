HEADER = """Vindicate v1a "sztych sędziego" (animacje.vindicate, R01): the oath and the sentence. The shield stops a blow in front of the chest, the
sword's pommel comes down on its rim and the blade stands straight up at the sky while the body rises (0.15). Then the blade
falls level along the rim, both feet leave the ground and the whole man goes after it: at the hit (0.3) a long left lunge, the right shoulder thrown forward, the arm
straight, the point at the target's eyes over the shield. Held low behind the shield, drawn back over the rim.
Solved by tools/anim/film/kin.py and vindicate/sad.py from v1a.spec.py."""
META = {"recover": 0.28, "hit": 0.3, "trail": (0.2, 0.42), "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/vindicate")
from sad import solve  # noqa: E402

UP = (0, 1, 0)
L0 = (-0.34, -1.95, -0.04); LF = (-0.44, -1.95, -0.78)
RB = (0.5, -1.64, 1.38); RO = (0.44, -1.9, 0.42)
KEYS = solve([
    (0.07, "the shield stops a blow, the knees give", "out", {
        "root": (4, 4, -0.16), "chest": (10, 6), "arm": ((0.7, 0.95, -1.0), 62, 0), "flat": True,
        "shield": ((-0.62, 0.85, -1.2), 4, 10, UP), "rAnk": (0.42, -1.75, 0.3), "lAnk": L0}),
    (0.15, "the oath: the pommel on the rim, the blade at the sky", "out", {
        "root": (0, 6, -0.08), "chest": (-3, 14), "arm": ((0.05, 1.98, -1.0), 88, 0), "flat": True,
        "shield": ((-0.6, 0.92, -1.1), 4, 8, UP), "rAnk": RO, "rOut": 25, "lAnk": L0}),
    (0.2, "the weight goes back, the left foot leaves", "linear", {
        "root": (-1, 2, -0.14), "chest": (-5, 8), "arm": ((0.12, 1.98, -0.9), 72, 2), "flat": True,
        "shield": ((-0.62, 0.92, -1.1), 4, 8, UP), "rAnk": RO, "rOut": 25, "lAnk": (-0.4, -1.65, -0.4)}),
    (0.255, "both feet leave, the blade falls level over the rim", "linear", {
        "root": (5, 6, -0.12), "chest": (4, 22), "arm": ((0.0, 1.85, -1.3), 24, 4), "flat": True, "face": 0,
        "shield": ((-0.72, 0.72, -1.15), 3, 8, UP), "rAnk": (0.48, -1.52, 1.0), "rOut": 16, "lAnk": (-0.42, -1.68, -0.85)}),
    (0.3, "HIT: the lunge, the point at the eyes", "linear", {
        "root": (9, 16, -0.32), "chest": (12, 47), "arm": ((-0.15, 1.5, -1.85), 0, 3), "flat": True, "face": 0,
        "shield": ((-0.98, 0.4, -0.9), 3, 12, UP), "rAnk": RB, "rOut": 12, "lAnk": LF}),
    (0.36, "driven through", "out", {
        "root": (12, 18, -0.4), "chest": (17, 50), "arm": ((-0.2, 1.3, -1.88), -2, 3), "flat": True, "face": 0,
        "shield": ((-1.03, 0.22, -0.9), 3, 12, UP), "rAnk": RB, "rOut": 12, "lAnk": LF}),
    (0.47, "held behind the rim", "inOut", {
        "root": (11, 16, -0.37), "chest": (12, 48), "arm": ((-0.17, 1.4, -1.85), -1, 3), "flat": True, "face": 0,
        "shield": ((-0.98, 0.32, -0.9), 3, 12, UP), "rAnk": RB, "rOut": 12, "lAnk": LF}),
    (0.57, "drawn back over the shield, the front foot leaves", "linear", {
        "root": (4, 6, -0.31), "chest": (6, 16), "arm": ((0.4, 1.0, -1.1), 14, -2), "flat": True, "face": 0,
        "shield": ((-1.05, 0.55, -0.95), 2, 35, UP), "rAnk": RB, "rOut": 12, "lAnk": (-0.4, -1.68, -0.55)}),
    (0.67, "back to the guard", "linear", {
        "root": (0, 0, -0.05), "chest": (0, 0), "arm": ((1.02, 0.12, -0.85), 28, -4), "flat": True,
        "shield": ((-1.34, 0.42, -0.2), 0, 85, UP), "rAnk": (0.44, -1.72, 0.55), "lAnk": L0}),
])
