"""beard_stubble: a few days' growth, drawn, not modelled: a see-through skin of short strokes 0.004 over each face.

One mesh per face (the only beard made so): a piece of that face's own head mesh, so it follows every fold and never
stands off in profile. The picture is one for all: its colour is the strokes' pale grey (the game multiplies it by the
hair's colour, 30% darker), its alpha the growth, soft at the cheek, the lips, the ear and the throat.

    build_face(face_id) -> verts, normals, uvs, quads     (<= 1000 triangles)
    texture() -> PIL RGBA 512
    material(hair) -> the preview's Blender material

The mesh is placed as the head is (never moved by dopasowanie). Its UVs are the head's front view at the head's scale,
lowered by DROP; past the cheeks (|azimuth| > 40) and below the mouth they unroll, since seen from the front the cheek
before the ear and the throat have no width."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import rzezba as rz
import twarze
import wlosy as w
from zarost._skorupa import curve

SIZE = 512
LIFT = 0.004
DROP = 0.25  # the picture's centre under the head's
SIDE = 40.0  # degrees: past it the sheet runs on by azimuth
UP = 0.020  # the mouth over rzezba.MOUTH_Z (twarze.short)
_cache = {}

# the growth's edges on the unrolled sheet, height by |x|: the cheek (up to the hair before the ear) and the throat
CHEEK = curve({0: -0.163, 0.05: -0.166, 0.12: -0.178, 0.20: -0.222, 0.29: -0.250, 0.36: -0.215, 0.42: -0.130, 0.455: -0.020,
               0.48: 0.110, 0.56: 0.150})
THROAT = curve({0: -0.670, 0.12: -0.660, 0.25: -0.585, 0.36: -0.490, 0.45: -0.400, 0.56: -0.330})


def sheet(v, az):
    """Head-grid points (columns, rows, 3) -> their place on the unrolled sheet (x, z)."""
    a = np.degrees(az)[:, None]
    x = np.where(np.abs(a) > SIDE, np.sign(a) * (np.interp(SIDE, np.degrees(az), v[:, 24, 0]) + (np.abs(a) - SIDE) * 0.0046),
                 v[..., 0])
    z = v[..., 2].copy()
    for j in range(1, z.shape[1]):
        step = np.linalg.norm(v[:, j] - v[:, j - 1], axis=-1)
        low = w.smooth((-0.29 - v[:, j, 2]) / 0.06)  # on the way under the jaw the height gives way to the length
        z[:, j] = z[:, j - 1] - ((z0 := v[:, j - 1, 2] - v[:, j, 2]) + (step - z0) * low)
    return x, z


def build_face(face_id):
    v, n, uv, quads, _ = rz.head_grid(rz.Sculpt(twarze.FACES[face_id][0]))
    cols = rz.COLS // 2 * 2 + 1
    v, n = v[: cols * rz.ROWS], n[: cols * rz.ROWS]  # without the second points of the neck's seam
    P = v.reshape(cols, -1, 3)
    az = np.arctan2(P[:, 14, 0], P[:, 14, 1])
    az[0], az[-1] = -math.pi, math.pi
    x, z = sheet(P, az)
    uv = np.stack([0.5 - x / (2 * rz.FACE_HALF), np.maximum(0.5 + (z + DROP) / (2 * rz.FACE_HALF), 0.004)], -1).reshape(-1, 2)
    a = np.asarray(texture())[..., 3]
    front = np.abs(np.repeat(np.degrees(az), P.shape[1])) < 88
    at = np.stack([uv[:, 0], 1 - uv[:, 1]], -1) * SIZE
    used = []
    for q in map(list, quads):
        if max(q) >= len(front) or not front[q].all():
            continue
        lo, hi = np.clip([at[q].min(0) - 1, at[q].max(0) + 2], 0, SIZE).astype(int)
        if a[lo[1]:hi[1], lo[0]:hi[0]].max(initial=0) > 3:  # something is drawn there
            used.append(q)
    used = np.array(used)
    keep, new = np.unique(used, return_inverse=True)
    return (v + n * LIFT)[keep], n[keep], uv[keep], [tuple(int(i) for i in q) for q in new.reshape(-1, 4)]


def growth(x, z):
    """0..1: how thick the stubble is at a place of the sheet."""
    ax = np.abs(x)
    d = w.smooth((CHEEK(ax) - z) / (0.034 + 0.066 * w.smooth((ax - 0.12) / 0.15))) * w.smooth((z - THROAT(ax)) / 0.16)
    d = d * w.smooth((0.545 - ax) / 0.055)
    # bare round the lips, and thin between the moustache and the chin at the mouth's corners
    lips = np.hypot(x / 0.150, (z - rz.MOUTH_Z - UP + 0.002) / 0.058)
    d = d * w.smooth((lips - 0.82) / 0.38)
    d = d * (1 - 0.30 * np.exp(-((ax - 0.205) / 0.045) ** 2 - ((z + 0.300 - UP) / 0.07) ** 2))
    return d * (1 - 0.35 * w.smooth((0.022 - ax) / 0.022) * w.smooth((z + 0.250 - UP) / 0.02))  # the furrow under the nose


def lie(x, z):
    """Which way a hair lies on the sheet: down, on the cheeks forward too, on the lip outward."""
    ax = np.abs(x)
    out = 0.75 * w.smooth((z + 0.275) / 0.03) * w.smooth((0.20 - ax) / 0.06) * np.minimum(ax / 0.05, 1)
    fwd = 0.60 * w.smooth((ax - 0.14) / 0.16)
    dx = np.sign(x) * (out - fwd)
    k = np.hypot(dx, 1)
    return dx / k, -1 / k


def texture():
    if "t" in _cache:
        return _cache["t"]
    rng = np.random.default_rng(11)
    big = SIZE * 3
    px = 2 * rz.FACE_HALF / big
    u = (np.arange(big) + 0.5) * px - rz.FACE_HALF
    X, Z = np.meshgrid(-u, -u - DROP)
    soft = growth(X, Z)
    hair = Image.new("L", (big, big))
    tone = Image.new("L", (big, big), 236)
    da, dt = ImageDraw.Draw(hair), ImageDraw.Draw(tone)
    step = 0.0125  # one hair in a cell of a jittered grid: even, but in no rows
    gx, gz = np.meshgrid(np.arange(-0.55, 0.55, step), np.arange(-0.80, 0.20, step))
    x, z = ((c + rng.uniform(-0.5, 0.5, c.shape) * step * 1.5).ravel() for c in (gx, gz))
    d = growth(x, z)
    dx, dz = lie(x, z)
    turn = rng.normal(0, 0.20, len(x))
    dx, dz = dx * np.cos(turn) - dz * np.sin(turn), dx * np.sin(turn) + dz * np.cos(turn)
    for i in rng.permutation(np.flatnonzero(d > rng.uniform(0.02, 0.55, len(x)))):
        L = rng.uniform(0.016, 0.030) * (0.55 + 0.45 * d[i])
        a = [((rz.FACE_HALF - x[i] - s * dx[i] * L) / px, (rz.FACE_HALF - z[i] - DROP - s * dz[i] * L) / px)
             for s in (-0.5, 0.15, 0.5)]
        k = int(255 * rng.uniform(0.55, 0.95) * (0.45 + 0.55 * d[i]))
        t = int(rng.uniform(196, 256))
        for p, q, wd in ((a[0], a[1], 7), (a[1], a[2], 4)):
            da.line([p, q], fill=k, width=wd)
            dt.line([p, q], fill=t, width=wd + 2)
    hair, tone = (np.asarray(i.filter(ImageFilter.GaussianBlur(1.2)), float) / 255 for i in (hair, tone))
    al = 1 - (1 - 0.34 * soft) * (1 - 0.56 * hair)
    im = np.dstack([tone, tone, tone, al])
    im = im.reshape(SIZE, 3, SIZE, 3, 4).mean((1, 3))
    _cache["t"] = Image.fromarray((im * 255 + 0.5).clip(0, 255).astype(np.uint8), "RGBA")
    return _cache["t"]


def material(hair="#5A3A24"):
    """As the game shows it (SurfaceAppearance, AlphaMode Transparency): the texture x the colour, by the alpha."""
    import bpy
    import scena
    m = bpy.data.materials.new("beard_stubble")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.8
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = scena.load(texture(), "beard_stubble")
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs["Factor"].default_value = 1
    mul.inputs["B"].default_value = (*scena.lin(w.shade(hair, -0.3)), 1)
    nt.links.new(t.outputs["Color"], mul.inputs["A"])
    nt.links.new(mul.outputs["Result"], b.inputs["Base Color"])
    nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    return m
