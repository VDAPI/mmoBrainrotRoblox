"""Red fox (pet_fox): the template pet (owner 2026-12-11). Stylised realism: a young fox's big head and ears, a deep
chest, slim dark-stockinged legs, a long bushy tail with a white tip; amber eyes with lids that blink.
Cosmetics look: base #D9752E, accent #F4EFE0, detail #3A2A24."""

import numpy as np

import texel as tx
from quad import Quad, V, seg_dist


class Fox(Quad):
    ID = 'pet_fox'
    BASE = '#D9752E'
    CREAM = '#F4EFE0'
    DARK = '#3A2A24'
    RUST = '#C2561B'
    LIGHT = '#EC9A55'

    def coat(self, ctx, n1, n2):
        """The orange coat with its white underside, cheeks and the dark tear lines."""
        P, N = ctx.P, ctx.N
        base, cream, dark = tx.hexc(self.BASE), tx.hexc(self.CREAM), tx.hexc(self.DARK)
        col = tx.mix(tx.hexc(self.LIGHT), base, tx.smooth(-0.1, 0.5, N[:, 2]))
        trunk = ctx.w('Hips', 'Spine1', 'Spine2', 'Chest', 'Neck1', 'Neck2', 'Head')
        col = tx.mix(col, tx.hexc(self.RUST), tx.smooth(0.5, 0.95, N[:, 2]) * 0.55 * trunk)
        col = col * (1 + 0.07 * n1)[:, None]
        torso = ctx.w('Hips', 'Spine1', 'Spine2', 'Chest', 'Neck1', 'Neck2', 'ScapL', 'ScapR', 'ThighL', 'ThighR')
        yb = np.clip(P[:, 1], -0.6, 1.0)
        line = np.interp(yb, [-0.6, -0.3, 0.0, 0.25, 0.45, 0.6, 0.75, 1.0],
                         [0.5, 0.52, 0.5, 0.52, 0.64, 0.8, 0.98, 1.1])
        jag = 0.03 * n2
        belly = tx.smooth(0.03, -0.03, P[:, 2] - line + jag) * torso
        throat = tx.smooth(0.25, 0.6, N[:, 1]) * tx.smooth(0.3, 0.55, P[:, 1]) * tx.smooth(1.02, 0.95, P[:, 2] + jag)
        white = np.clip(belly + throat * torso, 0, 1)
        rel = P - self.H
        hd = self.head_mask(ctx)
        mz_line = np.interp(rel[:, 1], [-0.2, 0.0, 0.1, 0.2, 0.3, 0.4], [-0.09, -0.05, -0.03, -0.05, -0.065, -0.07])
        cheek = tx.smooth(0.02, -0.02, rel[:, 2] - mz_line + 0.02 * n2) * tx.smooth(-0.22, -0.12, rel[:, 1])
        white = np.maximum(white, cheek * hd)
        col = tx.mix(col, cream, white)
        for s in (-1, 1):
            a = self.eye_centre(s) + V((-s * 0.028, 0.03, -0.026))
            b = self.H + V((s * 0.045, 0.26, -0.072))
            t, dist = seg_dist(P, a, b)
            col = tx.mix(col, dark, tx.smooth(0.014, 0.005, dist) * (1 - t * 0.75) * hd * 0.7)
        return col, hd

    def ears_paint(self, ctx, col, n2, inner_hex=None, back_hex=None):
        cream, dark = tx.hexc(self.CREAM), tx.hexc(back_hex or self.DARK)
        for s in (-1, 1):
            we, ts, front, core = self.ear_regions(ctx, s, n2)
            back = tx.smooth(0.05, -0.3, front) * tx.smooth(0.15, 0.4, ts)
            rim = tx.smooth(0.35, 0.1, np.abs(front)) * tx.smooth(0.3, 0.55, ts)
            tipd = tx.smooth(0.8, 0.9, ts)
            col = tx.mix(col, dark, we * np.clip(back + rim + tipd, 0, 1))
            inner = tx.smooth(0.25, 0.55, front) * tx.smooth(0.86, 0.7, ts + 0.04 * n2) * core * we
            col = tx.mix(col, tx.mix(tx.hexc(inner_hex or '#E6CDBE'), cream, tx.smooth(0.05, 0.4, ts)), inner)
        return col

    def stockings(self, ctx, col, n2, hexc=None, front_top=0.45, hind_from=0.55):
        dark = tx.hexc(hexc or self.DARK)
        fl = ctx.w('ForeL', 'ForeR', 'WristL', 'WristR', 'PawL', 'PawR')
        for t in ('L', 'R'):
            tf, _ = ctx.along('Fore' + t)
            fl = fl - ctx.w('Fore' + t) * tx.smooth(front_top, front_top - 0.35, tf + 0.1 * n2)
        hl = ctx.w('HockL', 'HockR', 'FootL', 'FootR')
        for t in ('L', 'R'):
            ts, _ = ctx.along('Shin' + t)
            hl = hl + ctx.w('Shin' + t) * tx.smooth(hind_from, hind_from + 0.3, ts + 0.08 * n2)
        col = tx.mix(col, dark, np.clip(fl + hl, 0, 1))
        toes = ctx.w('PawL', 'PawR', 'FootL', 'FootR')
        return col * (1 - 0.2 * toes)[:, None]

    def tail_paint(self, ctx, col, n2, top_hex=None, tip_from=0.8):
        tail = ctx.group('Tail')
        ts, _ = ctx.polyline(self.tail())
        col = tx.mix(col, tx.hexc(top_hex or self.RUST) * 0.85, tail * tx.smooth(0.3, 0.9, ctx.N[:, 2]) * 0.4)
        tip = tx.smooth(tip_from, tip_from + 0.06, ts + 0.03 * n2) * tail
        return tx.mix(col, tx.hexc(self.CREAM), tip)

    def paint(self, ctx):
        n1 = tx.fbm(ctx.P, 3.0, 3)
        n2 = tx.fbm(ctx.P, 18.0, 2, seed=3)
        col, hd = self.coat(ctx, n1, n2)
        col = self.face_lines(ctx, col, hd)
        col = self.ears_paint(ctx, col, n2)
        col = self.stockings(ctx, col, n2)
        col = self.tail_paint(ctx, col, n2)
        return self.finish(ctx, col)


SPEC = Fox()
