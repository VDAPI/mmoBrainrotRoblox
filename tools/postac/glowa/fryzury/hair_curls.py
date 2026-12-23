"""hair_curls: short springy curls. Chunky locks that leave the scalp away from the crown, stand off it and end in open C
and S hooks, each rolled out of the head by its own angle and lifted to its own height, so the outline is uneven and
fluffy; only a few wind up to a whole coil. Small ones round the ears and at the nape, short wisps break the edge at the
nape and the temples, a few hooks fall on the forehead; a darker cap underneath.

The locks share out the scalp among themselves (`spread`), so little of the cap shows. Each is drawn flat (`hook`),
its plane is rolled about the stem and laid over the head (`curl`)."""
import math

import numpy as np

import wlosy as w

LINE = w.Hairline({0: 0.350, 25: 0.335, 45: 0.28, 60: 0.18, 73: 0.03, 83: 0.06, 95: 0.15, 111: 0.12, 124: -0.06,
                   148: -0.16, 164: -0.20, 180: -0.21})
CROWN = np.array([0.0, -0.20, 0.62])  # the hair leaves this point on all sides
# the strand's section: across, up (closed: the hooks stand off the head)
SLIM = np.array([(-1.0, -0.45), (-0.44, 0.85), (0.50, 0.78), (1.0, -0.45)])
WISP = np.array([(-1.0, -0.4), (0.0, 0.9), (1.0, -0.4)])


def tube(k, P, U, hw, th, role, section=SLIM, v=(0.86, 0.22)):
    """A strand through P, U its back, hw / th its half width and height at each point."""
    n, m = len(P), len(section)
    T = w.unit(np.gradient(P, axis=0))
    U = w.unit(U - T * np.sum(U * T, -1, keepdims=True))
    S = np.cross(T, U)
    # the edge inside a bend stays short of the bend's middle, or the strand folds over itself
    ds = np.linalg.norm(np.gradient(P, axis=0), axis=-1)
    bend = np.sum(np.gradient(T, axis=0) * S, -1) / ds
    x = section[None, :, 0] * hw[:, None]
    room = 0.80 / np.maximum(np.abs(bend), 1e-6)[:, None]
    x = np.where(x * bend[:, None] > 0, np.clip(x, -room, room), x)
    Q = P[:, None] + S[:, None] * x[..., None] \
        + U[:, None] * (section[None, :, 1] * th[:, None])[..., None]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    u = k.rand(0, 1) + (section[:, 0] + 1) * hw.max() / 0.75
    uv = np.stack([np.broadcast_to(u, (n, m)), np.repeat((v[0] + (v[1] - v[0]) * L / L[-1])[:, None], m, 1)], -1)
    Q = np.vstack([Q.reshape(-1, 3), P[-1] + T[-1] * hw[-1] * 1.6])
    uv = np.vstack([uv.reshape(-1, 2), [u.mean(), v[1]]])
    faces = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j)
             for i in range(n - 1) for j in range(m)]
    faces += [((n - 1) * m + j, (n - 1) * m + (j + 1) % m, n * m) for j in range(m)]
    a, b, c = Q[faces[1][0]], Q[faces[1][1]], Q[faces[1][2]]
    if np.cross(b - a, c - a) @ U[0] < 0:
        faces = [f[::-1] for f in faces]
    k.add(role, Q, w.vertex_normals(Q, faces), uv, faces)


def hook(r, turns, stem, sway, n, tight=0.55):
    """n points of a flat hook and how far along each is (0..1): `stem` studs along +y that sway `sway` radians the
    other way (0 = a C, 1 and more = an S), then `turns` round to +x from radius r down to r * tight. Its middle is the
    origin."""
    a, q, out, s, turned = math.pi / 2 + sway * 0.35, np.zeros(2), [], 0.0, 0.0
    ds, goal = r / 24, turns * 2 * math.pi + sway * 0.65
    while turned < goal:
        if s < stem:
            da = ds / stem * sway * math.pi / 2 * math.sin(math.pi * s / stem)
        else:
            da = -ds / (r * (1 - (1 - tight) * (turned / goal) ** 0.8))
            turned -= da
        out.append((*q, a, s))
        a += da
        q = q + ds * np.array([math.cos(a), math.sin(a)])
        s += ds
    out = np.array(out)
    m = np.concatenate([[0], np.cumsum(ds / r * 0.24 + np.abs(np.diff(out[:, 2])))])  # even by length and turning
    out = np.stack([np.interp(np.linspace(0, m[-1], n), m, c) for c in out.T], -1)
    return out[:, :2] - (out[:, :2].min(0) + out[:, :2].max(0)) / 2, out[:, 3] / out[-1, 3], stem / out[-1, 3]


def frame(P, turn):
    """The scalp's plane at P: (across, along), `along` = away from the crown, turned `turn` deg."""
    N = w.HEAD.normal(P[None], 0.08)[0]
    away = P - CROWN
    A = w.unit(away - N * (away @ N))
    B = np.cross(A, N)
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return B * c - A * s, A * c + B * s


def spread(rng, count, size):
    """`count` places on the scalp, each with the radius of its share; shares go as size(P) squared."""
    m = 3000
    i = np.arange(m) + 0.5
    az, z = i * 2.399963, 1 - 1.35 * i / m
    P = w.on_head(np.degrees(az), np.degrees(np.arcsin(z)))
    d = np.linalg.norm(P, axis=-1)  # a ray's share of the surface
    area = 2 * math.pi * 1.35 / m * d ** 2 / np.sum(P / d[:, None] * w.HEAD.normal(P, 0.05), -1)
    keep = P[:, 2] > LINE(np.arctan2(P[:, 0], P[:, 1])) + np.where(P[:, 1] < -0.1, 0.07, 0.02)
    P, area = P[keep], area[keep]
    want = area / size(P) ** 4
    C = P[rng.choice(len(P), count, replace=False, p=want / want.sum())]
    for _ in range(9):
        near = np.argmin(np.linalg.norm(P[:, None] - C[None], axis=-1), 1)
        C = np.array([np.average(P[near == q], axis=0, weights=want[near == q]) for q in range(count)])
    return w.HEAD.snap(C), np.sqrt(np.array([area[near == q].sum() for q in range(count)]) / math.pi)


def curl(k, P0, r, hand=1, turn=0.0, turns=0.65, stem=0.16, sway=0.4, roll=35.0, lift=0.05, role="hair", n=10, fat=0.68,
         tight=0.55, section=SLIM, tip=0.17, broad=1.5):
    """A lock that ends in a hook round P0: r the hook's radius, `lift` its height over the scalp, `roll` (deg) how far
    its plane turns out of the scalp about the stem, so the hook's far side stands off the head."""
    q, t, at = hook(r, turns, stem, sway, n, tight)
    B, A = frame(P0, turn)
    ro = math.radians(roll)
    x = q[:, 0] - q[0, 0]
    D = P0 + B * (q[:, :1] * hand * math.cos(ro)) + A * q[:, 1:]
    S = w.HEAD.shoot(np.zeros_like(D), w.unit(D))
    N = w.HEAD.normal(S, 0.10)
    f = w.smooth(t / max(at * 0.9, 0.22)) ** 0.8
    rise = 0.09 * np.tanh(x * math.sin(ro) / 0.09) * f * (1 - 0.25 * w.smooth((t - 0.70) / 0.30))  # the tip turns in
    P = S + N * np.maximum(-0.022 + (lift + 0.022) * f + rise, -0.022 + 0.040 * f)[:, None]
    late = P[t > at * 0.9]
    out = w.unit(P - (late.min(0) + late.max(0)) / 2)
    U = w.unit(N * math.cos(ro * 0.8) + out * ((0.40 + 0.8 * math.sin(ro)) * w.smooth((t - at * 0.5) / 0.35))[:, None])
    # broad on the scalp, narrower where it winds, a thin tip
    wd = (0.40 + 0.60 * w.smooth(t / 0.22)) * (1 + (broad - 1) * (1 - w.smooth((t - at * 0.6) / 0.35))) \
        * (1 - (1 - tip) * w.smooth((t - 0.50) / 0.50))
    tube(k, P, U, r * fat * wd, r * 0.44 * (0.40 + 0.60 * np.minimum(wd, 1.1)), role, section)


def at_z(az, z):
    """The point of the scalp at azimuth `az` and height `z`."""
    P = w.on_head(az, np.linspace(60, -50, 200))
    return P[int(np.argmin(np.abs(P[:, 2] - z)))]


def build(seed=12):
    k = w.Kit(seed)
    k.cap(LINE, top=0.036, edge=0.022, band=0.10, nt=20, ns=7, role="hairdark")

    def size(P):  # small round the ears and at the nape, big on the top
        return 0.80 + 0.40 * w.smooth((P[:, 2] + 0.10) / 0.50) - 0.10 * (P[:, 1] > 0.15)

    C, R = spread(k.rng, 42, size)

    def near(*d):
        return int(np.argmin(np.linalg.norm(C - w.on_head(*d), axis=-1)))
    lit = {near(*d) for d in ((-18, 50), (62, 50), (205, 42), (-120, 50))}
    coils = {near(*d) for d in ((40, 45), (-75, 38), (118, 40), (222, 18))}
    hand = 1
    for q in np.argsort(C[:, 2]):
        q = int(q)
        up = float(w.smooth((C[q][2] + 0.05) / 0.50))
        r = R[q] * k.rand(0.86, 1.14)
        hand = hand if k.rand(0, 1) < 0.25 else -hand
        side = abs(C[q][1]) < 0.35 and C[q][2] < 0.5
        ear = side and C[q][2] < 0.27
        r *= 0.84 if ear else 1.0
        lift = 0.044 + k.rand(0.0, 0.050) * (0.6 + 0.4 * up)
        role = "hairlight" if q in lit else "hair"
        if q in coils:
            curl(k, C[q], r * 0.85, hand, k.rand(-30, 30), turns=1.15, stem=r * 1.5, sway=0.3, roll=k.rand(8, 18),
                 lift=lift, role=role, n=13, tight=0.34)
            continue
        s_shape = k.rand(0, 1) < 0.45
        curl(k, C[q], r, hand, k.rand(-45, 45) * (0.4 if ear else 1), turns=k.rand(0.42, 0.62),
             stem=r * k.rand(1.7, 2.5), sway=k.rand(0.9, 1.3) if s_shape else k.rand(0.1, 0.4),
             roll=k.rand(30, 62) if side else k.rand(18, 50),
             lift=lift, role=role, n=10 if s_shape else 9, broad=1.35 if s_shape else 1.5)
    # the edge: wisps of uneven length that hang off the nape and flick aside
    for az, z, length, wide, h in (
        (126, 0.00, 0.17, 0.040, 1), (138, -0.06, 0.25, 0.054, -1), (151, -0.10, 0.17, 0.042, 1),
        (163, -0.11, 0.27, 0.058, 1), (176, -0.11, 0.18, 0.044, -1), (187, -0.12, 0.22, 0.050, 1),
        (200, -0.11, 0.29, 0.058, -1), (212, -0.09, 0.17, 0.042, 1), (223, -0.06, 0.26, 0.056, -1),
        (235, 0.00, 0.18, 0.042, 1),
    ):
        P0 = at_z(az, z)
        away = w.unit(P0 * np.array([1, 1, 0]))
        aside = np.cross(away, np.array([0, 0, 1.0])) * h

        def flow(p, t, away=away, aside=aside):
            a = -0.6 + 3.1 * t ** 1.5
            return np.array([0, 0, -math.cos(a)]) + aside * math.sin(a) + away * 0.5 * t
        P = k.comb(P0, flow, length, n=7, lift=(0.012, 0.045))
        t = np.linspace(0, 1, 7)
        wd = (0.7 + 0.3 * w.smooth(t / 0.3)) * (1 - 0.74 * w.smooth((t - 0.45) / 0.55))
        tube(k, P, np.broadcast_to(away, P.shape), wide * wd, wide * 0.62 * (0.4 + 0.6 * wd), "hair", WISP)
    # small hooks at the temples, one over the left ear
    for az, z, r, st, tn, h, a in (
        (67, 0.10, 0.040, 0.12, 0.40, 1, 8), (76, 0.03, 0.034, 0.10, 0.35, -1, 0),
        (-103, 0.19, 0.062, 0.17, 0.42, -1, -6), (-75, 0.03, 0.042, 0.12, 0.38, -1, -8),
    ):
        curl(k, at_z(az, z), r, h, a, turns=tn, stem=st, sway=0.6, roll=30, lift=0.030, n=6, fat=0.75,
             section=WISP, tip=0.25)
    # hooks on the forehead
    for az, el, r, st, tn, sw, h, a, ro in (
        (10, 36, 0.062, 0.17, 0.62, 1.0, -1, 10, 25), (-14, 33, 0.070, 0.19, 0.66, 0.4, 1, -8, 30),
        (32, 33, 0.056, 0.15, 0.60, 0.9, 1, 0, 25), (-38, 31, 0.058, 0.16, 0.55, 0.9, -1, 5, 25),
    ):
        curl(k, w.on_head(az, el), r, h, a, turns=tn, stem=st, sway=sw, roll=ro, lift=0.055, n=10)
    return k
