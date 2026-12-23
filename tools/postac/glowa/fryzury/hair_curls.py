"""hair_curls: short springy curls. Thick locks that leave the scalp away from the crown and wind up into hooks and
swirls of 1 to 1.5 turns, big and lifted on the top, small and tight round the ears and at the nape, a few corkscrews
falling on the forehead; a darker cap underneath.

The curls share out the scalp among themselves (`spread`), so little of the cap shows. Each is drawn flat (a stem, then
a tightening spiral) round a point of the scalp and laid over the head; its open underside faces the scalp (6 triangles
a step); the free corkscrews are closed."""
import math

import numpy as np

import wlosy as w

LINE = w.Hairline({0: 0.345, 25: 0.330, 45: 0.27, 60: 0.17, 73: 0.00, 83: 0.04, 95: 0.14, 111: 0.11, 124: -0.10,
                   148: -0.21, 164: -0.25, 180: -0.27})
CROWN = np.array([0.0, -0.20, 0.62])  # the hair leaves this point on all sides
# the strand's section: across, up
OPEN = np.array([(-1.0, -0.75), (-0.62, 0.62), (0.30, 1.0), (1.0, -0.75)])
SHUT = np.array([(-1.0, -0.1), (-0.40, 0.85), (0.50, 0.85), (1.0, -0.1), (0.0, -0.7)])


def tube(k, P, U, hw, th, role, section=OPEN, v=(0.86, 0.22)):
    """A strand through P, U its back, hw / th its half width and height at each point."""
    n, m = len(P), len(section)
    T = w.unit(np.gradient(P, axis=0))
    U = w.unit(U - T * np.sum(U * T, -1, keepdims=True))
    S = np.cross(T, U)
    Q = P[:, None] + S[:, None] * (section[None, :, 0] * hw[:, None])[..., None] \
        + U[:, None] * (section[None, :, 1] * th[:, None])[..., None]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    u = k.rand(0, 1) + (section[:, 0] + 1) * hw.max() / 0.75
    uv = np.stack([np.broadcast_to(u, (n, m)), np.repeat((v[0] + (v[1] - v[0]) * L / L[-1])[:, None], m, 1)], -1)
    Q = np.vstack([Q.reshape(-1, 3), P[-1] + T[-1] * hw[-1] * 1.3])
    uv = np.vstack([uv.reshape(-1, 2), [u.mean(), v[1]]])
    wrap = section is not OPEN
    sides = range(m if wrap else m - 1)
    faces = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j)
             for i in range(n - 1) for j in sides]
    faces += [((n - 1) * m + j, (n - 1) * m + (j + 1) % m, n * m) for j in sides]
    a, b, c = Q[faces[1][0]], Q[faces[1][1]], Q[faces[1][2]]
    if np.cross(b - a, c - a) @ U[0] < 0:
        faces = [f[::-1] for f in faces]
    k.add(role, Q, w.vertex_normals(Q, faces), uv, faces)


def swirl(r, turns, stem, n, tight=0.34):
    """n points of a flat curl: `stem` studs along +y, bent a little the other way, then `turns` round from radius r
    to r * tight. The spiral's middle is the origin."""
    q, a, out = np.zeros(2), math.radians(100), []
    ds = r / 24
    s, turned, goal = 0.0, 0.0, turns * 2 * math.pi
    while turned < goal:
        if s < stem:
            da = -1.1 * ds / stem * math.sin(math.pi * s / stem)
        else:
            f = turned / goal
            da = ds / (r * (1 - (1 - tight) * f ** 0.8))
            turned += da
        out.append((*q, a, s))
        a += da
        q = q + ds * np.array([math.cos(a), math.sin(a)])
        s += ds
    out = np.array(out)
    # even steps by length and by turning together
    m = np.concatenate([[0], np.cumsum(ds / r * 0.24 + np.abs(np.diff(out[:, 2])))])
    out = np.stack([np.interp(np.linspace(0, m[-1], n), m, c) for c in out.T], -1)
    late = out[out[:, 3] > stem + r * 2]
    return out[:, :2] - (late[:, :2].min(0) + late[:, :2].max(0)) / 2, out[:, 3] / out[-1, 3]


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
    keep = P[:, 2] > LINE(np.arctan2(P[:, 0], P[:, 1])) + 0.02
    P, area = P[keep], area[keep]
    want = area / size(P) ** 4
    C = P[rng.choice(len(P), count, replace=False, p=want / want.sum())]
    for _ in range(9):
        near = np.argmin(np.linalg.norm(P[:, None] - C[None], axis=-1), 1)
        C = np.array([np.average(P[near == q], axis=0, weights=want[near == q]) for q in range(count)])
    return w.HEAD.snap(C), np.sqrt(np.array([area[near == q].sum() for q in range(count)]) / math.pi)


def curl(k, P0, r, hand=1, turn=0.0, turns=1.1, stem=0.22, lift=0.05, role="hair", n=13, fat=0.67, rise=0.03,
         tilt=0.0):
    """A lock that ends in a hook / swirl round P0: r the coil's radius, `lift` over the scalp, `rise` how much
    the coil's middle stands out, `tilt` how much its far edge does (studs a stud)."""
    q, t = swirl(r, turns, stem, n)
    B, A = frame(P0, turn)
    D = P0 + B * (q[:, :1] * hand) + A * q[:, 1:]
    S = w.HEAD.shoot(np.zeros_like(D), w.unit(D))
    N = w.HEAD.normal(S, 0.10)
    f = w.smooth(t / 0.22)
    P = S + N * np.maximum(-0.012 + (lift + 0.012) * f + rise * w.smooth((t - 0.5) / 0.5)
                           + tilt * q[:, 1] * f, -0.012)[:, None]
    # the back leans out from the coil's middle, so each turn shows as a step
    out = w.unit(P - (P0 + N * lift))
    U = w.unit(N + out * 0.45 * w.smooth((t - 0.3) / 0.3)[:, None])
    wd = (0.45 + 0.55 * w.smooth(t / 0.28)) * (1 - 0.80 * w.smooth((t - 0.40) / 0.60))
    tube(k, P, U, r * fat * wd, r * 0.50 * (0.45 + 0.55 * wd), role)


def spring(k, pts, r, turns=1.5, hand=1, role="hair", n=13, wide=0.050, phase=0.0):
    """A corkscrew: a ribbon wound round a guide of (az, el, lift) points that starts in the hair."""
    from fryzury.hair_short import guide
    C = guide(pts, n)
    t = np.linspace(0, 1, n)
    T = w.unit(np.gradient(C, axis=0))
    N = w.HEAD.normal(C, 0.10)
    N = w.unit(N - T * np.sum(N * T, -1, keepdims=True))
    S = np.cross(T, N)
    a = phase + hand * turns * 2 * math.pi * t
    R = N * np.cos(a)[:, None] + S * np.sin(a)[:, None]
    rad = r * (0.45 + 0.55 * w.smooth(t / 0.25)) * (1 - 0.50 * w.smooth((t - 0.65) / 0.35))
    wd = wide * (0.55 + 0.45 * w.smooth(t / 0.25)) * (1 - 0.72 * w.smooth((t - 0.60) / 0.40))
    tube(k, C + R * rad[:, None], R, wd, wd * 0.70, role, SHUT)


def build(seed=12):
    k = w.Kit(seed)
    k.cap(LINE, top=0.034, edge=0.014, band=0.16, nt=20, ns=7, role="hairdark")

    def size(P):  # small round the ears and at the nape, big on the top
        return 0.84 + 0.34 * w.smooth((P[:, 2] + 0.10) / 0.50) - 0.12 * (P[:, 1] > 0.15)

    C, R = spread(k.rng, 37, size)
    lit = {int(np.argmin(np.linalg.norm(C - w.on_head(*d), axis=-1)))
           for d in ((-18, 50), (62, 50), (188, 38), (-120, 50))}
    hand = 1
    for q in np.argsort(C[:, 2]):
        r = R[q] * k.rand(0.88, 1.06)
        P0 = C[q]
      
        P = w.HEAD.snap((P0 + frame(P0, 0)[1] * (0.30 if P0[1] < 0.2 else 0.12) * r)[None])[0]
        up = float(w.smooth((P[2] + 0.05) / 0.50))
        hand = hand if k.rand(0, 1) < 0.25 else -hand
        role = "hairlight" if int(q) in lit else "hairdark" if up < 0.02 else "hair"
        a, b, c = k.rand(-40, 40), k.rand(0.75, 1.20), r * k.rand(1.7, 2.3)
        lift = 0.022 + 0.030 * up + k.rand(-0.008, 0.008)
        # the sides stand out more; the back and the top have hoods and helmets to fit
        tilt = k.rand(0.10, 0.50) if abs(P[1]) < 0.35 and P[2] < 0.5 else k.rand(0.0, 0.16)
        curl(k, P, r, hand, a, turns=b, stem=c, lift=lift, rise=0.012 + 0.018 * up, tilt=tilt, role=role,
             n=12 + round(1.4 * up))
    # the whorl: the locks part here, one more covers it
    curl(k, w.on_head(170, 72), 0.125, -1, 75, turns=1.0, stem=0.26, lift=0.045, rise=0.02, n=13)
    # two more where the shares leave the cap bare: the left temple, the back
    curl(k, w.on_head(-66, 35), 0.100, 1, 15, turns=0.95, stem=0.19, lift=0.035, tilt=0.3, n=12)
    curl(k, w.on_head(131, 34), 0.100, -1, -20, turns=1.05, stem=0.20, lift=0.035, n=12)
    # corkscrews on the forehead
    for pts, r, tn, h, wd in (
        ([(8, 52, 0.05), (4, 41, 0.10), (-2, 30, 0.075), (-6, 18, 0.05)], 0.042, 1.5, 1, 0.056),
        ([(28, 48, 0.05), (26, 37, 0.09), (30, 23, 0.06)], 0.036, 1.3, -1, 0.050),
        ([(-27, 48, 0.05), (-32, 36, 0.09), (-32, 20, 0.06)], 0.038, 1.35, 1, 0.052),
    ):
        spring(k, pts, r, tn, h, n=11, wide=wd)
    return k
