"""Triangles nobody can see, taken out of a world model before its export (wiszacy-most/build.py's cull, shared):

    from zbedne import cull
    cull(bmeshes, ground)      # ground(x, y): the game's ground there (or None); returns how many triangles went

A face goes when it lies wholly inside another closed piece or wholly `deep` under the ground. What is left keeps its
winding; run strony/strony.py on the GLB as always."""
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def _shells(b):
    seen = set()
    b.faces.index_update()
    for f0 in b.faces:
        if f0.index in seen:
            continue
        st, fs = [f0], []
        seen.add(f0.index)
        while st:
            f = st.pop()
            fs.append(f)
            for e in f.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index)
                        st.append(h)
        yield fs


def cull(meshes, ground=None, deep=1.2):
    shells = []
    for b in meshes:
        for fs in _shells(b):
            vs = {v for f in fs for v in f.verts}
            closed = all(len(e.link_faces) == 2 for f in fs for e in f.edges)
            lo = [min(v.co[i] for v in vs) for i in range(3)]
            hi = [max(v.co[i] for v in vs) for i in range(3)]
            shells.append([b, fs, closed, lo, hi, None])
    solid = [s for s in shells if s[2]]
    ray = Vector((.0137, .0211, 1)).normalized()

    def within(s, p):
        if s[5] is None:
            pts, pl = [], []
            for f in s[1]:
                pl.append(list(range(len(pts), len(pts) + len(f.verts))))
                pts += [v.co.copy() for v in f.verts]
            s[5] = BVHTree.FromPolygons(pts, pl)
        n, q = 0, p.copy()
        while n < 60:
            h = s[5].ray_cast(q, ray)[0]
            if h is None:
                return n % 2 == 1
            n += 1
            q = h + ray * 1e-3
        return False
    dead = []
    for s in shells:
        near = [t for t in solid if t is not s and all(t[3][i] < s[4][i] and t[4][i] > s[3][i] for i in range(3))]
        for f in s[1]:
            c = f.calc_center_median()
            pts = [c] + [v.co.lerp(c, .02) for v in f.verts] + [(a.co + b.co) / 2 for a, b in zip(f.verts, list(f.verts)[1:] + [f.verts[0]])]
            if ground and all(p.z < ground(p.x, p.y) - deep for p in pts):
                dead.append((s[0], f))
                continue
            cand = [t for t in near if all(t[3][i] < c[i] < t[4][i] for i in range(3))]
            if any(all(within(t, p) for p in pts) for t in cand):
                dead.append((s[0], f))
    n = sum(len(f.verts) - 2 for _, f in dead)
    by = {}
    for b, f in dead:
        by.setdefault(id(b), (b, []))[1].append(f)
    for b, fs in by.values():
        bmesh.ops.delete(b, geom=fs, context='FACES')
    return n
