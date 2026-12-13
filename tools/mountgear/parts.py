"""Reusable gear parts over a mount's landmarks (LM). All coordinates Roblox model space."""
import math, numpy as np
import os
import mglib as G
ICON_VIEW = {
    "mount_royal": {"loc": (7.0, 7.6, 5.2), "target": (0, 0, 3.4)},
    "mount_morvane": {"loc": (7.0, 7.6, 5.4), "target": (0, 0, 3.6)},
    "mount_vaelgrath": {"loc": (6.6, 7.2, 5.0), "target": (0, 0, 3.4)},
}

def V(*a): return np.array(a, float)

class Kit:
    def __init__(self, mount_name, lm):
        G.reset(); G.PIECES.clear()
        self.m = G.Mount(mount_name); self.lm = lm; self.cells = {}
        m = self.m
        t = lm['torso']
        mask = m.select(ymin=t['ymin'], zmin=t['z'][0] - 0.5, zmax=t['z'][1] + 0.4, ymax=t.get('ymax'))
        mask &= ~np.isin(m.vgroup, list(t.get('exclude', ('head', 'tail', 'wing'))))
        if t.get('xabs'): mask &= np.abs(m.pos[:, 0]) <= t['xabs']
        self.tmask = mask
        self.env = G.barrel(m, t['z'][0] - 0.1, t['z'][1] + 0.1, t['yc'], mask, nz=44, nt=96, pct=t.get('pct', 96))
        self.yc = t['yc'] if not callable(t['yc']) else t['yc'](0)
        self.BT = {'groups': t.get('bind_groups', ('torso',)), 'ymin': t['ymin'], 'clamp_y': t.get('clamp', t['ymin'] + 0.5), 'k': 10}
        if 'neck' in lm:
            n = lm['neck']
            nm = m.select(groups=n.get('groups', ('torso', 'head', 'neck')), ymin=n.get('ymin', 0), ymax=n.get('ymax'))
            self.nenv = G.barrel_axis(m, nm, n['p0'], n['p1'], up=n['up'], pct=n.get('pct', 70))
            self.BN = {'groups': n.get('bind_groups', ('torso', 'head', 'neck')), 'k': 8}
        self.BH = {'groups': ('head',), 'k': 6}
        s = lm['saddle']
        self.BS = {'mode': 'point', 'point': tuple(s), 'groups': t.get('bind_groups', ('torso',)), 'k': 16}

    def cell(self, key, fn, w=1, h=1, mode='smart'):
        if isinstance(fn, tuple):
            self.cells[key] = tuple(fn) + (('smart',) if len(fn) == 3 else ())
        else:
            self.cells[key] = (fn, w, h, mode)

    # ------------------------------------------------------------------------------------------------ cloth
    def caparison(self, mat='cloth', trim='gold', hem=None, off=0.05, flare=0.16, folds=0.035, tassels=None, z=None, fc=0.55, bc=0.45, thick=0.03, trim_r=0.03, arc=None, fringe=None):
        t = self.lm['torso']; z0, z1 = z or (t['z'][0] + 0.1, t['z'][1] - 0.08)
        hem = t['hem'] if hem is None else hem
        P = G.drape(self.env, z0, z1, hem, off=off, nz=44, nacross=60, flare=flare, folds=folds, fold_n=9, front_curve=fc, back_curve=bc, arc=arc)
        cap = G.grid_obj('caparison', P, mat, self.BT, mirror_v=True); G.orient_out(cap, center_r=(0, t['yc'], (z0 + z1) / 2)); G.solidify(cap, thick)
        if trim:
            for k, row in [(0, P[0]), (1, P[-1])]:
                G.polyline_obj(f'hemtrim{k}', row + V(0, -0.01, 0), trim_r, trim, self.BT)
            G.polyline_obj('fronttrim', P[:, 0], trim_r * 0.9, trim, self.BT); G.polyline_obj('backtrim', P[:, -1], trim_r * 0.9, trim, self.BT)
        if tassels:
            for side in (0, -1):
                row = P[side]
                for q in np.linspace(0.05, 0.95, tassels.get('n', 9)):
                    p = row[int(q * (len(row) - 1))]
                    L = tassels.get('len', 0.22)
                    G.prim('cone', f'tassel{side}{q:.2f}', p + V(0, -L / 2, 0), tassels.get('mat', trim), self.BT, scale=(tassels.get('r', 0.05), L, tassels.get('r', 0.05)), rot=np.diag([1, -1, -1]))
                    if tassels.get('bead'): G.prim('sphere', f'bead{side}{q:.2f}', p + V(0, -0.02, 0), tassels['bead'], self.BT, scale=(0.05, 0.05, 0.05))
        return P

    def neck_cover(self, mat='cloth2', trim='gold', t0=-15, t1=195, s=(0.05, 1.0), off=0.05, thick=0.025):
        NP = G.sleeve(self.nenv, s[0], s[1], math.radians(t0), math.radians(t1), off, ns=20, nt=34)
        nk = G.grid_obj('neckcloth', NP, mat, self.BN, mirror_v=True); G.orient_out(nk, center_r=G.env_point_axis(self.nenv, 0.5, 0, -0.3)); G.solidify(nk, thick)
        if trim:
            G.polyline_obj('necktrimA', NP[0], 0.025, trim, self.BN); G.polyline_obj('necktrimB', NP[-1], 0.025, trim, self.BN)
        return NP

    def crinet(self, mat='steel', trim='gold', n=6, t0=-25, t1=205, off=0.07, s=(0.06, 0.98), rivet=None):
        """Overlapping neck lames."""
        out = []
        for k in range(n):
            a = s[0] + (s[1] - s[0]) * k / n; b = s[0] + (s[1] - s[0]) * (k + 1.25) / n
            P = G.sleeve(self.nenv, a, min(b, s[1]), math.radians(t0), math.radians(t1), off + 0.012 * k, ns=6, nt=26)
            ob = G.grid_obj(f'lame{k}', P, mat, self.BN); G.orient_out(ob, center_r=G.env_point_axis(self.nenv, a, 0, -0.3)); G.solidify(ob, 0.03); G.bevel(ob, 0.01)
            if trim: G.polyline_obj(f'lametrim{k}', P[:, 0], 0.018, trim, self.BN)
            if rivet:
                mid = P[P.shape[0] // 2, 0]; nrm = mid - G.env_point_axis(self.nenv, a, math.pi / 2, -0.4)
                G.rivets(f'lr{k}', [mid], [nrm], 0.035, rivet, self.BN)
            out.append(P)
        return out

    # ------------------------------------------------------------------------------------------------ plates
    def plate(self, name, mask_groups, center, ndir, adir, w, h, mat, bind, shape=None, off=0.06, thick=0.04, trim=None, trim_r=0.022, nu=20, nv=20, ridge=None, rivet=None, ymin=None, zmax=None, zmin=None, pct=97, rad=0.12, smooth=1.2):
        mask = self.m.select(groups=mask_groups, ymin=ymin, zmax=zmax, zmin=zmin)
        P = G.heightfield(self.m, mask, center, ndir, adir, w, h, nu=nu, nv=nv, off=off, shape=shape, pct=pct, rad=rad, smooth=smooth)
        ob = G.grid_obj(name, P, mat, bind); G.orient_out(ob, direction_r=ndir); G.solidify(ob, thick); G.bevel(ob, 0.012)
        if trim:
            for k, e in enumerate([P[0], P[-1], P[:, 0], P[:, -1]]):
                G.polyline_obj(f'{name}trim{k}', e, trim_r, trim, bind)
        if ridge:
            G.polyline_obj(f'{name}ridge', P[:, P.shape[1] // 2] + np.asarray(ndir) / np.linalg.norm(ndir) * 0.03, 0.028, ridge, bind)
        if rivet:
            N = G.normals_from_grid(P)
            pts = [P[0, i] for i in range(2, P.shape[1] - 2, 4)] + [P[-1, i] for i in range(2, P.shape[1] - 2, 4)]
            G.rivets(f'{name}riv', pts, [np.asarray(ndir)] * len(pts), 0.03, rivet, bind)
        return P

    def chamfron(self, mat='steel', trim='gold', ridge='gold', **kw):
        c = self.lm['head']
        sh = kw.pop('shape', lambda U, Vv: (U * (0.62 + 0.38 * (Vv + 1) / 2) * (1 - 0.25 * np.clip(Vv - 0.6, 0, 1)), Vv))
        P = self.plate('chamfron', ('head',), c['c'], c['n'], c.get('a', (-1, 0, 0)), c['w'], c['h'], mat, self.BH, shape=sh, off=kw.pop('off', 0.04), thick=0.035, ridge=ridge, **kw)
        if trim:
            G.polyline_obj('chamedgeL', P[:, 0], 0.022, trim, self.BH); G.polyline_obj('chamedgeR', P[:, -1], 0.022, trim, self.BH)
        return P

    def peytral(self, mat='steel', trim='gold', w=1.3, h=1.1, boss=None, **kw):
        c = self.lm['chest']
        sh = kw.pop('shape', lambda U, Vv: (U * (1 - 0.3 * np.clip(-Vv, 0, 1)), Vv + 0.25 * U ** 2 * (Vv < 0)))
        P = self.plate('peytral', c.get('groups', ('torso', 'neck')), c['c'], c.get('n', (0, 0.12, -1)), (-1, 0, 0), w, h, mat, {'groups': c.get('bind', ('torso', 'neck')), 'ymin': c.get('ymin', 2.3), 'k': 8}, shape=sh, ymin=c.get('ymin', 2.3), zmax=c.get('zmax'), off=kw.pop('off', 0.06), **kw)
        if trim: G.polyline_obj('peytraledge', P[0], 0.025, trim, {'groups': ('torso', 'neck'), 'ymin': 2.3})
        if boss:
            G.prim('sphere', 'peytralboss', P[P.shape[0] // 2, P.shape[1] // 2] + np.asarray(c.get('n', (0, 0.12, -1))) * 0.05, boss, {'groups': c.get('bind', ('torso', 'neck')), 'ymin': c.get('ymin', 2.3)}, rot=G.look_rot(c.get('n', (0, 0.12, -1))), scale=(0.17, 0.07, 0.17))
        return P

    def flank_plates(self, mat='steel', trim='gold', n=3, y=(2.5, 3.5), z=None, off=0.1, rivet=None):
        t = self.lm['torso']; z0, z1 = z or (t['z'][0] + 0.4, t['z'][1] - 0.3)
        mask = self.tmask
        for sx in (1, -1):
            for k in range(n):
                a = z0 + (z1 - z0) * k / n; b = z0 + (z1 - z0) * (k + 1.15) / n
                c = V(sx * 0.6, (y[0] + y[1]) / 2, (a + b) / 2)
                P = G.heightfield(self.m, mask, c, (sx, 0.15, 0), (0, 0, sx), b - a, y[1] - y[0], nu=10, nv=10, off=off + 0.01 * k)
                ob = G.grid_obj(f'flank{sx}{k}', P, mat, self.BT); G.orient_out(ob, direction_r=(sx, 0, 0)); G.solidify(ob, 0.035); G.bevel(ob, 0.012)
                if trim:
                    G.polyline_obj(f'flanktrim{sx}{k}', P[0], 0.02, trim, self.BT); G.polyline_obj(f'flanktrimb{sx}{k}', P[-1], 0.02, trim, self.BT)
                if rivet:
                    G.rivets(f'fr{sx}{k}', [P[1, 1], P[1, -2], P[-2, 1], P[-2, -2]], [V(sx, 0, 0)] * 4, 0.03, rivet, self.BT)

    def crupper(self, mat='steel', trim='gold', w=1.5, h=1.1, off=0.1, **kw):
        c = self.lm['rump']
        return self.plate('crupper', ('torso', 'limb'), c['c'], c.get('n', (0, 0.7, 0.7)), (1, 0, 0), w, h, mat, self.BT, shape=G.disc_shape, off=off, trim=trim, ymin=self.lm['torso']['ymin'] + 0.4, **kw)

    # ------------------------------------------------------------------------------------------------ saddle
    def saddle(self, seat='leather', frame='gold', flap='leather', high=1.0, w=1.05, l=1.35, cantle_plate=None, flaps=False, horn=False):
        s = V(*self.lm['saddle']); m = self.m
        allm = self.tmask & (m.pos[:, 1] >= s[1] - 0.8)
        P = G.heightfield(m, allm, s, (0, 1, 0), (1, 0, 0), w, l, nu=18, nv=20, off=0.14, shape=G.strip_shape(lambda u: 1 - 0.1 * u ** 2, lambda u: -1 + 0.25 * u ** 2))
        se = G.grid_obj('seat', P, seat, self.BS); G.orient_out(se, direction_r=(0, 1, 0)); G.solidify(se, 0.07); G.bevel(se, 0.015)
        back = P[0] if P[0][:, 2].mean() > P[-1][:, 2].mean() else P[-1]; front = P[-1] if back is P[0] else P[0]
        cz = back[:, 2].mean(); fz = front[:, 2].mean(); cy = back[:, 1].max(); fy = front[:, 1].max()
        arc = np.array([[0.42 * math.cos(t), cy + 0.08 + 0.36 * high * math.sin(t), cz + 0.04] for t in np.linspace(0.15, math.pi - 0.15, 14)])
        G.polyline_obj('cantle', arc, 0.065, frame, self.BS)
        cp = np.array([[[0.4 * math.cos(t), cy - 0.02 + 0.34 * high * math.sin(t) * k, cz + 0.02] for t in np.linspace(0.2, math.pi - 0.2, 12)] for k in (0.0, 1.0)])
        pl = G.grid_obj('cantleplate', cp, cantle_plate or seat, self.BS); G.solidify(pl, 0.05, 0)
        parc = np.array([[0.3 * math.cos(t), fy + 0.05 + 0.22 * high * math.sin(t), fz - 0.02] for t in np.linspace(0.2, math.pi - 0.2, 12)])
        G.polyline_obj('pommel', parc, 0.055, frame, self.BS)
        if horn:
            G.prim('cyl', 'horn', V(0, fy + 0.3 * high, fz - 0.02), frame, self.BS, scale=(0.05, 0.25, 0.05))
            G.prim('sphere', 'hornknob', V(0, fy + 0.45 * high, fz - 0.02), frame, self.BS, scale=(0.08, 0.06, 0.08))
        if flaps:
            side_mask = self.tmask & (m.pos[:, 1] >= self.lm['torso']['ymin'] + 0.2)
            for sx in (1, -1):
                fl = G.heightfield(m, side_mask, (sx * 0.5, s[1] - 0.45, (cz + fz) / 2), (sx, 0.25, 0), (0, 0, 1), 0.95, 0.8, nu=14, nv=12, off=0.15,
                                   shape=G.strip_shape(lambda u: 1 + 0 * u, lambda u: -1 + 0.35 * u ** 2))
                f = G.grid_obj(f'flap{sx}', fl, flap, self.BS); G.orient_out(f, direction_r=(sx, 0, 0)); G.solidify(f, 0.03)
                G.polyline_obj(f'flapedge{sx}', fl[0], 0.02, frame, self.BS)
        return {'cz': cz, 'fz': fz, 'cy': cy, 'fy': fy}

    # ------------------------------------------------------------------------------------------------ banner
    def banner(self, sad, mat='banner', pole='wood', metal='gold', height=3.4, w=1.15, L=1.7, tails=0.22, finial='spear', x=0.0, crossbar=True, back=0.32):
        B = dict(self.BS)
        base = V(x, sad['cy'] - 0.05, sad['cz'] + back); top = base + V(0, height, 0.15)
        G.polyline_obj('pole', [base, top], 0.045, pole, B)
        if finial == 'spear':
            G.prim('sphere', 'finial', top + V(0, 0.08, 0), metal, B, scale=(0.09, 0.09, 0.09))
            G.spike('finialtip', top + V(0, 0.14, 0), (0, 1, 0), 0.35, 0.06, metal, B)
        elif finial == 'orb':
            G.prim('sphere', 'finial', top + V(0, 0.14, 0), metal, B, scale=(0.16, 0.16, 0.16))
        elif finial == 'crescent':
            arc = [top + V(0.22 * math.cos(t), 0.25 + 0.22 * math.sin(t), 0) for t in np.linspace(-0.6, math.pi + 0.6, 14)]
            G.polyline_obj('crescent', arc, 0.04, metal, B, radii=np.concatenate([np.linspace(0.2, 1, 7), np.linspace(1, 0.2, 7)]))
        elif finial == 'skull':
            G.prim('sphere', 'finial', top + V(0, 0.16, 0), metal, B, scale=(0.15, 0.16, 0.17))
            for sx in (-1, 1): G.spike(f'fh{sx}', top + V(sx * 0.12, 0.24, 0), (sx, 0.8, 0), 0.4, 0.05, metal, B, bend=0.3)
        bar_y = top[1] - 0.15
        if crossbar:
            G.polyline_obj('crossbar', [[x - w / 2 - 0.07, bar_y, top[2]], [x + w / 2 + 0.07, bar_y, top[2]]], 0.03, metal, B)
            for sx in (-1, 1): G.prim('sphere', f'barend{sx}', (x + sx * (w / 2 + 0.07), bar_y, top[2]), metal, B, scale=(0.05, 0.05, 0.05))
        G.flag('flag', (x - w / 2, bar_y - 0.03, top[2] + 0.03), (1, 0, 0), (0, -1, 0.04), w, L, mat, B, wave=0.06, tails=tails)
        return top

    def pennant_lance(self, sad, mat='banner', pole='wood', metal='steel', side=1, height=3.6):
        B = dict(self.BS)
        base = V(side * 0.55, sad['cy'] - 0.5, sad['cz'] + 0.1); top = base + V(side * 0.25, height, 0.3)
        G.polyline_obj('lance', [base, top], 0.05, pole, B)
        G.spike('lancetip', top, (side * 0.07, 1, 0.08), 0.5, 0.07, metal, B)
        d = (top - base) / np.linalg.norm(top - base)
        G.flag('pennant', top - d * 0.45, -d, V(0, 0, 1), 0.9, 1.0, mat, B, wave=0.07, tails=0.35, wave_dir=V(1, 0, 0))

    # ------------------------------------------------------------------------------------------------ ornaments
    def plume(self, at, mat='feather', sock='gold', n=7, L=0.95, w=0.2, spread=0.55, dir=(0, 1, 0.35)):
        B = {'mode': 'point', 'point': tuple(at), 'groups': ('head',)} if at[1] > 4.0 else {'mode': 'point', 'point': tuple(at), 'groups': ('torso', 'head', 'neck')}
        at = V(*at)
        if sock: G.prim('cyl', 'plumesock', at + V(0, 0.1, 0.03), sock, B, scale=(0.06, 0.22, 0.06))
        for k, a in enumerate(np.linspace(-spread, spread, n)):
            d = V(math.sin(a) * 0.7, dir[1], dir[2] + 0.15 * abs(a))
            G.feather_obj(f'plume{k}', at + V(0, 0.18, 0.04), d, (math.cos(a), 0, -math.sin(a) * 0.3), L * (1 - 0.25 * abs(a)), w, mat, B, curl=0.35)

    def spikes_line(self, pts, dirs, L, r, mat, bind, bend=0.0):
        for k, (p, d) in enumerate(zip(pts, dirs)):
            G.spike(f'sp{len(G.PIECES)}', p, d, L if np.isscalar(L) else L[k], r, mat, bind, bend=bend)

    def spine_spikes(self, n=7, L=0.35, r=0.07, mat='steel', z=None, off=0.08, bend=0.0):
        t = self.lm['torso']; z0, z1 = z or (t['z'][0] + 0.3, t['z'][1] - 0.2)
        pts = []; ds = []
        for zz in np.linspace(z0, z1, n):
            p = G.env_point(self.env, zz, math.pi / 2, off); pts.append(p); ds.append(V(0, 1, 0.35))
        self.spikes_line(pts, ds, L, r, mat, self.BT, bend)

    def shield(self, at, normal, r, face='shield', rim='steel', boss='gold', bind=None, emblem=True):
        bind = bind or self.BS
        R = G.look_rot(normal)
        ob = G.prim('cyl', 'shield', at, face, bind, rot=R, scale=(r, 0.05, r), seg=24)
        G.prim('torus', 'shieldrim', at + np.asarray(normal) * 0.02, rim, bind, rot=R @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), scale=(r, r, r), R=1.0, r=0.06, su=28, sv=6)
        G.prim('sphere', 'shieldboss', at + np.asarray(normal) * 0.05, boss, bind, rot=R, scale=(r * 0.28, r * 0.18, r * 0.28))
        return ob

    def bags(self, sad, mat='leather', strap='gold', roll='cloth2', bedroll=True, z=None):
        m = self.m; s = V(*self.lm['saddle'])
        zc = (sad['cz'] + 0.45) if z is None else z
        side_mask = self.tmask & (m.pos[:, 1] >= self.lm['torso']['ymin'] + 0.2)
        for sx in (1, -1):
            c = G.heightfield(m, side_mask, (sx * 0.55, s[1] - 0.75, zc), (sx, 0.1, 0), (0, 0, sx), 0.5, 0.5, nu=3, nv=3, off=0.25)
            ctr = c[1, 1]
            G.prim('cube', f'bag{sx}', ctr, mat, self.BS, scale=(0.2, 0.45, 0.48))
            G.prim('cube', f'baglid{sx}', ctr + V(sx * 0.02, 0.18, 0), mat, self.BS, scale=(0.23, 0.14, 0.5))
            G.prim('cube', f'bagstrap{sx}', ctr + V(sx * 0.11, 0.0, 0), strap, self.BS, scale=(0.02, 0.5, 0.06))
        if bedroll:
            G.prim('cyl', 'bedroll', V(0, sad['cy'] + 0.05, sad['cz'] + 0.45), roll, self.BS, rot=np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]]), scale=(0.17, 1.1, 0.17), seg=16)
            for sx in (-0.3, 0.3): G.prim('torus', f'rollstrap{sx}', V(sx, sad['cy'] + 0.05, sad['cz'] + 0.45), strap, self.BS, rot=np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), scale=(0.18, 0.18, 0.18), R=1.0, r=0.12, su=16, sv=5)

    def garland(self, pts, flower='flower', leaf='leaf', r=0.08, bind=None, every=1, step=0.13):
        bind = bind or self.BN
        P = G.resample(G.catmull(pts, 60), max(6, int(np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)) / step)))
        G.polyline_obj('vine', P, 0.025, leaf, bind)
        for k, p in enumerate(P[::every]):
            if k % 2 == 0:
                G.prim('ico', f'flower{k}', p, flower, bind, scale=(r, r * 0.7, r), sub=1)
            else:
                G.prim('sphere', f'leafb{k}', p, leaf, bind, scale=(r * 0.9, r * 0.35, r * 0.6), seg=8, rings=5)

    def bells(self, pts, mat='gold', bind=None, r=0.07):
        bind = bind or self.BT
        for k, p in enumerate(pts):
            G.prim('sphere', f'bell{k}', V(*p) + V(0, -r, 0), mat, bind, scale=(r, r * 1.1, r))

    def lantern(self, at, frame='steel', glass='glow', bind=None, s=0.18):
        bind = bind or self.BS; at = V(*at)
        G.prim('cube', 'lglass', at, glass, bind, scale=(s, s * 1.4, s))
        for dx in (-1, 1):
            for dz in (-1, 1):
                G.polyline_obj(f'lbar{dx}{dz}', [at + V(dx * s / 2, -s * 0.75, dz * s / 2), at + V(dx * s / 2, s * 0.75, dz * s / 2)], 0.012, frame, bind)
        G.prim('cone', 'lroof', at + V(0, s * 0.95, 0), frame, bind, scale=(s * 0.8, s * 0.5, s * 0.8), seg=4)
        G.prim('cube', 'lbase', at + V(0, -s * 0.8, 0), frame, bind, scale=(s * 1.1, s * 0.15, s * 1.1))
        G.prim('torus', 'lring', at + V(0, s * 1.3, 0), frame, bind, rot=np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), scale=(0.05, 0.05, 0.05), R=1.0, r=0.25, su=12, sv=5)

    def build(self, kit_id, out, render=True):
        r = G.build_kit(self.m, f'gear_{kit_id}', self.cells, out)
        if render and not os.environ.get('ICON_ONLY'):
            G.render_kit(self.m, f'{out}/{kit_id}.png')
        G.render_icon(self.m, f'{out}/icon_{kit_id}.png', **ICON_VIEW.get(self.m.name, {}))
        return r

def _side_skirt(self, mat, y_top, hem, z, off=0.08, flare=0.12, trim=None, trim_r=0.025, thick=0.03, tassels=None, nu=22, nv=14, top_inset=0.0):
    out = []
    for sx in (1, -1):
        c = V(sx * 0.7, (y_top + hem) / 2, (z[0] + z[1]) / 2)
        P = G.heightfield(self.m, self.tmask, c, (sx, 0, 0), (0, 0, sx), z[1] - z[0], y_top - hem, nu=nu, nv=nv, off=off, rad=0.18)
        # rows: v from bottom (-1) to top (+1) along b = n x a
        if P[0, 0, 1] > P[-1, 0, 1]: P = P[::-1]
        t = np.linspace(1, 0, P.shape[0])[:, None]
        P[..., 0] += sx * flare * t ** 1.5
        ob = G.grid_obj(f'skirt{sx}', P, mat, self.BT, mirror_v=False); G.orient_out(ob, direction_r=(sx, 0, 0)); G.solidify(ob, thick)
        if trim:
            G.polyline_obj(f'skirthem{sx}', P[0], trim_r, trim, self.BT); G.polyline_obj(f'skirttop{sx}', P[-1], trim_r * 0.8, trim, self.BT)
            G.polyline_obj(f'skirtf{sx}', P[:, 0], trim_r * 0.8, trim, self.BT); G.polyline_obj(f'skirtb{sx}', P[:, -1], trim_r * 0.8, trim, self.BT)
        if tassels:
            for q in np.linspace(0.05, 0.95, tassels.get('n', 7)):
                p = P[0, int(q * (P.shape[1] - 1))]; L = tassels.get('len', 0.2)
                G.prim('cone', f'st{sx}{q:.2f}', p + V(0, -L / 2, 0), tassels.get('mat', trim), self.BT, scale=(0.045, L, 0.045), rot=np.diag([1, -1, -1]))
        out.append(P)
    return out
Kit.side_skirt = _side_skirt

def _head_plate(self, mat, trim=None, ridge=None, c=None, n=None, w=None, h=None, a=(-1, 0, 0), shape=None, off=0.04, groups=('head',)):
    hd = self.lm['head']
    c = c or hd['c']; n = n or hd['n']; w = w or hd['w']; h = h or hd['h']
    P = self.plate('helm', groups, c, n, a, w, h, mat, self.BH, shape=shape or G.disc_shape, off=off, thick=0.035, trim=trim, ridge=ridge)
    return P
Kit.head_plate = _head_plate

def _verts(self, groups=None, **kw):
    return self.m.pos[self.m.select(groups=groups, **kw)]
Kit.verts = _verts

def _vn(self):
    if not hasattr(self, '_vn'):
        p = self.m.pos; f = self.m.faces
        fn = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
        n = np.zeros_like(p)
        for k in range(3): np.add.at(n, f[:, k], fn)
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        # make them point away from the body axis (faces may be wound either way)
        ax = np.stack([np.zeros(len(p)), np.full(len(p), self.yc), p[:, 2]], 1)
        flip = np.einsum('ij,ij->i', n, p - ax) < 0
        n[flip] *= -1
        self._vn = n
    return self._vn
Kit.normals = _vn

def _pick(self, mask, n, seed=0, start=None):
    """Farthest point sampling over masked vertices -> (pts, normals)."""
    ids = np.nonzero(mask)[0]
    if len(ids) == 0: return np.zeros((0, 3)), np.zeros((0, 3))
    p = self.m.pos[ids]
    rng = np.random.default_rng(seed)
    first = rng.integers(len(ids)) if start is None else int(np.argmax(p @ np.asarray(start, float)))
    sel = [first]; d = np.linalg.norm(p - p[first], axis=1)
    for _ in range(n - 1):
        j = int(np.argmax(d)); sel.append(j); d = np.minimum(d, np.linalg.norm(p - p[j], axis=1))
    N = self.normals()[ids[sel]]
    return p[sel], N
Kit.pick = _pick

def _chain(self, pts, mat, bind, r=0.05, step=None):
    P = np.asarray(pts, float)
    L = np.sum(np.linalg.norm(np.diff(P, axis=0), axis=1)); step = step or r * 2.6
    P = G.resample(P, max(3, int(L / step)))
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]; d = b - a; d /= np.linalg.norm(d) + 1e-9
        up = np.array([0, 1.0, 0]) if abs(d[1]) < 0.9 else np.array([1.0, 0, 0])
        R = G.look_rot(d, up)
        if i % 2: R = R @ np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)
        # torus lies in local xz of prim frame (after its axis swap the ring plane contains local y?) -> orient link along d
        G.prim('torus', f'link{len(G.PIECES)}', (a + b) / 2, mat, bind, rot=R @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), scale=(r * 0.8, r * 1.35, r), R=1.0, r=0.28, su=10, sv=4)
Kit.chain = _chain

def _rib(self, z, mat, r=0.05, off=0.06, t0=-0.15, t1=math.pi + 0.15, n=16, radii=None):
    pts = [G.env_point(self.env, z, t, off) for t in np.linspace(t0, t1, n)]
    G.polyline_obj(f'rib{len(G.PIECES)}', pts, r, mat, self.BT, radii=radii)
    return pts
Kit.rib = _rib

def _halo(self, center, normal, R, mat, bind, rays=12, ray_len=0.3, r=0.04, ray_mat=None):
    nrm = np.asarray(normal, float); nrm /= np.linalg.norm(nrm)
    a = np.cross(nrm, [0, 1, 0]); a = a / np.linalg.norm(a) if np.linalg.norm(a) > 1e-6 else np.array([1.0, 0, 0]); b = np.cross(nrm, a)
    ring = [np.asarray(center) + R * (math.cos(t) * a + math.sin(t) * b) for t in np.linspace(0, 2 * math.pi, 33)]
    G.polyline_obj(f'halo{len(G.PIECES)}', ring, r, mat, bind, closed=True)
    for k in range(rays):
        t = 2 * math.pi * k / rays; d = math.cos(t) * a + math.sin(t) * b
        G.spike(f'ray{len(G.PIECES)}', np.asarray(center) + d * R, d, ray_len * (1.0 if k % 2 == 0 else 0.6), r * 1.6, ray_mat or mat, bind)
Kit.halo = _halo

def _horns(self, base_l, dir_l, L, r, mat, bend=0.35, bind=None):
    bind = bind or self.BH
    for sx in (1, -1):
        b = np.array(base_l, float) * [sx, 1, 1] + [self.lm['head']['c'][0] * (1 - sx) * 0, 0, 0]
        d = np.array(dir_l, float) * [sx, 1, 1]
        G.spike(f'horn{sx}{len(G.PIECES)}', b, d, L, r, mat, bind, bend=bend)
Kit.horns = _horns

def _beads(self, pts, mats, bind, r=0.06):
    for i, p in enumerate(pts):
        G.prim('sphere', f'bead{len(G.PIECES)}', p, mats[i % len(mats)], bind, scale=(r, r, r), seg=10, rings=6)
Kit.beads = _beads

def _hanging(self, at, mat, bind, L=0.5, r=0.025, end=None, end_mat=None, end_r=0.07):
    at = np.asarray(at, float); e = at + V(0, -L, 0)
    G.polyline_obj(f'hang{len(G.PIECES)}', [at, e], r, mat, bind)
    if end == 'feather':
        G.feather_obj(f'hf{len(G.PIECES)}', e, (0, -1, 0.15), (1, 0, 0), 0.45, 0.12, end_mat, bind, curl=0.15)
    elif end == 'bead':
        G.prim('sphere', f'hb{len(G.PIECES)}', e, end_mat, bind, scale=(end_r, end_r, end_r))
    elif end == 'lantern':
        self.lantern(e + V(0, -0.15, 0), 'lframe' if 'lframe' in self.cells or True else mat, end_mat, bind, s=0.14)
    elif end == 'bell':
        G.prim('sphere', f'hbell{len(G.PIECES)}', e, end_mat, bind, scale=(end_r, end_r * 1.1, end_r))
    elif end == 'tooth':
        G.spike(f'ht{len(G.PIECES)}', e + V(0, 0.02, 0), (0, -1, 0), 0.2, 0.035, end_mat, bind)
    return e
Kit.hanging = _hanging
