"""Cat (pet_cat; owner 2026-12-11): a grey mackerel tabby with a white bib, belly, muzzle and socks, big green eyes with
slit pupils, tall pink-lined ears, whiskers, and a long striped tail held up in an S.
Cosmetics look: base #4A4A52, accent #E8E4DA, detail #2A2A30."""

import numpy as np

import creature as cr
import petkit as pk
import sdf
import texel as tx
from quad import Quad, V, seg_dist, side

PART_WHISKER = cr.PART_EXTRA


class Cat(Quad):
    ID = 'pet_cat'
    BOX = ((-0.5, -0.98, -0.02), (0.5, 0.95, 1.36))
    VOXEL = 0.0075
    SCALE = 0.95
    H = V((0.0, 0.6, 0.93))
    EYE_R = 0.04
    EYE_AT = (0.078, 0.14, 0.03)
    GAZE = (0.24, 1.0, 0.02)
    EYE_SINK = 0.022
    SOCKET = (0.046, 0.033, 0.028)
    SOCKET_TURN = (24, 12)
    NOSE = (0.0, 0.222, -0.028)
    NOSE_R = 0.02
    EAR_BASE = (0.098, -0.035, 0.098)
    EAR_TIP = (0.17, -0.045, 0.31)
    EAR_R = (0.086, 0.012)
    EAR_N = (0.38, 1.0, 0.12)
    EAR_FLAT = 0.36
    SPINE = [(0, -0.3, 0.6), (0, -0.1, 0.625), (0, 0.1, 0.625), (0, 0.26, 0.6), (0, 0.38, 0.64), (0, 0.48, 0.76),
             (0, 0.54, 0.85)]
    TAIL = [(0, -0.46, 0.64), (0, -0.63, 0.62), (0, -0.76, 0.72), (0, -0.8, 0.9), (0, -0.78, 1.06),
            (0, -0.7, 1.16)]
    TAIL_R = [0.05, 0.047, 0.045, 0.043, 0.04, 0.026]
    TAIL_TUFTS = False
    LEG_TUFTS = False
    LEGS = {
        'scap': (0.1, 0.26, 0.7), 'shoulder': (0.13, 0.32, 0.48), 'elbow': (0.135, 0.26, 0.31),
        'wrist': (0.13, 0.3, 0.1), 'fball': (0.13, 0.34, 0.035), 'ftoe': (0.13, 0.41, 0.025),
        'hip': (0.12, -0.32, 0.56), 'knee': (0.14, -0.18, 0.36), 'hock': (0.135, -0.38, 0.17),
        'hball': (0.133, -0.34, 0.035), 'htoe': (0.133, -0.27, 0.025),
    }
    LEG_R = {'arm': (0.074, 0.055), 'fore': (0.05, 0.036), 'wrist': (0.036, 0.04), 'paw': (0.05, 0.06, 0.036),
             'thigh': (0.09, 0.06), 'shin': (0.05, 0.034), 'hock': (0.034, 0.038), 'foot': (0.048, 0.062, 0.035),
             'toe': 0.02}
    FUR_ACROSS = (34.0, 100.0)
    FUR_ALONG = (4.0, 9.0)
    FUR_DEPTH = 0.003
    IRIS = ('#D6E86A', '#5E9A2E', '#1C2A10')
    IRIS_DEG = 62
    PUPIL = (0.12, 0.34)
    SCLERA = '#E6E2C8'
    GREY = '#7A7A84'
    STRIPE = '#33333B'
    WHITE = '#F1EEE6'

    def head(self, F):
        E, RC, S = sdf.ellipsoid, sdf.round_cone, sdf.sphere
        H = self.H
        F.add(E(H, (0.175, 0.165, 0.152), tag='Head'), k=0.05)
        side(lambda s: F.add(E(H + V((s * 0.09, 0.02, -0.055)), (0.1, 0.1, 0.08), tag='Head'), k=0.05))
        # cheek ruffs: a soft point of fur under each ear
        side(lambda s: F.add(sdf.flat(RC(H + V((s * 0.13, -0.01, -0.06)), H + V((s * 0.21, -0.05, -0.1)), 0.05, 0.012,
                                         tag='Head'), H + V((s * 0.13, 0, -0.06)), V((0, 0.3, 1.0)), 0.6), k=0.04))
        # short muzzle: whisker pads, a small nose, a little chin
        side(lambda s: F.add(E(H + V((s * 0.038, 0.18, -0.062)), (0.047, 0.042, 0.039), tag='Head'), k=0.035))
        F.add(RC(H + V((0, 0.1, -0.02)), H + V((0, 0.205, -0.03)), 0.065, 0.034, tag='Head'), k=0.045)
        F.add(E(H + self.v(self.NOSE), (0.022, 0.016, 0.015), tag='Head'), k=0.015)
        F.add(RC(H + V((0, 0.06, -0.1)), H + V((0, 0.165, -0.1)), 0.042, 0.027, tag='Jaw'), k=0.03)
        side(lambda s: F.add(E(H + V((s * 0.07, 0.1, 0.07)), (0.055, 0.045, 0.025), sdf.euler(rz=-s * 20),
                               tag='Head'), k=0.035))

    def mouth(self, s):
        return self.H + V((s * 0.04, 0.17, -0.1)), self.H + V((s * 0.004, 0.205, -0.088))

    def torso(self, F):
        E, RC = sdf.ellipsoid, sdf.round_cone
        F.add(E((0, 0.22, 0.6), (0.165, 0.21, 0.195), sdf.euler(rx=-6), tag='Chest'), k=0.06)
        F.add(E((0, 0.34, 0.62), (0.13, 0.12, 0.17), sdf.euler(rx=-20), tag='Chest'), k=0.06)
        F.add(RC((0, 0.12, 0.61), (0, -0.16, 0.62), 0.172, 0.16, tag='Spine2'), k=0.08)
        F.add(RC((0, -0.02, 0.62), (0, -0.2, 0.62), 0.16, 0.165, tag='Spine1'), k=0.08)
        F.add(E((0, -0.15, 0.5), (0.12, 0.18, 0.09), tag='Spine1'), k=0.07)
        F.add(E((0, -0.3, 0.6), (0.165, 0.195, 0.18), sdf.euler(rx=8), tag='Hips'), k=0.07)
        F.add(RC((0, 0.33, 0.66), (0, 0.48, 0.8), 0.14, 0.125, tag='Neck1'), k=0.07)
        F.add(RC((0, 0.48, 0.8), (0, 0.55, 0.87), 0.125, 0.12, tag='Neck2'), k=0.06)

    def extras(self):
        out = super().extras()
        H = self.H
        for s in (-1, 1):
            for k, (dz, drop) in enumerate(((0.012, -0.0), (-0.004, -0.025), (-0.02, -0.05))):
                base = H + V((s * 0.052, 0.19, -0.058 + dz))
                mid = base + V((s * 0.09, -0.005, -0.005 + drop * 0.3))
                tip = base + V((s * 0.19, -0.03, -0.02 + drop))
                out.append((pk.tube('whisker', [base, mid, tip], [0.0045, 0.0032, 0.0], sides=5), PART_WHISKER,
                            'Head', {}))
        return out

    def paint(self, ctx):
        P, N = ctx.P, ctx.N
        H = self.H
        n1 = tx.fbm(P, 3.0, 3)
        n2 = tx.fbm(P, 16.0, 2, seed=9)
        grey, stripe, white = tx.hexc(self.GREY), tx.hexc(self.STRIPE), tx.hexc(self.WHITE)
        col = np.tile(grey, (ctx.n, 1)) * (1 + 0.06 * n1)[:, None]
        col = tx.mix(col, grey * 0.8, tx.smooth(0.5, 0.95, N[:, 2]) * 0.5)
        # mackerel stripes: down the flanks from the spine, rings round the legs and the tail
        torso = ctx.w('Hips', 'Spine1', 'Spine2', 'Chest', 'Neck1', 'Neck2', 'ScapL', 'ScapR', 'ThighL', 'ThighR')
        warp = P[:, 1] * 30 + n2 * 0.9 + np.abs(P[:, 0]) * 2 - (P[:, 2] - 0.6) * 4
        band = tx.smooth(0.55, 0.85, np.sin(warp)) * tx.smooth(0.42, 0.55, P[:, 2])
        spine_line = tx.smooth(0.07, 0.03, np.abs(P[:, 0])) * tx.smooth(0.5, 0.8, N[:, 2])
        st = np.clip(band * torso + spine_line * torso * 0.8, 0, 1)
        legs = ctx.w('ArmL', 'ArmR', 'ForeL', 'ForeR', 'ThighL', 'ThighR', 'ShinL', 'ShinR', 'HockL', 'HockR')
        for nm in ('ArmL', 'ArmR', 'ForeL', 'ForeR', 'ThighL', 'ThighR', 'ShinL', 'ShinR'):
            t, _ = ctx.along(nm)
            ring = tx.smooth(0.4, 0.8, np.sin(t * 9 + n2 * 1.5))
            st = np.maximum(st, ring * ctx.w(nm) * 0.9)
        tail = ctx.group('Tail')
        ts, _ = ctx.polyline(self.tail())
        st = np.maximum(st, tx.smooth(0.3, 0.7, np.sin(ts * 34 + n2)) * tail)
        st = np.maximum(st, tx.smooth(0.9, 0.95, ts) * tail)
        # the head: an M on the forehead, a line back from each eye
        rel = P - H
        hd = self.head_mask(ctx)
        fore = tx.smooth(0.08, 0.02, np.abs(rel[:, 0]) - 0.02 * np.abs(np.sin(rel[:, 0] * 60))) \
            * tx.smooth(0.0, 0.06, rel[:, 2]) * tx.smooth(0.15, 0.05, rel[:, 1]) * hd
        m = tx.smooth(0.3, 0.8, np.sin(rel[:, 0] * 70 + 1.57)) * fore
        st = np.maximum(st, m)
        for s in (-1, 1):
            a = self.eye_centre(s) + V((s * 0.04, -0.02, 0.0))
            b = a + V((s * 0.08, -0.09, -0.03))
            _, dist = seg_dist(P, a, b)
            st = np.maximum(st, tx.smooth(0.014, 0.006, dist) * hd)
        col = tx.mix(col, stripe, np.clip(st, 0, 1) * 0.85)
        # white: bib, belly, muzzle and chin, socks
        y = P[:, 1]
        line = np.interp(y, [-0.5, -0.2, 0.1, 0.3, 0.45], [0.43, 0.44, 0.47, 0.58, 0.8])
        belly = tx.smooth(0.03, -0.03, P[:, 2] - line + 0.03 * n2) * torso * tx.smooth(0.2, -0.3, N[:, 2]) \
            * tx.smooth(-0.2, -0.08, y)
        throat = tx.smooth(0.25, 0.6, N[:, 1]) * tx.smooth(0.25, 0.4, y) * tx.smooth(0.88, 0.8, P[:, 2] + 0.03 * n2)
        muzzle = tx.smooth(0.1, 0.14, rel[:, 1] + 0.01 * n2) * tx.smooth(-0.01, -0.04, rel[:, 2]) * hd
        pads = sum(tx.smooth(0.052, 0.037, np.linalg.norm(P - (H + V((s * 0.038, 0.18, -0.062))), axis=1))
                   for s in (-1, 1)) * hd
        chin = tx.smooth(-0.08, -0.11, rel[:, 2]) * tx.smooth(0.0, 0.06, rel[:, 1]) * hd
        socks = ctx.w('WristL', 'WristR', 'PawL', 'PawR', 'FootL', 'FootR')
        for t in ('L', 'R'):
            tf, _ = ctx.along('Fore' + t)
            socks = socks + ctx.w('Fore' + t) * tx.smooth(0.65, 0.85, tf + 0.08 * n2)
            th, _ = ctx.along('Hock' + t)
            socks = socks + ctx.w('Hock' + t) * tx.smooth(0.2, 0.5, th + 0.08 * n2)
        whiteness = np.clip(belly + throat * torso + muzzle + pads + chin + socks, 0, 1)
        col = tx.mix(col, white, whiteness)
        # ears: grey backs with dark rims, pink insides with white tufts
        for s in (-1, 1):
            we, ts_, front, core = self.ear_regions(ctx, s, n2)
            rim = tx.smooth(0.35, 0.1, np.abs(front)) * tx.smooth(0.3, 0.6, ts_)
            col = tx.mix(col, stripe, we * np.clip(rim + tx.smooth(0.85, 0.95, ts_), 0, 1) * 0.8)
            inner = tx.smooth(0.25, 0.55, front) * tx.smooth(0.88, 0.7, ts_) * core * we
            col = tx.mix(col, tx.mix(tx.hexc('#E3A9A9'), white, tx.smooth(0.3, 0.6, n2 * 0.5 + 0.5)), inner)
        col = self.face_lines(ctx, col, hd, line='#2A2A30', nose='#D98A8E', rims=0.9, mouth_w=0.006)
        col = self.finish(ctx, col, lid_rim='#202026', ao=0.34, strands=0.06)
        wm = ctx.part == PART_WHISKER
        if wm.any():
            col[wm] = tx.hexc('#F6F4EE')
        return np.clip(col, 0, 1)


SPEC = Cat()
