"""v5: v4's layout (uklad4.py) with eight graves lifted out of the two crowded rows by the south wall, and the path of the
tidy rows led square into the gap of the family plot's fence.
    python3 uklad5.py -> checks and counts, a plan in /tmp/cmentarz/plan5.png
    python3 uklad5.py luau -> the list in game coordinates"""
import sys
import uklad4 as U
from uklad4 import *            # noqa: F401,F403

OUT_GRAVES = ((-167.5, -90.7), (-161.9, -90.7), (-156.5, -90.8), (-145.6, -90.8), (-140.4, -90.6), (-175.1, -95.2), (-163.7, -95.3), (-134.9, -95.2))     # b b e e b e b e
V4_PATHS = U.PATHS
PATHS = V4_PATHS[:-1] + [('sciezka porzadnych rzedow', [(3, -14.3), (14, -14.4), (28, -14.2), (33.4, -12.2), (34.4, -7), (38.2, -4.6), (42.2, -5.2), (44, -7.6), (44, -10.24)], 2.4)]
OLD = [(-172, -132), (-100, -132), (-100, -92), (-172, -92)]            # v3's lot in the game


def layout():
    U.PATHS = V4_PATHS                  # the graves were set against these
    L = U.layout()
    U.PATHS = PATHS
    near = lambda i, p: i[0].startswith('grob') and math.dist(game(i[1], i[2]), p) < 0.1
    K = [i for i in L if not any(near(i, p) for p in OUT_GRAVES)]
    assert len(L) - len(K) == len(OUT_GRAVES)
    return K


U.PATHS = PATHS
if __name__ == '__main__':
    L = layout()
    if len(sys.argv) > 1:
        for n, x, y, r, s, l in L:
            print(n, *(round(v, 1) for v in (*game(x, y), r % 360, s * 10)), l)
    else:
        os.makedirs('/tmp/cmentarz', exist_ok=True)
        plan(L, Walk([i for i in L if i[0] not in ('mur', 'naroznik', 'brama')], []), '/tmp/cmentarz/plan5.png')
        check(L)
