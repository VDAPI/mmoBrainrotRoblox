"""Bodies modelled as one distance field (numpy) and turned into one light mesh: everything put into a Field melts together, so
icicles grow out of flowstone and snow lies on the ice without seams. Units = studs, Z up. Used by build.py."""
import math, random
import numpy as np
import bpy, bmesh
from mathutils import Vector


class Field:
    def __init__(s, lo, hi, h, seed=1):
        s.h = h; s.lo = np.array(lo, float); s.n = tuple(int(math.ceil((b - a) / h)) + 1 for a, b in zip(lo, hi))
        s.ax = [s.lo[i] + np.arange(s.n[i]) * h for i in range(3)]; s.D = np.full(s.n, 60., np.float32); s.I = np.zeros(s.n, np.int8); s.names = []; s.hang = []
        r = random.Random(seed); s.w = [([r.gauss(0, 1) for _ in range(3)], r.uniform(0, 6)) for _ in range(14)]

    def noise(s, x, y, z, size):
        """about -1..1, lumps of the given size"""
        o = 0
        for k, (w, p) in enumerate(s.w):
            q = (1, 1.9)[k % 2]; o = o + np.sin((w[0] * x + w[1] * y + w[2] * z) * q * 2.6 / size + p) / (2.6 * q)
        return o * .55

    def mid(s, m):
        if m not in s.names:
            s.names.append(m)
        return s.names.index(m)

    def _at(s, lo, hi):
        sl = tuple(slice(max(0, int((lo[i] - s.lo[i]) / s.h)), max(0, min(s.n[i], int((hi[i] - s.lo[i]) / s.h) + 2))) for i in range(3))
        return sl, np.meshgrid(*[s.ax[i][sl[i]] for i in range(3)], indexing='ij')

    def put(s, fn, lo, hi, m, k=.8, warp=0, size=6, cut=False):
        p = k * 1.5 + s.h * 3 + abs(warp); sl, (x, y, z) = s._at([v - p for v in lo], [v + p for v in hi])
        if not x.size:
            return
        d = fn(x, y, z)
        if warp:
            d = d + warp * s.noise(x, y, z, size)
        o = s.D[sl]; i = s.mid(m) if m else -1
        if cut:
            t = np.clip(.5 + .5 * (o + d) / k, 0, 1); s.D[sl] = -d + (o + d) * t + k * t * (1 - t)
            if m:
                s.I[sl] = np.where(-d > o - k * .25, i, s.I[sl])
        else:
            t = np.clip(.5 + .5 * (o - d) / k, 0, 1); s.D[sl] = o * (1 - t) + d * t - k * t * (1 - t); s.I[sl] = np.where(d < o, i, s.I[sl])

    def tube(s, m, P, R, k=.8, flat=1.0, **a):
        """round cones along P; flat < 1: thinner across Y"""
        P = [tuple(p) for p in P]; R = R if isinstance(R, (list, tuple)) else [R] * len(P); g = max(R)

        def fn(x, y, z):
            d = None
            for (p, q, r0, r1) in zip(P, P[1:], R, R[1:]):
                v = [q[i] - p[i] for i in range(3)]; v[1] /= flat; L = sum(c * c for c in v) + 1e-6; e = (x - p[0], (y - p[1]) / flat, z - p[2])
                t = np.clip((e[0] * v[0] + e[1] * v[1] + e[2] * v[2]) / L, 0, 1); c = np.sqrt((e[0] - v[0] * t) ** 2 + (e[1] - v[1] * t) ** 2 + (e[2] - v[2] * t) ** 2) - (r0 + (r1 - r0) * t); d = c if d is None else np.minimum(d, c)
            return d
        s.put(fn, [min(p[i] for p in P) - g for i in range(3)], [max(p[i] for p in P) + g for i in range(3)], m, k, **a)

    def ball(s, m, c, r, k=.8, rz=0, **a):
        r = r if isinstance(r, (tuple, list)) else (r,) * 3; cs, sn = math.cos(math.radians(rz)), math.sin(math.radians(rz)); g = max(r[0], r[1]) if rz else 0

        def fn(x, y, z):
            x, y, z = x - c[0], y - c[1], z - c[2]; x, y = x * cs + y * sn, y * cs - x * sn
            a0 = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2); a1 = np.sqrt((x / r[0] ** 2) ** 2 + (y / r[1] ** 2) ** 2 + (z / r[2] ** 2) ** 2) + 1e-6
            return np.where(a0 < 1e-3, -min(r), a0 * (a0 - 1) / a1)
        s.put(fn, [c[0] - (g or r[0]), c[1] - (g or r[1]), c[2] - r[2]], [c[0] + (g or r[0]), c[1] + (g or r[1]), c[2] + r[2]], m, k, **a)

    def hull(s, m, pts, k=.5, soft=.25, **a):
        """a broken block: the convex hull of the points with worn edges"""
        b = bmesh.new(); [b.verts.new(p) for p in pts]; bmesh.ops.convex_hull(b, input=b.verts); b.normal_update()
        N = {tuple(round(v, 2) for v in (*f.normal, f.normal.dot(f.verts[0].co))) for f in b.faces}; b.free()

        def fn(x, y, z):
            D = [n[0] * x + n[1] * y + n[2] * z - n[3] for n in N]; g = np.maximum.reduce(D); t = 0
            for d in D:
                t = t + np.exp(np.maximum((d - g) / soft, -20))
            return g + soft * np.log(t)
        s.put(fn, [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)], m, k, **a)

    def icicle(s, m, p, L, r, bend=(0, 0), k=.7):
        """from p (inside what holds it) L down, swollen, sharp"""
        T = ((-.12, 1.25), (.1, 1.0), (.3, .72), (.55, .5), (.8, .28), (1, .05)); s.tube(m, [(p[0] + bend[0] * t * t, p[1] + bend[1] * t * t, p[2] - t * L) for t, _ in T], [r * f for _, f in T], k)

    def snow(s, c, r, t=.8, m='snow'):
        """a layer t thick on what is under the ellipsoid (c, r): it follows the body, its rim thins out"""
        i = s.mid(m); n = max(1, int(round(t / s.h))); sl, (x, y, z) = s._at([c[a] - r[a] for a in range(3)], [c[a] + r[a] for a in range(3)])
        if not x.size:
            return
        up = np.roll(s.D, n, 2)[sl]; e = (np.sqrt(((x - c[0]) / r[0]) ** 2 + ((y - c[1]) / r[1]) ** 2 + ((z - c[2]) / r[2]) ** 2) - 1 + .25 * s.noise(x, y, z, 3)) * min(r); d = np.maximum(up, e); o = s.D[sl]
        s.D[sl] = np.minimum(o, d); s.I[sl] = np.where(d < o - .01, i, s.I[sl])

    def flute(s, amp, size):
        """long upright ribs, as water froze while it ran"""
        x, y, z = np.meshgrid(*s.ax, indexing='ij'); s.D += (amp * s.noise(x, y * .4, z * .14, size)).astype(np.float32)

    def val(s, P):
        q = (np.asarray(P) - s.lo) / s.h; q = np.clip(q, 0, np.array(s.n) - 1.001); i = q.astype(int); f = q - i; o = 0
        for c in range(8):
            b = [(c >> a) & 1 for a in range(3)]; w = np.prod([f[:, a] if b[a] else 1 - f[:, a] for a in range(3)], axis=0); o = o + w * s.D[i[:, 0] + b[0], i[:, 1] + b[1], i[:, 2] + b[2]]
        return o

    def net(s):
        """surface nets -> vertices, quads"""
        D = np.pad(s.D, 1, constant_values=9.); S = D < 0; n = [d - 1 for d in D.shape]; acc = np.zeros((*n, 3), np.float32); cnt = np.zeros(n, np.int16)
        for a in range(3):
            sl0 = [slice(None)] * 3; sl1 = [slice(None)] * 3; sl0[a] = slice(0, -1); sl1[a] = slice(1, None); d0, d1 = D[tuple(sl0)], D[tuple(sl1)]; X = (d0 < 0) != (d1 < 0); t = np.where(X, d0 / np.where(d0 == d1, 1, d0 - d1), 0)
            b, c = [q for q in range(3) if q != a]
            for ob in (0, 1):
                for oc in (0, 1):
                    q = [slice(None)] * 3; q[b] = slice(ob, ob + n[b]); q[c] = slice(oc, oc + n[c]); x = X[tuple(q)]; cnt += x; v = t[tuple(q)]
                    acc[..., a] += np.where(x, v, 0); acc[..., b] += np.where(x, ob, 0); acc[..., c] += np.where(x, oc, 0)
        use = cnt > 0; idx = np.full(n, -1, np.int64); idx[use] = np.arange(use.sum()); g = np.argwhere(use); V = (g + acc[use] / cnt[use][:, None] - 1) * s.h + s.lo; Q = []
        for a in range(3):
            b, c = (a + 1) % 3, (a + 2) % 3; sl0 = [slice(1, -1)] * 3; sl1 = [slice(1, -1)] * 3; sl0[a] = slice(0, -1); sl1[a] = slice(1, None); s0, s1 = S[tuple(sl0)], S[tuple(sl1)]
            for flip, X in ((False, s0 & ~s1), (True, ~s0 & s1)):
                e = np.argwhere(X); e[:, b] += 1; e[:, c] += 1; f = []
                for ob, oc in ((1, 1), (0, 1), (0, 0), (1, 0)):
                    q = e.copy(); q[:, b] -= ob; q[:, c] -= oc; f.append(idx[q[:, 0], q[:, 1], q[:, 2]])
                f = np.stack(f, 1); Q.append(f[:, ::-1] if flip else f)
        return V, np.concatenate(Q)

    def mesh(s, tris, keep=None, tone=None, flat=False, calm=1):
        """-> {material: (verts, faces, normals)}: about `tris` triangles; keep(points, normals) -> which faces stay (what the rock hides goes
        away); tone(name, points, normals, open, thick, near) -> material names; open: 1 = free space over the face, 0 = a crevice; thick: 0 = a rib; near(v, k) evens v out over neighbours"""
        V, Q = s.net()
        if keep is not None:
            c = V[Q].mean(1); e = np.cross(V[Q[:, 1]] - V[Q[:, 0]], V[Q[:, 2]] - V[Q[:, 0]]); e /= np.linalg.norm(e, axis=1)[:, None] + 1e-9; Q = Q[keep(c, e)]
            u, inv = np.unique(Q, return_inverse=True); V = V[u]; Q = inv.reshape(Q.shape)
        me = bpy.data.meshes.new('f'); me.from_pydata(V.tolist(), [], Q.tolist()); o = bpy.data.objects.new('f', me); bpy.context.scene.collection.objects.link(o)
        b = bmesh.new(); b.from_mesh(me); isl = []; seen = set()  # crumbs go away
        for f in b.faces:
            if f.index in seen:
                continue
            st = [f]; seen.add(f.index); g = []
            while st:
                q = st.pop(); g.append(q)
                for ed in q.edges:
                    for w in ed.link_faces:
                        if w.index not in seen:
                            seen.add(w.index); st.append(w)
            isl.append(g)
        for g in isl:
            if len(g) < 30:
                bmesh.ops.delete(b, geom=g, context='FACES')
        b.to_mesh(me); b.free(); m = o.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = 2; m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, tris / max(1, 2 * len(me.polygons))); m.use_collapse_triangulate = True
        bpy.context.view_layer.update(); r = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); r.calc_loop_triangles()
        V = np.array([v.co for v in r.vertices]); F = np.array([p.vertices[:] for p in r.loop_triangles]); nb = {}
        N = np.zeros_like(V); e = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); [np.add.at(N, F[:, i], e) for i in range(3)]; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
        fn = e / (np.linalg.norm(e, axis=1)[:, None] + 1e-9); c = V[F].mean(1); q = np.clip(np.rint((c - fn * s.h * .7 - s.lo) / s.h).astype(int), 0, np.array(s.n) - 1); T = np.array(s.names)[s.I[q[:, 0], q[:, 1], q[:, 2]]].astype(object)
        R = 1.6; op = np.clip(s.val(c + fn * R) / R, 0, 1.2); th = np.clip(-s.val(c - fn * R) / R, 0, 1.2)
        for i, f in enumerate(F):
            for a in range(3):
                nb.setdefault(tuple(sorted((f[a], f[(a + 1) % 3]))), []).append(i)
        A = [[] for _ in F]; [(A[l[0]].append(l[1]), A[l[1]].append(l[0])) for l in nb.values() if len(l) == 2]
        def near(v, k):
            for _ in range(k):
                v = np.array([(2 * v[i] + sum(v[j] for j in l)) / (2 + len(l)) for i, l in enumerate(A)])
            return v
        if tone:
            T = np.array(tone(T, c, fn, op, th, near), object)
        for _ in range(calm):  # no single specks of colour
            T2 = T.copy()
            for i, l in enumerate(A):
                g = [T[j] for j in l]
                if g and T[i] not in g:
                    T2[i] = max(set(g), key=g.count)
            T = T2
        bpy.data.objects.remove(o); out = {}
        for t in dict.fromkeys(T):
            f = F[T == t]; u, inv = np.unique(f, return_inverse=True); out[t] = (V[u].tolist(), inv.reshape(f.shape).tolist(), None if flat else N[u].tolist())
        return out
