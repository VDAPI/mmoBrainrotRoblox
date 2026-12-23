"""Shared pieces of the outfit "Wedrowiec zmierzchu" (postac.wedrowiec_zmierzchu): painter layers for cloth and leather,
small geometry helpers and the check renders (body sliders, weapons), copied from gwiezdny_mag_kit.py.
"""

import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "layered"))

import bpy  # noqa: E402,I001
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import numpy as np  # noqa: E402

from PIL import Image  # noqa: E402

import lclib  # noqa: E402
import uczen_akademii as U  # noqa: E402
import zelazny_lord_paint as ZP  # noqa: E402
from uczen_akademii import G, K, P, Piece, Y, Z, lerp  # noqa: E402

LINEN_D, STEEL_L, IRON = "#8E8574", "#B9BFC5", "#5C6066"

for _s in ("steel", "iron"):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
K.SLOT_PROPS["steel"] = (0.48, 0.45, 0.0, 0.0)
K.SLOT_PROPS["iron"] = (0.55, 0.60, 0.0, 0.0)

_paint_piece = P.paint_piece


def paint_piece(cv, st, fold=None, row_v=None):
    """The kit's painter plus kind "steel" (from the Iron Lord's paint module)."""
    if st.get("kind") != "steel":
        return _paint_piece(cv, st, fold, row_v)
    cv.relief = st.get("relief", 0.0)
    ZP.steel(cv, st["col"], st.get("rims", True), st.get("rim_col", STEEL_L), st.get("rim_w", 0.03),
             st.get("lames"), st.get("bright", 0.0), st.get("grime", 0.5), st.get("recess", 1.7))
    for layer in st.get("layers", []):
        layer(cv)


P.paint_piece = paint_piece


def noise(cv, cell, seed):
    return P.value_noise(cv.h, cv.w, max(3, cv.ppu * cell), np.random.default_rng(seed))


def mix(cv, m, col, shade=True):
    """Blends the image toward `col` by the mask m (0..1), keeping the painted light and dark."""
    c = P.hexf(col)[None, None, :]
    if shade:
        c = c * cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
    cv.img = cv.img * (1 - m[..., None]) + c * m[..., None]


def lay_grime(col="#4B4034", amount=0.4, height=0.5, seed=3, top=0.0):
    """Travel dirt climbing from the hem in tongues; top: sweat and rubbing at the upper edge."""
    def f(cv):
        n = noise(cv, 0.22, seed) * 0.6 + noise(cv, 0.07, seed + 1) * 0.4
        m = np.clip(1 - cv.sv / (height * (1 + 0.55 * n)), 0, 1) ** 1.3 * amount
        if top:
            m = np.maximum(m, np.clip(1 - (cv.H - cv.sv) / (0.16 * (1 + 0.5 * n)), 0, 1) * top)
        blot = np.clip((noise(cv, 0.35, seed + 2) - 0.45) * 2, 0, 1) * amount * 0.35
        mix(cv, np.clip(np.maximum(m, blot), 0, 1), col)
    return f


def lay_edge(col, width, amount=0.8, bottom=True, top=False, edges=True, stitch=None):
    """A bound edge: a strip of another cloth folded over it, with a shadow under it and a running stitch."""
    def f(cv):
        d = np.full_like(cv.sv, 9.0)
        if bottom:
            d = np.minimum(d, cv.sv)
        if top:
            d = np.minimum(d, cv.H - cv.sv)
        if edges and not cv.closed:
            d = np.minimum(d, np.clip(cv.edge, 0, None))
        m = (d < width).astype(np.float32)
        mix(cv, m * amount, col)
        cv.mul(1 - 0.30 * np.exp(-((d - width - 0.012) / 0.014) ** 2))
        cv.mul(1 + 0.16 * np.exp(-((d - width * 0.45) / (width * 0.3)) ** 2))
        cv.hgt = np.maximum(cv.hgt, m * 0.5)
        if stitch:
            run = np.where(cv.sv < width * 1.05, cv.su, cv.sv)
            s = (np.abs(d - width * 0.80) < 0.005) & (np.sin(run * 2 * math.pi / 0.050) > -0.1)
            mix(cv, s * 0.62, stitch, False)
    return f


def lay_hammer(seed=1, amount=0.10, size=0.075):
    """Hammer marks left on the plate: shallow facets, each with a lit and a dark side."""
    def f(cv):
        r = random.Random(seed)
        h = np.zeros((cv.h, cv.w), np.float32)
        for _ in range(int(cv.W * cv.H / size ** 2 * 1.1)):
            x, y, e = r.uniform(0, cv.w), r.uniform(0, cv.h), size * r.uniform(0.6, 1.15) * cv.ppu
            x0, x1, y0, y1 = max(0, int(x - e)), min(cv.w, int(x + e) + 1), max(0, int(y - e)), min(cv.h, int(y + e) + 1)
            if x0 >= x1 or y0 >= y1:
                continue
            yy, xx = np.mgrid[y0:y1, x0:x1]
            q = np.clip(1 - ((xx - x) ** 2 + (yy - y) ** 2) / (e * e), 0, 1)
            h[y0:y1, x0:x1] = np.minimum(h[y0:y1, x0:x1], -q)
        gy, gx = np.gradient(K.blur(h, 1.0))
        cv.mul(1 + np.clip((gx + gy) * cv.ppu * size * 0.35, -1, 1) * amount * 1.6)
        cv.hgt = cv.hgt + 2.2 * amount * h
    return f


def lay_rim(width=0.036, col="#A4AAB0"):
    """The rolled rim on the lower and open edges only (a dome has none at its top)."""
    def f(cv):
        d = np.minimum(cv.sv, np.clip(cv.edge, 0, None))
        t = np.clip(d / width, 0, 1)
        m = (d < width).astype(np.float32)
        cv.img = cv.img * (1 - m[..., None]) + P.hexf(col) * (0.72 + 0.5 * np.sin(np.pi * t))[..., None] * m[..., None]
        cv.mul(1 - 0.75 * np.exp(-((d - width) / 0.007) ** 2))
        cv.hgt = np.maximum(cv.hgt, m * 0.7 * np.sin(np.pi * t))
    return f


def lay_dent(su, sv, r, strength=1.0):
    """A dent hammered half back out: dark where it falls away from the light, a bright lower lip, a scratch."""
    def f(cv):
        dx, dy = (cv.su - su) / r, (cv.sv - sv) / (r * 0.85)
        q = np.sqrt(dx ** 2 + dy ** 2)
        inn = np.clip(1 - q, 0, 1)
        ring_ = np.exp(-((q - 0.95) / 0.16) ** 2)
        side = np.clip((dy + 0.3 * -dx) * 0.9, -1, 1)
        cv.mul(1 - strength * (0.34 * inn ** 0.7 + 0.30 * inn * np.clip(side + 0.4, 0, 1)))
        cv.mul(1 + strength * ring_ * np.where(side < 0, 0.17, 0.05) * (0.7 + 0.6 * noise(cv, 0.05, 3)))
        cv.hgt = cv.hgt - 0.8 * strength * inn ** 0.8

        def draw(d):
            a = cv.px(su - r * 1.5, sv + r * 0.9)
            b = cv.px(su + r * 0.9, sv - r * 0.5)
            w = max(1, int(cv.ppu * 0.010))
            d.line((*a, *b), fill=(52, 56, 62, 210), width=w)
            d.line((a[0], a[1] + w, b[0], b[1] + w), fill=(214, 220, 226, 220), width=w)
        cv.overlay(draw, relief=-0.5)
    return f


def lay_wear(seed=1, scratches=20, edge=0.7, dome=False):
    """Used steel: dirt settled inside the rims, thin scratches, bare bright metal worn on the edges, rust specks."""
    def f(cv):
        r = random.Random(seed)
        d = np.minimum(cv.sv, cv.H - cv.sv)
        if not cv.closed:
            d = np.minimum(d, np.clip(cv.edge, 0, None))
        n = noise(cv, 0.06, seed) * 0.6 + noise(cv, 0.2, seed + 1) * 0.4
        if dome:
            d = np.minimum(cv.sv, np.clip(cv.edge, 0, None))
        cv.mul(1 - 0.30 * np.exp(-np.clip(d - 0.03, 0, None) / 0.06) * (d > 0.03) * (0.8 + 0.4 * n))
        rust = np.clip((n - 0.30) * 2.0, 0, 1) * np.exp(-d / 0.09) * 0.45
        mix(cv, rust, "#6B4630")
        mix(cv, np.clip(n * 1.8, 0, 1) * (d < 0.022) * edge, "#CDD3D8", False)
        blue = np.clip(noise(cv, 0.35, seed + 2) - 0.1, 0, 1) * 0.22
        mix(cv, blue, "#6F7C8C")
        lw = max(1, int(cv.ppu * 0.006))

        def draw(dr):
            for _ in range(scratches):
                x, y = r.random() * cv.w, r.random() * cv.h
                a = r.uniform(-0.7, 0.7) + (math.pi / 2 if r.random() < 0.3 else 0)
                ln = r.uniform(0.05, 0.20) * cv.ppu
                e = (x + math.cos(a) * ln, y + math.sin(a) * ln)
                dr.line((x, y, *e), fill=(226, 231, 236, 110), width=lw)
                dr.line((x, y + lw, e[0], e[1] + lw), fill=(24, 26, 30, 80), width=lw)
        cv.overlay(draw, relief=0.0)
    return f


def lay_rivets(where="edges", offset=0.06, step=0.17, r_=0.022, seed=1, jitter=0.18):
    """Domed iron rivets inside the rim, each with its own dirt ring; hand-set, so the spacing wanders."""
    def f(cv):
        r = random.Random(seed)
        pts = []
        if where in ("edges", "all"):
            for s in (-1, 1):
                t = step * 0.5
                while t < cv.H - 0.04:
                    pts.append((s * (cv.half_at(t) - offset), t))
                    t += step * (1 + r.uniform(-jitter, jitter))
        if where in ("bottom", "top", "all"):
            for sv in ((offset,) if where != "top" else (cv.H - offset,)):
                h = cv.half_at(sv)
                n = max(2, int(2 * h / step))
                pts += [(-h + 2 * h * (k + 0.5 + r.uniform(-jitter, jitter)) / n, sv) for k in range(n)]

        def draw(d):
            for su, sv in pts:
                x, y = cv.px(su, sv)
                q = r_ * r.uniform(0.85, 1.15) * cv.ppu
                d.ellipse((x - q * 1.5, y - q * 1.3, x + q * 1.5, y + q * 1.9), fill=(34, 32, 32, 190))
                d.ellipse((x - q, y - q, x + q, y + q), fill=P.rgb8(P.hexf(IRON)))
                d.ellipse((x - q * .65, y - q * .75, x + q * .3, y + q * .15), fill=P.rgb8(P.hexf("#C3C9CF")))
        cv.overlay(draw, relief=0.8)
    return f


def lay_stitches(col=LINEN_D, inset=0.035, step=0.045, top=True, bottom=True, edges=True):
    """A saddle stitch along the borders of a leather piece."""
    def f(cv):
        m = np.zeros_like(cv.sv, dtype=bool)
        if bottom:
            m |= (np.abs(cv.sv - inset) < 0.0045) & (np.sin(cv.su * 2 * math.pi / step) > -0.2)
        if top:
            m |= (np.abs(cv.H - cv.sv - inset) < 0.0045) & (np.sin(cv.su * 2 * math.pi / step) > -0.2)
        if edges and not cv.closed:
            m |= (np.abs(cv.edge - inset) < 0.0045) & (np.sin(cv.sv * 2 * math.pi / step) > -0.2)
        mix(cv, m * 0.62, col, False)
        cv.hgt = np.where(m, 0.35, cv.hgt)
    return f


def lay_threads(seed=7, amount=0.16):
    """Homespun wool: thick and thin threads across and along, and a worn paler edge."""
    def f(cv):
        r = np.random.default_rng(seed)
        a = np.interp(cv.sv, np.linspace(0, cv.H, max(8, int(cv.H / 0.016))), r.uniform(-1, 1, max(8, int(cv.H / 0.016))))
        b = np.interp(cv.su, np.linspace(-cv.W / 2, cv.W / 2, max(8, int(cv.W / 0.02))), r.uniform(-1, 1, max(8, int(cv.W / 0.02))))
        n = noise(cv, 0.15, seed + 1)
        cv.mul(1 + amount * (0.6 * a + 0.4 * b) * (0.7 + 0.6 * n))
        cv.hgt = cv.hgt + 0.18 * a
        d = np.minimum(cv.sv, np.clip(cv.edge, 0, None))
        mix(cv, np.clip(1 - d / 0.16, 0, 1) * np.clip(0.45 + 0.8 * n, 0, 1) * 0.45, "#A98072")
    return f


def strip(name, layer, slot, style, wt, path, side, width, thick=0.012, inside=None, density=0.4, share=None):
    """A ribbon along `path`; side(k) = the unit vector across it."""
    rows = [[], []]
    m = len(path)
    for k, q in enumerate(path):
        w = width(k / (m - 1)) if callable(width) else width
        sd = side(k) if callable(side) else side
        for j, r in enumerate(rows):
            r.append(q + sd * (w * (j - 0.5)))
    return Piece(name, layer, slot, style, wt, rows=rows, closed=False,
                 double={"thick": thick, "style": style, "slot": slot, "density": density}, inside=inside, share=share)


def stud(c, o, r, name, layer, wt, style="iron", slot="iron", n=6, share="stud"):
    o = o.normalized()
    return Piece(name, layer, slot, style, wt, rows=G.lathe(c - o * 0.01, o, [(r, 0.0), (r * 0.8, r * 0.55)], n),
                 closed=True, uvmode="norm", caps=(None, c + o * r * 0.75), share=share, inside=c - o * 0.01)


def tube(path, r, sides, name, layer, slot, style, wt, closed=False, share=None, inside=None, ends=True):
    return Piece(name, layer, slot, style, wt, rows=G.tube_rows(path, r, sides, closed_path=closed), closed=True,
                 uvmode="norm", caps=(None, None) if closed or not ends else (path[0], path[-1]),
                 inside=inside or path[len(path) // 2], share=share)


def buckle(c, o, w, h, name, layer, wt, r=0.016, up=Z, big=False):
    """A forged frame buckle: a square iron frame and its tongue."""
    o = o.normalized()
    xa = up.cross(o).normalized()
    ya = o.cross(xa).normalized()
    k = 0.72
    pts = [c + xa * (sx * w / 2) + ya * (sy * h / 2) + o * 0.012 for sx, sy in
           (((-1, -k), (-k, -1), (k, -1), (1, -k), (1, k), (k, 1), (-k, 1), (-1, k)) if big else
            ((-1, -1), (1, -1), (1, 1), (-1, 1)))]
    return [tube(pts, r, 4, name, layer, "iron", "iron", wt, closed=True, inside=c, share="frame_big" if big else "frame"),
            tube([c - xa * w * 0.5 + o * 0.03, c + xa * w * 0.52 + o * 0.035], r * 0.75, 4, name + "_pin", layer, "iron",
                 "iron", wt, inside=c, share="pin")]


def build_piece_tri(p, size, slot_index):
    """Quads of double-sided pieces split along the same diagonal outside and inside."""
    v, f, uv, sl = _build_piece(p, size, slot_index)
    if p.kind != "grid" or not (p.double or p.name == "cape_patch"):  # the patch bends like the cape under it
        return v, f, uv, sl
    nv = len(p.rows) * len(p.rows[0])
    f2, uv2, sl2 = [], [], []
    for q, u, s in zip(f, uv, sl):
        if len(q) == 4:
            k = min(range(4), key=lambda i: (q[i] % nv, q[i]))
            for t in ((k, (k + 1) % 4, (k + 2) % 4), (k, (k + 2) % 4, (k + 3) % 4)):
                f2.append(tuple(q[i] for i in t))
                uv2.append([u[i] for i in t])
                sl2.append(s)
        else:
            f2.append(q)
            uv2.append(u)
            sl2.append(s)
    return v, f2, uv2, sl2


_build_piece = G.build_piece
G.build_piece = build_piece_tri


def shell_weights(p):
    """The lining takes the weights of the outer point it hangs on."""
    from mathutils.kdtree import KDTree
    pts = [q.copy() for row in p.rows for q in row]
    kd = KDTree(len(pts))
    for i, q in enumerate(pts):
        kd.insert(q, i)
    kd.balance()
    wt = [p.weights(q) for q in pts]
    return lambda q: wt[kd.find(q)[1]]


def grid_su_sv(p, q):
    """The painter's coordinates (su, sv) of the grid point nearest to q."""
    p.measure()
    j, i = min(((j, i) for j in range(len(p.rows)) for i in range(len(p.rows[0]))),
               key=lambda k: (p.rows[k[0]][k[1]] - q).length)
    return p.row_cum[j][i] - p.row_len[j] / 2, p.row_v[j] * p.H


def grid_frame(p, q, reach):
    """(su, sv, M) at q on a back piece: the best flat map (world -x, z) -> (su, sv) of the grid points within reach."""
    p.measure()
    A, B = [], []
    for j, row in enumerate(p.rows):
        for i, w in enumerate(row):
            d = math.hypot(w.x - q.x, w.z - q.z)
            if d < reach and w.y > 0:
                A.append((1.0, q.x - w.x, w.z - q.z))
                B.append((p.row_cum[j][i] - p.row_len[j] / 2, p.row_v[j] * p.H))
    k = np.linalg.lstsq(np.array(A), np.array(B), rcond=None)[0]
    return float(k[0, 0]), float(k[0, 1]), (float(k[1, 0]), float(k[2, 0]), float(k[1, 1]), float(k[2, 1]))


def surf_weights(cloth):
    """The skinning of a grid piece at the spot nearest to q (blended over its triangle), for things that lie on it:
    with their own weight function they sank between its points."""
    C = len(cloth.rows[0])
    vs = [q.copy() for row in cloth.rows for q in row]
    tris = []
    for j in range(len(cloth.rows) - 1):
        for i in range(C - 1):
            a, b, c, d = j * C + i, j * C + i + 1, (j + 1) * C + i + 1, (j + 1) * C + i
            tris += [(a, b, c), (a, c, d)]
    bvh = BVHTree.FromPolygons(vs, tris)
    vw = [cloth.weights(q) for q in vs]

    def f(q):
        h, _, t, _ = bvh.find_nearest(q)
        a, b, c = tris[t]
        u, v, n = vs[b] - vs[a], vs[c] - vs[a], h - vs[a]
        uu, uv, vv, nu, nv = u.dot(u), u.dot(v), v.dot(v), n.dot(u), n.dot(v)
        den = uu * vv - uv * uv or 1e-9
        kb, kc = (vv * nu - uv * nv) / den, (uu * nv - uv * nu) / den
        w = {}
        for k, x in ((a, 1 - kb - kc), (b, kb), (c, kc)):
            for bone, y in vw[k].items():
                w[bone] = w.get(bone, 0.0) + max(0.0, x) * y
        return w
    f.bvh = bvh
    return f


def clear_of(rows, weights, under, frames, centre, margin=0.05, reach=0.16, step=0.01):
    """Pushes the cloth's points away from `centre` until, in every pose, they lie `margin` outside the pieces `under`
    (both skinned like in the game): the swung arm came through the cape's shoulder."""
    bvhs = []
    for _, mats in frames:
        for u in under:
            C = len(u.rows[0])
            vs = [K.deform(q, u.weights(q), mats) for row in u.rows for q in row]
            fs = [(j * C + i, j * C + (i + 1) % C, (j + 1) * C + (i + 1) % C, (j + 1) * C + i)
                  for j in range(len(u.rows) - 1) for i in range(C)]
            ax = [sum((vs[j * C + i] for i in range(C)), Vector()) / C for j in range(len(u.rows))]
            bvhs.append((BVHTree.FromPolygons(vs, fs), ax, C, mats))

    def ok(q):
        w = weights(q)
        for bvh, ax, C, mats in bvhs:
            d = K.deform(q, w, mats)
            h, _, f, dist = bvh.find_nearest(d, 0.5)
            if h is None:
                continue
            c = ax[f // C]
            if (d - c).length < (h - c).length + margin * 0.7 and (dist < margin or (d - c).length < (h - c).length):
                return False
        return True
    push = np.zeros((len(rows), len(rows[0])))
    for j, row in enumerate(rows):
        for k, q in enumerate(row):
            if q.x < 0.45 or q.z < 0.5:
                continue
            o = (q - centre).normalized()
            a = 0
            while a * step < reach and not ok(q + o * (a * step)):
                a += 1
            push[j, k] = a * step
    # single points pushed out dented the outline: the push fades out over the neighbours instead
    need = push.copy()
    for _ in range(6):
        p = np.pad(push, 1, mode="edge")
        push = np.maximum(need, (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4)
    for j, row in enumerate(rows):
        for k, q in enumerate(row):
            if push[j, k] > 1e-4:
                row[k] = q + (q - centre).normalized() * float(push[j, k])
    return int((need > 0).sum())


def scaled_copies(body, objs, sx, sy):
    """The game's body sliders: everything but the head widened in place (evaluated copies)."""
    dg = bpy.context.evaluated_depsgraph_get()
    tmp = []
    for ob in list(body.parts.values()) + objs:
        if ob.name == body.parts["Head"].name:
            continue
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        mw = ob.matrix_world.copy()
        for v in me.vertices:
            q = mw @ v.co
            v.co = Vector((q.x * sx, q.y * sy, q.z))
        c = lclib.link(bpy.data.objects.new("scaled_" + ob.name, me))
        ob.hide_render = True
        tmp.append((c, ob))
    return tmp


def sliders_render(body, objs, out, name):
    cam = K.setup_scene((340, 500), 24)
    shots = []
    for lab, sx, sy in (("1,0 x 1,0", 1, 1), ("szer. 1,1 / gleb. 1,2", 1.1, 1.2)):
        tmp = scaled_copies(body, objs, sx, sy)
        for v in ("three", "side", "back"):
            shots.append(K.label(K.shoot(cam, v, os.path.join(out, "_t.png")), lab))
        for c, ob in tmp:
            ob.hide_render = False
            lclib.remove([c])
    sheet = Image.new("RGB", (340 * 6, 500))
    for i, im in enumerate(shots):
        sheet.paste(im, (i * 340, 0))
    sheet.save(os.path.join(out, name))


def flat_mat(name, col, metal=0.0, rough=0.7):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = [(int(col[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)] + [1]
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m


def hair_weapon_render(body, objs, out, name):
    """The hair left under the hat (the nape and the sides, 0.06 off the head, inside the collar) and a weapon on the
    back, plain solids: the weapon with the sizes of Data/WeaponLooks (mace, staff). The weapon lies flat on whatever sticks out most under it."""
    hair = flat_mat("hair", "#4A2F1E", 0.0, 0.6)
    rows = []
    for z, d in ((2.02, 0.012), (2.14, 0.052), (2.40, 0.062), (2.76, 0.062)):  # what shows under the hat: the nape, the sides
        half = 128.0 if z > 2.2 else 112.0
        rows.append(G.ring(Vector((0, 0, z)), 0.598 + d, 0.599 + d, 4.2, 24, 90 - half, 90 + half))
    n = len(rows[0])
    vs = [q for row in rows for q in row]
    fs = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(rows) - 1) for i in range(n - 1)]
    me = bpy.data.meshes.new("hair")
    me.from_pydata(vs, [], fs)
    me.materials.append(hair)
    for q in me.polygons:
        q.use_smooth = True
    h_ob = lclib.link(bpy.data.objects.new("hair", me))
    steel, grip, wood = flat_mat("w_steel", "#C9CED6", 0.7, 0.35), flat_mat("w_grip", "#4A3324"), flat_mat("w_wood", "#5A4632")
    # (size, position) in WeaponLooks' frame: x across the flat, y towards the edge, -z towards the tip
    looks = {"buzdygan": ([((0.13, 0.13, 2.1), (0, 0, -0.8), wood), ((0.40, 0.40, 0.55), (0, 0, -2.0), steel),
                           ((0.18, 0.18, 0.16), (0, 0, 0.3), steel)],
                          Vector((-0.55, 0, 0.84)).normalized(), Vector((0.60, 0, 0.10))),
             "kostur": ([((0.13, 0.13, 5.2), (0, 0, -2.3), wood), ((0.30, 0.30, 0.45), (0, 0, -5.0), steel)],
                        Vector((0.42, 0, 0.91)).normalized(), Vector((-1.10, 0, -1.25))),
             "topor": ([((0.14, 0.14, 3.6), (0, 0, -1.5), wood), ((0.12, 0.95, 0.80), (0, 0.42, -2.9), steel)],
                       Vector((-0.50, 0, 0.87)).normalized(), Vector((0.85, 0, -0.45)))}
    cam = K.setup_scene((420, 560), 24)
    shots, info = [], {}
    hat = next(ob for ob in objs if ob.name == "L8_Kapelusz")
    hat_pts = [v.co.copy() for v in hat.data.vertices] + [hat.data.vertices[p.vertices[0]].co.lerp(p.center, 0.9) for p in hat.data.polygons]
    for wname, (parts, ax, at) in looks.items():
        side = Vector((ax.z, 0, -ax.x)) * (-1 if wname == "kostur" else 1)
        hat.hide_viewport = True  # the weapon lies on the clothes; the hat is measured against it below
        for pose in ("rest", "run"):
            K.set_pose(body, pose)
            dg = bpy.context.evaluated_depsgraph_get()
            top = 0.0
            for size, pos, _ in parts:
                for a in [i_ / 20 - 0.5 for i_ in range(21)]:
                    for b in (-0.5, 0, 0.5):
                        q = at + ax * (-pos[2] + a * size[2]) + side * (pos[1] + b * size[1])
                        hit = bpy.context.scene.ray_cast(dg, Vector((q.x, 6, q.z)), -Y, distance=5.95)
                        if hit[0]:
                            top = max(top, hit[1].y + size[0] / 2)
            info[f"{wname}:{pose}"] = round(top, 3)
        K.set_pose(body, "rest")
        hat.hide_viewport = False
        y = info[wname + ":rest"] + 0.02
        gap = 9.0  # how far the hat stays from the weapon (< 0: inside it)
        for size, pos, _ in parts:
            c = at + ax * -pos[2] + side * pos[1] + Y * y
            for q in hat_pts:
                d = q - c
                gap = min(gap, max(abs(d.dot(ax)) - size[2] / 2, abs(d.dot(side)) - size[1] / 2, abs(d.y) - size[0] / 2))
        info[wname + ":luz_od_ronda"] = round(gap, 3)
        tmp = []
        for size, pos, mat in parts:
            c = at + ax * -pos[2] + side * pos[1] + Y * y
            vv = [c + ax * (sz * size[2] / 2) + side * (sy * size[1] / 2) + Y * (sx * size[0] / 2)
                  for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
            m = bpy.data.meshes.new(wname)
            m.from_pydata(vv, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
            m.materials.append(mat)
            tmp.append(lclib.link(bpy.data.objects.new(wname, m)))
        for v, lab in (("back", "tyl"), ("side", "bok")):
            shots.append(K.label(K.shoot(cam, v, os.path.join(out, "_t.png")), f"{lab}: wlosy pod kapeluszem + {wname}"))
        lclib.remove(tmp)
    lclib.remove([h_ob])
    sheet = Image.new("RGB", (420 * len(shots), 560))
    for i, im in enumerate(shots):
        sheet.paste(im, (i * 420, 0))
    sheet.save(os.path.join(out, name))
    print("weapon depth behind the body (y):", info)
    return info


def strip_lights():
    for ob in list(bpy.data.objects):
        if ob.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(ob, do_unlink=True)


