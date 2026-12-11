"""Builds layered looks (tools/layered/garments.py) on the block body: per layer an FBX for Studio's 3D Importer
(the garment skinned to the R15 armature, its inner and outer cage, its attachment marker), a manifest, previews.

    python tools/layered/build.py --templates DIR --out DIR [--looks mage_robe,cleric_robe] [--no-render]
                                  [--kits art/kits_src] [--parts art/kits/kit_parts.glb]
                                  [--poses rest,walk,reach] [--res 300x440]
        DIR (templates): Roblox's BlockyCharacter.fbx and Combined-Template.fbx (not in the repo)
        --kits: the kit sources (branch rc/stroje-zrodla): the preview also shows the kit's pieces the look keeps
        (tools/layered/kitview.py), as the game dresses the character
        -> OUT/<look>/<layer>.fbx, OUT/<look>/manifest.json, OUT/<look>/<look>.png (rest, walk, reach)

Each layer's inner cage is the outer cage of the layer under it (the first: the block body's own cage), so Roblox
puts every layer back where it was modelled and the stack bends with the body.
"""

import argparse
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kits"))

import lclib as L  # noqa: E402
import garments as G  # noqa: E402


DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "src", "shared", "Data")


def kit_of(look):
    """The base kit that wears `look` (Data/LayeredLooks.BY_KIT)."""
    src = open(os.path.join(DATA, "LayeredLooks.luau"), encoding="utf8").read()
    for kit, ids in re.findall(r"\t(kit_\w+) = \{([^}]*)\}", src):
        if f'"{look}"' in ids:
            return kit
    return None


def preview_colours(kit):
    """The look's colours per role: the base outfit of its kit (tools/kits/fitting.py reads Data)."""
    try:
        import fitting  # tools/kits/fitting.py

        return fitting.role_colors(fitting.outfit_colors(None, kit or "kit_mage"))
    except Exception as err:  # noqa: BLE001
        print("colours: default", err)
        return {}


def build(body, look, out, render=True, kits=None, parts=None, poses=("rest", "walk", "reach"), res=(300, 440)):
    t0 = time.time()
    layers = G.LOOKS[look]()
    folder = os.path.join(out, look)
    os.makedirs(folder, exist_ok=True)
    inner = [v.co.copy() for v in body.cage.data.vertices]
    made, manifest = [], []
    for order, lay in enumerate(layers):
        ob = lay["shape"].to_object(lay["name"])
        L.skin(ob, body.arm, lay.get("weights"))
        outer, _ = L.fit_outer(body, inner, [ob], skirt=lay.get("skirt"), midplane=True)
        bad, worst = L.check_inside(body, outer, [ob])
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        if tris > 4000:
            raise SystemExit(f"{lay['name']}: {tris} triangles; Roblox takes at most 4000 for layered clothing")
        path = L.export_fbx(body, ob, inner, outer, os.path.join(folder, lay["name"] + ".fbx"), kind=lay["kind"])
        print(f"{lay['name']}: {tris} tris, {bad} points outside the cage (worst {worst:.3f}) -> {path}")
        manifest.append({"name": lay["name"], "role": lay["role"], "kind": lay["kind"], "order": order, "tris": tris})
        made.append((ob, lay["role"]))
        inner = outer
    with open(os.path.join(folder, "manifest.json"), "w") as f:
        json.dump({"look": look, "layers": manifest}, f, indent=1)
    kept = []
    if render:
        kit = kit_of(look)
        colours = preview_colours(kit)
        objs = [(ob, colours.get(role, ("#808080", "Fabric"))[0], colours.get(role, ("#808080", "Fabric"))[1])
                for ob, role in made]
        L.render_preview(body, os.path.join(folder, look + ".png"), objs, poses=poses, res=res)
        if kits and kit:
            import kitview

            kept = kitview.kit_on_body(body, kit, look, kits, parts, colours)
            L.render_preview(body, os.path.join(folder, look + "_kit.png"), objs + kept, poses=poses, res=res)
    for ob, _ in made:
        L.remove([ob])
    L.remove([ob for ob, _, _ in kept])
    print(f"{look}: {time.time() - t0:.1f} s")


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--looks", default=",".join(G.LOOKS))
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--kits", default=None)
    ap.add_argument("--parts", default=None)
    ap.add_argument("--poses", default="rest,walk,reach")
    ap.add_argument("--res", default="300x440")
    args = ap.parse_args(argv)
    res = tuple(int(v) for v in args.res.split("x"))
    parts = args.parts
    if args.kits and parts is None:
        guess = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "art", "kits", "kit_parts.glb")
        parts = guess if os.path.exists(guess) else None
    for look in args.looks.split(","):
        L.clear()
        body = L.load_body(args.templates)
        build(body, look, args.out, render=not args.no_render, kits=args.kits, parts=parts,
              poses=tuple(args.poses.split(",")), res=res)


if __name__ == "__main__":
    main()
