import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mglib as G, paint as T, mats as M
from parts import Kit, V
from lms import LMS
N = 'mount_vaelgrath'; LM = LMS[N]
BHN = {'groups': ('head',), 'k': 4}

def horn_tips(k, n=2):
    mask = k.m.select(groups=('head',), ymin=5.55)
    return k.pick(mask, n, seed=1, start=(0, 1, 0))

def plates(k, mat, trim, ridge=None, rivet=None, crinet=True):
    if crinet: k.crinet(mat, trim, n=5, rivet=rivet)
    k.chamfron(mat, trim, ridge)
    k.peytral(mat, trim, w=1.2, h=1.1, boss=trim, ridge=ridge)
    k.crupper(mat, trim, w=1.4, h=1.05, ridge=ridge)

def s1_frost(out):
    k = Kit(N, LM)
    k.caparison('cloth', 'frost', hem=2.0, flare=0.1, folds=0.03)
    plates(k, 'frost', 'ice', 'ice')
    for i, z in enumerate(np.linspace(-0.7, 1.5, 8)):
        p = G.env_point(k.env, z, math.pi / 2, 0.06)
        G.crystal(f'cr{i}', p, (0.2 * (-1) ** i, 1, 0.35), 0.7 - 0.05 * abs(i - 3.5), 0.12, 'ice', k.BT)
    for i, (p, n) in enumerate(zip(*horn_tips(k, 2))):
        G.crystal(f'hcr{i}', p - V(0, 0.15, 0), (0.3 * np.sign(p[0] + 1e-3), 1, 0.4), 0.5, 0.09, 'ice', BHN)
    sad = k.saddle('leather', 'frost', high=1.0, cantle_plate='frost')
    k.cell('cloth', M.cloth('#E6F2FA', '#5FA8E0', w=2, h=2, motif='snow', motif_color='#5FA8E0', border='#5FA8E0', border2='#1F5A8C', rows=3))
    k.cell('frost', (lambda n: T.metal(n, '#B4D6EE', rough=0.2, seed=12), 1, 1)); k.cell('ice', *M.crystal('#A8ECFF'))
    k.cell('leather', *M.leather('#2E3E50'))
    return k.build('mountskin_s1_frost', out)

def drake_rider(out):
    k = Kit(N, LM)
    k.caparison('cloth', 'gold', hem=2.05, flare=0.12, folds=0.04, tassels={'n': 7, 'len': 0.2, 'mat': 'gold'})
    k.neck_cover('cloth2', 'gold', t0=0, t1=180, s=(0.05, 0.9))
    sad = k.saddle('leather', 'gold', high=1.45, cantle_plate='red')
    k.chain([G.env_point(k.env, -0.75, t, 0.12) for t in np.linspace(-0.2, math.pi + 0.2, 10)], 'chain', k.BT, r=0.045)
    k.chain([G.env_point_axis(k.nenv, 0.35, t, 0.1) for t in np.linspace(-0.3, math.pi + 0.3, 9)], 'chain', k.BN, r=0.04)
    k.banner(sad, 'banner', 'wood', 'gold', height=3.5, w=1.15, L=1.8, tails=0.3, finial='spear')
    for i, (p, n) in enumerate(zip(*horn_tips(k, 2))):
        G.prim('torus', f'hring{i}', p - V(0, 0.3, 0), 'gold', BHN, scale=(0.09, 0.09, 0.09), R=1.0, r=0.3, su=14, sv=5)
    k.cell('cloth', M.cloth('#8C1C1C', '#D4AF37', w=2, h=2, motif='dragon', motif_color='#D4AF37', border='#D4AF37', border2='#2A0A0A', rows=2))
    k.cell('cloth2', M.cloth('#8C1C1C', '#D4AF37', motif='dragon', motif_color='#D4AF37', rows=2))
    k.cell('gold', *M.gold()); k.cell('red', *M.plain('#8C1C1C', 0.7)); k.cell('chain', *M.steel()); k.cell('leather', *M.leather('#3A2214'))
    k.cell('wood', *M.wood('#4A2E1C')); k.cell('banner', *M.banner('#8C1C1C', 'dragon', '#D4AF37'))
    return k.build('mountskin_drake_rider', out)

def drake_obsidian(out):
    k = Kit(N, LM)
    k.caparison('cloth', 'gold', hem=1.95, flare=0.12, folds=0.04)
    plates(k, 'obs', 'gold', 'gold', rivet='gold')
    for i, (p, n) in enumerate(zip(*horn_tips(k, 2))):
        G.spike(f'hcap{i}', p - V(0, 0.25, 0), (0.15 * np.sign(p[0] + 1e-3), 1, 0.3), 0.45, 0.09, 'gold', BHN)
    k.spine_spikes(n=7, L=0.35, r=0.07, mat='gold', z=(-0.6, 1.5), off=0.1)
    sad = k.saddle('leather', 'gold', high=1.1, cantle_plate='obs')
    k.cell('cloth', M.cloth('#141418', '#D4AF37', w=2, h=2, pattern='diamonds', border='#D4AF37', border2='#141418'))
    k.cell('obs', *M.blackgold()); k.cell('gold', *M.gold()); k.cell('leather', *M.leather('#1A1414'))
    return k.build('mountskin_drake_obsidian', out)

def drake_storm(out):
    k = Kit(N, LM)
    k.caparison('cloth', 'copper', hem=2.0, flare=0.1, folds=0.03)
    plates(k, 'copper', 'spark', 'spark', crinet=True)
    for i, z in enumerate(np.linspace(-0.5, 1.4, 5)):
        p = G.env_point(k.env, z, math.pi / 2, 0.08)
        G.crystal(f'sc{i}', p, (0.25 * (-1) ** i, 1, 0.2), 0.45, 0.08, 'spark', k.BT)
    for i, (p, n) in enumerate(zip(*horn_tips(k, 2))):
        G.prim('ico', f'horb{i}', p + V(0, 0.08, 0), 'spark', BHN, scale=(0.1, 0.1, 0.1), sub=2)
    sad = k.saddle('leather', 'copper', high=1.0, cantle_plate='copper')
    k.pennant_lance(sad, 'pennant', 'darkwood', 'copper', side=-1)
    k.cell('cloth', *M.runes('#203A5A', '#7FE8FF') if False else M.cloth('#203A5A', '#7FE8FF', w=2, h=2, motif='bolt', motif_color='#7FE8FF', border='#C26B3C', border2='#7FE8FF', rows=3))
    k.cell('copper', *M.runes('#C26B3C', '#7FE8FF', metal=1.0, rough=0.35)); k.cell('spark', *M.glow('#6FE0FF', '#FFFFFF'))
    k.cell('leather', *M.leather('#2A2018')); k.cell('darkwood', *M.wood('#2A2420'))
    k.cell('pennant', *M.banner('#203A5A', 'bolt', '#7FE8FF', border='#C26B3C'))
    return k.build('mountskin_drake_storm', out)

KITS = {'s1_frost': s1_frost, 'drake_rider': drake_rider, 'drake_obsidian': drake_obsidian, 'drake_storm': drake_storm}
OUT = os.environ.get('MG_OUT', '/tmp/mg/build')
if __name__ == '__main__':
    for n in sys.argv[1:]: print(n, KITS[n](OUT))
