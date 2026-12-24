"""Render scene of build.py (exec'd there, never exported): a plain house front with two doors, or city_cottage_04.
Shots: razem_<1|2|3> all five at the wall, chata_1 at the real cottage, <set>_1 from the player's eyes; `d` at the end = day.
Faces seen from behind are transparent, as in Roblox. Pictures go to $OUT (never into the repo)."""
S_ = open(os.path.join(HERE, '../rynek-zycie/scena.py')).read()
P_ = lambda a, b: exec(compile(S_[S_.index(a):S_.index(b)], 'scena_part', 'exec'), globals())
P_('WARM =', 'KAM =')
P_('def person(', '# model -> spill')
OWN = {}
PLACE = {'wood': -12.2, 'pots': -7.4, 'bench': -0.3, 'barrel': 4.6, 'crates': 12.6}
P_('mount, snow =', 'for s in SHOTS:')
for m in MATS.values():     # Roblox draws one side only
    nt_ = m.node_tree
    mix, tr, ge = (nt_.nodes.new(k) for k in ('ShaderNodeMixShader', 'ShaderNodeBsdfTransparent', 'ShaderNodeNewGeometry'))
    nt_.links.new(ge.outputs['Backfacing'], mix.inputs[0])
    nt_.links.new(nt_.nodes['Principled BSDF'].outputs[0], mix.inputs[1])
    nt_.links.new(tr.outputs[0], mix.inputs[2])
    nt_.links.new(mix.outputs[0], nt_.nodes['Material Output'].inputs[0])
W1 = WALL
FRONT = []


def part(m, hexc, *cs):
    b = bmesh.new()
    for x0, x1, y0, y1, z0, z1 in cs:
        cube(b, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0))
    FRONT.append(bm_obj(b, material(m, hexc, 0.93)))


DOORS, WINS = (-3.9, 8.4), (-10, 1.9, 13.4)
part('tynk', '#CFC7B6', (-18, 18, W1 + 0.12, W1 + 2, 1.2, 9.5), (-18, 18, W1 - 0.6, W1 + 2, 9.9, 18))
part('kam', '#8E8C88', *[(-18 + i * 2.4 + 0.04, -15.6 + i * 2.4 - 0.04, W1, W1 + 2, z, z + 0.62) for i in range(15) for z in (0.0, 0.66) if not any(abs(-16.8 + i * 2.4 - d) < 2.9 for d in DOORS)])
part('kamc', '#5E5C59', (-18, 18, W1 + 0.03, W1 + 2, 0, 1.3))
part('bel', '#3B2A1F', (-18, 18, W1 - 0.75, W1 + 2, 9.4, 10), *[(x - 0.3, x + 0.3, W1 + 0.0, W1 + 1, 0.9, 9.5) for x in (-17.5, -13.2, -6.3, -1.5, 6.0, 10.8, 17.5)],
     *[(d + s * 2.05 - 0.25, d + s * 2.05 + 0.25, W1 - 0.12, W1 + 1, 0, 7) for d in DOORS for s in (-1, 1)], *[(d - 2.3, d + 2.3, W1 - 0.16, W1 + 1, 6.6, 7.2) for d in DOORS],
     *[(w - 1.4, w + 1.4, W1 - 0.05, W1 + 1, z, z + 0.3) for w in WINS for z in (4.1, 7.2)], *[(w + a - 0.13, w + a + 0.13, W1 - 0.03, W1 + 1, 4.1, 7.4) for w in WINS for a in (-1.25, 0, 1.25)])
part('drz', '#2E2017', *[(d - 1.8 + i * 0.6 + 0.02, d - 1.8 + i * 0.6 + 0.58, W1 + 0.02, W1 + 1, 0, 6.7) for d in DOORS for i in range(6)])
part('okn', '#FFB35C', *[(w - 1.2, w + 1.2, W1 + 0.08, W1 + 1, 4.3, 7.3) for w in WINS])
part('prog', '#7C7974', *[(d - 1.9, d + 1.9, W1 - 1.0, W1, 0, 0.3) for d in DOORS])
glow = FRONT[-2].data.materials[0].node_tree.nodes['Principled BSDF']
glow.inputs['Emission Color'].default_value, glow.inputs['Emission Strength'].default_value = (*srgb('#FFB35C'), 1), 0.55
for d in DOORS:             # the lamp by every door, as in the town
    n0 = set(GEO)
    with at(d + 2.75 * (1 if d < 0 else -1), W1 - 0.02, 5.6):
        wall_lantern(0, 0, 0, 0.9)
    r_ = flush('lamp', 'lamp')
    FRONT += list(r_.children) + [lamp((d + 2.75 * (1 if d < 0 else -1), W1 - 1.6, 5.7), 170)]
for w in WINS:
    FRONT.append(lamp((w, W1 - 1.2, 5.6), 60, 0.9))
FRONT += person(7.9, -0.9, '#2F4652', 0.5)
KEEP = lamp((0, 0, 0), 26, 0.2)
KEEP.parent = MODELS.get('barrel')
KEEP.location = (-0.55, -0.75, 3.1)
COT = []
if any(s.startswith('chata') for s in SHOTS):
    o0 = set(bpy.data.objects)
    glb(os.path.join(ART, 'do_importu/city_cottage_04.glb'), (0, 7.5, 0.0), PI / 2)
    COT = [o for o in bpy.data.objects if o not in o0]
    COT += [lamp((-1.0, -2.0, 6.5), 200)]
CAMS = {'razem_1': (-8.5, -13.5, 6.2, -4.6, 1, 2.2, 27), 'razem_2': (13.5, -13.0, 6.2, 7.0, 1, 2.2, 27), 'razem_3': (17.5, -9.5, 5.6, 0.0, 1, 1.8, 24),
        'chata_1': (1.5, -13, 6.4, -0.5, 0, 3.6, 26)}
CPL = eval(os.environ.get('CPL', "{'bench': (-3.4, 0), 'barrel': (2.6, 0)}"))
suns = [o for o in SC.objects if o.type == 'LIGHT' and o.data.type == 'SUN']
el = sorted(rp.color_ramp.elements, key=lambda e: e.position)
DUSK = ([(1.2, (1.0, 0.70, 0.50)), (0.9, (0.55, 0.64, 0.9))], ('#6C7698', '#46557C', '#1B2540'), 0.6)
DAY = ([(2.6, (1.0, 0.95, 0.86)), (1.1, (0.8, 0.88, 1.0))], ('#B9CBDD', '#8FB0D0', '#5C8CC0'), 0.1)
suns[0].rotation_euler = [math.radians(a) for a in (52, 0, -32)]
for s in SHOTS:
    day = s.endswith('d')
    n_ = s[:-1] if day else s
    k = n_.rsplit('_', 1)[0]
    L_, sky, ex = DAY if day else DUSK
    for o, (e, c) in zip(suns, L_):
        o.data.energy, o.data.color = e, c
    for e, c in zip(el, sky):
        e.color = (*srgb(c), 1)
    SC.view_settings.exposure = ex
    ch = k == 'chata'
    for o in FRONT + COT:
        o.hide_render = (o in COT) != ch or (day and o.type == 'LIGHT') or o.name.endswith('__ref') or 'ref' in o.name
    for q, root in MODELS.items():
        root.location = (*CPL[q], 0) if ch and q in CPL else (PLACE[q], 0, 0)
        for o in root.children:
            o.hide_render = ch and q not in CPL
    if k in MODELS:
        x = PLACE[k]
        v = {'1': (x - 1.8, -7.4, 5.8, x, 0.2, 1.5, 32), '2': (x + 3.4, -4.6, 4.6, x, 0.1, 1.3, 30)}[n_[-1]]
    else:
        v = [float(t) for t in os.environ['CAM'].split(',')] if 'CAM' in os.environ else CAMS[n_]
    cam.location, cd.lens = v[:3], v[6]
    cam.rotation_euler = (Vector(v[3:6]) - Vector(v[:3])).to_track_quat('-Z', 'Y').to_euler()
    SC.render.image_settings.file_format, SC.render.image_settings.quality = 'JPEG', 90
    SC.render.filepath = os.path.join(os.environ['OUT'], '%s_%s.jpg' % (VER, s))
    bpy.ops.render.render(write_still=True)
