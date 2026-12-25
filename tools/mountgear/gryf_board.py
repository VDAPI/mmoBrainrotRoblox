"""Boards and measurements of the griffin sets: the lion's checks (lew_board.py: rider, capes, stirrups) with the griffin's
seat and views, how much of the modelled blue tack still shows, and the wings: they do not move in the game today (QuadRigs:
"the folded wings stay"), so three made-up poses (wingbeat up, down, glide) prove that the gear would let them."""

import json
import math
import os

import bpy  # noqa: I001
from mathutils import Vector
import numpy as np
from PIL import Image, ImageDraw

import lux as L
import lux_board as LB
import lux_view as W
import lew_board as LW
from lew_board import CAPES, make_rider, pose, tree

NOT_WORN = ("Skrzydla", "Fredzle", "Strzemiona", "Korona", "Lancuch", "Paski", "Nagolenniki", "Ogon", "Piora")
CLOSE = [("ostrza na lotkach", 150, 24, (1.5, 4.3, 1.4), 2.6), ("okucie skrzydla", 60, 14, (1.2, 5.0, -0.1), 2.4),
         ("zad: fartuch i piora", 165, 34, (0, 3.2, 1.6), 3.0), ("siodlo i strzemie", 90, 10, (0.8, 3.2, 0.0), 2.6),
         ("napiersnik", 12, 4, (0, 2.6, -2.4), 2.6), ("korona", 35, 14, (0, 5.4, -2.2), 2.0),
         ("naramiennik", 60, 8, (1.0, 2.9, -1.4), 2.4), ("strzemie od przodu", 38, 12, (1.05, 3.4, -0.4), 1.9)]
BOTH = ("tropiciel", "zelazny_lord")


def setup(title, old, close=None):
    LW.setup(title, old, close or CLOSE)
    LB.CFG["saddle"] = (0, 3.9, 0.45)  # Data/Mounts mount_royal
    LB.NOT_WORN = NOT_WORN
    LB.RIDERS.update(CAPES)


def _turn(ax, deg):
    a, u = math.radians(deg), L.unit(ax)
    k = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]])
    return np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * k @ k


def flight(m, stand, up, spread):
    """A made-up wing pose on the standing frame: each wing turned about its root and again at the bend (+ up, + open)."""
    f = {"bones": dict(stand["bones"]), "saddle": stand["saddle"]}
    for root, arm, s in (("bone_29", "bone_30", 1), ("bone_31", "bone_32", -1)):
        r, a = stand["bones"][root], stand["bones"][arm]
        R1 = _turn(L.V(0, 0, 1), s * up * 0.3)
        R2 = R1 @ _turn(L.V(0, 0, 1), s * up) @ _turn(L.V(0, 1, 0), s * spread)
        p = np.array(r["p"])
        f["bones"][root] = dict(r, w=(R1 @ np.array(r["w"]).reshape(3, 3)).ravel().tolist())
        f["bones"][arm] = dict(a, w=(R2 @ np.array(a["w"]).reshape(3, 3)).ravel().tolist(), p=(p + R1 @ (np.array(a["p"]) - p)).tolist())
    return f


def poses(h, out):
    fr = LW.poses(h, out)
    s = fr[1][1]
    return fr + [("lot_gora", flight(h.st.m, s, 28, 15)), ("lot_dol", flight(h.st.m, s, -14, 25)), ("szybowanie", flight(h.st.m, s, 8, 50))]


def faces(baked):
    me = baked.ob.data
    me.calc_loop_triangles()
    tri = np.zeros(len(me.loop_triangles) * 3, int)
    me.loop_triangles.foreach_get("vertices", tri)
    return tri.reshape(-1, 3)


def wings(h, baked, frames):
    """Per pose and gear piece: faces that cross the wings (the red gusset does on purpose: it runs on inside the wing roots).
    Apart: how far a feather comes out through the hoops, and out of its own blade."""
    m, tri = h.st.m, faces(baked)
    nm = np.array([p.name for p in baked.st.pieces])[baked.piece[tri[:, 0]]]
    part = np.array([p.part for p in baked.st.pieces])[baked.piece[tri[:, 0]]]
    wf = m.faces[h.wings[m.faces].all(1)]
    own = L.Clash(m, baked, h.wings)
    k = np.char.startswith(nm.astype(str), "hoop")
    own.tri, own.edge, own.part = own.tri[k], own.edge[k], own.part[k]
    out = {}
    for tag, f in frames:
        if tag not in ("stanie", "klus0", "galop3", "galop7", "lot_gora", "lot_dol", "szybowanie"):
            continue
        G0 = L.pose_points(m, f, baked.rest, baked.W)
        B0 = L.pose_points(m, f, m.pos, m.W)
        c = {}
        for q, _ in tree(G0, tri[part != "Skrzydla"]).overlap(tree(B0, wf)):
            k = str(nm[part != "Skrzydla"][q])
            c.setdefault(k, set()).add(q)
        deep = [x[1] for x in own.find(f, G0, reach=0.12) if not x[4]] if len(own.tri) else []
        out[tag] = {"sciany_rzedu_w_skrzydle": {k: len(v) for k, v in sorted(c.items())}, "pioro_przez_okucie_max": round(max(deep, default=0), 3), "probek": len(deep)}
    blades = {}
    for k, q in h.blades.items():  # how far each feather comes out of its own blade, up to the collar
        g = baked.rest
        bv = tree(g, tri[nm == k])
        ring = g[np.unique(tri[nm == k.replace("sheath", "sheathring")])].mean(0)
        far = np.linalg.norm(g[np.unique(tri[nm == k])] - ring, axis=1)
        d = L.unit(g[np.unique(tri[nm == k])][far.argmax()] - ring)
        q = q[(q - ring) @ d > 0.05]
        blades[k] = [len(q), round(max([bv.find_nearest(Vector(x.tolist()))[3] for x in q if not L.parity_inside(bv, Vector(x.tolist()))], default=0.0), 3)]
    out["pioro_poza_ostrzem"] = blades
    return out


def coat(h, baked, frames):
    """The coat out through the gear, per piece: samples, the deepest, its pose and place."""
    cl = L.Clash(h.st.m, baked, h.coat, skip=NOT_WORN)
    out = {}
    for tag, f in frames:
        for i, d, t, _, edge in cl.find(f):
            if edge:
                continue
            nm = baked.st.pieces[baked.piece[cl.tri[t][0]]].name
            e = out.setdefault(nm, [0, 0.0, "", None])
            e[0] += 1
            if d > e[1]:
                e[1:] = [round(d, 3), tag, [round(float(c), 2) for c in h.st.m.pos[cl.idx[i][0]]]]
    return dict(sorted(out.items(), key=lambda x: -x[1][1]))


def cape_faces(h, baked, frames, riders):
    """Gear faces that cross the rider's cape (0 is the goal), and the share of the same cape in the bare griffin."""
    tri = faces(baked)
    part = np.array([p.part for p in baked.st.pieces])[baked.piece[tri[:, 0]]]
    m, out = h.st.m, {}
    for n, r in riders.items():
        res = out[n] = {}
        for tag, f in frames:
            if tag not in ("stanie", "klus0", "klus3", "galop0", "galop3", "galop5", "galop7"):
                continue
            r.sit(tag.startswith("galop"))
            r.place(f)
            G0, B0 = L.pose_points(m, f, baked.rest, baked.W), L.pose_points(m, f, m.pos, m.W)
            for _, (p, t) in r.points(["Peleryna"]).items():
                if not len(t):
                    continue
                bv, c = tree(p, t), {}
                for q, _ in tree(G0, tri).overlap(bv):
                    c.setdefault(str(part[q]), set()).add(q)
                bare = len({q for q, _ in tree(B0, m.faces).overlap(bv)})
                res[tag] = dict({k: len(x) for k, x in c.items()}, _sam_gryf=bare)
        r.show(False)
    return out


def run(h, baked, paths, a, frames, info):
    out, v, CFG = a.out, a.variant, LB.CFG
    only = set(a.only.split(",")) if a.only else None
    want = lambda k: only is None or k in only  # noqa: E731
    f = lambda n: os.path.join(out, f"{v}_{n}.png")  # noqa: E731
    m = h.st.m
    body = W.body(m, out)
    baked.ob.data.materials.clear()
    if paths:
        baked.ob.data.materials.append(L.pbr("gear", paths))
    by = dict(frames)
    stand, gal, fly, glide = by["stanie"], by["galop3"], by["lot_gora"], by["szybowanie"]
    riders = {}

    def rider(n):
        if n not in riders:
            riders[n] = make_rider(n)
        return riders[n]
    if want("check") or a.only == "measure":
        ride = [x for x in frames if x[0][:3] not in ("lot", "szy")]
        info["siersc_wg_elementu"] = coat(h, baked, ride)
        info["skrzydla"] = wings(h, baked, frames)
        tri = faces(baked)
        info["granatowy_rzad_widoczny_proc"] = {t: LB.old_stirrups(h, baked, L.pose_points(m, x, baked.rest, baked.W) if x else baked.rest, tri, x)
                                                for t, x in ride}
        rs = {n: rider(n) for n in BOTH}
        info["nogi_i_buty"] = LW.summary(LW.legs(h, baked, ride, rs))
        info["nogi_i_buty"] = json.loads(json.dumps(info["nogi_i_buty"]).replace("(sam lew)", "(sam gryf)"))
        info["odstep_strzemienia_od_naramiennika"] = LW.stirrup_gap(h, baked, ride)
        info["peleryny"] = cape_faces(h, baked, ride, {n: rider(n) for n in CAPES})
        info["rozpietosc"] = round(float(np.ptp(baked.rest[:, 0])), 2)
        info["opis"] = "nogi_i_buty: [liczba probek w bucie/nodze, najwieksza glebokosc w studach, element]; (sam gryf) = cialo gryfa bez rzedu; lot_* i szybowanie: pozy probne, gra skrzydel dzis nie rusza"
        for k, x in info["siersc_wg_elementu"].items():
            print("coat", k, x)
        for k in ("skrzydla", "peleryny", "nogi_i_buty"):
            for g, x in info[k].items():
                print(k, g, x)
        print("granat", info["granatowy_rzad_widoczny_proc"], "strzemie-naramiennik", info["odstep_strzemienia_od_naramiennika"], "rozpietosc", info["rozpietosc"])
        for r in riders.values():
            r.show(False)
        pose(h, baked, body, None)
        json.dump(info, open(os.path.join(out, f"{v}_pomiary.json"), "w"), ensure_ascii=False, indent=1)
    mid = (0, 2.95, 0.1)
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
                r.sit(fr is gal)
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
        views("widoki", (640, 600), 28, 4, [(lab, y, p, mid, 7.1, stand, None) for lab, y, p in (
            ("przod", 0, 6), ("3/4 przod", 38, 14), ("bok", 90, 4), ("3/4 tyl", 145, 24), ("tyl", 180, 14))]
            + [("galop", 118, 12, mid, 7.8, gal, None), ("skrzydla w gore (proba)", 140, 18, (0, 3.5, 0.1), 8.6, fly, None), ("szybowanie (proba)", 150, 24, (0, 3.3, 0.1), 8.6, glide, None)],
              f"{CFG['title']} {v}: {info['trojkaty']} trojkatow")
    if want("quick"):  # the board of the rough variants
        views("szybki", (560, 520), 20, 3, [("", 38, 12, mid, 7.1, stand, None), ("", 90, 4, mid, 7.1, stand, None), ("", 150, 26, mid, 7.1, stand, None)])
    if want("peek"):
        views("peek", (760, 660), 10, 3, [("", y, p, t, o, stand, None) for y, p, t, o in (
            (90, 4, (0, 3.0, -0.6), 4.0), (180, 30, (0, 3.3, 1.0), 4.4), (20, 8, (0, 3.4, -1.8), 5.0), (60, 10, (0.6, 2.8, -1.0), 3.6), (90, 60, (0, 3.8, 0.3), 3.4), (140, 26, (0.6, 3.8, 0.8), 4.6))])
    if want("close"):
        views("zblizenie", (900, 760), 40, 2, [(lab, y, p, t, o, stand, None) for lab, y, p, t, o in CFG["close"]])
    if want("rider"):
        s = []
        for g, fr in (("stoi", stand), ("klus", by["klus0"]), ("galop", gal)):
            for nm in BOTH:
                for y, p, t, o in ((8, 6, (0, 4.0, -0.3), 5.0), (90, 5, (0, 3.9, -0.1), 4.6), (150, 22, (0, 4.0, 0.4), 5.6)):
                    s.append((f"{nm.replace('_', ' ')}, {g}", y, p, t, o, fr, nm))
        views("jezdziec", (600, 580), 24, 6, s, f"{CFG['title']} {v}: stanie, klus, galop z przodu, boku i tylu, dwaj jezdzcy (cialo B)")
    if want("feet"):
        views("stopy", (560, 520), 14, 4, [(f"{g}", y, p, (1.0, 3.4, -0.35), 2.2, fr, nm) for nm in BOTH for g, fr in (("stoi", stand), ("galop", gal)) for y, p in ((75, 8), (20, 10))])
    if want("player"):
        ims = []
        for nm in BOTH if not a.fast else BOTH[1:]:
            r = rider(nm)
            r.show(True)
            for g, frm in (("stanie", stand), ("galop", gal)):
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
        sh = [("PO", y, p, mid, 7.1, None, None) for y, p in ((38, 14), (90, 5), (150, 26))]
        new = views(None, (720, 660), 28, 2, sh)
        baked.ob.hide_render = True
        rows = []
        for lab, glb in (("DZIS w grze", os.path.join(L.HERE, "..", "..", CFG["old"])), ("PRZED (poprzednia wersja)", a.prev)):
            if not glb:
                continue
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=glb)
            rows += views(None, (720, 660), 28, 2, [(lab,) + x[1:] for x in sh])
            for o in list(bpy.data.objects):
                if o not in before:
                    bpy.data.objects.remove(o, do_unlink=True)
        baked.ob.hide_render = False
        W.sheet(rows + new, 3, f("przed_po"), f"{CFG['title']}: u gory dzis w grze, na dole {v}")
    if want("gaps"):  # where the old blue tack used to show: the wing roots and the gap behind the shoulder plate, at a full gallop
        views("szczeliny", (640, 560), 20, 4, [(f"{g}: {lab}", y, p, t, o, by[g], None) for g in ("galop0", "galop4", "galop5") for lab, y, p, t, o in (
            ("nasada skrzydel z gory", 168, 46, (0, 3.9, -0.5), 2.3), ("szczelina, bok", 90, 4, (0, 3.0, -0.85), 2.3),
            ("szczelina, 3/4 przod", 50, 14, (0.6, 3.1, -0.85), 2.4), ("drugi bok, 3/4 tyl", 235, 18, (-0.6, 3.2, -0.8), 2.6))],
              f"{CFG['title']} {v}: nasada skrzydel i szczelina za naramiennikiem w galopie")
    if want("gallop"):  # the gap behind the shoulder plate in every frame of the gallop, from both sides
        views("galop_klatki", (420, 380), 14, 10, [(f"{g}{lab}", y, p, t, 2.4, by[g], None) for lab, y, p, t in (
            ("", 90, 4, (0, 3.0, -0.9)), (", drugi bok", 235, 18, (-0.6, 3.1, -0.85))) for g in [f"galop{i}" for i in range(10)]],
              f"{CFG['title']} {v}: szczelina za naramiennikiem, wszystkie klatki galopu")
    if want("capes"):
        views("peleryny", (560, 520), 16, 4, [(f"{nm.replace('_', ' ')}, {g}", y, 24, (0, 4.1, 0.7), 6.4, fr, nm) for nm in CAPES for g, fr in (("stoi", stand), ("galop", gal)) for y in (180, 145)],
              f"{CFG['title']} {v}: trzy najszersze i najdluzsze peleryny gry")
    if want("icon"):
        cam = W.scene((512, 512), 48)
        sc = bpy.context.scene
        sc.render.film_transparent = True
        pose(h, baked, body, None)
        W.aim(cam, CFG.get("icon_at", (0, 2.95, 0.15)), 42, 18, ortho=CFG.get("icon_size", 7.0))
        sc.render.image_settings.color_mode = "RGBA"
        sc.render.filepath = f("ikona")
        bpy.ops.render.render(write_still=True)
        sc.render.film_transparent = False
    if os.path.exists(f("t")):
        os.remove(f("t"))
    print("done", info["trojkaty"], info["wierzcholki"])
