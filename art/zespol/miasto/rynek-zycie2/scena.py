"""Render scene of build.py (exec'd there, never exported): the Rynek of ../rynek-zycie/scena.py at dusk, or by day (`d`)."""
S_ = open(os.path.join(HERE, '../rynek-zycie/scena.py')).read()
exec(compile(S_[:S_.index('# model -> spill')], 'scena_a', 'exec'))
SPILL = {'bard': [(-2.7, -1.7, 5.2, 80), (2.7, -1.7, 5.2, 80), (-1.95, -2.7, 2.0, 40), (1.95, -2.7, 2.0, 40), (0, 0.6, 6.5, 90)],
         'flowers': [(-5.95, -2.6, 5.0, 90), (2.75, -2.6, 5.0, 90)], 'cider': [(1.45, -1.3, 4.3, 90), (0, -0.9, 6.3, 60), (3.55, -2.7, 5.2, 80)]}
MAN = {'bard': (-6.6, -4.9, 2.6), 'flowers': (-8.3, -1.6, -0.5), 'cider': (-8.8, -1.2, -0.6)}
# from the eyes of a player's camera (z about 6), from behind at a side, a close look
CAMS = {'bard': ((5.0, -19.0, 6.4, -0.2, 0, 5.3, 28), (14, 13, 7.5, 0, 0, 5.0, 27), (2.0, -8.0, 4.6, -0.1, 1.2, 3.0, 26)),
        'flowers': ((3.5, -17.0, 6.0, -0.6, 0, 4.1, 29), (13.5, 10.0, 7.0, 0, 0, 4.0, 27), (2.0, -8.0, 5.0, 0.6, 0.5, 2.6, 26)),
        'cider': ((-6.5, -17.0, 6.2, 0.2, -0.2, 4.0, 28), (14, 12.0, 7.5, 0, 0, 4.0, 27), (-4.0, -9.0, 5.4, -0.2, 1.0, 3.0, 26))}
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
    SC.render.filepath = os.path.join(os.environ.get('OUT', HERE), 'v2_%s.jpg' % s)
    bpy.ops.render.render(write_still=True)
