"""Shared kit of the outfit "Rycerz Zmierzchu" (postac.rycerz_zmierzchu): skin weights, garment helpers, the atlas
painter glue (paint, property maps, AO bake, contact shadows), materials, renders and the clipping check.

Taken over from the Kapłan Świtu v4 kit (tools/postac/stroje/kaplan_switu_kit.py on zespol/postac/kaplan_switu-v4,
itself from the Astrolog v4 kit), fitted to body B v3 (tools/postac/cialo_b.py: shoulder pivot x 0.95, ankle -1.95,
soles -2.223, chest 1.65, waist 1.24). Added: the half-cape's bone chain (Cape1..Cape3, each segment pitched in walk
and run like Logic/ClothSway's folded panels) and renders on one Cycles thread (several agents render at once).
Module-level settings (CFG) are set by rycerz_zmierzchu.py before a build.

Blender axes like lclib: +Z up, the figure faces -Y, its left is +X; 1 unit = 1 stud.
"""

import math
import os

import bpy  # noqa: F401,I001
import bmesh
from mathutils import Matrix, Vector  # noqa: F401
from mathutils.bvhtree import BVHTree

import numpy as np
from PIL import Image, ImageDraw

import cialo_b
import lclib
import rycerz_zmierzchu_geo as G
import rycerz_zmierzchu_paint as P
from rycerz_zmierzchu_geo import Piece, X, Y, Z, ss, interp, lerp  # noqa: F401

ATLAS = 1024
SLOTS = ["velvet", "silk", "linen", "leather", "metal", "crystal", "thread", "gem"]
CFG = {"bg": "#E4DDCC", "glow": [], "shadow_prefixes": ("chain_", "clasp_"), "shadow_rims": (),
       "title_roblox": "", "receivers": ("L1_Alba", "L2_Szata")}

# knee -1.02, ankle -1.85, soles -2.123)


CAPE_BONES = []  # [(name, head, tail)] added by add_cape_bones (rycerz_zmierzchu.py)
CAPE_SWING = {"rest": (0.0, 0.0, 0.0), "walk": (8.0, 6.0, 6.0), "run": (22.0, 14.0, 12.0)}  # deg per segment


def add_cape_bones(body, chain):
    """A chain of cape bones (parent UpperTorso): chain = [(name, head, tail)], each the next one's parent."""
    arm = body.arm
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    parent = arm.data.edit_bones["UpperTorso"]
    for name, head, tail in chain:
        eb = arm.data.edit_bones.new(name)
        eb.head, eb.tail = head, tail
        eb.align_roll(Vector((0, -1, 0)))
        eb.parent = parent
        parent = eb
    bpy.ops.object.mode_set(mode="OBJECT")
    arm.select_set(False)
    CAPE_BONES[:] = chain


def swing_cape(body, name):
    """Pitches every cape segment back (round world X through its head): the lower ones trail further."""
    arm = body.arm
    for (bn, _, _), deg in zip(CAPE_BONES, CAPE_SWING.get(name, (0.0,) * len(CAPE_BONES))):
        if bn not in arm.pose.bones:
            continue
        b = arm.data.bones[bn]
        ax = (b.matrix_local.to_3x3().inverted() @ Vector((1, 0, 0))).normalized()
        arm.pose.bones[bn].matrix_basis = Matrix.Rotation(math.radians(deg), 4, ax)
    bpy.context.view_layer.update()


def set_pose(body, name):
    """lclib poses + "run": a running stride (thigh +-46 deg, knees 62/22, arms +-42 with bent elbows); the cape's
    segments swing back by CAPE_SWING."""
    if name != "run":
        body.pose(name)
        swing_cape(body, name)
        return
    body.pose("rest")
    arm = body.arm

    def rot(bone, axis, deg):
        b = arm.data.bones[bone]
        ax = (b.matrix_local.to_3x3().inverted() @ Vector(axis)).normalized()
        arm.pose.bones[bone].matrix_basis = Matrix.Rotation(math.radians(deg), 4, ax)
    rot("LeftUpperLeg", (1, 0, 0), -46)
    rot("LeftLowerLeg", (1, 0, 0), 22)
    rot("RightUpperLeg", (1, 0, 0), 34)
    rot("RightLowerLeg", (1, 0, 0), 62)
    rot("LeftUpperArm", (1, 0, 0), 42)
    rot("LeftLowerArm", (1, 0, 0), -40)
    rot("RightUpperArm", (1, 0, 0), -42)
    rot("RightLowerArm", (1, 0, 0), -50)
    bpy.context.view_layer.update()
    swing_cape(body, "run")


def w_trunk(p, band=0.30, lower=0.5, hips=(-0.40, 0.10)):
    z, x = p.z, p.x
    w = {}
    up = ss(0.32, 0.64, z)
    if up > 0:
        w["UpperTorso"] = up
    hip = (1 - up) * ss(hips[0], hips[1], z)
    if hip > 0:
        w["LowerTorso"] = hip
    legs = 1 - up - hip
    if legs > 1e-4:
        left = ss(-band, band, x)
        lo = ss(-0.80, -1.45, z) * lower
        for side, k in (("Left", left), ("Right", 1 - left)):
            if k > 0:
                w[side + "UpperLeg"] = legs * k * (1 - lo)
                w[side + "LowerLeg"] = legs * k * lo
    return w


def w_arm(side):
    def f(p):
        lower = ss(0.98, 0.62, p.z)
        w = {side + "UpperArm": 1 - lower, side + "LowerArm": lower}
        sh = ss(1.44, 1.70, p.z) * (1 - ss(0.84, 1.06, abs(p.x))) * 0.45
        if sh > 0:
            w = {k: v * (1 - sh) for k, v in w.items()}
            w["UpperTorso"] = sh
        return w
    return f


def w_leg(side):
    def f(p):
        up = ss(-0.10, 0.18, p.z)
        lo = ss(-0.88, -1.16, p.z)
        w = {side + "UpperLeg": (1 - up) * (1 - lo), side + "LowerLeg": (1 - up) * lo}
        if up > 0:
            w["LowerTorso"] = up
        return w
    return f


def w_foot(side):
    def f(p):
        k = ss(-1.84, -2.00, p.z)  # body B v3: ankle -1.95
        return {side + "Foot": k, side + "LowerLeg": 1 - k}
    return f


def w_shoulders(share=0.6, z0=1.78, z1=1.38, x0=0.64, x1=1.08, base=None):
    """Mantelet / cowl / cloak: the UpperTorso, the sides over the arms partly with the upper arm."""
    def f(p):
        k = ss(x0, x1, abs(p.x)) * ss(z0, z1, p.z) * share
        w = dict(base(p)) if base else {"UpperTorso": 1.0}
        w = {b: v * (1 - k) for b, v in w.items()}
        if k > 0:
            w[("Left" if p.x > 0 else "Right") + "UpperArm"] = k
        return w
    return f


def w_head(p):
    k = ss(1.90, 2.10, p.z)
    return {"Head": k, "UpperTorso": 1 - k}


def w_fixed(w):
    return lambda p: w



def head_bvh(body):
    ob = body.parts["Head"]
    me = ob.data
    vs = [ob.matrix_world @ v.co for v in me.vertices]
    return BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in me.polygons])


def push_out_head(rows, bvh, margin, centre=Vector((0, 0, 2.54))):
    """Pushes points that are inside the head (or closer than margin) out along the ray from the head centre."""
    for row in rows:
        for k, p in enumerate(row):
            d = p - centre
            if d.length < 1e-6:
                continue
            dn = d.normalized()
            hit = bvh.ray_cast(centre, dn, 5.0)
            if hit[0] is None:
                continue
            h = (hit[0] - centre).length
            if d.length < h + margin:
                row[k] = centre + dn * (h + margin)
    return rows


def push_out_arms(rows, r=0.36, z0=0.10, z1=1.40, x=0.985):
    """Keeps points out of the sleeves (capsules round x = +-1.0)."""
    for row in rows:
        for k, p in enumerate(row):
            for sx in (x, -x):
                a = Vector((sx, 0, z0))
                b = Vector((sx, 0, z1))
                t = max(0.0, min(1.0, (p - a).dot(b - a) / (b - a).length_squared))
                q = a + (b - a) * t
                d = p - q
                if d.length < r:
                    n = d.normalized() if d.length > 1e-6 else Vector((sx, 0, 0))
                    row[k] = q + n * r
                    p = row[k]
    return rows


def fold_rows(rows, centres, amps, count, phase=0.0, edge_fade=0.0, second=0.35, closed=True):
    """Radial folds: every point pushed out from its row centre by amp * f(angle); returns (rows, fold values)."""
    out, F = [], []
    for row, c, amp in zip(rows, centres, amps):
        n = len(row)
        r2, f2 = [], []
        for i, p in enumerate(row):
            d = Vector((p.x - c.x, p.y - c.y, 0))
            ang = math.atan2(d.y, d.x)
            f = math.sin(count * ang + phase) * (1 - second) + math.sin((count * 0.6) * ang + 1.7 + phase) * second
            if edge_fade > 0 and not closed:
                e = min(i, n - 1 - i) / max(1, n - 1)
                f *= ss(0.0, edge_fade, e)
            f2.append(f if amp > 0 else 0.0)
            r2.append(p + d.normalized() * (amp * f) if d.length > 1e-6 else p.copy())
        out.append(r2)
        F.append(f2)
    return out, F


def chain_links(p0, p2, sag, link=0.085, name="chain", layer="L5_Ozdoby", weights="UpperTorso", wire=0.011):
    """Links along a quadratic curve from p0 to p2 with control point mid + sag; alternate 90 degree turns."""
    p1 = (p0 + p2) / 2 + sag
    pts = [((1 - t) ** 2) * p0 + 2 * (1 - t) * t * p1 + t * t * p2 for t in [i / 59.0 for i in range(60)]]
    length = sum((pts[k + 1] - pts[k]).length for k in range(59))
    n = max(2, int(round(length / link)))
    out = []
    cum = [0.0]
    for k in range(59):
        cum.append(cum[-1] + (pts[k + 1] - pts[k]).length)
    for m in range(n):
        s = (m + 0.5) * length / n
        k = int(np.searchsorted(cum, s)) - 1
        k = max(0, min(58, k))
        c = pts[k]
        t = (pts[k + 1] - pts[k]).normalized()
        u, v = G.frame(t)
        side = u if m % 2 == 0 else v
        path = []
        for q in range(6):
            a = 2 * math.pi * q / 6
            path.append(c + t * (math.cos(a) * link * 0.62) + side * (math.sin(a) * link * 0.36))
        rows = G.tube_rows(path, wire * 1.15, 3, True)
        out.append(Piece(f"{name}_{m}", layer, "metal", "brass", weights, rows=rows, closed=True, uvmode="norm",
                         share="chain_" + name.split("_")[0], inside=c))
    return out


def star_clasp(c, normal, r, name, layer="L5_Ozdoby", weights="UpperTorso", points=8):
    rot = G.mat_look(normal)
    v, f = G.prism(G.star_outline(points, r, r * 0.45), r * 0.35, c, rot, dome=r * 0.3)
    pcs = [Piece(name, layer, "metal", "brass", weights, verts=v, faces=f, inside=c)]
    # a crystal in the middle
    gem_rows = G.lathe(c - normal.normalized() * r * 0.2, normal, [(r * 0.26, 0.0), (r * 0.2, r * 0.18)], 6)
    pcs.append(Piece(name + "_gem", layer, "gem", "crystal", weights, rows=gem_rows, closed=True,
                     uvmode="norm", caps=(None, c - normal.normalized() * r * 0.2 + normal.normalized() * r * 0.3),
                     share="gems"))
    return pcs


def gem(c, axis, r, name, layer, weights, share="gems"):
    a = axis.normalized()
    rows = G.lathe(c, a, [(r, 0.0), (r * 0.8, r * 0.6)], 8)
    return Piece(name, layer, "gem", "crystal", weights, rows=rows, closed=True, uvmode="norm",
                 caps=(c - a * r * 0.7, c + a * r * 1.0), share=share)


# ---------------------------------------------------------------------------------------------------------------
# the garments




def hull_radius(pts2, t):
    """The radius of the convex hull of 2D points pts2 along the ray from the origin at angle t (radians)."""
    import itertools  # noqa: F401
    P2 = sorted(set((round(a, 5), round(b, 5)) for a, b in pts2))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for q in P2:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    for q in reversed(P2):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], q) <= 0:
            hi.pop()
        hi.append(q)
    hull = lo[:-1] + hi[:-1]
    d = (math.cos(t), math.sin(t))
    best = 0.0
    for k in range(len(hull)):
        a, b = hull[k], hull[(k + 1) % len(hull)]
        e = (b[0] - a[0], b[1] - a[1])
        den = d[0] * e[1] - d[1] * e[0]
        if abs(den) < 1e-9:
            continue
        r = (a[0] * e[1] - a[1] * e[0]) / den
        s_ = (a[0] * d[1] - a[1] * d[0]) / den
        if r > 0 and -1e-6 <= s_ <= 1 + 1e-6:
            best = max(best, r)
    return best




def grid_bvh(pcs):
    """A BVH of the grid pieces' surfaces (quads between their rows)."""
    vs, fs = [], []
    for p in pcs:
        if p.kind != "grid":
            continue
        R, C = len(p.rows), len(p.rows[0])
        base = len(vs)
        vs.extend(q for row in p.rows for q in row)
        segs = C if p.closed else C - 1
        for j in range(R - 1):
            for i in range(segs):
                fs.append((base + j * C + i, base + j * C + (i + 1) % C, base + (j + 1) * C + (i + 1) % C,
                           base + (j + 1) * C + i))
    return BVHTree.FromPolygons(vs, fs)




def scale_pieces(pcs, c, k):
    """Scales pieces about c by k (geometry, caps, inside points) and re-measures them."""
    def sc(q):
        return c + (q - c) * k if q is not None else None
    for p in pcs:
        if p.kind == "grid":
            p.rows = [[sc(q) for q in row] for row in p.rows]
            p.caps = tuple(sc(q) for q in p.caps)
        else:
            p.verts = [sc(q) for q in p.verts]
        p.inside = sc(p.inside)
        p.measure()
    return pcs




SLOT_STYLE = {"metal": "brass", "leather": "tube", "crystal": "crystal"}


def paint_atlas(pcs, sty, density):
    """Paints every piece's rectangle(s) into a 2048 canvas (2x) and returns a 1024 RGB float array."""
    big = np.zeros((ATLAS * P.S, ATLAS * P.S, 4), np.float32)
    big[..., :3] = P.hexf(CFG["bg"])
    done = set()
    for k, p in enumerate(pcs):
        for which in ("out", "in"):
            rect = p.rect if which == "out" else p.rect_in
            if rect is None or (which == "in" and not p.double):
                continue
            key = (rect, which)
            if key in done:
                continue
            done.add(key)
            x, y, w, h = [int(v * P.S) for v in rect]
            stname = p.style if which == "out" else p.double["style"]
            st = sty[stname]
            if p.kind == "grid":
                cv = P.Canvas(w, h, p.W, p.H, row_v=p.row_v if p.uvmode == "trap" else None,
                              row_len=p.row_len if p.uvmode == "trap" else None, closed=p.closed, seed=k * 7 + 1)
                if p.slots:
                    # banded piece (tube): each band painted with its own slot's style
                    layers = {}
                    for sl in set(p.slots):
                        c2 = P.Canvas(w, h, p.W, p.H, closed=p.closed, seed=k * 7 + 3)
                        P.paint_piece(c2, sty[SLOT_STYLE.get(sl, stname)] if sl != p.slot else st)
                        layers[sl] = c2.img
                    v_rows = [c / max(1e-6, p.col_cum[0][-1]) for c in p.col_cum[0]]
                    img = np.zeros_like(cv.img)
                    for j, sl in enumerate(p.slots):
                        m = (cv.V >= v_rows[j] - 1e-4) & (cv.V <= v_rows[j + 1] + 1e-4)
                        img = np.where(m[..., None], layers[sl], img)
                    cv.img = img
                    P.edge_light(cv, 0.15, 0.02)
                else:
                    P.paint_piece(cv, st, p.fold, p.row_v)
            else:
                cv = P.Canvas(w, h, p.W, p.H, closed=True, seed=k * 7 + 1)
                P.paint_piece(cv, st)
            tile = np.dstack([cv.img, cv.hgt])
            big[y:y + h, x:x + w] = tile
            # bleed: extend the rectangle's border by a few pixels (mip/bake margin)
            for b in range(1, 5 * P.S):
                if y - b >= 0:
                    big[y - b, x:x + w] = tile[0]
                if y + h - 1 + b < big.shape[0]:
                    big[y + h - 1 + b, x:x + w] = tile[-1]
            for b in range(1, 5 * P.S):
                if x - b >= 0:
                    big[max(0, y - 5 * P.S):y + h + 5 * P.S, x - b] = big[max(0, y - 5 * P.S):y + h + 5 * P.S, x]
                if x + w - 1 + b < big.shape[1]:
                    big[max(0, y - 5 * P.S):y + h + 5 * P.S, x + w - 1 + b] = \
                        big[max(0, y - 5 * P.S):y + h + 5 * P.S, x + w - 1]
    col, hgt = big[..., :3], big[..., 3]
    if np.abs(hgt).max() > 0:
        # v3: raised embroidery: light from the upper left on the soft height (a lit edge, a 1 px shadow)
        hs = blur(hgt, 1.6 * P.S / 2)
        gy, gx = np.gradient(hs)
        lit = np.clip(-(gx + gy) * 2.2, -0.45, 0.45)
        col = col * (1 + lit[..., None])
    im = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8), "RGB").resize((ATLAS, ATLAS), Image.LANCZOS)
    h1 = np.asarray(Image.fromarray(hgt.astype(np.float32), "F").resize((ATLAS, ATLAS), Image.BILINEAR))
    return np.asarray(im, dtype=np.float32) / 255.0, h1


def blur(a, sigma):
    """Separable Gaussian blur of a 2D float array."""
    r = max(1, int(math.ceil(sigma * 3)))
    x = np.arange(-r, r + 1, dtype=np.float32)
    k = np.exp(-(x / max(1e-3, sigma)) ** 2 / 2)
    k /= k.sum()
    pad = np.pad(a, r, mode="edge")
    t = sum(k[i] * pad[r:pad.shape[0] - r, i:i + a.shape[1]] for i in range(2 * r + 1))
    tp = np.pad(t, ((r, r), (0, 0)), mode="edge")
    return sum(k[i] * tp[i:i + a.shape[0], :] for i in range(2 * r + 1))


def normal_map(h, strength=6.0):
    """Tangent-space normal map (OpenGL, +Y up the UV v) from a height array in image rows (y down)."""
    hs = blur(h, 0.9)
    gy, gx = np.gradient(hs)
    nx, ny = -gx * strength, gy * strength  # image y runs down, v runs up
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx / ln * 0.5 + 0.5, ny / ln * 0.5 + 0.5, nz / ln * 0.5 + 0.5], axis=-1)


def to_image(name, arr, colorspace="sRGB"):
    h, w = arr.shape[:2]
    img = bpy.data.images.get(name) or bpy.data.images.new(name, w, h, alpha=False)
    if img.size[0] != w:
        img.scale(w, h)
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :3] = arr[::-1]
    img.pixels.foreach_set(rgba.ravel())
    img.colorspace_settings.name = colorspace
    img.update()
    return img


# per slot: (roughness, metallic, sheen, emissive)
SLOT_PROPS = {"velvet": (0.88, 0.0, 0.9, 0.0), "silk": (0.42, 0.0, 0.5, 0.0), "linen": (0.92, 0.0, 0.15, 0.0),
              "leather": (0.55, 0.0, 0.0, 0.0), "metal": (0.33, 0.92, 0.0, 0.0), "crystal": (0.08, 0.0, 0.0, 1.0),
              "thread": (0.45, 0.5, 0.2, 0.0), "gem": (0.1, 0.0, 0.0, 0.12)}
PROP_SIZE = 512
EMISSION = 0.0  # Roblox layered clothing: colour, normal, metalness, roughness only


def property_maps(pcs, objs):
    """The slots as maps (one material per layer): MR image (R sheen, G roughness, B metallic) and an emissive mask.
    Every piece's rectangle is filled with its slot (with a bleed), then every face is drawn in UV space with its own
    slot (banded pieces)."""
    S = PROP_SIZE
    k = S / ATLAS
    mr = Image.new("RGB", (S, S), (0, int(0.8 * 255), 0))
    em = Image.new("L", (S, S), 0)
    dm, de = ImageDraw.Draw(mr), ImageDraw.Draw(em)

    def col(slot):
        r, m, sh, e = SLOT_PROPS[slot]
        return (int(sh * 255), int(r * 255), int(m * 255)), int(e * 255)

    for p in pcs:
        for rect, slot in ((p.rect, p.slot), (p.rect_in, (p.double or {}).get("slot", p.slot))):
            if rect is None:
                continue
            x, y, w, h = rect
            c, e = col(slot)
            box = (int(x * k) - 2, int(y * k) - 2, int((x + w) * k) + 2, int((y + h) * k) + 2)
            dm.rectangle(box, fill=c)
            de.rectangle(box, fill=e)
    names = list(SLOT_PROPS)
    order = SLOTS
    for ob in objs:
        me = ob.data
        sl = [0] * len(me.polygons)
        me.attributes["slot"].data.foreach_get("value", sl)
        uv = me.uv_layers[0].data
        for poly, s_i in zip(me.polygons, sl):
            pts = [(uv[li].uv[0] * S, (1 - uv[li].uv[1]) * S) for li in poly.loop_indices]
            c, e = col(order[s_i])
            dm.polygon(pts, fill=c, outline=c)
            de.polygon(pts, fill=e, outline=e)
    del names
    return np.asarray(mr, dtype=np.float32) / 255.0, np.asarray(em, dtype=np.float32) / 255.0


def make_layer_materials(layers, atlas_img, mr_img, em_img, ao_img=None, nrm_img=None):
    """One material per layer: base colour = the atlas, roughness/metallic/sheen from the MR map, emission from the
    emissive map (none in the game: kept at 0)."""
    mats = {}
    for lname in layers:
        m = bpy.data.materials.new("Rycerz_" + lname)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = atlas_img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        mt = nt.nodes.new("ShaderNodeTexImage")
        mt.image = mr_img
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(mt.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
        nt.links.new(sep.outputs["Red"], bsdf.inputs["Sheen Weight"])
        bsdf.inputs["Sheen Roughness"].default_value = 0.35
        bsdf.inputs["Sheen Tint"].default_value = (0.6, 0.66, 0.95, 1)
        et = nt.nodes.new("ShaderNodeTexImage")
        et.image = em_img
        nt.links.new(et.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = EMISSION
        if nrm_img is not None:
            nt_ = nt.nodes.new("ShaderNodeTexImage")
            nt_.image = nrm_img
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.uv_map = "UVMap"
            nt.links.new(nt_.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        if ao_img is not None:
            ao = nt.nodes.new("ShaderNodeTexImage")
            ao.image = ao_img
            nt.nodes.active = ao
        m.diffuse_color = (0.2, 0.25, 0.4, 1)
        mats[lname] = m
    return mats


def bake_ao(objs, ao_img, samples=24):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 1
    sc.render.bake.margin = 6
    sc.render.bake.use_clear = True
    if sc.world is None:
        sc.world = bpy.data.worlds.new("bakeworld")
    sc.world.light_settings.distance = 0.35
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.bake(type="AO")


def contact_shadows(pcs, objs, density, size=ATLAS):
    """v4: painted contact shadows of the chains and the astrolabe on the linen and the robe: every chain link (and
    the dial's rim) casts along the key light (from the front, above) onto the L1/L2 layers; a soft dark blob is
    drawn at the hit's UV (sigma grows with the distance). Returns a 0..1 shadow map (multiply by 1 - map)."""
    dg = bpy.context.evaluated_depsgraph_get()
    recv = []
    for ob in objs:
        if ob.name not in CFG["receivers"]:
            continue
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        vs = [ev.matrix_world @ v.co for v in me.vertices]
        polys = [tuple(pl.vertices) for pl in me.polygons]
        uvl = me.uv_layers[0].data
        puv = [[Vector((uvl[li].uv[0], uvl[li].uv[1], 0.0)) for li in pl.loop_indices] for pl in me.polygons]
        recv.append((BVHTree.FromPolygons(vs, polys), vs, polys, puv))
        ev.to_mesh_clear()
    from mathutils.geometry import barycentric_transform, closest_point_on_tri

    def uv_at(rc, fi, q):
        _, vs, polys, puv = rc
        pv = [vs[k] for k in polys[fi]]
        best = None
        for t in range(1, len(pv) - 1):
            a, b, c = pv[0], pv[t], pv[t + 1]
            dd = (closest_point_on_tri(q, a, b, c) - q).length
            if best is None or dd < best[0]:
                best = (dd, barycentric_transform(q, a, b, c, puv[fi][0], puv[fi][t], puv[fi][t + 1]))
        return best[1]

    srcs = []  # (point, sigma studs, strength)
    for p in pcs:
        if p.name.startswith(CFG["shadow_prefixes"]) and p.inside is not None:
            srcs.append((p.inside, 0.024, 0.5))
        elif p.name in CFG["shadow_rims"]:
            for row in p.rows[::2]:
                srcs.append((sum(row, Vector()) / len(row), 0.05, 0.3))
    sh = np.zeros((size, size), np.float32)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    d = Vector((0, 1, -0.5)).normalized()
    for q, sig, k in srcs:
        best = None
        for rc in recv:
            hit = rc[0].ray_cast(q, d, 0.6)
            if hit[0] is not None and (best is None or hit[3] < best[2]):
                best = (rc, hit, hit[3])
        if best is None:
            continue
        rc, hit, dist = best
        uv = uv_at(rc, hit[2], hit[0])
        cx, cy = uv.x * size, (1 - uv.y) * size
        sp = max(1.5, (sig + 0.25 * dist) * density)
        r = int(sp * 3) + 1
        x0, x1 = max(0, int(cx) - r), min(size, int(cx) + r + 1)
        y0, y1 = max(0, int(cy) - r), min(size, int(cy) + r + 1)
        if x0 >= x1 or y0 >= y1:
            continue
        g = np.exp(-(((xx[y0:y1, x0:x1] - cx) ** 2 + (yy[y0:y1, x0:x1] - cy) ** 2) / (2 * sp * sp)))
        g *= k * max(0.0, 1 - dist / 0.6)
        sh[y0:y1, x0:x1] = np.maximum(sh[y0:y1, x0:x1], g)
    print(f"  contact shadows: {len(srcs)} sources")
    return sh


def read_image(img):
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(h, w, 4)[::-1, :, :3]


# ---------------------------------------------------------------------------------------------------------------
# renders


def setup_scene(res, samples=28):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.68, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.75
    sc.world = world

    def sun(name, d, col, energy, angle=0.05):
        ob = lclib.link(bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN")))
        ob.data.energy = energy
        ob.data.color = col
        ob.data.angle = angle
        ob.rotation_euler = (-Vector(d)).to_track_quat("-Z", "Y").to_euler()
        return ob

    # cool key from the front left above, warm candle-coloured light from the right side, cool rim from behind
    sun("Key", (0.55, -0.75, 0.75), (0.80, 0.87, 1.0), 3.4)
    sun("Warm", (-1.0, -0.15, 0.25), (1.0, 0.62, 0.32), 2.2)
    sun("Rim", (0.2, 1.0, 0.5), (0.6, 0.7, 1.0), 1.6)
    cam = lclib.link(bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 6.6
    sc.camera = cam
    return cam


def render_to(path):
    sc = bpy.context.scene
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = Image.open(path).convert("RGB")
    os.remove(path)
    return im


def shoot(cam, view, tmp, centre=Vector((0, 0, 0.65))):
    yaw = math.radians(lclib.VIEWS[view][0])
    d = Vector((math.sin(yaw), -math.cos(yaw), 0.18)).normalized()
    cam.location = centre + d * 12
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    return render_to(tmp)


def label(im, text):
    d = ImageDraw.Draw(im)
    d.text((8, 6), text, fill=(20, 24, 34))
    return im


def crystal_light(body=None):
    """Warm lights where the game puts a Neon part + PointLight (CFG["glow"]: [(position, energy)] or, v5, [(position,
    energy, bone)]: the light follows that bone in the posed renders). Not drawn in the Roblox-maps check render."""
    for k, g in enumerate(CFG["glow"]):
        pos, energy = g[0], g[1]
        ob = lclib.link(bpy.data.objects.new(f"glow_{k}", bpy.data.lights.new(f"glow_{k}", "POINT")))
        ob.data.energy = energy
        ob.data.color = (1.0, 0.74, 0.40)
        ob.data.shadow_soft_size = 0.08
        ob.location = pos
        if len(g) > 2 and body is not None and g[2] in body.arm.data.bones:
            bone = body.arm.data.bones[g[2]]
            ob.parent = body.arm
            ob.parent_type = "BONE"
            ob.parent_bone = g[2]
            # rest pose: the bone's tail frame (matrix_local + length along y) -> keep the world position
            tail = body.arm.matrix_world @ bone.matrix_local @ Matrix.Translation((0, bone.length, 0))
            ob.matrix_parent_inverse = tail.inverted()
            ob.location = pos


def sheet_render(body, out, name, title):
    cam = setup_scene((340, 500), 28)
    crystal_light(body)
    tmp = os.path.join(out, "_t.png")
    rows = []
    names = {"front": "przod", "three": "3/4", "side": "bok", "back": "tyl"}
    pl = {"rest": "spoczynek ", "walk": "chod ", "run": "bieg "}
    for pose in ("rest", "walk", "run"):
        set_pose(body, pose)
        row = []
        for v in ("front", "three", "side", "back"):
            row.append(label(shoot(cam, v, tmp), pl[pose] + names[v]))
        rows.append(row)
    set_pose(body, "rest")
    w, h = rows[0][0].size
    sheet = Image.new("RGB", (w * 4, h * len(rows) + 34), (34, 38, 48))
    for j, row in enumerate(rows):
        for i, im in enumerate(row):
            sheet.paste(im, (i * w, 34 + j * h))
    ImageDraw.Draw(sheet).text((10, 10), title, fill=(230, 226, 214))
    path = os.path.join(out, name)
    sheet.save(path)
    return path


def closeup_render(out, name, yaw=-38.0):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 900, 1000
    sc.cycles.samples = 32
    cam = sc.camera
    cam.data.type = "PERSP"
    cam.data.lens = 50
    tgt = Vector((0, -0.25, 1.35))
    y = math.radians(yaw)
    d = Vector((math.sin(y), -math.cos(y), 0.16)).normalized()
    cam.location = tgt + d * 6.3
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    path = os.path.join(out, name)
    render_to(path + ".tmp.png").save(path)
    return path


def player_render(body, out, name, yaw_deg=-30.0, label_text=None):
    """Roblox-like camera: FOV 70, 35 studs from the character, pitched 35 degrees down, on cobbles at dusk."""
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.cycles.samples = 24
    # ground
    me = bpy.data.meshes.new("ground")
    s = 90
    g = cialo_b.GROUND
    me.from_pydata([(-s, -s, g), (s, -s, g), (s, s, g), (-s, s, g)], [], [(0, 1, 2, 3)])
    gr = lclib.link(bpy.data.objects.new("ground", me))
    m = bpy.data.materials.new("cobble")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 0.3
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    vor.feature = "DISTANCE_TO_EDGE"
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.03, 0.03, 0.034, 1)
    ramp.color_ramp.elements[1].position = 0.06
    ramp.color_ramp.elements[1].color = (0.07, 0.068, 0.066, 1)
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    gr.data.materials.append(m)
    # a lantern's warm light nearby
    lamp = lclib.link(bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "POINT")))
    lamp.data.energy = 900
    lamp.data.color = (1.0, 0.7, 0.36)
    lamp.location = (-9, -4, 6)
    cam = sc.camera
    cam.data.type = "PERSP"
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle = math.radians(70)
    tgt = Vector((0, 0, 1.0))
    yaw, pitch = math.radians(yaw_deg), math.radians(35)
    d = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    cam.location = tgt + d * 35
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    set_pose(body, "walk")
    path = os.path.join(out, name)
    im = render_to(path + ".tmp.png")
    set_pose(body, "rest")
    # an inset: the figure's crop 3x (nearest, how big it is on screen)
    W, H = im.size
    cx, cy = W // 2, H // 2
    crop = im.crop((cx - 60, cy - 70, cx + 60, cy + 70)).resize((240, 280), Image.NEAREST)
    im.paste(crop, (W - 250, 10))
    ImageDraw.Draw(im).rectangle((W - 251, 9, W - 9, 291), outline=(230, 226, 214))
    ImageDraw.Draw(im).text((W - 246, 294), "wycinek x2", fill=(230, 226, 214))
    if label_text:
        ImageDraw.Draw(im).text((12, 10), label_text, fill=(230, 226, 214))
    im.save(path)
    lclib.remove([gr, lamp])
    return path


# ---------------------------------------------------------------------------------------------------------------


def silhouette_widths(objs):
    """Rest pose, front silhouette: the outfit's full width (studs) at the shoulders (z 1.30-1.75), the waist
    (0.40-0.60) and the hem (below -1.6)."""
    dg = bpy.context.evaluated_depsgraph_get()
    bands = {"barki": (1.30, 1.75), "talia": (0.40, 0.60), "dol": (-2.2, -1.6)}
    wmax = {k: 0.0 for k in bands}
    for ob in objs:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        for v in me.vertices:
            q = ev.matrix_world @ v.co
            for k, (z0, z1) in bands.items():
                if z0 <= q.z <= z1:
                    wmax[k] = max(wmax[k], abs(q.x))
        ev.to_mesh_clear()
    return {k: round(2 * v, 3) for k, v in wmax.items()}


def roblox_render(body, out, mats, name):
    """A check with only what a Roblox SurfaceAppearance has: colour, normal, roughness, metalness (no emission, no
    sheen, no crystal light), a plain sun + sky: front, 3/4, back at rest and 3/4 walking."""
    for m in mats.values():
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        for l in list(bsdf.inputs["Sheen Weight"].links) + list(bsdf.inputs["Emission Color"].links):
            nt.links.remove(l)
        bsdf.inputs["Sheen Weight"].default_value = 0.0
        bsdf.inputs["Emission Strength"].default_value = 0.0
    for ob in list(bpy.data.objects):
        if ob.type == "LIGHT":
            bpy.data.objects.remove(ob, do_unlink=True)
    cam = setup_scene((340, 500), 28)
    tmp = os.path.join(out, "_t.png")
    shots = []
    for pose, v, lab in (("rest", "front", "spoczynek przod"), ("rest", "three", "spoczynek 3/4"),
                         ("rest", "back", "spoczynek tyl"), ("walk", "three", "chod 3/4")):
        set_pose(body, pose)
        shots.append(label(shoot(cam, v, tmp), lab))
    set_pose(body, "rest")
    w, h = shots[0].size
    sheet = Image.new("RGB", (w * 4, h + 34), (34, 38, 48))
    for i, im in enumerate(shots):
        sheet.paste(im, (i * w, 34))
    ImageDraw.Draw(sheet).text((10, 10), CFG["title_roblox"], fill=(230, 226, 214))
    path = os.path.join(out, name)
    sheet.save(path)
    return path


def check_clipping(body, objs, poses=("rest", "walk", "run"), tol=0.012):
    """Counts outfit vertices inside the body (deformed, per pose) and prints the worst pieces. v3: a vertex is
    inside a body part when rays in 3 directions cross that part's surface an odd number of times (majority) and
    it lies deeper than tol under the surface (v2's nearest-face sign test counted false hits next to the body's
    open shells, e.g. the knee-length trouser hem)."""
    dirs = [Vector((0.31, 0.27, 0.91)).normalized(), Vector((-0.83, 0.42, -0.36)).normalized(),
            Vector((0.12, -0.95, 0.29)).normalized()]
    report = {}
    for pose in poses:
        set_pose(body, pose)
        dg = bpy.context.evaluated_depsgraph_get()
        parts = {}
        for name, ob in body.parts.items():
            if name == "Head":
                continue
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            bm = bmesh.new()
            bm.from_mesh(me)
            bm.transform(ev.matrix_world)
            lo = Vector([min(v.co[i] for v in bm.verts) for i in range(3)])
            hi = Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
            parts[name] = (BVHTree.FromBMesh(bm), lo, hi)
            bm.free()
            ev.to_mesh_clear()

        def crossings(bvh, p, d):
            n, o = 0, p.copy()
            for _ in range(16):
                hit = bvh.ray_cast(o, d, 8.0)
                if hit[0] is None:
                    break
                n += 1
                o = hit[0] + d * 1e-4
            return n

        for ob in objs:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            ranges = [(a, int(b), int(c)) for a, b, c in (r.split(",") for r in ob["piece_ranges"].split(";"))]
            for k, v in enumerate(me.vertices):
                p = ev.matrix_world @ v.co
                for pname, (bvh, lo, hi) in parts.items():
                    if any(p[i] < lo[i] - 1e-3 or p[i] > hi[i] + 1e-3 for i in range(3)):
                        continue
                    odd = sum(crossings(bvh, p, d) % 2 for d in dirs)
                    if odd < 2:
                        continue
                    loc, nrm, _, dist = bvh.find_nearest(p, 1.0)
                    if loc is None or dist < tol:
                        continue
                    piece = next((a for a, b, c in ranges if b <= k < c), "?")
                    key = (pose, piece, pname)
                    report[key] = report.get(key, 0) + 1
                    if os.environ.get("KS_CLIPPOS") and report[key] <= 3:
                        print("    at", key, tuple(round(c, 3) for c in p), "depth", round(dist, 3))
            ev.to_mesh_clear()
    set_pose(body, "rest")
    for key in sorted(report, key=lambda k: -report[k])[:40]:
        print("  CLIP", key, report[key])
    print("  CLIP total", sum(report.values()))
    return report




CLIP_DIRS = [Vector((0.31, 0.27, 0.91)).normalized(), Vector((-0.83, 0.42, -0.36)).normalized(),
             Vector((0.12, -0.95, 0.29)).normalized()]


def body_part_bvhs(body, names):
    """Rest-pose BVHs of body parts (for the garment fitting below)."""
    out = {}
    for n in names:
        ob = body.parts[n]
        vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
        out[n] = BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in ob.data.polygons])
    return out


def depth_inside(bvh, p):
    """How deep p lies inside a body part (0 when outside): ray parity (majority of 3) like check_clipping."""
    odd = 0
    for d in CLIP_DIRS:
        n, o = 0, p.copy()
        for _ in range(16):
            hit = bvh.ray_cast(o, d, 8.0)
            if hit[0] is None:
                break
            n += 1
            o = hit[0] + d * 1e-4
        odd += n % 2
    if odd < 2:
        return 0.0
    loc, _, _, dist = bvh.find_nearest(p, 1.0)
    return dist if loc is not None else 0.0


def pose_frames(body, names, poses=("rest", "walk", "run")):
    """v4: per pose the deformed BVHs of some body parts and the bones' deform matrices (rest -> pose), so a garment
    point can be tested in every pose before it is built (linear blend skinning like the armature modifier)."""
    arm = body.arm
    frames = []
    for pose in poses:
        set_pose(body, pose)
        dg = bpy.context.evaluated_depsgraph_get()
        bvhs = {}
        for n in names:
            ev = body.parts[n].evaluated_get(dg)
            me = ev.to_mesh()
            vs = [ev.matrix_world @ v.co for v in me.vertices]
            bvhs[n] = BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in me.polygons])
            ev.to_mesh_clear()
        mw = arm.matrix_world
        mats = {pb.name: mw @ pb.matrix @ pb.bone.matrix_local.inverted() @ mw.inverted() for pb in arm.pose.bones}
        frames.append((bvhs, mats))
    set_pose(body, "rest")
    return frames


def deform(q, w, mats):
    tot = sum(w.values())
    out = Vector((0, 0, 0))
    for b, v in w.items():
        out += (mats[b] @ q) * (v / tot)
    return out


def push_out_body(rows, frames, weights, out_dir, z_max=9.0, tol=0.008, reach=0.2, step=0.004):
    """v4: moves garment points that sit inside the body in any pose (frames from pose_frames, the piece's weight
    function) the shortest way out: candidates along out_dir (the sleeve's armpit: away from the torso) combined
    with a slide front/back (away from the row centre in y), until no part holds the deformed point deeper than tol
    in any pose. Where the arm and the torso overlap (body B's armpit) the point ends in the shallowest spot.
    Returns the number of moved points."""
    if isinstance(weights, str):
        weights = w_fixed({weights: 1.0})

    def cost(q):
        w = weights(q)
        return max(depth_inside(b, deform(q, w, mats)) for bvhs, mats in frames for b in bvhs.values())

    moved = 0
    for row in rows:
        cy = sum(q.y for q in row) / len(row)
        for k, p in enumerate(row):
            if p.z > z_max:
                continue
            c0 = cost(p)
            if c0 <= tol:
                continue
            sy = 1.0 if p.y >= cy else -1.0
            n = int(reach / step)
            od = out_dir(p) if callable(out_dir) else out_dir
            cands = sorted((p + od * (a * step) + Vector((0, sy * b * step, 0))
                            for a in range(n + 1) for b in range(0, n + 1, 2)), key=lambda q: (q - p).length)
            best, best_c = p, c0
            for q in cands[1:]:
                cq = cost(q)
                if cq <= tol:
                    best, best_c = q, cq
                    break
                if cq < best_c - 1e-4:
                    best, best_c = q, cq
            row[k] = best
            moved += 1
    return moved
