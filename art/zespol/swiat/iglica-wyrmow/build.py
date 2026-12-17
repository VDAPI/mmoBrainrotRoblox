# Iglica Wyrmów (Lodowe Szczyty) – punkt orientacyjny krainy, lvl 70–100. Wersja v02.
# Szkielet pradawnego wyrma owinięty wokół skalnej iglicy: ogon na śniegu przy bramie, kręgosłup spiralą w górę,
# żebra nad ścieżką, skrzydła z lodowymi błonami, czaszka na szczycie z rykiem w stronę przełęczy.
# Spiralna ścieżka (kamień + drewniana kładka) z latarniami od zrujnowanej bramy do półki z gniazdem.
#   /tmp/bpyenv/bin/python build.py [--no-render] [--ver v02] [--cams 1,2,3] [--pct 50] [--shot3 brama|gniazdo]
# 1 jednostka = 1 stud. Blender Z w górę, GLB eksportowany Y w górę. Środek podstawy (0,0,0) = poziom śniegu ~ -3.
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]
VER = ARGS[ARGS.index('--ver') + 1] if '--ver' in ARGS else 'v02'
RENDER = '--no-render' not in ARGS
CAMS = [int(c) for c in ARGS[ARGS.index('--cams') + 1].split(',')] if '--cams' in ARGS else [1, 2, 3]
PCT = int(ARGS[ARGS.index('--pct') + 1]) if '--pct' in ARGS else 100
SHOT3 = ARGS[ARGS.index('--shot3') + 1] if '--shot3' in ARGS else 'brama'
SAMPLES = int(ARGS[ARGS.index('--samples') + 1]) if '--samples' in ARGS else 28
R = random.Random(70102)
TAU = math.tau

# ---------------------------------------------------------------- akumulatory geometrii (po materiale)
class Acc:
    def __init__(self):
        self.parts = {}            # mat -> [verts, faces]

    def add(self, verts, faces, mat):
        """mat: str albo funkcja(face_idx, normal, center) -> str"""
        for fi, f in enumerate(faces):
            pts = [verts[i] for i in f]
            n = newell(pts)
            c = sum(pts, Vector()) / len(pts)
            m = mat(fi, n, c) if callable(mat) else mat
            vs, fs = self.parts.setdefault(m, [[], []])
            base = len(vs)
            vs.extend(pts)
            fs.append(list(range(base, base + len(pts))))

MODEL = Acc()   # eksportowane
TLO = Acc()     # tło do renderów (nie idzie do GLB)


def newell(pts):
    n = Vector((0, 0, 0))
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))


def orient_out(verts, faces, center):
    out = []
    for f in faces:
        pts = [verts[i] for i in f]
        c = sum(pts, Vector()) / len(pts)
        if newell(pts).dot(c - center) < 0:
            f = list(reversed(f))
        out.append(f)
    return out


def loft(rings, closed=True):
    """rings: lista pierścieni (ta sama liczba wierzchołków, CCW wokół osi kierunku)."""
    verts, faces = [], []
    n = len(rings[0])
    for r in rings:
        verts.extend(r)
    for j in range(len(rings) - 1):
        for i in range(n if closed else n - 1):
            a = j * n + i
            b = j * n + (i + 1) % n
            faces.append([a, b, b + n, a + n])
    return verts, faces


def frame(T):
    T = T.normalized()
    up = Vector((0, 0, 1)) if abs(T.z) < 0.95 else Vector((1, 0, 0))
    N = up.cross(T).normalized()
    B = T.cross(N).normalized()
    return T, N, B


def tube(path, radii, sides=6, flat=(1.0, 1.0), tip=True, roll=0.0):
    """Rura wzdłuż ścieżki; promień radii[j]; ostatni punkt = szpic gdy tip."""
    rings = []
    m = len(path) - (1 if tip else 0)
    for j in range(m):
        T = (path[min(j + 1, len(path) - 1)] - path[max(j - 1, 0)])
        T, N, B = frame(T)
        ring = []
        for i in range(sides):
            a = TAU * i / sides + roll
            ring.append(path[j] + radii[j] * (math.cos(a) * flat[0] * N + math.sin(a) * flat[1] * B))
        rings.append(ring)
    verts, faces = loft(rings)
    if tip:
        t = len(verts)
        verts.append(path[-1])
        base = (m - 1) * sides
        for i in range(sides):
            faces.append([base + i, base + (i + 1) % sides, t])
    # orientacja: od osi ścieżki na zewnątrz
    out = []
    for f in faces:
        pts = [verts[i] for i in f]
        c = sum(pts, Vector()) / len(pts)
        jj = min(f) // sides
        ref = path[min(jj, len(path) - 1)]
        refn = path[min(jj + 1, len(path) - 1)]
        mid = (ref + refn) / 2
        if newell(pts).dot(c - mid) < 0:
            f = list(reversed(f))
        out.append(f)
    return verts, out


def box(center, size, rot_z=0.0, tilt=(0.0, 0.0), taper=1.0):
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    vs = []
    for z in (-sz, sz):
        k = taper if z > 0 else 1.0
        for x, y in ((-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy)):
            vs.append(Vector((x * k, y * k, z)))
    out = []
    for v in vs:
        # pochylenie i obrót
        x, y, z = v
        cx, sxn = math.cos(tilt[0]), math.sin(tilt[0])
        y, z = y * cx - z * sxn, y * sxn + z * cx
        cy, syn = math.cos(tilt[1]), math.sin(tilt[1])
        x, z = x * cy + z * syn, -x * syn + z * cy
        c, s = math.cos(rot_z), math.sin(rot_z)
        x, y = x * c - y * s, x * s + y * c
        out.append(Vector((x, y, z)) + Vector(center))
    faces = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    return out, orient_out(out, faces, Vector(center))


def ellipsoid(center, rad, nu=10, nv=7):
    vs = [Vector(center) + Vector((0, 0, -rad[2]))]
    for j in range(1, nv):
        ph = math.pi * j / nv - math.pi / 2
        for i in range(nu):
            a = TAU * i / nu
            vs.append(Vector(center) + Vector((math.cos(ph) * math.cos(a) * rad[0],
                                               math.cos(ph) * math.sin(a) * rad[1],
                                               math.sin(ph) * rad[2])))
    vs.append(Vector(center) + Vector((0, 0, rad[2])))
    top = len(vs) - 1
    faces = []
    for i in range(nu):
        faces.append([0, 1 + (i + 1) % nu, 1 + i])
    for j in range(nv - 2):
        for i in range(nu):
            a = 1 + j * nu + i
            b = 1 + j * nu + (i + 1) % nu
            faces.append([a, b, b + nu, a + nu])
    base = 1 + (nv - 2) * nu
    for i in range(nu):
        faces.append([base + i, base + (i + 1) % nu, top])
    return vs, orient_out(vs, faces, Vector(center))


def axis(z):
    """Oś iglicy lekko pochylona ku przełęczy (-Y) i w bok – mniej „wieży”, więcej turni."""
    t = max(0.0, z) / 250
    return Vector((7 * math.sin(t * 2.4), -16 * t ** 1.6, 0))


def polar(r, a, z):
    return Vector((r * math.cos(a), r * math.sin(a), z)) + axis(z)


# ---------------------------------------------------------------- sigile (wymyślone, smocze „oko wyrma”)
SIGIL = [
    # łuki oka
    [(0, 1.0)] + [(-0.62 * math.sin(math.pi * k / 6), 1.0 - 2.0 * k / 6) for k in range(1, 6)] + [(0, -1.0)],
    [(0, 1.0)] + [(0.62 * math.sin(math.pi * k / 6), 1.0 - 2.0 * k / 6) for k in range(1, 6)] + [(0, -1.0)],
    [(0, 0.55), (0, -0.55)],                       # źrenica
    [(-0.3, 0.86), (-0.62, 1.15), (-0.95, 1.2)],   # rogi
    [(0.3, 0.86), (0.62, 1.15), (0.95, 1.2)],
    [(-0.22, -0.98), (-0.62, -1.42)],              # trzy pazury
    [(0, -1.08), (0, -1.55)],
    [(0.22, -0.98), (0.62, -1.42)],
    [(-0.78, 0.32), (-1.08, 0.0), (-0.78, -0.32)],  # skrzydła
    [(0.78, 0.32), (1.08, 0.0), (0.78, -0.32)],
]


def sigil(center, normal, up, scale, width=0.16, depth=0.35, mat='lod_blask'):
    n = normal.normalized()
    u = (up - n * up.dot(n)).normalized()
    w = u.cross(n)
    for stroke in SIGIL:
        for (x0, y0), (x1, y1) in zip(stroke, stroke[1:]):
            p0 = center + (x0 * w + y0 * u) * scale
            p1 = center + (x1 * w + y1 * u) * scale
            d = (p1 - p0)
            L = d.length + width * scale
            mid = (p0 + p1) / 2
            dn = d.normalized()
            side = n.cross(dn).normalized() * width * scale / 2
            along = dn * L / 2
            vs = []
            for dd in (0, depth * scale):
                for sa, ss in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    vs.append(mid + along * sa + side * ss + n * (dd - 0.05 * scale))
            faces = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
            MODEL.add(vs, orient_out(vs, faces, mid + n * depth * scale * 0.4), mat)


# ---------------------------------------------------------------- materiały
def lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


MATDEF = {  # nazwa: (kolor, chropowatość, emisja, siła, metal[, alfa])
    'skala': ('#7B726A', 0.9, None, 0, 0),          # ciepły granit
    'skala_ciemna': ('#5C554F', 0.92, None, 0, 0),
    'snieg': ('#E2E8F0', 0.7, None, 0, 0),
    'kosc': ('#D8CBAA', 0.7, None, 0, 0),           # kość wyrma (kość słoniowa)
    'kosc_ciemna': ('#A39374', 0.75, None, 0, 0),
    'lod': ('#8ECDE8', 0.12, '#62BDEB', 0.9, 0, 0.6),   # błony skrzydeł, sople (półprzezroczysty)
    'lod_blask': ('#9FE6FF', 0.12, '#5CCBFF', 4.5, 0),   # oczy, kryształy, sigil kamienia
    'bruk': ('#6F675F', 0.9, None, 0, 0),
    'kamien': ('#968D81', 0.85, None, 0, 0),
    'drewno': ('#3E2B1E', 0.85, None, 0, 0),
    'drewno_jasne': ('#6E4F35', 0.8, None, 0, 0),
    'zelazo': ('#2A292B', 0.55, None, 0, 0.7),
    'ogien': ('#FFB35C', 0.5, '#FF9C3A', 16.0, 0),
    'lampa': ('#FFC977', 0.4, '#FFB052', 10.0, 0),
    'plotno': ('#1E2A44', 0.9, None, 0, 0),
    'jajo': ('#CFE1E8', 0.45, '#A6DDF2', 0.35, 0),
    'luska': ('#4D7C93', 0.35, None, 0, 0.35),
    'gniazdo': ('#5A4330', 0.95, None, 0, 0),
    # tło
    't_snieg': ('#D3DDEA', 0.75, None, 0, 0),
    't_skala': ('#4E545B', 0.9, None, 0, 0),
    't_daleka_skala': ('#5D6A86', 0.95, None, 0, 0),
    't_daleki_snieg': ('#AEBBD3', 0.9, None, 0, 0),
    't_sosna': ('#203C2A', 0.9, None, 0, 0),
    't_postac': ('#1A1C23', 0.8, None, 0, 0),
    't_peleryna': ('#6B1F24', 0.8, None, 0, 0),
}


def make_mat(name):
    col, rough, em, es, metal, *al = MATDEF[name]
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*lin(col), 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if em:
        b.inputs['Emission Color'].default_value = (*lin(em), 1)
        b.inputs['Emission Strength'].default_value = es
    if al:
        b.inputs['Alpha'].default_value = al[0]
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            pass
    m.diffuse_color = (*lin(col), al[0] if al else 1)
    return m


def realize(acc, coll, prefix, smooth=('jajo',)):
    objs = []
    for mname, (vs, fs) in sorted(acc.parts.items()):
        me = bpy.data.meshes.new(prefix + mname)
        me.from_pydata([tuple(v) for v in vs], [], fs)
        me.update()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(bpy.data.materials.get(mname) or make_mat(mname))
        for p in me.polygons:
            p.use_smooth = mname in smooth
        ob = bpy.data.objects.new(prefix + mname, me)
        coll.objects.link(ob)
        objs.append(ob)
    return objs


def tri_count(objs):
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)


TLO_H = Acc()


def human(pos, face_a):
    """Sylwetka człowieka 5 studów (skala)."""
    fw = Vector((math.cos(face_a), math.sin(face_a), 0))
    parts = [((0, 0, 1.15), (1.15, 0.6, 2.3)), ((0, 0, 3.15), (1.5, 0.8, 1.9))]
    for off, size in parts:
        v, f = box(pos + Vector(off), size, rot_z=face_a + math.pi / 2)
        TLO_H.add(v, f, 't_postac')
    v, f = ellipsoid(pos + Vector((0, 0, 4.5)), (0.45, 0.45, 0.5), nu=8, nv=5)
    TLO_H.add(v, f, 't_postac')
    v, f = box(pos - fw * 0.45 + Vector((0, 0, 2.5)), (1.6, 0.18, 3.4), rot_z=face_a + math.pi / 2, taper=0.8)
    TLO_H.add(v, f, 't_peleryna')


# ---------------------------------------------------------------- scena, światło, kamery
def setup_world():
    sc = bpy.context.scene
    w = bpy.data.worlds.new('zmierzch')
    sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    # Generated dla świata = kierunek; Z w [-1,1] → mapujemy
    mp = nt.nodes.new('ShaderNodeMapRange')
    mp.inputs['From Min'].default_value = -0.15
    mp.inputs['From Max'].default_value = 1.0
    nt.links.new(sep.outputs['Z'], mp.inputs['Value'])
    nt.links.new(mp.outputs['Result'], ramp.inputs['Fac'])
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (*lin('#C98A72'), 1)
    cr.elements[1].position = 1.0
    cr.elements[1].color = (*lin('#141C33'), 1)
    e = cr.elements.new(0.22)
    e.color = (*lin('#7C7FA6'), 1)
    e2 = cr.elements.new(0.5)
    e2.color = (*lin('#34416A'), 1)
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 1.0
    nt.links.new(bg.outputs[0], out.inputs[0])

    sun = bpy.data.lights.new('slonce', 'SUN')
    sun.energy = 2.6
    sun.color = (1.0, 0.67, 0.47)
    sun.angle = math.radians(3)
    so = bpy.data.objects.new('slonce', sun)
    so.rotation_euler = (math.radians(76), 0, math.radians(-40))
    sc.collection.objects.link(so)
    fill = bpy.data.lights.new('niebo', 'SUN')
    fill.energy = 0.9
    fill.color = (0.55, 0.65, 1.0)
    fo = bpy.data.objects.new('niebo', fill)
    fo.rotation_euler = (math.radians(35), 0, math.radians(150))
    sc.collection.objects.link(fo)


LIGHTS = []   # (pozycja, moc, kolor) – tylko do renderu


def add_point_lights(coll):
    for pos, e, col in LIGHTS:
        L = bpy.data.lights.new('swiatlo', 'POINT')
        L.energy = e
        L.color = col
        L.shadow_soft_size = 1.2
        lo = bpy.data.objects.new('swiatlo', L)
        lo.location = pos
        bpy.context.scene.collection.objects.link(lo)


def setup_render():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 2
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = 100
    try:
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    sc.view_settings.exposure = 0.25
    # mgła odległości przez wolumen świata byłaby droga – zamiast tego glare + mgła w kompozytorze
    try:
        sc.render.use_compositing = True
        sc.render.compositor_device = 'CPU'
        vl = sc.view_layers[0]
        vl.use_pass_mist = True
        sc.world.mist_settings.start = 300
        sc.world.mist_settings.depth = 2800
        sc.world.mist_settings.falloff = 'QUADRATIC'
        ng = bpy.data.node_groups.new('komp', 'CompositorNodeTree')
        sc.compositing_node_group = ng
        rl = ng.nodes.new('CompositorNodeRLayers')
        mix = ng.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.inputs['B'].default_value = (*lin('#5A6890'), 1)
        lt = ng.nodes.new('ShaderNodeMath')
        lt.operation = 'LESS_THAN'
        lt.inputs[1].default_value = 0.995          # niebo (mist=1) zostaje bez mgły
        ng.links.new(rl.outputs['Mist'], lt.inputs[0])
        mul = ng.nodes.new('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        ng.links.new(rl.outputs['Mist'], mul.inputs[0])
        ng.links.new(lt.outputs[0], mul.inputs[1])
        mul2 = ng.nodes.new('ShaderNodeMath')
        mul2.operation = 'MULTIPLY'
        mul2.inputs[1].default_value = 0.75
        ng.links.new(mul.outputs[0], mul2.inputs[0])
        ng.links.new(mul2.outputs[0], mix.inputs['Factor'])
        ng.links.new(rl.outputs['Image'], mix.inputs['A'])
        gl = ng.nodes.new('CompositorNodeGlare')
        ng.links.new(mix.outputs['Result'], gl.inputs['Image'])
        for k, v in (('Threshold', 1.6), ('Strength', 0.55), ('Size', 0.6)):
            if k in gl.inputs:
                gl.inputs[k].default_value = v
        try:
            gl.inputs['Type'].default_value = 'Bloom'
        except Exception:
            try:
                gl.glare_type = 'BLOOM'
            except Exception:
                pass
        ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        go = ng.nodes.new('NodeGroupOutput')
        ng.links.new(gl.outputs['Image'], go.inputs[0])
        print('kompozytor OK')
    except Exception as ex:
        print('kompozytor pominięty:', ex)


def camera(name, loc, target, lens):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 1
    cd.clip_end = 8000
    co = bpy.data.objects.new(name, cd)
    co.location = loc
    d = Vector(target) - Vector(loc)
    co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(co)
    return co


def render(cam, path):
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)



# ---------------------------------------------------------------- tło do renderów
def terrain_h(x, y):
    d = math.hypot(x, y)
    h = 14 * noise.noise(Vector((x / 260, y / 260, 3.1))) + 6 * noise.noise(Vector((x / 90, y / 90, 1.3)))
    t = min(1.0, max(0.0, (d - 175) / 560))
    h -= 150 * (1 - (1 - t) ** 2.2)        # iglica stoi na stromej turni, przełęcz leży niżej
    h += 140 * t * (1 - t) ** 2 * noise.noise(Vector((x / 120, y / 120, 7.7)))   # żebra skalne na zboczu
    h += 0.0004 * max(0, abs(x) - 200) ** 2 * (1 if y < 0 else 0.5)   # zbocza przełęczy
    if d < 175:
        h = -3.5 + 1.2 * noise.noise(Vector((x / 40, y / 40, 2.2)))
    elif d < 215:
        k = (d - 175) / 40
        h = (-3.5) * (1 - k) + h * k
    return h


def build_backdrop():
    # teren: przełęcz opada w stronę kamery (−Y)
    S, G = 3400, 84
    verts, faces = [], []
    for j in range(G + 1):
        for i in range(G + 1):
            x = -S / 2 + S * i / G
            y = -S / 2 + S * j / G + 500
            verts.append(Vector((x, y, terrain_h(x, y))))
    for j in range(G):
        for i in range(G):
            a = j * (G + 1) + i
            faces.append([a, a + 1, a + G + 2, a + G + 1])
    TLO.add(verts, faces, lambda fi, n, c: 't_snieg' if n.z > 0.62 else 't_skala')
    # szczyty
    peaks = [(-520, 520, 300, 330), (480, 650, 360, 300), (-1100, 1300, 470, 520), (950, 1450, 430, 480),
             (-150, 1700, 380, 600), (1500, 700, 330, 420), (-1600, 600, 290, 420), (330, 1150, 280, 300),
             (-620, -620, 160, 230), (640, -560, 190, 240), (-900, -100, 260, 330), (950, 50, 250, 320)]
    for k, (px, py, h, br) in enumerate(peaks):
        far = py > 900
        if far:
            h += 260
            br *= 1.25
        rings = []
        NRp = 16
        levels = [0, 0.3, 0.55, 0.75, 0.9]
        for L in levels:
            ring = []
            for i in range(NRp):
                a = TAU * i / NRp
                n = noise.noise(Vector((math.cos(a) * 2 + k, math.sin(a) * 2, L * 3)))
                rr = br * (1 - L) ** 1.1 * (1 + 0.28 * n)
                ring.append(Vector((px + rr * math.cos(a), py + rr * math.sin(a), -190 + h * L + n * 12)))
            rings.append(ring)
        v, f = loft(rings)
        t = len(v)
        v.append(Vector((px + R.uniform(-20, 20), py, h - 190)))
        base = (len(levels) - 1) * NRp
        for i in range(NRp):
            f.append([base + i, base + (i + 1) % NRp, t])
        sn, sk = ('t_daleki_snieg', 't_daleka_skala') if far else ('t_snieg', 't_skala')
        TLO.add(v, f, lambda fi, n, c, sn=sn, sk=sk, h=h: sn if (n.z > 0.42 or c.z > h * 0.62 - 190) else sk)
    # skalne wychodnie na zboczu turni
    for i in range(60):
        a = R.uniform(0, TAU)
        d = R.uniform(215, 560)
        x, y = d * math.cos(a), d * math.sin(a)
        sz = R.uniform(10, 30)
        if y < -380 and abs(x - 120) < 160:
            continue
        v, f = box((x, y, terrain_h(x, y) + sz * 0.1), (sz, sz * R.uniform(0.6, 1.3), sz * R.uniform(0.6, 1.4)),
                   rot_z=R.uniform(0, TAU), tilt=(R.uniform(-.4, .4), R.uniform(-.4, .4)), taper=R.uniform(0.3, 0.6))
        TLO.add(v, f, lambda fi, n, c: 't_snieg' if n.z > 0.5 else 't_skala')
    # sosny przy przełęczy
    for i in range(70):
        x = R.uniform(-700, 700)
        y = R.uniform(-1000, -420)
        if abs(x - 140) < 45 or math.hypot(x, y) < 260:
            continue
        hgt = R.uniform(16, 30)
        zb = terrain_h(x, y) - 2
        for t, (rr, z0, z1) in enumerate([(5.5, 0.15, 0.55), (4.2, 0.4, 0.8), (2.8, 0.65, 1.0)]):
            v, f = tube([Vector((x, y, zb + hgt * z0)), Vector((x, y, zb + hgt * z1))], [rr * hgt / 24], sides=6,
                        tip=True)
            TLO.add(v, f, lambda fi, n, c: 't_snieg' if n.z > 0.55 else 't_sosna')


# ================================================================ v02: wyrm owinięty wokół skalnej iglicy
Z = Vector((0, 0, 1))


def hull(points):
    """Wypukła bryła z punktów (czaszka, kręgi, kamienie)."""
    bm = bmesh.new()
    vs = [bm.verts.new(Vector(p)) for p in points]
    bmesh.ops.convex_hull(bm, input=vs)
    used = {}
    verts, faces = [], []
    for f in bm.faces:
        idx = []
        for v in f.verts:
            if v not in used:
                used[v] = len(verts)
                verts.append(v.co.copy())
            idx.append(used[v])
        faces.append(idx)
    bm.free()
    c = sum(verts, Vector()) / len(verts)
    return verts, orient_out(verts, faces, c)


def beam(a, b, w, h, up=None):
    """Prostopadłościan od a do b (belka, deska, poręcz)."""
    a, b = Vector(a), Vector(b)
    T = (b - a).normalized()
    up = up or Z
    S = T.cross(up)
    if S.length < 1e-4:
        S = T.cross(Vector((1, 0, 0)))
    S.normalize()
    U = S.cross(T).normalized()
    vs = []
    for p in (a, b):
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            vs.append(p + S * sx * w / 2 + U * sy * h / 2)
    faces = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    return vs, orient_out(vs, faces, (a + b) / 2)


def hashf(c, k=0.0):
    return (math.sin(c.x * 12.9898 + c.y * 78.233 + c.z * 37.719 + k) * 43758.5453) % 1.0


def bone_mat(fi, n, c):
    if n.z > 0.78:
        return 'snieg'
    if n.z < -0.35:
        return 'kosc_ciemna'
    return 'kosc'


def rock_mat(fi, n, c):
    if n.z > 0.5:
        return 'snieg'
    if n.z > 0.4 and noise.noise(Vector((c.x / 30, c.y / 30, c.z / 50 + 4))) > 0.25:
        return 'snieg'                                           # pionowe żleby ze śniegiem
    b = noise.noise(Vector((c.x / 26, c.y / 26, c.z / 90)))      # pionowe smugi, nie poziome „piętra”
    return 'skala_ciemna' if b > 0.05 else 'skala'


def stone_mat(fi, n, c):
    return 'snieg' if n.z > 0.75 else 'kamien'


def icicle(top, length, rad=0.9, acc=None):
    v, f = tube([top, top - Vector((0, 0, length))], [rad, rad], sides=4, tip=True, roll=R.uniform(0, 3))
    (acc or MODEL).add(v, f, 'lod')


# ---------------------------------------------------------------- iglica (skała)
PITCH = 105.0          # studów wzniesienia na obrót (ścieżka i kręgosłup idą równolegle, pół obrotu od siebie)
PEAK = 252.0


def r_rock(z):
    t = min(max(z, -40), PEAK) / PEAK
    r = 26 + 56 * max(0.0, 1 - t) ** 1.25
    r *= 1 + 0.10 * math.sin(z / 34 + 0.6) * min(1.0, max(z, 0) / 40)     # brzuśce i przewężenia turni
    if z > 228:
        r *= max(0.0, 1 - ((z - 228) / (PEAK - 228)) ** 2) ** 0.5
    if z < 0:
        r += -z * 2.0
    return r


def rock_noise(a, z):
    p = Vector((math.cos(a) * 1.5, math.sin(a) * 1.5, z / 60))
    ridge = 1 - abs(noise.noise(p * 2.2 + Vector((3, 7, 1))))      # pionowe żebra/rynny skalne
    return 0.24 * noise.noise(p) + 0.05 * noise.noise(p * 3.1 + Vector((5, 1, 2))) + 0.10 * (ridge - 0.6)


def path_z(th):        # th w stopniach
    return max(0.0, PITCH * (th + 90) / 360)


def spine_z(th):
    return PITCH * (th + 90) / 360 + PITCH / 2


PATH_TH = (-132.0, 352.0)
SPINE_TH = (-345.0, 450.0)


def near_path(a_deg, z, tol=14):
    for k in range(-3, 4):
        th = a_deg + 360 * k
        if PATH_TH[0] <= th <= PATH_TH[1] and abs(path_z(th) - z) < tol:
            return True
    return False


def build_spire():
    NRr = 30
    zs = [-40, -22, -10, -3] + list(range(6, 228, 9)) + [232, 238, 243, 247, 250]
    rings = []
    for z in zs:
        ring = []
        for i in range(NRr):
            a = TAU * i / NRr
            r = r_rock(z) * (1 + rock_noise(a, z))
            if near_path(math.degrees(a), z, 18):
                r = min(r, r_rock(z) + 1.0)
            ring.append(polar(r, a, z + 3 * noise.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, z / 20)))))
        rings.append(ring)
    v, f = loft(rings)
    t = len(v)
    v.append(Vector((2, 4, PEAK + 4)))
    base = (len(zs) - 1) * NRr
    for i in range(NRr):
        f.append([base + i, base + (i + 1) % NRr, t])
    f = orient_out(v, f, Vector((0, 0, 0)))
    # orient_out względem środka całej bryły myli się przy szpicu – poprawka względem osi
    f2 = []
    for face in f:
        pts = [v[i] for i in face]
        c = sum(pts, Vector()) / len(pts)
        ax = axis(c.z) + Vector((0, 0, c.z))
        if newell(pts).dot(c - ax) < 0 and c.z < PEAK:
            face = list(reversed(face))
        f2.append(face)
    MODEL.add(v, f2, rock_mat)
    pinnacle(math.cos(0.3) * 140, math.sin(0.3) * 140, 135, 30, 1)
    pinnacle(math.cos(2.8) * 136, math.sin(2.8) * 136, 90, 26, 4)
    pinnacle(math.cos(1.75) * 150, math.sin(1.75) * 150, 115, 30, 7)
    # skalne płyty / uskoki (warstwy) z dala od ścieżki
    n_ok = 0
    for k in range(260):
        if n_ok >= 46:
            break
        z = R.uniform(8, 232)
        a = R.uniform(0, TAU)
        sz = R.uniform(12, 26) * (1.25 - z / 320)
        if near_path(math.degrees(a), z, 9 + sz * 0.9) or near_spine(math.degrees(a), z, 6 + sz * 0.7):
            continue
        n_ok += 1
        r = r_rock(z) * (1 + rock_noise(a, z))
        da = sz / max(r, 10)
        pts = [polar(r - 6, a + da * u, z + sz * w) for u, w in ((-0.7, -0.9), (0.7, -0.8), (-0.6, 0.9), (0.6, 0.7))]
        pts += [polar(r + sz * R.uniform(0.35, 0.6), a + da * R.uniform(-0.4, 0.4), z + sz * R.uniform(0.1, 0.9)),
                polar(r + sz * R.uniform(0.2, 0.45), a + da * R.uniform(-0.5, 0.5), z - sz * R.uniform(0.2, 0.6)),
                polar(r + sz * 0.15, a + da * R.uniform(-0.3, 0.3), z + sz * R.uniform(1.1, 1.6))]
        MODEL.add(*hull(pts), rock_mat)


def pinnacle(cx, cy, h, br, seed):
    """Boczna turnia z kilku ostrych odłamów: łamie stożkową sylwetkę głównej iglicy."""
    rs = random.Random(seed)
    for k, (dx, dy, hk, bk) in enumerate(((0, 0, 1.0, 1.0), (br * 0.7, br * 0.4, 0.62, 0.75),
                                          (-br * 0.6, br * 0.5, 0.45, 0.7), (br * 0.2, -br * 0.7, 0.3, 0.6))):
        c = Vector((cx + dx, cy + dy, -8))
        hh = h * hk
        bb = br * bk
        pts = []
        for i in range(7):
            a = TAU * i / 7 + rs.uniform(-.3, .3)
            pts.append(c + Vector((math.cos(a) * bb * rs.uniform(0.8, 1.15), math.sin(a) * bb * rs.uniform(0.8, 1.15), 0)))
        for i in range(4):
            a = TAU * i / 4 + rs.uniform(-.4, .4)
            pts.append(c + Vector((math.cos(a) * bb * 0.45 - hh * 0.06, math.sin(a) * bb * 0.45, hh * rs.uniform(0.45, 0.6))))
        pts.append(c + Vector((-hh * 0.12 + rs.uniform(-3, 3), rs.uniform(-3, 3), hh)))
        MODEL.add(*hull(pts), rock_mat)


def near_spine(a_deg, z, tol):
    for k in range(-3, 4):
        th = a_deg + 360 * k
        if SPINE_TH[0] <= th <= SPINE_TH[1] and abs(spine_z(th) - z) < tol:
            return True
    return False


def base_rocks():
    """Głazy i zaspy u stóp – skała przechodzi w śnieg bez schodków."""
    for k in range(34):
        a = R.uniform(0, TAU)
        ad = (math.degrees(a) + 360) % 360
        if 218 <= ad <= 294:        # podejście i brama (przy -104°)
            continue
        r = r_rock(0) + R.uniform(-2, 30)
        sz = R.uniform(7, 19)
        pts = []
        c = polar(r, a, -3 + sz * 0.15)
        for i in range(9):
            pts.append(c + Vector((R.uniform(-1, 1) * sz * 0.7, R.uniform(-1, 1) * sz * 0.6,
                                   R.uniform(-0.5, 1) * sz * 0.45)))
        MODEL.add(*hull(pts), rock_mat)
    for k in range(16):
        a = R.uniform(0, TAU)
        ad = (math.degrees(a) + 360) % 360
        if 218 <= ad <= 294:
            continue
        r = r_rock(0) + R.uniform(4, 18)
        v, f = ellipsoid(polar(r, a, -3.5), (R.uniform(14, 24), R.uniform(9, 14), R.uniform(4, 8)), nu=8, nv=4)
        ca, sa = math.cos(a + 1.57), math.sin(a + 1.57)
        c = polar(r, a, -3.5)
        v = [Vector((c.x + (p.x - c.x) * ca - (p.y - c.y) * sa, c.y + (p.x - c.x) * sa + (p.y - c.y) * ca, p.z))
             for p in v]
        MODEL.add(v, f, 'snieg')


# ---------------------------------------------------------------- kręgosłup wyrma
def spine_point(th):
    z = spine_z(th) + 3.5 * math.sin(math.radians(th) * 3.0)
    r = r_rock(max(z, 0)) + 7 + 2.0 * math.sin(math.radians(th) * 2.0 + 1)
    if th < -270:                       # ogon na ziemi, odwija się od skały
        z = -1.0 + 0.0 * th
        r = r_rock(0) + 7 + (-270 - th) * 0.42
    a = math.radians(th)
    return polar(r, a, z)


def spine_size(u):
    return 1.0 + 5.2 * u ** 0.75


VERTS = []   # (P, T, Ro, rad, th)


def vertebra(P, T, Ro, rad, spike=2.6, trans=True, acc=None):
    acc = acc or MODEL
    S = T.cross(Ro).normalized()
    Ro = S.cross(T).normalized()
    L = rad * 1.25
    pts = []
    for e, rr in ((-1, 0.78), (1, 1.0)):
        for i in range(6):
            a = TAU * i / 6 + 0.3
            pts.append(P + T * e * L / 2 + (S * math.cos(a) + Ro * math.sin(a)) * rad * rr)
    acc.add(*hull(pts), bone_mat)
    # wyrostek kolczysty – odchylony ku ogonowi
    b = P + Ro * rad * 0.7
    tip = P + Ro * rad * spike + Z * rad * 0.5 - T * rad * 0.9
    pts = [b + T * L * 0.35 + S * rad * 0.28, b + T * L * 0.35 - S * rad * 0.28,
           b - T * L * 0.35 + S * rad * 0.28, b - T * L * 0.35 - S * rad * 0.28, tip]
    acc.add(*hull(pts), bone_mat)
    if trans:
        acc.add(*beam(P - S * rad * 1.7 + Ro * rad * 0.1, P + S * rad * 1.7 + Ro * rad * 0.1,
                      rad * 0.55, rad * 0.4, up=Ro), bone_mat)


def build_spine():
    th = SPINE_TH[0]
    total = SPINE_TH[1] - SPINE_TH[0]
    while th < SPINE_TH[1]:
        u = (th - SPINE_TH[0]) / total
        rad = spine_size(u)
        P = spine_point(th)
        T = (spine_point(th + 0.5) - spine_point(th - 0.5)).normalized()
        q = P - axis(P.z)
        Ro = Vector((q.x, q.y, 0)).normalized()
        if th < -270:
            Ro = (Ro * 0.5 + Z).normalized()
        vertebra(P, T, Ro, rad, spike=2.0 + 1.2 * u, trans=u > 0.12)
        VERTS.append((P, T, Ro, rad, th))
        step = rad * 2.05 + 0.8
        # krok w stopniach z długości łuku
        dl = (spine_point(th + 1) - P).length
        th += step / max(dl, 0.1)


def build_ribs():
    k = 0
    for P, T, Ro, rad, th in VERTS:
        if not (95 <= th <= 425):
            continue
        k += 1
        if k % 2:
            continue
        S = T.cross(Ro).normalized()
        Ro2 = S.cross(T).normalized() if False else Ro
        sc = 0.85 + 0.15 * math.sin((th - 95) / 330 * math.pi)
        pts = [P + Ro2 * rad * 0.4,
               P + (Ro2 * 13 + Z * 1 - T * 1) * sc,
               P + (Ro2 * 23 - Z * 9 - T * 3) * sc,
               P + (Ro2 * 27 - Z * 22 - T * 5) * sc,
               P + (Ro2 * 25 - Z * 34 - T * 6) * sc,
               P + (Ro2 * 19.5 - Z * 42 - T * 6) * sc]
        v, f = tube(pts, [2.2, 2.0, 1.8, 1.5, 1.1], sides=5, tip=True)
        MODEL.add(v, f, bone_mat)
        if k % 4 == 0:
            icicle(pts[3] - Z * 1.0, R.uniform(4, 7), 0.8)
            icicle(pts[2] - Z * 1.0 + T * 0.6, R.uniform(3, 5), 0.6)


def bezier(p0, p1, p2, p3, t):
    s = 1 - t
    return p0 * s ** 3 + p1 * 3 * s * s * t + p2 * 3 * s * t * t + p3 * t ** 3


SKULL_BASE = Vector((-7, -13, 271)) + axis(271)
SK = 1.55     # skala czaszki
SKULL_DIR = Vector((-0.52, -0.85, -0.34)).normalized()   # ryk w stronę przełęczy, z profilu od drogi


def build_neck():
    P0 = spine_point(SPINE_TH[1])
    P1 = P0 + Vector((-6, 10, 40))
    P2 = Vector((0, 22, 296)) + axis(292)
    P3 = SKULL_BASE - SKULL_DIR * 7 + Vector((0, 0, 2))
    n = 11
    for i in range(1, n):
        t = i / n
        P = bezier(P0, P1, P2, P3, t)
        T = (bezier(P0, P1, P2, P3, t + 0.01) - bezier(P0, P1, P2, P3, t - 0.01)).normalized()
        dors = (Z + Vector((0, 0.9, 0))) - T * T.dot(Z + Vector((0, 0.9, 0)))
        rad = 6.2 - 1.4 * t
        vertebra(P, T, dors.normalized(), rad, spike=2.6 + 0.8 * math.sin(t * math.pi))


# ---------------------------------------------------------------- czaszka
def skull():
    D = SKULL_DIR
    S = D.cross(Z).normalized()
    U = S.cross(D).normalized()
    if U.z < 0:
        U = -U
    B = SKULL_BASE

    def W(x, f, u):
        return B + (S * x + D * f + U * u) * SK

    def mirror_hull(pts, mat):
        MODEL.add(*hull([W(*p) for p in pts] + [W(-p[0], p[1], p[2]) for p in pts]), mat)

    # czaszka mózgowa
    mirror_hull([(11, -6, -6), (11, -6, 8), (13.5, 6, -7), (12.5, 6, 12), (10, 17, -6), (9.5, 17, 9), (0, 3, 15)],
                bone_mat)
    # pysk (szczęka górna)
    mirror_hull([(11.5, 14, -6), (11, 14, 6), (8.5, 34, -5.5), (7.5, 34, 5), (5.5, 50, -4.5), (4.5, 50, 3),
                 (3, 57, -3.5), (2, 57, 1)], bone_mat)
    # łuki brwiowe nad oczami
    for s in (1, -1):
        MODEL.add(*hull([W(s * x, f, u) for x, f, u in ((5, 12, 10), (14, 12, 8.5), (13.5, 24, 7.5),
                                                         (6, 24, 8.5), (5.5, 12, 6.5), (14.5, 12, 5),
                                                         (14, 23, 4.5), (6, 23, 5.5))]), bone_mat)
        # oko: lodowy blask w oczodole
        v, f = ellipsoid(W(s * 10.8, 18.5, 2.8), (3.0, 3.6, 2.4), nu=8, nv=5)
        MODEL.add(v, f, 'lod_blask')
        # kość policzkowa
        MODEL.add(*hull([W(s * x, f, u) for x, f, u in ((12, 10, -2), (14.5, 18, -1), (12.5, 26, -3),
                                                        (11, 10, -6), (13, 18, -5), (11, 27, -5.5))]), bone_mat)
        # rogi: wielkie, zagięte do tyłu
        hp = [W(s * 8.5, -3, 10), W(s * 12, -15, 19), W(s * 18, -31, 23), W(s * 24, -44, 18), W(s * 27, -51, 9)]
        v, f = tube(hp, [4.3, 3.6, 2.7, 1.8], sides=6, tip=True)
        MODEL.add(v, f, bone_mat)
        hp = [W(s * 12, 2, -1), W(s * 19, -8, 1), W(s * 26, -16, -2), W(s * 30, -20, -8)]
        v, f = tube(hp, [2.6, 2.0, 1.2], sides=5, tip=True)
        MODEL.add(v, f, bone_mat)
        # zęby górne
        for k in range(8):
            fz = 18 + k * 4.7
            hw = 11.5 - (fz - 14) / 43 * 8.5
            top = W(s * (hw - 1.3), fz, -4.6 + k * 0.12)
            L = 6.2 - k * 0.45 if k != 1 else 8.5
            v, f = tube([top, top - U * L + D * 0.8], [1.15 - k * 0.06], sides=4, tip=True)
            MODEL.add(v, f, 'kosc')
    # kolce grzebienia na czaszce
    for f_, h in ((2, 6), (9, 5), (15, 3.5)):
        MODEL.add(*hull([W(1.6, f_ - 2, 12.5), W(-1.6, f_ - 2, 12.5), W(1.6, f_ + 2, 12), W(-1.6, f_ + 2, 12),
                         W(0, f_ - 4, 12.5 + h)]), bone_mat)
    # róg nosowy
    MODEL.add(*hull([W(2, 44, 2.5), W(-2, 44, 2.5), W(2, 49, 2), W(-2, 49, 2), W(0, 43, 8)]), bone_mat)
    # żuchwa – otwarta (ryk), zawias z tyłu
    hinge = W(0, 5, -7)
    ang = math.radians(27)

    def J(x, f, u):
        p = W(x, f, u) - hinge
        # obrót wokół osi S (w dół)
        dd = p.dot(D)
        uu = p.dot(U)
        d2 = dd * math.cos(ang) + uu * math.sin(ang)
        u2 = -dd * math.sin(ang) + uu * math.cos(ang)
        return hinge + S * p.dot(S) + D * d2 + U * u2

    for s in (1, -1):
        MODEL.add(*hull([J(s * x, f, u) for x, f, u in ((10.5, 4, -6), (10.5, 4, -11), (9, 30, -7), (9, 30, -11),
                                                        (4.5, 52, -6.5), (4.5, 52, -9.5), (8, 4, -7), (7, 30, -7.5),
                                                        (2.5, 52, -7))]), bone_mat)
        for k in range(7):
            fz = 18 + k * 4.8
            hw = 9.8 - (fz - 4) / 48 * 5.6
            b = J(s * (hw - 1.0), fz, -6.8)
            up = (J(0, fz, 0) - J(0, fz, -6.8)).normalized()
            v, f = tube([b, b + up * (5.0 - k * 0.35)], [1.0], sides=4, tip=True)
            MODEL.add(v, f, 'kosc')
    MODEL.add(*hull([J(x, f, u) for x, f, u in ((4.5, 50, -6.5), (-4.5, 50, -6.5), (4.5, 50, -9.5),
                                                  (-4.5, 50, -9.5), (2, 55, -7), (-2, 55, -7), (0, 55, -9))]),
              bone_mat)
    # sople pod pyskiem i żuchwą
    for f_ in (22, 31, 40):
        icicle(J(5, f_, -11.2), R.uniform(3, 6), 0.7)
        icicle(J(-5, f_ + 2, -11.2), R.uniform(3, 6), 0.7)


# ---------------------------------------------------------------- skrzydła: kości + lodowe błony
def wings():
    P0 = spine_point(SPINE_TH[1])
    Sh = P0 + Vector((0, 6, 4))
    for s in (1, -1):
        k = 1.15
        sh = Sh + Vector((s * 5, 2, 0))
        E = Sh + Vector((s * 38, 16, 36)) * k
        Wr = E + Vector((s * 44, 10, 26)) * k
        tips = [Wr + Vector((s * 46, 4, 44)) * k, Wr + Vector((s * 64, 8, 8)) * k, Wr + Vector((s * 55, 6, -34)) * k,
                Wr + Vector((s * 30, 2, -62)) * k]
        trail = Sh + Vector((s * 12, 8, -48))
        for a, b, r0, r1 in ((sh, E, 4.4, 3.4), (E, Wr, 3.4, 2.6)):
            mid = (a + b) / 2 + Vector((0, 0, 3))
            v, f = tube([a, mid, b], [r0, (r0 + r1) / 2, r1], sides=6, tip=False)
            MODEL.add(v, f, bone_mat)
        MODEL.add(*ellipsoid(E, (4.4, 4.4, 4.4), nu=6, nv=4), bone_mat)
        MODEL.add(*ellipsoid(Wr, (3.6, 3.6, 3.6), nu=6, nv=4), bone_mat)
        # kciuk-pazur
        v, f = tube([Wr + Vector((0, -1, 2)), Wr + Vector((s * 3, -4, 9)), Wr + Vector((s * 1, -7, 13))],
                    [1.6, 1.0], sides=4, tip=True)
        MODEL.add(v, f, bone_mat)
        for tp in tips:
            mid = (Wr + tp) / 2 + Vector((0, -2, 3))
            v, f = tube([Wr, mid, tp], [2.3, 1.5], sides=5, tip=True)
            MODEL.add(v, f, bone_mat)
        # błony między palcami: postrzępione łuki (wklęsłe), dwustronne
        pts_chain = []
        chain = tips + [trail]
        for i in range(len(chain) - 1):
            a, b = chain[i], chain[i + 1]
            pts_chain.append(a)
            for t, pull in ((0.3, 0.26), (0.55, 0.36), (0.8, 0.2)):
                p = a.lerp(b, t)
                p = p.lerp(Wr if i < len(chain) - 2 else E, pull + R.uniform(-0.06, 0.06))
                pts_chain.append(p)
        pts_chain.append(trail)
        fan = []
        for i in range(len(pts_chain) - 1):
            fan.append((Wr, pts_chain[i], pts_chain[i + 1]))
        # część przy ciele: łokieć – nadgarstek – spływ – bark
        fan.append((Wr, trail, E))
        fan.append((E, trail, sh))
        # błona przednia (propatagium) bark–łokieć–nadgarstek
        fan.append((sh + Vector((0, 0, 4)), E + Vector((0, 0, 3)), Wr + Vector((0, 0, 2))))
        for a, b, c in fan:
            n = (b - a).cross(c - a).normalized()
            off = n * 0.25
            MODEL.add([a + off, b + off, c + off], [[0, 1, 2]], 'lod')
            MODEL.add([a - off, c - off, b - off], [[0, 1, 2]], 'lod')
        # sople z dolnej krawędzi
        for p in pts_chain[8:-1:2]:
            icicle(p, R.uniform(3, 6), 0.6)


# ---------------------------------------------------------------- ścieżka spiralna, kładka, poręcze, latarnie
BOARD = (150.0, 196.0)


def path_ring(th, wide=0.0):
    z = path_z(th)
    a = math.radians(th)
    r0 = r_rock(z)
    sec = [(-5, 0), (14 + wide, 0), (15 + wide, -1.8), (11, -6.5), (-5, -17)]
    return [polar(r0 + dr, a, z + dz) for dr, dz in sec]


def path_mat(fi, n, c):
    if n.z > 0.85:
        return 'bruk'
    return 'skala_ciemna'


def build_path():
    segs = [(PATH_TH[0], BOARD[0]), (BOARD[1], PATH_TH[1] + 4)]
    for t0, t1 in segs:
        rings = []
        th = t0
        while th <= t1 + 1e-6:
            wide = max(0.0, 6 * (1 - (th - PATH_TH[0]) / 30)) if th < PATH_TH[0] + 30 else 0.0
            rings.append(path_ring(th, wide))
            th += 4
        v, f = loft(rings)
        nr = len(v)
        # zaślepki końców
        f.append([0, 1, 2, 3, 4][::-1])
        last = (len(rings) - 1) * 5
        f.append([last + i for i in range(5)])
        cen = []
        out = []
        for face in f:
            pts = [v[i] for i in face]
            c = sum(pts, Vector()) / len(pts)
            # środek przekroju w tym miejscu
            q = c - axis(c.z)
            a = math.atan2(q.y, q.x)
            ref = polar(r_rock(c.z) + 4, a, c.z - 5)
            nn = newell(pts)
            if len(face) == 4 and nn.dot(c - ref) < 0:
                face = list(reversed(face))
            out.append(face)
        MODEL.add(v, out, path_mat)
    th = PATH_TH[0] + 40
    while th < PATH_TH[1]:
        if not (BOARD[0] - 2 < th < BOARD[1] + 2):
            z = path_z(th)
            icicle(polar(r_rock(z) + 14.6, math.radians(th + R.uniform(-1, 1)), z - 1.9), R.uniform(2.5, 5.5), 0.55)
        th += 7
    # kładka z desek na wspornikach
    th = BOARD[0] - 1
    k = 0
    while th <= BOARD[1] + 1:
        z = path_z(th)
        a = math.radians(th)
        r0 = r_rock(z)
        ta = Vector((-math.sin(a), math.cos(a), 0))
        rr = Vector((math.cos(a), math.sin(a), 0))
        c0 = polar(r0 - 4, a, z - 0.45)
        c1 = polar(r0 + 14, a, z - 0.45)
        MODEL.add(*beam(c0, c1, 2.5, 0.9, up=Z), 'drewno_jasne' if k % 3 else 'drewno')
        if k % 3 == 0:
            # legar wzdłuż i zastrzał do skały
            MODEL.add(*beam(polar(r0 + 12, a, z - 1.4), polar(r0 - 2, a, z - 15), 1.1, 1.1), 'drewno')
        th += 2.6
        k += 1
    for dr in (-2.0, 6.0, 12.5):
        pts = []
        th = BOARD[0] - 1
        while th <= BOARD[1] + 1:
            z = path_z(th)
            pts.append(polar(r_rock(z) + dr, math.radians(th), z - 1.3))
            th += 5
        for a_, b_ in zip(pts, pts[1:]):
            MODEL.add(*beam(a_, b_, 1.0, 0.9), 'drewno')
    # poręcz: słupki + belka; latarnie co ~32°
    th = PATH_TH[0] + 26
    k = 0
    prev = None
    while th <= PATH_TH[1] - 2:
        z = path_z(th)
        a = math.radians(th)
        r0 = r_rock(z)
        base = polar(r0 + 13, a, z)
        rr = Vector((math.cos(a), math.sin(a), 0))
        ta = Vector((-math.sin(a), math.cos(a), 0))
        lantern = k % 4 == 0
        h = 9.5 if lantern else 4.2
        MODEL.add(*box(base + Z * h / 2, (0.9, 0.9, h), rot_z=a), 'drewno')
        top = base + Z * 3.7
        if prev is not None:
            MODEL.add(*beam(prev, top, 0.5, 0.6), 'drewno')
        prev = top
        if lantern:
            arm0 = base + Z * 9.0
            arm1 = arm0 - rr * 3.0
            MODEL.add(*beam(arm0 + rr * 0.4, arm1, 0.5, 0.5), 'drewno')
            lp = arm1 - Z * 2.3
            MODEL.add(*box(lp + Z * 1.75, (2.3, 2.3, 0.6), rot_z=a, taper=0.5), 'zelazo')
            MODEL.add(*box(lp, (1.7, 1.7, 2.6), rot_z=a), 'lampa')
            MODEL.add(*box(lp - Z * 1.45, (2.0, 2.0, 0.4), rot_z=a), 'zelazo')
            LIGHTS.append((lp - rr * 1.2, 2600, (1.0, 0.66, 0.36)))
        th += 8
        k += 1


def brazier(pos, a, big=1.0):
    s = big
    v, f = box(pos + Vector((0, 0, 2.4 * s)), (2.6 * s, 2.6 * s, 4.8 * s), rot_z=a, taper=0.8)
    MODEL.add(v, f, stone_mat)
    bowl = ellipsoid(pos + Vector((0, 0, 5.3 * s)), (2.1 * s, 2.1 * s, 1.0 * s), nu=8, nv=4)
    MODEL.add(*bowl, 'zelazo')
    fl = [pos + Vector((0, 0, 5.6 * s)), pos + Vector((0, 0, 6.8 * s)), pos + Vector((0.2, 0.1, 9.4 * s))]
    v, f = tube(fl, [1.5 * s, 1.0 * s], sides=5, tip=True, roll=a)
    MODEL.add(v, f, 'ogien')
    LIGHTS.append((pos + Vector((0, 0, 8.0 * s)), 5000 * s, (1.0, 0.6, 0.28)))


# ---------------------------------------------------------------- brama u stóp (ruina)
GATE_TH = -104.0
GATE_R = 50.0      # brama stoi na przedpolu, przez nią widać iglicę


def build_gate():
    a = math.radians(GATE_TH)
    radial = Vector((math.cos(a), math.sin(a), 0))
    rr = Vector((-math.sin(a), math.cos(a), 0))     # oś poprzeczna bramy (słupy)
    ta = -radial                                    # kierunek przejścia: do iglicy
    r0 = r_rock(0)
    C = radial * (r0 + GATE_R)
    # dróżka z płyt od bramy do początku spiralnej ścieżki
    MODEL.add(*beam(C - ta * 10 + Z * -0.75, C + ta * (GATE_R + 6) + Z * -0.75, 19, 1.5), path_mat)
    half = 14.0
    rot = math.atan2(rr.y, rr.x)
    for side, hgt in ((1, 28), (-1, 17)):
        pc = C + rr * side * half
        z = -3
        for i, bh in enumerate((8, 7, 6.5, 5.5)):
            if z + bh > hgt:
                break
            w = 7.0 - i * 0.35
            v, f = box(pc + Vector((0, 0, z + bh / 2)), (w, w + 0.8, bh), rot_z=rot + R.uniform(-.05, .05))
            MODEL.add(v, f, stone_mat)
            z += bh
        if side == 1:
            MODEL.add(*box(pc + Vector((0, 0, z + 1.1)), (8.6, 9.2, 2.2), rot_z=rot), stone_mat)
            top = pc + Vector((0, 0, z + 2.2))
            # kamienna głowa wyrma na kapitelu, patrzy na nadchodzących
            hd = -ta
            sd = rr
            def Hd(x, f_, u):
                return top + (sd * x + hd * f_ + Z * u) * 1.5
            MODEL.add(*hull([Hd(x, f_, u) for x, f_, u in ((2.6, -2.5, 0), (-2.6, -2.5, 0), (2.4, -2.5, 4),
                                                           (-2.4, -2.5, 4), (1.6, 5.5, 0.5), (-1.6, 5.5, 0.5),
                                                           (1.2, 5.5, 2.4), (-1.2, 5.5, 2.4))]), stone_mat)
            for s2 in (1, -1):
                v, f = tube([Hd(s2 * 1.6, -1.5, 3.6), Hd(s2 * 2.6, -4.5, 6.2), Hd(s2 * 2.8, -7, 6.6)], [0.9, 0.6],
                            sides=4, tip=True)
                MODEL.add(v, f, stone_mat)
                MODEL.add(*ellipsoid(Hd(s2 * 1.9, 2.2, 2.9), (0.6, 0.6, 0.5), nu=6, nv=3), 'lod_blask')
            # sztandar z sigilem na słupie, od strony podejścia
            bc = pc - ta * 3.9 + Vector((0, 0, 11))
            MODEL.add(*box(bc + Z * 8.2, (7.6, 0.6, 0.6), rot_z=rot), 'drewno')
            v, f = box(bc + Z * 1.5, (6.2, 0.3, 13), rot_z=rot)
            MODEL.add(v, f, 'plotno')
            # postrzępiony dół
            for j, dx in enumerate((-2.1, 0, 2.1)):
                p = bc + rr * dx + Z * -5.0
                MODEL.add([p - rr * 0.9 - ta * 0.05, p + rr * 0.9 - ta * 0.05, p - Z * (2.4 if j != 1 else 1.4) - ta * 0.05],
                          [[0, 2, 1]], 'plotno')
            sigil(bc + Z * 2.6 - ta * 0.2, -ta, Z, 1.6, width=0.2, depth=0.25, mat='kosc')
        else:
            # złamany słup: poszarpany wierzch
            top = pc + Vector((0, 0, z))
            MODEL.add(*hull([top + Vector((R.uniform(-2.5, 2.5), R.uniform(-2.5, 2.5), R.uniform(0, 3.5)))
                             for _ in range(7)] + [top + Vector((sx * 2.4, sy * 2.4, -0.5))
                                                  for sx in (-1, 1) for sy in (-1, 1)]), stone_mat)
    # łuk: zostały kliny od strony zewnętrznego słupa
    Ac = C + Vector((0, 0, 25))
    n_v = 11
    for i in range(n_v):
        if i >= 7:
            continue
        t0 = math.pi * i / n_v
        t1 = math.pi * (i + 1) / n_v
        pts = []
        for t in (t0 + 0.02, t1 - 0.02):
            for rad in (half - 2.0, half + 2.6):
                for d in (-3.0, 3.0):
                    pts.append(Ac + rr * math.cos(t) * rad + Z * math.sin(t) * rad * 0.6 + ta * d)
        MODEL.add(*hull(pts), stone_mat)
    # spadłe kliny i gruz przy złamanym słupie
    for i in range(5):
        p = C - rr * R.uniform(4, 16) + ta * R.uniform(-9, 7) + Vector((0, 0, -2.2))
        MODEL.add(*box(p, (R.uniform(3, 4.5), R.uniform(3.5, 5), R.uniform(2.4, 3.2)), rot_z=R.uniform(0, 3),
                       tilt=(R.uniform(-.4, .4), R.uniform(-.4, .4))), stone_mat)
    # schody na podejściu
    for i in range(3):
        p = C - ta * (6 + i * 3.2) + Vector((0, 0, -0.9 - i * 0.9))
        MODEL.add(*box(p, (24, 3.4, 1.6), rot_z=rot), stone_mat)
    # paleniska po obu stronach wejścia
    brazier(C + rr * (half + 4.5) - ta * 6 + Vector((0, 0, -3)), rot)
    brazier(C - rr * (half - 2) - ta * 6 + Vector((0, 0, -3)), rot)
    # kamień drogowy z lodowym sigilem
    sp = C - ta * 22 - rr * 21 + Vector((0, 0, -3))
    v, f = box(sp + Z * 6, (4.5, 2.4, 12), rot_z=rot + 0.4, taper=0.7)
    MODEL.add(v, f, stone_mat)
    nrm = (-ta * 0.8 + rr * 0.3).normalized()
    sigil(sp + Z * 7.5 + nrm * 0.9, nrm, Z, 1.25, width=0.2, depth=0.3)
    return C, rr, ta


# ---------------------------------------------------------------- gniazdo na półce na końcu ścieżki
NEST_TH = 371.0


def build_nest():
    z0 = path_z(PATH_TH[1])
    r0 = r_rock(z0)
    rows = []
    ths = [PATH_TH[1] - 6 + i * 7 for i in range(9)]
    for i, th in enumerate(ths):
        a = math.radians(th)
        t = i / (len(ths) - 1)
        out = 14 + 24 * math.sin(math.pi * min(1, t * 1.25)) ** 0.7
        sec = [(-5, 0), (out, 0), (out + 1.2, -2.2), (out * 0.55, -12), (-5, -26)]
        rows.append([polar(r0 + dr, a, z0 + dz) for dr, dz in sec])
    v, f = loft(rows)
    f.append([0, 1, 2, 3, 4][::-1])
    last = (len(rows) - 1) * 5
    f.append([last + i for i in range(5)])
    out_f = []
    for face in f:
        pts = [v[i] for i in face]
        c = sum(pts, Vector()) / len(pts)
        q = c - axis(c.z)
        a = math.atan2(q.y, q.x)
        ref = polar(r0 + 8, a, z0 - 8)
        if len(face) == 4 and newell(pts).dot(c - ref) < 0:
            face = list(reversed(face))
        out_f.append(face)
    MODEL.add(v, out_f, path_mat)
    a = math.radians(NEST_TH)
    nc = polar(r0 + 18, a, z0)
    # gniazdo: pierścień z gałęzi w dwóch warstwach
    for layer, (rad, zz, n) in enumerate(((9.5, 0.9, 22), (8.3, 2.5, 18), (10.5, 0.4, 14))):
        for i in range(n):
            ang = TAU * i / n + layer * 0.4 + R.uniform(-.1, .1)
            p = nc + Vector((math.cos(ang) * rad, math.sin(ang) * rad, zz))
            tdir = Vector((-math.sin(ang), math.cos(ang), R.uniform(-0.25, 0.25)))
            L = R.uniform(7, 10)
            MODEL.add(*beam(p - tdir * L / 2, p + tdir * L / 2 + Vector((0, 0, R.uniform(-.6, .6))), 1.0, 0.9),
                      'gniazdo')
    # wyściółka: zrzucone łuski
    for i in range(9):
        ang = TAU * i / 9
        p = nc + Vector((math.cos(ang) * 5, math.sin(ang) * 5, 0.9))
        MODEL.add(*box(p, (3.6, 2.8, 0.4), rot_z=ang, tilt=(0.5, 0.0), taper=0.6), 'luska')
    MODEL.add(*ellipsoid(nc + Vector((0, 0, 0.4)), (7.5, 7.5, 1.2), nu=10, nv=3), 'luska')
    # jaja
    for k, (dx, dy, tl) in enumerate(((-2.2, -1.5, 0.2), (2.4, -0.8, -0.15), (0.2, 2.6, 0.1))):
        c = nc + Vector((dx, dy, 3.7))
        v, f = ellipsoid(c, (2.5, 2.5, 3.5), nu=10, nv=7)
        v = [c + Vector((p.x - c.x + (p.z - c.z) * tl, p.y - c.y, p.z - c.z)) for p in v]
        MODEL.add(v, f, 'jajo')
    # zrzucone łuski na półce i oparte o skałę
    for i in range(14):
        ang = R.uniform(0, TAU)
        d = R.uniform(12, 19)
        p = nc + Vector((math.cos(ang) * d, math.sin(ang) * d, 0.3))
        q = p - axis(p.z)
        if (Vector((q.x, q.y, 0)).length < r0 + 1) or Vector((q.x, q.y, 0)).length > r0 + 34:
            continue
        pts = []
        sz = R.uniform(1.6, 2.6)
        for j in range(6):
            aa = TAU * j / 6
            pts.append(p + Vector((math.cos(aa + ang) * sz * 1.25, math.sin(aa + ang) * sz, 0.0)))
        pts.append(p + Vector((0, 0, 0.6)))
        MODEL.add(*hull(pts), 'luska')
    for i in range(3):
        aa = a + R.uniform(-0.22, 0.22)
        p = polar(r0 - 0.5, aa, z0 + 3.5)
        MODEL.add(*box(p, (5.5, 1.0, 7), rot_z=aa + math.pi / 2, tilt=(0.0, R.uniform(-.3, .3)), taper=0.55),
                  'luska')
    # stare kości przy gnieździe
    for i in range(3):
        aa = a + R.uniform(-0.3, 0.3)
        p = polar(r0 + R.uniform(22, 30), aa, z0 + 0.6)
        q = p + Vector((R.uniform(-6, 6), R.uniform(-6, 6), 0.3))
        v, f = tube([p, (p + q) / 2 + Vector((0, 0, 1.2)), q], [0.8, 0.8, 0.8], sides=5, tip=False)
        MODEL.add(v, f, bone_mat)
    # lodowe kryształy pod ścianą
    for dth in (-14, 17):
        aa = math.radians(NEST_TH + dth)
        base = polar(r0 + 1, aa, z0)
        for j in range(4):
            d = Vector((math.cos(aa) * 0.5 + R.uniform(-.4, .4), math.sin(aa) * 0.5 + R.uniform(-.4, .4), 1.0))
            v, f = tube([base, base + d.normalized() * R.uniform(6, 11)], [R.uniform(1.0, 1.6)], sides=5, tip=True)
            MODEL.add(v, f, 'lod_blask')
    # palenisko przy wejściu na półkę
    th = PATH_TH[1] - 3
    brazier(polar(r0 + 11, math.radians(th), z0), math.radians(th))
    return nc, r0, z0


def build_tail_bits():
    """Ogon kończy się na śniegu: kostny kolec na końcu + kilka żeber leżących u stóp."""
    P = spine_point(SPINE_TH[0])
    T = (spine_point(SPINE_TH[0] + 1) - P).normalized()
    v, f = tube([P + T * 0.5, P - T * 4, P - T * 9 + Z * 1.5], [1.6, 0.9], sides=4, tip=True)
    MODEL.add(v, f, bone_mat)


# ---------------------------------------------------------------- główny przebieg
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    build_spire()
    base_rocks()
    build_spine()
    build_ribs()
    build_neck()
    skull()
    wings()
    build_tail_bits()
    build_path()
    gC, grr, gta = build_gate()
    nc, nr0, nz0 = build_nest()

    coll = bpy.data.collections.new('Iglica_Wyrmow')
    sc.collection.children.link(coll)
    objs = realize(MODEL, coll, 'Iglica_')
    tris = tri_count(objs)
    bb = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    zmax = max(v.z for v in bb)
    xs = (min(v.x for v in bb), max(v.x for v in bb))
    ys = (min(v.y for v in bb), max(v.y for v in bb))
    print(f'TRIS {tris}  ZMAX {zmax:.1f}  X {xs[0]:.0f}..{xs[1]:.0f}  Y {ys[0]:.0f}..{ys[1]:.0f}  obiekty {len(objs)}')
    for o in objs:
        print('  ', o.name, tri_count([o]))

    glb = os.path.join(HERE, f'{VER}.glb')
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True)
    with open(os.path.join(HERE, 'stats.txt'), 'w') as fh:
        fh.write(f'{VER} tris={tris} zmax={zmax:.1f} x={xs[0]:.0f}..{xs[1]:.0f} y={ys[0]:.0f}..{ys[1]:.0f}\n')
        for o in objs:
            fh.write(f'{o.name} {tri_count([o])}\n')
    if not RENDER:
        return

    tlo = bpy.data.collections.new('Tlo')
    sc.collection.children.link(tlo)
    build_backdrop()
    realize(TLO, tlo, 'Tlo_')
    setup_world()
    add_point_lights(coll)
    setup_render()

    # 1: z przełęczy, z daleka
    cx, cy = 170, -640
    c1 = camera('daleko', (cx, cy, max(terrain_h(cx, cy) + 10, 38)), (0, 0, 162), 35)
    # 2: trzy czwarte z góry
    c2 = camera('trzy_czwarte', (360, -190, 225), (0, 0, 150), 24)
    # 3: z oczu gracza
    if SHOT3 == 'brama':
        hp = gC - gta * 14 + grr * 4 + Vector((0, 0, -0.1))
        human(hp, math.atan2(gta.y, gta.x) + 0.35)
        cl = gC - gta * 62 + grr * 27
        cl.z = terrain_h(cl.x, cl.y) + 5.5
        dh = gC + gta * 34 + grr * 2 - cl
        dh.z = 0
        dh.normalize()
        tgt = cl + dh * 100 + Vector((0, 0, 100 * math.tan(math.radians(35))))
        lens = 16
    else:
        q = nc - axis(nc.z)
        ln = Vector((q.x, q.y, 0)).normalized()
        tn = Vector((-ln.y, ln.x, 0))
        hp = nc + ln * 9 - tn * 13 + Vector((0, 0, 0.1))
        human(hp, math.atan2((nc - hp).y, (nc - hp).x))
        cl = nc + ln * 26 - tn * 34 + Vector((0, 0, 6))
        tgt = nc + ln * 2 + tn * 4 + Vector((0, 0, 28))
        lens = 18
    realize(TLO_H, tlo, 'Tlo_czlowiek_')
    c3 = camera('gracz', tuple(cl), tuple(tgt), lens)
    sc.render.resolution_percentage = PCT
    for i, cam in enumerate((c1, c2, c3), 1):
        if i in CAMS:
            render(cam, os.path.join(HERE, f'{VER}_{i}.png' if PCT == 100 else f'prev_{i}.png'))


main()
