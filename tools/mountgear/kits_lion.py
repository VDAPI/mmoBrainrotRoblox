import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mglib as G, paint as T, mats as M
from parts import Kit, V
from lms import LMS
N = 'mount_azgor'; LM = LMS[N]
HEAD = LM['head']

def mane_mask(k, ymin=3.4, zmax=-0.9):
    return k.m.select(groups=('neck',), ymin=ymin, zmax=zmax)

def pauldrons(k, mat, trim, rivet=None, spikes=None):
    BM = {'groups': ('neck', 'limb'), 'ymin': 2.3, 'k': 8}
    for sx in (1, -1):
        P = k.plate(f'paul{sx}', ('neck', 'limb'), (sx * 1.15, 3.0, -1.55), (sx, 0.35, -0.1), (0, 0, sx), 1.1, 1.0, mat, BM, shape=G.disc_shape, off=0.16, thick=0.05, trim=trim, rivet=rivet, ymin=2.0, zmax=-0.7)
        if spikes:
            c = P[P.shape[0] // 2, P.shape[1] // 2]
            for j, dz in enumerate((-0.22, 0.0, 0.22)):
                G.spike(f'pspike{sx}{j}', c + V(sx * 0.03, 0.12, dz), (sx, 0.7, 0), 0.32 if j == 1 else 0.24, 0.06, spikes, BM)

def collar(k, mat, z=-0.75, studs=None):
    BC = {'groups': ('neck', 'torso'), 'ymin': 2.2, 'k': 8}
    mm = k.m.select(groups=('neck', 'torso'), ymin=1.8, zmin=z - 0.25, zmax=z + 0.25)
    env = G.barrel(k.m, z - 0.2, z + 0.2, 3.1, mm, nz=6, nt=64, pct=90)
    pts = [G.env_point(env, z, t, 0.05) for t in np.linspace(0, 2 * math.pi, 41)]
    G.polyline_obj('collar', pts, 0.08, mat, BC, closed=True)
    if studs:
        for i, t in enumerate(np.linspace(0, 2 * math.pi, 12, endpoint=False)):
            p = G.env_point(env, z, t, 0.12); d = p - V(0, 3.1, z); d[2] = 0
            G.spike(f'cstud{i}', p, d, 0.2, 0.05, studs, BC)

def cinder(out):
    k = Kit(N, LM)
    k.caparison('cloth', 'obs', hem=2.0, flare=0.1, folds=0.04, tassels=None)
    h = k.head_plate('obs', 'ember', 'ember', w=0.95, h=0.75)
    k.horns((0.32, 5.0, -2.45), (0.5, 0.7, 0.45), 0.85, 0.11, 'horn', bend=0.4)
    pauldrons(k, 'obs', 'ember', spikes='horn')
    k.peytral('obs', 'ember', w=1.35, h=1.0, boss='ember')
    k.crupper('obs', 'ember', w=1.4, h=1.0)
    k.spine_spikes(n=6, L=0.32, r=0.07, mat='horn', z=(0.0, 1.5), off=0.12)
    sad = k.saddle('leather', 'obs', high=1.0, cantle_plate='obs')
    for i, (p, n) in enumerate(zip(*k.pick(mane_mask(k, 4.2), 7, seed=3))):
        G.spike(f'manespike{i}', p - n * 0.05, n + V(0, 0.4, 0.3), 0.35, 0.06, 'horn', {'groups': ('neck',), 'k': 6})
    k.cell('cloth', M.cloth('#1E1414', '#FF7A1A', w=2, h=2, motif='flame', motif_color='#E0561A', border='#3A2018', border2='#FF8A2A', rows=3))
    k.cell('obs', *M.lava()); k.cell('ember', *M.glow('#FF7A1A', '#FFE08A')); k.cell('horn', *M.bone('#2A2422'))
    k.cell('leather', *M.leather('#2A1A14'))
    return k.build('mountskin_cinder', out)

def lion_sun(out):
    k = Kit(N, LM)
    k.caparison('cloth', 'gold', hem=1.95, tassels={'n': 8, 'len': 0.2, 'mat': 'gold'})
    k.head_plate('gold', 'gold', None, w=0.8, h=0.6)
    # sun halo behind the head, standing on the mane
    BHALO = {'mode': 'point', 'point': (0.08, 4.6, -2.2), 'groups': ('head', 'neck'), 'k': 8}
    k.halo(V(0.08, 4.85, -1.75), (0, 0.15, -1), 1.05, 'gold', BHALO, rays=16, ray_len=0.42, r=0.05)
    for i, (p, n) in enumerate(zip(*k.pick(mane_mask(k, 3.3), 14, seed=5))):
        G.prim('torus', f'manering{i}', p + n * 0.03, 'gold', {'groups': ('neck',), 'k': 6}, rot=G.look_rot(n) @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), scale=(0.09, 0.09, 0.09), R=1.0, r=0.3, su=14, sv=5)
    k.peytral('white', 'gold', w=1.3, h=1.0, boss='gold')
    sad = k.saddle('leather', 'gold', high=1.0, cantle_plate='white')
    k.banner(sad, 'banner', 'gold', 'gold', height=3.0, w=1.0, L=1.5, tails=0.0, finial='orb')
    k.cell('cloth', M.cloth('#F3EEDF', '#D4AF37', w=2, h=2, motif='sun', motif_color='#D4AF37', border='#D4AF37', border2='#B8860B', rows=3))
    k.cell('gold', *M.gold()); k.cell('white', *M.plain('#F3EEDF', 0.4, 0.1)); k.cell('leather', *M.leather('#C8A070'))
    k.cell('banner', *M.banner('#F3EEDF', 'sun', '#D4AF37'))
    return k.build('mountskin_lion_sun', out)

def lion_war(out):
    k = Kit(N, LM)
    k.caparison('cloth', 'steel', hem=1.9, flare=0.12, folds=0.04)
    k.head_plate('steel', 'gold', 'gold', w=0.95, h=0.75)
    pauldrons(k, 'steel', 'gold', rivet='gold')
    collar(k, 'dsteel', studs='steel')
    k.peytral('steel', 'gold', w=1.35, h=1.05, boss='gold', ridge='gold')
    k.crupper('steel', 'gold', w=1.5, h=1.05, ridge='gold')
    sad = k.saddle('leather', 'steel', high=1.1, cantle_plate='steel')
    k.banner(sad, 'banner', 'wood', 'steel', height=3.3, w=1.1, L=1.7, tails=0.25)
    k.cell('cloth', M.cloth('#8E1B1B', '#D4AF37', w=2, h=2, motif='lion', motif_color='#D4AF37', border='#D4AF37', border2='#3A0C0C', rows=2))
    k.cell('steel', *M.steel()); k.cell('dsteel', *M.dsteel()); k.cell('gold', *M.gold()); k.cell('leather', *M.leather('#3A2418'))
    k.cell('wood', *M.wood()); k.cell('banner', *M.banner('#8E1B1B', 'lion', '#D4AF37', split='chevron', color2='#2A2A30'))
    return k.build('mountskin_lion_war', out)

def lion_desert(out):
    k = Kit(N, LM)
    k.caparison('rug', 'tassel', hem=2.1, flare=0.05, folds=0.015, tassels={'n': 9, 'len': 0.22, 'mat': 'tassel', 'bead': 'brass'})
    # headdress: cloth hood over the brow with a brass disc and hanging coins
    h = k.head_plate('hood', 'brass', None, w=0.95, h=0.75, off=0.05)
    G.prim('cyl', 'disc', h[h.shape[0] // 2, h.shape[1] // 2] + np.asarray(HEAD['n']) * 0.06, 'brass', k.BH, rot=G.look_rot(HEAD['n']), scale=(0.17, 0.03, 0.17), seg=20)
    for i in range(7):
        p = h[0, int(i / 6 * (h.shape[1] - 1))]
        k.hanging(p, 'tassel', k.BH, L=0.18, r=0.012, end='bead', end_mat='brass', end_r=0.045)
    # beaded strings in the mane
    for i, (p, n) in enumerate(zip(*k.pick(mane_mask(k, 3.0), 10, seed=8))):
        k.hanging(p + n * 0.03, 'tassel', {'groups': ('neck',), 'k': 6}, L=0.3, r=0.015, end='bead', end_mat='turq', end_r=0.055)
    sad = k.saddle('leather', 'brass', high=0.8, horn=True)
    k.bags(sad, 'bag', 'brass', 'roll')
    k.bells([G.env_point(k.env, z, 0.0, 0.0) + V(0, -0.0, 0) for z in (0.2, 0.9)] + [G.env_point(k.env, z, math.pi, 0.0) for z in (0.2, 0.9)], 'brass', k.BT, r=0.07)
    k.cell('rug', M.cloth('#C8553D', '#F2C14E', w=2, h=1, pattern='rug', border='#F2C14E', border2='#2B7A78'))
    k.cell('tassel', *M.plain('#F2C14E', 0.8)); k.cell('brass', *M.bronze()); k.cell('turq', *M.plain('#2BB3A8', 0.3, 0.1))
    k.cell('hood', M.cloth('#2B7A78', '#F2C14E', pattern='stripes')); k.cell('leather', *M.leather('#8B5A2B'))
    k.cell('bag', *M.leather('#6B4423')); k.cell('roll', M.cloth('#2B7A78', '#F2C14E', pattern='stripes'))
    return k.build('mountskin_lion_desert', out)

KITS = {'cinder': cinder, 'lion_sun': lion_sun, 'lion_war': lion_war, 'lion_desert': lion_desert}
OUT = os.environ.get('MG_OUT', '/tmp/mg/build')
if __name__ == '__main__':
    for n in sys.argv[1:]: print(n, KITS[n](OUT))
