"""Warg Najezdzcy (postac.warg_raider, mountskin_warg_raider): a raider's beast on the way home. Blackened iron bolted over oxblood hide.
Signature, seen past the rider: LOOT, not the same on both sides. On -X a round shield taken from somebody, hung on a chain, split, a piece of
its rim gone; on +X a leather sheath full of taken weapons (axe, sword, spear) that fan out and up beside the rider. Between them iron plates with
spikes on the rump and long torn crimson war strips that stream over the haunches.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I warg_najezdzca.py --variant v3 --out DIR [--only raw,ride | tris | measure | ...] [--fast]

Boards beside those of lew_board.py: `ride` = vN_widoki (with riders), `run` = vN_galop. Saddle, girth, stirrups, collar and apron come from
warg_baza.py; `bar`, `sway`, `claws`, `spline` from warg_kosc.py; `spur` from lew_wojna.py. Crimson is cloth and dyed hide only, dry and matt,
never a splash, a run or a wet edge on the iron (Roblox moderation)."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
import lew_board  # noqa: E402
import warg_baza as B  # noqa: E402
from warg_baza import CX, K, P, ZL, lay_grain, lay_panel, lay_seat_rim, leather, tall_collar  # noqa: E402
from kon_baza import lay_light_rim, lay_link, lay_pads, lay_quilt, lay_tooled  # noqa: E402
from warg_kosc import BoneWarg, spline  # noqa: E402
import lew_wojna as WL  # noqa: E402

IRON, IRON_L, IRON_E, CREASE, SOOT = "#403F42", "#75787D", "#B4B8BC", "#0F0F11", "#1A1918"  # #151515 of Data/Cosmetics is its shade
CRIMSON, BLACK, THREAD = "#691A18", "#1D1A19", "#B99763"  # #7A1414 of Data/Cosmetics; brighter reads as fire or worse
OX, OX_D, OX_RUB = "#54211B", "#3E1814", "#94584A"  # the oxblood hide
HIDE, HIDE_RUB, SEAM = "#2C221D", "#7C5F48", "#A8906A"
SLATE, CHALK, WOOD, BRASS = "#465C6C", "#CBBB94", "#6B4C33", "#94733E"


if "blackiron" not in K.SLOTS:
    K.SLOTS.append("blackiron")
K.SLOT_PROPS["blackiron"] = (0.56, 0.50, 0.0, 0.0)
if "whetted" not in K.SLOTS:
    K.SLOTS.append("whetted")
K.SLOT_PROPS["whetted"] = (0.48, 0.12, 0.0, 0.0)  # the loot's blades: ground steel that keeps its own light tone, a mirror takes the grey of the road


# ---------------------------------------------------------------------------------------------------------- painters
def lay_iron_rim(w=0.05, start=0.0, shine=1.0):
    """The hammered-over edge of a black plate: worn to bare metal in patches, a black crease behind it."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.07), np.random.default_rng(23))
        x = np.minimum(cv.sv, cv.H - cv.sv)
        if not cv.closed:
            x = np.minimum(x, cv.edge)
        x = (x - start) / w
        k = smooth(1.03, 0.97, x)
        rnd = np.sqrt(np.clip(1 - ((np.clip(x, 0, 1) - 0.45) / 0.62) ** 2, 0, 1))
        c = np.broadcast_to(P.hexf(IRON_L), cv.img.shape) * (0.45 + 0.55 * rnd + 0.10 * n)[..., None]
        cv.img = (cv.img * (1 - k[..., None]) + c * k[..., None]).astype(np.float32)
        cv.img = L.mix(cv.img, IRON_E, shine * k * np.exp(-((x - 0.42) / 0.24) ** 2) * np.clip(0.55 + 0.8 * n, 0.05, 0.95))
        cv.img = L.mix(cv.img, CREASE, np.exp(-((x - 1.10) / 0.14) ** 2) * 0.9)
        cv.hgt = np.where(k > 0.5, 1.2 * rnd, cv.hgt) - 1.0 * np.exp(-((x - 1.10) / 0.14) ** 2)
    return f


def iron(seed, layers=(), rim=0.05, start=0.0, dents=1.0, dens=1.0, soot=0.7):
    lay = [WL.lay_forged(seed, col=IRON, dents=dents, soot=soot, scratches=1.2)] + list(layers)
    if rim:
        lay.append(lay_iron_rim(rim, start))
    return dict(kind="cloth", col=IRON, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, density=dens, layers=lay)


def lay_thorn():
    """A forged spike: black at its foot, its four edges and the point ground bright."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), np.random.default_rng(3))
        g = np.abs(np.modf(cv.U * 4 + 0.5)[0] - 0.5) * 2
        cv.img = (np.broadcast_to(P.hexf(IRON_L), cv.img.shape) * (0.66 + 0.12 * n)[..., None]).astype(np.float32)
        cv.img = L.mix(cv.img, SOOT, 0.9 * smooth(0.55, 0.05, cv.V + 0.12 * n))
        cv.img = L.mix(cv.img, "#A9AFB5", np.clip(0.25 * smooth(0.60, 1.0, cv.V) + 0.75 * smooth(0.72, 0.95, g) * smooth(0.1, 0.4, cv.V), 0, 0.95))
    return f


def lay_strip(seed):
    """A war strip: heavy wool with a black woven border, two black bars across it and a pale stitched line: a made thing, never a red shred. Dust of the
    road at its torn end (V 1)."""
    def f(cv):
        r = np.random.default_rng(seed + 90)
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.12), r)
        q = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.03), r)
        cv.mul(1 + 0.07 * n + 0.04 * q)
        # the ring starts at the edge of one face: u -1..1 across either face, 1 = the strip's edge
        u = np.abs(np.modf(cv.U * 2)[0] * 2 - 1)
        k = smooth(0.78, 0.82, u + 0.01 * q)
        for at in (0.55, 0.64):
            k = np.maximum(k, smooth(0.030, 0.024, np.abs(cv.V - at)))
        cv.img = L.mix(cv.img, BLACK, 0.92 * k)
        dash = np.abs(np.modf(cv.sv / 0.055 + 9)[0] - 0.5) < 0.32
        cv.img = L.mix(cv.img, THREAD, dash * smooth(0.055, 0.035, np.abs(u - 0.68)) * np.clip(0.8 + 0.4 * q, 0, 1) * 0.9)
        cv.img = L.mix(cv.img, "#5E4B40", 0.55 * smooth(0.80, 1.0, cv.V + 0.10 * n))
        cv.hgt = cv.hgt + 0.08 * q + 0.5 * k
    return f


def lay_shield():
    """The taken shield, one picture from the front: five boards, halved slate and chalk paint worn to the wood, a black claw mark scraped over it by
    the raider, a split from the broken edge to the boss closed with two iron cramps."""
    def f(cv):
        r = np.random.default_rng(12)
        x, y = cv.su, cv.sv - cv.H / 2
        R = cv.W / 2
        d = np.hypot(x, y)
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.10), r)
        q = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.03), r)
        a = math.radians(14)
        u, v = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
        b = u / (2 * R) * 5 + 0.5
        board = np.floor(b)
        fib = np.sin(u / 0.010 + 4 * n + board * 3) * 0.5 + 0.5
        wood = np.broadcast_to(P.hexf(WOOD), cv.img.shape) * (0.85 + 0.22 * fib + 0.14 * n + 0.10 * np.sin(board * 2.4))[..., None]
        halved = smooth(-0.012, 0.012, v + 0.004 * q)[..., None]
        paint = P.hexf(CHALK) * halved + P.hexf(SLATE) * (1 - halved)
        worn = smooth(0.25, 0.60, 0.8 * n + 0.5 * q + 0.9 * smooth(0.62 * R, 0.98 * R, d) - 0.12 + 0.2 * (fib - 0.5))
        cv.img = (wood * worn[..., None] + paint * (1 + 0.08 * q + 0.06 * n)[..., None] * (1 - worn[..., None])).astype(np.float32)
        cv.hgt = 0.10 * fib - 0.25 * worn
        line = np.abs(b - np.round(b)) * 2 * R / 5
        cv.img = L.mix(cv.img, "#17100B", np.exp(-(line / 0.008) ** 2) * 0.9)
        cv.hgt = cv.hgt - 1.0 * np.exp(-(line / 0.009) ** 2)
        for i in (-1, 0, 1):  # three claw strokes, tapering, soot black
            c = u * 0.80 + v * 0.60 - i * 0.215 * R - 0.05 * np.sin(v * 6)
            t = -u * 0.60 + v * 0.80
            w = 0.046 * R / 0.56 * np.clip(1 - (np.abs(t) / (0.74 * R)) ** 2, 0, 1) ** 0.6
            cv.img = L.mix(cv.img, "#141210", smooth(w, w * 0.72, np.abs(c) + 0.010 * q) * (np.abs(t) < 0.74 * R) * 0.93)
        s = np.clip(d / R, 0, 1)  # the split runs from the bite (angle BITE) to the boss
        e = math.radians(BITE)
        l_, m_ = x * math.sin(e) + y * math.cos(e), x * math.cos(e) - y * math.sin(e)
        w = np.abs(m_ - 0.022 * np.sin(l_ * 21) - 0.010 * np.sign(np.sin(l_ * 55)))
        on = (l_ > 0.12 * R) * smooth(0.05, 0.3, s)
        cv.img = L.mix(cv.img, "#0C0806", smooth(0.024, 0.012, w - 0.020 * s) * on)
        cv.img = L.mix(cv.img, "#C39C68", np.exp(-((w - 0.034 - 0.020 * s) / 0.008) ** 2) * on * 0.8)
        cv.hgt = cv.hgt - 1.5 * smooth(0.024, 0.012, w) * on
        for at in (0.42, 0.66):
            g = np.maximum(np.abs(l_ - at * R) - 0.020, np.abs(m_) - 0.095)
            cv.img = L.mix(cv.img, CREASE, smooth(0.016, 0.0, g) * 0.8)
            cv.img = L.mix(cv.img, IRON_L, smooth(0.003, -0.003, g))
            cv.hgt = cv.hgt + 1.4 * smooth(0.003, -0.003, g)
        cv.img = L.mix(cv.img, "#120D0A", 0.55 * smooth(0.88 * R, 0.99 * R, d))
    return f


def lay_round(rings=(0.62,), bolts=6):
    """An iron round seen from above (boss, chain plate): a groove, bolts round it, a lit crown."""
    def f(cv):
        x, y = cv.su, cv.sv - cv.H / 2
        R = cv.W / 2
        d = np.hypot(x, y) / R
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), np.random.default_rng(4))
        for k in rings:
            cv.img = L.mix(cv.img, CREASE, 0.85 * np.exp(-((d - k) / 0.05) ** 2))
        cv.img = L.mix(cv.img, IRON_E, 0.75 * np.exp(-((d - 0.93) / 0.05) ** 2) * np.clip(0.6 + 0.7 * n, 0, 1) + 0.5 * np.exp(-(d / 0.22) ** 2))
        for i in range(bolts):
            t = 2 * math.pi * (i + 0.5) / bolts
            WL.stud_at(cv, np.hypot(x - math.cos(t) * 0.79 * R, y - math.sin(t) * 0.79 * R), 0.10 * R)
    return f


def lay_axe():
    """An axe head, V 0 the socket .. 1 the edge: black cheeks, a ground bevel, nicks."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.03), np.random.default_rng(44))
        k = smooth(0.52, 0.56, cv.V + 0.02 * n)
        cv.img = L.mix(cv.img, CREASE, np.exp(-((cv.V - 0.52) / 0.018) ** 2) * 0.7)
        cv.img = L.mix(cv.img, "#D3D6D7", k * 0.96)
        cv.img = L.mix(cv.img, "#EDF1F3", smooth(0.90, 0.99, cv.V) * 0.9)
        cv.hgt = cv.hgt * (1 - k) - 0.4 * np.exp(-((cv.V - 0.52) / 0.02) ** 2)
    return f


def lay_wound(step=0.050, dark=0.55):
    """Cord or thong wound round and round."""
    def f(cv):
        t = np.modf(cv.sv / step + cv.U + 9)[0]
        cv.mul(dark + 0.55 * np.sin(np.pi * t))
        cv.hgt = cv.hgt + np.sin(np.pi * t)
    return f


def lay_sheath():
    """The weapon sheath: thick black hide sewn up one side with a coarse thong, a turned lip (V 1)."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), np.random.default_rng(71))
        u = (np.modf(cv.U + 0.25)[0] - 0.5) * cv.W
        cv.img = L.mix(cv.img, "#0E0A08", np.exp(-(u / 0.012) ** 2) * 0.9)
        z = np.abs(np.modf(cv.sv / 0.12)[0] - 0.5) * 2
        k = smooth(0.016, 0.010, np.abs(np.abs(u) - 0.055 * z)) * (np.abs(u) < 0.060)
        cv.img = L.mix(cv.img, THREAD, k * 0.9)
        cv.hgt = cv.hgt + k
        cv.img = L.mix(cv.img, HIDE_RUB, smooth(0.90, 0.95, cv.V) * np.clip(0.6 + 0.6 * n, 0, 1) * 0.8)
        cv.img = L.mix(cv.img, "#0E0A08", np.exp(-((cv.V - 0.885) / 0.014) ** 2) * 0.8)
    return f


def axes_fig(d, at):
    """Tooled into the flap: two crossed bearded axes, one bold picture."""
    for s in (1, -1):
        q = lambda x, y: at(0.5 + s * (x - 0.5), y)  # noqa: E731,B023
        d.line([q(0.14, 0.04), q(0.80, 0.90)], fill=255, width=int(0.055 * at.s))
        d.polygon([q(*p) for p in ((0.66, 0.88), (0.80, 0.70), (0.98, 0.60), (1.06, 0.78), (1.04, 0.98), (0.88, 1.06), (0.84, 0.92))], fill=255)


def axes_cut(d, at):
    d.line([at(0.20, 0.0), at(0.20, 0.0)], fill=255, width=1)


def styles():
    st = B.base_styles()
    none = dict(kind="cloth", weave=0.0, fold_amount=0.0, edge_light=0.0, mottle=0.08)
    riv = WL.lay_rivets
    for k in range(3):
        st["pauld%d" % k] = iron(40 + k, [riv(0.165, 0.18, seed=5 + k, r=0.024)], rim=0.036, start=0.055)
        st["rump%d" % k] = iron(30 + k, [riv(0.150, 0.17, seed=k, r=0.024)], rim=0.036, start=0.055)
    st["breast"] = iron(50, [riv(0.165, 0.20, seed=3, r=0.026)], rim=0.055, start=0.060, dens=1.2)
    st["face"] = iron(53, [riv(0.115, 0.17, "bottom", seed=9, r=0.020)], rim=0.036, start=0.045, dens=1.5)
    st["cantle"] = iron(18, [riv(0.12, 0.15, "top", seed=2, r=0.022)], rim=0.045)
    st["pommel"] = iron(19, rim=0.04)
    st["stirrup"] = iron(20, rim=0.0, dents=0.4)
    st["stirrup"]["layers"].append(WL.lay_edges())
    st["tread"] = iron(21, rim=0.0, dents=0.4)
    st["nail"] = dict(none, col=IRON_L)
    st["claw"] = iron(45, rim=0.0, dents=0.3)
    st["claw"]["layers"].append(L.lay_grad([(0, "#3A3B3F"), (0.6, "#6A6E74"), (1, "#C2C7CC")]))
    st["spike"] = dict(none, col=IRON_L, layers=[lay_thorn()])
    st["break"] = dict(none, col=IRON_L, mottle=0.0, layers=[WL.lay_break()])
    st["iron"] = dict(none, col="#35373B", layers=[lay_link("#202226", "#A2A8AE", 0.17)])
    st["ironbar"] = iron(57, rim=0.0, dents=0.3)
    st["ironbar"]["layers"].append(WL.lay_edges())
    st["round"] = iron(52, [lay_round()], rim=0.0, dents=0.4)
    st["boss"] = iron(58, [lay_round((0.55, 0.86), 8)], rim=0.0, dents=0.6)
    st["axe"] = iron(59, [lay_axe()], rim=0.0, dents=0.7, dens=1.2)
    st["blade"] = dict(none, col="#9AA1A8", layers=[L.lay_grad([(0, "#8C9094"), (0.35, "#CDD0D1"), (1, "#F2F3F1")]), WL.lay_edges()])
    st["brass"] = dict(none, col=BRASS, layers=[L.lay_dents(3, 5, (0.03, 0.07), 0.25), L.lay_edge_wear("#D9BC7C", 0.6, 0.010, 4)])
    st["haft"] = dict(none, col="#94704A", layers=[WL.lay_wood(3)])
    st["shield"] = dict(none, col=WOOD, layers=[lay_shield()])
    st["grip"] = leather("#4A2A20", 61, layers=[lay_wound(0.042)], stitch=False, rub=0.3)
    st["thong"] = leather(HIDE, 50, layers=[lay_light_rim(0.028, HIDE_RUB), L.lay_stitches((0.045,), ends=False, col=SEAM, seed=5)], stitch=False, rub=0.35, rub_col=HIDE_RUB)
    st["sheath"] = leather("#37281F", 62, layers=[lay_grain(0.05, 5, col=HIDE_RUB), lay_sheath()], stitch=False, rub=0.30, rub_col=HIDE_RUB)
    for k in range(3):
        st["war%d" % k] = dict(kind="cloth", col=(CRIMSON, "#75211E", "#5D1816")[k], weave=0.07, weave_period=0.036, mottle=0.03, slub=0.03, fold_amount=0.0, edge_light=0.0, layers=[lay_strip(k)])
    # the oxblood hide over the old harness and the rump: matt grain, pale rubbed edges
    st["zad"] = leather(OX, 51, layers=[lay_grain(0.046, 1, col=OX_RUB), lay_light_rim(0.045, OX_RUB), L.lay_stitches((0.10,), col=SEAM, seed=6)], stitch=False, rub=0.30, rub_col=OX_RUB)
    st["collar"] = leather(OX, 52, layers=[lay_grain(0.046, 2, col=OX_RUB, tall=tall_collar), L.lay_stitches((0.075,), col=SEAM, seed=7)], stitch=False, rub=0.30, rub_col=OX_RUB)
    st["apron"] = leather(OX_D, 53, layers=[lay_grain(seed=3, col=OX_RUB), L.lay_stitches((0.085,), col=SEAM, seed=8)], stitch=False, rub=0.30, rub_col=OX_RUB)
    for sd in (-1, 1):
        st["flap%d" % sd] = leather("#33261F", 3, layers=[
            lay_grain(seed=4, col=HIDE_RUB), L.lay_stitches((0.15,), seed=4, col=SEAM), lay_panel(-sd, col="#241A15", rub="#76583F"),
            lay_tooled(-sd, axes_fig, axes_cut, box=(-0.270, 0.170, 0.30, 0.84), ground="#120D0A", raised="#8E5B3E"), lay_light_rim(col=HIDE_RUB)], stitch=False, rub=0.25)
    st["seat"] = leather("#2E221C", 1, layers=[lay_pads()], rub=0.40, rub_col=HIDE_RUB)
    st["padded"] = leather("#2E221C", 2, layers=[lay_quilt()], rub_col=HIDE_RUB)
    st["seatrim"] = leather("#241A15", 6, layers=[lay_seat_rim(HIDE_RUB)], stitch=False, rub=0.0)
    return st


# ---------------------------------------------------------------------------------------------------------- the set
BITE = 62  # where the shield's rim is broken off, degrees from its top toward its outer side (seen on its face)


class RaiderWarg(BoneWarg):
    def __init__(self, variant):
        super().__init__(variant)
        self.seats = {}
        m = self.st.m
        # the head from above and from the sides: rays from a line inside the skull
        nv, nu = 40, 60
        s, a = np.linspace(0, 1, nv), np.radians(np.linspace(-130, 130, nu))
        line = V(CX, 3.72, -3.72) + s[:, None] * V(0, 0.13, 1.60)
        d = np.stack([np.broadcast_to(np.sin(a), (nv, nu)), np.broadcast_to(np.cos(a), (nv, nu)), np.zeros((nv, nu))], -1)
        on = self.main & (m.vgroup == "head") & (m.pos[:, 2] < -1.9)
        self.brow = L.Shell(m, L.face_mask(m, on), np.repeat(line[:, None], nu, 1), d, soft=0.9)

    spur = WL.WarLion.spur

    def fc(self, z, deg, off=0.0):
        """The head at z, `deg` from its top (+ to +X)."""
        z, deg = np.broadcast_arrays(np.asarray(z, float), np.asarray(deg, float))
        v, u = (z + 3.72) / 1.60, (deg + 130) / 260
        return self.brow.at(v, u, off), self.brow.n(v, u)

    def chainrun(self, name, path, bind, a=0.085, b=0.052, wire=0.017, part="Lancuchy"):
        """Real links along a path, every second one turned. bind: a weight function, or None = each link on the yoke skin under it."""
        path = np.asarray(path, float)
        ln = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
        n = max(2, int(round((ln - 2 * wire) / (2 * (a - wire)))))
        q = spline(path, n + 1)
        for i in range(n):
            p, d = (q[i] + q[i + 1]) / 2, unit(q[i + 1] - q[i])
            o = unit(np.cross(d, V(0, 0, 1) if abs(d[2]) < 0.8 else V(0, 1, 0)))
            f = np.cross(d, o)
            face = o * 0.75 + f * (0.66 if i % 2 else -0.66)
            self.link(f"link{name}{i}", p, d, face, a, b, wire, bind or self.rigid(p, self.yoke_skin, 40), part, m=8)

    def strap(self, name, path, out, half, bind, part, style="thong", thick=0.030):
        """A leather strap along a path; out = its outward side per point."""
        path = np.asarray(path, float)
        out = np.broadcast_to(np.asarray(out, float), path.shape)
        d = unit(np.gradient(path, axis=0))
        x = unit(np.cross(d, out))
        self.st.plate(name, np.array([path - x * half, path + x * half]), "wax", style, bind, part, np.stack([unit(np.cross(x, d)) * np.sign((np.cross(x, d) * out).sum(1))[:, None]] * 2),
                      thick=thick, sides="tb", dens=1.0, share=style if style == "thong" else None)
        self.st.pieces[-1].turned = np.ones(self.st.pieces[-1].turned.shape, bool)

    def rag(self, name, path, broad, w, style, bind, part="Pasy", thick=0.017, seed=0):
        """A torn strip of cloth with two real sides: a flat closed band, its end torn on the slant. broad = the way of its width per point."""
        path = np.asarray(path, float)
        n = len(path)
        broad = np.broadcast_to(np.asarray(broad, float), path.shape)
        w = np.broadcast_to(np.asarray(w, float), n)
        d = unit(np.gradient(path, axis=0))
        r = np.random.default_rng(seed + 300)
        rows = []
        for i in range(n):
            x = unit(broad[i] - d[i] * (broad[i] @ d[i]))
            y = np.cross(d[i], x)
            c = 0.018 * math.sin(8 * i / (n - 1) + seed)  # a soft trough down its middle
            rows.append([path[i] + x * w[i] * a + y * (c * (abs(a) < 0.5) + h * thick) for a, h in ((-1, 1), (0, 1), (1, 1), (1, -1), (0, -1), (-1, -1))])
        rows = np.array(rows)

        def whole(pos, at=bind):
            """Each row of the band moves as one, and evenly from the root to the end: weights read point by point let the leg fold one face
            through the other."""
            pos, w, u = np.asarray(pos, float), at(path), np.linspace(0, 1, n)[:, None]
            w = w[:1] * (1 - 0.8 * u) + w[-3:].mean(0) * 0.8 * u
            return w[np.linalg.norm(pos[:, None] - path[None], axis=2).argmin(1)]
        for a, dn in ((0, r.uniform(0.02, 0.14)), (1, r.uniform(-0.16, -0.05)), (2, r.uniform(0.0, 0.12))):  # torn: two tongues, a tear between them
            for j in (a, 5 - a):
                rows[-1, j] += d[-1] * dn
        # U: 0.25 and 0.75 = the middles of the two faces
        self.st.grid(name, rows, "canvas", style, whole, part, closed=True, uv="norm", share=style, dens=1.0, caps=(rows[0].mean(0), rows[-1].mean(0)))  # (closed at both ends: its volume tells the outer side; no `tube_path`, a band this thin has no middle to look from)

    # ------------------------------------------------------------------------------------------------ the rump
    def crupper(self):
        super().crupper()
        for p in self.st.pieces:
            if p.name.startswith("hide"):
                p.slot = "wax"

    # start along the croup, length, from (degrees of t) inner to outer edge
    RUMP = ((0.02, 0.32, 0.085, 0.66), (0.27, 0.32, 0.080, 0.70), (0.51, 0.30, 0.075, 0.66))

    def plates(self):
        """Two files of black plates down the rump, the spine left free between them; each lies over the next one behind it, its outer rear corner
        drawn out to a point, one spike bolted on it. Odd ends: one is bent up, one has lost its spike."""
        for sd in (-1, 1):
            for k, (v0, ln, t0, t1) in enumerate(self.RUMP):
                q = np.linspace(0, 1, 8)
                rows, nn = [], []
                for a, off in ((1.0, 0.150), (0.5, 0.125), (0.0, 0.075)):
                    v = v0 + ln * a + a * (0.075 * smooth(0.35, 0.80, q) - 0.10 * smooth(0.80, 1.0, q) - 0.05 * smooth(0.2, 0.0, q))
                    o = off + 0.030 * np.sin(np.pi * q) + (0.12 * smooth(0.7, 1, q) * a if (sd, k) == (1, 2) else 0)
                    p, n = self.cr(v, (t0 + (t1 - t0) * q) * sd, o)
                    rows.append(p)
                    nn.append(n)
                rows, nn = np.array(rows), np.array(nn)
                self.st.plate(f"rump{sd}{k}", rows[:, ::sd], "warsteel", "rump%d" % k, self.b_croup, "Zad", nn[:, ::sd], thick=0.055, roll=0.010, sides="blr", dens=1.05, share="rump%d" % k)
                p, n = self.cr(v0 + ln * 0.66, (t0 + (t1 - t0) * 0.80) * sd, 0.14)
                back = unit(self.cr(v0 + ln, (t0 + (t1 - t0) * 0.80) * sd, 0.14)[0] - p)
                self.spur(f"r{sd}{k}", p, n + back * (0.95, 0.60, 0.80)[k] + V(sd * 0.50, 0, 0), (0.30, 0.42, 0.18 if sd < 0 else 0.26)[k], (0.105, 0.110, 0.095)[k], self.rigid(p, self.croup_skin), f"rump{sd}{k}",
                          up=back, snap=(sd, k) == (-1, 0), bend=0.16 if (sd, k) == (1, 1) else 0.0)

    # the strips: place along the croup, t of the root, length, half width, how far out / back its end flies, colour
    WAR = ((0.08, 0.80, 1.04, 0.245, 0.32, 0.30, 0), (0.39, 0.79, 1.28, 0.260, 0.44, 0.46, 1), (0.72, 0.58, 1.18, 0.235, 0.44, 0.62, 2))

    def strips(self):
        """Three long broad war strips a side, sewn under the hem of the hide; they turn from the flank to the wind and 30 degrees on toward the side, so
        they are broad for the player behind and for one who looks from aside."""
        r = np.random.default_rng(14)
        for sd in (-1, 1):
            for i, (v, t, ln, w, ox, oz, c) in enumerate(self.WAR):
                if sd > 0:
                    ln *= (1.08, 0.86, 1.12)[i]
                p, n = self.cr(v, t * sd, 0.085)
                s = np.linspace(0, 1, 12)  # (rows this close: with a stronger twist between two rows one face of the band cuts through the other)
                wob = 0.05 * np.sin(s * 5 + i * 1.7 + sd) * s
                path = np.array([p + V(sd * (ox * u ** 1.2 + 0.03 * math.sin(u * math.pi) + b), -ln * u, oz * u ** 1.6 + b) for u, b in zip(s, wob)])
                k = smooth(-0.1, 0.95, s)[:, None]
                broad = V(0, 0, -1) * (1 - k) + V(sd * 0.87, 0.1, -0.50) * k
                self.rag(f"war{sd}{i}", path, broad, w * (0.85 + 0.25 * s) * r.uniform(0.92, 1.08), "war%d" % c, L.surface_bind(self.st, self.croup_skin, 60), seed=i + 10 * (sd > 0))

    # ------------------------------------------------------------------------------------------------ the loot
    SHIELD = V(-1.84, 2.27, 1.64), V(-0.36, 0.36, 0.86), 0.78  # its middle, where its face looks, radius

    def shield(self):
        """A round shield of boards with an iron rim: a piece of the rim side is gone (`BITE`), the rim stands open there with one end bent out. It hangs
        by its own arm strap on a chain from the cantle, and a second strap holds it to the rump."""
        st, b = self.st, self.b_cage
        c, n, R = self.SHIELD
        n = unit(n)
        u = unit(V(0.10, 1, 0) - n * (V(0.10, 1, 0) @ n))
        x = np.cross(n, u)  # to the outer side
        x = x * np.sign(x[0] * c[0])
        N = 28
        g = np.arange(N) * 2 * math.pi / N
        e = np.degrees(np.angle(np.exp(1j * (g - math.radians(BITE)))))
        cut = np.interp(np.abs(e), (0, 8, 16, 24, 26), (0.70, 0.80, 0.78, 0.93, 1.0))
        cut = np.where(np.abs(e) < 25, cut + 0.05 * np.sin(np.arange(N) * 2.6), 1.0)
        way = np.outer(np.sin(g), x) + np.outer(np.cos(g), u)
        bulge = lambda k: 0.115 * (1 - k ** 2)  # noqa: E731
        S = ((0.20, -0.045, 1), (0.62, -0.045, 1), (1.0, -0.045, 1), (1.0, 0.0, 1), (0.62, 0.0, 1), (0.20, 0.0, 1))
        rows, disc = [], []
        for k, o, _ in S:
            q = np.minimum(k, cut) if k > 0.9 else k * np.minimum(1, cut + 0.12) if k > 0.5 else np.full(N, k)
            rows.append([c + way[i] * R * q[i] + n * (bulge(q[i]) + o) for i in range(N)])
            disc.append([(math.sin(g[i]) * q[i], math.cos(g[i]) * q[i]) for i in range(N)])
        p = st.grid("shieldface", np.array(rows), "wood" if "wood" in K.SLOTS else "wax", "shield", b, "Tarcza", closed=True, uv="norm", inside=c - n * 0.02, dens=1.25, caps=(c + n * 0.06, None))
        p.tube_path = None
        p.disc = disc
        p.W = p.H = 2 * R
        # the rim, open at the bite; one end sprung outward
        k = np.array([i for i in np.argsort((e + 360) % 360) if abs(e[i]) >= 24])
        arc = np.array([c + way[i] * R * 1.0 + n * (bulge(1) - 0.020) for i in k])
        arc[-1] += way[k[-1]] * 0.09 + n * 0.10
        arc[-2] += way[k[-2]] * 0.02 + n * 0.02
        st.tube("shieldrim", arc, 0.054, "warsteel", "ironbar", b, "Tarcza", sides=5)
        self.disc("shieldboss", c + n * (bulge(0) - 0.045), n, 0.205, "boss", b, "Tarcza", dome=0.125, th=0.03)
        st.pieces[-1].slot = "warsteel"
        # how it hangs: chain from the cantle's corner to the rim, a strap from the arm grip to the rump
        top = c + u * R * 0.93 + x * -0.12 - n * 0.02
        a = V(-0.52, 3.60, 1.10)
        self.disc("ringl", a + V(-0.02, 0, 0.02), V(-0.6, 0.35, 0.7), 0.085, "round", self.b_saddle, "Lancuchy", dome=0.03, th=0.03)
        st.pieces[-1].share, st.pieces[-1].slot = "round", "warsteel"

        def bind(pos):
            k = np.clip((pos - a) @ (top - a) / ((top - a) @ (top - a)), 0, 1)[:, None]
            return self.b_saddle(pos) * (1 - k) + b(pos) * k
        self.chainrun("s", [a, (a + top) / 2 + V(-0.05, -0.14, 0.03), top + V(0, 0.03, 0)], bind, a=0.095, b=0.058, wire=0.019)
        q, m = self.cr(0.45, -0.60, 0.13)
        w = c - n * 0.07 + V(0, 0.1, 0)
        self.strap("holdl", [q + V(0.10, 0.10, 0), q + m * 0.06, (q + w) / 2 + V(0, 0.05, 0), w, w - u * 0.24], np.array([m, m, unit(u + m * 0.3), -n, -n]), 0.058, b, "Tarcza")

    HOLD, HOLD_D = V(1.32, 2.16, 1.20), unit(V(0.46, 0.84, 0.20))  # the sheath's foot and its axis (+X side)
    # weapon: its foot from the sheath's axis (outward, along the animal), its own direction
    HEAD = 1.45  # the axe head and the spear point against life size: they have to read at 35 studs
    AXE, SWORD, SPEAR = unit(V(0.58, 0.81, 0.05)), unit(V(0.40, 0.40, 0.82)), unit(V(0.40, 0.92, 0.00))
    CAM = unit(V(0.15, 0.57, 0.80))  # where the player looks from: the axe cheek and the spear blade are turned square to it

    def sheath(self):
        """A stiff leather sheath on two straps from the saddle, mouth up and back; the weapons stand in it with their heads out."""
        st, b = self.st, self.b_cage
        o, d = self.HOLD, self.HOLD_D
        x = unit(V(1, 0, 0) - d * d[0])
        y = np.cross(d, x)
        y = y * np.sign(y[2])
        t = np.linspace(0, 2 * math.pi, 9)[:-1]
        S = ((-0.02, 0.05, 0.08), (0.05, 0.095, 0.15), (0.45, 0.125, 0.205), (0.86, 0.150, 0.250), (0.90, 0.168, 0.270), (0.93, 0.150, 0.250), (0.80, 0.115, 0.210))
        rows = [[o + d * a + x * math.cos(k) * rx + y * math.sin(k) * ry for k in t] for a, rx, ry in S]
        p = st.grid("sheath", np.array(rows), "wax", "sheath", b, "Bron", closed=True, uv="norm", dens=1.1, caps=(o - d * 0.03, o + d * 0.72))
        p.tube_path = [L.vec(o + d * a) for a in (-0.02, 0.05, 0.45, 0.80, 0.88, 0.95, 0.60)]
        for j, a in enumerate((0.20, 0.62)):  # the two straps that go round it and up under the plates
            rx, ry = np.interp(a, (0.05, 0.45, 0.86), (0.095, 0.125, 0.150)) + 0.022, np.interp(a, (0.05, 0.45, 0.86), (0.15, 0.205, 0.25)) + 0.022
            rows = [[o + d * (a + h) + x * math.cos(k) * (rx + z) + y * math.sin(k) * (ry + z) for k in t] for h, z in ((-0.055, -0.02), (-0.050, 0.008), (0.050, 0.008), (0.055, -0.02))]
            st.grid(f"band{j}", np.array(rows), "wax", "thong", b, "Bron", closed=True, uv="norm", inside=o + d * a, share="band", dens=1.0)
            self.buckle(f"bandb{j}", o + d * a + x * (rx + 0.010), x, d, 0.15, b, "Bron")
            q, m = self.cr((0.10, 0.34)[j], (0.70, 0.52)[j], 0.13)
            w = o + d * a - x * rx * 0.7 + V(0, 0.02, 0)
            self.strap(f"holdr{j}", [q + m * -0.02 + V(-0.10, 0.14, 0), q + m * 0.03, (q + w) / 2 + V(0.02, 0.05, 0), w], np.array([m, m, unit(m + V(0, 1, 0)), V(0, 1, 0.2)]), 0.050, b, "Bron")
        mouth = o + d * 0.82

        # -- the axe: long haft, a broad bearded head whose edge looks outward and back
        a = self.AXE
        f = mouth + x * 0.075 - y * 0.12
        self.bar("axehaft", [f - a * 0.12, f + a * 0.30, f + a * 0.90, f + a * 1.32], 0.054, 0.046, "wax", "haft", b, "Bron", y, sides=6)
        h = f + a * 1.00
        e = unit(np.cross(a, self.CAM))  # to the edge; its cheek faces the player behind, straight on and from 22 degrees aside
        s = np.cross(a, e)
        g = self.HEAD
        rows = []
        for z, hi, lo, th in ((-0.110, 0.110, -0.120, 0.058), (0.06, 0.105, -0.115, 0.066), (0.17, 0.125, -0.170, 0.044), (0.30, 0.230, -0.350, 0.028), (0.38, 0.300, -0.480, 0.015), (0.41, 0.325, -0.505, 0.002)):
            z, hi, lo, th = z * g, hi * g, lo * g, th * 1.25
            bow = 0.045 * g * (z > 0.3 * g)
            mid = (hi + lo) / 2
            rows.append([h + e * (z - bow) + a * hi + s * th, h + e * (z + bow) + a * mid + s * th, h + e * (z - bow) + a * lo + s * th,
                         h + e * (z - bow) + a * lo - s * th, h + e * (z + bow) + a * mid - s * th, h + e * (z - bow) + a * hi - s * th])
        rows = np.array(rows)
        st.grid("axehead", rows, "warsteel", "axe", b, "Bron", closed=True, uv="norm", inside=h + e * 0.12 * g, caps=(rows[0].mean(0), None))
        st.pieces[-1].flat = True
        self.bar("axewrap", [f + a * 0.54, f + a * 0.69], 0.072, 0.064, "wax", "grip", b, "Bron", y, sides=6, share="wrap", caps=False)

        # -- a knight's sword, hilt up: the one bit of brass
        a = self.SWORD
        f = mouth + x * 0.10 + y * 0.10
        self.bar("swordblade", [f - a * 0.15, f + a * 0.28], 0.055, 0.016, "warsteel", "blade", b, "Bron", x, sides=4, caps=False)
        h = f + a * 0.28
        w = unit(V(0.45, 0.9, 0) - a * (V(0.45, 0.9, 0) @ a))
        self.bar("swordguard", [h - w * 0.28 + a * 0.06, h - w * 0.15, h, h + w * 0.15, h + w * 0.28 + a * 0.06], (0.044, 0.034, 0.050, 0.034, 0.044), (0.040, 0.034, 0.050, 0.034, 0.040), "brassp", "brass", b, "Bron", a, sides=6)
        self.bar("swordgrip", [h + a * 0.03, h + a * 0.19, h + a * 0.36], (0.042, 0.050, 0.040), (0.038, 0.044, 0.038), "wax", "grip", b, "Bron", w, sides=6, share="wrap", caps=False)
        self.bar("swordpommel", [h + a * 0.34, h + a * 0.39, h + a * 0.48, h + a * 0.53], (0.040, 0.085, 0.085, 0.040), (0.038, 0.070, 0.070, 0.038), "brassp", "brass", b, "Bron", w, sides=6, share="pommelb")

        # -- a boar spear: leaf head, two lugs, a crimson rag under it
        a = self.SPEAR
        f = mouth + x * 0.02 - y * 0.02
        self.bar("spearhaft", [f - a * 0.12, f + a * 0.8, f + a * 1.47], 0.050, 0.050, "wax", "haft", b, "Bron", x, sides=6, share="haft2")
        h = f + a * 1.45
        w = unit(np.cross(a, self.CAM))
        self.bar("spearsocket", [h - a * 0.10, h + a * 0.10], (0.075, 0.064), (0.072, 0.058), "warsteel", "ironbar", b, "Bron", w, sides=6, share="socket", caps=False)
        self.bar("spearlug", [h - w * 0.27 + a * 0.08, h, h + w * 0.27 + a * 0.08], (0.028, 0.050, 0.028), (0.026, 0.042, 0.026), "warsteel", "ironbar", b, "Bron", a, sides=4, share="lug")
        self.bar("spearhead", [h + a * 0.08, h + a * 0.26, h + a * 0.44, h + a * 0.77, h + a * 1.09], (0.050, 0.210, 0.225, 0.130, 0.012), (0.040, 0.052, 0.052, 0.036, 0.008), "warsteel", "blade", b, "Bron", w, sides=4)
        st.pieces[-1].flat = True
        k = np.linspace(0, 1, 9)
        path = np.array([h - a * 0.14 + V(-0.05 - 0.20 * u, -0.08 * u - 0.28 * u ** 2, 0.05 + 0.26 * u) for u in k])
        self.rag("warspear", path, np.array([V(0, 1, 0) * (1 - u) + V(0.8, 0.5, -0.2) * u for u in k]), 0.095 + 0.03 * k, "war1", b, seed=31)

    # ------------------------------------------------------------------------------------------------ shoulders, chest, head
    # top, lower edge, z from .. to
    PAULD = ((3.66, 3.13, -1.80, -1.235), (3.30, 2.73, -1.93, -1.240), (2.90, 2.30, -1.99, -1.430))

    def pauldrons(self):
        """Three black plates a shoulder, the upper over the lower, each cut to one point below, one great spike on the top one."""
        for sd in (-1, 1):
            q = np.linspace(-1, 1, 9)
            for k, (yt, yl, z0, z1) in enumerate(self.PAULD):
                z = (z0 + z1) / 2 + (z1 - z0) / 2 * q
                tooth = np.array([0.11, 0.05, 0.02, -0.03, -0.09, -0.02, 0.03, 0.05, 0.12])  # one hand-cut point
                rows = []
                for a, off in ((0.0, 0.150), (0.5, 0.150), (1.0, 0.075)):
                    y = yl + (yt - 0.10 * q ** 2 - yl) * a + (1 - a) * tooth * 1.1
                    back = (k == 2) * (1 - a) * smooth(-0.6, 1.0, q)  # the lowest plate's rear corner is cut away: the rider's toe comes there in the gallop
                    p, _ = self.sh(sd, y + 0.07 * back, z - 0.17 * back, off + 0.030 * (k == 2) + 0.03 * (k == 0))
                    x = np.polyval(np.polyfit(q, p[:, 0] * sd, 2), q)
                    p[:, 0] = sd * (x + 0.8 * max(0, (p[:, 0] * sd - x).max()))
                    rows.append(p)
                rows = np.array(rows)
                rows[0, :, 0] = sd * np.maximum(rows[0, :, 0] * sd, rows[1, :, 0] * sd - 0.02)
                nn = L.grid_normals(rows, V(sd, 0.2, 0))
                wt = self.sway(sd, 0.0, k)
                b = lambda pos, wt=wt: np.repeat(wt[None], len(pos), 0)  # noqa: E731
                b.keep = self.shoulder_skin
                self.st.plate(f"lame{sd}{k}", rows[:, ::-sd], "warsteel", "pauld%d" % k, b, "Naramienniki", nn[:, ::-sd], thick=0.055, roll=0.012, sides="tblr", dens=1.1)
                for j, (i, h, r) in enumerate((((4, 0.64, 0.170),), (), ())[k]):
                    p, m = rows[1, i] * 0.8 + rows[0, i] * 0.2, nn[1, i]
                    self.spur(f"s{sd}{k}{j}", p, m + V(0, 0.55, -0.12), h, r, b, f"lame{sd}{k}", bend=-0.16 if (sd, k, j) == (-1, 1, 0) else 0.0)

    def breast(self):
        """The ram: a bevelled plate low on the chest with a keel, one long spike and four short ones; a heavy chain from shoulder to shoulder under it."""
        b = self.rigid(self.yk(0.05, 180)[0], self.yoke_skin, 60)
        t = np.linspace(-1, 1, 11)
        q = np.abs(t)
        f = 180 - 50 * t  # (from +X to -X)
        f = np.where(f > 180, f - 360, f)
        lo = -0.30 + 0.30 * q ** 1.5 + 0.03 * np.cos(q * 14)
        hi = 0.26 + 0.05 * np.cos(q * np.pi)
        rows, nn = [], []
        for a, o in ((0, 0.125), (0.45, 0.170), (1, 0.125)):
            p, n = self.yk(lo + (hi - lo) * a, f, o + 0.075 * np.exp(-(q / 0.22) ** 2))
            rows.append(p)
            nn.append(n)
        rows, nn = np.array(rows), np.array(nn)
        self.st.plate("bossbreast", rows, "warsteel", "breast", b, "Napiersnik", nn, thick=0.065, roll=0.012, dens=1.2)
        for j, (i, h, r) in enumerate(((5, 0.50, 0.120), (3, 0.30, 0.090), (7, 0.30, 0.090), (1, 0.22, 0.075), (9, 0.22, 0.075))):
            p, n = rows[1, i], nn[1, i]
            self.spur(f"b{j}", p, n + V(0, 0.18, -0.25), h, r, b, "bossbreast", up=V(0, 1, 0))
        g = np.linspace(135, 225, 13)
        u = np.linspace(-1, 1, 13)
        path, _ = self.yk(-0.16, np.where(g > 180, g - 360, g), 0.13)
        path = path + V(0, -1, 0) * (0.14 * (1 - u ** 2))[:, None] + V(0, 0, -0.06)
        self.chainrun("b", path, None, a=0.105, b=0.064, wire=0.021)
        for i, k in enumerate((0, -1)):
            p = path[k]
            self.disc(f"ringb{i}", p, unit(p - V(CX, p[1], -1.3)), 0.105, "round", self.rigid(p, self.yoke_skin, 40), "Lancuchy", dome=0.035, th=0.035)
            self.st.pieces[-1].share, self.st.pieces[-1].slot = "round", "warsteel"

    def mask(self):
        """A black browplate: a nose piece, a broad brow over the eyes, a tongue between the ears, three blades in a row down the middle. A strap from its
        corners goes behind the jaw. Eyes and ears are free."""
        st, b = self.st, self.b_head
        z = np.array([-3.56, -3.38, -3.18, -3.04, -2.92, -2.80, -2.62, -2.40])
        w = np.array([12, 22, 24, 36, 60, 58, 30, 22], float)
        t = np.linspace(-1, 1, 9)
        P0, N = self.fc(z[:, None] - 0.05 * np.abs(t)[None] ** 2 * (w > 40)[:, None], w[:, None] * t[None], 0.050)
        P0 = P0 + N * (0.035 * np.exp(-(t / 0.3) ** 2))[None, :, None]
        st.plate("mask", P0, "warsteel", "face", b, "Maska", N, thick=0.045, roll=0.010, dens=1.5)
        for j, (zz, h, r) in enumerate(((-3.02, 0.30, 0.080), (-2.76, 0.44, 0.095), (-2.48, 0.36, 0.085))):
            p, n = self.fc(zz, 0.0, 0.08)
            self.spur(f"m{j}", p, n + V(0, 0.5, 0.45), h, r, b, "mask", part="Maska", up=V(0, 0, 1))
        for sd in (-1, 1):
            p, n = self.fc(np.linspace(-2.84, -2.60, 5), np.linspace(56, 116, 5) * sd, 0.045)
            self.strap(f"cheek{sd}", p, n, 0.052, b, "Maska")
            self.disc(f"cheekb{sd}", p[0] + n[0] * 0.035, n[0], 0.075, "round", b, "Maska", dome=0.03, th=0.03)
            st.pieces[-1].share, st.pieces[-1].slot = "round", "warsteel"

    def fitted(self, baked, frames):
        """The fit moved single plates: a shoulder moves outward as one; then every spike goes back on its finished plate with that very spot's weights."""
        b, names = baked, [p.name for p in self.st.pieces]
        for sd in (-1, 1):
            on = [b.piece == names.index(f"lame{sd}{k}") for k in range(3)]
            out = [float(np.clip((b.rest[q] - self.start[q]).mean(0)[0] * sd, 0, 0.10)) for q in on]
            for k, q in enumerate(on):
                b.rest[q] = self.start[q] + V(sd * max(out[k:]), 0, 0)
            print("shoulder", sd, [round(x, 3) for x in out])
        me = b.ob.data
        me.calc_loop_triangles()
        tri = np.array([tuple(q.vertices) for q in me.loop_triangles])
        for n, (host, p, d) in self.seats.items():
            T = tri[(b.piece[tri[:, 0]] == names.index(host)) & ~b.turned[tri].any(1)]
            bv = L.BVHTree.FromPolygons(b.rest.tolist(), T.tolist())
            at, _, i, _ = bv.ray_cast(L.Vector((p + d * 0.5).tolist()), L.Vector((-d).tolist()), 1.2)
            if at is None:
                at, _, i, _ = bv.find_nearest(L.Vector(p.tolist()))
            k = np.nonzero(b.piece == names.index(n))[0]
            b.rest[k] += np.array(at) - p
            w = 1 / (np.linalg.norm(b.rest[T[i]] - np.array(at), axis=1) + 1e-3)
            b.W[k] = (b.W[T[i]] * (w / w.sum())[:, None]).sum(0)
        L.set_points(b.ob, b.rest)
        b.sharpen(b.ob.data)

    def signature(self):
        self.shield()
        self.sheath()
        self.crupper()
        self.plates()
        self.strips()
        self.pauldrons()
        self.breast()
        self.mask()
        self.claws()

    def build(self):
        st = B.WargSet.build(self)
        for p in st.pieces:
            if p.style in ("cantle", "pommel", "tread", "stirrup", "claw"):
                p.slot = "warsteel"
            elif p.slot in ("hide", "sinew", "horn", "wood"):
                p.slot = "wax"
            if p.name.startswith(("axehead", "swordblade", "spearhead")):
                p.slot = "whetted"
            elif p.slot == "warsteel":
                p.slot = "blackiron"  # (his own gear is burnt black in oil; the loot is bright)
        return st


NOT_WORN = ("Tarcza", "Bron", "Pasy", "Lancuchy", "Kolce", "Maska", "Strzemiona", "Pazury", "Napiersnik")  # (the fit would push the whole ram off the chest)
lew_board.NOT_WORN = NOT_WORN + lew_board.NOT_WORN
CLOSE = [("lup: tarcza", 205, 16, (-1.6, 2.6, 1.5), 2.8), ("lup: bron", 160, 20, (2.0, 3.4, 1.3), 3.8), ("zad z tylu", 180, 34, (0, 3.0, 1.3), 4.2), ("naramiennik", 70, 10, (0.9, 2.95, -1.5), 2.3),
         ("siodlo i strzemie", 90, 14, (0.6, 3.1, 0.1), 2.8), ("napiersnik i lancuch", 14, 2, (0, 2.5, -2.2), 2.4), ("czolo", 36, 16, (0, 4.3, -2.9), 2.0), ("pasy", 110, 8, (1.0, 2.2, 1.4), 2.6)]


def rides(h, baked, paths, a, frames, info, plain=lew_board.run):
    """The boards of lew_board.py and three with a rider: `ride` (vN_widoki), `run` (vN_galop); the player's camera is named as the order asks."""
    W, LB = lew_board.W, lew_board.LB
    make, bodies = W.body, []
    W.body = lambda *k: bodies[0] if bodies else bodies.append(make(*k)) or bodies[0]  # (one warg in the scene, not two)
    plain(h, baked, paths, a, frames, info)
    only = set(a.only.split(",")) if a.only else {"ride", "run"}
    f = lambda n: os.path.join(a.out, f"{a.variant}_{n}.png")  # noqa: E731
    if os.path.exists(f("kamera_gracza")):
        os.replace(f("kamera_gracza"), f("kamera_gry"))
    if not only & {"ride", "run"}:
        return
    by = dict(frames)
    body = W.body(h.st.m, a.out)
    riders = {}
    mid, wide = (0, 3.45, 0.1), 8.6

    def board(name, res, cols, shots, title):
        cam = W.scene(res, 10 if a.fast else 28)
        ims = []
        for lab, y, p, t, o, fr, rn in shots:
            if rn not in riders:
                riders[rn] = lew_board.make_rider(rn)
            for n, r in riders.items():
                r.show(n == rn)
            riders[rn].sit(fr.startswith("galop"))
            riders[rn].place(by[fr])
            lew_board.pose(h, baked, body, by[fr])
            W.aim(cam, t, y, p, ortho=o)
            ims.append(W.shot(f("t"), lab))
        W.sheet(ims, cols, f(name), title)
        if os.path.exists(f("t")):
            os.remove(f("t"))
    lead = f"Warg Najezdzcy {a.variant}: {info['trojkaty']} trojkatow"
    if "ride" in only:
        board("widoki", (760, 760), 3, [(lab, y, p, mid, wide, "stanie", rn) for lab, y, p, rn in (
            ("przod", 8, 8, "tropiciel"), ("bok, bron", 90, 5, "tropiciel"), ("3/4 tyl, bron", 145, 20, "tropiciel"),
            ("3/4 przod", 325, 12, "tropiciel"), ("drugi bok, tarcza", 270, 5, "tropiciel"), ("3/4 tyl, tarcza, dluga peleryna", 212, 20, "zelazny_lord"))], lead)
    if "run" in only:
        board("galop", (640, 600), 4, [(f"{g}", y, p, mid, wide + 0.4, g, rn) for g, y, p, rn in (
            ("galop1", 90, 6, "tropiciel"), ("galop2", 90, 6, "tropiciel"), ("galop4", 90, 6, "tropiciel"), ("galop7", 270, 6, "tropiciel"),
            ("galop1", 215, 20, "zelazny_lord"), ("galop3", 150, 20, "zelazny_lord"), ("galop6", 215, 20, "tropiciel"), ("klus0", 150, 20, "tropiciel"))], lead + ", galop i klus")


lew_board.run = rides

if __name__ == "__main__":
    B.run(RaiderWarg, styles, "gear_mountskin_warg_raider", "Warg Najezdzcy", "art/mounts/gear/gear_mountskin_warg_raider.glb", "v3", close=CLOSE, hangs=("Tarcza", "Bron", "Pasy", "Lancuchy"), not_worn=NOT_WORN, beside="przy tarczy i broni")
