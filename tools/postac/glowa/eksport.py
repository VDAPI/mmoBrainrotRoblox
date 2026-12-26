"""Head B for the game (docs/zespol/kreator/KONTRAKT-GLOWA.md): the heads, the hairstyles and the brows with the facial
hair as three GLBs for Import 3D, their paint inside, and the numbers of Data/HeadB.faces. The women's (owner 2026-12-25)
are two more, face_b_heads_k and face_b_hair_k, so the men's need no new import.

    python -I eksport.py --out DIR [--only heads,hair,beards,heads_k,hair_k] [--skip ID,ID]
        -> DIR/face_b_heads.glb, face_b_hair.glb, face_b_beards.glb, DIR/<model>.json (triangles per mesh),
           DIR/headb_faces.luau (the rows of Data/HeadB.faces)

Everything in headgeo's frame, the head's centre at the origin; the markers carry the frame through the importer.
"""

import argparse
import importlib
import json
import os
import sys

import bpy  # noqa: F401,I001

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dopasowanie  # noqa: E402
import malarz  # noqa: E402
import rzezba as rz  # noqa: E402
import scena  # noqa: E402
import twarze  # noqa: E402
import wlosy  # noqa: E402

CUT = 0.14  # Data/HeadB.CUT_HEIGHT
MAX_TRIS = 8500  # the importer thins a mesh past this


SKIP = set()  # what the owner has not rated yet


def ids(folder):
    names = (f[:-3] for f in os.listdir(os.path.join(HERE, folder)) if f.endswith(".py") and f[0] != "_")
    return sorted(i for i in names if i not in SKIP)


def clip(v, n, uv, faces, z, keep_top):
    """The part of a mesh above (or below) the plane at height z; normals and UVs run on along the cut."""
    sign = 1.0 if keep_top else -1.0
    d = sign * (v[:, 2] - z)
    V, N, U, F, seen = [], [], [], [], {}

    def point(key, a, b=None, t=0.0):
        if key not in seen:
            seen[key] = len(V)
            for out, src in ((V, v), (N, n), (U, uv)):
                out.append(src[a] if b is None else src[a] + (src[b] - src[a]) * t)
        return seen[key]

    for f in faces:
        poly = []
        for i, a in enumerate(f):
            b = f[(i + 1) % len(f)]
            if d[a] >= 0:
                poly.append(point(a, a))
            if (d[a] >= 0) != (d[b] >= 0):
                lo, hi = min(a, b), max(a, b)
                poly.append(point((lo, hi), lo, hi, d[lo] / (d[lo] - d[hi])))
        if len(set(poly)) >= 3:
            F.append(tuple(dict.fromkeys(poly)))
    if not F:
        return None
    return np.array(V), wlosy.unit(np.array(N)), np.array(U), F


def paint(name, image=None, normal=None, color=(0.8, 0.8, 0.8), rough=0.7):
    """A material the glTF exporter writes whole: the half-transparent paint in the base colour and its alpha."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Base Color"].default_value = (*color, 1)
    if image is not None:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = scena.load(image, name)
        t.image.name = name
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    if normal is not None:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = scena.load(normal, name + "_n")
        t.image.name = name + "_n"
        t.image.colorspace_settings.name = "Non-Color"
        k = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(t.outputs["Color"], k.inputs["Color"])
        nt.links.new(k.outputs["Normal"], b.inputs["Normal"])
    return m


def strand_paint():
    col, nor = wlosy.strands()
    return paint("wlosy", col, nor)


def add(name, v, n, uv, f, mat):
    ob = scena.mesh(name, v, f, n, uv)
    scena.wear(ob, mat)
    t = scena.tris(ob)
    if t > MAX_TRIS:
        raise SystemExit(f"{name}: {t} triangles")
    return ob


def kit_meshes(name, kit, cut):
    for role, (v, n, uv, f) in kit.meshes().items():
        mat = strand_paint() if role.startswith("hair") else paint(f"rola_{role}")
        if not cut:
            add(f"{name}-{role}", v, n, uv, f, mat)
            continue
        for top, end in ((True, "gora"), (False, "dol")):
            part = clip(v, n, uv, f, CUT, top)
            if part:
                add(f"{name}-{role}_{end}", *part, mat)


def heads(faces=twarze.ALL_MEN, women=False):
    for face, (shape, look) in faces.items():
        s = rz.Sculpt(shape)
        obs = scena.head(s, look)
        obs["glowa"].name = obs["glowa"].data.name = f"{face}-skin"
        scena.wear(obs["glowa"], paint(f"twarz_{face}", malarz.face_texture(s, look), rough=0.62))
        obs["oczy"].name = obs["oczy"].data.name = f"{face}-eye"
        scena.wear(obs["oczy"], paint("oko", malarz.eye_texture(), rough=0.25))


    s = dopasowanie.MIDDLE  # the brows: with the heads, so a face is whole before the facial hair is imported
    for b in rz.BROWS:
        if b.startswith("brows_k") != women:
            continue
        ob = scena.brows(s, b)
        ob.name = ob.data.name = f"{b}-hair"
        scena.wear(ob, strand_paint())


def hair(women=False):
    for i in ids("fryzury"):
        if i.startswith("hair_k_") != women:
            continue
        kit_meshes(i, importlib.import_module(f"fryzury.{i}").build(), True)


def beards():
    for i in ids("zarost"):
        m = importlib.import_module(f"zarost.{i}")
        if hasattr(m, "build_face"):  # a see-through mesh for every face, lying where that face lies (not moved)
            for face in twarze.ALL_MEN:
                v, n, uv, f = m.build_face(face)
                add(f"{i}_{face}-hairdark", v, n, uv, f, paint(i, m.texture(), rough=0.8))
        else:
            kit_meshes(i, dopasowanie.settled(i, m.build()), False)
    if os.path.isdir(os.path.join(HERE, "detale")):
        for i in ids("detale"):
            kit_meshes(i, dopasowanie.settled(i, importlib.import_module(f"detale.{i}").build()), False)


def markers(model):
    for suffix, loc, size in (("__ref", (0, 0, 0), 1.0), ("__up", (0, 0, 2), 0.1), ("__fwd", (0, 2, 0), 0.1)):
        bpy.ops.mesh.primitive_cube_add(size=size, location=loc)
        ob = bpy.context.active_object
        ob.name = ob.data.name = model + suffix


MODELS = {
    "heads": heads, "hair": hair, "beards": beards,
    "heads_k": lambda: heads(twarze.FACES_K, True), "hair_k": lambda: hair(True),
}


def export(key, out):
    model = f"face_b_{key}"
    scena.clear()
    MODELS[key]()
    counts = {ob.name: scena.tris(ob) for ob in bpy.data.objects if ob.type == "MESH"}
    markers(model)
    path = os.path.join(out, model + ".glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_normals=True)
    with open(os.path.join(out, model + ".json"), "w") as f:
        json.dump(counts, f, indent=1, sort_keys=True)
    print(model, len(counts), "siatek", sum(counts.values()), "trojkatow", round(os.path.getsize(path) / 1e6, 2), "MB")


def faces_luau(out):
    rows = []
    for face in twarze.FACES:
        q, _ = dopasowanie.fit(face)
        cells = ", ".join(f"{f} = {{ {q[f][1]:g}, {q[f][2]:g}, {q[f][0]:g} }}" for f in dopasowanie.FEATURES)
        rows.append(f"\t{face} = {{ {cells} }},")
    with open(os.path.join(out, "headb_faces.luau"), "w") as f:
        f.write("-- { forward, up, wide }\n" + "\n".join(rows) + "\n")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True)
    a.add_argument("--only", default="heads,hair,beards")
    a.add_argument("--skip", default="")
    o = a.parse_args()
    SKIP.update(o.skip.split(","))
    os.makedirs(o.out, exist_ok=True)
    faces_luau(o.out)
    for k in o.only.split(","):
        export(k, o.out)
