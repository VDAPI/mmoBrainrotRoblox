import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mglib as G, paint as T, mats as M
from parts import Kit, V
from lms import LMS
N = 'mount_morvane'; LM = LMS[N]

def antler_tips(k, n=8, ymin=5.6):
    mask = k.m.select(groups=('head',), ymin=ymin)
    return k.pick(mask, n, seed=1, start=(0, 1, 0))

def antler_mid(k, n=8):
    mask = k.m.select(groups=('head',), ymin=5.0, ymax=5.8) & (np.abs(k.m.pos[:, 0]) > 0.45)
    return k.pick(mask, n, seed=2)

BA = {'groups': ('head',), 'k': 4}

def shade(out):
    k = Kit(N, LM)
    k.caparison('shroud', None, hem=1.9, flare=0.25, folds=0.07, thick=0.02)
    k.neck_cover('shroud2', None, t0=-20, t1=200, s=(0.02, 0.9), off=0.06)
    # bone crown on the brow: a ring of small spikes
    hc = V(*LM['head']['c'])
    ring = [hc + V(0.3 * math.cos(t), 0.08 + 0.02 * math.sin(3 * t), 0.25 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)]
    G.polyline_obj('crown', ring, 0.035, 'bone', k.BH, closed=True)
    for i, t in enumerate(np.linspace(0, 2 * math.pi, 9, endpoint=False)):
        G.spike(f'cspike{i}', hc + V(0.3 * math.cos(t), 0.08, 0.25 * math.sin(t)), (0.2 * math.cos(t), 1, 0.2 * math.sin(t)), 0.22, 0.04, 'bone', k.BH)
    pts, nn = antler_mid(k, 4)
    for p in pts: k.hanging(p, 'chainm', BA, L=0.3, r=0.012, end='lantern', end_mat='ghost')
    sad = k.saddle('leather', 'bone', high=0.9, cantle_plate='leather')
    k.cell('shroud', M.cloth('#121214', '#2E5E3A', w=2, h=2, border='#1C1C20', border2='#3FD17A', hem_frac=0.06))
    k.cell('shroud2', M.cloth('#18181C', '#2E5E3A'))
    k.cell('bone', *M.bone('#D9D2BC')); k.cell('chainm', *M.dsteel()); k.cell('lframe', *M.dsteel())
    k.cell('ghost', *M.glow('#5CFF9D', '#E8FFF0')); k.cell('leather', *M.leather('#1E1A18'))
    return k.build('mountskin_shade', out)

def spring(out):
    k = Kit(N, LM)
    k.caparison('cloth', 'leaf', hem=2.35, flare=0.06, folds=0.02, z=(-1.2, 1.0), fc=0.1, bc=0.1, trim_r=0.03)
    # flower crown at the antler bases and blossoms on the antler tips
    hc = V(*LM['head']['c'])
    crown = [hc + V(0.32 * math.cos(t), 0.12, 0.26 * math.sin(t) + 0.12) for t in np.linspace(0, 2 * math.pi, 15)]
    k.garland(np.array(crown), 'flower', 'leaf', r=0.085, bind=k.BH)
    tips, _ = antler_tips(k, 10)
    for i, p in enumerate(tips):
        G.prim('ico', f'blossom{i}', p, 'flower2' if i % 2 else 'flower', BA, scale=(0.11, 0.09, 0.11), sub=1)
        G.prim('sphere', f'bleaf{i}', p + V(0.06, -0.06, 0), 'leaf', BA, scale=(0.09, 0.03, 0.06), seg=8, rings=4)
    mids, _ = antler_mid(k, 6)
    for i, p in enumerate(mids): k.hanging(p, 'leaf', BA, L=0.35, r=0.015, end='bead', end_mat='flower2', end_r=0.06)
    neck = [G.env_point_axis(k.nenv, 0.15, t, 0.06) for t in np.linspace(-0.4, math.pi + 0.4, 14)]
    k.garland(np.array(neck), 'flower2', 'leaf', r=0.09)
    sad = k.saddle('leather', 'leaf', high=0.8)
    k.cell('cloth', M.cloth('#CDE8C2', '#F49AC2', w=2, h=1, motif='leaf', motif_color='#7FB069', border='#F49AC2', border2='#7FB069', rows=2))
    k.cell('flower', *M.plain('#FFF2A8', 0.6)); k.cell('flower2', *M.plain('#F49AC2', 0.6)); k.cell('leaf', *M.plain('#5E9E48', 0.7))
    k.cell('leather', *M.leather('#B08060'))
    return k.build('mountskin_spring', out)

def lantern(out):
    k = Kit(N, LM)
    k.caparison('cloth', 'silver', hem=2.1, flare=0.1, folds=0.03, tassels={'n': 8, 'len': 0.18, 'mat': 'silver'})
    k.neck_cover('cloth2', 'silver', t0=20, t1=160, s=(0.05, 0.75))
    tips, _ = antler_mid(k, 6)
    for p in tips: k.hanging(p, 'silver', BA, L=0.25, r=0.012, end='lantern', end_mat='flame')
    k.head_plate('silver', None, 'silver', w=0.45, h=0.7)
    sad = k.saddle('leather', 'silver', high=0.9, cantle_plate='cloth2')
    # yoke with two lanterns behind the saddle
    y = sad['cy'] + 0.05; z = sad['cz'] + 0.4
    G.polyline_obj('yoke', [[-0.75, y + 0.35, z], [-0.3, y + 0.1, z], [0.3, y + 0.1, z], [0.75, y + 0.35, z]], 0.035, 'wood', k.BS)
    for sx in (-1, 1): k.hanging((sx * 0.75, y + 0.35, z), 'silver', k.BS, L=0.12, r=0.012, end='lantern', end_mat='flame')
    k.cell('cloth', M.cloth('#1B2A4A', '#E8E8F0', w=2, h=2, motif='star', motif_color='#F2D27A', border='#C0C6D0', border2='#1B2A4A', rows=3))
    k.cell('cloth2', M.cloth('#1B2A4A', '#F2D27A', motif='star', motif_color='#F2D27A', rows=2))
    k.cell('silver', *M.silver()); k.cell('lframe', *M.silver()); k.cell('flame', *M.glow('#FFC24A', '#FFF6D8'))
    k.cell('leather', *M.leather('#3A2A20')); k.cell('wood', *M.wood('#4A3426'))
    return k.build('mountskin_lantern', out)

def stag_moon(out):
    k = Kit(N, LM)
    k.caparison('cloth', 'silver', hem=2.05, flare=0.1, folds=0.03)
    for z in np.linspace(-1.0, 1.7, 7):
        for t in (0.0, math.pi):
            p = G.env_point(k.env, z, t, 0.0); p[1] = 2.05
            k.bells([p + V(0.1 if t == 0 else -0.1, 0, 0)], 'silver', k.BT, r=0.06)
    h = k.head_plate('silver', 'silver', None, w=0.5, h=0.8)
    hc = h[-1, h.shape[1] // 2]
    arc = [hc + V(0.3 * math.cos(t), 0.3 + 0.3 * math.sin(t), 0.05) for t in np.linspace(-0.5, math.pi + 0.5, 15)]
    G.polyline_obj('crescent', arc, 0.05, 'moon', k.BH, radii=np.concatenate([np.linspace(0.2, 1, 8), np.linspace(1, 0.2, 7)]))
    tips, _ = antler_tips(k, 8)
    for i, p in enumerate(tips): G.prim('ico', f'star{i}', p, 'moon', BA, scale=(0.07, 0.07, 0.07), sub=1)
    mids, nn = antler_mid(k, 8)
    for i, (p, n) in enumerate(zip(mids, nn)):
        G.prim('torus', f'aring{i}', p, 'silver', BA, rot=G.look_rot(V(0, 1, 0.01)) @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), scale=(0.07, 0.07, 0.07), R=1.0, r=0.25, su=12, sv=5)
    k.neck_cover('cloth2', 'silver', t0=30, t1=150, s=(0.05, 0.6))
    sad = k.saddle('leather', 'silver', high=0.9, cantle_plate='cloth2')
    k.cell('cloth', M.cloth('#2A2F5A', '#C9D3F2', w=2, h=2, motif='moon', motif_color='#C9D3F2', border='#C9D3F2', border2='#5A6AB0', rows=3))
    k.cell('cloth2', M.cloth('#2A2F5A', '#C9D3F2', motif='star', motif_color='#C9D3F2', rows=2))
    k.cell('silver', *M.silver()); k.cell('moon', *M.glow('#DDE6FF', '#FFFFFF')); k.cell('leather', *M.leather('#2A2A3A'))
    return k.build('mountskin_stag_moon', out)

KITS = {'shade': shade, 'spring': spring, 'lantern': lantern, 'stag_moon': stag_moon}
OUT = os.environ.get('MG_OUT', '/tmp/mg/build')
if __name__ == '__main__':
    for n in sys.argv[1:]: print(n, KITS[n](OUT))
