"""The wild stallion of side_stable_stallion (2026-12-24): the bay horse without its saddle, bridle and straps.
The mount's mesh (art/mounts/dump/mount_horse.txt) carries its tack as separate shells: the body, the eyes, the mane and
the tail stay, and the places the tack was painted on the coat take a clean spot of the same texture. Writes
art/mounts/gear/gear_mountskin_horse_bare.glb, skinned to the mount's own bones and without a texture:
client/Util/QuestThings puts it on the horse like a look's gear (Util/MountGear) and gives it the horse's texture.
Run: python3 tools/mountgear/bare_horse.py"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
import mglib

NAME = 'gear_mountskin_horse_bare'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art', 'mounts', 'gear', NAME + '.glb')

m = mglib.Mount('mount_horse'); d = m.d
pos, faces, uv, tex = d['pos'], d['faces'], d['uv'].copy(), d['tex'].astype(float)

# shells: faces joined over edges that exactly two faces share
_, weld = np.unique(np.round(pos, 3), axis=0, return_inverse=True); weld = weld.ravel(); g = weld[faces]
edges = {}
for i, q in enumerate(g):
    for a, b in ((0, 1), (1, 2), (2, 0)): edges.setdefault((min(q[a], q[b]), max(q[a], q[b])), []).append(i)
pairs = np.array([v for v in edges.values() if len(v) == 2])
_, shell = connected_components(coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), (len(faces),) * 2))
size = np.bincount(shell); body = int(np.argmax(size))
centre = pos[faces].mean(1)
eyes = np.isin(size[shell], (56, 60)) & (centre[:, 1] > 4.8) & (centre[:, 2] < -2.7)
keep = (shell == body) | (centre[:, 2] > 1.3) | eyes
assert eyes.sum() == 116, 'the two eyes'

def colour(p): return tex[np.clip((p[..., 1] * 127.9).astype(int), 0, 127), np.clip((p[..., 0] * 127.9).astype(int), 0, 127)]

# the coat under and beside the tack: clean faces far from it give the colour
near, _ = cKDTree(pos[np.unique(faces[~keep])]).query(centre)
trunk = (shell == body) & (centre[:, 1] > 2.4) & (centre[:, 1] < 3.4) & (centre[:, 2] > 0.5) & (centre[:, 2] < 1.8)
coat = np.median(colour(uv[faces[trunk]].mean(1)), 0)
spots = np.nonzero(trunk)[0]
clean = uv[faces[spots[np.argmin(np.abs(colour(uv[faces[spots]]) - coat).sum((1, 2)))]]].mean(0)

saddle = (centre[:, 2] > -2.4) & (centre[:, 2] < 0.45) & (centre[:, 1] > 1.9) & (near < 0.45)
head = (centre[:, 1] > 4.1) & (centre[:, 2] < -2.2) & (centre[:, 2] > -3.2) & (near < 0.2)
eye = np.array([centre[eyes & (centre[:, 0] * s > 0)].mean(0) for s in (-1, 1)])
head &= np.min(np.linalg.norm(centre[:, None] - eye[None], axis=2), 1) > 0.13
corner = colour(uv[faces]); mid = colour(uv[faces].mean(1))
blue = lambda c: (c[..., 2] > c[..., 0] * 0.85) & (c.sum(-1) < 200)
mane = (blue(mid) | blue(corner).any(1)) & (centre[:, 1] > 3.5)
off = np.maximum(np.abs(corner - coat).sum(2).max(1), np.abs(mid - coat).sum(1))
paint = (shell == body) & ~mane & (saddle | head) & (off > 24)
print('coat', coat, 'faces', keep.sum(), 'repainted', paint.sum())

f = faces[keep]; p = paint[keep]
fn = np.cross(pos[f[:, 1]] - pos[f[:, 0]], pos[f[:, 2]] - pos[f[:, 0]])
wn = np.zeros((weld.max() + 1, 3))
for k in range(3): np.add.at(wn, weld[f[:, k]], fn)
wn /= np.linalg.norm(wn, axis=1, keepdims=True) + 1e-12
key = f + p[:, None] * len(pos)  # a repainted face's corners are vertices of their own
used, tri = np.unique(key, return_inverse=True); tri = tri.reshape(-1, 3)
src = used % len(pos); fresh = used >= len(pos)
uvs = np.where(fresh[:, None], clean, uv[src]); P = pos[src]; N = wn[weld[src]]
j, w = mglib.top4(m, m.W[src], [b['name'] for b in d['bones']])
mglib.write_glb(OUT, m, P, N, np.stack([uvs[:, 0], 1 - uvs[:, 1]], 1), j, w, tri, [], NAME)
print(OUT, len(P), 'vertices', len(tri), 'triangles')
