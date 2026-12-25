#!/usr/bin/env python3
"""The boss halls modelled in Blender (docs/zespol/bossy): from the art to the game, by the caves' way
(tools/kit/cave_models.py, Data/CaveModels, Logic/CaveModels, Util/CaveModels).

    python3 tools/kit/boss_halls.py [--only grimrok] [--no-glb]

One hall is one GLB (every object once, one material slot = one colour) and one JSON with where the objects stand. Out:
  * art/zespol/bossy/do_importu/cave_pack_<boss>_01.glb: every mesh under `cave_<boss>_<object>_01_<slot>__<Material>`
    and the marker `cave_pack_<boss>_01__ref` (tools/studio/sort_imports.luau -> Assets.Kit.cave),
  * src/shared/Data/CaveModels/Models/<boss>.luau and Maps/dungeon_<region>.luau.
Then `stylua src/shared/Data/CaveModels`. A new hall: an entry in HALLS, two `require` lines in Data/CaveModels/init.luau,
its terrain in Data/CaveShapes.

An entry: `materials` slot -> Roblox material, `clear` slot -> transparency, `fx` slot (or object.slot) -> behaviour
(TownFxController), `fires` object -> points a flame's particles rise from (scaled model points), `sign` object -> the name
by which the boss script finds and lights it (server Entities/HallSign), `solid` object -> collision: a list of boxes
{ x0, y0, z0, x1, y1, z1 } in the object's Blender axes, or a number: at most that many boxes made round its meshes;
objects not named are decoration. `lights` are in game points; they hang on `holder`, an object that stands unturned at
the hall's middle; `lamps` object -> lights of every copy of it, in its own Blender axes; `still`: the
dressing's particles (kinds of its life points) that would not go out with the models' flames.
"""
import argparse, json, math, os, re

import bpy
import numpy as np

import cave_models as base

ART = os.path.join(base.ROOT, 'art/zespol/bossy')
OUT = os.path.join(ART, 'do_importu')

WARM, COLD = '#FFBA75', '#B1D2FF'


def fill(color, b):
    """Two lamps high over the entry and the middle of the ring: the engine drops lamps far from the camera, so the floor
    round the fighters needs its own light."""
    return [(0, 30, 34, color, 60, b), (0, 34, -22, color, 60, b)]


def steps(n, x, front, rise, run, back, top):
    """A flight of `n` steps of boxes as wide as x, each reaching back to `back`."""
    return [(-x, front + run * k, top - 6, x, back, top - rise * (n - 1 - k)) for k in range(n)]


def half_steps():
    """Morvane's half-round steps (r 27, 24, 21, 18, one stud each) in slices."""
    out = []
    for k, r in enumerate((27.0, 24.0, 21.0, 18.0)):
        for t in (12, 38, 64):
            a = math.radians(t + 13)
            out.append((-r * math.cos(math.radians(t)), -r * math.sin(a), -1, r * math.cos(math.radians(t)), 28, k + 1 + (.1 if k == 3 else 0)))
    return out


HALLS = {
    'grimrok': {
        'map': 'dungeon_meadows', 'art': 'sala-grimrok/v2a.glb', 'place': 'sala-grimrok/uklad.json', 'holder': 'posadzka',
        'replaces': ['WarTotem_*', 'GrimrokThrone', 'GalleryWest', 'GalleryEast', 'ChamberTrophies'],
        'materials': {
            'drewno': 'Wood', 'drewno2': 'Wood', 'drewno3': 'WoodPlanks', 'belki': 'Wood', 'kosc': 'Limestone', 'kosc2': 'Limestone',
            'pustka': 'SmoothPlastic', 'zelazo': 'Metal', 'rdza': 'CorrodedMetal', 'stal': 'Metal', 'braz': 'Metal',
            'patyna': 'CorrodedMetal', 'zloto': 'Metal', 'lina': 'Fabric', 'futro': 'Fabric', 'futro2': 'Fabric', 'skora': 'Fabric',
            'plotno': 'Fabric', 'rudy': 'Fabric', 'ochra': 'Fabric', 'zielen': 'Fabric', 'granat': 'Fabric', 'szron': 'Fabric',
            'szron2': 'Fabric', 'kamien': 'Slate', 'kamien2': 'Slate', 'popiol': 'Ground', 'zar': 'Neon', 'ogien': 'Neon',
            'plomien': 'Neon', 'runa': 'Neon'},
        'fx': {'zar': 'glow', 'runa': 'glow'},
        'fires': {'kosz_ognia': [(0, 0, 11)]},
        'sign': {'beben': 'drum', 'beben_lapa': 'drum'},
        'solid': {
            'totem': [(-1.4, -1.4, -1, 1.4, 1.4, 14)],
            'galeria': [(-9, -.9, -1, 9, 3.4, 14.4), (-21, .2, -1, -9, 5, 14.4), (9, .2, -1, 21, 5, 14.4)],
            'podest': steps(4, 9.4, -26.8, .95, 1.9, -17, -.1),
            'kosz_ognia': [(-2.4, -2.4, -1, 2.4, 2.4, 10)],
            'stojak': [(-3.4, -1.5, -1, 3.4, 1.5, 10)],
            'kly_wejscia': [(-24.6, -2.4, -1, -16.4, 2.4, 14), (16.4, -2.4, -1, 24.6, 2.4, 14)],
            'tron_cialo': 10, 'sciana_e': 12, 'sciana_w': 12, 'pomost': 4, 'wieza': 5, 'wieza_niska': 5, 'wieza_ruina': 4,
            'lup_skrzynie': 3, 'lup_woz': 3},
        'lights': [(31, 12.5, -88, WARM, 60, 1.1), (-31, 12.5, -88, WARM, 60, 1.1), (70.98, 12.5, -42.35, WARM, 48, 1.5),
                   (-72.82, 12.5, -37.95, WARM, 48, 1.5), (70.98, 12.5, 22.35, WARM, 48, 1.5), (-68.87, 12.5, 26.62, WARM, 48, 1.5),
                   (95.5, 24.5, -33.5, WARM, 44, 1.4), (-95.5, 24.5, -33.5, WARM, 44, 1.4), (0, 56, -139, COLD, 60, 1.6),
                   *fill('#F0D2AC', 1.1)],
        'light': {'ambient': '#9EA4B2', 'outdoorAmbient': '#7C8494', 'fogColor': '#1A1F2A', 'tint': '#EEF0FA', 'fogEnd': 440,
                  'saturation': 0, 'atmosphere': {'density': .24, 'haze': .25, 'glare': 0, 'color': '#242D3E', 'decay': '#12161E'},
                  'colors': {'Rock': '#5C6470', 'Slate': '#545B68', 'Ground': '#5E5244'}},
    },
    'morvane': {
        'map': 'dungeon_duskwood', 'art': 'sala-morvane/v2.glb', 'place': 'sala-morvane/rozmieszczenie.json', 'holder': 'medalion',
        'replaces': ['TombSarcophagus_*', 'GhostBasket_*', 'TombChandelier', 'MorvaneSarcophagus', 'GalleryMourner_*'],
        'materials': {
            'kamien': 'Slate', 'kamien_j': 'Slate', 'kamien_c': 'Slate', 'cien': 'Basalt', 'ciern': 'Slate', 'marmur': 'Marble',
            'marmur_c': 'Marble', 'krol': 'Limestone', 'mozaika_a': 'Basalt', 'mozaika_b': 'Basalt', 'inkrust': 'Slate',
            'zelazo': 'CorrodedMetal', 'srebro': 'Metal', 'tkanina': 'Fabric', 'wosk': 'SmoothPlastic', 'plomien': 'Neon',
            'blask': 'Neon', 'mgla': 'SmoothPlastic', 'snop': 'Neon'},
        'clear': {'mgla': .88, 'snop': .97},
        'fx': {'posag_glowa.blask': 'glow', 'sarkofag_krolowej.blask': 'glow'},
        'sign': {'sarkofag_straznika': 'grave'},
        'solid': {
            'filar': [(-1.75, -1.75, -1, 1.75, 1.75, 28)],
            'galeria': [(-17.4, -1.3, -1, 17.4, 2.6, 17.5)], 'galeria_zawalona': [(-17.4, -1.3, -1, 17.4, 2.6, 17.5)],
            'sarkofag_rycerza': [(-6.7, -3.3, -1, 6.7, 3.3, 6.2)], 'sarkofag_otwarty': 3,
            'sarkofag_straznika': [(-10.8, -6, -1, 10.8, 6, 9.4)],
            'podest': half_steps() + [(-10.6, 3.4, -1, 10.6, 20.6, 12.7), (-13.6, 2.6, -1, -9.6, 6.6, 10.4), (9.6, 2.6, -1, 13.6, 6.6, 10.4),
                                      (-19.5, -25.5, -1, -9.5, -16.5, 6)],
            'sarkofag_krolowej': [(-16.6, -5.7, -2, 16.6, 5.7, 9)],
            'luk_absydy': [(-24.1, -2.6, -1, -18.7, 5, 25), (18.7, -2.6, -1, 24.1, 5, 25)],
            'zebro_absydy': [(-1.5, -1.5, -1, 1.5, 1.5, 14)],
            'portal': [(-13, -1.6, -1, -8, 3, 17), (8, -1.6, -1, 13, 3, 17)]},
        'lights': [(-20, 7, -96, '#FFB066', 26, .8), (20, 7, -96, '#FFB066', 26, .8), (60.9, 19, -64.9, '#FFB066', 36, 1.3),
                   (-60.9, 19, -64.9, '#FFB066', 36, 1.3), (76, 19, 20.7, '#FFB066', 36, 1.3), (-76, 19, 20.7, '#FFB066', 36, 1.3),
                   (0, 11, -108, '#A9C8E8', 30, 1.6), (0, 34, -149, '#8FB0E0', 40, 2.4),
                   *fill('#BCC8EC', 1)],
        'spots': [((-11, 56, -111), (0, 33, -132), '#C4D8F6', 60, 5, 88)],
        'light': {'ambient': '#989EBA', 'outdoorAmbient': '#787EA0', 'fogColor': '#141824', 'tint': '#E8EAFF', 'fogEnd': 440,
                  'saturation': -.04, 'atmosphere': {'density': .28, 'haze': .2, 'glare': 0, 'color': '#20263A', 'decay': '#10121E'},
                  'colors': {'Slate': '#565966', 'Basalt': '#3A3B46'}},
    },
    'azgor': {
        'map': 'dungeon_ashen', 'art': 'sala-azgor/v2a.glb', 'place': 'sala-azgor/v2a_ustawienie.json', 'holder': 'posadzka',
        'replaces': ['LavaMoat_*', 'FurnaceColumn_*', 'MoatRail', 'FurnaceMaw', 'HornedNozzle_*', 'FurnaceLedge_*'],
        'materials': {
            'bazalt': 'Basalt', 'bazalt2': 'Basalt', 'bazalt3': 'Basalt', 'twarz': 'Slate', 'twarz2': 'Slate', 'kolos': 'Slate',
            'kolos2': 'Slate', 'czern': 'Slate', 'braz': 'Metal', 'braz2': 'Metal', 'zelazo': 'CorrodedMetal',
            'zelazo2': 'CorrodedMetal', 'skora': 'Fabric', 'drewno': 'Wood', 'skorupa': 'Basalt', 'inkrust': 'Slate',
            'inkrust2': 'Slate', 'lawa': 'Neon', 'zar': 'Neon', 'zar2': 'Neon', 'oczy': 'Neon', 'runa': 'Neon'},
        'clear': {'runa': .35},
        'fx': {'lawa': 'lava', 'oczy': 'glow'},
        'sign': {'paszcza_lawa': 'lava', 'paszcza_twarz': 'lava', 'slup_kajdan': 'runes', 'slup_kajdan_zlamany': 'runes',
                 'lancuch_napiety': 'runes', 'lancuch_zerwany': 'runes'},
        'solid': {
            'slup_zaru': [(-2, -2, -1.5, 2, 2, 14)], 'zebro': [(-3.4, 105.6, -1, 3.4, 118, 28)],
            'bazalt_slupy': [(-11, -10, -2, 11, 3.4, 28)], 'miech': [(-14, -6.4, -1, 14.6, 6.4, 24)],
            'paszcza_twarz': [(-38, 96, -2, 38, 122, 44)]},
        'lights': [(0, 20, -111, '#FF7A30', 36, 3), (0, 10, -90, '#FF8A48', 60, 2), (46, 9, -96, '#FF8A48', 34, 1.3),
                   (-46, 9, -96, '#FF8A48', 34, 1.3), (76, 34, -44, '#BCC8E0', 52, 1.5), (-76, 34, -44, '#BCC8E0', 52, 1.5),
                   (84, 32, 4, '#BCC8E0', 48, 1.4), (-84, 32, 4, '#BCC8E0', 48, 1.4), (26, 46, -74, '#A9BCE0', 46, 1.2),
                   (-26, 46, -74, '#A9BCE0', 46, 1.2), *fill('#E8CDB4', 1.2)],
        'light': {'ambient': '#A2A8B6', 'outdoorAmbient': '#80889A', 'fogColor': '#20222A', 'tint': '#ECF0F6', 'fogEnd': 480,
                  'saturation': 0, 'atmosphere': {'density': .24, 'haze': .25, 'glare': 0, 'color': '#2C303C', 'decay': '#1A1A1E'},
                  'colors': {'Basalt': '#4A4D58', 'Slate': '#545863', 'CrackedLava': '#FF6A14'}},
    },
    'vaelgrath': {
        'map': 'dungeon_frostpeak', 'art': 'sala-vaelgrath/v3a.glb', 'place': 'sala-vaelgrath/v3a_ustawienie.json', 'holder': 'tafla',
        'replaces': ['BrazierBowl_*', 'IceSpike_*', 'VictimBones', 'FrozenHoard_*', 'Predecessors_*', 'DragonNest', 'VaultIcicles'],
        'still': ['embers', 'steam'],
        'materials': {
            'kosc': 'Limestone', 'kosc_ciemna': 'Limestone', 'kosc_cien': 'Slate', 'kiel': 'SmoothPlastic', 'rog': 'Slate',
            'lod': 'Ice', 'lod_jasny': 'Ice', 'lod_szklo': 'Glass', 'jajo': 'Glass', 'zloto': 'Metal', 'zloto_ciemne': 'Metal',
            'stal': 'Metal', 'zelazo': 'CorrodedMetal', 'sylwetka': 'SmoothPlastic', 'zbroja': 'Metal', 'kolec': 'Ice',
            'kolec_jasny': 'Ice', 'lod_sciana': 'Ice', 'szczelina': 'Slate', 'oko': 'Neon', 'platek': 'SmoothPlastic',
            'tafla': 'Slate', 'tafla_b': 'Slate', 'pekniecie': 'Slate', 'mokra': 'Slate', 'ogien': 'Neon', 'ogien_j': 'Neon',
            'zorza': 'Neon'},
        'clear': {'lod_szklo': .8, 'zorza': .95},
        'fx': {'oko': 'glow'},
        'fires': {'kosz': [(0, 0, 5.4), (-.9, .5, 5), (.8, -.6, 5)]},
        'sign': {'kosz': 'brazier', 'krag': 'brazier'},
        'lamps': {'kosz': [(0, 0, 8.6, '#FFB870', 16, 1.6)]},
        'solid': {
            # under the dragon's step (0.8 of its hip 3.3): it walks over a brazier as it did over the old campfires
            'kosz': [(-2.2, -2.2, -1, 2.2, 2.2, 2.5)],
            'zebro': 1, 'zebro_zlamane': 1, 'skarb_a': 1, 'skarb_b': 1, 'smialek_a': 1, 'smialek_b': 1, 'smialek_zakon': 1,
            'kolce_a': 2, 'kolce_b': 1, 'kaskada': 3, 'zuchwa': 3},
        'lights': [(0, 32, -126, '#4FC8D8', 40, 4), (25.5, 62, -121, '#58E8E8', 10, 1.2), (-25.5, 62, -121, '#58E8E8', 10, 1.2),
                   (40, 42, -68, '#B4D0E8', 60, 2.2), (-40, 42, -68, '#B4D0E8', 60, 2.2), *fill('#BCD6EC', .9)],
        'spots': [((0, 74, -110), (0, 18, -104), '#C2F0EC', 60, 1.6, 50)],
        'light': {'ambient': '#8492A8', 'outdoorAmbient': '#687488', 'fogColor': '#101822', 'tint': '#EAF2FA', 'fogEnd': 460,
                  'saturation': 0, 'atmosphere': {'density': .24, 'haze': .2, 'glare': 0, 'color': '#16222F', 'decay': '#0B1119'},
                  'colors': {'Glacier': '#506378', 'Ice': '#40536A', 'Slate': '#465668'}},
    },
}


def model_name(boss, thing):
    return f'cave_{boss}_{thing}_01'


def load(boss, hall):
    """The hall's objects cut by material: name -> meshes as in cave_models.load, in each object's own frame."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ART, hall['art']))
    models, objects, slots = {}, [], set()
    for ob in sorted((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: o.name):
        thing = ob.name[len(boss) + 1:]
        name = model_name(boss, thing)
        assert ob.name.startswith(boss + '_') and re.fullmatch(r'[a-z_]+', thing), ob.name
        turned = base.turn_out(ob)  # whole, before the cut by material opens its solids
        if turned:
            print(f'  turned right side out: {ob.name}, {turned} faces')
        ob.data.calc_loop_triangles()
        v = np.array([tuple(x.co) for x in ob.data.vertices])
        t = np.array([tuple(x.vertices) for x in ob.data.loop_triangles])
        mat = np.array([x.material_index for x in ob.data.loop_triangles])
        models[name] = []
        for i, m in enumerate(ob.data.materials):
            slot, tri = m.name.split('.')[0], t[mat == i]
            slots.add(slot)
            used, index = np.unique(tri, return_inverse=True)
            points, tri = v[used], index.reshape(-1, 3)
            part = base.mesh_name(f'{name}_{slot}__{hall["materials"][slot]}')
            me = bpy.data.meshes.new(part)
            me.from_pydata(points.tolist(), [], tri.tolist())
            new = bpy.data.objects.new(part, me)
            assert new.name == part, f'two meshes named {part}'
            me.materials.append(m)
            smooth = [p.use_smooth for p in ob.data.polygons if p.material_index == i]
            if len(smooth) == len(me.polygons):
                me.polygons.foreach_set('use_smooth', smooth)
            bpy.context.scene.collection.objects.link(new)
            bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs
            col = bsdf['Base Color'].default_value
            if max(col[:3]) < .001:  # a flame that is emission on black: Roblox's Neon shines in the part's own colour
                col = bsdf['Emission Color'].default_value
            models[name].append({'name': part, 'part': slot, 'material': hall['materials'][slot], 'v': points, 't': points[tri],
                                 'color': '#%02X%02X%02X' % tuple(base.srgb(c) for c in col[:3])})
            objects.append(new)
        bpy.data.objects.remove(ob)
    return models, objects


def write_models(boss, hall, models):
    out = ['--!strict', f'-- Generated by tools/kit/boss_halls.py from art/zespol/bossy/{hall["art"]}. Do not edit.',
           'local models: { [string]: any } = {}']
    for name, meshes in models.items():
        thing = name[len(f'cave_{boss}_'):-3]
        out += [f'models.{name} = {{', '\t\tmeshes = {']
        for m in meshes:
            lo, hi = m['v'].min(axis=0), m['v'].max(axis=0)
            row = [f'n = {base.quote(m["name"])}', f'part = {base.quote(m["part"])}', f'c = {base.vec((lo + hi) / 2)}',
                   f's = {base.vec(np.maximum(hi - lo, 0.05))}', f'color = {base.quote(m["color"])}', f'm = {base.quote(m["material"])}']
            if m['part'] in hall.get('clear', {}):
                row.append(f't = {base.num(hall["clear"][m["part"]])}')
            fx = hall['fx'].get(f'{thing}.{m["part"]}') or hall['fx'].get(m['part'])
            if fx:
                row.append(f'fx = {base.quote(fx)}')
            out.append('\t\t\t{ ' + ', '.join(row) + ' } :: any,')
        solid = hall['solid'].get(thing, [])
        if isinstance(solid, int):
            solid = base.boxes(np.concatenate([m['t'] for m in meshes]), solid, None)
        out += ['\t\t},', '\t\tcollide = {'] + [f'\t\t\t{base.vec(b)},' for b in solid] + ['\t\t},']
        fires = hall.get('fires', {}).get(thing)
        if fires:
            out.append('\t\tfires = { ' + ', '.join(base.vec(p) for p in fires) + ' },')
        out.append('} :: any')
        print(f'  {name}: {len(meshes)} meshes, {sum(len(m["t"]) for m in meshes)} tris, {len(solid)} boxes')
    out.append('return models')
    base.write(os.path.join(base.DATA, 'Models', boss + '.luau'), out)


def write_map(boss, hall, models):
    place = json.load(open(os.path.join(ART, hall['place'])))
    lit = lambda p: base.vec((p[0], -10 - p[2], p[1]))  # a game point in the holder's Blender axes
    lights = [f'{{ p = {lit(l[:3])}, color = {base.quote(l[3])}, range = {base.num(l[4])}, brightness = {base.num(l[5])} }}'
              for l in hall['lights']]
    for at, to, color, rng, bright, angle in hall.get('spots', []):
        behind = [a - (b - a) * .1 for a, b in zip(at, to)]  # Util/TownModels.lights: shines from `to` through `p`
        lights.append(f'{{ p = {lit(at)}, to = {lit(behind)}, kind = "spot", angle = {angle}, color = {base.quote(color)}, '
                      f'range = {base.num(rng)}, brightness = {base.num(bright)} }}')
    rows, seen, hung = [], set(), False
    for key, places in place.items():
        if not key.startswith(boss + '_'):
            continue
        thing = key[len(boss) + 1:]
        name = model_name(boss, thing)
        assert name in models, key
        seen.add(name)
        for e in places['places'] if isinstance(places, dict) else places:
            rot, s = e.get('yaw', e.get('rotY', 0)), e.get('scale', 1)
            size = s if isinstance(s, list) else (s, s, s)  # along the object's Blender x, y, z
            row = [f'model = {base.quote(name)}', f'p = {base.vec((e["x"], e["y"], e["z"]))}', f'rot = {base.num(rot)}',
                   f's = {base.vec(size)}']
            if thing in hall['sign']:
                row.append(f'sign = {base.quote(hall["sign"][thing])}')
            if thing == hall['holder'] and not hung:
                assert rot == 0 and tuple(size) == (1, 1, 1) and (e['x'], e['y'], e['z']) == (0, 0, -10), thing
                row.append('lights = { ' + ', '.join(lights) + ' }')
                hung = True
            own = hall.get('lamps', {}).get(thing)
            if own:
                row.append('lights = { ' + ', '.join(
                    f'{{ p = {base.vec(l[:3])}, color = {base.quote(l[3])}, range = {base.num(l[4])}, brightness = {base.num(l[5])} }}'
                    for l in own) + ' }')
            rows.append('\t\t{ ' + ', '.join(row) + ' } :: any,')
    assert hung and seen == set(models), set(models) - seen
    light, a = hall['light'], hall['light']['atmosphere']
    out = ['--!strict', f'-- Generated by tools/kit/boss_halls.py from art/zespol/bossy/{hall["place"]}. Do not edit.', 'return {',
           f'\tpacks = {{ "cave_pack_{boss}_01" }},',
           '\treplaces = { ' + ', '.join(map(base.quote, hall['replaces'])) + ' },']
    if hall.get('still'):
        out.append('\tstill = { ' + ', '.join(map(base.quote, hall['still'])) + ' },')
    out.append('\tlight = {')
    out += [f'\t\t{k} = {base.quote(light[k])},' for k in ('ambient', 'outdoorAmbient', 'fogColor', 'tint')]
    out += [f'\t\t{k} = {base.num(light[k])},' for k in ('fogEnd', 'saturation')]
    out.append(f'\t\tatmosphere = {{ density = {base.num(a["density"])}, haze = {base.num(a["haze"])}, glare = {base.num(a["glare"])}, '
               f'color = {base.quote(a["color"])}, decay = {base.quote(a["decay"])} }},')
    out += ['\t},', '\tterrainColors = { ' + ', '.join(f'{k} = {base.quote(v)}' for k, v in light['colors'].items()) + ' },',
            '\tpaints = {},', '\tposts = {},', '\tplace = {', *rows, '\t},', '}']
    base.write(os.path.join(base.DATA, 'Maps', hall['map'] + '.luau'), out)
    print(f'{hall["map"]}: {len(rows)} placements, {len(lights)} lights')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', help='bosses, comma separated')
    ap.add_argument('--no-glb', action='store_true')
    a = ap.parse_args()
    base.OUT = OUT
    for boss in (a.only.split(',') if a.only else HALLS):
        hall = HALLS[boss]
        print(boss)
        models, objects = load(boss, hall)
        write_models(boss, hall, models)
        write_map(boss, hall, models)
        if not a.no_glb:
            base.write_pack(boss, objects)


if __name__ == '__main__':
    main()
