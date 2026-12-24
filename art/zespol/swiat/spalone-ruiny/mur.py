"""Masonry and burnt timber kit of the Ashen Lands' second versions (Spalone Ruiny v02, Spalony Brod v02).

Run inside build.py's namespace (exec): it uses its store (BM, G, XF, place, box, hull, beam, limb ...). A wall is a
grid of blocks: every cell picks its colour from a five-step ramp (light, base, dark, charred, soot) by how far it
stands from the fire (window heads, the broken top), so soot fades instead of ending in a line; only the outer faces
are kept and equal neighbours in a course are one face. The walls' solid runs are recorded in SOLID for the game's
collision (tools/kit/world_models.py)."""
SOLID = []    # (frame matrix, u0, u1, y0, y1, z0, z1) of what a player cannot walk through

RAMPS = {
    'kamien': ('kamien3', 'kamien', 'kamien2', 'osmal', 'sadza'),
    'zimny': ('zimny2', 'zimny', 'kamien2', 'osmal', 'sadza'),
    'tynk': ('tynk', 'tynk2', 'tynk_o', 'osmal', 'sadza'),
    'cegla': ('cegla', 'cegla2', 'cegla_o', 'osmal', 'sadza'),
}


def box(m, c, s, rot=(0, 0, 0), bottom=True):
    """build.py's box without the face nobody sees: a foot in the ground (or `bottom` False)."""
    M = mtx(c, rot)
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [M @ Vector(p) for p in ((-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz), (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz))]
    low = tuple(rot[:2]) == (0, 0) and (XF @ v[0]).z < 0.16 and XF[2][2] > 0.999
    b = bmesh.new()
    vs = [b.verts.new(p) for p in v]
    for f in CUBE_F[1 if low or not bottom else 0:]:
        b.faces.new([vs[i] for i in f])
    merge(b, m)


def ember_crack(x, y, n, seed, step=1.6, wid=0.3, z=0.14):
    """A zig-zag glowing crack lying on the ground: a charred rim and the ember core over it (tops only)."""
    rr = random.Random(seed)
    a = rr.uniform(0, 2 * math.pi)
    P = [Vector((x, y, 0))]
    for k in range(n):
        a += rr.uniform(-0.75, 0.75)
        P.append(P[-1] + Vector((math.cos(a), math.sin(a), 0)) * step * rr.uniform(0.8, 1.25))
    N = []
    for k in range(n + 1):
        d = (P[min(n, k + 1)] - P[max(0, k - 1)]).normalized()
        N.append((Vector((-d.y, d.x, 0)), max(0.06, wid * math.sin(math.pi * (k + 0.4) / (n + 0.8)) * rr.uniform(0.8, 1.2))))
    for m, dz, e in (('sadza', 0.0, 0.34), ('zar', 0.035, 0.0)):
        for k in range(n):
            (n0, w0), (n1, w1) = N[k], N[k + 1]
            up = Vector((0, 0, z + dz))
            face(m, [P[k] + n0 * (w0 + e) + up, P[k] - n0 * (w0 + e) + up, P[k + 1] - n1 * (w1 + e) + up, P[k + 1] + n1 * (w1 + e) + up])


def solid(u0, u1, y0, y1, z0, z1):
    SOLID.append((XF.copy(), u0, u1, y0, y1, z0, z1))


def tone(ramp, s, rr, vary=1.0):
    """The ramp's colour for soot s (0 clean .. 1 black), with the blocks' own variety."""
    k = s * 4.2 + rr.uniform(-0.32, 0.32) * vary
    if k < 0.9:
        q = rr.random() / max(vary, 1e-6)
        i = 0 if q < 0.13 else 2 if q < 0.2 else 1
    else:
        i = min(4, int(k + 0.6))
    return RAMPS[ramp][i]


def face(m, pts):
    b = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    vs = [b.verts.new(XF @ Vector(p)) for p in pts]
    b.faces.new(vs)


def _minus(a, b):
    """The parts of the intervals `a` not covered by `b`."""
    out = []
    for lo, hi in a:
        parts = [(lo, hi)]
        for c, d in b:
            nxt = []
            for x, y in parts:
                if d <= x or c >= y:
                    nxt.append((x, y))
                    continue
                if c > x:
                    nxt.append((x, c))
                if d < y:
                    nxt.append((d, y))
            parts = nxt
        out += [p for p in parts if p[1] - p[0] > 0.04]
    return out


def wall(u0, u1, hf, t, ops=(), ramp='kamien', seed=0, z0=-0.3, step=2.1, course=1.4, jag=0.5, burn=0.1, back=True,
         char=2.6, plume=4.5, ends=True, rec=True, sills=False, stones=0, cuts=()):
    """A wall along local x (u0..u1), y -t/2..t/2, its top hf(u) broken by `jag`. ops: (a, b, z0, z1[, rise]); a rise
    adds a round head. back=False: only the outer (-y) face (a solid tower's side)."""
    rr = random.Random(seed)
    hf_ = hf if callable(hf) else (lambda u: hf)
    ops = [tuple(o) + (0.0,) * (5 - len(o)) for o in ops]
    flat = bool(cuts)      # a stepped top: level between its cuts
    cuts = {u0, u1} | set(cuts) | {o[0] for o in ops} | {o[1] for o in ops}
    cs = sorted(c for c in cuts if u0 - 1e-6 <= c <= u1 + 1e-6)
    us = []
    for a, b_ in zip(cs, cs[1:]):
        n = max(1, round((b_ - a) / step))
        for k in range(n):
            j = 0.0 if k == 0 else rr.uniform(-0.18, 0.18) * step
            us.append(a + (b_ - a) * k / n + j)
    us.append(u1)
    top_z = max(hf_(u0 + (u1 - u0) * k / 24) for k in range(25)) + 1.5
    rows = [z0]
    z = course
    while z < top_z:
        rows.append(z)
        z += course
    for o in ops:
        for zz in (o[2], o[3] + o[4]):
            if zz > z0 + 0.05 and all(abs(zz - r) > 0.05 for r in rows):
                rows.append(zz)
    rows = sorted(rows) + [1e6]
    n = len(us) - 1
    segs, tops = [], []
    for i in range(n):
        a, b_ = us[i], us[i + 1]
        j = rr.uniform(-jag, jag * 0.35)
        tl, tr = hf_(a + 0.01) + j, hf_(b_ - 0.01) + j
        mid = (a + b_) / 2
        if flat:
            tl = tr = hf_(mid)
        elif jag > 0.2:     # a broken top goes down in blocks, not in a slope
            c = (tl + tr) / 2
            tl, tr = c + (tl - c) * 0.3, c + (tr - c) * 0.3
        ss, lo = [], z0
        for o in sorted((o for o in ops if o[0] - 1e-6 <= mid <= o[1] + 1e-6), key=lambda o: o[2]):
            if min(tl, tr) < o[2]:
                break
            if o[2] > lo + 0.3:
                ss.append((lo, o[2], o[2]))
            lo = o[3] + o[4]
        if min(tl, tr) > lo + 0.5 or lo == z0:
            ss.append((lo, tl, tr))
        segs.append([s for s in ss if min(s[1], s[2]) > s[0] + 0.1])
        tops.append((tl + tr) / 2)
    y0, y1 = -t / 2, t / 2
    sides = (y0, y1) if back else (y0,)

    def soot(u, zc, top):
        s = burn + max(0.0, 1.0 - (top - zc) / char) * 0.75
        for o in ops:
            zt = o[3] + o[4] * 0.6
            c, hw = (o[0] + o[1]) / 2, (o[1] - o[0]) / 2
            if zc > zt - 0.3:
                d = max(0.0, abs(u - c) - hw * 0.9)
                s = max(s, 1.05 - (zc - zt) / plume - d * 0.8)
            elif zc > o[2]:
                s = max(s, 0.55 - max(0.0, abs(u - c) - hw) * 0.35)
        return max(0.0, min(1.0, s))

    for y in sides:
        cells = {}
        for i in range(n):
            for lo, tl, tr in segs[i]:
                for r in range(len(rows) - 1):
                    a, b_ = rows[r], rows[r + 1]
                    if b_ <= lo + 0.02:
                        continue
                    a = max(a, lo)
                    zc = min((a + b_) / 2, (a + min(tl, tr)) / 2 if b_ > 1e5 else 1e9)
                    m = tone(ramp, soot((us[i] + us[i + 1]) / 2, zc, tops[i]), rr, 1.0 if y < 0 else 0.0)
                    if b_ > min(tl, tr) - 0.35:
                        face(m, [(us[i], y, a), (us[i + 1], y, a), (us[i + 1], y, tr), (us[i], y, tl)][::1 if y < 0 else -1])
                        break
                    cells[(i, r)] = (m, a, b_)
        done = set()
        for (i, r), (m, a, b_) in sorted(cells.items()):
            if (i, r) in done:
                continue
            same = lambda q, r_: (q, r_) not in done and cells.get((q, r_), (None,))[0] == m
            k = i
            while same(k + 1, r) and abs(cells[(k + 1, r)][1] - a) < 1e-6:
                k += 1
            r1, zt = r, b_      # and as many courses up as the whole run keeps its colour
            while all(same(q, r1 + 1) and abs(cells[(q, r1 + 1)][1] - zt) < 1e-6 for q in range(i, k + 1)):
                r1 += 1
                zt = cells[(i, r1)][2]
            done |= {(q, r_) for q in range(i, k + 1) for r_ in range(r, r1 + 1)}
            face(m, [(us[i], y, a), (us[k + 1], y, a), (us[k + 1], y, zt), (us[i], y, zt)][::1 if y < 0 else -1])
        for q in range(stones):      # a few blocks standing proud of the face
            i = rr.randrange(n)
            if not segs[i] or tops[i] < 3 or segs[i][0][0] > 0:
                continue
            zq = rr.uniform(0.8, max(1.0, min(segs[i][0][1:]) - 1.2))
            w = min(us[i + 1] - us[i], 1.5) * 0.8
            c = (us[i] + us[i + 1]) / 2
            yo = y - 0.13 if y < 0 else y + 0.13
            m = tone(ramp, soot(c, zq, tops[i]) * 0.8, rr)
            boxr(m, c - w / 2, c + w / 2, min(y, yo), max(y, yo), zq, zq + 0.8)
    dark = RAMPS[ramp]
    for i in range(n + 1):
        L = [(s[0], s[2]) for s in segs[i - 1]] if i > 0 else []
        Rr = [(s[0], s[1]) for s in segs[i]] if i < n else []
        if not ends and i in (0, n):
            continue
        for lo, hi in _minus(L, Rr):
            face(dark[3 if hi > tops[max(0, i - 1)] - 2.5 else 2], [(us[i], y0, lo), (us[i], y1, lo), (us[i], y1, hi), (us[i], y0, hi)])
        for lo, hi in _minus(Rr, L):
            face(dark[3 if hi > tops[min(n - 1, i)] - 2.5 else 2], [(us[i], y0, lo), (us[i], y0, hi), (us[i], y1, hi), (us[i], y1, lo)])
    for i in range(n):
        for lo, tl, tr in segs[i]:
            face(dark[4 if rr.random() < 0.5 else 3], [(us[i], y0, tl), (us[i + 1], y0, tr), (us[i + 1], y1, tr), (us[i], y1, tl)])
            if lo > z0 + 0.1:
                face(dark[4], [(us[i], y0, lo), (us[i], y1, lo), (us[i + 1], y1, lo), (us[i + 1], y0, lo)])
    for o in ops:
        c, hw = (o[0] + o[1]) / 2, (o[1] - o[0]) / 2
        if min(hf_(o[0]), hf_(o[1])) < o[3] + o[4] + 0.8:
            continue
        if o[4]:
            for sx in (-1, 1):      # the round head: spandrels under the square cut
                for k in range(3):
                    a0, a1 = math.pi / 2 * k / 3, math.pi / 2 * (k + 1) / 3
                    p0 = (c + sx * hw * math.cos(a0), o[3] + o[4] * math.sin(a0))
                    p1 = (c + sx * hw * math.cos(a1), o[3] + o[4] * math.sin(a1))
                    zt = o[3] + o[4] + 0.01
                    hull(dark[3 if k else 2], [(p[0], y, z_) for p in (p0, p1) for z_ in (p[1], zt) for y in (y0, y1 if back else y0 + 0.6)])
        if sills and o[2] > 0.5:
            boxr(dark[1], o[0] - 0.25, o[1] + 0.25, y0 - 0.22, y0 + 0.1, o[2] - 0.35, o[2])
    if rec:
        # solid runs: a door stays open, a window is closed over its sill
        run = None
        for i in range(n + 1):
            h = 0.0
            if i < n:
                g0 = [s for s in segs[i] if s[0] <= z0 + 0.01]
                h = min(g0[0][1:]) if g0 else 0.0
                mid = (us[i] + us[i + 1]) / 2
                if g0 and any(o[0] <= mid <= o[1] and o[2] > 1.0 and hf_(mid) > o[3] for o in ops):
                    h = tops[i]
            if run and h >= 1.6 and abs(h - run[2]) < 2.2:
                run = [run[0], us[i + 1], min(run[2], h)]
                continue
            if run and run[1] - run[0] > 0.3:
                solid(run[0], run[1], y0, y1 if back else y0 + 1.0, -0.5, min(run[2], 16.0))
            run = [us[i], us[i + 1], h] if i < n and h >= 1.6 else None


def prof(a, m, b_, u0, u1, at=0.5, p=1.6):
    """The top of a broken wall: a at its left end, b_ at its right end, sunk (or raised: a gable) to m at `at`."""
    c = u0 + (u1 - u0) * at

    def f(u):
        if u <= c:
            k, e = (c - u) / max(0.01, c - u0), a
        else:
            k, e = (u - c) / max(0.01, u1 - c), b_
        k = max(0.0, min(1.0, k))
        return m + (e - m) * (k ** (p if e > m else 1.0))
    return f


def quoins(x, y, sx, sy, h, z0=0.7, m=('kamien3', 'kamien2'), step=3.4, w=1.6):
    """Corner stones on the outer corner (x, y) facing (sx, sy)."""
    z, k = z0, 0
    while z + 1.0 < h:
        lx, ly = (w, w * 0.55) if k % 2 else (w * 0.55, w)
        x0, x1 = sorted((x + sx * 0.14, x - sx * lx))
        y0, y1 = sorted((y + sy * 0.14, y - sy * ly))
        boxr(m[0] if z < h - 4 else m[1] if z < h - 2 else 'osmal', x0, x1, y0, y1, z, z + step * 0.38)
        z += step / 2
        k += 1


def stub(a, h, r=0.32, lean=(0, 0), tip=0.8, m='wegiel', seed=0):
    """A burnt post: square, standing on a, charred to a crooked point."""
    x, y, z = a
    lx, ly = lean
    c = Vector((x + lx, y + ly, z + h))
    rr = random.Random(seed)
    pts = [(x + sx * r, y + sy * r, z) for sx in (-1, 1) for sy in (-1, 1)]
    k = 1 - tip / max(h, tip + 0.1)
    pts += [(x + lx * k + sx * r * 0.9, y + ly * k + sy * r * 0.9, z + h * k) for sx in (-1, 1) for sy in (-1, 1)]
    pts.append((c.x + rr.uniform(-r, r), c.y + rr.uniform(-r, r), c.z))
    hull(m, pts)


def timber(u0, u1, z, H, n, seed, fill='tynk2', keep=None, t=0.6, plate=()):
    """A burnt timber storey along local x on a wall's flat top z: the sill, posts of uneven height, the rail with
    what is left of the plaster panels under it, and top plates where `plate` names two standing posts."""
    rr = random.Random(seed)
    boxr('belki', u0, u1, -t / 2, t / 2, z, z + 0.5)
    hs = []
    for k in range(n):
        u = u0 + 0.35 + k * (u1 - u0 - 0.7) / (n - 1)
        h = (keep[k] if keep else rr.uniform(0.25, 1.0)) * H
        hs.append((u, h))
        if h < 0.4:
            continue
        if h >= H * 0.99:
            boxr('wegiel', u - 0.3, u + 0.3, -t / 2 + 0.02, t / 2 - 0.02, z + 0.5, z + 0.5 + H)
        else:
            stub((u, 0, z + 0.5), h, 0.3, (rr.uniform(-0.15, 0.15), 0), 0.9, 'wegiel' if k % 2 else 'wegiel2', seed + k)
    rail = z + 0.5 + H * 0.42
    for k in range(n - 1):
        (a, ha), (b_, hb) = hs[k], hs[k + 1]
        lo = min(ha, hb)
        if lo > H * 0.5:
            boxr('belki', a + 0.3, b_ - 0.3, -t / 2 + 0.05, t / 2 - 0.05, rail, rail + 0.4)
        if lo > H * 0.35:
            zt = min(lo - 0.4, H * 0.42)
            za, zb = (z + 0.5 + zt * rr.uniform(0.75, 1.0), z + 0.5 + zt * rr.uniform(0.3, 1.0)) if lo <= H * 0.5 else (rail, rail)
            hull(fill if rr.random() < 0.6 else 'tynk_o', [(uu, y, zz) for uu, top in ((a + 0.3, za), (b_ - 0.3, zb)) for zz in (z + 0.5, top)
                        for y in (-0.16, 0.16)])
        if k in plate:
            boxr('wegiel', a - 0.4, b_ + 0.4, -t / 2, t / 2, z + 0.5 + H, z + 1.0 + H)


def floor_boards(x0, x1, y0, y1, za, zb, seed, along='x', miss=0.15, m=('deski', 'drewno', 'wegiel2')):
    """What is left of an upper floor: joists from the wall (height za at x0) down to where the other end came to rest
    (zb at x1), boards across them, uneven, burnt short at the open end."""
    rr = random.Random(seed)
    n = max(2, round((y1 - y0) / 2.4) + 1)
    for k in range(n):
        y = y0 + 0.35 + k * (y1 - y0 - 0.7) / (n - 1)
        e = rr.uniform(0.0, 0.5)
        beam('belki' if k % 2 else 'wegiel', (x0 - 0.5, y, za - 0.35), (x1 + e, y, zb - 0.35 + (zb - za) * e / (x1 - x0)), 0.5, 0.42)
    L = x1 - x0
    w = 1.15
    q = int(L / w)
    for k in range(q):
        if rr.random() < miss:
            continue
        u = (k + 0.5) / q
        x, z = x0 + L * u, za + (zb - za) * u
        burnt = u > 0.7
        a = y0 + (rr.uniform(0, 1.6) if burnt else rr.uniform(-0.1, 0.4))
        b_ = y1 - (rr.uniform(0, 2.2) if burnt else rr.uniform(-0.1, 0.5))
        ang = math.atan2(zb - za, L)
        box(m[2] if burnt else m[rr.randrange(2)], (x, (a + b_) / 2, z + rr.uniform(-0.05, 0.06)),
            (w * 0.92, b_ - a, 0.2), (0, -ang, 0))


def roof_side(x0, x1, ridge, eave, n, seed, full=1.0, patches=()):
    """One burnt roof slope: whole rafters only, all parallel, each from the ridge (y, z) to the wall plate (y, z);
    `patches`: (i, j, f0, f1) boards with shingles left on rafters i..j between the fractions f0..f1 of the slope."""
    rr = random.Random(seed)
    (yr, zr), (ye, ze) = ridge, eave
    xs = [x0 + k * (x1 - x0) / (n - 1) for k in range(n)]
    keep = set(range(n)) if full >= 1 else {k for k in range(n) if rr.random() < full} | {p for q in patches for p in q[:2]}
    ov = 0.09    # the feet run past the plate
    for k in keep:
        beam('wegiel' if k % 2 else 'belki', (xs[k], yr, zr), (xs[k], ye + (ye - yr) * ov, ze + (ze - zr) * ov), 0.5, 0.42)
    d = Vector((0, ye - yr, ze - zr))
    nrm = Vector((0, -(ze - zr), (ye - yr))).normalized()
    if nrm.z < 0:
        nrm = -nrm
    for i, j, f0, f1 in patches:
        rows = max(1, round((f1 - f0) * d.length / 1.5))
        for r in range(rows):
            a, b_ = f0 + (f1 - f0) * r / rows, f0 + (f1 - f0) * (r + 1.12) / rows
            e0 = rr.uniform(-0.3, 0.5) if rows > 1 else 0
            e1 = rr.uniform(-0.6, 0.4)
            pts = []
            for f, up in ((a, 0.3), (b_, 0.5)):
                c = Vector((0, yr, zr)) + d * f
                for x in (xs[i] - 0.4 - e0, xs[j] + 0.4 + e1):
                    for h in (0.24, up + 0.14):
                        p = c + nrm * h
                        pts.append((x, p.y, p.z))
            hull('gont' if rr.random() < 0.65 else 'gont2', pts)


def stack(x, y, z0, h, w=1.5, d=1.2, seed=0, m='cegla', broken=True):
    """A brick chimney shaft tapering a little, soot at its mouth, one corner of the cap gone."""
    rr = random.Random(seed)
    ramp = RAMPS[m]
    zs = [z0]
    while zs[-1] < z0 + h - 2.2:
        zs.append(zs[-1] + rr.uniform(2.0, 3.2))
    zs.append(z0 + h)
    for a, b_ in zip(zs, zs[1:]):
        ka, kb = 1 - 0.14 * (a - z0) / h, 1 - 0.14 * (b_ - z0) / h
        u = (b_ - z0) / h
        hull(ramp[4] if u > 0.99 else ramp[3] if u > 0.8 else ramp[2] if u > 0.6 else ramp[rr.randrange(2)],
             [(x + sx * w * k, y + sy * d * k, zz) for sx in (-1, 1) for sy in (-1, 1) for k, zz in ((ka, a), (kb, b_))])
    zt = z0 + h
    boxr(ramp[3], x - w * 1.12, x + w * 1.12, y - d * 1.12, y + d * 1.12, zt - 1.4, zt - 0.8)
    if broken:
        boxr('sadza', x - w * 0.86, x - w * 0.1, y - d * 0.86, y + d * 0.86, zt, zt + 0.8)
        boxr('osmal', x - w * 0.86, x + w * 0.86, y + d * 0.2, y + d * 0.86, zt, zt + 1.4)
    else:
        boxr('osmal', x - w * 1.1, x + w * 1.1, y - d * 1.1, y + d * 1.1, zt, zt + 0.6)


def heap(c, r, seed, n=7, ms=('kamien', 'kamien2', 'kamien3', 'osmal'), h=0.35):
    """Fallen blocks lying on a low mound (every block's foot inside it)."""
    rr = random.Random(seed)
    x, y, z = c
    pts = []
    for i in range(7):
        a = 2 * math.pi * i / 7
        k = rr.uniform(0.85, 1.15) * r
        pts.append((x + k * math.cos(a), y + k * math.sin(a), z - 0.4))
        pts.append((x + 0.5 * k * math.cos(a + 0.3), y + 0.5 * k * math.sin(a + 0.3), z + r * h * rr.uniform(0.6, 0.9)))
    pts.append((x, y, z + r * h))
    hull('popiol2' if seed % 2 else 'kamien2', pts)
    n = max(4, round(n * 0.75))
    for k in range(n):
        a = 2.4 * k + rr.uniform(-0.4, 0.4)
        d = rr.uniform(0.15, 1.0) * r
        s = 1.15 * rr.uniform(0.7, 1.35) * min(1.0, 0.55 + r * 0.12)
        zz = z + max(0.0, 1 - d / (r * 1.05)) * r * h
        box(ms[rr.randrange(len(ms))], (x + d * math.cos(a), y + d * math.sin(a), zz + s * 0.18),
            (s * rr.uniform(1.2, 1.8), s, s * 0.75), (rr.uniform(-0.25, 0.25), rr.uniform(-0.25, 0.25), rr.uniform(0, 3)), bottom=False)


def bank(c, L, W, h, rz, seed, m='popiol'):
    """Ash blown against a wall: a long low wedge, its back (+y) in the wall, uneven crest."""
    rr = random.Random(seed)
    n = 5
    with place(c, rz=rz):
        for k in range(n):
            u0, u1 = -L + 2 * L * k / n, -L + 2 * L * (k + 1) / n

            def sec(u, q):
                e = max(0.0, 1 - (u / L) ** 2)
                j = 0.85 + 0.3 * abs(math.sin(q * 1.9 + seed))
                return h * e * j, W * (0.35 + 0.65 * e) * j
            (ha, wa), (hb, wb) = sec(u0, k), sec(u1, k + 1)
            hull(m, [(u0, 0.0, -0.3), (u1, 0.0, -0.3), (u0, 0.0, ha), (u1, 0.0, hb), (u0, -wa * 0.4, ha * 0.62), (u1, -wb * 0.4, hb * 0.62),
                     (u0, -wa, -0.25), (u1, -wb, -0.25)])


def beam_heap(c, rz, seed, n=4, L=6.0):
    """Charred roof timbers lying side by side, one on two others."""
    rr = random.Random(seed)
    with place(c, rz=rz):
        for k in range(n):
            y = (k - (n - 1) / 2) * 0.85
            l0, l1 = rr.uniform(0.7, 1) * L / 2, rr.uniform(0.6, 1) * L / 2
            beam('wegiel' if k % 2 else 'belki', (-l0, y, 0.2), (l1, y + rr.uniform(-0.2, 0.2), 0.25), 0.55)
        beam('wegiel2', (-L * 0.3, -0.3, 0.7), (L * 0.36, 0.35, 0.78), 0.5)
