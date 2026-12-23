"""The Star Sphere (postac.swiatlo_sfera, worn light light_sfera): three brass rings and a seed of light, GLB and measures.

    bpy-python -I build.py --ver v1a --out DIR

Pieces (each a model of its own in the game, dane.py has their motion), all with the origin in the middle of the sphere:
  light_sfera_1..3    a ring: SurfaceAppearance (colour, normal, metalness, roughness), one atlas for all
  light_sfera_1..3_zar  the seed's light on the ring's inner side (Neon), always seen past the near half of the ring
  light_sfera_4_glow, _cien_glow, _jadro  the light and the deep sides of the seed's rays, its grain (Neon; "glow" = flares)
Markers light_sfera__ref / __up / __fwd (Util/MarkerFrame); the import splits the GLB in four models (WPISY.md).
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dane  # noqa: E402
import farba  # noqa: E402

LIMIT, N = 1400, farba.N
# the broken band (ring 2): where the crack is, how wide it stands open, how far one of its ends has sprung out
CRACK, OPEN, SPRUNG = math.radians(farba.CRACK_AT / N * 180), .024, .010
WIRE, COILS = .0105, (-.111, -.083, -.050, .051, .077)  # half the wire's thickness; the coils along the band from the crack
LEAN = (.013, .017, .020, .019, .012)  # how far askew each coil runs across the band
WOUND = {}  # measured: how near the wire lies, how far out it reaches
opt = dict(zip(sys.argv[1::2], sys.argv[2::2]))
VER = opt["--ver"]


class Mesh:
    def __init__(self):
        self.v, self.f, self.uv, self.s = [], [], [], []

    def quad_strip(self, a, b, uva, uvb, smooth=True):
        """Two rows of points of equal length joined by quads (each strip has points of its own: hard edges between)."""
        n, k = len(self.v), len(a)
        self.v += [*a, *b]
        for i in range(k - 1):
            self.f.append((n + i, n + i + 1, n + k + i + 1, n + k + i))
            self.uv.append((uva[i], uva[i + 1], uvb[i + 1], uvb[i]))
            self.s.append(smooth)

    def piece(self, verts, faces, patch, smooth=False, centre=None):
        """A small convex thing coloured by one patch of the atlas, its faces turned out from `centre`."""
        n = len(self.v)
        verts = [np.array(p, float) for p in verts]
        c = np.mean(verts, 0) if centre is None else np.array(centre)
        self.v += verts
        x, y, w, h = farba.SMALL[patch]
        for i, f in enumerate(faces):
            p = [verts[j] for j in f]
            if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), np.mean(p, 0) - c) < 0:
                f = f[::-1]
            self.f.append(tuple(n + j for j in f))
            q = [(0, 0), (1, 0), (1, 1), (0, 1)][:len(f)] if len(f) < 5 else \
                [(.5 + .5 * math.cos(a), .5 + .5 * math.sin(a)) for a in np.linspace(0, math.tau, len(f), endpoint=False)]
            self.uv.append([((x + 8 + u * (w - 16)) / N, 1 - (y + 8 + v * (h - 16)) / N) for u, v in q])
            self.s.append(smooth)


def ring(k, spec, i, normal):
    """The band, its rivets, pivots and the wire that holds the broken one. Returns the inlay of light."""
    r, t, w, seg = spec["r"], spec["t"], spec["w"], spec["seg"]
    ang = [math.tau * j / seg for j in range(seg + 1)]
    ri, ro = r - t / 2, r + t / 2
    if spec.get("wire"):  # the band starts and ends at the crack
        ang = [CRACK + math.tau * j / seg for j in range(seg + 1)]
        ang[0], ang[-1] = ang[0] + OPEN / 2 / r, ang[-1] - OPEN / 2 / r
    slant = lambda a, z: .010 / r * z / (w / 2) if spec.get("wire") and a in (ang[0], ang[-1]) else 0

    def lift(a):
        u = ((a - CRACK) % math.tau) / math.radians(45)
        return SPRUNG * (1 - u) ** 2 if spec.get("wire") and u < 1 else 0

    def at(rad, a, z):
        b = a + slant(a, z)
        return np.array(((rad + lift(a)) * math.cos(b), (rad + lift(a)) * math.sin(b), z))

    row = lambda rad, z: [at(rad, a, z) for a in ang]

    def face(rad, a):
        """The distance of the band's own flat side from the middle at the angle `a`."""
        a = min(max(CRACK + (a - CRACK) % math.tau, ang[0]), ang[-1])
        j = min(max(int(np.searchsorted(ang, a)) - 1, 0), seg - 1)
        p, q = at(rad, ang[j], 0)[:2], at(rad, ang[j + 1], 0)[:2]
        d, e = np.array((math.cos(a), math.sin(a))), q - p
        return (p[0] * e[1] - p[1] * e[0]) / (d[0] * e[1] - d[1] * e[0])

    def uv(face, low):
        top, h = farba.STRIPS[i, face]
        return [(a / math.pi, 1 - (top + (h if low else 0)) / N) for a in ang]

    k.quad_strip(row(ro, -w / 2), row(ro, w / 2), uv("out", True), uv("out", False))
    k.quad_strip(row(ri, w / 2), row(ri, -w / 2), uv("in", True), uv("in", False))
    k.quad_strip(row(ro, w / 2), row(ri, w / 2), uv("side", True), uv("side", False))
    k.quad_strip(row(ri, -w / 2), row(ro, -w / 2), uv("side", False), uv("side", True))
    zar = Mesh()
    e, z = ri - 0.004, spec.get("zar", 0.36) * w / 2
    zar.quad_strip(row(e, z), row(e, -z), uv("in", True), uv("in", False))
    if spec.get("wire"):  # both ends of the crack: a tooth on each and the raw metal inside
        for a, sign in ((ang[0], -1), (ang[-1], 1)):
            z = sign * w * .16
            edge = [[at(rad, a, -w / 2), at(rad, a + sign * .014 / r, z), at(rad, a, w / 2)] for rad in (ri, ro)]
            way = np.array((-math.sin(a), math.cos(a), 0)) * sign
            for rad, e, f in ((ri, edge[0], "in"), (ro, edge[1], "out")):
                out = np.array((math.cos(a), math.sin(a), 0)) * (1 if f == "out" else -1)
                tri = e if np.dot(np.cross(e[1] - e[0], e[2] - e[0]), out) > 0 else e[::-1]
                top, h = farba.STRIPS[i, f]
                k.f.append(tuple(range(len(k.v), len(k.v) + 3)))
                k.v += tri
                k.uv.append([((math.atan2(p[1], p[0]) % math.tau) / math.pi, 1 - (top + h * (.5 - p[2] / w)) / N) for p in tri])
                k.s.append(False)
            for j in (0, 1):
                q = [edge[0][j], edge[0][j + 1], edge[1][j + 1], edge[1][j]]
                k.piece(q, [(0, 1, 2, 3)], "raw", centre=np.mean(q, 0) - way)
    flat = spec["t"] > spec["w"] * 1.4
    star = lambda j: math.tau * (j + (.0, .22, -.12, .3, .05, -.2)[j % 6]) / spec["stars"]
    if spec.get("orbit"):  # a thin line of light let into both faces of the dial: the circle that shows at night,
        # broken at every star: a constellation
        q = spec["orbit"] / 2
        for sign in (1, -1):
            e = sign * (w / 2 + .002)
            cuts = [-1e-9] + sorted(star(j) % math.tau for j in range(spec["stars"]))[1:] + [math.tau]
            for a0, a1 in zip(cuts, cuts[1:]):
                n = max(2, round((a1 - a0) / math.tau * seg))
                arc = [a0 + .075 + (a1 - a0 - .15) * p / (n - 1) for p in range(n)]
                line = lambda rad: [np.array((rad * math.cos(a), rad * math.sin(a), e)) for a in arc]
                zar.quad_strip(line(r + q * sign), line(r - q * sign), [(0, 0)] * n, [(0, 0)] * n, False)
    for j in range(spec.get("stars", 0)):  # stars let into both faces of the dial, unevenly, as a constellation
        a = star(j)
        d, s = r + (-.008, .012, .0, -.014)[j % 4], (.034, .02, .027)[j % 3]
        o, y = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0))
        for sign in (1, -1):
            c = o * d + np.array((0, 0, sign * (w / 2 + .004)))
            n = len(zar.v)
            zar.v += [c + o * s * 1.25, c + y * s * .8 * sign, c - o * s * 1.25, c - y * s * .8 * sign]
            zar.f.append((n, n + 1, n + 2, n + 3))
            zar.uv.append([(0, 0)] * 4)
            zar.s.append(False)
    for j in range(spec["rivets"]):
        a = math.tau * (j + .5) / spec["rivets"]
        o, y = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0))
        s = 0.026 if VER < "v2" else 0.017
        for sign in ((1, -1) if flat else (1,)):
            c, up, x = (o * (r + t * .1), np.array((0, 0, sign * 1.0)), o) if flat else (o * ro, o, np.array((0, 0, 1.0)))
            c = c + up * (w / 2 if flat else -.004)
            base = [c + (x * p + y * q) * s for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            k.piece([*base, c + up * s * (.9 if VER < "v2" else .7)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], "metal", True)
    for a in (0, math.pi):  # the pivots, on the ring's own turning axis
        o, y, z = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0)), np.array((0, 0, 1.0))
        q = min(w * .62, .07) if not flat else .055
        if spec.get("tips"):  # little spearheads on the dial's rim
            base = [o * (ro - .01) + (y * p + z * v) * .045 for p, v in ((1, 0), (0, .55), (-1, 0), (0, -.55))]
            k.piece([*base, o * (ro + .03)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], "metal")
            continue
        if spec.get("small", True) and "v2" <= VER:
            q = w * .32
        rows = [[o * d + (y * math.cos(b) + z * math.sin(b)) * q * s for b in np.linspace(0, math.tau, 6, endpoint=False)]
                for d, s in ((ro - .012, 1), (ro + .028, .8))]
        k.piece([*rows[0], *rows[1]], [(j, (j + 1) % 6, 6 + (j + 1) % 6, 6 + j) for j in range(6)] + [tuple(range(6, 12))], "metal")
    if spec.get("arrow"):  # a dart on the outer end of the axis, a bead on the inner
        x, y, z = np.eye(3)
        out = 1 if (dane.rot("y", spec["yaw"]) @ dane.rot("z", spec["sway"]) @ dane.frame(spec, normal) @ x)[0] > 0 else -1
        b, h, s = ro + .02, ro + .30, .075
        k.piece([x * out * b + y * .02, x * out * b - y * .02, x * out * (b + .12) + y * .02, x * out * (b + .12) - y * .02,
                 x * out * b + z * .02, x * out * (b + .12) + z * .02], [(0, 1, 3, 2), (1, 4, 5, 3), (4, 0, 2, 5)], "metal")
        tip = [x * out * (b + .1) + (y * p + z * q) * s for p, q in ((1, 0), (0, 1), (-1, 0), (0, -1))]
        k.piece([*tip, x * out * h], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 1, 2, 3)], "metal")
    if spec.get("wire"):
        wire(k, spec, face)
    m = dane.frame(spec, normal)
    for q in (k, zar):
        q.v = [m @ p for p in q.v]
    return zar


def wire(k, spec, face):
    """Steel wire wound round the broken band: tight coils on both sides of the crack, one long step over it, a little askew,
    its last end sprung loose. `face(rad, a)` = how far from the middle the band's surface really is (it has flat sides)."""
    r, w = spec["r"], spec["w"]
    ri, ro = r - spec["t"] / 2, r + spec["t"] / 2
    pts = []  # (distance from the band's middle radius out, across the band, along it, way out of the band, its size)
    g = .003
    for i, c in enumerate(COILS):
        lean = LEAN[i]
        low, high = c - lean, c + lean
        pts += [(ro - .004, -w / 2 - g, low, (.4, -.9), 1), (ro + g, -w / 2 + .004, low, (.9, -.4), 1)]
        if i < len(COILS) - 1:
            nxt = COILS[i + 1] - LEAN[i + 1]
            step = nxt - high
            pts += [(ro + g, w / 2 - .004, high, (.9, .4), 1), (ro - .004, w / 2 + g, high, (.4, .9), 1),
                    (ri - g, w / 2 + g, high + step * .25, (-.7, .7), 1.3), (ri - g, -w / 2 - g, high + step * .75, (-.7, -.7), 1.3)]
        else:  # the loose end
            pts += [(ro + g, w * .12, c + .004, (1, 0), 1), (ro + .016, w * .30, c + .018, (1, 0), .95),
                    (ro + .034, w * .36, c + .040, (.8, -.3), .85), (ro + .040, w * .26, c + .062, (.6, -.6), .6)]
    z, n = np.array((0, 0, 1.0)), len(k.v)
    x, y, pw, ph = farba.SMALL["wire"]
    for q, (rad, across, along, out, size) in enumerate(pts):
        a = CRACK + along / r
        o, t = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0))
        near = ro if rad > r else ri
        p, up = o * (face(near, a) + rad - near) + z * across, o * out[0] + z * out[1]
        k.v += [p - t * WIRE * size, p + up * WIRE * 1.15 * size, p + t * WIRE * size]
    band = BVHTree.FromPolygons([tuple(p) for p in k.v[:n]], k.f)
    gaps = [band.find_nearest(tuple(k.v[n + 3 * q + c]))[3] for q in range(len(pts) - 3) for c in (0, 2)]
    WOUND.update(zwoje=len(COILS), skok=[round(b - a, 3) for a, b in zip(COILS, COILS[1:])], skos=LEAN, pekniecie=OPEN,
                 odstep_drutu_max=round(max(gaps), 4), promien_z_koncem=round(max(float(np.hypot(*p[:2])) for p in k.v), 3),
                 wewnatrz_tarczy=round(dane.VERSIONS[VER]["rings"][0]["r"] - dane.VERSIONS[VER]["rings"][0]["t"] / 2, 3))

    def add(f, vs, away):
        p = [k.v[j] for j in f]
        if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), away) < 0:
            f, vs = f[::-1], vs[::-1]
        k.f.append(tuple(f))
        k.uv.append([((x + 8 + u * (pw - 16)) / N, 1 - (y + 8 + v * (ph - 16)) / N) for u, v in vs])
        k.s.append(True)

    for q in range(len(pts) - 1):
        i, j, u = n + 3 * q, n + 3 * q + 3, q % 2
        mid = (k.v[i] + k.v[i + 2] + k.v[j] + k.v[j + 2]) / 4
        for c in (0, 1):
            f = [i + c, j + c, j + c + 1, i + c + 1]
            add(f, [(u, c / 2), (1 - u, c / 2), (1 - u, c / 2 + .5), (u, c / 2 + .5)], np.mean([k.v[h] for h in f], 0) - mid)
        if q >= len(pts) - 4:  # its underside, where it leaves the band
            add([i, j, j + 2, i + 2], [(u, 0), (1 - u, 0), (1 - u, 1), (u, 1)], mid - (k.v[i + 1] + k.v[j + 1]) / 2)
    for end, side in ((n, 1), (n + 3 * len(pts) - 3, -1)):
        add([end, end + 1, end + 2], [(0, 0), (.5, .5), (1, 0)], side * (k.v[end + 1] - k.v[end + 1 + 3 * side]))


def seed(spec, n):
    """A round grain with a compass rose of rays: each ray has a light and a deep side, so it reads on a pale ground and on a
    dark one. The grain does not flare (no "glow" in its name): at the beat the rays grow out of it."""
    light, deep, core = Mesh(), Mesh(), Mesh()
    r = spec["r"]
    g = (1 + 5 ** .5) / 2
    v = [np.array(p) / math.hypot(1, g) for p in (
        (-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1),
        (-g, 0, -1), (-g, 0, 1))]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    half, fine = {}, []

    def middle(a, b):
        key = min(a, b), max(a, b)
        if key not in half:
            half[key] = len(v)
            v.append((v[a] + v[b]) / np.linalg.norm(v[a] + v[b]))
        return half[key]

    for a, b, c in f:
        d, e, h = middle(a, b), middle(b, c), middle(c, a)
        fine += [(a, d, h), (b, e, d), (c, h, e), (d, e, h)]
    core.piece([p * r for p in v], fine, "metal", True, (0, 0, 0))
    x = np.cross((0, 1.0, 0), n)
    x /= np.linalg.norm(x)
    y = np.cross(n, x)
    for i in range(8):  # in the plane the rings meet in
        a = math.tau * i / 8 + math.pi / 2
        tip, wide = (spec["short"], .021) if i % 2 else (spec["spike"], .034)
        o, s = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
        base = [o * r * .55 + s * p * wide + n * q * .016 for p, q in ((1, 0), (0, 1), (-1, 0), (0, -1))]
        c = np.mean([*base, o * tip], 0)
        light.piece([*base, o * tip], [(0, 1, 4), (2, 3, 4)], "metal", centre=c)
        deep.piece([*base, o * tip], [(1, 2, 4), (3, 0, 4)], "metal", centre=c)
    return light, deep, core


def make(name, k, mat):
    # game -> Blender, Z up and the front to -Y (the glTF exporter turns it back to Y up)
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-p[0], p[2], p[1]) for p in k.v], [], k.f)
    lay = me.uv_layers.new(name="UVMap")
    for p, uv, s in zip(me.polygons, k.uv, k.s):
        p.use_smooth = s
        for li, q in zip(p.loop_indices, uv):
            lay.data[li].uv = q
    if mat:
        me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def neon(name, color):
    m = bpy.data.materials.new(name)
    m.use_nodes, m.use_backface_culling = True, True
    b = m.node_tree.nodes["Principled BSDF"]
    c = (*[v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in farba.rgb(color)], 1)
    b.inputs["Base Color"].default_value = b.inputs["Emission Color"].default_value = c
    b.inputs["Emission Strength"].default_value = 1
    return m


def brass(out, ver):
    m = bpy.data.materials.new("Sfera_Mosiadz")
    m.use_nodes, m.use_backface_culling = True, True
    nt = m.node_tree
    b, tex = nt.nodes["Principled BSDF"], {}
    for n in ("atlas", "normal", "mr"):
        tex[n] = nt.nodes.new("ShaderNodeTexImage")
        tex[n].image = bpy.data.images.load(os.path.join(out, f"{ver}_{n}.png"))
        if n != "atlas":
            tex[n].image.colorspace_settings.name = "Non-Color"
    sp, nm = nt.nodes.new("ShaderNodeSeparateColor"), nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tex["atlas"].outputs[0], b.inputs["Base Color"])
    nt.links.new(tex["mr"].outputs[0], sp.inputs[0])
    nt.links.new(sp.outputs[1], b.inputs["Roughness"])
    nt.links.new(sp.outputs[2], b.inputs["Metallic"])
    nt.links.new(tex["normal"].outputs[0], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], b.inputs["Normal"])
    return m


def main():
    ver, out = VER, opt["--out"]
    spec = dane.VERSIONS[ver]
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for n, im in farba.paint([r["tone"] for r in spec["rings"]]).items():
        im.save(os.path.join(out, f"{ver}_{n}.png"))
    normal = dane.plane(spec)
    metal, obs = brass(out, ver), []
    zar_mat = neon("Sfera_Zar", spec.get("zar", "#E09A48"))
    for i, r in enumerate(spec["rings"]):
        k = Mesh()
        inlay = ring(k, r, i, normal)
        obs += [make(f"light_sfera_{i + 1}", k, metal), make(f"light_sfera_{i + 1}_zar", inlay, zar_mat)]
    for name, k, color in zip(("glow", "cien_glow", "jadro"), seed(spec["seed"], normal), (dane.SEED, dane.DEEP, dane.CORE)):
        obs.append(make("light_sfera_4_" + name, k, neon("Sfera_" + name.split("_")[0].capitalize(), color)))
    for suffix, at in (("__ref", (0, 0, 0)), ("__up", (0, 0, 2)), ("__fwd", (0, -2, 0))):
        me = bpy.data.meshes.new("light_sfera" + suffix)
        me.from_pydata([(x * .5, y * .5, z * .5) for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)], [],
                       [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)])
        ob = bpy.data.objects.new("light_sfera" + suffix, me)
        ob.location = at
        bpy.context.scene.collection.objects.link(ob)
    glb = os.path.join(out, f"{ver}_light_sfera.glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_yup=True)
    os.remove(os.path.join(out, f"{ver}_mr.png"))
    count = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs}
    reach = max(np.linalg.norm(v.co) for o in obs for v in o.data.vertices)
    rep = {"wersja": ver, "wariant": spec["name"], "trojkaty": count, "trojkaty_razem": sum(count.values()), "limit_trojkaty": LIMIT,
           "srednica": round(2 * max(r["r"] + r["t"] / 2 for r in spec["rings"]), 3), "promien_zasiegu": round(float(reach), 3),
           "pierscienie_grubosc_szerokosc": [[r["t"], r["w"]] for r in spec["rings"]], "atlas": N, "drut": WOUND,
           "glb_kB": round(os.path.getsize(glb) / 1024), "miejsce": dane.AT,
           "ruch": [dane.motion(r) for r in spec["rings"]] + [dane.motion()]}
    json.dump(rep, open(os.path.join(out, f"{ver}_pomiary.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps({k: rep[k] for k in list(rep)[:9]}, ensure_ascii=False))


main()
