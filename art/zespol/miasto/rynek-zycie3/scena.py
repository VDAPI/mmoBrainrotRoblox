"""Render scene of build.py (exec'd there, never exported): the Rynek of ../rynek-zycie/scena.py at dusk, or by day (`d`). OUT=dir puts the pictures elsewhere."""
S_ = open(os.path.join(HERE, '../rynek-zycie/scena.py')).read()
exec(compile(S_[:S_.index('# model -> spill')], 'scena_a', 'exec'))
SPILL = {'puppet': [(-2.3, 0.0, 4.2, 60), (2.3, 0.0, 4.2, 60), (0, 0.4, 6.2, 40)], 'linden': [(-2.85, -0.6, 6.0, 90), (1.85, -0.3, 6.2, 90)],
         'baker': [(-3.1, -2.2, 3.4, 130), (4.3, -2.9, 4.0, 60), (3.0, -0.4, 5.0, 60)]}
MAN = {'puppet': (4.6, -3.2, -2.6), 'linden': (-4.9, -4.2, 2.6), 'baker': (6.9, -2.2, -0.8)}
# from the eyes of a player's camera (z about 6), from behind at a side, a close look, from 40 studs
CAMS = {'puppet': ((-5.5, -15.5, 6.2, 0.1, 0.3, 5.0, 26), (13, 13, 7.5, 0, 0.5, 5.0, 28), (1.2, -6.6, 5.6, 0.0, 1.2, 5.0, 27), (-8, -39, 7, 0, 0, 5, 30)),
        'linden': ((6.0, -20.5, 6.2, 0.2, 0, 6.6, 25), (-15, 14, 6.5, 0, 0, 7.6, 25), (7.6, -11.0, 5.8, 0.4, -1.0, 4.4, 25), (8, -39, 7, 0, 0, 7, 30)),
        'baker': ((-4.5, -16.0, 6.2, 0.1, -0.2, 4.4, 27), (13, 12.0, 7.5, 0, 0, 4.2, 27), (-1.0, -9.0, 5.6, -0.2, 0.4, 3.6, 25), (-8, -39, 7, 0, 0, 5, 30))}
OWN = {}
for k, root in MODELS.items():
    ob = [lamp(p[:3], p[3]) for p in SPILL[k]] + person(*MAN[k][:2], '#2F4652', MAN[k][2])
    for o in ob:
        o.parent = root
    OWN[k] = ob + list(root.children)
exec(compile(S_[S_.index('mount, snow ='):S_.index('for s in SHOTS:')], 'scena_b', 'exec'))
suns = [o for o in SC.objects if o.type == 'LIGHT' and o.data.type == 'SUN']
el = sorted(rp.color_ramp.elements, key=lambda e: e.position)
DUSK = ([(1.6, (1.0, 0.70, 0.50)), (0.9, (0.55, 0.64, 0.9))], ('#6C7698', '#46557C', '#1B2540'), 0.7)
DAY = ([(2.6, (1.0, 0.95, 0.86)), (1.1, (0.8, 0.88, 1.0))], ('#B9CBDD', '#8FB0D0', '#5C8CC0'), 0.45)
if os.environ.get('CULL'):      # a check: faces seen from behind are left out, as in Roblox
    for m in MATS.values():
        t = m.node_tree
        g, x, e = (t.nodes.new('ShaderNode' + k) for k in ('NewGeometry', 'MixShader', 'BsdfTransparent'))
        t.links.new(g.outputs['Backfacing'], x.inputs[0])
        t.links.new(t.nodes['Principled BSDF'].outputs[0], x.inputs[1])
        t.links.new(e.outputs[0], x.inputs[2])
        t.links.new(x.outputs[0], t.nodes['Material Output'].inputs[0])
for s in SHOTS:
    k, i = s.rsplit('_', 1)
    day = i.endswith('d')
    i = i.rstrip('d')
    L_, sky, ex = DAY if day else DUSK
    for o, (e, c) in zip(suns, L_):
        o.data.energy, o.data.color = e, c
    for e, c in zip(el, sky):
        e.color = (*srgb(c), 1)
    SC.view_settings.exposure = ex
    for q, root in MODELS.items():
        for o in OWN[q]:
            o.hide_render = q != k or (day and o.type == 'LIGHT')
    v = [float(t) for t in os.environ['CAM'].split(',')] if i == 'cam' else CAMS[k][int(i) - 1]
    cam.location, cd.lens = v[:3], v[6]
    cam.rotation_euler = (Vector(v[3:6]) - Vector(v[:3])).to_track_quat('-Z', 'Y').to_euler()
    SC.render.image_settings.file_format, SC.render.image_settings.quality = 'JPEG', 90
    SC.render.filepath = os.path.join(os.environ.get('OUT', HERE), '%s_%s.jpg' % (VER, s))
    bpy.ops.render.render(write_still=True)
