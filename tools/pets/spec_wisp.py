"""Wisp (pet_wisp, flies): a little spirit of cold fire: a round glowing body with big glossy navy eyes that blink, a
small smile and a blush, flame hair curling back from the crown with two side licks, stubby flame arms, a wispy tail
below and three ice crystals that orbit it on their own bones. Pale core (#E4F6FF) to sky blue (#9ED8FF) to deep blue
tips (#5A9AC9) with light streaks; the game adds a light and sparkles."""

import numpy as np

import creature as cr
import petkit as pk
import sdf
import texel as tx
from quad import Quad, V, side

PART_MOTE = 3
CENTRE = V((0.0, 0.0, 0.5))


class Wisp(Quad):
    ID = 'pet_wisp'
    BOX = ((-0.62, -0.72, -0.02), (0.62, 0.52, 1.2))
    VOXEL = 0.0062
    TRIS = 12000
    SMOOTH = 8
    SCALE = 1.0
    BODY_BONE = 'Body'
    DETAIL = {'Body': 1.6, 'Crown': 1.2}
    EYE_DETAIL = 2.2
    AO_STEP = 0.02
    ROUGH = 0.3
    SHARP = {}
    H = V((0.0, 0.0, 0.5))
    EYE_R = 0.068
    EYE_AT = (0.105, 0.245, 0.01)
    GAZE = (0.24, 1.0, 0.06)
    EYE_SINK = 0.018
    SOCKET = (0.07, 0.05, 0.072)
    IRIS = ('#2A3C7A', '#141E46', '#0C1230')
    IRIS_DEG = 92
    PUPIL = (0.0001, 0.0001)
    SCLERA = '#141E46'
    CORE = '#E4F6FF'
    BASE = '#9ED8FF'
    DEEP = '#5A9AC9'
    MOTES = ((V((0.46, 0.06, 0.66)), V((0.2, 0.3, 1.0))), (V((-0.44, -0.12, 0.48)), V((-0.3, 0.1, 1.0))),
             (V((0.08, -0.48, 0.3)), V((0.4, -0.2, 1.0))))

    def flame(self):
        return [V((0, -0.04, 0.66)), V((0, -0.16, 0.86)), V((0, -0.33, 1.0)), V((0, -0.52, 1.04))]

    def lick(self, s):
        return V((s * 0.14, -0.02, 0.62)), V((s * 0.28, -0.18, 0.84))

    def arm(self, s):
        return V((s * 0.24, 0.04, 0.42)), V((s * 0.41, 0.13, 0.3))

    def tail(self):
        return [V((0, -0.02, 0.26)), V((0, -0.14, 0.1)), V((0, -0.3, 0.04))]

    def skeleton(self):
        B = cr.Bone
        fl = self.flame()
        tl = self.tail()
        out = [
            B('PetRoot', None, (0, 0, 0), (0, 0.25, 0)),
            B('Body', 'PetRoot', (0, 0, 0.24), CENTRE),
            B('Crown', 'Body', CENTRE, (0, -0.03, 0.66)),
            B('Flame1', 'Crown', fl[0], fl[1]), B('Flame2', 'Flame1', fl[1], fl[2]), B('Flame3', 'Flame2', fl[2], fl[3]),
            B('Tail1', 'Body', tl[0], tl[1]), B('Tail2', 'Tail1', tl[1], tl[2]),
        ]
        for s, t in ((-1, 'L'), (1, 'R')):
            a, b = self.lick(s)
            out.append(B('Lick' + t, 'Crown', a, b))
        for s, t in ((-1, 'L'), (1, 'R')):
            a, b = self.arm(s)
            out.append(B('Arm' + t, 'Body', a, b))
        for s, t in ((-1, 'L'), (1, 'R')):
            c = self.eyeball(s)
            sd = np.cross(self.gaze(s), (0, 0, 1))
            out.append(B('Lid' + t, 'Body', c, c + sd / np.linalg.norm(sd) * 0.05))
        for i, (p, _ax) in enumerate(self.MOTES):
            out.append(B(f'Mote{i + 1}', 'Body', CENTRE, p))
        return out

    def shapes(self, F):
        E, RC, S = sdf.ellipsoid, sdf.round_cone, sdf.sphere
        F.add(E(CENTRE + V((0, 0.0, -0.02)), (0.29, 0.27, 0.29), tag='Body'), k=0.08)
        F.add(E((0, -0.03, 0.62), (0.24, 0.22, 0.2), tag='Crown'), k=0.1)
        fl = self.flame()
        for i, (a, b, ra, rb) in enumerate(zip(fl[:-1], fl[1:], (0.2, 0.13, 0.07), (0.13, 0.07, 0.012))):
            F.add(RC(a, b, ra, rb, tag=f'Flame{i + 1}'), k=0.1 if i == 0 else 0.06)
        side(lambda s: F.add(RC(*self.lick(s), 0.1, 0.012, tag='Lick' + ('L' if s < 0 else 'R')), k=0.06))
        F.add(RC((0, 0.07, 0.72), (0, 0.0, 0.93), 0.085, 0.01, tag='Crown'), k=0.05)
        side(lambda s: F.add(RC(*self.arm(s), 0.075, 0.03, tag='Arm' + ('L' if s < 0 else 'R')), k=0.06))
        tl = self.tail()
        F.add(RC(tl[0], tl[1], 0.17, 0.07, tag='Tail1'), k=0.08)
        F.add(RC(tl[1], tl[2], 0.07, 0.014, tag='Tail2'), k=0.04)
        side(lambda s: F.cut(E(self.eye_centre(s), self.SOCKET, sdf.euler(rz=-s * 14)), k=0.014))

    def extras(self):
        out = []
        for s, t in ((-1, 'L'), (1, 'R')):
            out.append(cr.eye('eye' + t, self.eyeball(s), self.EYE_R, self.gaze(s), 'Body', keep_deg=105.0))
            out.append(cr.lid('lid' + t, self.eyeball(s), self.EYE_R * 1.09, self.gaze(s), 'Lid' + t))
        for i, (p, ax) in enumerate(self.MOTES):
            o = pk.crystal(f'mote{i + 1}', p, ax, 0.11, 0.034, sides=6)
            out.append((o, PART_MOTE, f'Mote{i + 1}', {}))
        return out

    def flame_mask(self, ctx):
        return np.clip(ctx.group('Flame') + ctx.group('Lick') + ctx.group('Tail2'), 0, 1)

    def fur(self, ctx):
        """Smooth glassy skin; soft rising streaks on the flames."""
        body = ctx.part == cr.PART_BODY
        fm = self.flame_mask(ctx)

        def height(p):
            q = np.stack([p[:, 0] * 22, p[:, 1] * 22, (p[:, 2] - p[:, 1]) * 4], axis=1)
            return tx.fbm(q, 1.0, 2) * fm

        n, h = tx.tangent_normals(height, ctx.P, ctx.N, ctx.T, ctx.B, 0.002, 0.004)
        n[~body] = (0, 0, 1)
        ctx.furh = h
        return n

    def paint(self, ctx):
        P, N = ctx.P, ctx.N
        core, base, deep = tx.hexc(self.CORE), tx.hexc(self.BASE), tx.hexc(self.DEEP)
        rel = P - CENTRE
        fm = self.flame_mask(ctx)
        # glow: a pale core facing out, sky blue round the edges and up the flames, deep blue tips with light streaks
        rise = np.clip((P[:, 2] - 0.55) * 1.6 - P[:, 1] * 0.8, 0, 1)
        col = tx.mix(core, base, tx.smooth(0.05, 0.75, rise))
        col = tx.mix(col, deep, tx.smooth(0.55, 1.0, rise) * 0.85)
        facing = tx.smooth(0.2, 0.95, N[:, 1]) * tx.smooth(0.9, 0.5, P[:, 2])
        col = tx.mix(col, tx.hexc('#F6FCFF'), facing * 0.5)
        q = np.stack([P[:, 0] * 18, P[:, 1] * 18, (P[:, 2] - P[:, 1]) * 3.5], axis=1)
        streak = tx.fbm(q, 1.0, 3, seed=4)
        col = tx.mix(col, tx.hexc('#FFFFFF'), tx.smooth(0.25, 0.6, streak) * (0.25 + 0.5 * fm))
        col = tx.mix(col, deep * 0.9, tx.smooth(-0.25, -0.6, streak) * fm * 0.5)
        arms = ctx.group('Arm')
        ta = np.zeros(ctx.n)
        for t in ('L', 'R'):
            tt, _ = ctx.along('Arm' + t)
            ta += ctx.w('Arm' + t) * tx.smooth(0.4, 1.0, tt)
        col = tx.mix(col, base, np.clip(ta, 0, 1) * 0.8 * arms)
        tt, _ = ctx.along('Tail2')
        col = tx.mix(col, base, tx.smooth(0.0, 1.0, tt) * ctx.w('Tail2') * 0.8)
        # face: a small smile and a blush
        hd = np.clip(ctx.w('Body', 'LidL', 'LidR') + (ctx.part == cr.PART_LID), 0, 1) * (rel[:, 1] > 0)
        u = rel[:, 0]
        mz = -0.092 + 9.0 * u ** 2
        smile = tx.smooth(0.009, 0.004, np.abs(rel[:, 2] - mz)) * tx.smooth(0.048, 0.04, np.abs(u)) \
            * tx.smooth(0.6, 0.85, N[:, 1])
        col = tx.mix(col, tx.hexc('#1A2656'), smile * hd)
        for s in (-1, 1):
            d = np.linalg.norm(P - (CENTRE + V((s * 0.17, 0.22, -0.07))), axis=1)
            col = tx.mix(col, tx.hexc('#F0C8F2'), tx.smooth(0.06, 0.02, d) * hd * 0.55)
        # crystals: white hearts, cyan edges
        mm = ctx.part == PART_MOTE
        if mm.any():
            col[mm] = tx.mix(tx.hexc('#FFFFFF'), base, tx.smooth(0.2, 0.9, np.abs(N[mm, 2])))
        col = self.finish(ctx, col, lid_rim='#5A9AC9', ao=0.18, strands=0.0)
        return np.clip(col, 0, 1)

    def head_mask(self, ctx):
        return np.clip(ctx.w('Body', 'LidL', 'LidR') + (ctx.part == cr.PART_LID), 0, 1)


SPEC = Wisp()
