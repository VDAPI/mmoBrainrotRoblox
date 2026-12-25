"""The weapon forge: one theme (motywy/<id>.py) -> its 24 held items as meshes with one shared painted atlas.

    python3 tools/weapons/forge/build.py m025 --out OUT [--only sword1h,bow] [--size 1024] [--fast]

A theme module has MATS (mats.py makers), TIER (item tier) or IDS ({type: item id}) and one function per item type that
returns a geo.Mesh in the Grip frame (studs, the palm at the origin). Writes to OUT:
  <pack>.glb            the items' meshes named after them and their ornaments (<item>_r2 .. _r5, ozdoby.py), one material (Import 3D, tools/studio/import_weapons.luau)
  <pack>_color/normal/mr.png   the atlas (inside the .glb too)
  <pack>.json           length, grip, hold of each item (Data/WeaponModels) and triangle counts
  <pack>_plansza.jpg    the finished models beside their icons (from the baked atlas: what the game shows)
--fast draws only the board, straight from the painters (seconds; <pack>_szkic.jpg). --only = some items, board only.
"""
import argparse
import importlib
import json
import math
import os
import sys

import bpy
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [HERE, os.path.join(HERE, "motywy")]
import geo  # noqa: E402
import mats  # noqa: E402
import ozdoby  # noqa: E402

TYPES = ("sword1h saber1h axe1h mace1h flail1h scepter wand sword2h axe2h hammer2h spear2h staff runestaff holystaff shortbow bow "
         "longbow crossbow heavycrossbow shield quiver tome orb relic").split()
OFFHAND = {"shield", "quiver", "tome", "orb", "relic"}
# today's lengths (studs along Y) and grip shares: WeaponLooks.assets
SIZE = {"sword1h": (3.6, 0.17), "saber1h": (3.5, 0.13), "axe1h": (2.6, 0.15), "mace1h": (2.65, 0.15), "flail1h": (2.5, 0.12),
        "scepter": (2.4, 0.18), "wand": (1.8, 0.2), "sword2h": (5.2, 0.2), "axe2h": (4.25, 0.18), "hammer2h": (4.3, 0.15),
        "spear2h": (5.8, 0.3), "staff": (5.8, 0.35), "runestaff": (6.0, 0.35), "holystaff": (5.75, 0.35), "shortbow": (3.3, 0.5),
        "bow": (4.1, 0.5), "longbow": (5.1, 0.5), "crossbow": (2.2, 0.3), "heavycrossbow": (2.75, 0.3), "shield": (2.2, 0.5),
        "quiver": (2.5, 0.5), "tome": (1.1, 0.5), "orb": (0.8, 0.5), "relic": (1.1, 0.5)}
MAX_TRIS = 4500


def measure(kind, m):
    lo, hi = m.box()
    L = float(hi[1] - lo[1])
    c = (lo + hi) / 2
    row = {"length": round(L, 2), "tris": m.tris(), "size": [round(float(q), 2) for q in hi - lo]}
    if kind in OFFHAND:
        row["grip"] = 0.5
    else:
        row["grip"] = round(float(-lo[1] / L), 3)
        row["hold"] = [round(float(-c[0] / L), 3), round(float(-c[2] / L), 3)]
    return row


def check(kind, row):
    want, grip = SIZE[kind]
    bad = []
    if not 0.86 <= row["length"] / want <= 1.16:
        bad.append(f"dlugosc {row['length']} (ma byc ok. {want})")
    if abs(row["grip"] - grip) > 0.09:
        bad.append(f"grip {row['grip']} (ma byc ok. {grip})")
    if any(abs(q) > 0.19 for q in row.get("hold", [])):
        bad.append(f"hold {row['hold']} (najwyzej 0.19)")
    if row["tris"] > MAX_TRIS:
        bad.append(f"{row['tris']} trojkatow (najwyzej {MAX_TRIS})")
    return bad


def orphans(meshes):
    """Copies whose original (the piece that carries the painting) is in no mesh: {name: [materials]}."""
    have = {c for _, m in meshes for c, t in zip(m.C, m.T) if not t}
    out = {}
    for n, m in meshes:
        lost = {m.M[i] for i, c in enumerate(m.C) if c not in have}
        if lost:
            out[n] = sorted(lost)
    return out


def inside_out(m):
    """Closed pieces whose faces look inwards: Blender shows them, Roblox draws holes. Returns [(material, triangles)]."""
    key = {}
    same = [key.setdefault(tuple(np.round(p, 5)), len(key)) for p in m.V]
    up = list(range(len(key)))

    def root(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    for f in m.F:
        for a in f[1:]:
            up[root(same[a])] = root(same[f[0]])
    parts = {}
    for i, f in enumerate(m.F):
        parts.setdefault(root(same[f[0]]), []).append(i)
    bad = []
    for fs in parts.values():
        edges, vol, tris, turns = {}, 0.0, 0, {}
        c = m.V[m.F[fs[0]][0]]
        for i in fs:
            f = m.F[i]
            for a, b in zip(f, f[1:] + f[:1]):
                e = tuple(sorted((same[a], same[b])))
                edges[e] = edges.get(e, 0) + 1
                turns[e] = turns.get(e, 0) + (1 if same[a] < same[b] else -1)
            for a, b in zip(f[1:], f[2:]):
                vol += float(np.dot(np.cross(m.V[f[0]] - c, m.V[a] - c), m.V[b] - c))
                tris += 1
        if vol < -1e-7 and sum(n % 2 for n in edges.values()) <= 0.2 * len(edges):
            bad.append((m.M[fs[0]], tris))
        elif sum(abs(turns[e]) == 2 for e, n in edges.items() if n == 2) > 0.1 * len(edges):
            bad.append((m.M[fs[0]], tris, "czesc scian"))
    return bad


# ------------------------------------------------------------------------------------------------ atlas

# pixels per stud of a material against the others: what the eye rests on gets more
DENSITY = {"wood": 0.55, "leather": 0.6, "fur": 0.55, "cloth": 0.75, "paper": 0.35, "gem": 1.25, "metal": 1.05, "scales": 1.0}


def weigh(meshes, specs):
    """Scales the charts by their material's DENSITY (or `density` in its MATS row): returns {chart: factor}."""
    out = {}
    for m in meshes:
        for i in range(len(m.F)):
            s = specs[m.M[i]]
            k = s.get("density", DENSITY.get(s["kind"], 0.9))
            out[m.C[i]] = max(out.get(m.C[i], 0), k)
    return out


def pack(meshes, size, weight):
    """Places every chart on the atlas; returns {chart: (x, y, w, h, turned, min u, min v)} and pixels per stud."""
    boxes = {}
    for m in meshes:
        for i in range(len(m.F)):
            if m.T[i]:
                continue
            u = np.array(m.UV[i])
            a, b = u.min(0), u.max(0)
            if m.C[i] in boxes:
                p, q = boxes[m.C[i]]
                boxes[m.C[i]] = np.minimum(p, a), np.maximum(q, b)
            else:
                boxes[m.C[i]] = a, b
    pad = 3 * size / 1024
    items = []
    for c, (a, b) in boxes.items():
        w, h = (b - a) * weight[c]
        t = w > h
        items.append((c, max(w, h), min(w, h), t, a))
    items.sort(key=lambda q: (-q[1], -q[2]))

    def attempt(d):
        # skyline, bottom-left
        sky = [(0, 0, size)]
        out = {}
        for c, h, w, t, a in items:
            pw, ph = max(3.0, w * d) + 2 * pad, max(3.0, h * d) + 2 * pad
            best = None
            for i, (x, y, _) in enumerate(sky):
                if x + pw > size:
                    continue
                top, k, left = y, i, pw
                while left > 1e-6 and k < len(sky):
                    top = max(top, sky[k][1])
                    left -= sky[k][2]
                    k += 1
                if top + ph <= size and (best is None or (top, x) < best[:2]):
                    best = (top, x)
            if best is None:
                return None
            y, x = best
            out[c] = (x + pad, y + pad, w * d, h * d, t, a[0], a[1])
            new = []
            for sx, sy, sw in sky:
                if sx + sw <= x + 1e-6 or sx >= x + pw - 1e-6:
                    new.append((sx, sy, sw))
                    continue
                if sx < x:
                    new.append((sx, sy, x - sx))
                if sx + sw > x + pw:
                    new.append((x + pw, sy, sx + sw - x - pw))
            new.append((x, y + ph, pw))
            sky = sorted(new)
        return out
    lo, hi, good = 5.0, 600.0 * size / 1024, None
    for _ in range(12):
        mid = (lo + hi) / 2
        r = attempt(mid)
        if r:
            lo, good = mid, (r, mid)
        else:
            hi = mid
    return good


def to_object(name, m, places, d, size, shift, matlist, spread, weight=None):
    """The Mesh as a Blender object: (x, y, z) of the Grip frame -> (x, -z, y); UV maps "atlas" and "src"."""
    me = bpy.data.meshes.new(name)
    V = np.stack([m.V[:, 0], -m.V[:, 2], m.V[:, 1]], 1) + np.array(spread)
    me.from_pydata(V.tolist(), [], m.F)
    uv = me.uv_layers.new(name="atlas")
    src = me.uv_layers.new(name="src")
    ea = me.attributes.new("e", "FLOAT", "CORNER")
    names = [q.name for q in matlist]
    for q in matlist:
        me.materials.append(q)
    l = 0
    for i, f in enumerate(m.F):
        me.polygons[i].material_index = names.index(m.M[i])
        me.polygons[i].use_smooth = m.S[i]
        c = m.C[i]
        if places and c not in places:
            raise SystemExit(f"{name}: a copy without its original (use the first mesh of copies / mirror as it is)")
        off = ((c * 7.31) % 13, (c * 3.77) % 17)
        for j in range(len(f)):
            u, v = m.UV[i][j]
            src.data[l].uv = (u + off[0], v + off[1])
            ea.data[l].value = m.E[i][j]
            if places:
                x, y, w, h, t, a, b = places[c]
                p, q = (u - a) * d * weight[c], (v - b) * d * weight[c]
                if t:
                    p, q = q, h - p
                uv.data[l].uv = ((x + min(max(p, 0), w)) / size + (shift if m.T[i] else 0), (y + min(max(q, 0), h)) / size)
            l += 1
    me.set_sharp_from_angle(angle=math.radians(42))
    me.uv_layers.active = uv
    ob = bpy.data.objects.new(name, me)
    ob["k"] = 1.0
    bpy.context.scene.collection.objects.link(ob)
    return ob


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.render.threads_mode = "FIXED"
    s.render.threads = int(os.environ.get("FORGE_THREADS", "4"))
    s.view_settings.view_transform = "Standard"
    return s


def bake(ob, matlist, size, out):
    s = bpy.context.scene
    s.cycles.samples = 12
    s.cycles.use_denoising = False
    s.render.bake.margin = 6
    s.render.bake.margin_type = "EXTEND"
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    res = {}
    for which, kind in (("colour", "EMIT"), ("data", "EMIT"), ("real", "NORMAL")):
        im = bpy.data.images.new(which, size, size, float_buffer=False)
        if which != "colour":
            im.colorspace_settings.name = "Non-Color"
        im.generated_color = (0.5, 0.5, 1, 1) if which == "real" else (0.12, 0.12, 0.14, 1)
        for m in matlist:
            mats.use(m, which)
            n = m.node_tree.nodes.new("ShaderNodeTexImage")
            n.image = im
            m.node_tree.nodes.active = n
        s.cycles.samples = {"colour": 10, "data": 1, "real": 6}[which]
        bpy.ops.object.bake(type=kind, use_clear=False)
        px = np.array(im.pixels[:], np.float32).reshape(size, size, 4)[::-1, :, :3]
        res[which] = Image.fromarray((np.clip(px, 0, 1) * 255 + 0.5).astype(np.uint8))
        res[which].save(f"{out}_{ {'colour': 'color', 'data': 'mr', 'real': 'normal'}[which]}.png")
    return res


def final_material(out):
    m = bpy.data.materials.new("bron")
    m.use_nodes = True
    t = m.node_tree
    p = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")

    def tex(k, data):
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.abspath(f"{out}_{k}.png"))
        if data:
            n.image.colorspace_settings.name = "Non-Color"
        return n
    c, mr, no = tex("color", 0), tex("mr", 1), tex("normal", 1)
    t.links.new(c.outputs[0], p.inputs["Base Color"])
    sep = t.nodes.new("ShaderNodeSeparateColor")
    t.links.new(mr.outputs[0], sep.inputs[0])
    t.links.new(sep.outputs[1], p.inputs["Roughness"])
    t.links.new(sep.outputs[2], p.inputs["Metallic"])
    nm = t.nodes.new("ShaderNodeNormalMap")
    t.links.new(no.outputs[0], nm.inputs["Color"])
    t.links.new(nm.outputs[0], p.inputs["Normal"])
    return m


# ------------------------------------------------------------------------------------------------ boards

def icon(theme, kind, px):
    ids = getattr(theme, "IDS", None)
    names = [f"art/icons/src/uniq/{ids[kind]}.png"] if ids and kind in ids else []
    names.append(f"art/icons/src/eq/{kind}@{getattr(theme, 'TIER', 100)}.png")
    for n in names:
        p = os.path.join(REPO, n)
        if os.path.exists(p):
            return Image.open(p).convert("RGBA").resize((px, px), Image.LANCZOS)
    return Image.new("RGBA", (px, px))


def view(kind, m):
    """The model turned as its icon lies: a matrix for the grip frame -> (right, up, to the viewer)."""
    if kind == "shield":
        return geo.rot(y=-90 + 22)
    if kind == "holystaff":  # its emblem looks forwards
        return geo.rot(z=-45) @ geo.rot(y=-62)
    if kind in ("tome",):
        return geo.rot(x=8, y=-28)
    if kind in ("orb", "relic"):
        return geo.rot(x=10, y=-90 + 25)
    if kind == "quiver":
        return geo.rot(z=-14) @ geo.rot(y=-30)
    if kind in ("crossbow", "heavycrossbow"):
        # seen from above and behind: +Y up-right, +X to the viewer
        return geo.rot(z=-42) @ geo.rot(x=-28) @ geo.rot(y=-90)
    return geo.rot(z=-45) @ geo.rot(y=-20)


def board(objs, theme, path, title, px=360, samples=8, cols=None, together=1):
    """Every object in its cell (the icon small in the corner) + a strip as from the player's camera."""
    s = bpy.context.scene
    n = len(objs)
    cols = cols or (6 if n > 3 else n)
    rows = math.ceil(n / cols)
    if n <= 3:
        px, samples = (900 if n == 1 else 640), 16
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    s.collection.objects.link(cam)
    s.camera = cam
    cam.data.type = "ORTHO"
    cam.data.clip_end = 500
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    # a sky with a bright band, so polished steel has something to show
    t = w.node_tree
    tc = t.nodes.new("ShaderNodeTexCoord")
    sx = t.nodes.new("ShaderNodeSeparateXYZ")
    ramp = t.nodes.new("ShaderNodeValToRGB")
    t.links.new(tc.outputs["Generated"], sx.inputs[0])
    mp = t.nodes.new("ShaderNodeMapRange")
    mp.inputs[1].default_value, mp.inputs[2].default_value = -1, 1
    t.links.new(sx.outputs[1], mp.inputs[0])
    t.links.new(mp.outputs[0], ramp.inputs[0])
    ramp.color_ramp.elements[0].color = (0.10, 0.10, 0.12, 1)
    ramp.color_ramp.elements[1].color = (0.45, 0.52, 0.66, 1)
    q = ramp.color_ramp.elements.new(0.62)
    q.color = (0.62, 0.68, 0.80, 1)
    bg = next(a for a in t.nodes if a.type == "BACKGROUND")
    t.links.new(ramp.outputs[0], bg.inputs[0])
    for e, r, c, st in (((0.9, 0.5, 0.35), 0, (1, 0.95, 0.88), 2.3), ((-0.9, 0.6, -0.4), 0, (0.6, 0.75, 1), 1.5)):
        l = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        l.data.energy, l.data.color, l.data.angle = st, c, 0.15
        from mathutils import Vector
        l.rotation_euler = Vector((e[0] * -1, e[1], 0.9)).to_track_quat("Z", "Y").to_euler()
        s.collection.objects.link(l)
    # `together` neighbours are drawn to one scale (the rarities of one item)
    spans = []
    for kind, ob, m in objs:
        P = m.V @ view(kind, m).T
        spans.append(max((P.max(0) - P.min(0))[:2]))
    spans = [max(spans[i // together * together:(i // together + 1) * together]) for i in range(n)]
    cell = 1.0
    for i, (kind, ob, m) in enumerate(objs):
        R = view(kind, m)
        P = m.V @ R.T
        a, b = P.min(0), P.max(0)
        k = 0.90 / spans[i]
        c = (a + b) / 2
        # grip frame -> screen (x right, y up, z to the viewer): the camera looks down Blender's -Z
        from mathutils import Matrix
        M = np.eye(4)
        G2 = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])  # blender (x, -z, y) back to the grip frame
        M[:3, :3] = k * R @ G2
        at = np.array([(i % cols + 0.5) * cell, -(i // cols + 0.5) * cell, 0]) - k * c
        M[:3, 3] = at
        ob.matrix_world = Matrix(M.tolist())
        if "k" in ob:
            ob["k"] = float(k)
    W, H = cols * px, rows * px
    s.render.resolution_x, s.render.resolution_y = W, H
    s.render.film_transparent = True
    cam.data.ortho_scale = max(cols, rows) * cell
    cam.location = (cols * cell / 2, -rows * cell / 2, 50)
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 2
    s.render.filepath = path + ".tmp.png"
    s.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    im = Image.open(path + ".tmp.png").convert("RGBA")
    os.remove(path + ".tmp.png")
    bgd = Image.new("RGBA", im.size, (70, 74, 84, 255))
    bgd.alpha_composite(im)
    d = ImageDraw.Draw(bgd)
    small = px // 4 if n > 3 else px // 3
    for i, (kind, ob, m) in enumerate(objs):
        x, y = i % cols * px, i // cols * px
        bgd.alpha_composite(icon(theme, kind, small), (x + px - small - 2, y + px - small - 2))
        # its size from the player's camera (35 studs, 1080p: 22 px a stud)
        L = m.box()[1][1] - m.box()[0][1]
        q = im.crop((x, y, x + px, y + px))
        g = max(4, int(px / 0.90 * 0.9 * 0 + 22 * L / 0.90 * (0.75 if kind not in OFFHAND else 1)))
        q = q.resize((g, g), Image.LANCZOS)
        bgd.alpha_composite(q, (x + 4, y + 18))
        d.text((x + 6, y + 4), f"{kind}  {m.tris()}", fill=(255, 255, 255, 255))
    d.text((6, H - 14), title, fill=(255, 220, 120, 255))
    bgd.convert("RGB").save(path, quality=90)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("theme")
    p.add_argument("--out", required=True)
    p.add_argument("--only")
    p.add_argument("--size", type=int, default=1024)
    p.add_argument("--fast", action="store_true")
    p.add_argument("--again", action="store_true", help="keep the baked textures in OUT, write only the .glb and the board (the theme has not changed)")
    p.add_argument("--check", action="store_true", help="measure and check only, no pictures")
    p.add_argument("--rare", action="store_true", help="a board of --only items in all five rarities")
    a = p.parse_args(sys.argv[1:])
    theme = importlib.import_module(a.theme)
    os.makedirs(a.out, exist_ok=True)
    name = f"weapons_{a.theme}"
    out = os.path.join(a.out, name)
    kinds = [k for k in getattr(theme, "ORDER", TYPES) if hasattr(theme, k)]
    if a.only:
        kinds = [k for k in kinds if k in a.only.split(",")]
    ids = getattr(theme, "IDS", None) or {k: f"{k}_{theme.TIER}" for k in kinds}
    base = getattr(theme, "BASE", {})  # item function -> its type, when they differ (boss items)
    # stand-ins (laki.py): models that live only in Roblox; just their ornaments are made and told
    proxy = getattr(theme, "PROXY", False)
    ms, rows, wrong = [], {}, 0
    for k in kinds:
        t = base.get(k, k)
        m = getattr(theme, k)()
        lost = set(m.M) - set(theme.MATS)
        if lost:
            raise SystemExit(f"{k}: materials not in MATS: {lost}")
        ms.append(m)
        rows[ids[k]] = measure(t, m)
        bad = [] if proxy else check(t, rows[ids[k]])
        wrong += len(bad)
        print(f"{ids[k]:22} {rows[ids[k]]}" + ("   !! " + "; ".join(bad) if bad else ""), flush=True)
    dressed = {}
    if hasattr(theme, "MOTIF"):
        for k, m in zip(kinds, ms):
            t = base.get(k, k)
            rows[ids[k]]["work"] = ozdoby.work(t, m, theme.SPOTS.get(k, {}))
            dressed[k] = ozdoby.dress(t, m, theme)
            # the game puts the middle of an off-hand's box in its place: everything is told from there
            mid = sum(m.box()) / 2 if t in OFFHAND else np.zeros(3)
            for end in ("from", "to"):
                rows[ids[k]]["work"][end] = [round(float(p - q), 2) + 0.0 for p, q in zip(rows[ids[k]]["work"][end], mid)]
            rows[ids[k]]["ornament"] = {}
            for r, q in dressed[k].items():
                lo, hi = q.box()
                rows[ids[k]]["ornament"][r] = {"at": [round(float(v), 3) + 0.0 for v in (lo + hi) / 2 - mid], "length": round(float(hi[1] - lo[1]), 3), "tris": q.tris()}
            tr = {r: q.tris() for r, q in dressed[k].items()}
            fat = {r: n for r, n in tr.items() if n > ozdoby.MAX_TRIS}
            wrong += len(fat)
            print(f"{ids[k]:22} ozdoby {tr}" + (f"   !! za duzo trojkatow {fat}" if fat else ""), flush=True)
    if proxy:
        rows = {i: {"work": q["work"], "ornament": q["ornament"]} for i, q in rows.items()}
    whole = ([] if proxy else [(ids[k], m) for k, m in zip(kinds, ms)]) + [(f"{ids[k]}_r{r}", q) for k in kinds for r, q in dressed.get(k, {}).items()]
    for n, m in whole:
        for what in inside_out(m):
            wrong += 1
            print(f"{n}: wywrocona bryla {what}", flush=True)
    if not a.only:
        for n, what in orphans(whole).items():
            wrong += 1
            print(f"{n}: kopia bez oryginalu {what}", flush=True)
    if not a.only:
        json.dump({"pack": name, "items": rows}, open(out + ".json", "w"), indent=1)
    if a.check:
        print(f"{wrong} problems")
        return
    s = reset()
    matlist = [mats.build(n, q) for n, q in theme.MATS.items()]
    if a.rare:
        obs = []
        for k, m in zip(kinds, ms):
            t = base.get(k, k)
            for r in (1, *ozdoby.LEVELS):
                q = m.copy() if r == 1 else geo.join(m.copy(), dressed[k][r])
                obs.append((t, to_object(f"{k}{r}", q, None, 1, 1, 0, matlist, (0, 0, 0)), q))
        for q in matlist:
            mats.use(q, "real")
        tag = "_".join(kinds) if len(kinds) <= 6 else "wszystkie"
        board(obs, theme, f"{out}_rzadkosc_{tag}.jpg", a.theme, cols=5, px=300, together=5)
        print("board", f"{out}_rzadkosc_{tag}.jpg")
        return
    if a.fast or a.only:
        obs = [to_object(ids[k], m, None, 1, 1, 0, matlist, (0, 0, 0)) for k, m in zip(kinds, ms)]
        for q in matlist:
            mats.use(q, "real")
        tag = "_" + "_".join(kinds) if a.only and len(kinds) <= 3 else ""
        board([(base.get(k, k), o, m) for k, o, m in zip(kinds, obs, ms)], theme, f"{out}_szkic{tag}.jpg", a.theme)
        print("board", f"{out}_szkic{tag}.jpg")
        return
    # the ornaments go to the same atlas and file, as <item>_r2 ... <item>_r5
    if proxy:
        ms = []
    names = [ids[k] for k in kinds][:len(ms)]
    plain = len(ms)
    for k in kinds:
        for r, q in dressed.get(k, {}).items():
            ms.append(q)
            names.append(f"{ids[k]}_r{r}")
    big = a.size * 2
    weight = weigh(ms, theme.MATS)
    got = pack(ms, big, weight)
    places, d = got
    print(f"atlas {a.size}: {d / 2:.0f} px per stud, {len(places)} charts", flush=True)
    if not a.again:
        obs = [to_object("b_" + n, m, places, d, big, 1.0, matlist, (i % 12 * 12, i // 12 * 12, 0), weight) for i, (n, m) in enumerate(zip(names, ms))]
        bpy.ops.object.select_all(action="DESELECT")
        for o in obs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        bpy.ops.object.join()
        maps = bake(obs[0], matlist, big, out)
        # baked at twice the size, kept at the size asked for (metal / roughness at half)
        for key, im in maps.items():
            f = {"colour": "color", "data": "mr", "real": "normal"}[key]
            q = a.size // 2 if key == "data" else a.size
            im.resize((q, q), Image.LANCZOS).save(f"{out}_{f}.png")
    s = reset()
    mat = final_material(out)
    mat.name = name
    obs = []
    for n, m in zip(names, ms):
        q = m.copy(twin=False)
        q.T = m.T
        q.M = [name] * len(m.F)
        o = to_object(n, q, places, d, big, 0.0, [mat], (0, 0, 0), weight)
        o.data.uv_layers.remove(o.data.uv_layers["src"])
        o.data.attributes.remove(o.data.attributes["e"])
        del o["k"]
        obs.append(o)
    # Studio names an import after this marker (tools/studio/sort_imports.luau)
    me = bpy.data.meshes.new(name + "__ref")
    me.from_pydata([(0, 0, 0), (0.05, 0, 0), (0, 0.05, 0), (0, 0, 0.05)], [], [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)])
    ref = bpy.data.objects.new(name + "__ref", me)
    bpy.context.scene.collection.objects.link(ref)
    ref.hide_render = True
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=out + ".glb", export_format="GLB", use_selection=True, export_yup=True, export_tangents=False,
                              export_apply=False, export_animations=False, export_image_format="AUTO")
    json.dump({"pack": name, "items": rows}, open(out + ".json", "w"), indent=1)
    for o in obs[plain:]:
        o.hide_render = True
    if not proxy:
        board([(base.get(k, k), o, m) for k, o, m in zip(kinds, obs, ms)], theme, f"{out}_plansza.jpg", a.theme)
    print(f"{out}.glb {os.path.getsize(out + '.glb') // 1024} KB, {sum(m.tris() for m in ms)} triangles, {wrong} problems")


if __name__ == "__main__":
    main()
