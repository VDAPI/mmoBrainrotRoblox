"""Head B in Blender: mesh objects, materials that work as Roblox does (the texture over the part's Color by alpha, one
side drawn), a fixed set of cameras and the contact sheets.

Import bpy before anything else of it. Frame: headgeo (+Y the face)."""

import math
import os
import sys
import tempfile

import bpy  # noqa: I001
from mathutils import Vector

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import malarz  # noqa: E402
import rzezba as rz  # noqa: E402

TMP = tempfile.mkdtemp(prefix="glowa_")


def lin(h):
    if not isinstance(h, str):
        return tuple(h)
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mesh(name, verts, faces, normals=None, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(int(i) for i in f) for f in faces])
    if uvs is not None:
        layer = me.uv_layers.new(name="UVMap")
        for lp in me.loops:
            layer.data[lp.index].uv = tuple(map(float, uvs[lp.vertex_index]))
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    if normals is not None:
        me.normals_split_custom_set_from_vertices([tuple(map(float, n)) for n in normals])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def material(name, color, image=None, normal=None, rough=0.6, metal=0.0, alpha=1.0, one_sided=True, sss=0.0,
             normal_k=1.0):
    """`image` (PIL RGBA or a path) lies over `color` by its alpha."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(color), 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if image is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = load(image, name)
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (*lin(color), 1)
        nt.links.new(tex.outputs["Alpha"], mix.inputs["Factor"])
        nt.links.new(tex.outputs["Color"], mix.inputs["B"])
        nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    if normal is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = load(normal, name + "_n")
        tex.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = normal_k
        nt.links.new(tex.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    out = nt.nodes["Material Output"]
    if one_sided or alpha < 1:
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        clr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mixs = nt.nodes.new("ShaderNodeMixShader")
        m = nt.nodes.new("ShaderNodeMath")
        m.operation = "MAXIMUM"
        m.inputs[1].default_value = 1 - alpha
        nt.links.new(geo.outputs["Backfacing"], m.inputs[0])
        nt.links.new(m.outputs[0], mixs.inputs["Fac"])
        nt.links.new(b.outputs[0], mixs.inputs[1])
        nt.links.new(clr.outputs[0], mixs.inputs[2])
        nt.links.new(mixs.outputs[0], out.inputs["Surface"])
    return mat


_n = [0]


def load(image, name):
    if not isinstance(image, str):
        _n[0] += 1
        path = os.path.join(TMP, f"{_n[0]}_{name}.png")
        image.save(path)
        image = path
    im = bpy.data.images.load(image)
    im.alpha_mode = "CHANNEL_PACKED"
    return im


def wear(ob, mat):
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    return ob


def head(sculpt, look=None, skin="#D6A57C", eyes="#6B4A2E", texture=None):
    """The head, the ears and the eyes with their paint: {name: object}."""
    out = {}
    v, n, uv, q, _ = rz.head_grid(sculpt)
    verts, norms, uvs, quads = [v], [n], [uv], list(q)
    base = len(v)
    for side in (1, -1):
        ev, en, euv, eq = rz.ear_grid(sculpt, side)
        verts.append(ev)
        norms.append(en)
        uvs.append(euv)
        quads += [tuple(i + base for i in f) for f in eq]
        base += len(ev)
    tex = texture or malarz.face_texture(sculpt, look)
    h = mesh("glowa", np.concatenate(verts), quads, np.concatenate(norms), np.concatenate(uvs))
    out["glowa"] = wear(h, material("skora", skin, tex, rough=0.62))
    ev, en, euv, eq = [], [], [], []
    base = 0
    for side in (1, -1):
        a, b, c, d = rz.eye_patch(sculpt, side)
        ev.append(a)
        en.append(b)
        euv.append(c)
        eq += [tuple(i + base for i in f) for f in d]
        base += len(a)
    e = mesh("oczy", np.concatenate(ev), eq, np.concatenate(en), np.concatenate(euv))
    out["oczy"] = wear(e, material("oko", eyes, malarz.eye_texture(), rough=0.25))
    return out


def brows(sculpt, brow="brows_1", hair="#5A3A24"):
    v, uv, q, base = [], [], [], 0
    for side in (1, -1):
        a, b, c = rz.brow_strip(sculpt, brow, side)
        v.append(a)
        uv.append(b)
        q += [tuple(i + base for i in f) for f in c]
        base += len(a)
    return wear(mesh(brow, np.concatenate(v), q, None, np.concatenate(uv)), material("brwi", hair, rough=0.7))


def body(templates, skin=None, warp=None):
    """Body B under the head (turned to headgeo's frame), its own block head left out; `skin` colours it, `warp`
    (cialo_k.Warp) makes it the woman's."""
    sys.path.insert(0, os.path.dirname(HERE))
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "layered"))
    import cialo_b
    b = cialo_b.build(templates)
    b.parts["Head"].hide_render = True
    if warp:
        for part, ob in b.parts.items():
            warp.mesh(ob, part)
    if skin:
        m = bpy.data.materials.get("B_Skin")
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*lin(skin), 1)
        m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.62
    root = bpy.data.objects.new("cialo", None)
    bpy.context.scene.collection.objects.link(root)
    b.arm.parent = root
    for ob in b.parts.values():
        ob.parent = root
    root.rotation_euler = (0, 0, math.pi)
    root.location = (0, 0, -HEAD_AT)
    return b, root


HEAD_AT = 2.5371  # the head's centre over the root on body B (Data/OutfitsB.parts.Head)


def studio(res=(420, 460), samples=24, bg=(0.30, 0.34, 0.40)):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.threads_mode = "FIXED"
    sc.render.threads = int(os.environ.get("GLOWA_THREADS", "1"))
    sc.view_settings.view_transform = "Standard"
    sc.render.use_persistent_data = True
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (*bg, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.15
    sc.world = w
    for name, e, rot, col in (("klucz", 2.6, (52, 0, 150), (1.0, 0.95, 0.87)), ("kontra", 1.1, (60, 0, -35), (0.75, 0.85, 1.0))):
        L = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        L.data.energy, L.data.color, L.data.angle = e, col, 0.12
        L.rotation_euler = [math.radians(a) for a in rot]
        sc.collection.objects.link(L)


def camera(az, el, dist, target=(0, 0, 0), lens=70):
    """az: 0 = the front, 90 = the character's right side, 180 = the back."""
    a, e = math.radians(az), math.radians(el)
    t = Vector(target)
    loc = t + dist * Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (t - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    return cam


FACE_VIEWS = ((0, 3), (38, 5), (90, 3))
HEAD_VIEWS = ((0, 4), (40, 8), (90, 4), (150, 14), (180, 10))


def shots(views, dist=4.6, target=(0, 0, 0), lens=70):
    out = []
    sc = bpy.context.scene
    for az, el in views:
        cam = camera(az, el, dist, target, lens)
        sc.camera = cam
        path = os.path.join(TMP, "shot.png")
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        out.append(Image.open(path).convert("RGB").copy())
        bpy.data.objects.remove(cam)
    return out


def sheet(rows, path, label=None):
    w = max(sum(i.width for i in r) for r in rows)
    h = sum(r[0].height for r in rows)
    im = Image.new("RGB", (w, h), (120, 126, 134))
    y = 0
    for r in rows:
        x = 0
        for i in r:
            im.paste(i, (x, y))
            x += i.width
        y += r[0].height
    im.save(path)
    return im
