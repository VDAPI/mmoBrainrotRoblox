"""The arena's champions (art/zespol/pvp/arena/heroes.py) from the same poses with few, larger faces: heroes' own figures
run over coarse versions of its building blocks. A figure is 4 studs high in its niche, so what is under about 0.05 stud
(laces, strings, rivets, inner walls of plates) is left out."""
import math

import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


def patch(h):
    """Replaces the building blocks in the module `h` (heroes)."""
    V = h.V

    def quads(b, rows, closed, flip=False):
        for a_, b_ in zip(rows, rows[1:]):
            n = len(a_)
            for i in range(n if closed else n - 1):
                j = (i + 1) % n
                q = (a_[i], a_[j], b_[j], b_[i])
                b.faces.new(q[::-1] if flip else q)

    def tube(b, ctrl, radii, seg=12, per=5, ell=None, caps=(True, True), twist=0.0, flat_up=None):
        ctrl, radii = [V(c) for c in ctrl], list(radii)
        ell = list(ell) if ell else [(1.0, 1.0)] * len(ctrl)
        size = max(r * max(e) for r, e in zip(radii, ell))
        length = sum((q - p).length for p, q in zip(ctrl, ctrl[1:]))
        if size < 0.0065 or (length < 0.045 and size < 0.145) or (size < 0.02 and length < 0.25):
            return
        if len(ctrl) > 6:  # a rim, a hem, a bow: every few points
            most = 8 if len(ctrl) > 25 else 7 if len(ctrl) == 15 else 5
            pick = sorted({round(i * (len(ctrl) - 1) / (most - 1)) for i in range(most)})
            ctrl, radii, ell = ([x[i] for i in pick] for x in (ctrl, radii, ell))
        if len(ctrl) == 5 and size < 0.08:
            ctrl, radii, ell = ctrl[::2], radii[::2], ell[::2]
        n = 3 if size < 0.035 else 4 if size < 0.07 else 5 if size < 0.12 else 6
        if size < 0.035:
            radii = [r * (0.8 if len(radii) > 8 else 1.25) for r in radii]
        fr = h._frames(ctrl)
        if flat_up is not None:
            up = V(flat_up)
            fr = [(t, (up - t * up.dot(t)).normalized(), t.cross((up - t * up.dot(t)).normalized()))
                  if (up - t * up.dot(t)).length > 1e-6 else (t, u, w) for t, u, w in fr]
        rows = []
        for c, r, (sx, sy), (t, u, w) in zip(ctrl, radii, ell, fr):
            rows.append([b.verts.new(c + u * (math.cos(a) * r * sx) + w * (math.sin(a) * r * sy))
                         for a in (2 * math.pi * (i + 0.5) / n for i in range(n))])
        quads(b, rows, True)
        if caps[0]:
            b.faces.new(rows[0][::-1])
        if caps[1]:
            b.faces.new(rows[-1])
        return rows

    def sheet(b, P, nu, nv, th, both=True):
        nu, nv = (8, 2) if nu >= 14 and nv >= 14 else (6, 2) if nu >= 12 and nv >= 12 else (3, 2) if nv >= 12 else (2, 2) if nv > 3 else (2, 1)
        if th > 0.025:
            nu, nv = 4, 3  # the shield
        front = [[b.verts.new(P(i / nu, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
        quads(b, front, False)
        if both:  # its back
            quads(b, [[b.verts.new(v.co) for v in row] for row in front], False, flip=True)

    def ellip_shell(b, c, rx, ry, rz, th, u0, u1, v0, v1, M=None, nu=10, nv=6, bulge=None):
        if nv <= 3 and rx < 0.2 or nu == 8:
            return  # the lames under a pauldron, rims, a slit's inside
        M = M or Matrix.Identity(4)
        nu = 7 if nu > 25 else 6 if u1 - u0 > 200 else 3
        nv = 2 if v1 - v0 < 100 else 3
        rows = []
        for j in range(nv + 1):
            row = []
            for i in range(nu + 1):
                u, v = i / nu, j / nv
                az, el = math.radians(u0 + (u1 - u0) * u), math.radians(v0 + (v1 - v0) * v)
                p = Vector((math.sin(az) * math.cos(el) * rx, -math.cos(az) * math.cos(el) * ry, math.sin(el) * rz))
                row.append(b.verts.new(M @ (V(c) + (bulge(p, u, v) if bulge else p))))
            rows.append(row)
        quads(b, rows, False, flip=M.determinant() < 0)

    def box(b, c, size, M=None, bevel=0.0, seg=2):
        if max(size) < 0.12 or min(size) < 0.013:
            return []
        M = M or Matrix.Identity(4)
        return bmesh.ops.create_cube(b, size=1.0, matrix=M @ Matrix.Translation(V(c))
                                     @ Matrix.Diagonal((*size, 1.0)))['verts']

    def cyl(b, c, r1, r2, d, M=None, seg=16):
        return []

    def sphere(b, c, r, sc=(1, 1, 1), M=None, u=16, v=10):
        if r < 0.05:
            return []
        M = M or Matrix.Identity(4)
        return bmesh.ops.create_uvsphere(b, u_segments=6 if r > 0.09 else 5, v_segments=4 if r > 0.09 else 3, radius=r,
                                         matrix=M @ Matrix.Translation(V(c)) @ Matrix.Diagonal((*sc, 1.0)))['verts']

    def torus(b, c, axis, R_, r, seg=32, sseg=8):
        if r < 0.0075 or R_ < 0.12:
            return
        axis = V(axis).normalized()
        e1 = axis.cross(Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))).normalized()
        e2 = axis.cross(e1)
        for sgn in (1, -1):  # a flat band, seen from both sides
            rows = [[b.verts.new(V(c) + (e1 * math.cos(a) + e2 * math.sin(a)) * (R_ + d))
                     for a in (2 * math.pi * i / 10 for i in range(10))] for d in (0.025, -0.025)]
            quads(b, rows, True, flip=sgn < 0)

    def prism(b, pts, depth, M):
        return

    def star(b, c, fwd, r, inner, rays, both):
        """A sun: a raised middle, `rays` long points."""
        M = Matrix.Translation(V(c)) @ h.basis(fwd, V(0, 0, 1))
        ring = [b.verts.new(M @ Vector((math.cos(a) * q, 0, math.sin(a) * q)))
                for a, q in ((math.pi * i / rays, r if i % 2 == 0 else inner) for i in range(2 * rays))]
        for y in (-0.05 * r / 0.15, 0.05 * r / 0.15) if both else (-0.03,):
            mid = b.verts.new(M @ Vector((0, y, 0)))
            for i in range(2 * rays):
                q = (ring[i], ring[(i + 1) % (2 * rays)], mid)
                b.faces.new(q if y < 0 else q[::-1])

    def sun_emblem(b, c, r, fwd, rays=12, depth=0.02):
        star(b, V(c) + V(fwd).normalized() * 0.012, fwd, r * 0.8, r * 0.42, 7 if r > 0.1 else 5, False)

    def sun_relic(k, hand, up=V(0, 0.0, 1), fwd=V(0, -1, 0)):
        hand, up = V(hand), V(up).normalized()
        c = hand + up * 0.45
        tube(k.bm('body'), [hand - up * 0.1, c], [0.021, 0.021])
        star(k.bm('gilt'), c, fwd, 0.21, 0.1, 9, True)

    def mace(k, hand, d, length=0.62):
        hand, d = V(hand), V(d).normalized()
        tube(k.bm('body'), [hand - d * 0.12, hand + d * length], [0.019, 0.022])
        g = k.bm('gilt')
        head = hand + d * (length + 0.06)
        tube(g, [head - d * 0.09, head, head + d * 0.09], [0.045, 0.092, 0.03])

    def sword(k, hand, direction, length=1.05, side=V(1, 0, 0)):
        b, g = k.bm('body'), k.bm('gilt')
        d, hand = V(direction).normalized(), V(hand)
        sd = (V(side) - d * V(side).dot(d)).normalized()
        nrm = d.cross(sd)
        guard = hand + d * 0.06
        tube(b, [hand - d * 0.13, guard], [0.024, 0.02])
        tube(g, [guard - sd * 0.18, guard + sd * 0.18], [0.021, 0.021])
        rows = []
        for t in (0.0, 0.72):
            p, w, th = guard + d * (0.03 + t * length), 0.054 * (1 - 0.35 * t), 0.014 * (1 - 0.5 * t)
            rows.append([b.verts.new(p + q) for q in (sd * w, nrm * th, -sd * w, -nrm * th)])
        quads(b, rows, True)
        tip = b.verts.new(guard + d * (0.08 + length))
        for j in range(4):
            b.faces.new((rows[1][j], rows[1][(j + 1) % 4], tip))

    def robe_skirt(k, top_c, ground_z, r_top, r_bot, folds=8, sway=(0.0, 0.0), stride=0.0, mat='body', seg=28,
                   ell=0.8, front_split=0.0, hem_gilt=True):
        b, g = k.bm(mat), k.bm('gilt')
        top_c = V(top_c)

        def row(v, out=0.0):
            z = top_c.z + (ground_z - top_c.z) * v
            r = r_top + (r_bot - r_top) * v ** 0.75 + out
            co = []
            for i in range(12):
                a = 2 * math.pi * (i + 0.5) / 12
                f = 1.0 + (0.02 + 0.09 * v) * (1 if i % 2 else -1)
                y = top_c.y + math.sin(a) * r * f * ell + sway[1] * v * v
                if math.sin(a) < 0:
                    y -= stride * v * math.sin(a) ** 2
                co.append(V(top_c.x + math.cos(a) * r * f + sway[0] * v * v, y, z))
            return co
        quads(b, [[b.verts.new(p) for p in row(v)] for v in (0.0, 0.45, 0.94)], True, flip=True)
        quads(g, [[g.verts.new(p) for p in row(v, 0.008)] for v in (0.94, 1.0)], True, flip=True)

    def quiver(k, c, axis, n_arrows=7):
        b = k.bm('body')
        c, axis = V(c), V(axis).normalized()
        tube(b, [c - axis * 0.3, c + axis * 0.26], [0.062, 0.072])
        tube(b, [c + axis * 0.2, c + axis * 0.42], [0.03, 0.05])  # the bundle of fletchings

    def arrow(k, nock, head_dir, length=0.82):
        nock, d = V(nock), V(head_dir).normalized()
        tube(k.bm('body'), [nock, nock + d * length], [0.0095, 0.0095])
        tube(k.bm('gilt'), [nock + d * length, nock + d * (length + 0.1)], [0.0, 0.0])
        g = k.bm('gilt')
        t = d.cross(Vector((0, 0, 1))).normalized()
        w = t.cross(d)
        base, tip = nock + d * (length - 0.02), g.verts.new(nock + d * (length + 0.11))
        ring = [g.verts.new(base + (t * math.cos(a) + w * math.sin(a)) * 0.028) for a in (0, 2.094, 4.189)]
        ring = ring if (ring[1].co - ring[0].co).cross(ring[2].co - ring[0].co).dot(d) > 0 else ring[::-1]
        for i in range(3):
            g.faces.new((ring[i], ring[(i + 1) % 3], tip))

    for name, fn in list(locals().items()):
        if callable(fn) and hasattr(h, name) and name not in ('h', 'V'):
            setattr(h, name, fn)


def cull(parts):
    """Leaves what is seen from in front and from the sides: the figure stands 0.5 stud (1.05 here) before the face of
    its buttress, so its back and what lies in the stone go too."""
    WALL = 1.05
    verts, faces = [], []
    for b in parts.values():
        base = len(verts)
        b.verts.index_update()
        verts += [v.co.copy() for v in b.verts]
        faces += [[base + v.index for v in f.verts] for f in b.faces]
    tree = BVHTree.FromPolygons(verts, faces)
    eyes = [Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)) * d,
                    WALL - math.cos(math.radians(az)) * math.cos(math.radians(el)) * d,
                    5.0 + math.sin(math.radians(el)) * d))
            for az in range(-84, 85, 12) for el in (-14, 2, 18, 40) for d in (16.0, 70.0)]
    for b in parts.values():
        gone = []
        for f in b.faces:
            n, seen = f.normal, 0
            co = [v.co for v in f.verts]
            mid = f.calc_center_median()
            for p in [mid] + [mid.lerp(c, q) for c in co for q in (0.45, 0.85)]:
                if p.y > WALL and abs(p.x) < 2.5:
                    continue
                for e in eyes:
                    w = e - p
                    d = w.length
                    if w.dot(n) > 0.03 * d and tree.ray_cast(p + n * 0.004, w / d, d)[0] is None:
                        seen += 1
                        if seen > 7:
                            break
                if seen > 7:
                    break
            if seen <= 7:
                gone.append(f)
        bmesh.ops.delete(b, geom=gone, context='FACES')


def build(h, cls, height):
    """{ 'bronze': bmesh, 'gilt': bmesh } of the figure, `height` studs to its crown (heroes' H0)."""
    patch(h)
    k = h.Kit('bronze')
    h.CLASSES[cls](k)
    for b in k.b.values():
        b.transform(Matrix.Scale(height / h.H0, 4))
        bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-4)
        bmesh.ops.triangulate(b, faces=b.faces)
        b.normal_update()
    cull(k.b)
    return k.b
