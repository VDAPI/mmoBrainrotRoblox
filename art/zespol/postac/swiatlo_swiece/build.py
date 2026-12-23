"""postac.swiatlo_swiece "Wieniec Swiec": five unlike candles that float in an arc behind the shoulders (worn light).

    bpy-python -I build.py b OUT_DIR VERSION      (b = thick pilgrims' candles; a, thin tapers, went out with v1)

Blender: Z up, the character's front is -Y, studs. Writes VERSION_light_swiece.glb (five groups light_swiece_1..5, each a
wax mesh, a flame mesh and the __ref/__up/__fwd markers), VERSION_atlas.png, VERSION_mr.png, VERSION_pomiary.json.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dane  # noqa: E402
import farba  # noqa: E402

TAU = math.pi * 2


class Mesh:
    """Vertices, faces and per-corner UVs in atlas pixels."""

    def __init__(self):
        self.v, self.f, self.uv, self.flat = [], [], [], []

    def add(self, verts, faces, uvs, flat=False):
        k = len(self.v)
        self.v += [tuple(p) for p in verts]
        for f in faces:
            self.f.append([k + i for i in f])
            self.uv.append([uvs[i] for i in f])
            self.flat.append(flat)

    def tris(self):
        return sum(len(f) - 2 for f in self.f)

    def build(self, name, mats, coll, weld=True):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        lay = me.uv_layers.new(name="UVMap")
        for poly, uvs, flat in zip(me.polygons, self.uv, self.flat):
            poly.use_smooth = not flat
            for li, (px, py) in zip(poly.loop_indices, uvs):
                lay.data[li].uv = (px / farba.N, 1 - py / farba.N)
        if weld:
            import bmesh
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            bm.to_mesh(me)
            bm.free()
        me.materials.append(mats)
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        return ob


def grid(rings, closed_uv, m, flip=False, flat=False, tri=False):
    """Rings of equal length joined by quads; closed_uv(i, j) -> pixel."""
    verts, uvs, faces = [], [], []
    w = len(rings[0])
    for i, ring in enumerate(rings):
        for j, p in enumerate(ring):
            verts.append(p)
            uvs.append(closed_uv(i, j))
    for i in range(len(rings) - 1):
        for j in range(w - 1):
            q = [i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j]
            # `tri`: the two sides of a sheet cut on the same diagonal, or a twisted one runs through itself
            for f in ([q[:3], [q[0], q[2], q[3]]] if tri else [q]):
                faces.append(f[::-1] if flip else f)
    m.add(verts, faces, uvs, flat)


class Candle:
    """The wax column: radius and lean as functions of angle and height, so the drips can lie on it."""

    def __init__(self, c, i):
        self.c, self.rng = c, np.random.default_rng(41 + 7 * i)
        self.ph = self.rng.uniform(0, TAU, 6)

    def axis(self, t):
        lx, ly = self.c["lean"]
        return lx * t * t, ly * t * t

    def r(self, a, t):
        c = self.c
        # a waist where the wax burned, a foot where it gathered, an oval that turns with the height
        base = c["r"] * (1 + c["foot"] * (1 - t) ** 3 - 0.05 * math.sin(math.pi * t))
        return base * (1 + c["rough"] * (math.sin(2 * a + self.ph[0] + 2 * t) + 0.6 * math.sin(3 * a + self.ph[1] - 3 * t)))

    def top(self, a):
        # the rim, molten down on the side the wax runs from
        d = math.cos(a - math.radians(self.c["melt"]))
        return self.c["h"] * (1 - self.c["dip"] * max(0, d) ** 2) + 0.012 * math.sin(3 * a + self.ph[2])

    def at(self, a, z, out=0.0):
        t = max(0.0, min(1.0, z / self.c["h"]))
        ax, ay = self.axis(t)
        r = self.r(a, t) + out
        return ax + r * math.cos(a), ay + r * math.sin(a), z


def column(m, cd, i):
    c, n = cd.c, cd.c["seg"]
    x0, y0, w, h = farba.BODY[i]
    lev = c["levels"]
    angles = [TAU * j / n for j in range(n + 1)]
    rings = [[cd.at(a, u * cd.top(a)) for a in angles] for u in lev]
    grid(rings, lambda k, j: (x0 + 2 + (w - 4) * j / n, y0 + 2 + (h - 4) * (1 - lev[k])), m)
    # the rim, the bowl and the pool of molten wax
    px, py, pr = farba.POOL[i]

    def disc(scale):
        return lambda k, j: (px + pr * scale[k] * math.cos(TAU * j / n), py - pr * scale[k] * math.sin(TAU * j / n))

    ax, ay = cd.axis(1)
    rim = rings[-1]
    inner = []
    for a, p in zip(angles, rim):
        r = c["r"] * 0.74
        inner.append((ax + r * math.cos(a), ay + r * math.sin(a), p[2] + 0.004 - 0.02 * c["h"]))
    pool_z = c["h"] * (1 - c["dip"]) - 0.035
    grid([rim, inner], disc((1.0, 0.74)), m)
    centre = (ax, ay, pool_z)
    uv = disc((0.74,))
    m.add(inner + [centre], [(j, j + 1, n + 1) for j in range(n)], [uv(0, j) for j in range(n + 1)] + [(px, py)])
    if not c.get("dish"):
        # the torn-off foot: tapers under the base
        low = [(p[0] * 0.55, p[1] * 0.55, -0.032 - 0.012 * math.sin(2 * a)) for a, p in zip(angles, rings[0])]
        grid([low, rings[0]], lambda k, j: (x0 + 2 + (w - 4) * j / n, y0 + h - 2 - 10 * k), m)
        m.add(low[:n], [tuple(range(n))[::-1]], [(px, py)] * n)
    return centre, rim


def drips(m, cd):
    x0, y0, w, h = farba.DRIP
    for k, (deg, start, end, width, fat) in enumerate(cd.c["drips"]):
        a = math.radians(deg)
        z0, z1 = cd.top(a) * start, end
        # down the side: thin at the top, a heavy tear at the end; past the base it hangs free
        steps = ((0.0, 1.25, 0.12), (0.45, 0.62, 0.5), (0.8, 0.95, 1.05), (0.95, 0.72, 0.95))
        if z0 - z1 < 0.16:
            steps = steps[::2] + steps[3:]
        rings, vs = [], []
        for u, wide, out in steps:
            z = z0 + (z1 - z0) * u
            wob = 0.10 * math.sin(3.1 * u + deg) * fat / cd.c["r"]
            ha = width * wide / 2 / cd.r(a, 0.5)
            pull = max(0.0, -z) * 0.1
            row = [Vector(cd.at(a + wob - ha, z, -0.02 - pull)), Vector(cd.at(a + wob, z, fat * out - pull)),
                   Vector(cd.at(a + wob + ha, z, -0.02 - pull))]
            rings.append(row)
            vs.append(u)
        tip = Vector(cd.at(a + 0.10 * math.sin(3.1 + deg) * fat / cd.c["r"], z1, fat * 0.35 - max(0, -z1) * 0.1))
        cx = x0 + (k % 3) * w / 3
        uv = lambda i, j: (cx + 2 + (w / 3 - 4) * j / 2, y0 + 3 + (h - 10) * vs[i])  # noqa: E731
        grid(rings, uv, m, flip=True)
        last = rings[-1]
        q = len(vs) - 1
        m.add(last + [tip], [(0, 3, 1), (1, 3, 2)] + ([(2, 3, 0)] if z1 < -0.03 else []),
              [uv(q, 0), uv(q, 1), uv(q, 2), (cx + w / 6, y0 + h - 3)])
        if z1 < -0.03:  # its back, seen under the base
            back = [r[0] for r in rings[-2:]] + [r[2] for r in rings[-2:]]
            m.add(back, [(0, 1, 3, 2)], [uv(q - 1, 0), uv(q, 0), uv(q - 1, 2), uv(q, 2)])


def dish(m, cd):
    c = cd.c["dish"]
    x0, y0, w, h = farba.BRASS
    n = c["seg"]
    r = c["r"]
    ang = [TAU * j / n + 0.2 for j in range(n + 1)]
    dent = lambda a: 1 + 0.035 * math.sin(2 * a + c["turn"]) + 0.02 * math.sin(5 * a)  # noqa: E731
    lift = lambda a: 0.02 * math.sin(a + c["turn"])  # noqa: E731
    prof = c["prof"]  # (share of r, z, share of the brass tile)
    rings = [[(r * s * math.cos(a) * dent(a), r * s * math.sin(a) * dent(a), z + lift(a) * s) for a in ang] for s, z, _ in prof]
    grid(rings, lambda k, j: (x0 + 2 + (w - 4) * j / n, y0 + 2 + (h - 4) * prof[k][2]), m)
    s, z, v = prof[0]
    m.add(rings[0][:n] + [(0, 0, z - c["spike"])], [(j, n, (j + 1) % n) for j in range(n)],
          [(x0 + 2 + (w - 4) * j / n, y0 + 2 + (h - 4) * v) for j in range(n)] + [(x0 + w / 2, y0 + 2)])
    if c.get("ear"):  # the finger ring of a chamber candlestick
        a0 = math.radians(c["ear"])
        d, side = Vector((math.cos(a0), math.sin(a0), 0)), Vector((-math.sin(a0), math.cos(a0), 0))
        o = d * (r * 1.32) + Vector((0, 0, prof[2][1] - 0.01))
        k = 7
        ring1 = [o + (d * math.cos(TAU * j / k) + Vector((0, 0, 1)) * math.sin(TAU * j / k)) * r * 0.36 for j in range(k + 1)]
        ring2 = [o + (d * math.cos(TAU * j / k) + Vector((0, 0, 1)) * math.sin(TAU * j / k)) * r * 0.22 for j in range(k + 1)]
        t = side * 0.022
        uv = lambda q, j: (x0 + 2 + (w - 4) * j / k, y0 + h * (0.55 + 0.35 * q))  # noqa: E731
        grid([[p + t for p in ring1], [p - t for p in ring1]], uv, m, flip=False)
        grid([[p - t for p in ring1], [p for p in ring2]], uv, m)
        grid([[p for p in ring2], [p + t for p in ring1]], uv, m)
    return rings


def paper(m, cd, rings):
    p = cd.c["paper"]
    x0, y0, w, h = farba.PAPER[p["tile"]]
    a = math.radians(p["at"])
    d, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
    n = p["seg"]
    left, right = [], []
    # its top edge lies on the lip and folds over it, following the lip's straight edge
    j = round((a - 0.2) / TAU * cd.c["dish"]["seg"] - 0.5) % cd.c["dish"]["seg"]
    for k, out, up in ((3, -0.004, 0.004), (2, 0.006, 0.003)):
        q0, q1 = Vector(rings[k][j]), Vector(rings[k][j + 1])
        mid, along = (q0 + q1) / 2, (q1 - q0).normalized()
        for row, s in ((left, -1), (right, 1)):
            row.append(mid + along * (s * p["w"] / 2) + d * out + Vector((0, 0, up)))
    top = (left[1] + right[1]) / 2
    for i in range(1, n + 1):
        u = i / n
        # hangs from its seal, blown a little aside, curling at the end
        c = top + d * (p["blow"] * u * u + 0.012 * math.sin(3 * u)) + Vector((0, 0, -p["len"] * u))
        turn = p["twist"] * u
        s = side * math.cos(turn) + d * math.sin(turn)
        left.append(c - s * p["w"] / 2)
        right.append(c + s * p["w"] / 2)
    right[-1].z += 0.05  # torn
    rows = [[a_, b_] for a_, b_ in zip(left, right)]
    uv = lambda i, j: (x0 + 1 + (w - 2) * j, y0 + 1 + (h - 2) * share[i])  # noqa: E731
    share = [0.0, 0.03] + [0.03 + 0.97 * i / n for i in range(1, n + 1)]
    thick = [Vector((0, 0, 0.002)), (d + Vector((0, 0, 1))) * 0.0015] + [d * 0.002] * n  # on the lip it lies, below it hangs
    grid([[q + o for q in r] for r, o in zip(rows, thick)], uv, m, flip=True, flat=True, tri=True)
    grid([[q - o for q in r] for r, o in zip(rows, thick)], uv, m, flat=True, tri=True)


def wick(m, cd, centre, rim):
    x0, y0, w, h = farba.WICK
    o = Vector(centre)
    b = cd.c["wick"]
    # the flame stands on the wax's highest point, not behind its rim: seen from the side its round foot is whole
    foot = max(p[2] for p in rim) - o.z - 0.015
    pts = [o - Vector((0, 0, 0.01)), o + Vector((b[0] * 0.35, b[1] * 0.35, foot)), o + Vector((b[0], b[1], foot + 0.1))]  # its end hides in the flame until a gust lays it down
    rad = (0.02, 0.017, 0.02)
    rings = [[p + Vector((math.cos(TAU * j / 3), math.sin(TAU * j / 3), 0)) * r for j in range(4)] for p, r in zip(pts, rad)]
    uv = lambda i, j: (x0 + 2 + (w - 4) * j / 3, y0 + h - 3 - (h - 6) * i / 2)  # noqa: E731
    grid(rings, uv, m)
    m.add(rings[-1][:3], [(0, 1, 2)], [uv(2, j) for j in range(3)])
    return pts[1]


def flame(o, size, seg, rows, lean):
    """A tongue: round below, drawn out and bent at the tip."""
    m = Mesh()
    w, h = size
    pt = lambda u: o + Vector((lean[0] * u * u - 0.035 * math.sin(math.pi * u) * math.copysign(h, lean[0]), lean[1] * u * u, h * u))  # noqa: E731
    rings = []
    for u, r in rows:
        c = pt(u)
        rings.append([c + Vector((math.cos(TAU * j / seg), math.sin(TAU * j / seg), 0)) * w / 2 * r for j in range(seg + 1)])
    x0, y0, fw, fh = farba.FIRE  # bright below, amber at the tip: seen only where Neon shows a texture (WPISY 1)
    uv = lambda u: (x0 + fw / 2, y0 + 3 + (fh - 6) * (1 - u))  # noqa: E731
    grid(rings, lambda i, j: uv(rows[i][0]), m)
    top, low = pt(1), pt(0)
    m.add(rings[-1][:seg] + [top], [(j, (j + 1) % seg, seg) for j in range(seg)], [uv(rows[-1][0])] * seg + [uv(1)])
    m.add(rings[0][:seg] + [low], [((j + 1) % seg, j, seg) for j in range(seg)], [uv(rows[0][0])] * seg + [uv(0)])
    return m


def mat(name, color=None, atlas=None, mr=None, glow=0.0, alpha=1.0):
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    if color:
        rgb = [farba.lin(int(color[k:k + 2], 16) / 255) for k in (1, 3, 5)]
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = glow
        b.inputs["Alpha"].default_value = alpha
    if atlas:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = atlas
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        t2 = nt.nodes.new("ShaderNodeTexImage")
        t2.image = mr
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(t2.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], b.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], b.inputs["Metallic"])
    return mt


def image(name, arr, path, raw=False):
    n = arr.shape[0]
    im = bpy.data.images.new(name, n, n)
    if raw:
        im.colorspace_settings.name = "Non-Color"
    px = np.ones((n, n, 4), np.float32)
    px[..., :3] = arr[::-1]
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw, im.file_format = path, "PNG"
    im.save()
    im.pack()
    return im


def bake_ao(obs):
    """How much sky each texel sees; every candle alone, as it floats."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.threads_mode, sc.render.threads = "FIXED", 1
    sc.cycles.samples = 48
    sc.world = bpy.data.worlds.new("ao")
    sc.world.light_settings.distance = 0.35
    im = bpy.data.images.new("ao", farba.N, farba.N, float_buffer=True)
    im.generated_color = (1, 1, 1, 1)
    m = bpy.data.materials.new("ao")
    m.use_nodes = True
    t = m.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = im
    m.node_tree.nodes.active = t
    keep = [o.data.materials[0] for o in obs]
    for k, o in enumerate(obs):
        o.location = (6 * k, 0, 0)
        o.data.materials[0] = m
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.bake(type="AO", margin=4, use_clear=False)
    for o, mt in zip(obs, keep):
        o.location = (0, 0, 0)
        o.data.materials[0] = mt
        o.select_set(False)
    px = np.empty(farba.N * farba.N * 4, np.float32)
    im.pixels.foreach_get(px)
    return px.reshape(farba.N, farba.N, 4)[::-1, :, 0]


def main():
    variant, out, ver = sys.argv[-3:]
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    coll = bpy.context.scene.collection
    candles = dane.VARIANTS[variant]
    dummy = mat("tmp")
    wax, tris, report = [], [], []
    for i, c in enumerate(candles):
        cd, m = Candle(c, i), Mesh()
        centre, rim = column(m, cd, i)
        drips(m, cd)
        if c.get("dish"):
            rings = dish(m, cd)
        if c.get("paper"):
            paper(m, cd, rings)
        o = wick(m, cd, centre, rim)
        fh = c["flame"]
        fire = flame(o + Vector((0, 0, 0.0)), (fh * 0.46, fh * 1.04), 5,
                     ((0.035, 0.44), (0.12, 0.80), (0.25, 1.0), (0.41, 0.93), (0.60, 0.65), (0.80, 0.31)), c["flick"])
        wax.append((m, fire, o))
        n = (m.tris(), fire.tris())
        tris.append(n)
        report.append({"model": f"light_swiece_{i + 1}", "wysokosc_wosku": round(c["h"], 2), "srednica": round(2 * c["r"], 2),
                       "spodek": bool(c.get("dish")), "pasek": bool(c.get("paper")), "trojkaty": sum(n)})
        print(i + 1, n, sum(n), flush=True)
    obs = [w[0].build(f"light_swiece_{i + 1}_wosk", dummy, coll) for i, w in enumerate(wax)]
    ao = bake_ao(obs)
    color, mr = farba.paint(candles, variant, ao)
    atlas = image("swiece_atlas", color, f"{out}/{ver}_atlas.png")
    mr_im = image("swiece_mr", mr, f"{out}/{ver}_mr.png", raw=True)
    wm = mat("Swiece_Wosk", atlas=atlas, mr=mr_im)
    neon = mat("Swiece_Plomien", atlas=atlas, mr=mr_im)
    mark = mat("Znacznik", "#808080")
    for i, (_, fire, o) in enumerate(wax):
        name = f"light_swiece_{i + 1}"
        root = bpy.data.objects.new(name, None)
        coll.objects.link(root)
        mid = Vector((0, 0, candles[i]["h"] / 2))
        obs[i].data.materials[0] = wm
        parts = [obs[i], fire.build(f"{name}_glow_plomien", neon, coll)]
        for part in parts:
            for v in part.data.vertices:
                v.co -= mid
        for tag, at in (("ref", (0, 0, 0)), ("up", (0, 0, 2)), ("fwd", (0, -2, 0))):
            bpy.ops.mesh.primitive_cube_add(size=1)
            cube = bpy.context.object
            cube.name = cube.data.name = f"{name}__{tag}"
            cube.data.materials.append(mark)
            cube.location = at
            parts.append(cube)
        for part in parts:
            part.parent = root
        # apart in the file, so they can be told from one another after the import
        root.location = ((i - 2) * 3, 0, 0)
        report[i]["plomien_nad_srodkiem"] = round(o.z - mid.z + candles[i]["flame"] * 0.4, 3)
    glb = f"{out}/{ver}_light_swiece.glb"
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_yup=True, export_apply=True,
                              export_animations=False)
    data = {"wersja": ver, "wariant": variant, "swiece": report, "trojkaty_razem": sum(sum(n) for n in tris),
            "limit": "5 x 280", "atlas": farba.N, "czesci_w_grze": 10, "glb_kB": round(os.path.getsize(glb) / 1024)}
    json.dump(data, open(f"{out}/{ver}_pomiary.json", "w"), indent=1)
    print(json.dumps(data))


main()
