"""postac.swiatlo_now "Srebrny Now" (light_now): the Silver Crescent, a worn light. Geometry, painted atlas, GLB, measures.

    bpy-python -I build.py VARIANT OUT_DIR VERSION      (VARIANT: a key of dane.VARIANTS)

Writes VERSION_light_now.glb: five groups light_now_ksiezyc, _blask2.._blask4, _dzwonki (one model each in the game, every
one with its __ref / __up / __fwd markers), VERSION_atlas / _normal / _metal / _rough.png, VERSION_pomiary.json.
Blender: Z up, the wearer's front is -Y; the origin of every group = the lowest point of the belly.
"""
import json
import math
import os
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dane  # noqa: E402
import farba  # noqa: E402

LIMIT = 1000


class Mesh:
    def __init__(self):
        self.v, self.f, self.uv, self.smooth = [], [], [], []

    def add(self, verts, faces, uvs, smooth=True):
        """uvs: one per vertex, or one list per face."""
        k = len(self.v)
        self.v += [tuple(p) for p in verts]
        for i, f in enumerate(faces):
            self.f.append([k + j for j in f])
            self.uv.append([uvs[j] for j in f] if len(uvs) == len(verts) and not isinstance(uvs[0], list) else uvs[i])
            self.smooth.append(smooth)

    def tris(self):
        return sum(len(f) - 2 for f in self.f)

    def mirror(self):
        self.v = [(-x, y, z) for x, y, z in self.v]
        self.f, self.uv = [f[::-1] for f in self.f], [u[::-1] for u in self.uv]

    def build(self, name, mat, coll, sharp=40):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        lay = me.uv_layers.new(name="UVMap")
        for poly, uvs, s in zip(me.polygons, self.uv, self.smooth):
            poly.use_smooth = s
            for li, (px, py) in zip(poly.loop_indices, uvs):
                lay.data[li].uv = (px / farba.N, 1 - py / farba.N)
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(sharp):
                e.smooth = False
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        return ob


class Sheet:
    """The bent plane the crescent is cut from: (phi degrees from the lowest point, radius, height over it) -> point."""

    def __init__(self, c):
        self.c = c
        self.hook = Vector(dane.bent(c, c.get("hook", 0), c["R"]))

    def flat(self, phi, rho):
        return Vector(dane.bent(self.c, phi, rho)) - self.hook

    def at(self, phi, rho, h=0.0):
        p = self.flat(phi, rho)
        if not h:
            return p
        du = self.flat(phi + 0.5, rho) - self.flat(phi - 0.5, rho)
        dr = self.flat(phi, rho + 0.01) - self.flat(phi, rho - 0.01)
        n = du.cross(dr).normalized()  # to the back
        return p + n * (h if n.y > 0 else -h)


# across the crescent: share of its width, height in halves of its thickness
SECTION = ((0.0, 0.0), (0.115, 0.92), (0.43, 0.74), (0.80, 0.74), (1.0, 0.0))


def section_h(s):
    for (a, ha), (b, hb) in zip(SECTION, SECTION[1:]):
        if s <= b:
            return ha + (hb - ha) * (s - a) / (b - a)
    return SECTION[-1][1]


class Crescent:
    def __init__(self, c):
        self.c, self.sheet = c, Sheet(c)
        self.R, self.horn, self.turn = c["R"], c["horn"], c["turn"]
        self.arc = math.radians(2 * self.horn) * (self.R - c["belly"] * 0.4)

    def width(self, u):
        return self.R - dane.radius_in(self.c, (2 * u - 1) * self.horn)

    def thick(self, u):
        return self.c["thick"] * min(1.0, 0.25 + 0.75 * math.sqrt(max(0, self.width(u)) / self.c["belly"]) * 1.15)

    def dent(self, u):
        """The outer edge knocked in: old falls."""
        out = 0.0
        for at, deep, wide in self.c.get("dents", ((0.27, 0.05, 0.012), (0.655, 0.035, 0.010), (0.83, 0.045, 0.011))):
            out += deep * math.exp(-((u - at) / wide) ** 2)
        return out

    def point(self, u, s, side, lift=0.0, h=None):
        """u along 0..1 (0 = the horn on the wearer's right), s across, side +1 back, -1 front."""
        w = max(self.width(u), 0.012)
        rho = self.R - s * w - self.dent(u) * max(0, 1 - 2.2 * s)
        if self.c.get("kink") and u > self.c.get("crack", 0.8):  # the horn riveted back a little askew
            rho -= self.c["kink"] * min(1, 0.55 + (u - self.c.get("crack", 0.8)) * 5)
        k = section_h(s) if h is None else h
        return self.sheet.at((2 * u - 1) * self.horn + self.turn, rho, side * (k * self.thick(u) + lift))

    def breaks(self):
        q = self.c.get("crack", 0.8)
        return (q - 0.004, q + 0.004) if self.c.get("kink") else ()

    def steps(self):
        n = self.c["seg"]
        # closer together towards the horns, and exact at the ends of the atlas rows
        us = sorted({round(0.5 + 0.5 * math.sin((i / n - 0.5) * math.pi) * 0.35 + 0.65 * (i / n - 0.5), 5) for i in range(n + 1)}
                    | {k / farba.ROWS for k in range(1, farba.ROWS)} | set(self.breaks()))
        us = [u for i, u in enumerate(us) if i == 0 or u - us[i - 1] > 0.0085 or any(abs(u - k) < 1e-6 for k in (1 / 3, 2 / 3, *self.breaks()))]
        us[0], us[-1] = 0.0, 1.0
        return us

    def body(self, m):
        us = self.steps()
        for a, b in zip(us, us[1:]):
            k = min(farba.ROWS - 1, int((a + b) / 2 * farba.ROWS))
            for side in (1, -1):
                for (s0, _), (s1, _) in zip(SECTION, SECTION[1:]):
                    q = [(a, s0), (b, s0), (b, s1), (a, s1)]
                    m.add([self.point(u, s, side) for u, s in q], [(3, 2, 1, 0) if side > 0 else (0, 1, 2, 3)],
                          [farba.row_uv(u, s)(k) for u, s in q])

    def limb(self):
        """The lit limb, both faces: a thin new moon inside the old one, laid in the channel, torn where the horn broke."""
        m = Mesh()
        us, gap = [u for u in self.steps() if 0.02 < u < 0.98], self.breaks()
        end = {us[0], us[-1]}  # drawn out to points
        for a, b in zip(us, us[1:]):
            if gap and abs(a - gap[0]) < 1e-5:
                continue
            for side in (1, -1):
                p = [self.point(u, s, side, 0.006) for u, s in ((a, 0.28 if a in end else 0.18), (b, 0.28 if b in end else 0.18),
                                                              (b, 0.30 if b in end else 0.385), (a, 0.30 if a in end else 0.385))]
                m.add(p, [(3, 2, 1, 0) if side > 0 else (0, 1, 2, 3)], [(2, 2)] * 4)
        return m

    def flash(self, i):
        """The flash at place i: a four-pointed glint that lies hidden inside the silver. LightLook.glow swells a glowing
        part round its middle by 35 %, so in its beat the glint comes out through both faces and sinks back, with no code
        of its own."""
        m = Mesh()
        u0 = (0.26, 0.42, 0.58, 0.74)[i]
        along = 0.36 * min(1, self.width(u0) / 0.5) / self.arc
        for side in (1, -1):
            ring = []
            for k in range(8):
                r = 1.0 if k % 2 == 0 else 0.2
                a = math.tau * k / 8
                ring.append(self.point(u0 + along * r * math.cos(a), 0.47 + 0.32 * r * math.sin(a), side, h=0.67))
            mid = self.point(u0, 0.47, side, h=0.67)
            m.add(ring + [mid], [(k, (k + 1) % 8, 8) if side < 0 else ((k + 1) % 8, k, 8) for k in range(8)], [(2, 2)] * 9)
        return m


def tile(rect, u, v):
    x, y, w, h = rect
    return (x + 2 + (w - 4) * u, y + 2 + (h - 4) * v)


def tube(m, pts, r, sides, rect, caps=True):
    """A round bar through the points."""
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = d.orthogonal().normalized() if i == 0 else (last - d * last.dot(d)).normalized()  # noqa: F821
        last = a  # noqa: F841
        b = d.cross(a)
        rings.append([p + (a * math.cos(math.tau * j / sides) + b * math.sin(math.tau * j / sides)) * r for j in range(sides)])
    n = len(pts) - 1
    for i in range(n):
        for j in range(sides):
            j2 = (j + 1) % sides
            m.add([rings[i][j], rings[i][j2], rings[i + 1][j2], rings[i + 1][j]], [(0, 1, 2, 3)],
                  [tile(rect, j / sides, i / n), tile(rect, (j + 1) / sides, i / n), tile(rect, (j + 1) / sides, (i + 1) / n),
                   tile(rect, j / sides, (i + 1) / n)])
    if caps:
        m.add(rings[0], [tuple(range(sides))[::-1]], [tile(rect, 0.5, 0.5)] * sides)
        m.add(rings[-1], [tuple(range(sides))], [tile(rect, 0.5, 0.5)] * sides)


def plate(m, frame, w, h, t, rect):
    """A riveted plate with cut corners; frame: x along, y out of the face, z across."""
    c = 0.28 * min(w, h)
    out = [(-w / 2 + c, -h / 2), (w / 2 - c, -h / 2), (w / 2, -h / 2 + c), (w / 2, h / 2 - c), (w / 2 - c, h / 2), (-w / 2 + c, h / 2),
           (-w / 2, h / 2 - c), (-w / 2, -h / 2 + c)]
    top = [frame @ Vector((x * 0.9, t, z * 0.9)) for x, z in out]
    low = [frame @ Vector((x, -0.02, z)) for x, z in out]
    uv = [tile(rect, x / w + 0.5, z / h + 0.5) for x, z in out]
    m.add(top, [tuple(range(8))[::-1]], uv, False)
    for i in range(8):
        j = (i + 1) % 8
        m.add([low[i], low[j], top[j], top[i]], [(3, 2, 1, 0)], [uv[i], uv[j], uv[j], uv[i]], False)


def mend(m, cr, at):
    """The broken horn: a brass plate on each face over the crack."""
    for side in (1, -1):
        s = 0.70
        o = cr.point(at, s, side)
        x = (cr.point(at + 0.01, s, side) - cr.point(at - 0.01, s, side)).normalized()
        z = (cr.point(at, s + 0.1, side) - cr.point(at, s - 0.1, side)).normalized()
        y = x.cross(z).normalized()
        if y.y * side < 0:
            y = -y
        z = y.cross(x) * (1 if y.cross(x).dot(z) > 0 else -1)
        x = z.cross(y) * -1
        if Matrix((x, y, z)).determinant() < 0:
            x = -x
        f = Matrix((x, y, z)).transposed().to_4x4()
        f.translation = o
        k = Mesh()
        plate(k, f, 0.36, cr.width(at) * 0.46, 0.03, farba.PLATE)
        m.add(k.v, k.f, k.uv, False)


def bell(m, o, r, h, sides=8):
    """An open bell hung by its crown at `o`; its clapper shows under the lip."""
    prof = ((0.14, 0.0, 0.0), (0.56, -0.13, 0.18), (0.68, -0.68, 0.7), (1.0, -1.0, 1.0))
    rings = [[o + Vector((r * s * math.cos(math.tau * j / sides), r * s * math.sin(math.tau * j / sides), h * z))
              for j in range(sides)] for s, z, _ in prof]
    for i in range(len(prof) - 1):
        for j in range(sides):
            j2 = (j + 1) % sides
            m.add([rings[i][j], rings[i + 1][j], rings[i + 1][j2], rings[i][j2]], [(0, 1, 2, 3)],
                  [tile(farba.BELLS, j / sides, prof[i][2]), tile(farba.BELLS, j / sides, prof[i + 1][2]),
                   tile(farba.BELLS, (j + 1) / sides, prof[i + 1][2]), tile(farba.BELLS, (j + 1) / sides, prof[i][2])])
    m.add([p + Vector((0, 0, h * 0.02)) for p in rings[-1]], [tuple(range(sides))[::-1]], [tile(farba.WIRE, 0.45, 0.45)] * sides)
    c, q = o + Vector((0, 0, -h * 1.04)), r * 0.26
    p = [c + Vector(v) * q for v in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1.2))]
    m.add(p, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)], [tile(farba.BELLS, 0.3, 0.97)] * 6)


def bells(cr):
    """Three unlike bells on wires from one ring at the moon's lowest point."""
    m = Mesh()
    ring = [Vector((0.075 * math.sin(math.tau * i / 7), 0, 0.02 + 0.095 * math.cos(math.tau * i / 7))) for i in range(8)]
    tube(m, ring, 0.018, 3, farba.WIRE, False)
    side = ((-0.2, 0.10, 0.12, 0.23), (-0.02, 0.36, 0.15, 0.3), (0.19, 0.60, 0.13, 0.25))
    for x, drop, r, h in side if cr.c.get("side_bells") else ((-0.29, 0.13, 0.13, 0.25), (0.0, 0.24, 0.165, 0.32), (0.27, 0.09, 0.11, 0.21)):
        top = Vector((0, 0, -0.07))
        end = Vector((x, 0, -0.07 - drop))
        tube(m, [top, (top + end) / 2 + Vector((x * 0.16, 0, 0.012)), end + Vector((0, 0, -0.01))], 0.015, 3, farba.WIRE, False)
        bell(m, end, r, h, 6 if r < 0.14 else 8)
    return m


def image(name, arr, path, raw):
    n = arr.shape[0]
    im = bpy.data.images.new(name, n, n)
    if raw:
        im.colorspace_settings.name = "Non-Color"
    px = np.ones((n, n, 4), np.float32)
    px[..., :3] = arr[::-1] if arr.ndim == 3 else arr[::-1, :, None]
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw, im.file_format = path, "PNG"
    im.save()
    im.pack()
    return im


def silver(maps):
    m = bpy.data.materials.new("Now_Srebro")
    m.use_nodes, m.use_backface_culling = True, True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tex = {}
    for k in ("color", "normal", "mr"):
        tex[k] = nt.nodes.new("ShaderNodeTexImage")
        tex[k].image = maps[k]
    sp, nm = nt.nodes.new("ShaderNodeSeparateColor"), nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tex["color"].outputs[0], b.inputs["Base Color"])
    nt.links.new(tex["mr"].outputs[0], sp.inputs[0])
    nt.links.new(sp.outputs[1], b.inputs["Roughness"])
    nt.links.new(sp.outputs[2], b.inputs["Metallic"])
    nt.links.new(tex["normal"].outputs[0], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], b.inputs["Normal"])
    return m


def plain(name, color, glow=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes, m.use_backface_culling = True, True
    b = m.node_tree.nodes["Principled BSDF"]
    rgb = [float(v) for v in farba.lin(farba.rgb(color))]
    b.inputs["Base Color"].default_value = b.inputs["Emission Color"].default_value = (*rgb, 1)
    b.inputs["Emission Strength"].default_value = glow
    return m


def main():
    variant, out, ver = sys.argv[-3:]
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    coll = bpy.context.scene.collection
    c = dane.VARIANTS[variant]
    cr = Crescent(c)
    crack = c.get("crack", 0.8) if c["broken"] else None
    color, normal, metal, rough = farba.paint(cr.arc, cr.width, crack)
    path = lambda k: f"{out}/{ver}_{k}.png"  # noqa: E731
    maps = {"color": image("now_atlas", color, path("atlas"), False), "normal": image("now_normal", normal, path("normal"), True)}
    image("now_metal", metal, path("metal"), True)
    image("now_rough", rough, path("rough"), True)
    maps["mr"] = image("now_mr", np.stack((np.zeros_like(rough), rough, metal), -1), os.path.join(tempfile.gettempdir(), f"{ver}_now_mr.png"), True)
    mat, neon, limb, mark = silver(maps), plain("Now_Blask", dane.GLOW, 1.0), plain("Now_Rabek", dane.LIMB, 1.0), plain("Znacznik", "#808080")

    moon = Mesh()
    cr.body(moon)
    if crack:
        mend(moon, cr, crack)
    flash = [cr.flash(i) for i in range(dane.STEPS)]
    chime = bells(cr)
    lit = cr.limb()
    if c.get("mirror"):
        for m in (moon, lit, chime, *flash):
            m.mirror()
    groups = [("light_now_ksiezyc", [("srebro", moon, mat), ("rabek", lit, limb), ("glow_blask1", flash[0], neon)])]
    groups += [(f"light_now_blask{i + 1}", [("glow", flash[i], neon)]) for i in range(1, dane.STEPS)]
    groups.append(("light_now_dzwonki", [("mosiadz", chime, mat)]))
    tris, pts = {}, []
    for k, (name, parts) in enumerate(groups):
        root = bpy.data.objects.new(name, None)
        coll.objects.link(root)
        obs = [m.build(f"{name}_{tag}", mt, coll) for tag, m, mt in parts]
        for ob in obs:
            tris[ob.name] = sum(len(p.vertices) - 2 for p in ob.data.polygons)
            pts += [v.co.copy() for v in ob.data.vertices]
        for tag, at in (("ref", (0, 0, 0)), ("up", (0, 0, 2)), ("fwd", (0, -2, 0))):
            bpy.ops.mesh.primitive_cube_add(size=1)
            cube = bpy.context.object
            cube.name = cube.data.name = f"{name}__{tag}"
            cube.data.materials.append(mark)
            cube.location = at
            obs.append(cube)
        for ob in obs:
            ob.parent = root
        root.location = (k * 6, 0, 0)  # apart, to be told from one another after the import
    glb = f"{out}/{ver}_light_now.glb"
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_yup=True, export_animations=False)
    size = [round(max(p[i] for p in pts) - min(p[i] for p in pts), 2) for i in range(3)]
    rep = {"wersja": ver, "wariant": variant, "trojkaty": tris, "trojkaty_razem": sum(tris.values()), "limit_trojkaty": LIMIT,
           "wymiary_szer_gl_wys": size, "szerokosc_brzucha": c["belly"], "grubosc": round(2 * c["thick"], 3), "atlas": farba.N,
           "modele_w_grze": len(groups), "czesci_w_grze": len(tris), "miejsce_w_ukladzie_gracza": c["at"],
           "glb_kB": round(os.path.getsize(glb) / 1024)}
    json.dump(rep, open(f"{out}/{ver}_pomiary.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(rep, ensure_ascii=False))


main()
