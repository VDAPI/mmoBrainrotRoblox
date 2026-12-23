"""Films monsters' motions: tools/anim/film/mobs/sim.luau's frames on the real meshes (tools/anim/meshdump's zip).

  python3 -I tools/anim/film/mobs/render.py --meshes DIR --film sim.json --out DIR [--size 300] [--cols 8] [--mp4]
      [--views bok,gra]

Per monster: <id>_klatki.png (a row per state and view: COLS frames spread over it, the blow's frame in gold) and with
--mp4 <id>.mp4 (every state in turn, the views side by side; the ground slides under a moving monster at its real speed,
so a sliding foot shows). Camera: `bok` from the monster's right, `gra` the player's (3/4 from the front, above),
`przod` the front. Roblox (x, y, z) -> Blender (x, -z, y).
"""
import argparse, json, os, subprocess, sys
import numpy as np
import bpy
from PIL import Image, ImageDraw, ImageFont

VIEWS = {"bok": (1.0, 0.0, 0.16), "gra": (0.62, 0.72, 0.5), "przod": (0.18, 1.0, 0.2)}
NAMES = {"idle": "stoi", "walk": "chodzi", "trot": "wraca", "run": "goni", "attack1": "cios 1", "attack2": "cios 2",
         "attack3": "cios 3", "attack4": "cios 4", "cast": "zdolność", "heavy": "ciężki cios", "crush": "zmiażdżenie",
         "pounce": "skok", "throw": "rzut", "hit": "oberwał", "stun": "ogłuszony", "death": "śmierć", "turn": "obrót",
         "alert": "zauważył", "spawn": "pojawia się"}


def font(n):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", n)


def mat(c):
    m = np.eye(4)
    m[:3, 3] = c[:3]
    m[:3, :3] = np.array(c[3:12]).reshape(3, 3)
    return m


def to_b(p):
    return np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1)


def dense(skin, n, k):
    w = np.zeros((n, max(1, k)))
    for i, s in enumerate(skin):
        for j in range(0, len(s), 2):
            w[i, s[j] - 1] += s[j + 1]
    t = w.sum(1, keepdims=True)
    return w / np.where(t > 0, t, 1)


class Look:
    """The monster's visible parts as Blender meshes."""

    def __init__(self, dirn, film):
        d = json.load(open(f"{dirn}/Monsters.{film['model']}.json"))
        self.scale, self.parts, self.skins, self.film = film["scale"], {}, {}, film
        tint = film.get("tint")
        tint = [int(tint[i:i + 2], 16) / 255 for i in (1, 3, 5)] if tint else [1, 1, 1]
        for i, p in enumerate(d["parts"], 1):
            m = p.get("mesh")
            if not m:
                continue
            v = np.array(m["verts"], float).reshape(-1, 3)
            f = np.array(m["faces"], np.int32).reshape(-1, 3)
            me = bpy.data.meshes.new(p["name"])
            me.from_pydata(to_b(v).tolist(), [], f.tolist())
            uv = me.uv_layers.new()
            uvs = np.array(m["uvs"], float).reshape(-1, 2)
            uvs[:, 1] = 1 - uvs[:, 1]
            uv.data.foreach_set("uv", uvs.ravel())
            me.polygons.foreach_set("use_smooth", [True] * len(f))
            mt = bpy.data.materials.new(p["name"])
            mt.use_nodes = True
            bsdf = mt.node_tree.nodes["Principled BSDF"]
            tex = p.get("texture")
            fn = tex and next((x for x in os.listdir(dirn) if x.startswith(tex + ".") and x.endswith(".rgb")), None)
            if fn:
                w, h = map(int, fn[len(tex) + 1:-4].split("x"))
                a = np.frombuffer(open(f"{dirn}/{fn}", "rb").read(), np.uint8).reshape(h, w, 3)[::-1] / 255.0 * tint
                rgba = np.ones((h, w, 4), np.float32)
                rgba[..., :3] = np.clip(a * 1.25, 0, 1)
                img = bpy.data.images.new(tex, w, h)
                img.pixels.foreach_set(rgba.ravel())
                img.pack()
                node = mt.node_tree.nodes.new("ShaderNodeTexImage")
                node.image = img
                mt.node_tree.links.new(node.outputs[0], bsdf.inputs["Base Color"])
                mt.node_tree.nodes.active = node
            me.materials.append(mt)
            ob = bpy.data.objects.new(p["name"], me)
            bpy.context.collection.objects.link(ob)
            self.parts[i] = dict(ob=ob, me=me, v=v, size=np.array(p["size"]), w={}, skin=m.get("weights") or [],
                                 nb=len(m.get("boneNames") or []))

    def world(self, e):
        p = self.parts[e["p"]]
        v = np.array(e["pos"]).reshape(-1, 3) if "pos" in e else p["v"]
        v = v * (np.array(e["size"]) / p["size"])
        m = mat(e["cf"])
        q = v @ m[:3, :3].T + m[:3, 3]
        if e.get("bones"):
            key = e.get("skin", "")
            if key not in p["w"]:
                p["w"][key] = dense(self.film["skins"][key] if key else p["skin"], len(p["v"]), len(e["bones"]))
            w = p["w"][key]
            ms = np.array([mat(b) for b in e["bones"]])
            h = np.concatenate([q, np.ones((len(q), 1))], 1)
            q = np.einsum("vb,bij,vj->vi", w, ms[:, :3, :], h, optimize=True)
        return q

    def show(self, fr):
        on = {e["p"] for e in fr["parts"]}
        for i, p in self.parts.items():
            p["ob"].hide_render = i not in on
        for e in fr["parts"]:
            p = self.parts[e["p"]]
            p["me"].vertices.foreach_set("co", to_b(self.world(e)).ravel())
            p["me"].update()

    def drop(self):
        for p in self.parts.values():
            bpy.data.objects.remove(p["ob"])
            bpy.data.meshes.remove(p["me"])


def setup(size):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.compression = 5
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_shadows, sh.show_cavity = "STUDIO", "TEXTURE", True, False
    sh.background_type = "VIEWPORT"
    sh.background_color = (0.30, 0.34, 0.42)
    sc.display.render_aa = "FXAA"
    sc.view_settings.view_transform = "Standard"
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    cam.data.clip_end = 500
    bpy.context.collection.objects.link(cam)
    sc.camera = cam
    # the ground: a checker of 2-stud tiles, moved under the monster
    n = 30
    verts, faces, mats = [], [], []
    for x in range(-n, n):
        for y in range(-n, n):
            k = len(verts)
            verts += [(x * 2, y * 2, 0), (x * 2 + 2, y * 2, 0), (x * 2 + 2, y * 2 + 2, 0), (x * 2, y * 2 + 2, 0)]
            faces.append((k, k + 1, k + 2, k + 3))
            mats.append((x + y) % 2)
    me = bpy.data.meshes.new("ground")
    me.from_pydata(verts, [], faces)
    for i, c in enumerate(((0.20, 0.24, 0.20), (0.26, 0.31, 0.25))):
        m = bpy.data.materials.new(f"g{i}")
        img = bpy.data.images.new(f"g{i}", 4, 4)
        img.pixels.foreach_set(np.tile(np.array([*c, 1], np.float32), 16))
        m.use_nodes = True
        nd = m.node_tree.nodes.new("ShaderNodeTexImage")
        nd.image = img
        m.node_tree.nodes.active = nd
        me.materials.append(m)
    me.polygons.foreach_set("material_index", mats)
    me.uv_layers.new()
    g = bpy.data.objects.new("ground", me)
    bpy.context.collection.objects.link(g)
    return cam, g


def aim(cam, view, mid, span):
    from mathutils import Vector
    d = Vector(VIEWS[view]).normalized()
    cam.location = Vector(mid) + d * 100
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = span


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meshes", required=True)
    ap.add_argument("--film", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--size", type=int, default=260)
    ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("--views", default="bok,gra")
    ap.add_argument("--mp4", action="store_true")
    ap.add_argument("--label", default="")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    views = a.views.split(",")
    cam, ground = setup(a.size)
    tmp = os.path.join(a.out, f"_t{os.getpid()}.png")
    big, small = font(16), font(12)
    for film in json.load(open(a.film)):
        look = Look(a.meshes, film)
        rest = np.concatenate([to_b(look.world(e)) for e in film["states"][0]["frames"][0]["parts"]])
        lo, hi = rest.min(0), rest.max(0)
        base = max(hi - lo)
        sheet_rows, n = [], 0
        vdir = os.path.join(a.out, "_v_" + film["id"] + a.label)
        if a.mp4:
            os.makedirs(vdir, exist_ok=True)
        for st in film["states"]:
            fr = st["frames"]
            pick = {round(i * (len(fr) - 1) / (a.cols - 1)) for i in range(a.cols)}
            hit = st.get("hit")
            hf = None
            if hit is not None:
                hf = min(range(len(fr)), key=lambda i: abs(fr[i]["t"] - hit))
                if st["state"] not in ("death", "hit"):
                    end = min(len(fr) - 1, round(hf * 1.75))
                    pick = {round(i * hf / (a.cols - 4)) for i in range(a.cols - 3)}
                    pick |= {round(hf + (end - hf) * i / 3) for i in (1, 2, 3)}
            # frame the whole state
            lo2, hi2 = lo.copy(), hi.copy()
            for f in fr[::max(1, len(fr) // 12)]:
                for e in f["parts"]:
                    q = to_b(look.world(e))
                    lo2, hi2 = np.minimum(lo2, q.min(0)), np.maximum(hi2, q.max(0))
            lo2[2] = min(lo2[2], 0)
            mid = (lo2 + hi2) / 2
            span = max(base * 1.35, float(max(hi2 - lo2)) * 1.12)
            rows = {v: [] for v in views}
            for i, f in enumerate(fr):
                if i not in pick and not a.mp4:
                    continue
                look.show(f)
                ground.location = (0, -(f["travel"] % 4), 0)
                ground.rotation_euler = (0, 0, -f["yaw"])
                ims = []
                for v in views:
                    aim(cam, v, mid, span)
                    bpy.context.scene.render.filepath = tmp
                    bpy.ops.render.render(write_still=True)
                    ims.append(Image.open(tmp).convert("RGB"))
                gold = hf is not None and i == hf
                if a.mp4:
                    im = Image.new("RGB", (a.size * len(views), a.size))
                    for k, x in enumerate(ims):
                        im.paste(x, (k * a.size, 0))
                    d = ImageDraw.Draw(im)
                    d.text((10, 8), NAMES.get(st["state"], st["state"]), font=big, fill=(240, 240, 245))
                    if hf is not None and 0 <= i - hf < 4:
                        d.rectangle([0, 0, im.width - 1, im.height - 1], outline=(235, 185, 60), width=5)
                    im.save(f"{vdir}/{n:05d}.jpg", quality=92)
                    n += 1
                if i in pick:
                    for v, x in zip(views, ims):
                        d = ImageDraw.Draw(x)
                        d.text((5, 4), f"{f['t']:.2f}", font=small, fill=(255, 215, 90) if gold else (235, 235, 240))
                        if gold:
                            d.rectangle([0, 0, a.size - 1, a.size - 1], outline=(235, 185, 60), width=4)
                        rows[v].append(x)
            for v in views:
                sheet_rows.append((st["state"], v, rows[v]))
        w = max(len(r[2]) for r in sheet_rows)
        sheet = Image.new("RGB", (70 + w * a.size, 26 + len(sheet_rows) * a.size), (18, 20, 28))
        d = ImageDraw.Draw(sheet)
        d.text((8, 4), f"{film['id']} {a.label}  [{film['kind']} / {film['style']}]", font=big, fill=(240, 240, 245))
        for r, (s, v, ims) in enumerate(sheet_rows):
            d.text((4, 30 + r * a.size), f"{s}\n{v}", font=small, fill=(220, 220, 230))
            for c, x in enumerate(ims):
                sheet.paste(x, (70 + c * a.size, 26 + r * a.size))
        sheet.save(f"{a.out}/{film['id']}{a.label}_klatki.png", compress_level=3)
        if a.mp4:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(film["fps"]), "-i", f"{vdir}/%05d.jpg",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "24", "-preset", "veryfast", "-movflags",
                            "+faststart", f"{a.out}/{film['id']}{a.label}.mp4"], check=True)
            for x in os.listdir(vdir):
                os.remove(f"{vdir}/{x}")
            os.rmdir(vdir)
        look.drop()
        print("filmed", film["id"], flush=True)
    if os.path.exists(tmp):
        os.remove(tmp)


main()
