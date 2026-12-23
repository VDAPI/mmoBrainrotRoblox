"""Measures Grimrok's motions on his real mesh (film.luau's output, best at 60 fps):
  python3 -I art/zespol/bossy/anim-grimrok/pomiar.py MESHES film.json
Per action: the weapon at the blow (its edge ahead / to his left / up), how deep the weapon and the hands go under the
floor and into the body (studs, when), the feet's slide while they stand and how far they sink, the quickest turn of a
joint in a frame and the biggest move of any vertex in the action's first frames."""
import json, sys
import numpy as np
from scipy.spatial import cKDTree
sys.dont_write_bytecode = True

meshes, path = sys.argv[1:3]


def mat(c):
    m = np.eye(4); m[:3, 3] = c[:3]; m[:3, :3] = np.array(c[3:12]).reshape(3, 3); return m


for film in json.load(open(path)):
    d = json.load(open(f"{meshes}/Monsters.{film['model']}.json"))
    p = d["parts"][0]; m = p["mesh"]
    v0 = np.array(m["verts"], float).reshape(-1, 3)
    faces = np.array(m["faces"], int).reshape(-1, 3)
    names = [n.split(":")[-1] for n in m["boneNames"]]
    W = np.zeros((len(v0), len(names)))
    for i, s in enumerate(m["weights"]):
        for j in range(0, len(s), 2):
            W[i, s[j] - 1] += s[j + 1]
    W /= W.sum(1, keepdims=True)
    dom = np.array(names)[W.argmax(1)]
    q = v0 + p["cf"][:3] - np.array([-1.30, 2.07, 0.97])
    ax = np.array([-0.509, -0.283, -0.813]); along = q @ ax
    has = lambda *k: np.isin(dom, k)
    lh = np.char.find(dom, "LeftHand") >= 0
    weapon = np.where(lh & ((along > 0.45) | (along < -0.45)))[0]
    edge = np.where(lh & (along > 2.6))[0]
    free = np.where(np.char.find(dom, "RightHand") >= 0)[0]
    body = np.where(has("Hips", "Spine", "Spine1", "Spine2", "Head", "Neck", "LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg"))[0]
    feet = {"broni": np.where(has("LeftFoot", "LeftToeBase"))[0], "wolna": np.where(has("RightFoot", "RightToeBase"))[0]}
    # (the cloak hangs behind him: only faces of the body proper count, thin sheets give false depths)
    for st in film["states"]:
        V, B = [], []
        for f in st["frames"]:
            e = f["parts"][0]
            c = mat(e["cf"]); k = np.array(e["size"]) / np.array(p["size"])
            x = (v0 * k) @ c[:3, :3].T + c[:3, 3]
            ms = np.array([mat(b) for b in e["bones"]])
            x = np.concatenate([x, np.ones((len(x), 1))], 1)
            V.append(np.einsum("vb,bij,vj->vi", W, ms[:, :3, :], x, optimize=True)); B.append(ms[:, :3, :3])
        V, B = np.array(V), np.array(B)
        t = np.array([f["t"] for f in st["frames"]]) - 0.3
        act = t >= 0
        hit = st.get("hit")
        line = [st["state"]]
        if hit is not None:
            h = int(np.argmin(abs(t + 0.3 - hit)))
            # (the root's frame at the blow, a leap's landing taken off)
            e = V[h][edge].mean(0)
            line.append(f"cios {hit - 0.3:.2f} s: ostrze przod {-e[2]:.1f} lewo {-e[0]:.1f} wys {e[1]:.1f}")
        low = V[:, weapon, 1].min(1); i = low.argmin(); line.append(f"bron pod ziemia {max(0, -low[i]):.2f} @{t[i]:.2f}")
        low = V[:, free, 1].min(1); i = low.argmin(); line.append(f"dlon pod ziemia {max(0, -low[i]):.2f} @{t[i]:.2f}")
        worst = {}
        fn = faces[np.isin(faces, body).all(1)]
        for i in range(0, len(V), 3):
            tri = V[i][fn]; cen = tri.mean(1)
            nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9
            tree = cKDTree(cen)
            for what, idx in (("bron", weapon), ("wolna dlon", free)):
                dist, j = tree.query(V[i][idx], k=6)
                s = ((V[i][idx][:, None] - cen[j]) * nrm[j]).sum(-1)
                inside = (s < 0).all(1) & (dist[:, 0] < 2)
                dep = np.where(inside, dist[:, 0], 0)
                dep = np.sort(dep)[-5]
                if dep > worst.get(what, (0, 0))[0]:
                    worst[what] = (dep, t[i])
                if dep > 0.35:
                    worst[what + " s"] = worst.get(what + " s", 0) + 3 / film["fps"]
        line.append("w ciele " + (", ".join(f"{k} {a[0]:.2f} @{a[1]:.2f} ({worst.get(k + ' s', 0):.2f} s)" for k, a in worst.items() if isinstance(a, tuple)) or "nic"))
        for n, idx in feet.items():
            y = V[:, idx, 1].min(1); c = V[:, idx].mean(1)[:, [0, 2]] - np.array([[0, f["travel"]] for f in st["frames"]])
            slide = tot = 0; anchor = None
            for i in range(1, len(V)):
                if y[i] < 0.18 and y[i - 1] < 0.18:
                    if anchor is None: anchor = c[i - 1]
                    slide = max(slide, np.linalg.norm(c[i] - anchor))
                else: anchor = None
            line.append(f"stopa {n}: slizg {slide:.2f} pod {max(0, -y.min()):.2f}")
        R = np.einsum("fbij,fbkj->fbik", B[1:], B[:-1]); a = np.degrees(np.arccos(np.clip((np.trace(R, axis1=2, axis2=3) - 1) / 2, -1, 1)))
        i, j = np.unravel_index(a.argmax(), a.shape); line.append(f"obrot {a[i, j]:.0f} st/kl {names[j]} @{t[i + 1]:.2f}")
        # (a stop: nothing of him, the weapon's edge included, goes 0.9 studs, some 5 degrees of the arm, in 0.4 s)
        groups = [edge, free, np.where(has("Head"))[0], np.where(has("Spine2"))[0], *feet.values()]
        G = np.stack([V[:, g].mean(1) for g in groups], 1); w = round(0.4 * film["fps"]); stop = []
        for i in range(len(V) - w):
            if act[i] and np.linalg.norm(G[i:i + w + 1] - G[i], axis=2).max() < 0.9:
                if stop and t[i] <= stop[-1][1]: stop[-1][1] = t[i + w]
                else: stop.append([t[i], t[i + w]])
        line.append("bezruch: " + (", ".join(f"{a:.2f}-{b:.2f}" for a, b in stop) or "nie ma"))
        st0 = np.where(act)[0][:8]; mv = np.linalg.norm(np.diff(V[st0], axis=0), axis=2).max(1)
        line.append("poczatek: " + " ".join(f"{x:.1f}" for x in mv))
        print("\n    ".join([line[0] + ": " + "; ".join(line[1:4])] + ["; ".join(line[4:7]), "; ".join(line[7:])]), flush=True)
