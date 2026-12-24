"""Lantern geometry copied from art/zespol/miasto/latarnia/build.py (miasto.latarnia v01, critic 4.8), only with fewer
steps in the scrolls (v3), so the plaza uses the same city lanterns (a = street post, b = stone bollard). Kit = one bmesh per Roblox material."""
import math
from mathutils import Matrix, Vector


def lathe(bm, prof, n=8, c=(0, 0), rot=None, cap0=True, cap1=True, mat=None):
    """Revolve a profile [(r, z), ...]; r == 0 -> pole. n = 4 with rot 45 deg gives square sections,
    then r is the half width (converted to the corner radius)."""
    if rot is None:
        rot = math.pi / n
    k = 1 / math.cos(math.pi / n) if n == 4 else 1.0
    rings = []
    for r, z in prof:
        if r <= 1e-6:
            rings.append([bm.verts.new((c[0], c[1], z))])
        else:
            ring = []
            for i in range(n):
                a = rot + 2 * math.pi * i / n
                ring.append(bm.verts.new((c[0] + r * k * math.cos(a), c[1] + r * k * math.sin(a), z)))
            rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        if len(r0) == 1 and len(r1) == 1:
            continue
        for i in range(n):
            j = (i + 1) % n
            if len(r0) == 1:
                bm.faces.new((r0[0], r1[i], r1[j])[::-1])
            elif len(r1) == 1:
                bm.faces.new((r0[i], r0[j], r1[0]))
            else:
                bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    if cap0 and len(rings[0]) > 1:
        bm.faces.new(rings[0][::-1])
    if cap1 and len(rings[-1]) > 1:
        bm.faces.new(rings[-1])
    if mat is not None:
        for v in [v for r in rings for v in r]:
            v.co = mat @ v.co


def chamfer_box(bm, center, size, ch=0.0, rotz=0.0, drop_bottom=False):
    """Box with 45-degree chamfered vertical and top edges (cheap: built as a square lathe)."""
    sx, sy, sz = size
    x0, y0, z0 = center[0], center[1], center[2] - sz / 2
    hx, hy = sx / 2, sy / 2
    pts = []
    # bottom ring, top-chamfer ring, top inset ring
    def ring(dx, dy, z, c):
        # octagon-ish rectangle with corner cut c
        return [(dx - c, -dy, z), (dx, -dy + c, z), (dx, dy - c, z), (dx - c, dy, z),
                (-dx + c, dy, z), (-dx, dy - c, z), (-dx, -dy + c, z), (-dx + c, -dy, z)]
    rs = [ring(hx, hy, z0, ch), ring(hx, hy, z0 + sz - ch, ch), ring(hx - ch, hy - ch, z0 + sz, ch * 0.6)]
    rm = Matrix.Rotation(rotz, 3, 'Z')
    vrings = [[bm.verts.new(Vector((x0, y0, 0)) + rm @ Vector(p)) for p in r] for r in rs]
    for r0, r1 in zip(vrings, vrings[1:]):
        for i in range(8):
            j = (i + 1) % 8
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(vrings[-1])
    if not drop_bottom:
        bm.faces.new(vrings[0][::-1])


def cuboid(bm, center, size, rotz=0.0, rot=None, skip=()):
    """Plain box; skip = face names to omit ('top', 'bottom')."""
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    m = rot if rot is not None else Matrix.Rotation(rotz, 3, 'Z')
    c = Vector(center)
    p = [c + m @ Vector((sx * hx, sy * hy, sz * hz)) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
    v = [bm.verts.new(q) for q in p]
    F = {'bottom': (0, 2, 3, 1), 'top': (4, 5, 7, 6), 'front': (0, 1, 5, 4), 'back': (2, 6, 7, 3),
         'left': (0, 4, 6, 2), 'right': (1, 3, 7, 5)}
    for k, idx in F.items():
        if k not in skip:
            bm.faces.new([v[i] for i in idx])


def tube(bm, pts, r, sides=4, normal=Vector((0, 1, 0)), cap0=True, cap1=True, taper=None):
    """Square/n-gon tube along a planar polyline (plane normal = `normal`)."""
    rings = []
    N = len(pts)
    for i, p in enumerate(pts):
        p = Vector(p)
        if i == 0:
            t = Vector(pts[1]) - p
        elif i == N - 1:
            t = p - Vector(pts[-2])
        else:
            t = Vector(pts[i + 1]) - Vector(pts[i - 1])
        t.normalize()
        b = t.cross(normal).normalized()
        rr = r * (taper(i / (N - 1)) if taper else 1.0)
        ring = []
        for s in range(sides):
            a = math.pi / sides + 2 * math.pi * s / sides
            ring.append(bm.verts.new(p + (b * math.cos(a) + normal * math.sin(a)) * rr))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for s in range(sides):
            q = (s + 1) % sides
            bm.faces.new((r0[s], r0[q], r1[q], r1[s]))
    if cap0:
        bm.faces.new(rings[0][::-1])
    if cap1:
        bm.faces.new(rings[-1])


def spiral(center, r0, a0, sweep, r1, steps, cw=True):
    """Log spiral in XZ plane: start radius r0 at angle a0 (rad), sweep (rad) down to radius r1."""
    k = math.log(r0 / r1) / sweep
    out = []
    for i in range(steps + 1):
        s = sweep * i / steps
        a = a0 - s if cw else a0 + s
        r = r0 * math.exp(-k * s)
        out.append((center[0] + r * math.cos(a), 0.0, center[1] + r * math.sin(a)))
    return out


def ring_link(bm, center, R, r, axis='X', vertical=True, seg=6, sides=3):
    """Small torus (chain link / hook) standing vertical; plane XZ (axis='Y' normal) or YZ."""
    verts = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        ring = []
        for j in range(sides):
            b = 2 * math.pi * j / sides
            d = R + r * math.cos(b)
            # link is elongated vertically (1.5x)
            x, z, y = d * math.cos(a), d * math.sin(a) * 1.5, r * math.sin(b)
            if axis == 'X':
                x, y = y, x
            ring.append(bm.verts.new((center[0] + x, center[1] + y, center[2] + z)))
        verts.append(ring)
    for i in range(seg):
        n = (i + 1) % seg
        for j in range(sides):
            m = (j + 1) % sides
            bm.faces.new((verts[i][j], verts[n][j], verts[n][m], verts[i][m]))


# ------------------------------------------------------------------------------------------ lantern head
def lantern_head(kit, cx, cy, zb, hw, h, hanging=True):
    """4-pane lantern: bottom cap, corner posts, glass, flared pyramid roof with ball and spikes.
    Returns (light point, top z)."""
    M = kit.bm('metal__SmoothPlastic')
    G = kit.bm('szklo__Neon')
    hb = hw * 0.8  # body tapers: narrower at the bottom (classic street lantern)
    e = hb + 0.08  # bottom plate half width
    z1 = zb + 0.06
    zt = z1 + h
    if hanging:
        bottom = [(0, zb - 0.36), (0.05, zb - 0.3), (hb * 0.5, zb - 0.17), (e, zb - 0.03), (e, z1)]
    else:
        bottom = [(e + 0.04, zb - 0.1), (e + 0.04, zb - 0.02), (e, z1)]
    lathe(M, bottom, n=4, c=(cx, cy), cap1=True, cap0=not hanging)
    # corner posts follow the taper
    pw = max(0.035, hw * 0.09)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube(M, [(cx + sx * hb, cy + sy * hb, z1), (cx + sx * hw, cy + sy * hw, zt)], pw,
                 normal=Vector((sx, -sy, 0)).normalized(), cap0=False, cap1=False)
    # glass: 4 tapered panes (top/bottom hidden by plates)
    lathe(G, [(hb - 0.01, z1), (hw - 0.01, zt)], n=4, c=(cx, cy), cap0=False, cap1=False)
    # top band, steep pyramid roof with a short eave, neck
    rh = 0.55 * h + 0.18
    ee = hw + 0.17
    roof = [(hw + 0.05, zt - 0.06), (hw + 0.08, zt), (ee, zt + 0.06), (ee, zt + 0.12),
            (hw * 0.55, zt + rh * 0.55), (0.08, zt + rh), (0.06, zt + rh + 0.05)]
    lathe(M, roof, n=4, c=(cx, cy), cap0=True, cap1=False)
    # small upright spikes on the eave corners
    k = ee - 0.04
    for sx in (-1, 1):
        for sy in (-1, 1):
            base = Vector((cx + sx * k, cy + sy * k, zt + 0.1))
            tip = base + Vector((sx * 0.03, sy * 0.03, 0.13 + hw * 0.18))
            s = 0.035 + hw * 0.03
            v = [M.verts.new(base + Vector(d)) for d in ((s, 0, 0), (0, s, 0), (-s, 0, 0), (0, -s, 0))]
            t = M.verts.new(tip)
            for i in range(4):
                M.faces.new((v[i], v[(i + 1) % 4], t))
    # ball on the neck
    zball = zt + rh + 0.09 + hw * 0.08
    rb = 0.1 + hw * 0.08
    lathe(M, [(0, zball - rb), (rb * 0.75, zball - rb * 0.6), (rb, zball), (rb * 0.75, zball + rb * 0.6),
              (0, zball + rb)], n=6, c=(cx, cy))
    light = Vector((cx, cy, z1 + h * 0.5))
    return light, zball + rb


def chain(kit, x, z_top, z_bot, link_h=0.26):
    M = kit.bm('metal__SmoothPlastic')
    n = max(1, round((z_top - z_bot) / (link_h * 0.8)))
    step = (z_top - z_bot) / n
    for i in range(n):
        zc = z_top - step * (i + 0.5)
        ring_link(M, (x, 0, zc), R=0.07, r=0.022, axis='Y' if i % 2 == 0 else 'X')


# ------------------------------------------------------------------------------------------ variants
def build_a(kit):
    """Street lantern on a wrought-iron post. Post at origin, arm to +X."""
    S, SD, SL = kit.bm('kamien__Slate'), kit.bm('kamien_ciemny__Slate'), kit.bm('kamien_jasny__Slate')
    M = kit.bm('metal__SmoothPlastic')
    # stone foot: dark plinth, mid block, light chamfered cap
    chamfer_box(SD, (0, 0, 0.21), (1.9, 1.9, 0.42), ch=0.1)
    chamfer_box(S, (0, 0, 0.42 + 0.42), (1.42, 1.42, 0.84), ch=0.08, drop_bottom=True)
    lathe(SL, [(0.8, 1.26), (0.8, 1.36), (0.48, 1.56)], n=4, c=(0, 0), cap0=False)
    # iron post (8 sides): base collar, shaft, rings, spear finial
    lathe(M, [(0.38, 1.5), (0.38, 1.8), (0.27, 2.0), (0.21, 2.2), (0.16, 2.32),
              (0.15, 5.0), (0.23, 5.08), (0.23, 5.28), (0.15, 5.36),
              (0.13, 8.25), (0.21, 8.33), (0.21, 8.8), (0.11, 8.9), (0.17, 9.3), (0.0, 9.9)],
          n=8, c=(0, 0), cap0=False)
    # arm (square bar) with downward hook at the tip and a small spike past it
    ax = 1.95
    za = 8.62
    tube(M, [(0.1, 0, za), (ax - 0.35, 0, za), (ax - 0.1, 0, za + 0.04), (ax + 0.06, 0, za + 0.15)],
         0.085, cap0=False)
    # top scroll above the arm, near the post
    tube(M, spiral((0.45, za + 0.3), 0.33, math.radians(-150), math.radians(330), 0.07, 6, cw=True),
         0.05, taper=lambda t: 1 - 0.4 * t)
    # big scroll brace under the arm: starts under the arm, sweeps down, touches the post, curls in
    pts = spiral((0.46, za - 0.45), 0.75, math.radians(29.6), math.radians(520), 0.08, 13, cw=True)  # plac-sciezek v3: 18 -> 13 steps
    tube(M, pts, 0.065, taper=lambda t: 1 - 0.45 * t)
    # chain + hanging lantern at the arm end
    hx = ax - 0.22
    lx = hx
    light, top = lantern_head(kit, lx, 0, 6.38, 0.4, 1.0, hanging=True)
    chain(kit, hx, za - 0.06, top - 0.02)
    return light


def build_b(kit):
    """Low stone bollard with a lantern on top (paths, stairs, squares)."""
    S, SD, SL = kit.bm('kamien__Slate'), kit.bm('kamien_ciemny__Slate'), kit.bm('kamien_jasny__Slate')
    M = kit.bm('metal__SmoothPlastic')
    chamfer_box(SD, (0, 0, 0.15), (1.42, 1.42, 0.3), ch=0.09)
    chamfer_box(S, (0, 0, 0.3 + 0.55), (1.04, 1.04, 1.1), ch=0.09, drop_bottom=True)
    chamfer_box(SL, (0, 0, 1.4 + 0.27), (0.96, 0.96, 0.54), ch=0.08, drop_bottom=True)
    # iron band at the joint
    cuboid(M, (0, 0, 1.42), (1.1, 1.1, 0.12))
    # cap slab with a sloped top
    lathe(SD, [(0.68, 1.94), (0.68, 2.08), (0.5, 2.2)], n=4, c=(0, 0), cap0=True)
    light, top = lantern_head(kit, 0, 0, 2.3, 0.32, 0.5, hanging=False)
    return light


