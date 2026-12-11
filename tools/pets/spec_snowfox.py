"""Snow fox (pet_snowfox, the season s1 pet; owner 2026-12-11: its own model, not a recoloured fox): an arctic fox
with a round head, short rounded ears and muzzle, a thick white coat with frost-blue shading, icy eyes, a knitted
frost-blue scarf with an ice crystal pin. Same skeleton as the fox (Data/QuadRigs maps both alike).
Cosmetics look: base #EEF2F6, accent #C9D8E8, detail #2A3040, color2 #9FB8D0."""

import numpy as np

import creature as cr
import petkit as pk
import sdf
import texel as tx
from quad import V, side
from spec_fox import Fox

PART_SCARF = cr.PART_EXTRA
PART_GEM = cr.PART_EXTRA + 1


class SnowFox(Fox):
    ID = 'pet_snowfox'
    BASE = '#F3F6F9'
    CREAM = '#FFFFFF'
    DARK = '#2A3040'
    RUST = '#C9D8E8'
    LIGHT = '#FFFFFF'
    NOSE = (0.0, 0.33, -0.058)
    NOSE_R = 0.033
    EAR_BASE = (0.115, -0.06, 0.112)
    EAR_TIP = (0.185, -0.1, 0.36)
    EAR_R = (0.105, 0.032)
    EAR_FLAT = 0.4
    TAIL_R = [0.085, 0.155, 0.21, 0.22, 0.175, 0.05]
    LEG_R = dict(Fox.LEG_R, arm=(0.094, 0.072), fore=(0.066, 0.048), wrist=(0.048, 0.05),
                 paw=(0.064, 0.08, 0.046), thigh=(0.106, 0.074), shin=(0.068, 0.046), hock=(0.046, 0.05),
                 foot=(0.062, 0.078, 0.045), toe=0.027)
    FUR_DEPTH = 0.0045
    IRIS = ('#D8F6FF', '#3C8CC4', '#16243A')
    PUPIL = (0.22, 0.27)
    SCLERA = '#DDE6EE'
    SCARF = '#4F86C6'
    SCARF_DARK = '#2E5A92'

    def head(self, F):
        super().head(F)
        H = self.H
        # extra fluff: fuller cheeks and a third flare
        side(lambda s: F.add(sdf.ellipsoid(H + V((s * 0.14, -0.03, -0.06)), (0.09, 0.1, 0.09), tag='Head'), k=0.05))


    def torso(self, F):
        super().torso(F)
        # a thick ruff round the neck (above and below the scarf) and a fluffy chest
        F.add(sdf.tufts((0, 0.63, 1.0), (0, 0.55, 0.83), 0.14, 12, 0.05, 0.05, tag='Neck2', tilt=65, seed=5,
                        jitter=0.2), k=0.06)
        F.add(sdf.ellipsoid((0, 0.5, 0.66), (0.16, 0.13, 0.2), sdf.euler(rx=-20), tag='Chest'), k=0.07)
        F.add(sdf.tufts((0, 0.52, 0.56), (0, 0.4, -1), 0.1, 7, 0.045, 0.05, tag='Chest', tilt=40, seed=13,
                        sweep=170, start=95, jitter=0.15), k=0.06)

    def extras(self):
        out = super().extras()
        # the scarf: two flat knitted wraps round the neck, a knot in front, two ends over the chest, an ice pin
        c = V((0, 0.5, 0.85))
        axis = V((0, 0.55, 0.83))
        axis /= np.linalg.norm(axis)
        u = V((1.0, 0, 0))
        w = np.cross(axis, u)  # forward and down: the front of the neck
        for k, (lift, rad, width) in enumerate(((0.0, 0.2, 0.095), (0.055, 0.19, 0.08))):
            ang = np.linspace(0, 2 * np.pi, 41)
            radial = [np.cos(a) * u + np.sin(a) * w for a in ang]
            pts = [c + axis * lift + rad * r for r in radial]
            o = pk.ribbon(f'scarf_wrap{k}', pts, [width] * len(pts), 0.03, radial)
            out.append((o, PART_SCARF, 'Neck1', {}))
        front = c + 0.2 * w
        knot = pk.uv_sphere('scarf_knot', front + V((0.06, 0.01, 0.0)), 0.05, 16, 10, scale=(1.0, 0.75, 1.1))
        out.append((knot, PART_SCARF, 'Neck1', {}))
        p0 = front + V((0.07, 0.015, -0.03))
        end1 = [p0, p0 + V((0.025, 0.035, -0.09)), p0 + V((0.035, 0.045, -0.18)), p0 + V((0.04, 0.045, -0.26))]
        end2 = [p0 + V((-0.01, 0.0, -0.01)), p0 + V((-0.055, 0.04, -0.08)), p0 + V((-0.09, 0.05, -0.15))]
        out.append((pk.ribbon('scarf_end1', end1, [0.085, 0.09, 0.095, 0.1], 0.024, (0, 1, 0.25)), PART_SCARF,
                    'Chest', {}))
        out.append((pk.ribbon('scarf_end2', end2, [0.08, 0.085, 0.09], 0.024, (0, 1, 0.25)), PART_SCARF,
                    'Chest', {}))
        gem = pk.crystal('gem', front + V((0.06, 0.055, 0.005)), (0.1, 0.3, 1.0), 0.1, 0.03)
        out.append((gem, PART_GEM, 'Neck1', {}))
        return out

    def paint(self, ctx):
        P, N = ctx.P, ctx.N
        n1 = tx.fbm(P, 3.0, 3)
        n2 = tx.fbm(P, 18.0, 2, seed=3)
        white = tx.hexc(self.BASE)
        frost = tx.hexc('#C9D8E8')
        blue = tx.hexc('#9FB8D0')
        col = np.tile(white, (ctx.n, 1))
        trunk = ctx.w('Hips', 'Spine1', 'Spine2', 'Chest', 'Neck1', 'Tail1', 'Tail2')
        col = tx.mix(col, frost, tx.smooth(0.6, 0.98, N[:, 2]) * 0.35 * trunk * (0.8 + 0.4 * n1))
        col = col * (1 + 0.025 * n1)[:, None]
        hd = self.head_mask(ctx)
        col = self.face_lines(ctx, col, hd, line='#3A4458', nose='#2A3040', rims=0.75)
        # ears: frost-grey backs, pale pink inside
        for s in (-1, 1):
            we, ts, front, core = self.ear_regions(ctx, s, n2)
            back = tx.smooth(0.05, -0.3, front) * tx.smooth(0.2, 0.6, ts)
            col = tx.mix(col, tx.hexc('#A9B8CB'), we * np.clip(back * 0.8 + tx.smooth(0.85, 0.95, ts) * 0.6, 0, 1))
            inner = tx.smooth(0.25, 0.55, front) * tx.smooth(0.86, 0.7, ts) * core * we
            col = tx.mix(col, tx.hexc('#E9DCE0'), inner * 0.8)
        # frost-blue toes and a frost-blue tail tip
        toes = ctx.w('PawL', 'PawR', 'FootL', 'FootR')
        col = tx.mix(col, frost, toes * 0.6)
        tail = ctx.group('Tail')
        ts, _ = ctx.polyline(self.tail())
        col = tx.mix(col, blue, tx.smooth(0.72, 0.95, ts + 0.04 * n2) * tail * 0.85)
        col = self.finish_snow(ctx, col)
        return col

    def finish_snow(self, ctx, col):
        col = self.finish(ctx, col, lid_rim='#2A3040', ao=0.3, strands=0.05)
        P = ctx.P
        # scarf: knitted rows with darker stripes and white flecks
        sm = ctx.part == PART_SCARF
        if sm.any():
            q = P[sm]
            rows = np.sin((q[:, 2] * 0.8 + q[:, 0] * 0.6 + q[:, 1] * 0.5) * 260) * 0.5 + 0.5
            band = np.sin((q[:, 2] - q[:, 1] * 0.4) * 70) > 0.55
            base = np.where(band[:, None], tx.hexc(self.SCARF_DARK), tx.hexc(self.SCARF))
            base = base * (0.86 + 0.14 * rows)[:, None]
            fleck = tx.vnoise(q * 90) > 0.62
            base = np.where(fleck[:, None], tx.hexc('#EAF4FF'), base)
            ao = (0.75 + 0.25 * ctx.ao[sm])[:, None]
            col[sm] = np.clip(base * ao, 0, 1)
        gm = ctx.part == PART_GEM
        if gm.any():
            q = P[gm]
            facet = tx.vnoise(q * 60) * 0.5 + 0.5
            ice = tx.mix(tx.hexc('#7FD8FF'), tx.hexc('#E8FBFF'), facet)
            top = np.clip(ctx.N[gm][:, 2], 0, 1)
            col[gm] = np.clip(tx.mix(ice, V((1.0, 1.0, 1.0)), top * 0.4), 0, 1)
        return col

    def fur(self, ctx):
        n = super().fur(ctx)
        sm = ctx.part == PART_SCARF
        if sm.any():
            q = ctx.P[sm]

            def knit(p):
                return np.sin((p[:, 2] * 0.8 + p[:, 0] * 0.6 + p[:, 1] * 0.5) * 260)

            nk, _ = tx.tangent_normals(knit, q, ctx.N[sm], ctx.T[sm], ctx.B[sm], 0.0015, 0.0018)
            n[sm] = nk
        return n


SPEC = SnowFox()
