"""The check renders of "Zelazna Pani" (postac.zelazna_pani) on the woman's figure: the scene built on body B (the outfit is
modelled and skinned there, roblox_k.py cuts the woman's layers from the same GLB) goes under cialo_k.Warp, bones too, so
that she can be posed; she gets a face and a hairstyle of the game (tools/postac/glowa). inv(): a point of the woman's
space (where a cape has to hang straight) back in body B's."""

import importlib
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import bpy  # noqa: E402,I001
from mathutils import Matrix, Vector  # noqa: E402

import cialo_b  # noqa: E402
import cialo_k  # noqa: E402

WARP = cialo_k.Warp("k3")


def inv(p, part="UpperTorso"):
    """The point of body B that the warp carries to p."""
    q = p.copy()
    for _ in range(14):
        q += p - WARP.point(part, q)
    return q


def to_woman(body, objs):
    """Body, bones and layers of the open scene onto the woman's figure."""
    for part, ob in body.parts.items():
        WARP.mesh(ob, part)
    for ob in objs:
        WARP.mesh(ob)
    moved = WARP.joints()
    near = {tuple(round(c, 3) for c in v): moved[k] for k, v in cialo_b.JOINTS.items()}
    bpy.context.view_layer.objects.active = body.arm
    bpy.ops.object.mode_set(mode="EDIT")
    mw, back = body.arm.matrix_world.copy(), body.arm.matrix_world.inverted()
    bones = body.arm.data.edit_bones
    for b in bones:
        b.use_connect = False
    for b in bones:
        head = mw @ b.head
        to = near.get(tuple(round(c, 3) for c in head))
        if to is None and b.name.startswith("Cape"):
            to = WARP.point("UpperTorso", head)
        if to is not None:
            d = back.to_3x3() @ (to - head)
            b.head += d
            b.tail += d
    bpy.ops.object.mode_set(mode="OBJECT")


def glowa():
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "glowa"))
    import scena
    import twarze
    import wlosy
    import rzezba
    return scena, twarze, wlosy, rzezba


def head(body, face="face_k_calm", hair="hair_k_crown", color="#5A2E1E", skin="#D6A57C", eyes="#5E7A46", brows="brows_1", sx=0.0):
    """The game's head B with a hairstyle on the figure's neck; returns {"face": [...], "hair": [...]}."""
    scena, twarze, wlosy, rz = glowa()
    if face not in twarze.FACES:
        face = next(k for k in twarze.FACES if k.startswith("face_k")) if any(k.startswith("face_k") for k in twarze.FACES) else "face_calm"
    body.parts["Head"].hide_render = True
    shape, look = twarze.FACES[face]
    s = rz.Sculpt(shape)
    obs = list(scena.head(s, look, skin, eyes).values()) + [scena.brows(s, brows, color)]
    hs = put_hair(hair, color, sx)
    m = Matrix.Translation(Vector((sx, 0, scena.HEAD_AT))) @ Matrix.Rotation(math.pi, 4, "Z")
    for ob in obs:
        ob.matrix_world = m
    return {"face": obs, "hair": hs}


_kits = {}


def put_hair(hair, color="#5A2E1E", sx=0.0):
    scena, _, wlosy, _ = glowa()
    if not hair:
        return []
    if hair not in _kits:
        _kits[hair] = importlib.import_module(f"fryzury.{hair}").build()
    hs = list(wlosy.to_blender(_kits[hair], hair, color).values())
    for ob in hs:
        ob.matrix_world = Matrix.Translation(Vector((sx, 0, scena.HEAD_AT))) @ Matrix.Rotation(math.pi, 4, "Z")
    return hs


def skin_colour(skin="#D6A57C"):
    scena = glowa()[0]
    for m in bpy.data.materials:
        if m.name.startswith("B_Skin") and m.use_nodes:
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*scena.lin(skin), 1)
