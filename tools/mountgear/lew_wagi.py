"""Mends the skin weights of the lion (Assets.Mounts.mount_azgor). Its right front paw was bound half to the right hind
shin and its tail hung on the hind legs, so in the trot and the gallop the paw left the shin and the tuft folded flat.
Only weights change: vertices, faces, UVs, bones, rest frames and scale stay (the numbers go to pomiary.json).

  python -I lew_wagi.py --out DIR --lune LUNE [--libs SCIPY] [--cinder GLB] [--render]

Writes mount_azgor_wagi.glb (the same mesh axes and size as the MeshPart in the game, so MeshPart:ApplyMesh takes it), the
Studio script lew_wagi_studio.luau (lew_wagi_studio.luau here + the new weights), pomiary.json; --cinder also mends the
paw slab of the ash set, which copied the paw's wrong weights; --render draws przed_po.png."""

import argparse
import base64
import json
import os
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mountdata  # noqa: E402
import numpy as np  # noqa: E402

NAME = "mount_azgor"
HIND = ["bone_11", "1_Left_Limb_0", "1_Left_Limb_1", "1_Left_Limb_2", "bone_15", "1_Right_Limb_0", "1_Right_Limb_1"]
MIRROR = 0.0605  # the plane between the front legs (x)
TAIL_LINE = np.array([(3.10, 1.70), (2.90, 2.05), (2.55, 2.28), (2.10, 2.47), (1.65, 2.72), (1.30, 3.00), (0.95, 3.15)])  # y, z
# the share of the two thighs together (half each) at the tuft: enough to swing it after the haunches in a gallop, one
# turn for the whole tuft, so it keeps its shape
SWAY = 0.22
POSES = [("bezruch", 0, 3, 60, 0.5), ("step", 2.5, 3, 24, 0.08), ("klus", 8, 3, 24, 0.05), ("galop", 32, 3, 24, 0.037),
         ("galop_szybki", 40, 3, 24, 0.037), ("galop_wolny", 16, 3, 24, 0.045), ("galop_obraz", 32, 3, 10, 0.055)]


def orth(R):
    u, _, v = np.linalg.svd(R)
    return u @ v


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def load():
    d = mountdata.load(NAME)
    d["em_short"] = [b.replace("tripo::", "") for b in d["em_bones"]]
    W = np.zeros((len(d["pos"]), len(d["em_bones"])))
    i = np.arange(len(W))
    W[i, d["b1"]] += d["w1"]
    W[i, d["b2"]] += 1 - d["w1"]
    return d, W


def tail_place(p):
    """How far along the tail (studs from its root) every point lies."""
    q, best, at, s0 = p[:, [1, 2]], np.full(len(p), 1e9), np.zeros(len(p)), 0.0
    for a, b in zip(TAIL_LINE[:-1], TAIL_LINE[1:]):
        n = np.linalg.norm(b - a)
        t = np.clip((q - a) @ (b - a) / n ** 2, 0, 1)
        r = np.linalg.norm(q - a - t[:, None] * (b - a), axis=1)
        at, best = np.where(r < best, s0 + t * n, at), np.minimum(best, r)
        s0 += n
    return at


def mend(d, W):
    p, B = d["pos"], d["em_short"]
    ix = {n: i for i, n in enumerate(B)}
    N = W.copy()
    hind = [ix[n] for n in HIND]
    # 1. the right front paw: hind bones out, paw and shin shared as on the left (whose weights are sound)
    paw = (p[:, 2] < 0) & (W[:, hind].sum(1) + W[:, ix["0_Right_Limb_1"]] > 0)
    left = (p[:, 2] < 0) & (p[:, 0] < -0.3) & (p[:, 1] < 1.25)
    L0, L1, R0, R1 = (ix[n] for n in ("0_Left_Limb_0", "0_Left_Limb_1", "0_Right_Limb_0", "0_Right_Limb_1"))
    lp, lw = p[left], W[left][:, L1] / np.maximum(W[left][:, L0] + W[left][:, L1], 1e-9)
    for i in np.flatnonzero(paw):
        r = np.linalg.norm(lp - [2 * MIRROR - p[i, 0], p[i, 1], p[i, 2]], axis=1)
        k = np.argsort(r)[:8]
        q = 1 / (r[k] + 0.03) ** 2
        s = float((lw[k] * q).sum() / q.sum())
        N[i] = 0
        N[i, R1], N[i, R0] = s, 1 - s
    # 2. the tail: on the body, a little of both thighs toward the tuft
    tail = (p[:, 2] > 1.68) & (np.abs(p[:, 0] - MIRROR) < 0.32) & (p[:, 1] < 3.25)
    s = tail_place(p)
    k = smooth(0.05, 0.75, s)[:, None]
    T = np.zeros_like(W)
    h = SWAY * smooth(0.3, 2.0, s)
    T[:, ix["Root"]], T[:, ix["bone_11"]], T[:, ix["bone_15"]] = 1 - h, h / 2, h / 2
    N[tail] = (W * (1 - k) + T * k)[tail]
    N[N < 0.004] = 0
    N /= N.sum(1, keepdims=True)
    return N, paw, tail


def heal_dump(d, N, keep, rounds=6):
    """The dump holds the two strongest bones of a vertex, the game's mesh up to four: where the third is lost, weights jump
    between neighbours (chest, armpits). Way 1 never touches those places; the GLB of way 2 is made from the dump, so there
    they are evened out with their neighbours. `keep` = the mended places, which stay as they are."""
    p, F = d["pos"], d["faces"]
    _, one, inv = np.unique(np.round(p * 2000).astype(int), axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    f = inv[F]
    E = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0)
    E = E[E[:, 0] != E[:, 1]]
    w, fix = N[one].copy(), keep[one]
    n = np.bincount(E.ravel(), minlength=len(w))[:, None]
    for _ in range(rounds):
        s = np.zeros_like(w)
        np.add.at(s, E[:, 0], w[E[:, 1]])
        np.add.at(s, E[:, 1], w[E[:, 0]])
        w = np.where(fix[:, None] | (n == 0), w, 0.5 * w + 0.5 * s / np.maximum(n, 1))
    w = np.where(w >= np.sort(w, 1)[:, -4:-3], w, 0)
    return (w / w.sum(1, keepdims=True))[inv]


# ------------------------------------------------------------------------------------------------------------- motion
def frames(d, lune, tmp):
    names = {b["name"] for b in d["bones"]}
    rig = os.path.join(tmp, NAME + "_rig.json")
    with open(rig, "w") as f:
        json.dump({"bones": [{"name": b["name"], "parent": b["parent"] if b["parent"] in names else None, "pos": b["world"][:3, 3].tolist(),
                              "rest": orth(b["world"][:3, :3]).ravel().tolist()} for b in d["bones"]]}, f)
    out = {}
    for tag, speed, warm, count, step in POSES:
        r = subprocess.run([lune, "run", "tools/mountgear/qa_ride.luau", rig, NAME, "lion", str(speed), str(warm), str(count), str(step)],
                           cwd=os.path.join(HERE, "..", ".."), capture_output=True, text=True, check=True)
        j = json.loads(r.stdout)
        out[tag] = [{**f["bones"], "saddle": f["saddle"]} for f in j["frames"]]
        print(tag, speed, j["gait"])
    # the game has no jump of its own for a mount: a rider in the air keeps the gait of his speed. Both front legs thrown
    # forward and both hind legs back (the leap's stretch, more than the game ever asks for) stand for the worst case
    rest = {b["name"]: b for b in d["bones"]}
    leap = []
    for turn in (30, 55, -40):
        fr = {}

        def place(n, fr=fr, turn=turn):
            if n in fr:
                return
            b = rest[n]
            up = b["parent"] if b["parent"] in rest else None
            R, o, base = np.eye(3), b["world"][:3, 3], b["world"][:3, 3]
            if up:
                place(up)
                R = np.array(fr[up]["w"]).reshape(3, 3)
                o = R @ (base - rest[up]["world"][:3, 3]) + np.array(fr[up]["p"])
            t = {"bone_5": turn, "bone_8": turn, "bone_11": -turn, "bone_15": -turn}.get(n, 0)
            a = np.radians(t)
            R = R @ np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
            fr[n] = {"w": R.ravel().tolist(), "p": o.tolist()}
        for n in rest:
            place(n)
        leap.append(fr)
    out["skok"] = leap
    return out


def skin(d, W, p, f):
    out = np.zeros_like(p)
    for j, n in enumerate(d["em_bones"]):
        if W[:, j].max() > 0:
            b = d["bone_by"][n]["world"][:3, 3]
            out += W[:, j:j + 1] * ((p - b) @ np.array(f[n]["w"]).reshape(3, 3).T + np.array(f[n]["p"]))
    return out


def stretch(d, W, fr, masks):
    """Edges of each part of the coat, posed against rest: the longest, the shortest and the share pulled out or pressed
    together by half; `gap` = the most any edge grew, in studs."""
    p, F = d["pos"], d["faces"]
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)
    rest = np.linalg.norm(p[E[:, 0]] - p[E[:, 1]], axis=1)
    E, rest = E[rest > 0.02], rest[rest > 0.02]
    out = {}
    for tag, fs in fr.items():
        R = []
        for f in fs:
            q = skin(d, W, p, f)
            R.append(np.linalg.norm(q[E[:, 0]] - q[E[:, 1]], axis=1))
        R = np.array(R)
        out[tag] = {}
        for k, m in masks.items():
            e = m[E].all(1)
            r = R[:, e] / rest[e]
            out[tag][k] = {"max": round(float(r.max()), 2), "min": round(float(r.min()), 2), "rozjazd_studs": round(float((R[:, e] - rest[e]).max()), 3),
                           "zle_procent": round(100 * float(((r > 1.5) | (r < 0.5)).mean()), 2)}
    return out


# ------------------------------------------------------------------------------------------------------------- files
def top4(W):
    o = np.argsort(-W, 1)[:, :4]
    w = np.take_along_axis(W, o, 1)
    return np.where(w > 0, o, 0), w / w.sum(1, keepdims=True)


def read_glb(path):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    j, at = json.loads(b[20:20 + n]), 28 + n

    def acc(i, raw=False):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        t = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        c = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        o = at + v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return (o, t) if raw else np.frombuffer(b, t, a["count"] * c, o).reshape(-1, c)
    return b, j, acc


def normals(p, F):
    """Smooth normals over points that share a place (the dump has none)."""
    _, inv = np.unique(np.round(p * 2000).astype(int), axis=0, return_inverse=True)
    inv = inv.ravel()
    N = np.zeros((inv.max() + 1, 3))
    for k in range(3):
        a, b, c = p[F[:, k]], p[F[:, (k + 1) % 3]], p[F[:, (k + 2) % 3]]
        n = np.cross(b - a, c - a)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        x, y = b - a, c - a
        w = np.arccos(np.clip((x * y).sum(1) / np.maximum(np.linalg.norm(x, axis=1) * np.linalg.norm(y, axis=1), 1e-12), -1, 1))
        np.add.at(N, inv[F[:, k]], n * w[:, None])
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    return N[inv]


def quat(R):
    w = np.sqrt(max(0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2
    x = np.copysign(np.sqrt(max(0, 1 + R[0, 0] - R[1, 1] - R[2, 2])) / 2, R[2, 1] - R[1, 2])
    y = np.copysign(np.sqrt(max(0, 1 - R[0, 0] + R[1, 1] - R[2, 2])) / 2, R[0, 2] - R[2, 0])
    z = np.copysign(np.sqrt(max(0, 1 - R[0, 0] - R[1, 1] + R[2, 2])) / 2, R[1, 0] - R[0, 1])
    if w < 1e-4:  # a half turn: the signs from the products
        v, c = np.array([[R[0, 0], R[0, 1], R[0, 2]], [R[1, 0], R[1, 1], R[1, 2]], [R[2, 0], R[2, 1], R[2, 2]]]), None
        e, u = np.linalg.eigh((v + v.T) / 2)
        c = u[:, np.argmax(e)]
        return [float(c[0]), float(c[1]), float(c[2]), float(w)]
    return [float(x), float(y), float(z), float(w)]


def write_glb(path, d, W):
    """In the axes of the game's own MeshPart, in studs, its middle at the origin: imported at scale 1 it has the old Size."""
    P = np.eye(4)
    P[:3, :3], P[:3, 3] = orth(d["part_cf"][:3, :3]), d["part_cf"][:3, 3]
    I = np.linalg.inv(P)
    p = d["pos"] @ I[:3, :3].T + I[:3, 3]
    nrm = normals(d["pos"], d["faces"]) @ I[:3, :3].T
    J, w = top4(W)
    world = {b["name"]: I @ np.vstack([np.hstack([orth(b["world"][:3, :3]), b["world"][:3, 3:]]), [0, 0, 0, 1]]) for b in d["bones"]}
    order = [b["name"] for b in d["bones"]]
    assert order == d["em_bones"]
    nodes = []
    for b in d["bones"]:
        up = b["parent"] if b["parent"] in world else None
        M = np.linalg.inv(world[up]) @ world[b["name"]] if up else world[b["name"]]
        node = {"name": b["name"], "translation": M[:3, 3].tolist(), "rotation": quat(M[:3, :3])}
        kids = [order.index(c["name"]) for c in d["bones"] if c["parent"] == b["name"]]
        if kids:
            node["children"] = kids
        nodes.append(node)
    nodes.append({"name": d["part"], "mesh": 0, "skin": 0})
    ibm = np.array([np.linalg.inv(world[n]).T.ravel() for n in order], np.float32)
    blob, views, accs = b"", [], []

    def add(a, typ, comp, target=None, mm=False):
        nonlocal blob
        v = {"buffer": 0, "byteOffset": len(blob), "byteLength": a.nbytes}
        if target:
            v["target"] = target
        views.append(v)
        c = {"bufferView": len(views) - 1, "componentType": comp, "count": len(a), "type": typ}
        if mm:
            c.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        accs.append(c)
        blob += a.tobytes() + b"\0" * (-a.nbytes % 4)
        return len(accs) - 1
    at = {"POSITION": add(p.astype("<f4"), "VEC3", 5126, 34962, True), "NORMAL": add(nrm.astype("<f4"), "VEC3", 5126, 34962),
          "TEXCOORD_0": add(d["uv_gltf"].astype("<f4"), "VEC2", 5126, 34962), "JOINTS_0": add(J.astype("<u2"), "VEC4", 5123, 34962),
          "WEIGHTS_0": add(w.astype("<f4"), "VEC4", 5126, 34962)}
    idx = add(d["faces"].astype("<u4").ravel(), "SCALAR", 5125, 34963)
    ib = add(ibm.astype("<f4"), "MAT4", 5126)
    roots = [i for i, b in enumerate(d["bones"]) if b["parent"] not in world]
    j = {"asset": {"version": "2.0", "generator": "vaelthorn lew_wagi"}, "scene": 0, "scenes": [{"nodes": [len(nodes) - 1] + roots}], "nodes": nodes,
         "meshes": [{"name": d["part"], "primitives": [{"attributes": at, "indices": idx, "material": 0}]}],
         "skins": [{"joints": list(range(len(order))), "inverseBindMatrices": ib, "skeleton": roots[0]}],
         "materials": [{"name": d["part"], "pbrMetallicRoughness": {"metallicFactor": 0.0, "roughnessFactor": 1.0}}],
         "buffers": [{"byteLength": len(blob)}], "bufferViews": views, "accessors": accs}
    s = json.dumps(j, separators=(",", ":")).encode()
    s += b" " * (-len(s) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(s) + len(blob)) + struct.pack("<II", len(s), 0x4E4F534A) + s + struct.pack("<II", len(blob), 0x4E4942) + blob)


def check_glb(path, d, W):
    """The file read back against the dump: what must not have changed, as the largest difference."""
    _, j, acc = read_glb(path)
    a = j["meshes"][0]["primitives"][0]
    P = d["part_cf"].copy()
    P[:3, :3] = orth(P[:3, :3])
    q = acc(a["attributes"]["POSITION"]).astype(float) @ P[:3, :3].T + P[:3, 3]
    names = [j["nodes"][i]["name"] for i in j["skins"][0]["joints"]]
    M, up = {}, {}
    for i, n in enumerate(j["nodes"]):
        for c in n.get("children", []):
            up[c] = i

    def world(i):
        if i not in M:
            x, y, z, w = j["nodes"][i]["rotation"]
            R = np.eye(4)
            R[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
            R[:3, 3] = j["nodes"][i]["translation"]
            M[i] = world(up[i]) @ R if i in up else R
        return M[i]
    bone = max(np.abs(P @ world(i) - np.vstack([np.hstack([orth(b["world"][:3, :3]), b["world"][:3, 3:]]), [0, 0, 0, 1]])).max() for i, b in enumerate(d["bones"]))
    ib = acc(j["skins"][0]["inverseBindMatrices"])
    bind = max(np.abs(ib[i].reshape(4, 4).T @ world(i) - np.eye(4)).max() for i in range(len(names)))
    G = np.zeros_like(W)
    J, w = acc(a["attributes"]["JOINTS_0"]), acc(a["attributes"]["WEIGHTS_0"])
    for k in range(4):
        np.add.at(G, (np.arange(len(G)), J[:, k].astype(int)), w[:, k])
    size = np.ptp(acc(a["attributes"]["POSITION"]), axis=0)
    return {"wierzcholki": [len(d["pos"]), len(q)], "trojkaty": [len(d["faces"]), j["accessors"][a["indices"]]["count"] // 3],
            "trojkaty_te_same": bool((acc(a["indices"]).ravel() == d["faces"].ravel()).all()), "max_roznica_pozycji_studs": float(np.abs(q - d["pos"]).max()),
            "max_roznica_uv": float(np.abs(acc(a["attributes"]["TEXCOORD_0"]) - d["uv_gltf"]).max()), "nazwy_kosci_te_same": names == [b["name"] for b in d["bones"]],
            "rodzice_te_same": all((names[up[i]] if i in up else None) == (b["parent"] if b["parent"] in names else None) for i, b in enumerate(d["bones"])),
            "max_roznica_ramek_kosci": float(bone), "max_blad_macierzy_wiazania": float(bind), "max_roznica_wag_pliku": float(np.abs(G - W).max()),
            "rozmiar_siatki_studs": np.round(size, 4).tolist()}


def write_studio(path, d, W, N):
    """The Studio script with the new weights: x, y, z in 1/2000 stud of the model (as in the dump), then 4 x bone, weight."""
    ch = np.flatnonzero(np.abs(N - W).max(1) > 1e-6)
    _, one = np.unique(np.round(d["pos"][ch] * 2000).astype(int), axis=0, return_index=True)
    ch = ch[one]
    J, w = top4(N[ch])
    w = np.round(w * 65535).astype(int)
    blob = b"".join(struct.pack("<3h4B4H", *np.round(d["pos"][i] * 2000).astype(int), *J[k], *w[k]) for k, i in enumerate(ch))
    head = open(os.path.join(HERE, "lew_wagi_studio.luau"), encoding="utf-8").read()
    c = d["part_cf"]
    head = head.replace('"@BONES@"', json.dumps(d["em_bones"]).replace("[", "{").replace("]", "}")).replace('"@DATA@"', '"' + base64.b64encode(blob).decode() + '"')
    head = head.replace('"@CF@"', "CFrame.new(" + ", ".join(repr(round(float(x), 7)) for x in [*c[:3, 3], *orth(c[:3, :3]).ravel()]) + ")")
    head = head.replace('"@COUNT@"', str(len(d["pos"]))).replace('"@PATCH@"', str(len(ch)))
    assert '"@' not in head
    with open(path, "w", encoding="utf-8") as f:
        f.write(head)
    return len(ch)


# ------------------------------------------------------------------------------------------------------------- gear
def gear(path, d):
    _, j, acc = read_glb(path)
    a = j["meshes"][0]["primitives"][0]
    names = [j["nodes"][i]["name"] for i in j["skins"][0]["joints"]]
    J, w, p = acc(a["attributes"]["JOINTS_0"]), acc(a["attributes"]["WEIGHTS_0"]).astype(float), acc(a["attributes"]["POSITION"]).astype(float)
    G = np.zeros((len(p), len(d["em_bones"])))
    for k in range(4):
        np.add.at(G, (np.arange(len(p)), [d["em_bones"].index(names[x]) for x in J[:, k].astype(int)]), w[:, k])
    return p, G, acc(a["indices"]).reshape(-1, 3).astype(int), j


def mend_cinder(src, dst, d):
    """Only JOINTS_0 / WEIGHTS_0 of the vertices in front that hang on a hind bone; every other byte stays. The slab on the
    paw is rigid and has a twin on the left paw: it takes the twin's weights, the names of the sides swapped; a greave with
    a trace of the hind bone gives that trace to the paw."""
    raw, j, acc = read_glb(src)
    p, G, _, _ = gear(src, d)
    B = d["em_short"]
    hind = [B.index(n) for n in HIND]
    share = G[:, hind].sum(1)
    bad = np.flatnonzero((p[:, 2] < -0.3) & (share > 0.004))
    slab = p[bad[share[bad] > 0.3]]
    twin = (p[:, 0] < MIRROR - 0.3) & (p[:, 1] < slab[:, 1].max()) & (p[:, 2] < slab[:, 2].max()) & (G[:, B.index("0_Left_Limb_1")] > 0.3)
    N = G.copy()
    N[bad, B.index("0_Right_Limb_1")] += share[bad]
    N[np.ix_(bad, hind)] = 0
    for i in bad[share[bad] > 0.3]:
        N[i] = 0
        for k, x in enumerate(G[twin].mean(0)):
            if x > 0:
                N[i, B.index(B[k].replace("Left", "Right"))] = x
    J, w = top4(N[bad])
    a = j["meshes"][0]["primitives"][0]["attributes"]
    names = [j["nodes"][i]["name"] for i in j["skins"][0]["joints"]]
    to = np.array([names.index(n) for n in d["em_bones"]])
    jo, jt = acc(a["JOINTS_0"], True)
    wo, wt = acc(a["WEIGHTS_0"], True)
    assert wt == "<f4"
    out, js, ws = bytearray(raw), np.dtype(jt).itemsize * 4, 16
    for k, i in enumerate(bad):
        out[jo + i * js:jo + (i + 1) * js] = np.where(w[k] > 0, to[J[k]], 0).astype(jt).tobytes()
        out[wo + i * ws:wo + (i + 1) * ws] = w[k].astype(wt).tobytes()
    with open(dst, "wb") as f:
        f.write(out)
    return len(bad)


def ride(d, W, fr, p, G, side):
    """How far the gear on a front paw and shin moves off the coat under it (the nearest coat point at rest), studs."""
    m = (p[:, 2] < -0.3) & (p[:, 1] < 1.0) & ((p[:, 0] - MIRROR) * side > 0.3)
    if not m.any():
        return None
    b = (d["pos"][:, 2] < -0.3) & (d["pos"][:, 1] < 1.3) & ((d["pos"][:, 0] - MIRROR) * side > 0.3)
    c, cw, g, gw = d["pos"][b], W[b], p[m], G[m]
    near = np.array([np.argmin(((c - x) ** 2).sum(1)) for x in g])
    out = {}
    for tag, fs in fr.items():
        worst = 0
        for f in fs[::2]:
            v = np.linalg.norm(skin(d, gw, g, f) - skin(d, cw, c, f)[near], axis=1) - np.linalg.norm(g - c[near], axis=1)
            worst = max(worst, float(np.abs(v).max()))
        out[tag] = round(worst, 3)
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True)
    a.add_argument("--lune", default=os.environ.get("LUNE", "lune"))
    a.add_argument("--libs")
    a.add_argument("--cinder")
    a.add_argument("--render", action="store_true")
    a = a.parse_args()
    if a.libs:
        os.environ["MG_LIBS"] = a.libs
    os.makedirs(a.out, exist_ok=True)
    tmp = os.path.join("/tmp", "lew_wagi")
    os.makedirs(tmp, exist_ok=True)
    d, W = load()
    d["uv_gltf"] = np.stack([d["uv"][:, 0], d["uv"][:, 1]], 1)
    N, paw, tail = mend(d, W)
    p = d["pos"]
    fr = frames(d, a.lune, tmp)
    low = p[:, 1] < 1.25
    masks = {"lapa_PP": low & (p[:, 2] < 0) & (p[:, 0] > 0.3), "lapa_LP": low & (p[:, 2] < 0) & (p[:, 0] < -0.3),
             "lapa_PT": low & (p[:, 2] > 0.5) & (p[:, 0] > 0.45), "lapa_LT": low & (p[:, 2] > 0.5) & (p[:, 0] < -0.45),
             "ogon": (p[:, 2] > 1.68) & (np.abs(p[:, 0] - MIRROR) < 0.32), "reszta": ~(paw | tail)}
    B = d["em_short"]
    hind = [B.index(n) for n in HIND]
    front = p[:, 2] < 0
    info = {"zrodlo": "art/mounts/dump/mount_azgor.txt (EditableMesh zrzucony ze Studio, Assets.Mounts.mount_azgor)",
            "zmienione_wierzcholki": {"lapa": int(paw.sum()), "ogon": int((tail & (np.abs(N - W).max(1) > 1e-6)).sum()), "razem": int((np.abs(N - W).max(1) > 1e-6).sum()), "wszystkich": len(p)},
            "przednie_wierzcholki_na_kosciach_tylnych_nog": {"przed": int((W[front][:, hind].sum(1) > 0).sum()), "po": int((N[front][:, hind].sum(1) > 0).sum()),
                                                             "najwieksza_waga_przed": round(float(W[front][:, hind].sum(1).max()), 3)},
            "max_kosci_na_wierzcholek": int((N > 0).sum(1).max()), "max_blad_sumy_wag": float(np.abs(N.sum(1) - 1).max()),
            "rozciagniecie_krawedzi": {"opis": "dlugosc krawedzi w pozie / w spoczynku; zle_procent = krawedzie wydluzone lub skrocone o ponad polowe",
                                       "przed": stretch(d, W, fr, masks), "po": stretch(d, N, fr, masks)}}
    glb = os.path.join(a.out, "mount_azgor_wagi.glb")
    H = heal_dump(d, N, paw | tail)
    write_glb(glb, d, H)
    info["porownanie_ze_starym_modelem"] = check_glb(glb, d, H)
    info["rozciagniecie_krawedzi"]["plik_glb"] = stretch(d, H, fr, masks)
    info["wierzcholki_w_skrypcie_studio"] = write_studio(os.path.join(a.out, "lew_wagi_studio.luau"), d, W, N)
    sets = {k: os.path.join(HERE, "..", "..", "art", "mounts", "gear", f"gear_mountskin_{k}.glb") for k in ("lion_desert", "lion_sun", "lion_war", "cinder")}
    if a.cinder:
        sets["cinder_v2"], sets["cinder_v2_poprawiony"] = a.cinder, os.path.join(a.out, "gear_mountskin_cinder.glb")
        info["cinder_v2_poprawione_wierzcholki"] = mend_cinder(a.cinder, sets["cinder_v2_poprawiony"], d)
    G = {k: gear(v, d) for k, v in sets.items()}
    info["zbroje_odjazd_od_przedniej_lapy_studs"] = {k: {"prawa_przed": ride(d, W, fr, g[0], g[1], 1), "prawa_po": ride(d, N, fr, g[0], g[1], 1),
                                                         "lewa": ride(d, N, fr, g[0], g[1], -1)} for k, g in G.items()}
    if a.render:
        import lew_wagi_obraz as O
        info["ogon_przecina"] = O.crossings(d, W, N, fr, G, tail, skin)
        O.board(a.out, tmp, d, W, N, fr, skin, a.cinder and (sets["cinder_v2"], sets["cinder_v2_poprawiony"], gear, read_glb))
    with open(os.path.join(a.out, "pomiary.json"), "w") as f:
        json.dump(info, f, indent=1, ensure_ascii=False)
    for k in ("przed", "po", "plik_glb"):
        for t, v in info["rozciagniecie_krawedzi"][k].items():
            print(k, t, {m: (x["max"], x["min"], x["rozjazd_studs"], x["zle_procent"]) for m, x in v.items()})
    print(json.dumps({k: v for k, v in info.items() if k != "rozciagniecie_krawedzi"}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
