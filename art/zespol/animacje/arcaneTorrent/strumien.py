"""Arms of the Arcane Torrent specs: both hands on one weapon through a loop; writes their angles (ARMS) into the spec.

    python3 art/zespol/animacje/arcaneTorrent/strumien.py SPEC.py...   then kin.py build

Four sets of keys share one timing: the wand (W), the staff (S) and the same two for a mage who walks under the beam
(5B, `move`: WM, SM), which have no root and no legs, so the walk keeps them. Only the pose of the beam's start (key HIT)
is searched freely; the loop and its neighbours are solved outwards from it, the first and the last key from the rest grip, so the arms never change their way of
bending (iceBarrier/bariera.py's near(), fireball/ramiona.py's clipping)."""
import contextlib
import io
import math
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../../../tools/anim/film"))
sys.path.insert(0, os.path.join(HERE, "../iceBarrier"))
import bariera  # noqa: E402
import kin  # noqa: E402
import ramiona  # noqa: E402

MODE = {"W": "forward", "WM": "forward", "S": "upright", "SM": "upright"}

# the held weapon's rest grip (Data/WeaponLooks.REST_POSES): the first and the last key bend the arm its way
REST = {"forward": (12, 0, 8, 55, -27, 0), "upright": (8, 0, 10, 82, -60, 0)}


def keys(rows, col, arms):
    """rows: (t, name, ease, root, waist, rAnk, lAnk, look); root None = the walk keeps the root and the legs."""
    out = bariera.keys([(*r[:3], r[3] or [0, 0, 0, 0], *r[4:]) for r in rows], col, arms)
    for r, (_, _, _, sp) in zip(rows, out):
        if r[3] is None:
            for j in ("rAnk", "lAnk"):
                sp.pop(j)
            del sp["pose"]["root"]
    return out


def between(ks, a, mode, i):
    """Solves the right arm of key i again so that the weapon takes the shortest clean way from key i - 1 to key i + 1."""
    random.seed(4)
    names = ("rShoulder", "rElbow", "rWrist")

    def put(k, v):
        p = {j: x for j, x in ks[k][3]["pose"].items()}
        p.update(zip(names, (list(v[:3]), [v[3], 0, 0], [v[4], 0, v[5]])))
        return p

    def spot(p):
        d = kin.aim(p, "r", mode)[0]
        g = kin.grip(p, "r")
        return g, [x + y for x, y in zip(g, d)]

    g, el, yaw = ks[i][3]["arm"][:3]
    want = kin.direction(el, yaw)
    f = kin.chain(put(i, a["r"][i]), names)

    def miss(v):
        m = f([v[:3], [v[3]], [v[4], 0, v[5]]])
        return kin.d2(kin.ap(m, (.96, -.16, -.01)), g) + 2 * kin.d2(kin.ap(m, kin.AXIS[mode], 0), want)

    def way(v, w, k, q):
        """Length of the fist's and the weapon's way beyond the straight one, and the clipping on it."""
        p0, p1 = put(k, v), put(q, w)
        last, long, clip = spot(p0), 0, 0
        first = last
        for u in (.17, .33, .5, .67, .83, 1):
            p = {j: [x + (y - x) * u for x, y in zip(p0[j], p1[j])] for j in p1 if j in p0}
            now = spot(p)
            long += sum(math.dist(x, y) for x, y in zip(last, now))
            clip += ramiona.clip(p, "r", mode)
            last = now
        return long - sum(math.dist(x, y) for x, y in zip(first, last)) + clip

    lim = [(-90, 180), (-140, 140), (-150, 150), (0, 140), (-60, 60), (-60, 60)]
    lo, hi = a["r"][i - 1], a["r"][i + 1]
    best = None
    for n in range(40):
        u = random.random()
        v = [x + (y - x) * u + random.uniform(-1, 1) * (0 if n < 3 else 50) for x, y in zip(lo, hi)] if n else list(a["r"][i])
        v = [max(q[0], min(q[1], x)) for q, x in zip(lim, v)]
        v, c = kin.descend(lambda x: miss(x) + 1e-5 * (kin.d2(x, lo) + kin.d2(x, hi)), v, lim, (8, 4, 2, 1)) if n else (v, miss(v))
        c = 3 * miss(v) + way(lo, v, i - 1, i) + way(v, hi, i, i + 1)
        if best is None or c < best[0]:
            best = (c, v)
    a["r"][i] = tuple(round(x, 1) for x in best[1])
    print(f"  between {ks[i][0]:.2f}: {best[0]:.2f}")


def sets(sp):
    v = sp["VARIANTS"]
    return {"W": sp["KEYS"], "S": v[1]["keys"], "WM": v[2]["keys"], "SM": v[0]["keys"]}


def variants(make):
    return [{"weapon": "staff", "move": True, "mode": "upright", "keys": make("SM")},
            {"weapon": "staff", "mode": "upright", "keys": make("S")}, {"move": True, "keys": make("WM")}]


if __name__ == "__main__":
    for spec in sys.argv[1:]:
        src = open(spec).read()
        sp = {"__file__": spec}
        exec(re.sub(r"^ARMS = .*$", "ARMS = {}", src, flags=re.M), sp)
        done = {}
        for name, ks in sets(sp).items():
            mode, h = MODE[name], sp["HIT"]
            print("==", name)
            seed = sp.get("SEED", {}).get(name)
            one = [ks[h]]
            r = [seed] if seed else ramiona.solve(ks[:h + 1], "r", mode)[h:]
            lf = ramiona.solve(one, "l", None, (r, mode))
            a = {"r": [r[0]] * len(ks), "l": [lf[0]] * len(ks)}
            n = len(ks) - 1
            # near() starts a left arm from these: hanging by the side, or reaching across the chest
            a["l"][0] = a["l"][n] = (10, 0, -5, 60)
            a["l"][h], a["l"][h - 1] = (50, -30, 0, 90), lf[0]
            # CALM: keys solved from the beam's start, not from the key before (the channel jumps from them to the loop's end)
            back = {i: h if i in sp.get("CALM", ()) else i - 1 for i in range(h + 1, n)}
            order = [(h, tuple(r[0]))] + list(back.items()) + [(n, REST[mode])]
            order += [(i, i + 1) for i in range(h - 1, 0, -1)] + [(0, REST[mode])]
            bariera.near(ks, a, mode, order)
            # round the loop twice more: both ends must bend the arms like the keys inside it (the channel may end at any point)
            e = sp["END"]
            for _ in range(2):
                bariera.near(ks, a, mode, [(h, e - 1)] + [(i, back[i]) for i in range(h + 1, e)])
            bariera.near(ks, a, mode, [(h, e - 1), (e, e - 1), (e + 1, e)])
            for i in (1, n - 1, n - 2, n - 1):
                between(ks, a, mode, i)
            # the loop's two ends are one pose
            for s in "rl":
                a[s][sp["END"]] = a[s][h]
            done[name] = a
        open(spec, "w").write(re.sub(r"^ARMS = .*$", lambda m: f"ARMS = {done}", src, flags=re.M))
