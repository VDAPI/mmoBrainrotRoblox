"""Shared Blender kit for team art scripts: mesh helpers, masonry, banners, lanterns, fire, materials.
Copied from art/zespol/miasto/koszary/build.py (city thread, v4, owner 100/100) so the arena matches its look.
Everything builds into one bmesh `bm`; faces carry a material index from MATS (name -> Roblox material)."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

# ------------------------------------------------------------------------------------------------------- materials
# name: (hex sRGB, roughness, metallic, emission strength, Roblox material). Palette: docs/wyglad/STYL.md.
MATS = {
    'fuga': ('#45433F', 0.97, 0.0, 0, 'Slate'),  # mortar behind the blocks
    'kamien': ('#8E8C88', 0.92, 0.0, 0, 'Slate'),
    'kamien_ciemny': ('#5E5C59', 0.94, 0.0, 0, 'Slate'),
    'kamien_jasny': ('#A7A49D', 0.9, 0.0, 0, 'Slate'),
    'kamien_sadza': ('#3A3936', 0.97, 0.0, 0, 'Slate'),
    'plyty': ('#76736E', 0.92, 0.0, 0, 'Slate'),
    'plyty_jasne': ('#8C8982', 0.9, 0.0, 0, 'Slate'),
    'dach': ('#343B47', 0.78, 0.0, 0, 'Slate'),
    'dach_b': ('#2D333E', 0.8, 0.0, 0, 'Slate'),
    'dach_listwy': ('#252A33', 0.85, 0.0, 0, 'Slate'),
    'drewno': ('#3B2A1F', 0.88, 0.0, 0, 'Wood'),
    'deski': ('#2E2017', 0.9, 0.0, 0, 'WoodPlanks'),
    'okiennice': ('#2F4652', 0.88, 0.0, 0, 'WoodPlanks'),
    'metal': ('#1E1E22', 0.55, 0.6, 0, 'SmoothPlastic'),
    'sztandar': ('#1E2A44', 0.95, 0.0, 0, 'Fabric'),
    'sztandar_brud': ('#191D27', 0.97, 0.0, 0, 'Fabric'),
    'sztandar_kraj': ('#55282A', 0.95, 0.0, 0, 'Fabric'),
    'zloto': ('#C9A050', 0.45, 0.8, 0, 'SmoothPlastic'),
    'braz': ('#4A4D52', 0.55, 0.35, 0, 'Metal'),  # dark weathered iron-bronze
    'patyna': ('#55625D', 0.85, 0.15, 0, 'CorrodedMetal'),  # only a light grey-green bloom on top faces
    'szklo': ('#1A1C23', 0.4, 0.0, 0, 'SmoothPlastic'),
    'okna': ('#FFB35C', 0.6, 0.0, 7.0, 'Neon'),
    'zar': ('#FF7A30', 0.9, 0.0, 1.8, 'Neon'),
    'ogien': ('#FF9A45', 0.9, 0.0, 1.3, 'Neon'),
    'piasek': ('#A79E86', 1.0, 0.0, 0, 'Sand'),
    'sloma': ('#8C7650', 0.97, 0.0, 0, 'Fabric'),
    'plotno': ('#6E6556', 0.97, 0.0, 0, 'Fabric'),
    'mech': ('#3F5B33', 1.0, 0.0, 0, 'Grass'),
    'ziemia': ('#5F5242', 1.0, 0.0, 0, 'Ground'),
    'skala': ('#5C6168', 0.95, 0.0, 0, 'Rock'),
    'skala_ciemna': ('#4E545B', 0.95, 0.0, 0, 'Basalt'),
    'marmur': ('#C8C3B8', 0.6, 0.0, 0, 'Marble'),
    'marmur_ciemny': ('#9E998F', 0.7, 0.0, 0, 'Marble'),
    'kamien_cieply': ('#9C9387', 0.92, 0.0, 0, 'Limestone'),
    'kamien_cieply_j': ('#B5AC9E', 0.9, 0.0, 0, 'Limestone'),
    'mozaika_a': ('#6F7C93', 0.85, 0.0, 0, 'Slate'),
    'mozaika_b': ('#8A5A3C', 0.85, 0.0, 0, 'Slate'),
    'witraz': ('#4A70B0', 0.5, 0.0, 1.5, 'Neon'),
    'witraz_b': ('#D88A3E', 0.5, 0.0, 2.2, 'Neon'),
}
MAT_IDX = {n: i for i, n in enumerate(MATS)}

bm = bmesh.new()


def _faces_of(verts):
    return {f for v in verts for f in v.link_faces}


def _paint(verts, mat, smooth=False):
    i = MAT_IDX[mat]
    for f in _faces_of(verts):
        f.material_index = i
        f.smooth = smooth
    return verts


def T(x=0.0, y=0.0, z=0.0):
    return Matrix.Translation((x, y, z))


def R(deg, axis):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def S(x, y, z):
    m = Matrix.Identity(4)
    m[0][0], m[1][1], m[2][2] = x, y, z
    return m


I4 = Matrix.Identity(4)


def box(c, s, mat, M=I4, rot=None):
    m = M @ T(*c)
    if rot:
        for deg, ax in (rot if isinstance(rot[0], tuple) else [rot]):
            m = m @ R(deg, ax)
    m = m @ S(*s)
    vs = bmesh.ops.create_cube(bm, size=1.0, matrix=m)['verts']
    return _paint(vs, mat)


def block(M, u0, u1, z0, z1, y0, y1, mat, back=False, bottom=True, sides=True, top=True):
    """Axis box in frame M (x along the wall, y outwards, z up) without the back face (y0) unless asked.
    sides=False keeps only the front and the top (wall blocks: the 0.2 joints show the mortar behind)."""
    p = [M @ Vector(v) for v in ((u0, y0, z0), (u1, y0, z0), (u1, y1, z0), (u0, y1, z0),
                                 (u0, y0, z1), (u1, y0, z1), (u1, y1, z1), (u0, y1, z1))]
    v = [bm.verts.new(q) for q in p]
    fs = [(v[3], v[2], v[6], v[7])]
    if top:
        fs.append((v[4], v[7], v[6], v[5]))
    if sides:
        fs += [(v[0], v[3], v[7], v[4]), (v[2], v[1], v[5], v[6])]
    if bottom:
        fs.append((v[0], v[1], v[2], v[3]))
    if back:
        fs.append((v[1], v[0], v[4], v[5]))
    for f in fs:
        bm.faces.new(f)
    return _paint(v, mat)


def cyl(c, r1, r2, h, mat, seg=12, M=I4, smooth=False, rot=None):
    m = M @ T(*c)
    if rot:
        m = m @ R(*rot)
    m = m @ T(0, 0, h / 2)
    vs = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=h,
                               matrix=m)['verts']
    return _paint(vs, mat, smooth)


def limb(a, b, r1, r2, mat, seg=8, M=I4, smooth=True, twist=0.0):
    a, b = Vector(a), Vector(b)
    d = b - a
    q = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    m = M @ T(*((a + b) / 2)) @ q @ R(twist, 'Z')
    vs = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2,
                               depth=d.length, matrix=m)['verts']
    return _paint(vs, mat, smooth)


def ball(c, r, mat, M=I4, sc=(1, 1, 1), u=10, v=6, smooth=True):
    m = M @ T(*c) @ S(*sc)
    vs = bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r, matrix=m)['verts']
    return _paint(vs, mat, smooth)


def rock(c, r, mat, sc=(1, 1, 1), seed=0, sub=1):
    """Faceted boulder: icosphere with jittered vertices."""
    rr = random.Random(seed)
    m = T(*c) @ R(rr.uniform(0, 360), 'Z') @ S(*sc)
    vs = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r, matrix=m)['verts']
    for v in vs:
        v.co += Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-0.6, 0.6))) * r * 0.18
    return _paint(vs, mat)


def prism(pts, depth, mat, M=I4, y0=None, smooth=False, back=True, sides=True):
    """2D outline `pts` in local XZ extruded along local Y (centred on y=0, or from y0 to y0+depth)."""
    ya = -depth / 2 if y0 is None else y0
    yb = ya + depth
    fa = [bm.verts.new(M @ Vector((x, ya, z))) for x, z in pts]
    fb = [bm.verts.new(M @ Vector((x, yb, z))) for x, z in pts]
    if back:
        bm.faces.new(fa)
    bm.faces.new(list(reversed(fb)))
    n = len(pts)
    for i in range(n if sides else 0):
        j = (i + 1) % n
        bm.faces.new((fa[i], fb[i], fb[j], fa[j]))
    if not sides and not back:
        for v in fa:
            bm.verts.remove(v)
        fa = []
    return _paint(fa + fb, mat, smooth)


def arch_pts(w, spring, ring, seg=8):
    ri, ro = w / 2, w / 2 + ring
    pts = [(-ro, 0.0)]
    pts += [(ro * math.cos(math.pi - math.pi * k / seg), spring + ro * math.sin(math.pi - math.pi * k / seg))
            for k in range(seg + 1)]
    pts += [(ro, 0.0), (ri, 0.0)]
    pts += [(ri * math.cos(math.pi * k / seg), spring + ri * math.sin(math.pi * k / seg)) for k in range(seg + 1)]
    pts += [(-ri, 0.0)]
    return pts


def opening_pts(w, spring, seg=8):
    r = w / 2
    return [(r, 0.0)] + [(r * math.cos(math.pi * k / seg), spring + r * math.sin(math.pi * k / seg))
                         for k in range(seg + 1)] + [(-r, 0.0)]


def sheet(P, nu, nv, th, mat, smooth=True):
    """Closed cloth slab: P(u, v) -> Vector on the front surface, thickness `th` towards the back normal."""
    eps = 1e-3
    front, back = [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu, j / nv
            p = P(u, v)
            du = P(min(u + eps, 1), v) - P(max(u - eps, 0), v)
            dv = P(u, min(v + eps, 1)) - P(u, max(v - eps, 0))
            n = du.cross(dv).normalized()
            front.append(bm.verts.new(p))
            back.append(bm.verts.new(p + n * th))
    idx = lambda i, j: j * (nu + 1) + i
    for j in range(nv):
        for i in range(nu):
            a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            bm.faces.new((front[a], front[b], front[c], front[d]))
            bm.faces.new((back[d], back[c], back[b], back[a]))
    rim = [idx(i, 0) for i in range(nu)] + [idx(nu, j) for j in range(nv)] + \
          [idx(i, nv) for i in range(nu, 0, -1)] + [idx(0, j) for j in range(nv, 0, -1)]
    for k in range(len(rim)):
        a, b = rim[k], rim[(k + 1) % len(rim)]
        bm.faces.new((front[a], back[a], back[b], front[b]))
    return _paint(front + back, mat, smooth)


def frame(origin, t, n):
    """Facade frame: local x along the wall (t), local y outwards (n), z up; origin on the wall surface."""
    t, n = Vector(t).normalized(), Vector(n).normalized()
    m = Matrix.Identity(4)
    for r in range(3):
        m[r][0], m[r][1], m[r][2], m[r][3] = t[r], n[r], (0, 0, 1)[r], origin[r]
    return m


# ------------------------------------------------------------------------------------------------------ masonry

GAP = 0.2


def ashlar(M, L, z0, z1, holes=(), extent=None, size=(3.2, 1.7), seed=0, depth=0.22, light=0.2, dark=0.25,
           quoins=True, moss=0.12, keep=1.0, tops=True):
    """Coursed blocks in three stone tones over the mortar-coloured wall, clipped around `holes` (u0, u1, z0, z1)
    and to `extent(z) -> (a, b)` (gables). Lower courses darker, quoins at the wall ends, moss at the foot."""
    r = random.Random(seed)
    qa, qb = (quoins, quoins) if isinstance(quoins, bool) else quoins
    z = z0
    course = 0
    while z < z1 - 0.35:
        ch = size[1] * r.uniform(0.85, 1.15)
        if z1 - (z + ch) < 0.7:
            ch = z1 - z
        za, zb = z, z + ch
        a, b = (0.0, L) if extent is None else extent(zb)
        if b - a < 0.9:
            break
        free = [(a, b)]
        for (h0, h1, hz0, hz1) in holes:
            if hz0 < zb - 0.05 and hz1 > za + 0.05:
                nxt = []
                for (s0, s1) in free:
                    if h1 <= s0 or h0 >= s1:
                        nxt.append((s0, s1))
                        continue
                    if h0 - s0 > 0.5:
                        nxt.append((s0, h0))
                    if s1 - h1 > 0.5:
                        nxt.append((h1, s1))
                free = nxt
        low = z < z0 + 2.2
        for (s0, s1) in free:
            u = s0
            first = True
            while u < s1 - 0.3:
                bl = size[0] * r.uniform(0.65, 1.3)
                if first and course % 2:
                    bl *= 0.55
                first = False
                e = min(u + bl, s1)
                if s1 - e < 0.9:
                    e = s1
                corner = extent is None and ((qa and u < 0.01) or (qb and e > L - 0.01))
                if not corner and r.random() > keep:
                    u = e
                    continue
                if corner:
                    mat = 'kamien_jasny' if course % 2 == 0 else 'kamien'
                    d = depth + 0.12
                else:
                    q = r.random()
                    pd = dark + (0.3 if low else 0.0)
                    mat = 'kamien_ciemny' if q < pd else ('kamien_jasny' if q < pd + light else 'kamien')
                    d = depth * r.uniform(0.6, 1.25)
                block(M, u + GAP / 2, e - GAP / 2, za + GAP / 2, zb - GAP / 2, 0.0, d, mat, bottom=False,
                      sides=corner, top=tops or corner)
                if low and course == 0 and r.random() < moss:
                    block(M, u + GAP / 2 + 0.2, e - GAP / 2 - r.uniform(0.2, 1.0), za + GAP / 2, za + 0.55, d,
                          d + 0.08, 'mech', bottom=False)
                u = e
        z = zb
        course += 1


def voussoir_arch(M, w, spring, ring=0.9, n=9, depth=0.6, y0=0.0, mats=('kamien_jasny', 'kamien')):
    """Semicircular arch of wedge stones (klince) with a larger, protruding keystone."""
    ri = w / 2
    g = 0.035
    for k in range(n):
        a0 = math.pi * k / n + g
        a1 = math.pi * (k + 1) / n - g
        key = k == n // 2
        ro = ri + ring + (0.45 if key else 0.0)
        pts = [(ri * math.cos(a0), spring + ri * math.sin(a0)), (ro * math.cos(a0), spring + ro * math.sin(a0)),
               (ro * math.cos(a1), spring + ro * math.sin(a1)), (ri * math.cos(a1), spring + ri * math.sin(a1))]
        prism(list(reversed(pts)), depth + (0.25 if key else 0.0), 'kamien_jasny' if key else mats[k % 2], M,
              y0=y0, back=False)


def merlon(M, u, z, w=1.6, h=1.9, d=1.2, slit=False):
    slit = False  # budget: slits only read up close
    """Merlon with a gabled coping cap (daszek) and a drip slab."""
    box((u, 0, z + h / 2), (w, d, h), 'kamien', M)
    cap = M @ T(u, 0, 0) @ R(90, 'Z')
    prism([(-(d + 0.3) / 2, z + h), ((d + 0.3) / 2, z + h), (0, z + h + 0.65)], w + 0.3,
          'kamien_ciemny', cap)
    if slit:
        box((u, -d / 2 - 0.02, z + h * 0.45), (0.3, 0.1, h * 0.55), 'kamien_sadza', M)


def parapet(M, L, z, h=1.3, d=1.2, w=1.6, gap=1.1, merlon_h=1.9):
    """Low wall with a coping and capped merlons; M local x along the wall, y outwards, z = walk level."""
    box((L / 2, 0, z + h / 2), (L, d, h), 'kamien', M)
    box((L / 2, 0, z + h + 0.1), (L + 0.2, d + 0.35, 0.2), 'kamien_jasny', M)
    k = int((L + gap) // (w + gap))
    span = k * w + (k - 1) * gap
    u0 = (L - span) / 2 + w / 2
    for i in range(k):
        merlon(M, u0 + i * (w + gap), z + h + 0.2, w, merlon_h, d, slit=(i % 2 == 1))


# ------------------------------------------------------------------------------------------------------ cloth, signs

SHIELD = [(-1.0, 1.0), (1.0, 1.0), (1.0, 0.15), (0.75, -0.5), (0.0, -1.15), (-0.75, -0.5), (-1.0, 0.15)]


def emblem(M, size, depth=0.14, field='sztandar_kraj', charge='zloto'):
    """Warrior's arms: a heater shield with an upright sword, in local XZ, front towards local -Y."""
    prism([(x * size, z * size) for x, z in SHIELD], depth, field, M)
    S2 = M @ T(0, -depth * 0.7, 0)
    box((0, 0, -0.1 * size), (0.18 * size, depth * 0.4, 1.6 * size), charge, S2)
    box((0, 0, 0.42 * size), (0.85 * size, depth * 0.4, 0.16 * size), charge, S2)


def banner(top, t, n, w, h, seed=0.0, arms=True):
    """Navy banner with a dirty lower hem and an oxblood edge, iron rod, swallowtail, Warrior's arms."""
    t, n = Vector(t).normalized(), Vector(n).normalized()
    top = Vector(top)
    up = Vector((0, 0, 1))

    def P(u, v):
        x = (u - 0.5) * w
        z = -v * h
        if v > 0.86:
            k = (v - 0.86) / 0.14
            z += (1 - abs(u - 0.5) * 2) * k * 0.14 * h
        wave = math.sin(u * math.pi * 2 + seed) * 0.1 * w * (0.3 + v) + math.sin(v * 5 + seed) * 0.04 * w
        return top + t * x + n * (0.2 + wave * 0.5) + up * z

    sheet(lambda u, v: P(u, v * 0.8), 2, 4, 0.12, 'sztandar')
    sheet(lambda u, v: P(u, 0.8 + v * 0.2), 3, 1, 0.12, 'sztandar_brud')
    sheet(lambda u, v: P(u, 0.06 + v * 0.05) + n * 0.04, 3, 1, 0.05, 'sztandar_kraj')  # oxblood band under the rod
    limb(top - t * (w / 2 + 0.5) + n * 0.2, top + t * (w / 2 + 0.5) + n * 0.2, 0.12, 0.12, 'metal', seg=6)
    c = P(0.5, 0.38)
    if arms:
        emblem(frame(c + n * 0.22, -t, -n), w * 0.24, 0.12)


def lantern(M, u, z):
    """Wall lantern on an iron bracket (front towards local +y)."""
    box((u, 0.5, z + 0.9), (0.18, 1.0, 0.18), 'metal', M)
    box((u, 1.0, z + 0.25), (0.1, 0.1, 1.2), 'metal', M)
    box((u, 1.0, z - 0.3), (0.6, 0.6, 0.15), 'metal', M)
    box((u, 1.0, z + 0.05), (0.42, 0.42, 0.55), 'okna', M)
    cyl((0, 0, 0), 0.5, 0.05, 0.45, 'metal', seg=4, M=M @ T(u, 1.0, z + 0.33) @ R(45, 'Z'))


# ------------------------------------------------------------------------------------------------------ facades

H1, H2 = 8.5, 16.0  # upper floor line, eaves (wall top)


def window(M, u, sill, w, h, lit, shutters=None):
    if shutters is None:
        shutters = sill < 5.0  # shutters on the ground floor only
    spring = h - w / 2
    m = M @ T(u, 0, sill)
    prism(opening_pts(w, spring, seg=3), 0.1, 'okna' if lit else 'szklo', m, y0=0.0, back=False, sides=False)
    block(m, -0.08, 0.08, 0.0, h, 0.1, 0.24, 'drewno', bottom=False)
    block(m, -w / 2, w / 2, spring - 0.38, spring - 0.22, 0.1, 0.24, 'drewno', bottom=False, sides=False)
    prism(arch_pts(w, spring, 0.42, seg=3), 0.5, 'kamien_jasny', m, y0=0.0, back=False)
    block(m, -w / 2 - 0.55, w / 2 + 0.55, -0.4, -0.04, 0.0, 0.7, 'kamien_jasny')
    if shutters:
        for s in (-1, 1):
            u0, u1 = sorted((s * (w / 2 + 0.55), s * (w / 2 + 0.55 + w * 0.5)))
            block(m, u0, u1, 0.1, spring + 0.2, 0.25, 0.42, 'okiennice')
    return (u - w / 2 - (1.6 + w * 0.5 if shutters else 0.5), u + w / 2 + (1.6 + w * 0.5 if shutters else 0.5),
            sill - 0.45, sill + h + 0.5)


def door(M, u, w=3.8, h=6.8, lamp=True, lit=False, leaf=True):
    spring = h - w / 2
    m = M @ T(u, 0, 0)
    if leaf:
        prism(opening_pts(w, spring), 0.2, 'okna' if lit else 'deski', m, y0=0.0, back=False, sides=False)
    if leaf and not lit:  # iron straps (the planks come from the WoodPlanks material)
        for zz in (spring * 0.25, spring * 0.75):
            block(m, -w * 0.46, w * 0.46, zz - 0.11, zz + 0.11, 0.2, 0.3, 'metal', bottom=False)
    for s in (-1, 1):  # jamb stones, alternately long and short
        zz = 0.0
        k = 0
        while zz < spring - 0.2:
            hh = min(1.3, spring - zz)
            wide = 1.15 if k % 2 == 0 else 0.75
            u0 = s * w / 2
            block(m, min(u0, u0 + s * wide), max(u0, u0 + s * wide), zz + 0.05, zz + hh - 0.05, 0.0, 0.62,
                  'kamien_jasny' if k % 2 == 0 else 'kamien')
            zz += hh
            k += 1
    voussoir_arch(m, w, spring, ring=1.0, n=9, depth=0.62)
    box((0, 0.9, 0.12), (w + 2.4, 1.8, 0.24), 'kamien_jasny', m)
    if lamp:
        lantern(M, u + w / 2 + 1.7, spring + 0.3)
    return (u - w / 2 - 1.3, u + w / 2 + (2.3 if lamp else 1.3), -1.0, spring + w / 2 + 1.6)


def facade(origin, t, n, L, items, seed, H=H2, size=(4.4, 2.1), courses=True, light=0.2, keep=1.0, tops=True):
    """items: ('w', u, lit_ground, lit_upper) / ('d', u) / ('dw', u, lit_upper) / ('s', u) slits / ('W', u, sill, w, h, lit)."""

FIRES = []

def V(x, y, z):
    return Vector((x, y, z))


def flame_drop(c, r, h, mat, M=I4, lean=(0.0, 0.0), u=7, v=5):
    """Soft teardrop: round belly, rounded tip leaning a little (flame tongue / cloth weight)."""
    vs = bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0, matrix=I4)['verts']
    for q in vs:
        x, y, z = q.co
        t = (z + 1.0) / 2.0
        k = 1.0 - 0.72 * max(0.0, z) ** 1.3
        q.co = M @ Vector((c[0] + x * r * k + lean[0] * t * t, c[1] + y * r * k + lean[1] * t * t, c[2] + t * h))
    return _paint(vs, mat, smooth=True)



def fire_basket(x, y, h=4.4, z0=0.0):
    FIRES.append((x, y, z0 + h + 1.2))
    M = T(x, y, z0)
    cyl((0, 0, 0), 1.2, 1.0, 0.5, 'kamien_ciemny', seg=6, M=M)
    for k in range(3):
        a = 2 * math.pi * k / 3
        limb((math.cos(a) * 1.0, math.sin(a) * 1.0, 0.5), (math.cos(a) * 0.4, math.sin(a) * 0.4, h - 1.3), 0.12, 0.1,
             'metal', seg=3, M=M, smooth=False)
    cyl((0, 0, h - 1.4), 0.6, 1.6, 1.4, 'metal', seg=8, M=M)
    cyl((0, 0, h - 0.1), 1.65, 1.65, 0.18, 'metal', seg=8, M=M)
    ball((0, 0, h - 0.15), 1.35, 'zar', M=M, sc=(1, 1, 0.32), u=8, v=3)  # low bed of embers
    r = random.Random(int(x * 10 + y))
    flame_drop((0, 0, h - 0.1), 0.62, 1.9, 'ogien', M, lean=(r.uniform(-0.2, 0.2), r.uniform(-0.2, 0.2)), u=6, v=4)
    for k in range(2):  # small soft tongues beside the middle one
        a = 2 * math.pi * k / 2 + r.uniform(-0.4, 0.4)
        d = r.uniform(0.55, 0.8)
        flame_drop((math.cos(a) * d, math.sin(a) * d, h - 0.15), 0.38, r.uniform(0.9, 1.3), 'ogien', M,
                   lean=(math.cos(a) * 0.15, math.sin(a) * 0.15), u=5, v=3)



def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexlin(h):
    h = h.lstrip('#')
    return [lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)] + [1.0]


def make_material(name, hexc, rough, metal, emit):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    col = hexlin(hexc)
    p.inputs['Base Color'].default_value = col
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = col
        p.inputs['Emission Strength'].default_value = emit
    m.diffuse_color = col
    return m


def look_at(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def haze_material(name, hexc, rough=0.95, dist=420.0, haze='#45577A', haze_strength=1.0):
    """Scenery material that fades into the horizon colour with distance (cheap aerial perspective)."""
    m = make_material(name, hexc, rough, 0, 0)
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    out = nt.nodes['Material Output']
    camd = nt.nodes.new('ShaderNodeCameraData')
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = -1.0 / dist
    ex = nt.nodes.new('ShaderNodeMath')
    ex.operation = 'EXPONENT'
    inv = nt.nodes.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = hexlin(haze)
    em.inputs['Strength'].default_value = haze_strength
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(camd.outputs['View Distance'], mul.inputs[0])
    nt.links.new(mul.outputs[0], ex.inputs[0])
    nt.links.new(ex.outputs[0], inv.inputs[1])
    nt.links.new(inv.outputs[0], mix.inputs[0])
    nt.links.new(p.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return m


