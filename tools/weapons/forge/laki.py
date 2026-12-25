"""The Meadows weapons (tiers 1-20, Tripo models that exist only in Roblox) as stand-ins for the ornaments: their outlines
(dane_laki.txt, read in Studio by tools/studio/measure_weapons.luau) become plain lofted bodies in the Grip frame, and the SPOTS of
ozdoby.py are read off them. The stand-ins are never exported: a pack weapons_lNNN holds the ornaments alone."""
import math
import os
import re

import numpy as np

import geo

HERE = os.path.dirname(os.path.abspath(__file__))
LOOKS = os.path.join(HERE, "..", "..", "..", "src", "shared", "Data", "WeaponLooks.luau")
GREY = "podklad"


def assets():
    """{model: (length, grip, hold x, hold z)} of WeaponLooks.assets."""
    out = {}
    for n, l, g, rest in re.findall(r'model = "(\w+)", length = ([\d.]+), grip = ([\d.]+)(.*?) \}', open(LOOKS).read()):
        h = re.search(r"hold = \{ (-?[\d.]+), (-?[\d.]+)", rest)
        out[n] = float(l), float(g), *(map(float, h.groups()) if h else (0.0, 0.0))
    return out


def outlines(path):
    """{model: [(y0, y1, min x, max x, min z, max z), ...]} in the Grip frame, studs; the import's half turn undone."""
    known, out = assets(), {}
    for line in open(path):
        q = line.strip().split("|")
        if len(q) != 3 or q[0] not in known:
            continue
        L, grip, hx, hz = known[q[0]]
        sy = float(q[1].split()[1])
        s, bands = L / sy, q[2].split(";")
        step, rows = L / len(bands), []
        for i, b in enumerate(bands):
            if b == "-":
                continue
            x0, x1, z0, z1 = (float(v) * s for v in b.split())
            y = i * step - grip * L
            rows.append((y, y + step, -x1 - hx * L, -x0 - hx * L, -z1 - hz * L, -z0 - hz * L))
        out[q[0]] = rows
    return out


def body(rows, sides=20):
    """A lofted body through the bands: rounded boxes as wide and deep as each of them."""
    at, V = [], []
    for y0, y1, *q in rows:
        at.append(((y0 + y1) / 2, *q))
    at = [(rows[0][0], *rows[0][2:]), *at, (rows[-1][1], *rows[-1][2:])]
    for y, x0, x1, z0, z1 in at:
        for i in range(sides):
            c, s = math.cos(2 * math.pi * i / sides), math.sin(2 * math.pi * i / sides)
            c, s = math.copysign(abs(c) ** 0.6, c), math.copysign(abs(s) ** 0.6, s)
            V.append(((x0 + x1) / 2 + c * (x1 - x0) / 2, y, (z0 + z1) / 2 - s * (z1 - z0) / 2))
    F = [[r * sides + i, r * sides + (i + 1) % sides, (r + 1) * sides + (i + 1) % sides, (r + 1) * sides + i] for r in range(len(at) - 1) for i in range(sides)]
    F += [list(range(sides))[::-1], [(len(at) - 1) * sides + i for i in range(sides)]]
    return geo.boxed(np.array(V), F, GREY)


def follow(y, cx, cz, half, r, top, fade=0.35):
    """The ornaments of ozdoby.py stand round a straight haft; this moves them onto a crooked one, up to the height `top`."""
    k = y < top
    y, cx, cz, half = y[k], cx[k], cz[k], half[k]

    def bend(V):
        if not len(y):
            return V
        V = V.copy()
        on = np.clip((top + fade - V[:, 1]) / fade, 0, 1)
        # thicker or thinner than the haft at the palm: everything moves out or in by the difference, the axis stays
        far = np.maximum(1e-6, np.hypot(V[:, 0], V[:, 2]))
        more = np.clip(np.interp(V[:, 1], y, half) - r, -0.3 * r, 0.35 * r) * on * np.minimum(1, far / r)
        V[:, 0] += V[:, 0] / far * more + np.interp(V[:, 1], y, cx) * on
        V[:, 2] += V[:, 2] / far * more + np.interp(V[:, 1], y, cz) * on
        return V
    return bend


def spots(kind, rows):
    """The SPOTS of a stand-in; `bend` moves the finished ornaments onto its crooked or lopsided parts."""
    import ozdoby
    R = np.array(rows)
    y, wx, wz = (R[:, 0] + R[:, 1]) / 2, R[:, 3] - R[:, 2], R[:, 5] - R[:, 4]
    mx, mz, half = (R[:, 2] + R[:, 3]) / 2, (R[:, 4] + R[:, 5]) / 2, np.minimum(wx, wz) / 2
    hand = (y > -0.12) & (y < 0.35)
    r = float(np.median(np.minimum(wx, wz)[hand])) / 2 if hand.any() else 0.1
    if kind in ozdoby.BLADES:
        two = kind == "sword2h"
        near = (y > 0.12) & (y < (1.5 if two else 0.95))
        g = int(np.argmax(np.where(near, wx, 0)))
        rest = [i for i in range(g + 1, len(y)) if wx[i] < 0.75 * wx[g]] or list(range(g + 1, len(y)))
        st = [(float(y[i]), float(R[i, 2]), float(R[i, 3]), float(wz[i] / 2)) for i in rest]
        st.append((float(R[-1, 1]), st[-1][1] * 0.3 + st[-1][2] * 0.7, st[-1][2], 0.01))
        return dict(blade=st, guard=float(y[g]), guard_t=float(wz[g] / 2), r=r, neck=float(y[g]) - (0.2 if two else 0.12),
                    bend=follow(y, mx, mz, half, r, float(y[g]) - 0.1, 0.1))
    if kind in ozdoby.BOWS:
        r = float(np.median(wz[(y > -0.2) & (y < 0.2)])) / 2
        # the curled horns at the very ends are left bare
        up = [i for i in range(len(y)) if 0 < y[i] < 0.9 * R[-1, 1]]
        limb = [(float(R[i, 3]) - r * 0.8, float(y[i]), 0.0) for i in up]
        # the lower limb rarely mirrors the upper one; where the string runs is not known, so it stays as it is
        lean = np.interp(-y, y, R[:, 3]) - R[:, 3]

        def bend(V):
            V = V.copy()
            back = V[:, 0] < R[up, 2].min() + 0.1  # the string
            V[:, 0] -= np.where((V[:, 1] < 0) & ~back, np.interp(V[:, 1], y, lean), 0)
            return V
        return dict(limb=[(limb[0][0], 0.0, 0.0), *limb], r=r, bend=bend, string=None)
    if kind == "heavycrossbow":
        # Tripo's heavy crossbows have hardly any prod: they are dressed as a club, round the muzzle
        socket = 0.62 * float(R[-1, 1])
        r = float(np.median(half[(y > 0.2) & (y < socket)]))
        return dict(kind="mace1h", socket=socket, r=r, hands=0.6, crown_at=(float(mx[-1]), float(mz[-1])), bend=follow(y, mx, mz, half, r, socket))
    if kind in ozdoby.CROSSBOWS:
        i = int(np.argmax(np.where(y > 0, wz, 0)))
        front = float(R[-1, 1])

        def bend(V):
            V = V.copy()
            V[:, 2] += np.clip((np.abs(V[:, 2]) - 0.15) / 0.3, 0, 1) * mz[i]
            V[:, 0] += np.clip((y[i] - 0.1 - V[:, 1]) / 0.3, 0, 1) * np.interp(V[:, 1], y, mx)
            return V
        return dict(bend=bend, front=front - 0.05, tip=(float((R[i, 2] + R[i, 3]) / 2), float(y[i]), float(wz[i] / 2) - 0.04), top=float(R[-3, 3]), side=float(np.median(wz[hand])) / 2)
    if kind in ("shield", "quiver", "orb", "relic"):
        return dict(outline=[(-q[k], q[j]) for q in rows for k in (4, 5) for j in (0, 1)]) if kind == "shield" else {}
    if kind == "tome":
        def bend(V):
            return V + [float(np.median(mx)), 0, float(np.median(mz))]
        return dict(w=0.94 * float(np.median(wx)) / 2, h=float(R[-1, 1] - R[0, 0]) / 2, face=float(np.median(wz)) / 2, spine=0.02, bend=bend)
    # a haft with a head: the head starts where the body stays wider than the haft up to the top
    size = np.maximum(wx, wz)
    thick = size > max(3.2 * r, 0.3, 0.36 * float(size[y > 0.5 * R[-1, 1]].max()))
    long_ = R[-1, 1] > 2.6
    start = 0.5 * R[-1, 1]
    i = int(np.argmax(np.where(y > start, size, 0)))
    while i > 0 and y[i] > start and (thick[i] or thick[i - 1]):
        i -= 1
    socket = float(R[min(i + 1, len(y) - 1), 0])
    top = R[R[:, 0] > socket - 0.01]
    s = dict(socket=socket, r=r, hands=1.0 if kind.endswith("2h") else 0.76 if long_ else 0.42)
    s["bend"] = follow(y, mx, mz, half, r, socket)
    s["crown_at"] = float(R[-1, 2] + R[-1, 3]) / 2, float(R[-1, 4] + R[-1, 5]) / 2
    if np.ptp(top[:, 4:6]) > np.ptp(top[:, 2:4]) and kind in ("scepter", "wand", "staff", "runestaff", "holystaff"):
        s["wings"] = 90
    if kind == "flail1h":
        # the ball hangs beside the haft: its middle is where the body reaches farthest to one side
        side = top[:, 3] if top[:, 3].max() > -top[:, 2].min() else top[:, 2]
        k = np.abs(side) > 0.7 * np.abs(side).max()
        deep = float((top[k, 5] - top[k, 4]).max() / 2)
        far = float(side[np.argmax(np.abs(side))])
        s["centre"], s["R"] = (far - math.copysign(deep, far), float(top[k][:, :2].mean()), 0.0), deep
    return s


def theme(out, tier, path=os.path.join(HERE, "dane_laki.txt")):
    """Fills a theme module (its globals) with the stand-ins of one tier."""
    import build
    rows = outlines(path)
    out["PROXY"], out["TIER"], out["SPOTS"] = True, tier, {}
    out["ORDER"] = [k for k in build.TYPES if f"{k}_{tier}" in rows]
    out["IDS"], out["BASE"] = {k: f"{k}_{tier}" for k in out["ORDER"]}, {}
    if tier == 20:  # Grimrok's own weapon among them
        out["ORDER"].append("cleaver")
        out["IDS"]["cleaver"], out["BASE"]["cleaver"] = "unique_grimrok_cleaver", "axe1h"
    for k in out["ORDER"]:
        q = rows[out["IDS"][k]]
        out["SPOTS"][k] = spots(out["BASE"].get(k, k), q)
        out[k] = lambda q=q: body(q)
