"""Frog (pet_frog; owner 2026-12-11: no crown): a plump tree frog sitting up: bulging golden eyes with horizontal
pupils on turrets, a wide smiling mouth, a throat sac that pulses, glossy green skin with dark spots ringed yellow, a
yellow stripe down each side, a dark mask through the eye to the eardrum, a cream belly, barred legs with orange flash
colours inside the thighs, webbed hind feet and round toe pads. Folded hind legs unfold on the bones when it hops.
Cosmetics look: base #5EA83A, accent #E8D85A, detail #3A6A24."""

import numpy as np

import creature as cr
import sdf
import texel as tx
from quad import Quad, V, seg_dist, side


class Frog(Quad):
    ID = 'pet_frog'
    BOX = ((-0.66, -0.52, -0.02), (0.66, 0.66, 0.7))
    VOXEL = 0.0058
    TRIS = 15000
    SMOOTH = 8
    SCALE = 1.22
    BODY_BONE = 'Hips'
    DETAIL = {'Head': 1.5, 'Jaw': 1.4, 'HandL': 1.3, 'HandR': 1.3, 'ToesL': 1.3, 'ToesR': 1.3}
    EYE_DETAIL = 2.4
    AO_STEP = 0.02
    ROUGH = 0.42
    SHARP = {'Jaw': 2}
    H = V((0.0, 0.2, 0.39))
    EYE_R = 0.07
    EYE_AT = (0.152, 0.035, 0.115)
    GAZE = (0.64, 0.58, 0.52)
    EYE_SINK = 0.004
    TURRET = 0.084
    IRIS = ('#F6CF55', '#C27A16', '#1C1206')
    IRIS_DEG = 82
    PUPIL = (0.5, 0.25)
    SCLERA = '#C9A13A'
    GREEN = '#5EA83A'
    LIME = '#86C84A'
    DARK = '#2F5A1E'
    YELLOW = '#E8D85A'
    BELLY = '#EDE6B4'
    FLASH = '#E8862A'

    def leg(self, s):
        return {
            'shoulder': V((s * 0.17, 0.2, 0.24)), 'elbow': V((s * 0.225, 0.27, 0.12)), 'wrist': V((s * 0.2, 0.35, 0.03)),
            'hand': V((s * 0.2, 0.43, 0.02)),
            'hip': V((s * 0.15, -0.22, 0.2)), 'knee': V((s * 0.345, -0.02, 0.2)), 'ankle': V((s * 0.3, -0.33, 0.075)),
            'ball': V((s * 0.44, 0.02, 0.026)), 'toe': V((s * 0.5, 0.15, 0.02)),
        }

    def toes(self, s):
        """Hind toes: (tip, radius) fanning forward and out from the ball of the foot."""
        j = self.leg(s)
        out = []
        for ang, ln in ((-38, 0.075), (-16, 0.105), (6, 0.135), (28, 0.12), (50, 0.085)):
            a = np.radians(ang)
            d = V((np.sin(a) * s, np.cos(a), 0.0))
            out.append(j['ball'] + d * ln + V((0, 0, -0.008)))
        return out

    def fingers(self, s):
        j = self.leg(s)
        out = []
        for ang, ln in ((-42, 0.05), (-12, 0.07), (16, 0.068), (44, 0.05)):
            a = np.radians(ang)
            d = V((np.sin(a) * s, np.cos(a), 0.0))
            out.append(j['wrist'] + d * ln + V((0, 0.0, -0.012)))
        return out

    def turret(self, s):
        return self.eye_centre(s) - self.gaze(s) * 0.03

    def mouth_path(self, s):
        H = self.H
        return [H + V((s * 0.235, -0.07, -0.06)), H + V((s * 0.2, 0.06, -0.065)), H + V((s * 0.13, 0.17, -0.065)),
                H + V((0, 0.235, -0.06))]

    def stripe_path(self, s):
        return [V((s * 0.21, 0.12, 0.47)), V((s * 0.24, 0.0, 0.42)), V((s * 0.245, -0.14, 0.36)),
                V((s * 0.22, -0.3, 0.29))]

    def mask_path(self, s):
        H = self.H
        return [H + V((s * 0.05, 0.235, -0.005)), self.eyeball(s) + V((0, 0, -0.045)),
                H + V((s * 0.235, -0.1, 0.03)), H + V((s * 0.245, -0.18, -0.03))]

    def tympanum(self, s):
        return self.H + V((s * 0.232, -0.105, 0.02))

    def skeleton(self):
        B = cr.Bone
        H = self.H
        out = [
            B('PetRoot', None, (0, 0, 0), (0, 0.25, 0)),
            B('Hips', 'PetRoot', (0, -0.22, 0.24), (0, 0.0, 0.28)),
            B('Spine', 'Hips', (0, 0.0, 0.28), (0, 0.12, 0.33)),
            B('Head', 'Spine', (0, 0.12, 0.33), H + V((0, 0.24, 0.0))),
            B('Jaw', 'Head', H + V((0, -0.08, -0.08)), H + V((0, 0.22, -0.09))),
            B('Throat', 'Jaw', H + V((0, -0.02, -0.2)), H + V((0, 0.12, -0.21))),
        ]
        for s, t in ((-1, 'L'), (1, 'R')):
            c = self.eyeball(s)
            sd = np.cross(self.gaze(s), (0, 0, 1))
            out.append(B('Lid' + t, 'Head', c, c + sd / np.linalg.norm(sd) * 0.05))
        for s, t in ((-1, 'L'), (1, 'R')):
            j = self.leg(s)
            out += [B('Arm' + t, 'Spine', j['shoulder'], j['elbow']), B('Fore' + t, 'Arm' + t, j['elbow'], j['wrist']),
                    B('Hand' + t, 'Fore' + t, j['wrist'], j['hand'])]
        for s, t in ((-1, 'L'), (1, 'R')):
            j = self.leg(s)
            out += [B('Thigh' + t, 'Hips', j['hip'], j['knee']), B('Shin' + t, 'Thigh' + t, j['knee'], j['ankle']),
                    B('Foot' + t, 'Shin' + t, j['ankle'], j['ball']), B('Toes' + t, 'Foot' + t, j['ball'], j['toe'])]
        return out

    def shapes(self, F):
        E, RC, S = sdf.ellipsoid, sdf.round_cone, sdf.sphere
        H = self.H
        # plump pear-shaped body, rear down, front up
        F.add(E((0, -0.1, 0.23), (0.245, 0.29, 0.185), sdf.euler(rx=16), tag='Hips'), k=0.05)
        F.add(E((0, 0.08, 0.28), (0.24, 0.2, 0.18), tag='Spine'), k=0.08)
        # wide flat head, rounded snout, lower jaw, throat sac
        F.add(E(H, (0.255, 0.2, 0.135), sdf.euler(rx=-6), tag='Head'), k=0.08)
        F.add(E(H + V((0, 0.13, -0.015)), (0.185, 0.115, 0.095), tag='Head'), k=0.06)
        F.add(E(H + V((0, 0.04, -0.1)), (0.225, 0.19, 0.075), tag='Jaw'), k=0.04)
        F.add(E(H + V((0, 0.02, -0.17)), (0.17, 0.15, 0.085), tag='Throat'), k=0.05)
        # eye turrets and sockets
        side(lambda s: F.add(S(self.turret(s), self.TURRET, tag='Head'), k=0.06))
        side(lambda s: F.cut(S(self.eyeball(s), self.EYE_R * 1.035), k=0.008))

        def legs(s):
            t = 'L' if s < 0 else 'R'
            j = self.leg(s)
            F.add(RC(j['shoulder'], j['elbow'], 0.05, 0.04, tag='Arm' + t), k=0.04)
            F.add(RC(j['elbow'], j['wrist'], 0.038, 0.03, tag='Fore' + t), k=0.02)
            F.add(E(j['wrist'] + V((0, 0.015, 0.0)), (0.035, 0.03, 0.02), tag='Hand' + t), k=0.015)
            for tip in self.fingers(s):
                F.add(RC(j['wrist'] + V((0, 0.01, 0.0)), tip, 0.014, 0.011, tag='Hand' + t), k=0.01)
                F.add(S(tip + V((0, 0.004, 0.002)), 0.017, tag='Hand' + t), k=0.008)
            F.add(RC(j['hip'], j['knee'], 0.11, 0.07, tag='Thigh' + t), k=0.06)
            F.add(RC(j['knee'], j['ankle'], 0.062, 0.042, tag='Shin' + t), k=0.02)
            F.add(RC(j['ankle'], j['ball'], 0.036, 0.028, tag='Foot' + t), k=0.015)
            tips = self.toes(s)
            for tip in tips:
                F.add(RC(j['ball'], tip, 0.017, 0.011, tag='Toes' + t), k=0.01)
                F.add(S(tip + V((0, 0.0, 0.002)), 0.02, tag='Toes' + t), k=0.008)
            for a, b in zip(tips[:-1], tips[1:]):
                F.add(sdf.triangle(j['ball'] + V((0, 0, 0.002)), j['ball'] + (a - j['ball']) * 0.72,
                                   j['ball'] + (b - j['ball']) * 0.72, 0.0045, tag='Toes' + t), k=0.008)

        side(legs)

    def extras(self):
        out = []
        for s, t in ((-1, 'L'), (1, 'R')):
            out.append(cr.eye('eye' + t, self.eyeball(s), self.EYE_R, self.gaze(s), 'Head', keep_deg=118.0))
            out.append(cr.lid('lid' + t, self.eyeball(s), self.EYE_R * 1.08, self.gaze(s), 'Lid' + t))
        return out

    def fur(self, ctx):
        """Glossy skin: small warts on the back, the flanks and the legs, granular texture, a smooth belly."""
        body = ctx.part == cr.PART_BODY
        top = tx.smooth(-0.2, 0.3, ctx.N[:, 2])

        def height(p):
            h = np.zeros(ctx.n)
            f1, _ = tx.worley(p[body], 34.0)
            g1, _ = tx.worley(p[body], 90.0, seed=3)
            h[body] = tx.smooth(0.55, 0.05, f1) ** 1.6 * top[body] + 0.25 * tx.smooth(0.5, 0.1, g1)
            return h

        n, h = tx.tangent_normals(height, ctx.P, ctx.N, ctx.T, ctx.B, 0.0012, 0.0024)
        n[~body] = (0, 0, 1)
        ctx.furh = h
        return n

    def paint(self, ctx):
        P, N = ctx.P, ctx.N
        H = self.H
        n1 = tx.fbm(P, 4.0, 3)
        n2 = tx.fbm(P, 16.0, 2, seed=5)
        green, lime, dark = tx.hexc(self.GREEN), tx.hexc(self.LIME), tx.hexc(self.DARK)
        yellow, belly = tx.hexc(self.YELLOW), tx.hexc(self.BELLY)
        # green back, brighter lime on the flanks, cream belly and a pale throat
        col = tx.mix(lime, green, tx.smooth(0.1, 0.8, N[:, 2]))
        col = col * (1 + 0.07 * n1)[:, None]
        under = tx.smooth(-0.05, -0.5, N[:, 2]) * tx.smooth(0.3, 0.2, np.abs(P[:, 0]) + 0.05 * n2)
        throat = ctx.w('Throat', 'Jaw') * tx.smooth(0.0, -0.4, N[:, 2])
        legs = np.clip(ctx.group('Arm') + ctx.group('Fore') + ctx.group('Hand') + ctx.group('Thigh')
                       + ctx.group('Shin') + ctx.group('Foot') + ctx.group('Toes'), 0, 1)
        col = tx.mix(col, belly, np.clip(under * (1 - legs * 0.7) + throat, 0, 1))
        col = tx.mix(col, tx.hexc('#F6F2D8'), throat * 0.6)
        # dark spots ringed yellow on the back and the thighs
        f1, _ = tx.worley(P + n1[:, None] * 0.02, 7.5, seed=11)
        topm = tx.smooth(0.0, 0.45, N[:, 2]) * (1 - ctx.w('Hand' + 'L', 'HandR', 'ToesL', 'ToesR'))
        topm = topm * tx.smooth(0.2, 0.1, P[:, 1]) * (1 - ctx.w('Jaw', 'Throat'))
        spot = tx.smooth(0.36, 0.28, f1) * topm
        ring = np.clip(tx.smooth(0.46, 0.38, f1) * topm - spot, 0, 1)
        col = tx.mix(col, yellow * 0.95, ring * 0.7)
        col = tx.mix(col, dark, spot * 0.92)
        # leg bars
        for t in ('L', 'R'):
            for nm, freq in (('Thigh' + t, 4.0), ('Shin' + t, 4.0), ('Foot' + t, 3.0)):
                tt, _ = ctx.along(nm)
                bar = tx.smooth(0.55, 0.8, np.sin(tt * np.pi * freq * 2 + 0.6) + 0.15 * n2)
                col = tx.mix(col, dark, ctx.w(nm) * bar * tx.smooth(-0.2, 0.4, N[:, 2]) * 0.85)
        # orange flash inside the thighs and shins, under the feet
        for s, t in ((-1, 'L'), (1, 'R')):
            inner = tx.smooth(0.1, -0.5, N[:, 0] * s) + tx.smooth(-0.2, -0.7, N[:, 2])
            m = ctx.w('Thigh' + t, 'Shin' + t) * np.clip(inner, 0, 1)
            col = tx.mix(col, tx.hexc(self.FLASH), m * 0.85)
        # yellow side stripes
        for s in (-1, 1):
            sp, d = ctx.polyline(self.stripe_path(s))
            m = tx.smooth(0.022, 0.012, d + 0.004 * n2) * tx.smooth(0.0, 0.15, sp) * tx.smooth(1.0, 0.85, sp)
            m = m * (1 - np.clip(ctx.group('Thigh') + ctx.group('Arm'), 0, 1))
            col = tx.mix(col, yellow, m * 0.9)
        # eardrums, nostrils, the smiling mouth line with a pale lip below
        hd = self.head_mask(ctx)
        for s in (-1, 1):
            dt = np.linalg.norm(P - self.tympanum(s), axis=1)
            col = tx.mix(col, col * 0.86, tx.smooth(0.034, 0.028, dt) * hd)
            col = tx.mix(col, tx.hexc('#C8C060'), tx.smooth(0.028, 0.033, dt) * tx.smooth(0.04, 0.034, dt) * hd * 0.5)
            dn = np.linalg.norm(P - (H + V((s * 0.04, 0.24, 0.0))), axis=1)
            col = tx.mix(col, tx.hexc('#203018'), tx.smooth(0.0095, 0.006, dn) * hd)
        # the mouth: a level line round the snout, rising a little to the corners (a smile from the front)
        rel = P - H
        zm = -0.062 + 0.03 * np.clip(np.abs(rel[:, 0]) / 0.24, 0, 1) ** 2 - 0.012 * tx.smooth(0.05, -0.1, rel[:, 1])
        dz = np.abs(rel[:, 2] - zm)
        front = tx.smooth(-0.14, -0.06, rel[:, 1]) * tx.smooth(0.26, 0.23, np.abs(rel[:, 0])) \
            * (1 - (ctx.part == cr.PART_EYE)) * (1 - (ctx.part == cr.PART_LID)) * tx.smooth(-0.6, -0.2, -np.abs(N[:, 2]))
        col = tx.mix(col, tx.hexc('#22301A'), tx.smooth(0.0055, 0.0025, dz) * front)
        col = tx.mix(col, tx.hexc('#F2EAB8'), tx.smooth(0.016, 0.009, dz) * tx.smooth(0.004, 0.008, dz)
                     * (rel[:, 2] < zm) * front * 0.45)
        # pale toe pads
        for s, t in ((-1, 'L'), (1, 'R')):
            for tip in self.toes(s) + self.fingers(s):
                d = np.linalg.norm(P - tip, axis=1)
                col = tx.mix(col, tx.hexc('#EAE0A2'), tx.smooth(0.024, 0.016, d) * 0.85)
        col = self.finish(ctx, col, lid_rim='#2A3A18', ao=0.34, strands=0.0)
        # glossy highlight on the top
        return np.clip(col, 0, 1)

    def head_mask(self, ctx):
        return np.clip(ctx.w('Head', 'Jaw', 'LidL', 'LidR') + (ctx.part == cr.PART_LID), 0, 1)


SPEC = Frog()
