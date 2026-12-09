"""Scene, materials and renders shared by the loot scripts (tools/loot/preview_parts.py, tools/loot/build_loot.py).

Roblox studs = Blender units. Roblox (x, y, z) with +Y up and the front at -Z becomes Blender (x, -z, y): +Z up and the
front at +Y (a turn about X, not a mirror). Colours are the game's hex (sRGB); Roblox materials are approximated with
Principled BSDF settings, enough to judge shapes, proportions and colours.
"""

import math

import bpy
from mathutils import Matrix, Vector

# Roblox -> Blender (a quarter turn about X).
R2B = Matrix.Rotation(math.radians(90), 4, 'X')

# The rarity colours of Data/Rarities (frame colour).
RARITY = {
    'common': '#9DA3AB',
    'unique': '#F2D33A',
    'heroic': '#3D8BFF',
    'legendary': '#FF9F1C',
    'mythic': '#E5302A',
}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _MATS.clear()
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.view_settings.view_transform = 'AgX' if 'AgX' in _enum(sc.view_settings, 'view_transform') else 'Filmic'
    sc.view_settings.look = 'None'
    return sc


def _enum(owner, prop):
    return [e.identifier for e in owner.bl_rna.properties[prop].enum_items]


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb(hex_colour):
    h = hex_colour.lstrip('#')
    return tuple(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))


_MATS = {}


def material(key, hex_colour, kind, alpha=1.0):
    """A material for a colour and a Roblox material name (cached by all three)."""
    name = f'{key}:{kind}:{hex_colour}:{alpha}'
    if name in _MATS:
        return _MATS[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get('Principled BSDF')
    col = (*rgb(hex_colour), 1.0)
    bsdf.inputs['Base Color'].default_value = col
    rough, metal, coat = 0.5, 0.0, 0.0
    bump_scale, bump_strength = 0.0, 0.0
    if kind in ('SmoothPlastic',):
        rough = 0.35
    elif kind == 'Plastic':
        rough = 0.55
    elif kind == 'Leather':
        rough, bump_scale, bump_strength = 0.62, 60.0, 0.08
    elif kind == 'Fabric':
        rough, bump_scale, bump_strength = 0.9, 140.0, 0.12
    elif kind in ('Wood', 'WoodPlanks'):
        rough, bump_scale, bump_strength = 0.7, 8.0, 0.05
    elif kind == 'Metal':
        rough, metal = 0.38, 0.85
    elif kind == 'Glass':
        rough, coat = 0.08, 1.0
        bsdf.inputs['Transmission Weight'].default_value = 0.35
    elif kind == 'Neon':
        bsdf.inputs['Emission Color'].default_value = col
        bsdf.inputs['Emission Strength'].default_value = 6.0
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if coat:
        bsdf.inputs['Coat Weight'].default_value = coat
    if kind in ('Wood', 'WoodPlanks'):
        # grain: the colour darker and lighter along stretched noise
        coord = nodes.new('ShaderNodeTexCoord')
        mapping = nodes.new('ShaderNodeMapping')
        mapping.inputs['Scale'].default_value = (1.5, 1.5, 22.0) if kind == 'Wood' else (1.2, 1.2, 30.0)
        noise = nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 3.0
        noise.inputs['Detail'].default_value = 6.0
        ramp = nodes.new('ShaderNodeValToRGB')
        dark = tuple(c * 0.72 for c in col[:3])
        ramp.color_ramp.elements[0].color = (*dark, 1)
        ramp.color_ramp.elements[1].color = col
        links.new(coord.outputs['Object'], mapping.inputs['Vector'])
        links.new(mapping.outputs['Vector'], noise.inputs['Vector'])
        links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
        links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    if bump_scale > 0:
        coord = nodes.new('ShaderNodeTexCoord')
        noise = nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = bump_scale
        noise.inputs['Detail'].default_value = 4.0
        bump = nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = bump_strength
        links.new(coord.outputs['Object'], noise.inputs['Vector'])
        links.new(noise.outputs['Fac'], bump.inputs['Height'])
        links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    if alpha < 1.0:
        bsdf.inputs['Alpha'].default_value = alpha
        try:
            mat.surface_render_method = 'BLENDED'
        except AttributeError:
            pass
    _MATS[name] = mat
    return mat


def ground(hex_colour='#56703A', size=60.0):
    """A large grassy ground plane with some colour variation."""
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    plane = bpy.context.object
    plane.name = 'ground'
    mat = bpy.data.materials.new('ground')
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = 0.95
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 0.6
    noise.inputs['Detail'].default_value = 8.0
    ramp = nodes.new('ShaderNodeValToRGB')
    base = rgb(hex_colour)
    ramp.color_ramp.elements[0].color = (*(c * 0.7 for c in base), 1)
    ramp.color_ramp.elements[1].color = (*(min(1, c * 1.25) for c in base), 1)
    coord = nodes.new('ShaderNodeTexCoord')
    links.new(coord.outputs['Object'], noise.inputs['Vector'])
    links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    fine = nodes.new('ShaderNodeTexNoise')
    fine.inputs['Scale'].default_value = 90.0
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.25
    links.new(coord.outputs['Object'], fine.inputs['Vector'])
    links.new(fine.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    plane.data.materials.append(mat)
    return plane


def halo(centre, radius, hex_colour, strength):
    """The rarity halo on the ground (Vfx/LootModel's "glow" image): an unlit radial gradient, `strength` 0..1."""
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=radius, fill_type='NGON', location=(centre[0], centre[1], 0.02))
    disc = bpy.context.object
    mat = bpy.data.materials.new(f'halo{hex_colour}')
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    out = nodes.get('Material Output')
    nodes.remove(nodes.get('Principled BSDF'))
    grad = nodes.new('ShaderNodeTexGradient')
    grad.gradient_type = 'SPHERICAL'
    mapping = nodes.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = (1 / radius, 1 / radius, 1)
    coord = nodes.new('ShaderNodeTexCoord')
    links.new(coord.outputs['Object'], mapping.inputs['Vector'])
    links.new(mapping.outputs['Vector'], grad.inputs['Vector'])
    power = nodes.new('ShaderNodeMath')
    power.operation = 'POWER'
    power.inputs[1].default_value = 1.6
    links.new(grad.outputs['Fac'], power.inputs[0])
    scale = nodes.new('ShaderNodeMath')
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = strength
    links.new(power.outputs['Value'], scale.inputs[0])
    emit = nodes.new('ShaderNodeEmission')
    emit.inputs['Color'].default_value = (*rgb(hex_colour), 1)
    emit.inputs['Strength'].default_value = 2.0
    clear = nodes.new('ShaderNodeBsdfTransparent')
    mix = nodes.new('ShaderNodeMixShader')
    links.new(scale.outputs['Value'], mix.inputs['Fac'])
    links.new(clear.outputs['BSDF'], mix.inputs[1])
    links.new(emit.outputs['Emission'], mix.inputs[2])
    links.new(mix.outputs['Shader'], out.inputs['Surface'])
    try:
        mat.surface_render_method = 'BLENDED'
    except AttributeError:
        pass
    disc.data.materials.append(mat)
    return disc


def light_rig(sun_strength=3.2, sky=(0.55, 0.65, 0.8), sky_strength=0.9):
    """An afternoon sun from the front left and a soft blue sky."""
    sun_data = bpy.data.lights.new('sun', 'SUN')
    sun_data.energy = sun_strength
    sun_data.angle = math.radians(3)
    sun = bpy.data.objects.new('sun', sun_data)
    sun.rotation_euler = (math.radians(42), 0, math.radians(-35))
    bpy.context.scene.collection.objects.link(sun)
    world = bpy.data.worlds.new('sky')
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (*sky, 1)
    bg.inputs['Strength'].default_value = sky_strength
    bpy.context.scene.world = world


def point_light(location, hex_colour, power, radius=0.05):
    data = bpy.data.lights.new('point', 'POINT')
    data.color = rgb(hex_colour)
    data.energy = power
    data.shadow_soft_size = radius
    obj = bpy.data.objects.new('point', data)
    obj.location = location
    bpy.context.scene.collection.objects.link(obj)
    return obj


def camera(target, distance, yaw_deg, pitch_deg, lens=50.0):
    """A camera `distance` away from `target`, `yaw_deg` round from the front (+Y), `pitch_deg` above."""
    yaw, pitch = math.radians(yaw_deg), math.radians(pitch_deg)
    t = Vector(target)
    offset = Vector((math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), math.sin(pitch))) * distance
    data = bpy.data.cameras.new('cam')
    data.lens = lens
    cam = bpy.data.objects.new('cam', data)
    cam.location = t + offset
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def render(path, width=1200, height=900, samples=96):
    sc = bpy.context.scene
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = width, height
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
