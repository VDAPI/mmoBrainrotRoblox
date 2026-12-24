"""Scenes of the richer mount gear kit (lux.py): the mount with its gear posed by the game's gaits, a rider in one of
the outfits (posed like Data/Mounts.RIDER), sheets, the 1:1 player camera and a check with Roblox's maps only."""

import math
import os

import bpy  # noqa: I001
from mathutils import Matrix, Vector

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lux as L
import view as VW

SEAT = 0.75  # Data/Mounts.RIDER.seatLift


def font(size):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def scene(res, samples=24, sky=(0.55, 0.6, 0.68), strength=0.75, flat=False):
    for ob in list(bpy.data.objects):
        if ob.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(ob, do_unlink=True)
    cam = L.K.setup_scene(res, samples)
    # setup_scene lights a figure facing -Y; the mount faces +Y: turn the lights with it
    for ob in bpy.data.objects:
        if ob.type == "LIGHT":
            ob.matrix_world = Matrix.Rotation(math.pi, 4, "Z") @ ob.matrix_world
    bg = bpy.context.scene.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (*sky, 1)
    bg.inputs[1].default_value = strength
    bpy.context.scene.render.threads = int(os.environ.get("MG_THREADS", 1))
    if flat:  # like Studio at noon: one sun and the sky
        for ob in list(bpy.data.objects):
            if ob.type == "LIGHT" and not ob.name.startswith("Key"):
                bpy.data.objects.remove(ob, do_unlink=True)
    return cam


def aim(cam, target, yaw, pitch, dist=None, ortho=None, fov=None):
    """yaw 0 = from the front (+Y side), 90 = from the mount's right (+X), 180 = from behind."""
    a, e = math.radians(yaw), math.radians(pitch)
    d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    t = L.vec(target)
    cam.location = t + d * (dist or 20)
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    if ortho:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho
    else:
        cam.data.type = "PERSP"
        cam.data.sensor_fit = "VERTICAL"
        cam.data.angle = math.radians(fov or 70)


def shot(path, label=None):
    im = L.K.render_to(path + ".t.png")
    if label:
        ImageDraw.Draw(im).text((10, 8), label, fill=(238, 236, 228), font=font(18), stroke_width=2,
                                stroke_fill=(20, 22, 28))
    return im


def sheet(ims, cols, path, title=None):
    w, h = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    top = 44 if title else 0
    S = Image.new("RGB", (w * cols, h * rows + top), (34, 38, 48))
    for i, im in enumerate(ims):
        S.paste(im, ((i % cols) * w, top + (i // cols) * h))
    if title:
        ImageDraw.Draw(S).text((14, 10), title, fill=(230, 226, 214), font=font(20))
    S.save(path)
    return path


class Rider:
    """An outfit GLB (tools/postac/stroje) sitting on the mount."""

    def __init__(self, glb, saddle):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=glb)
        self.obs = [o for o in bpy.data.objects if o not in before]
        self.arm = next(o for o in self.obs if o.type == "ARMATURE")
        for o in self.obs:  # (the importer's bone shapes)
            if o.type == "MESH" and not o.find_armature():
                o.hide_render = True
        self.saddle = np.asarray(saddle, float)
        self.root = bpy.data.objects.new("rider", None)
        bpy.context.scene.collection.objects.link(self.root)
        self.arm.parent = self.root
        self.arm.animation_data_clear()
        self.meshes = [o for o in self.obs if o.type == "MESH" and o.find_armature()]
        self.sit()

    def rot(self, bone, mats):
        b = self.arm.data.bones.get(bone)
        if b is None:
            return
        q = b.matrix_local.to_3x3()
        self.arm.pose.bones[bone].rotation_mode = "QUATERNION"
        self.arm.pose.bones[bone].matrix_basis = (q.inverted() @ mats @ q).to_4x4()

    def sit(self, run=False):
        def R(ax, d):
            return Matrix.Rotation(math.radians(d), 3, ax)
        for side, s in (("Left", 1), ("Right", -1)):
            self.rot(side + "UpperLeg", R("X", -70) @ R("Y", -22 * s))
            self.rot(side + "LowerLeg", R("X", 75))
            self.rot(side + "UpperArm", R("X", -24) @ R("Y", -6 * s))
            self.rot(side + "LowerArm", R("X", -46))
        for bn, d in zip(("Cape1", "Cape2", "Cape3", "Cape4"), (30, 16, 12, 10) if run else (14, 6, 10, 8)):
            self.rot(bn, R("X", d))

    def place(self, frame):
        rise, pitch, roll = frame["saddle"] if frame else (0, 0, 0)
        at = self.saddle + [0, SEAT + rise, 0]
        # Roblox pitch + = nose up; the figure faces -Y, turned to +Y
        self.root.matrix_world = (Matrix.Translation(L.vec(at)) @ Matrix.Rotation(pitch, 4, "X")
                                  @ Matrix.Rotation(math.pi, 4, "Z"))
        bpy.context.view_layer.update()

    def points(self, names=None):
        """Evaluated vertices (Roblox space) and triangles per mesh."""
        dg = bpy.context.evaluated_depsgraph_get()
        out = {}
        for o in self.meshes:
            if names and not any(n in o.name for n in names):
                continue
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            co = np.zeros(len(me.vertices) * 3)
            me.vertices.foreach_get("co", co)
            M = np.array(ev.matrix_world)
            me.calc_loop_triangles()
            tr = np.zeros(len(me.loop_triangles) * 3, int)
            me.loop_triangles.foreach_get("vertices", tr)
            out[o.name] = (L.br(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]), tr.reshape(-1, 3))
            ev.to_mesh_clear()
        return out

    def show(self, on):
        for o in self.meshes:
            o.hide_render = not on


def ground(kind="cobble"):
    me = bpy.data.meshes.new("ground")
    s = 90
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    gr = bpy.data.objects.new("ground", me)
    bpy.context.scene.collection.objects.link(gr)
    m = bpy.data.materials.new("cobble")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 0.6
    vor.feature = "DISTANCE_TO_EDGE"
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.045, 0.047, 0.052, 1)
    ramp.color_ramp.elements[1].position = 0.06
    ramp.color_ramp.elements[1].color = (0.10, 0.10, 0.105, 1)
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.92
    me.materials.append(m)
    return gr


def body(m, out):
    os.environ["MG_OUT"] = out
    VW.OUT_DIR = out
    return VW.body_obj(m.d)
