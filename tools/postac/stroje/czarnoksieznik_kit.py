"""Shared pieces of the outfit "Czarnoksieznik" (postac.czarnoksieznik): painter layers for wool and leather, small
geometry helpers and the check renders (body sliders, layer check, comparison board). From pogromca_kit.py (branch
zespol/postac/pogromca-v1).
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "layered"))

import bpy  # noqa: E402,I001
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import numpy as np  # noqa: E402

from PIL import Image, ImageDraw  # noqa: E402

import lclib  # noqa: E402
from uczen_akademii import G, K, P, Piece, Z  # noqa: E402

LINEN_D = "#8E8574"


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
    cut = getattr(p, "lining_to", None)
    if cut is not None and not p.closed:  # v3: the lining only on the lowest rows (the rest is never seen)
        c = len(p.rows[0]) - 1
        q = (len(p.rows) - 1) * c
        f, uv, sl = [x[:q + cut * c] + x[2 * q:] for x in (f, uv, sl)]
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


def clear_legs(cloth, legs, frames, margin=0.045, reach=0.20, step=0.01, z_max=0.30):
    """v3: moves the skirt's points out (from the figure's middle) until, in every pose, they lie `margin` outside the
    trousers and boots (closed rings, skinned like in the game); the push fades out over the neighbours. Returns the
    number of points pushed."""
    tubes = []
    for _, mats in frames:
        for u in legs:
            C = len(u.rows[0])
            wt = u.weights if callable(u.weights) else K.w_fixed({u.weights: 1.0})
            vs = [K.deform(q, wt(q), mats) for row in u.rows for q in row]
            fs = [(j * C + i, j * C + (i + 1) % C, (j + 1) * C + (i + 1) % C, (j + 1) * C + i) for j in range(len(u.rows) - 1) for i in range(C)]
            tubes.append((BVHTree.FromPolygons(vs, fs), [sum((vs[j * C + i] for i in range(C)), Vector()) / C for j in range(len(u.rows))], C, mats))
    rows, wt = cloth.rows, cloth.weights

    def ok(q):
        w = wt(q)
        for bvh, ax, C, mats in tubes:
            d = K.deform(q, w, mats)
            h, _, f, dist = bvh.find_nearest(d, 0.6)
            if h is None:
                continue
            j = f // C
            c = (ax[j] + ax[j + 1]) / 2
            if dist < margin or (d - c).length < (h - c).length:
                return False
        return True

    def out(q):
        return Vector((q.x, q.y, 0)).normalized()
    push = np.zeros((len(rows), len(rows[0])))
    for j, row in enumerate(rows):
        for k, q in enumerate(row):
            if q.z > z_max:
                continue
            for a in range(int(reach / step) + 1):
                if ok(q + out(q) * (a * step)):
                    push[j, k] = a * step
                    break
            else:
                push[j, k] = reach * 0.4  # out of reach: part of the way, no spike
    need = push.copy()
    for _ in range(5):
        p = np.pad(push, 1, mode="edge")
        push = np.maximum(need, (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4)
    for j, row in enumerate(rows):
        for k, q in enumerate(row):
            row[k] = q + out(q) * float(push[j, k])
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


def strip_lights():
    for ob in list(bpy.data.objects):
        if ob.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(ob, do_unlink=True)


def clear_sleeve(cp, sleeve, fr, sx, weights):
    """The capelet pushed off the swinging sleeve on one side (clear_of works on the left: mirrored for the right)."""
    if sx > 0:
        return clear_of(cp.rows, weights, [sleeve], fr, Vector((0.85, 0.0, 1.25)))
    flip = Matrix.Diagonal((-1, 1, 1))

    def sw(w):
        return {("Right" + b[4:] if b.startswith("Left") else "Left" + b[5:] if b.startswith("Right") else b): v for b, v in w.items()}

    class Twin:
        rows = [[flip @ q for q in row] for row in sleeve.rows]

        @staticmethod
        def weights(q):
            return sw(sleeve.weights(flip @ q))
    f4 = flip.to_4x4()
    fr2 = [(b, {k: f4 @ m @ f4 for k, m in sw(mats).items()}) for b, mats in fr]
    rows = [[flip @ q for q in row] for row in cp.rows]
    n = clear_of(rows, weights, [Twin], fr2, Vector((0.85, 0.0, 1.25)), margin=0.035)
    cp.rows = [[flip @ q for q in row] for row in rows]
    return n


def beside(body, objs, others, path):
    """The comparison board: the old skin (png with {v} for przod / tyl), this outfit, another outfit (GLB), from the
    front and from the back (after baza_kaplan.py)."""
    cam = K.setup_scene((520, 640), 28)
    cam.data.ortho_scale = 6.3
    head = body.parts["Head"]

    def views():
        out = []
        for yaw in (-30.0, 150.0):
            y = math.radians(yaw)
            d = Vector((math.sin(y), -math.cos(y), 0.18)).normalized()
            cam.location = Vector((0, 0, 0.75)) + d * 12
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            out.append(K.render_to(path + ".t.png"))
        return out
    cols = [("Czarnoksieznik (nowy)", views())]
    for item in others:
        name, src = item.split("=", 1)
        if "{v}" in src:
            ims = []
            for v, ref in zip(("przod", "tyl"), cols[0][1]):
                im = Image.open(src.replace("{v}", v)).convert("RGBA")
                im = im.crop(im.getbbox())
                k = 0.62 * ref.height / im.height
                im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
                bg = Image.new("RGB", ref.size, ref.getpixel((5, 5)))
                bg.paste(im, ((bg.width - im.width) // 2, int(0.86 * bg.height) - im.height), im)
                ims.append(bg)
        else:
            shown = [ob for ob in list(body.parts.values()) + objs if ob is not head]
            for ob in shown:
                ob.hide_render = True
            had = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=src)
            new = [ob for ob in bpy.data.objects if ob not in had]
            for ob in new:
                if ob.type == "MESH" and ob.name.startswith("Icosphere"):
                    ob.hide_render = True
            ims = views()
            for ob in new:
                bpy.data.objects.remove(ob, do_unlink=True)
            for ob in shown:
                ob.hide_render = False
        cols.append((name, ims))
    cols.insert(0, cols.pop(1))
    w, h = cols[0][1][0].size
    sheet = Image.new("RGB", (w * len(cols), h * 2 + 34), (34, 38, 48))
    for i, (name, ims) in enumerate(cols):
        ImageDraw.Draw(sheet).text((i * w + 10, 10), name, fill=(230, 226, 214))
        for j, im in enumerate(ims):
            sheet.paste(im, (i * w, 34 + j * h))
    sheet.save(path)
