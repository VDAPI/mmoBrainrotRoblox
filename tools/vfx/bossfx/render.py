"""Sheets of the bosses' effects: dump.luau's scenes drawn in Blender (Cycles, CPU) with the effect textures of art/vfx,
one JPG of six frames per effect. Everything of the effect (parts, particles, tails, ground images, the telegraph,
lights) stands where the game's own modules put it; the hall, the fighters and the light of the scene are stand-ins, the
engine's bloom is left out and a boss without its texture in the mesh dump is one flat colour.

  python3 -I tools/vfx/bossfx/render.py --fx fx.json --films bosses.json --meshes DIR --out DIR [--only a,b]
      [--width 640] [--samples 24] [--frames 0,3]
films: tools/anim/bossfilm/dump.luau (branch zespol/bossy/film-v1): the bosses' poses. Roblox (x, y, z) -> (x, -z, y).
"""
import argparse, json, math, os, sys
import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
FILES = {"iceShard": "ice_shard", "magicCircle": "magic_circle", "hitStar": "hit_star", "dustRing": "dust_ring"}
GRID = {"smoke", "fire", "debris"}
BODY = {"morvane": "#6A5A86", "azgor": "#6E4030", "vaelgrath": "#A9CBE0", "hrimvald": "#7F97AE", "grimrok": "#6F8246"}
FLOOR = {  # two stone tones, wall, ambient, key light
    "crypt": ("#4B4858", "#34323F", "#3A3748", 0.8, 2.2),
    "forge": ("#4A403C", "#2F2927", "#40322C", 0.8, 2.2),
    "ice": ("#8FA9BC", "#6F8AA0", "#4A6480", 0.75, 2.0),
    "snow": ("#B9C6D4", "#9FB0C2", "#5B718C", 0.8, 2.0),
    "pit": ("#6B5842", "#4F4030", "#4A3C2E", 0.8, 2.2),
}
FIGHTERS = ["#3F68A8", "#5C8A46", "#A9823C"]


def lin(c):
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


def rgb(h):
    return lin([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def V(p):
    return np.array([p[0], -p[2], p[1]], float)


def to_b(p):
    return np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1)


def mesh(name, verts, faces, mat, colors=None, mix=None, uvs=None, smooth=False):
    """colors: per vertex linear RGB ("col"); mix: per vertex (alpha, emission, gain) ("mix"); uvs: per vertex."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    for key, data in (("col", colors), ("mix", mix)):
        if data is not None:
            a = me.attributes.new(key, "FLOAT_VECTOR", "POINT")
            a.data.foreach_set("vector", np.asarray(data, np.float32).ravel())
    if uvs is not None:
        layer = me.uv_layers.new()
        idx = np.zeros(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", idx)
        layer.data.foreach_set("uv", np.asarray(uvs, np.float32)[idx].ravel())
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def new_mat(name):
    m = bpy.data.materials.get(name)
    if m:
        return m, None
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, m.node_tree


def glow_mat(key):
    """alpha a, LightEmission e: colour * a + what is behind * (1 - a (1 - e)), the engine's blend."""
    m, t = new_mat("glow_" + str(key))
    if t is None:
        return m
    N, L = t.nodes.new, t.links.new

    def attr(name):
        n = N("ShaderNodeAttribute")
        n.attribute_name = name
        return n

    def op(kind, a, b):
        n = N("ShaderNodeMath")
        n.operation = kind
        for i, x in enumerate((a, b)):
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                L(x, n.inputs[i])
        return n.outputs[0]

    mix = N("ShaderNodeSeparateXYZ")
    L(attr("mix").outputs["Vector"], mix.inputs[0])
    alpha, color = mix.outputs[0], attr("col").outputs["Vector"]
    if key:
        tex = N("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(f"{REPO}/art/vfx/{key}.png", check_existing=True)
        tex.image.alpha_mode = "CHANNEL_PACKED"
        tex.extension = "CLIP"
        alpha = op("MULTIPLY", alpha, tex.outputs["Alpha"])
        mul = N("ShaderNodeVectorMath")
        mul.operation = "MULTIPLY"
        L(color, mul.inputs[0])
        L(tex.outputs["Color"], mul.inputs[1])
        color = mul.outputs[0]
    em = N("ShaderNodeEmission")
    L(color, em.inputs[0])
    L(op("MULTIPLY", alpha, mix.outputs[2]), em.inputs[1])
    keep = op("SUBTRACT", 1.0, op("MULTIPLY", alpha, op("SUBTRACT", 1.0, mix.outputs[1])))
    tr = N("ShaderNodeBsdfTransparent")
    c = N("ShaderNodeCombineXYZ")
    for i in range(3):
        L(keep, c.inputs[i])
    L(c.outputs[0], tr.inputs[0])
    add = N("ShaderNodeAddShader")
    L(em.outputs[0], add.inputs[0])
    L(tr.outputs[0], add.inputs[1])
    L(add.outputs[0], N("ShaderNodeOutputMaterial").inputs[0])
    return m


def solid_mat(name, rough=0.8, shine=0.0, metal=0.0):
    """Lit matter in its "col" colour; "mix" x = opacity, `shine` of the colour added as light of its own."""
    m, t = new_mat("solid_" + name)
    if t is None:
        return m
    N, L = t.nodes.new, t.links.new
    col, mix = N("ShaderNodeAttribute"), N("ShaderNodeAttribute")
    col.attribute_name, mix.attribute_name = "col", "mix"
    sep = N("ShaderNodeSeparateXYZ")
    L(mix.outputs["Vector"], sep.inputs[0])
    b = N("ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value = rough
    L(col.outputs["Vector"], b.inputs["Base Color"])
    L(sep.outputs[0], b.inputs["Alpha"])
    if shine:
        L(col.outputs["Vector"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = shine
    L(b.outputs[0], N("ShaderNodeOutputMaterial").inputs[0])
    return m


# ── the bodies ─────────────────────────────────────────────────────────────────────────────────────────────────────
class Boss:
    def __init__(self, dirn, boss, films):
        d = json.load(open(f"{dirn}/Monsters.{boss}.json"))
        self.boss, self.films = boss, films
        k = next(f for f in films.values() if f["boss"] == boss)["scale"]
        self.verts, self.faces, self.w, self.names = [], [], [], [b["name"] for b in d["bones"]]
        self.joint = {b["name"]: np.array(b["cf"][:3]) * k for b in d["bones"]}
        self.parent = {b["name"]: b.get("parent") for b in d["bones"]}
        base = 0
        for p in d["parts"]:
            m = p.get("mesh")
            if not m:
                continue
            c = p["cf"]
            v = np.array(m["verts"], float).reshape(-1, 3) @ np.array(c[3:12]).reshape(3, 3).T + c[:3]
            f = np.array(m["faces"], np.int32).reshape(-1, 3)
            self.faces += (f + base).tolist()
            base += len(v)
            self.verts.append(v * k)
            w = np.zeros((len(v), len(self.names)))
            at = [self.names.index(n) for n in m["boneNames"]]
            for i, s in enumerate(m.get("weights") or []):
                for j in range(0, len(s), 2):
                    w[i, at[s[j] - 1]] += s[j + 1]
            self.w.append(w / np.maximum(w.sum(1, keepdims=True), 1e-6))
        self.verts, self.w = np.concatenate(self.verts), np.concatenate(self.w)
        self.v0 = self.verts.copy()

    def posed(self, film, t):
        f = self.films.get(film)
        if not f or self.boss == "vaelgrath":  # (its bones are not the film's: the model stands at rest)
            return self.v0
        fr = min(f["frames"], key=lambda x: abs(x["t"] - t))
        M = {}

        def bone(n):
            if n in M:
                return M[n]
            key = n.split(":")[-1]
            par = self.parent.get(n)
            row = fr["b"].get(key)
            up = bone(par) if par in self.joint else None
            j = self.joint[n]
            if up is None:
                shift = np.array(row[:3]) - np.array(f["rest"]["Hips"]) if row and key == "Hips" else np.zeros(3)
                pos = j + shift
            else:
                pos = up[0] @ (j - self.joint[par]) + up[1]
            r = np.array(row[3:12]).reshape(3, 3) if row else (up[0] if up is not None else np.eye(3))
            M[n] = (r, pos)
            return M[n]

        for n in self.names:
            bone(n)
        R = np.stack([M[n][0] for n in self.names])
        T = np.stack([M[n][1] - M[n][0] @ self.joint[n] for n in self.names])
        return np.einsum("vb,bij,vj->vi", self.w, R, self.v0, optimize=True) + self.w @ T

    def draw(self, film, t, at, turn=0.0):
        v = self.posed(film, t) + np.array(at)
        ob = mesh("boss", to_b(v), self.faces, solid_mat("body", 0.75), smooth=True,
                  colors=np.tile(rgb(BODY[self.boss]), (len(v), 1)), mix=np.tile([1, 0, 0], (len(v), 1)))
        return ob


BOX = np.array([(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)])
BOX_F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
WEDGE = np.array([(-.5, -.5, -.5), (.5, -.5, -.5), (.5, -.5, .5), (-.5, -.5, .5), (-.5, .5, .5), (.5, .5, .5)])
WEDGE_F = [(0, 1, 2, 3), (3, 2, 5, 4), (0, 4, 5, 1), (0, 3, 4), (1, 5, 2)]


def shape(kind):
    if kind == "Block":
        return BOX, BOX_F
    if kind == "Wedge":
        return WEDGE, WEDGE_F
    if kind == "Cylinder":
        n = 16
        v = [(x, math.cos(i / n * 2 * math.pi) / 2, math.sin(i / n * 2 * math.pi) / 2) for x in (-.5, .5) for i in range(n)]
        return np.array(v), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(n, 2 * n))]
    v, f, n, m = [], [], 12, 8
    for j in range(m + 1):
        for i in range(n):
            a, b = i / n * 2 * math.pi, j / m * math.pi
            v.append((math.sin(b) * math.cos(a) / 2, math.cos(b) / 2, math.sin(b) * math.sin(a) / 2))
    for j in range(m):
        for i in range(n):
            f.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    return np.array(v), f


class Batch:
    def __init__(self):
        self.by = {}

    def add(self, mat, verts, faces, color, mix, uvs=None):
        b = self.by.setdefault(mat, dict(v=[], f=[], c=[], m=[], u=[]))
        k = len(b["v"])
        n = len(verts)
        b["v"] += [tuple(v) for v in verts]
        b["f"] += [tuple(i + k for i in f) for f in faces]
        b["c"] += [tuple(color)] * n if np.ndim(color) == 1 else [tuple(c) for c in color]
        b["m"] += [tuple(mix)] * n if np.ndim(mix) == 1 else [tuple(c) for c in mix]
        b["u"] += [tuple(u) for u in uvs] if uvs is not None else [(0, 0)] * n

    def flush(self):
        for mat, b in self.by.items():
            mesh("batch", b["v"], b["f"], mat, b["c"], b["m"], b["u"])


def cf(row):
    return np.array(row[3:12]).reshape(3, 3), np.array(row[:3])


def figure(batch, p, color, face):
    """A fighter: a plain blocky figure 5.5 studs tall."""
    d = np.array([face[0] - p[0], 0, face[2] - p[2]], float)
    d /= max(1e-6, np.linalg.norm(d))
    r = np.stack([np.cross(d, [0, 1, 0]), [0, 1, 0], -d], 1)
    mat = solid_mat("cloth", 0.8)
    for c, s, tint in (((0, 3.1, 0), (1.7, 2, 0.95), color), ((0, 4.75, 0), (1.1, 1.15, 1.1), rgb("#D9A986")),
                       ((-.5, 1.05, 0), (.8, 2.1, .85), rgb("#3A3230")), ((.5, 1.05, 0), (.8, 2.1, .85), rgb("#3A3230")),
                       ((-1.2, 3.2, -.2), (.6, 1.9, .7), color), ((1.2, 3.2, -.2), (.6, 1.9, .7), color)):
        v = (BOX * s + c) @ r.T + p
        batch.add(mat, to_b(v), BOX_F, tint, (1, 0, 0))


def scene(width, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.device, c.samples, c.use_denoising, c.use_adaptive_sampling = "CPU", samples, True, True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = 3, 1, 1, 80
    c.transmission_bounces, c.volume_bounces = 0, 0
    c.sample_clamp_indirect = 2
    sc.render.resolution_x, sc.render.resolution_y = width, width * 9 // 16
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "PNG"
    return sc


def hall(kind, seed):
    a, b, wall, ambient, key = FLOOR[kind]
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (*[x * 0.8 + 0.12 for x in rgb(wall)], 1)
    bg.inputs[1].default_value = ambient
    bpy.context.scene.world = w
    # flagstones with noise
    m, t = new_mat("floor")
    N, L = t.nodes.new, t.links.new
    geo = N("ShaderNodeNewGeometry")
    br = N("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 0.09 if kind != "snow" else 0.02
    br.inputs["Mortar Size"].default_value = 0.012 if kind not in ("snow", "pit") else 0
    br.inputs["Color1"].default_value, br.inputs["Color2"].default_value = (*rgb(a), 1), (*rgb(b), 1)
    br.inputs["Mortar"].default_value = (*[x * 0.45 for x in rgb(b)], 1)
    no = N("ShaderNodeTexNoise")
    no.inputs["Scale"].default_value = 0.35
    no.inputs["Detail"].default_value = 6
    L(geo.outputs["Position"], br.inputs["Vector"])
    L(geo.outputs["Position"], no.inputs["Vector"])
    mx = N("ShaderNodeMixRGB")
    mx.blend_type = "MULTIPLY"
    mx.inputs[0].default_value = 0.75
    L(br.outputs["Color"], mx.inputs[1])
    ramp = N("ShaderNodeMapRange")
    ramp.inputs[3].default_value, ramp.inputs[4].default_value = 0.35, 1.5
    L(no.outputs["Fac"], ramp.inputs[0])
    L(ramp.outputs[0], mx.inputs[2])
    bs = N("ShaderNodeBsdfPrincipled")
    bs.inputs["Roughness"].default_value = 0.85
    L(mx.outputs[0], bs.inputs["Base Color"])
    L(bs.outputs[0], N("ShaderNodeOutputMaterial").inputs[0])
    n, big = 48, 95
    v = [(math.cos(i / n * 2 * math.pi) * big, math.sin(i / n * 2 * math.pi) * big, 0) for i in range(n)]
    mesh("floor", v, [tuple(range(n))], m)
    if kind != "snow":
        vv = [(x * 0.98, y * 0.98, z) for z in (0, 90) for x, y, _ in v]
        mesh("wall", vv, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], solid_mat("wall", 0.9),
             colors=np.tile(rgb(wall), (2 * n, 1)), mix=np.tile([1, 0, 0], (2 * n, 1)))
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = key, 0.2, (0.86, 0.9, 1.0)
    sun.rotation_euler = (0.6, 0.35, 0.5)
    bpy.context.collection.objects.link(sun)


def draw(frame, boss, film, kind, sc, path):
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)
    for m in list(bpy.data.materials):
        if m.name == "floor":
            bpy.data.materials.remove(m)
    hall(kind, 1)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    sc.camera = cam
    src, dst = Vector(V(frame["cam"]["from"])), Vector(V(frame["cam"]["to"]))
    cam.location = src
    rot = (dst - src).to_track_quat("-Z", "Y")
    cam.rotation_euler = rot.to_euler()
    cam.data.sensor_fit, cam.data.angle = "VERTICAL", math.radians(70)  # the game's camera
    cam.data.clip_end = 400
    right, up = np.array(rot @ Vector((1, 0, 0))), np.array(rot @ Vector((0, 1, 0)))
    eye = np.array(src)
    boss.draw(film, frame["pose"], frame["bossAt"])
    B = Batch()
    for i, p in enumerate(frame["fighters"]):
        figure(B, np.array(p), rgb(FIGHTERS[i % 3]), frame["bossAt"])
    for p in frame["parts"]:
        size = np.array(p["size"])
        if p["shape"] == "Ball":
            size = np.full(3, size.min())
        v, f = shape(p["shape"])
        r, at = cf(p["cf"])
        q = to_b((v * size) @ r.T + at)
        color = lin(p["color"])
        if p["material"] == "Neon":
            B.add(glow_mat(None), q, f, color, (p["alpha"], 0, 1.25))
        else:
            shiny = {"Ice": ("ice", 0.22, 0.16), "Glass": ("glass", 0.1, 0.12)}.get(p["material"], (p["material"], 0.85, 0))
            B.add(solid_mat(*shiny), q, f, color, (p["alpha"], 0, 0))
    n = 72
    ring = np.array([(math.cos(i / n * 2 * math.pi), math.sin(i / n * 2 * math.pi)) for i in range(n)])
    for c in frame["circles"]:
        x, y, z = V(c["at"])
        z += 0.03 * c["z"]
        if c["fillAlpha"] > 0.01:
            v = [(x + a * c["r"], y + b * c["r"], z) for a, b in ring]
            B.add(glow_mat(None), v, [tuple(range(n))], lin(c["fill"]), (c["fillAlpha"], 0, 1))
        if c["strokeAlpha"] > 0.01 and c.get("stroke"):
            v = [(x + a * r, y + b * r, z + 0.01) for r in (c["r"], c["r"] + c["thick"]) for a, b in ring]
            f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
            B.add(glow_mat(None), v, f, lin(c["stroke"]), (c["strokeAlpha"], 0, 1.1))
    for im in frame["images"]:
        r, at = cf(im["cf"])
        s = im["size"] / 2
        q = to_b(np.array([(-s, 0.05, s), (s, 0.05, s), (s, 0.05, -s), (-s, 0.05, -s)]) @ r.T + at)
        B.add(glow_mat(FILES.get(im["key"], im["key"])), q, [(0, 1, 2, 3)], lin(im["color"]),
              (im["alpha"], 0, min(1.6, im["gain"])), [(0, 0), (1, 0), (1, 1), (0, 1)])
    for t in frame["trails"]:
        pts = t["points"]
        v, col, mix, uv = [], [], [], []
        P = [V(p["at"]) for p in pts]
        for i, p in enumerate(pts):
            d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
            side = np.cross(d, P[i] - eye)
            side = side / max(1e-6, np.linalg.norm(side)) * p["w"] / 2
            for k, sgn in enumerate((-1, 1)):
                v.append(P[i] + side * sgn)
                col.append(lin(p["color"]))
                mix.append((p["alpha"], t["emission"], 1.0))
                uv.append((0.02 + 0.96 * i / max(1, len(pts) - 1), k))
        f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pts) - 1)]
        B.add(glow_mat("trail_soft" if t["soft"] else None), v, f, col, mix, uv)
    for s in frame["sprites"]:
        at, h = V(s["at"]), s["size"] / 2
        ax, ay = right, up
        if s.get("along"):
            d = V(s["along"])
            d2 = d - (at - eye) * (d @ (at - eye)) / ((at - eye) @ (at - eye))
            if np.linalg.norm(d2) > 1e-3:
                ay = d2 / np.linalg.norm(d2)
                ax = np.cross(ay, (at - eye) / np.linalg.norm(at - eye))
        a = -math.radians(s["rot"])
        x, y = ax * math.cos(a) + ay * math.sin(a), ay * math.cos(a) - ax * math.sin(a)
        q = [at + (x * i + y * j) * h for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        u0, v0, w = 0, 0, 1
        if s["frame"] >= 0:
            w = 0.25
            u0, v0 = (s["frame"] % 4) * w, 1 - (s["frame"] // 4 + 1) * w
        lit = 1.0 if s["emission"] > 0 else 0.55  # smoke, dust and debris take the light of the hall
        B.add(glow_mat(FILES.get(s["key"], s["key"])), q, [(0, 1, 2, 3)], lin(s["color"]),
              (s["alpha"], s["emission"], lit * s["brightness"]),
              [(u0, v0), (u0 + w, v0), (u0 + w, v0 + w), (u0, v0 + w)])
    B.flush()
    for li in frame["lights"]:
        ob = bpy.data.objects.new("l", bpy.data.lights.new("l", "POINT"))
        ob.data.energy, ob.data.color = li["brightness"] * li["range"] ** 2 * 1.6, lin(li["color"])
        ob.data.shadow_soft_size = 1.5
        ob.location = V(li["at"])
        bpy.context.collection.objects.link(ob)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fx", required=True)
    ap.add_argument("--films", required=True)
    ap.add_argument("--meshes", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--frames", default="")
    ap.add_argument("--width", type=int, default=640)
    ap.add_argument("--samples", type=int, default=24)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    films = {f["id"]: f for f in json.load(open(a.films))}
    font = lambda n, b="-Bold": ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{b}.ttf", n)
    W, H = a.width, a.width * 9 // 16
    k = W / 640
    bosses = {}
    for sc in json.load(open(a.fx)):
        if a.only and sc["id"] not in a.only.split(","):
            continue
        s = scene(W, a.samples)
        boss = bosses.setdefault(sc["boss"], Boss(a.meshes, sc["boss"], films))
        pick = [int(x) for x in a.frames.split(",")] if a.frames else range(len(sc["frames"]))
        cols = min(3, len(pick))
        rows = math.ceil(len(pick) / cols)
        top = int(40 * k)
        sheet = Image.new("RGB", (cols * W + (cols - 1) * 4, top + rows * (H + 4)), (16, 18, 24))
        d = ImageDraw.Draw(sheet)
        d.text((10 * k, 7 * k), sc["title"], font=font(int(21 * k)), fill=(242, 238, 226))
        tmp = f"{a.out}/_{sc['id']}_{os.getpid()}.png"
        for i, at in enumerate(pick):
            f = sc["frames"][at]
            draw(f, boss, sc["film"], sc["floor"], s, tmp)
            im = Image.open(tmp).convert("RGB")
            g = ImageDraw.Draw(im)
            w = g.textlength(f["note"], font=font(int(15 * k)))
            g.rectangle([0, H - 25 * k, w + 16 * k, H], fill=(16, 18, 24))
            hit = "cios" in f["note"] and "przed" not in f["note"] or f["note"].startswith("+")
            g.text((8 * k, H - 22 * k), f["note"], font=font(int(15 * k)), fill=(255, 208, 110) if hit else (225, 228, 236))
            sheet.paste(im, ((i % cols) * (W + 4), top + (i // cols) * (H + 4)))
        os.remove(tmp)
        sheet.save(f"{a.out}/{sc['id']}.jpg", quality=92)
        print("sheet", sc["id"], flush=True)


main()
