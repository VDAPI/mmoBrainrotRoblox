# Ruiny Smoczej Świątyni (Lodowe Szczyty, lvl 80–90) – wersja v02 (v01: git ec26a32d).
# Pradawne smocze sanktuarium: schody strzeżone przez dwa zwinięte kamienne smoki (jeden bez głowy, głowa leży
# w śniegu), kolumnada z filarów jak ułożone kręgi smoczego kręgosłupa, na wpół zawalona wielka sala, której
# sklepienie to żebra jak klatka piersiowa smoka, na tylnej ścianie kamienna głowa i skrzydła, a pośrodku
# na podwyższeniu ogromne, pęknięte kryształowe jajo świecące bursztynem. Paleniska z biało-niebieskim ogniem.
#   /tmp/bpyenv/bin/python build.py [--no-render] [--styk] [--cams 1,2,3] [--pct 50] [--samples 28]
#   --styk: wypisuje części, które nie dotykają podłoża ani sąsiadów, odkryte cięcia rur i prześwity pod bryłami
# v02 (2026-12-24): droga procesyjna-kręgosłup od traktu do schodów, dwa brukowane place, kamienny wyrm wokół miejsca
# Elity, płaskorzeźby i niskie misy zimnego ognia, strażnice-smoki przy drodze (`build_forecourt`); sigil bez poprzeczek.
# 1 jednostka = 1 stud. Blender Z w górę, GLB eksportowany Y w górę. Środek (0,0,0) = poziom śniegu przed schodami.
# Oś świątyni: wejście od −Y (schody), tylna ściana na +Y.
import bpy, bmesh, json, math, os, sys, random
from mathutils import Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]
VER = ARGS[ARGS.index('--ver') + 1] if '--ver' in ARGS else 'v02'
RENDER = '--no-render' not in ARGS
CAMS = [int(c) for c in ARGS[ARGS.index('--cams') + 1].split(',')] if '--cams' in ARGS else [1, 2, 3, 4]
PCT = int(ARGS[ARGS.index('--pct') + 1]) if '--pct' in ARGS else 100
SAMPLES = int(ARGS[ARGS.index('--samples') + 1]) if '--samples' in ARGS else 24
R = random.Random(80906)
TAU = math.tau

# ---------------------------------------------------------------- akumulatory geometrii (po materiale)
HELPERS = ('add', 'blk', 'spike', 'cyl', 'drift', 'jag', 'icicle', 'rubble', 'drum', 'mound', 'slab', 'sigil', 'prism_xz', 'lay', 'head')


class Acc:
    def __init__(self):
        self.parts = {}            # mat -> [verts, faces]
        self.els = []              # (verts, faces, mat, funkcja budująca): do kontroli styku i do skalowania posągów

    def add(self, verts, faces, mat, src=None):
        """mat: str albo funkcja(face_idx, normal, center) -> str"""
        fr = sys._getframe(1)
        while fr.f_code.co_name in HELPERS:
            fr = fr.f_back
        self.els.append((verts, faces, mat, src or f'{fr.f_code.co_name}:{fr.f_lineno}'))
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


CAPS = []      # końce rur: kontrola, czy cięcie nie wisi odkryte


def tube(path, radii, sides=6, flat=(1.0, 1.0), tip=True, roll=0.0, side=None, caps=True):
    """Rura wzdłuż ścieżki; promień radii[j]; ostatni punkt = szpic gdy tip. Rama przenoszona wzdłuż osi (v01 przeskakiwała
    przy pionie: skręcone pierścienie i ściany odwrócone do środka); otwarte końce zaślepione."""
    v, f = [], []
    m = min(len(radii), len(path) - (1 if tip else 0))
    N = side
    for j in range(m):
        T = (path[min(j + 1, len(path) - 1)] - path[max(j - 1, 0)]).normalized()
        if N is None:
            N = frame(T)[1]
        N = (N - T * N.dot(T)).normalized()
        B = T.cross(N)
        v += [path[j] + radii[j] * (math.cos(TAU * i / sides + roll) * flat[0] * N + math.sin(TAU * i / sides + roll) * flat[1] * B)
              for i in range(sides)]
    for j in range(m - 1):
        for i in range(sides):
            p, q = j * sides + i, j * sides + (i + 1) % sides
            f.append([p, q, q + sides, p + sides])
    e = (m - 1) * sides
    if tip:
        v.append(path[-1])
        f += [[e + i, e + (i + 1) % sides, len(v) - 1] for i in range(sides)]
    elif caps:
        f.append([e + i for i in range(sides)])
    if caps:
        f.append(list(range(sides))[::-1])
        fr = sys._getframe(1)
        for q in ([v[:sides]] if tip else [v[:sides], v[e:e + sides]]):
            CAPS.append((q, f'{fr.f_code.co_name}:{fr.f_lineno}'))
    return v, f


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


def lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]

MATDEF = {  # nazwa: (kolor, chropowatość, emisja, siła, metal[, alfa])
    'kamien': ('#857A6E', 0.88, None, 0, 0),         # ciepły, zwietrzały piaskowiec świątyni
    'kamien_ciemny': ('#5E554C', 0.9, None, 0, 0),
    'kamien_jasny': ('#AC9F8A', 0.85, None, 0, 0),   # schody, gzymsy, płyty
    'posadzka': ('#6F675E', 0.9, None, 0, 0),
    'zebro': ('#D9CDB4', 0.75, None, 0, 0),          # żebra i kręgi (kamień jak kość)
    'zebro_ciemne': ('#9E9078', 0.8, None, 0, 0),
    'posag': ('#828A8A', 0.85, None, 0, 0),          # chłodniejszy szary kamień posągów
    'posag_ciemny': ('#5F6362', 0.9, None, 0, 0),
    'snieg': ('#E4EAF2', 0.7, None, 0, 0),
    'lod': ('#8ECDE8', 0.12, '#62BDEB', 0.6, 0, 0.65),
    'braz': ('#4F8A78', 0.45, None, 0, 0.55),        # patynowany brąz (szpony kołyski, okucia)
    'zloto': ('#B48C46', 0.45, None, 0, 0.6),
    'zelazo': ('#2A292B', 0.55, None, 0, 0.7),
    'plotno': ('#6E2433', 0.9, None, 0, 0),          # wyblakły bordowy proporzec
    'ogien_zimny': ('#9FD4FF', 0.5, '#5AB0FF', 4.5, 0),
    'sigil_lod': ('#A8E8FF', 0.2, '#62CFFF', 2.2, 0),
    'sigil_bursztyn': ('#FFC060', 0.3, '#FF9A2E', 7.0, 0),
    'jajo_rdzen': ('#FFA010', 0.3, '#FF9000', 3.2, 0),
    'krysztal': ('#C8700E', 0.15, '#FF8A00', 0.7, 0, 0.55),
    'pekniecie': ('#FFD27A', 0.3, '#FFB040', 10.0, 0),
    # tło
    't_snieg': ('#D3DDEA', 0.75, None, 0, 0),
    't_droga': ('#8B8378', 0.95, None, 0, 0),
    't_czerwony': ('#C22A22', 0.6, None, 0, 0),
    't_skala': ('#4E545B', 0.9, None, 0, 0),
    't_daleka_skala': ('#5D6A86', 0.95, None, 0, 0),
    't_daleki_snieg': ('#AEBBD3', 0.9, None, 0, 0),
    't_sosna': ('#203C2A', 0.9, None, 0, 0),
    't_postac': ('#1A1C23', 0.8, None, 0, 0),
    't_peleryna': ('#3F6B9A', 0.8, None, 0, 0),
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
    """Czerwony gracz: 5 studów w grze (skala miejsca 1,5, więc 3,33 w sztuce). Tylko na renderach."""
    k = 5 / 1.5 / 5
    for z, size in ((1.9, (2.4, 1.2, 3.8)), (4.4, (1.4, 1.3, 1.2))):
        v, f = box(pos + Vector((0, 0, z * k)), [q * k for q in size], rot_z=face_a + math.pi / 2)
        TLO_H.add(v, f, 't_czerwony')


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
    sc.render.threads = 1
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




# ================================================================ Smocza Świątynia
Z = Vector((0, 0, 1))
FLOOR = 9.0            # poziom posadzki platformy
PLAT = (-34.0, 34.0, -16.0, 36.0)   # x0, x1, y0, y1
HALL_Y = [10.0, 14.5, 19.0, 23.5, 28.0]
EGG = Vector((0.0, 19.0, 0.0))


def smooth01(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def V(*a):
    return Vector(a)


def cyl(c, r, z0, z1, sides=12, mat='kamien', rot=0.0, r1=None, acc=None):
    r1 = r if r1 is None else r1
    rings = [[Vector((c[0] + rr * math.cos(rot + TAU * i / sides), c[1] + rr * math.sin(rot + TAU * i / sides), z))
              for i in range(sides)] for rr, z in ((r, z0), (r1, z1))]
    v, f = loft(rings)
    f.append(list(range(sides)))
    f.append(list(range(sides, 2 * sides)))
    (acc or MODEL).add(v, orient_out(v, f, Vector((c[0], c[1], (z0 + z1) / 2))), mat)


def prism_xz(prof, y0, y1, mat, acc=None):
    """Bryła z profilu (x,z) wyciągnięta wzdłuż Y (ściany z nieregularną koroną)."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(prof, prof[1:] + prof[:1]))
    if area < 0:
        prof = prof[::-1]
    n = len(prof)
    v = [Vector((x, y0, z)) for x, z in prof] + [Vector((x, y1, z)) for x, z in prof]
    f = []
    front = list(range(n))
    if newell([v[i] for i in front]).y > 0:
        front = front[::-1]
    back = list(range(n, 2 * n))
    if newell([v[i] for i in back]).y < 0:
        back = back[::-1]
    f += [front, back]
    for i in range(n):
        j = (i + 1) % n
        q = [i, j, n + j, n + i]
        dx, dz = prof[j][0] - prof[i][0], prof[j][1] - prof[i][1]
        outv = Vector((dz, 0, -dx))
        if newell([v[k] for k in q]).dot(outv) < 0:
            q = q[::-1]
        f.append(q)
    (acc or MODEL).add(v, f, mat)


def blk(c, size, mat='kamien', rot=0.0, tilt=(0.0, 0.0), taper=1.0, snow=0.72, under=None):
    v, f = box(c, size, rot_z=rot, tilt=tilt, taper=taper)

    def m(fi, n, cc):
        if snow and n.z > snow:
            return 'snieg'
        if under and n.z < -0.5:
            return under
        return mat
    MODEL.add(v, f, m)


def spike(base, dirv, length, w, mat, acc=None):
    T, N, B = frame(dirv)
    pts = [base + N * w + B * w * 0.6, base - N * w + B * w * 0.6, base - N * w - B * w * 0.6,
           base + N * w - B * w * 0.6, base + T * length]
    (acc or MODEL).add(*hull(pts), mat)


def icicle(top, length, rad=0.35):
    v, f = tube([top, top - Vector((0, 0, length))], [rad, rad], sides=4, tip=True, roll=R.uniform(0, 3), caps=False)
    MODEL.add(v, f, 'lod')


def drift(c, rad, mat='snieg'):
    v, f = ellipsoid(c, rad, nu=9, nv=4)
    MODEL.add(v, f, mat)


def rubble(c, s, mat='kamien', n=1, spread=2.0):
    for _ in range(n):
        p = Vector(c) + Vector((R.uniform(-spread, spread), R.uniform(-spread, spread), 0))
        ss = s * R.uniform(0.6, 1.3)
        blk(p + Vector((0, 0, ss * 0.25)), (ss, ss * R.uniform(0.6, 1.2), ss * R.uniform(0.5, 0.9)), mat,
            rot=R.uniform(0, TAU), tilt=(R.uniform(-.35, .35), R.uniform(-.35, .35)), taper=R.uniform(0.6, 0.95),
            snow=0.8)


def jag(center, rad, mat, k=9, seed=0):
    """Postrzępiony ułamek (kikut złamanego kamienia)."""
    rr = random.Random(seed)
    pts = [Vector(center) + Vector((rr.uniform(-1, 1) * rad[0], rr.uniform(-1, 1) * rad[1],
                                    rr.uniform(-1, 1) * rad[2])) for _ in range(k)]
    MODEL.add(*hull(pts), mat)


# ---------------------------------------------------------------- znak świątyni: zwinięty smok
# Ciało zwinięte w spiralę od ogona w środku, u góry łeb z profilu (dwa rogi, oko, rozwarta paszcza, kieł), na grzbiecie
# kolce. Jeden kształt wszędzie: słupy, cokoły, ściana, stela, proporce.
def _sign():
    v = [(.21, .98), (-.02, 1.16), (-.2, 1.12), (-.55, .98), (-.72, .99), (-.80, .84), (-.74, .76), (-.58, .77), (-.18, .72), (.16, .716),
         (-.34, .90), (-.17, 1.02), (-.05, .96), (-.18, .86),                       # 10-13 oko (otwór)
         (-.68, .60), (-.50, .50), (-.68, .52), (-.60, .41), (-.13, .55),           # 14 kieł, 15-18 żuchwa
         (.50, 1.14), (.84, 1.44), (.40, 1.33), (.13, 1.40), (.30, 1.70), (-.05, 1.38)]   # 19-21, 22-24 rogi
    f = [(1, 2, 11, 12), (2, 3, 10, 11), (3, 4, 5, 6, 7), (3, 7, 10), (7, 8, 13, 10), (8, 9, 12, 13), (9, 0, 12), (0, 1, 12), (6, 14, 7),
         (8, 15, 18), (15, 16, 17), (15, 17, 18), (8, 18, 9), (0, 19, 21, 1), (19, 20, 21), (1, 22, 24, 2), (22, 23, 24)]
    n, cy = 15, -0.2
    ring = []
    for i in range(n):                              # od szyi (80 stopni) wstecz do ogona
        t = i / (n - 1)
        a = math.radians(80 - 560 * t)
        q = 560 * t / 360
        r = 0.84 - 0.40 * q + (0.24 * max(0.0, 1 - 560 * t / 75) ** 2)
        w = 0.135 * (1 - t) ** 0.55 + 0.012
        ring.append((a, r, w))
    prev = (0, 9)                                   # zewnętrzny, wewnętrzny brzeg
    for i, (a, r, w) in enumerate(ring[1:], 1):
        o, k = len(v), len(v) + 1
        v += [((r + w) * math.cos(a), cy + (r + w) * math.sin(a)), ((r - w) * math.cos(a), cy + (r - w) * math.sin(a))]
        f.append((prev[1], k, o, prev[0]))
        if i in (1, 2, 3, 4, 5, 6, 7) and i != 1:     # kolce grzbietu
            m = math.radians(80 - 560 * (i - 0.25) / (n - 1))
            v.append(((r + w + .17) * math.cos(m), cy + (r + w + .17) * math.sin(m)))
            f.append((prev[0], o, len(v) - 1))
        prev = (o, k)
    out = []
    for q in f:
        ar = sum(v[q[i]][0] * v[q[(i + 1) % len(q)]][1] - v[q[(i + 1) % len(q)]][0] * v[q[i]][1] for i in range(len(q)))
        out.append(list(q) if ar > 0 else list(q)[::-1])
    cnt = {}
    for q in out:
        for i in range(len(q)):
            cnt[(q[i], q[(i + 1) % len(q)])] = 1
    return v, out, [e for e in cnt if (e[1], e[0]) not in cnt]


SIGN = _sign()


def sigil(center, normal, up, scale, depth=0.16, mat='sigil_lod', rim=None, keep=None):
    """Znak na ścianie; małe znaki bez ścianek bocznych (sama tarcza tuż przed licem). keep(x, y): które pola zostały (znak rozbity)."""
    n = normal.normalized()
    u = (up - n * up.dot(n)).normalized()
    w = u.cross(n)
    rim = scale >= 0.74 if rim is None else rim
    v2, faces, edges = SIGN
    if keep:
        faces = [q for q in faces if keep(sum(v2[i][0] for i in q) / len(q), sum(v2[i][1] for i in q) / len(q))]
        es = {(q[i], q[(i + 1) % len(q)]) for q in faces for i in range(len(q))}
        edges = [e for e in sorted(es) if (e[1], e[0]) not in es]
    top = depth * scale if rim else 0.05
    N = len(v2)
    vs = [center + (x * w + (y - 0.1) * u) * scale + n * top for x, y in v2]
    fs = [list(q) for q in faces]
    if rim:
        vs += [p - n * (top + 0.05) for p in vs]
        fs += [[b, a, a + N, b + N] for a, b in edges]
    MODEL.add(vs, fs, mat)


def bezier(p0, p1, p2, p3, t):
    u = 1 - t
    return p0 * u ** 3 + p1 * 3 * u * u * t + p2 * 3 * u * t * t + p3 * t ** 3


# ---------------------------------------------------------------- platforma, schody
def stone_var(fi, n, c):
    if n.z > 0.75:
        return 'snieg'
    h = noise.noise(Vector((c.x / 7, c.y / 7, c.z / 3)))
    return 'kamien_ciemny' if h > 0.3 else 'kamien'


def build_platform():
    x0, x1, y0, y1 = PLAT
    # cokół, trzy warstwy ciosów, gzyms
    blk(((x0 + x1) / 2, (y0 + y1) / 2, 0.9), (x1 - x0 + 2.4, y1 - y0 + 2.4, 1.8), 'kamien_ciemny', snow=0.9)
    layers = [(1.8, 4.6, 0.0), (4.6, 7.4, -0.35), (7.4, 8.4, -0.15)]
    for za, zb, ins in layers:
        v, f = box(((x0 + x1) / 2, (y0 + y1) / 2, (za + zb) / 2), (x1 - x0 + 2 * ins, y1 - y0 + 2 * ins, zb - za))
        MODEL.add(v, f, lambda fi, n, c: 'posadzka' if n.z > 0.5 else ('kamien' if c.z < 7 else 'kamien_ciemny'))
    # gzyms posadzki – osobne odcinki z przerwą na schody i wyłamanym narożnikiem
    for xa, xb in ((x0 - 0.9, -11.4), (-11.4 + 22.8, x1 - 5.0)):
        blk(((xa + xb) / 2, y0 - 0.1, 8.7), (xb - xa, 1.6, 0.9), 'kamien_jasny', snow=0.6)
    for sx in (x0 - 0.1, x1 + 0.1):
        # między gzymsem frontu a tylnym: w v01 zachodziły na siebie w narożnikach (dwie równe płaszczyzny = czarny kafel)
        ya, yb = (y0 + 0.7 if sx < 0 else y0 - 0.6), y1 - 0.7
        blk((sx, (ya + yb) / 2, 8.7), (1.6, yb - ya, 0.9), 'kamien_jasny', snow=0.6)
    v, f = box(((x0 + x1) / 2, y1 + 0.1, 8.7), (x1 - x0 + 1.8, 1.6, 0.9))
    MODEL.add(v, f, 'kamien_jasny')
    v, f = box(((x0 + x1) / 2, (y0 + y1) / 2, 8.75), (x1 - x0 - 0.4, y1 - y0 - 0.4, 0.5))
    MODEL.add(v, f, lambda fi, n, c: 'posadzka' if n.z > 0.5 else 'kamien_ciemny')
    # wyłamany narożnik (prawy przód) + gruz
    jag((x1 - 2.2, y0 + 0.5, 8.2), (3.0, 2.2, 1.4), 'kamien_ciemny', seed=3)
    for i in range(5):
        rubble((x1 - 1 + R.uniform(-3, 3), y0 - 3.5 + R.uniform(-2, 2), 0), 1.8, 'kamien')
    # wystające i brakujące ciosy na czole (ręczna robota)
    for i in range(16):
        x = R.uniform(x0 + 1, x1 - 1)
        if abs(x) < 13:
            continue
        z = R.choice([3.2, 6.0])
        blk((x, y0 - 0.05 - 0.03 * (i % 6), z), (R.uniform(2.5, 4.5), 1.5, 2.5), R.choice(['kamien', 'kamien_ciemny', 'kamien_jasny']),
            snow=0.8)
    for side in (-1, 1):
        for i in range(10):
            y = R.uniform(y0 + 2, y1 - 2)
            z = R.choice([3.2, 6.0])
            blk((side * (x1 + 0.05 + 0.03 * (i % 6)), y, z), (1.5, R.uniform(2.5, 4.5), 2.5),
                R.choice(['kamien', 'kamien_ciemny', 'kamien_jasny']), snow=0.8)
    # płyty środkowej alei (od schodów do podwyższenia)
    y = y0 + 0.4
    k = 0
    while y < EGG.y - 9.5:
        L = R.uniform(3.2, 4.2)
        for xs in (-2.6, 2.6):
            if (k * 3 + int(xs > 0)) % 7 == 5:
                continue                      # brakująca płyta
            h = R.uniform(0.18, 0.4)
            blk((xs + R.uniform(-.15, .15), y + L / 2, 9.0 + h / 2), (4.9, L - 0.3, h), 'kamien_jasny',
                rot=R.uniform(-.03, .03), snow=0.99)
        y += L
        k += 1
    # sople pod gzymsem
    for x in [x0 + 1.5 + 2.7 * i for i in range(26)]:
        if abs(x) < 12.5 or x > x1 - 5:
            continue
        icicle(Vector((x + R.uniform(-.6, .6), y0 - 0.6, 8.25)), R.uniform(0.8, 2.4), R.uniform(0.2, 0.35))


def build_stairs():
    global MODEL
    y0, yt = -34.0, PLAT[2]
    n = 12
    run = (yt - y0) / n
    rise = FLOOR / n
    for i in range(n):
        top = (i + 1) * rise
        ya = y0 + i * run
        w = 22.0 - (R.uniform(0, 1.2) if i % 4 == 1 else 0)
        off = R.uniform(-0.4, 0.4) if i % 4 == 1 else 0
        v, f = box((off, ya + run / 2 + (0.25 if i < n - 1 else 0), top / 2), (w, run + (0.5 if i < n - 1 else 0), top))
        MODEL.add(v, f, lambda fi, nn, c: 'kamien_jasny' if nn.z > 0.5 else ('kamien' if nn.y < -0.5 else 'kamien_ciemny'))
        # wyszczerbiona krawędź
        if i in (3, 8):
            jag((R.uniform(-6, 6), ya + 0.4, top - 0.2), (1.2, 0.6, 0.4), 'kamien_ciemny', seed=i)
    # policzki schodów (pochylone murki) z kamiennymi słupkami
    for s in (-1, 1):
        x = s * 12.6
        pts = []
        for xx in (x - 1.6, x + 1.6):
            pts += [V(xx, y0 - 0.5, 0), V(xx, y0 - 0.5, 3.0), V(xx, yt + 0.5, 0), V(xx, yt + 0.5, FLOOR + 2.4)]
        MODEL.add(*hull(pts), lambda fi, nn, c: 'kamien_jasny' if nn.z > 0.3 else 'kamien')
        blk((x, y0 - 0.3, 2.0), (4.2, 4.2, 4.0), 'kamien_ciemny', snow=0.7)
        blk((x, y0 - 0.3, 4.4), (4.8, 4.8, 0.8), 'kamien_jasny', snow=0.7)
        sigil(V(x, y0 - 2.45, 2.0), V(0, -1, 0), Z, 0.85, mat='sigil_lod')
        # zaspy przy policzkach
        for t in (0.15, 0.5, 0.82):
            yy = y0 + (yt - y0) * t
            drift(V(x - s * 2.4, yy, t * FLOOR + 0.3), (1.8, 3.4, 0.9))
    # zaspy u stóp
    drift(V(-9, -35.5, 0.0), (4.5, 2.6, 1.0))
    drift(V(8, -35.8, 0.0), (3.2, 2.0, 0.8))
    # płyty dróżki podejścia z v01: tylko losowania (reszta świątyni zostaje, gdzie była), drogę kładzie build_way
    keep, MODEL = MODEL, Acc()
    y = -36.5
    for k in range(9):
        L = R.uniform(2.6, 3.6)
        for xs in (-2.2, 2.2):
            if (k + (xs > 0)) % 4 == 3:
                continue
            blk((xs + R.uniform(-.5, .5), y - L / 2, 0.05), (4.0, L - 0.4, 0.5), 'kamien_ciemny',
                rot=R.uniform(-.08, .08), snow=0.99)
        y -= L
    MODEL = keep
    # słupy drogowe z sigilem przy dróżce
    for s, yy in ((-1, -50), (1, -53)):
        blk((s * 7.5, yy, 3.2), (2.2, 2.2, 6.4), 'kamien', tilt=(0.06 * s, 0.05), taper=0.75, snow=0.6)
        sigil(V(s * 7.5, yy - 0.94 - 0.012 * s, 3.4), V(0, -1, 0.043 - 0.06 * s), Z, 0.6)
        drift(V(s * 7.5, yy, 0), (2.6, 2.6, 0.9))


# ---------------------------------------------------------------- smocza głowa (posągi, ściana)
def head(P, F, U, s, jaw=0.35, mat='posag', eyes='sigil_lod', horns=True, ice=True, snow=0.72, eye=1.0):
    F = F.normalized()
    S = U.cross(F).normalized()
    U = F.cross(S).normalized()

    def W(x, y, z):
        return P + (F * x + S * y + U * z) * s

    def pm(fi, n, c):
        if n.z > snow:
            return 'snieg'
        if n.z < -0.45:
            return mat + '_ciemny' if mat in ('posag', 'zebro') else mat
        return mat

    sk = []
    for y in (-1, 1):
        sk += [W(-1.3, 1.1 * y, 0.9), W(-1.4, 1.2 * y, -0.4), W(0.4, 1.25 * y, 1.15), W(0.5, 1.0 * y, -0.55),
               W(2.2, 0.8 * y, 0.75), W(3.5, 0.6 * y, 0.45), W(3.7, 0.55 * y, -0.2), W(2.0, 0.85 * y, -0.5)]
    sk += [W(3.95, 0, 0.15), W(-0.3, 0, 1.55), W(1.6, 0, 1.0)]
    MODEL.add(*hull(sk), pm)
    # żuchwa
    ca, sa = math.cos(jaw), math.sin(jaw)

    def J(x, y, z):
        px, pz = x + 0.9, z + 0.4
        return W(px * ca + pz * sa - 0.9, y, -px * sa + pz * ca - 0.4)
    jw = []
    for y in (-1, 1):
        jw += [J(-1.0, 0.95 * y, -0.5), J(-0.8, 0.85 * y, -1.05), J(3.2, 0.5 * y, -0.55), J(3.3, 0.42 * y, -0.95)]
    MODEL.add(*hull(jw), pm)
    # zęby
    for y in (-1, 1):
        for x in (1.4, 2.3, 3.1):
            spike(W(x, 0.55 * y, -0.42 + 0.14 * max(0.0, x - 1.4)), -U + F * 0.15, 0.55 * s, 0.13 * s, 'kamien_jasny')
    # rogi
    if horns:
        for y in (-1, 1):
            path = [W(-0.6, 0.7 * y, 0.9), W(-2.0, 1.25 * y, 1.9), W(-3.3, 1.5 * y, 1.6), W(-4.1, 1.45 * y, 0.7)]
            v, f = tube(path, [0.42 * s, 0.33 * s, 0.22 * s], side=S, sides=5, tip=True)
            MODEL.add(v, f, pm)
            spike(W(-1.2, 1.2 * y, 0.1), F * -1 + S * 0.6 * y - U * 0.2, 1.4 * s, 0.25 * s, mat)
            spike(W(0.6, 0.9 * y, 1.1), U + F * -0.4 + S * 0.3 * y, 0.6 * s, 0.18 * s, mat)
        # grzebień
        for x in (-0.6, -1.3):
            spike(W(x, 0, 1.3 if x > -1 else 0.75), U - F * 0.9, (0.9 if x > -1 else 1.2) * s, 0.2 * s, mat)
    # oczy (lekka poświata)
    for y in (-1, 1):
        v, f = box(W(1.0, 1.08 * y, 0.62), (0.55 * s * eye, 0.25 * s * eye, 0.25 * s * eye),
                   rot_z=math.atan2(F.y, F.x))
        MODEL.add(v, f, eyes)
    if ice:
        for x in (0.8, 2.0, 2.9):
            icicle(W(x, 0.2, -0.3 if x > 1.5 else -1.0 - 0.6 * jaw), R.uniform(0.6, 1.4) * s / 1.3,
                   0.14 * s)


def fracture(c, n, r, seed):
    """Przełom szyi: ukośnie złamany kamień; brzeg w nierównych zębach (jeden wysoki odłam), wnętrze płytkie, z dużych łamanych płaszczyzn."""
    rr = random.Random(seed)
    n, S, B = frame(n)
    k, m = 10, 5
    c = c + n * r * 0.42                                     # płaskie cięcie szyi zostaje schowane pod przełomem
    tilt = rr.uniform(0, TAU)
    P = lambda a, q, z: c + (n * z + (S * math.cos(a) + B * math.sin(a)) * q) * r
    A = [TAU * (i + rr.uniform(-.28, .28)) / k for i in range(k)]
    teeth = [(0.5, -0.3, 0.34, -0.1, 0.72, 0.0, -0.26, 0.44, -0.36, 0.2)[(i + seed + 2) % k] + 0.2 * math.cos(a - tilt) for i, a in enumerate(A)]
    bite = [(1.0, 0.7, 0.94, 0.78, 1.02, 0.86, 0.66, 0.98, 0.72, 0.9)[(i + seed + 2) % k] for i in range(k)]      # wyłamania brzegu widać z przodu
    v = [P(a, 1.03, -0.95) for a in A] + [P(a, 1.06, -0.38) for a in A] + [P(a, q, t) for a, q, t in zip(A, bite, teeth)]
    f = [[j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i] for j in (0, 1) for i in range(k)]
    f = f[:k] + [t for q in f[k:] for t in (q[:3], [q[0], q[2], q[3]])]
    # wnętrze: pięć przesuniętych punktów i grzbiet obok środka, duże trójkątne lica
    v += [P(A[2 * i] + rr.uniform(0.1, 0.5), rr.uniform(0.34, 0.52), (0.24, -0.1, 0.3, 0.0, 0.14)[i] + 0.1 * math.cos(A[2 * i] - tilt)) for i in range(m)]
    v.append(P(tilt, 0.16, 0.22))
    for i in range(m):
        o, q, w = 2 * k + 2 * i, 2 * k + 2 * i + 1, 2 * k + (2 * i + 2) % k
        d, e = 3 * k + i, 3 * k + (i + 1) % m
        f += [[o, q, d], [q, w, d], [w, e, d], [d, e, len(v) - 1]]
    if newell([v[i] for i in f[-1]]).dot(n) < 0:
        f = [q[::-1] for q in f]
    MODEL.add(v, f, lambda fi, nn, cc: 'posag' if fi < 3 * k else ('zebro_ciemne' if nn.dot(n) < 0.8 else 'kamien_jasny'))
    for da, q, h, w in ((0.5, 0.45, 0.6, 0.5),):      # odłupane kliny, z tego samego jasnego łomu
        a = tilt + da
        o = P(a, q, -0.12)
        t, u = (S * -math.sin(a) + B * math.cos(a)) * r * w, (S * math.cos(a) + B * math.sin(a)) * r * w
        MODEL.add(*hull([o - t, o + t * 0.8, o - u * 0.7, o + u * 0.4, o + t * 0.3 + n * r * h, o - t * 0.5 + u * 0.1 + n * r * h * 0.55]),
                  lambda fi, nn, cc: 'zebro_ciemne' if nn.dot(n) < 0.35 else 'kamien_jasny')


# ---------------------------------------------------------------- zwinięty smok na cokole
def statue(cx, cy, face, broken=False, seed=1, K=1.25):
    global MODEL
    keep = MODEL
    MODEL = Acc()                  # posąg budowany w małej skali, potem powiększony o K wokół (cx, cy, 0)
    rr = random.Random(seed)
    C = V(cx, cy, 0)
    F = Vector((math.cos(face), math.sin(face), 0))
    S = Z.cross(F)
    # cokół
    blk((cx, cy, 0.4), (10.6, 10.6, 0.8), 'kamien_ciemny', snow=0.8)
    blk((cx, cy, 2.3), (9.0, 9.0, 3.0), 'kamien', snow=0.8, rot=0)
    blk((cx, cy, 4.05), (10.0, 10.0, 0.7), 'kamien_jasny', snow=0.6)
    for n in (F_axis := Vector((0, -1, 0)), Vector((-1 if cx > 0 else 1, 0, 0))):
        sigil(V(cx, cy, 2.3) + n * 4.52, n, Z, 0.75)
    base = 4.4

    def pm(fi, n, c):
        if n.z > 0.7:
            return 'snieg'
        if n.z < -0.5:
            return 'posag_ciemny'
        return 'posag'
    # ciało: od głowy w dół do ogona (ogon kończy się szpicem)
    # Pierwszy zwój leży na cokole (0,25 w płycie), dalszy kładzie się na nim i przechodzi w szyję.
    coil = []
    N = 30
    a0 = face + math.pi * 0.95
    for i in range(N + 1):
        t = i / N
        a = a0 + t * TAU * 1.55
        rad = 3.3 - 0.9 * t
        r = 0.55 + 1.15 * smooth01(t / 0.42)
        z = base + r * 0.95 - 0.25 + 3.1 * smooth01((t - 0.50) / 0.5)
        coil.append((V(cx + rad * math.cos(a), cy + rad * math.sin(a), z), r))
    pe = coil[-1][0]
    hp = C + F * 2.6 + V(0, 0, base + 12.4)      # nasada głowy
    if broken:           # szyja wygięta do przodu i ucięta: przełom patrzy na drogę
        cut = (F + Z * 0.12).normalized()
        end = pe + Z * 5.4 + F * 0.7
        neck = [bezier(pe, pe + Z * 3.2 - F * 1.2, end - cut * 2.6 + Z * 0.7, end, k / 6) for k in range(1, 7)]
    else:
        neck = [bezier(pe, pe + V(0, 0, 3.5), hp - F * 2.5 - V(0, 0, 2.5), hp, k / 10) for k in range(1, 11)]
    path = list(reversed(neck)) + [p for p, r in reversed(coil)]
    nn = len(neck)
    lo = 1.6 if broken else 1.25
    radii = [lo + (1.7 - lo) * i / nn for i in range(nn)] + [r for p, r in reversed(coil)]
    path[-1] = path[-1] + (path[-1] - path[-2]) * 0.8 - V(0, 0, 0.1)
    v, f = tube(path, radii[:-1], sides=8, tip=True)
    MODEL.add(v, f, pm)
    # brzuszne łuski: jaśniejszy pas (krótkie płytki) i grzbietowe kolce
    for i in range(1, len(path) - 3, 2):
        p, q = path[i], path[i + 1]
        T = (q - p).normalized()
        out = (p - V(cx, cy, p.z))
        out = out.normalized() if out.length > 0.1 else F
        up = (Z * 0.75 + out * 0.45).normalized()
        spike(p + up * radii[i] * 0.85, up - T * 0.35, 1.1 + 0.5 * radii[i], 0.28 * radii[i] + 0.1, 'posag')
    if broken:
        fracture(path[0], cut, radii[0], seed + 7)
    else:
        Fh = (F * 0.95 - Z * 0.25).normalized()
        head(hp + Fh * 0.6, Fh, Z, 1.3, jaw=0.42)
    # złożone skrzydła
    for y in (-1, 1):
        sh = C + V(0, 0, base + 3.3) - F * 1.9 + S * y * 1.6        # bark w grzbiecie zwoju
        pts = [sh, sh + V(0, 0, 1.4) - F * 0.3, C + V(0, 0, base + 10.6) - F * 3.4 + S * y * 3.3,
               C + V(0, 0, base + 2.2) - F * 3.9 + S * y * 3.7, C + V(0, 0, base + 5.0) - F * 4.4 + S * y * 3.0]
        pts += [p + S * y * 0.5 for p in pts[2:]]
        MODEL.add(*hull(pts), pm)
        v, f = tube([sh + V(0, 0, 0.6), C + V(0, 0, base + 10.9) - F * 3.4 + S * y * 3.5,
                     C + V(0, 0, base + 12.1) - F * 4.2 + S * y * 3.2], [0.5, 0.3], sides=5, tip=True)
        MODEL.add(v, f, pm)
    # przednie łapy: bark w zwoju, dłoń leży na płycie, pazury na jej krawędzi
    for y in (-1, 1):
        c = V(cx + F.x * 3.4 + y * 2.3, cy - 4.35, base + 0.42)
        a = C + F * 2.2 + S * y * 1.9 + V(0, 0, base + 2.3)
        b = (a + c) / 2 + V(y * 0.5, -0.5, 0.75)
        v, f = tube([a, b, c + V(0, 0.4, 0.25), c + V(0, -0.35, 0)], [0.85, 0.72, 0.6, 0.55], sides=6, flat=(1, 0.95), tip=False)
        MODEL.add(v, f, pm)
        for k in (-1, 0, 1):
            spike(c + V(k * 0.42, -0.2, -0.05), V(k * 0.12, -1, -0.62), 1.15, 0.2, 'posag_ciemny')
    part = MODEL
    MODEL = keep
    for vs, fs, m, src in part.els:
        MODEL.add([C + (p - C) * K for p in vs], fs, m, src)
    # zaspy na cokole i u stóp
    drift(C + F * -2.5 * K + S * 2 * K + V(0, 0, base * K - 0.1), (3.0, 2.6, 0.8))
    drift(C + F * 4 + S * -3 + V(0, 0, 0), (3.5, 2.2, 1.2))
    drift(C - F * 5 + V(0, 0, 0), (4.5, 3.0, 1.4))


# ---------------------------------------------------------------- filary-kręgosłupy kolumnady
SEG = 3.5
PROF = [(0.0, 1.5), (0.45, 2.15), (1.25, 2.4), (2.3, 2.3), (3.05, 1.95)]


def pillar(x, y, nseg, broken=False, lintel_h=None, seed=0):
    rr = random.Random(seed)
    out = Vector((1 if x > 0 else -1, 0, 0))
    z = FLOOR
    blk((x, y, z + 0.75), (5.6, 5.6, 1.5), 'kamien_ciemny', snow=0.7)
    blk((x, y, z + 1.85), (4.8, 4.8, 0.7), 'kamien', snow=0.7, taper=0.9)
    sigil(V(x, y, z + 0.8) + out * 2.82, out, Z, 0.42)
    z0 = z + 2.2
    rings = []
    shift = Vector((0, 0, 0))
    for k in range(nseg):
        shift = shift + Vector((rr.uniform(-.12, .12), rr.uniform(-.12, .12), 0))
        rot = math.pi / 8 + rr.uniform(-0.08, 0.08)
        for j, (dz, r) in enumerate(PROF):
            zz = z0 + k * SEG + dz
            rings.append([V(x, y, zz) + shift + Vector((r * math.cos(rot + TAU * i / 8), r * math.sin(rot + TAU * i / 8), 0))
                          for i in range(8)])
        top_ring_z = z0 + (k + 1) * SEG
    rings.append([V(x, y, top_ring_z) + shift + Vector((1.5 * math.cos(math.pi / 8 + TAU * i / 8),
                                                         1.5 * math.sin(math.pi / 8 + TAU * i / 8), 0)) for i in range(8)])
    v, f = loft(rings)
    t = len(v)
    topc = V(x, y, top_ring_z + (0.0 if broken else 0.0)) + shift
    v.append(topc)
    b = len(rings) - 1
    for i in range(8):
        f.append([b * 8 + i, b * 8 + (i + 1) % 8, t])

    def pm(fi, n, c):
        if n.z > 0.62:
            return 'snieg'
        u = (c.z - z0) % SEG
        if u < 0.35 or u > 3.0:
            return 'zebro_ciemne'
        return 'zebro'
    # orientacja: od osi
    ff = []
    for fc in f:
        pts = [v[i] for i in fc]
        c = sum(pts, Vector()) / len(pts)
        ax = V(x, y, c.z) + shift
        if newell(pts).dot(c - ax) < 0:
            fc = fc[::-1]
        ff.append(fc)
    MODEL.add(v, ff, pm)
    # wyrostki: kolczysty na zewnątrz (w dół), poprzeczne wzdłuż kolumnady
    for k in range(nseg):
        zc = z0 + k * SEG + 1.4
        c = V(x, y, zc) + shift
        spike(c + out * 1.9 + Z * 0.3, out - Z * 0.45, 2.8, 0.55, 'zebro')
        for sy in (-1, 1):
            spike(c + V(0, sy * 1.75, 0.15), V(0, sy, 0.25), 1.85, 0.38, 'zebro')
        spike(c - out * 1.9 + Z * 0.3, -out - Z * 0.6, 1.0, 0.4, 'zebro_ciemne')
    ztop = top_ring_z
    if broken:
        jag(topc + V(0, 0, 0.4), (1.7, 1.7, 0.9), 'zebro_ciemne', seed=seed + 11)
        drift(topc + V(0, 0, 0.35), (1.6, 1.6, 0.9))
    else:
        # kapitel: rozszerzona „czaszka” kręgu + płyta
        blk(topc + V(0, 0, 0.55), (4.6, 4.6, 1.2), 'zebro', taper=1.25, snow=0.7)
        blk(topc + V(0, 0, 1.6), (6.0, 6.0, 0.9), 'kamien_jasny', snow=0.6, under='kamien_ciemny')
        for k in range(3):
            icicle(topc + V(rr.uniform(-2.6, 2.6), rr.uniform(-2.6, 2.6), 1.12), rr.uniform(0.7, 1.8), 0.25)
        ztop = topc.z + 2.05
    return topc, ztop


def drum(a, b, r, mat='zebro', sides=8):
    a, b = Vector(a), Vector(b)
    T, N, B = frame(b - a)
    rings = [[p + r * (math.cos(TAU * i / sides) * N + math.sin(TAU * i / sides) * B) for i in range(sides)] for p in (a, b)]
    v, f = loft(rings)
    f.append(list(range(sides)))
    f.append(list(range(sides, 2 * sides)))
    MODEL.add(v, orient_out(v, f, (a + b) / 2), lambda fi, n, c: 'snieg' if n.z > 0.8 else mat)


def build_colonnade():
    cols = {}
    spec = [(20, -12, 7, False), (20, -4.5, 7, False), (20, 3, 4, True),
            (-20, -12, 7, False), (-20, -4.5, 2, True), (-20, 3, 6, False)]
    for i, (x, y, n, br) in enumerate(spec):
        cols[(x, y)] = pillar(x, y, n, br, seed=20 + i)
    # nadproża (tylko tam, gdzie oba filary całe)
    for x, ya, yb in ((20, -12, -4.5),):
        za = cols[(x, ya)][1]
        blk((x, (ya + yb) / 2, za + 0.7), (3.4, yb - ya + 6.0, 1.4), 'kamien_jasny', snow=0.6, under='kamien_ciemny')
        sigil(V(x + 1.72, (ya + yb) / 2, za + 0.7), V(1, 0, 0), Z, 0.45)
        sigil(V(x - 1.72, (ya + yb) / 2, za + 0.7), V(-1, 0, 0), Z, 0.45)
        for k in range(4):
            icicle(V(x + R.uniform(-1.4, 1.4), R.uniform(ya + 1, yb - 1), za - 0.05), R.uniform(0.8, 2.0), 0.25)
    # złamane nadproże: jeden koniec na filarze, drugi na posadzce
    za = cols[(-20, -12)][1]
    a = V(-20, -13.5, za + 0.6)
    b = V(-18.5, -1.0, FLOOR + 1.0)
    v, f = beam(a, b, 3.2, 1.3)
    MODEL.add(v, f, lambda fi, n, c: 'snieg' if n.z > 0.6 else 'kamien_jasny')
    # przewrócone bębny filara (-20,-4.5) leżą w poprzek posadzki
    p = V(-15.5, -6.2, FLOOR + 2.1)
    for k, (dx, dy) in enumerate(((0, 0), (3.9, 1.4), (7.8, 2.0))):
        q = p + V(dx, dy, -0.24 if k < 2 else -0.42)
        d = V(0.94, 0.34, 0) if k != 1 else V(0.88, 0.47, 0)
        drum(q, q + d * 3.3, 2.2 if k < 2 else 2.0)
        spike(q + d * 1.6 + V(0, 0, 2.0), V(0.1, -0.2, 1), 2.2, 0.5, 'zebro')
    drift(V(-13, -8.5, FLOOR), (3.6, 2.0, 0.9))
    # bęben filara (20,3) obok
    drum(V(23.5, 7.5, FLOOR + 1.8), V(25.2, 10.5, FLOOR + 1.75), 2.1)
    rubble(V(22, 5, FLOOR), 1.6, 'zebro', n=3)
    # zaspy przy bazach
    for (x, y) in cols:
        s = 1 if x > 0 else -1
        drift(V(x + s * 2.8, y + R.uniform(-1, 1), FLOOR), (2.4, 3.6, 1.1))


# ---------------------------------------------------------------- sala: murki, żebra, kręgosłup kalenicy
RIDGE_Z = 51.0


def rib_path(y, s):
    p0 = V(s * 18.0, y, FLOOR + 6.4)
    p1 = V(s * 25.5, y, FLOOR + 22.0)
    p2 = V(s * 15.0, y, RIDGE_Z + 1.0)
    p3 = V(s * 2.2, y, RIDGE_Z)
    return [bezier(p0, p1, p2, p3, k / 12) for k in range(13)]


def rib(y, s, cut=1.0, seed=0):
    path = rib_path(y, s)
    n = max(3, int(round(cut * 12)) + 1)
    path = path[:n]
    if cut == 1.0:
        path[-1] = V(s * 0.9, y, RIDGE_Z - 0.1)          # koniec w kręgu kalenicy, nie obok niego
    radii = [1.45 - 0.55 * i / 12 for i in range(len(path))]

    def pm(fi, nrm, c):
        if nrm.z > 0.62:
            return 'snieg'
        if nrm.z < -0.45:
            return 'zebro_ciemne'
        return 'zebro'
    v, f = tube(path, radii, side=V(0, 1, 0), sides=6, flat=(1.0, 0.75), tip=False, roll=0.5)
    MODEL.add(v, f, pm)
    if cut < 1.0:
        jag(path[-1], (1.2, 1.0, 1.2), 'zebro_ciemne', seed=seed)
    # sople pod żebrem (część wewnętrzna, nad salą)
    for k in range(6, len(path) - 1, 2):
        p = path[k]
        icicle(p - V(0, 0, radii[k] * 0.7), R.uniform(0.8, 2.2), 0.22)
    return path


def build_hall():
    # murki boczne (ruiny), z filarkami pod żebrami
    for s in (-1, 1):
        x = s * 18.5
        ys = [8.0] + HALL_Y + [31.0]
        for i in range(len(ys) - 1):
            ya, yb = ys[i], ys[i + 1]
            h = [5.5, 3.0, 4.8, 2.2, 5.0, 3.6][i] if s > 0 else [4.2, 2.0, 1.2, 3.4, 5.4, 4.0][i]
            prof = [(ya, FLOOR), (yb, FLOOR), (yb, FLOOR + h + R.uniform(-.6, .6)),
                    ((ya + yb) / 2 + 0.8, FLOOR + h - R.uniform(0.6, 1.6)), (ya, FLOOR + h + R.uniform(0, 1.0))]
            # profil w (y,z) → zbuduj w lokalnym układzie: zamiana osi
            n = len(prof)
            vs = [V(x - 1.1, yy, zz) for yy, zz in prof] + [V(x + 1.1, yy, zz) for yy, zz in prof]
            fs = [list(range(n)), list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
            MODEL.add(vs, orient_out(vs, fs, V(x, (ya + yb) / 2, FLOOR + h / 2)), stone_var)
        for i, y in enumerate(HALL_Y):
            blk((x, y, FLOOR + 3.3), (3.4, 3.4, 6.6), 'kamien', snow=0.7)
            blk((x, y, FLOOR + 6.7), (4.0, 4.0, 0.8), 'kamien_jasny', snow=0.6)
            if i % 2 == 0:
                sigil(V(x - s * 1.72, y, FLOOR + 3.6), V(-s, 0, 0), Z, 0.5)
    # żebra (lewa strona częściowo zawalona)
    cuts = {(-1, 0): 0.45, (-1, 1): 0.62, (1, 0): 0.92}
    for i, y in enumerate(HALL_Y):
        for s in (-1, 1):
            rib(y, s, cuts.get((s, i), 1.0), seed=100 + i * 2 + s)
    # kręgosłup kalenicy (od 2. pary żeber do ściany), przednia część zawalona
    ys = [16.0 + 1.85 * k for k in range(9)]
    for k, y in enumerate(ys):
        c = V(0, y, RIDGE_Z + 0.2)
        cyl(c, 1.9, RIDGE_Z - 1.0, RIDGE_Z + 1.1, sides=7, mat='zebro', rot=0.2 * k, r1=1.6)
        cyl(c, 1.3, RIDGE_Z - 1.4, RIDGE_Z - 1.0, sides=6, mat='zebro_ciemne')
        spike(c + V(0, 0, 1.0), V(0, -0.35, 1), 2.6 if k % 2 == 0 else 1.8, 0.55, 'zebro')
        for sx in (-1, 1):
            spike(c + V(sx * 1.6, 0, 0), V(sx, 0, -0.2), 1.6, 0.4, 'zebro_ciemne')
        if k % 2 == 0:
            icicle(c - V(R.uniform(-.6, .6), 0, 1.4), R.uniform(1.0, 2.6), 0.28)
    jag(V(0, 14.8, RIDGE_Z), (1.5, 1.2, 1.4), 'zebro_ciemne', seed=77)
    # zawalone kawałki na posadzce: kręgi kalenicy i odłamek żebra
    for k, p in enumerate((V(-7.5, 9.5, FLOOR + 1.2), V(-11.5, 12.5, FLOOR + 1.0), V(-4.5, 5.0, FLOOR + 0.9))):
        drum(p, p + V(0.7, 1.6, 0.4), 1.8 if k else 1.9, 'zebro')
        spike(p + V(0.3, 0.8, 1.6), V(0.6, -0.2, 0.8), 2.0, 0.45, 'zebro')
    seg = rib_path(10.0, -1)[6:11]
    off = V(3.0, -5.0, 0)
    pts = [V(p.x * 0.9, p.y, 0) + off for p in seg]
    pts = [V(-9 + (p.z - 30) * 0.35, 3.5 + (p.x + 12) * 0.8, FLOOR + 1.1) for p in seg]
    v, f = tube(pts, [1.1] * len(pts), sides=6, flat=(1.0, 0.75), tip=False)
    MODEL.add(v, f, lambda fi, n, c: 'snieg' if n.z > 0.6 else 'zebro')
    rubble(V(-12, 8, FLOOR), 1.4, 'zebro', n=4, spread=3)
    rubble(V(-14, 16, FLOOR), 1.3, 'kamien', n=4, spread=2.5)
    drift(V(-14.5, 13, FLOOR), (3.5, 5.5, 1.3))
    drift(V(15.5, 25, FLOOR), (2.6, 5, 1.0))
    # postrzępione proporce na żebrach
    for y in (HALL_Y[2], HALL_Y[4]):
        banner(y, 1)
    banner(HALL_Y[3], -1, short=True)


def banner(y, s, short=False):
    path = rib_path(y, s)
    top = path[8]
    w = 3.6
    L = 8.0 if short else 12.0
    x = top.x - s * 0.2
    zt = top.z - 0.9
    tops = [V(x, y - w / 2, zt), V(x, y + w / 2, zt)]
    bot = [V(x - s * 0.5, y - w / 2 + w * k / 4, zt - L + (1.6 if k % 2 else 0) + R.uniform(-.6, .6)) for k in range(5)]
    vs = tops + bot
    fs = [[0, 2, 3], [0, 3, 4], [0, 4, 1], [1, 4, 5], [1, 5, 6]]
    if newell([vs[i] for i in fs[0]]).x * s < 0:
        fs = [ff[::-1] for ff in fs]
    MODEL.add(vs, fs, 'plotno')
    vs2 = [V(p.x - s * 0.06, p.y, p.z) for p in vs]
    MODEL.add(vs2, [ff[::-1] for ff in fs], 'plotno')
    # wyblakły złoty znak
    c = V(x - s * 0.12, y, zt - 3.2)
    sigil(c, V(-s, 0, 0), Z, 1.15, mat='zloto', rim=False)
    cyl(top + V(0, 0, -0.3), 0.18, zt - 0.1, zt + 0.15, sides=4, mat='zelazo')


# ---------------------------------------------------------------- tylna ściana: pierś, głowa i skrzydła smoka
def crown_z(prof, x):
    top = [(px, pz) for px, pz in prof if px >= 0 and pz > FLOOR]
    top.sort()
    for (xa, za), (xb, zb) in zip(top, top[1:]):
        if xa <= x <= xb:
            return za + (zb - za) * (x - xa) / (xb - xa)
    return top[0][1]


def build_backwall():
    y0, y1 = 31.0, 35.0
    prof = [(-21, FLOOR), (21, FLOOR), (21, 30), (16, 33), (11, 38.5), (8, 48), (5.5, 56),
            (-5.5, 56), (-8, 48), (-11, 38.5), (-16, 33), (-21, 30)]
    prism_xz(prof, y0, y1, stone_var)
    # pasy ciosów (poziome gzymsy) na czole ściany
    for z, xa in ((16.0, 21.0), (23.0, 21.0), (30.5, 16.0), (38.5, 11.0)):
        blk((0, y0 - 0.25, z), (2 * xa, 0.7, 0.6), 'kamien_ciemny', snow=0.6)
    for k in range(18):
        x = R.uniform(-19, 19)
        z = R.uniform(FLOOR + 2, 29)
        if abs(x) < 8 and z > FLOOR + 2:
            continue
        blk((x, y0 - 0.2 - 0.02 * (k % 6), z), (R.uniform(2.5, 4.5), 0.5, R.uniform(1.6, 2.6)), R.choice(['kamien_ciemny', 'kamien_jasny']), snow=0.8)
    # przypory / pilastry
    for x in (-21.5, -12.5, 12.5, 21.5):
        h = 30.0 if abs(x) > 20 else 37.5
        blk((x, y0 - 0.6, (FLOOR + h) / 2), (2.8, 2.0, h - FLOOR), 'kamien_ciemny', snow=0.8)
        blk((x, y0 - 0.9, h + 0.4), (3.4, 2.8, 0.9), 'kamien_jasny', snow=0.6)
    # wnęka za jajem
    prism_xz([(-7, FLOOR + 3), (7, FLOOR + 3), (7, 31), (4.5, 35.5), (0, 37.5), (-4.5, 35.5), (-7, 31)],
             y0 - 0.5, y0, 'kamien_ciemny')
    sigil(V(0, y0 - 0.55, 29.5), V(0, -1, 0), Z, 3.2, mat='sigil_bursztyn')
    for x in (-5.3, 5.3):
        sigil(V(x, y0 - 0.55, 18.0), V(0, -1, 0), Z, 1.2, mat='sigil_lod')
    # szyja i głowa nad salą, patrzy w stronę schodów
    hp = V(0, 27.6, 58.6)
    F = V(0, -0.86, -0.51)
    U = V(0, -0.51, 0.86)
    neck = [V(0, 33.5, 52.0), V(0, 32.0, 56.5), V(0, 29.6, 58.8)]
    v, f = tube([V(0, 33.2, 46.0)] + neck + [hp - F * 0.2], [1.6, 5.0, 4.2, 3.6], sides=8, tip=True, roll=math.pi / 8)
    MODEL.add(v, f, lambda fi, n, c: 'snieg' if n.z > 0.72 else ('kamien_ciemny' if n.z < -0.4 else 'kamien'))
    for k, p in enumerate(neck):
        spike(p + V(0, 0.6, (3.6, 3.2, 1.6)[k]), V(0, 0.5, 1), (2.6, 2.3, 3.2)[k], 0.7, 'kamien')
    head(hp, F, U, 3.0, jaw=0.32, mat='kamien', eyes='sigil_bursztyn')
    # skrzydła: ramię, palce, kamienne błony (lewe złamane)
    for s in (-1, 1):
        sh = V(s * 7.5, 33.0, 49.0)
        el = V(s * 17.5, 33.6, 62.0)
        wr = V(s * 28.5, 34.2, 59.0)
        t1 = V(s * 37.0, 34.6, 45.0)
        t2 = V(s * 33.0, 34.6, 31.0)
        wc = V(s * 21.0, 33.0, 30.0)
        broken = s < 0
        v, f = tube([sh, el, wr], [1.5, 1.2, 1.0], sides=6, tip=False)
        MODEL.add(v, f, lambda fi, n, c: 'snieg' if n.z > 0.6 else 'kamien')
        spike(el, V(s * 0.3, 0, 1), 2.6, 0.6, 'kamien_jasny')

        def memb(pts):
            P = []
            for p in pts:
                P += [p + V(0, -0.35, 0), p + V(0, 0.35, 0)]
            MODEL.add(*hull(P), lambda fi, n, c: 'snieg' if n.z > 0.6 else ('kamien_ciemny' if abs(n.y) > 0.5 else 'kamien'))
        memb([sh + V(0, 0, -2), el - V(0, 0, 1.2), wr - V(0, 0, 1.0), wc])
        if not broken:
            memb([wr - V(0, 0, 0.6), t1, wc])
            memb([wr - V(0, 0, 0.6), t1, t2, wc])
            for t in (t1, t2):
                v, f = tube([wr, (wr + t) / 2 + V(s * 0.8, 0, 0.5), t], [0.75, 0.55], sides=5, tip=True)
                MODEL.add(v, f, 'kamien_jasny')
            for k in range(4):
                p = t2 + (wc - t2) * (0.15 + 0.2 * k)
                icicle(p + V(0, 0, 0.6), R.uniform(0.8, 2.2) + 0.7, 0.28)
        else:
            memb([wr - V(0, 0, 0.6), wr + (t2 - wr) * 0.45 + V(s * 1.5, 0, 0), wc])
            v, f = tube([wr, wr + (t1 - wr) * 0.4], [0.75, 0.65], sides=5, tip=False)
            MODEL.add(v, f, 'kamien_jasny')
            jag(wr + (t1 - wr) * 0.4, (0.9, 0.9, 0.9), 'kamien_ciemny', seed=5)
            # odłamek skrzydła na śniegu za platformą
            P = []
            for p in (V(-30, 40, 0.8), V(-37, 43, 0.5), V(-33, 47, 2.6)):
                p = p + V(0, 0, ground(p.x, p.y) - 1.0)
                P += [p, p + V(0.2, 0.3, 0.8)]
            MODEL.add(*hull(P), lambda fi, n, c: 'snieg' if n.z > 0.6 else 'kamien_ciemny')
            rubble(V(-34, 42, ground(-34, 42) - 0.35), 2.0, 'kamien', n=4, spread=3)
    # sople pod koroną ściany
    for x in (-18, -14, -9.5, -6.5, 6.5, 9.5, 14, 18):
        icicle(V(x, y0 - 0.15, crown_z(prof, abs(x)) - 0.3), R.uniform(1.0, 2.5), 0.3)


# ---------------------------------------------------------------- podwyższenie i jajo
EGG_C = None


def build_dais():
    global EGG_C
    cx, cy = EGG.x, EGG.y
    tiers = [(9.2, FLOOR, FLOOR + 1.0, 'kamien'), (7.2, FLOOR + 1.0, FLOOR + 2.0, 'kamien_jasny'),
             (5.3, FLOOR + 2.0, FLOOR + 3.2, 'kamien')]
    for r, za, zb, m in tiers:
        cyl((cx, cy), r, za, zb, sides=14, mat=m, rot=0.1)
    cyl((cx, cy), 9.6, FLOOR + 0.82, FLOOR + 1.05, sides=14, mat='kamien_jasny', rot=0.1)
    cyl((cx, cy), 5.55, FLOOR + 3.1, FLOOR + 3.45, sides=14, mat='braz', rot=0.1)
    # stopnie na podwyższenie od strony alei
    for k, (r0, z) in enumerate(((9.2, FLOOR + 1.0), (7.2, FLOOR + 2.0))):
        blk((cx, cy - r0 - 0.55, z - 0.5), (5.0, 1.4, 1.0), 'kamien_jasny', snow=0.99)
    # bursztynowe znaki świątyni w kręgu
    for k in range(10):
        a = TAU * k / 10 + 0.3
        if math.sin(a) < 0 and abs(math.cos(a)) < 0.42:
            continue                      # tu jest stopień
        c = V(cx + 8.3 * math.cos(a), cy + 8.3 * math.sin(a), FLOOR + 1.05)
        sigil(c, Z, V(math.cos(a), math.sin(a), 0), 0.6, mat='sigil_bursztyn')
    # świecące pęknięcia w posadzce rozchodzące się od podwyższenia
    for k in range(7):
        a = TAU * k / 7 + 0.5
        p = V(cx + 9.4 * math.cos(a), cy + 9.4 * math.sin(a), FLOOR + 0.03)
        if p.y > 29:
            continue
        d = V(math.cos(a), math.sin(a), 0)
        for j in range(4):
            dd = (d + V(-d.y, d.x, 0) * R.uniform(-0.6, 0.6)).normalized()
            q = p + dd * R.uniform(1.4, 2.4)
            v, f = beam(p, q, 0.22 - 0.04 * j, 0.06)
            MODEL.add(v, f, 'pekniecie' if j < 2 else 'sigil_bursztyn')
            p = q
    # jajo: kryształowa skorupa z wyłamaną dziurą, świecący bursztynowy rdzeń
    E = V(cx, cy, FLOOR + 3.2 + 5.5)
    EGG_C = E
    rx, rz = 4.0, 5.6
    nu, nv = 12, 9

    def ep(th, ph, k=1.0):
        rr = rx * math.cos(ph) * (1 - 0.16 * math.sin(ph)) * k
        return E + V(rr * math.cos(th), rr * math.sin(th), rz * math.sin(ph) * k)
    vs = []
    for j in range(nv + 1):
        ph = -math.pi / 2 + math.pi * j / nv
        for i in range(nu):
            th = TAU * i / nu + (0.13 if j % 2 else 0)
            vs.append(ep(th, ph))
    fs = []
    hole_dir = V(0.5, -0.62, 0.6).normalized()
    shell_faces = []
    for j in range(nv):
        for i in range(nu):
            a = j * nu + i
            b = j * nu + (i + 1) % nu
            q = [a, b, b + nu, a + nu]
            c = sum((vs[k] for k in q), Vector()) / 4
            if (c - E).normalized().dot(hole_dir) > 0.76:
                continue
            fs.append(q)
    MODEL.add(vs, orient_out(vs, fs, E), 'krysztal')
    # wewnętrzna strona skorupy (żeby dziura miała grubość)
    vs_in = [E + (p - E) * 0.93 for p in vs]
    MODEL.add(vs_in, [ff[::-1] for ff in orient_out(vs_in, fs, E)], 'krysztal')
    v, f = ellipsoid(E + V(0, 0, -0.3), (2.9, 2.9, 4.1), nu=10, nv=6)
    MODEL.add(v, f, 'jajo_rdzen')
    # świecące pęknięcia na skorupie
    rr = random.Random(9)
    for k in range(6):
        th = math.atan2(hole_dir.y, hole_dir.x) + rr.uniform(-1.2, 1.2)
        ph = math.asin(hole_dir.z) - 0.35 + rr.uniform(-0.15, 0.15)
        p = ep(th, ph, 1.03)
        for j in range(4):
            th += rr.uniform(-0.35, 0.35)
            ph -= rr.uniform(0.2, 0.38)
            q = ep(th, ph, 1.03)
            v, f = beam(p, q, 0.24 - 0.03 * j, 0.14, up=(p - E).normalized())
            MODEL.add(v, f, 'pekniecie')
            p = q
    # odłamki skorupy na podwyższeniu
    for k in range(5):
        a = rr.uniform(-2.4, -0.6)
        d = rr.uniform(4.0, 5.0)
        c = V(cx + d * math.cos(a), cy + d * math.sin(a), FLOOR + 3.45)
        pts = [c + V(rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(0, 0.25)) * rr.uniform(0.9, 1.5) for _ in range(5)]
        pts += [c + V(0, 0, 0.9)]
        MODEL.add(*hull(pts), 'krysztal')
    # brązowe szpony kołyski
    for k in range(4):
        a = TAU * k / 4 + math.pi / 4
        d = V(math.cos(a), math.sin(a), 0)
        path = [E + d * 4.9 + V(0, 0, -5.4), E + d * 5.0 + V(0, 0, -3.0), E + d * 4.4 + V(0, 0, 0.6),
                E + d * 3.0 + V(0, 0, 3.0)]
        v, f = tube(path, [0.75, 0.6, 0.38], sides=5, tip=True)
        MODEL.add(v, f, 'braz')
        spike(E + d * 4.9 + V(0, 0, -2.0), d + V(0, 0, 0.6), 1.3, 0.3, 'braz')
    LIGHTS.append((E + V(0, 0, 0.2), 1500, (1.0, 0.55, 0.15)))
    LIGHTS.append((E + V(0, -6.5, 1.0), 4500, (1.0, 0.58, 0.2)))
    LIGHTS.append((E + V(0, 0, 14.0), 6000, (1.0, 0.6, 0.25)))
    LIGHTS.append((V(0, 30.0, 26.0), 1200, (1.0, 0.6, 0.25)))


# ---------------------------------------------------------------- paleniska z zimnym ogniem
def brazier(pos, big=1.0):
    s = big
    top = pos + V(0, 0, 5.2 * s)
    for k in range(3):
        a = TAU * k / 3 + 0.4
        foot = pos + V(math.cos(a) * 1.7 * s, math.sin(a) * 1.7 * s, 0)
        v, f = beam(foot, top - V(0, 0, 0.6 * s) + V(math.cos(a) * 0.5 * s, math.sin(a) * 0.5 * s, 0), 0.4 * s, 0.4 * s)
        MODEL.add(v, f, 'zelazo')
        spike(foot + V(0, 0, 0.2), V(math.cos(a), math.sin(a), -0.6), 0.8 * s, 0.25 * s, 'zelazo')
    bowl = ellipsoid(top, (2.0 * s, 2.0 * s, 0.9 * s), nu=8, nv=4)
    MODEL.add(*bowl, 'zelazo')
    cyl(top, 2.15 * s, top.z + 0.3 * s, top.z + 0.65 * s, sides=8, mat='braz')
    # języki płomienia: wygięte, skręcone, różnej wysokości (nie stożki)
    for k, (dx, dy, h) in enumerate(((0, 0, 5.0), (0.9, 0.3, 3.0), (-0.8, 0.5, 3.6), (0.1, -0.9, 2.8), (-0.4, -0.5, 2.2))):
        b = top + V(dx * s, dy * s, 0.4 * s)
        sw = V(-dy, dx, 0) * 0.5 if k else V(0.4, -0.3, 0)
        r0 = (1.2 if k == 0 else 0.62) * s
        path = [b, b + V(dx * 0.2, dy * 0.2, h * 0.3 * s) + sw * 0.3 * s, b + V(dx * 0.1, dy * 0.1, h * 0.62 * s) - sw * 0.6 * s,
                b + V(dx * 0.35, dy * 0.35, h * s) + sw * s]
        v, f = tube(path, [r0, r0 * 0.85, r0 * 0.5], sides=5, tip=True, roll=k, caps=False)
        MODEL.add(v, f, 'ogien_zimny')
    LIGHTS.append((top + V(0, 0, 3.5 * s), 2600 * s, (0.62, 0.82, 1.0)))


def build_braziers():
    for s in (-1, 1):
        brazier(V(s * 12.6, -38.6, 0.0), 1.0)
        brazier(V(s * 10.5, -13.0, FLOOR), 0.95)
        brazier(V(s * 11.5, EGG.y + 1.5, FLOOR), 0.9)


def build_statues():
    statue(-22.8, -27.5, math.radians(-68), broken=False, seed=1)
    statue(22.8, -27.5, math.radians(-112), broken=True, seed=2)
    # głowa prawego posągu leży w śniegu, na wpół zasypana
    # pysk zwrócony ku drodze, żuchwa w śniegu, kark z tym samym jasnym przełomem
    P = V(22.4, -39.0, 3.0)
    F = V(-0.45, -0.89, -0.05).normalized()
    U = V(-0.24, -0.06, 1.0)
    head(P, F, U, 1.62, jaw=0.52, mat='posag', eyes='posag_ciemny', ice=False, snow=0.95, eye=1.55)
    e = P - F * 2.8 - V(0, 0, 1.0)
    v, f = tube([P + F * 0.4, e], [1.45, 1.9], sides=8, tip=False, roll=0.3)
    MODEL.add(v, f, lambda fi, n, c: 'snieg' if n.z > 0.85 else 'posag')
    fracture(e, -F, 1.9, 19)
    drift(V(24.9, -38.4, -0.4), (2.4, 4.2, 1.5))
    drift(V(21.4, -41.6, -0.5), (2.6, 3.4, 1.1))
    for k in range(5):
        rubble(V(26.5 + R.uniform(-3, 3), -36 + R.uniform(-3, 3), 0), 1.2, 'posag')
    jag(V(24.5, -33.5, 0.6), (1.4, 1.2, 0.8), 'posag_ciemny', seed=31)


# ---------------------------------------------------------------- przedpole (v02): droga, dwa place, strażnicy
COURT = Acc()
ELITE = (-28.0, -62.0)      # wolne koło Elity r 15 (Data/WorldModels camp.elite)
NEST = (28.0, -62.0)        # plac smoczych pomiotów r 17
WAY_END = -96.6             # brzeg drogi głównej leży na y ok. -98,9
_T = json.load(open(os.path.join(HERE, 'teren.json')))


def ground(x, y):
    """Teren gry w studach sztuki nad podstawą modelu (teren.json: zrzut world_audit; pady gry wyrównują pas drogi)."""
    if abs(x) < 24 and -76 < y < -18:
        return 0.0
    fx, fy = (x - _T['x']) / _T['krok'], (y - _T['y']) / _T['krok']
    i, j = int(max(0, min(len(_T['rows'][0]) - 2, fx))), int(max(0, min(len(_T['rows']) - 2, fy)))
    u, v = max(0, min(1, fx - i)), max(0, min(1, fy - j))
    r = _T['rows']
    return (r[j][i] * (1 - u) + r[j][i + 1] * u) * (1 - v) + (r[j + 1][i] * (1 - u) + r[j + 1][i + 1] * u) * v


SLABS = []     # (wielokąt, środek, wierzch, pochylenie): rysy pazurów leżą na płycie, nie nad nią


def on_slab(x, y, only=None):
    for s in reversed(SLABS if only is None else [only]):
        poly, cx, cy, top, tl = s
        n = len(poly)
        odd = sum((a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0] for a, b in zip(poly, poly[1:] + poly[:1])) % 2
        if odd or only is not None:
            return ground(x, y) + top + (x - cx) * tl[0] + (y - cy) * tl[1], s
    return ground(x, y) + 0.05, None


def slab(poly, top, mat, bev=0.16, tilt=(0.0, 0.0)):
    """Płyta bruku: skośne boki od gruntu do wierzchu, bez spodu; leży na gruncie gry (też na skarpie)."""
    n = len(poly)
    cx, cy = sum(p[0] for p in poly) / n, sum(p[1] for p in poly) / n
    SLABS.append((list(poly), cx, cy, top, tilt))
    lo, hi = [], []
    for x, y in poly:
        g = ground(x, y)
        d = math.hypot(x - cx, y - cy) or 1
        k = max(0.0, 1 - bev / d)
        lo.append(V(x, y, g - 0.35))
        hi.append(V(cx + (x - cx) * k, cy + (y - cy) * k, g + top + (x - cx) * tilt[0] + (y - cy) * tilt[1]))
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))
    if area < 0:
        lo, hi = lo[::-1], hi[::-1]
    f = [list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    MODEL.add(lo + hi, f, mat)


def mound(x, y, rx, ry, h, rot=0.0, seed=0, n=9, inner=0.55):
    """Nawiany śnieg: nieregularna czapa z brzegiem w gruncie."""
    rr = random.Random(seed * 7919 + int(x * 31) + int(y * 17))
    c, s = math.cos(rot), math.sin(rot)
    ks = [rr.uniform(0.78, 1.18) for _ in range(n)]
    v = []
    for q, z in ((1.0, -0.12), (inner, 0.72 * h)):
        for i in range(n):
            a = TAU * i / n
            px, py = rx * ks[i] * q * math.cos(a), ry * ks[i] * q * math.sin(a)
            X, Y = x + px * c - py * s, y + px * s + py * c
            v.append(V(X, Y, ground(X, Y) + z * (1 if q == 1 else rr.uniform(0.85, 1.15))))
    v.append(V(x + rr.uniform(-.1, .1) * rx, y + rr.uniform(-.1, .1) * ry, ground(x, y) + h))
    f = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [[n + i, n + (i + 1) % n, 2 * n] for i in range(n)]
    MODEL.add(v, f, 'snieg')


def claw_mark(x, y, rot=0.0, s=1.0):
    """Trzy rysy pazura wypełnione zimnym blaskiem (leżą w płycie)."""
    c, q = math.cos(rot), math.sin(rot)
    here = on_slab(x, y)[1]
    for k, (dx, L) in enumerate(((-0.55, 0.75), (0.0, 1.0), (0.55, 0.75))):
        pts = [(dx * s + 0.12 * s, L * s), (dx * s, 0.0), (dx * s - 0.2 * s, -L * s)]
        w = [0.03, 0.13, 0.02]
        v = []
        for (px, py), ww in zip(pts, w):
            for e in (-1, 1):
                a, b = px + e * ww * s, py
                X, Y = x + a * c - b * q, y + a * q + b * c
                h, own = on_slab(X, Y)
                v.append(V(X, Y, (h if own else on_slab(X, Y, here)[0]) + 0.07))
        MODEL.add(v, [[0, 1, 3, 2][::-1], [2, 3, 5, 4][::-1]], 'sigil_lod')


def tone(x, y, rr, light=0.12):
    h = noise.noise(Vector((x / 9, y / 9, 4.4))) + rr.uniform(-.25, .25)
    return 'kamien_jasny' if h > 0.42 - light else ('kamien_ciemny' if h < -0.12 else 'kamien')


def build_way():
    """Droga procesyjna: kręgosłup smoka. Środkiem kręgi z jasnego kamienia, od nich skośne płyty-żebra, krawężniki;
    od schodów po skarpie aż do traktu."""
    rr = random.Random(411)
    pitch, y, k = 3.5, -36.6, 0
    while y - pitch > WAY_END:
        yc = y - pitch / 2
        slope = ground(0, yc - 1.5) > 0.25
        if k % 6 != 4 or slope:
            w, h = 1.55, pitch / 2 - 0.12
            slab([(-w * 0.62, yc + h), (w * 0.62, yc + h), (w, yc + 0.35), (w * 0.8, yc - h), (-w * 0.8, yc - h), (-w, yc + 0.35)],
                 0.34, 'zebro', tilt=(rr.uniform(-.02, .02), 0))
            if k % 4 == 2 and not slope:
                claw_mark(0, yc, s=0.95)
        for s in (-1, 1):
            if rr.random() < 0.10 and not slope:
                continue
            x0, x1 = 1.85, 5.75 + rr.uniform(-.25, .2)
            a, b = yc + pitch / 2 - 0.14, yc - pitch / 2 + 0.14
            sk = 0.9          # żebra odchylone ku traktowi
            dx = rr.uniform(-.06, .1)
            quad = [(s * (x0 + dx), a), (s * (x1 + dx), a - sk), (s * (x1 + dx), b - sk), (s * (x0 + dx), b)]
            t, m = rr.uniform(0.2, 0.32), tone(s * 4, yc, rr, 0.2)
            tl = (rr.uniform(-.025, .025), rr.uniform(-.02, .02))
            if rr.random() < 0.3:        # pęknięta na dwoje
                q = rr.uniform(0.35, 0.65)
                m1 = (quad[0][0] + (quad[1][0] - quad[0][0]) * q, quad[0][1] + (quad[1][1] - quad[0][1]) * q)
                q2 = q + rr.uniform(-.18, .18)
                m2 = (quad[3][0] + (quad[2][0] - quad[3][0]) * q2, quad[3][1] + (quad[2][1] - quad[3][1]) * q2)
                g = 0.1 * s
                slab([quad[0], (m1[0] - g, m1[1]), (m2[0] - g, m2[1]), quad[3]], t, m, tilt=tl)
                slab([(m1[0] + g, m1[1]), quad[1], quad[2], (m2[0] + g, m2[1])], t - 0.06, m, tilt=(-tl[0], tl[1]))
            else:
                slab(quad, t, m, tilt=tl)
            # krawężnik
            if rr.random() < 0.8:
                xa, xb = 6.15, 7.0
                slab([(s * xa, a - 1.0), (s * xb, a - 1.15), (s * xb, b - 1.0), (s * xa, b - 0.85)], rr.uniform(0.42, 0.55), 'kamien_ciemny',
                     bev=0.12, tilt=(0, rr.uniform(-.03, .03)))
        y -= pitch
        k += 1
    # nawiany śnieg na drodze (niski: idzie się po nim)
    for i, (x, yy, rx, ry, ro) in enumerate(((4.4, -41.5, 2.6, 1.5, 0.3), (-4.6, -47.0, 2.8, 1.4, -0.2), (3.8, -57.5, 3.0, 1.5, 0.5),
                                            (-3.6, -66.0, 2.6, 1.6, 0.1), (4.6, -74.5, 2.8, 1.7, -0.4), (-4.8, -86.0, 2.4, 1.9, 0.3))):
        mound(x, yy, rx, ry, 0.5, ro, seed=i)


def rib_gate(y, broken=()):
    """Para kamiennych żeber nad drogą (ten sam motyw co sklepienie sali)."""
    for s in (-1, 1):
        x = 8.7
        blk((s * x, y, 0.45), (2.5, 2.7, 1.5), 'kamien_ciemny', rot=0.05 * s, snow=0.7, taper=0.86)
        path = [bezier(V(s * x, y, 0.9), V(s * (x + 2.0), y, 5.0), V(s * (x + 0.6), y, 9.6), V(s * (x - 4.2), y, 12.2), t / 7) for t in range(8)]
        rad = [0.95 - 0.09 * t for t in range(8)]
        cut = 4 if s in broken else 8

        def pm(fi, n, c):
            return 'snieg' if n.z > 0.66 and c.z > 5 else ('zebro_ciemne' if n.z < -0.5 or c.z < 1.7 else 'zebro')
        v, f = tube(path[:cut], rad[:7] if cut == 8 else rad[:cut], side=V(0, 1, 0), flat=(0.8, 1.0), tip=cut == 8)
        MODEL.add(v, f, pm)
        if cut < 8:
            jag(path[cut - 1], (0.75, 0.7, 0.6), 'zebro_ciemne', seed=int(y * 3) % 97)
            v, f = tube([V(s * (x + 1.4), y - 1.4, 0.35), V(s * (x + 2.0), y - 3.1, 0.5), V(s * (x + 1.7), y - 4.9, 0.1)], [0.6, 0.5], sides=5, tip=True)
            MODEL.add(v, f, 'zebro')
        spike(path[3] + V(s * 0.6, 0, 0.2), V(s, 0, 0.35), 1.3, 0.3, 'zebro')
        mound(s * (x + 0.7), y - 0.3, 2.2, 2.2, 0.8, seed=int(abs(y)))


def low_brazier(x, y, lit=True, s=1.0):
    """Niska misa z zimnym ogniem: kamienna, na trzech szponach; płonie nisko przy ziemi."""
    g = ground(x, y)
    b = V(x, y, g)
    cyl((x, y), 1.75 * s, g - 0.4, g + 0.35, sides=8, mat='kamien_ciemny')
    for k in range(3):
        a = TAU * k / 3 + 0.5
        d = V(math.cos(a), math.sin(a), 0)
        v, f = tube([b + d * 1.0 * s + V(0, 0, 0.3), b + d * 1.75 * s + V(0, 0, 1.2 * s), b + d * 1.35 * s + V(0, 0, 2.5 * s)], [0.34 * s, 0.28 * s], sides=4, tip=True)
        MODEL.add(v, f, 'braz')
    rings = [[V(x + r * s * math.cos(TAU * i / 8), y + r * s * math.sin(TAU * i / 8), g + z * s) for i in range(8)]
             for r, z in ((0.7, 0.75), (1.55, 1.35), (1.7, 1.85), (1.35, 1.85), (1.2, 1.55))]
    v, f = loft(rings)
    f.append([32 + i for i in range(8)])
    MODEL.add(v, f, lambda fi, n, c: 'zelazo' if fi < 24 else 'ogien_zimny')
    for k, (dx, dy, h, r) in enumerate(((0.1, 0, 2.7, 0.62), (0.6, 0.35, 1.5, 0.4), (-0.6, 0.3, 1.8, 0.42), (0.0, -0.65, 1.4, 0.4))):
        p = V(x + dx * s, y + dy * s, g + 1.5 * s)
        path = [p, p + V(0.12, -0.08, h * 0.4) * s, p + V(-0.12, 0.1, h) * s]
        v, f = tube(path, [r * s, r * 0.72 * s], sides=5, tip=True, roll=k, caps=False)
        MODEL.add(v, f, 'ogien_zimny')
    LIGHTS.append((b + V(0, 0, 3.4), 1500, (0.62, 0.82, 1.0)))


def build_elite_court():
    """Miejsce Elity: okrągły dziedziniec z medalionem zwiniętego wyrma, opasany ciałem kamiennego wyrma."""
    cx, cy = ELITE
    rr = random.Random(77)
    # medalion
    slab([(cx + 4.3 * math.cos(TAU * i / 14), cy + 4.3 * math.sin(TAU * i / 14)) for i in range(14)], 0.22, 'kamien_ciemny', bev=0.25)
    N = 22
    pts = []
    for i in range(N + 1):
        t = i / N
        a = 2.2 + t * TAU * 1.75
        r = 0.55 + 3.0 * t
        pts.append((r * math.cos(a), r * math.sin(a), 0.12 + 0.42 * math.sin(math.pi * min(1, 0.12 + t * 0.95)) ** 0.7, a))
    v, f = [], []
    for i, (px, py, w, a) in enumerate(pts):
        d = V(math.cos(a), math.sin(a), 0)
        c = V(cx + px, cy + py, 0)
        v += [c - d * w + V(0, 0, 0.2), c + V(0, 0, 0.24 + 0.32 * w), c + d * w + V(0, 0, 0.2)]
        if i:
            b = 3 * (i - 1)
            f += [[b, b + 1, b + 4, b + 3], [b + 1, b + 2, b + 5, b + 4]]
    f = [q if newell([v[k] for k in q]).z > 0 else q[::-1] for q in f]
    MODEL.add(v, f, 'zebro')
    # głowa wyrma w środku zwoju i świecące oko
    hx, hy = cx + pts[0][0], cy + pts[0][1]
    slab([(hx - 0.75, hy + 0.1), (hx - 0.3, hy + 0.65), (hx + 0.55, hy + 0.3), (hx + 0.95, hy - 0.35), (hx + 0.1, hy - 0.6)], 0.42, 'zebro', bev=0.2)
    MODEL.add([V(hx + 0.0, hy - 0.05, 0.45), V(hx + 0.35, hy + 0.02, 0.45), V(hx + 0.1, hy + 0.25, 0.45)], [[0, 1, 2]], 'sigil_lod')
    # zimny blask w rowku wokół medalionu (przerywany)
    for i in range(20):
        if i in (3, 4, 11, 16):
            continue
        a, b = TAU * i / 20, TAU * (i + 1) / 20
        q = [V(cx + r * math.cos(t), cy + r * math.sin(t), 0.1) for r, t in ((4.42, a), (4.72, a), (4.72, b), (4.42, b))]
        MODEL.add(q, [[0, 1, 2, 3]], 'sigil_lod')
    # pierścienie płyt
    for ri, (r0, r1, n, miss) in enumerate(((4.9, 7.9, 11, 0.0), (8.1, 11.2, 16, 0.08), (11.4, 14.4, 21, 0.18), (14.6, 17.3, 25, 0.34))):
        off = rr.uniform(0, 1)
        for i in range(n):
            a0, a1 = TAU * (i + off) / n, TAU * (i + 1 + off) / n
            am = (a0 + a1) / 2
            toward = math.cos(am)            # od strony drogi bruk jest cały
            if rr.random() < miss * (1.2 - 0.9 * toward):
                continue
            g0, g1 = 0.1 / r0, 0.1 / r1
            j = rr.uniform(-.12, .12)
            P = [(r0, a0 + g0), (r1 + j, a0 + g1), (r1 + j, a1 - g1), (r0, a1 - g0)]
            poly = [(cx + r * math.cos(a), cy + r * math.sin(a)) for r, a in P]
            m = 'kamien_ciemny' if (ri == 1 and i % 4 == 0) else tone(poly[0][0], poly[0][1], rr)
            t = rr.uniform(0.16, 0.3)
            if rr.random() < 0.24:          # ułamany róg
                c = rr.randrange(4)
                p, q, w = poly[c - 1], poly[c], poly[(c + 1) % 4]
                k1, k2 = rr.uniform(.35, .6), rr.uniform(.35, .6)
                poly = poly[:c] + [(q[0] + (p[0] - q[0]) * k1, q[1] + (p[1] - q[1]) * k1), (q[0] + (w[0] - q[0]) * k2, q[1] + (w[1] - q[1]) * k2)] + poly[c + 1:]
            slab(poly, t, m, tilt=(rr.uniform(-.025, .025), rr.uniform(-.025, .025)))
    for k in range(4):                       # znaki pazurów na czterech płytach
        a = TAU * k / 4 + 0.55
        claw_mark(cx + 9.6 * math.cos(a), cy + 9.6 * math.sin(a), a - math.pi / 2, 0.8)
    for i, (r, a, rx, ry, h) in enumerate(((13.0, 2.5, 4.6, 2.4, 0.55), (15.0, 3.6, 5.2, 2.6, 0.6), (12.6, 4.7, 4.0, 2.0, 0.5), (15.2, 1.5, 4.4, 2.2, 0.55),
                                         (8.6, 3.2, 2.4, 1.4, 0.42), (14.8, 5.6, 3.0, 1.6, 0.45), (9.4, 0.9, 2.2, 1.2, 0.4))):
        mound(cx + r * math.cos(a), cy + r * math.sin(a), rx, ry, h, a + math.pi / 2, seed=20 + i)

    # ---- kamienny wyrm: ogon od posągu, garby wynurzają się ze śniegu, łeb wzniesiony przy wejściu z drogi
    def body(a0, a1, n, prof, r0=19.6):
        path, rad = [], []
        for i in range(n + 1):
            t = i / n
            a = math.radians(a0 + (a1 - a0) * t)
            z, q = prof(t)
            r = r0 + 0.5 * math.sin(a * 5)
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            path.append(V(x, y, ground(x, y) + z))
            rad.append(q * (1.0 if i % 2 else 1.13))
        return path, rad

    def skin(fi, n, c):
        if n.z > 0.8:
            return 'snieg'
        return 'posag' if n.z > 0.1 else 'posag_ciemny'

    def lay(path, rad, tip=False):
        if tip:
            path = path + [path[-1] + (path[-1] - path[-2]) * 1.6]
        v, f = tube(path, rad, sides=8, flat=(1.0, 0.95), tip=tip, roll=math.pi / 8)
        MODEL.add(v, f, skin)
        for i in range(1, len(rad) - 1, 2):
            if path[i].z + rad[i] < ground(path[i].x, path[i].y) + 0.9:
                continue
            T = (path[i + 1] - path[i]).normalized()
            spike(path[i] + V(0, 0, rad[i] * 0.8), Z - T * 0.5, 0.9 + 0.55 * rad[i], 0.26 * rad[i], 'posag')

    hump = lambda h, q0, q1: (lambda t: (-1.9 + (h + 1.9) * math.sin(math.pi * t) ** 0.62, q0 + (q1 - q0) * t))
    lay(*body(118, 88, 9, lambda t: (-1.4 + 2.2 * math.sin(math.pi * min(1, t * 0.72)) + 1.5 * t * t, 1.15 - 0.85 * t)), tip=True)
    lay(*body(154, 122, 9, hump(0.9, 1.75, 1.3)))
    lay(*body(252, 206, 14, hump(1.2, 1.7, 1.95)))
    # szyja i łeb: wyrm wspiera się w głębi dziedzińca i patrzy na wejście od drogi
    F = V(0.93, 0.02, -0.36).normalized()
    p0 = V(cx - 19.6, cy - 0.3, -1.2)
    hp = V(cx - 17.6, cy, 11.6)
    neck = [bezier(p0, p0 + V(-1.2, 0, 5.0), hp + V(-5.4, 0, 0.6), hp, t / 10) for t in range(11)]
    rad = [(2.25 - 0.105 * t) * (1.0 if t % 2 else 1.1) for t in range(11)]
    v, f = tube(neck, rad, side=V(0, 1, 0), sides=8, tip=False, roll=math.pi / 8)
    MODEL.add(v, f, lambda fi, n, c: 'snieg' if n.z > 0.75 else ('zebro_ciemne' if n.x > 0.8 else ('posag' if n.z > -0.3 else 'posag_ciemny')))
    for i in range(1, 10, 2):
        T = (neck[i + 1] - neck[i]).normalized()
        up = T.cross(V(0, 1, 0)) * -1
        spike(neck[i] + up * rad[i] * 0.8, up + T * 0.35, 2.1, 0.45, 'posag')
    head(hp + F * 0.8, F, Z, 1.9, jaw=0.5, ice=False)
    for e in (-1, 1):        # rozpostarty kołnierz: błony na kolcach po obu stronach szyi
        S = V(0, e, 0)
        k0, k1 = neck[8], neck[4]
        P = [k0 + S * 0.8, k0 + S * 5.4 + V(-1.0, 0, 3.0), k0 + S * 6.0 + V(-1.2, 0, -1.4), k1 + S * 4.6 + V(-0.9, 0, 0.2), k1 + S * 1.2]
        MODEL.add(*hull([p + V(o, 0, 0) for p in P for o in (-0.22, 0.22)]), lambda fi, n, c: 'snieg' if n.z > 0.75 else 'posag_ciemny')
        for q in P[1:4]:
            d = q - (k0 * 0.6 + k1 * 0.4)
            spike(k0 * 0.6 + k1 * 0.4 + S * 0.8, d, d.length + 1.1, 0.4, 'posag')
        # łapy na śniegu
        pw = V(p0.x + 2.0, p0.y + e * 3.1, ground(p0.x + 2.0, p0.y + e * 3.1) + 0.35)
        v, f = tube([p0 + V(0.2, e * 0.9, 2.5), p0 + V(1.3, e * 2.9, 2.2), pw, pw + V(0.7, 0, -0.15)], [0.8, 0.7, 0.62, 0.5], sides=6, tip=False)
        MODEL.add(v, f, skin)
        for k in (-1, 0, 1):
            spike(pw + V(0.6, k * 0.4, 0.0), V(1, k * 0.2, -0.3), 1.2, 0.2, 'zebro')
    mound(p0.x - 0.8, p0.y, 3.4, 4.8, 1.3, seed=41)
    for i, (a, r, rx, ry, h) in enumerate(((121, 19.8, 3.2, 2.0, 0.9), (143, 21.6, 6.0, 1.9, 1.1), (226, 21.8, 6.5, 1.9, 1.1),
                                           (252, 20.0, 2.6, 2.2, 0.9), (90, 21.0, 3.4, 1.6, 0.9))):
        A = math.radians(a)
        mound(cx + r * math.cos(A), cy + r * math.sin(A), rx, ry, h, A + math.pi / 2, seed=50 + i)
    # wbite w śnieg włócznie pokonanych (ostrzeżenie), poza wolnym kołem
    for a, r, tx, ty in ((213, 18.3, 0.12, -0.2), (220, 18.5, -0.2, 0.1), (150, 18.2, 0.22, 0.12), (241, 18.4, 0.05, 0.3)):
        A = math.radians(a)
        p = V(cx + r * math.cos(A), cy + r * math.sin(A), 0)
        p.z = ground(p.x, p.y) - 0.4
        T = V(tx, ty, 1).normalized()
        MODEL.add(*beam(p, p + T * 6.6, 0.2, 0.2), 'zelazo')
        spike(p + T * 6.6, T, 1.3, 0.24, 'zelazo')
        v = [p + T * 5.9, p + T * 4.6, p + T * 4.9 + V(1.5, 0.5, -0.3), p + T * 5.7 + V(1.8, 0.2, -0.1)]
        o = newell(v) * 0.03
        MODEL.add([q + o for q in v] + [q - o for q in v], [[0, 1, 2], [0, 2, 3], [6, 5, 4], [7, 6, 4]], 'plotno')


def relief_panel(c, face, L, seed=0, broken=False):
    """Odcinek niskiego muru z płaskorzeźbą wijącego się smoka (jasny kamień na ciemnym)."""
    rr = random.Random(seed)
    F = Vector((math.cos(face), math.sin(face), 0))
    S = Z.cross(F)
    g = ground(c[0], c[1])
    o = V(c[0], c[1], g)
    rot = math.atan2(S.y, S.x)
    H = 3.7
    blk(o + V(0, 0, H / 2 - 0.5), (L, 1.5, H + 1.0), 'kamien_ciemny', rot=rot, snow=0.7)
    blk(o + V(0, 0, 0.1), (L + 0.3, 2.2, 1.2), 'kamien', rot=rot, snow=0.7)
    if broken:
        blk(o + S * (-L * 0.22) + V(0, 0, H + 0.25), (L * 0.5, 2.1, 0.6), 'kamien_jasny', rot=rot, snow=0.6)
        rubble(o + F * 1.6 + S * L * 0.3, 0.9, 'kamien_jasny', n=2, spread=0.7)
    else:
        blk(o + V(0, 0, H + 0.25), (L + 0.2, 2.1, 0.6), 'kamien_jasny', rot=rot, snow=0.6)
    # wijący się smok: ciało-fala, łeb, dwa skrzydła
    n, fl = 11, 1 if seed % 2 else -1
    pts, rad = [], []
    for i in range(n):
        t = i / (n - 1)
        x = (-0.41 + 0.70 * t) * L * fl
        z = 2.05 + 0.62 * math.sin(t * TAU * 1.25 + 0.6) + 0.35 * t
        pts.append(o + S * x + F * 0.74 + V(0, 0, z))
        rad.append(0.12 + 0.34 * math.sin(math.pi * (0.08 + 0.72 * t)))
    v, f = tube(pts, rad, sides=6, tip=False)
    MODEL.add(v, f, 'zebro')
    h = pts[-1]
    q = S * fl
    MODEL.add(*hull([h - q * 0.35 + Z * 0.42 - F * 0.1, h - q * 0.35 - Z * 0.42 - F * 0.1, h + q * 1.35 - Z * 0.12 - F * 0.1, h + q * 1.3 + Z * 0.14 - F * 0.1,
                     h + F * 0.45, h + q * 0.9 + F * 0.32]), 'zebro')
    for dz in (0.35, 0.1):
        spike(h - q * 0.2 + Z * dz + F * 0.12, -q + Z * 0.65, 0.95, 0.16, 'zebro')
    m = pts[5]
    MODEL.add(*hull([m + Z * 0.2 - F * 0.1, m - q * 0.3 + Z * 0.2 + F * 0.22, m - q * 1.5 + Z * 1.05 - F * 0.1, m - q * 0.2 + Z * 1.15 - F * 0.1, m - q * 0.7 + Z * 0.6 + F * 0.2]), 'zebro_ciemne')


def nest_edge():
    """Południowo-wschodni brzeg placu pomiotów: łuski docięte do łuku, połamany krawężnik, płyty zapadnięte w skarpę,
    pochylony kamień ze znakiem i ułamane żebro przy końcach murów, między nimi kamienny kręgosłup na wpół w śniegu (niski:
    wejście od skarpy zostaje szerokie)."""
    cx, cy = NEST
    rr = random.Random(517)
    on = lambda a, r: (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
    # krawężnik: łuk od muru do muru, z wyłamaniami i odchylonymi ciosami
    a = -128.0
    while a < 0:
        w = rr.uniform(8.0, 11.5)
        if rr.random() > 0.2:
            r = 17.75 + rr.uniform(-.12, .12)
            sk = rr.uniform(-1.4, 1.4)
            slab([on(a + 0.5 + sk, r), on(a + 0.5, r + 1.25), on(a + w - 0.5, r + 1.25), on(a + w - 0.5 + sk, r)], rr.uniform(0.36, 0.54),
                 rr.choice(('kamien_ciemny', 'kamien_ciemny', 'kamien')), bev=0.14, tilt=(rr.uniform(-.03, .03), rr.uniform(-.03, .03)))
        a += w
    # wielkie płyty zsunięte po skarpie, na wpół w śniegu
    for a, r, sx, sy, up, rot, tl in ((-54, 19.9, 3.6, 2.6, 0.3, 0.3, (0.30, -0.16)), (-31, 19.9, 3.8, 2.4, 0.3, 1.2, (-0.28, 0.2)),
                                      (-14, 19.8, 3.0, 2.2, 0.25, 0.5, (0.2, 0.3)), (-108, 20.2, 3.4, 2.4, 0.25, 0.1, (0.24, 0.12))):
        x, y = on(a, r)
        blk((x, y, ground(x, y) + up), (sx, sy, 0.7), 'kamien', rot=rot, tilt=tl, snow=0.985)
    F = lambda a: V(-math.cos(math.radians(a)), -math.sin(math.radians(a)), 0)
    # pochylony kamień ze znakiem świątyni
    a = -70
    x, y = on(a, 20.8)
    g = min(ground(*on(a + e, 19.4)) for e in (-6, 0, 6))
    f = F(a)
    s = Z.cross(f)
    up = (Z + s * 0.10 - f * 0.05).normalized()
    side = up.cross(f) * -1
    fr = side.cross(up)
    fr = fr if fr.dot(f) > 0 else -fr
    o = V(x, y, g)
    pts = [o + side * (q * w) + fr * d + up * h for w, d0, h in ((2.0, 0.95, -1.6), (1.75, 0.8, 7.0)) for q in (-1, 1) for d in (-d0, d0)]
    pts += [o + side * q + fr * d + up * h for q, h in ((1.5, 9.4), (0.7, 9.0)) for d in (-0.6, 0.6)]      # skośnie ułamany wierzch
    MODEL.add(*hull(pts), lambda fi, n, c: 'snieg' if n.z > 0.72 else 'kamien')
    blk(o + V(0, 0, 0.2), (5.4, 3.4, 1.7), 'kamien_ciemny', rot=math.atan2(s.y, s.x), snow=0.7, taper=0.92)
    sigil(o + fr * 0.85 + up * 5.6, fr + up * 0.0176, up, 1.15)
    # ułamane kamienne żebro i wyrwane kręgi filara
    x, y = on(-5, 19.9)
    f = F(-3)
    q = f.cross(Z)
    g = ground(x, y)
    o = V(x, y, g)
    blk(o + V(0, 0, 0.1), (3.2, 3.2, 2.2), 'kamien_ciemny', rot=0.5, snow=0.7, taper=0.88)
    path = [bezier(o + V(0, 0, 0.2), o - q * 2.6 + Z * 4.5, o - q * 2.0 + Z * 9, o + q * 4 + f + Z * 12, t / 7) for t in range(6)]
    v, fc = tube(path, [1.15 - 0.09 * t for t in range(6)], sides=6, tip=False)
    MODEL.add(v, fc, lambda fi, n, c: 'snieg' if n.z > 0.66 else ('zebro_ciemne' if n.z < -0.5 else 'zebro'))
    jag(path[5], (0.8, 0.8, 0.7), 'zebro_ciemne', seed=88)
    for k in range(9):
        a, dr = -60 + 5.4 * k, 1.35 - 0.06 * k
        p = V(*on(a, 21.6 + 0.9 * math.sin(k * 0.8)), 0)
        p.z = ground(p.x, p.y) + 0.12 * math.sin(k * 1.7) - 0.05
        m = math.radians(a + 90 + rr.uniform(-9, 9))
        d = V(math.cos(m), math.sin(m), 0)
        e = 0.62
        d.z = (ground(p.x + d.x, p.y + d.y) - ground(p.x - d.x, p.y - d.y)) / 2
        drum(p - d * e, p + d * e, dr)
        spike(p + Z * dr * 0.7 - F(a) * 0.1, Z - d * 0.35, 1.25, 0.36, 'zebro')
    # śnieg nawiany w szczeliny skarpy
    for i, (a, r, rx, ry, h) in enumerate(((-46, 22.6, 2.6, 1.2, 0.9), (-28, 21.9, 2.2, 1.2, 0.8), (-65, 20.0, 1.8, 0.9, 0.6), (-8, 20.8, 2.2, 1.1, 0.7), (-100, 19.5, 3.0, 1.2, 0.6))):
        mound(*on(a, r), rx, ry, h, math.radians(a) + math.pi / 2, seed=140 + i)


def clip_arc(poly, r, steps=24):
    """Wielokąt przycięty do koła r wokół NEST (cięciwami)."""
    out = [(x - NEST[0], y - NEST[1]) for x, y in poly]
    for k in range(steps):
        n = (math.cos(TAU * k / steps), math.sin(TAU * k / steps))
        res = []
        for p, q in zip(out, out[1:] + out[:1]):
            dp, dq = r - p[0] * n[0] - p[1] * n[1], r - q[0] * n[0] - q[1] * n[1]
            if dp >= 0:
                res.append(p)
            if (dp >= 0) != (dq >= 0):
                u = dp / (dp - dq)
                res.append((p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u))
        out = res
        if len(out) < 3:
            return []
    ar = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(out, out[1:] + out[:1]))) / 2
    return [(x + NEST[0], y + NEST[1]) for x, y in out] if ar > 1.6 else []


def build_nest_court():
    """Plac pomiotów: bruk w smoczą łuskę pod zaspami, mur z płaskorzeźbami od wschodu."""
    cx, cy = NEST
    rr = random.Random(913)
    w, h, p = 4.3, 3.9, 1.35
    for i in range(-4, 5):
        for j in range(-5, 6):
            x = cx + i * w
            y = cy + (j + (0.5 if i % 2 else 0)) * h
            d = math.hypot(x - cx, y - cy)
            edge = 16.6 + 2.2 * noise.noise(Vector((x / 6, y / 6, 9)))
            if d > min(edge, 15.6) or rr.random() < 0.05 + 0.25 * max(0, (d - 9) / 9):
                continue
            a, g = w / 2 - 0.1, h / 2 - 0.1
            poly = [(x - a, y + g), (x, y + g - p), (x + a, y + g), (x + a, y - g), (x, y - g - p), (x - a, y - g)]
            t = rr.uniform(0.17, 0.3)
            m = tone(x, y, rr, 0.05)
            tl = (rr.uniform(-.025, .025), rr.uniform(-.025, .025))
            r = rr.random()
            if r < 0.2:          # pęknięta wzdłuż ości
                slab([(x - a, y + g), (x - 0.08, y + g - p), (x - 0.08, y - g - p), (x - a, y - g)], t, m, tilt=tl)
                if r < 0.12:
                    slab([(x + 0.1, y + g - p), (x + a, y + g), (x + a, y - g), (x + 0.1, y - g - p)], t - 0.05, m, tilt=(-tl[0], tl[1]))
            else:
                slab(poly, t, m, tilt=tl)
            if (i, j) in ((-2, 1), (1, -2), (2, 2)):
                claw_mark(x + 0.02, y - p / 2, rr.uniform(-.4, .4), 0.95)
    nest_edge()
    for i, (x, y, rx, ry, hh, ro) in enumerate(((36, -70, 5.6, 2.8, 0.6, 0.5), (22, -72, 4.4, 2.2, 0.5, -0.4), (39, -58, 4.6, 2.6, 0.6, 1.2), (28, -51, 5.0, 2.2, 0.55, 0.1),
                                              (17.5, -57, 3.0, 1.6, 0.42, 1.0), (30, -62, 2.6, 1.4, 0.4, 0.4), (25, -65, 2.0, 1.1, 0.36, -0.6), (33, -78, 5.0, 2.4, 0.9, 0.2))):
        mound(x, y, rx, ry, hh, ro, seed=70 + i)
    # brzeg od wschodu i południa: połówki łusek docięte do krawężnika
    r2 = random.Random(4021)
    for i in range(-5, 6):
        for j in range(-6, 7):
            x = cx + i * w
            y = cy + (j + (0.5 if i % 2 else 0)) * h
            d, A = math.hypot(x - cx, y - cy), math.degrees(math.atan2(y - cy, x - cx))
            if d <= 15.6 or d > 20.5 or not -128 < A < 4:
                continue
            a, g = w / 2 - 0.1, h / 2 - 0.1
            for q in ([(x - a, y + g), (x - 0.02, y + g - p), (x - 0.02, y - g - p), (x - a, y - g)], [(x + 0.02, y + g - p), (x + a, y + g), (x + a, y - g), (x + 0.02, y - g - p)]):
                q = clip_arc(q, 17.45)
                if q and r2.random() > 0.16:
                    slab(q, r2.uniform(0.16, 0.28), tone(x, y, r2, 0.05), tilt=(r2.uniform(-.03, .03), r2.uniform(-.03, .03)))
    # mur z płaskorzeźbami
    R0 = 19.6
    for k, (a, L, br) in enumerate(((9.6, 5.4, False), (25.6, 5.2, True), (-82, 5.6, False))):
        A = math.radians(a)
        c = (cx + R0 * math.cos(A), cy + R0 * math.sin(A))
        relief_panel(c, A + math.pi, L, seed=200 + k, broken=br)
        B = math.radians(a - 8.2)     # słupy między panelami i na początku
        q = (cx + (R0 + 0.1) * math.cos(B), cy + (R0 + 0.1) * math.sin(B))
        gz = ground(*q)
        blk(V(q[0], q[1], gz + 1.9), (1.7, 1.7, 5.4), 'kamien', rot=A, taper=0.8, snow=0.7)
        spike(V(q[0], q[1], gz + 4.5), V(-math.cos(B) * 0.2, -math.sin(B) * 0.2, 1), 2.0, 0.55, 'zebro')
        mound(c[0] + 1.9 * math.cos(A), c[1] + 1.9 * math.sin(A), 4.2, 1.9, 1.2, A + math.pi / 2, seed=90 + k)
        mound(c[0] - 1.3 * math.cos(A + .07), c[1] - 1.3 * math.sin(A + .07), 2.2, 0.9, 0.6, A + math.pi / 2, seed=95 + k)


def stele():
    """Wysoka stela za murem: znak wyrma między dwoma kamiennymi rogami, widoczna z całego placu."""
    A = math.radians(17.6)
    F = V(-math.cos(A), -math.sin(A), 0)
    S = Z.cross(F)
    rot = math.atan2(S.y, S.x)
    o = V(NEST[0], NEST[1], ground(48, -55.5)) - F * 21.6
    blk(o + V(0, 0, 0.6), (6.4, 3.6, 3.0), 'kamien_ciemny', rot=rot, snow=0.7, taper=0.94)
    blk(o + V(0, 0, 6.0), (4.4, 1.9, 8.4), 'kamien', rot=rot, snow=0.7, taper=0.86)
    blk(o + V(0, 0, 10.5), (4.6, 2.3, 0.8), 'kamien_jasny', rot=rot, snow=0.6)
    sigil(o + F * 0.88 + V(0, 0, 7.2), F + Z * 0.03, Z, 1.25)
    for e in (-1, 1):
        p = o + S * e * 2.3 + V(0, 0, 9.6)
        v, f = tube([p - S * e * 1.4, p + S * e * 2.0 + Z * 1.2, p + S * e * 2.7 + Z * 3.6, p + S * e * 1.5 + Z * 6.2], [0.75, 0.62, 0.4], side=F, sides=6, tip=True)
        MODEL.add(v, f, 'zebro')
        spike(o + S * e * 1.9 + V(0, 0, 5.6), S * e + Z * 0.5, 1.5, 0.35, 'zebro')


def neck_pylon(s):
    """Strażnica przy trakcie: kamienny smok wspięty na cokole, łeb pochylony nad wchodzącymi."""
    x, y = s * 11.8, -79.0
    blk((x, y, 0.4), (6.4, 6.4, 1.8), 'kamien_ciemny', snow=0.8)
    blk((x, y, 2.6), (5.0, 5.0, 2.9), 'kamien', snow=0.8, taper=0.92)
    blk((x, y, 4.3), (5.6, 5.6, 0.7), 'kamien_jasny', snow=0.6)
    # świeci tylko jeden z czterech znaków strażnic; reszta zgasła, jeden jest rozbity (prowadzi znak nad jajem)
    sigil(V(x, y - 2.42, 2.5), V(0, -1, 0.08), Z, 0.85, **({} if s < 0 else dict(mat='posag', keep=lambda a, b: b < 0.62 - 0.5 * a)))
    sigil(V(x - s * 2.42, y, 2.5), V(-s, 0, 0.08), Z, 0.85, mat='posag')
    F = V(-s * 0.42, -0.86, -0.3).normalized()
    b = V(x, y + 0.4, 4.2)
    hp = V(x - s * 0.5, y - 1.7, 16.4)
    path = [bezier(b, b + V(0, 3.2, 4.0), hp + V(0, 4.6, 1.4), hp, t / 11) for t in range(12)]
    rad = [(2.0 - 0.09 * t) * (1.0 if t % 2 else 1.1) for t in range(12)]

    def pm(fi, n, c):
        return 'snieg' if n.z > 0.72 else ('zebro_ciemne' if n.y < -0.85 else ('posag_ciemny' if n.z < -0.35 else 'posag'))
    v, f = tube([V(x, y + 0.1, 3.1)] + path, [2.0] + rad, side=V(1, 0, 0), sides=8, tip=False, roll=math.pi / 8)      # cięcie w cokole
    MODEL.add(v, f, pm)
    for i in range(1, 11, 2):
        T = (path[i + 1] - path[i]).normalized()
        up = (V(0, 1, 0) - T * T.y).normalized()
        spike(path[i] + up * rad[i] * 0.8, up + T * 0.3, 1.9, 0.42, 'posag')
    head(hp + F * 0.6, F, Z, 1.55, jaw=0.4, ice=False)
    # złożone skrzydła obejmują szyję: ostre ostrza ponad cokołem
    for e in (-1, 1):
        o = V(x, y + 0.9, 4.4)
        P = [o + V(e * 1.2, 0.2, 0), o + V(e * 2.4, 1.0, 0), o + V(e * 2.5, 0.6, 5.0), o + V(e * 1.6, 1.8, 5.4), o + V(e * 3.1, 2.2, 10.6), o + V(e * 1.6, 0.9, 2.5)]
        MODEL.add(*hull(P), pm)
        blk(V(x + e * 1.6, y - 2.0, 4.9), (1.3, 2.0, 0.9), 'posag', snow=0.8, taper=0.8)      # łapy na krawędzi
        for k in (-1, 0, 1):
            spike(V(x + e * 1.6 + k * 0.42, y - 2.8, 4.9), V(0, -0.7, -0.6), 0.9, 0.17, 'posag_ciemny')
    mound(x + s * 1.2, y + 0.6, 5.4, 4.6, 1.1, seed=int(60 + s))


def build_forecourt():
    global MODEL
    keep, MODEL = MODEL, COURT
    build_way()
    build_elite_court()
    build_nest_court()
    stele()
    for y, br in ((-44.5, ()), (-57.6, (1,)), (-71.2, ())):
        rib_gate(y, br)
    for s in (-1, 1):
        neck_pylon(s)
        low_brazier(s * 13.4, -49.4)
        low_brazier(s * 13.6, -74.4)
    for a in (160.5, 199.5):
        low_brazier(ELITE[0] + 19.6 * math.cos(math.radians(a)), ELITE[1] + 19.6 * math.sin(math.radians(a)))
    # zaspy u stóp cokołów i platformy (brzeg śniegu łączy się z murem)
    for i, (x, y, rx, ry, h, ro) in enumerate(((-22.8, -35.6, 6.0, 1.7, 1.0, 0.0), (-31.0, -27.0, 1.9, 6.0, 1.2, 0.0), (31.0, -26.0, 1.9, 5.6, 1.2, 0.0),
                                             (-35.5, -8.0, 2.6, 8.0, 0.95, 0.0), (35.5, 0.0, 2.8, 9.0, 0.95, 0.0), (-35.5, 20.0, 2.8, 10.0, 1.0, 0.0), (35.5, 24.0, 2.6, 8.0, 0.9, 0.0))):
        mound(x, y, rx, ry, h, ro, seed=120 + i)
    MODEL = keep


def build_horns():
    """Dwa wielkie rogi za salą: korona świątyni widoczna z traktu (lewy ułamany)."""
    for s, cut in ((-1, 7), (1, 11)):
        x, y = s * 29.5, 31.5
        # róg wyrasta pionowo z głębi bloku (cięcie 3 jednostki pod wierzchem), dookoła kamienny kołnierz i śnieg
        blk((x, y, FLOOR + 1.6), (9.0, 9.0, 3.2), 'kamien_ciemny', snow=0.7, taper=0.96)
        cyl((x, y), 4.15, FLOOR + 3.0, FLOOR + 4.3, sides=9, mat=lambda fi, n, c: 'snieg' if n.z > 0.7 else 'kamien_jasny', rot=0.2, r1=3.95)      # cały w wierzchu bloku (połowa boku 4,32)
        path = [bezier(V(x - s * 0.9, y, FLOOR + 1.0), V(x + s * 4.5, y + 1, FLOOR + 21), V(x + s * 25, y + 1, FLOOR + 60), V(x - s * 15, y - 2, FLOOR + 68), t / 11) for t in range(12)]
        rad = [(3.2 - 0.24 * t) * (1.0 if t % 2 else 1.12) for t in range(cut)]
        rad[0] = 3.2
        v, f = tube(path if cut == 11 else path[:cut], rad, side=V(0, 1, 0), sides=7, tip=cut == 11)
        MODEL.add(v, f, lambda fi, n, c: 'snieg' if n.z > 0.68 else ('zebro_ciemne' if n.z < -0.4 else 'zebro'))
        rr = random.Random(300 + s)
        rings = [[V(x + s * o + r * math.cos(TAU * k / 9 + 0.2), y + r * math.sin(TAU * k / 9 + 0.2), FLOOR + z + rr.uniform(0, dz)) for k in range(9)]
                 for r, z, dz, o in ((3.85, 4.25, 0.0, 0.0), (3.55, 4.5, 0.3, 0.05), (2.5, 4.95, 0.6, 0.3))]
        MODEL.add(*loft(rings), 'snieg')
        for t in range(1, cut - 1, 2):
            spike(path[t] + V(s * rad[t] * 0.8, 0, 0), V(s, 0, 0.5), 3.0, 0.6, 'zebro')
        if cut < 11:
            jag(path[cut - 1], (1.6, 1.4, 1.5), 'zebro_ciemne', seed=61)
            jag(path[cut - 1] + V(s * 0.3, 0, 0.8), (1.2, 1.5, 1.6), 'zebro_ciemne', seed=62)


# ---------------------------------------------------------------- tło do renderów
def terrain_h(x, y):
    h = 1.2 * noise.noise(Vector((x / 40, y / 40, 2.2)))
    # półka pod świątynią
    dx = max(0.0, abs(x) - 48)
    dyb = max(0.0, y - 150) + 0.15 * max(0.0, y - 60)
    dyf = max(0.0, -y - 95)
    h += min(70.0, 0.012 * dx ** 1.9) + min(95.0, 0.9 * dyb ** 1.25) * (1 + 0.3 * noise.noise(Vector((x / 60, y / 60, 5))))
    h -= min(60.0, 0.25 * dyf ** 1.15)
    h += 10 * noise.noise(Vector((x / 140, y / 140, 3.1))) * min(1.0, (dx + dyb + dyf) / 60)
    # przy świątyni teren gry (teren.json), dalej tło renderu
    d = max(0.0, abs(x) - 68, -116 - y, y - 58)
    k = smooth01(d / 90)
    return ground(max(-68, min(68, x)), max(-116, min(58, y))) * (1 - k) + (h - 0.6) * k


NEAR = (-68, 68, -116, 58)


def near_ground():
    x0, x1, y0, y1 = NEAR
    xs, ys = list(range(x0, x1 + 1, 2)), list(range(y0, y1 + 1, 2))
    v = [V(x, y, ground(x, y)) for y in ys for x in xs]
    n = len(xs)
    f = [[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(len(ys) - 1) for i in range(n - 1)]
    TLO.add(v, f, lambda fi, nn, c: 't_droga' if -104.6 < c.y < -98.6 else 't_snieg')


def build_backdrop():
    S, G = 1800, 90
    verts, faces = [], []
    for j in range(G + 1):
        for i in range(G + 1):
            x = -S / 2 + S * (i / G) ** 1.0
            y = -S / 2 + S * j / G + 300
            deep = abs(x) < NEAR[1] - 18 and NEAR[2] + 18 < y < NEAR[3] - 18
            verts.append(Vector((x, y, terrain_h(x, y) - (6 if deep else 0.15))))
    for j in range(G):
        for i in range(G):
            a = j * (G + 1) + i
            faces.append([a, a + 1, a + G + 2, a + G + 1])
    TLO.add(verts, faces, lambda fi, n, c: 't_snieg' if n.z > 0.6 else 't_skala')
    near_ground()
    # szczyty
    peaks = [(-330, 560, 230, 190), (300, 620, 260, 210), (-40, 900, 330, 300), (700, 820, 420, 300),
             (-760, 860, 460, 320), (850, 260, 330, 260), (-850, 220, 300, 260), (180, 1300, 520, 420),
             (-460, -380, 120, 160), (540, -440, 150, 180), (-1200, 600, 420, 360), (1250, 700, 420, 360)]
    for k, (px, py, h, br) in enumerate(peaks):
        far = py > 650
        rings = []
        NRp = 14
        levels = [0, 0.3, 0.55, 0.75, 0.9]
        for L in levels:
            ring = []
            for i in range(NRp):
                a = TAU * i / NRp
                n = noise.noise(Vector((math.cos(a) * 2 + k, math.sin(a) * 2, L * 3)))
                rr = br * (1 - L) ** 1.1 * (1 + 0.3 * n)
                ring.append(Vector((px + rr * math.cos(a), py + rr * math.sin(a), -60 + h * L + n * 8)))
            rings.append(ring)
        v, f = loft(rings)
        t = len(v)
        v.append(Vector((px + R.uniform(-12, 12), py, h - 60)))
        base = (len(levels) - 1) * NRp
        for i in range(NRp):
            f.append([base + i, base + (i + 1) % NRp, t])
        sn, sk = ('t_daleki_snieg', 't_daleka_skala') if far else ('t_snieg', 't_skala')
        TLO.add(v, f, lambda fi, n, c, sn=sn, sk=sk, h=h: sn if (n.z > 0.45 or c.z > h * 0.6 - 60) else sk)
    # wychodnie skalne wokół półki
    for i in range(55):
        a = R.uniform(0, TAU)
        d = R.uniform(75, 260)
        x, y = d * math.cos(a), d * math.sin(a) + 10
        if (abs(x) < 22 and y < 0) or (abs(x) < 72 and -122 < y < 62):
            continue
        sz = R.uniform(5, 16)
        v, f = box((x, y, terrain_h(x, y) + sz * 0.1), (sz, sz * R.uniform(0.6, 1.3), sz * R.uniform(0.6, 1.4)),
                   rot_z=R.uniform(0, TAU), tilt=(R.uniform(-.4, .4), R.uniform(-.4, .4)), taper=R.uniform(0.3, 0.6))
        TLO.add(v, f, lambda fi, n, c: 't_snieg' if n.z > 0.5 else 't_skala')
    # rzadkie sosny po bokach podejścia
    for i in range(46):
        x = R.uniform(-260, 260)
        y = R.uniform(-260, 40)
        if abs(x) < 72 or (abs(x) < 70 and y > -60):
            continue
        hgt = R.uniform(12, 22)
        zb = terrain_h(x, y) - 1
        for t, (rr, z0, z1) in enumerate([(5.5, 0.15, 0.55), (4.2, 0.4, 0.8), (2.8, 0.65, 1.0)]):
            v, f = tube([Vector((x, y, zb + hgt * z0)), Vector((x, y, zb + hgt * z1))], [rr * hgt / 24], sides=6,
                        tip=True)
            TLO.add(v, f, lambda fi, n, c: 't_snieg' if n.z > 0.55 else 't_sosna')


def contact_check():
    """Kontrola styku: (1) grupy części bez połączenia z gruntem, (2) odkryte cięcia rur, (3) prześwity pod dużymi bryłami."""
    from mathutils.bvhtree import BVHTree
    els = [e for a in (MODEL, COURT) for e in a.els]
    n = len(els)
    T = [BVHTree.FromPolygons([tuple(p) for p in e[0]], e[1]) for e in els]
    lo = [[min(p[k] for p in e[0]) for k in range(3)] for e in els]
    hi = [[max(p[k] for p in e[0]) for k in range(3)] for e in els]
    near = lambda i, j, m: all(lo[i][k] - m < hi[j][k] and lo[j][k] - m < hi[i][k] for k in range(3))

    def inside(p, j):
        d, o, c = Vector((0.0123, 0.0217, 1)).normalized(), p.copy(), 0
        while c < 40:
            h = T[j].ray_cast(o, d)
            if h[0] is None:
                break
            o, c = h[0] + d * 1e-4, c + 1
        return c % 2 == 1
    buried = lambda p, i, js: p.z < ground(p.x, p.y) + 0.02 or any(inside(p, j) for j in js if all(lo[j][k] <= p[k] <= hi[j][k] for k in range(3)))
    par = list(range(n + 1))

    def root(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for i in range(n):
        if any(p.z < ground(p.x, p.y) + 0.03 for p in els[i][0]):
            par[root(i)] = root(n)
    for i in range(n):
        for j in range(i + 1, n):
            if root(i) == root(j) or not near(i, j, 0.08):
                continue
            if T[i].overlap(T[j]) or inside(els[i][0][0], j) or inside(els[j][0][0], i) \
                    or any((T[j].find_nearest(p, 0.08)[0] is not None) for p in els[i][0]) or any((T[i].find_nearest(p, 0.08)[0] is not None) for p in els[j][0]):
                par[root(i)] = root(j)
    groups = {}
    for i in range(n):
        if root(i) != root(n):
            groups.setdefault(root(i), []).append(i)
    mid = lambda i: tuple(round((lo[i][k] + hi[i][k]) / 2, 1) for k in range(3))
    print(f'STYK: części {n}, grup bez podparcia {len(groups)}')
    for g in groups.values():
        print('  WISI', len(g), sorted({els[i][3] for i in g}), mid(g[0]))
    for vs, i in CAPS:
        k = next((q for q in range(n) if len(els[q][0]) >= len(vs) and any((els[q][0][0] - p).length < 1e-6 or (els[q][0][-1] - p).length < 1e-6 for p in vs)), None)
        js = [j for j in range(n) if j != k]
        out = [p for p in vs if not buried(p, k, js)]
        if out:
            print('  CIĘCIE odkryte', f'{len(out)}/{len(vs)}', i, tuple(round(q, 1) for q in sum(vs, Vector()) / len(vs)))
    for i in range(n):
        if (hi[i][0] - lo[i][0]) * (hi[i][1] - lo[i][1]) < 5 or els[i][2] == 'lod':
            continue
        gaps = []
        for f in els[i][1]:
            pts = [els[i][0][q] for q in f]
            c = sum(pts, Vector()) / len(pts)
            if newell(pts).z > -0.5 or c.z < ground(c.x, c.y):
                continue
            js = [j for j in range(n) if j != i and lo[j][0] < c.x < hi[j][0] and lo[j][1] < c.y < hi[j][1] and lo[j][2] < c.z]
            if any(inside(c, j) for j in js):
                gaps.append(0.0)
                continue
            q = [h[3] for h in (T[j].ray_cast(c, Vector((0, 0, -1))) for j in js) if h[0] is not None]
            gaps.append(min(q + [c.z - ground(c.x, c.y)]))
        if gaps and 0.12 < min(gaps):
            print('  PRZEŚWIT', els[i][3], mid(i), 'najmniej', round(min(gaps), 2), 'najwięcej', round(max(gaps), 2))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    build_platform()
    build_stairs()
    build_statues()
    build_colonnade()
    build_hall()
    build_backwall()
    build_dais()
    build_braziers()
    build_forecourt()
    build_horns()

    if '--styk' in ARGS:
        contact_check()
        return
    coll = bpy.data.collections.new('Smocza_Swiatynia')
    sc.collection.children.link(coll)
    objs = realize(MODEL, coll, 'Swiatynia_', smooth=()) + realize(COURT, coll, 'Swiatynia_dz_', smooth=())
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
    sc.world.mist_settings.start = 120
    sc.world.mist_settings.depth = 1400

    for p, a in (((1.2, -93.0), 1.57), ((3.0, 7.0), 1.8), ((-24.0, -60.0), 3.1)):
        human(V(*p, FLOOR if p[1] > 0 else ground(*p) + 0.25), a)
    realize(TLO_H, tlo, 'Tlo_czlowiek_')
    cams = (camera('od_traktu', (3.0, -112.0, 8.5), (0.0, -30.0, 19.0), 22),             # 1: z drogi głównej
            camera('sala', (13.0, -7.5, FLOOR + 6.0), (-1.5, 20.0, FLOOR + 11.0), 18),    # 2: w środku, przy jaju
            camera('elita', (-3.0, -67.5, 7.5), (-34.0, -61.0, 5.0), 21),                 # 3: miejsce Elity od drogi
            camera('z_gory', (44.0, -150.0, 88.0), (0.0, -42.0, 2.0), 30))                # 4: całość z góry
    sc.render.resolution_percentage = PCT
    for i, cam in enumerate(cams, 1):
        if i in CAMS:
            render(cam, os.path.join(HERE, f'{VER}_{i}.png' if PCT == 100 else f'prev_{i}.png'))


main()
