"""Render scenes for miasto.mur-brama (used by build.py render N). Never exported: terrain, grass, pines, peaks,
houses, lights. Style C: navy dusk sky, low weak 255,170,120 sun, warm Neon lights, light mist."""
import bpy, math, random, os
import numpy as np
from mathutils import Vector, Matrix

B = None
PARTS = {}
NEON_LIGHTS = {}
EXPOSURE = 0.0


def lin(h):
    return B.srgb(h)[:3]


# ---------------------------------------------------------------- placing parts
def place(name, x, y, z, rot, sx=1.0):
    objs = PARTS[name][0]
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Diagonal((sx, 1, 1, 1))
    for o in objs:
        c = bpy.data.objects.new(o.name + '_i', o.data)
        bpy.context.scene.collection.objects.link(c)
        c.matrix_world = M
    for p in NEON_LIGHTS.get(name, []):
        add_point(M @ Vector(p[0]), p[1])


def add_point(pos, energy):
    ld = bpy.data.lights.new('neon', 'POINT')
    ld.energy = energy
    ld.color = (1.0, 0.73, 0.43)
    ld.shadow_soft_size = 0.4
    lo = bpy.data.objects.new('neon', ld)
    lo.location = pos
    bpy.context.scene.collection.objects.link(lo)


def neon_clusters(name):
    out = []
    for o in PARTS[name][0]:
        if '_ogien__' not in o.name:
            continue
        cells = {}
        for v in o.data.vertices:
            k = (round(v.co.x / 4), round(v.co.y / 4), round(v.co.z / 4))
            cells.setdefault(k, []).append(v.co.copy())
        for pts in cells.values():
            c = sum(pts, Vector()) / len(pts)
            out.append((tuple(c), 60.0 + 6.0 * len(pts)))
    return out


# ---------------------------------------------------------------- wall chain
SEGS = []  # (x0, y0, z0, x1, y1, z1, nx, ny)


def chain(start, heading, items, left):
    p = Vector((start[0], start[1]))
    z = 0.0
    th = heading
    for it in items:
        kind = it[0]
        d = Vector((math.cos(th), math.sin(th)))
        nrm = Vector((d.y, -d.x)) if left else Vector((-d.y, d.x))
        rot = th + (math.pi if left else 0.0)
        if kind == 'a':
            s = it[1]
            Lw = 16 * s
            c = p + d * Lw / 2
            place('a_odcinek', c.x, c.y, z, rot, s)
            q = p + d * Lw
            SEGS.append((p.x, p.y, z, q.x, q.y, z, nrm.x, nrm.y))
            p = q
        elif kind == 'b':
            c = p + d * 8
            place('b_schodkowy_lustro' if left else 'b_schodkowy', c.x, c.y, z, rot)
            q = p + d * 16
            SEGS.append((p.x, p.y, z, q.x, q.y, z + 8, nrm.x, nrm.y))
            p = q
            z += 8
        else:
            turn = math.radians(it[1])
            r = 5.5
            c = p + d * r
            th2 = th + turn
            d2 = Vector((math.cos(th2), math.sin(th2)))
            avg = (th + th2) / 2
            place('c_baszta' if kind == 'c' else 'd_wieza', c.x, c.y, z, avg + (math.pi if left else 0.0))
            SEGS.append((p.x, p.y, z, c.x, c.y, z, nrm.x, nrm.y))
            q = c + d2 * r
            n2 = Vector((d2.y, -d2.x)) if left else Vector((-d2.y, d2.x))
            SEGS.append((c.x, c.y, z, q.x, q.y, z, n2.x, n2.y))
            p = q
            th = th2


def wall_layout():
    place('e_brama', 0, 0, 0, 0)
    place('e2_rampa', 0, 0, 0, 0)
    SEGS.append((-20, 0, 0, 20, 0, 0, 0, 1))
    chain((20, 0), 0.0, [('a', 1.0), ('b',), ('c', -28), ('b',), ('a', 1.2), ('d', -22), ('b',), ('a', 1.0),
                         ('c', -30), ('a', 1.4), ('b',)], left=False)
    chain((-20, 0), math.pi, [('a', 0.8), ('b',), ('d', 26), ('b',), ('a', 1.3), ('c', 30), ('b',), ('a', 1.2),
                              ('c', 24), ('b',)], left=True)


# ---------------------------------------------------------------- terrain
def road_z(y):
    if y < 4.5:
        return 0.0
    if y < 26.0:
        return -6.5 * (y - 4.5) / 21.5
    return -6.5 - 0.17 * (y - 26.0)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def height(X, Y):
    S = np.array(SEGS)
    best = np.full(X.shape, 1e9)
    hl = np.zeros(X.shape)
    dd = np.zeros(X.shape)
    wsum = np.zeros(X.shape)
    hsum = np.zeros(X.shape)
    for s in S:
        ax, ay, az, bx, by, bz, nx, ny = s
        vx, vy = bx - ax, by - ay
        L2 = vx * vx + vy * vy
        t = np.clip(((X - ax) * vx + (Y - ay) * vy) / L2, 0, 1)
        px, py = ax + vx * t, ay + vy * t
        dist = np.hypot(X - px, Y - py)
        sd = (X - px) * nx + (Y - py) * ny
        wgt = 1.0 / (dist + 1.0) ** 3
        wsum += wgt
        hsum += wgt * (az + (bz - az) * t)
        m = dist < best
        best = np.where(m, dist, best)
        hl = np.where(m, az + (bz - az) * t, hl)
        dd = np.where(m, np.where(np.abs(sd) > 1e-6, np.sign(sd), 1.0) * dist, dd)
    hl = hsum / wsum
    noise = (2.2 * np.sin(X * 0.045 + 1.3) * np.cos(Y * 0.038 - 0.7) + 1.4 * np.sin(X * 0.11 + Y * 0.07)
             + 0.8 * np.cos(X * 0.19 - Y * 0.15) + 3.0 * np.sin(X * 0.017 - 2.0) * np.sin(Y * 0.021 + 0.5))
    far = smooth(6, 22, np.abs(dd))
    out_h = hl - 0.27 * np.maximum(0, dd - 5) * (1 + 0.3 * np.sin(X * 0.03))
    in_h = hl + 0.07 * np.maximum(0, -dd - 7)
    h = np.where(dd > 0, out_h, in_h) + noise * far
    rr = np.hypot(X * 0.8, (Y - 40) * 0.6)
    h = h + 0.0035 * np.maximum(0, rr - 120) ** 2
    # ground under the gate terrace
    terr = (np.abs(X) < 24) & (Y < 6) & (Y > -16)
    h = np.where(terr, np.minimum(h, 0.0) * 0 + 0.0 * h, h)
    # road corridor (ramp + road down the hill)
    rz = np.vectorize(road_z)(Y)
    w = smooth(7.5, 17, np.abs(X))
    side = np.where(np.abs(X) < 9, rz - np.where((Y > 5) & (Y < 26), 0.0, 0.0), rz)
    hr = np.where((Y > 4.5) & (Y < 26) & (np.abs(X) < 9.5), rz - 3.0, rz)
    h = np.where(Y > 3, hr * (1 - w) + h * w, h)
    return h, dd


def terrain():
    xs = np.arange(-300, 301, 2.5)
    ys = np.arange(-260, 340, 2.5)
    X, Y = np.meshgrid(xs, ys)
    Hh, D = height(X, Y)
    nx, ny = len(xs), len(ys)
    verts = [(float(X[j, i]), float(Y[j, i]), float(Hh[j, i])) for j in range(ny) for i in range(nx)]
    faces, mats = [], []
    rng = random.Random(5)
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            faces.append((a, a + 1, a + nx + 1, a + nx))
            zs = (Hh[j, i], Hh[j, i + 1], Hh[j + 1, i], Hh[j + 1, i + 1])
            slope = (max(zs) - min(zs)) / 2.5
            xc, yc = X[j, i] + 1, Y[j, i] + 1
            if abs(xc) < 7.5 and yc > 25:
                mats.append(3)
            elif slope > 1.05:
                mats.append(4)
            elif abs(D[j, i]) < 3.5:
                mats.append(5)
            else:
                mats.append(rng.choice((0, 0, 1, 2)))
    me = bpy.data.meshes.new('teren')
    me.from_pydata(verts, [], faces)
    for k in ('trawa', 'trawa2', 'trawa3', 'bruk', 'rock', 'ziemia'):
        me.materials.append(B.mat(k))
    for p, m in zip(me.polygons, mats):
        p.material_index = m
    ob = bpy.data.objects.new('teren', me)
    bpy.context.scene.collection.objects.link(ob)
    return Hh, D, X, Y


def grass_and_props(n_tufts=9000):
    rng = random.Random(9)
    P = np.array([(rng.uniform(-165, 165), rng.uniform(-135, 250)) for _ in range(n_tufts * 2)])
    Hh, D = height(P[:, 0], P[:, 1])
    g = B.Geo('trawa')
    cnt = 0
    for k in range(len(P)):
        x, y = P[k]
        if abs(D[k]) < 5.5 or (abs(x) < 10 and y > 3) or (abs(x) < 26 and -18 < y < 8):
            continue
        z = Hh[k]
        key = rng.choice(('trawa', 'trawa2', 'trawa3', 'trawa'))
        for b in range(4):
            a = rng.uniform(0, math.pi * 2)
            hgt = rng.uniform(1.0, 2.3)
            lean = rng.uniform(0.2, 0.7)
            bx, by = x + math.cos(a) * 0.3, y + math.sin(a) * 0.3
            px, py = -math.sin(a) * 0.16, math.cos(a) * 0.16
            tip = (bx + math.cos(a) * lean, by + math.sin(a) * lean, z + hgt)
            g.poly(key, [(bx - px, by - py, z - 0.1), (bx + px, by + py, z - 0.1), tip])
            g.poly(key, [(bx + px, by + py, z - 0.1), (bx - px, by - py, z - 0.1), tip])
        cnt += 1
        if cnt >= n_tufts:
            break
    # rocks on slopes
    for k in range(70):
        x, y = rng.uniform(-150, 150), rng.uniform(-60, 200)
        h, d = height(np.array([x]), np.array([y]))
        if abs(d[0]) < 7 or (abs(x) < 12 and y > 0):
            continue
        s = rng.uniform(1.5, 5)
        B.rock(g, rng, (x, y), s, s * rng.uniform(0.6, 1.0), h[0] - 1.5, h[0] + s * rng.uniform(0.4, 0.9), rot=rng.uniform(0, 6))
    # pines in clumps
    clumps = [(-75, 55, 9), (85, 45, 8), (-120, 10, 10), (125, -15, 9), (60, 120, 7), (-55, 130, 8), (-140, 90, 8),
              (145, 95, 8), (30, 175, 6), (-100, -70, 9), (110, -80, 9), (-25, 210, 6), (-200, -40, 14), (205, -50, 14),
              (-230, 120, 12), (230, 140, 12), (-170, -150, 14), (175, -160, 14), (0, -190, 12), (-90, -170, 10), (95, -175, 10)]
    for cx, cy, nn in clumps:
        for t in range(nn):
            x, y = cx + rng.gauss(0, 11), cy + rng.gauss(0, 11)
            h, d = height(np.array([x]), np.array([y]))
            if abs(d[0]) < 10 or (abs(x) < 14 and y > 0):
                continue
            pine(g, rng, x, y, h[0], rng.uniform(16, 30))
    # town houses behind the wall (warm windows)
    for (x, y, rot) in ((-32, -26, 0.1), (-8, -30, -0.05), (16, -27, 0.08), (36, -34, -0.3), (-52, -40, 0.35),
                        (2, -48, 0.0), (-24, -52, 0.2), (28, -55, -0.15), (55, -58, -0.4), (-46, -68, 0.3)):
        h, d = height(np.array([x]), np.array([y]))
        house(g, rng, x, y, h[0], rot)
    me_objs = g.build(bpy.context.scene.collection)
    return g


def pine(g, rng, x, y, z, h):
    B.prism(g, 'drewno', B.circle(x, y, 0.5, 5), z - 0.5, z + h * 0.25)
    key = rng.choice(('sosna1', 'sosna2', 'sosna3'))
    r = h * 0.24
    for k in range(4):
        z0 = z + h * (0.15 + 0.2 * k)
        rr = r * (1 - 0.2 * k)
        B.cone(g, key, (x, y), rr, z0, z0 + h * 0.38, n=7, a0=rng.uniform(0, 1))


def house(g, rng, x, y, z, rot):
    g.push(Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, 'Z'))
    w, d, hh = rng.uniform(9, 13), rng.uniform(8, 10), rng.uniform(13, 17)
    B.box(g, 'k_dark', -w / 2 - 0.3, w / 2 + 0.3, -d / 2 - 0.3, d / 2 + 0.3, -3, 3.5)
    B.box(g, 'tynk', -w / 2, w / 2, -d / 2, d / 2, 3.5, hh)
    for side in (1, -1):
        for xx in (-w / 4, w / 4):
            for zz in (5.5, 10.5):
                lit = rng.random() < 0.6
                yy = side * (d / 2 + 0.05)
                pts = [(xx - 0.8, yy, zz), (xx + 0.8, yy, zz), (xx + 0.8, yy, zz + 2.0), (xx - 0.8, yy, zz + 2.0)]
                g.poly('ogien' if lit else 'drewno', pts[::-1] if side > 0 else pts)
    B.roof_plane(g, (w / 2 + 1.5, d / 2 + 1.8, hh), (-w / 2 - 1.5, d / 2 + 1.8, hh), (w / 2 + 1.5, 0, hh + 7), (-w / 2 - 1.5, 0, hh + 7), key=rng.choice(('dach', 'dach2')), bands=4)
    B.roof_plane(g, (-w / 2 - 1.5, -d / 2 - 1.8, hh), (w / 2 + 1.5, -d / 2 - 1.8, hh), (-w / 2 - 1.5, 0, hh + 7), (w / 2 + 1.5, 0, hh + 7), key='dach', bands=4)
    for xs in (-w / 2, w / 2):
        pts = [(xs, -d / 2, hh), (xs, d / 2, hh), (xs, 0, hh + 7)]
        g.poly('tynk', pts if xs > 0 else pts[::-1])
    B.box(g, 'k_dark', w / 4 - 0.7, w / 4 + 0.7, -0.7, 0.7, hh + 2, hh + 9)
    g.pop()


def peaks():
    g = B.Geo('gory')
    rng = random.Random(3)
    for k in range(13):
        x = -900 + 150 * k + rng.uniform(-50, 50)
        y = -520 - rng.uniform(0, 260)
        h = rng.uniform(280, 560)
        r = h * rng.uniform(0.5, 0.7)
        n = 7
        rings = [(r, -20), (r * 0.55, h * 0.4), (r * 0.25, h * 0.72)]
        pts = []
        for rr, zz in rings:
            pts.append([(x + rr * rng.uniform(0.6, 1.3) * math.cos(2 * math.pi * i / n + rng.uniform(-0.2, 0.2)),
                         y + rr * rng.uniform(0.6, 1.3) * math.sin(2 * math.pi * i / n + rng.uniform(-0.2, 0.2)),
                         zz + rng.uniform(-20, 20)) for i in range(n)])
        apex = (x + rng.uniform(-20, 20), y + rng.uniform(-20, 20), h)
        for a in range(2):
            for i in range(n):
                j = (i + 1) % n
                zc = (pts[a][i][2] + pts[a + 1][i][2]) / 2
                key = 'snieg' if zc > max(235, 0.62 * h) and rng.random() < 0.85 else 'gory'
                g.poly(key, [pts[a][i], pts[a][j], pts[a + 1][j], pts[a + 1][i]])
        for i in range(n):
            j = (i + 1) % n
            g.poly('snieg' if h > 235 else 'gory', [pts[2][i], pts[2][j], apex])
    # forested foothills
    g.build(bpy.context.scene.collection)


# ---------------------------------------------------------------- world, lights, camera
def world(dusk=True):
    w = bpy.data.worlds.new('w')
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    nt.links.new(bg.outputs[0], out.inputs[0])
    if not dusk:
        bg.inputs[0].default_value = (*lin('D9DDE4'), 1)
        bg.inputs[1].default_value = 1.0
        return
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs[2], ramp.inputs[0])
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*lin('46557A'), 1)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (*lin('1A2236'), 1)
    e = ramp.color_ramp.elements.new(0.08)
    e.color = (*lin('3A4A6A'), 1)
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 2.2


def sun(dir_to_sun, energy, color=(1.0, 0.667, 0.47)):
    ld = bpy.data.lights.new('sun', 'SUN')
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(2)
    o = bpy.data.objects.new('sun', ld)
    bpy.context.scene.collection.objects.link(o)
    v = Vector(dir_to_sun).normalized()
    o.rotation_euler = (-v).to_track_quat('-Z', 'Y').to_euler()


def mist(density=0.0012):
    me = bpy.data.meshes.new('mist')
    s = 1500
    me.from_pydata([(-s, -s, -60), (s, -s, -60), (s, s, -60), (-s, s, -60), (-s, -s, 700), (s, -s, 700), (s, s, 700), (-s, s, 700)], [],
                   [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    m = bpy.data.materials.new('mist')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    vol = nt.nodes.new('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = (*lin('8294B9'), 1)
    vol.inputs['Density'].default_value = density
    nt.links.new(vol.outputs[0], out.inputs['Volume'])
    me.materials.append(m)
    o = bpy.data.objects.new('mist', me)
    bpy.context.scene.collection.objects.link(o)


def camera(loc, target, lens=30, ortho=None):
    cd = bpy.data.cameras.new('cam')
    cd.lens = lens
    cd.clip_end = 5000
    if ortho:
        cd.type = 'ORTHO'
        cd.ortho_scale = ortho
    o = bpy.data.objects.new('cam', cd)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = o


def setup_render(path, samples=32, scale=100):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.cycles.max_bounces = 4
    sc.cycles.volume_bounces = 0
    sc.cycles.volume_step_rate = 4.0
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = scale
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = EXPOSURE
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = path


def render(n, build_module, scale=100, samples=32):
    global B
    B = build_module
    B.reset()
    src = bpy.data.collections.new('src')
    bpy.context.scene.collection.children.link(src)
    PARTS.update(B.build_parts(src))
    for name in PARTS:
        NEON_LIGHTS[name] = neon_clusters(name)
    src.hide_render = True
    src.hide_viewport = True
    out = os.path.join(B.HERE, f'{B.VER}_{n}.png')
    global EXPOSURE
    EXPOSURE = {1: 0.6, 2: 1.05}.get(n, 0.0)
    if n in (1, 2):
        wall_layout()
        terrain()
        grass_and_props(9000 if n == 1 else 7000)
        peaks()
        world(True)
        sun((0.75, 0.55, 0.16), 5.0)
        mist(0.0011)
        if n == 1:
            camera((-9.0, 92.0, road_z(92.0) + 6.0), (3.0, 0.0, 16.0), lens=24)
        else:
            camera((-40.0, 135.0, 112.0), (38.0, -20.0, 12.0), lens=27)
    else:
        world(False)
        sun((0.35, 0.8, 0.6), 3.0, color=(1, 1, 1))
        xs = {'a_odcinek': 78, 'b_schodkowy': 56, 'c_baszta': 30, 'd_wieza': 4, 'e_brama': -40}
        for k, x in xs.items():
            place(k, x, 0, 0, 0)
        place('e2_rampa', -40, 0, 0, 0)
        g = B.Geo('podloga')
        g.poly('tlo', [(-200, -100, -10.3), (200, -100, -10.3), (200, 200, -10.3), (-200, 200, -10.3)])
        g.build(bpy.context.scene.collection)
        camera((10.0, 210.0, 70.0), (10.0, 0.0, 16.0), ortho=168)
    setup_render(out, samples, scale)
    bpy.ops.render.render(write_still=True)
    print('RENDERED', out)
