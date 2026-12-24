# Vaelthorn: bottle icon kit (Blender 5 / Cycles). Geometry helpers, painted glass / liquid / metal / leaf materials,
# light rig, auto framing and the Pillow finish. Used by butelki.py. Front of an icon = -Y, base at z = 0.
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageChops, ImageEnhance, ImageFilter

RES = 512
R = random.Random(1)
D = bpy.data


def lin(c, k=1.0):
    """'#RRGGBB' or tuple -> linear rgba, times k."""
    if isinstance(c, str):
        c = c.lstrip("#")
        v = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    else:
        v = list(c[:3])
    return (v[0] * k, v[1] * k, v[2] * k, 1.0)


def mixc(a, b, t):
    a, b = lin(a), lin(b)
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))


# ------------------------------------------------------------------------------------------------ scene

def reset(seed=1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    R.seed(seed)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.samples = 26
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.04
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.max_bounces = 5
    c.diffuse_bounces = 1
    c.glossy_bounces = 2
    c.transmission_bounces = 2
    c.transparent_max_bounces = 28
    c.caustics_reflective = c.caustics_refractive = False
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 2
    sc.render.resolution_x = sc.render.resolution_y = RES
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    w = D.worlds.new("w")
    sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    T = G(w.node_tree)
    tc = T("TexCoord")
    sep = T("SeparateXYZ", Vector=tc.outputs["Generated"])
    ramp = T.ramp(sep.outputs[2], [(0.0, (0.10, 0.07, 0.05)), (0.5, (0.05, 0.05, 0.06)), (0.62, (0.42, 0.40, 0.40)),
                                   (0.8, (0.12, 0.13, 0.16))])
    out = [n for n in w.node_tree.nodes if n.type == "OUTPUT_WORLD"] or [T("OutputWorld")]
    w.node_tree.links.new(T("Background", Color=ramp, Strength=0.8).outputs[0], out[0].inputs[0])
    light((-5, -5.5, 6.5), (1.5, 3.2), 620, (1.0, 0.88, 0.70))
    light((5.0, 2.5, 4.5), (0.9, 3.6), 420, (0.62, 0.78, 1.0))
    light((4.5, -5, 0.4), (1.0, 2.2), 90, (1.0, 0.72, 0.45))
    light((-5.0, 3.0, 2.0), (0.5, 3.4), 170, (1.0, 0.9, 0.8))
    for loc, sz, pw, col in (((-6.2, -6.0, 3.4), (1.5, 4.2), 700, (1.0, 0.95, 0.86)),
                             ((6.5, -3.0, 2.4), (0.7, 4.0), 260, (0.75, 0.86, 1.0))):
        o = light(loc, sz, pw, col)
        o.visible_diffuse = False


def light(loc, size, power, color):
    l = D.lights.new("a", "AREA")
    l.shape = "RECTANGLE"
    l.size, l.size_y = size
    l.energy = power
    l.color = color
    o = D.objects.new("a", l)
    o.location = loc
    o.rotation_euler = (Vector((0, 0, 1.2)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o


# ------------------------------------------------------------------------------------------------ node graph

class G:
    """Tiny node builder: g("TexNoise", Scale=3) adds ShaderNodeTexNoise and links/sets its inputs."""

    def __init__(self, tree):
        self.t = tree

    def __call__(self, kind, props=None, **inp):
        n = self.t.nodes.new("ShaderNode" + kind)
        for k, v in (props or {}).items():
            setattr(n, k, v)
        for k, v in inp.items():
            self.set(n.inputs[k.replace("_", " ")] if k.replace("_", " ") in n.inputs else n.inputs[int(k[1:])], v)
        return n

    def set(self, sock, v):
        if isinstance(v, bpy.types.Node):
            v = v.outputs[0]
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        else:
            sock.default_value = v

    def ramp(self, fac, stops):
        n = self("ValToRGB")
        self.set(n.inputs[0], fac)
        e = n.color_ramp.elements
        while len(e) < len(stops):
            e.new(0.5)
        for i, (p, c) in enumerate(stops):
            e[i].position = p
            e[i].color = lin(c) if isinstance(c, str) else ((c, c, c, 1) if isinstance(c, (int, float)) else (*c[:3], 1))
        return n.outputs[0]

    def m(self, op, a, b=0.0, c=0.0, clamp=False):
        n = self("Math", {"operation": op, "use_clamp": clamp})
        for s, v in zip(n.inputs, (a, b, c)):
            self.set(s, v)
        return n.outputs[0]

    def mix(self, f, a, b, mode="MIX"):
        n = self("Mix", {"data_type": "RGBA", "blend_type": mode})
        self.set(n.inputs[0], f)
        self.set(n.inputs[6], a)
        self.set(n.inputs[7], b)
        return n.outputs[2]

    def shade(self, f, a, b):
        n = self("MixShader")
        for s, v in zip(n.inputs, (f, a, b)):
            self.set(s, v)
        return n.outputs[0]


def mat(name="m"):
    m = D.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    m.node_tree.nodes.clear()
    g = G(m.node_tree)

    def done(sh):
        o = g("OutputMaterial")
        g.set(o.inputs[0], sh)
        return m
    return g, done


def glass(tint="#BFD2D0", body=0.16, edge=0.8, frost=0.0, rough=0.04, wash=0.07):
    """Hand painted glass: clear in the middle, dark at the silhouette, sharp window highlights."""
    g, done = mat("glass")
    lw = g("LayerWeight", Blend=0.5)
    face = lw.outputs["Facing"]
    tr = g("BsdfTransparent", Color=lin(g_mix("#FFFFFF", tint, 0.35)))
    film = g("Emission", Color=lin(tint, wash), Strength=1.0)
    a = g.shade(body, tr, film)
    dark = g("Emission", Color=lin(tint, 0.05), Strength=1.0)
    ring = g.ramp(face, [(0.55, 0.0), (0.74, edge), (0.86, edge), (0.97, 0.25)])
    a = g.shade(ring, a, dark)
    if frost > 0:
        no = g("TexNoise", Vector=g("TexCoord").outputs["Object"], Scale=3.2, Detail=7.0, Roughness=0.72)
        f = g.m("MULTIPLY", g.ramp(no, [(0.44, 0.0), (0.62, 1.0)]), frost)
        a = g.shade(f, a, g("BsdfDiffuse", Color=lin("#E4F4FF")))
    glo = g("BsdfGlossy", Color=(1, 1, 1, 1), Roughness=rough)
    fr = g.m("ADD", g.m("MULTIPLY", g("Fresnel", IOR=1.5), 1.1), 0.045)
    fr = g.m("MULTIPLY", fr, g.m("SUBTRACT", 1.0, g("NewGeometry").outputs["Backfacing"]), clamp=True)
    return done(g.shade(fr, a, glo))


def g_mix(a, b, t):
    return mixc(a, b, t)


def liquid(dark, mid, bright, fill=0.55, power=1.0, scale=1.25, h=1.6, swirl=1.0, seed=0.0, top=None):
    """Glowing liquid: bright caustic strands over a deep base. fill = how much the front hides what floats inside."""
    g, done = mat("liquid")
    tc = g("TexCoord").outputs["Object"]
    mp = g("Mapping", Vector=tc)
    mp.inputs["Location"].default_value = (seed * 3.1, seed * 1.7, seed)
    mp.inputs["Scale"].default_value = (1.0, 1.0, 1.55)
    mp.inputs["Rotation"].default_value = (0.25, 0.45, 0)
    no = g("TexNoise", Vector=mp, Scale=scale * 0.8, Detail=1.6, Roughness=0.45, Distortion=2.4)
    n2 = g("TexNoise", Vector=mp, Scale=scale * 1.25, Detail=1.2, Roughness=0.45, Distortion=3.4)
    base = g.ramp(no, [(0.30, dark), (0.43, mixc(dark, mid, 0.45)), (0.50, mid), (0.60, mixc(dark, mid, 0.6)), (0.74, dark)])
    fine = g.ramp(n2, [(0.465, 0.0), (0.497, 1.0), (0.512, 0.35), (0.56, 0.0)])
    big = g.ramp(no, [(0.40, 0.0), (0.50, 1.0), (0.62, 0.1)])
    col = g.mix(g.m("MULTIPLY", g.m("MULTIPLY", fine, big), 0.95 * swirl), base, lin(bright, 1.35))
    if swirl < 1:
        col = g.mix((1 - swirl) * 0.7, col, lin(mixc(dark, mid, 0.6)))
    sep = g("SeparateXYZ", Vector=tc)
    lift = g.m("SUBTRACT", 1.75, g.m("MULTIPLY", sep.outputs[2], 1.25 / h))
    lift = g.m("ADD", lift, g.m("MULTIPLY", sep.outputs[0], 0.20))
    face = g("LayerWeight", Blend=0.5).outputs["Facing"]
    shade = g.m("MULTIPLY", lift, g.ramp(face, [(0.10, 1.05), (0.42, 0.72), (0.66, 0.30), (0.9, 0.07)]))
    st = g.m("MULTIPLY", shade, power)
    em = g("Emission", Color=col, Strength=st)
    tint = g("BsdfTransparent", Color=lin(mixc("#FFFFFF", mid, 0.45)))
    ring = g.ramp(face, [(0.35, fill), (0.8, 1.0)])
    front = g.shade(ring, tint, em)
    back = g("Emission", Color=col, Strength=g.m("MULTIPLY", lift, 0.75 * power))
    m = done(g.shade(g("NewGeometry").outputs["Backfacing"], front, back))
    g2, d2 = mat("liqtop")
    c = top or bright
    m2 = d2(g2.shade(0.6, g2("BsdfTransparent", Color=lin(mixc("#FFFFFF", mid, 0.5))),
                     g2("Emission", Color=lin(mixc(mid, c, 0.55)), Strength=0.6 * power)))
    return m, m2


def pbr(color, color2=None, metal=0.0, rough=0.5, bump=0.3, scale=6.0, stretch=(1, 1, 1), emit=None, estr=0.0,
        vor=False, contrast=(0.35, 0.65), spec=0.5, rim=0.25):
    """Principled with two painted tones (noise or voronoi), bump and a light edge."""
    g, done = mat("pbr")
    tc = g("TexCoord").outputs["Object"]
    mp = g("Mapping", Vector=tc)
    mp.inputs["Scale"].default_value = stretch
    if vor:
        no = g("TexVoronoi", {"feature": "DISTANCE_TO_EDGE"}, Vector=mp, Scale=scale)
    else:
        no = g("TexNoise", Vector=mp, Scale=scale, Detail=5.0, Roughness=0.62, Distortion=0.4)
    c2 = color2 or mixc(color, "#000000", 0.6)
    col = g.ramp(no, [(contrast[0], c2), (contrast[1], color)])
    face = g("LayerWeight", Blend=0.5).outputs["Facing"]
    if rim:
        col = g.mix(g.m("MULTIPLY", g.ramp(face, [(0.5, 0.0), (0.9, 1.0)]), rim), col, lin(mixc(color, "#FFF2DC", 0.6)))
    bp = g("Bump", Strength=bump, Distance=0.06, Height=no.outputs[0])
    kw = dict(Base_Color=col, Metallic=metal, Roughness=rough, Normal=bp)
    p = g("BsdfPrincipled", **kw)
    if emit:
        g.set(p.inputs["Emission Color"], lin(emit))
        p.inputs["Emission Strength"].default_value = estr
    p.inputs["Specular IOR Level"].default_value = spec
    return done(p)


def glow(color, strength=1.0, core=None):
    """Bright emitter: hot core, coloured edge."""
    g, done = mat("glow")
    face = g("LayerWeight", Blend=0.4).outputs["Facing"]
    col = g.ramp(face, [(0.15, core or mixc(color, "#FFFFFF", 0.75)), (0.6, color)])
    return done(g("Emission", Color=col, Strength=strength))


def soft(color, dark=None, alpha=0.8, power=1.2, lit=True, strength=1.0, noise=0.6, scale=2.2):
    """Smoke / mist / ghost: fades at the edge; painted light from the upper left."""
    g, done = mat("soft")
    face = g("LayerWeight", Blend=0.5).outputs["Facing"]
    al = g.m("POWER", g.m("SUBTRACT", 1.0, face, clamp=True), power)
    no = g("TexNoise", Vector=g("TexCoord").outputs["Object"], Scale=scale, Detail=3.0, Distortion=1.0)
    al = g.m("MULTIPLY", al, g.ramp(no, [(0.3, 1 - noise), (0.6, 1.0)]))
    al = g.m("MULTIPLY", al, alpha * 1.4, clamp=True)
    col = lin(color)
    if lit:
        d = g("VectorMath", {"operation": "DOT_PRODUCT"}, i0=g("NewGeometry").outputs["Normal"], i1=(-0.55, -0.35, 0.75))
        col = g.ramp(g.m("ADD", g.m("MULTIPLY", d.outputs["Value"], 0.5), 0.5),
                     [(0.25, dark or mixc(color, "#000000", 0.7)), (0.85, color)])
    al = g.m("MULTIPLY", al, g.m("SUBTRACT", 1.0, g("NewGeometry").outputs["Backfacing"]))
    return done(g.shade(al, g("BsdfTransparent"), g("Emission", Color=col, Strength=strength)))


def flame(z0, z1, c0="#FFF3B0", c1="#FF9A1E", c2="#C22A08", alpha=0.95, strength=1.3):
    g, done = mat("flame")
    z = g("SeparateXYZ", Vector=g("TexCoord").outputs["Object"]).outputs[2]
    t = g("MapRange", Value=z, From_Min=z0, From_Max=z1)
    face = g("LayerWeight", Blend=0.5).outputs["Facing"]
    k = g.m("ADD", g.m("MULTIPLY", t.outputs[0], 0.6), g.m("MULTIPLY", face, 0.65))
    col = g.ramp(k, [(0.12, c0), (0.45, c1), (0.95, c2)])
    al = g.m("MULTIPLY", g.ramp(face, [(0.55, 1.0), (0.98, 0.0)]), alpha)
    return done(g.shade(al, g("BsdfTransparent"), g("Emission", Color=col, Strength=strength)))


# Common stuff ---------------------------------------------------------------------------------------

def m_cork():
    return pbr("#B07A48", "#4E2C14", rough=0.85, bump=0.9, scale=5.5, contrast=(0.36, 0.56))


def m_wax(c):
    return pbr(c, mixc(c, "#000000", 0.45), rough=0.28, bump=0.25, scale=3, spec=0.8, rim=0.35)


def m_iron():
    return pbr("#8C8078", "#2E2824", metal=0.85, rough=0.36, bump=0.45, scale=7)


def m_bronze():
    return pbr("#A87E50", "#3A2614", metal=0.85, rough=0.34, bump=0.4, scale=6)


def m_gold():
    return pbr("#F2BC4E", "#7A4310", metal=0.8, rough=0.26, bump=0.3, scale=5)


def m_silver():
    return pbr("#DCE4EC", "#5A636E", metal=0.8, rough=0.26, bump=0.3, scale=5)


def m_leather(c="#7A4826"):
    return pbr(c, mixc(c, "#000000", 0.7), rough=0.6, bump=0.6, scale=7)


def m_twine(c="#C39A5E"):
    return pbr(c, "#4E3418", rough=0.9, bump=0.8, scale=16, stretch=(1, 1, 3))


def m_leaf(c, c2=None):
    return pbr(c, c2 or mixc(c, "#0A1A08", 0.6), rough=0.5, bump=0.35, scale=4, emit=c, estr=0.03, rim=0.3)


def m_bone(c="#E8DCC0"):
    return pbr(c, "#8A7350", rough=0.45, bump=0.35, scale=4, stretch=(1, 1, 0.4), rim=0.3)


# ------------------------------------------------------------------------------------------------ geometry

def link(name, me, mats=(), smooth=True):
    o = D.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    for m in mats if isinstance(mats, (list, tuple)) else [mats]:
        me.materials.append(m)
    if smooth and isinstance(me, bpy.types.Mesh):
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return o


def catmull(pts, k=6):
    """Smooth profile through the points; a point given as (r, z, 1) stays a hard corner."""
    out = []
    n = len(pts)
    for i in range(n - 1):
        p1, p2 = pts[i], pts[i + 1]
        p0 = pts[i - 1] if i and len(p1) < 3 else p1
        p3 = pts[i + 2] if i + 2 < n and len(p2) < 3 else p2
        for j in range(k):
            t = j / k
            out.append(tuple(0.5 * (2 * p1[a] + (p2[a] - p0[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t * t
                                    + (3 * p1[a] - p0[a] - 3 * p2[a] + p3[a]) * t ** 3) for a in (0, 1)))
    out.append(tuple(pts[-1][:2]))
    return [(max(r, 0.0), z) for r, z in out]


def lathe(prof, mats, seg=72, sec=None, smooth=True, rot=0.0, cap=None, name="lathe"):
    """Surface of revolution. sec(theta, z) -> (kx, ky) shapes the cross-section. cap = material index of a top lid."""
    v, f = [], []
    for r, z in prof:
        for i in range(seg):
            a = 2 * math.pi * i / seg + rot
            kx, ky = sec(a, z) if sec else (1, 1)
            v.append((r * kx * math.cos(a), r * ky * math.sin(a), z))
    for j in range(len(prof) - 1):
        for i in range(seg):
            a, b = j * seg + i, j * seg + (i + 1) % seg
            f.append((a, b, b + seg, a + seg))
    me = D.meshes.new(name)
    nq = len(f)
    if cap is not None:
        f.append(tuple((len(prof) - 1) * seg + i for i in range(seg)))
    me.from_pydata(v, [], f)
    o = link(name, me, mats, smooth)
    if cap is not None:
        me.polygons[nq].material_index = cap
        me.polygons[nq].use_smooth = False
    return o


def at(o, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    s = scale if isinstance(scale, (tuple, list)) else (scale,) * 3
    o.matrix_world = (Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y")
                      @ Matrix.Rotation(rot[0], 4, "X") @ Matrix.Diagonal((*s, 1))) @ o.matrix_world
    return o


def aim(o, loc, d, roll=0.0, scale=1.0):
    """Local +Z of the object along d."""
    q = Vector(d).to_track_quat("Z", "Y").to_matrix().to_4x4()
    s = scale if isinstance(scale, (tuple, list)) else (scale,) * 3
    o.matrix_world = Matrix.Translation(loc) @ q @ Matrix.Rotation(roll, 4, "Z") @ Matrix.Diagonal((*s, 1)) @ o.matrix_world
    return o


def show(o, loc, d, roll=0.0, scale=1.0):
    """Like aim, for leaves and feathers: the painted side (-Y) turns to the viewer."""
    z = Vector(d).normalized()
    y = (Vector((0, 1, -0.25)) - z * z.dot(Vector((0, 1, -0.25)))).normalized()
    x = y.cross(z)
    M = Matrix((x, y, z)).transposed().to_4x4()
    o.matrix_world = Matrix.Translation(loc) @ M @ Matrix.Rotation(roll, 4, "Z") @ Matrix.Diagonal((scale,) * 3 + (1,)) @ o.matrix_world
    return o


def sup(p, ky=1.0, twist=0.0):
    """Superellipse cross-section: 2 round, 5 a rounded square."""
    def fn(a, z):
        b = a + twist
        k = (abs(math.cos(b)) ** p + abs(math.sin(b)) ** p) ** (-1 / p)
        return k, k * ky
    return fn


def lobes(n, d, ky=1.0, ph=0.0):
    def fn(a, z):
        k = 1 - d * (1 - abs(math.cos(n * (a + ph) / 2)) ** 0.7)
        return k, k * ky
    return fn


def flat(ky):
    return lambda a, z: (1, ky)


def ring(r, t, z, m, sec=None, sq=1.0, seg=72):
    prof = [(r + t * math.cos(a), z + t * sq * math.sin(a)) for a in np.linspace(-math.pi, math.pi, 13)]
    return lathe(prof, m, seg, sec)


def band(r0, r1, z0, z1, t, m, sec=None, seg=72):
    """Metal band around a wall going from radius r0 at z0 to r1 at z1."""
    p = [(r0 - .02, z0), (r0 + t, z0), (r0 + t * 1.3, z0 + (z1 - z0) * .12), (r1 + t * 1.3, z1 - (z1 - z0) * .12),
         (r1 + t, z1), (r1 - .02, z1)]
    return lathe(p, m, seg, sec, smooth=False if seg < 20 else True)


def tube(pts, r, m, res=3, smooth=True, cyclic=False):
    """Tapered tube; r = number or a list per point."""
    c = D.curves.new("t", "CURVE")
    c.dimensions = "3D"
    c.bevel_depth = 1.0
    c.bevel_resolution = res
    c.use_fill_caps = True
    s = c.splines.new("BEZIER" if smooth else "POLY")
    ps = s.bezier_points if smooth else s.points
    ps.add(len(pts) - 1)
    for i, p in enumerate(pts):
        rr = r[i] if isinstance(r, (list, tuple)) else r
        ps[i].radius = rr
        if smooth:
            ps[i].co = p
            ps[i].handle_left_type = ps[i].handle_right_type = "AUTO"
        else:
            ps[i].co = (*p, 1)
    s.use_cyclic_u = cyclic
    s.resolution_u = 8
    return link("tube", c, m, False)


def ball(loc, r, m, squash=(1, 1, 1), sub=3, bumpy=0.0, freq=2.0):
    import bmesh
    from mathutils import noise
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    if bumpy:
        off = Vector((R.random() * 50, R.random() * 50, 0))
        for v in bm.verts:
            v.co *= 1 + bumpy * noise.noise(v.co * freq + off) * 1.6
    me = D.meshes.new("ball")
    bm.to_mesh(me)
    bm.free()
    o = link("ball", me, m)
    return at(o, loc, scale=tuple(r * s for s in squash))


def rock(loc, r, m, squash=(1, 1, 1), rough=0.28):
    import bmesh
    from mathutils import noise
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    off = Vector((R.random() * 90, R.random() * 90, 0))
    for v in bm.verts:
        v.co *= 1 + rough * 2 * noise.noise(v.co * 1.3 + off)
    me = D.meshes.new("rock")
    bm.to_mesh(me)
    bm.free()
    return at(link("rock", me, m, False), loc, (R.random() * 6, R.random() * 6, 0), tuple(r * s for s in squash))


def crystal(loc, d, length, r, m, n=6, tip=0.35):
    prof = [(r * 0.75, 0), (r, length * 0.25), (r * 0.92, length * (1 - tip)), (0.001, length)]
    return aim(lathe(prof, m, n, smooth=False, rot=R.random()), loc, d)


def leaf(m, L=0.7, W=0.24, bend=0.3, fold=0.25, kind="leaf"):
    """Leaf blade along +Z, face to -Y, curling back. kind: leaf | oak | petal | feather."""
    nz, nx = 26 if kind in ("oak", "feather") else 14, 6
    v, f = [], []
    for j in range(nz + 1):
        t = j / nz
        if kind == "petal":
            w = math.sin(math.pi * min(t ** 0.75, 1)) ** 0.6 if 0 < t < 1 else 0.02
        elif kind == "oak":
            w = math.sin(math.pi * t ** 0.85) ** 0.7 * (0.72 + 0.38 * math.cos(t * math.pi * 7 + 0.5)) if 0 < t < 1 else 0.02
        elif kind == "feather":
            w = (min(1, t * 5) * (1 - max(0, t - 0.72) / 0.28 * 0.9) ** 0.7) * (0.9 + 0.12 * ((j % 5) / 5))
            w = max(w, 0.05)
        else:
            w = math.sin(math.pi * t ** 0.72) ** 0.9 if 0 < t < 1 else 0.02
        for i in range(nx + 1):
            s = i / nx * 2 - 1
            slope = 0.12 * abs(s) * L if kind == "feather" else 0
            v.append((s * w * W * 0.5 * (1 if kind != "feather" else (1.15 if s < 0 else 0.8)),
                      -abs(s) * w * W * fold + bend * L * t * t, t * L + slope * (1 - t * .3)))
    k = nx + 1
    for j in range(nz):
        for i in range(nx):
            a = j * k + i
            f.append((a, a + 1, a + k + 1, a + k))
    me = D.meshes.new("leaf")
    me.from_pydata(v, [], f)
    return link("leaf", me, m)


def emblem(polys, m, depth=0.06, bevel=0.02, loc=(0, 0, 0), scale=1.0, rot=(0, 0, 0)):
    """2D shape (outline first, then holes / other islands) extruded, standing up and facing -Y."""
    c = D.curves.new("e", "CURVE")
    c.dimensions = "2D"
    c.fill_mode = "BOTH"
    c.extrude = depth
    c.bevel_depth = bevel
    c.bevel_resolution = 2
    for p in polys:
        s = c.splines.new("POLY")
        s.points.add(len(p) - 1)
        for i, (x, y) in enumerate(p):
            s.points[i].co = (x, y, 0, 1)
        s.use_cyclic_u = True
    o = link("emblem", c, m, False)
    o.matrix_world = Matrix.Rotation(math.pi / 2, 4, "X")
    return at(o, loc, rot, scale)


def ell(cx, cy, rx, ry, rot=0.0, n=24, a0=0.0, a1=2 * math.pi):
    out = []
    full = abs(a1 - a0 - 2 * math.pi) < 1e-6
    for i in range(n):
        a = a0 + (a1 - a0) * i / (n if full else n - 1)
        x, y = rx * math.cos(a), ry * math.sin(a)
        out.append((cx + x * math.cos(rot) - y * math.sin(rot), cy + x * math.sin(rot) + y * math.cos(rot)))
    return out


def star(n, r0, r1, rot=math.pi / 2, cx=0, cy=0):
    return [(cx + (r0 if i % 2 == 0 else r1) * math.cos(rot + math.pi * i / n),
             cy + (r0 if i % 2 == 0 else r1) * math.sin(rot + math.pi * i / n)) for i in range(2 * n)]


# ------------------------------------------------------------------------------------------------ bottle parts

def inner(prof, level, wall=0.07):
    """Liquid profile: the bottle profile shrunk by the wall, cut at `level`."""
    out = []
    z0 = prof[0][1]
    for r, z in prof:
        z2 = max(z, z0 + wall * 1.3)
        if z2 >= level:
            if out:
                pr, pz = out[-1]
                t = (level - pz) / max(z2 - pz, 1e-6)
                out.append((pr + (max(r - wall, 0.02) - pr) * t, level))
            break
        out.append((max(r - wall, 0.001), z2))
    return out


def bottle(prof, g, liq=None, level=None, sec=None, seg=72, smooth=True, rot=0.0, wall=0.07, k=6):
    p = catmull(prof, k) if k else [q[:2] for q in prof]
    o = lathe(p, g, seg, sec, smooth, rot)
    q = None
    if liq:
        q = lathe(inner(p, level, wall), list(liq), seg, sec, smooth, rot, cap=1, name="liquid")
    return o, q, p


def rad(p, z):
    """Radius of a smooth profile at height z (outer wall)."""
    best = 0
    for (r0, z0), (r1, z1) in zip(p, p[1:]):
        if min(z0, z1) <= z <= max(z0, z1) and z1 != z0:
            best = max(best, r0 + (r1 - r0) * (z - z0) / (z1 - z0))
    return best


def cork(z, r=0.27, h=0.34, m=None, tilt=0.0):
    p = [(r * 0.86, z - h * 0.5), (r * 0.94, z), (r * 1.12, z + h * 0.55), (r * 1.08, z + h * 0.68), (r * 0.9, z + h * 0.74), (0, z + h * 0.75)]
    from mathutils import noise

    def sec(a, zz):
        k = 1 + 0.07 * noise.noise(Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, zz * 5)))
        return k, k
    o = lathe(p, m or m_cork(), 48, sec)
    return at(o, rot=(0, tilt, 0)) if tilt else o


def wax(z, r, h, c, drips=7, drop=0.45):
    """Wax cap over the cork with drips running down the neck."""
    m = m_wax(c)
    ln = [R.uniform(0.15, 1.0) for _ in range(drips)]

    def sec(a, zz):
        return 1, 1
    n = 72
    v, f = [], []
    rows = 9
    for j in range(rows):
        t = j / (rows - 1)
        for i in range(n):
            a = 2 * math.pi * i / n
            x = (a / (2 * math.pi) * drips) % 1
            w = max(0, 1 - abs(x - 0.5) * 2) ** 0.6
            low = drop * ln[int(a / (2 * math.pi) * drips) % drips] * (0.25 + 0.75 * w)
            zz = z + h - (h + low) * t
            rr = r * (1.0 + 0.10 * math.sin(math.pi * min(1, t * 1.05)) + 0.05 * w * t)
            v.append((rr * math.cos(a), rr * math.sin(a), zz))
    for j in range(rows - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            f.append((a, a + n, b + n, b))
    top = len(v)
    for i in range(n):
        a = 2 * math.pi * i / n
        v.append((r * 0.72 * math.cos(a), r * 0.72 * math.sin(a), z + h + r * 0.14))
    for i in range(n):
        f.append((i, (i + 1) % n, top + (i + 1) % n, top + i))
    f.append(tuple(top + i for i in range(n)))
    me = D.meshes.new("wax")
    me.from_pydata(v, [], f)
    return link("wax", me, m)


def twine(z, r, n=4, t=0.035, m=None, tail=True):
    m = m or m_twine()
    for i in range(n):
        o = ring(r + R.uniform(0, 0.012), t, 0, m, seg=48)
        at(o, (0, 0, z + i * t * 1.75), (R.uniform(-.06, .06), R.uniform(-.06, .06), 0))
    if tail:
        y = -r - t
        tube([(0.05, y, z + .04), (0.14, y - .05, z - .1), (0.12, y - .1, z - .32), (0.2, y - .14, z - .48)], t * 0.8, m)
        tube([(0.02, y, z + .04), (-0.06, y - .05, z - .1), (-0.02, y - .1, z - .26), (-0.08, y - .13, z - .4)], t * 0.8, m)


def label(p, z0, z1, m, a0=-2.2, a1=-0.95, off=0.02, ky=1.0):
    """Parchment glued on the wall (angles, -pi/2 is the front)."""
    n, rows = 22, 10
    v, f = [], []
    for j in range(rows + 1):
        z = z0 + (z1 - z0) * j / rows
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n + (0.02 * math.sin(j * 3.1) if i in (0, n) else 0)
            zz = z + (0.02 * math.sin(i * 2.3) if j in (0, rows) else 0)
            r = rad(p, zz) + off
            v.append((r * math.cos(a), r * math.sin(a) * ky, zz))
    k = n + 1
    for j in range(rows):
        for i in range(n):
            q = j * k + i
            f.append((q, q + 1, q + k + 1, q + k))
    me = D.meshes.new("label")
    me.from_pydata(v, [], f)
    return link("label", me, m)


def rib(p, a, z0, z1, m, t=0.045, off=0.015, sec=None, n=12):
    """Metal strip running up the wall at angle a."""
    pts = []
    for i in range(n + 1):
        z = z0 + (z1 - z0) * i / n
        r = rad(p, z) + off
        kx, ky = sec(a, z) if sec else (1, 1)
        pts.append((r * kx * math.cos(a), r * ky * math.sin(a), z))
    return tube(pts, t, m)


def sprig(loc, d, L, ml, n=9, W=0.17, flower=None, fsize=0.07, stem=None, kind="leaf", droop=0.5):
    """Herb twig: a stem with paired leaves, flowers at the end."""
    d = Vector(d).normalized()
    side = d.cross(Vector((0, 1, 0.01))).normalized()
    pts = []
    for i in range(6):
        t = i / 5
        pts.append(Vector(loc) + d * L * t + Vector((0, 0, -droop * L * t * t)))
    tube(pts, [0.025, 0.024, 0.022, 0.02, 0.016, 0.01], stem or ml)
    for i in range(n):
        t = 0.18 + 0.82 * i / (n - 1)
        q = min(4, int(t * 5))
        p = pts[q].lerp(pts[q + 1], t * 5 - q)
        dd = (pts[q + 1] - pts[q]).normalized()
        s = 1 if i % 2 else -1
        dv = dd * (0.75 if i < n - 1 else 3) + side * s + Vector((0, -0.35 + R.uniform(-.25, .25), 0.1))
        aim(leaf(ml, L * R.uniform(0.34, 0.46) * (1.1 - 0.4 * t), W * (1.15 - 0.4 * t), 0.15, kind=kind), p, dv, R.uniform(-.5, .5))
    if flower:
        for i in range(5):
            p = pts[-1] + Vector((R.uniform(-1, 1), R.uniform(-1, .2), R.uniform(-.6, 1))) * fsize * 1.5
            bloom(p, (R.uniform(-.5, .5), -1, R.uniform(0, .8)), fsize * R.uniform(.9, 1.3), flower)
    return pts


def bloom(loc, d, r, m, core=None, n=5, w=0.95):
    core = core or glow("#FFE28A", 0.9)
    base = Vector(d).to_track_quat("Z", "Y").to_matrix().to_4x4()
    for i in range(n):
        a = 2 * math.pi * i / n
        o = leaf(m, r, r * w, 0.18, 0.1, "petal")
        o.matrix_world = (Matrix.Translation(loc) @ base @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(-1.15, 4, "X"))
    ball(Vector(loc) + Vector(d).normalized() * r * 0.08, r * 0.24, core, sub=2)


def smoke(path, r, m, n=9, jit=0.25):
    """Puffs along a path; r = (first radius, last radius)."""
    P = [Vector(p) for p in path]
    for i in range(n):
        t = i / max(1, n - 1) * (len(P) - 1)
        q = min(len(P) - 2, int(t))
        c = P[q].lerp(P[q + 1], t - q)
        rr = r[0] + (r[1] - r[0]) * i / max(1, n - 1)
        c = c + Vector((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-1, 1))) * rr * jit
        ball(c, rr * R.uniform(.8, 1.3), m, bumpy=0.12, freq=1.3)


def fume(path, r, light, dark, y=0.0, seed=1, dens=1.25, wisp=1.0, px=120):
    """Painted smoke: a billowing, side lit sheet along a path of (x, z), radius r[i] at each point. Faces the viewer."""
    rng = np.random.default_rng(seed)
    P = np.array(path, float)
    rr = np.array(r, float)
    m = rr.max() * 1.9
    x0, z0 = P.min(0) - m
    x1, z1 = P.max(0) + m
    W, H = int((x1 - x0) * px), int((z1 - z0) * px)

    def fbm(cell, octs=4):
        o, amp, tot = np.zeros((H, W)), 1.0, 0
        for _ in range(octs):
            gw, gh = max(2, int((x1 - x0) / cell) + 3), max(2, int((z1 - z0) / cell) + 3)
            g = Image.fromarray(rng.random((gh, gw)).astype(np.float32), "F").resize((W, H), Image.BICUBIC)
            o += amp * np.asarray(g)
            tot += amp
            amp *= 0.55
            cell /= 2.1
        return o / tot
    X, Z = np.meshgrid(np.linspace(x0, x1, W), np.linspace(z0, z1, H))
    X = X + (fbm(0.45) - .5) * 0.75 * wisp * rr.mean() * 2
    Z = Z + (fbm(0.45) - .5) * 0.75 * wisp * rr.mean() * 2
    f = np.full((H, W), -9.0)
    for i in range(len(P) - 1):
        d = P[i + 1] - P[i]
        t = np.clip(((X - P[i, 0]) * d[0] + (Z - P[i, 1]) * d[1]) / (d @ d), 0, 1)
        dist = np.hypot(X - P[i, 0] - t * d[0], Z - P[i, 1] - t * d[1])
        f = np.maximum(f, 1 - dist / (rr[i] * (1 - t) + rr[i + 1] * t))
    n = fbm(0.28, 5)
    h = f + 0.14 + (n - .5) * 1.0
    a = np.clip(h * 2.2, 0, 1) ** 1.3 * np.clip(dens * (0.55 + n * .8), 0, 1)
    b = np.asarray(Image.fromarray(np.clip(h, -.2, 1.2).astype(np.float32), "F").resize((W // 7, H // 7), Image.BOX)
                   .resize((W, H), Image.BICUBIC))
    gz, gx = np.gradient(b)
    lit = np.clip(0.46 + (gx * 0.7 - gz * 0.75) * px * 0.075 + (n - .5) * 0.9, 0, 1)
    lit = lit ** 1.5
    c = np.array(lin(dark)[:3]) * (1 - lit[..., None]) + np.array(lin(light)[:3]) * lit[..., None]
    img = D.images.new("fume", W, H, alpha=True, float_buffer=True)
    img.colorspace_settings.name = "Non-Color"
    img.alpha_mode = "CHANNEL_PACKED"
    img.pixels.foreach_set(np.dstack([c, a]).astype(np.float32).ravel())
    img.update()
    g, done = mat("fume")
    t = g("TexImage", {"image": img}, Vector=g("TexCoord").outputs["UV"])
    ma = done(g.shade(t.outputs["Alpha"], g("BsdfTransparent"), g("Emission", Color=t.outputs["Color"])))
    ys, xs = np.nonzero(a > .04)       # tight quad: the framing looks at vertices
    u0, u1, v0, v1 = xs.min() / W, (xs.max() + 1) / W, ys.min() / H, (ys.max() + 1) / H
    q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    me = D.meshes.new("fume")
    me.from_pydata([(x0 + u * (x1 - x0), y, z0 + v * (z1 - z0)) for u, v in q], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c_ in enumerate(q):
        uv.data[i].uv = c_
    return link("fume", me, ma)


def fire(loc, h, r, m=None, lean=0.0, tw=1.0):
    """One tongue of flame, its base at loc."""
    n = 16
    pts, rs = [], []
    for i in range(n):
        t = i / (n - 1)
        pts.append((lean * t * t + 0.10 * h * math.sin(t * 5 * tw) * t, 0, t * h))
        rs.append(r * max(0.02, (math.sin(math.pi * min(1, t * 0.72 + 0.28)) ** 1.1) * (1 - t) ** 0.35))
    o = tube(pts, rs, m or flame(0, h), res=6)
    return at(o, loc)


# ------------------------------------------------------------------------------------------------ render + finish

def render(path, tilt=17.0, turn=0.0, roll=0.0):
    sc = bpy.context.scene
    bpy.context.view_layer.update()
    piv = Vector((0, 0, 1.2))
    e = Matrix.Rotation(math.radians(turn), 3, "Z") @ Matrix.Rotation(math.radians(-tilt), 3, "X")
    fwd, up = e @ Vector((0, 1, 0)), e @ Vector((0, 0, 1))
    right = fwd.cross(up)
    dg = bpy.context.evaluated_depsgraph_get()
    lo, hi = [1e9, 1e9], [-1e9, -1e9]
    for o in sc.objects:
        if o.type not in ("MESH", "CURVE"):
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        if not me or not len(me.vertices):
            continue
        a = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", a)
        a = a.reshape(-1, 3)
        M = np.array(ev.matrix_world)
        w = a @ M[:3, :3].T + M[:3, 3]
        for i, ax in enumerate((right, up)):
            q = w @ np.array(ax)
            lo[i], hi[i] = min(lo[i], q.min()), max(hi[i], q.max())
        ev.to_mesh_clear()
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    cam = D.cameras.new("c")
    cam.type = "ORTHO"
    cam.ortho_scale = max(hi[0] - lo[0], hi[1] - lo[1]) * 1.08
    co = D.objects.new("c", cam)
    pos = right * cx + up * cy - fwd * 14 + fwd * piv.dot(fwd)
    co.matrix_world = Matrix((( *(right.x, up.x, -fwd.x), pos.x), (right.y, up.y, -fwd.y, pos.y), (right.z, up.z, -fwd.z, pos.z),
                              (0, 0, 0, 1)))
    sc.collection.objects.link(co)
    sc.camera = co
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def kuwahara(a, r=2):
    """Four quadrant Kuwahara filter: flat brush dabs with crisp edges (a: H W 3, 0..1)."""
    p = np.pad(a, ((r, r), (r, r), (0, 0)), "edge")
    H, W = a.shape[:2]
    best, bv = None, None
    n = (r + 1) ** 2
    for oy in (0, r):
        for ox in (0, r):
            s = np.zeros_like(a)
            s2 = np.zeros_like(a)
            for y in range(r + 1):
                for x in range(r + 1):
                    q = p[oy + y:oy + y + H, ox + x:ox + x + W]
                    s += q
                    s2 += q * q
            m = s / n
            var = (s2 / n - m * m).sum(2)
            if best is None:
                best, bv = m, var
            else:
                k = var < bv
                best = np.where(k[..., None], m, best)
                bv = np.where(k, var, bv)
    return best


def finish(raw, out, fill=0.88, bright=1.0, sat=1.08):
    im = Image.open(raw).convert("RGBA")
    a = np.asarray(im, np.float32) / 255
    rgb, al = a[..., :3], a[..., 3]
    # no thin ghosts: soft pixels under 6% go, glass keeps some body
    al = np.clip((al - 0.05) / 0.95, 0, 1)
    k = kuwahara(rgb, 2)
    rgb = rgb * 0.45 + k * 0.55
    x = np.clip(rgb * bright, 0, 1)
    x = x * 0.97 + 0.62 * (x * x * (3 - 2 * x) - x)
    im = Image.fromarray((np.dstack([np.clip(x, 0, 1), al]) * 255 + 0.5).astype(np.uint8), "RGBA")
    c = ImageEnhance.Color(im.convert("RGB")).enhance(sat).filter(ImageFilter.UnsharpMask(2.2, 90, 2))
    im = Image.merge("RGBA", (*c.split(), im.getchannel("A")))
    box = im.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox()
    im = im.crop(box)
    s = (RES * fill - 10) / max(im.size)
    im = im.convert("RGBa").resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS).convert("RGBA")
    cv = Image.new("RGBA", (RES, RES), (0, 0, 0, 0))
    cv.paste(im, ((RES - im.width) // 2, (RES - im.height) // 2))
    A = cv.getchannel("A").point(lambda v: min(255, int(v * 1.35)))
    hard = A.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(0.8))
    halo = A.filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * 0.45))
    edge = ImageChops.lighter(hard.point(lambda v: int(v * 0.95)), halo)
    base = Image.merge("RGBA", (*(Image.new("L", cv.size, v) for v in (12, 8, 7)), edge))
    base.alpha_composite(cv)
    base.save(out)
