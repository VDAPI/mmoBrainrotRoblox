"""Boards and measurements of the lion sets: lux_board.py with the lion's seat, its rider's wide hips, its views and a depth
for every place where the rider's boots and legs cross the gear."""

import json
import math
import os

import bpy  # noqa: I001
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import numpy as np
from PIL import Image, ImageDraw

import lux as L
import lux_board as LB
import lux_view as W
from lux_board import make_rider, pose, poses  # noqa: F401

NOT_WORN = ("Zagiel", "Fredzle", "Monety", "Dywany", "Strzemiona", "Dzwonki", "Maska", "Paski", "Nagolenniki")
HIPS = 30  # Data/Mounts BROAD_RIDE
CLOSE = [("zad i zagiel", 150, 28, (0.1, 3.5, 1.5), 3.6), ("maska i monety", 35, 12, (0, 4.3, -2.3), 3.0),
         ("naramiennik", 75, 10, (1.0, 2.8, -1.5), 2.3), ("siodlo i strzemie", 90, 14, (0.6, 3.5, 0.2), 2.6),
         ("strzemie od przodu", 40, 14, (1.0, 3.2, -0.3), 1.9), ("tarcza na piersi", 10, 4, (0.08, 2.5, -2.4), 2.2),
         ("dywany z boku", 105, 14, (0.8, 3.5, 1.5), 2.2), ("nagolennik z dzwonkami", 60, 10, (0.9, 0.9, -1.5), 1.8)]


def setup(title, old, close=None, **cfg):
    LB.CFG.update(title=title, old=old, style="lion", saddle=(0, 3.6, 0.55), close=close or CLOSE, **cfg)
    LB.NOT_WORN = NOT_WORN
    if getattr(W.Rider, "lion", False):
        return
    sit = W.Rider.sit

    def broad(self, run=False):
        sit(self, run)
        for side, s in (("Left", 1), ("Right", -1)):
            self.rot(side + "UpperLeg", Matrix.Rotation(math.radians(-70), 3, "X") @ Matrix.Rotation(math.radians(-HIPS * s), 3, "Y"))
    W.Rider.sit, W.Rider.lion = broad, True


def tree(p, t):
    return BVHTree.FromPolygons([Vector(q) for q in p.tolist()], t.tolist())


def inside_depth(bv, pts):
    """Depths of the points that lie inside a closed-ish mesh."""
    out = []
    for q in pts:
        v = Vector(q.tolist())
        if L.parity_inside(bv, v):
            out.append(bv.find_nearest(v)[3])
    return out


def legs(h, baked, frames, riders):
    """Boots and thighs against the gear and against the bare lion (what the game's seat gives without any gear)."""
    m = h.st.m
    me = baked.ob.data
    me.calc_loop_triangles()
    tri = np.zeros(len(me.loop_triangles) * 3, int)
    me.loop_triangles.foreach_get("vertices", tri)
    tri = tri.reshape(-1, 3)
    part = np.array([p.part for p in baked.st.pieces])[baked.piece]
    name = np.array([p.name for p in baked.st.pieces])[baked.piece]
    res = {}
    for tag, f in frames:
        G0 = L.pose_points(m, f, baked.rest, baked.W) if f else baked.rest
        B0 = L.pose_points(m, f, m.pos, m.W) if f else m.pos
        # gear samples: points and face centres
        S = np.vstack([G0, G0[tri].mean(1)])
        SP = np.concatenate([part, part[tri[:, 0]]])
        SN = np.concatenate([name, name[tri[:, 0]]])
        row = {}
        for rn, r in riders.items():
            r.sit(tag.startswith("galop"))
            r.place(f)
            for nm, (rp, rt) in r.points().items():
                kind = "buty" if "But" in nm else "nogi" if any(k in nm for k in ("Spodnie", "UpperLeg", "LowerLeg")) else None
                if not kind or not len(rt):
                    continue
                bv = tree(rp, rt)
                lo, hi = rp.min(0), rp.max(0)
                on = ((S > lo) & (S < hi)).all(1)
                for pn in np.unique(SP[on]):
                    s = on & (SP == pn)
                    d = [(x, n) for q, n in zip(S[s], SN[s]) for x in inside_depth(bv, q[None])]
                    if d:
                        e = row.setdefault(f"{rn}.{kind}", {}).setdefault(str(pn), [0, 0.0, ""])
                        e[0] += len(d)
                        k = max(d)
                        if k[0] > e[1]:
                            e[1], e[2] = round(k[0], 3), str(k[1])
                on = ((B0 > lo) & (B0 < hi)).all(1)
                d = inside_depth(bv, B0[on])
                if d:
                    e = row.setdefault(f"{rn}.{kind}", {}).setdefault("(sam lew)", [0, 0.0, ""])
                    e[0] += len(d)
                    e[1] = round(max(e[1], max(d)), 3)
        res[tag] = row
    return res


def coat_by_piece(h, baked, frames):
    """The coat out through the gear: per piece the number of samples and the deepest one with its pose and place."""
    cl = L.Clash(h.st.m, baked, h.coat | h.pads, skip=[k for k in NOT_WORN if k != "Nagolenniki"])
    P0 = h.st.m.pos
    out = {}
    for tag, f in frames:
        for i, d, t, _, edge in cl.find(f):
            if edge:
                continue
            nm, q = baked.st.pieces[baked.piece[cl.tri[t][0]]].name, P0[cl.idx[i][0]]
            if nm.startswith("greave"):  # only its own leg counts: the other one and the belly pass by in the gallop
                g = baked.rest[cl.tri[t][0]]
                if q[1] > 1.6 or np.hypot(q[0] - g[0], q[2] - g[2]) > 0.6:
                    continue
            e = out.setdefault(baked.st.pieces[baked.piece[cl.tri[t][0]]].name, [0, 0.0, "", None])
            e[0] += 1
            if d > e[1]:
                e[1:] = [round(d, 3), tag, [round(float(c), 2) for c in h.st.m.pos[cl.idx[i][0]]]]
    return dict(sorted(out.items(), key=lambda x: -x[1][1]))


def summary(t):
    """Worst depth and most samples per rider part and gear part, over standing / trot / gallop."""
    out = {}
    for tag, row in t.items():
        g = "stanie" if tag in ("spoczynek", "stanie") else tag.rstrip("0123456789")
        for k, x in row.items():
            for pn, (n, d, nm) in x.items():
                e = out.setdefault(g, {}).setdefault(k, {}).setdefault(pn, [0, 0.0, ""])
                e[0] = max(e[0], n)
                if d > e[1]:
                    e[1], e[2] = d, nm
    return out


def run(h, baked, paths, a, frames, info):
    out, v, CFG = a.out, a.variant, LB.CFG
    only = set(a.only.split(",")) if a.only else None

    def want(k):
        return only is None or k in only
    f = lambda n: os.path.join(out, f"{v}_{n}.png")  # noqa: E731
    body = W.body(h.st.m, out)
    baked.ob.data.materials.clear()
    if paths:
        baked.ob.data.materials.append(L.pbr("gear", paths))
    stand, gal = frames[1][1], [x for t, x in frames if t.startswith("galop")]
    riders = {}

    def rider(n):
        if n not in riders:
            riders[n] = make_rider(n)
        return riders[n]
    both = ("tropiciel", "zelazny_lord")
    if want("check") or a.only == "measure":
        info["przebicia"] = LB.clipping(h, baked, frames, *[rider(n) for n in both])
        info["nogi_i_buty_pozy"] = legs(h, baked, frames, {n: rider(n) for n in both})
        info["nogi_i_buty"] = summary(info["nogi_i_buty_pozy"])
        info["opis"] = "nogi_i_buty: [liczba probek rzedu w bucie/nodze, najwieksza glebokosc w studach, element]"
        info["rozpietosc"] = round(float(np.ptp(baked.rest[:, 0])), 2)
        info["siersc_wg_elementu"] = coat_by_piece(h, baked, frames)
        for k, x in info["przebicia"].items():
            print(k, {i: j for i, j in x.items() if i != "gdzie" and ("jezdzcu" not in i or "peleryna" in i)})
        for k, x in info["siersc_wg_elementu"].items():
            print("coat", k, x)
        for g, x in info["nogi_i_buty"].items():
            for k, y in x.items():
                print(g, k, y)
        for n in riders.values():
            n.show(False)
        pose(h, baked, body, None)
        json.dump(info, open(os.path.join(out, f"{v}_pomiary.json"), "w"), ensure_ascii=False, indent=1)
    mid = (0.05, 2.75, 0.0)
    hi = 0.4 if a.fast else 1.0

    def views(name, res, samples, cols, shots, title=None):
        cam = W.scene(res, max(8, int(samples * hi)))
        ims = []
        for lab, y, p, t, o, fr, rn in shots:
            for n, r in riders.items():
                r.show(n == rn)
            if rn:
                r = rider(rn)
                r.show(True)
                r.sit(fr is not None and any(fr is g for g in gal))
                r.place(fr)
            pose(h, baked, body, fr)
            W.aim(cam, t, y, p, ortho=o)
            ims.append(W.shot(f("t"), lab))
        for r in riders.values():
            r.show(False)
        if name:
            W.sheet(ims, cols, f(name), title)
        return ims
    if want("sheet"):
        views("widoki", (640, 600), 28, 3, [(lab, y, p, mid, 6.9, stand, None) for lab, y, p in (
            ("przod", 0, 8), ("bok", 90, 4), ("3/4 przod", 38, 14), ("tyl", 180, 14), ("3/4 tyl", 145, 24))]
            + [("galop", 118, 12, (0, 2.7, 0), 7.6, gal[3], None)], f"{CFG['title']} {v}: {info['trojkaty']} trojkatow")
    if want("peek"):
        views("peek", (800, 680), 10, 3, [("", y, p, t, o, stand, None) for y, p, t, o in (
            (180, 32, (0, 3.4, 1.0), 4.4), (125, 20, (0, 3.2, 0.6), 4.6), (25, 10, (0, 3.2, -1.8), 4.6))]
            + [("", y, p, t, o, stand, "tropiciel") for y, p, t, o in ((90, 6, (0, 3.4, 0.0), 3.6), (30, 12, (0.6, 3.3, -0.4), 3.0), (160, 28, (0, 3.6, 0.8), 4.6))])
    if want("close"):
        views("zblizenie", (900, 760), 40, 2, [(lab, y, p, t, o, stand, None) for lab, y, p, t, o in CFG["close"]])
    if want("rider"):
        s = []
        for g, fr in (("stoi", stand), ("klus", dict(frames)["klus0"]), ("galop", gal[3])):
            for nm in both:
                for y, p, t, o in ((8, 6, (0, 3.7, -0.2), 4.6), (90, 5, (0, 3.6, 0.0), 4.2), (150, 22, (0, 3.8, 0.5), 5.0)):
                    s.append((f"{nm.replace('_', ' ')}, {g}", y, p, t, o, fr, nm))
        views("jezdziec", (600, 580), 24, 6, s, f"{CFG['title']} {v}: stanie, klus, galop z przodu, boku i tylu, dwaj jezdzcy")
    if want("under"):
        views("spod", (700, 560), 12, 3, [(str(i), y, p, (0, 2.2, -0.6), 4.2, x, None) for i, x in ((0, stand), (5, gal[5]), (6, gal[6])) for y, p in ((90, -8), (60, 10))])
    if want("feet"):  # the boots in the stirrups, close
        s = [(f"{nm.replace('_', ' ')}, {g}", y, p, (1.0 * (1 if y < 180 else -1), 3.2, -0.25), 2.0, fr, nm) for nm in both
             for g, fr in (("stoi", stand), ("galop3", gal[3]), ("galop7", gal[7])) for y, p in ((75, 8), (20, 10))]
        views("stopy", (560, 520), 16, 6, s, f"{CFG['title']} {v}: stopy w strzemionach")
    if want("player"):
        ims = []
        for nm in both if not a.fast else both[:1]:
            r = rider(nm)
            r.show(True)
            for g, frm in (("stanie", stand), ("galop", gal[3])):
                r.sit(g == "galop")
                pose(h, baked, body, frm)
                r.place(frm)
                cam = W.scene((1280, 720), 16 if a.fast else 32, sky=(0.36, 0.42, 0.55), strength=0.7)
                gr = W.ground()
                for yaw in (158, 180):
                    W.aim(cam, (0, 4.4, 0.3), yaw, 35, dist=35, fov=70)
                    ims.append((nm, g, yaw, W.shot(f("t"))))
                bpy.data.objects.remove(gr, do_unlink=True)
            r.show(False)
        main = ims[0][3].copy()
        w0, h0 = main.size
        rows = 1 if a.fast else 2
        S = Image.new("RGB", (w0, h0 + 420 * rows), (34, 38, 48))
        S.paste(main, (0, 0))
        d = ImageDraw.Draw(S)
        for i, (nm, g, yaw, im) in enumerate(ims):
            c = im.crop((w0 // 2 - 80, h0 // 2 - 95, w0 // 2 + 80, h0 // 2 + 95)).resize((320, 380), Image.LANCZOS)
            S.paste(c, (i % 4 * 320, h0 + 38 + i // 4 * 420))
            d.text((i % 4 * 320 + 8, h0 + 10 + i // 4 * 420), f"{nm.replace('_', ' ')}, {g}, {'22 st. z boku' if yaw == 158 else 'zza plecow'}",
                   fill=(230, 226, 214), font=W.font(14))
        d.text((12, 10), f"{v}: kamera gracza 1:1, 35 studow, 35 stopni (nizej x2)", fill=(230, 226, 214), font=W.font(18))
        S.save(f("kamera_gracza"))
    if want("before"):
        sh = [("PO", y, p, mid, 6.9, None, None) for y, p in ((38, 14), (150, 26))]
        new = views(None, (800, 700), 28, 2, sh)
        baked.ob.hide_render = True
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(L.HERE, "..", "..", CFG["old"]))
        obs = [o for o in bpy.data.objects if o not in before]
        old = views(None, (800, 700), 28, 2, [("PRZED",) + x[1:] for x in sh])
        for o in obs:
            bpy.data.objects.remove(o, do_unlink=True)
        baked.ob.hide_render = False
        W.sheet([old[0], new[0], old[1], new[1]], 2, f("przed_po"))
    if want("icon"):
        cam = W.scene((512, 512), 48)
        sc = bpy.context.scene
        sc.render.film_transparent = True
        pose(h, baked, body, None)
        W.aim(cam, (0.05, 2.75, 0.05), 40, 22, ortho=6.7)
        sc.render.image_settings.color_mode = "RGBA"
        sc.render.filepath = f("ikona")
        bpy.ops.render.render(write_still=True)
        sc.render.film_transparent = False
    if os.path.exists(f("t")):
        os.remove(f("t"))
    print("done", info["trojkaty"], info["wierzcholki"])
