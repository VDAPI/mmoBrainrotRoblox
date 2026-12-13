import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mglib as G, paint as T, mats as M
from parts import Kit, V
from lms import LMS
N = 'mount_grimrok'; LM = LMS[N]

def warg_bone(out):
    k = Kit(N, LM)
    # skull mask: bone plate over the snout with teeth and curved horns
    ch = k.chamfron('bone', None, 'bone')
    for i, q in enumerate(np.linspace(0.15, 0.85, 6)):
        p = ch[1, int(q * (ch.shape[1] - 1))]
        G.spike(f'tooth{i}', p, (0, -1, -0.2), 0.16, 0.035, 'bone', k.BH)
    k.horns((0.28, 4.45, -2.2), (0.6, 0.6, 0.5), 0.75, 0.09, 'bone', bend=0.5)
    # ribs around the chest and spine spikes
    for z in np.linspace(-0.45, 0.95, 6): k.rib(z, 'bone', r=0.045, off=0.07, t0=0.05, t1=math.pi - 0.05)
    G.polyline_obj('spine', [G.env_point(k.env, z, math.pi / 2, 0.1) for z in np.linspace(-0.6, 1.3, 12)], 0.06, 'bone', k.BT)
    k.spine_spikes(n=6, L=0.3, r=0.06, mat='bone', z=(-0.5, 1.3), off=0.12, bend=0.3)
    sad = k.saddle('hide', 'bone', high=0.9, cantle_plate='hide')
    k.banner(sad, 'banner', 'darkwood', 'bone', height=3.0, w=0.9, L=1.5, tails=0.35, finial='skull', crossbar=True)
    # tusk strings hanging from the neck
    for i, s in enumerate(np.linspace(0.1, 0.8, 5)):
        p = G.env_point_axis(k.nenv, s, -0.2 if i % 2 else math.pi + 0.2, 0.05)
        k.hanging(p, 'hide', k.BN, L=0.22, r=0.015, end='tooth', end_mat='bone')
    k.cell('bone', *M.bone()); k.cell('hide', *M.leather('#4A3628')); k.cell('darkwood', *M.wood('#2E2218'))
    k.cell('banner', *M.banner('#5A4632', 'skull', '#E8DCC0', border='#2E2218'))
    return k.build('mountskin_warg_bone', out)

def warg_raider(out):
    k = Kit(N, LM)
    k.caparison('cloth', 'iron', hem=2.2, flare=0.1, folds=0.03, z=(-0.7, 1.45))
    k.crinet('iron', None, n=4, rivet='iron')
    ch = k.chamfron('iron', None, 'iron')
    k.horns((0.25, 4.5, -2.25), (0.9, 0.35, 0.2), 0.7, 0.09, 'horn', bend=0.45)
    for sx in (-1, 1): k.shield(V(sx * 1.12, 2.95, 0.35), V(sx, 0.05, 0), 0.45, 'shield', 'iron', 'iron')
    # chain harness across the chest and around the barrel
    k.chain([G.env_point(k.env, -0.5, t, 0.13) for t in np.linspace(-0.25, math.pi + 0.25, 10)], 'chain', k.BT, r=0.045)
    k.chain([G.env_point(k.env, 1.1, t, 0.13) for t in np.linspace(-0.25, math.pi + 0.25, 10)], 'chain', k.BT, r=0.045)
    sad = k.saddle('leather', 'iron', high=1.0, cantle_plate='iron')
    k.banner(sad, 'banner', 'wood', 'iron', height=3.1, w=0.95, L=1.6, tails=0.3, finial='spear')
    k.spine_spikes(n=4, L=0.25, r=0.05, mat='iron', z=(0.9, 1.4), off=0.1)
    k.cell('cloth', M.cloth('#7A1414', '#151515', w=2, h=2, pattern='quarter', border='#151515', border2='#7A1414'))
    k.cell('iron', *M.dsteel()); k.cell('horn', *M.bone('#D8C8A8')); k.cell('chain', *M.steel()); k.cell('leather', *M.leather('#2E1E14'))
    k.cell('wood', *M.wood('#3A2A1C')); k.cell('shield', M.cloth('#151515', '#7A1414', motif='wolf', motif_color='#B02020', rows=1))
    k.cell('banner', *M.banner('#151515', 'wolf', '#B02020', border='#7A1414', split='vertical', color2='#7A1414'))
    return k.build('mountskin_warg_raider', out)

def warg_frost(out):
    k = Kit(N, LM)
    k.caparison('cloth', 'frost', hem=2.15, flare=0.1, folds=0.03)
    k.crinet('frost', 'ice', n=5, rivet='ice')
    k.chamfron('frost', 'ice', 'ice')
    k.peytral('frost', 'ice', w=1.15, h=1.0, boss='ice')
    # ice crystals along the spine and on the shoulders
    for i, z in enumerate(np.linspace(-0.6, 1.3, 7)):
        p = G.env_point(k.env, z, math.pi / 2, 0.06)
        G.crystal(f'cr{i}', p, (0.15 * (-1) ** i, 1, 0.3), 0.75 - 0.06 * abs(i - 3), 0.12, 'ice', k.BT)
        G.crystal(f'crb{i}', p + V(0.12 * (-1) ** i, 0, 0.05), (0.6 * (-1) ** i, 1, 0.2), 0.42, 0.08, 'ice', k.BT)
    sad = k.saddle('leather', 'frost', high=1.0, cantle_plate='frost')
    for s in (0.3, 0.6, 0.9):
        p = G.env_point_axis(k.nenv, s, math.pi / 2, 0.08)
        G.crystal(f'ncr{s}', p, (0, 1, 0.4), 0.55, 0.1, 'ice', k.BN)
    k.cell('cloth', M.cloth('#DCEBF5', '#6FA8DC', w=2, h=2, motif='snow', motif_color='#6FA8DC', border='#6FA8DC', border2='#2E5E8C', rows=3))
    k.cell('frost', *M.metal_tint('#9CC3E0') if hasattr(M, 'metal_tint') else (lambda n: T.metal(n, '#A8CBE6', rough=0.22, seed=12), 1, 1))
    k.cell('ice', *M.crystal('#9FE3FF')); k.cell('leather', *M.leather('#3A4A5A'))
    return k.build('mountskin_warg_frost', out)

def warg_shadow(out):
    k = Kit(N, LM)
    k.caparison('cloth', 'violet', hem=2.0, flare=0.18, folds=0.05)
    k.neck_cover('cloth2', 'violet', t0=-10, t1=190, s=(0.05, 0.95))
    k.chamfron('leather', 'violet', None)
    # spectral chains wrapped around the barrel and neck
    k.chain([G.env_point(k.env, z, t, 0.08) for z, t in zip(np.linspace(-0.6, 1.3, 14), np.linspace(-0.3, math.pi + 0.3, 14))], 'spirit', k.BT, r=0.05)
    k.chain([G.env_point_axis(k.nenv, 0.5, t, 0.08) for t in np.linspace(-0.3, math.pi + 0.3, 9)], 'spirit', k.BN, r=0.045)
    sad = k.saddle('leather', 'violet', high=0.95, cantle_plate='leather')
    k.banner(sad, 'banner', 'darkwood', 'violet', height=3.0, w=0.9, L=1.7, tails=0.4, finial='crescent')
    for i, z in enumerate((-0.2, 0.6, 1.2)):
        for sx in (0.0, math.pi):
            p = G.env_point(k.env, z, sx + (0.35 if sx == 0 else -0.35), 0.08)
            G.prim('ico', f'orb{i}{sx}', p, 'spirit', k.BT, scale=(0.08, 0.08, 0.08), sub=2)
    k.cell('cloth', M.cloth('#231833', '#8A5CF6', w=2, h=2, motif='moon', motif_color='#8A5CF6', border='#120C1C', border2='#B794F6', rows=3))
    k.cell('cloth2', M.cloth('#231833', '#8A5CF6', motif='moon', motif_color='#6D44C8', rows=2))
    k.cell('violet', *M.metal_tint('#8A5CF6') if hasattr(M, 'metal_tint') else (lambda n: T.metal(n, '#7A5AC8', rough=0.3, seed=13), 1, 1))
    k.cell('leather', *M.leather('#1A1422')); k.cell('spirit', *M.glow('#B48CFF', '#F2E8FF')); k.cell('darkwood', *M.wood('#1E1824'))
    k.cell('banner', *M.banner('#1A1226', 'moon', '#B794F6', border='#8A5CF6'))
    return k.build('mountskin_warg_shadow', out)

KITS = {'warg_bone': warg_bone, 'warg_raider': warg_raider, 'warg_frost': warg_frost, 'warg_shadow': warg_shadow}
OUT = os.environ.get('MG_OUT', '/tmp/mg/build')
if __name__ == '__main__':
    for n in sys.argv[1:]: print(n, KITS[n](OUT))
