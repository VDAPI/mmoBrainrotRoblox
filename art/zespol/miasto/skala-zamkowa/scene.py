"""Card scenes for miasto.skala-zamkowa (never exported), Cycles.

    python3 scene.py <v1|v2|v3> [shots 1,2,3] [samples] [pct]     -> <v>_<shot>.png (other shots to /tmp)

1: 60 studs of the rock with the castle's 41.5 degree bend, the terrace wall (mur-oporowy) going on from its end post.
2: from below, close. 3: the three modules apart. The stones' grain stands in for Roblox's Slate; the GLBs are flat.
"""
import bpy, bmesh, importlib.util, math, os, random, sys
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
spec = importlib.util.spec_from_file_location('opo_scene', os.path.join(ART, 'mur-oporowy', 'scene.py'))
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)
G, T = 2.0, 18.0          # the ground outside and the terrace, in the module's z
BEND = 41.5
YS = -300.0


def at(x, y, z=0.0, rot=0.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rot), 4, 'Z')


def main(v, shots, samples, pct):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    K = {n: S.glb(os.path.join(HERE, f'{v}_{n}.glb')) for n in ('a', 'b', 'naroznik') + (('c',) if v == 'v3' else ())}
    run2 = at(0, 0, 0, BEND)
    e = 0.0
    for n, x in ((('a', -30), ('b', -18), ('c', -6)) if v == 'v3' else (('b', -30), ('a', -18), ('b', -6))):
        S.put(K[n], at(x, 0))
    for n, x in ((('b', 6), ('a', 18)) if v == 'v3' else (('a', 6), ('b', 18))):
        S.put(K[n], run2 @ at(x, 0))
    S.put(K['naroznik'], at(0, 0, 0, BEND / 2))
    S.put(K['naroznik'], at(-36, 0, 0, 0))
    S.put(K['naroznik'], run2 @ at(24, 0, 0, 0))
    wall = S.glb(os.path.join(ART, 'mur-oporowy', 'v3_wysoki_22.glb'))
    s = 18.5 / 18
    for x in (-47.0, -69.0):
        S.put(wall, at(x, 0.002 * (x < -60), 2.0 + 0.002 * (x < -60)) @ Matrix.Diagonal((23.2 / 22, s, s, 1)))
    for n, x in ((('a', -26), ('b', -10), ('c', 6), ('naroznik', 21)) if v == 'v3' else (('a', -19), ('b', 0), ('naroznik', 16))):
        S.put(K[n], at(x, YS))

    def ground(x0, x1, y0, y1, z, m, wob=0.2, step=2.5, M=Matrix()):
        b = bmesh.new()
        nx, ny = max(1, int((x1 - x0) / step)), max(1, int((y1 - y0) / step))
        g = [[b.verts.new(M @ Vector((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, z + wob * noise.noise(Vector(((x0 + (x1 - x0) * i / nx) * 0.13, (y0 + (y1 - y0) * j / ny) * 0.13, 0)))))) for j in range(ny + 1)] for i in range(nx + 1)]
        for i in range(nx):
            for j in range(ny):
                b.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))
        S.mesh(b, m, 'ground')
    grass = S.flat('grass', '#46603A', 1.0, g=(0.8, 0.65, 1.2, 0.4))
    path = S.flat('path', '#6B655E', 0.97, g=(0.9, 0.7, 1.15, 0.4))
    ground(-130, 130, -90, 60, G, grass)
    ground(-90, 60, -19, -11, G + 0.05, path)
    ground(-90, 0, 1.0, 60, T, grass, 0.1)
    ground(0, 24, 1.0, 60, T - 0.02, grass, 0.1, M=run2)
    ground(-60, 60, YS - 60, YS + 40, G, path, 0.05)

    def house(p, prefix, x, y, z, rot):
        obs, cx = S.group(os.path.join(ART, p), prefix)
        S.put(obs, at(x, y, z, rot) @ Matrix.Translation((-cx, 0, 0)))
    if '1' in shots or '2' in shots or 'l' in shots:
        house('dom-patrycjusza/v3.glb', 'pat', -20, 22, T, 0)
        house('kamienice/v3.glb', 'tnw', 6, 26, T, 30)
        house('kamienice/v3.glb', 't3f', -46, 20, T, 0)
    coat, skin = S.flat('coat', '#2A3A5C'), S.flat('skin', '#B99A80')
    for x, y, z in ((-12.5, -7.5, G), (-13, 4.0, T), (14.0 if v == 'v3' else 9.5, YS - 4.5, G)):
        for m, c, d in ((coat, (0, 0, 1.0), (1.4, 0.8, 2.0)), (coat, (0, 0, 2.95), (1.8, 1.0, 1.9)), (skin, (0, 0, 4.45), (1.0, 1.0, 1.1))):
            b = bmesh.new()
            bmesh.ops.create_cube(b, size=1.0)
            bmesh.ops.scale(b, vec=Vector(d), verts=b.verts)
            bmesh.ops.translate(b, vec=Vector(c) + Vector((x, y, z)), verts=b.verts)
            S.mesh(b, m, 'npc')
    rr = random.Random(5)
    pines = [S.flat(f'p{i}', c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    spots = [(rr.uniform(28, 100), rr.uniform(-4, 60)) for _ in range(26)] + [(rr.uniform(-120, 90), rr.uniform(64, 110)) for _ in range(30)]
    for x, y in spots:
        h = rr.uniform(15, 25)
        b = bmesh.new()
        for k in range(3):
            q = bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * (0.27 - k * 0.06), radius2=0.05, depth=h * 0.42)
            bmesh.ops.translate(b, vec=Vector((x, y, (G if x > 28 and y < 62 else 8) + h * (0.25 + k * 0.22))), verts=q['verts'])
        S.mesh(b, rr.choice(pines), 'pine')
    peak, snow = S.flat('peak', '#4A5874'), S.flat('snow', '#C9D3E2', 0.8)
    for k in range(14):
        a = math.radians(-95 + k * 14 + rr.uniform(-5, 5))
        d, h = rr.uniform(400, 540), rr.uniform(230, 350)
        for m, r0, dz, hh in ((peak, h * 0.8, h / 2 - 30, h), (snow, h * 0.25, h - 30 - h * 0.15, h * 0.3)):
            b = bmesh.new()
            bmesh.ops.create_cone(b, cap_ends=False, segments=7, radius1=r0, radius2=0.0, depth=hh)
            bmesh.ops.translate(b, vec=Vector((d * math.sin(a) - 10, d * math.cos(a), dz)), verts=b.verts)
            S.mesh(b, m, 'peak')
    S.light('SUN', (0, 0, 0), 2.7, (1.0, 0.77, 0.6), (math.radians(52), 0, math.radians(-38)))
    S.light('SUN', (0, 0, 0), 0.8, (0.55, 0.63, 0.9), (math.radians(35), 0, math.radians(60)))
    S.world('#5A6684', '#18203A', '#6E7088')
    cam = S.camera()
    S.cycles(samples, 1280, 800, pct)
    SHOTS = {
        '1': ((4.0, -36.0, 7.2), (-10.5, 0.0, 12.4), 20),
        '2': ((-22.0, -16.5, 6.0), (-11.5, 0.0, 10.6), 20),
        '3': ((-2.0, YS - 46.0, 13.0), (-2.0, YS, 11.2), 33),
        'A': ((-26.0, YS - 14.0, 7.0), (-26.0, YS, 9.0), 20),  # v3's modules, close
        'B': ((-10.0, YS - 16.0, 8.0), (-10.0, YS, 11.0), 20),
        'C': ((6.0, YS - 16.0, 8.0), (6.0, YS, 11.0), 20),
        'N': ((15.0, YS - 13.0, 7.0), (21.0, YS, 9.0), 20),
        'c': ((4.0, -17.0, 8.0), (0.0, -1.0, 11.0), 22),       # the corner
        'l': ((-38.0, -20.0, 7.0), (-36.0, 0.0, 11.0), 20),    # the end by the terrace wall
        'b': ((-6.0, -13.0, 8.0), (-6.0, 0.0, 9.0), 20),
        't': ((-33.0, 9.0, 23.5), (-14.0, 0.0, 18.5), 22),    # from the terrace
        'o': ((-10.0, -45.0, 48.0), (-8.0, 0.0, 10.0), 26),
    }
    if v == 'v3':
        SHOTS['3'] = ((-3.0, YS - 58.0, 13.0), (-3.0, YS, 10.6), 33)
    sc.render.threads_mode, sc.render.threads = 'FIXED', 2
    for s in shots.split(','):
        eye, tgt, lens = SHOTS[s]
        cam.location = eye
        cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        sc.view_settings.exposure = 0.55
        sc.render.filepath = os.path.join(HERE, f'{v}_{s}.png') if s in '123' and pct == 100 else f'/tmp/skz_{v}_{s}.png'
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[1] if len(a) > 1 else '1,2,3', int(a[2]) if len(a) > 2 else 24, int(a[3]) if len(a) > 3 else 100)
