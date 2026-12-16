"""Classical pieces for the Champions' Square: fluted columns with bases and capitals, entablatures with friezes,
arches, mosaic paving, flights of steps, Hall of Fame boards, banners and lamp posts. 1 unit = 1 stud, Z up."""
import math
import random
from mathutils import Vector
from lib import (bm, T, R, S, I4, box, block, cyl, limb, ball, prism, sheet, frame, flame_drop, arch_pts,
                 opening_pts, voussoir_arch, FIRES, fire_basket, lantern, emblem, SHIELD, ashlar)


def column(x, y, z, h, r, stone='kamien_jasny', dark='kamien', gilt='zloto', flutes=12, order='corinth'):
    """Fluted column: square plinth, torus base, shaft with sunk flutes, capital (bell of leaves + abacus)."""
    M = T(x, y, z)
    box((0, 0, 0.35), (r * 2.7, r * 2.7, 0.7), dark, M)
    cyl((0, 0, 0.7), r * 1.3, r * 1.25, 0.35, stone, seg=16, M=M, smooth=True)
    cyl((0, 0, 1.05), r * 1.15, r * 1.1, 0.2, stone, seg=16, M=M, smooth=True)
    sh = h - 3.2
    cyl((0, 0, 1.25), r, r * 0.88, sh, stone, seg=16, M=M, smooth=True)
    for k in range(flutes):
        a = 2 * math.pi * k / flutes
        limb((math.cos(a) * r * 0.97, math.sin(a) * r * 0.97, 1.6),
             (math.cos(a) * r * 0.86, math.sin(a) * r * 0.86, 1.25 + sh - 0.35), r * 0.12, r * 0.11, dark, seg=4,
             M=M, smooth=False)
    zc = 1.25 + sh
    cyl((0, 0, zc), r * 0.95, r * 0.95, 0.18, gilt, seg=16, M=M, smooth=True)  # gilt necking
    if order == 'corinth':
        cyl((0, 0, zc + 0.18), r * 0.92, r * 1.35, 1.1, stone, seg=16, M=M, smooth=True)  # bell
        for k in range(8):  # acanthus leaves curling out
            a = 2 * math.pi * k / 8 + math.pi / 8
            limb((math.cos(a) * r * 0.9, math.sin(a) * r * 0.9, zc + 0.25),
                 (math.cos(a) * r * 1.5, math.sin(a) * r * 1.5, zc + 1.1), r * 0.22, r * 0.1, stone, seg=5, M=M)
            ball((math.cos(a) * r * 1.55, math.sin(a) * r * 1.55, zc + 1.15), r * 0.16, stone, M=M, u=6, v=4)
        for k in range(4):  # volutes at the corners
            a = 2 * math.pi * k / 4 + math.pi / 4
            ball((math.cos(a) * r * 1.6, math.sin(a) * r * 1.6, zc + 1.35), r * 0.22, gilt, M=M, sc=(1, 1, 1),
                 u=8, v=5)
        box((0, 0, zc + 1.5), (r * 3.0, r * 3.0, 0.5), stone, M)  # abacus
    else:
        cyl((0, 0, zc + 0.18), r * 0.95, r * 1.4, 0.7, stone, seg=16, M=M, smooth=True)
        box((0, 0, zc + 1.1), (r * 3.0, r * 3.0, 0.6), stone, M)
    return z + h


def entablature(p0, p1, z, depth, stone='kamien_jasny', dark='kamien', gilt='zloto', metopes=True, field='sztandar',
                seed=0, out=(0, -1, 0), cornice=True):
    """Architrave (two fasciae), frieze with alternating gilt shields and sunk panels, dentils and a cornice.
    p0 -> p1 along the beam, `out` = the side seen by the alley."""
    p0, p1 = Vector(p0), Vector(p1)
    t = (p1 - p0)
    L = t.length
    t.normalize()
    n = Vector(out).normalized()
    M = frame(p0 + (p1 - p0) / 2, t, n)
    M = M @ T(0, 0, z - p0.z)
    box((0, 0, 0.45), (L + 0.6, depth, 0.9), stone, M)
    box((0, depth / 2 + 0.05, 0.25), (L + 0.6, 0.12, 0.5), dark, M)
    box((0, 0, 1.0), (L + 0.8, depth + 0.3, 0.2), gilt, M)  # gilt fillet
    box((0, 0, 1.85), (L + 0.6, depth - 0.2, 1.5), stone, M)  # frieze
    if metopes:
        k = 0
        u = -L / 2 + 1.2
        while u < L / 2 - 1.0:
            if k % 2 == 0:
                for s in (-0.25, 0.0, 0.25):  # triglyph
                    box((u + s, depth / 2 - 0.05, 1.85), (0.16, 0.2, 1.3), dark, M)
            else:
                box((u, depth / 2 - 0.12, 1.85), (1.6, 0.1, 1.15), dark, M)
                Ms = M @ T(u, depth / 2 - 0.02, 1.9)
                prism([(x * 0.45, z * 0.45) for x, z in SHIELD], 0.12, gilt if k % 4 == 1 else field, Ms)
                if k % 4 == 3:
                    box((0, -0.08, 0.0), (0.12, 0.06, 0.65), 'zloto', Ms)
                    box((0, -0.08, 0.18), (0.4, 0.06, 0.1), 'zloto', Ms)
            u += 1.25 if k % 2 == 0 else 2.0
            k += 1
    if cornice:
        for i in range(int(L / 0.7)):
            box((-L / 2 + 0.35 + i * 0.7, depth / 2 + 0.15, 2.7), (0.35, 0.3, 0.3), stone, M)  # dentils
        box((0, 0.2, 3.0), (L + 1.2, depth + 0.8, 0.3), stone, M)
        box((0, 0.3, 3.3), (L + 1.6, depth + 1.1, 0.3), dark, M)
        box((0, 0.3, 3.5), (L + 1.4, depth + 0.9, 0.12), gilt, M)
    return z + 3.6


def stairs(cx, y0, y1, z0, z1, w, mat='kamien_jasny', edge='kamien', cheeks=True, cheek_mat='kamien'):
    """Flight going up from y0 (z0) to y1 (z1), centred on x = cx, with stone cheek walls."""
    n = max(1, int(round(abs(z1 - z0) / 0.5)))
    dy = (y1 - y0) / n
    dz = (z1 - z0) / n
    for i in range(n):
        ya, yb = y0 + dy * i, y0 + dy * (i + 1)
        ztop = z0 + dz * (i + 1)
        lo = min(ya, y1)
        box((cx, (ya + y1) / 2 if False else (ya + yb) / 2, (z0 - 1 + ztop) / 2), (w, abs(dy) + 0.02, ztop - z0 + 1),
            mat if i % 2 == 0 else 'plyty_jasne')
        box((cx, ya + (0.08 if dy > 0 else -0.08), ztop - 0.04), (w + 0.1, 0.2, 0.12), edge)
    if cheeks:
        for s in (-1, 1):
            box((cx + s * (w / 2 + 0.7), (y0 + y1) / 2, (min(z0, z1) - 1 + max(z0, z1) + 1.1) / 2),
                (1.4, abs(y1 - y0) + 0.6, max(z0, z1) - min(z0, z1) + 2.1), cheek_mat)


def mosaic_strip(x0, x1, y0, y1, z, cell=2.0, seed=0, motif='diamond'):
    """Patterned paving: a border band and a repeating motif of coloured stones (thin tiles over the slab)."""
    box(((x0 + x1) / 2, (y0 + y1) / 2, z - 0.25), (x1 - x0, y1 - y0, 0.5), 'plyty')
    W, H = x1 - x0, y1 - y0
    b = 0.8
    for (cx, cy, sx, sy) in (((x0 + x1) / 2, y0 + b / 2, W, b), ((x0 + x1) / 2, y1 - b / 2, W, b),
                             (x0 + b / 2, (y0 + y1) / 2, b, H), (x1 - b / 2, (y0 + y1) / 2, b, H)):
        box((cx, cy, z + 0.03), (sx, sy, 0.08), 'mz_granat')
    for (cx, cy, sx, sy) in (((x0 + x1) / 2, y0 + b + 0.25, W - 2 * b, 0.3), ((x0 + x1) / 2, y1 - b - 0.25, W - 2 * b, 0.3),
                             (x0 + b + 0.25, (y0 + y1) / 2, 0.3, H - 2 * b), (x1 - b - 0.25, (y0 + y1) / 2, 0.3, H - 2 * b)):
        box((cx, cy, z + 0.04), (sx, sy, 0.09), 'mz_zloto')
    nx = int((W - 2 * b - 1.0) / cell)
    ny = int((H - 2 * b - 1.0) / cell)
    ox = (x0 + x1) / 2 - nx * cell / 2 + cell / 2
    oy = (y0 + y1) / 2 - ny * cell / 2 + cell / 2
    for i in range(nx):
        for j in range(ny):
            cx, cy = ox + i * cell, oy + j * cell
            if motif == 'diamond':
                box((cx, cy, z + 0.02), (cell * 0.94, cell * 0.94, 0.06), 'kamien_jasny' if (i + j) % 2 else 'mz_krem')
                if (i + j) % 2 == 0:
                    box((cx, cy, z + 0.05), (cell * 0.42, cell * 0.42, 0.07), 'mz_czerw' if (i // 2 + j) % 2 else
                        'mz_granat', rot=(45, 'Z'))
            else:
                box((cx, cy, z + 0.02), (cell * 0.92, cell * 0.92, 0.06), 'kamien_jasny' if (i * 7 + j * 3) % 5 else 'mz_krem')


def star(cx, cy, z, r, points=8, mats=('mz_zloto', 'mz_granat', 'mz_czerw', 'mz_krem')):
    """Compass rose of coloured stone set into the paving."""
    M = T(cx, cy, z)
    cyl((0, 0, -0.02), r * 1.08, r * 1.08, 0.08, mats[1], seg=32, M=M)
    cyl((0, 0, 0.0), r * 1.0, r * 1.0, 0.09, mats[3], seg=32, M=M)
    for k in range(points * 2):
        a = 2 * math.pi * k / (points * 2)
        L = r * (0.95 if k % 2 == 0 else 0.6)
        w = r * (0.16 if k % 2 == 0 else 0.12)
        Mr = M @ R(math.degrees(a), 'Z')
        prism([(0, -w), (L, 0), (0, w)], 0.12, mats[0] if k % 2 == 0 else mats[2],
              Mr @ T(0, 0, 0.06) @ R(90, 'X'))
    cyl((0, 0, 0.04), r * 0.22, r * 0.22, 0.14, mats[1], seg=20, M=M)
    cyl((0, 0, 0.06), r * 0.12, r * 0.12, 0.15, mats[0], seg=20, M=M)


def brazier(x, y, z, h=5.0, big=1.0):
    """Tall bronze tripod brazier (Champions' look): fluted stem, lion-paw feet, wide bowl, flames."""
    M = T(x, y, z)
    for k in range(3):
        a = 2 * math.pi * k / 3
        limb((math.cos(a) * 1.3 * big, math.sin(a) * 1.3 * big, 0.25), (0, 0, h * 0.45), 0.16 * big, 0.12 * big,
             'braz', seg=6, M=M)
        ball((math.cos(a) * 1.35 * big, math.sin(a) * 1.35 * big, 0.25), 0.3 * big, 'zloto', M=M, u=8, v=5)
    cyl((0, 0, h * 0.4), 0.3 * big, 0.25 * big, h * 0.45, 'braz', seg=10, M=M, smooth=True)
    cyl((0, 0, h * 0.85), 0.35 * big, 1.5 * big, 0.7 * big, 'braz', seg=14, M=M, smooth=True)
    cyl((0, 0, h * 0.85 + 0.7 * big), 1.55 * big, 1.55 * big, 0.15, 'zloto', seg=16, M=M, smooth=True)
    zt = h * 0.85 + 0.75 * big
    ball((0, 0, zt), 1.2 * big, 'zar', M=M, sc=(1, 1, 0.3), u=10, v=4)
    r = random.Random(int(x * 13 + y * 7))
    flame_drop((0, 0, zt), 0.65 * big, 2.2 * big, 'ogien', M, lean=(r.uniform(-0.2, 0.2), r.uniform(-0.2, 0.2)), u=7, v=5)
    for k in range(3):
        a = 2 * math.pi * k / 3 + r.uniform(-0.3, 0.3)
        flame_drop((math.cos(a) * 0.6 * big, math.sin(a) * 0.6 * big, zt), 0.38 * big, r.uniform(1.0, 1.5) * big,
                   'ogien', M, lean=(math.cos(a) * 0.2, math.sin(a) * 0.2), u=6, v=4)
    FIRES.append((x, y, zt + 1.6 * big))


def lamp_post(x, y, z, h=6.5):
    M = T(x, y, z)
    box((0, 0, 0.4), (1.0, 1.0, 0.8), 'kamien', M)
    cyl((0, 0, 0.8), 0.18, 0.14, h - 1.6, 'metal', seg=8, M=M, smooth=True)
    box((0, 0, h - 0.7), (0.9, 0.9, 0.15), 'metal', M)
    box((0, 0, h - 0.25), (0.65, 0.65, 0.75), 'okna', M)
    cyl((0, 0, h + 0.1), 0.6, 0.06, 0.5, 'metal', seg=4, M=M @ R(45, 'Z'))
    return (x, y, z + h - 0.25)


def hall_board(cx, cy, z, rot, w=8.0, h=10.0, stone='kamien_jasny', dark='kamien', gilt='zloto', title_mat='zloto'):
    """Hall of Fame board: a stone stele with a gabled top, a dark slate panel with gilt name lines and a gilt
    laurel crest; front faces local -Y."""
    M = T(cx, cy, z) @ R(rot, 'Z')
    box((0, 0.3, 0.4), (w + 1.6, 2.2, 0.8), dark, M)
    box((0, 0.3, 0.4 + h / 2), (w, 1.4, h), stone, M)
    for s in (-1, 1):  # pilasters
        box((s * (w / 2 - 0.3), -0.45, 0.8 + (h - 0.8) / 2), (0.9, 0.5, h - 0.8), stone, M)
        box((s * (w / 2 - 0.3), -0.5, h - 0.2), (1.2, 0.6, 0.4), gilt, M)
    prism([(-w / 2 - 0.6, 0), (w / 2 + 0.6, 0), (0, 2.4)], 1.6, stone, M @ T(0, 0.3, h + 0.4))
    prism([(-w / 2 + 0.6, 0.25), (w / 2 - 0.6, 0.25), (0, 1.8)], 0.3, dark, M @ T(0, -0.5, h + 0.4))
    box((0, -0.62, 0.8 + (h - 2.6) / 2 + 0.6), (w - 2.2, 0.12, h - 2.6), 'kamien_sadza', M)  # slate panel
    box((0, -0.7, h - 0.9), (w - 2.6, 0.1, 0.55), title_mat, M)  # title band
    for i in range(7):  # name lines (gilt for the top 3)
        zz = h - 2.0 - i * 0.95
        ww = (w - 3.2) * (0.95 if i < 3 else 0.75)
        box((0, -0.7, zz), (ww, 0.06, 0.22), gilt if i < 3 else 'kamien_jasny', M)
    # laurel crest on the gable
    Mc = M @ T(0, -0.62, h + 1.3)
    for s in (-1, 1):
        for k in range(5):
            a = math.radians(200 - 25 * k) if s < 0 else math.radians(-20 + 25 * k)
            ball((math.cos(a) * 0.75 * (1 if s > 0 else 1), 0, math.sin(a) * 0.75), 0.2, gilt, M=Mc,
                 sc=(1.4, 0.5, 0.7), u=6, v=4)
    ball((0, -0.05, 0.05), 0.28, gilt, M=Mc, u=8, v=5)


def banner_pole(x, y, z, h, color='sztandar', trim='zloto', w=2.6, bh=6.0, face=(0, -1, 0), seed=0.0, emblem_=True):
    """Free-standing pole with a crossbar and a long hanging banner with a gilt fringe and the champion's sun."""
    n = Vector(face).normalized()
    t = Vector((n.y, -n.x, 0.0))
    M = T(x, y, z)
    cyl((0, 0, 0), 0.45, 0.4, 0.6, 'kamien', seg=8, M=M)
    cyl((0, 0, 0.6), 0.15, 0.12, h, 'metal', seg=8, M=M, smooth=True)
    ball((0, 0, h + 0.75), 0.3, trim, M=M, u=8, v=5)
    top = Vector((x, y, z + h - 0.2)) + n * 0.25
    limb(top - t * (w / 2 + 0.3), top + t * (w / 2 + 0.3), 0.08, 0.08, 'metal', seg=6)

    def P(u, v):
        xx = (u - 0.5) * w
        zz = -v * bh
        if v > 0.85:
            zz += (1 - abs(u - 0.5) * 2) * (v - 0.85) / 0.15 * 0.18 * bh
        wave = math.sin(u * math.pi * 2 + seed) * 0.12 * (0.3 + v) + math.sin(v * 5 + seed) * 0.05
        return top + t * xx + n * (0.1 + wave) + Vector((0, 0, zz))

    sheet(P, 3, 5, 0.08, color)
    sheet(lambda u, v: P(u, 0.03 + v * 0.06) + n * 0.03, 3, 1, 0.04, trim)
    if emblem_:
        c = P(0.5, 0.42) + n * 0.12
        Mf = frame(c, t, n)
        cyl((0, 0, 0), 0.45, 0.45, 0.06, trim, seg=14, M=Mf @ R(-90, 'X'), smooth=True)
        for k in range(10):
            a = 2 * math.pi * k / 10
            limb((math.cos(a) * 0.5, 0.03, math.sin(a) * 0.5), (math.cos(a) * 0.82, 0.03, math.sin(a) * 0.82),
                 0.07, 0.0, trim, seg=4, M=Mf, smooth=False)


def wall_block(x0, x1, y0, y1, z0, z1, mat='kamien', top='kamien_jasny'):
    box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), mat)
    if top:  # coping only along the four edges (the top surface stays free for paving)
        for (cx, cy, sx, sy) in (((x0 + x1) / 2, y0, x1 - x0 + 0.5, 0.9), ((x0 + x1) / 2, y1, x1 - x0 + 0.5, 0.9),
                                 (x0, (y0 + y1) / 2, 0.9, y1 - y0 + 0.5), (x1, (y0 + y1) / 2, 0.9, y1 - y0 + 0.5)):
            box((cx, cy, z1 + 0.1), (sx, sy, 0.2), top)


def arena_backdrop(cy, r=44.0, h=34.0, a0=-60, a1=60):
    """A slice of the Ristalle's north wall (render context): two arcade storeys, attic, banners."""
    n = 12
    for k in range(n):
        a = math.radians(a0 + (a1 - a0) * (k + 0.5) / n)
        x, y = math.sin(a) * r, cy - math.cos(a) * r
        t = Vector((math.cos(a), math.sin(a), 0))
        nrm = Vector((math.sin(a), -math.cos(a), 0)) * -1
        seg = 2 * r * math.sin(math.radians((a1 - a0) / n / 2)) + 0.1
        M = frame(Vector((x, y, 0)), t, -nrm)
        box((0, 1.5, h / 2), (seg, 3.0, h), 'kamien', M)
        for (z0, ww, hh) in ((2.0, 4.6, 9.0), (13.0, 4.2, 8.0)):
            prism(opening_pts(ww, hh - ww / 2), 0.2, 'kamien_sadza', M @ T(0, -0.05, z0), back=False, sides=False)
            prism(arch_pts(ww, hh - ww / 2, 0.6, seg=6), 0.4, 'kamien_jasny', M @ T(0, -0.2, z0), back=False)
        box((0, -0.3, 11.5), (seg, 0.8, 0.8), 'kamien_jasny', M)
        box((0, -0.3, 22.5), (seg, 0.8, 0.8), 'kamien_jasny', M)
        box((0, -0.2, h - 2.5), (seg, 0.6, 5.0), 'kamien_jasny', M)
        if k % 3 == 1:
            box((0, -0.5, 17.0), (0.8, 0.4, 0.4), 'okna', M)


def town(skip, seed=0, n=60, rmin=34, rmax=120):
    """Render context: simple town houses (stone ground floor, plaster upper floor, steep slate roof, lit windows)."""
    r = random.Random(seed)
    placed = []
    tries = 0
    while len(placed) < n and tries < 2000:
        tries += 1
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(rmin, rmax)
        x, y = math.cos(a) * d, math.sin(a) * d * 1.1
        if skip(x, y) or any(math.hypot(x - px, y - py) < 13 for px, py in placed):
            continue
        placed.append((x, y))
        w, dd = r.uniform(8, 12), r.uniform(7, 10)
        h1, h2 = 5.0, r.uniform(9, 12)
        rot = math.degrees(math.atan2(-y, -x)) + 90 + r.uniform(-12, 12)
        M = T(x, y, -0.6) @ R(rot, 'Z')
        box((0, 0, h1 / 2), (w, dd, h1), 'kamien', M)
        box((0, 0, h1 + (h2 - h1) / 2), (w + 0.4, dd + 0.4, h2 - h1), 'mz_krem', M)
        for s in (-1, 1):
            box((s * (w / 2 + 0.15), 0, h1 + (h2 - h1) / 2), (0.3, dd + 0.6, h2 - h1), 'drewno', M)
        rise = r.uniform(5, 7)
        prism([(-w / 2 - 0.8, 0), (w / 2 + 0.8, 0), (0, rise)], dd + 1.2, 'dach' if r.random() < 0.6 else 'dach_b',
              M @ T(0, 0, h2))
        for k in range(int(w // 3)):
            u = -w / 2 + 1.8 + k * 3.0
            for face in (-1, 1):
                lit = r.random() < 0.6
                box((u, face * (dd / 2 + 0.25), h1 + 2.2), (1.2, 0.1, 1.8), 'okna' if lit else 'szklo', M)
                if r.random() < 0.4:
                    box((u, face * (dd / 2 + 0.05), 2.2), (1.2, 0.1, 1.6), 'okna' if r.random() < 0.5 else 'szklo', M)
        box((w / 2 - 2.0, 0, h2 + rise - 1.0), (1.2, 1.2, 3.5), 'kamien_ciemny', M)  # chimney
