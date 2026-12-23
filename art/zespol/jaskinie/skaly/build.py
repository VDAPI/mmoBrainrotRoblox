"""Cave rock kit (jaskinie.skaly): 11 layered, chiselled rocks. python build.py [out_dir] [name,...]

Every rock is a pile of convex blocks: irregular slabs split by cracks, chamfered, over a darker recessed core.
Three meshes: `skala` (main), `ciemna` (cracks, undersides), `nalot` (worn light tops = moss / snow / frost / soot).
1 unit = 1 stud, Z up, front -Y, origin = floor in the middle (hang: the ceiling). Colours: palety.json.
"""
import json, math, os, random, sys

import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else HERE
ONLY = sys.argv[2].split(',') if len(sys.argv) > 2 else None
PAL = json.load(open(os.path.join(HERE, 'palety.json')))['palety']['skala']
PARTS = ('skala', 'ciemna', 'nalot')
UP = Vector((0, 0, 1))


class Rock:
    def __init__(self, seed, bevel=0.5, pad=0.4, min_pad=7.0):
        self.min_pad = min_pad
        self.pads = 0
        self.clear = []    # planes (point, normal) every block is cut by
        self.r = random.Random(seed)
        self.faces = []    # (part, [Vector], owner)
        self.solids = []   # planes of every convex block, for culling what nobody can see
        self.bevel, self.pad = bevel, pad

    # ------------------------------------------------------------------------------------------------ one block
    def block(self, pts, part='skala', bevel=None, pad=None, cuts=(), top=None):
        """Convex hull of pts, cut by planes (point, normal: the normal side goes away), chamfered."""
        bevel = self.bevel if bevel is None else bevel
        pad = self.pad if pad is None else pad
        bm = bmesh.new()
        for p in pts:
            bm.verts.new(p)
        hull = bmesh.ops.convex_hull(bm, input=bm.verts)
        junk = {v for v in hull['geom_interior'] + hull['geom_unused'] if isinstance(v, bmesh.types.BMVert)}
        bmesh.ops.delete(bm, geom=list(junk), context='VERTS')
        for co, no in list(cuts) + self.clear:
            g = bm.verts[:] + bm.edges[:] + bm.faces[:]
            c = bmesh.ops.bisect_plane(bm, geom=g, plane_co=co, plane_no=no, clear_outer=True)
            es = [e for e in c['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
            if es:
                bmesh.ops.contextual_create(bm, geom=es)
        if len(bm.faces) < 4:
            bm.free(); return
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.12)
        bmesh.ops.dissolve_limit(bm, angle_limit=0.09, verts=bm.verts, edges=bm.edges)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.normal_update()
        own = len(self.solids)
        self.solids.append([(f.calc_center_median(), f.normal.copy()) for f in bm.faces])
        if pad and part == 'skala':
            for f in bm.faces:
                if f.normal.z > 0.8 and f.calc_area() > self.min_pad and f.calc_center_median().z < 38:
                    self.cap([v.co.copy() for v in f.verts], f.normal.copy(), pad, own)
        if bevel:
            es = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_length() > bevel * 1.2
                  and max(f.normal.z for f in e.link_faces) > -0.5 and e.calc_face_angle(0) > 0.35]
            bmesh.ops.bevel(bm, geom=es, offset=bevel, segments=1, affect='EDGES', clamp_overlap=True, profile=0.5)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.06)
            bmesh.ops.dissolve_limit(bm, angle_limit=0.05, verts=bm.verts, edges=bm.edges)
            bm.normal_update()
        for f in bm.faces:
            q = part
            if part == 'skala':
                q = 'ciemna' if f.normal.z < -0.45 else 'nalot' if f.normal.z > 0.62 else 'skala'
            self.faces.append((q, [v.co.copy() for v in f.verts], own))
        bm.free()

    def cap(self, poly, n, h, own):
        """The growth on a flat top: a pad with a chamfered lip and tongues that hang over the edge."""
        c = sum(poly, Vector()) / len(poly)
        self.pads += 1
        own += 1e-4 * self.pads  # the pad's own id; int(own) is its block
        rim = []
        for i, p in enumerate(poly):
            q = poly[(i + 1) % len(poly)]
            k = 2 if (q - p).length > 4.4 else 1
            rim += [p.lerp(q, j / k) for j in range(k)]
        lip, low, inn = [], [], []
        for i, p in enumerate(rim):
            d = p - c; d.z = 0
            l = d.length or 1; d /= l
            drop = h * (0.5 if i % 2 else 1.0) * self.r.uniform(0.9, 2.4)
            low.append(p + d * 0.16 - UP * drop)
            lip.append(p + d * 0.2 + n * h * 0.35)
            inn.append(p - d * min(l * 0.3, self.r.uniform(0.5, 1.1)) + n * h)
        m = len(rim)
        for i in range(m):
            j = (i + 1) % m
            self.faces.append(('nalot', [low[i], low[j], lip[j], lip[i]], own))
            self.faces.append(('nalot', [lip[i], lip[j], inn[j], inn[i]], own))
        self.faces.append(('nalot', inn, own))

    # ------------------------------------------------------------------------------------------- slabs and piles
    def outline(self, rx, ry, n=7, jag=0.16, turn=None):
        t = self.r.uniform(0, math.tau) if turn is None else turn
        out = []
        for i in range(n):
            a = t + math.tau * (i + self.r.uniform(-0.28, 0.28)) / n
            k = 1 + self.r.uniform(-jag, jag)
            out.append((math.cos(a) * rx * k, math.sin(a) * ry * k))
        return out

    def slab(self, poly, z0, z1, at=(0, 0), top=0.93, tilt=(0, 0), split=0, slip=0.5, step=0.0, gap=0.16, bevel=None,
             pad=None, chips=1, part='skala', turn=None):
        """A layer: `poly` from z0 to z1, top edge pulled in by `top`, tilted (slope per stud), split by cracks into
        blocks that slipped outwards (slip) and stand unevenly (step)."""
        r = self.r
        P = lambda x, y, z: Vector((x + at[0], y + at[1], z + x * tilt[0] + y * tilt[1]))
        cx = sum(p[0] for p in poly) / len(poly); cy = sum(p[1] for p in poly) / len(poly)
        size = max(max(abs(p[0] - cx), abs(p[1] - cy)) for p in poly)
        a0 = r.uniform(0, math.pi) if turn is None else turn
        cracks = []
        for k in range(split):
            a = a0 + math.pi * k / max(split, 1) + r.uniform(-0.25, 0.25)
            o = size * r.uniform(-0.25, 0.25)
            n = Vector((math.cos(a), math.sin(a), r.uniform(-0.12, 0.12))).normalized()
            cracks.append((P(cx, cy, (z0 + z1) / 2) + Vector((math.cos(a), math.sin(a), 0)) * o, n))
        cells = [[]]
        for co, n in cracks:
            cells = [c + [(co, n, s)] for c in cells for s in (1, -1)]
        for cell in cells:
            up = r.uniform(-step, step) if split else 0
            push = Vector((0, 0, 0))
            for co, n, s in cell:
                push -= n * s * r.uniform(0.1, 1) * slip
            push.z = 0
            bot = [P(x, y, z0) + push for x, y in poly]
            tp = [P(cx + (x - cx) * top, cy + (y - cy) * top, z1 + up) + push for x, y in poly]
            cuts = [(co - n * s * gap / 2 + push, n * s) for co, n, s in cell]
            for _ in range(chips):  # a corner knocked off
                q = r.choice(tp); c = sum(tp, Vector()) / len(tp)
                d = q - c; d.z = 0; d.normalize()
                h = abs(z1 - z0)
                cuts.append((q - d * r.uniform(0.5, 1.3) * min(1.6, size * 0.25), (d + UP * r.uniform(0.35, 1.1)).normalized()))
            self.block(bot + tp, part, bevel, pad, cuts)

    def pile(self, at, rad, z0, z1, n, tilt=(0.2, 0.05), sides=6, square=0.9, jut=0.5, plates=0.35, crown=0.5, squash=1.0,
             bias=1.0, jag=0.13):
        """A natural stack: n angular blocks along the axis at(z) with half-width rad(z), every block with its own outline,
        turned and pushed a little, all bedded on the same slope; thin slate plates stick out of some joints; the top
        block ends in a slanted crown (crown = slope)."""
        r = self.r
        ts = [r.uniform(0.6, 1.4) * (1.15 - 0.3 * i / n * bias) for i in range(n)]
        ts = [t / sum(ts) * (z1 - z0) for t in ts]
        z = z0; turn = r.uniform(0, 6)
        for i, t in enumerate(ts):
            m = z + t / 2; k = rad(m) * r.uniform(0.9, 1.1); c = at(m)
            c = (c[0] + r.uniform(-1, 1) * jut, c[1] + r.uniform(-1, 1) * jut)
            q = self.outline(k, k * squash * r.uniform(square, 1.05), sides, jag, turn + r.uniform(-0.25, 0.25))
            last = i == n - 1 and crown
            gap = 0.0
            if i and r.random() < plates:
                h = r.uniform(0.8, 1.3); g = r.uniform(1.08, 1.2)
                self.slab([(x * g, y * g) for x, y in q], z + 0.1, z + h, c, 0.96, tilt, chips=1, bevel=0)
                gap = h
            top = (rad(z + t) / rad(z)) * r.uniform(0.88, 1.06)
            P = lambda x, y, zz, kk: Vector((c[0] + x * kk, c[1] + y * kk, zz + x * kk * tilt[0] + y * kk * tilt[1]))
            lo = [P(x, y, z + gap + 0.12 * (i > 0), 1) for x, y in q]
            hi = [P(x, y, z + t - 0.1, min(top, 1.12)) for x, y in q]
            cuts = []
            for _ in range(2 if t > 4 else 1):
                e = r.choice(hi); d = Vector((e.x - c[0], e.y - c[1], 0)); d.normalize()
                cuts.append((e - d * r.uniform(0.35, 1.0) * k * 0.3, (d + UP * r.uniform(0.15, 0.8)).normalized()))
            if last:
                a = r.uniform(-2.4, -0.7)
                cuts.append((Vector((c[0], c[1], z + t * 0.82)), Vector((math.cos(a) * crown, math.sin(a) * crown, 1)).normalized()))
            self.block(lo + hi, cuts=cuts)
            z += t

    def core(self, poly, z0, z1, at=(0, 0), k=0.8, top=0.9):
        self.slab([(x * k, y * k) for x, y in poly], z0, z1, at, top, chips=0, bevel=0, pad=0, part='ciemna')

    def spike(self, at, h, r0, n=5, lean=(0, 0), steps=3, base=-2.5, down=False, tip=0.13, pad=None, ledge=0.8):
        """Stalagmite: one angular shard broken into `steps` pieces, each a little thinner than the ledge it stands on and
        shifted off the axis; the tip is snapped at a slant. down=True hangs it from z = 0."""
        r = self.r
        s = -1 if down else 1
        zs = [0.0] + sorted((k + r.uniform(-0.22, 0.22)) / steps * 0.92 for k in range(1, steps)) + [1.0]
        rad = lambda t: r0 * max(tip, (1 - t) ** 0.72 * (1 - 0.12 * math.sin(t * math.pi)))
        ol = self.outline(1, 0.86, n, 0.2)
        ax = lambda z: (at[0] + lean[0] * z / h, at[1] + lean[1] * z / h)
        for k in range(steps):
            t0, t1 = zs[k], zs[k + 1]
            f = 1.0 if k == 0 else ledge + 0.2 * r.random()
            sh = (0, 0) if k == 0 else (r.uniform(-1, 1) * rad(t0) * 0.16, r.uniform(-1, 1) * rad(t0) * 0.16)
            a = [(x * r.uniform(0.9, 1.1), y * r.uniform(0.9, 1.1)) for x, y in ol]
            zb = base if k == 0 else h * t0 - 0.9
            zt = h * t1
            rb, rt = rad(t0) * f * (1.12 if k == 0 else 1), rad(t1) * (1.08 if k < steps - 1 else 1)
            sl = r.uniform(0.35, 0.7) * r.choice((-1, 1))
            lo = [Vector((ax(zb)[0] + sh[0] + x * rb, ax(zb)[1] + sh[1] + y * rb, zb * s)) for x, y in a]
            hi = [Vector((ax(zt)[0] + sh[0] + x * rt, ax(zt)[1] + sh[1] + y * rt, (zt + (x * sl if k < steps - 1 else x * 1.6 - 1.4) * rt) * s)) for x, y in a]
            self.block(lo + hi, bevel=min(self.bevel, rt * 0.5, r0 * 0.13), pad=self.pad if pad is None else pad)

    # -------------------------------------------------------------------------------------------------- finishing
    def inside(self, p, own, eps=0.02):
        for i, pl in enumerate(self.solids):
            if i != int(own) and all((p - c).dot(n) < -eps for c, n in pl):
                return True
        return False

    def seen(self, faces, back, floor):
        """Only what an eye outside can see: faces from which some ray leaves the rock (the wall behind and the ground or
        the ceiling count as rock)."""
        V, F = [], []
        for _, vs, _ in faces:
            F.append(list(range(len(V), len(V) + len(vs)))); V += vs
        for a, b in ([((-60, back, -60), (60, back, 60))] if back is not None else []):
            F.append(list(range(len(V), len(V) + 4)))
            V += [Vector((a[0], a[1], a[2])), Vector((b[0], a[1], a[2])), Vector(b), Vector((a[0], a[1], b[2]))]
        z = -1.6 if floor else 2.2
        F.append(list(range(len(V), len(V) + 4)))
        V += [Vector((-60, -60, z)), Vector((60, -60, z)), Vector((60, 60, z)), Vector((-60, 60, z))]
        tree = BVHTree.FromPolygons(V, F)
        dirs = []
        for i in range(90):
            h = 1 - 2 * (i + 0.5) / 90; t = i * 2.399963
            dirs.append(Vector((math.cos(t) * math.sqrt(1 - h * h), math.sin(t) * math.sqrt(1 - h * h), h)))
        out = []
        for f in faces:
            vs = f[1]; c = sum(vs, Vector()) / len(vs)
            n = (vs[1] - vs[0]).cross(vs[2] - vs[0])
            for k in range(1, len(vs) - 1):
                m = (vs[k] - vs[0]).cross(vs[k + 1] - vs[0])
                n = m if m.length > n.length else n
            if n.length < 1e-6:
                continue
            n.normalize()
            ok = False
            for q in [c] + [v.lerp(c, 0.12) for v in vs] + [((vs[i] + vs[i - 1]) / 2).lerp(c, 0.12) for i in range(len(vs))]:
                q = q + n * 0.03
                if (q.z < z) if floor else (q.z > z):
                    continue
                if any(d.dot(n) > 0.05 and tree.ray_cast(q, d, 60)[0] is None for d in dirs):
                    ok = True; break
            if ok:
                out.append(f)
        return out

    def finish(self, name, size, z_above=True, mirror=False, back=None, box=None):
        """size = (width, depth, height); height counts from the floor (or down from the ceiling)."""
        keep = [f for f in self.faces if not (back is not None and sum(v.y for v in f[1]) / len(f[1]) > back)
                and not (all(self.inside(v.lerp(sum(f[1], Vector()) / len(f[1]), 0.04), f[2]) for v in f[1]))]
        seen = self.seen(keep, back, z_above)
        area = lambda fs: sum((f[1][1] - f[1][0]).cross(f[1][-1] - f[1][0]).length for f in fs)
        pads = {}
        for i, fs in ((0, self.faces), (1, seen)):
            for f in fs:
                if f[2] != int(f[2]):
                    pads.setdefault(f[2], [[], []])[i].append(f)
        slivers = {k for k, (a, b) in pads.items() if area(b) < 0.3 * area(a)}  # corners of buried pads
        keep = [(p, v) for p, v, own in seen if own not in slivers]
        if size:
            P = [v for _, vs in keep for v in vs]
            lo = [min(p[i] for p in P) for i in range(3)]; hi = [max(p[i] for p in P) for i in range(3)]
            kx, ky = size[0] / (hi[0] - lo[0]), size[1] / (hi[1] - lo[1])
            kz = size[2] / (hi[2] if z_above else -lo[2])
            print(f'   {name}: fit {kx:.2f} {ky:.2f} {kz:.2f}')
            ox, oy = (hi[0] + lo[0]) / 2, (hi[1] + lo[1]) / 2
            if box:
                kx, ox, kz = 1.0, 0.0, 1.0
            M = lambda v: Vector(((v.x - ox) * kx, (v.y - oy) * ky, v.z * kz if (v.z > 0) == z_above else v.z))
            keep = [(p, [M(v) for v in vs]) for p, vs in keep]
            if box:  # nothing in the opening: what leans in is pressed back to its edge
                def out(v):
                    v = Vector((max(-size[0] / 2, min(size[0] / 2, v.x)), v.y, min(size[2], v.z)))
                    if abs(v.x) < box[0] / 2 + 0.05 and v.z < box[1] + 0.05:
                        if box[1] - v.z < box[0] / 2 - abs(v.x):
                            v.z = box[1] + 0.05
                        else:
                            v.x = math.copysign(box[0] / 2 + 0.05, v.x)
                    return v
                keep = [(p, [out(v) for v in vs]) for p, vs in keep]
        for part in PARTS:
            bm = bmesh.new()
            for p, vs in keep:
                if p == part:
                    try:
                        bm.faces.new([bm.verts.new(v) for v in vs])
                    except ValueError:
                        pass
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.01)
            bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='BEAUTY')
            bad = [f for f in bm.faces if f.calc_area() < 0.004]
            bmesh.ops.delete(bm, geom=bad, context='FACES')
            rb = PAL[part]['material']
            me = bpy.data.meshes.new(f'{name}_{part}__{rb}')
            bm.to_mesh(me); bm.free()
            me.materials.append(material(part))
            ob = bpy.data.objects.new(me.name, me)
            bpy.context.scene.collection.objects.link(ob)


def material(part):
    m = bpy.data.materials.get(part)
    if not m:
        m = bpy.data.materials.new(part); m.use_nodes = True
        h = PAL[part]['kolor']
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*c, 1)
        b.inputs['Roughness'].default_value = 0.95
    return m


# ------------------------------------------------------------------------------------------------------- the rocks
def _lerp(t, z):
    for (a, x), (b, y) in zip(t[:-1], t[1:]):
        if z <= b:
            return x + (y - x) * max(0, (z - a) / (b - a))
    return t[-1][1]


def column(seed, prof, piles, tilt, shards, core):
    """Floor-to-ceiling column: standing piles that grew together and break at different heights, wide foot and head,
    a waist; leaning shards at the foot, hanging ones under the ceiling. prof = half-width by height."""
    R = Rock(seed, bevel=0.5, pad=0.4)
    for ang, dist, k, z0, z1, n in piles:
        a = math.radians(ang)
        at = lambda z, a=a, d=dist: (math.cos(a) * _lerp(prof, z) * d, math.sin(a) * _lerp(prof, z) * d)
        R.pile(at, lambda z, k=k: _lerp(prof, z) * k, z0, z1, n, tilt, sides=6, crown=0.7 if z1 < 38 else 0, plates=0.3)
    for z0, z1 in zip(range(-2, 38, 8), range(6, 46, 8)):
        k0, k1 = _lerp(prof, z0) * core, _lerp(prof, min(z1, 40)) * core
        q = R.outline(1, 1, 6, 0.05, 0.3)
        R.block([Vector((x * k0, y * k0, z0)) for x, y in q] + [Vector((x * k1, y * k1, min(z1, 39.5))) for x, y in q], 'ciemna', 0, 0)
    for ang, d, h, r0, up in shards:
        a = math.radians(ang)
        x, y = math.cos(a) * d, math.sin(a) * d
        if up:
            R.spike((x, y), h, r0, 5, (-math.cos(a) * h * 0.12, -math.sin(a) * h * 0.12), 2, tip=0.25)
        else:
            q = R.outline(r0, r0 * 0.9, 5, 0.12)
            R.block([Vector((x + px, y + py, 40)) for px, py in q] +
                    [Vector((x - math.cos(a) + px * 0.25, y - math.sin(a) + py * 0.25, 40 - h + px * 0.8)) for px, py in q],
                    bevel=0.4)
    return R


def column_01():
    R = column(11, [(-3, 6.6), (4, 5.8), (12, 4.5), (23, 4.1), (32, 5.2), (40, 6.8)],
               [(265, 0.42, 0.66, -3, 40, 5), (20, 0.44, 0.62, -3, 40, 4), (140, 0.44, 0.66, -3, 40, 4),
                (318, 0.72, 0.42, -3, 17, 2), (215, 0.74, 0.44, -3, 11, 2), (240, 0.66, 0.42, 27, 40, 2)],
               (0.22, -0.1), [(285, 6.2, 6.5, 1.7, True), (170, 6.0, 8, 1.9, True), (300, 4.8, 8, 2.0, False)], 0.62)
    R.finish('cave_rock_column_01', (14, 13, 40))


def column_02():
    R = column(29, [(-3, 7.6), (3, 6.8), (10, 5.4), (20, 4.7), (29, 4.9), (35, 6.2), (40, 7.6)],
               [(285, 0.42, 0.64, -3, 40, 4), (50, 0.42, 0.66, -3, 40, 4), (180, 0.45, 0.64, -3, 40, 5),
                (232, 0.72, 0.44, -3, 21, 3), (335, 0.74, 0.44, -3, 9, 1), (110, 0.7, 0.4, -3, 14, 2), (320, 0.68, 0.42, 25, 40, 2)],
               (-0.24, 0.06), [(262, 7.0, 5, 1.6, True), (20, 7.0, 7, 1.8, True), (225, 5.4, 9, 2.1, False)], 0.62)
    R.finish('cave_rock_column_02', (16, 15, 40))


def buttress(seed, name, tilt, ribs):
    """Wall rib: standing piles of different heights that lean back into the wall (+Y). ribs: x, y, half-width, height, n."""
    R = Rock(seed, 0.6, 0.45)
    for x, y, k, h, n in ribs:
        R.pile(lambda z, x=x, y=y, h=h: (x, y + max(z, 0) / h * h * 0.06), lambda z, k=k, h=h: k * (1.06 - 0.3 * max(z, 0) / h), -3, h, n,
               tilt, sides=6, crown=0.75, jut=0.5, plates=0.45)
    for x, y, k, h, n in ribs:
        if h > 12:
            R.core(R.outline(k, k, 6, 0.05), -3, h * 0.78, (x, y + 0.8), 0.72, 0.8)
    R.finish(name, (26, 12, 30), back=5.7)


def buttress_01():
    buttress(5, 'cave_rock_buttress_01', (0.24, -0.06), [
        (-1.8, 1.6, 4.9, 30, 5), (3.6, 1.0, 4.2, 23, 4), (8.6, 2.2, 3.9, 15, 3), (-7.4, 1.6, 4.0, 18, 3), (-10.8, 2.4, 2.8, 8, 1),
        (1.0, -3.0, 3.0, 11, 2), (-4.8, -2.6, 2.7, 7, 1), (6.4, -2.8, 2.4, 5, 1)])


def buttress_02():
    buttress(42, 'cave_rock_buttress_02', (-0.26, -0.05), [
        (4.8, 1.4, 5.0, 30, 5), (-0.6, 1.2, 4.3, 25, 4), (-5.8, 1.8, 4.0, 17, 3), (9.8, 2.0, 3.4, 13, 2), (-10.4, 2.2, 3.0, 9, 2),
        (2.4, -3.0, 3.1, 14, 2), (-3.2, -2.8, 2.7, 6, 1), (8.0, -2.6, 2.3, 4.5, 1)])


def arch_01():
    """Two leaning rock stacks and a wedged lintel; 20 x 17 clear between them (every block is cut to that)."""
    R = Rock(64, 0.55, 0.45, min_pad=11); r = R.r
    for s in (-1, 1):
        R.clear = [(Vector((s * 10.2, 0, 0)), Vector((-s, 0, 0)))]
        t = (0.2, -0.08)
        for x, y, k, h, n in ((12.8, -1.6, 3.6, 19.5, 4 if s < 0 else 3), (13.4, 2.2, 3.5, 20, 2), (15.0, -2.0, 2.9, 14 if s < 0 else 11, 1),
                              (13.0, -3.4, 2.7, 5 if s < 0 else 8, 1)):
            R.pile(lambda z, x=x, y=y: (s * (x - 0.5 + z * 0.02), y), lambda z, k=k: k * (1.1 - 0.014 * z), -3, h, n, t, sides=5,
                   crown=0.6 if h < 17 else 0, jut=0.35, plates=0.08)
        R.core([(s * 11.2, -2.4), (s * 15, -2.4), (s * 15, 3), (s * 11.2, 3)], -3, 18, k=1.0, top=1.0)
    R.clear = [(Vector((0, 0, 17.2)), Vector((0, 0, -1)))]
    #         x0     x1     z0    top l  top r  front back
    for a, b, z0, tl, tr, f, k in ((-17.0, -9.4, 15.5, 23.6, 24.4, 4.5, 4.4), (-9.6, 0.6, 17.0, 21.8, 22.8, 5.0, 4.6),
                                   (-10.6, -1.6, 21.6, 25.0, 26.2, 4.3, 4.3), (0.4, 9.2, 17.6, 25.0, 23.4, 4.4, 4.8),
                                   (8.8, 17.0, 15.6, 21.4, 20.2, 4.8, 4.4), (9.6, 15.6, 20.2, 23.6, 22.4, 3.8, 3.8)):
        lean = r.uniform(0.7, 1.5)
        pts = []
        for x, tz, d in ((a, tl, 1), (b, tr, -1)):
            for y, e in ((-f, 1.8), (-f + 1.8, 0), (k - 1.4, 0.3), (k, 1.6)):
                pts += [Vector((x + lean * 0.6, y * r.uniform(0.94, 1.03), tz - e + r.uniform(-.3, .3))),
                        Vector((x + (0.7 * d if e > 1 else 0) - lean * 0.4, y * r.uniform(0.94, 1.0), z0 + e * 0.4))]
        pts.append(Vector(((a + b) / 2 + r.uniform(-1, 1), -f - 0.5, (z0 + (tl + tr) / 2) / 2)))
        x = a + (b - a) * r.uniform(0.15, 0.85)
        R.block(pts, cuts=[(Vector((x, -f + 0.9, (tl + tr) / 2)), Vector((r.uniform(-.5, .5), -0.8, 0.6)).normalized())])
    R.core([(-13, -3.0), (13, -3.0), (13, 3.4), (-13, 3.4)], 17.7, 20.6, k=1.0, top=0.96)
    R.clear = []
    R.finish('cave_rock_arch_01', (34, 10, 26), box=(20, 17))


def spikes(seed, name, items, size):
    R = Rock(seed, 0.35, 0.3)
    for x, y, h, r0, lx, ly, n in items:
        R.spike((x, y), h, r0, 6 if r0 > 2 else 5, (lx, ly), n)
    for x, y, w, d, h in ((0, 0.4, 4.6, 3.6, 0.9), (2.4, -2.0, 2.8, 2.2, 0.6)):
        R.slab(R.outline(w, d, 7), -2.5, h, (x, y), 0.86, (0.05, 0), split=1, slip=0.2, step=0.2)
    R.finish(name, size)


def spikes_01():
    spikes(8, 'cave_rock_spikes_01', [(-0.6, 0.8, 12, 2.5, 1.2, 0.3, 3), (2.7, 1.4, 8, 1.9, 1.3, 0.4, 2), (-3.4, 0.2, 6.5, 1.8, -1.2, 0, 2),
                                      (1.4, -2.2, 5, 1.4, 0.5, -0.7, 2), (-2.0, -2.6, 3.2, 1.1, -0.3, -0.5, 2), (4.6, -1.2, 3, 1.0, 0.6, -.2, 1)],
           (12, 10, 12))


def spikes_02():
    spikes(19, 'cave_rock_spikes_02', [(-2.4, 0.6, 9, 2.3, -1.4, 0.2, 3), (0.8, 1.0, 7.4, 2.0, 0.5, 0.4, 2), (3.4, -0.4, 6, 1.8, 1.4, -0.2, 2),
                                       (-0.6, -2.2, 4.6, 1.4, -0.2, -0.8, 2), (2.0, -2.8, 2.8, 1.0, 0.4, -0.6, 1), (-4.6, -1.4, 3.2, 1.1, -0.6, -0.4, 2)],
           (12, 10, 9))


def hang(seed, name, items):
    """Stalactites on a broken ceiling root (goes 4 studs up into the rock)."""
    R = Rock(seed, 0.4, 0.3); r = R.r
    for i, (x, y, h, r0, lx, ly, n) in enumerate(items):  # a wedge of ceiling rock over every spike
        k = r0 * r.uniform(1.3, 1.6); q = R.outline(k, k * r.uniform(0.75, 1.15), 5, 0.18)
        z = -min(3.2, h * r.uniform(0.1, 0.34)); t = (0.16, 0.08)
        R.block([Vector((x + a * 1.35, y + b * 1.35, 4)) for a, b in q] +
                [Vector((x + a * 1.12, y + b * 1.12, 0.6)) for a, b in q] +
                [Vector((x + a * 0.74, y + b * 0.74, z + a * t[0] + b * t[1])) for a, b in q], bevel=0.5, pad=0)
    q = R.outline(7.6, 7.6, 9, 0.08)
    R.block([Vector((a, b, 4)) for a, b in q] + [Vector((a * 0.8, b * 0.8, 0.6 + a * 0.05)) for a, b in q], 'ciemna', 0, 0)
    for x, y, h, r0, lx, ly, n in items:
        R.spike((x, y), h, r0 * 1.15, 6 if r0 > 1.6 else 5, (lx, ly), n, base=-0.5, down=True, pad=0)
    R.finish(name, (18, 18, 14), z_above=False)


def hang_01():
    hang(3, 'cave_rock_hang_01', [(-0.8, 0.4, 14, 2.8, 0.5, 0.2, 4), (3.8, -1.6, 9.5, 2.2, 0.4, -0.3, 3), (-4.6, -1.6, 7.5, 1.9, -0.5, -0.3, 3),
                                  (1.6, 4.4, 6.5, 1.7, 0.2, 0.4, 2), (-3.2, 4.0, 4.6, 1.4, -0.3, 0.3, 2), (0.8, -4.8, 5.2, 1.4, 0.2, -0.3, 2),
                                  (6.4, 1.8, 4.2, 1.6, 0.3, 0.1, 1),
                                  (-6.4, 1.6, 3.4, 1.7, -0.2, 0.1, 1), (4.8, 4.8, 2.6, 1.6, 0.1, 0.1, 1)])


def hang_02():
    hang(14, 'cave_rock_hang_02', [(2.6, -0.4, 14, 2.6, -0.4, 0.2, 4), (-2.6, 1.2, 11.5, 2.5, 0.3, -0.2, 3), (-0.2, -4.0, 7, 1.7, 0.1, -0.3, 2),
                                   (5.8, 2.8, 6, 1.6, 0.3, 0.2, 2), (-6.0, -1.8, 5.4, 1.5, -0.3, 0, 2), (1.0, 5.2, 4.4, 1.6, 0, 0.3, 1),
                                   (3.8, -4.6, 3.6, 1.7, 0.1, -0.2, 1), (-4.4, 4.8, 3.0, 1.7, -0.2, 0.1, 1)])


def boulders(seed, name, items):
    """Angular boulders: each one a tilted block with planes knocked off; the big ones split along the bedding."""
    R = Rock(seed, 0.42, 0.35, min_pad=5); r = R.r
    for x, y, k, h, a, b, n in items:
        R.pile(lambda z, x=x, y=y: (x + z * a * 0.2, y + z * 0.08), lambda z, k=k, h=h: k * (1.05 - 0.28 * max(z, 0) / h), -2.2, h, n,
               (a, b), sides=6, crown=0.55, jut=0.25, plates=0.0, squash=0.86, jag=0.16)
        if n > 1:
            R.core(R.outline(k, k * .86, 6, 0.05), -2, h * 0.7, (x, y), 0.6, 0.8)
    R.finish(name, (14, 10, 7))


def boulders_01():
    boulders(21, 'cave_rock_boulders_01', [(-1.8, 0.8, 4.2, 7.0, 0.22, -0.1, 2), (3.4, 0.6, 3.1, 4.8, -0.25, 0.05, 1), (1.2, -2.8, 2.0, 2.6, 0.2, 0.1, 1),
                                           (-5.0, -1.8, 1.7, 2.0, -0.2, 0.1, 1), (5.6, -2.2, 1.1, 1.0, 0.1, 0.1, 1)])


def boulders_02():
    boulders(37, 'cave_rock_boulders_02', [(2.2, 1.0, 3.9, 7.0, -0.3, -0.05, 2), (-3.0, 0.8, 3.5, 5.2, 0.26, -0.06, 2), (-0.4, -2.8, 2.3, 3.0, -0.1, 0.15, 1),
                                           (5.0, -2.2, 1.6, 1.9, 0.2, 0.1, 1), (-4.8, -2.8, 1.2, 1.1, 0.1, 0.1, 1)])


def ledge_01():
    """Rock shelf along a wall: a strong overhanging plate on stepped, shorter layers."""
    R = Rock(52, 0.55, 0.5); r = R.r
    for x0, x1, z0, z1, d, sp in ((-10.5, 0.5, -3, 3.6, 3.0, 1), (0.9, 10.6, -3, 4.4, 2.7, 1), (-9.6, -2.2, 3.9, 7.0, 2.4, 0), (-1.8, 9.8, 4.7, 7.0, 2.3, 1)):
        q = [(x0, 4), (x0 - .4, -d + 1.4), (x0 + 1.6, -d), ((x0 + x1) / 2, -d - r.uniform(.1, .6)), (x1 - 1.4, -d + .1), (x1 + .2, -d + 1.5), (x1, 4)]
        R.slab(q, z0, z1, top=0.96, tilt=(0.02, 0), split=sp, slip=0.2, step=0.3, turn=r.uniform(-.2, .2), pad=0.3)
    for x0, x1, z0, z1, d in ((-12, -3.4, 7.2, 9.6, 3.9), (-3.1, 5.2, 7.5, 10, 4.4), (5.5, 12, 7.1, 9.3, 3.6)):
        q = [(x0, 4), (x0, -d + 1.5), (x0 + 1.5, -d + .2), ((x0 + x1) / 2, -d - .3), (x1 - 1.3, -d + .1), (x1, -d + 1.4), (x1, 4)]
        R.slab(q, z0, z1, top=0.98, tilt=(0.0, 0), chips=1)
    R.core([(-10, 4), (-10, -1.4), (10, -1.4), (10, 4)], -3, 8.6, k=1.0, top=1)
    R.finish('cave_rock_ledge_01', (24, 8, 10), back=3.7)


def rubble_01():
    """Flat scree: overlapping plates and chips, never over 0.45."""
    R = Rock(77, 0.1, 0.0); r = R.r
    spots = []
    for i in range(400):
        a = r.uniform(0, math.tau); d = r.random() ** 0.6
        x, y = math.cos(a) * d * 7.0, math.sin(a) * d * 5.1
        s = (r.uniform(1.0, 1.9) if len(spots) < 14 else r.uniform(0.35, 0.8)) * (1.1 - 0.35 * d)
        if len(spots) >= 44 or any(math.hypot(x - q[0], y - q[1]) < (s + q[2]) * 0.86 for q in spots):
            continue
        spots.append((x, y, s))
        R.slab(R.outline(s, s * r.uniform(0.6, 0.9), 6 if s > 1 else 5, 0.2), -0.5, r.uniform(0.2, 0.4) if s > 0.9 else r.uniform(0.1, 0.25), (x, y),
               0.84, (r.uniform(-.07, .07), r.uniform(-.07, .07)), chips=0, bevel=0.12 if s > 1.25 else 0,
               part='ciemna' if s < 0.9 and i % 3 == 0 else 'skala')
    R.finish('cave_rock_rubble_01', (16, 12, 0.45))


ROCKS = dict(column_01=column_01, column_02=column_02, buttress_01=buttress_01, buttress_02=buttress_02, arch_01=arch_01,
             spikes_01=spikes_01, spikes_02=spikes_02, hang_01=hang_01, hang_02=hang_02, boulders_01=boulders_01,
             boulders_02=boulders_02, ledge_01=ledge_01, rubble_01=rubble_01)

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for n, fn in ROCKS.items():
        if ONLY and n not in ONLY:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        fn()
        obs = [o for o in bpy.data.objects if o.type == 'MESH']
        P = [v.co for o in obs for v in o.data.vertices]
        tr = {o.name.split('__')[0].split('_')[-1]: len(o.data.polygons) for o in obs}
        lo = [round(min(p[i] for p in P), 2) for i in range(3)]; hi = [round(max(p[i] for p in P), 2) for i in range(3)]
        note = ''
        if n == 'arch_01':
            hit = [v for v in P if abs(v.x) < 10 and v.z < 17]
            note = f'  opening: {len(hit)} vertices inside, min |x| below 17 = {min(abs(v.x) for v in P if v.z < 17):.2f}'
        print(f'{n:13s} {sum(tr.values()):5d} tris {tr}  {lo} .. {hi}{note}')
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, f'cave_rock_{n}.glb'), export_format='GLB', export_yup=True,
                                  export_normals=True, export_texcoords=False, export_apply=True)
