"""Render scene of build.py (exec'd there, never exported): the house front of ../przy-drzwiach/scena.py with four windows.
Shots: razem_1 all four in a row, <set>_1 near, <set>_2 from 20 studs, <set>_3 straight at it; `d` at the end = day.
Faces seen from behind are transparent, as in Roblox. Pictures go to $OUT."""
D_ = open(os.path.join(HERE, '../przy-drzwiach/scena.py')).read()
D_ = D_[:D_.index('KEEP = lamp(')]
for a_, b_ in (('(-3.9, 8.4), (-10, 1.9, 13.4)', '(-12.9, 12.9), (-7.6, -2.5, 2.5, 7.6)'),
               ('(-17.5, -13.2, -6.3, -1.5, 6.0, 10.8, 17.5)', '(-17.5, -10.2, -5.05, 0, 5.05, 10.2, 17.5)'),
               ('person(7.9, -0.9', 'person(10.6, -1.6')):
    assert a_ in D_
    D_ = D_.replace(a_, b_)
exec(compile(D_, 'scena_door', 'exec'))
PLACE = {'cloth': -7.6, 'veg': -2.5, 'pottery': 2.5, 'spices': 7.6}
suns = [o for o in SC.objects if o.type == 'LIGHT' and o.data.type == 'SUN']
el = sorted(rp.color_ramp.elements, key=lambda e: e.position)
DUSK = ([(1.2, (1.0, 0.70, 0.50)), (0.9, (0.55, 0.64, 0.9))], ('#6C7698', '#46557C', '#1B2540'), 0.6)
DAY = ([(2.6, (1.0, 0.95, 0.86)), (1.1, (0.8, 0.88, 1.0))], ('#B9CBDD', '#8FB0D0', '#5C8CC0'), 0.1)
suns[0].rotation_euler = [math.radians(a) for a in (52, 0, -32)]
for s in SHOTS:
    day = s.endswith('d')
    k, i_ = (s[:-1] if day else s).rsplit('_', 1)
    L_, sky, ex = DAY if day else DUSK
    for o, (e, c) in zip(suns, L_):
        o.data.energy, o.data.color = e, c
    for e, c in zip(el, sky):
        e.color = (*srgb(c), 1)
    SC.view_settings.exposure = ex
    for o in FRONT:
        o.hide_render = day and o.type == 'LIGHT'
    for q, root in MODELS.items():
        root.location = (PLACE[q], 0, 0)
    if k in MODELS:
        x = PLACE[k]
        v = {'1': (x - 2.2, -7.2, 6.0, x, 0.2, 1.35, 34), '2': (x - 7.0, -18.5, 6.0, x, 0.2, 1.6, 45), '3': (x, -5.2, 4.6, x, 0.2, 1.1, 32)}[i_]
    else:
        v = {'1': (-4.5, -15.5, 6.0, 0.0, 1, 2.0, 26), '2': (-15.5, -8.5, 6.0, -1, 0.6, 1.8, 27)}[i_]
    cam.location, cd.lens = v[:3], v[6]
    cam.rotation_euler = (Vector(v[3:6]) - Vector(v[:3])).to_track_quat('-Z', 'Y').to_euler()
    SC.render.image_settings.file_format, SC.render.image_settings.quality = 'JPEG', 88
    SC.render.filepath = os.path.join(os.environ['OUT'], '%s_%s.jpg' % (VER, s))
    bpy.ops.render.render(write_still=True)
