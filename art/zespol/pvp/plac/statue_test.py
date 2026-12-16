import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
import lib, common, statues
from lib import box, T
mat = sys.argv[sys.argv.index('--mat') + 1] if '--mat' in sys.argv else 'braz'
out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'st')
box((0, 0, -0.5), (80, 40, 1), 'plyty')
for i, k in enumerate(('warrior', 'mage', 'hunter', 'cleric')):
    x = -24 + i * 16
    top = statues.plinth(x, 0, 0, 0, 4.2, 6.0)
    statues.statue(k, x, 0, top, 0 if k != 'hunter' else 25, 11.0, mat, 'zloto')
sc, tris = common.finalize('st', '/tmp/plac2')
cam = common.setup(sc, 24, (1280, 720), sun_az=-120, sun_el=14)
common.point(sc, 'key', (-10, -30, 25), 9000)
shots = {1: ((0, -62, 14), (0, 0, 11), 32), 2: ((-34, -34, 14), (-24, 0, 12), 50), 3: ((-2, -34, 14), (8, 0, 12), 40), 4: ((-6, -13, 16.5), (-8, 0, 16.5), 55), 5: ((10, -13, 16), (8, 0, 16), 55)}
which = [int(s) for s in sys.argv[sys.argv.index('--shots') + 1].split(',')] if '--shots' in sys.argv else [1]
common.shoot(sc, cam, shots, which, out + '_%d.png')
