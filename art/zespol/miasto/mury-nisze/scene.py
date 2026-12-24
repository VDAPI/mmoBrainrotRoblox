"""Renders for miasto.mury-nisze (never exported). Helpers and the walls come from ../mur-oporowy.

    python3 scene.py <shot,shot,...> [samples] [pct]   -> /tmp/mni_<shot>.png   (a shot ending in "d" is by day)
"""
import bpy, bmesh, importlib.util, math, os, random, sys
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
WALL = os.path.join(HERE, '..', 'mur-oporowy')
sp = importlib.util.spec_from_file_location('wall_scene', os.path.join(WALL, 'scene.py'))
W = importlib.util.module_from_spec(sp)
sp.loader.exec_module(W)
RX = 200.0                 # the rocks' place in the scene, clear of the wall
H = 13.5
SHOTS = {                  # eye, target, lens
    'wall': ((-7, -33, 6.2), (2.5, 0, 6.4), 23), 'niche': ((-6.5, -15.5, 5.6), (0, -1, 6.2), 27), 'ram': ((2.6, -8.6, 5.6), (0, -1, 5.2), 34),
    'ban': ((15.5, -14.5, 5.5), (20.9, 0, 7.0), 27), 'banside': ((28.0, -6.5, 5.5), (20.9, -0.5, 6.5), 26),
    'nside': ((13.5, -6.5, 6.0), (0, -1.5, 6), 26), 'top': ((-8, -14, 19), (0, -1, 6), 26),
    'rock': ((RX - 14, -34, 6.0), (RX + 2, 0, 6.8), 22), 'rclose': ((RX - 9, -17, 5.6), (RX - 3, 0, 6.5), 24),
    'rjoint': ((RX + 12, -15, 5.6), (RX + 12, 0, 6.5), 24), 'rtop': ((RX - 6, -20, 24), (RX, -1, 5), 24), 'rend': ((RX + 52, -20, 5.6), (RX + 32, -2, 6.0), 24), 'old': ((RX, 62, 6), (RX, 100, 9), 24),
}


def main(shots, samples, pct):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    glb = lambda n: W.glb(os.path.join(HERE, n + '.glb'))
    T = lambda x, y, z=0.0: Matrix.Translation((x, y, z))
    s = H / 12.0
    mid = W.glb(os.path.join(WALL, 'v3_sredni_22.glb'))
    for i, x in enumerate((-44.0, -22.0, 0.0, 22.0, 44.0)):
        W.put(mid, T(x + 11, 0.0012 * (i % 3), 0.0012 * (i % 3)) @ Matrix.Diagonal((23.2 / 22, s, s, 1)))
    face = -1.25 * s
    W.put(glb('city_retain_niche_01'), T(0, face))
    ban = glb('city_retain_banner_01')
    for x in (-22.0, 22.0):
        W.put(ban, T(x, face, 0.62))
    rock = glb('city_cliff_rock_01')
    for i in (-1, 0, 1):
        W.put(rock, T(RX + 24 * i, 0, 0.0))
    if 'old' in ','.join(shots):
        for i, m in enumerate('cab'):
            W.put(W.glb(os.path.join(HERE, '..', 'skala-zamkowa', f'v3_{m}.glb')), T(RX - 12 + 12 * i, 100))

    def ground(x0, x1, y0, y1, z, m, wob=0.12):
        b = bmesh.new()
        nx, ny = int((x1 - x0) / 2), max(1, int((y1 - y0) / 2))
        g = [[b.verts.new((x0 + 2 * i, y0 + (y1 - y0) * j / ny, z + wob * noise.noise(Vector((i * 0.7 + x0, j * 0.7, z))))) for j in range(ny + 1)] for i in range(nx + 1)]
        for i in range(nx):
            for j in range(ny):
                b.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))
        W.mesh(b, m, 'ground')
    grass = W.flat('grass', '#46603A', 1.0, g=(0.8, 0.65, 1.2, 0.4))
    pave = W.flat('pave', '#6A6662', 0.95, g=(1.3, 0.6, 1.15, 0.5))
    ground(-80, 80, -8, 1.0, 0.0, grass)
    ground(-80, 80, -60, -8, 0.02, pave)
    ground(-80, 80, 0.8, 60, H - 0.15, grass)
    ground(RX - 80, RX + 80, -60, 130, 0.0, grass)
    ground(RX - 36, RX + 36, -0.4, 40, 12.4, grass, 0.4)
    coat, skin = W.flat('coat', '#2A3A5C'), W.flat('skin', '#B99A80')
    for x, y in ((7.6, -4.6), (16.6, -3.6), (RX - 3.0, -7.4), (RX + 14.5, -7.2), (RX, 92)):      # 5 studs tall
        for m, c, d in ((coat, (0, 0, 1.0), (1.4, 0.8, 2.0)), (coat, (0, 0, 2.95), (1.9, 0.9, 1.9)), (skin, (0, 0, 4.45), (1.0, 1.0, 1.1))):
            b = bmesh.new()
            bmesh.ops.create_cube(b, size=1.0)
            bmesh.ops.scale(b, vec=Vector(d), verts=b.verts)
            bmesh.ops.translate(b, vec=Vector(c) + Vector((x, y, 0)), verts=b.verts)
            W.mesh(b, m, 'npc')
    rr = random.Random(5)
    pines = [W.flat(f'p{i}', c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    for i in range(70):
        x, y, h = rr.uniform(-90, 90) + (RX if i % 2 else 0), rr.uniform(18, 60), rr.uniform(12, 20)
        if i % 2 and y > 45:
            continue
        b = bmesh.new()
        for k in range(3):
            q = bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * (0.3 - k * 0.07), radius2=0.05, depth=h * 0.42)
            bmesh.ops.translate(b, vec=Vector((x, y, 12.5 + h * (0.2 + k * 0.22))), verts=q['verts'])
        W.mesh(b, rr.choice(pines), 'pine')
    cam = W.camera()
    W.cycles(samples, 1280, 800, pct)
    lamps = []

    def dress(day):
        for o in lamps:
            bpy.data.objects.remove(o)
        lamps.clear()
        if day:
            lamps.append(W.light('SUN', (0, 0, 0), 3.4, (1.0, 0.95, 0.86), (math.radians(46), 0, math.radians(-38))))
            W.world('#9FB2C8', '#5E86B8', '#B4C4D6')
        else:
            lamps.append(W.light('SUN', (0, 0, 0), 2.0, (1.0, 0.77, 0.6), (math.radians(52), 0, math.radians(-34))))
            lamps.append(W.light('SUN', (0, 0, 0), 0.8, (0.55, 0.63, 0.9), (math.radians(35), 0, math.radians(60))))
            lamps.append(W.light('POINT', (0, face - 3.0, 7.0), 330, (1.0, 0.7, 0.4), size=0.8))       # the niche's one light
            W.world('#5A6684', '#18203A', '#6E7088')
        sc.view_settings.exposure = 0.0 if day else 0.55
    for shot in shots:
        day = shot not in SHOTS
        dress(day)
        eye, tgt, lens = SHOTS[shot[:-1] if day else shot]
        cam.location = eye
        cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        sc.render.filepath = f'/tmp/mni_{shot}.png'
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0].split(','), int(a[1]) if len(a) > 1 else 24, int(a[2]) if len(a) > 2 else 100)
