"""Grimrok's films and sheets on his real mesh (film.luau's output), his parts told apart by colour (the dump has no
textures): the weapon gold, the striking arm (with it) red-brown, the free arm blue, the legs grey-green, the head pale.
  python3 -I art/zespol/bossy/anim-grimrok/klatki.py MESHES film.json OUT [size] [mp4] [views]
Writes OUT/grimrok_<action>_klatki.png (rows: views; 10 frames: the gather, the blow in gold, after it) and, with
`mp4`, OUT/grimrok_<action>.mp4."""
import json, os, subprocess, sys
import numpy as np
src = open("tools/anim/film/mobs/render.py").read()
exec(compile(src[: src.rindex("\nmain()")], "render.py", "exec"))

COLORS = {"weapon": (0.95, 0.72, 0.22), "armW": (0.62, 0.30, 0.22), "armF": (0.28, 0.42, 0.68), "head": (0.78, 0.76, 0.66),
          "legs": (0.36, 0.46, 0.36), "body": (0.45, 0.42, 0.40)}


def classes(p):
    """A class for every vertex: the weapon by its place along the handle, the rest by the heaviest bone."""
    m = p["mesh"]
    v = np.array(m["verts"], float).reshape(-1, 3) + np.array(p["cf"][:3])
    names = [n.split(":")[-1] for n in m["boneNames"]]
    dom = np.array([names[s[2 * int(np.argmax(s[1::2]))] - 1] for s in m["weights"]])
    grip, ax = np.array([-1.30, 2.07, 0.97]), np.array([-0.509, -0.283, -0.813])
    wide = np.array([0.322, -0.939, 0.125])
    q = v - grip
    along, side = q @ ax, q @ wide
    hand = np.char.find(dom, "LeftHand") >= 0
    out = np.full(len(v), "body", dtype="<U8")
    for n, c in (("LeftArm", "armW"), ("LeftForeArm", "armW"), ("RightArm", "armF"), ("RightForeArm", "armF"),
                 ("Head", "head"), ("Neck", "head"), ("LeftUpLeg", "legs"), ("RightUpLeg", "legs"), ("LeftLeg", "legs"),
                 ("RightLeg", "legs"), ("LeftFoot", "legs"), ("RightFoot", "legs"), ("LeftToeBase", "legs"),
                 ("RightToeBase", "legs")):
        out[dom == n] = c
    out[np.char.find(dom, "RightHand") >= 0] = "armF"
    out[hand] = "armW"
    out[hand & ((along > 0.45) | (along < -0.4))] = "weapon"
    return out


def paint(look, dump):
    for i, p in look.parts.items():
        cl = classes(dump["parts"][i - 1])
        me = p["me"]
        me.materials.clear()
        order = list(COLORS)
        for c in order:
            m = bpy.data.materials.new(c)
            m.diffuse_color = (*COLORS[c], 1)
            me.materials.append(m)
        f = np.array([list(q.vertices) for q in me.polygons])
        me.polygons.foreach_set("material_index", [order.index(cl[t[0]]) for t in f])
        me.polygons.foreach_set("use_smooth", [False] * len(f))


def run():
    meshes, film_path, out = sys.argv[1:4]
    size = int(sys.argv[4]) if len(sys.argv) > 4 else 260
    mp4 = "mp4" in sys.argv[5:]
    views = next((a[2:] for a in sys.argv[5:] if a.startswith("v=")), "bok,gra").split(",")
    os.makedirs(out, exist_ok=True)
    cam, ground = setup(size)
    sh = bpy.context.scene.display.shading
    sh.color_type, sh.show_cavity = "MATERIAL", True
    for i, m in enumerate(ground.data.materials):
        m.diffuse_color = (*((0.16, 0.19, 0.17), (0.21, 0.25, 0.21))[i], 1)
    big, small = font(16), font(12)
    for film in json.load(open(film_path)):
        dump = json.load(open(f"{meshes}/Monsters.{film['model']}.json"))
        look = Look(meshes, film)
        paint(look, dump)
        tmp = f"{out}/_t{os.getpid()}.png"
        for st in film["states"]:
            fr, hit = st["frames"], st.get("hit")
            n = len(fr) - 1
            if hit is None:
                hf, pick = None, [round(n * i / 9) for i in range(10)]
            elif st["state"] in ("death", "stagger", "spawn"):
                hf = min(range(n + 1), key=lambda i: abs(fr[i]["t"] - hit))
                pick = [0, hf] + [round(hf + (n - hf) * i / 8) for i in range(1, 9)]
            else:
                hf = min(range(n + 1), key=lambda i: abs(fr[i]["t"] - hit))
                a = 9  # (0.3 s before the action)
                pick = [round(a + (hf - a) * k) for k in (0.15, 0.45, 0.8)] + [hf - 4, hf - 2, hf, hf + 3]
                pick += [round(hf + (n - 18 - hf) * k) for k in (0.35, 0.65, 0.85)]
            lo, hi = np.full(3, 1e9), np.full(3, -1e9)
            for f in fr[:: max(1, len(fr) // 20)] + ([fr[hf - 2], fr[hf], fr[hf + 2]] if hf else []):
                for e in f["parts"]:
                    q = to_b(look.world(e))
                    lo, hi = np.minimum(lo, q.min(0)), np.maximum(hi, q.max(0))
            lo[2] = 0
            mid, span = (lo + hi) / 2, max(16.0, float(max(hi - lo)) * 1.08)
            shots, vdir = {}, f"{out}/_v_{st['state']}"
            if mp4:
                os.makedirs(vdir, exist_ok=True)
            for i, f in enumerate(fr):
                if not mp4 and i not in pick:
                    continue
                look.show(f)
                ground.location = (0, -(f["travel"] % 4), 0)
                ims = []
                for v in views:
                    aim(cam, v, mid, span)
                    bpy.context.scene.render.filepath = tmp
                    bpy.ops.render.render(write_still=True)
                    ims.append(Image.open(tmp).convert("RGB"))
                if i in pick:
                    shots[i] = [x.copy() for x in ims]
                if mp4:
                    im = Image.new("RGB", (size * len(views), size))
                    for k, x in enumerate(ims):
                        im.paste(x, (k * size, 0))
                    if hf is not None and 0 <= i - hf < 3:
                        ImageDraw.Draw(im).rectangle([0, 0, im.width - 1, im.height - 1], outline=(235, 185, 60), width=5)
                    im.save(f"{vdir}/{i:05d}.jpg", quality=92)
            sheet = Image.new("RGB", (size * len(pick), 22 + size * len(views)), (18, 20, 28))
            d = ImageDraw.Draw(sheet)
            d.text((6, 2), f"grimrok  {st['state']}", font=big, fill=(240, 240, 245))
            for c, i in enumerate(pick):
                for r, x in enumerate(shots[i]):
                    sheet.paste(x, (c * size, 22 + r * size))
                d.text((c * size + 5, 26), f"{fr[i]['t'] - 0.3:.2f} s", font=small, fill=(255, 215, 90) if i == hf else (235, 235, 240))
                if i == hf:
                    d.rectangle([c * size, 22, (c + 1) * size - 1, sheet.height - 1], outline=(235, 185, 60), width=4)
            sheet.save(f"{out}/grimrok_{st['state']}_klatki.png")
            if mp4:
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(film["fps"]), "-i", f"{vdir}/%05d.jpg",
                                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", "-preset", "veryfast", "-movflags",
                                "+faststart", f"{out}/grimrok_{st['state']}.mp4"], check=True)
                for x in os.listdir(vdir):
                    os.remove(f"{vdir}/{x}")
                os.rmdir(vdir)
            print("filmed", st["state"], flush=True)
        os.path.exists(tmp) and os.remove(tmp)


run()
