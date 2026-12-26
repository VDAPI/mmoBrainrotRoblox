"""Boards and measurements of a gear set of the richer kit (lux.py): turnarounds, close-ups, the 1:1 player camera,
the Roblox-maps check and the clipping test over the game's stand, trot and gallop."""

import json
import os

import bpy  # noqa: I001
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
from PIL import Image, ImageDraw

import lux as L
import lux_view as W

RIDERS = {"zelazny_lord": "R05/zelazny_lord/v3_zelazny_lord.glb", "tropiciel": "R05/tropiciel/v3_tropiciel.glb",
          "straznik_lasu": "R02/straznik_lasu/v3_straznik_lasu.glb", "wladca_nocy": "R13/wladca_nocy/v3_wladca_nocy.glb"}
ART = os.environ.get("POSTAC_ART", "/mnt/project-files/zespol/postac")
CFG = {"riders": ("tropiciel", "zelazny_lord"),  # who sits on the boards and in the checks
       "hangs": (),  # parts that hang clear of the horse: `check` counts their points inside it in every pose
       "style": "horse", "saddle": (0, 3.7, -0.35), "gallop": 32, "trot": 8, "title": "Barwy Pogromcy Smoka",
       "old": "art/mounts/gear/gear_mountskin_dragonslayer.glb",
       # close-ups: label, yaw, pitch, target, width in studs
       "close": [
           ("plaszcz ze smoczej luski", 150, 30, (0.1, 3.2, 1.0), 2.9),
           ("naczolek ze zlamanym rogiem", 42, 14, (0, 4.95, -2.65), 2.3),
           ("siodlo, juk, kly", 72, 24, (0.2, 3.7, 0.2), 2.7),
           ("lancuch", 262, 16, (-0.3, 3.4, 0.3), 2.7),
           ("skrzydla kryzy", 28, 12, (0.7, 4.3, -1.9), 2.6),
           ("strzemie i fartuch", 66, 14, (0.9, 3.0, -1.2), 2.6),
           ("strzemie od przodu", 28, 14, (0.9, 2.95, -1.3), 2.2),
           ("tylny lek od srodka", 24, 26, (0, 4.25, 0.1), 2.2)]}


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


def poses(h, out):
    """Every pose the gear is fitted and checked in: rest, stand, six frames of the trot, ten of the gallop."""
    m = h.st.m
    fr = [("spoczynek", None), ("stanie", L.gait_frames(m, CFG["style"], 0, 2, 1, 0.1, out)[0])]
    fr += [(f"klus{i}", x) for i, x in enumerate(L.gait_frames(m, CFG["style"], CFG["trot"], 3, 6, 0.12, out))]
    return fr + [(f"galop{i}", x) for i, x in enumerate(L.gait_frames(m, CFG["style"], CFG["gallop"], 3, 10, 0.055, out))]


def old_stirrups(h, baked, gear, tri, f, more=()):
    """How much of the horse's own stirrups (hidden under the flank skirt) any camera at or above level can see, in %.
    `more`: other things in the way, (points, triangles) each (a rider's boots)."""
    m = h.st.m
    P = m.pos if f is None else L.pose_points(m, f, m.pos, m.W)
    bv = [BVHTree.FromPolygons([Vector(q) for q in p.tolist()], t.tolist()) for p, t in ((gear, tri), (P, m.faces), *more)]
    seen, at = 0, np.nonzero(h.hidden)[0]
    for i in at:
        o = Vector(P[i].tolist())
        for yaw in range(0, 360, 30):
            for pitch in (0, 20, 40):
                a, e = np.radians(yaw), np.radians(pitch)
                d = Vector((np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)))
                if all(b.ray_cast(o + d * 0.004, d, 8)[0] is None for b in bv):
                    break
            else:
                continue
            seen += 1
            break
    return round(100 * seen / len(at), 1)


def over_cape(gear, part, cp, ct, coat):
    """What stands out through a cape: gear points (and, as `kon`, the bare horse's own, for comparison) with the cape under
    them and nothing of it over them, by part: [how many, how high over it]. A cape's free lower corners are not counted: a
    point must have cloth round it on at least three of four sides."""
    bv = BVHTree.FromPolygons([Vector(q) for q in cp.tolist()], ct.tolist())
    out = {}
    lo, hi = cp.min(0), cp.max(0)
    for pts, names in ((gear, part), (coat, None)):
        for i in np.nonzero(((pts > lo - 0.02) & (pts < hi + [0, 0.5, 0])).all(1) & (pts[:, 2] > -0.05))[0]:
            p = Vector(pts[i].tolist())
            hit = bv.ray_cast(p, Vector((0, -1, 0)), 0.6)
            if hit[0] is None or hit[3] < 0.01 or bv.ray_cast(p, Vector((0, 1, 0)), 4)[0] is not None:
                continue
            round_ = sum(bv.ray_cast(p + Vector((x * 0.15, 0.3, z * 0.15)), Vector((0, -1, 0)), 1.2)[0] is not None
                         for x, z in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if round_ >= 3:
                a = out.setdefault("kon" if names is None else str(names[i]), [0, 0.0])
                a[0] += 1
                a[1] = round(max(a[1], hit[3]), 3)
    return out


def clipping(h, baked, frames, *riders):
    """Per pose: the horse out through the gear (coat, old saddle, mane; deepest), hits on turned-in edges apart; gear
    points inside the rider."""
    m = h.st.m
    cl = L.Clash(m, baked, h.coat, skip=NOT_WORN)
    hair = L.Clash(m, baked, h.coat | h.mane, skip=NOT_WORN)
    part = np.array([p.part for p in baked.st.pieces])[baked.piece]
    tri = L.Clash(m, baked, h.coat).tri
    tpart = part[tri[:, 0]]
    out = {}
    for tag, f in frames:
        P = cl.body(f)
        G0 = L.pose_points(m, f, baked.rest, baked.W) if f else baked.rest
        bad = cl.find(f, G0)
        real = [x for x in bad if not x[4]]
        res = {"skora_max": round(max([x[1] for x in real], default=0), 3), "ponad_0_05": sum(x[1] > 0.05 for x in real),
               "probek": len(real), "przy_brzegach": len(bad) - len(real)}
        for x in real:
            if x[1] > 0.05:
                res.setdefault("gdzie", []).append([str(cl.part[x[2]]), round(x[1], 3)] + [
                    round(float(c), 2) for c in m.pos[cl.idx[x[0]][0]]])
        mn = [x for x in hair.find(f, G0) if not x[4] and h.mane[hair.idx[x[0]]].any()]
        res["grzywa"] = [len(mn), round(max([x[1] for x in mn], default=0), 3)]
        if CFG["hangs"]:  # pots, rolls, lanterns: how deep in the horse the deepest point of each part is, how many are in
            bv = BVHTree.FromPolygons([Vector(q) for q in P.tolist()], m.faces.tolist())
            res["wiszace_w_koniu"] = {}
            for k in CFG["hangs"]:
                at = np.nonzero(part == k)[0]
                deep = [bv.find_nearest(Vector(G0[i].tolist()))[3] for i in at if L.parity_inside(bv, Vector(G0[i].tolist()))]
                res["wiszace_w_koniu"][k] = [len(deep), round(max(deep, default=0), 3)]
        seen = []
        for r, key in zip(riders, ["rzad_w_jezdzcu"] + [f"rzad_w_jezdzcu_{i}" for i in range(2, 9)]):
            r.sit(tag.startswith("galop"))
            r.place(f)
            legs, pts = {}, r.points()
            seen.append(old_stirrups(h, baked, G0, tri, f, [x for k, x in pts.items() if "But" in k]))
            for nm, (rp, rt) in pts.items():
                if not len(rt):
                    continue
                if "Peleryna" in nm:  # gear faces that come through his cape
                    cape = {}
                    for q, _ in BVHTree.FromPolygons([Vector(x) for x in G0.tolist()], tri.tolist()).overlap(
                            BVHTree.FromPolygons([Vector(x) for x in rp.tolist()], rt.tolist())):
                        cape.setdefault(str(tpart[q]), set()).add(q)
                    res[key + "_peleryna"] = {k: len(x) for k, x in cape.items()}
                    res[key + "_nad_peleryna"] = over_cape(G0, part, rp, rt, P)
                    continue
                bv = BVHTree.FromPolygons([Vector(q) for q in rp.tolist()], rt.tolist())
                lo, hi = rp.min(0), rp.max(0)
                at = np.nonzero(((G0 > lo) & (G0 < hi)).all(1))[0]
                for i in at:
                    if L.parity_inside(bv, Vector(G0[i].tolist())):
                        k = nm.replace("Body_", "") + "/" + str(part[i])
                        legs[k] = legs.get(k, 0) + 1
                if "Buty" in nm:  # faces that cross, too: a big plate can cut a boot without a point of it inside
                    cross = {}
                    for q, _ in BVHTree.FromPolygons([Vector(x) for x in G0.tolist()], tri.tolist()).overlap(bv):
                        cross.setdefault(str(tpart[q]), set()).add(q)
                    res[key + "_but_sciany"] = {k: len(x) for k, x in cross.items()}
            res[key] = legs
        res["stare_strzemie_widoczne"] = old_stirrups(h, baked, G0, tri, f)
        res["stare_strzemie_przy_jezdzcu"] = max(seen, default=None)
        out[tag] = res
    return out


NOT_WORN = ("Kolce", "Lancuch", "Kly", "Juki", "Strzemiona")  # rooted in other pieces or hung clear of the horse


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


def run(h, baked, paths, a, frames, info):
    out, v = a.out, a.variant
    only = set(a.only.split(",")) if a.only else None

    def want(k):
        return only is None or k in only
    f = lambda n: os.path.join(out, f"{v}_{n}.png")  # noqa: E731
    body = W.body(h.st.m, out)
    baked.ob.data.materials.clear()
    if paths:
        baked.ob.data.materials.append(L.pbr("gear", paths))
    m = h.st.m
    stand, gal = [frames[1][1]], [f for t, f in frames if t.startswith("galop")]
    riders = {}

    def rider(n):
        if n not in riders:
            riders[n] = make_rider(n)
        return riders[n]
    if want("check") or a.only == "measure":
        info["przebicia"] = clipping(h, baked, frames, *[rider(n) for n in CFG["riders"]])
        info["rozpietosc"] = round(float(np.ptp(baked.rest[:, 0])), 2)
        for k, x in info["przebicia"].items():
            print(k, {i: (j if i != "gdzie" else j[:3]) for i, j in x.items() if "jezdzcu" not in i},
                  {i: j for k2, y in x.items() if k2.startswith("rzad_w_jezdzcu") for i, j in y.items() if "But" in i})
        for n in riders.values():
            n.show(False)
        pose(h, baked, body, None)
    mid, big = CFG.get("mid", (0, 2.95, -0.35)), CFG.get("big", 1.0)  # what the wide views aim at; > 1 = room for something tall
    if want("sheet"):
        cam = W.scene((640, 600), 12 if a.fast else 28)
        ims = []
        pose(h, baked, body, stand[0])
        for lab, y, p in (("przod", 0, 8), ("bok", 90, 4), ("3/4 przod", 38, 14), ("tyl", 180, 14), ("3/4 tyl", 145, 24)):
            W.aim(cam, mid, y, p, ortho=6.7 * big)
            ims.append(W.shot(f("t"), lab))
        k = 3
        pose(h, baked, body, gal[k])
        W.aim(cam, np.array(mid) - [0, 0.2, 0], 118, 12, ortho=7.4 * big)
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
    if want("clash"):  # the coat in magenta: any speck of it on the gear is a clash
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
        # the worst poses for the feet: boots, stirrups, skirt and breastplate
        for nm in CFG["riders"]:
            r = rider(nm)
            r.show(True)
            for k in (6, 7):
                r.sit(True)
                pose(h, baked, body, gal[k])
                r.place(gal[k])
                W.aim(cam, (0.9, 3.0, -1.4), 48, 10, ortho=2.8)
                ims.append(W.shot(f("t"), f"{nm.replace('_', ' ')}, galop{k}"))
            r.show(False)
        body.data.materials.clear()
        for x in mats:
            body.data.materials.append(x)
        W.sheet(ims, 4, f("przebicia"), f"{CFG['title']} {v}: siersc konia na rozowo; nizej stopy w najgorszych klatkach")
    if only and "peek2" in only:
        cam = W.scene((760, 640), 10)
        pose(h, baked, body, stand[0])
        ims = []
        for y, p, t, o in ((90, 8, (0, 3.5, -.4), 3.0), (60, 38, (0, 3.6, -.4), 3.0), (150, 35, (0, 3.6, 0), 3.0),
                           (20, 10, (0, 3.2, -2), 2.8), (70, 8, (0, 3.3, -1.7), 2.8), (265, 15, (0, 3.2, .5), 2.6)):
            W.aim(cam, t, y, p, ortho=o)
            ims.append(W.shot(f("t")))
        W.sheet(ims, 3, f("peek2"))
    if want("close"):
        cam = W.scene((900, 760), 14 if a.fast else 40)
        pose(h, baked, body, stand[0])
        ims = []
        for lab, y, p, t, o in CFG["close"]:
            W.aim(cam, t, y, p, ortho=o)
            ims.append(W.shot(f("t"), lab))
        W.sheet(ims, 2, f("zblizenie"))
    if want("player"):
        ims = []
        for nm in CFG["riders"]:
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
                for yaw in (180 - 22, 180):
                    W.aim(cam, (0, 4.4, -0.35), yaw, 35, dist=35, fov=70)
                    ims.append((nm, g, yaw, W.shot(f("t"))))
                bpy.data.objects.remove(gr, do_unlink=True)
            r.show(False)
        main = ims[0][3].copy()
        w0, h0 = main.size
        S = Image.new("RGB", (max(w0, 640 * len(CFG["riders"])), h0 + 840), (34, 38, 48))
        S.paste(main, ((S.width - w0) // 2, 0))
        d = ImageDraw.Draw(S)
        for row, yaw in enumerate((158, 180)):
            for i, (nm, g, _, im) in enumerate([x for x in ims if x[2] == yaw]):
                c = im.crop((w0 // 2 - 80, h0 // 2 - 95, w0 // 2 + 80, h0 // 2 + 95)).resize((320, 380), Image.LANCZOS)
                S.paste(c, (i * 320, h0 + 38 + row * 420))
                d.text((i * 320 + 8, h0 + 10 + row * 420),
                       f"{nm.replace('_', ' ')}, {'stanie' if g == 'stand' else 'galop'}, {'22 st. z boku' if row == 0 else 'zza plecow'}",
                       fill=(230, 226, 214), font=W.font(14))
        d.text((12, 10), "Kamera gracza 1:1, 35 studow, 35 stopni (nizej x2)", fill=(230, 226, 214), font=W.font(18))
        S.save(f("kamera_gracza"))
    if want("rider"):  # knees, hands and boots against the gear
        ims = []
        cam = W.scene((600, 580), 10 if a.fast else 24)
        for nm in CFG["riders"]:
            r = rider(nm)
            r.show(True)
            for g, frm in (("stoi", stand[0]), ("klus", dict(frames)["klus0"]), ("galop", gal[3])):
                r.sit(g == "galop")
                pose(h, baked, body, frm)
                r.place(frm)
                for y, p, t, o in ((8, 6, (0, 3.9, -1), 4.4), (90, 5, (0, 3.6, -1.0), 4.0), (150, 22, (0, 3.9, -0.8), 4.6)):
                    W.aim(cam, t, y, p, ortho=o)
                    ims.append(W.shot(f("t"), f"{nm.replace('_', ' ')}, {g}"))
            r.show(False)
        W.sheet([ims[i * 9 + j * 3 + k] for j in range(3) for i in range(len(CFG["riders"])) for k in range(3)], 3 * len(CFG["riders"]), f("jezdziec"),
                f"{CFG['title']} {v}: stanie, klus, galop z przodu, boku i tylu")
    if want("cape"):  # the long capes over the baggage, from the camera's side and from below it
        ims = []
        cam = W.scene((620, 560), 10 if a.fast else 24)
        for nm in CFG["riders"]:
            r = rider(nm)
            r.show(True)
            for g, frm in (("stoi", stand[0]), ("galop", gal[3])):
                r.sit(g == "galop")
                pose(h, baked, body, frm)
                r.place(frm)
                for y, p in ((180, 32), (130, 14)):
                    W.aim(cam, (0, 3.6, 0.5), y, p, ortho=5.0)
                    ims.append(W.shot(f("t"), f"{nm.replace('_', ' ')}, {g}"))
            r.show(False)
        W.sheet(ims, 4, f("peleryny"), f"{CFG['title']} {v}: nic nie wychodzi przez peleryny")
    if want("before"):
        cam = W.scene((800, 700), 14 if a.fast else 28)
        pose(h, baked, body, None)
        views = ((38, 14, 6.7 * big, mid), (150, 26, 6.7 * big, mid), (52, 12, 2.6, (0.9, 2.85, -1.2)), (90, 5, 2.4, (0.9, 3.1, -1.2)),
                 (262, 16, 2.4, (-0.3, 3.4, 0.4)))
        new = []
        for y, p, o, t in views:
            W.aim(cam, t, y, p, ortho=o)
            new.append(W.shot(f("t"), "PO"))
        baked.ob.hide_render = True
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(L.HERE, "..", "..", CFG["old"]))
        obs = [o for o in bpy.data.objects if o not in before]
        old = []
        for y, p, o, t in views:
            W.aim(cam, t, y, p, ortho=o)
            old.append(W.shot(f("t"), "PRZED"))
        for o in obs:
            bpy.data.objects.remove(o, do_unlink=True)
        baked.ob.hide_render = False
        W.sheet([x for q in zip(old, new) for x in q], 2, f("przed_po"))
    if want("icon"):
        cam = W.scene((512, 512), 48)
        bpy.context.scene.render.film_transparent = True
        pose(h, baked, body, None)
        at, wide = CFG.get("icon", ((0, 3.0, -0.3), 6.6))
        W.aim(cam, at, 42, 24, ortho=wide)
        bpy.context.scene.render.image_settings.color_mode = "RGBA"
        bpy.context.scene.render.filepath = f("ikona")
        bpy.ops.render.render(write_still=True)
        bpy.context.scene.render.film_transparent = False
    if want("roblox"):
        cam = W.scene((640, 560), 24, sky=(0.62, 0.68, 0.78), strength=0.9, flat=True)
        ims = []
        for lab, y, p, frm in (("3/4 przod", 38, 14, stand[0]), ("tyl", 165, 26, stand[0]), ("galop", 125, 14, gal[7])):
            pose(h, baked, body, frm)
            W.aim(cam, mid, y, p, ortho=6.9 * big)
            ims.append(W.shot(f("t"), lab))
        for pth, lab in zip(paths, ("kolor 1024", "normal 1024", "szorstkosc G, metal B")):
            c = Image.new("RGB", (640, 560), (34, 38, 48))
            c.paste(Image.open(pth).convert("RGB").resize((560, 560), Image.LANCZOS), (40, 0))
            ImageDraw.Draw(c).text((48, 8), lab, fill=(255, 255, 255), font=W.font(18), stroke_width=2, stroke_fill=(0, 0, 0))
            ims.append(c)
        W.sheet(ims, 3, f("roblox_mapy"), "Tylko mapy Roblox (kolor, normal, szorstkosc, metal), jedno slonce")
    if only is None or only & {"check", "measure"}:
        json.dump(info, open(os.path.join(out, f"{v}_pomiary.json"), "w"), ensure_ascii=False, indent=1)
    print("done", info["trojkaty"], info["wierzcholki"])
