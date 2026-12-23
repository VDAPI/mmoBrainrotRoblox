"""Boards and measurements of a gear set of the richer kit (lux.py): turnarounds, close-ups, the 1:1 player camera,
the Roblox-maps check and the clipping test over the game's stand, trot and gallop."""

import json
import os

import bpy  # noqa: I001
import numpy as np
from PIL import Image, ImageDraw

import lux as L
import lux_view as W

RIDERS = {"zelazny_lord": "R05/zelazny_lord/v3_zelazny_lord.glb", "tropiciel": "R05/tropiciel/v3_tropiciel.glb"}
ART = os.environ.get("POSTAC_ART", "/mnt/project-files/zespol/postac")
CFG = {"style": "horse", "saddle": (0, 3.7, -0.35), "gallop": 32, "trot": 8, "title": "Barwy Pogromcy Smoka",
       "old": "art/mounts/gear/gear_mountskin_dragonslayer.glb"}


def pose(h, baked, body, frame):
    m = h.st.m
    if frame is None:
        L.set_points(body, m.pos)
        L.set_points(baked.ob, baked.rest)
        return m.pos, baked.rest
    a, b = L.pose_points(m, frame, m.pos, m.W), L.pose_points(m, frame, baked.rest, baked.W)
    L.set_points(body, a)
    L.set_points(baked.ob, b)
    return a, b


def clipping(h, baked, frames, rider):
    """Per pose: body points out through the gear (each part, deepest), rider's legs cut by the gear."""
    m = h.st.m
    # the horse itself; its loose tack may lie over or under the gear, the mane is counted apart
    skin = h.lab == np.bincount(h.lab).argmax()
    mane = h.mane
    p = m.pos
    # the horse's own saddle (its front strap and pad) and bridle are leather over the coat, part of the same mesh
    tack = (p[:, 1] > 3.3) & (p[:, 2] > -1.22) & (p[:, 2] < 0.35) & (np.abs(p[:, 0]) < 0.8)
    tack |= (m.vgroup == "head") & (p[:, 2] < -2.4) & (np.abs(p[:, 0]) > 0.2)
    keep = np.nonzero(skin & ~tack & (m.vgroup != "tail") & ~h.ear & ~h.leather)[0]
    ob = baked.ob
    ob.data.calc_loop_triangles()
    tri = np.zeros(len(ob.data.loop_triangles) * 3, int)
    ob.data.loop_triangles.foreach_get("vertices", tri)
    tri = tri.reshape(-1, 3)
    part = np.empty(len(baked.rest), object)
    for name, spans in baked.span.items():
        for a, b, _ in spans:
            part[a:b] = name
    out = {}
    for tag, f in frames:
        P0 = L.pose_points(m, f, m.pos, m.W) if f else m.pos
        G0 = L.pose_points(m, f, baked.rest, baked.W) if f else baked.rest
        res = {}
        whole = L.BVHTree.FromPolygons([L.Vector(q) for q in G0.tolist()], tri.tolist())
        for name in baked.span:
            if name == "Kolce":  # spines are rooted in the cloak on purpose; the cloak itself is tested
                continue
            t = tri[part[tri[:, 0]] == name]
            bad = [x for x in L.body_through(P0, m.faces, G0, t.tolist(), keep, over=whole) if x[1] > 0.012]
            if bad:
                hair = sum(bool(mane[x[0]]) for x in bad)
                sk = [x for x in bad if not mane[x[0]]]
                w = max(sk or bad, key=lambda x: x[1])
                res[name] = {"skora": len(sk), "grzywa": hair, "max": round(w[1], 3),
                             "gdzie": [round(float(c), 2) for c in m.pos[w[0]]]}
        leg = 0
        if rider:
            rider.place(f)
            from mathutils import Vector
            from mathutils.bvhtree import BVHTree
            for nm, (rp, rt) in rider.points(("LowerLeg", "Foot")).items():
                bv = BVHTree.FromPolygons([Vector(q) for q in rp.tolist()], rt.tolist())
                c = rp.mean(0)
                near = G0[np.linalg.norm(G0 - c, axis=1) < 1.4]
                sd = np.sign(c[0])
                # gear outside the middle of the calf = it cuts through the leg, not just presses on it
                for q in near[near[:, 0] * sd > abs(c[0]) + 0.05]:
                    leg += L.parity_inside(bv, Vector(q.tolist()))
        out[tag] = {"kon_przez_rzad": res, "rzad_w_lydce": int(leg)}
    return out


def head_ball():
    """The outfits' GLBs carry no head (the template is not ours to publish): a plain one for scale."""
    import bmesh
    me = bpy.data.meshes.new("head")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.15)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.34, segments=5, affect="EDGES", profile=0.5)
    bm.to_mesh(me)
    bm.free()
    for q in me.polygons:
        q.use_smooth = True
    ob = bpy.data.objects.new("head", me)
    bpy.context.scene.collection.objects.link(ob)
    mat = bpy.data.materials.new("skin")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.72, 0.50, 0.36, 1)
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.7
    me.materials.append(mat)
    return ob


def make_rider(name):
    r = W.Rider(os.path.join(ART, RIDERS[name]), CFG["saddle"])
    hd = head_ball()
    hd.parent = r.root
    hd.location = (0, 0, 2.54)
    r.head = hd
    show = r.show

    def both(on):
        show(on)
        hd.hide_render = not on
    r.show = both
    both(False)
    return r


def frame_shift(frame):
    return [0, 0, 0]


def run(h, baked, paths, a, info):
    out, v = a.out, a.variant
    only = set(a.only.split(",")) if a.only else None

    def want(k):
        return only is None or k in only
    f = lambda n: os.path.join(out, f"{v}_{n}.png")  # noqa: E731
    body = W.body(h.st.m, out)
    baked.ob.data.materials.clear()
    baked.ob.data.materials.append(L.pbr("gear", paths))
    m = h.st.m
    stand = L.gait_frames(m, CFG["style"], 0, 2, 1, 0.1, out)
    gal = L.gait_frames(m, CFG["style"], CFG["gallop"], 3, 10, 0.055, out)
    riders = {}

    def rider(n):
        if n not in riders:
            riders[n] = make_rider(n)
        return riders[n]
    if want("check"):
        trot = L.gait_frames(m, CFG["style"], CFG["trot"], 3, 6, 0.12, out)
        fr = [("spoczynek", None), ("stanie", stand[0])] + [(f"klus{i}", x) for i, x in enumerate(trot)] + \
             [(f"galop{i}", x) for i, x in enumerate(gal)]
        info["przebicia"] = clipping(h, baked, fr, rider("tropiciel"))
        for k, x in info["przebicia"].items():
            print(k, x)
        pose(h, baked, body, None)
    mid = (0, 2.95, -0.35)
    if want("sheet"):
        cam = W.scene((640, 600), 12 if a.fast else 28)
        ims = []
        pose(h, baked, body, stand[0])
        for lab, y, p in (("przod", 0, 8), ("bok", 90, 4), ("3/4 przod", 38, 14), ("tyl", 180, 14), ("3/4 tyl", 145, 24)):
            W.aim(cam, mid, y, p, ortho=6.7)
            ims.append(W.shot(f("t"), lab))
        k = 3
        pose(h, baked, body, gal[k])
        W.aim(cam, (0, 2.75, -0.35), 118, 12, ortho=7.4)
        ims.append(W.shot(f("t"), "galop"))
        W.sheet(ims, 3, f("widoki"), f"{CFG['title']} {v}: {info['trojkaty']} trojkatow")
    if want("peek"):
        cam = W.scene((760, 640), 10)
        pose(h, baked, body, stand[0])
        ims = []
        for y, p, t, o in ((180, 32, (0, 3.2, 0.7), 4.4), (125, 25, (0, 3.2, 0.5), 4.4), (20, 10, (0, 4.5, -2.4), 3.0),
                           (270, 12, (0, 3.8, -1.2), 5.2)):
            W.aim(cam, t, y, p, ortho=o)
            ims.append(W.shot(f("t")))
        W.sheet(ims, 2, f("peek"))
    if only and "clash" in only:  # the coat in magenta: any speck of it on the gear is a clash
        cam = W.scene((620, 540), 8)
        mats = list(body.data.materials)
        mg = bpy.data.materials.new("clash")
        mg.use_nodes = True
        mg.node_tree.nodes.clear()
        em = mg.node_tree.nodes.new("ShaderNodeEmission")
        em.inputs[0].default_value = (1, 0, 0.8, 1)
        mg.node_tree.links.new(em.outputs[0], mg.node_tree.nodes.new("ShaderNodeOutputMaterial").inputs[0])
        body.data.materials.clear()
        body.data.materials.append(mg)
        ims = []
        for k, fr in (("stoi", stand[0]), ("galop1", gal[1]), ("galop4", gal[4]), ("galop8", gal[8])):
            pose(h, baked, body, fr)
            for y, p, t, o in ((0, 12, (0, 3.6, -2.0), 3.4), (55, 15, (0, 3.6, -1.6), 3.8), (180, 40, (0, 3.2, 1), 3.4),
                               (115, 25, (0, 3.2, 0.2), 4.4)):
                W.aim(cam, t, y, p, ortho=o)
                ims.append(W.shot(f("t"), k))
        body.data.materials.clear()
        for x in mats:
            body.data.materials.append(x)
        W.sheet(ims, 4, f("clash"))
    if want("close"):
        cam = W.scene((900, 760), 14 if a.fast else 40)
        pose(h, baked, body, stand[0])
        ims = []
        for lab, y, p, t, o in (("plaszcz ze smoczej luski", 150, 30, (0.1, 3.2, 1.0), 2.9),
                                ("naczolek ze zlamanym rogiem", 42, 14, (0, 4.95, -2.65), 2.3),
                                ("siodlo, juk, kly", 72, 24, (0.2, 3.7, 0.2), 2.7),
                                ("lancuch", 252, 18, (-0.3, 3.4, 0.3), 2.7)):
            W.aim(cam, t, y, p, ortho=o)
            ims.append(W.shot(f("t"), lab))
        W.sheet(ims, 2, f("zblizenie"))
    if want("player"):
        ims = []
        for nm in ("tropiciel", "zelazny_lord"):
            r = rider(nm)
            r.show(True)
            for g, frm in (("stand", stand[0]), ("run", gal[3])):
                if nm == "zelazny_lord" and g == "stand" and a.fast:
                    continue
                r.sit(g == "run")
                pose(h, baked, body, frm)
                r.place(frm)
                cam = W.scene((1280, 720), 16 if a.fast else 32, sky=(0.36, 0.42, 0.55), strength=0.7)
                gr = W.ground()
                W.aim(cam, (0, 4.4, -0.35), 180 - 22, 35, dist=35, fov=70)
                im = W.shot(f("t"))
                bpy.data.objects.remove(gr, do_unlink=True)
                ims.append((nm, g, im))
            r.show(False)
        main = ims[0][2].copy()
        w0, h0 = main.size
        S = Image.new("RGB", (w0, h0 + 420), (34, 38, 48))
        S.paste(main, (0, 0))
        d = ImageDraw.Draw(S)
        for i, (nm, g, im) in enumerate(ims[:4]):
            c = im.crop((w0 // 2 - 80, h0 // 2 - 95, w0 // 2 + 80, h0 // 2 + 95)).resize((320, 380), Image.LANCZOS)
            S.paste(c, (i * 320, h0 + 38))
            d.text((i * 320 + 8, h0 + 10), f"{nm.replace('_', ' ')}, {'stanie' if g == 'stand' else 'galop'} (x2)",
                   fill=(230, 226, 214), font=W.font(15))
        d.text((12, 10), "Kamera gracza 1:1, 35 studow, 35 stopni", fill=(230, 226, 214), font=W.font(18))
        S.save(f("kamera_gracza"))
    if want("before"):
        cam = W.scene((800, 700), 14 if a.fast else 28)
        pose(h, baked, body, None)
        views = ((38, 14, 6.7), (150, 26, 6.7))
        new = []
        for y, p, o in views:
            W.aim(cam, mid, y, p, ortho=o)
            new.append(W.shot(f("t"), "PO"))
        baked.ob.hide_render = True
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(L.HERE, "..", "..", CFG["old"]))
        obs = [o for o in bpy.data.objects if o not in before]
        old = []
        for y, p, o in views:
            W.aim(cam, mid, y, p, ortho=o)
            old.append(W.shot(f("t"), "PRZED"))
        for o in obs:
            bpy.data.objects.remove(o, do_unlink=True)
        baked.ob.hide_render = False
        W.sheet([old[0], new[0], old[1], new[1]], 2, f("przed_po"))
    if want("icon"):
        cam = W.scene((512, 512), 48)
        bpy.context.scene.render.film_transparent = True
        pose(h, baked, body, None)
        W.aim(cam, (0, 3.0, -0.3), 42, 24, ortho=6.6)
        bpy.context.scene.render.image_settings.color_mode = "RGBA"
        bpy.context.scene.render.filepath = f("ikona")
        bpy.ops.render.render(write_still=True)
        bpy.context.scene.render.film_transparent = False
    if want("roblox"):
        cam = W.scene((640, 560), 24, sky=(0.62, 0.68, 0.78), strength=0.9, flat=True)
        ims = []
        for lab, y, p, frm in (("3/4 przod", 38, 14, stand[0]), ("tyl", 165, 26, stand[0]), ("galop", 125, 14, gal[7])):
            pose(h, baked, body, frm)
            W.aim(cam, mid, y, p, ortho=6.9)
            ims.append(W.shot(f("t"), lab))
        for pth, lab in zip(paths, ("kolor 1024", "normal 1024", "szorstkosc G, metal B")):
            c = Image.new("RGB", (640, 560), (34, 38, 48))
            c.paste(Image.open(pth).convert("RGB").resize((560, 560), Image.LANCZOS), (40, 0))
            ImageDraw.Draw(c).text((48, 8), lab, fill=(255, 255, 255), font=W.font(18), stroke_width=2, stroke_fill=(0, 0, 0))
            ims.append(c)
        W.sheet(ims, 3, f("roblox_mapy"), "Tylko mapy Roblox (kolor, normal, szorstkosc, metal), jedno slonce")
    if only is None or "json" in only or "check" in only:
        json.dump(info, open(os.path.join(out, f"{v}_pomiary.json"), "w"), ensure_ascii=False, indent=1)
    print("done", info["trojkaty"], info["wierzcholki"])
