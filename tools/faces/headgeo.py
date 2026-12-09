"""Geometry of the classic Roblox block head (R15, no head asset) and helpers that build meshes on it.

Blender axes as the rest of the project (docs/wyglad/BLENDER-MAPA.md): Blender +X = Roblox +X (the character's
right), Blender +Y = Roblox -Z (the face looks along +Y), Blender +Z = Roblox +Y (up). One unit = one stud. The head is
modelled at its standard size (1.2 x 1.2 x 1.2), centred on the origin: a vertical cylinder of radius R with rounded
top and bottom edges (fillet F). Util/AvatarBuild scales every piece with the live head.

Measured in Studio 2026-12-08 (raycasts on a precise-collision copy of the default R15 head, MeshPart 123480233606534,
mesh 1.196 x 1.203 x 1.198): round in plan view, a flat top out to about 0.28 of 0.58, fillet about 0.3, top and bottom
alike; scaled to this model the real surface lies within 0.007 inside it (the front centre on it), so the sheets with a
few thousandths of lift and a skirt into the head sit on the real one.

Pure Python (no bpy): tools/faces/face_kit.py turns the point lists into Blender meshes.
"""

import math

R = 0.6  # head radius (studs)
H = 0.6  # half height
F = 0.3  # fillet radius of the top and bottom edges

# the profile from the top centre to the bottom centre, by arc length s
S_TOP = R - F  # end of the flat top
S_TOPF = S_TOP + math.pi / 2 * F  # end of the top fillet (z = H - F)
S_WALL = S_TOPF + 2 * (H - F)  # end of the wall (z = -(H - F))
S_BOTF = S_WALL + math.pi / 2 * F  # end of the bottom fillet
S_END = S_BOTF + (R - F)  # bottom centre


def profile(s):
    """(rho, z, n_rho, n_z) of the head's profile at arc length s (clamped)."""
    s = max(0.0, min(S_END, s))
    if s <= S_TOP:
        return s, H, 0.0, 1.0
    if s <= S_TOPF:
        a = (s - S_TOP) / F
        return (R - F) + F * math.sin(a), (H - F) + F * math.cos(a), math.sin(a), math.cos(a)
    if s <= S_WALL:
        return R, (H - F) - (s - S_TOPF), 1.0, 0.0
    if s <= S_BOTF:
        a = (s - S_WALL) / F
        return (R - F) + F * math.cos(a), -(H - F) - F * math.sin(a), math.cos(a), -math.sin(a)
    return (R - F) - (s - S_BOTF), -H, 0.0, -1.0


def s_of_z(z):
    """Arc length of height z on the wall / fillets of the front (z in -H..H)."""
    if z >= H - F:
        a = math.acos(max(-1.0, min(1.0, (z - (H - F)) / F)))
        return S_TOP + a * F
    if z >= -(H - F):
        return S_TOPF + ((H - F) - z)
    a = math.asin(max(-1.0, min(1.0, (-(H - F) - z) / F)))
    return S_WALL + a * F


def surface(theta, s, off=0.0):
    """Point of the head surface at angle theta (radians, 0 = the front, + = the character's right) and arc length
    s, pushed `off` studs along the normal. Returns ((x, y, z), (nx, ny, nz))."""
    rho, z, nr, nz = profile(s)
    st, ct = math.sin(theta), math.cos(theta)
    n = (nr * st, nr * ct, nz)
    return (rho * st + off * n[0], rho * ct + off * n[1], z + off * n[2]), n


def radius_at(z):
    """Radius of the head's horizontal section at height z (0 outside the head)."""
    if abs(z) <= H - F:
        return R
    d = abs(z) - (H - F)
    if d >= F:
        return 0.0
    return (R - F) + math.sqrt(F * F - d * d)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


class Mesh:
    """A list of vertices and faces (quads or triangles)."""

    def __init__(self):
        self.verts = []
        self.faces = []
        self.uvs = None  # one (u, v) per vertex, Blender's convention (v up), or None

    def add(self, p, uv=None):
        self.verts.append(tuple(p))
        if uv is not None:
            if self.uvs is None:
                self.uvs = [(0.0, 0.0)] * (len(self.verts) - 1)
            self.uvs.append(tuple(uv))
        elif self.uvs is not None:
            self.uvs.append((0.0, 0.0))
        return len(self.verts) - 1

    def face(self, *idx):
        self.faces.append(tuple(idx))

    def extend(self, other):
        base = len(self.verts)
        if other.uvs is not None or self.uvs is not None:
            mine = self.uvs if self.uvs is not None else [(0.0, 0.0)] * base
            theirs = other.uvs if other.uvs is not None else [(0.0, 0.0)] * len(other.verts)
            self.uvs = mine + theirs
        self.verts.extend(other.verts)
        for f in other.faces:
            self.faces.append(tuple(i + base for i in f))
        return self


# Roblox draws a mesh from one side only: the side its faces' corners run anticlockwise on. A face listed the other
# way round is invisible from outside, and through it the far inside wall shows, lit wrongly (hair, fur and beards
# looking hollow and patchy). The helpers below check whole pieces.


def _volume(m, faces):
    """Six times the volume a closed set of faces encloses: positive when they look out."""
    v = m.verts
    total = 0.0
    for f in faces:
        a = v[f[0]]
        for i in range(1, len(f) - 1):
            b, c = v[f[i]], v[f[i + 1]]
            total += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
                      + a[2] * (b[0] * c[1] - b[1] * c[0]))
    return total


def _parts(m):
    """The mesh's connected parts: lists of face indices, and whether each part is closed (every edge shared by two
    faces running it opposite ways)."""
    parent = list(range(len(m.verts)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for f in m.faces:
        for i in f[1:]:
            a, b = find(f[0]), find(i)
            if a != b:
                parent[a] = b
    groups = {}
    for fi, f in enumerate(m.faces):
        groups.setdefault(find(f[0]), []).append(fi)
    out = []
    for faces in groups.values():
        edges = {}
        for fi in faces:
            f = m.faces[fi]
            for i in range(len(f)):
                e = (f[i], f[(i + 1) % len(f)])
                edges[e] = edges.get(e, 0) + 1
        closed = all(n == 1 and edges.get((b, a)) == 1 for (a, b), n in edges.items())
        out.append((faces, closed))
    return out


def inward_parts(m):
    """How many closed parts of the mesh look inwards (the exports refuse those)."""
    return sum(1 for faces, closed in _parts(m) if closed and _volume(m, [m.faces[i] for i in faces]) < 0)


def outward(m):
    """Turns every closed part that looks inwards the right way out (for shells whose direction depends on the order
    the caller lists their rows in)."""
    for faces, closed in _parts(m):
        if closed and _volume(m, [m.faces[i] for i in faces]) < 0:
            for i in faces:
                m.faces[i] = tuple(reversed(m.faces[i]))
    return m


def patch(theta0, theta1, s0, s1, nt, ns, thickness, skirt=0.035, lift=0.004, interval=None):
    """A shell on the head over theta0..theta1 (radians) and s0..s1 (arc length): every grid point with
    thickness(theta, s) not None lies lift + thickness studs out along the normal; grid quads whose four corners all
    have a thickness are kept. `interval(theta)` -> (s_a, s_b) or None makes every column run exactly from s_a to
    s_b instead (smooth upper and lower borders). The open border gets a skirt down into the head (`skirt` studs
    under the surface), so the edge reads as a clean step and no gap shows where the real head differs a little."""
    m = Mesh()
    grid = {}
    for i in range(nt + 1):
        th = lerp(theta0, theta1, i / nt)
        span = interval(th) if interval else (s0, s1)
        if span is None or span[1] - span[0] < 1e-4:
            continue
        for j in range(ns + 1):
            s = lerp(span[0], span[1], j / ns)
            t = thickness(th, s)
            if t is None:
                if not interval:
                    continue
                t = 0.0
            p, _ = surface(th, s, lift + t)
            grid[(i, j)] = (m.add(p), th, s)
    kept = []
    for i in range(nt):
        for j in range(ns):
            corners = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            if all(c in grid for c in corners):
                # theta grows towards +X, which someone looking at the head sees on their LEFT, and s grows down:
                # corners in this order run clockwise as seen from outside, so the face takes them reversed
                corners = corners[::-1]
                m.face(*(grid[c][0] for c in corners))
                kept.append(corners)
    # border edges: used by one kept quad only
    count = {}
    for q in kept:
        for k in range(4):
            a, b = q[k], q[(k + 1) % 4]
            key = (min(a, b), max(a, b))
            count[key] = count.get(key, 0) + 1
    skirt_of = {}

    def low(c):
        if c not in skirt_of:
            _, th, s = grid[c]
            p, _ = surface(th, s, -skirt)
            skirt_of[c] = m.add(p)
        return skirt_of[c]

    for q in kept:
        for k in range(4):
            a, b = q[k], q[(k + 1) % 4]
            key = (min(a, b), max(a, b))
            if count[key] == 1:
                # the quad's own winding a -> b; the skirt face b -> a -> low(a) -> low(b) keeps it outward
                m.face(grid[b][0], grid[a][0], low(a), low(b))
    return m


def column_span(theta, s0, s1, inside, steps=240):
    """The first and last s in s0..s1 where inside(theta, s) holds (None if nowhere), refined by bisection."""
    first = last = None
    prev = None
    for k in range(steps + 1):
        s = lerp(s0, s1, k / steps)
        ok = inside(theta, s)
        if ok and first is None:
            first = s if prev is None else _bisect(theta, lerp(s0, s1, (k - 1) / steps), s, inside, True)
        if not ok and prev and first is not None and last is None:
            last = _bisect(theta, lerp(s0, s1, (k - 1) / steps), s, inside, False)
        prev = ok
    if first is None:
        return None
    if last is None:
        last = s1
    return first, last


def _bisect(theta, a, b, inside, rising):
    for _ in range(18):
        mid = (a + b) / 2
        if inside(theta, mid) == rising:
            b = mid
        else:
            a = mid
    return (a + b) / 2


def _frame(path, k):
    """Tangent of a polyline at point k."""
    a = path[max(0, k - 1)]
    b = path[min(len(path) - 1, k + 1)]
    t = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    n = math.sqrt(t[0] ** 2 + t[1] ** 2 + t[2] ** 2) or 1.0
    return (t[0] / n, t[1] / n, t[2] / n)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a):
    n = math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)


def loft(path, width, depth, ring=16, lobes=0, lobe_depth=0.0, up=(0.0, 1.0, 0.0), twist=0.0, cap0=True, cap1=True,
         shape=2.0):
    """A tube along `path` (list of points): at point k an ellipse-like section width(t) x depth(t) (t = k / (n-1);
    numbers or functions of t), `lobes` bumps round it (strands, braid strands), rotated by twist * t turns. `up` is
    the side the section's depth points to (usually forward, +Y). `shape` > 2 squares the section off. Ends are
    closed with a fan (a point when the width is 0)."""
    m = Mesh()
    n = len(path)
    rings = []
    for k, c in enumerate(path):
        t = k / (n - 1) if n > 1 else 0.0
        w = width(t) if callable(width) else width
        d = depth(t) if callable(depth) else depth
        tan = _frame(path, k)
        side = _norm(_cross(tan, up))
        fwd = _norm(_cross(side, tan))
        ids = []
        for r in range(ring):
            phi = 2 * math.pi * r / ring + twist * t * 2 * math.pi
            cx, cy = math.cos(phi), math.sin(phi)
            # superellipse
            ex = math.copysign(abs(cx) ** (2 / shape), cx)
            ey = math.copysign(abs(cy) ** (2 / shape), cy)
            bump = 1.0 + (lobe_depth * math.cos(lobes * phi) if lobes else 0.0)
            x, y = ex * w * bump, ey * d * bump
            ids.append(m.add((c[0] + side[0] * x + fwd[0] * y, c[1] + side[1] * x + fwd[1] * y,
                              c[2] + side[2] * x + fwd[2] * y)))
        rings.append(ids)
    # the section runs from `side` to `fwd`, clockwise round the tangent (side x fwd = -tangent), so a quad a[r] ->
    # b[r] -> b[r2] -> a[r2] looks out of the tube (Roblox draws one side only: the other order shows the far inside)
    for k in range(n - 1):
        a, b = rings[k], rings[k + 1]
        for r in range(ring):
            r2 = (r + 1) % ring
            m.face(a[r], b[r], b[r2], a[r2])
    if cap0:
        c = m.add(path[0])
        for r in range(ring):
            m.face(rings[0][r], rings[0][(r + 1) % ring], c)
    if cap1:
        c = m.add(path[-1])
        for r in range(ring):
            m.face(rings[-1][(r + 1) % ring], rings[-1][r], c)
    return m


def bezier(p0, p1, p2, p3, n):
    out = []
    for i in range(n):
        t = i / (n - 1)
        u = 1 - t
        out.append(tuple(u ** 3 * p0[k] + 3 * u * u * t * p1[k] + 3 * u * t * t * p2[k] + t ** 3 * p3[k]
                         for k in range(3)))
    return out


def surface_path(points, off):
    """Points on the head surface (theta, s) pushed `off` studs out."""
    return [surface(th, s, off)[0] for th, s in points]
