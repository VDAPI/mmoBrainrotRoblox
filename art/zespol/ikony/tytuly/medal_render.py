# Render medali w Cycles. python medal_render.py mapa.json katalog [id,id | od:do]
import sys, json, os, time, math, numpy as np, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import medal_mapy as mm
from mathutils import Vector
from PIL import Image, ImageFilter, ImageEnhance
from scipy import ndimage as nd
spec = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
if len(sys.argv) > 3:
    a = sys.argv[3]
    if ":" in a: i, j = a.split(":"); spec = spec[int(i or 0):int(j) if j else None]
    else: spec = [x for x in spec if x["id"] in a.split(",")]
N = mm.OUTN; SIZE = 256
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 10; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 3; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .03
sc.render.threads_mode = "FIXED"; sc.render.threads = 2; sc.render.resolution_x = sc.render.resolution_y = SIZE
sc.render.film_transparent = True; sc.view_settings.view_transform = "Khronos PBR Neutral"
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
# otoczenie: ciemne, z cieplym oknem z lewej u gory, zimna listwa z prawej u dolu
eh, ew = 128, 256; v, u = np.mgrid[0:eh, 0:ew]; el = (v + .5) / eh * math.pi - math.pi / 2; az = (u + .5) / ew * 2 * math.pi - math.pi
D = np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], -1)
def blob(d, w, c, s):
    d = np.array(d, float); d /= np.linalg.norm(d); return np.exp(-(np.arccos(np.clip(D @ d, -1, 1)) / w) ** 4)[..., None] * np.array(c) * s
env = np.full((eh, ew, 3), .06) + blob((-1, 1.3, 1.1), .55, (1, .93, .8), 5.2) + blob((0, .3, 1), .30, (1, .96, .9), .75) + blob((1.2, -1, .8), .30, (.55, .75, 1), 1.9) + blob((-1.3, -.5, .5), .25, (1, .7, .4), 1.0) + blob((.8, 1.4, .5), .22, (.9, .95, 1), 1.8)
ei = bpy.data.images.new("env", ew, eh, float_buffer=True); ei.colorspace_settings.name = "Non-Color"
ei.pixels.foreach_set(np.dstack([env, np.ones((eh, ew))]).astype("f4").ravel()); ei.pack() if False else None
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; et = w.node_tree.nodes.new("ShaderNodeTexEnvironment"); et.image = ei
w.node_tree.links.new(et.outputs[0], w.node_tree.nodes["Background"].inputs[0]); w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
# siatka
me = bpy.data.meshes.new("m"); g = np.linspace(-1, 1, N); GX, GY = np.meshgrid(g, g); co = np.dstack([GX, GY, np.zeros((N, N))]).astype("f4")
idx = np.arange(N * N).reshape(N, N); F = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
F = F[(np.hypot(GX, GY)[:-1, :-1].ravel() < .995)]
me.vertices.add(N * N); me.loops.add(F.size); me.polygons.add(len(F)); me.vertices.foreach_set("co", co.ravel()); me.loops.foreach_set("vertex_index", F.ravel().astype("i4"))
me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype="i4")); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.update()
ob = bpy.data.objects.new("o", me); sc.collection.objects.link(ob)
mat = bpy.data.materials.new("m"); mat.use_nodes = True; me.materials.append(mat); nt = mat.node_tree; b = nt.nodes["Principled BSDF"]
tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = (.5, .5, 0); mp.inputs["Scale"].default_value = (.5, .5, 1); nt.links.new(tc.outputs["Object"], mp.inputs[0])
IM = {}
for k in ("c", "e", "p"):
    im = bpy.data.images.new(k, N, N, float_buffer=True, alpha=True); im.colorspace_settings.name = "Non-Color"; t = nt.nodes.new("ShaderNodeTexImage"); t.image = im; t.extension = "EXTEND"; nt.links.new(mp.outputs[0], t.inputs[0]); IM[k] = (im, t)
nt.links.new(IM["c"][1].outputs[0], b.inputs["Base Color"]); nt.links.new(IM["e"][1].outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.0
sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(IM["p"][1].outputs[0], sp.inputs[0]); nt.links.new(sp.outputs[0], b.inputs["Metallic"]); nt.links.new(sp.outputs[1], b.inputs["Roughness"]); nt.links.new(sp.outputs[2], b.inputs["Alpha"])
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = 2.0; c = bpy.data.objects.new("c", cam); sc.collection.objects.link(c); sc.camera = c; c.location = (0, 0, 5)
def area(loc, en, col, size):
    l = bpy.data.lights.new("l", "AREA"); l.energy = en; l.color = col; l.size = size; o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
area((-1.9, 2.3, 2.1), 95, (1, .94, .84), .9); area((2.4, -2.2, 1.2), 26, (.6, .78, 1), 1.0)
def setimg(k, a): IM[k][0].pixels.foreach_set(a[::-1].astype("f4").ravel()); IM[k][0].update()
one = np.ones((N, N))
for it in spec:
    t0 = time.time(); d = mm.build(it); co[..., 2] = d["h"][::-1]; me.vertices.foreach_set("co", co.ravel()); me.update()
    setimg("c", np.dstack([d["c"], one])); setimg("e", np.dstack([d["e"], one])); setimg("p", np.dstack([d["m"], d["g"], d["a"], one]))
    t1 = time.time(); f = f"{OUT}/title_{it['id']}.png"; sc.render.filepath = f + ".raw.png"; bpy.ops.render.render(write_still=True)
    im = Image.open(f + ".raw.png").convert("RGBA"); A = np.array(im, float); al = A[..., 3] / 255; rgb = A[..., :3] / 255
    lum = rgb.mean(-1, keepdims=True); rgb = lum + (rgb - lum) * 1.0; rgb = np.clip(rgb, 0, 1); rgb = rgb + 0.03 * (rgb * rgb * (3 - 2 * rgb) - rgb) * 2
    bl = nd.gaussian_filter(rgb, (1.1, 1.1, 0)); rgb = np.clip(rgb + .40 * (rgb - bl), 0, 1)
    o = np.clip(nd.gaussian_filter(nd.grey_dilation(al, size=(3, 3)), .7), 0, 1)   # ciemny kontur 1 px
    na = np.maximum(al, o * .92); rgb = rgb * (al / np.maximum(na, 1e-6))[..., None] + np.array([.05, .04, .04]) * (1 - al / np.maximum(na, 1e-6))[..., None]
    Image.fromarray((np.dstack([np.clip(rgb, 0, 1), na]) * 255 + .5).astype("u1"), "RGBA").save(f, optimize=True); os.remove(f + ".raw.png")
    print("ok", it["id"], f"{t1 - t0:.1f}+{time.time() - t1:.1f}s", flush=True)
