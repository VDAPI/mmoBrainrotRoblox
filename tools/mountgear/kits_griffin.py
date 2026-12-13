import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mglib as G, paint as T, mats as M
from parts import Kit, V
from lms import LMS
N = 'mount_royal'; LM = LMS[N]
SK = LM['skirt']
BTAIL = {'groups': ('tail',), 'k': 4}

def tail_tip(k):
    return k.m.bpos('Tail_3')

def ivory(out):
    k = Kit(N, LM)
    k.side_skirt('cloth', SK['top'], SK['hem'], SK['z'], off=0.16, trim='gold', tassels={'n': 7, 'len': 0.2, 'mat': 'gold'})
    h = k.head_plate('white', 'gold', 'gold')
    top = h[-1, h.shape[1] // 2]
    # little crown on the head
    ring = [top + V(0.2 * math.cos(t), 0.0, 0.17 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 21)]
    G.polyline_obj('crownring', ring, 0.035, 'gold', k.BH, closed=True)
    for i, t in enumerate(np.linspace(0, 2 * math.pi, 7, endpoint=False)):
        G.spike(f'cpt{i}', top + V(0.2 * math.cos(t), 0.0, 0.17 * math.sin(t)), (0, 1, 0), 0.2, 0.035, 'gold', k.BH)
        G.prim('sphere', f'cgem{i}', top + V(0.2 * math.cos(t), 0.21, 0.17 * math.sin(t)), 'ruby', k.BH, scale=(0.035, 0.035, 0.035))
    k.peytral('white', 'gold', w=1.4, h=1.1, boss='ruby')
    sad = k.saddle('leather', 'gold', high=1.0, cantle_plate='crimson')
    k.banner(sad, 'banner', 'gold', 'gold', height=3.0, w=1.0, L=1.6, tails=0.25, finial='orb')
    t3 = tail_tip(k); G.prim('cone', 'tailcap', t3 + V(0, -0.1, 0.05), 'gold', BTAIL, scale=(0.1, 0.25, 0.1), rot=np.diag([1, -1, -1]))
    k.cell('cloth', M.cloth('#F5F1E6', '#D4AF37', w=2, h=1, motif='crown', motif_color='#D4AF37', border='#B3121B', border2='#D4AF37', rows=2))
    k.cell('white', *M.plain('#F5F1E6', 0.35, 0.2)); k.cell('gold', *M.gold()); k.cell('ruby', *M.crystal('#C8102E'))
    k.cell('crimson', *M.plain('#9E1B32', 0.7)); k.cell('leather', *M.leather('#7A1E2A'))
    k.cell('banner', *M.banner('#9E1B32', 'crown', '#D4AF37'))
    return k.build('mountskin_ivory', out)

def griffin_sky(out):
    k = Kit(N, LM)
    k.side_skirt('cloth', SK['top'], SK['hem'], SK['z'], off=0.16, trim='silver')
    h = k.head_plate('silver', 'silver', 'silver')
    top = h[-1, h.shape[1] // 2]
    for sx in (-1, 1):  # winged helm fins
        for j in range(3):
            G.feather_obj(f'fin{sx}{j}', top + V(sx * 0.22, -0.1 - 0.08 * j, 0.15), (sx * 0.8, 0.6 - 0.15 * j, 0.5), (0, 0.3, 1), 0.55 - 0.1 * j, 0.14, 'silver', k.BH, curl=0.2)
    k.peytral('silver', 'blue', w=1.5, h=1.15, boss='blue', ridge='blue')
    sad = k.saddle('leather', 'silver', high=1.0, cantle_plate='blue')
    k.pennant_lance(sad, 'pennant', 'darkwood', 'silver', side=1, height=3.4)
    k.cell('cloth', M.cloth('#2E6DB4', '#E8EEF5', w=2, h=1, motif='eagle', motif_color='#E8EEF5', border='#E8EEF5', border2='#1B3F6B', rows=2))
    k.cell('silver', *M.silver()); k.cell('blue', *M.plain('#2E6DB4', 0.4, 0.4)); k.cell('leather', *M.leather('#2A3448'))
    k.cell('darkwood', *M.wood('#3A3028')); k.cell('pennant', *M.banner('#2E6DB4', 'eagle', '#E8EEF5', border='#E8EEF5'))
    return k.build('mountskin_griffin_sky', out)

def griffin_gold(out):
    k = Kit(N, LM)
    k.side_skirt('cloth', SK['top'], SK['hem'], SK['z'], off=0.16, trim='gold', flare=0.16)
    h = k.head_plate('gold', 'gold', 'gold')
    top = h[-1, h.shape[1] // 2]
    k.plume(top + V(0, 0.02, 0.1), 'redf', 'gold', n=9, L=0.9, w=0.2, spread=0.7, dir=(0, 0.7, 0.8))
    k.peytral('gold', 'gold', w=1.5, h=1.2, boss='ruby', ridge='gold')
    sad = k.saddle('leather', 'gold', high=1.1, cantle_plate='redc')
    t3 = tail_tip(k)
    for j in range(5):
        a = (j - 2) * 0.35
        G.feather_obj(f'tailf{j}', t3 + V(0, -0.05, 0.05), (math.sin(a), -0.6, 0.6), (math.cos(a), 0, -math.sin(a)), 0.5, 0.13, 'redf', BTAIL, curl=0.2)
    k.cell('cloth', M.cloth('#9E1B1B', '#D4AF37', w=2, h=1, motif='eagle', motif_color='#D4AF37', border='#D4AF37', border2='#5A0E0E', rows=2))
    k.cell('gold', *M.gold()); k.cell('ruby', *M.crystal('#D01C2C')); k.cell('redf', *M.feather('#C81E1E', '#F2B33D'))
    k.cell('redc', *M.plain('#9E1B1B', 0.7)); k.cell('leather', *M.leather('#4A1E14'))
    return k.build('mountskin_griffin_gold', out)

def griffin_wild(out):
    k = Kit(N, LM)
    k.side_skirt('hide', SK['top'], SK['hem'] + 0.15, SK['z'], off=0.16, trim='cord', flare=0.08)
    BN = {'groups': ('neck', 'head'), 'k': 6}
    neck_pts, nn = k.pick(k.m.select(groups=('neck',), ymin=2.2), 9, seed=4)
    for i, p in enumerate(neck_pts):
        k.hanging(p, 'cord', BN, L=0.3, r=0.014, end='feather', end_mat='featherw' if i % 2 else 'featherr')
    k.beads([p + V(0, -0.1, 0) for p in neck_pts], ['turq', 'red', 'bone'], BN, r=0.05)
    hp, hn = k.pick(k.m.select(groups=('head',), ymin=5.0, zmin=-2.2), 4, seed=7)
    for i, (p, n) in enumerate(zip(hp, hn)):
        G.feather_obj(f'hfeather{i}', p, n + V(0, 0.8, 0.5), (1, 0, 0), 0.6, 0.14, 'featherr' if i % 2 else 'featherw', k.BH, curl=0.3)
    sad = k.saddle('hide', 'bone', high=0.9, cantle_plate='hide')
    # bone totem behind the saddle
    B = dict(k.BS); base = V(0, sad['cy'], sad['cz'] + 0.3)
    G.polyline_obj('totem', [base, base + V(0, 1.6, 0.1)], 0.05, 'wood', B)
    G.prim('sphere', 'totemskull', base + V(0, 1.75, 0.1), 'bone', B, scale=(0.14, 0.15, 0.16))
    for sx in (-1, 1):
        G.spike(f'totemhorn{sx}', base + V(sx * 0.1, 1.82, 0.1), (sx, 0.7, 0), 0.35, 0.045, 'bone', B, bend=0.35)
        k.hanging(base + V(sx * 0.08, 1.4, 0.1), 'cord', B, L=0.35, r=0.012, end='feather', end_mat='featherr')
    k.cell('hide', *M.hide('#B08A5A', '#8C2F1E')); k.cell('cord', *M.plain('#6B4423', 0.8)); k.cell('bone', *M.bone())
    k.cell('featherw', *M.feather('#F2F2F2', '#2A2A2A')); k.cell('featherr', *M.feather('#C8553D', '#2A2A2A'))
    k.cell('turq', *M.plain('#2BB3A8', 0.3)); k.cell('red', *M.plain('#B3221B', 0.4)); k.cell('wood', *M.wood('#5A3A22'))
    return k.build('mountskin_griffin_wild', out)

KITS = {'ivory': ivory, 'griffin_sky': griffin_sky, 'griffin_gold': griffin_gold, 'griffin_wild': griffin_wild}
OUT = os.environ.get('MG_OUT', '/tmp/mg/build')
if __name__ == '__main__':
    for n in sys.argv[1:]: print(n, KITS[n](OUT))
