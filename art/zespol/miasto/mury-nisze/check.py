"""The parapet rests on the rock: python3 check.py -> gaps under it, by rays over 01 | 02 | 01 | 02."""
import bpy, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))


def run(names=('city_cliff_rock_01', 'city_cliff_rock_02'), at=HERE):
    v, f = [], []
    for i in range(4):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=os.path.join(at, names[i % 2] + '.glb'))
        for o in bpy.data.objects:
            if o.type == 'MESH':
                k = len(v)
                v += [o.matrix_world @ q.co + Vector((24 * i - 36, 0, 0)) for q in o.data.vertices]
                f += [[k + a for a in p.vertices] for p in o.data.polygons]
    t = BVHTree.FromPolygons(v, f)
    n, bad = 0, {}
    for i in range(1860):                          # x -47..46 (the last cleft goes under the post), every 0.05
        x = -47 + i * 0.05
        for z in (17.3, 17.4, 17.5, 17.56, 17.62):
            for name, e in (('level', (x, -12, z)), ('eye', (x, -12, 7)), ('eye 30', (x, -30, 7)), ('left', (x - 14, -14, 7)), ('right', (x + 14, -14, 7))):
                d = (Vector((x, -1.5, z)) - Vector(e)).normalized()
                p, nn, _, _ = t.ray_cast(Vector(e), d)
                n += 1
                if p is None or nn.dot(d) > 0 or p.y > -1.3:      # through, onto a back face, or into a hollow under the course
                    bad.setdefault(name, []).append((round(x, 2), z, None if p is None else round(p.y, 2)))
    print(f'{n} rays, gaps {sum(map(len, bad.values()))}', {k: (len(b), b[:6]) for k, b in bad.items()})


if __name__ == '__main__':
    run()
