"""Owl (pet_owl, flies; owner 2026-12-11): a young eagle-owl: a big round head with a facial disc, ear tufts and large
yellow eyes that blink, a hooked beak, a fluffy streaked breast, feathered legs with dark talons, broad barred wings
with fingered primaries (modelled spread: they fold on the bones when it perches) and a short fan tail.
Cosmetics look: base #8A6A4A, accent #E8D8B0, detail #C9A45C, eye #FFD23A."""

import numpy as np

import creature as cr
import sdf
import texel as tx
from quad import Quad, V, seg_dist, side

PART_TALON = cr.PART_EXTRA


class Owl(Quad):
    ID = 'pet_owl'
    BOX = ((-1.08, -0.62, -0.02), (1.08, 0.5, 1.3))
    VOXEL = 0.0085
    TRIS = 17000
    SMOOTH = 8
    SCALE = 1.0
    BODY_BONE = 'Hips'
    DETAIL = {'Head': 1.6, 'EarL': 1.2, 'EarR': 1.2}
    EYE_DETAIL = 2.6
    SHARP = {}
    H = V((0.0, 0.03, 0.88))
    EYE_R = 0.066
    EYE_AT = (0.092, 0.168, 0.01)
    GAZE = (0.14, 1.0, 0.02)
    EYE_SINK = 0.03
    IRIS = ('#FFE266', '#F39A12', '#2A1606')
    IRIS_DEG = 64
    PUPIL = (0.42, 0.42)
    SCLERA = '#E8C05A'
    BROWN = '#8A6A4A'
    CREAM = '#EAD9B2'
    GOLD = '#C9A45C'
    DARK = '#3A2A1C'

    def wing_pts(self, s):
        """The wing half spread and raised (the owl flies beside its owner; the bones beat it): shoulder, wrist, the
        primaries' tip."""
        return [V((s * 0.2, 0.02, 0.6)), V((s * 0.55, 0.06, 0.78)), V((s * 0.97, -0.08, 0.93))]

    def wing_edge(self, s):
        """The trailing edge from the body out: where it meets the body, the secondaries' tips."""
        return [V((s * 0.17, -0.16, 0.49)), V((s * 0.37, -0.37, 0.55)), V((s * 0.57, -0.41, 0.66))]

    def wing_normal(self, s):
        sh, wr, _ = self.wing_pts(s)
        e = self.wing_edge(s)
        n = np.cross(wr - sh, e[2] - sh)
        n = n / np.linalg.norm(n)
        return n if n[2] > 0 else -n

    def primaries(self, s):
        """(base, tip) of the five fingered flight feathers of the hand, the outermost first."""
        sh, wr, tip = self.wing_pts(s)
        inner = self.wing_edge(s)[2] + V((s * 0.12, -0.03, 0.05))
        out = []
        for i in range(5):
            f = i / 4
            base = wr + (tip - wr) * (0.12 + 0.2 * (1 - f)) + V((0, -0.03 * f, 0))
            end = tip * (1 - f) + inner * f + V((0, 0, 0.02 * np.sin(f * np.pi)))
            out.append((base, end))
        return out

    def leg_pts(self, s):
        return [V((s * 0.09, 0.0, 0.27)), V((s * 0.1, 0.03, 0.13)), V((s * 0.1, 0.04, 0.045)),
                V((s * 0.1, 0.13, 0.022))]

    def head_point(self):
        return self.H + V((0, 0.12, 0))

    def ear_points(self, s):
        return self.H + V((s * 0.13, 0.0, 0.14)), self.H + V((s * 0.21, -0.04, 0.33))

    def ear_normal(self, s):
        n = V((s * 0.2, 1.0, 0.25))
        return n / np.linalg.norm(n)

    def skeleton(self):
        B = cr.Bone
        H = self.H
        out = [
            B('PetRoot', None, (0, 0, 0), (0, 0.2, 0)),
            B('Hips', 'PetRoot', (0, -0.02, 0.28), (0, 0.0, 0.48)),
            B('Chest', 'Hips', (0, 0.0, 0.48), (0, 0.02, 0.66)),
            B('Neck', 'Chest', (0, 0.02, 0.66), (0, 0.03, 0.76)),
            B('Head', 'Neck', (0, 0.03, 0.76), H + V((0, 0.02, 0.22))),
        ]
        for s, t in ((-1, 'L'), (1, 'R')):
            base, tip = self.ear_points(s)
            out.append(B('Ear' + t, 'Head', base, tip))
        for s, t in ((-1, 'L'), (1, 'R')):
            c = self.eyeball(s)
            sd = np.cross(self.gaze(s), (0, 0, 1))
            out.append(B('Lid' + t, 'Head', c, c + sd / np.linalg.norm(sd) * 0.05))
        for s, t in ((-1, 'L'), (1, 'R')):
            w = self.wing_pts(s)
            out += [B('Wing1' + t, 'Chest', w[0], w[1]), B('Wing2' + t, 'Wing1' + t, w[1], w[2])]
        for s, t in ((-1, 'L'), (1, 'R')):
            p = self.leg_pts(s)
            out += [B('Thigh' + t, 'Hips', p[0], p[1]), B('Shin' + t, 'Thigh' + t, p[1], p[2]),
                    B('Foot' + t, 'Shin' + t, p[2], p[3])]
        out += [B('Tail1', 'Hips', (0, -0.15, 0.3), (0, -0.33, 0.1))]
        return out

    def shapes(self, F):
        E, RC, S = sdf.ellipsoid, sdf.round_cone, sdf.sphere
        H = self.H
        # pear body: a round fluffy belly hiding the legs, a round head on a hidden neck
        F.add(E((0, -0.01, 0.46), (0.265, 0.24, 0.3), sdf.euler(rx=8), tag='Hips'), k=0.06)
        F.add(E((0, 0.04, 0.3), (0.225, 0.2, 0.17), tag='Hips'), k=0.08)
        F.add(E((0, 0.04, 0.58), (0.25, 0.2, 0.19), tag='Chest'), k=0.08)
        F.add(RC((0, 0.02, 0.64), (0, 0.03, 0.78), 0.225, 0.225, tag='Neck'), k=0.1)
        F.add(E(H, (0.25, 0.215, 0.205), tag='Head'), k=0.1)
        F.add(E(H + V((0, -0.04, 0.05)), (0.22, 0.18, 0.17), tag='Head'), k=0.06)
        # facial disc: two shallow dishes round the eyes with a ruff rim; brows meeting over the beak
        for s in (-1, 1):
            c = H + V((s * 0.1, 0.24, 0.0))
            F.cut(E(c, (0.105, 0.07, 0.11)), k=0.03)
        F.add(E(H + V((0, 0.17, -0.07)), (0.05, 0.05, 0.08), tag='Head'), k=0.04)
        side(lambda s: F.add(sdf.flat(RC(H + V((s * 0.02, 0.19, 0.075)), H + V((s * 0.17, 0.14, 0.12)), 0.03, 0.012,
                                         tag='Head'), H + V((0, 0.19, 0.08)), V((0, 1, 0.3)), 0.6), k=0.03))
        # hooked beak
        F.add(RC(H + V((0, 0.2, -0.02)), H + V((0, 0.245, -0.075)), 0.03, 0.011, tag='Head'), k=0.015)
        F.add(RC(H + V((0, 0.245, -0.075)), H + V((0, 0.235, -0.105)), 0.011, 0.004, tag='Head'), k=0.006)

        # ear tufts: flat feathered horns
        def tuft(s):
            base, tip = self.ear_points(s)
            n = self.ear_normal(s)
            F.add(sdf.flat(RC(base, tip, 0.06, 0.012, tag='Ear' + ('L' if s < 0 else 'R')), base, n, 0.45), k=0.04)

        side(tuft)
        # eye sockets
        side(lambda s: F.cut(E(self.eye_centre(s), (0.064, 0.04, 0.058), sdf.euler(rz=-s * 8)), k=0.014))

        # wings half spread: a rounded leading edge, the arm's panel of secondaries with a scalloped trailing edge,
        # five fingered primaries on the hand
        def wing(s):
            t = 'L' if s < 0 else 'R'
            sh, wr, tip = self.wing_pts(s)
            e = self.wing_edge(s)
            n = self.wing_normal(s)
            F.add(S(sh, 0.065, tag='Wing1' + t), k=0.05)
            F.add(RC(sh, wr, 0.055, 0.034, tag='Wing1' + t), k=0.03)
            F.add(RC(wr, wr + (tip - wr) * 0.42, 0.034, 0.02, tag='Wing2' + t), k=0.02)
            m = 0.016
            F.add(sdf.triangle(sh, wr, e[2], m, tag='Wing1' + t), k=0.02)
            F.add(sdf.triangle(sh, e[2], e[1], m, tag='Wing1' + t), k=0.02)
            F.add(sdf.triangle(sh, e[1], e[0], m, tag='Wing1' + t), k=0.02)
            F.add(sdf.triangle(wr, e[2], wr + (tip - wr) * 0.3, m, tag='Wing2' + t), k=0.02)
            # scallops between the secondaries' tips
            pts = [e[0] + (e[1] - e[0]) * f for f in (0.35, 0.75)] + [e[1] + (e[2] - e[1]) * f for f in (0.3, 0.65)]
            for q in pts:
                away = q - (sh + wr) / 2
                away -= n * (away @ n)
                away /= np.linalg.norm(away)
                F.cut(S(q + away * 0.05, 0.045), k=0.012)
            for base, end in self.primaries(s):
                F.add(sdf.flat(RC(base, end, 0.05, 0.022, tag='Wing2' + t), base, n, 0.3), k=0.012)

        side(wing)

        # feathered legs, bare toes
        def leg(s):
            t = 'L' if s < 0 else 'R'
            p = self.leg_pts(s)
            F.add(E(p[0] + V((0, 0.03, -0.08)), (0.085, 0.085, 0.12), tag='Thigh' + t), k=0.05)
            F.add(RC(p[1], p[2], 0.05, 0.036, tag='Shin' + t), k=0.04)
            for dx, dy in ((-0.035, 0.09), (0.0, 0.11), (0.035, 0.09), (0.0, -0.07)):
                tip = p[2] + V((s * dx, dy, -0.03))
                F.add(RC(p[2], tip, 0.026, 0.014, tag='Foot' + t), k=0.015)

        side(leg)
        # short fan tail
        F.add(sdf.flat(RC(V((0, -0.17, 0.3)), V((0, -0.33, 0.1)), 0.1, 0.085, tag='Tail1'), V((0, -0.25, 0.2)),
                       V((0, -0.62, 0.78)), 0.32), k=0.03)

    def extras(self):
        out = []
        for s, t in ((-1, 'L'), (1, 'R')):
            out.append(cr.eye('eye' + t, self.eyeball(s), self.EYE_R, self.gaze(s), 'Head'))
            out.append(cr.lid('lid' + t, self.eyeball(s), self.EYE_R * 1.08, self.gaze(s), 'Lid' + t))
        import petkit as pk
        for s, t in ((-1, 'L'), (1, 'R')):
            p = self.leg_pts(s)
            for dx, dy in ((-0.035, 0.09), (0.0, 0.11), (0.035, 0.09), (0.0, -0.07)):
                tip = p[2] + V((s * dx, dy, -0.03))
                d = (tip - p[2]) / np.linalg.norm(tip - p[2])
                a = tip + d * 0.008
                b = a + d * 0.03 + V((0, 0, -0.02))
                out.append((pk.tube('talon', [a, b], [0.011, 0.0], sides=6), PART_TALON, 'Foot' + t, {}))
        return out

    FUR_ACROSS = (34.0, 90.0)
    FUR_ALONG = (5.0, 12.0)
    FUR_DEPTH = 0.004
    SHORT_FUR = ()

    def muzzle(self, ctx):
        return np.zeros(ctx.n)

    def fur(self, ctx):
        """Feathers: soft strands along each bone, finer on the face."""
        frames = tx.bone_frames(ctx.bones)
        body = ctx.part == cr.PART_BODY

        def height(p):
            h = np.zeros(ctx.n)
            h[body] = tx.fur_height(p[body], ctx.W[body], frames, across=(30.0, 90.0), along=(5.0, 10.0),
                                    amps=(0.65, 0.35))
            return h

        n, h = tx.tangent_normals(height, ctx.P, ctx.N, ctx.T, ctx.B, 0.002, self.FUR_DEPTH)
        n[~body] = (0, 0, 1)
        ctx.furh = h
        return n

    def paint(self, ctx):
        P, N = ctx.P, ctx.N
        H = self.H
        n1 = tx.fbm(P, 3.0, 3)
        n2 = tx.fbm(P, 14.0, 2, seed=4)
        brown, cream, gold, dark = tx.hexc(self.BROWN), tx.hexc(self.CREAM), tx.hexc(self.GOLD), tx.hexc(self.DARK)
        col = tx.mix(brown * 1.08, brown * 0.9, tx.smooth(-0.2, 0.6, N[:, 2]))
        col = col * (1 + 0.08 * n1)[:, None]
        # breast: tawny-cream with dark vertical streaks
        body = ctx.w('Hips', 'Chest', 'Neck')
        front = tx.smooth(-0.1, 0.5, N[:, 1]) * body
        col = tx.mix(col, tx.mix(cream, gold, 0.45), front)
        sn = tx.vnoise(np.stack([P[:, 0] * 46, P[:, 2] * 7, P[:, 1] * 4], axis=1)) * 0.5 + 0.5
        streak = tx.smooth(0.68, 0.82, sn) * front * tx.smooth(0.72, 0.6, P[:, 2]) * tx.smooth(0.12, 0.2, P[:, 2])
        col = tx.mix(col, dark, streak * 0.75)
        bar = tx.smooth(0.6, 0.9, np.sin(P[:, 2] * 90 + n2 * 2)) * front * tx.smooth(0.7, 0.55, P[:, 2]) * 0.25
        col = tx.mix(col, dark, bar)
        # back and wings: brown with dark mottling and pale bars on the flight feathers
        wings = ctx.group('Wing')
        mott = tx.smooth(0.25, 0.6, tx.fbm(P, 22.0, 2, seed=8)) * (1 - front)
        col = tx.mix(col, dark, mott * 0.5)
        spots = tx.smooth(0.6, 0.72, tx.vnoise(P * 40) * 0.5 + 0.5) * (1 - front) * (1 - wings * 0.6)
        col = tx.mix(col, cream, spots * 0.4)
        # wings: coverts mottled with cream spots in rows near the leading edge, flight feathers barred dark and
        # buff across their length (bands round the shoulder), the underside pale buff barred only at the tips
        r = np.zeros(ctx.n)
        lead = np.zeros(ctx.n)
        for s in (-1, 1):
            sh, wr, tip = self.wing_pts(s)
            sel = np.sign(P[:, 0]) == s
            r[sel] = np.linalg.norm(P[sel] - sh, axis=1)
            _, d1 = seg_dist(P[sel], sh, wr)
            _, d2 = seg_dist(P[sel], wr, tip)
            lead[sel] = np.minimum(d1, d2)
        top = tx.smooth(-0.1, 0.3, N[:, 2])
        flight = tx.smooth(0.1, 0.16, lead) * wings
        bands = tx.smooth(0.2, 0.75, np.sin(r * 44 + n2 * 1.2))
        col = tx.mix(col, tx.mix(brown, dark, 0.5), flight * bands * top * 0.75)
        col = tx.mix(col, tx.mix(cream, gold, 0.4), flight * (1 - bands) * top * 0.35)
        cov = tx.smooth(0.16, 0.08, lead) * wings * top
        crow = tx.smooth(0.55, 0.85, np.sin(r * 70) * 0.5 + 0.5 + 0.3 * tx.vnoise(P * 50))
        col = tx.mix(col, cream, cov * crow * 0.45)
        under = tx.smooth(0.05, -0.4, N[:, 2]) * wings
        ucol = tx.mix(tx.mix(cream, gold, 0.25), dark, tx.smooth(0.55, 0.9, bands) * tx.smooth(0.5, 0.75, r) * 0.7)
        col = tx.mix(col, ucol, under * 0.85)
        # face: a pale disc with a dark rim, white brows and chin, the beak
        rel = P - H
        hd = np.clip(ctx.w('Head') + (ctx.part == cr.PART_LID), 0, 1)
        disc = 0.0
        for s in (-1, 1):
            d = np.linalg.norm((P - (H + V((s * 0.1, 0.21, -0.01)))) * V((1.0, 0.6, 1.0)), axis=1)
            disc = np.maximum(disc, tx.smooth(0.15, 0.11, d + 0.01 * n2))
            col = tx.mix(col, dark, tx.smooth(0.16, 0.14, d) * tx.smooth(0.11, 0.135, d) * hd * 0.8)
        col = tx.mix(col, tx.mix(cream, gold, 0.35), disc * hd * tx.smooth(-0.2, 0.3, N[:, 1]))
        brows = tx.smooth(0.03, 0.0, np.abs(rel[:, 2] - 0.085 - 0.25 * np.abs(rel[:, 0]))) \
            * tx.smooth(0.18, 0.12, np.abs(rel[:, 0])) * tx.smooth(0.12, 0.18, rel[:, 1]) * hd
        chin = tx.smooth(-0.1, -0.15, rel[:, 2]) * tx.smooth(0.1, 0.17, rel[:, 1]) * hd
        col = tx.mix(col, tx.hexc('#F6EFDF'), np.clip(brows + chin, 0, 1))
        beak = tx.smooth(0.045, 0.03, np.linalg.norm(P - (H + V((0, 0.225, -0.06))), axis=1)) * hd
        col = tx.mix(col, tx.hexc('#3C3632'), beak)
        col = tx.mix(col, tx.hexc('#6A625A'), beak * tx.smooth(0.3, 0.8, N[:, 2]) * 0.4)
        # ear tufts dark-tipped
        for t in ('L', 'R'):
            te, _ = ctx.along('Ear' + t)
            col = tx.mix(col, dark, ctx.w('Ear' + t) * tx.smooth(0.4, 0.9, te) * 0.8)
        # toes grey, legs feathered cream
        legs = ctx.w('ThighL', 'ThighR', 'ShinL', 'ShinR')
        col = tx.mix(col, tx.mix(cream, gold, 0.3), legs * 0.8)
        toes = ctx.w('FootL', 'FootR')
        col = tx.mix(col, tx.hexc('#8C8478'), toes)
        col = self.finish(ctx, col, lid_rim='#2A1C10', ao=0.32, strands=0.08)
        tm = ctx.part == PART_TALON
        if tm.any():
            col[tm] = tx.hexc('#1E1A18')
        return np.clip(col, 0, 1)


SPEC = Owl()
