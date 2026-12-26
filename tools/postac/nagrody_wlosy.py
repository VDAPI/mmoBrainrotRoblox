"""Which hairstyles the reward outfits' ornaments go through (Data/HeadB OUTFIT_STYLES, `offNape`).

    python -I tools/postac/nagrody_wlosy.py --src DIR --maps DIR --cache DIR [--only outfit_a,outfit_b]

`--src`, `--maps` as in nagrody.py (`maps` first: <id>.json has the ornament's mesh); the hair is built once into `--cache`.
For a man and a woman at rest: crossing triangles of every hairstyle with the ornament / with the worn layers / with the
pieces of the shop outfit left out. From 60 crossings with the ornament on the hairstyle gets its swap.
"""

import argparse
import glob
import importlib
import os
import pickle
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "glowa")]
if os.environ.get("GLOWA_LIB"):
    sys.path.append(os.environ["GLOWA_LIB"])
import bpy  # noqa: E402,I001
import numpy as np  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import nagrody  # noqa: E402
import scena  # noqa: E402
from nagrody_stroje import OUTFITS  # noqa: E402


def hair(name, cache):
    """(points, triangles) of a hairstyle where it stands on the figure (the head's own frame faces +Y)."""
    path = os.path.join(cache, f"{name}.pkl")
    if not os.path.exists(path):
        points, faces = [], []
        for v, _, _, f in importlib.import_module(f"fryzury.{name}").build().meshes().values():
            base = len(points)
            points += [(-p[0], -p[1], p[2] + scena.HEAD_AT) for p in np.asarray(v, float).tolist()]
            faces += [tuple(int(i) + base for i in t) for t in f]
        with open(path, "wb") as fh:
            pickle.dump((points, faces), fh)
    with open(path, "rb") as fh:
        return BVHTree.FromPolygons(*pickle.load(fh))


def tree(objects):
    graph = bpy.context.evaluated_depsgraph_get()
    points, faces = [], []
    for ob in objects:
        mesh, base = ob.evaluated_get(graph).to_mesh(), len(points)
        points += [ob.matrix_world @ v.co for v in mesh.vertices]
        faces += [tuple(i + base for i in p.vertices) for p in mesh.polygons]
    return BVHTree.FromPolygons(points, faces) if faces else None


def main():
    ap = argparse.ArgumentParser()
    for name in ("--src", "--maps", "--cache"):
        ap.add_argument(name, required=True)
    ap.add_argument("--only", default=",".join(OUTFITS))
    a = ap.parse_args()
    os.makedirs(a.cache, exist_ok=True)
    names = sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(HERE, "glowa", "fryzury", "hair_*.py")))
    hairs = {n: hair(n, a.cache) for n in names}
    nagrody.person = lambda *_: None  # the figure without a head
    for rid in a.only.split(","):
        for woman in (False, True):
            nagrody.figure(rid, OUTFITS[rid], a.src, a.maps, woman)
            bpy.context.view_layer.update()
            meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(("Icosphere", "Body_"))]
            ornament = [o for o in meshes if o.material_slots and o.material_slots[0].material.name.startswith("ozdoba")]
            rest = [o for o in meshes if o not in ornament]
            trees = [tree(ornament), tree([o for o in rest if not o.hide_render]), tree([o for o in rest if o.hide_render])]
            row = [f"{n[5:]}:" + "/".join(str(len(h.overlap(t))) if t else "-" for t in trees)
                   for n, h in hairs.items() if n.startswith("hair_k_") == woman]
            print(rid, "K" if woman else "M", *row, flush=True)


if __name__ == "__main__":
    main()
