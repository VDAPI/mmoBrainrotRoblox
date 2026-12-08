"""Builds the hand-made map props of the asset kit in Blender (owner 2026-12-08: "map elements still blocky"), each one
mesh painted from a small palette texture (every part takes a palette cell, shaded darker towards its bottom), exported
as FBX with the texture embedded for Assets.Kit.<biome> (Data/Kit slots; base centre at the origin, front -Y in Blender
= -Z in Roblox). Shapes are procedural (bmesh) with a fixed seed, so a rebuild gives the same models.

"D:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup --python tools/kit/build_props.py --
    <out_dir> [name ...]

Without names it builds them all. `--preview <png>` renders a contact sheet of the built models instead of nothing.
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, noise

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
PREVIEW = None
if '--preview' in argv:
    i = argv.index('--preview')
    PREVIEW = argv[i + 1]
    del argv[i:i + 2]
OUT = argv[0] if argv else os.path.join(os.path.expanduser('~'), 'kit_props')
ONLY = set(argv[1:])
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------------------------------------------- palette

PALETTE = {
    'bark': (0.38, 0.28, 0.20),
    'bark_dark': (0.24, 0.17, 0.12),
    'bark_grey': (0.42, 0.38, 0.34),
    'wood_cut': (0.78, 0.62, 0.42),
    'wood_ring': (0.60, 0.44, 0.28),
    'wood_heart': (0.47, 0.32, 0.20),
    'moss': (0.30, 0.42, 0.16),
    'moss_light': (0.45, 0.56, 0.22),
    'twig': (0.30, 0.24, 0.19),
    'thorn': (0.55, 0.50, 0.42),
    'snow': (0.92, 0.95, 0.98),
    'snow_shade': (0.74, 0.82, 0.90),
    'ice': (0.70, 0.86, 0.95),
    'ice_deep': (0.42, 0.65, 0.84),
    'palm_bark': (0.50, 0.42, 0.32),
    'palm_ring': (0.36, 0.29, 0.22),
    'frond_dry': (0.66, 0.56, 0.36),
    'frond_dead': (0.48, 0.40, 0.27),
    'mush_stem': (0.86, 0.82, 0.72),
    'mush_cap': (0.42, 0.20, 0.46),
    'mush_cap_edge': (0.62, 0.34, 0.62),
    'mush_spot': (0.82, 0.95, 0.80),
    'mush_gill': (0.70, 0.62, 0.66),
    'fungus': (0.80, 0.62, 0.36),
    'stone': (0.52, 0.50, 0.47),
    'plank': (0.72, 0.55, 0.36),
    'plank_dark': (0.54, 0.39, 0.25),
    'post': (0.46, 0.34, 0.23),
    'iron': (0.22, 0.22, 0.24),
    'shingle': (0.50, 0.33, 0.24),
    'shingle_ridge': (0.30, 0.20, 0.15),
    'deck': (0.66, 0.56, 0.44),
    'deck_dark': (0.54, 0.45, 0.35),
    'ashlar': (0.58, 0.57, 0.54),
    'ashlar_dark': (0.44, 0.44, 0.43),
    'ashlar_warm': (0.57, 0.52, 0.45),
    'mortar': (0.30, 0.28, 0.26),
    'hay': (0.84, 0.70, 0.36),
    'hay_dark': (0.64, 0.52, 0.27),
    'rope': (0.56, 0.45, 0.30),
    'sack': (0.72, 0.64, 0.50),
    'bronze': (0.40, 0.52, 0.43),
    'bronze_dark': (0.27, 0.36, 0.30),
    'target_white': (0.80, 0.74, 0.58),
    'target_red': (0.56, 0.17, 0.14),
    'target_gold': (0.88, 0.75, 0.31),
    'hide': (0.56, 0.43, 0.28),
    'hide_dark': (0.44, 0.33, 0.22),
    'leather': (0.42, 0.29, 0.18),
    'feather': (0.86, 0.83, 0.75),
    'burlap': (0.66, 0.56, 0.38),
    'cloth_dark': (0.36, 0.30, 0.22),
    'cloth_patch': (0.48, 0.30, 0.22),
    'steel': (0.62, 0.64, 0.66),
    'ribbon_red': (0.50, 0.13, 0.18),
    'ribbon_gold': (0.80, 0.65, 0.37),
    'linen': (0.95, 0.93, 0.89),
    'leaf': (0.37, 0.54, 0.29),
    'flower_pink': (0.91, 0.42, 0.54),
    'flower_violet': (0.60, 0.48, 0.88),
    'flower_orange': (0.95, 0.60, 0.23),
    'bone': (0.85, 0.80, 0.69),
    'plank_grey': (0.56, 0.53, 0.48),
    'water': (0.22, 0.29, 0.33),
}
KEYS = list(PALETTE)
GRID = 8  # 8 x 8 cells
TEX = 256
CELL = TEX // GRID


def make_palette():
    img = bpy.data.images.new('kit_palette', TEX, TEX, alpha=False)
    px = [0.0] * (TEX * TEX * 4)
    for k, key in enumerate(KEYS):
        r, g, b = PALETTE[key]  # display colours (a byte image keeps them as they are)
        cx, cy = (k % GRID) * CELL, (k // GRID) * CELL
        for y in range(CELL):
            t = y / (CELL - 1)
            shade = 0.62 + 0.38 * t  # bottom of the cell darker (the part's bottom)
            for x in range(CELL):
                i = ((cy + y) * TEX + cx + x) * 4
                px[i:i + 4] = (r * shade, g * shade, b * shade, 1.0)
    img.pixels = px
    img.update()
    return img


def cell_uv(key, t):
    k = KEYS.index(key)
    cx, cy = (k % GRID) * CELL, (k // GRID) * CELL
    m = 3
    u = (cx + CELL / 2) / TEX
    v = (cy + m + max(0.0, min(1.0, t)) * (CELL - 2 * m)) / TEX
    return u, v


# ---------------------------------------------------------------------------------------------------- mesh building


class Builder:
    """Collects parts into one bmesh; each part's faces take a palette key (UV painted at the end)."""

    def __init__(self, seed):
        self.bm = bmesh.new()
        self.rng = random.Random(seed)
        self.part_faces = []  # (faces, key)
        self.cards = set()  # two-sided leaves: their winding is set by hand, not recalculated

    def part(self, faces, key):
        self.part_faces.append((list(faces), key))

    def card(self, points, key):
        """A thin two-sided leaf (Roblox culls back faces): the polygon and its mirror, each with its own verts."""
        n = (points[1] - points[0]).cross(points[-1] - points[0]).normalized() * 0.01
        front = self.bm.faces.new([self.bm.verts.new(p + n) for p in points])
        back = self.bm.faces.new([self.bm.verts.new(p - n) for p in reversed(points)])
        self.cards.update((front, back))
        self.part([front, back], key)

    def ring(self, centre, axis, radius_fn, segs):
        """Ring of verts around `axis` at `centre`; radius_fn(angle) gives the radius."""
        axis = axis.normalized()
        ref = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))
        u = axis.cross(ref).normalized()
        v = axis.cross(u).normalized()
        out = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            r = radius_fn(a)
            out.append(self.bm.verts.new(centre + (u * math.cos(a) + v * math.sin(a)) * r))
        return out

    def bridge(self, ra, rb):
        n = len(ra)
        faces = []
        for i in range(n):
            j = (i + 1) % n
            faces.append(self.bm.faces.new((ra[i], ra[j], rb[j], rb[i])))
        return faces

    def cap(self, ring, centre_offset=None, flip=False):
        c = sum((v.co for v in ring), Vector()) / len(ring)
        if centre_offset is not None:
            c = c + centre_offset
        cv = self.bm.verts.new(c)
        faces = []
        n = len(ring)
        for i in range(n):
            j = (i + 1) % n
            f = (ring[i], ring[j], cv) if not flip else (ring[j], ring[i], cv)
            faces.append(self.bm.faces.new(f))
        return faces, cv

    def tube(self, points, radii, key, segs=8, wobble=0.0, cap_start=True, cap_end=True, cap_key=None, seed=0.0):
        """Tube along a polyline. Returns (side faces, start ring, end ring)."""
        rings = []
        for i, p in enumerate(points):
            if i == 0:
                d = points[1] - points[0]
            elif i == len(points) - 1:
                d = points[-1] - points[-2]
            else:
                d = points[i + 1] - points[i - 1]
            r0 = radii[i]

            def rf(a, r0=r0, i=i):
                if wobble <= 0:
                    return r0
                n = noise.noise(Vector((math.cos(a) * 1.7, math.sin(a) * 1.7, i * 0.6 + seed)))
                return r0 * (1 + wobble * n)

            rings.append(self.ring(p, d, rf, segs))
        side = []
        for a, b in zip(rings, rings[1:]):
            side += self.bridge(a, b)
        self.part(side, key)
        if cap_start:
            f, _ = self.cap(rings[0], flip=True)
            self.part(f, cap_key or key)
        if cap_end:
            f, _ = self.cap(rings[-1])
            self.part(f, cap_key or key)
        return side, rings[0], rings[-1]

    def lathe(self, profile, key, segs=24, centre=Vector(), wobble=0.0, seed=0.0, keys=None):
        """Revolves profile [(r, z), ...] (bottom to top) about Z. `keys`: palette key per band (len(profile)-1)."""
        rings = []
        for i, (r, z) in enumerate(profile):
            def rf(a, r=r, i=i):
                if wobble <= 0 or r <= 1e-4:
                    return max(r, 1e-4)
                n = noise.noise(Vector((math.cos(a) * 1.3 + seed, math.sin(a) * 1.3, i * 0.4)))
                return r * (1 + wobble * n)
            rings.append(self.ring(centre + Vector((0, 0, z)), Vector((0, 0, 1)), rf, segs))
        # consecutive bands of one key are one part (one shade gradient over them, no stripes)
        group, group_key = [], None
        for i, (a, b) in enumerate(zip(rings, rings[1:])):
            k = keys[i] if keys else key
            if group and k != group_key:
                self.part(group, group_key)
                group = []
            group_key = k
            group += self.bridge(a, b)
        if group:
            self.part(group, group_key)
        return rings

    def blob(self, centre, size, key, segs=10, rings=6, wobble=0.25, seed=0.0, flat_bottom=True):
        """A lumpy ellipsoid (snow drift, moss pad, spot)."""
        verts = []
        for j in range(rings + 1):
            phi = (j / rings) * (math.pi / 2 if flat_bottom else math.pi) - (0 if flat_bottom else math.pi / 2)
            row = []
            for i in range(segs):
                th = 2 * math.pi * i / segs
                d = Vector((math.cos(th) * math.cos(phi), math.sin(th) * math.cos(phi), math.sin(phi)))
                n = noise.noise(d * 1.8 + Vector((seed, seed * 0.7, 0)))
                k = 1 + wobble * n
                p = centre + Vector((d.x * size.x, d.y * size.y, d.z * size.z)) * k
                row.append(self.bm.verts.new(p))
            verts.append(row)
        faces = []
        for a, b in zip(verts, verts[1:]):
            faces += self.bridge(a, b)
        top, _ = self.cap(verts[-1])
        faces += top
        if not flat_bottom:
            f, _ = self.cap(verts[0], flip=True)
            faces += f
        self.part(faces, key)
        return faces

    def prism(self, base, axis, length, width, sides, key, tip_key=None, tip=0.35):
        """Faceted crystal: `sides`-gon prism with a pointed tip."""
        axis = axis.normalized()
        r0 = self.ring(base, axis, lambda a: width, sides)
        r1 = self.ring(base + axis * length * (1 - tip), axis, lambda a: width * 0.92, sides)
        self.part(self.bridge(r0, r1), key)
        f, cv = self.cap(r1, centre_offset=axis * length * tip)
        self.part(f, tip_key or key)
        f, _ = self.cap(r0, flip=True)
        self.part(f, key)

    def box(self, centre, size, key, rot=None, bevel=0.03):
        """A box (bevelled edges) of `size` at `centre`, turned by the Matrix `rot`."""
        m = Matrix.Translation(centre) @ (rot.to_4x4() if rot else Matrix()) @ Matrix.Diagonal((*size, 1.0))
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=m)
        verts = set(res['verts'])
        faces = [f for f in self.bm.faces if any(v in verts for v in f.verts)]
        if bevel > 0:
            edges = list({e for f in faces for e in f.edges})
            out = bmesh.ops.bevel(self.bm, geom=edges, offset=min(bevel, min(size) * 0.3), segments=1,
                                  affect='EDGES', profile=0.5)
            faces = [f for f in set(faces) | set(out['faces']) if f.is_valid]
        self.part(faces, key)
        return faces

    def finish(self, name):
        bm = self.bm
        card_verts = {v for f in self.cards for v in f.verts}
        bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if v not in card_verts], dist=1e-5)
        bm.faces.ensure_lookup_table()
        uv = bm.loops.layers.uv.new('UVMap')
        for faces, key in self.part_faces:
            faces = [f for f in faces if f.is_valid]
            if not faces:
                continue
            zs = [l.vert.co.z for f in faces for l in f.loops]
            lo, hi = min(zs), max(zs)
            span = max(hi - lo, 1e-4)
            for f in faces:
                for l in f.loops:
                    l[uv].uv = cell_uv(key, (l.vert.co.z - lo) / span)
        bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f not in self.cards])
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        for p in mesh.polygons:
            p.use_smooth = True
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        mesh.materials.append(MATERIAL)
        # base centre at the origin
        xs = [v.co.x for v in mesh.vertices]
        ys = [v.co.y for v in mesh.vertices]
        zs = [v.co.z for v in mesh.vertices]
        shift = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs)))
        print('SHIFT', name, [round(c, 2) for c in shift])  # where the bounding box middle was (the slot's offset)
        for v in mesh.vertices:
            v.co -= shift
        try:
            mesh.set_sharp_from_angle(angle=math.radians(40))
        except AttributeError:
            pass
        return obj


# ---------------------------------------------------------------------------------------------------- shapes


def bend(points, amount, rng):
    out = []
    for i, p in enumerate(points):
        t = i / max(1, len(points) - 1)
        out.append(p + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)) * amount * t)
    return out


def stump(b, height, radius, jagged, seed):
    rng = b.rng
    segs = 20
    # trunk: flared base, slight taper, bark bulges
    prof = [(radius * 1.45, 0.0), (radius * 1.18, height * 0.12), (radius * 1.04, height * 0.3), (radius, height * 0.65),
            (radius * 0.97, height)]
    rings = b.lathe(prof, 'bark', segs=segs, wobble=0.12, seed=seed)
    top = rings[-1]
    if jagged:
        # broken top: splinters pushed up on one side
        for i, v in enumerate(top):
            a = 2 * math.pi * i / segs
            lift = max(0.0, math.cos(a - 0.6)) ** 2 * height * 0.55 * (0.6 + 0.4 * rng.random())
            if i % 2 == 0:
                lift *= 0.55
            v.co.z += lift
            v.co.x *= 0.96
            v.co.y *= 0.96
    # cut face: rim of bark, then the wood with rings and a darker heart (slightly sunk)
    inner = b.ring(Vector((0, 0, height + 0.02)), Vector((0, 0, 1)), lambda a: radius * 0.86, segs)
    for v, w in zip(inner, top):
        v.co.z = min(w.co.z, height) + 0.02
    b.part(b.bridge(top, inner), 'bark_dark')
    ring2 = b.ring(Vector((0, 0, height + 0.01)), Vector((0, 0, 1)), lambda a: radius * 0.58, segs)
    b.part(b.bridge(inner, ring2), 'wood_cut')
    ring3 = b.ring(Vector((0, 0, height)), Vector((0, 0, 1)), lambda a: radius * 0.5, segs)
    b.part(b.bridge(ring2, ring3), 'wood_ring')
    ring4 = b.ring(Vector((0, 0, height - 0.01)), Vector((0, 0, 1)), lambda a: radius * 0.22, segs)
    b.part(b.bridge(ring3, ring4), 'wood_cut')
    f, _ = b.cap(ring4, centre_offset=Vector((0, 0, -0.03)))
    b.part(f, 'wood_heart')
    # roots: 5-6 thick buttresses arching out of the trunk and diving into the ground close by
    n = rng.randint(5, 6)
    for i in range(n):
        a = 2 * math.pi * i / n + rng.uniform(-0.25, 0.25)
        d = Vector((math.cos(a), math.sin(a), 0))
        start = d * radius * 0.55 + Vector((0, 0, height * 0.45))
        reach = radius * rng.uniform(0.9, 1.3)
        pts = [start, start + d * reach * 0.55 + Vector((0, 0, -height * 0.17)),
               start + d * reach * 0.95 + Vector((0, 0, -height * 0.34)), start + d * reach * 1.2 + Vector((0, 0, -height * 0.45))]
        pts = bend(pts, radius * 0.08, rng)
        rr = radius * rng.uniform(0.38, 0.46)
        b.tube(pts, [rr, rr * 0.85, rr * 0.7, rr * 0.5], 'bark', segs=8, wobble=0.12, cap_start=False, seed=i * 3.1)
    # moss on the shaded side and a bracket fungus
    b.blob(Vector((-radius * 0.55, radius * 0.75, height * 0.15)), Vector((radius * 0.7, radius * 0.45, height * 0.18)),
           'moss', seed=seed + 1)
    if not jagged:
        b.blob(Vector((radius * 0.15, -radius * 0.2, height + 0.02)), Vector((radius * 0.35, radius * 0.3, 0.05)),
               'moss_light', seed=seed + 2)
    for k in range(rng.randint(2, 3)):
        a = rng.uniform(0, 2 * math.pi)
        z = height * rng.uniform(0.35, 0.75)
        c = Vector((math.cos(a), math.sin(a), 0)) * radius * 1.0 + Vector((0, 0, z))
        b.blob(c, Vector((radius * 0.32, radius * 0.32, 0.06)), 'fungus', segs=10, rings=3, wobble=0.15, seed=seed + 5 + k)


def build_common_stump_01():
    b = Builder(11)
    stump(b, 1.3, 0.9, False, 1.0)
    return b.finish('common_stump_01')


def build_common_stump_02():
    b = Builder(12)
    stump(b, 1.0, 1.05, True, 4.0)
    return b.finish('common_stump_02')


def build_desert_stump_01():
    """A tall broken snag (the Ashen Wastes' charred stumps; the kit slot paints it black)."""
    b = Builder(13)
    stump(b, 3.6, 0.8, True, 7.0)
    return b.finish('desert_stump_01')


def build_forest_log_01():
    """A fallen trunk (deadfall): bent log with broken branch stubs, cut ends, moss on top, fungus brackets."""
    b = Builder(21)
    rng = b.rng
    length, r = 6.0, 0.5
    n = 9
    pts = []
    for i in range(n):
        t = i / (n - 1)
        pts.append(Vector((-length / 2 + t * length, math.sin(t * math.pi) * 0.25, r + math.sin(t * math.pi * 1.3) * 0.08)))
    radii = [r * (1.12 - 0.3 * (i / (n - 1))) for i in range(n)]
    side, ra, rb = b.tube(pts, radii, 'bark_grey', segs=16, wobble=0.14, cap_start=False, cap_end=False, seed=2.0)
    # ends: bark rim then the wood (the thin end broken: pushed out unevenly)
    for ring, sign in ((ra, -1), (rb, 1)):
        c = sum((v.co for v in ring), Vector()) / len(ring)
        inner = [b.bm.verts.new(c + (v.co - c) * 0.82 + Vector((sign * 0.03, 0, 0))) for v in ring]
        b.part(b.bridge(ring, inner) if sign > 0 else b.bridge(inner, ring), 'bark_dark')
        if sign > 0:
            for i, v in enumerate(inner):
                v.co.x += (0.25 if i % 3 == 0 else 0.08) * rng.random()
        f, _ = b.cap(inner, centre_offset=Vector((sign * 0.05, 0, 0)), flip=sign < 0)
        b.part(f, 'wood_cut')
    # branch stubs
    for k in range(4):
        t = rng.uniform(0.15, 0.85)
        i = int(t * (n - 1))
        base = pts[i]
        a = rng.uniform(-0.3, math.pi + 0.3)
        d = Vector((rng.uniform(-0.4, 0.4), math.cos(a), math.sin(a) * 0.9 + 0.3)).normalized()
        L = rng.uniform(0.6, 1.4)
        rr = r * rng.uniform(0.25, 0.35)
        b.tube([base + d * r * 0.6, base + d * (r + L * 0.5), base + d * (r + L)], [rr, rr * 0.7, rr * 0.35], 'bark_grey',
               segs=7, wobble=0.1, cap_start=False, cap_key='wood_cut', seed=k)
    # moss along the top, fungus brackets on the side
    for k in range(4):
        t = 0.15 + k * 0.22
        p = pts[int(t * (n - 1))]
        b.blob(p + Vector((0, 0, r * 0.78)), Vector((0.7, 0.38, 0.14)), 'moss' if k % 2 else 'moss_light', seed=k * 1.7)
    for k in range(3):
        p = pts[int(rng.uniform(0.3, 0.8) * (n - 1))]
        b.blob(p + Vector((0, -r * 0.98, rng.uniform(-0.1, 0.2))), Vector((0.26, 0.2, 0.05)), 'fungus', segs=10, rings=3,
               wobble=0.15, seed=9 + k)
    return b.finish('forest_log_01')


def twigs(b, origin, count, height, spread, key, seed, thorn=False):
    rng = b.rng
    for i in range(count):
        a = 2 * math.pi * i / count + rng.uniform(-0.3, 0.3)
        lean = rng.uniform(0.35, 0.8)
        d = Vector((math.cos(a) * lean, math.sin(a) * lean, 1)).normalized()
        h = height * rng.uniform(0.6, 1.0)
        pts = [origin.copy()]
        p = origin.copy()
        for s in range(4):
            p = p + d * h / 4 + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)) * spread * 0.08
            pts.append(p.copy())
        r0 = 0.07 * (height / 2)
        b.tube(pts, [r0, r0 * 0.8, r0 * 0.6, r0 * 0.4, r0 * 0.15], key, segs=5, cap_start=False, cap_end=False, seed=i)
        # side shoots
        for s in (2, 3):
            q = pts[s]
            sa = a + rng.choice((-1, 1)) * rng.uniform(0.6, 1.2)
            sd = Vector((math.cos(sa), math.sin(sa), rng.uniform(0.6, 1.2))).normalized()
            L = h * rng.uniform(0.2, 0.35)
            b.tube([q, q + sd * L * 0.5, q + sd * L], [r0 * 0.45, r0 * 0.3, r0 * 0.08], key, segs=4, cap_start=False,
                   cap_end=False, seed=i * 7 + s)
            if thorn:
                for t in range(2):
                    m = q + sd * L * (0.3 + 0.35 * t)
                    td = sd.cross(Vector((0, 0, 1))).normalized() * (1 if t else -1)
                    b.tube([m, m + td * 0.12 + sd * 0.04], [0.02, 0.003], 'thorn', segs=3, cap_start=False, cap_end=False)


def build_common_twigs_01():
    """Bare twig bush (Ashen dead bush, Duskwood thorns: painted per region)."""
    b = Builder(31)
    twigs(b, Vector((0, 0, 0)), 9, 2.2, 1.4, 'twig', 1.0, thorn=True)
    b.blob(Vector((0, 0, -0.05)), Vector((0.3, 0.28, 0.22)), 'bark_dark', seed=3.0)
    return b.finish('common_twigs_01')


def build_snow_shrub_01():
    """A snowed-under shrub: a lumpy drift with dark twigs through it and snow on the twig forks."""
    b = Builder(41)
    b.blob(Vector((0, 0, -0.05)), Vector((1.6, 1.25, 0.65)), 'snow', segs=16, rings=7, wobble=0.18, seed=1.5)
    b.blob(Vector((0.7, -0.5, -0.05)), Vector((0.8, 0.7, 0.4)), 'snow_shade', segs=12, rings=5, wobble=0.2, seed=2.5)
    twigs(b, Vector((0, 0, 0.2)), 8, 1.8, 1.2, 'twig', 2.0)
    return b.finish('snow_shrub_01')


def build_snow_icespike_01():
    """A cluster of ice shards: one tall faceted spire and 4-5 tilted smaller ones."""
    b = Builder(51)
    rng = b.rng
    b.prism(Vector((0, 0, -0.4)), Vector((0.05, 0.03, 1)), 10.0, 1.1, 6, 'ice', 'ice_deep', tip=0.3)
    for i in range(5):
        a = 2 * math.pi * i / 5 + rng.uniform(-0.3, 0.3)
        d = Vector((math.cos(a), math.sin(a), 0))
        tilt = math.radians(rng.uniform(14, 30))
        axis = (Vector((0, 0, 1)) * math.cos(tilt) + d * math.sin(tilt)).normalized()
        L = rng.uniform(3.5, 7.0)
        b.prism(d * rng.uniform(1.0, 1.9) + Vector((0, 0, -0.4)), axis, L, rng.uniform(0.45, 0.8), rng.choice((5, 6)),
                'ice_deep' if i % 2 else 'ice', 'ice', tip=0.35)
    b.blob(Vector((0, 0, -0.1)), Vector((2.4, 2.2, 0.45)), 'snow', segs=14, rings=5, wobble=0.2, seed=4.0)
    return b.finish('snow_icespike_01')


def build_desert_deadpalm_01():
    """A dead palm: a leaning ringed trunk and drooping dry fronds (spine + leaflets as thin blades)."""
    b = Builder(61)
    rng = b.rng
    h = 12.0
    n = 14
    pts, radii = [], []
    for i in range(n):
        t = i / (n - 1)
        pts.append(Vector((math.sin(t * 1.2) * 2.2, 0, t * h)))
        radii.append(0.62 - 0.22 * t + (0.06 if i % 2 == 0 else 0))  # the trunk's rings
    side, _, top = b.tube(pts, radii, 'palm_bark', segs=12, wobble=0.06, cap_start=False, cap_end=False)
    # darker ring bands on every other segment (a later part wins the paint)
    b.part([f for k, f in enumerate(side) if (k // 12) % 2 == 1], 'palm_ring')
    crown = pts[-1]
    f, _ = b.cap(top)
    b.part(f, 'palm_ring')
    # a tuft of old leaf bases around the crown
    b.blob(crown + Vector((0, 0, -0.3)), Vector((0.75, 0.75, 0.7)), 'frond_dead', segs=10, rings=5, wobble=0.3,
           seed=8.0, flat_bottom=False)
    for i in range(10):
        a = 2 * math.pi * i / 10 + rng.uniform(-0.2, 0.2)
        d = Vector((math.cos(a), math.sin(a), 0))
        droop = rng.uniform(0.8, 1.5) if i % 3 else 2.4  # every third frond hangs dead along the trunk
        L = rng.uniform(3.4, 4.8)
        spine = []
        for s in range(9):
            t = s / 8
            spine.append(crown + d * L * t + Vector((0, 0, 0.7 * t - droop * t * t * 2.0)))
        key = 'frond_dead' if i % 3 == 0 else 'frond_dry'
        b.tube(spine, [0.1, 0.09, 0.08, 0.07, 0.06, 0.05, 0.04, 0.03, 0.01], key, segs=4, cap_start=False,
               cap_end=False)
        side_v = d.cross(Vector((0, 0, 1))).normalized()
        # narrow leaflets, many per side, hanging down and forward (ragged: some missing, some short)
        for s in range(1, 8):
            p, q = spine[s], spine[s + 1]
            fwd = (q - p).normalized()
            for k in range(3):
                base = p.lerp(q, k / 3)
                for sign in (-1, 1):
                    if rng.random() < 0.18:
                        continue
                    ln = (1.25 - 0.11 * s) * rng.uniform(0.55, 1.05)
                    tip = base + side_v * sign * ln * 0.75 + fwd * ln * 0.35 + Vector((0, 0, -ln * 0.65))
                    b.card([base, base + fwd * 0.16, tip + fwd * 0.05, tip], key)
    return b.finish('desert_deadpalm_01')


def build_forest_giantmushroom_01():
    """A giant toadstool of the Duskwood: a fibrous stem with a skirt, gills under a domed spotted cap."""
    b = Builder(71)
    rng = b.rng
    stem = [(0.95, 0.0), (0.72, 0.4), (0.6, 2.0), (0.55, 4.5), (0.62, 6.2), (0.7, 6.8)]
    b.lathe(stem, 'mush_stem', segs=20, wobble=0.08, seed=1.0)
    # skirt (annulus) hanging off the stem
    b.lathe([(0.58, 5.0), (1.05, 4.55), (1.15, 4.3)], 'mush_gill', segs=20, wobble=0.12, seed=2.0)
    # cap: gills underneath, then the dome with an edge band
    cap = [(0.7, 6.8), (2.6, 6.55), (3.4, 6.5), (3.6, 6.7), (3.4, 7.3), (2.8, 8.0), (1.8, 8.55), (0.6, 8.8), (0.0, 8.85)]
    keys = ['mush_gill', 'mush_gill', 'mush_cap_edge', 'mush_cap_edge', 'mush_cap', 'mush_cap', 'mush_cap', 'mush_cap']
    b.lathe(cap, 'mush_cap', segs=28, wobble=0.07, seed=3.0, keys=keys)
    # spots on the dome
    prof = cap[3:]  # the dome's outline (r, z), outer edge to the top
    def dome_z(r):
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            if r1 <= r <= r0:
                return z0 + (z1 - z0) * (r0 - r) / max(r0 - r1, 1e-4)
        return prof[-1][1]
    for i in range(13):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.3, 3.0)
        c = Vector((math.cos(a) * r, math.sin(a) * r, dome_z(r) - 0.05))
        b.blob(c, Vector((0.42, 0.42, 0.16)) * rng.uniform(0.7, 1.25), 'mush_spot', segs=8, rings=3, wobble=0.15, seed=i)
    # baby mushrooms at the foot
    for i in range(3):
        a = rng.uniform(0, 2 * math.pi)
        c = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(1.4, 2.0)
        s = rng.uniform(0.25, 0.4)
        b.lathe([(0.25 * s * 4, 0), (0.15 * s * 4, 0.5 * s * 4), (0.14 * s * 4, 1.0 * s * 4)], 'mush_stem', segs=10, centre=c)
        b.lathe([(0.14 * s * 4, 1.0 * s * 4), (0.6 * s * 4, 0.95 * s * 4), (0.5 * s * 4, 1.3 * s * 4), (0.0, 1.5 * s * 4)],
                'mush_cap', segs=12, centre=c, keys=['mush_gill', 'mush_cap_edge', 'mush_cap'])
    return b.finish('forest_giantmushroom_01')


def build_common_signpost_01():
    """Map signpost (Prefabs.signpost): a board of planks between two posts under a small shingled roof, the same
    from both sides; the game writes the names on an unseen board 7 x 2.6 at height 6 in the middle (depth 0), so the
    planks stay inside +-0.1 there. Height 8.45 studs as built (Prefabs SIGN_MODEL_HEIGHT)."""
    b = Builder(41)
    rng = b.rng
    for sx in (-1, 1):
        x = sx * 3.75
        b.box(Vector((x, 0, 3.85)), (0.5, 0.5, 7.7), 'post')
        b.box(Vector((x, 0, 0.35)), (0.64, 0.64, 0.7), 'post', bevel=0.06)
    # stones at the feet: the left post's set, then the same set turned half round onto the right post, so the
    # bounding box (the game's pivot) stays centred on the board
    stones = []
    for i in range(4):
        a = i * math.pi / 2 + rng.uniform(-0.3, 0.3)
        r = rng.uniform(0.55, 0.75)
        stones.append((Vector((-3.75 + math.cos(a) * r, math.sin(a) * r, 0)),
                       Vector((0.34, 0.3, 0.26)) * rng.uniform(0.8, 1.2), rng.random() * 50))
    for turn in (False, True):
        before = set(b.bm.verts)
        for centre, size, seed in stones:
            b.blob(centre, size, 'stone', segs=7, rings=4, wobble=0.3, seed=seed)
        if turn:
            for v in b.bm.verts:
                if v not in before:
                    v.co.x, v.co.y = -v.co.x, -v.co.y
    # three planks, slightly uneven, with dark gaps behind them
    b.box(Vector((0, 0, 6)), (7.02, 0.12, 2.6), 'plank_dark', bevel=0.0)
    heights = [(4.7, 5.55), (5.58, 6.43), (6.46, 7.3)]
    for lo, hi in heights:
        tilt = Matrix.Rotation(rng.uniform(-0.006, 0.006), 3, 'Y')
        b.box(Vector((rng.uniform(-0.03, 0.03), 0, (lo + hi) / 2)), (7.0, 0.2, hi - lo), 'plank', rot=tilt, bevel=0.05)
    # rails over and under the board, through the posts, iron straps by the posts
    for z in (4.58, 7.42):
        b.box(Vector((0, 0, z)), (8.1, 0.34, 0.24), 'plank_dark', bevel=0.04)
        for sx in (-1, 1):
            b.box(Vector((sx * 3.15, 0, z)), (0.16, 0.38, 0.3), 'iron', bevel=0.02)
    # nail heads at the plank ends (outside the middle, where the names go)
    for lo, hi in heights:
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.box(Vector((sx * 3.28, sy * 0.11, (lo + hi) / 2)), (0.1, 0.04, 0.1), 'iron', bevel=0.015)
    # a small gabled roof: rows of shingles on both slopes, each lower row further out and overlapping
    pitch = math.radians(32)
    for sy in (-1, 1):
        rot = Matrix.Rotation(-sy * pitch, 3, 'X')
        for row in range(3):
            d = 0.22 + row * 0.3
            c = Vector((0, sy * d * math.cos(pitch), 8.3 - d * math.sin(pitch) + row * 0.03))
            b.box(c, (8.8 - row * 0.06, 0.46, 0.08), 'shingle', rot=rot, bevel=0.025)
    b.box(Vector((0, 0, 8.36)), (9.0, 0.26, 0.2), 'shingle_ridge', bevel=0.05)
    return b.finish('common_signpost_01')


def build_common_woodbridge_01():
    """Timber bridge (WorldGen/Structures, MeadowsGen/Water): 24 long along X (stretched to the crossing), deck of
    planks across on two stringers, pile bents with cross braces, a rail of posts on both sides. Deck top 7.5 over the
    piles' foot (Data/Kit BRIDGE_DECK)."""
    b = Builder(57)
    rng = b.rng
    L, D = 24.0, 7.5
    half = L / 2
    n = int(L / 0.92)
    pitch = L / n
    for i in range(n):
        x = -half + pitch * (i + 0.5)
        ln = 10.4 + rng.uniform(-0.3, 0.3)
        b.box(Vector((x, rng.uniform(-0.12, 0.12), D - 0.13 + rng.uniform(-0.03, 0.02))), (pitch - 0.08, ln, 0.26),
              rng.choice(['deck', 'deck', 'deck_dark']), rot=Matrix.Rotation(rng.uniform(-0.012, 0.012), 3, 'Z'),
              bevel=0.04)
    for y in (-4.4, -1.5, 1.5, 4.4):
        b.box(Vector((0, y, D - 0.71)), (L - 0.6, 0.6, 0.9), 'post', bevel=0.05)
    for x in (-10.4, -3.5, 3.5, 10.4):
        b.box(Vector((x, 0, D - 1.46)), (0.7, 10.2, 0.6), 'post', bevel=0.06)
        for y in (-4.4, 4.4):
            b.tube([Vector((x, y, 0)), Vector((x, y, D - 1.7))], [0.46, 0.4], 'bark', segs=9, wobble=0.06,
                   seed=rng.random() * 9)
        for sy in (-1, 1):
            z0, z1 = 1.6, D - 2.2
            dy, dz = 8.8, z1 - z0
            ang = math.atan2(dz, dy) * sy
            b.box(Vector((x + 0.32 * sy, 0, (z0 + z1) / 2)), (0.22, math.hypot(dy, dz), 0.3), 'post',
                  rot=Matrix.Rotation(ang, 3, 'X'), bevel=0.03)
    for sy in (-1, 1):
        y = sy * 5.25
        xs = [-11.67, -8, -4, 0, 4, 8, 11.67]
        for x in xs:
            end = abs(x) > 11
            w = 0.54 if end else 0.42
            h = 3.1 if end else 2.85
            b.box(Vector((x, y, D + h / 2 - 0.05)), (w, w, h), 'post', bevel=0.05)
            b.box(Vector((x, y, D + h)), (w + 0.12, w + 0.12, 0.12), 'post', bevel=0.03)
            if end:
                b.prism(Vector((x, y, D + h + 0.06)), Vector((0, 0, 1)), 0.4, w * 0.55, 4, 'post', tip=1.0)
        b.box(Vector((0, y, D + 2.62)), (L - 0.9, 0.34, 0.3), 'plank', bevel=0.05)
        b.box(Vector((0, y, D + 1.35)), (L - 0.9, 0.2, 0.22), 'plank_dark', bevel=0.03)
        b.box(Vector((0, sy * 4.95, D + 0.12)), (L - 0.6, 0.3, 0.24), 'plank_dark', bevel=0.03)
    return b.finish('common_woodbridge_01')


def build_common_stonebridge_01():
    """Stone arch bridge (WorldGen/Structures, MeadowsGen/Water): 26 long along X (stretched to the crossing), 13
    wide; a segmental arch of voussoirs, coursed ashlar on the faces, a paved deck between parapets with coping, a
    pillar at each corner. Deck top 6 over the foot (Data/Kit BRIDGE_DECK). Boxes mostly unbevelled (triangle budget)."""
    b = Builder(73)
    rng = b.rng
    L, D, W = 26.0, 6.0, 13.0
    half = L / 2
    top = D - 0.3
    face = W / 2 - 0.2
    sp, rise = 8.0, 4.2
    r = (sp * sp + rise * rise) / (2 * rise)
    cz = rise - r

    def intra(x):
        return cz + math.sqrt(max(r * r - x * x, 0.0)) if abs(x) < sp else 0.0

    def extra(x):
        return intra(x) + 0.95 if abs(x) < sp + 0.9 else 0.0

    # the body: columns from the intrados (or the ground) to under the paving, closed on all sides
    xs = [-half] + [-sp + 2 * sp * i / 24 for i in range(25)] + [half]
    front, back = [], []
    for x in xs:
        lo = intra(x)
        front.append((b.bm.verts.new((x, -face, lo)), b.bm.verts.new((x, -face, top))))
        back.append((b.bm.verts.new((x, face, lo)), b.bm.verts.new((x, face, top))))
    faces = []
    for i in range(len(xs) - 1):
        (fa, fA), (fb, fB) = front[i], front[i + 1]
        (ba, bA), (bb, bB) = back[i], back[i + 1]
        faces.append(b.bm.faces.new((fa, fb, fB, fA)))
        faces.append(b.bm.faces.new((bb, ba, bA, bB)))
        faces.append(b.bm.faces.new((fA, fB, bB, bA)))
        faces.append(b.bm.faces.new((fb, fa, ba, bb)))
    for (lo_f, hi_f), (lo_b, hi_b), flip in ((front[0], back[0], False), (front[-1], back[-1], True)):
        q = (lo_f, hi_f, hi_b, lo_b)
        faces.append(b.bm.faces.new(q if not flip else tuple(reversed(q))))
    b.part(faces, 'mortar')
    # voussoirs on both faces and under the arch
    n = 17
    a0 = math.asin(sp / r)
    for k in range(n):
        t0, t1 = -a0 + 2 * a0 * k / n, -a0 + 2 * a0 * (k + 1) / n
        tm = (t0 + t1) / 2
        key = k == n // 2
        depth = 1.25 if key else 0.95
        arc = r * (t1 - t0) - 0.07
        c = Vector((r * math.sin(tm), 0, cz + r * math.cos(tm)))
        out = Vector((math.sin(tm), 0, math.cos(tm)))
        rot = Matrix.Rotation(tm, 3, 'Y')
        col = rng.choice(['ashlar', 'ashlar_dark', 'ashlar_warm'])
        for sy in (-1, 1):
            b.box(c + out * (depth / 2) + Vector((0, sy * (face + 0.12), 0)), (arc, 0.5, depth), col, rot=rot,
                  bevel=0.035)
        b.box(c + out * 0.12 + Vector((0, 0, 0)), (arc, 2 * face - 0.6, 0.24), 'ashlar_dark', rot=rot, bevel=0.0)
    # coursed facing stones on the spandrels and the piers
    for sy in (-1, 1):
        z = 0.0
        course = 0
        while z < top - 0.2:
            h = min(0.72, top - z)
            x = -half + (0.0 if course % 2 == 0 else -0.8)
            while x < half - 0.05:
                ln = rng.uniform(1.2, 2.0)
                x0, x1 = max(x, -half), min(x + ln, half)
                x = x + ln
                if x1 - x0 < 0.35:
                    continue
                if any(z < extra(xx) + 0.02 for xx in (x0, (x0 + x1) / 2, x1)):
                    continue
                b.box(Vector(((x0 + x1) / 2, sy * (face + 0.07), z + h / 2)), (x1 - x0 - 0.08, 0.14, h - 0.08),
                      rng.choice(['ashlar', 'ashlar', 'ashlar_dark', 'ashlar_warm']), bevel=0.0)
            z += h
            course += 1
    # paving between the parapets
    pw = 2 * (W / 2 - 0.9)
    rows = 9
    for j in range(rows):
        y = -pw / 2 + pw * (j + 0.5) / rows
        x = -half + 0.05 + (0 if j % 2 == 0 else -0.6)
        while x < half - 0.05:
            ln = rng.uniform(1.1, 1.7)
            x0, x1 = max(x, -half + 0.05), min(x + ln, half - 0.05)
            x += ln
            if x1 - x0 < 0.3:
                continue
            b.box(Vector(((x0 + x1) / 2, y, D - 0.15 + rng.uniform(-0.03, 0.01))), (x1 - x0 - 0.07, pw / rows - 0.07, 0.3),
                  rng.choice(['ashlar', 'ashlar_dark', 'stone']), bevel=0.0)
    # parapets: a core, two courses of blocks on both sides of it, coping, corner pillars
    for sy in (-1, 1):
        y = sy * (W / 2 - 0.45)
        b.box(Vector((0, y, D + 0.6)), (L - 2.4, 0.7, 1.8), 'mortar', bevel=0.0)
        for course in range(2):
            z0 = D - 0.3 + course * 0.75
            x = -half + 1.2 + (0 if course == 0 else -0.6)
            while x < half - 1.2:
                ln = rng.uniform(1.3, 2.1)
                x0, x1 = max(x, -half + 1.2), min(x + ln, half - 1.2)
                x += ln
                if x1 - x0 < 0.35:
                    continue
                col = rng.choice(['ashlar', 'ashlar_dark', 'ashlar_warm'])
                b.box(Vector(((x0 + x1) / 2, y, z0 + 0.375)), (x1 - x0 - 0.08, 0.9, 0.67), col, bevel=0.0)
        x = -half + 1.2
        while x < half - 1.25:
            ln = min(1.7, half - 1.2 - x)
            b.box(Vector((x + ln / 2, y, D + 1.36)), (ln - 0.06, 1.1, 0.26), 'ashlar', bevel=0.04)
            x += ln
        for sx in (-1, 1):
            px = sx * (half - 0.65)
            b.box(Vector((px, y, D + 0.45)), (1.3, 1.3, 2.1), 'ashlar_dark', bevel=0.05)
            b.box(Vector((px, y, D + 1.62)), (1.3, 1.45, 0.24), 'ashlar', bevel=0.04)
            b.prism(Vector((px, y, D + 1.74)), Vector((0, 0, 1)), 0.55, 0.62, 4, 'ashlar_dark', tip=1.0)
    return b.finish('common_stonebridge_01')


def build_common_bench_01():
    """Plank bench (TownGen/Parts.bench): 4 long along X (stretched to its length), seat top 1.78, two planks on
    bearers over splayed legs with a stretcher."""
    b = Builder(81)
    rng = b.rng
    for y in (-0.33, 0.33):
        b.box(Vector((rng.uniform(-0.04, 0.04), y, 1.68)), (3.92, 0.6, 0.18), 'plank', bevel=0.04)
    for sx in (-1, 1):
        x = sx * 1.45
        b.box(Vector((x, 0, 1.52)), (0.26, 1.3, 0.16), 'plank_dark', bevel=0.03)
        for sy in (-1, 1):
            tilt = Matrix.Rotation(sy * 0.16, 3, 'X')
            b.box(Vector((x, sy * 0.36, 0.72)), (0.22, 0.22, 1.5), 'post', rot=tilt, bevel=0.03)
    b.box(Vector((0, 0, 0.5)), (2.9, 0.16, 0.18), 'plank_dark', bevel=0.03)
    return b.finish('common_bench_01')


def build_common_stonebench_01():
    """Stone bench of the road's rests (MeadowsGen/Dressing): a slab on two blocks, 4.4 long, top 1.68."""
    b = Builder(83)
    rng = b.rng
    for sx in (-1, 1):
        rot = Matrix.Rotation(rng.uniform(-0.05, 0.05), 3, 'Z')
        b.box(Vector((sx * 1.6, 0, 0.62)), (0.9, 1.2, 1.24), rng.choice(['stone', 'ashlar_dark']), rot=rot, bevel=0.08)
    b.box(Vector((0, 0, 1.45)), (4.4, 1.5, 0.45), 'ashlar', rot=Matrix.Rotation(0.015, 3, 'Y'), bevel=0.1)
    b.blob(Vector((1.5, 0.45, 1.66)), Vector((0.7, 0.4, 0.06)), 'moss', segs=8, rings=3, wobble=0.35, seed=4.0)
    b.blob(Vector((-1.6, -0.62, 0.0)), Vector((0.5, 0.3, 0.3)), 'moss_light', segs=8, rings=3, wobble=0.4, seed=7.0)
    return b.finish('common_stonebench_01')


def build_common_haystack_01():
    """Round haystack (TownGen/Parts.haystack): 2 across (the slot scales it to 2 r), 1.85 tall, lumpy straw with a
    rope band and tufts."""
    b = Builder(85)
    rng = b.rng
    prof = [(1.0, 0.0), (1.04, 0.3), (1.0, 0.8), (0.92, 1.15), (0.72, 1.48), (0.42, 1.72), (0.12, 1.84), (0.0, 1.86)]
    keys = ['hay_dark', 'hay', 'hay', 'hay', 'hay', 'hay', 'hay']
    b.lathe(prof, 'hay', segs=22, wobble=0.09, seed=2.0, keys=keys)
    b.tube([Vector((math.cos(a) * 1.0, math.sin(a) * 1.0, 0.95)) for a in [2 * math.pi * i / 24 for i in range(25)]],
           [0.045] * 25, 'rope', segs=5, cap_start=False, cap_end=False)
    for i in range(26):
        a = rng.uniform(0, 2 * math.pi)
        z = rng.uniform(0.15, 1.6)
        r = next(r0 + (r1 - r0) * (z - z0) / (z1 - z0) for (r0, z0), (r1, z1) in zip(prof, prof[1:]) if z0 <= z <= z1)
        base = Vector((math.cos(a) * r * 0.98, math.sin(a) * r * 0.98, z))
        out = Vector((math.cos(a), math.sin(a), rng.uniform(-0.4, 0.3))).normalized()
        side = Vector((-math.sin(a), math.cos(a), 0)) * 0.05
        tip = base + out * rng.uniform(0.18, 0.32)
        b.card([base - side, base + side, tip], 'hay')
    return b.finish('common_haystack_01')


def build_common_cart_01():
    """Two-wheeled hand cart (TownGen/Parts.cart): a planked bed with stake sides, spoked wheels, shafts to +Y in
    Blender (the game's -Z), a sack and a crate of goods. Bounding box 7.9 long (Y), centre 1.05 toward the shafts."""
    b = Builder(87)
    rng = b.rng
    # bed of planks along Y, a frame under it
    for i in range(5):
        x = -1.28 + i * 0.64
        b.box(Vector((x, -0.4, 1.7)), (0.6, 5.0, 0.16), rng.choice(['plank', 'plank', 'plank_dark']), bevel=0.03)
    for y in (-2.6, -0.4, 1.8):
        b.box(Vector((0, y, 1.52)), (3.2, 0.3, 0.22), 'post', bevel=0.03)
    # sides: stakes and two rails each, the back board
    for sx in (-1, 1):
        x = sx * 1.45
        for y in (-2.7, -1.1, 0.4, 1.9):
            b.box(Vector((x, y, 2.35)), (0.18, 0.18, 1.25), 'post', bevel=0.03)
        for z in (2.1, 2.75):
            b.box(Vector((x, -0.4, z)), (0.14, 5.0, 0.3), 'plank', bevel=0.03)
    for z in (2.1, 2.75):
        b.box(Vector((0, -2.78, z)), (2.9, 0.14, 0.3), 'plank_dark', bevel=0.03)
    # axle and wheels
    b.box(Vector((0, -0.6, 1.4)), (4.0, 0.22, 0.22), 'iron', bevel=0.02)
    for sx in (-1, 1):
        x = sx * 1.85
        rim = [Vector((x, -0.6 + math.cos(a) * 1.3, 1.4 + math.sin(a) * 1.3)) for a in [2 * math.pi * i / 20 for i in range(21)]]
        b.tube(rim, [0.12] * 21, 'post', segs=6, cap_start=False, cap_end=False)
        tyre = [Vector((x, -0.6 + math.cos(a) * 1.4, 1.4 + math.sin(a) * 1.4)) for a in [2 * math.pi * i / 20 for i in range(21)]]
        b.tube(tyre, [0.05] * 21, 'iron', segs=5, cap_start=False, cap_end=False)
        b.tube([Vector((x - 0.2, -0.6, 1.4)), Vector((x + 0.2, -0.6, 1.4))], [0.26, 0.26], 'plank_dark', segs=8)
        for k in range(6):
            a = math.pi * k / 3
            d = Vector((0, math.cos(a), math.sin(a)))
            b.tube([Vector((x, -0.6, 1.4)) + d * 0.2, Vector((x, -0.6, 1.4)) + d * 1.25], [0.07, 0.06], 'plank', segs=5)
    # shafts toward +Y, down to the ground, a cross bar
    for sx in (-1, 1):
        b.tube([Vector((sx * 1.0, 1.8, 1.6)), Vector((sx * 0.9, 3.6, 1.0)), Vector((sx * 0.8, 4.85, 0.25))],
               [0.15, 0.13, 0.11], 'post', segs=6)
    b.box(Vector((0, 2.6, 1.32)), (2.0, 0.16, 0.16), 'post', bevel=0.02)
    # goods: a sack and a small crate on the bed
    b.blob(Vector((-0.5, -1.4, 1.78)), Vector((0.62, 0.48, 0.7)), 'sack', segs=10, rings=5, wobble=0.12, seed=3.0)
    b.box(Vector((0.55, 0.2, 2.18)), (0.95, 0.95, 0.8), 'plank_dark', rot=Matrix.Rotation(0.25, 3, 'Z'), bevel=0.04)
    return b.finish('common_cart_01')


def build_common_woodpile_01():
    """Stack of split logs against a wall (TownGen/Parts.woodpile): 4 long along X (stretched to its length), 2.9
    deep, 3.2 tall; rows of 4, 3 and 2 logs with cut ends."""
    b = Builder(89)
    rng = b.rng
    r = 0.55
    rows = [(4, 0.0), (3, 1.0), (2, 2.0)]
    for n, k in rows:
        z = r + k * 0.95
        for i in range(n):
            y = (i - (n - 1) / 2) * 0.72
            half = 2.0 - k * 0.15 + rng.uniform(-0.12, 0.0)
            jog = rng.uniform(-0.08, 0.08)
            b.tube([Vector((-half + jog, y, z)), Vector((half + jog, y, z))], [r * rng.uniform(0.9, 1.05)] * 2, 'bark',
                   segs=9, wobble=0.07, seed=rng.random() * 9, cap_key='wood_cut')
    return b.finish('common_woodpile_01')


def octagon_slab(b, z0, z1, r, key, bevel=0.0):
    """Octagonal slab from z0 to z1, `r` to the flat sides."""
    rr = r / math.cos(math.pi / 8)
    ring = lambda z: [b.bm.verts.new(Vector((math.cos(a) * rr, math.sin(a) * rr, z)))
                      for a in [math.pi / 8 + 2 * math.pi * i / 8 for i in range(8)]]
    lo, hi = ring(z0), ring(z1)
    faces = b.bridge(lo, hi)
    f, _ = b.cap(hi)
    faces += f
    f, _ = b.cap(lo, flip=True)
    faces += f
    b.part(faces, key)


def build_city_pillory_01():
    """Town pillory (TownGen/Props pillory, the square's stone column): three octagonal steps 5 across, a column with
    iron shackles at y 5, a capital and a bronze executioner holding a sword up; the tip at 15 (game height)."""
    b = Builder(91)
    rng = b.rng
    for i in range(3):
        octagon_slab(b, i * 0.6, i * 0.6 + 0.6, (5 - i * 1.1) / 2, 'ashlar' if i != 1 else 'ashlar_warm')
    b.lathe([(0.95, 1.8), (0.95, 2.1), (0.8, 2.3), (0.76, 2.6)], 'ashlar_dark', segs=20)
    prof = [(0.76, 2.6), (0.75, 5.0), (0.72, 7.5), (0.68, 9.9), (0.68, 10.2)]
    b.lathe(prof, 'ashlar', segs=20)
    b.lathe([(0.68, 10.2), (0.9, 10.5), (0.95, 10.8)], 'ashlar_warm', segs=20)
    b.box(Vector((0, 0, 11.1)), (2.2, 2.2, 0.6), 'ashlar', bevel=0.08)
    # iron band and two shackles with short chains on the sides
    b.lathe([(0.8, 4.7), (0.8, 5.3)], 'iron', segs=20)
    for sx in (-1, 1):
        x = sx * 0.95
        b.tube([Vector((x, 0, 5)), Vector((x + sx * 0.18, 0, 4.7))], [0.07, 0.07], 'iron', segs=5)
        for k in range(3):
            c = Vector((x + sx * 0.2, 0, 4.55 - k * 0.22))
            loop = [c + Vector((0.07 * math.cos(a) * (k % 2), 0.07 * math.cos(a) * (1 - k % 2), 0.11 * math.sin(a)))
                    for a in [2 * math.pi * i / 8 for i in range(9)]]
            b.tube(loop, [0.03] * 9, 'iron', segs=4, cap_start=False, cap_end=False)
        cuff = [Vector((x + sx * 0.2 + 0.2 * math.cos(a), 0.2 * math.sin(a), 3.75)) for a in [2 * math.pi * i / 12 for i in range(13)]]
        b.tube(cuff, [0.05] * 13, 'iron', segs=5, cap_start=False, cap_end=False)
    # the bronze figure on a small plinth: legs, a long coat, arms, a hooded head; the right hand raises a sword
    b.box(Vector((0, 0, 11.5)), (1.3, 1.1, 0.2), 'bronze_dark', bevel=0.04)
    for sx in (-1, 1):
        b.tube([Vector((sx * 0.2, 0, 11.6)), Vector((sx * 0.22, 0, 12.2))], [0.15, 0.16], 'bronze', segs=8)
    b.lathe([(0.42, 11.95), (0.4, 12.3), (0.36, 12.75), (0.42, 13.05), (0.2, 13.15)], 'bronze', segs=14)
    b.blob(Vector((0, 0, 13.1)), Vector((0.3, 0.3, 0.42)), 'bronze', segs=12, rings=6, wobble=0.04, seed=1.0,
           flat_bottom=False)
    b.blob(Vector((0, 0.03, 13.38)), Vector((0.24, 0.25, 0.26)), 'bronze_dark', segs=12, rings=6, wobble=0.02, seed=2.0,
           flat_bottom=False)
    # left arm down on the hip, right arm up to the sword's grip
    b.tube([Vector((-0.42, 0, 12.95)), Vector((-0.55, -0.1, 12.5)), Vector((-0.36, -0.2, 12.25))], [0.12, 0.11, 0.1],
           'bronze', segs=7)
    grip = Vector((0.55, -0.05, 13.4))
    b.tube([Vector((0.42, 0, 12.95)), Vector((0.62, -0.05, 13.0)), grip], [0.12, 0.11, 0.1], 'bronze', segs=7)
    b.tube([grip - Vector((0, 0, 0.3)), grip + Vector((0, 0, 0.12))], [0.05, 0.05], 'bronze_dark', segs=6)
    b.box(grip + Vector((0, 0, 0.17)), (0.5, 0.1, 0.08), 'bronze_dark', bevel=0.02)
    blade = [grip + Vector((0, 0, 0.21)), grip + Vector((0, 0, 1.39))]
    b.tube(blade, [0.07, 0.07], 'bronze', segs=4, cap_end=False)
    b.prism(blade[1], Vector((0, 0, 1)), 0.2, 0.07, 4, 'bronze')
    return b.finish('city_pillory_01')


def build_common_archerytarget_01():
    """Archery target (TownGen/ClassHalls hunter lodge): a straw butt 3.4 across, its centre at 3.2, painted rings
    on both faces, on a stand of four splayed legs (the same from the front and the back); 4.9 tall."""
    b = Builder(93)
    zc = 3.2
    ax = Vector((0, 1, 0))
    # the straw butt: a thick disc, a rope binding its edge
    b.tube([Vector((0, -0.26, zc)), Vector((0, 0.26, zc))], [1.7, 1.7], 'hay', segs=26, wobble=0.03, cap_start=False,
           cap_end=False, seed=3.0)
    for sy in (-1, 1):
        y = sy * 0.26
        rings = [(1.7, 'target_white'), (1.1, 'target_red'), (0.45, 'target_gold')]
        for k, (r, key) in enumerate(rings):
            r_in = rings[k + 1][0] if k + 1 < len(rings) else 0.0
            yy = y + sy * 0.005 * k
            outer = b.ring(Vector((0, yy, zc)), ax, lambda a, r=r: r, 26)
            if r_in > 0:
                inner = b.ring(Vector((0, yy, zc)), ax, lambda a, r=r_in: r, 26)
                faces = b.bridge(outer, inner) if sy > 0 else b.bridge(inner, outer)
            else:
                faces, _ = b.cap(outer, flip=sy < 0)
            b.part(faces, key)
        b.tube([Vector((0, y, zc)) + Vector((math.cos(a), 0, math.sin(a))) * 1.68
                for a in [2 * math.pi * i / 24 for i in range(25)]], [0.05] * 25, 'rope', segs=5,
               cap_start=False, cap_end=False)
    # stand: four splayed legs hugging the butt's sides (only its white ring behind them), a bar under the butt
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.tube([Vector((sx * 1.3, sy * 0.8, 0)), Vector((sx * 1.6, sy * 0.33, 3.7))], [0.13, 0.11], 'post', segs=6)
    for sy in (-1, 1):
        b.box(Vector((0, sy * 0.4, 1.45)), (3.1, 0.16, 0.2), 'post', bevel=0.03)
    return b.finish('common_archerytarget_01')


def build_common_hiderack_01():
    """Rack of drying hides (TownGen/ClassHalls hunter lodge): two posts 5 apart along X (stretched to the rack's
    length) under a pole, two stretched hides tied in frames hanging from it; 3.45 tall."""
    b = Builder(95)
    rng = b.rng
    for sx in (-1, 1):
        b.box(Vector((sx * 2.5, 0, 1.7)), (0.35, 0.35, 3.4), 'post', bevel=0.04)
        b.box(Vector((sx * 2.5, 0, 0.12)), (0.6, 0.6, 0.24), 'post', bevel=0.05)
    b.tube([Vector((-2.85, 0, 3.3)), Vector((2.85, 0, 3.3))], [0.15, 0.15], 'bark', segs=8, cap_key='wood_cut')
    for i, x in enumerate((-1.25, 1.25)):
        w, h = 2.2, 2.1
        top, cx = 3.05, x
        key = 'hide' if i == 0 else 'hide_dark'
        # hide: a ragged sheet in a frame of sticks, tied to the pole
        pts = []
        for k in range(14):
            a = 2 * math.pi * k / 14
            r = 1 + 0.08 * math.sin(a * 3 + i) + rng.uniform(-0.04, 0.04)
            pts.append(Vector((cx + math.cos(a) * w * 0.42 * r, 0.04, top - h / 2 + math.sin(a) * h * 0.45 * r)))
        b.card(pts, key)
        for sx in (-1, 1):
            b.tube([Vector((cx + sx * w / 2, 0, top + 0.1)), Vector((cx + sx * w / 2, 0, top - h - 0.05))], [0.05, 0.05],
                   'post', segs=5)
        for z in (top, top - h + 0.05):
            b.tube([Vector((cx - w / 2 - 0.08, 0, z)), Vector((cx + w / 2 + 0.08, 0, z))], [0.05, 0.05], 'post', segs=5)
        for sx in (-1, 1):
            b.tube([Vector((cx + sx * 0.6, 0, 3.3)), Vector((cx + sx * 0.6, 0, top))], [0.025, 0.025], 'rope', segs=4)
    return b.finish('common_hiderack_01')


def build_common_quiver_01():
    """Leather quiver leaning on a wall (TownGen/ClassHalls hunter lodge): a tube on a small stand with fletched
    arrows; 3.0 tall."""
    b = Builder(97)
    rng = b.rng
    tilt = Matrix.Rotation(math.radians(10), 3, 'X')
    base = Vector((0, 0, 0.0))
    up = tilt @ Vector((0, 0, 1))
    b.tube([base + up * 0.05, base + up * 2.0], [0.34, 0.38], 'leather', segs=12, cap_end=False)
    for z in (0.35, 1.7):
        c = base + up * z
        b.tube([c - up * 0.05, c + up * 0.05], [0.4, 0.4], 'post', segs=12)
    b.tube([base + up * 0.3 + Vector((0, -0.38, 0)), base + up * 1.8 + Vector((0, -0.4, 0))], [0.05, 0.05],
           'plank_dark', segs=4)
    for i in range(7):
        a = 2 * math.pi * i / 7
        off = Vector((math.cos(a) * 0.17, math.sin(a) * 0.17, 0)) * rng.uniform(0.6, 1.0)
        lean = Matrix.Rotation(rng.uniform(-0.08, 0.08), 3, 'Y') @ up
        s = base + up * 1.6 + off
        e = s + lean * rng.uniform(1.15, 1.3)
        b.tube([s, e], [0.03, 0.03], 'plank', segs=4)
        for k in range(3):
            fa = 2 * math.pi * k / 3 + a
            d = Vector((math.cos(fa), math.sin(fa), 0)) * 0.09
            b.card([e - lean * 0.35, e - lean * 0.05, e - lean * 0.08 + d, e - lean * 0.38 + d], 'feather')
    return b.finish('common_quiver_01')


def straw_bundle(b, a, c, r, key='hay', bands=2, seed=0.0):
    """A bound bundle of straw from a to c: a lumpy tube with rope bands and a frayed end."""
    b.tube([a, (a + c) / 2, c], [r, r * 1.05, r * 0.9], key, segs=9, wobble=0.12, seed=seed)
    d = (c - a)
    for k in range(bands):
        t = (k + 1) / (bands + 1)
        p = a + d * t
        b.tube([p - d.normalized() * 0.06, p + d.normalized() * 0.06], [r * 1.08, r * 1.08], 'rope', segs=9)
    out = d.normalized()
    ref = Vector((0, 0, 1)) if abs(out.z) < 0.9 else Vector((1, 0, 0))
    u = out.cross(ref).normalized()
    for k in range(6):
        ang = 2 * math.pi * k / 6 + seed
        side = (u * math.cos(ang) + out.cross(u) * math.sin(ang)) * r * 0.7
        tip = c + out * 0.35 + side * 1.4
        w = out.cross(side).normalized() * 0.06
        b.card([c + side - w, c + side + w, tip], key)


def build_common_dummy_01():
    """Straw training dummy (TownGen/Gardens training yard): a post on crossed feet, a straw body bound with rope,
    straw arms on a cross bar, a sack head with a stitched face; 5.95 tall, the post at the origin."""
    b = Builder(99)
    for rot in (0, math.pi / 2):
        m = Matrix.Rotation(rot, 3, 'Z')
        b.box(Vector((0, 0, 0.15)), (2.2, 0.3, 0.3), 'post', rot=m, bevel=0.04)
    b.box(Vector((0, 0, 2.6)), (0.4, 0.4, 5.2), 'post', bevel=0.05)
    b.box(Vector((0, 0, 4.0)), (3.4, 0.32, 0.32), 'post', bevel=0.05)
    prof = [(0.55, 2.4), (0.78, 2.6), (0.82, 3.3), (0.78, 4.2), (0.6, 4.65), (0.3, 4.8)]
    b.lathe(prof, 'hay', segs=16, wobble=0.1, seed=4.0)
    for z in (2.85, 3.6, 4.3):
        r = 0.84 if z < 4.0 else 0.8
        b.lathe([(r, z - 0.06), (r, z + 0.06)], 'rope', segs=16)
    for sx in (-1, 1):
        straw_bundle(b, Vector((sx * 0.6, 0, 4.0)), Vector((sx * 1.7, 0, 3.95)), 0.24, seed=sx * 1.3)
    b.blob(Vector((0, 0, 5.4)), Vector((0.55, 0.52, 0.58)), 'burlap', segs=12, rings=6, wobble=0.08, seed=2.0,
           flat_bottom=False)
    b.lathe([(0.32, 4.78), (0.28, 4.95)], 'rope', segs=10)
    # stitched face on the -Y side (and the same at the back: a dummy has no back)
    for sy in (-1, 1):
        y = sy * 0.53
        for ex in (-0.18, 0.18):
            c = Vector((ex, y, 5.5))
            for d in (Vector((0.08, 0, 0.08)), Vector((0.08, 0, -0.08))):
                b.box(c, (0.2, 0.04, 0.035), 'cloth_dark', rot=Matrix.Rotation(math.atan2(d.z, d.x), 3, 'Y'), bevel=0.0)
        b.box(Vector((0, y * 1.0, 5.22)), (0.34, 0.04, 0.04), 'cloth_dark', bevel=0.0)
    return b.finish('common_dummy_01')


def build_common_weaponrack_01():
    """Rack of practice spears (TownGen/Gardens training yard): two end posts, a notched top bar at 3.2 and a
    bottom bar 0.5 behind for the butts (toward +Y in Blender), four spears and a staff leaning in; 4.6 long."""
    b = Builder(101)
    rng = b.rng
    for sx in (-1, 1):
        b.box(Vector((sx * 2.2, 0.25, 1.7)), (0.32, 0.32, 3.4), 'post', bevel=0.04)
        b.box(Vector((sx * 2.2, 0.25, 0.1)), (0.55, 1.2, 0.2), 'post', bevel=0.04)
    b.box(Vector((0, 0, 3.2)), (4.7, 0.3, 0.3), 'plank_dark', bevel=0.04)
    b.box(Vector((0, 0.5, 0.8)), (4.7, 0.3, 0.3), 'plank_dark', bevel=0.04)
    for k in range(5):
        x = -1.6 + k * 0.8 + rng.uniform(-0.05, 0.05)
        foot = Vector((x, 0.42, 0.65))
        top = Vector((x + rng.uniform(-0.06, 0.06), -0.18, 4.4 + rng.uniform(-0.1, 0.15)))
        d = (top - foot).normalized()
        if k == 2:
            b.tube([foot, top], [0.07, 0.07], 'post', segs=6)  # a staff with a leather grip
            b.tube([foot + d * 1.4, foot + d * 1.9], [0.085, 0.085], 'leather', segs=6)
            continue
        b.tube([foot, top], [0.055, 0.05], 'plank', segs=6)
        b.tube([top - d * 0.12, top + d * 0.05], [0.07, 0.07], 'iron', segs=6)
        b.prism(top + d * 0.05, d, 0.55, 0.11, 4, 'steel')
    return b.finish('common_weaponrack_01')


def build_common_scarecrow_01():
    """Scarecrow of the vegetable gardens (TownGen/Gardens): a post and a cross bar in a patched coat with straw
    hands, a sack head under a wide hat; 5.9 tall, the post at the origin."""
    b = Builder(103)
    rng = b.rng
    b.box(Vector((0, 0, 2.5)), (0.3, 0.3, 5.0), 'post', bevel=0.04)
    b.box(Vector((0, 0, 3.6)), (3.4, 0.28, 0.28), 'post', bevel=0.04)
    # the coat: a body hanging from the shoulders with a ragged hem, sleeves along the bar
    segs = 14
    top = b.ring(Vector((0, 0, 4.2)), Vector((0, 0, 1)), lambda a: 0.5, segs)
    mid = b.ring(Vector((0, 0, 3.3)), Vector((0, 0, 1)), lambda a: 0.62, segs)
    low = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        z = 2.15 + (0.25 if i % 2 else 0.0) + rng.uniform(-0.08, 0.08)
        low.append(b.bm.verts.new(Vector((math.cos(a) * 0.72, math.sin(a) * 0.4 * 1.4, z))))
    for v in mid:
        v.co.y *= 0.62
    for v in top:
        v.co.y *= 0.6
    b.part(b.bridge(mid, top), 'cloth_patch')
    b.part(b.bridge(low, mid), 'cloth_patch')
    f, _ = b.cap(top)
    b.part(f, 'cloth_patch')
    f, _ = b.cap(low, flip=True)
    b.part(f, 'cloth_dark')
    for sx in (-1, 1):
        b.tube([Vector((sx * 0.35, 0, 3.95)), Vector((sx * 1.0, 0, 3.7)), Vector((sx * 1.45, 0, 3.62))],
               [0.3, 0.26, 0.24], 'cloth_patch', segs=8, wobble=0.08, seed=sx)
        straw_bundle(b, Vector((sx * 1.42, 0, 3.62)), Vector((sx * 1.85, 0, 3.5)), 0.12, bands=1, seed=sx * 2.0)
    # patches and a rope belt
    b.box(Vector((0.25, -0.42, 3.2)), (0.34, 0.05, 0.36), 'burlap', rot=Matrix.Rotation(0.2, 3, 'Y'), bevel=0.0)
    b.box(Vector((-0.75, 0, 3.75)), (0.3, 0.34, 0.05), 'sack', rot=Matrix.Rotation(1.4, 3, 'Y'), bevel=0.0)
    belt = [Vector((math.cos(a) * 0.66, math.sin(a) * 0.42, 2.95)) for a in [2 * math.pi * i / 16 for i in range(17)]]
    b.tube(belt, [0.05] * 17, 'rope', segs=5, cap_start=False, cap_end=False)
    # head, straw sticking out under it, the hat
    b.blob(Vector((0, 0, 4.82)), Vector((0.46, 0.44, 0.5)), 'burlap', segs=12, rings=6, wobble=0.08, seed=5.0,
           flat_bottom=False)
    for k in range(9):
        a = 2 * math.pi * k / 9
        base = Vector((math.cos(a) * 0.3, math.sin(a) * 0.3, 4.35))
        tip = base + Vector((math.cos(a) * 0.3, math.sin(a) * 0.3, -0.25))
        w = Vector((-math.sin(a), math.cos(a), 0)) * 0.06
        b.card([base - w, base + w, tip], 'hay')
    for ex in (-0.16, 0.16):
        b.blob(Vector((ex, -0.43, 4.9)), Vector((0.07, 0.03, 0.07)), 'cloth_dark', segs=6, rings=3, wobble=0.0,
               flat_bottom=False)
    b.box(Vector((0, -0.44, 4.66)), (0.3, 0.035, 0.04), 'cloth_dark', bevel=0.0)
    b.lathe([(0.95, 5.2), (0.9, 5.3), (0.42, 5.32)], 'hay_dark', segs=18, wobble=0.04, seed=1.0)
    b.lathe([(0.95, 5.2), (0.0, 5.18)], 'hay_dark', segs=18)
    b.lathe([(0.42, 5.32), (0.4, 5.7), (0.3, 5.88), (0.0, 5.9)], 'hay', segs=14, wobble=0.06, seed=3.0)
    b.lathe([(0.43, 5.34), (0.43, 5.46)], 'cloth_patch', segs=14)
    return b.finish('common_scarecrow_01')


def build_city_postmill_01():
    """Post mill of the town's farmland (TownGen/Outside windmill), without its sails (the game turns them): the
    crosstrees on the game's stone piers (tops at 1.6), the central post, the weatherboarded body 8 x 10 x 9 from 6 to
    15 under a shingled gable roof (ridge along Y), the window and the hub plate at the front (-Y), the tail pole and
    the ladder to the back door (+Y)."""
    b = Builder(105)
    rng = b.rng
    b.tube([Vector((0, 0, 0)), Vector((0, 0, 8))], [0.8, 0.75], 'post', segs=10, cap_key='wood_cut')
    for d in ((1, 1), (-1, 1)):
        rot = Matrix.Rotation(math.atan2(d[1], d[0]), 3, 'Z')
        b.box(Vector((0, 0, 1.75)), (8.9, 0.55, 0.4), 'post', rot=rot, bevel=0.05)
    for cx, cy in ((-3, -3), (3, -3), (3, 3), (-3, 3)):
        b.tube([Vector((cx, cy, 1.9)), Vector((cx * 0.12, cy * 0.12, 5.6))], [0.28, 0.26], 'post', segs=6)
    # body: corner posts, a sill and a plate, weatherboards in rows on all four walls
    for cx, cy in ((-4, -5), (4, -5), (4, 5), (-4, 5)):
        b.box(Vector((cx, cy, 10.5)), (0.5, 0.5, 9.2), 'post', bevel=0.05)
    for z in (6.1, 14.9):
        for sy in (-1, 1):
            b.box(Vector((0, sy * 5, z)), (8.4, 0.45, 0.3), 'post', bevel=0.04)
        for sx in (-1, 1):
            b.box(Vector((sx * 4, 0, z)), (0.45, 10.4, 0.3), 'post', bevel=0.04)
    rows = 14
    for i in range(rows):
        z = 6.3 + i * 0.6 + 0.3
        key = rng.choice(['plank_grey', 'plank_grey', 'plank_grey', 'deck'])
        tilt = 0.08
        for sy in (-1, 1):
            b.box(Vector((0, sy * 4.9, z)), (7.6, 0.14, 0.66), key, rot=Matrix.Rotation(sy * tilt, 3, 'X'), bevel=0.02)
        for sx in (-1, 1):
            b.box(Vector((sx * 3.9, 0, z)), (0.14, 9.6, 0.66), key, rot=Matrix.Rotation(-sx * tilt, 3, 'Y'), bevel=0.02)
    # front: the window, the hub plate the game's axle goes through; back: the door at the ladder's top
    b.box(Vector((2.2, -5.05, 13)), (1.5, 0.2, 1.7), 'post', bevel=0.04)
    b.box(Vector((2.2, -5.12, 13)), (1.2, 0.08, 1.4), 'iron', bevel=0.0)
    b.box(Vector((2.2, -5.18, 13)), (0.1, 0.06, 1.4), 'post', bevel=0.0)
    b.box(Vector((0, -5.1, 14.5)), (1.6, 0.25, 1.6), 'post', bevel=0.06)
    b.box(Vector((0, 5.05, 7.4)), (2.0, 0.2, 2.4), 'plank_dark', bevel=0.03)
    for z in (6.7, 8.1):
        b.box(Vector((0, 5.18, z)), (2.1, 0.08, 0.16), 'iron', bevel=0.0)
    # gables (boards between the plate and the roof) and the roof: shingle rows on both slopes, a ridge
    pitch = math.radians(48)
    rise = 4 * math.tan(pitch)
    for i in range(int(rise / 0.6) + 1):
        z = 15.3 + i * 0.6
        w = 8 * max(0.0, 1 - (z - 15) / rise)
        if w < 0.3:
            break
        for sy in (-1, 1):
            b.box(Vector((0, sy * 4.9, z)), (w, 0.14, 0.66), 'plank_grey', rot=Matrix.Rotation(sy * 0.08, 3, 'X'),
                  bevel=0.02)
    run = (4 + 0.6) / math.cos(pitch)
    n = 11
    for sx in (-1, 1):
        rot = Matrix.Rotation(sx * pitch, 3, 'Y')
        for row in range(n):
            d = run * (row + 0.5) / n
            c = Vector((sx * d * math.cos(pitch), 0, 15 + rise - d * math.sin(pitch) + 0.28))
            b.box(c, (run / n + 0.12, 11.2 - (row % 2) * 0.04, 0.12), 'shingle' if row % 4 else 'shingle_ridge', rot=rot,
                  bevel=0.03)
    b.box(Vector((0, 0, 15 + rise + 0.3)), (0.5, 11.4, 0.4), 'shingle_ridge', bevel=0.08)
    # tail pole to the ground behind, the ladder beside it
    b.tube([Vector((0, 5, 7)), Vector((0, 15, 0.6))], [0.35, 0.3], 'post', segs=8)
    for sx in (-1, 1):
        b.tube([Vector((sx * 1.1, 5.2, 6)), Vector((sx * 1.1, 12, 0.2))], [0.15, 0.15], 'plank', segs=6)
    for k in range(1, 7):
        t = k / 7
        b.box(Vector((0, 5.2 + 6.8 * t, 6 + (0.2 - 6) * t)), (2.3, 0.4, 0.18), 'plank', bevel=0.03)
    return b.finish('city_postmill_01')


def antler(b, side):
    """One antler from the skull, out and up, with three tines (side: -1 / +1 along X)."""
    pts = [Vector((side * 0.18, -0.25, 0.55)), Vector((side * 0.65, -0.32, 0.95)), Vector((side * 1.1, -0.3, 1.45)),
           Vector((side * 1.3, -0.25, 2.05))]
    b.tube(pts, [0.1, 0.085, 0.07, 0.045], 'bone', segs=6)
    for base, tip in ((1, Vector((side * 0.5, -0.45, 1.6))), (2, Vector((side * 0.9, -0.42, 2.15))),
                      (2, Vector((side * 1.55, -0.38, 1.85)))):
        b.tube([pts[base], tip], [0.065, 0.03], 'bone', segs=5)


def build_common_antlers_01():
    """A pair of antlers on a carved plaque (TownGen/ClassHalls hunter lodge, over the doors): the plaque against
    the wall (+Y), the antlers 2.25 tall toward -Y; scaled with the game's size."""
    b = Builder(107)
    b.box(Vector((0, 0.08, 0.45)), (0.72, 0.16, 0.9), 'plank_dark', bevel=0.08)
    b.box(Vector((0, -0.02, 0.45)), (0.56, 0.08, 0.74), 'plank', bevel=0.05)
    # the skull stub with its nose down
    b.blob(Vector((0, -0.18, 0.55)), Vector((0.2, 0.17, 0.24)), 'bone', segs=10, rings=5, wobble=0.05, seed=2.0,
           flat_bottom=False)
    b.tube([Vector((0, -0.25, 0.45)), Vector((0, -0.34, 0.18))], [0.13, 0.08], 'bone', segs=8)
    for side in (-1, 1):
        antler(b, side)
    return b.finish('common_antlers_01')


def build_city_maypole_01():
    """Spring maypole of the town (TownGen/Spring): a 16-stud pole under a ball, a green wreath with 12 flowers
    at 15, eight ribbons in the town's colours down to pegs 7 out; 16.75 tall, 14.3 across."""
    b = Builder(109)
    rng = b.rng
    b.tube([Vector((0, 0, 0)), Vector((0, 0, 16))], [0.38, 0.3], 'plank', segs=10)
    b.blob(Vector((0, 0, 16.3)), Vector((0.45, 0.45, 0.45)), 'ribbon_gold', segs=10, rings=5, wobble=0.0,
           flat_bottom=False)
    wreath = [Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, 15)) for a in [2 * math.pi * i / 20 for i in range(21)]]
    b.tube(wreath, [0.32] * 21, 'leaf', segs=7, wobble=0.25, cap_start=False, cap_end=False, seed=3.0)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        b.tube([Vector((0, 0, 15.4)), Vector((math.cos(a) * 1.55, math.sin(a) * 1.55, 15.05))], [0.06, 0.06], 'plank',
               segs=4)
    flowers = ['target_gold', 'flower_pink', 'linen', 'flower_violet', 'flower_orange']
    for k in range(12):
        a = 2 * math.pi * k / 12
        c = Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, 15.28))
        b.blob(c, Vector((0.26, 0.26, 0.2)), flowers[k % 5], segs=7, rings=3, wobble=0.25, seed=k * 1.7)
    colours = ['ribbon_red', 'ribbon_gold', 'linen', 'leaf']
    for k in range(8):
        a = (k + 0.5) / 8 * 2 * math.pi
        u = Vector((math.cos(a), math.sin(a), 0))
        top = u * 1.4 + Vector((0, 0, 14.6))
        end = u * 7 + Vector((0, 0, 0.6))
        mid = (top + end) / 2 + Vector((0, 0, -0.9))
        pts = [top, (top + mid) / 2 + Vector((0, 0, -0.15)), mid, (mid + end) / 2 + Vector((0, 0, -0.1)), end]
        side = Vector((-u.y, u.x, 0)) * 0.17
        key = colours[k % 4]
        for p0, p1 in zip(pts, pts[1:]):
            b.card([p0 - side, p0 + side, p1 + side, p1 - side], key)
        b.box(u * 7 + Vector((0, 0, 0.3)), (0.3, 0.3, 0.6), 'post', bevel=0.04)
    return b.finish('city_maypole_01')


def staves(b, r_bottom, r_top, height, key, n=14, z0=0.0, gap=0.025):
    """Upright staves of a tub or a bucket around Z, each its own slightly bevelled box (gaps between them)."""
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        r = (r_bottom + r_top) / 2
        w = 2 * math.pi * r / n - gap
        tilt = math.atan2(r_top - r_bottom, height)
        rot = Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(-tilt, 3, 'Y')
        c = Vector((math.cos(a) * r, math.sin(a) * r, z0 + height / 2))
        b.box(c, (0.12, w, height), key, rot=rot, bevel=0.02)


def build_common_anvil_01():
    """Smith's anvil on a banded stump (TownGen/Specials forge): the stump 1.8 across, the anvil's face at 2.45, its
    horn toward +X (bounding box middle 0.52 toward the horn from the stump)."""
    b = Builder(111)
    b.tube([Vector((0, 0, 0)), Vector((0, 0, 1.6))], [0.92, 0.88], 'bark', segs=14, wobble=0.05, seed=2.0,
           cap_key='wood_cut')
    for z in (0.25, 1.35):
        b.lathe([(0.95, z - 0.07), (0.95, z + 0.07)], 'iron', segs=14)
    # foot, waist, body, face; the heel (-X) square, the horn (+X) a tapering cone
    b.box(Vector((0, 0, 1.68)), (1.5, 1.0, 0.16), 'iron', bevel=0.04)
    b.box(Vector((0, 0, 1.86)), (0.9, 0.6, 0.3), 'iron', bevel=0.06)
    b.box(Vector((-0.05, 0, 2.17)), (2.3, 0.95, 0.42), 'iron', bevel=0.06)
    b.box(Vector((-0.05, 0, 2.41)), (2.3, 0.95, 0.08), 'steel', bevel=0.02)
    b.box(Vector((-1.25, 0, 2.3)), (0.4, 0.7, 0.24), 'iron', bevel=0.05)
    b.tube([Vector((1.05, 0, 2.25)), Vector((1.7, 0, 2.3)), Vector((2.3, 0, 2.36))], [0.33, 0.2, 0.04], 'iron', segs=10)
    b.box(Vector((-0.9, 0.0, 2.46)), (0.16, 0.16, 0.04), 'plank_dark', bevel=0.0)  # the hardy hole
    # a hammer lying on the face, tongs leaning on the stump
    b.tube([Vector((-0.3, -0.25, 2.51)), Vector((0.55, 0.1, 2.51))], [0.05, 0.05], 'plank', segs=5)
    b.box(Vector((-0.35, -0.27, 2.55)), (0.18, 0.4, 0.18), 'steel', rot=Matrix.Rotation(0.4, 3, 'Z'), bevel=0.03)
    for dy in (-0.06, 0.06):
        b.tube([Vector((0.55, -0.95 + dy, 0.0)), Vector((0.5, -0.92 + dy, 1.2)), Vector((0.45, -0.9, 1.45))],
               [0.035, 0.035, 0.035], 'iron', segs=4)
    return b.finish('common_anvil_01')


def build_common_quenchtub_01():
    """Quench tub of the forge (TownGen/Specials): a staved tub 2.6 across and 1.6 tall with two iron hoops, dark
    water at 1.5, a pair of tongs over its rim."""
    b = Builder(113)
    staves(b, 1.25, 1.33, 1.6, 'plank_dark', n=16)
    b.tube([Vector((0, 0, 0.04)), Vector((0, 0, 0.12))], [1.22, 1.22], 'plank_dark', segs=16)
    for z in (0.3, 1.3):
        r = 1.25 + 0.08 * z / 1.6 + 0.07
        b.lathe([(r, z - 0.06), (r, z + 0.06)], 'iron', segs=20)
    b.lathe([(1.25, 1.5), (0.0, 1.5)], 'water', segs=20)
    for dy in (-0.07, 0.07):
        b.tube([Vector((-0.6, dy, 1.2)), Vector((0.9, dy * 0.4, 1.72)), Vector((1.75, dy, 1.25))], [0.035] * 3, 'iron',
               segs=4)
    return b.finish('common_quenchtub_01')


def build_common_grindstone_01():
    """Grindstone (TownGen/Specials forge): a stone wheel 3 across on an iron axle along X with a crank (+X), in a
    trestle of timber, a drip trough under it; the wheel's centre at 2."""
    b = Builder(115)
    ax = Vector((1, 0, 0))
    rim = lambda x: b.ring(Vector((x, 0, 2)), ax, lambda a: 1.5, 24)
    l, r = rim(-0.3), rim(0.3)
    b.part(b.bridge(l, r), 'ashlar')
    f, _ = b.cap(l, flip=True)
    b.part(f, 'ashlar_dark')
    f, _ = b.cap(r)
    b.part(f, 'ashlar_dark')
    b.tube([Vector((-1.15, 0, 2)), Vector((1.55, 0, 2))], [0.08, 0.08], 'iron', segs=6)
    b.tube([Vector((1.5, 0, 2)), Vector((1.5, 0, 2.55))], [0.06, 0.06], 'iron', segs=5)
    b.tube([Vector((1.5, 0, 2.55)), Vector((1.85, 0, 2.55))], [0.08, 0.08], 'plank', segs=6)
    for sx in (-1, 1):
        x = sx * 0.85
        for sy in (-1, 1):
            b.tube([Vector((x, sy * 0.9, 0)), Vector((x, sy * 0.1, 2.1))], [0.13, 0.12], 'post', segs=6)
        b.box(Vector((x, 0, 2.05)), (0.3, 0.5, 0.25), 'post', bevel=0.04)
        b.box(Vector((x, 0, 0.6)), (0.2, 1.4, 0.2), 'post', bevel=0.03)
    b.box(Vector((0, 0, 0.55)), (1.6, 0.9, 0.12), 'plank_dark', bevel=0.02)
    for sy in (-1, 1):
        b.box(Vector((0, sy * 0.42, 0.72)), (1.6, 0.08, 0.3), 'plank_dark', bevel=0.02)
    for sx in (-1, 1):
        b.box(Vector((sx * 0.78, 0, 0.72)), (0.08, 0.9, 0.3), 'plank_dark', bevel=0.02)
    b.box(Vector((0, 0, 0.84)), (1.45, 0.75, 0.04), 'water', bevel=0.0)
    return b.finish('common_grindstone_01')


def build_city_ruin_01():
    """Ruined round tower on the town's outskirts (TownGen/Outside ruin): a ring wall of ashlar courses (inner
    radius 5.2, outer 6.8) broken down to 2 on one side and standing 13 toward +X+Y (the game's tallest side), arrow
    slits, moss, a broken stretch of curtain wall from 6 to 16 along +X and rubble round it."""
    b = Builder(117)
    rng = b.rng
    R0, R1 = 5.2, 6.8
    TALL = math.pi / 2 - 0.6  # the game's tallest side: (sin 0.6, cos 0.6) in x, z
    course = 0.9
    n = 30
    keys = ['ashlar', 'ashlar', 'ashlar_dark', 'ashlar_warm', 'stone']
    heights = []
    for i in range(n):
        a = 2 * math.pi * i / n
        h = 2 + 11 * (0.5 + 0.5 * math.cos(a - TALL)) * (0.75 + 0.25 * math.sin(i * 2.3) ** 2)
        heights.append(h)
    for i in range(n):
        h = (heights[i] + heights[(i + 1) % n] + heights[i - 1]) / 3 + rng.uniform(-0.6, 0.6)
        rows = max(2, int(h / course))
        for row in range(rows):
            off = 0.5 if row % 2 else 0.0
            a = 2 * math.pi * (i + off) / n
            # a slit window in the tall side at rows 7-9, every fifth block
            if 7 <= row <= 9 and i % 5 == 2 and heights[i] > 9:
                continue
            last = row == rows - 1
            w = 2 * math.pi * (R0 + R1) / 2 / n * (rng.uniform(0.55, 0.9) if last else 0.97)
            depth = (R1 - R0) * (rng.uniform(0.5, 1.0) if last else 1.0)
            r = R1 - depth / 2
            c = Vector((math.cos(a) * r, math.sin(a) * r, row * course + course / 2))
            rot = Matrix.Rotation(a + (rng.uniform(-0.12, 0.12) if last else 0), 3, 'Z')
            b.box(c, (depth, w, course * 0.97), rng.choice(keys), rot=rot, bevel=0.0)
    # moss on the shaded tall side, ivy streaks
    for k in range(7):
        a = TALL + rng.uniform(-1.2, 1.2)
        z = rng.uniform(1.0, 9.0)
        b.blob(Vector((math.cos(a) * (R1 + 0.02), math.sin(a) * (R1 + 0.02), z)), Vector((0.9, 0.9, 1.4)) * rng.uniform(0.6, 1.1),
               rng.choice(['moss', 'moss_light']), segs=8, rings=3, wobble=0.35, seed=k * 3.1, flat_bottom=False)
    # the broken curtain wall along +X, highest at the tower
    for row in range(4):
        for k in range(9):
            x = 6.6 + k * 1.1 + (0.55 if row % 2 else 0)
            top = 3.5 - (x - 6.5) * 0.18 + math.sin(k * 1.7) * 0.5
            if row * course > top or x > 16:
                continue
            b.box(Vector((x, 0, row * course + course / 2)), (1.06, 1.4, course * 0.97), rng.choice(keys), bevel=0.0)
    # rubble: fallen blocks round the tower and in it, a heap at the low side
    for k in range(26):
        a = rng.uniform(0, 2 * math.pi)
        d = rng.choice([rng.uniform(1.5, 4.5), rng.uniform(R1 + 0.8, 13)])
        if d > R1 and abs(math.sin(a)) < 0.12 and math.cos(a) > 0:
            continue
        sz = rng.uniform(0.6, 1.4)
        rot = Matrix.Rotation(rng.uniform(0, 3), 3, 'Z') @ Matrix.Rotation(rng.uniform(-0.4, 0.4), 3, 'X')
        b.box(Vector((math.cos(a) * d, math.sin(a) * d, sz * 0.3)), (sz * 1.4, sz, sz * 0.8), rng.choice(keys), rot=rot,
              bevel=0.0)
    for k in range(5):
        a = math.pi + TALL + rng.uniform(-0.6, 0.6)
        b.blob(Vector((math.cos(a) * 8.5, math.sin(a) * 8.5, 0)), Vector((1.6, 1.3, 0.7)), 'stone', segs=8, rings=3,
               wobble=0.35, seed=k * 5.3)
    return b.finish('city_ruin_01')


BUILDERS = {
    'city_ruin_01': build_city_ruin_01,
    'common_anvil_01': build_common_anvil_01,
    'common_quenchtub_01': build_common_quenchtub_01,
    'common_grindstone_01': build_common_grindstone_01,
    'city_postmill_01': build_city_postmill_01,
    'common_antlers_01': build_common_antlers_01,
    'city_maypole_01': build_city_maypole_01,
    'common_dummy_01': build_common_dummy_01,
    'common_weaponrack_01': build_common_weaponrack_01,
    'common_scarecrow_01': build_common_scarecrow_01,
    'city_pillory_01': build_city_pillory_01,
    'common_archerytarget_01': build_common_archerytarget_01,
    'common_hiderack_01': build_common_hiderack_01,
    'common_quiver_01': build_common_quiver_01,
    'common_bench_01': build_common_bench_01,
    'common_stonebench_01': build_common_stonebench_01,
    'common_haystack_01': build_common_haystack_01,
    'common_cart_01': build_common_cart_01,
    'common_woodpile_01': build_common_woodpile_01,
    'common_woodbridge_01': build_common_woodbridge_01,
    'common_stonebridge_01': build_common_stonebridge_01,
    'common_signpost_01': build_common_signpost_01,
    'common_stump_01': build_common_stump_01,
    'common_stump_02': build_common_stump_02,
    'desert_stump_01': build_desert_stump_01,
    'forest_log_01': build_forest_log_01,
    'common_twigs_01': build_common_twigs_01,
    'snow_shrub_01': build_snow_shrub_01,
    'snow_icespike_01': build_snow_icespike_01,
    'desert_deadpalm_01': build_desert_deadpalm_01,
    'forest_giantmushroom_01': build_forest_giantmushroom_01,
}

# ---------------------------------------------------------------------------------------------------- main

for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images):
    for x in list(coll):
        coll.remove(x)

PAL = make_palette()
pal_path = os.path.join(OUT, '_tex', 'kit_palette.png')
os.makedirs(os.path.dirname(pal_path), exist_ok=True)
PAL.filepath_raw = pal_path
PAL.file_format = 'PNG'
PAL.save()
MATERIAL = bpy.data.materials.new('kit_palette')
MATERIAL.use_nodes = True
_bsdf = next(n for n in MATERIAL.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
_tex = MATERIAL.node_tree.nodes.new('ShaderNodeTexImage')
_tex.image = PAL
_tex.interpolation = 'Closest'
MATERIAL.node_tree.links.new(_tex.outputs['Color'], _bsdf.inputs['Base Color'])
_bsdf.inputs['Roughness'].default_value = 0.85

built = []
for name, fn in BUILDERS.items():
    if ONLY and name not in ONLY:
        continue
    obj = fn()
    built.append(obj)
    dims = obj.dimensions
    print('PROP', name, len(obj.data.polygons), [round(x, 2) for x in dims])

if PREVIEW:
    cols = min(4, len(built))
    spacing = 1.35
    for i, o in enumerate(built):
        s = 1.0 / max(o.dimensions)
        o.scale = (s, s, s)
        o.location = ((i % cols) * spacing, -(i // cols) * spacing * 1.2, 0)
    rows = (len(built) + cols - 1) // cols
    bpy.ops.object.light_add(type='SUN', location=(0, 0, 10))
    sun = bpy.context.object
    sun.data.energy = 4
    sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    world = bpy.data.worlds.new('w')
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.55, 0.6, 0.65, 1)
    bg.inputs[1].default_value = 0.9
    cx, cy = (cols - 1) * spacing / 2, -(rows - 1) * spacing / 2
    bpy.ops.object.camera_add(location=(cx + 6, cy - 14, 9))
    cam = bpy.context.object
    cam.rotation_euler = (Vector((cx, cy, 0.4)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = cols * spacing * 1.08
    sc = bpy.context.scene
    sc.camera = cam
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in engines else engines[0]
    sc.render.resolution_x, sc.render.resolution_y = 1400, int(1400 * rows / cols * 1.05) + 150
    sc.render.filepath = PREVIEW
    bpy.ops.render.render(write_still=True)
else:
    for obj in built:
        for o in bpy.context.scene.objects:
            o.select_set(o == obj)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.export_scene.fbx(
            filepath=os.path.join(OUT, obj.name + '.fbx'),
            use_selection=True,
            path_mode='COPY',
            embed_textures=True,
            apply_scale_options='FBX_SCALE_ALL',
            axis_forward='-Z',
            axis_up='Y',
        )
