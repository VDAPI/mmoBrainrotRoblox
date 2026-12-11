"""Texture space of a pet (owner 2026-12-11): every texel of the UV map gets the surface point it shows (position,
normal, tangent frame, part, skin weights) by rasterising the triangles in UV space, so the paint and the fur relief
are computed in 3D (no seams, no painting by hand). Also the noise, the fur pattern and the ambient occlusion read
from the signed distance field.

Arrays: N texels in rows; positions in modelling units (Blender axes, +Z up, front +Y).
"""

import math

import numpy as np
from scipy import ndimage

# ------------------------------------------------------------------------------------------------------------ noise

_PERM = np.random.default_rng(7).permutation(256).astype(np.int64)
_PERM = np.concatenate([_PERM, _PERM])
_GRAD = np.random.default_rng(11).uniform(-1.0, 1.0, 256)


def _hash(ix, iy, iz):
    return _PERM[(_PERM[(_PERM[ix & 255] + iy) & 255] + iz) & 255]


def vnoise(p):
    """Smooth value noise in [-1, 1] at points p (N, 3)."""
    p = np.asarray(p, dtype=np.float64)
    i = np.floor(p).astype(np.int64)
    f = p - i
    u = f * f * f * (f * (f * 6 - 15) + 10)
    ix, iy, iz = i[:, 0], i[:, 1], i[:, 2]
    out = 0.0
    for dx in (0, 1):
        wx = u[:, 0] if dx else 1 - u[:, 0]
        for dy in (0, 1):
            wy = u[:, 1] if dy else 1 - u[:, 1]
            for dz in (0, 1):
                wz = u[:, 2] if dz else 1 - u[:, 2]
                out = out + wx * wy * wz * _GRAD[_hash(ix + dx, iy + dy, iz + dz)]
    return out


def fbm(p, freq, octaves=3, gain=0.5, seed=0.0):
    p = np.asarray(p, dtype=np.float64) * freq + seed * 17.31
    total = 0.0
    amp = 1.0
    norm = 0.0
    for _ in range(octaves):
        total = total + vnoise(p) * amp
        norm += amp
        amp *= gain
        p = p * 2.03 + 5.7
    return total / norm


def smooth(a, b, x):
    t = np.clip((np.asarray(x, dtype=np.float64) - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    """a..b by t; a colour (3,) or colours (N, 3) mixed by a per-texel t (N,) broadcasts per row."""
    t = np.asarray(t, dtype=np.float64)
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    if t.ndim == 1 and (a.ndim == 2 or b.ndim == 2 or a.shape == (3,) or b.shape == (3,)):
        t = t[:, None]
    return a * (1 - t) + b * t


def srgb_to_lin(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(c):
    c = np.clip(np.asarray(c, dtype=np.float64), 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def hexc(h):
    """'#RRGGBB' -> sRGB floats."""
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], dtype=np.float64)


# ----------------------------------------------------------------------------------------------------- rasterising


def rasterise(uv, tris, size):
    """Which triangle and barycentric weights each texel centre of a size x size map shows.
    uv: (L, 2) per loop in [0, 1] (v up); tris: (T, 3) loop indices. Returns (tri (S, S) int, bary (S, S, 3)),
    row = v (bottom row 0), col = u."""
    tri_of = np.full((size, size), -1, dtype=np.int32)
    bary = np.zeros((size, size, 3), dtype=np.float32)
    p = uv[tris] * size - 0.5  # (T, 3, 2) in texel centre coordinates
    lo = np.floor(p.min(axis=1)).astype(np.int64)
    hi = np.ceil(p.max(axis=1)).astype(np.int64)
    lo = np.clip(lo, 0, size - 1)
    hi = np.clip(hi, 0, size - 1)
    for t in range(len(tris)):
        x0, y0 = lo[t]
        x1, y1 = hi[t]
        xs = np.arange(x0, x1 + 1)
        ys = np.arange(y0, y1 + 1)
        gx, gy = np.meshgrid(xs, ys)
        a, b, c = p[t]
        det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(det) < 1e-12:
            continue
        l1 = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / det
        l2 = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / det
        l3 = 1 - l1 - l2
        eps = -1e-4
        inside = (l1 >= eps) & (l2 >= eps) & (l3 >= eps)
        if not inside.any():
            continue
        yy = gy[inside]
        xx = gx[inside]
        tri_of[yy, xx] = t
        bary[yy, xx, 0] = l1[inside]
        bary[yy, xx, 1] = l2[inside]
        bary[yy, xx, 2] = l3[inside]
    return tri_of, bary


def gather(values, tris, tri_of, bary, mask):
    """Per-loop values (L, k) interpolated at the covered texels (mask) -> (N, k)."""
    t = tri_of[mask]
    b = bary[mask]
    loops = tris[t]  # (N, 3)
    v = values[loops]  # (N, 3, k)
    return (v * b[:, :, None]).sum(axis=1)


def dilate(img, mask, pixels=8):
    """Fills the texels outside the islands (mask False) from the nearest covered texel, up to `pixels` away
    (mip maps and the import's resize then never pull in black)."""
    dist, (iy, ix) = ndimage.distance_transform_edt(~mask, return_indices=True)
    out = img[iy, ix]
    keep = (dist > pixels)[..., None] if img.ndim == 3 else dist > pixels
    return np.where(keep, out, out)  # everything filled: far texels unused anyway


# ---------------------------------------------------------------------------------------------------------- ambient


def sdf_sampler(field):
    """A function: points (N, 3) -> signed distance from the field (trilinear)."""
    d = field.d
    lo = field.lo
    vox = field.voxel

    def sample(pts):
        idx = ((np.asarray(pts) - lo) / vox).T
        return ndimage.map_coordinates(d, idx, order=1, mode='nearest')

    return sample


def ambient(sample, pos, nrm, step=0.03, count=5, strength=2.0):
    """Ambient occlusion from the distance field (Quilez): how much the field closes in along the normal."""
    occ = np.zeros(len(pos))
    w = 1.0
    for i in range(1, count + 1):
        h = step * i
        d = sample(pos + nrm * h)
        occ += (h - np.minimum(d, h)) * w
        w *= 0.6
    return np.clip(1 - strength * occ / step / 2.0, 0.0, 1.0)


def cavity(sample, pos, nrm, h=0.012):
    """Small-scale crease darkening (eye corners, the mouth's line, between toes)."""
    d = sample(pos + nrm * h)
    return np.clip(d / h, 0.0, 1.0)


# ------------------------------------------------------------------------------------------------------------- fur


def bone_frames(bones):
    """Per bone: head, unit direction, two unit cross axes."""
    out = []
    for b in bones:
        h = np.asarray(b.head, dtype=np.float64)
        d = np.asarray(b.tail, dtype=np.float64) - h
        ln = np.linalg.norm(d)
        d = d / ln if ln > 1e-9 else np.array([0, 1.0, 0])
        ref = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
        a1 = np.cross(d, ref)
        a1 /= np.linalg.norm(a1)
        a2 = np.cross(d, a1)
        out.append((h, d, a1, a2, ln))
    return out


def strands(pos, frame, across, along, seed=0.0):
    """Fur relief of one bone at `pos`: noise stretched along the bone (the comb direction): `across` / `along` are
    the frequencies (cells per unit) across and along the bone's axis."""
    h, d, a1, a2, _ln = frame
    q = pos - h
    c = np.stack([(q @ a1) * across, (q @ a2) * across, (q @ d) * along], axis=1)
    return vnoise(c + seed * 3.17)


def fur_height(pos, wts, frames, across=(26.0, 70.0), along=(3.0, 7.0), amps=(0.65, 0.35), top=3):
    """The fur's height field (about -1..1): each texel's top bones' strand patterns mixed by skin weight."""
    n = len(pos)
    out = np.zeros(n)
    order = np.argsort(-wts, axis=1)[:, :top]
    for k in range(top):
        bi = order[:, k]
        w = wts[np.arange(n), bi]
        for b in np.unique(bi):
            sel = (bi == b) & (w > 1e-3)
            if not sel.any():
                continue
            acc = np.zeros(sel.sum())
            for o, (ac, al, am) in enumerate(zip(across, along, amps)):
                acc += am * strands(pos[sel], frames[b], ac, al, seed=b * 1.7 + o * 9.1)
            out[sel] += w[sel] * acc
    return out


def tangent_normals(height_fn, pos, nrm, tan, bit, eps, strength):
    """Tangent-space normals (OpenGL: x along the tangent, y along the bitangent) of a height field given as a
    function of 3D points, by finite differences along the texel's own tangent frame."""
    h0 = height_fn(pos)
    hu = height_fn(pos + tan * eps)
    hv = height_fn(pos + bit * eps)
    du = (hu - h0) / eps * strength
    dv = (hv - h0) / eps * strength
    n = np.stack([-du, -dv, np.ones_like(du)], axis=1)
    n /= np.linalg.norm(n, axis=1)[:, None]
    return n, h0


def worley(p, freq, seed=0):
    """Cellular noise: (F1, F2) distances to the nearest two feature points (cells of 1/freq): scales, plates."""
    q = np.asarray(p, dtype=np.float64) * freq
    i = np.floor(q).astype(np.int64)
    f1 = np.full(len(q), 9.0)
    f2 = np.full(len(q), 9.0)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = i + np.array([dx, dy, dz])
                h = _hash(c[:, 0] + seed, c[:, 1], c[:, 2])
                fp = c + np.stack([(_PERM[h] / 255.0), (_PERM[h + 1] / 255.0), (_PERM[(h + 7) & 255] / 255.0)],
                                  axis=1) * 0.8 + 0.1
                d = np.linalg.norm(q - fp, axis=1)
                closer = d < f1
                f2 = np.where(closer, f1, np.minimum(f2, d))
                f1 = np.where(closer, d, f1)
    return f1, f2
