"""Dragon (pet_dragon, flies; owner 2026-12-11): a baby forest dragon: a chubby green body with golden belly plates, a
big round head with a short snout, cream horns curling back, ear fins, big amber eyes with slit pupils that blink,
golden spines down the back to a spade-tipped tail, stocky clawed legs and membrane wings raised in a V (they beat on
the bones in flight). Cosmetics look: base #3E8A4A, accent #E8C25A, detail #E8DCC8."""

import numpy as np

import creature as cr
import sdf
import texel as tx
from quad import Quad, V, seg_dist, side

PART_MEMBRANE = cr.PART_EXTRA  # (membranes are part of the body mesh; painted by bone)


class Dragon(Quad):
    ID = 'pet_dragon'
    BOX = ((-1.12, -1.82, -0.02), (1.12, 0.98, 1.62))
    VOXEL = 0.0085
    TRIS = 18000
    SMOOTH = 8
    SCALE = 1.0
    DETAIL = {'Head': 1.6, 'Jaw': 1.6, 'EarL': 1.2, 'EarR': 1.2}
    EYE_DETAIL = 2.8
    SHARP = {'Jaw': 2}
    H = V((0.0, 0.56, 1.1))
    EYE_R = 0.057
    EYE_AT = (0.102, 0.125, 0.05)
    GAZE = (0.34, 1.0, 0.06)
    EYE_SINK = 0.02
    SOCKET = (0.064, 0.046, 0.041)
    SOCKET_TURN = (28, 10)
    IRIS = ('#FFE07A', '#E0861C', '#3A1A04')
    IRIS_DEG = 60
    PUPIL = (0.12, 0.36)
    SCLERA = '#F2E2B0'
    NOSE = (0.0, 0.3, -0.05)
    SPINE = [(0, -0.3, 0.62), (0, -0.08, 0.64), (0, 0.14, 0.66), (0, 0.3, 0.74), (0, 0.4, 0.9), (0, 0.46, 1.04)]
    TAIL = [(0, -0.46, 0.6), (0, -0.68, 0.5), (0, -0.9, 0.43), (0, -1.1, 0.4), (0, -1.28, 0.42),
            (0, -1.44, 0.47)]
    TAIL_R = [0.155, 0.12, 0.092, 0.07, 0.052, 0.034]
    GREEN = '#3E8A4A'
    BACK = '#28663A'
    GOLD = '#E8C25A'
    CREAM = '#E8DCC8'

    def leg(self, s):
        return {
            'shoulder': V((s * 0.15, 0.22, 0.52)), 'elbow': V((s * 0.185, 0.17, 0.33)), 'wrist': V((s * 0.18, 0.24, 0.1)),
            'fball': V((s * 0.18, 0.3, 0.04)), 'ftoe': V((s * 0.18, 0.39, 0.03)),
            'hip': V((s * 0.16, -0.3, 0.55)), 'knee': V((s * 0.2, -0.16, 0.36)), 'hock': V((s * 0.19, -0.36, 0.14)),
            'hball': V((s * 0.19, -0.28, 0.04)), 'htoe': V((s * 0.19, -0.19, 0.03)),
        }

    def wing(self, s):
        """Shoulder, elbow, wrist and three finger tips, raised in a V."""
        return {
            'root': V((s * 0.14, 0.18, 0.82)), 'elbow': V((s * 0.38, 0.12, 1.03)), 'wrist': V((s * 0.57, 0.19, 1.15)),
            'f1': V((s * 0.9, 0.11, 1.34)), 'f2': V((s * 0.93, -0.13, 1.07)), 'f3': V((s * 0.74, -0.3, 0.9)),
            'back': V((s * 0.13, -0.12, 0.76)),
        }

    def ear_points(self, s):
        return self.H + V((s * 0.15, -0.07, 0.05)), self.H + V((s * 0.27, -0.17, 0.12))

    def ear_normal(self, s):
        n = V((s * 0.55, 0.8, 0.25))
        return n / np.linalg.norm(n)

    def head_point(self):
        return self.H + V((0, 0.1, 0))

    def skeleton(self):
        B = cr.Bone
        sp = self.SPINE
        H = self.H
        out = [
            B('PetRoot', None, (0, 0, 0), (0, 0.25, 0)),
            B('Hips', 'PetRoot', sp[0], sp[1]),
            B('Spine1', 'Hips', sp[1], sp[2]),
            B('Chest', 'Spine1', sp[2], sp[3]),
            B('Neck1', 'Chest', sp[3], sp[4]),
            B('Neck2', 'Neck1', sp[4], sp[5]),
            B('Head', 'Neck2', sp[5], H + V((0, 0.34, -0.04))),
            B('Jaw', 'Head', H + V((0, 0.0, -0.1)), H + V((0, 0.3, -0.13))),
        ]
        for s, t in ((-1, 'L'), (1, 'R')):
            base, tip = self.ear_points(s)
            out.append(B('Ear' + t, 'Head', base, tip))
        for s, t in ((-1, 'L'), (1, 'R')):
            c = self.eyeball(s)
            sd = np.cross(self.gaze(s), (0, 0, 1))
            out.append(B('Lid' + t, 'Head', c, c + sd / np.linalg.norm(sd) * 0.05))
        for s, t in ((-1, 'L'), (1, 'R')):
            w = self.wing(s)
            out += [B('WingA1' + t, 'Chest', w['root'], w['elbow']), B('WingA2' + t, 'WingA1' + t, w['elbow'], w['wrist']),
                    B('WingF1' + t, 'WingA2' + t, w['wrist'], w['f1']), B('WingF2' + t, 'WingA2' + t, w['wrist'], w['f2']),
                    B('WingF3' + t, 'WingA2' + t, w['wrist'], w['f3'])]
        for s, t in ((-1, 'L'), (1, 'R')):
            j = self.leg(s)
            out += [B('Arm' + t, 'Chest', j['shoulder'], j['elbow']), B('Fore' + t, 'Arm' + t, j['elbow'], j['wrist']),
                    B('Paw' + t, 'Fore' + t, j['wrist'], j['ftoe'])]
        for s, t in ((-1, 'L'), (1, 'R')):
            j = self.leg(s)
            out += [B('Thigh' + t, 'Hips', j['hip'], j['knee']), B('Shin' + t, 'Thigh' + t, j['knee'], j['hock']),
                    B('Foot' + t, 'Shin' + t, j['hock'], j['htoe'])]
        tl = self.tail()
        for i in range(len(tl) - 1):
            out.append(B(f'Tail{i + 1}', 'Hips' if i == 0 else f'Tail{i}', tl[i], tl[i + 1]))
        return out

    def spine_bone(self, y):
        if y > 0.36:
            return 'Neck2'
        if y > 0.24:
            return 'Neck1'
        if y > 0.05:
            return 'Chest'
        if y > -0.18:
            return 'Spine1'
        if y > -0.46:
            return 'Hips'
        return None

    def shapes(self, F):
        E, RC, S = sdf.ellipsoid, sdf.round_cone, sdf.sphere
        H = self.H
        # chubby body
        F.add(E((0, 0.12, 0.59), (0.225, 0.25, 0.24), sdf.euler(rx=-6), tag='Chest'), k=0.06)
        F.add(E((0, -0.08, 0.55), (0.24, 0.26, 0.24), tag='Spine1'), k=0.08)
        F.add(E((0, -0.3, 0.59), (0.21, 0.22, 0.21), sdf.euler(rx=10), tag='Hips'), k=0.08)
        F.add(RC((0, 0.24, 0.7), (0, 0.4, 0.92), 0.15, 0.125, tag='Neck1'), k=0.08)
        F.add(RC((0, 0.4, 0.92), (0, 0.47, 1.05), 0.125, 0.12, tag='Neck2'), k=0.07)
        # head: round skull, short snout, a smiling jaw, brows, nostrils
        F.add(E(H, (0.185, 0.19, 0.165), tag='Head'), k=0.07)
        F.add(RC(H + V((0, 0.1, -0.03)), H + V((0, 0.275, -0.06)), 0.13, 0.096, tag='Head'), k=0.07)
        F.add(RC(H + V((0, 0.03, -0.11)), H + V((0, 0.25, -0.12)), 0.1, 0.07, tag='Jaw'), k=0.04)
        side(lambda s: F.add(E(H + V((s * 0.09, 0.11, 0.085)), (0.065, 0.055, 0.035), sdf.euler(rz=-s * 20),
                               tag='Head'), k=0.04))
        side(lambda s: F.add(S(H + V((s * 0.045, 0.33, -0.02)), 0.03, tag='Head'), k=0.03))
        for s in (-1, 1):
            F.cut(S(H + V((s * 0.045, 0.355, -0.02)), 0.013), k=0.006)
            a, b = self.mouth(s)
            F.cut(RC(a, b, 0.009, 0.006), k=0.008)
        # cheek spikes
        side(lambda s: F.add(RC(H + V((s * 0.15, -0.02, -0.09)), H + V((s * 0.25, -0.1, -0.13)), 0.035, 0.008,
                                tag='Head'), k=0.03))
        # horns curling back
        for s in (-1, 1):
            pts = [H + V((s * 0.09, -0.07, 0.12)), H + V((s * 0.12, -0.16, 0.2)), H + V((s * 0.14, -0.28, 0.23)),
                   H + V((s * 0.15, -0.38, 0.2))]
            for a, b, ra, rb in zip(pts[:-1], pts[1:], (0.05, 0.04, 0.028), (0.04, 0.028, 0.008)):
                F.add(RC(a, b, ra, rb, tag='Head'), k=0.02)

        # ear fins
        def fin(s):
            base, tip = self.ear_points(s)
            t = 'L' if s < 0 else 'R'
            F.add(sdf.flat(RC(base, tip, 0.07, 0.016, tag='Ear' + t), base, self.ear_normal(s), 0.28), k=0.03)
            F.add(sdf.flat(RC(base, base + (tip - base) * 0.8 + V((0, 0, 0.06)), 0.05, 0.012, tag='Ear' + t), base,
                           self.ear_normal(s), 0.28), k=0.02)

        side(fin)
        side(lambda s: F.cut(E(self.eye_centre(s), self.SOCKET, sdf.euler(rz=-s * self.SOCKET_TURN[0])
                               @ sdf.euler(ry=-s * self.SOCKET_TURN[1])), k=0.014))

        # legs: stocky, three clawed toes
        def legs(s):
            t = 'L' if s < 0 else 'R'
            j = self.leg(s)
            F.add(E(j['shoulder'] + V((0, 0, 0.04)), (0.11, 0.13, 0.15), tag='Arm' + t), k=0.06)
            F.add(RC(j['shoulder'], j['elbow'], 0.1, 0.08, tag='Arm' + t), k=0.05)
            F.add(RC(j['elbow'], j['wrist'], 0.078, 0.064, tag='Fore' + t), k=0.04)
            F.add(E(j['fball'] + V((0, 0.02, 0.0)), (0.078, 0.088, 0.05), tag='Paw' + t), k=0.04)
            F.add(E(j['hip'] + V((0, 0.03, -0.06)), (0.12, 0.17, 0.18), tag='Thigh' + t), k=0.07)
            F.add(RC(j['knee'], j['hock'], 0.085, 0.064, tag='Shin' + t), k=0.04)
            F.add(E(j['hball'] + V((0, 0.02, 0.0)), (0.078, 0.092, 0.05), tag='Foot' + t), k=0.04)
            for key, tag in (('fball', 'Paw' + t), ('hball', 'Foot' + t)):
                for dx in (-0.045, 0.0, 0.045):
                    base = j[key] + V((dx, 0.075 - abs(dx) * 0.5, -0.012))
                    F.add(RC(base, base + V((dx * 0.3, 0.062, -0.016)), 0.025, 0.007, tag=tag), k=0.012)

        side(legs)
        # tail with a spade
        tl = self.tail()
        for i in range(len(tl) - 1):
            F.add(RC(tl[i], tl[i + 1], self.TAIL_R[i], self.TAIL_R[i + 1], tag=f'Tail{i + 1}'), k=0.08)
        tip = tl[-1]
        d = (tl[-1] - tl[-2]) / np.linalg.norm(tl[-1] - tl[-2])
        sd = np.cross(d, (0, 0, 1))
        F.add(sdf.triangle(tip - d * 0.02, tip + d * 0.16 + sd * 0.0, tip + sd * 0.09 - d * 0.04, 0.012,
                           tag='Tail5'), k=0.02)
        F.add(sdf.triangle(tip - d * 0.02, tip + d * 0.16, tip - sd * 0.09 - d * 0.04, 0.012, tag='Tail5'), k=0.02)
        # spines down the back and the tail
        path = [V((0, 0.42, 1.06)), V((0, 0.32, 0.88)), V((0, 0.16, 0.84)), V((0, -0.08, 0.8)), V((0, -0.3, 0.8))] \
            + [p + V((0, 0, r * 0.95)) for p, r in zip(tl[1:-1], self.TAIL_R[1:-1])]
        pts = []
        for a, b in zip(path[:-1], path[1:]):
            n = max(1, int(np.linalg.norm(b - a) / 0.11))
            pts += [a + (b - a) * (i / n) for i in range(n)]
        for i, p in enumerate(pts):
            k = i / max(1, len(pts) - 1)
            h = 0.075 * (1 - 0.5 * k)
            bone = self.spine_bone(p[1])
            if bone is None:
                ts = [np.linalg.norm(p - q) for q in tl[:-1]]
                bone = f'Tail{int(np.argmin(ts)) + 1}'
            F.add(sdf.flat(RC(p - V((0, 0, 0.02)), p + V((0, -0.035, h)), 0.035 * (1 - 0.4 * k), 0.006, tag=bone),
                           p, V((1.0, 0, 0)), 0.5), k=0.02)

        # wings: arm and fingers, the membrane between them, a scalloped trailing edge
        def wingshape(s):
            t = 'L' if s < 0 else 'R'
            w = self.wing(s)
            F.add(RC(w['root'], w['elbow'], 0.05, 0.035, tag='WingA1' + t), k=0.04)
            F.add(RC(w['elbow'], w['wrist'], 0.035, 0.028, tag='WingA2' + t), k=0.03)
            for f, r in (('f1', 0.022), ('f2', 0.018), ('f3', 0.016)):
                F.add(RC(w['wrist'], w[f], r, 0.006, tag='WingF' + f[1] + t), k=0.015)
            F.add(S(w['wrist'], 0.035, tag='WingA2' + t), k=0.02)
            # claw at the wrist
            F.add(RC(w['wrist'], w['wrist'] + V((s * 0.0, 0.07, 0.05)), 0.018, 0.004, tag='WingA2' + t), k=0.01)
            m = 0.011
            F.add(sdf.triangle(w['back'], w['root'], w['elbow'], m, tag='WingA1' + t), k=0.02)
            F.add(sdf.triangle(w['back'], w['elbow'], w['f3'], m, tag='WingA1' + t), k=0.02)
            F.add(sdf.triangle(w['elbow'], w['wrist'], w['f3'], m, tag='WingA2' + t), k=0.02)
            F.add(sdf.triangle(w['wrist'], w['f2'], w['f3'], m, tag='WingF3' + t), k=0.015)
            F.add(sdf.triangle(w['wrist'], w['f1'], w['f2'], m, tag='WingF2' + t), k=0.015)
            # scallops between the finger tips
            for a, b in ((w['f1'], w['f2']), (w['f2'], w['f3']), (w['f3'], w['back'])):
                mid = (a + b) / 2
                out = mid - (w['wrist'] if a is not w['f3'] else w['elbow'])
                out = out / np.linalg.norm(out)
                rad = np.linalg.norm(b - a) * 0.42
                F.cut(S(mid + out * rad * 0.82, rad), k=0.01)

        side(wingshape)

    def mouth(self, s):
        return self.H + V((s * 0.11, 0.08, -0.105)), self.H + V((s * 0.05, 0.3, -0.1))

    def extras(self):
        out = []
        for s, t in ((-1, 'L'), (1, 'R')):
            out.append(cr.eye('eye' + t, self.eyeball(s), self.EYE_R, self.gaze(s), 'Head'))
            out.append(cr.lid('lid' + t, self.eyeball(s), self.EYE_R * 1.1, self.gaze(s), 'Lid' + t))
        return out

    SHORT_FUR = ()

    def muzzle(self, ctx):
        return np.zeros(ctx.n)

    def fur(self, ctx):
        """Scales: rounded cells (bigger on the back, small on the face and the limbs), smooth membranes."""
        body = ctx.part == cr.PART_BODY
        wing = ctx.group('Wing')
        fine = np.clip(ctx.w('Head', 'Jaw') + ctx.group('Arm') + ctx.group('Fore') + ctx.group('Paw')
                       + ctx.group('Shin') + ctx.group('Foot'), 0, 1)
        freq = np.where(fine > 0.5, 46.0, 30.0)

        def height(p):
            h = np.zeros(ctx.n)
            for f in (30.0, 46.0):
                sel = body & (freq == f)
                f1, f2 = tx.worley(p[sel], f)
                h[sel] = np.clip((f2 - f1) * 2.2, 0, 1) ** 0.6
            return h * (1 - wing)

        n, h = tx.tangent_normals(height, ctx.P, ctx.N, ctx.T, ctx.B, 0.0016, 0.0045)
        n[~body] = (0, 0, 1)
        ctx.furh = h
        return n

    def paint(self, ctx):
        P, N = ctx.P, ctx.N
        H = self.H
        n1 = tx.fbm(P, 3.0, 3)
        n2 = tx.fbm(P, 14.0, 2, seed=6)
        green, back, gold, cream = tx.hexc(self.GREEN), tx.hexc(self.BACK), tx.hexc(self.GOLD), tx.hexc(self.CREAM)
        col = tx.mix(green * 1.1, back, tx.smooth(0.1, 0.8, N[:, 2]))
        col = col * (1 + 0.06 * n1)[:, None]
        # golden belly plates from the chin to under the tail
        under = tx.smooth(-0.15, -0.55, N[:, 2])
        body = np.clip(ctx.w('Hips', 'Spine1', 'Chest', 'Neck1', 'Neck2', 'Jaw') + ctx.group('Tail'), 0, 1)
        plates = under * body * tx.smooth(0.2, 0.12, np.abs(P[:, 0]) / np.maximum(0.3, 1.0))
        along = P[:, 1] * 1.0 - P[:, 2] * 0.6
        seams = tx.smooth(0.85, 0.97, np.abs(np.sin(along * 28)))
        pcol = tx.mix(gold, gold * 0.72, seams[:, None] * 1.0)
        col = tx.mix(col, pcol, plates)
        # cream horns, claws, spines tipped gold
        rel = P - H
        horns = tx.smooth(0.075, 0.105, rel[:, 2] + 0.25 * np.maximum(0, -rel[:, 1] - 0.05)) \
            * tx.smooth(0.05, 0.08, np.abs(rel[:, 0])) * tx.smooth(-0.02, -0.07, rel[:, 1]) * ctx.w('Head')
        col = tx.mix(col, cream, np.clip(horns, 0, 1))
        top = tx.smooth(0.03, 0.0, np.abs(P[:, 0])) * tx.smooth(0.3, 0.7, N[:, 2]) \
            * np.clip(body + ctx.w('Hips', 'Spine1', 'Chest'), 0, 1)
        spine_h = np.zeros(ctx.n)
        col = tx.mix(col, gold, top * 0.0)
        claws = np.zeros(ctx.n)
        for t in ('L', 'R'):
            for nm in ('Paw' + t, 'Foot' + t):
                tt, _ = ctx.along(nm)
                claws += ctx.w(nm) * tx.smooth(0.75, 0.95, tt)
        col = tx.mix(col, cream * 0.95, np.clip(claws, 0, 1))
        # wings: green arms, membranes gold-green with darker veins, paler below
        wing = ctx.group('Wing')
        mem = wing * tx.smooth(0.6, 0.2, ctx.cav)
        membrane = tx.mix(tx.hexc('#5FA35A'), gold, tx.smooth(0.6, 1.1, np.abs(P[:, 0])))
        membrane = tx.mix(membrane, tx.mix(gold, cream, 0.4), tx.smooth(0.2, -0.4, N[:, 2]) * 0.6)
        col = tx.mix(col, membrane, wing * tx.smooth(0.25, 0.35, np.abs(P[:, 0])))
        for s in (-1, 1):
            w = self.wing(s)
            for f in ('f1', 'f2', 'f3'):
                _, d = seg_dist(P, w['wrist'], w[f])
                col = tx.mix(col, back, tx.smooth(0.035, 0.02, d) * wing * 0.8)
        # face: a smile line, nostrils, eye rims, gold cheek spikes and ear fins edged gold
        hd = self.head_mask(ctx)
        for s in (-1, 1):
            a, b = self.mouth(s)
            _, d = seg_dist(P, a, b)
            col = tx.mix(col, tx.hexc('#1E3A22'), tx.smooth(0.012, 0.005, d) * hd)
            dn = np.linalg.norm(P - (H + V((s * 0.045, 0.355, -0.02))), axis=1)
            col = tx.mix(col, tx.hexc('#1A2E1C'), tx.smooth(0.02, 0.012, dn) * hd)
            de = np.linalg.norm(P - self.eyeball(s), axis=1)
            col = tx.mix(col, tx.hexc('#1E3A22'), tx.smooth(self.EYE_R * 1.38, self.EYE_R * 1.1, de) * hd * 0.7)
        fins = ctx.w('EarL', 'EarR')
        col = tx.mix(col, gold, fins * tx.smooth(0.3, 0.9, n2 * 0.5 + 0.5) * 0.5)
        # tail spade gold
        ts, _ = ctx.polyline(self.tail())
        col = tx.mix(col, gold, tx.smooth(0.93, 0.98, ts) * ctx.group('Tail'))
        col = self.finish(ctx, col, lid_rim='#1E3A22', ao=0.36, strands=0.12)
        return np.clip(col, 0, 1)

    def head_mask(self, ctx):
        return np.clip(ctx.w('Head', 'Jaw', 'LidL', 'LidR') + (ctx.part == cr.PART_LID), 0, 1)


SPEC = Dragon()
