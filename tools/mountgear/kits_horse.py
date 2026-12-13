import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mglib as G, paint as T, mats as M
from parts import Kit, V

LM = {
    'torso': {'z': (-1.95, 1.8), 'yc': 3.0, 'ymin': 2.2, 'hem': 1.45, 'limb_ymin': 2.75},
    'neck': {'p0': (0, 3.75, -1.25), 'p1': (0, 5.15, -2.2), 'up': (0, 0.6, 0.8), 'pct': 72},
    'head': {'c': (0, 4.95, -2.85), 'n': (0, 0.78, -0.62), 'w': 0.62, 'h': 1.3},
    'chest': {'c': (0, 3.05, -1.9), 'zmax': -1.2},
    'rump': {'c': (0, 3.55, 1.25), 'n': (0, 0.75, 0.66)},
    'saddle': (0, 3.6, -0.3),
}

def dragonslayer(out):
    k = Kit('mount_horse', LM)
    P = k.caparison('cloth', 'silver', hem=1.75, tassels=None, flare=0.1)
    k.crinet('steel', 'silver', n=6, rivet='silver')
    ch = k.chamfron('steel', 'silver', 'silver')
    top = ch[-1, ch.shape[1] // 2]
    G.spike('chamhorn', ch[ch.shape[0] * 2 // 3, ch.shape[1] // 2] + V(0, 0.05, -0.02), (0, 0.8, -0.6), 0.6, 0.08, 'silver', k.BH, bend=0.25)
    for sx in (-1, 1):  # cheek guards
        k.plate(f'cheek{sx}', ('head',), (sx * 0.35, 4.55, -2.55), (sx, 0, -0.2), (0, 0, 1), 0.55, 0.55, 'steel', k.BH, shape=G.disc_shape, off=0.04, thick=0.03, trim='silver')
    k.peytral('steel', 'silver', w=1.45, h=1.25, boss='silver', ridge='silver')
    k.flank_plates('steel', 'silver', n=2, y=(2.55, 3.4), rivet='silver', off=0.09)
    k.crupper('steel', 'silver', w=1.7, h=1.3, ridge='silver', rivet='silver')
    sad = k.saddle('leather', 'silver', 'leather', high=1.15, cantle_plate='steel')
    k.pennant_lance(sad, 'pennant', 'wood', 'silver', side=1)
    k.plume(top + V(0, 0.05, 0.05), 'feather', 'silver', n=5, L=0.85)
    k.cell('cloth', M.cloth('#2C5C8F', '#E8EEF5', w=2, h=2, motif='snow', motif_color='#CFE2F5', border='#E8EEF5', border2='#2C5C8F', rows=3))
    k.cell('steel', *M.steel()); k.cell('silver', *M.silver()); k.cell('leather', *M.leather('#3A2A22'))
    k.cell('wood', *M.wood('#4A3426')); k.cell('feather', *M.feather('#EAF2FA', '#4F8FD0'))
    k.cell('pennant', *M.banner('#2C5C8F', 'dragon', '#E8EEF5', border='#E8EEF5'))
    return k.build('mountskin_dragonslayer', out)

def meadow(out):
    k = Kit('mount_horse', LM)
    k.caparison('cloth', 'leaf', hem=2.3, flare=0.06, folds=0.02, trim_r=0.025, z=(-0.95, 0.55), fc=0.0, bc=0.0)
    sad = k.saddle('leather', 'brass', 'leather', high=0.8)
    k.bags(sad, 'bag', 'brass', 'roll')
    # flower garland around the neck base and the crown
    ring = [k.nenv and G.env_point_axis(k.nenv, 0.18, t, 0.07) for t in np.linspace(-0.4, math.pi + 0.4, 14)]
    k.garland(np.array(ring), 'flower', 'leaf', r=0.09)
    crown = [G.env_point_axis(k.nenv, 0.97, t, 0.08) for t in np.linspace(-0.2, math.pi + 0.2, 10)]
    k.garland(np.array(crown), 'flower2', 'leaf', r=0.08)
    # flower tucked in the tail top and a ribbon
    B_TAIL = {'groups': ('tail',), 'k': 6}
    tb = k.m.bpos('Tail_0') + V(0, 0.15, 0.1)
    for i, a in enumerate(np.linspace(0, 2 * math.pi, 6, endpoint=False)):
        G.prim('ico', f'tailflower{i}', tb + V(0.13 * math.cos(a), 0.05, 0.13 * math.sin(a)), 'flower' if i % 2 else 'flower2', B_TAIL, scale=(0.08, 0.06, 0.08))
    G.flag('ribbonL', tb + V(-0.05, 0, 0.05), (1, 0, 0), (0, -1, 0.3), 0.1, 0.9, 'cloth2', B_TAIL, wave=0.03)
    k.cell('cloth', M.cloth('#7FB069', '#F4E9C8', w=2, h=1, pattern='diamonds', border='#F4E9C8', border2='#C8553D'))
    k.cell('cloth2', M.cloth('#F4E9C8', '#7FB069', pattern='stripes'))
    k.cell('leather', *M.leather('#8B5A2B')); k.cell('brass', *M.bronze()); k.cell('bag', *M.leather('#6B4423'))
    k.cell('roll', M.cloth('#C8553D', '#F4E9C8', pattern='stripes'))
    k.cell('flower', *M.plain('#F7D04A', 0.6)); k.cell('flower2', *M.plain('#F28AB2', 0.6)); k.cell('leaf', *M.plain('#4E8B3A', 0.7))
    return k.build('mountskin_meadow', out)

def gladiator(out):
    k = Kit('mount_horse', LM)
    k.caparison('cloth', 'bronze', hem=2.0, flare=0.08, z=(-0.6, 1.72), fc=0.0, bc=0.35, tassels={'n': 7, 'len': 0.18, 'mat': 'bronze'})
    k.crinet('bronze', None, n=5, t0=10, t1=170)
    ch = k.chamfron('bronze', 'bronze', 'bronze')
    # red crest from forehead along the neck top
    crest = [G.env_point_axis(k.nenv, s, math.pi / 2, 0.12) for s in np.linspace(1.0, 0.25, 9)]
    for i, p in enumerate(crest):
        G.prim('cube', f'crest{i}', p + V(0, 0.12, 0), 'crest', k.BN, rot=G.look_rot(V(0, 0.4, 1)), scale=(0.07, 0.28 - 0.012 * i, 0.2))
    k.peytral('bronze', 'gold', w=1.35, h=1.15, boss='gold')
    sad = k.saddle('leather', 'gold', 'leather', high=0.9, cantle_plate='crest')
    for sx in (-1, 1):
        k.shield(V(sx * 0.95, 3.0, -0.25), V(sx, 0.1, 0), 0.42, 'shield', 'bronze', 'gold')
    # laurel wreath on the chamfron
    top = ch[-1, ch.shape[1] // 2]
    wreath = [top + V(0.28 * math.cos(t), -0.02, 0.28 * math.sin(t) * 0.6 + 0.05) for t in np.linspace(math.pi * 0.05, math.pi * 0.95, 9)]
    k.garland(np.array(wreath), 'laurel', 'laurel', r=0.07, bind=k.BH)
    k.cell('cloth', M.cloth('#9E1B1B', '#D4AF37', w=2, h=1, motif='leaf', motif_color='#D4AF37', border='#D4AF37', border2='#5C0E0E', rows=2))
    k.cell('bronze', *M.bronze()); k.cell('gold', *M.gold()); k.cell('leather', *M.leather('#5A3A1E'))
    k.cell('crest', *M.plain('#B3121B', 0.85)); k.cell('laurel', *M.plain('#7FA03A', 0.5, 0.2))
    k.cell('shield', M.cloth('#9E1B1B', '#D4AF37', motif='sun', motif_color='#D4AF37', rows=1))
    return k.build('mountskin_gladiator', out)

def raven(out):
    k = Kit('mount_horse', LM)
    P = k.caparison('cloth', 'iron', hem=1.4, flare=0.2, folds=0.05)
    k.crinet('iron', None, n=5, rivet='iron')
    ch = k.chamfron('iron', None, 'iron')
    for sx in (-1, 1):
        G.spike(f'chspike{sx}', ch[-3, 2 if sx < 0 else -3], (sx * 0.6, 0.8, 0.2), 0.45, 0.06, 'iron', k.BH, bend=0.3)
    k.spine_spikes(n=6, L=0.28, r=0.06, mat='iron', z=(-1.0, 1.3), off=0.12)
    # spikes along the neck crest
    for s in np.linspace(0.2, 0.9, 5):
        p = G.env_point_axis(k.nenv, s, math.pi / 2, 0.08)
        G.spike(f'nsp{s:.2f}', p, (0, 0.8, 0.5), 0.3, 0.06, 'iron', k.BN)
    k.peytral('iron', None, w=1.35, h=1.15, boss='iron', ridge='iron')
    sad = k.saddle('leather', 'iron', 'leather', high=1.1, cantle_plate='iron')
    k.banner(sad, 'banner', 'wood', 'iron', height=3.3, w=1.0, L=1.9, tails=0.35, finial='skull')
    top = ch[-1, ch.shape[1] // 2]
    k.plume(top + V(0, 0.05, 0.05), 'feather', 'iron', n=7, L=0.9, w=0.22)
    k.cell('cloth', M.cloth('#16161B', '#4B2F5E', w=2, h=2, motif='raven', motif_color='#3A3A44', border='#2A2A30', border2='#6B1F2A', rows=3))
    k.cell('iron', *M.dsteel()); k.cell('leather', *M.leather('#1E1A18')); k.cell('wood', *M.wood('#2B2420'))
    k.cell('feather', *M.feather('#141418', '#3E2E52'))
    k.cell('banner', *M.banner('#141418', 'raven', '#8E2B36', border='#3A3A44'))
    return k.build('mountskin_raven', out)

def dapple(out):
    k = Kit('mount_horse', LM)
    k.caparison('rug', 'tassel', hem=2.25, flare=0.04, folds=0.01, z=(-1.05, 0.5), fc=0.0, bc=0.0, tassels={'n': 8, 'len': 0.2, 'mat': 'tassel', 'bead': 'brass'})
    sad = k.saddle('leather', 'brass', 'leather', high=0.75, horn=True)
    k.bags(sad, 'bag', 'brass', 'roll')
    # bells on a collar
    col = [G.env_point_axis(k.nenv, 0.12, t, 0.06) for t in np.linspace(-0.3, math.pi + 0.3, 16)]
    G.polyline_obj('collar', col, 0.05, 'collar', k.BN)
    k.bells(col[1::3], 'brass', k.BN, r=0.075)
    # browband with tassels
    top = G.env_point_axis(k.nenv, 0.98, math.pi / 2, 0.06)
    bb = [G.env_point_axis(k.nenv, 0.97, t, 0.06) for t in np.linspace(-0.3, math.pi + 0.3, 12)]
    G.polyline_obj('browband', bb, 0.035, 'collar', k.BN)
    for i, p in enumerate(bb[1::2]):
        G.prim('cone', f'browtassel{i}', p + V(0, -0.1, 0), 'tassel', k.BN, scale=(0.04, 0.18, 0.04), rot=np.diag([1, -1, -1]))
    # pot + lantern hanging behind the saddle
    k.lantern(V(0.62, 3.25, sad['cz'] + 0.75), 'brass', 'lamp', k.BS, s=0.16)
    G.prim('cyl', 'pot', V(-0.62, 3.2, sad['cz'] + 0.8), 'iron', k.BS, scale=(0.17, 0.2, 0.17), r2=0.8)
    k.cell('rug', M.cloth('#8C2F39', '#E2B04A', w=2, h=1, pattern='rug', border='#E2B04A', border2='#1F4E79'))
    k.cell('tassel', *M.plain('#E2B04A', 0.8)); k.cell('brass', *M.bronze()); k.cell('leather', *M.leather('#7A4A28'))
    k.cell('bag', *M.leather('#5C3A1E')); k.cell('roll', M.cloth('#1F4E79', '#E2B04A', pattern='stripes'))
    k.cell('collar', *M.leather('#8C2F39')); k.cell('lamp', *M.glow('#FFC861')); k.cell('iron', *M.dsteel())
    return k.build('mountskin_dapple', out)

KITS = {'dragonslayer': dragonslayer, 'meadow': meadow, 'gladiator': gladiator, 'raven': raven, 'dapple': dapple}
OUT = os.environ.get('MG_OUT', '/tmp/mg/build')
if __name__ == '__main__':
    for n in sys.argv[1:]:
        print(n, KITS[n](OUT))
