"""Render scene of build.py (exec'd there, never exported): one model a run (--only), on the quay or on the arena's
forecourt, at dusk or by day (`d`). Shots <model>_<1|2|3|cam>[d], jpg into $OUT."""
KEY = next(iter(MODELS))
for m_ in MATS.values():      # as in Roblox: a face seen from behind is not there
    t_ = m_.node_tree
    g_, x_, c_ = (t_.nodes.new('ShaderNode' + n) for n in ('NewGeometry', 'BsdfTransparent', 'MixShader'))
    t_.links.new(g_.outputs['Backfacing'], c_.inputs[0])
    t_.links.new(t_.nodes['Principled BSDF'].outputs[0], c_.inputs[1])
    t_.links.new(x_.outputs[0], c_.inputs[2])
    t_.links.new(c_.outputs[0], t_.nodes['Material Output'].inputs[0])
QUAY = KEY == 'market'
S_ = open(os.path.join(HERE, '../rynek-zycie/scena.py')).read()
A_ = S_[:S_.index('KAM = ')]
if QUAY:
    A_ = A_.replace('range(-30, 26)', 'range(-30, 4)').replace('(0, 0, -0.4), (400, 400, 0.6)', '(0, -196, -0.4), (400, 400, 0.6)')
exec(compile(A_, 'scena_a', 'exec'))
exec(compile(S_[S_.index('def person('):S_.index('# model -> spill')], 'scena_p', 'exec'))
KAM = os.path.join(ART, 'kamienice/v5.glb')
if QUAY:
    b = bmesh.new()
    for i in range(-40, 40):
        cube(b, (i * 2.4, 4.9, -0.6 + R.uniform(-0.03, 0.03)), (2.34, 1.7, 1.5))
    bm_obj(b, material('edge', '#8E8C88', 0.9))
    b = bmesh.new()
    cube(b, (0, 105, -3.2), (900, 200, 1))
    bm_obj(b, material('water', '#17585F', 0.12))
    b = bmesh.new()
    cube(b, (0, 150, -1.5), (900, 180, 3))
    bm_obj(b, material('bank', '#4F4C48', 0.98))
    glb(os.path.join(ART, 'nabrzeze/v7_lodz.glb'), (-9, 12, -2.6), 1.3)
    for i, (keep, sh) in enumerate((('city_townhouse_3f', -10), ('city_townhouse_narrow', 12), ('city_townhouse_2f', 2)) * 3):
        glb(KAM, (-56 + i * 14, 70, 0), 0, keep, sh)
else:
    glb(os.path.join(ART, '../pvp/arena/game/city_arena_01.glb'), (-40, 84, 0), 0)
SPILL = {'market': [(-2.2, 1.4, 5.4, 110)], 'stall': [(-5.45, -2.0, 4.6, 80), (1.2, -2.0, 4.6, 80)],
         'shields': [(-3.8, -1.2, 4.9, 130), (3.8, -1.2, 4.9, 130)]}[KEY]
MAN = {'market': (-7.3, 0.2, 0.4), 'stall': (-7.6, -1.0, 0.5), 'shields': (-6.2, -0.4, 0.3)}[KEY]
# from the eyes of a player's camera (z about 6), from behind at a side, a close look
CAMS = {'market': ((2.5, -14.5, 6.0, -0.3, 0, 2.5, 27), (11, 9.0, 6.5, 0, 0, 2.2, 27), (1.0, -8.5, 5.2, 0.3, 0.2, 2.8, 26)),
        'stall': ((3.0, -17.0, 6.0, -0.3, 0, 3.9, 28), (13, 10.0, 6.5, 0, 0, 3.8, 27), (0.6, -8.8, 5.2, 0.4, 0.5, 3.5, 25)),
        'shields': ((2.5, -13.5, 6.0, -0.3, 0, 2.6, 30), (7, 9.5, 6.0, 0, 0, 2.6, 28), (-1.6, -7.0, 4.6, 0, 0, 2.7, 27))}[KEY]
own = [lamp(p[:3], p[3]) for p in SPILL]
person(*MAN[:2], '#2F4652', MAN[2])
exec(compile(S_[S_.index('mount, snow ='):S_.index('for s in SHOTS:')], 'scena_b', 'exec'))
suns = [o for o in SC.objects if o.type == 'LIGHT' and o.data.type == 'SUN']
el = sorted(rp.color_ramp.elements, key=lambda e: e.position)
DUSK = ([(1.6, (1.0, 0.70, 0.50)), (0.9, (0.55, 0.64, 0.9))], ('#6C7698', '#46557C', '#1B2540'), 0.7)
DAY = ([(2.6, (1.0, 0.95, 0.86)), (1.1, (0.8, 0.88, 1.0))], ('#B9CBDD', '#8FB0D0', '#5C8CC0'), 0.45)
for s in SHOTS:
    i = s.rsplit('_', 1)[1]
    day = i.endswith('d')
    i = i.rstrip('d')
    L_, sky, ex = DAY if day else DUSK
    for o, (e, c) in zip(suns, L_):
        o.data.energy, o.data.color = e, c
    for e, c in zip(el, sky):
        e.color = (*srgb(c), 1)
    SC.view_settings.exposure = ex
    for o in own:
        o.hide_render = day
    v = [float(t) for t in os.environ['CAM'].split(',')] if i == 'cam' else CAMS[int(i) - 1]
    cam.location, cd.lens = v[:3], v[6]
    cam.rotation_euler = (Vector(v[3:6]) - Vector(v[:3])).to_track_quat('-Z', 'Y').to_euler()
    SC.render.image_settings.file_format, SC.render.image_settings.quality = 'JPEG', 88
    SC.render.filepath = os.path.join(os.environ.get('OUT', HERE), '%s_%s.jpg' % (VER, s))
    bpy.ops.render.render(write_still=True)
