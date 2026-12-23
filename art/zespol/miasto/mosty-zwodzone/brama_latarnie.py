"""The gate's two approach lanterns 1 stud further out, so the bridge's chain no longer covers them (critic, R21 v3).
`shift(ob, kind)` moves their faces on an imported gate mesh (render.py); run alone it writes the two gates anew:
    python3 brama_latarnie.py        -> brama-kupiecka_latarnie.glb, furtka_latarnie.glb (everything else as in their v3)"""
import os
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
BOX = {'brama': ((7.55, 9.65), (-13.25, -11.15)), 'furtka': ((7.35, 8.65), (-9.55, -8.25))}  # x, y in the gate's frame
SKIP = ('_fuga', '_plyty', '_mech')
OUT = 1.0


def shift(ob, kind):
    (x0, x1), (y0, y1) = BOX[kind]
    if any(k in ob.name for k in SKIP):
        return 0
    M, me = ob.matrix_world.copy(), ob.data
    par = list(range(len(me.vertices)))

    def root(i):
        while par[i] != i:
            i = par[i]
        return i
    for e in me.edges:
        a, b = root(e.vertices[0]), root(e.vertices[1])
        if a != b:
            par[a] = b
    isl = {}
    for i in range(len(par)):
        isl.setdefault(root(i), []).append(i)
    n = 0
    for vs in isl.values():
        P = [M @ me.vertices[i].co for i in vs]
        if all(x0 <= abs(p.x) <= x1 and y0 <= p.y <= y1 and -.05 < p.z < 8.5 for p in P):
            for i, p in zip(vs, P):
                p.x += OUT if p.x > 0 else -OUT
                me.vertices[i].co = M.inverted() @ p
            n += len(vs)
    return n


if __name__ == '__main__':
    for kind, d in (('brama', 'brama-kupiecka'), ('furtka', 'furtka')):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '..', d, 'v3.glb'))
        obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
        print(d, {o.name: k for o in obs if (k := shift(o, kind))}, sum(len(f.vertices) - 2 for o in obs for f in o.data.polygons))
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, f'{d}_latarnie.glb'), export_format='GLB', export_yup=True)
