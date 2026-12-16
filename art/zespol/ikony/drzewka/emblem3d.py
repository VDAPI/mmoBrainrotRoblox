# Render raised-metal emblem icons in Cycles (bpy 5.3 module). Usage: python emblem3d.py spec.json hdir outdir [size]
import sys, json, os, math
import bpy
spec = json.load(open(sys.argv[1])); HD = sys.argv[2]; OUT = sys.argv[3]
SIZE = int(sys.argv[4]) if len(sys.argv) > 4 else 256
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 48
sc.cycles.use_denoising = True
sc.render.resolution_x = sc.render.resolution_y = SIZE
sc.render.film_transparent = False
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
wn = w.node_tree.nodes; wl = w.node_tree.links
bg = wn["Background"]; bg.inputs[1].default_value = 0.35
grad = wn.new("ShaderNodeTexGradient"); gco = wn.new("ShaderNodeTexCoord"); wr = wn.new("ShaderNodeValToRGB")
sep = wn.new("ShaderNodeSeparateXYZ"); wl.new(gco.outputs["Generated"], sep.inputs[0])
wl.new(gco.outputs["Generated"], grad.inputs[0]); wl.new(grad.outputs[0], wr.inputs[0])
wr.color_ramp.elements[0].color = (0.01, 0.012, 0.02, 1); wr.color_ramp.elements[1].color = (0.9, 0.75, 0.55, 1)
wr.color_ramp.elements[0].position = 0.45
wl.new(wr.outputs[0], bg.inputs[0])
# plane
bpy.ops.mesh.primitive_plane_add(size=2)
pl = bpy.context.object
sub = pl.modifiers.new("s", "SUBSURF"); sub.subdivision_type = "SIMPLE"; sub.levels = sub.render_levels = 8
disp = pl.modifiers.new("d", "DISPLACE")
htex = bpy.data.textures.new("h", "IMAGE"); htex.extension = "EXTEND"
disp.texture = htex; disp.texture_coords = "UV"; disp.strength = 0.24; disp.mid_level = 0
# material
mat = bpy.data.materials.new("m"); mat.use_nodes = True; pl.data.materials.append(mat)
nt = mat.node_tree; N = nt.nodes; L = nt.links
N.clear()
out = N.new("ShaderNodeOutputMaterial")
uv = N.new("ShaderNodeTexCoord")
mtex = N.new("ShaderNodeTexImage"); mtex.extension = "EXTEND"  # mask
gtex = N.new("ShaderNodeTexImage"); gtex.extension = "EXTEND"  # glow (blurred mask)
L.new(uv.outputs["UV"], mtex.inputs[0]); L.new(uv.outputs["UV"], gtex.inputs[0])
metal = N.new("ShaderNodeBsdfPrincipled"); metal.inputs["Metallic"].default_value = 1.0; metal.inputs["Roughness"].default_value = 0.3
# metal scratches
nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60; nz.inputs["Detail"].default_value = 8
L.new(uv.outputs["UV"], nz.inputs[0])
rr = N.new("ShaderNodeMapRange"); rr.inputs[3].default_value = 0.18; rr.inputs[4].default_value = 0.42
L.new(nz.outputs[0], rr.inputs[0]); L.new(rr.outputs[0], metal.inputs["Roughness"])
stone = N.new("ShaderNodeBsdfPrincipled"); stone.inputs["Roughness"].default_value = 0.85
snz = N.new("ShaderNodeTexNoise"); snz.inputs["Scale"].default_value = 9; snz.inputs["Detail"].default_value = 12
L.new(uv.outputs["UV"], snz.inputs[0])
ramp = N.new("ShaderNodeValToRGB"); L.new(snz.outputs[0], ramp.inputs[0])
ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.75
bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25; L.new(snz.outputs[0], bump.inputs["Height"]); L.new(bump.outputs[0], stone.inputs["Normal"])
vg = N.new("ShaderNodeTexGradient"); vg.gradient_type = "SPHERICAL"
vmap = N.new("ShaderNodeMapping"); vmap.inputs["Scale"].default_value = (0.62, 0.62, 1)
L.new(uv.outputs["Object"], vmap.inputs[0]); L.new(vmap.outputs[0], vg.inputs[0])
vmix = N.new("ShaderNodeMix"); vmix.data_type = "RGBA"; vmix.blend_type = "MULTIPLY"; vmix.inputs[0].default_value = 1.0
vr = N.new("ShaderNodeValToRGB"); L.new(vg.outputs[1], vr.inputs[0])
vr.color_ramp.elements[0].color = (0.25, 0.25, 0.25, 1); vr.color_ramp.elements[1].color = (1, 1, 1, 1); vr.color_ramp.elements[1].position = 0.6
L.new(ramp.outputs[0], vmix.inputs[6]); L.new(vr.outputs[0], vmix.inputs[7]); L.new(vmix.outputs[2], stone.inputs["Base Color"])
# glow emission on stone
emi = N.new("ShaderNodeEmission")
gmul = N.new("ShaderNodeMath"); gmul.operation = "POWER"; gmul.inputs[1].default_value = 1.6
L.new(gtex.outputs[0], gmul.inputs[0]); L.new(gmul.outputs[0], emi.inputs["Strength"])
add = N.new("ShaderNodeAddShader"); L.new(stone.outputs[0], add.inputs[0]); L.new(emi.outputs[0], add.inputs[1])
mix = N.new("ShaderNodeMixShader")
L.new(mtex.outputs[0], mix.inputs[0]); L.new(add.outputs[0], mix.inputs[1]); L.new(metal.outputs[0], mix.inputs[2])
L.new(mix.outputs[0], out.inputs[0])
pl.data.uv_layers.active  # plane has UVs
# camera
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = 2.0
co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
co.location = (0, 0, 5)
# lights
def area(name, loc, energy, color, size):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.color = color; l.size = size
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    d = -o.location; o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return l
from mathutils import Vector
key = area("key", Vector((-1.6, 1.9, 2.2)), 520, (1.0, 0.95, 0.88), 2.6)
rim = area("rim", Vector((2.8, -2.4, 0.8)), 170, (1.0, 0.62, 0.25), 1.0)
fill = area("fill", Vector((0, 0, 4)), 12, (0.7, 0.8, 1.0), 4)
def hexc(h):
    h = h.lstrip("#"); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x ** 2.2 for x in c) + (1,)
for it in spec:
    iid = it["id"]
    hi = bpy.data.images.load(f"{HD}/{iid}_h.png"); hi.colorspace_settings.name = "Non-Color"
    mi = bpy.data.images.load(f"{HD}/{iid}_m.png"); mi.colorspace_settings.name = "Non-Color"
    gi = bpy.data.images.load(f"{HD}/{iid}_g.png"); gi.colorspace_settings.name = "Non-Color"
    htex.image = hi; mtex.image = mi; gtex.image = gi
    gold = it.get("metal") == "gold"
    metal.inputs["Base Color"].default_value = hexc("#e3a84a") if gold else hexc(it.get("steel", "#8e939b"))
    glow = it.get("glow", "#e0902c")
    emi.inputs["Color"].default_value = hexc(glow)
    gmul.inputs[1].default_value = 1.3 if it.get("keystone") else 1.7
    ramp.color_ramp.elements[0].color = tuple(c * 0.25 for c in hexc(it.get("bg", "#18202e"))[:3]) + (1,)
    ramp.color_ramp.elements[1].color = hexc(it.get("bg", "#18202e"))
    emi_strength_scale = it.get("glowk", 0.45)
    gm2 = emi_strength_scale
    # scale emission via color brightness
    c = hexc(glow); emi.inputs["Color"].default_value = (c[0] * gm2, c[1] * gm2, c[2] * gm2, 1)
    sc.render.filepath = f"{OUT}/{iid}.png"
    bpy.ops.render.render(write_still=True)
    for im in (hi, mi, gi): bpy.data.images.remove(im)
    print("done", iid, flush=True)
