import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mglib as G, paint as T

def common(m):
    torso = m.select(groups=('torso',), ymin=2.2, zmin=-2.4, zmax=2.0) | m.select(groups=('limb',), ymin=2.75, zmin=-2.4, zmax=2.0)
    env = G.barrel(m, -1.95, 1.8, lambda z: 3.0, torso, nz=40, nt=96)
    neck = m.select(groups=('torso', 'head', 'neck'), ymin=3.3, zmax=-1.0)
    nenv = G.barrel_axis(m, neck, (0, 3.75, -1.25), (0, 5.15, -2.2), up=(0, 0.6, 0.8), pct=72)
    return env, nenv

def herald(out):
    G.reset(); G.PIECES.clear(); m = G.Mount('mount_horse'); env, nenv = common(m)
    BIND_T = {'groups': ('torso',), 'ymin': 2.2, 'clamp_y': 2.7, 'k': 10}
    P = G.drape(env, -1.85, 1.72, 1.45, off=0.05, nz=44, nacross=60, flare=0.16, folds=0.035, fold_n=9, front_curve=0.55, back_curve=0.45)
    cap = G.grid_obj('caparison', P, 'cloth', BIND_T, mirror_v=True); G.orient_out(cap, center_r=(0, 3.0, 0)); G.solidify(cap, 0.03)
    # hem trims (both sides) and the top edge front/back
    for k, row in [(0, P[0]), (1, P[-1])]:
        G.polyline_obj(f'hemtrim{k}', row + np.array([0, -0.01, 0]), 0.03, 'gold', BIND_T)
    G.polyline_obj('fronttrim', P[:, 0], 0.028, 'gold', BIND_T); G.polyline_obj('backtrim', P[:, -1], 0.028, 'gold', BIND_T)
    # tassels along the hem
    for side in (0, -1):
        row = P[side]
        for q in np.linspace(0.06, 0.94, 9):
            p = row[int(q * (len(row) - 1))]
            G.prim('cone', f'tassel{side}{q:.2f}', p + np.array([0, -0.12, 0]), 'gold', BIND_T, scale=(0.05, 0.22, 0.05), rot=np.diag([1, -1, -1]) @ np.eye(3))
    # neck cloth
    NP = G.sleeve(nenv, 0.05, 1.0, math.radians(-15), math.radians(195), 0.05, ns=20, nt=34)
    nk = G.grid_obj('neckcloth', NP, 'cloth2', {'groups': ('torso', 'head', 'neck'), 'k': 8}); G.orient_out(nk, center_r=(0, 4.4, -1.7)); G.solidify(nk, 0.025)
    G.polyline_obj('necktrimA', NP[0], 0.025, 'gold', {'groups': ('torso', 'head', 'neck')}); G.polyline_obj('necktrimB', NP[-1], 0.025, 'gold', {'groups': ('torso', 'head', 'neck')})
    # chamfron: gold-edged steel plate down the face
    head = m.select(groups=('head',))
    cham = G.heightfield(m, head, (0, 4.95, -2.85), (0, 0.78, -0.62), (-1, 0, 0), 0.62, 1.3, nu=18, nv=24, off=0.04,
                         shape=lambda U, V: (U * (0.62 + 0.38 * (V + 1) / 2) * (1 - 0.25 * np.clip(V - 0.6, 0, 1)), V))
    ch = G.grid_obj('chamfron', cham, 'steel', {'groups': ('head',), 'k': 6}); G.orient_out(ch, direction_r=(0, 0.78, -0.62)); G.solidify(ch, 0.035)
    G.polyline_obj('chamridge', cham[:, cham.shape[1] // 2] + np.array([0, 0.03, -0.02]), 0.03, 'gold', {'groups': ('head',)})
    G.polyline_obj('chamedgeL', cham[:, 0], 0.022, 'gold', {'groups': ('head',)}); G.polyline_obj('chamedgeR', cham[:, -1], 0.022, 'gold', {'groups': ('head',)})
    top = cham[-1, cham.shape[1] // 2]
    # plume between the ears
    B_HEAD = {'mode': 'point', 'point': (0, 5.2, -2.3), 'groups': ('head',)}
    G.prim('cyl', 'plumesock', top + np.array([0, 0.12, 0.05]), 'gold', B_HEAD, scale=(0.06, 0.22, 0.06))
    for k, a in enumerate(np.linspace(-0.5, 0.5, 7)):
        d = np.array([math.sin(a) * 0.6, 1.0, 0.35 + 0.15 * abs(a)])
        G.feather_obj(f'plume{k}', top + np.array([0, 0.2, 0.05]), d, (math.cos(a), 0, -math.sin(a) * 0.3), 0.75, 0.16, 'feather', B_HEAD, curl=0.35)
    # war saddle: seat, high cantle, pommel
    B_SAD = {'mode': 'point', 'point': (0, 3.6, -0.3), 'groups': ('torso',), 'k': 16}
    allm = m.select(groups=('torso',), ymin=3.0)
    seat = G.heightfield(m, allm, (0, 3.6, -0.3), (0, 1, 0), (1, 0, 0), 1.05, 1.35, nu=18, nv=20, off=0.12,
                         shape=G.strip_shape(lambda u: 1 - 0.1 * u ** 2, lambda u: -1 + 0.25 * u ** 2))
    se = G.grid_obj('seat', seat, 'leather', B_SAD); G.orient_out(se, direction_r=(0, 1, 0)); G.solidify(se, 0.07); G.bevel(se, 0.015)
    back = seat[0] if seat[0][:, 2].mean() > seat[-1][:, 2].mean() else seat[-1]
    front = seat[-1] if back is seat[0] else seat[0]
    cz = back[:, 2].mean(); fz = front[:, 2].mean()
    arc = np.array([[0.42 * math.cos(t), 3.95 + 0.38 * math.sin(t), cz + 0.05] for t in np.linspace(0.15, math.pi - 0.15, 14)])
    G.polyline_obj('cantle', arc, 0.07, 'gold', B_SAD)
    plate = np.array([[[0.4 * math.cos(t), 3.82 + 0.35 * math.sin(t) * s, cz + 0.02] for t in np.linspace(0.2, math.pi - 0.2, 12)] for s in (0.0, 1.0)])
    pl = G.grid_obj('cantleplate', plate, 'red', B_SAD); G.solidify(pl, 0.05, 0)
    parc = np.array([[0.3 * math.cos(t), 3.88 + 0.22 * math.sin(t), fz - 0.02] for t in np.linspace(0.2, math.pi - 0.2, 12)])
    G.polyline_obj('pommel', parc, 0.06, 'gold', B_SAD)
    # saddle skirt flaps (red with gold edge) on both sides
    side_mask = m.select(groups=('torso',), ymin=2.4)
    for sx in (1, -1):
        fl = G.heightfield(m, side_mask, (sx * 0.5, 3.15, -0.3), (sx, 0.25, 0), (0, 0, 1), 1.0, 0.85, nu=14, nv=12, off=0.1,
                           shape=G.strip_shape(lambda u: 1 + 0 * u, lambda u: -1 + 0.35 * u ** 2))
        f = G.grid_obj(f'flap{sx}', fl, 'leather', B_SAD); G.orient_out(f, direction_r=(sx, 0, 0)); G.solidify(f, 0.03)
        G.polyline_obj(f'flapedge{sx}', fl[0], 0.022, 'gold', B_SAD)
    # breast cloth on the chest
    chest = m.select(groups=('torso', 'neck', 'head'), ymin=2.3, zmax=-1.2)
    bib = G.heightfield(m, chest, (0, 3.05, -1.9), (0, 0.12, -1), (-1, 0, 0), 1.25, 1.15, nu=20, nv=18, off=0.06,
                        shape=lambda U, V: (U * (1 - 0.35 * np.clip(-V, 0, 1)), V + 0.25 * U ** 2 * (V < 0)))
    bb = G.grid_obj('bib', bib, 'cloth2', {'groups': ('torso', 'neck'), 'ymin': 2.4, 'k': 8}); G.orient_out(bb, direction_r=(0, 0, -1)); G.solidify(bb, 0.03)
    G.polyline_obj('bibedge', bib[0], 0.025, 'gold', {'groups': ('torso', 'neck'), 'ymin': 2.4})
    G.prim('sphere', 'bibmedal', bib[bib.shape[0] // 2, bib.shape[1] // 2] + np.array([0, 0, -0.06]), 'gold', {'groups': ('torso', 'neck'), 'ymin': 2.4}, rot=G.look_rot((0, 0, -1)), scale=(0.16, 0.05, 0.16))
    # banner behind the cantle
    B_BAN = {'mode': 'point', 'point': (0, 3.6, 0.5), 'groups': ('torso',), 'k': 16}
    pole_base = np.array([0.0, 3.75, cz + 0.32]); pole_top = pole_base + np.array([0, 3.5, 0.15])
    G.polyline_obj('pole', [pole_base, pole_top], 0.045, 'wood', B_BAN)
    G.prim('sphere', 'finial', pole_top + np.array([0, 0.08, 0]), 'gold', B_BAN, scale=(0.09, 0.09, 0.09))
    G.spike('finialtip', pole_top + np.array([0, 0.14, 0]), (0, 1, 0), 0.35, 0.06, 'gold', B_BAN)
    bar_y = pole_top[1] - 0.15
    G.polyline_obj('crossbar', [[-0.65, bar_y, pole_top[2]], [0.65, bar_y, pole_top[2]]], 0.03, 'gold', B_BAN)
    for sx in (-0.65, 0.65): G.prim('sphere', f'barend{sx}', (sx, bar_y, pole_top[2]), 'gold', B_BAN, scale=(0.05, 0.05, 0.05))
    G.flag('flag', (-0.58, bar_y - 0.03, pole_top[2] + 0.03), (1, 0, 0), (0, -1, 0.04), 1.16, 1.75, 'banner', B_BAN, wave=0.06, tails=0.22)
    cells = {
        'cloth': (lambda n: T.cloth(n, '#1F3A8A', '#D4AF37', motif='fleur', motif_color='#D4AF37', border='#D4AF37', border2='#7A1E1E', rows=3), 2, 2, 'param'),
        'cloth2': (lambda n: T.cloth(n, '#1F3A8A', '#D4AF37', motif='fleur', motif_color='#D4AF37', rows=2), 1, 1, 'param'),
        'gold': (lambda n: T.metal(n, '#D4AF37', rough=0.3, seed=2), 1, 1),
        'steel': (lambda n: T.metal(n, '#C9CDD4', rough=0.32, seed=3, hammered=True), 1, 1),
        'leather': (lambda n: T.leather(n, '#6A2A1E'), 1, 1),
        'red': (lambda n: T.cloth(n, '#8A1C22'), 1, 1),
        'feather': (lambda n: T.feather(n, '#F2F2F2', '#2348A8'), 1, 1),
        'wood': (lambda n: T.wood(n, '#5A3A22'), 1, 1),
        'banner': (lambda n: T.banner(n, '#1F3A8A', 'lion', '#D4AF37', border='#D4AF37'), 1, 2, 'param'),
    }
    r = G.build_kit(m, 'gear_mountskin_herald', cells, out)
    if not os.environ.get('ICON_ONLY'): G.render_kit(m, os.path.join(out, 'mountskin_herald.png'))
    G.render_icon(m, os.path.join(out, 'icon_mountskin_herald.png'))
    return r

OUT = os.environ.get('MG_OUT', '/tmp/mg/build')
if __name__ == '__main__':
    print(herald(OUT))
