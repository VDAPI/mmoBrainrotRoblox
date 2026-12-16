"""Geometry kit (copied for "Mag Szronu" from kaplan_switu_geo.py, origin the "Astrolog Zmierzchu" outfit): pieces as grids of rings, their UVs, weights.

A Piece is a grid of points (rows ascending, each row a ring or an arc of the same point count) or a free solid
(points + faces, box-projected UVs). Every piece gets its own rectangle in the outfit's one 1024 atlas; grids map
their rows at true length (a trapezoid in the rectangle), so stars and bands keep their size on a flaring skirt.
`double` adds the lining: the grid pushed in along its normals with reversed faces (own rectangle) and rim quads
along the open edges (they take the outer edge's texels: the trim band).

Blender axes like lclib: +Z up, the figure faces -Y, its left is +X; 1 unit = 1 stud.
"""

import math

import bpy  # noqa: F401,I001 (first: bpy as a module brings bmesh and mathutils)
import bmesh
from mathutils import Matrix, Vector

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def ss(e0, e1, x):
    if e0 == e1:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def interp(x, xs, ys):
    """Piecewise linear (xs ascending)."""
    if x <= xs[0]:
        return ys[0]
    for i in range(1, len(xs)):
        if x <= xs[i]:
            t = (x - xs[i - 1]) / (xs[i] - xs[i - 1])
            return ys[i - 1] + (ys[i] - ys[i - 1]) * t
    return ys[-1]


def se(t, a, b, n):
    """Superellipse point (parameter t radians)."""
    ct, st = math.cos(t), math.sin(t)
    return (math.copysign(abs(ct) ** (2.0 / n), ct) * a, math.copysign(abs(st) ** (2.0 / n), st) * b)


def ring(c, a, b, n, count, t0=None, t1=None, u=X, v=Y):
    """Superellipse ring centred at c in the (u, v) plane. Closed (t0 None): `count` points from the back (+v)
    counter-clockwise. Open: `count` points from t0 to t1 (degrees, inclusive), counter-clockwise."""
    pts = []
    for i in range(count):
        if t0 is None:
            t = math.radians(90.0 + 360.0 * i / count)
        else:
            t = math.radians(t0 + (t1 - t0) * i / (count - 1))
        x, y = se(t, a, b, n)
        pts.append(c + u * x + v * y)
    return pts


def frame(axis):
    """Two unit vectors perpendicular to axis (right-handed with it)."""
    axis = axis.normalized()
    ref = Z if abs(axis.dot(Z)) < 0.9 else X
    u = ref.cross(axis).normalized()
    v = axis.cross(u).normalized()
    return u, v


def lathe(c, axis, prof, count, n=2.0, squash=1.0, phase=0.0):
    """Rows of rings round `axis` through c: prof = [(radius, distance along axis)]. squash scales the v half axis."""
    u, v = frame(axis)
    if phase:
        q = Matrix.Rotation(math.radians(phase), 3, axis.normalized())
        u, v = q @ u, q @ v
    axis = axis.normalized()
    rows = []
    for r, d in prof:
        rows.append(ring(c + axis * d, max(r, 1e-4), max(r * squash, 1e-4), n, count, u=u, v=v))
    return rows


def tube_rows(path, radius, sides, closed_path=True):
    """A tube along a path (list of Vector): one row per path point, rings of `sides` points. Returns rows, plus the
    first row again when the path is closed (a seam in the UVs)."""
    rows = []
    m = len(path)
    for k in range(m):
        p = path[k]
        if closed_path:
            t = (path[(k + 1) % m] - path[(k - 1) % m]).normalized()
        else:
            t = (path[min(k + 1, m - 1)] - path[max(k - 1, 0)]).normalized()
        u, v = frame(t)
        r = radius(k / max(1, m - 1)) if callable(radius) else radius
        rows.append([p + (u * math.cos(2 * math.pi * i / sides) + v * math.sin(2 * math.pi * i / sides)) * r
                     for i in range(sides)])
    if closed_path:
        rows.append([q.copy() for q in rows[0]])
    return rows


# ---------------------------------------------------------------------------------------------------------------
# pieces


class Piece:
    """kind "grid": rows (R lists of C points, rows ascending), closed (rings) or open (arcs).
    kind "solid": verts + faces (tuples), box-projected UVs.
    slot: material slot name; style: painting spec (dict); weights: callable(p) -> {bone: w} or a bone name;
    double: None or {"thick", "style", "slot"}; caps: (bottom, top) pole points (or None) for grids;
    uvmode "trap" (rows at true length) or "norm" (plain grid); fold: R x C values in [-1, 1] for the painter."""

    def __init__(self, name, layer, slot, style, weights, rows=None, closed=True, verts=None, faces=None,
                 double=None, caps=(None, None), uvmode="trap", fold=None, inside=None, share=None, slots=None):
        self.name, self.layer, self.slot, self.style, self.weights = name, layer, slot, style, weights
        self.kind = "grid" if rows is not None else "solid"
        self.rows, self.closed = rows, closed
        self.verts, self.faces = verts, faces
        self.double, self.caps, self.uvmode, self.fold = double, caps, uvmode, fold
        self.inside = inside  # a point inside the shape (orientation of faces); default the centroid
        self.share = share  # pieces with the same key share one rectangle (chain links)
        self.slots = slots  # grid: one slot name per row band (R-1), overrides slot
        self.rect = None
        self.rect_in = None
        self.holes = set()  # popielny v4: grid quads (j, i) left out (eye holes); rims run round them
        self.measure()

    # physical size (studs) for the atlas
    def measure(self):
        if self.kind == "grid":
            R, C = len(self.rows), len(self.rows[0])
            self.row_len = []
            self.row_cum = []
            for row in self.rows:
                cum = [0.0]
                segs = C if self.closed else C - 1
                for i in range(segs):
                    cum.append(cum[-1] + (row[(i + 1) % C] - row[i]).length)
                self.row_cum.append(cum)
                self.row_len.append(cum[-1])
            self.col_cum = []
            for i in range(C):
                cum = [0.0]
                for j in range(R - 1):
                    cum.append(cum[-1] + (self.rows[j + 1][i] - self.rows[j][i]).length)
                self.col_cum.append(cum)
            self.H = max(1e-3, sum(c[-1] for c in self.col_cum) / C)
            if self.uvmode == "trap":
                self.W = max(1e-3, max(self.row_len))
            else:
                self.W = max(1e-3, sum(self.row_len) / R)
            # v of every row along the middle column (the painter's row coordinate)
            mid = self.col_cum[C // 2]
            self.row_v = [c / max(1e-6, mid[-1]) for c in mid]
        else:
            lo = Vector([min(p[i] for p in self.verts) for i in range(3)])
            hi = Vector([max(p[i] for p in self.verts) for i in range(3)])
            self.lo, self.hi = lo, hi
            d = hi - lo
            # 3 x 2 cells: +-x, +-y, +-z projections
            self.W = max(1e-3, 3 * max(d.y, d.z, d.x) * 0.75)
            self.H = max(1e-3, 2 * max(d.y, d.z, d.x) * 0.75)

    def area(self):
        a = self.W * self.H
        return a * (2 if self.double else 1)


# ---------------------------------------------------------------------------------------------------------------
# packing


def pack(pieces, size=1024, pad=6, mode="shelf", fill=0.0):
    """Shelf-packs one rectangle per piece (and per lining, per share key) into the atlas; finds the largest texel
    density (px per stud) that fits. Sets piece.rect / piece.rect_in = (x, y, w, h) in pixels (y down).
    mode "guillotine" (kaplan v3): free rectangles split after each placement, best area fit, so the small pieces
    fill the corners a shelf leaves empty (v2 left ~20% of the atlas unused)."""
    items = []
    seen = {}
    for p in pieces:
        if p.share:
            if p.share in seen:
                continue
            seen[p.share] = p
        items.append((p, "out"))
        if p.double and not (p.holes or p.double.get("rim_only")):
            items.append((p, "in"))

    boost = {"m": 1.0, "lim": 0.0}

    def try_pack(d):
        boxes = []
        for p, which in items:
            k = getattr(p, "dens", 1.0)
            if boost["m"] > 1.0 and p.W * p.H * k * k * d * d < boost["lim"]:
                k *= boost["m"]  # popielny v4: the small pieces scaled up into the space the big ones leave
            w = max(8, int(math.ceil(p.W * d * k)))
            h = max(8, int(math.ceil(p.H * d * k)))
            if which == "in":
                st = p.double.get("density", 0.7)
                w, h = max(8, int(w * st)), max(8, int(h * st))
            boxes.append([p, which, w, h])
        boxes.sort(key=lambda b: -b[3])
        if mode == "guillotine":
            orders = (lambda b: -b[3], lambda b: -b[2] * b[3], lambda b: -max(b[2], b[3]), lambda b: -b[2])
            for key in orders:
                for rule in (0, 1, 2):
                    r = guillotine(sorted(boxes, key=key), rule)
                    if r:
                        return r
            return None
        x = y = shelf = 0
        out = []
        for b in boxes:
            p, which, w, h = b
            if w + 2 * pad > size:
                return None
            if x + w + 2 * pad > size:
                x = 0
                y += shelf
                shelf = 0
            if y + h + 2 * pad > size:
                return None
            out.append((p, which, (x + pad, y + pad, w, h)))
            x += w + 2 * pad
            shelf = max(shelf, h + 2 * pad)
        return out

    def guillotine(boxes, rule=0):
        free = [(0, 0, size, size)]
        out = []
        for p, which, w, h in boxes:
            W, H = w + 2 * pad, h + 2 * pad
            best_i, best_s = None, None
            for i, (fx, fy, fw, fh) in enumerate(free):
                if W <= fw and H <= fh:
                    sc = ((fw * fh - W * H, fy, fx) if rule == 0 else (min(fw - W, fh - H), fy, fx) if rule == 1
                          else (fy, fx))
                    if best_s is None or sc < best_s:
                        best_i, best_s = i, sc
            if best_i is None:
                return None
            fx, fy, fw, fh = free.pop(best_i)
            out.append((p, which, (fx + pad, fy + pad, w, h)))
            # split along the shorter leftover (keeps the bigger free rectangle whole)
            if fw - W > fh - H:
                free += [(fx + W, fy, fw - W, fh), (fx, fy + H, W, fh - H)]
            else:
                free += [(fx, fy + H, fw, fh - H), (fx + W, fy, fw - W, H)]
            free = [r for r in free if r[2] >= 8 and r[3] >= 8]
        return out

    lo, hi = 10.0, 400.0
    best = None
    for _ in range(30):
        mid = (lo + hi) / 2
        r = try_pack(mid)
        if r:
            best, lo = (mid, r), mid
        else:
            hi = mid
    d, placed = best
    if fill:  # popielny v4: fill the leftover space: pieces under `fill` of the atlas get up to 2.2x the density
        boost["lim"] = fill * size * size
        lo, hi = 1.0, 2.2
        for _ in range(14):
            boost["m"] = (lo + hi) / 2
            r = try_pack(d)
            if r:
                placed, lo = r, boost["m"]
            else:
                hi = boost["m"]
        boost["m"] = lo
    for p, which, rect in placed:
        if which == "out":
            p.rect = rect
        else:
            p.rect_in = rect
    for p in pieces:
        if p.share and p.rect is None:
            p.rect = seen[p.share].rect
    return d


# ---------------------------------------------------------------------------------------------------------------
# mesh assembly


def _uv(rect, u, v, size):
    x, y, w, h = rect
    return ((x + u * w) / size, 1.0 - (y + (1.0 - v) * h) / size)


def grid_uv(p, j, i, size, rect):
    """UV of grid point (row j, column i; i may be C for the closed seam)."""
    R, C = len(p.rows), len(p.rows[0])
    if p.uvmode == "trap":
        cum = p.row_cum[j]
        u = 0.5 + (cum[i] - p.row_len[j] / 2) / p.W
    else:
        u = i / (C if p.closed else C - 1)
    ci = i % C
    colc = p.col_cum[ci]
    v = colc[j] / max(1e-6, colc[-1])
    if ROW_UNIFORM and p.uvmode == "trap":  # popielny v4: rows at the painter's row_v (the middle column's): with
        v = p.row_v[j]  # columns of very different length (the wrap, the tongues) the per-column v missed the
    return _uv(rect, u, v, size)  # painted trapezoid's edges by up to 0.5 studs


ROW_UNIFORM = False


def build_piece(p, size, slot_index):
    """Returns verts, faces, face_uvs, face_slots for a piece (world space)."""
    if p.kind == "solid":
        return build_solid(p, size, slot_index)
    R, C = len(p.rows), len(p.rows[0])
    verts = [q for row in p.rows for q in row]

    def vid(j, i):
        return j * C + (i % C)

    faces, uvs, slots = [], [], []
    segs = C if p.closed else C - 1
    row_slots = p.slots or [p.slot] * (R - 1)
    for j in range(R - 1):
        for i in range(segs):
            if (j, i) in p.holes:
                continue
            faces.append((vid(j, i), vid(j, i + 1), vid(j + 1, i + 1), vid(j + 1, i)))
            uvs.append([grid_uv(p, j, i, size, p.rect), grid_uv(p, j, i + 1, size, p.rect),
                        grid_uv(p, j + 1, i + 1, size, p.rect), grid_uv(p, j + 1, i, size, p.rect)])
            slots.append(slot_index[row_slots[j]])
    # caps: fans to a pole
    for which, pole in ((0, p.caps[0]), (R - 1, p.caps[1])):
        if pole is None:
            continue
        pi = len(verts)
        verts.append(pole)
        puv = _uv(p.rect, 0.5, 0.0 if which == 0 else 1.0, size)
        for i in range(segs):
            a, b = vid(which, i), vid(which, i + 1)
            f = (b, a, pi) if which == 0 else (a, b, pi)
            ua, ub = grid_uv(p, which, i, size, p.rect), grid_uv(p, which, i + 1, size, p.rect)
            faces.append(f)
            uvs.append([ub, ua, puv] if which == 0 else [ua, ub, puv])
            slots.append(slot_index[row_slots[0 if which == 0 else -1]])
    verts, faces, uvs = orient(verts, faces, uvs, p.inside)
    if p.double and (p.holes or p.double.get("rim_only")):
        verts, faces, uvs, slots = add_rims(p, verts, faces, uvs, slots, size, R, C, segs)
    elif p.double:
        verts, faces, uvs, slots = add_lining(p, verts, faces, uvs, slots, size, slot_index, R, C, segs)
    return verts, faces, uvs, slots


def add_rims(p, verts, faces, uvs, slots, size, R, C, segs):
    """popielny v4 (the bone mask): a shell with thickness but no inner faces (they face the head): an inner copy of
    the points and a rim quad on every boundary edge of the kept quads, the outer edge and round the holes."""
    t = p.double["thick"]
    nv = R * C
    norms = vertex_normals(verts, faces)
    inner = [verts[k] - norms[k] * t for k in range(nv)]
    base = len(verts)
    verts = verts + inner
    use = {}
    cen = {}
    for j in range(R - 1):
        for i in range(segs):
            if (j, i) in p.holes:
                continue
            q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
            c = sum((verts[jj * C + ii % C] for jj, ii in q), Vector()) / 4
            for a, b in zip(q, q[1:] + q[:1]):
                key = tuple(sorted(((a[0], a[1] % C), (b[0], b[1] % C))))
                use.setdefault(key, []).append(c)
                cen[key] = (a, b)
    nf, nuv, nsl = [], [], []
    for key, cs in use.items():
        if len(cs) != 1:
            continue
        (ja, ia), (jb, ib) = cen[key]
        a, b = ja * C + ia % C, jb * C + ib % C
        f = (a, b, base + b, base + a)
        ua, ub = grid_uv(p, ja, ia, size, p.rect), grid_uv(p, jb, ib, size, p.rect)
        mid = (verts[a] + verts[b]) / 2
        if face_normal(verts, f).dot(mid - cs[0]) < 0:
            f = tuple(reversed(f))
            uv4 = [ub, ua, ua, ub]
        else:
            uv4 = [ua, ub, ub, ua]
        nf.append(f)
        nuv.append(uv4)
        nsl.append(slots[0])
    return verts, faces + nf, uvs + nuv, slots + nsl


def face_normal(verts, f):
    n = Vector()
    for k in range(len(f)):
        a, b = verts[f[k]], verts[f[(k + 1) % len(f)]]
        n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    return n


def orient(verts, faces, uvs, inside):
    """Flips every face when most face normals point towards `inside` (default the centroid)."""
    c = inside if inside is not None else sum(verts, Vector()) / len(verts)
    score = 0.0
    for f in faces:
        n = face_normal(verts, f)
        fc = sum((verts[k] for k in f), Vector()) / len(f)
        score += n.dot(fc - c)
    if score < 0:
        faces = [tuple(reversed(f)) for f in faces]
        uvs = [list(reversed(u)) for u in uvs]
    return verts, faces, uvs


def vertex_normals(verts, faces):
    acc = [Vector() for _ in verts]
    for f in faces:
        n = face_normal(verts, f)
        for k in f:
            acc[k] += n
    return [n.normalized() if n.length > 1e-9 else Vector((0, 0, 1)) for n in acc]


def add_lining(p, verts, faces, uvs, slots, size, slot_index, R, C, segs):
    t = p.double["thick"]
    nv = len(R * [0]) and R * C
    norms = vertex_normals(verts, faces)
    inner = [verts[k] - norms[k] * t for k in range(nv)]
    base = len(verts)
    verts = verts + inner
    lslot = slot_index[p.double.get("slot", p.slot)]
    nf = []
    nuv = []
    nsl = []
    # lining faces: same quads, reversed, UVs in the lining rectangle
    for j in range(R - 1):
        for i in range(segs):
            q = (base + j * C + i % C, base + j * C + (i + 1) % C, base + (j + 1) * C + (i + 1) % C,
                 base + (j + 1) * C + i % C)
            u = [grid_uv(p, j, i, size, p.rect_in), grid_uv(p, j, i + 1, size, p.rect_in),
                 grid_uv(p, j + 1, i + 1, size, p.rect_in), grid_uv(p, j + 1, i, size, p.rect_in)]
            nf.append(q)
            nuv.append(u)
            nsl.append(lslot)
    # the outer quads were oriented outward; the lining faces must face the other way: compare to the outer face
    of = faces[0]
    n_out = face_normal(verts, of)
    n_in = face_normal(verts, nf[0])
    if n_out.dot(n_in) > 0:
        nf = [tuple(reversed(f)) for f in nf]
        nuv = [list(reversed(u)) for u in nuv]
    # rims along the open edges: bottom row, top row, and (open grids) the first and last columns
    edges = []
    for i in range(segs):
        edges.append(((0, i), (0, i + 1)))
        edges.append(((R - 1, i), (R - 1, i + 1)))
    if not p.closed:
        for j in range(R - 1):
            edges.append(((j, 0), (j + 1, 0)))
            edges.append(((j, C - 1), (j + 1, C - 1)))
    for (ja, ia), (jb, ib) in edges:
        if (ja == 0 and p.caps[0] is not None) or (ja == R - 1 and ja == jb and p.caps[1] is not None):
            continue
        a, b = ja * C + ia % C, jb * C + ib % C
        f = (a, b, base + b, base + a)
        ua, ub = grid_uv(p, ja, ia, size, p.rect), grid_uv(p, jb, ib, size, p.rect)
        # orient the rim outward: away from the piece's centre line
        mid = (verts[a] + verts[b]) / 2
        n = face_normal(verts, f)
        out = (mid - (verts[base + a] + verts[base + b]) / 2)
        cen = sum((verts[k] for k in (a, b)), Vector()) / 2
        # the rim faces away from the neighbouring grid point (inwards along the grid)
        jn = 1 if ja == 0 and jb == 0 else (R - 2 if ja == R - 1 and jb == R - 1 else ja)
        inn = None
        if ja == jb:
            inn = verts[jn * C + ia % C]
        else:
            inn = verts[ja * C + (1 if ia == 0 else C - 2)]
        if n.dot(cen - inn) + 0 * out.length < 0:
            f = tuple(reversed(f))
            uv4 = [ub, ua, ua, ub]
        else:
            uv4 = [ua, ub, ub, ua]
        nf.append(f)
        nuv.append(uv4)
        nsl.append(slots[0])
    return verts, faces + nf, uvs + nuv, slots + nsl


def build_solid(p, size, slot_index):
    verts = list(p.verts)
    faces = list(p.faces)
    verts, faces, _ = orient(verts, faces, [[]] * len(faces), p.inside)
    lo, hi = p.lo, p.hi
    d = hi - lo
    m = max(d.x, d.y, d.z, 1e-4)
    x0, y0, w, h = p.rect
    cw, ch = w / 3.0, h / 2.0
    uvs, slots = [], []
    pslots = getattr(p, "face_slots", None)
    for fi, f in enumerate(faces):
        n = face_normal(verts, f)
        ax = max(range(3), key=lambda k: abs(n[k]))
        cell = ax * 2 + (0 if n[ax] >= 0 else 1)
        cx, cy = cell % 3, cell // 3
        a, b = [(1, 2), (0, 2), (0, 1)][ax]
        fuv = []
        for k in f:
            q = verts[k]
            uu = (q[a] - lo[a]) / m
            vv = (q[b] - lo[b]) / m
            px = x0 + cx * cw + (0.06 + 0.88 * uu) * cw
            py = y0 + cy * ch + (0.06 + 0.88 * (1 - vv)) * ch
            fuv.append((px / size, 1.0 - py / size))
        uvs.append(fuv)
        slots.append(slot_index[pslots[fi] if pslots else p.slot])
    return verts, faces, uvs, slots


# ---------------------------------------------------------------------------------------------------------------
# solids


def bm_to_lists(bm):
    bm.verts.ensure_lookup_table()
    verts = [v.co.copy() for v in bm.verts]
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    return verts, faces


def rounded_box(c, size, bevel, rot=None, segs=1):
    """A bevelled box (centre c, full sizes) rotated by the 3x3 matrix rot."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segs, affect="EDGES", profile=0.5)
    for v in bm.verts:
        q = rot @ v.co if rot is not None else v.co
        v.co = c + q
    out = bm_to_lists(bm)
    bm.free()
    return out


def prism(outline, depth, c, rot, bevel=0.0, dome=0.0):
    """A flat shape (2D outline in the x/z plane, counter-clockwise) extruded along -y by depth, its front face
    raised to a point `dome` (a faceted star or gem), placed at c with rot."""
    bm = bmesh.new()
    back = [bm.verts.new(Vector((x, depth / 2, z))) for x, z in outline]
    front = [bm.verts.new(Vector((x, -depth / 2, z))) for x, z in outline]
    n = len(outline)
    bm.faces.new(list(reversed(back)))
    if dome > 0:
        tip = bm.verts.new(Vector((0, -depth / 2 - dome, 0)))
        for i in range(n):
            bm.faces.new((front[i], front[(i + 1) % n], tip))
    else:
        bm.faces.new(front)
    for i in range(n):
        bm.faces.new((back[i], back[(i + 1) % n], front[(i + 1) % n], front[i]))
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    for v in bm.verts:
        v.co = c + rot @ v.co
    out = bm_to_lists(bm)
    bm.free()
    return out


def star_outline(points, r_out, r_in, rot=90.0):
    out = []
    for k in range(points * 2):
        r = r_out if k % 2 == 0 else r_in
        a = math.radians(rot + 180.0 * k / points)
        out.append((r * math.cos(a), r * math.sin(a)))
    return out


def crescent_outline(r, inner_off, inner_r, count=14):
    """Crescent, horns up: the outer circle's lower arc and the inner circle's arc back (counter-clockwise)."""
    # the outer circle from angle a0 round the bottom to a1, then the inner circle back
    pts = []
    a0, a1 = math.radians(160), math.radians(380)
    for k in range(count):
        a = a0 + (a1 - a0) * k / (count - 1)
        pts.append((r * math.cos(a), r * math.sin(a)))
    b0, b1 = math.radians(25), math.radians(-205)
    for k in range(1, count - 1):
        a = b0 + (b1 - b0) * k / (count - 1)
        pts.append((inner_r * math.cos(a), inner_off + inner_r * math.sin(a)))
    return pts


def mat_look(normal_dir, up=Z):
    """A rotation whose -y (front of a prism) faces normal_dir and z is as close to up as possible."""
    f = -normal_dir.normalized()  # local +y
    x = up.cross(f)
    if x.length < 1e-6:
        x = X.copy()
    x.normalize()
    z = f.cross(x).normalized()
    return Matrix((x, f, z)).transposed()


# ---------------------------------------------------------------------------------------------------------------
# objects


def make_object(name, pieces, size, slot_names, materials, arm):
    """One mesh object from pieces (a garment layer): UVs, material slots, skin weights, armature."""
    slot_index = {s: k for k, s in enumerate(slot_names)}
    allv, allf, alluv, alls, wts = [], [], [], [], []
    ranges = []
    for p in pieces:
        v, f, uv, sl = build_piece(p, size, slot_index)
        base = len(allv)
        ranges.append((p.name, base, base + len(v)))
        allv.extend(v)
        allf.extend(tuple(base + k for k in face) for face in f)
        alluv.extend(uv)
        alls.extend(sl)
        for q in v:
            w = p.weights(q) if callable(p.weights) else {p.weights: 1.0}
            wts.append(w)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(q) for q in allv], [], allf)
    me.update()
    uvl = me.uv_layers.new(name="UVMap")
    one = len(materials) == 1
    for poly, fuv, sl in zip(me.polygons, alluv, alls):
        poly.material_index = 0 if one else sl
        poly.use_smooth = True
        for li, uv in zip(poly.loop_indices, fuv):
            uvl.data[li].uv = uv
    for m in materials:
        me.materials.append(m)
    # the slot of every face (one material per layer: the slots live on in the property maps, see astrolog.py)
    at = me.attributes.new("slot", "INT", "FACE")
    at.data.foreach_set("value", alls)
    ob = bpy.data.objects.new(name, me)
    ob["piece_ranges"] = ";".join("%s,%d,%d" % r for r in ranges)
    bpy.context.scene.collection.objects.link(ob)
    groups = {}
    for k, w in enumerate(wts):
        top = sorted(((b, x) for b, x in w.items() if x > 1e-3), key=lambda kv: -kv[1])[:4]
        tot = sum(x for _, x in top) or 1.0
        for b, x in top:
            if b not in groups:
                groups[b] = ob.vertex_groups.new(name=b)
            groups[b].add([k], x / tot, "REPLACE")
    # soft shading but keep hard creases (angle) and weld nothing: pieces stay separate shells
    try:
        me.set_sharp_from_angle(angle=math.radians(50))
    except Exception:
        pass
    mod = ob.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    ob.parent = arm
    tris = sum(len(f) - 2 for f in allf)
    return ob, tris
