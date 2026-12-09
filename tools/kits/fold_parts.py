"""Folds for the long hanging panels of the class kits (owner 2026-12-09, Studio round 9: the tabards and stoles "swing
like a stiff plank", the capes stand off the back like boards): every piece of a panel with folds (Data/ClassKits.SWAY,
the fourth argument of `sway`: heights in the kit frame, top to bottom) is cut at them into segments, and each segment
swings round its fold from the end of the one above (Controllers/ClothController, Logic/ClothSway): the cloth bends over
a knee coming up and trails behind in a curve when running instead of turning as one board.

The segments go to the parts kit (tools/kits/parts_kit.py -> art/kits/kit_parts.glb) as the group `fold_<kit>` (the kit's
name without "kit_"), a piece `fold_<kit>-<piece>_<k>` for every segment k a piece reaches (0 = the top one, hinged
where the piece was); kit_parts.json gives it its piece's part and colour role and, from k = 1, `fold` = {y, z}: the
fold's height and the depth of the panel's front-most point there (the bend's axis). A kit
whose fold group is in the imported parts kit wears its segments instead of the pieces they were cut from
(Util/AvatarBuild.placeKit).

Pure Python: reads the kits' GLBs (art/kits_src on the branch rc/stroje-zrodla: `git fetch origin rc/stroje-zrodla &&
git archive FETCH_HEAD art/kits_src | tar -x -C DIR`) and the kits' piece lists (tools/kits/<kit>.json).

    python3 tools/kits/fold_parts.py --src DIR/art/kits_src      (a report: the folds, segments and triangles)

Axes as tools/kits/parts_kit.py (Blender): +X right, +Y forward (Roblox -Z), +Z up (Roblox Y), studs, the kit's root
at the origin.
"""

import json
import math
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "faces"))
import swaydata  # noqa: E402
from headgeo import Mesh  # noqa: E402

# how far a segment reaches past its fold into the next one (the two overlap there, so bending opens no slit)
OVERLAP = 0.06
# how much thinner that overlap is (the faces of two segments never coincide)
INSET = 0.3
GROUP = "fold_"


# ---------------------------------------------------------------------------------------------------------------
# reading a GLB (glTF: +Y up, +Z towards the viewer = Roblox axes; out: Blender axes)


def read_glb(path):
    b = open(path, "rb").read()
    if b[:4] != b"glTF":
        raise SystemExit(f"{path}: not a GLB")
    off, js, binc = 12, None, None
    while off < len(b):
        ln, typ = struct.unpack_from("<II", b, off)
        off += 8
        chunk = b[off:off + ln]
        off += ln
        if typ == 0x4E4F534A:
            js = json.loads(chunk)
        elif typ == 0x004E4942:
            binc = chunk
    return js, binc


def accessor(js, binc, i):
    a = js["accessors"][i]
    bv = js["bufferViews"][a["bufferView"]]
    start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    comp = {5126: "f", 5125: "I", 5123: "H", 5121: "B"}[a["componentType"]]
    n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
    size = struct.calcsize(comp)
    stride = bv.get("byteStride", size * n)
    return [struct.unpack_from("<" + comp * n, binc, start + k * stride) for k in range(a["count"])]


def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def node_matrix(n):
    if "matrix" in n:
        m = n["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    t = n.get("translation", [0, 0, 0])
    x, y, z, w = n.get("rotation", [0, 0, 0, 1])
    s = n.get("scale", [1, 1, 1])
    r = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[r[i][0] * s[0], r[i][1] * s[1], r[i][2] * s[2], t[i]] for i in range(3)] + [[0, 0, 0, 1]]


def apply(m, p):
    return tuple(m[r][0] * p[0] + m[r][1] * p[1] + m[r][2] * p[2] + m[r][3] for r in range(3))


def to_blender(p):
    return (p[0], -p[2], p[1])


def glb_meshes(path):
    """{base name: (verts, tris)} in Blender axes (the GLB's own frame); a name met twice gets its parts joined."""
    js, binc = read_glb(path)
    nodes = js.get("nodes", [])
    world = {}

    def walk(i, parent):
        m = mat_mul(parent, node_matrix(nodes[i]))
        world[i] = m
        for c in nodes[i].get("children", []):
            walk(c, m)

    ident = [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]
    for r in js["scenes"][js.get("scene", 0)]["nodes"]:
        walk(r, ident)
    out = {}
    for i, n in enumerate(nodes):
        if "mesh" not in n or i not in world:
            continue
        name = n.get("name", "?").split(".")[0]
        verts, tris = out.setdefault(name, ([], []))
        for prim in js["meshes"][n["mesh"]]["primitives"]:
            base = len(verts)
            for p in accessor(js, binc, prim["attributes"]["POSITION"]):
                verts.append(to_blender(apply(world[i], p)))
            idx = [x[0] for x in accessor(js, binc, prim["indices"])]
            tris.extend((base + idx[k], base + idx[k + 1], base + idx[k + 2]) for k in range(0, len(idx), 3))
    return out


def kit_frame(meshes):
    """The kit's frame from its markers (Util/MarkerFrame: the centres of <Class>__ref / __up / __fwd, which stand two
    studs apart): a function from the GLB's Blender coordinates to the kit frame in studs."""
    def centre(suffix):
        for name, (verts, _t) in meshes.items():
            if name.endswith(suffix):
                lo = [min(v[i] for v in verts) for i in range(3)]
                hi = [max(v[i] for v in verts) for i in range(3)]
                return [(a + b) / 2 for a, b in zip(lo, hi)]
        raise SystemExit(f"no {suffix} marker")

    o, up, fwd = centre("__ref"), centre("__up"), centre("__fwd")
    u = [up[i] - o[i] for i in range(3)]
    f = [fwd[i] - o[i] for i in range(3)]
    length = math.sqrt(sum(c * c for c in u))
    scale = 2.0 / length

    def norm(v):
        n = math.sqrt(sum(c * c for c in v))
        return [c / n for c in v]

    def cross(a, b):
        return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]

    z = norm(u)
    y = norm(f)
    x = norm(cross(y, z))
    y = norm(cross(z, x))

    def to_kit(p):
        d = [p[i] - o[i] for i in range(3)]
        return (scale * sum(d[i] * x[i] for i in range(3)), scale * sum(d[i] * y[i] for i in range(3)),
                scale * sum(d[i] * z[i] for i in range(3)))

    return to_kit


# ---------------------------------------------------------------------------------------------------------------
# cutting


def clip(verts, tris, h, keep_below):
    """The triangles on one side of the plane z = h (cut where they cross it; a vertex made on an edge is shared by
    both triangles on that edge, so smooth shading stays smooth) and the cut's segments (pairs of points)."""
    out_v = list(verts)
    made = {}
    out_t = []
    cuts = []

    def side(p):
        return (p[2] <= h) if keep_below else (p[2] >= h)

    def on_edge(a, b):
        key = (min(a, b), max(a, b))
        if key not in made:
            pa, pb = verts[a], verts[b]
            t = (h - pa[2]) / (pb[2] - pa[2])
            out_v.append((pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t, h))
            made[key] = len(out_v) - 1
        return made[key]

    for tri in tris:
        inside = [side(verts[i]) for i in tri]
        if all(inside):
            out_t.append(tri)
            continue
        if not any(inside):
            continue
        poly, crossing = [], []
        for k in range(3):
            a, b = tri[k], tri[(k + 1) % 3]
            ia, ib = inside[k], inside[(k + 1) % 3]
            if ia:
                poly.append(a)
            if ia != ib:
                c = on_edge(a, b)
                poly.append(c)
                crossing.append(c)
        for k in range(1, len(poly) - 1):
            out_t.append((poly[0], poly[k], poly[k + 1]))
        if len(crossing) == 2:
            cuts.append((out_v[crossing[0]], out_v[crossing[1]]))
    return out_v, out_t, cuts


def loops(cuts):
    """The cut's closed outlines (point lists) from its segments, points joined by position."""
    def key(p):
        return (round(p[0], 5), round(p[1], 5))

    nxt = {}
    pos = {}
    for a, b in cuts:
        ka, kb = key(a), key(b)
        if ka == kb:
            continue
        pos[ka], pos[kb] = a, b
        nxt.setdefault(ka, []).append(kb)
        nxt.setdefault(kb, []).append(ka)
    seen = set()
    out, broken = [], 0
    for start in nxt:
        if start in seen:
            continue
        loop = [start]
        seen.add(start)
        prev, cur = None, start
        while True:
            options = [n for n in nxt[cur] if n != prev and (n not in seen or n == start)]
            if not options:
                broken += 1
                break
            n = options[0]
            if n == start:
                out.append([pos[k] for k in loop])
                break
            seen.add(n)
            loop.append(n)
            prev, cur = cur, n
    return out, broken


def area2(pts):
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
               for i in range(len(pts))) / 2


def ear_clip(pts):
    """Triangles (index triples into pts, counter-clockwise from +Z) of a simple polygon."""
    idx = list(range(len(pts)))
    if area2(pts) < 0:
        idx.reverse()

    def is_ear(i0, i1, i2):
        a, b, c = pts[i0], pts[i1], pts[i2]
        if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 1e-12:
            return False
        for j in idx:
            if j in (i0, i1, i2):
                continue
            p = pts[j]
            d1 = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
            d2 = (c[0] - b[0]) * (p[1] - b[1]) - (c[1] - b[1]) * (p[0] - b[0])
            d3 = (a[0] - c[0]) * (p[1] - c[1]) - (a[1] - c[1]) * (p[0] - c[0])
            if d1 >= 0 and d2 >= 0 and d3 >= 0:
                return False
        return True

    tris = []
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if is_ear(i0, i1, i2):
                tris.append((i0, i1, i2))
                idx.pop(k)
                break
        else:
            break  # degenerate: fan the rest
    for k in range(1, len(idx) - 1):
        tris.append((idx[0], idx[k], idx[k + 1]))
    return tris


def cap(verts, tris, cuts, up):
    """Closes the cut: each outline filled, facing up (the part below the plane) or down (the part above)."""
    outlines, broken = loops(cuts)
    for pts in outlines:
        if len(pts) < 3 or abs(area2(pts)) < 1e-9:
            continue
        base = len(verts)
        verts.extend(pts)
        for a, b, c in ear_clip(pts):
            tris.append((base + a, base + b, base + c) if up else (base + a, base + c, base + b))
    return broken


def compact(verts, tris):
    used = sorted({i for t in tris for i in t})
    remap = {old: new for new, old in enumerate(used)}
    return [verts[i] for i in used], [tuple(remap[i] for i in t) for t in tris]


def split(verts, tris, h):
    """The mesh with every triangle that crosses z = h cut in two there (nothing removed); the two sides get their own
    vertices on the cut, so the band a segment reaches past its fold (`inset`, bent inwards) does not shade the face
    that shows (smooth normals averaged over the bend draw a dark line along the fold)."""
    below_v, below_t, _c = clip(verts, tris, h, keep_below=True)
    above_v, above_t, _c = clip(below_v, tris, h, keep_below=False)
    return above_v, below_t + above_t


def mid_depth(verts, tris, h):
    """The middle of the panel's thickness (Blender y) at the height h, as a function of x."""
    pts = crossing_points(verts, tris, h)
    bins = {}
    for x, y, _z in pts:
        b = round(x / 0.05)
        lo, hi = bins.get(b, (y, y))
        bins[b] = (min(lo, y), max(hi, y))
    keys = sorted(bins)

    def at(x):
        if not keys:
            return None
        b = round(x / 0.05)
        best = min(keys, key=lambda k: abs(k - b))
        lo, hi = bins[best]
        return (lo + hi) / 2

    return at


def inset(verts, tris, fold, above, mid, depth=INSET):
    """The band a segment reaches past its fold (the side `above` or below the fold) a little thinner, so where two
    segments overlap their faces never coincide (Roblox would flicker between them; renders shade it dark): its
    own vertices (`split`) moved towards the middle of the panel's thickness."""
    band = set()
    for t in tris:
        zs = [verts[i][2] for i in t]
        if (min(zs) >= fold - 1e-7) if above else (max(zs) <= fold + 1e-7):
            band.update(t)
    out = list(verts)
    for i in band:
        x, y, z = verts[i]
        m = mid(x)
        if m is not None:
            out[i] = (x, m + (y - m) * (1 - depth), z)
    return out


def segment(verts, tris, top, bottom, folds=(None, None)):
    """The piece between the heights `top` and `bottom` (None = no limit there), its cuts closed; `folds` = the fold
    above and below (the band past each made thinner, `inset`)."""
    broken = 0
    up_fold, down_fold = folds
    if up_fold is not None:
        mid = mid_depth(verts, tris, up_fold)
        verts, tris = split(verts, tris, up_fold)
        verts = inset(verts, tris, up_fold, True, mid)
    if down_fold is not None:
        mid = mid_depth(verts, tris, down_fold)
        verts, tris = split(verts, tris, down_fold)
        verts = inset(verts, tris, down_fold, False, mid)
    if top is not None:
        verts, tris, cuts = clip(verts, tris, top, keep_below=True)
        broken += cap(verts, tris, cuts, up=True)
    if bottom is not None:
        verts, tris, cuts = clip(verts, tris, bottom, keep_below=False)
        broken += cap(verts, tris, cuts, up=False)
    verts, tris = compact(verts, tris)
    return verts, tris, broken


def crossing_points(verts, tris, h):
    out = []
    for tri in tris:
        for k in range(3):
            a, b = verts[tri[k]], verts[tri[(k + 1) % 3]]
            if (a[2] - h) * (b[2] - h) < 0:
                t = (h - a[2]) / (b[2] - a[2])
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, h))
    return out


def closed_inward(verts, tris):
    """(closed parts, of them looking inwards, open parts) with vertices joined by position (as Roblox draws it)."""
    key = {}
    canon = []
    for p in verts:
        k = (round(p[0], 4), round(p[1], 4), round(p[2], 4))
        canon.append(key.setdefault(k, len(key)))
    pos = [None] * len(key)
    for k, v in key.items():
        pos[v] = k
    faces = [tuple(canon[v] for v in t) for t in tris]
    faces = [f for f in faces if len(set(f)) == 3]
    parent = list(range(len(key)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b, c in faces:
        for u in (b, c):
            ra, ru = find(a), find(u)
            if ra != ru:
                parent[ra] = ru
    comps = {}
    for f in faces:
        comps.setdefault(find(f[0]), []).append(f)
    closed = inward = opened = 0
    for fs in comps.values():
        edges = {}
        for a, b, c in fs:
            for e in ((a, b), (b, c), (c, a)):
                edges[e] = edges.get(e, 0) + 1
        if all(n == 1 and edges.get((e[1], e[0]), 0) == 1 for e, n in edges.items()):
            closed += 1
            vol = 0.0
            for a, b, c in fs:
                A, B, C = pos[a], pos[b], pos[c]
                vol += (A[0] * (B[1] * C[2] - B[2] * C[1]) - A[1] * (B[0] * C[2] - B[2] * C[0])
                        + A[2] * (B[0] * C[1] - B[1] * C[0]))
            if vol < 0:
                inward += 1
        else:
            opened += 1
    return closed, inward, opened


# ---------------------------------------------------------------------------------------------------------------
# the fold groups


def short(kit):
    return kit[4:] if kit.startswith("kit_") else kit


def fold_pieces(src_dir, report=None):
    """{name: (Mesh, role, attach, fold)} of every kit's folded panels; fold = (y, z) for k >= 1, else None."""
    sway = swaydata.sway_table()
    folded = {name: s for name, s in sway.items() if s["folds"]}
    out = {}
    for f in sorted(os.listdir(HERE)):
        if not f.endswith(".json") or f.startswith(("kit_parts", "kit_robetest")):
            continue
        kit = f[:-5]
        pieces = json.load(open(os.path.join(HERE, f)))
        names = [n for n in pieces if n in folded]
        if not names:
            continue
        glb = os.path.join(src_dir, kit + ".glb")
        if not os.path.exists(glb):
            raise SystemExit(f"{glb} missing: the kits' sources are on the branch rc/stroje-zrodla (see the doc above)")
        meshes = glb_meshes(glb)
        to_kit = kit_frame(meshes)
        # the panels: the pieces sharing a hinge and a side; each fold's axis on the outer face of the panel's
        # biggest piece (the cloth, not a trim on it)
        panels = {}
        for name in names:
            s = folded[name]
            if name not in meshes:
                raise SystemExit(f"{kit}: {name} not in {glb}")
            verts, tris = meshes[name]
            verts = [to_kit(p) for p in verts]
            panels.setdefault((tuple(s["hinge"]), s["side"], tuple(s["folds"])), []).append((name, verts, tris))
        for (hinge, side, folds), members in panels.items():
            cloth = max(members, key=lambda m: len(m[2]))
            axes = []
            for h in folds:
                pts = crossing_points(cloth[1], cloth[2], h)
                if not pts:
                    raise SystemExit(f"{kit}: {cloth[0]} does not reach its fold at {h}")
                # the axis on the cloth's front-most point at the fold: a segment hangs straighter than the one above
                # it (a front panel off a thigh, a cape trailing behind a runner), so it turns backwards round the
                # fold, and every point of its top edge behind the axis rises into the overlap instead of opening a
                # slit (the outer face of a front panel, the inner face of a back one; ripples in a cape included)
                ys = [p[1] for p in pts]  # Blender +Y = Roblox -Z
                axes.append((h, round(-max(ys), 4)))
            for name, verts, tris in members:
                bounds = [None] + list(folds) + [None]
                for k in range(len(folds) + 1):
                    top = None if k == 0 else bounds[k] + OVERLAP
                    bottom = None if k == len(folds) else bounds[k + 1] - OVERLAP
                    zs = [p[2] for p in verts]
                    if (top is not None and min(zs) >= top) or (bottom is not None and max(zs) <= bottom):
                        continue
                    up_fold = None if k == 0 else bounds[k]
                    down_fold = None if k == len(folds) else bounds[k + 1]
                    sv, st, broken = segment(verts, tris, top, bottom, (up_fold, down_fold))
                    if not st:
                        continue
                    m = Mesh()
                    m.verts = [tuple(p) for p in sv]
                    m.faces = [tuple(t) for t in st]
                    piece = f"{GROUP}{short(kit)}-{name}_{k}"
                    fold = axes[k - 1] if k > 0 else None
                    out[piece] = (m, pieces[name]["role"], pieces[name]["attach"], fold)
                    if report is not None:
                        closed, inward, opened = closed_inward(sv, st)
                        report.append(f"{piece:44s} {len(st):5d} tris  closed {closed} inward {inward} open {opened}"
                                      f"{'  BROKEN OUTLINE ' + str(broken) if broken else ''}"
                                      f"{'  fold ' + str(fold) if fold else ''}")
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    src = args[args.index("--src") + 1] if "--src" in args else os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                                                             "art", "kits_src")
    rep = []
    got = fold_pieces(src, rep)
    print("\n".join(rep))
    print(len(got), "segments,", sum(len(m.faces) for m, *_ in got.values()), "triangles")
