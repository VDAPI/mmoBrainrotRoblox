# Layered (caged) robes and capes for Vaelthorn, built on Roblox's Combined-Template.blend (owner 2026-12-07).
import bpy, bmesh, math, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

OUT = r"D:\Users\vdapi\Downloads\do_wgrania\warstwowe"
SEG = 32

PALETTES = {
    "mage_robe": {"main": "#2B3A6B", "dark": "#1B2547", "trim": "#C9A548", "belt": "#5A3A22", "lining": "#6B2340"},
    "cleric_robe": {"main": "#E8E2D2", "dark": "#BDB4A0", "trim": "#C9A548", "belt": "#7A5A34", "lining": "#3E5C8A"},
    "hunter_coat": {"main": "#4A5A32", "dark": "#2F3A20", "trim": "#7A5634", "belt": "#3A2816", "lining": "#6B5A3A"},
    "warrior_surcoat": {"main": "#7A1F24", "dark": "#4E1418", "trim": "#C9A548", "belt": "#2A2420", "lining": "#3A3A3E"},
    "cape_long": {"main": "#6B1F24", "dark": "#40121A", "trim": "#C9A548", "belt": "#2A2420", "lining": "#2A2A30"},
}
CELLS = {"main": (0, 0), "dark": (1, 0), "trim": (2, 0), "belt": (3, 0), "lining": (0, 1)}


def hexcol(h):
    h = h.lstrip("#")
    return [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)] + [1.0]


def palette_image(name):
    size = 64
    img = bpy.data.images.get(name + "_paleta") or bpy.data.images.new(name + "_paleta", size, size)
    px = [0.0] * (size * size * 4)
    for key, (cx, cy) in CELLS.items():
        c = hexcol(PALETTES[name][key])
        if key == "main":
            c[3] = 0.0  # transparent: the handle's Color (the outfit's colour) shows through
        for y in range(cy * 16, cy * 16 + 16):
            for x in range(cx * 16, cx * 16 + 16):
                i = (y * size + x) * 4
                px[i : i + 4] = c
    img.pixels = px
    os.makedirs(OUT, exist_ok=True)
    img.filepath_raw = os.path.join(OUT, name + "_paleta.png")
    img.file_format = "PNG"
    img.save()
    return img


def cell_uv(key, u, v):
    cx, cy = CELLS[key]
    return Vector(((cx + 0.15 + 0.7 * u) / 4, (cy + 0.15 + 0.7 * v) / 4))


def cage_points():
    c = bpy.data.objects["YourClothingName_InnerCage"]
    return [c.matrix_world @ v.co for v in c.data.vertices]


PTS = None


def body_at(z, arms=False, band=0.09):
    sel = [p for p in PTS if abs(p.z - z) < band and (arms or abs(p.x) < (0.56 if z > -0.35 else 0.85))]
    if not sel:
        return 0.5, -0.3, 0.3
    return max(abs(p.x) for p in sel), min(p.y for p in sel), max(p.y for p in sel)


def bone(name):
    a = bpy.data.objects["Armature"]
    b = a.data.bones[name]
    return a.matrix_world @ b.head_local, a.matrix_world @ b.tail_local


class Builder:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def grid(self, rows, key_of_row, closed=True):
        vs = [[self.bm.verts.new(p) for p in r] for r in rows]
        n = len(rows[0])
        for i in range(len(rows) - 1):
            for j in range(n if closed else n - 1):
                k = (j + 1) % n
                f = self.bm.faces.new((vs[i][j], vs[i][k], vs[i + 1][k], vs[i + 1][j]))
                key = key_of_row(i, j)
                for loop, (du, dv) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                    loop[self.uv].uv = cell_uv(key, (j + du) / n, (i + dv) / max(1, len(rows) - 1))
        return vs

    def finish(self, name, thickness=0.025):
        me = bpy.data.meshes.new(name)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        self.bm.to_mesh(me)
        self.bm.free()
        old = bpy.data.objects.get(name)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
        ob = bpy.data.objects.new(name, me)
        coll = bpy.data.collections.get("Warstwowe") or bpy.data.collections.new("Warstwowe")
        if coll.name not in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.link(coll)
        coll.objects.link(ob)
        if thickness > 0:
            m = ob.modifiers.new("solid", "SOLIDIFY")
            m.thickness = thickness
            m.offset = -1
            m.use_rim = True
            with bpy.context.temp_override(object=ob, active_object=ob):
                bpy.ops.object.modifier_apply(modifier="solid")
        for p in me.polygons:
            p.use_smooth = True
        return ob


def ring(z, a, front, back, margin, folds=0.0, phase=0.0):
    cy = (front + back) / 2
    b = (back - front) / 2
    pts = []
    for j in range(SEG):
        t = 2 * math.pi * j / SEG + phase
        f = 1 + folds * math.sin(7 * t + z * 3) * (0.6 + 0.4 * math.sin(3 * t))
        x = math.sin(t) * (a + margin) * f
        y = cy - math.cos(t) * (b + margin) * f
        pts.append(Vector((x, y, z)))
    return pts


def trunk_rows(top, bottom, hem_flare, margin, folds, step=0.1, flare_from=-0.1):
    zs, raw = [], []
    z = top
    while z > bottom - 1e-6:
        a, fr, bk = body_at(z)
        if z < -0.2:
            a = max(a, 0.62)
            fr, bk = min(fr, -0.3), max(bk, 0.28)
        raw.append([max(a, 0.5), fr, bk])
        zs.append(z)
        z -= step
    for _ in range(3):  # smooth the sampled body so the robe falls in clean lines
        raw = [[(raw[max(i - 1, 0)][k] + 2 * raw[i][k] + raw[min(i + 1, len(raw) - 1)][k]) / 4 for k in range(3)] for i in range(len(raw))]
    # a robe never narrows going down from the chest
    for i in range(1, len(raw)):
        if zs[i] < 0.9:
            raw[i][0] = max(raw[i][0], raw[i - 1][0] * 0.985)
    rows = []
    for (a, fr, bk), z in zip(raw, zs):
        u = max(0.0, (flare_from - z) / max(0.01, flare_from - bottom))
        fl = 1 + hem_flare * u ** 1.4
        rows.append(ring(z, a * fl, fr * fl, bk * fl, margin, folds * u))
    return rows, zs


def mantle(B, key="dark", edge="trim", top=1.6, bottom=0.92, reach=0.9):
    rows = []
    n = 8
    for k in range(n):
        u = k / (n - 1)
        z = top - (top - bottom) * u
        a, fr, bk = body_at(min(z, 1.45))
        w = max(0.36, a) + 0.13
        w = w + (reach - w) * min(1, u * 1.8) if u > 0 else 0.38
        rows.append(ring(z, w, fr - 0.06 - 0.08 * u, bk + 0.06 + 0.08 * u, 0.04, 0.025 * u))
    B.grid(rows, lambda i, j: edge if i >= n - 2 else key)


def sash(B, key="lining", z0=0.25, length=1.5):
    for x0 in (-0.12, 0.1):
        rows = []
        for k in range(9):
            z = z0 - length * k / 8
            a, fr, bk = body_at(max(z, -0.3))
            y = min(fr, -0.3) - 0.13 - 0.02 * k / 8
            sway = 0.03 * k / 8 * (1 if x0 > 0 else -1)
            rows.append([Vector((x0 + sway - 0.07, y, z)), Vector((x0 + sway + 0.07, y, z))])
        B.grid(rows, lambda i, j: key, closed=False)


def tube(path, radii, segs=16):
    rows = []
    for i, (p, r) in enumerate(zip(path, radii)):
        d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        side = d.cross(Vector((0, -1, 0)))
        if side.length < 0.1:
            side = d.cross(Vector((1, 0, 0)))
        side.normalize()
        up = side.cross(d).normalized()
        rows.append([p + (side * math.cos(2 * math.pi * j / segs) + up * math.sin(2 * math.pi * j / segs)) * r for j in range(segs)])
    return rows


def lerp_path(a, b, n):
    return [a.lerp(b, i / (n - 1)) for i in range(n)]


def sleeves(B, bell=0.42, start=0.24):
    for side in ("Left", "Right"):
        sh, el = bone(side + "UpperArm")
        _, wr = bone(side + "LowerArm")
        sh = sh + Vector((0, 0, 0.05))
        path = lerp_path(sh, el, 5)[:-1] + lerp_path(el, wr + (wr - el).normalized() * 0.08, 6)
        n = len(path)
        radii = [start + (0.30 - start) * (i / 4) if i < 4 else 0.3 + (bell - 0.3) * ((i - 4) / (n - 5)) ** 1.6 for i in range(n)]
        B.grid(tube(path, radii), lambda i, j, n=n: "trim" if i >= n - 2 else "main")


def belt_from(B, rows, zs, z, key="belt", grow=1.06, height=0.14):
    i = min(range(len(zs)), key=lambda k: abs(zs[k] - z))
    base = rows[i]
    cy = sum(p.y for p in base) / len(base)
    out = []
    for dz in (height / 2, 0, -height / 2):
        out.append([Vector((p.x * grow, cy + (p.y - cy) * grow, z + dz)) for p in base])
    B.grid(out, lambda a, b: key)


def yoke(rows, zs, start=1.3, neck=0.3):
    """taper the rows above `start` towards the neck so the shoulders slope"""
    for r, z in zip(rows, zs):
        if z > start:
            u = min(1, (z - start) / 0.25)
            cy = sum(p.y for p in r) / len(r)
            for p in r:
                ax = abs(p.x)
                if ax > neck:
                    p.x = (neck + (ax - neck) * (1 - 0.55 * u)) * (1 if p.x > 0 else -1)
                p.z -= 0.12 * u * min(1, ax / 0.6)


def emblem(B, z=0.95, key="trim", inner="dark", size=0.26, front=None):
    # a pointed shield plate on the chest
    a, fr, bk = body_at(z)
    y = (front if front is not None else fr) - 0.13
    outline = [(0, 1), (0.8, 0.85), (0.75, 0.1), (0, -1), (-0.75, 0.1), (-0.8, 0.85)]
    for scale, k, dy in ((1.0, key, 0.0), (0.72, inner, -0.015)):
        loop = [Vector((x * size * scale, y + dy, z + yy * size * scale)) for x, yy in outline]
        centre = [Vector((0, y + dy - 0.005, z + 0.1 * size * scale))] * len(loop)
        B.grid([loop, [c.copy() for c in centre]], lambda i, j, k=k: k)


def build_robe(name, top=1.52, bottom=-2.72, flare=0.45, folds=0.035, sleeve_bell=0.42, placket=True, belt=True, hem_rows=2, mantle_on=True, sash_on=True):
    B = Builder()
    rows, zs = trunk_rows(top, bottom, flare, 0.07, folds)
    n = len(rows)

    def key(i, j):
        if i >= n - 1 - hem_rows:
            return "trim"
        if placket and (j == 0 or j == SEG - 1):
            return "trim"
        return "main"

    B.grid(rows, key)
    col = [ring(1.5 + k * 0.07, 0.36 - k * 0.02, -0.24, 0.24, 0.0) for k in range(4)]
    B.grid(col, lambda i, j: "trim")
    sleeves(B, sleeve_bell)
    if mantle_on:
        mantle(B)
    if sash_on:
        sash(B)
    if belt:
        belt_rows = []
        for k in range(3):
            z = 0.34 - k * 0.07
            a, fr, bk = body_at(z)
            belt_rows.append(ring(z, max(a, 0.5), fr, bk, 0.07 + 0.045))
        B.grid(belt_rows, lambda i, j: "belt")
    return B.finish(name)


def build_coat(name):
    B = Builder()
    rows, zs = trunk_rows(1.52, -1.55, 0.25, 0.08, 0.02)
    n = len(rows)
    cut = [i for i, z in enumerate(zs) if z < 0.15][0]
    upper, lower = rows[: cut + 1], rows[cut:]
    B.grid(upper, lambda i, j: "trim" if j in (0, SEG - 1) else "main")
    lower_open = [r[2 : SEG - 1] for r in lower]
    B.grid(lower_open, lambda i, j: "trim" if i >= len(lower) - 2 else "main", closed=False)
    sleeves(B, 0.3, 0.23)
    a, fr, bk = body_at(0.2)
    B.grid([ring(0.3 - k * 0.07, a, fr, bk, 0.12) for k in range(3)], lambda i, j: "belt")
    hood = []
    for k in range(6):
        z = 1.66 - k * 0.09
        r = 0.44 - abs(k - 2) * 0.03
        hood.append([Vector((math.cos(math.pi * s / 11) * r, 0.3 + 0.03 * k + math.sin(math.pi * s / 11) * 0.14, z)) for s in range(12)])
    B.grid(hood, lambda i, j: "dark", closed=False)
    return B.finish(name)


def build_surcoat(name):
    B = Builder()
    rows, zs = trunk_rows(1.55, -1.6, 0.12, 0.1, 0.0)
    yoke(rows, zs)
    hip = [i for i, z in enumerate(zs) if z < -0.15][0]
    B.grid(rows[: hip + 1], lambda i, j: "trim" if i < 1 else "main")
    half = SEG // 2
    front = [r[SEG - 7 :] + r[:8] for r in rows[hip:]]
    back = [r[half - 7 : half + 8] for r in rows[hip:]]
    m = len(front)
    B.grid(front, lambda i, j: "trim" if i >= m - 2 or j in (0, 13) else ("dark" if 6 <= j <= 7 else "main"), closed=False)
    B.grid(back, lambda i, j: "trim" if i >= m - 2 or j in (0, 13) else "main", closed=False)
    belt_from(B, rows, zs, 0.25)
    emblem(B, front=min(p.y for p in rows[min(range(len(zs)), key=lambda k: abs(zs[k] - 0.95))]) + 0.11)
    # shoulder guards: short rounded flaps over each shoulder
    for side in (1, -1):
        sh, _ = bone(("Left" if side > 0 else "Right") + "UpperArm")
        flap = []
        for k in range(5):
            u = k / 4
            flap.append([Vector((sh.x + side * (-0.05 + 0.4 * u), sh.y + 0.34 * math.cos(math.pi * q / 8), sh.z + 0.14 - 0.3 * u * u + 0.1 * math.sin(math.pi * q / 8))) for q in range(9)])
        B.grid(flap, lambda i, j: "trim" if i == 3 else "dark", closed=False)
    return B.finish(name)


def build_cape(name):
    B = Builder()
    rows = []
    zs = [1.55 - k * 0.09 for k in range(46)]
    for z in zs:
        a, fr, bk = body_at(min(z, 1.3), arms=z > 0.2)
        a = max(a, 0.75) if z > 0.6 else 0.8 + (0.6 - z) * 0.12
        u = max(0, 1.55 - z) / 4.1
        back = max(bk, 0.32) + 0.12 + u * 0.35
        pts = []
        cols = 21
        for s in range(cols):
            t = -1 + 2 * s / (cols - 1)
            x = t * (a + 0.12) * (0.55 + 0.45 * min(1, (1.55 - z) / 0.5))
            wrap = 1 - t * t
            y = back * (0.55 + 0.45 * wrap) + 0.07 * math.sin(7 * t + z) * min(1, u * 2.2)
            if z > 1.2:
                y = back * (0.3 + 0.7 * wrap)
            pts.append(Vector((x, y, z)))
        rows.append(pts)
    n = len(rows)
    B.grid(rows, lambda i, j: "trim" if i >= n - 2 or j in (0, 19) else "main", closed=False)
    B.grid([ring(1.58 + k * 0.05, 0.4, -0.26, 0.3, 0.0) for k in range(3)], lambda i, j: "trim")
    return B.finish(name, thickness=0.03)


def weigh(ob):
    for g in list(ob.vertex_groups):
        ob.vertex_groups.remove(g)
    names = ["LowerTorso", "UpperTorso", "Head", "LeftUpperArm", "LeftLowerArm", "LeftHand", "RightUpperArm", "RightLowerArm", "RightHand", "LeftUpperLeg", "LeftLowerLeg", "RightUpperLeg", "RightLowerLeg"]
    g = {n: ob.vertex_groups.new(name=n) for n in names}
    arms = {s: (bone(s + "UpperArm"), bone(s + "LowerArm")) for s in ("Left", "Right")}
    for v in ob.data.vertices:
        p = ob.matrix_world @ v.co
        w = {}
        best = None
        for side, (up, lo) in arms.items():
            for nm, (a0, a1) in ((side + "UpperArm", up), (side + "LowerArm", lo)):
                d = a1 - a0
                t = max(0, min(1, (p - a0).dot(d) / d.length_squared))
                dist = (a0 + d * t - p).length
                if best is None or dist < best[0]:
                    best = (dist, nm, t)
        trunkish = abs(p.x) < 0.62 or p.z < -0.3
        if best and best[0] < 0.5 and not trunkish:
            dist, nm, t = best
            if nm.endswith("UpperArm") and t < 0.25:
                w[nm] = 0.5 + 2 * t
                w["UpperTorso"] = 1 - w[nm]
            else:
                w[nm] = 1.0
        elif p.z > 0.9:
            w["UpperTorso"] = 1.0
        elif p.z > 0.25:
            u = (p.z - 0.25) / 0.65
            w["UpperTorso"], w["LowerTorso"] = u, 1 - u
        else:
            down = min(1, (0.25 - p.z) / 2.9)
            side = "Left" if p.x > 0 else "Right"
            lat = min(1, abs(p.x) / 0.55)
            leg = 0.55 * down * (0.35 + 0.65 * lat)
            w["LowerTorso"] = 1 - leg
            if p.z > -1.44:
                w[side + "UpperLeg"] = leg
            else:
                k = min(1, (-1.44 - p.z) / 0.5)
                w[side + "UpperLeg"] = leg * (1 - k)
                w[side + "LowerLeg"] = leg * k
        for nm, val in w.items():
            if val > 0.001:
                g[nm].add([v.index], val, "REPLACE")
    arm = bpy.data.objects["Armature"]
    ob.parent = arm
    ob.matrix_parent_inverse = arm.matrix_world.inverted()
    mod = ob.modifiers.get("Armature") or ob.modifiers.new("Armature", "ARMATURE")
    mod.object = arm


def outer_cage(ob, name, skirt_below=None, gap=0.05):
    inner = bpy.data.objects["YourClothingName_InnerCage"]
    for suffix in ("_InnerCage", "_OuterCage"):
        old = bpy.data.objects.get(name + suffix)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
    made = []
    for suffix in ("_InnerCage", "_OuterCage"):
        c = inner.copy()
        c.data = inner.data.copy()
        c.name = name + suffix
        c.parent = None
        c.matrix_world = inner.matrix_world.copy()
        for u in list(c.users_collection):
            u.objects.unlink(c)
        bpy.data.collections["Warstwowe"].objects.link(c)
        made.append(c)
    ic, oc = made
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    minz = min(v.co.z for v in bm.verts)
    armg = {g.index for g in ob.vertex_groups if "Arm" in g.name or "Hand" in g.name}
    vpart = []
    for v in ob.data.vertices:
        aw = sum(e.weight for e in v.groups if e.group in armg)
        vpart.append("arm" if aw > 0.5 else "trunk")
    bm.faces.ensure_lookup_table()
    fpart = []
    for f in bm.faces:
        arms_n = sum(1 for v in f.verts if vpart[v.index] == "arm")
        fpart.append("arm" if arms_n * 2 >= len(f.verts) else "trunk")
    segs = []
    for side in ("Left", "Right"):
        segs += [bone(side + "UpperArm"), bone(side + "LowerArm")]

    def part_of(p):
        if abs(p.x) < 0.5:
            return "trunk"
        for a0, a1 in segs:
            d = a1 - a0
            tt = max(0, min(1, (p - a0).dot(d) / d.length_squared))
            if (a0 + d * tt - p).length < 0.4:
                return "arm"
        return "trunk"
    tree = BVHTree.FromBMesh(bm)
    W = oc.matrix_world
    Wi = W.inverted()
    R = W.to_3x3()
    moved = 0

    def outermost(origin, d, want, reach):
        # first hit coming in from origin along d whose part matches `want`
        start, left = origin, reach
        for _ in range(8):
            hit = tree.ray_cast(start, d, left)
            if hit[0] is None:
                return None
            if fpart[hit[2]] == want:
                return hit[0]
            travelled = (hit[0] - start).length + 0.002
            start = hit[0] + d * 0.002
            left -= travelled
            if left <= 0:
                return None
        return None

    for v in oc.data.vertices:
        p = W @ v.co
        nrm = (R @ v.normal).normalized()
        want = part_of(p)
        if skirt_below is not None and minz - 0.05 < p.z < skirt_below:
            axis = Vector((0, 0, p.z))
            if abs(p.x) < 0.32 and abs(nrm.x) > 0.5:
                p = Vector((0.0, p.y, p.z))
                d = Vector((0, -1 if p.y < 0 else 1, 0))
            else:
                d = Vector((p.x, p.y, 0))
                if d.length < 1e-4:
                    continue
                d.normalize()
            q = outermost(axis + d * 3.0, -d, "trunk", 3.0)
            if q is not None:
                q = q + d * (gap + 0.06)
                if (q - axis).length > (p - axis).length:
                    p = q
            v.co = Wi @ p
            moved += 1
            continue
        q = outermost(p + nrm * 1.0, -nrm, want, 1.05)
        if q is not None:
            q = q + nrm * gap
            if (q - p).dot(nrm) > 0:
                v.co = Wi @ q
                moved += 1
    bm.free()
    return ic, oc, moved


def material(ob, name):
    mat = bpy.data.materials.get(name + "_mat") or bpy.data.materials.new(name + "_mat")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.get("pal") or nt.nodes.new("ShaderNodeTexImage")
    tex.name = "pal"
    tex.image = palette_image(name)
    tex.interpolation = "Closest"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    img = tex.image
    img.alpha_mode = "STRAIGHT"
    bsdf.inputs["Roughness"].default_value = 0.85
    ob.data.materials.clear()
    ob.data.materials.append(mat)


def export(name, ob, ic, oc):
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    arm = bpy.data.objects["Armature"]
    for o in (arm, ob, ic, oc):
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT, name + ".fbx"),
        use_selection=True,
        object_types={"ARMATURE", "MESH"},
        apply_scale_options="FBX_SCALE_ALL",
        add_leaf_bones=False,
        bake_anim=False,
        use_armature_deform_only=True,
        path_mode="COPY",
        embed_textures=True,
    )


BUILDERS = {
    "mage_robe": (lambda n: build_robe(n), -0.15),
    "cleric_robe": (lambda n: build_robe(n, flare=0.3, folds=0.02, sleeve_bell=0.36, hem_rows=3), -0.15),
    "hunter_coat": (build_coat, -0.15),
    "warrior_surcoat": (build_surcoat, None),
    "cape_long": (build_cape, None),
}


def make(name, do_export=True):
    global PTS
    PTS = cage_points()
    fn, skirt = BUILDERS[name]
    ob = fn(name)
    material(ob, name)
    weigh(ob)
    ic, oc, moved = outer_cage(ob, name, skirt)
    if do_export:
        export(name, ob, ic, oc)
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    return f"{name}: {len(ob.data.vertices)} verts, {tris} tris, cage moved {moved}"
