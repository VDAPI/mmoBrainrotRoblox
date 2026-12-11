"""Hound (pet_hound, the starter-pack dog; owner 2026-12-11): a tricolour scent hound with long floppy ears, a broad
muzzle opened in a happy pant with the tongue out, kind brown eyes, a whip tail carried high and a leather collar
with a brass ring and tag. Cosmetics look: base #8A7A6A, accent #E8E0CC, detail #3A2E24."""

import numpy as np

import creature as cr
import petkit as pk
import sdf
import texel as tx
from quad import Quad, V, seg_dist, side

PART_LEATHER = cr.PART_EXTRA
PART_BRASS = cr.PART_EXTRA + 1
PART_TOOTH = cr.PART_EXTRA + 2


class Hound(Quad):
    ID = 'pet_hound'
    BOX = ((-0.62, -1.08, -0.02), (0.62, 1.32, 1.62))
    SCALE = 0.9
    H = V((0.0, 0.77, 1.17))
    EYE_R = 0.044
    EYE_AT = (0.1, 0.152, 0.045)
    GAZE = (0.26, 1.0, 0.0)
    EYE_SINK = 0.018
    SOCKET = (0.048, 0.036, 0.033)
    SOCKET_TURN = (22, 4)
    NOSE = (0.0, 0.395, -0.04)
    NOSE_R = 0.045
    SPINE = [(0, -0.38, 0.74), (0, -0.14, 0.75), (0, 0.1, 0.755), (0, 0.3, 0.76), (0, 0.46, 0.8), (0, 0.58, 0.95),
             (0, 0.67, 1.07)]
    TAIL = [(0, -0.57, 0.84), (0, -0.69, 0.97), (0, -0.77, 1.1), (0, -0.82, 1.23), (0, -0.84, 1.35),
            (0, -0.83, 1.45)]
    TAIL_R = [0.062, 0.056, 0.05, 0.045, 0.04, 0.022]
    TAIL_TUFTS = False
    LEG_TUFTS = False
    IRIS_DEG = 56
    LEGS = {
        'scap': (0.13, 0.36, 0.95), 'shoulder': (0.17, 0.44, 0.66), 'elbow': (0.175, 0.37, 0.44),
        'wrist': (0.17, 0.41, 0.15), 'fball': (0.17, 0.46, 0.05), 'ftoe': (0.17, 0.56, 0.035),
        'hip': (0.16, -0.4, 0.72), 'knee': (0.185, -0.25, 0.46), 'hock': (0.178, -0.5, 0.22),
        'hball': (0.175, -0.45, 0.05), 'htoe': (0.175, -0.36, 0.035),
    }
    LEG_R = {'arm': (0.1, 0.075), 'fore': (0.068, 0.05), 'wrist': (0.05, 0.054), 'paw': (0.072, 0.09, 0.05),
             'thigh': (0.115, 0.078), 'shin': (0.07, 0.048), 'hock': (0.048, 0.052), 'foot': (0.07, 0.088, 0.05),
             'toe': 0.03}
    DETAIL = {'Head': 1.7, 'Jaw': 1.7, 'EarL': 1.2, 'EarR': 1.2, 'Neck2': 1.1}
    FUR_ACROSS = (30.0, 90.0)
    FUR_ALONG = (3.5, 8.0)
    FUR_DEPTH = 0.0035
    IRIS = ('#A0622A', '#4A2A12', '#1A0F08')
    PUPIL = (0.34, 0.34)
    SCLERA = '#E8DCC8'
    TAN = '#B07842'
    SADDLE = '#33281F'
    CREAM = '#EFE7D3'

    def ear_points(self, s):
        return self.H + V((s * 0.165, -0.07, 0.09)), self.H + V((s * 0.225, 0.0, -0.27))

    def ear_normal(self, s):
        return V((s * 1.0, 0.0, 0.0))

    def ear(self, F, s):
        H = self.H
        name = 'Ear' + ('L' if s < 0 else 'R')
        pts = [H + V((s * 0.165, -0.07, 0.09)), H + V((s * 0.215, -0.04, -0.06)), H + V((s * 0.225, -0.0, -0.2)),
               H + V((s * 0.215, 0.01, -0.29))]
        rad = [0.075, 0.105, 0.1, 0.06]
        for a, b, ra, rb in zip(pts[:-1], pts[1:], rad[:-1], rad[1:]):
            cone = sdf.round_cone(a, b, ra, rb, tag=name)
            F.add(sdf.flat(cone, (a + b) / 2, V((1.0, 0.15 * s, 0.0)), 0.24), k=0.03)

    def head(self, F):
        E, RC, S = sdf.ellipsoid, sdf.round_cone, sdf.sphere
        H = self.H
        F.add(E(H, (0.19, 0.2, 0.175), tag='Head'), k=0.06)
        F.add(E(H + V((0, -0.06, 0.04)), (0.16, 0.15, 0.15), tag='Head'), k=0.06)
        side(lambda s: F.add(E(H + V((s * 0.11, 0.03, -0.07)), (0.1, 0.12, 0.09), tag='Head'), k=0.06))
        # broad blunt muzzle with a clear stop, flews hanging at the sides, a big nose
        nose = H + self.v(self.NOSE)
        F.add(RC(H + V((0, 0.13, -0.04)), nose + V((0, -0.035, -0.035)), 0.118, 0.08, tag='Head'), k=0.06)
        side(lambda s: F.add(E(H + V((s * 0.065, 0.27, -0.115)), (0.062, 0.09, 0.055), tag='Head'), k=0.04))
        F.add(E(nose, (self.NOSE_R, self.NOSE_R * 0.8, self.NOSE_R * 0.72), tag='Head'), k=0.02)
        # brows
        side(lambda s: F.add(E(H + V((s * 0.09, 0.125, 0.1)), (0.06, 0.05, 0.03), sdf.euler(ry=s * 10),
                               tag='Head'), k=0.04))
        # lower jaw, dropped open for a pant
        F.add(RC(H + V((0, 0.04, -0.15)), H + V((0, 0.29, -0.215)), 0.078, 0.048, tag='Jaw'), k=0.045)
        # the mouth: a wedge between the flews and the jaw, then the tongue lying in it and hanging out
        a, b = self.cavity()
        F.cut(RC(a, b, 0.05, 0.036), k=0.012)
        t0, t1 = self.tongue()
        F.add(sdf.flat(RC(t0, t1, 0.05, 0.04, tag='Jaw'), (t0 + t1) / 2, V((0, 0.35, 1.0)), 0.42), k=0.012)
        for s in (-1, 1):
            F.cut(S(nose + V((s * 0.02, 0.04, 0.006)), 0.012), k=0.006)

    def cavity(self):
        return self.H + V((0, 0.1, -0.165)), self.H + V((0, 0.34, -0.17))

    def tongue(self):
        return self.H + V((0, 0.1, -0.19)), self.H + V((0.012, 0.36, -0.245))

    def mouth(self, s):
        return self.H + V((s * 0.075, 0.12, -0.15)), self.H + V((s * 0.045, 0.33, -0.16))

    def torso(self, F):
        E, RC = sdf.ellipsoid, sdf.round_cone
        F.add(E((0, 0.29, 0.74), (0.235, 0.28, 0.27), sdf.euler(rx=-8), tag='Chest'), k=0.06)
        F.add(E((0, 0.45, 0.78), (0.18, 0.16, 0.22), sdf.euler(rx=-20), tag='Chest'), k=0.07)
        F.add(RC((0, 0.16, 0.75), (0, -0.2, 0.77), 0.245, 0.2, tag='Spine2'), k=0.09)
        F.add(RC((0, -0.02, 0.76), (0, -0.25, 0.77), 0.21, 0.205, tag='Spine1'), k=0.09)
        F.add(E((0, -0.38, 0.77), (0.215, 0.235, 0.225), sdf.euler(rx=10), tag='Hips'), k=0.08)
        F.add(RC((0, 0.42, 0.86), (0, 0.62, 1.04), 0.19, 0.165, tag='Neck1'), k=0.08)
        F.add(RC((0, 0.62, 1.04), (0, 0.7, 1.12), 0.165, 0.155, tag='Neck2'), k=0.07)
        F.add(E((0, 0.55, 0.8), (0.155, 0.12, 0.19), sdf.euler(rx=-25), tag='Neck1'), k=0.07)

    def extras(self):
        out = super().extras()
        # leather collar round the neck, a brass ring in front and a round tag hanging from it
        c = V((0, 0.555, 0.94))
        axis = V((0, 0.58, 0.81))
        axis /= np.linalg.norm(axis)
        u = V((1.0, 0, 0))
        w = np.cross(axis, u)
        ang = np.linspace(0, 2 * np.pi, 41)
        radial = [np.cos(a) * u + np.sin(a) * w for a in ang]
        pts = [c + 0.188 * r for r in radial]
        out.append((pk.ribbon('collar', pts, [0.062] * len(pts), 0.026, radial), PART_LEATHER, 'Neck1', {}))
        front = c + 0.2 * w
        ring = [front + 0.033 * (np.cos(a) * u + np.sin(a) * axis) for a in np.linspace(0, 2 * np.pi, 17)]
        out.append((pk.tube('ring', ring, [0.008] * len(ring), sides=6, cap=False), PART_BRASS, 'Neck1', {}))
        tag = pk.uv_sphere('tag', front - axis * 0.06 + w * 0.006, 0.036, 16, 8, scale=(1.0, 1.0, 1.0),
                           rot=np.stack([u, w * 0.22 / 1.0, axis], axis=1) @ np.diag((1, 1, 1)))
        out.append((tag, PART_BRASS, 'Neck1', {}))
        # canines
        H = self.H
        for s in (-1, 1):
            top = pk.tube('fang', [H + V((s * 0.048, 0.31, -0.145)), H + V((s * 0.047, 0.315, -0.19))],
                          [0.011, 0.0], sides=6)
            out.append((top, PART_TOOTH, 'Head', {}))
        return out

    def paint(self, ctx):
        P, N = ctx.P, ctx.N
        H = self.H
        n1 = tx.fbm(P, 3.0, 3)
        n2 = tx.fbm(P, 16.0, 2, seed=5)
        tan, saddle, cream = tx.hexc(self.TAN), tx.hexc(self.SADDLE), tx.hexc(self.CREAM)
        col = np.tile(tan, (ctx.n, 1)) * (1 + 0.06 * n1)[:, None]
        # the black saddle over the back, down the flanks, out to the tail's base
        torso = ctx.w('Hips', 'Spine1', 'Spine2', 'Chest', 'Tail1', 'Tail2', 'Tail3', 'ThighL', 'ThighR', 'ScapL',
                      'ScapR', 'Neck1')
        y = P[:, 1]
        top = np.interp(y, [-0.9, -0.5, -0.2, 0.2, 0.45, 0.6], [0.9, 0.62, 0.64, 0.66, 0.8, 1.2])
        sad = tx.smooth(-0.03, 0.03, P[:, 2] - top + 0.04 * n2) * torso * tx.smooth(0.55, 0.42, y)
        col = tx.mix(col, saddle, np.clip(sad, 0, 1))
        # cream: chest, belly, legs, muzzle, a blaze up the forehead, the tail's tip
        line = np.interp(y, [-0.6, -0.2, 0.2, 0.45, 0.7], [0.58, 0.55, 0.56, 0.72, 1.05])
        belly = tx.smooth(0.03, -0.03, P[:, 2] - line + 0.03 * n2) * torso
        throat = tx.smooth(0.2, 0.55, N[:, 1]) * tx.smooth(0.32, 0.5, y) * tx.smooth(1.12, 1.0, P[:, 2] + 0.03 * n2)
        legs = ctx.w('ForeL', 'ForeR', 'WristL', 'WristR', 'PawL', 'PawR', 'ShinL', 'ShinR', 'HockL', 'HockR',
                     'FootL', 'FootR')
        for t in ('L', 'R'):
            ta, _ = ctx.along('Arm' + t)
            legs = legs + ctx.w('Arm' + t) * tx.smooth(0.55, 0.85, ta + 0.1 * n2)
            tt, _ = ctx.along('Thigh' + t)
            legs = legs + ctx.w('Thigh' + t) * tx.smooth(0.7, 0.95, tt + 0.1 * n2)
        rel = P - H
        hd = self.head_mask(ctx)
        muzzle = tx.smooth(0.12, 0.18, rel[:, 1] + 0.015 * n2) * hd
        blaze_w = np.interp(rel[:, 2], [-0.05, 0.05, 0.12, 0.2], [0.07, 0.035, 0.03, 0.06])
        blaze = tx.smooth(blaze_w, blaze_w * 0.6, np.abs(rel[:, 0])) * tx.smooth(-0.05, 0.05, rel[:, 1]) \
            * tx.smooth(0.1, 0.0, N[:, 0] ** 2) * hd
        chin = tx.smooth(-0.1, -0.14, rel[:, 2]) * tx.smooth(-0.05, 0.05, rel[:, 1]) * hd
        tail = ctx.group('Tail')
        ts, _ = ctx.polyline(self.tail())
        tip = tx.smooth(0.68, 0.74, ts + 0.04 * n2) * tail
        white = np.clip(belly + throat * torso + legs + muzzle + blaze + chin + tip, 0, 1)
        col = tx.mix(col, cream, white)
        # ears: deep tan with darker edges
        for s, t in ((-1, 'L'), (1, 'R')):
            we = ctx.w('Ear' + t)
            te, _ = ctx.along('Ear' + t)
            col = tx.mix(col, tx.hexc('#8C5A2E') * (1 - 0.25 * tx.smooth(0.5, 1.0, te))[:, None], we)
        col = self.face_lines(ctx, col, hd, line='#2A1C14', nose='#1A1614', rims=0.6)
        # freckles on the muzzle
        fr = (tx.vnoise(P * 110) > 0.7) & (muzzle > 0.5) & (rel[:, 2] > -0.12) & (rel[:, 1] > 0.2) \
            & (np.abs(rel[:, 0]) > 0.04)
        col[fr] = col[fr] * 0.82
        # inside the mouth, the tongue
        a, b = self.cavity()
        _, dc = seg_dist(P, a, b)
        mouth = tx.smooth(0.07, 0.05, dc) * hd
        col = tx.mix(col, tx.hexc('#5A1E22'), mouth)
        t0, t1 = self.tongue()
        tt, dtg = seg_dist(P, t0, t1)
        tongue = tx.smooth(0.058, 0.048, dtg) * hd
        tcol = tx.mix(tx.hexc('#E9798A'), tx.hexc('#C85068'), tx.smooth(0.3, 1.0, np.abs(ctx.P[:, 0] - 0.012) / 0.05))
        col = tx.mix(col, tcol, tongue)
        col = self.finish(ctx, col, lid_rim='#2A1C14', ao=0.36, strands=0.06)
        # collar, brass, teeth
        lm = ctx.part == PART_LEATHER
        if lm.any():
            q = P[lm]
            leather = tx.hexc('#7A341C') * (0.85 + 0.15 * tx.fbm(q, 40.0, 2) * 0.5 + 0.1)[:, None]
            edge = np.abs(ctx.f.get('edge', np.zeros(ctx.n))[lm])
            col[lm] = np.clip(leather * (0.7 + 0.3 * ctx.ao[lm])[:, None], 0, 1)
        bm = ctx.part == PART_BRASS
        if bm.any():
            shine = np.clip(ctx.N[bm][:, 2] * 0.5 + 0.5, 0, 1)
            col[bm] = tx.mix(tx.hexc('#9A6E24'), tx.hexc('#F2D27A'), shine)
        tm = ctx.part == PART_TOOTH
        if tm.any():
            col[tm] = tx.hexc('#F4F0E6')
        return np.clip(col, 0, 1)

    def head_mask(self, ctx):
        return np.clip(ctx.w('Head', 'Jaw', 'LidL', 'LidR') + (ctx.part == cr.PART_LID), 0, 1)


SPEC = Hound()
