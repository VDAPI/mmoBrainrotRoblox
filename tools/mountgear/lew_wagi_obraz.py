"""Pictures and the tail's clash count of lew_wagi.py (bpy; lux_view's lights and cameras)."""

import os

import bpy  # noqa: I001
from mathutils.bvhtree import BVHTree
import numpy as np
from PIL import Image, ImageDraw

import lew_board
import lux as L
import lux_board as LB
import lux_view as W


def crossings(d, old, new, fr, G, tail, skin):
    """Triangles of the tail that cross the gear or the lion's own body and legs, the worst frame of every gait."""
    p, F = d["pos"], d["faces"]
    t = F[tail[F].all(1)]
    away = F[~((p[:, 2] > 1.2) & (np.abs(p[:, 0] - 0.06) < 0.5) & (p[:, 1] > 2.0))[F].any(1) & ~tail[F].any(1)]
    out = {}
    for lab, w in (("przed", old), ("po", new)):
        out[lab] = {}
        for tag, fs in fr.items():
            row = {}
            for f in fs[::2]:
                q = skin(d, w, p, f)
                bv = BVHTree.FromPolygons(q.tolist(), t.tolist())
                hits = {"wlasne_cialo": len({a for a, _ in bv.overlap(BVHTree.FromPolygons(q.tolist(), away.tolist()))})}
                for k, (gp, gw, gt, _) in G.items():
                    hits[k] = len({a for a, _ in bv.overlap(BVHTree.FromPolygons(skin(d, gw, gp, f).tolist(), gt.tolist()))})
                for k, n in hits.items():
                    row[k] = max(row.get(k, 0), n)
                row["najnizej_studs"] = round(min(row.get("najnizej_studs", 9), float(q[tail][:, 1].min())), 2)
            out[lab][tag] = row
    return out


def board(out, tmp, d, old, new, fr, skin, cinder=None):
    lew_board.setup("lew", None)
    m = type("M", (), {"d": d})()
    for o in list(bpy.data.objects):  # the start scene's cube
        bpy.data.objects.remove(o, do_unlink=True)
    body = W.body(m, tmp)
    r = LB.make_rider("tropiciel")
    gal = [fr["galop_obraz"][i] for i in (0, 1, 3, 6)]
    rows, near = [], []
    for lab, w in (("PRZED", old), ("PO", new)):
        r.show(False)
        cam = W.scene((760, 620), 20)
        for i, f in zip((0, 1, 3, 6), gal):
            L.set_points(body, skin(d, w, d["pos"], f))
            W.aim(cam, (0.05, 2.35, 0.1), 90, 6, ortho=7.4)
            rows.append(W.shot(os.path.join(tmp, "t"), f"{lab}: galop, klatka {i}"))
        r.show(True)
        r.sit(True)
        for i, f in zip((0, 1, 3, 6), gal):
            L.set_points(body, skin(d, w, d["pos"], f))
            r.place(f)
            cam = W.scene((1280, 720), 32, sky=(0.36, 0.42, 0.55), strength=0.7)
            gr = W.ground()
            W.aim(cam, (0, 4.4, 0.3), 152, 35, dist=35, fov=70)
            im = W.shot(os.path.join(tmp, "t"))
            im = im.crop((640 - 95, 360 - 60, 640 + 95, 360 + 95)).resize((760, 620), Image.LANCZOS)
            ImageDraw.Draw(im).text((10, 8), f"{lab}: kamera gracza (35 studów), klatka {i}, x4", fill=(238, 236, 228), font=W.font(18), stroke_width=2, stroke_fill=(20, 22, 28))
            near.append(im)
            bpy.data.objects.remove(gr, do_unlink=True)
    r.show(False)
    W.sheet(rows + near, 4, os.path.join(out, "przed_po.png"), "Lew Azgora: wagi prawej przedniej łapy i ogona, galop z boku i z kamery gracza")
    # the paws in the other gaits, and the ash set on the mended lion
    cam = W.scene((560, 460), 14)
    ims = []
    for lab, w in (("PRZED", old), ("PO", new)):
        for tag, i in (("bezruch", 5), ("step", 6), ("klus", 7), ("galop", 9), ("skok", 1)):
            L.set_points(body, skin(d, w, d["pos"], fr[tag][i]))
            W.aim(cam, (0.05, 2.35, 0.1), 60, 10, ortho=7.4)
            ims.append(W.shot(os.path.join(tmp, "t"), f"{lab}: {tag}"))
    W.sheet(ims, 5, os.path.join(out, "chody.png"), "Bezruch, stęp, kłus, galop, wyciągnięcie jak w skoku")
    if cinder:
        cam = W.scene((760, 620), 20)
        ims = []
        for lab, w, path in (("PRZED", old, cinder[0]), ("PO", new, cinder[1])):
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=path)  # for its material; the importer joins and reorders the points
            mine = [o for o in bpy.data.objects if o not in before]
            mat = next(o for o in mine if o.type == "MESH" and o.find_armature()).data.materials[0]
            for o in mine:
                bpy.data.objects.remove(o, do_unlink=True)
            gp, gw, gt, _ = cinder[2](path, d)
            _, j, acc = cinder[3](path)
            uv = acc(j["meshes"][0]["primitives"][0]["attributes"]["TEXCOORD_0"])[gt.ravel()].astype(float)
            me = bpy.data.meshes.new("rzad")
            me.from_pydata(L.rb(gp).tolist(), [], gt.tolist())
            me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.stack([uv[:, 0], 1 - uv[:, 1]], 1).ravel())
            me.materials.append(mat)
            g = bpy.data.objects.new("rzad", me)
            bpy.context.scene.collection.objects.link(g)
            for f, i in zip(gal, (0, 1, 3, 6)):
                L.set_points(body, skin(d, w, d["pos"], f))
                L.set_points(g, skin(d, gw, gp, f))
                W.aim(cam, (0.05, 2.35, 0.1), 80, 8, ortho=7.4)
                ims.append(W.shot(os.path.join(tmp, "t"), f"{lab}: Popiół Azgora, klatka {i}"))
            bpy.data.objects.remove(g, do_unlink=True)
        W.sheet(ims, 4, os.path.join(out, "popiol_przed_po.png"), "Popiół Azgora v2: lew i płytka prawej łapy przed i po")
