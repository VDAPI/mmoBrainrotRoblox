"""miasto.cmentarz v5: v4 without the pasted-on streaks. New gate, wall, corner, columbarium, mausoleum and lantern; oak and
fence stay v4's, crypt, raven and graves v3's.

    python3 build5.py export                         -> v5_*.glb, budzet5.txt
    python3 build5.py render <shots> [samples] [pct] -> v5_<shot>.png (scene5.py; 'kit' <piece:sides> for close-ups)

Dirt is now a matter of whole stones: the courses under a cap and on the foot are laid in the dark stone, never evenly.
The wall carries no streak at all (0 of the 1 allowed): it repeats 35 times, any mark on it would too."""
import sys, os, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as B                                   # noqa: E402
import build4 as B4                                 # noqa: E402
from kit import shade as kit_shade                  # noqa: E402

PILLAR = B.pillar


def pillar5(g, rng, x0, x1, y0, y1, zs, wet=None):
    """build.pillar without tongues: both stones under the cap dark, one of the two below, one or two on the foot."""
    n, k = len(zs) - 1, [0]
    r2 = wet or random.Random(5)
    plan = []
    for c in range(n):
        if c == n - 1:
            t = ['k_dark', 'k_dark']
        elif c == 0:
            t = ['k_dark', r2.choice(('k_dark', 'k_mid'))]
        elif c == n - 2 and n > 3:
            t = ['k_dark', 'k_mid']
        else:
            t = [r2.choice(('k_mid', 'k_mid', 'k_light')), r2.choice(('k_mid', 'k_light'))]
        plan += t if r2.random() < 0.5 else t[::-1]

    def tone(rng_, *a, **kw):
        kit_shade(rng_, *a, **kw)           # keep the generator's stream
        k[0] += 1
        return plan[k[0] - 1]
    keep, B.shade = B.shade, tone
    try:
        PILLAR(g, rng, x0, x1, y0, y1, zs)
    finally:
        B.shade = keep


def clean(fn):
    """The piece as it was, its piers through pillar5 and no streaks."""
    def make():
        keep = B.pillar, B4.pillar, B.damp
        B.pillar = B4.pillar = pillar5
        B.damp = lambda *a, **k: None
        try:
            return fn()
        finally:
            B.pillar, B4.pillar, B.damp = keep
    return make


def mur():
    """v3's wall; outside, the stones right under the coping are the dark ones, here and there."""
    g, rng = B.Geo('cme'), random.Random(281)
    plan = iter(('k_mid', 'k_light', 'k_mid', 'k_dark', 'k_mid', 'k_mid'))      # inner stones: lower course, then upper
    keep, B.shade = B.shade, lambda *a, **k: next(plan)
    try:
        B.wall_face(g, rng, -1, [[-1.3, 1.5], [-0.35]], True, True)
    finally:
        B.shade = keep
    B.wall_face_in(g, rng, True)
    B.coping(g, [-2.1, 2.4])
    B.wall_ends(g)
    return g


B.PIECES['v5'] = [('brama', clean(lambda: B.brama_v1(True)), 1200), ('mur', mur, 250), ('naroznik', clean(B.naroznik_v3), 250),
                  ('kolumbarium', clean(B4.kolumbarium), 900), ('mauzoleum', B.swapped(lambda: B4.mauzoleum(True), trawa='mech'), 3000),
                  ('latarnia', B.swapped(B4.latarnia, k_dark='k_mid', k_light='k_mid'), 250)]

if __name__ == '__main__':
    args = sys.argv[1:]
    if args[0] == 'export':
        with open(os.path.join(HERE, 'budzet5.txt'), 'w') as f:
            f.write('\n'.join(B.export('v5')) + '\n')
    else:
        import scene5
        scene5.render(B, args[1].split(','), int(args[2]) if len(args) > 2 else 24, int(args[3]) if len(args) > 3 else 100)
