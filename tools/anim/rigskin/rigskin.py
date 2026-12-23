"""Gives a boneless monster model a skeleton and a skin (area `potwory`, 2026-12-23).

  python3 tools/anim/rigskin/rigskin.py SPEC.py --meshes DIR --out DIR [--view PNG] [--fbx FILE] [--dump JSON]

Reads DIR/Monsters.<MODEL>.json (tools/anim/meshdump), writes --out/Monsters.<MODEL>.json: the same mesh with bones and
weights, which tools/anim/film/mobs/sim.luau films with the game's own rigs. --view draws the skin (a colour per bone,
the joints as dots; side, front, top, back) to check it by eye; --fbx the skinned model for Roblox Studio's Import 3D
(the texture is set again after the import from the old model's); --dump the skeleton alone for tests/QuadRigFk
(tools/anim/rigs/<model>_v2.json).

The spec is a Python file; places are in studs in the model's own frame as Roblox has it (front -Z, up +Y, the model's
right +X, feet at y = 0):
  MODEL  = "lynx"
  BONES  = [(name, parent or None, joint, tail), ...]   # parents first; `tail` = the segment's far end
  MASK   = {name: lambda x, y, z: bool array, ...}      # optional: only these vertices may take the bone
  RADIUS = {name: r}      # optional: thickness taken off the distance to the bone's segment (a fat body bone, default 0)
  SMOOTH = 12             # smoothing passes over the surface (more = softer bends), or {name: passes} with "" = default
  SHELL  = 0.02           # loose shells under this share of the vertices ride as one piece (spikes, tufts)
  NOSKIN = [name, ...]    # bones without vertices of their own (a root, a marker)
Each vertex takes the nearest allowed bone (distance to its segment minus its radius), then the weights are smoothed over
the welded surface; the strongest four are kept. The masks still hold after the smoothing, but for the bone's parent and
children, so a leg never pulls the belly it touches.
"""
import argparse, json, os, runpy, sys
import numpy as np


def load(dirn, model):
    d = json.load(open(f"{dirn}/Monsters.{model}.json"))
    i = next(i for i, p in enumerate(d["parts"]) if p.get("mesh"))
    p = d["parts"][i]
    v = np.array(p["mesh"]["verts"], float).reshape(-1, 3)
    c = np.array(p["cf"], float)
    return d, i, v, v @ c[3:].reshape(3, 3).T + c[:3]


def skin(spec, P, F):
    bones = spec["BONES"]
    names = [b[0] for b in bones]
    ix = {n: i for i, n in enumerate(names)}
    par = [ix[b[1]] if b[1] else -1 for b in bones]
    # weld the UV seams, so the skin does not tear along them
    _, first, weld = np.unique(np.round(P, 3), axis=0, return_index=True, return_inverse=True)
    weld = weld.ravel()
    Q = P[first]
    n, k = len(Q), len(bones)
    noskin, radius = set(spec.get("NOSKIN", [])), spec.get("RADIUS", {})
    allow = np.ones((n, k), bool)
    D = np.zeros((n, k))
    for j, (name, _, a, b) in enumerate(bones):
        a, b = np.array(a, float), np.array(b, float)
        ab = b - a
        t = np.clip((Q - a) @ ab / max(ab @ ab, 1e-9), 0, 1)[:, None]
        D[:, j] = np.linalg.norm(Q - a - t * ab, axis=1) - radius.get(name, 0)
        if name in noskin:
            allow[:, j] = False
        elif name in spec.get("MASK", {}):
            allow[:, j] = spec["MASK"][name](Q[:, 0], Q[:, 1], Q[:, 2])
    D[~allow] = np.inf
    lost = ~np.isfinite(D).any(1)
    if lost.any():
        sys.exit(f"{lost.sum()} vertices have no allowed bone, e.g. {Q[lost][:3].round(2).tolist()}")
    near = D.argmin(1)
    from scipy import sparse
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    f = weld[F]
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    e = e[e[:, 0] != e[:, 1]]
    A = sparse.csr_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n))
    A.data[:] = 1
    # the small loose shells (spikes, tufts, mushrooms) ride as one piece on the nearest place of the big ones
    _, shell = connected_components(A, directed=False)
    size = np.bincount(shell)
    big = size[shell] >= max(60, spec.get("SHELL", 0.02) * n)
    small = np.nonzero(~big)[0]
    seat = np.zeros(len(size), int)
    if len(small):
        far, hit = cKDTree(Q[big]).query(Q[small])
        o = np.argsort(-far)
        seat[shell[small[o]]] = np.nonzero(big)[0][hit[o]]  # the nearest vertex of each shell is written last
        near[small] = near[seat[shell[small]]]
    W = np.zeros((n, k))
    W[np.arange(n), near] = 1
    deg = np.asarray(A.sum(1)).ravel()
    A = sparse.diags(1 / np.maximum(deg, 1)) @ A
    # after the smoothing a vertex keeps the bones it may take and the parents and children of those
    keep = allow.copy()
    for j, q in enumerate(par):
        if q >= 0:
            keep[:, q] |= allow[:, j] & (names[q] not in noskin)
            keep[:, j] |= (near == q) if names[j] not in noskin else False
    s = spec.get("SMOOTH", 12)
    per = s if isinstance(s, dict) else {"": s}
    passes = np.array([per.get(x, per.get("", 12)) for x in names])
    for i in range(int(passes.max())):
        S = A @ W
        on = passes > i
        W[:, on] = 0.5 * W[:, on] + 0.5 * S[:, on]
        W[deg == 0] = np.eye(k)[near[deg == 0]]
    W[~keep] = 0
    order = np.argsort(-W, 1)
    W[np.arange(n)[:, None], order[:, 4:]] = 0
    W[W < 0.02] = 0
    bad = W.sum(1) <= 0
    W[bad] = np.eye(k)[near[bad]]
    W /= W.sum(1, keepdims=True)
    if len(small):
        W[small] = W[seat[shell[small]]]
    return W[weld], names, par


def view(path, P, F, W, bones):
    from PIL import Image, ImageDraw, ImageFont
    import colorsys
    pal = np.array([colorsys.hsv_to_rgb((i * 0.381966) % 1, 0.75 if i % 2 else 0.5, 1) for i in range(len(bones))])
    col = (W @ pal)[F].mean(1)
    tri = P[F]
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
    S = 620
    lo, hi = P.min(0), P.max(0)
    k = (S - 60) / (hi - lo).max()
    mid = (lo + hi) / 2
    sheet = Image.new("RGB", (S * 2, S * 2 + 24 + 14 * (len(bones) // 6 + 1)), (18, 20, 28))
    d = ImageDraw.Draw(sheet)
    d.font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
    # (the picture's right and up axes, the axis toward the eye)
    eyes = [("bok (prawy, przód w prawo)", [0, 0, -1], [0, 1, 0], [1, 0, 0]), ("przód", [-1, 0, 0], [0, 1, 0], [0, 0, -1]),
            ("góra (przód w górę)", [1, 0, 0], [0, 0, -1], [0, 1, 0]), ("spód (przód w górę)", [-1, 0, 0], [0, 0, -1], [0, -1, 0])]
    for i, (label, r, u, e) in enumerate(eyes):
        ox, oy = (i % 2) * S + S / 2, (i // 2) * S + S / 2
        m = np.array([r, u, e], float)

        def at(q):
            q = (np.asarray(q, float) - mid) @ m.T
            return ox + q[..., 0] * k, oy - q[..., 1] * k, q[..., 2]

        x, y, z = at(tri)
        lit = 0.45 + 0.55 * np.clip(nrm @ m[2], 0, 1)
        for t in np.argsort(z.mean(1)):
            if nrm[t] @ m[2] > 0:
                d.polygon([(x[t, j], y[t, j]) for j in range(3)], fill=tuple(int(c * lit[t] * 255) for c in col[t]))
        for j, b in enumerate(bones):
            a, c = at(b[2]), at(b[3])
            d.line([a[0], a[1], c[0], c[1]], fill=(255, 255, 255), width=2)
            d.ellipse([a[0] - 4, a[1] - 4, a[0] + 4, a[1] + 4], fill=tuple(int(q * 255) for q in pal[j]), outline=(0, 0, 0))
        d.text((ox - S / 2 + 8, oy - S / 2 + 6), label, fill=(255, 255, 255))
    for j, b in enumerate(bones):
        d.text((10 + (j % 6) * 205, S * 2 + 8 + 14 * (j // 6)), b[0], fill=tuple(int(q * 255) for q in pal[j]))
    sheet.save(path)


def fbx(path, d, part, P, F, W, bones):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene

    def b(p):
        return (float(p[0]), -float(p[2]), float(p[1]))

    data = bpy.data.armatures.new("Armature")
    arm = bpy.data.objects.new("Armature", data)
    sc.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    made = {}
    for name, parent, a, c in bones:
        eb = data.edit_bones.new(name)
        eb.head, eb.tail = b(a), b(c)
        if parent:
            eb.parent = made[parent]
        made[name] = eb
    bpy.ops.object.mode_set(mode="OBJECT")
    me = bpy.data.meshes.new(d["model"])
    me.from_pydata([b(p) for p in P], [], F.tolist())
    uv = me.uv_layers.new(name="UVMap")
    uvs = np.array(part["mesh"]["uvs"], float).reshape(-1, 2)
    uvs[:, 1] = 1 - uvs[:, 1]
    uv.data.foreach_set("uv", uvs.ravel())
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    ob = bpy.data.objects.new(d["model"], me)
    sc.collection.objects.link(ob)
    for j, bone in enumerate(bones):
        g = ob.vertex_groups.new(name=bone[0])
        for i in np.nonzero(W[:, j])[0]:
            g.add([int(i)], float(W[i, j]), "REPLACE")
    ob.modifiers.new("Armature", "ARMATURE").object = arm
    ob.parent = arm
    for o in (arm, ob):
        o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"}, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y", add_leaf_bones=False,
                             use_armature_deform_only=False, bake_anim=False, mesh_smooth_type="FACE")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--meshes", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--view")
    ap.add_argument("--fbx")
    ap.add_argument("--dump")
    a = ap.parse_args()
    spec = runpy.run_path(a.spec)
    bones = spec["BONES"]
    d, i, _, P = load(a.meshes, spec["MODEL"])
    part = d["parts"][i]
    F = np.array(part["mesh"]["faces"], int).reshape(-1, 3)
    W, names, par = skin(spec, P, F)
    r = lambda p: [round(float(x), 5) for x in p]
    part["mesh"]["boneNames"] = names
    part["mesh"]["weights"] = [[q for j in np.nonzero(w)[0] for q in (int(j) + 1, round(float(w[j]), 4))] for w in W]
    d["bones"] = [dict(name=n, cf=r(b[2]) + [1, 0, 0, 0, 1, 0, 0, 0, 1], **({"parent": b[1]} if b[1] else {"part": part["name"]}))
                  for n, b in zip(names, bones)]
    os.makedirs(a.out, exist_ok=True)
    json.dump(d, open(f"{a.out}/Monsters.{spec['MODEL']}.json", "w"), separators=(",", ":"))
    count = (W.argmax(1)[:, None] == np.arange(len(names))).sum(0)
    print(f"{spec['MODEL']}: {len(names)} bones, {len(P)} vertices;", ", ".join(f"{n} {c}" for n, c in zip(names, count)))
    if a.view:
        view(a.view, P, F, W, bones)
    if a.dump:
        json.dump({"model": spec["MODEL"], "source": "tools/anim/rigskin", "units": "studs", "size": part["size"],
                   "bones": [{"name": b[0], "parent": b[1], "head": r(b[2]), "tail": r(b[3])} for b in bones]},
                  open(a.dump, "w"), indent=1)
    if a.fbx:
        fbx(a.fbx, d, part, P, F, W, bones)


main()
