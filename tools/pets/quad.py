"""A four-legged pet (fox, snow fox, hound, cat; owner 2026-12-11): skeleton, soft shapes, eyes with lids, fur relief
and the shared paint helpers. A species subclasses Quad, moves the joints / changes the shapes and paints its coat.
The bone names are the ones Data/QuadRigs maps for the pets (Logic/QuadMotion drives them in the game)."""

import numpy as np

import creature as cr
import sdf
import texel as tx

V = np.array


def side(fn):
    for s in (-1, 1):
        fn(s)


def seg_dist(P, a, b):
    """(t, distance) of points P to the segment a-b."""
    d = b - a
    t = np.clip((P - a) @ d / (d @ d), 0, 1)
    return t, np.linalg.norm(P - (a + np.outer(t, d)), axis=1)


class Quad:
    ID = 'pet_quad'
    BOX = ((-0.6, -1.95, -0.02), (0.6, 1.28, 1.62))
    VOXEL = 0.0085
    TRIS = 16000
    SMOOTH = 10
    SCALE = 0.86
    BODY_BONE = 'Hips'
    DETAIL = {'Head': 1.8, 'Jaw': 1.8, 'EarL': 1.3, 'EarR': 1.3, 'Neck2': 1.2}
    EYE_DETAIL = 3.2
    AO_STEP = 0.028
    ROUGH = 0.85
    SHARP = {'Jaw': 2}

    # head
    H = V((0.0, 0.73, 1.1))
    EYE_R = 0.043
    EYE_AT = (0.097, 0.138, 0.022)  # from H (x mirrored)
    GAZE = (0.36, 1.0, 0.04)
    EYE_SINK = 0.02
    SOCKET = (0.05, 0.034, 0.027)
    SOCKET_TURN = (30, 14)  # yaw out, slant up
    NOSE = (0.0, 0.372, -0.066)
    NOSE_R = 0.034
    # ears: base, tip (from H, x mirrored), base radius, tip radius, normal, thickness factor
    EAR_BASE = (0.112, -0.05, 0.118)
    EAR_TIP = (0.205, -0.085, 0.45)
    EAR_R = (0.112, 0.014)
    EAR_N = (0.42, 1.0, 0.1)
    EAR_FLAT = 0.34
    # spine
    SPINE = [(0, -0.36, 0.68), (0, -0.12, 0.68), (0, 0.1, 0.685), (0, 0.3, 0.69), (0, 0.46, 0.74), (0, 0.57, 0.88),
             (0, 0.65, 0.99)]
    TAIL = [(0, -0.55, 0.74), (0, -0.76, 0.66), (0, -1.01, 0.57), (0, -1.28, 0.53), (0, -1.54, 0.55),
            (0, -1.79, 0.62)]
    TAIL_R = [0.075, 0.135, 0.185, 0.195, 0.155, 0.04]
    TAIL_TUFTS = True
    LEG_TUFTS = True  # fur tufts behind the elbows and the hocks (long-haired pets)
    LEGS = {
        'scap': (0.12, 0.33, 0.86), 'shoulder': (0.16, 0.41, 0.6), 'elbow': (0.165, 0.33, 0.39),
        'wrist': (0.16, 0.38, 0.13), 'fball': (0.16, 0.43, 0.045), 'ftoe': (0.16, 0.52, 0.03),
        'hip': (0.15, -0.38, 0.66), 'knee': (0.175, -0.23, 0.42), 'hock': (0.168, -0.47, 0.2),
        'hball': (0.165, -0.42, 0.045), 'htoe': (0.165, -0.33, 0.03),
    }
    # leg radii: upper arm, forearm top, wrist, paw; thigh, shin top, hock, foot
    LEG_R = {'arm': (0.088, 0.066), 'fore': (0.06, 0.042), 'wrist': (0.042, 0.046), 'paw': (0.06, 0.078, 0.043),
             'thigh': (0.1, 0.068), 'shin': (0.062, 0.04), 'hock': (0.04, 0.045), 'foot': (0.058, 0.076, 0.042),
             'toe': 0.025}

    # ------------------------------------------------------------------------------------------------ geometry

    def v(self, p, s=1):
        return V((p[0] * s, p[1], p[2]))

    def eye_centre(self, s):
        return self.H + self.v(self.EYE_AT, s)

    def gaze(self, s):
        g = V((self.GAZE[0] * s, self.GAZE[1], self.GAZE[2]))
        return g / np.linalg.norm(g)

    def eyeball(self, s):
        return self.eye_centre(s) - self.gaze(s) * self.EYE_SINK

    def ear_points(self, s):
        return self.H + self.v(self.EAR_BASE, s), self.H + self.v(self.EAR_TIP, s)

    def ear_normal(self, s):
        n = V((self.EAR_N[0] * s, self.EAR_N[1], self.EAR_N[2]))
        return n / np.linalg.norm(n)

    def leg(self, s):
        return {k: self.v(p, s) for k, p in self.LEGS.items()}

    def tail(self):
        return [V(p) for p in self.TAIL]

    def head_point(self):
        return self.H + V((0, 0.1, 0))

    def skeleton(self):
        B = cr.Bone
        sp = [V(p) for p in self.SPINE]
        H = self.H
        out = [
            B('PetRoot', None, (0, 0, 0), (0, 0.25, 0)),
            B('Hips', 'PetRoot', sp[0], sp[1]),
            B('Spine1', 'Hips', sp[1], sp[2]),
            B('Spine2', 'Spine1', sp[2], sp[3]),
            B('Chest', 'Spine2', sp[3], sp[4]),
            B('Neck1', 'Chest', sp[4], sp[5]),
            B('Neck2', 'Neck1', sp[5], sp[6]),
            B('Head', 'Neck2', sp[6], H + V((0, 0.36, -0.03))),
            B('Jaw', 'Head', H + V((0, -0.02, -0.11)), H + self.v(self.NOSE) + V((0, -0.04, -0.05))),
        ]
        for s, t in ((-1, 'L'), (1, 'R')):
            base, tip = self.ear_points(s)
            out.append(B('Ear' + t, 'Head', base, tip))
        for s, t in ((-1, 'L'), (1, 'R')):
            c = self.eyeball(s)
            sd = np.cross(self.gaze(s), (0, 0, 1))
            out.append(B('Lid' + t, 'Head', c, c + sd / np.linalg.norm(sd) * 0.05))
        for s, t in ((-1, 'L'), (1, 'R')):
            j = self.leg(s)
            out += [
                B('Scap' + t, 'Chest', j['scap'], j['shoulder']),
                B('Arm' + t, 'Scap' + t, j['shoulder'], j['elbow']),
                B('Fore' + t, 'Arm' + t, j['elbow'], j['wrist']),
                B('Wrist' + t, 'Fore' + t, j['wrist'], j['fball']),
                B('Paw' + t, 'Wrist' + t, j['fball'], j['ftoe']),
            ]
        for s, t in ((-1, 'L'), (1, 'R')):
            j = self.leg(s)
            out += [
                B('Thigh' + t, 'Hips', j['hip'], j['knee']),
                B('Shin' + t, 'Thigh' + t, j['knee'], j['hock']),
                B('Hock' + t, 'Shin' + t, j['hock'], j['hball']),
                B('Foot' + t, 'Hock' + t, j['hball'], j['htoe']),
            ]
        tl = self.tail()
        for i in range(len(tl) - 1):
            out.append(B(f'Tail{i + 1}', 'Hips' if i == 0 else f'Tail{i}', tl[i], tl[i + 1]))
        return out

    # -------------------------------------------------------------------------------------------------- shapes

    def shapes(self, F):
        self.torso(F)
        self.head(F)
        side(lambda s: self.ear(F, s))
        side(lambda s: F.cut(sdf.ellipsoid(self.eye_centre(s) + V((s * 0.004, 0.006, 0.002)), self.SOCKET,
                                           sdf.euler(rz=-s * self.SOCKET_TURN[0]) @ sdf.euler(ry=-s * self.SOCKET_TURN[1])),
                             k=0.014))
        side(lambda s: self.front_leg(F, s))
        side(lambda s: self.hind_leg(F, s))
        self.tail_shape(F)

    def torso(self, F):
        E, RC = sdf.ellipsoid, sdf.round_cone
        F.add(E((0, 0.26, 0.665), (0.215, 0.27, 0.245), sdf.euler(rx=-8), tag='Chest'), k=0.06)
        F.add(E((0, 0.43, 0.71), (0.165, 0.15, 0.2), sdf.euler(rx=-20), tag='Chest'), k=0.07)
        F.add(RC((0, 0.16, 0.675), (0, -0.2, 0.7), 0.225, 0.175, tag='Spine2'), k=0.09)
        F.add(RC((0, -0.02, 0.69), (0, -0.24, 0.7), 0.19, 0.185, tag='Spine1'), k=0.09)
        F.add(E((0, -0.36, 0.7), (0.195, 0.225, 0.205), sdf.euler(rx=12), tag='Hips'), k=0.08)
        F.add(RC((0, 0.42, 0.8), (0, 0.6, 0.98), 0.175, 0.155, tag='Neck1'), k=0.08)
        F.add(RC((0, 0.6, 0.98), (0, 0.68, 1.06), 0.155, 0.15, tag='Neck2'), k=0.07)
        F.add(E((0, 0.53, 0.72), (0.145, 0.12, 0.19), sdf.euler(rx=-25), tag='Neck1'), k=0.07)

    def head(self, F):
        E, RC, S = sdf.ellipsoid, sdf.round_cone, sdf.sphere
        H = self.H
        F.add(E(H, (0.2, 0.19, 0.162), tag='Head'), k=0.06)
        F.add(E(H + V((0, -0.05, 0.03)), (0.17, 0.15, 0.15), tag='Head'), k=0.06)
        side(lambda s: F.add(E(H + V((s * 0.115, 0.0, -0.075)), (0.105, 0.12, 0.085), sdf.euler(rz=s * 15),
                               tag='Head'), k=0.06))

        def flare(s):
            for dz, ln, seed in ((-0.06, 0.14, 1), (-0.13, 0.12, 2)):
                base = H + V((s * 0.15, -0.03, dz))
                tip = base + V((s * 0.11, -0.1, -0.05 - 0.02 * seed)) * (ln / 0.15)
                cone = RC(base, tip, 0.06, 0.012, tag='Head')
                F.add(sdf.flat(cone, base, V((0, 0.35, 1.0)), 0.6), k=0.045)

        side(flare)
        nose = H + self.v(self.NOSE)
        F.add(RC(H + V((0, 0.1, -0.035)), nose + V((0, -0.017, -0.009)), 0.098, 0.042, tag='Head'), k=0.075)
        F.add(S(nose, self.NOSE_R, tag='Head'), k=0.025)
        F.add(RC(H + V((0, 0.06, -0.105)), nose + V((0, -0.057, -0.044)), 0.07, 0.03, tag='Jaw'), k=0.045)
        side(lambda s: F.add(E(H + V((s * 0.088, 0.115, 0.075)), (0.06, 0.05, 0.03), sdf.euler(rz=-s * 25),
                               tag='Head'), k=0.04))
        for s in (-1, 1):
            a, b = self.mouth(s)
            F.cut(RC(a, b, 0.009, 0.005), k=0.008)
            F.cut(S(nose + V((s * 0.014, 0.028, 0.004)), 0.009), k=0.006)

    def mouth(self, s):
        nose = self.H + self.v(self.NOSE)
        return self.H + V((s * 0.05, 0.15, -0.098)), nose + V((s * 0.02, -0.037, -0.028))

    def ear(self, F, s):
        base, tip = self.ear_points(s)
        name = 'Ear' + ('L' if s < 0 else 'R')
        n = self.ear_normal(s)
        F.add(sdf.flat(sdf.round_cone(base, tip, self.EAR_R[0], self.EAR_R[1], tag=name), base, n, self.EAR_FLAT),
              k=0.035)
        hollow = sdf.round_cone(base + n * 0.042 + (tip - base) * 0.12, tip + n * 0.014, self.EAR_R[0] * 0.73, 0.006)
        F.cut(sdf.flat(hollow, base + n * 0.042, n, 0.3), k=0.012)

    def front_leg(self, F, s):
        E, RC, S = sdf.ellipsoid, sdf.round_cone, sdf.sphere
        t = 'L' if s < 0 else 'R'
        j = self.leg(s)
        r = self.LEG_R
        k = r['arm'][0] / 0.088
        F.add(E((s * 0.145 * k, j['shoulder'][1] - 0.05, j['shoulder'][2] + 0.07), (0.095 * k, 0.135 * k, 0.2 * k),
                sdf.euler(rx=12), tag='Scap' + t), k=0.07)
        F.add(RC(j['shoulder'] + V((0, 0.01, 0.04)), j['elbow'], r['arm'][0], r['arm'][1], tag='Arm' + t), k=0.05)
        F.add(RC(j['elbow'], j['wrist'], r['fore'][0], r['fore'][1], tag='Fore' + t), k=0.04)
        F.add(RC(j['wrist'], j['fball'] + V((0, 0, 0.01)), r['wrist'][0], r['wrist'][1], tag='Wrist' + t), k=0.03)
        F.add(E(j['fball'] + V((0, 0.03, -0.003)), r['paw'], tag='Paw' + t), k=0.03)
        for dx in (-0.034, -0.012, 0.012, 0.034):
            F.add(S(j['fball'] + V((dx, 0.085 - abs(dx) * 0.75, -0.015)), r['toe'], tag='Paw' + t), k=0.014)
        if self.LEG_TUFTS:
            F.add(RC(j['elbow'] + V((0, -0.03, 0.03)), j['elbow'] + V((0, -0.085, -0.02)), 0.045, 0.012,
                     tag='Arm' + t), k=0.03)

    def hind_leg(self, F, s):
        E, RC, S = sdf.ellipsoid, sdf.round_cone, sdf.sphere
        t = 'L' if s < 0 else 'R'
        j = self.leg(s)
        r = self.LEG_R
        F.add(E((s * 0.145, j['hip'][1] + 0.045, j['hip'][2] - 0.08), (0.105, 0.17, 0.215), sdf.euler(rx=-16),
                tag='Thigh' + t), k=0.07)
        F.add(RC(j['hip'] + V((s * 0.01, 0.02, -0.04)), j['knee'], r['thigh'][0], r['thigh'][1], tag='Thigh' + t),
              k=0.05)
        F.add(RC(j['knee'], j['hock'], r['shin'][0], r['shin'][1], tag='Shin' + t), k=0.04)
        F.add(RC(j['hock'], j['hball'] + V((0, 0, 0.01)), r['hock'][0], r['hock'][1], tag='Hock' + t), k=0.03)
        F.add(E(j['hball'] + V((0, 0.03, -0.003)), r['foot'], tag='Foot' + t), k=0.03)
        for dx in (-0.032, -0.011, 0.011, 0.032):
            F.add(S(j['hball'] + V((dx, 0.082 - abs(dx) * 0.75, -0.016)), r['toe'] * 0.96, tag='Foot' + t), k=0.014)
        if self.LEG_TUFTS:
            F.add(RC(j['hock'] + V((0, -0.01, 0.04)), j['hock'] + V((0, -0.05, -0.01)), 0.035, 0.01,
                     tag='Shin' + t), k=0.025)

    def tail_shape(self, F):
        tl = self.tail()
        tr = self.TAIL_R
        for i in range(len(tl) - 1):
            F.add(sdf.round_cone(tl[i], tl[i + 1], tr[i], tr[i + 1], tag=f'Tail{i + 1}'), k=0.1)
        if not self.TAIL_TUFTS:
            return
        for i in range(1, len(tl) - 2):
            a, b = tl[i], tl[i + 1]
            F.add(sdf.tufts((a + b) / 2, b - a, tr[i + 1] * 0.82, 9, 0.09, 0.05, tag=f'Tail{i + 1}', tilt=78,
                            seed=21 + i, spread=0.06, jitter=0.3), k=0.06)
        tipdir = tl[-1] - tl[-2]
        F.add(sdf.tufts(tl[-2] + tipdir * 0.55, tipdir, 0.05, 6, 0.11, 0.045, tag=f'Tail{len(tl) - 1}', tilt=72,
                        seed=31, jitter=0.25), k=0.045)

    def extras(self):
        out = []
        for s, t in ((-1, 'L'), (1, 'R')):
            out.append(cr.eye('eye' + t, self.eyeball(s), self.EYE_R, self.gaze(s), 'Head'))
            out.append(cr.lid('lid' + t, self.eyeball(s), self.EYE_R * 1.1, self.gaze(s), 'Lid' + t))
        return out

    # --------------------------------------------------------------------------------------------------- paint

    FUR_ACROSS = (24.0, 70.0)
    FUR_ALONG = (2.6, 6.0)
    FUR_DEPTH = 0.0055
    SHORT_FUR = ('ForeL', 'ForeR', 'WristL', 'WristR', 'PawL', 'PawR', 'ShinL', 'ShinR', 'HockL', 'HockR', 'FootL',
                 'FootR', 'Jaw')

    def muzzle(self, ctx):
        rel = ctx.P - self.H
        return tx.smooth(0.1, 0.17, rel[:, 1]) * ctx.w('Head', 'Jaw')

    def fur(self, ctx):
        frames = tx.bone_frames(ctx.bones)
        body = ctx.part == cr.PART_BODY

        def height(p):
            h = np.zeros(ctx.n)
            h[body] = tx.fur_height(p[body], ctx.W[body], frames, across=self.FUR_ACROSS, along=self.FUR_ALONG,
                                    amps=(0.65, 0.35))
            return h

        short = np.clip(ctx.w(*self.SHORT_FUR) + self.muzzle(ctx) * 0.8, 0, 1)
        strength = self.FUR_DEPTH * (1 - 0.6 * short)
        n, h = tx.tangent_normals(height, ctx.P, ctx.N, ctx.T, ctx.B, 0.002, strength)
        n[~body] = (0, 0, 1)
        ctx.furh = h
        return n

    def head_mask(self, ctx):
        return np.clip(ctx.w('Head', 'Jaw', 'LidL', 'LidR') + (ctx.part == cr.PART_LID), 0, 1)

    def finish(self, ctx, col, lid_rim='#22180F', ao=0.38, strands=0.09):
        """Fur strands, ambient occlusion, a soft top light, the lids' dark rims and the eyes."""
        N = ctx.N
        furh = getattr(ctx, 'furh', np.zeros(ctx.n))
        col = col * (1 + strands * furh)[:, None]
        ears = ctx.w('EarL', 'EarR')
        aok = ao * (1 - 0.6 * ears)
        col = col * (1 - aok + aok * ctx.ao)[:, None] * (0.82 + 0.18 * ctx.cav)[:, None]
        col = col * (0.95 + 0.08 * np.clip(N[:, 2], 0, 1))[:, None]
        lidm = ctx.part == cr.PART_LID
        if lidm.any():
            rimv = ctx.f.get('rim', np.zeros(ctx.n))
            col[lidm] = tx.mix(col[lidm], tx.hexc(lid_rim), tx.smooth(0.55, 0.95, rimv[lidm]))
        col = self.eyes(ctx, col)
        return np.clip(col, 0, 1)

    def face_lines(self, ctx, col, hd, line='#2A1E1A', nose='#1E1614', rims=0.85, mouth_w=0.011):
        """Mouth lines, dark eye rims and the nose with a soft shine."""
        P, N = ctx.P, ctx.N
        for s in (-1, 1):
            a, b = self.mouth(s)
            _, dist = seg_dist(P, a, b)
            col = tx.mix(col, tx.hexc(line), tx.smooth(mouth_w, mouth_w * 0.36, dist) * hd)
            d = np.linalg.norm(P - self.eyeball(s), axis=1)
            col = tx.mix(col, tx.hexc(line), tx.smooth(self.EYE_R * 1.42, self.EYE_R * 1.12, d) * hd * rims)
        nd = np.linalg.norm(P - (self.H + self.v(self.NOSE)), axis=1)
        nose_m = tx.smooth(self.NOSE_R * 1.2, self.NOSE_R * 0.97, nd) * hd
        col = tx.mix(col, tx.hexc(nose), nose_m)
        shine = nose_m * tx.smooth(0.5, 0.9, N[:, 2]) * tx.smooth(0.2, 0.6, N[:, 1]) * 0.35
        return tx.mix(col, tx.hexc('#8A8078'), shine)

    IRIS = ('#F0B442', '#8A4E12', '#2A1A0C')  # inner, outer, limbal ring
    IRIS_DEG = 46  # the iris's edge, degrees from the eye's pole
    PUPIL = (0.2, 0.29)  # half sizes across, up
    SCLERA = '#D8CCB2'

    def eyes(self, ctx, col):
        em = ctx.part == cr.PART_EYE
        if not em.any():
            return col
        P = ctx.P[em]
        out = np.zeros((len(P), 3))
        for s in (-1, 1):
            sel = np.sign(P[:, 0]) == s
            c = self.eyeball(s)
            g = self.gaze(s)
            sd = np.cross(g, (0, 0, 1))
            sd /= np.linalg.norm(sd)
            up = np.cross(sd, g)
            v = P[sel] - c
            v /= np.linalg.norm(v, axis=1)[:, None]
            ang = np.degrees(np.arccos(np.clip(v @ g, -1, 1)))
            u = v @ sd
            w = v @ up
            edge = self.IRIS_DEG
            ring = tx.smooth(edge - 16, edge, ang)
            col_i = tx.mix(tx.hexc(self.IRIS[0]), tx.hexc(self.IRIS[1]), ring ** 1.5)
            streak = tx.vnoise(np.stack([np.arctan2(w, u) * 9, ang * 0.1, np.full(len(u), s * 3.0)], axis=1))
            col_i = col_i * (1 + 0.12 * streak)[:, None]
            col_i = tx.mix(col_i, tx.hexc(self.IRIS[2]), tx.smooth(edge - 6, edge + 1, ang))
            col_e = tx.mix(col_i, tx.hexc(self.SCLERA), tx.smooth(edge + 2, edge + 6, ang))
            pu = (u / self.PUPIL[0]) ** 2 + (w / self.PUPIL[1]) ** 2
            col_e = tx.mix(col_e, tx.hexc('#0A0705'), tx.smooth(1.15, 0.85, pu))
            lgt = g + V((0.45, 0.0, 0.55))
            lgt /= np.linalg.norm(lgt)
            col_e = tx.mix(col_e, V((1.0, 1.0, 1.0)), tx.smooth(0.965, 0.985, v @ lgt))
            lgt2 = g + V((-0.25, 0.0, -0.3))
            lgt2 /= np.linalg.norm(lgt2)
            col_e = tx.mix(col_e, V((1.0, 0.97, 0.9)), tx.smooth(0.988, 0.995, v @ lgt2) * 0.8)
            out[sel] = col_e
        col[em] = out
        return col

    def ear_regions(self, ctx, s, n2):
        """(weight, along, front, rim mask, core mask) of ear s for painting."""
        t = 'L' if s < 0 else 'R'
        we = ctx.w('Ear' + t)
        ts, dist = ctx.along('Ear' + t)
        front = ctx.N @ self.ear_normal(s)
        tc = np.clip(ts, 0, 1)
        rad = self.EAR_R[0] * (1 - tc) + self.EAR_R[1] * tc
        core = tx.smooth(0.85, 0.6, dist / rad + 0.08 * n2)
        return we, ts, front, core
