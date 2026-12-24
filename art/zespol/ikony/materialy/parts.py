# Monster parts, fishing finds and the pet treat: one function per icon.
import sys, time
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from lib import *


def n3(P, scale, seed=0, octaves=4):
    """3D value noise 0..1."""
    P = np.asarray(P, float) * scale + 100
    g = np.random.default_rng(seed).random((24, 24, 24))
    out, amp, tot = 0, 1., 0
    for _ in range(octaves):
        q = np.moveaxis(np.mod(P, 24), -1, 0)
        out = out + amp * map_coordinates(g, q.reshape(3, -1), order=1, mode='grid-wrap').reshape(P.shape[:-1])
        tot += amp
        amp *= .5
        P = P * 2.03
    return out / tot


def nrm(V, F):
    F = np.asarray(F)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V)
    for k in range(F.shape[1]):
        np.add.at(N, F[:, k], fn)
    return norm(N)


def fur2(name, V, F, count, length, root, tip, comb=(0, 0, -1), lay=.8, clump=.7, per=26, radius=.0045, wild=.18, seed=2,
         keep=None, curl=.0, mat=None):
    """Combed fur of real curves: `comb` direction (3,) or f(P) -> (n,3); lay 0 upright .. 1 flat; clumped tips."""
    r = np.random.default_rng(seed)
    V, F = np.asarray(V, float), np.asarray([f for f in F if len(f) == 4])
    N = nrm(V, F)
    A = np.linalg.norm(np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]), axis=1)
    f = F[r.choice(len(F), count, p=A / A.sum())]
    a, b = r.random((2, count, 1))
    w = [(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b]
    P = sum(V[f[:, k]] * w[k] for k in range(4))
    M = norm(sum(N[f[:, k]] * w[k] for k in range(4)))
    if keep is not None:
        q = keep(P)
        P, M = P[q], M[q]
    n = len(P)
    cb = comb(P) if callable(comb) else np.broadcast_to(np.asarray(comb, float), P.shape)
    cb = cb - M * (cb * M).sum(1, keepdims=True)
    ln = (length(P) if callable(length) else np.full(n, length)) * r.uniform(.6, 1.15, n)
    dr = norm(M * (1 - lay) + norm(cb) * lay + r.normal(size=(n, 3)) * wild)
    ci = r.choice(n, max(1, n // per), replace=False)
    _, near = cKDTree(P[ci]).query(P)
    c = ci[near]
    K = 7
    t = np.linspace(0, 1, K)[None, :, None]
    ln_ = ln[:, None, None]
    own = P[:, None] + dr[:, None] * ln_ * t + (cb * ln[:, None])[:, None] * t ** 2 * .35 - M[:, None] * ln_ * t ** 2 * .22
    lead = own[c]
    k = clump * t ** 1.3
    Q = own * (1 - k) + (lead + (P - P[c])[:, None] * .25) * k
    if curl:
        Q = Q + np.sin(t * 7 + r.random((n, 1, 1)) * 6) * ln_ * curl * t
    hc = bpy.data.hair_curves.new(name)
    hc.add_curves([K] * n)
    hc.attributes['position'].data.foreach_set('vector', Q.astype(np.float32).ravel())
    ra = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT')
    ra.data.foreach_set('value', np.tile(radius * np.array([1, 1, .95, .85, .65, .4, .1], np.float32), n))
    tone = (r.uniform(.72, 1.2, n) * (.6 + .8 * r.random(n // per + 1)[near % (n // per + 1)]))
    col = mixc(lin(root) * .35, lin(root), sm(0, .35, t[0, :, 0]))
    col = mixc(col, lin(tip), sm(.35, 1, t[0, :, 0]))
    col = np.concatenate([np.clip(col[None] * tone[:, None, None], 0, 1), np.ones((n, K, 1))], -1)
    at = hc.attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    at.data.foreach_set('color', col.ravel().astype(np.float32))
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = NT(m)
    cc = nt.n('Attribute', dict(attribute_name='Col')).outputs[0]
    p = nt.n('BsdfPrincipled', Base_Color=cc, Roughness=.5)
    nt.set(p, 'Specular IOR Level', .3)
    tr = nt.n('BsdfTranslucent', Color=cc)
    nt.n('OutputMaterial', Surface=nt.n('MixShader', _0=.2, _1=p.outputs[0], _2=tr.outputs[0]).outputs[0])
    hc.materials.append(m)
    ob = bpy.data.objects.new(name, hc)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = bpy.data.objects['root']
    return ob


def leather(c='#5A3820', **k):
    return pbr('leather', c, rough=.55, coat=.15, mottle=(9, .4), bump=(35, .3), ao=.7, edge=('#B98A58', .5, .02), **k)


def rings(P, T, S, U, w, h, i0, i1, count, r, mat, jit=.0):
    """Cord wound round a spine between samples i0..i1."""
    m = 26 * count
    a = np.linspace(0, 2 * np.pi * count, m)
    f = np.linspace(i0, i1, m)
    g = lambda A: np.stack([np.interp(f, np.arange(len(P)), A[:, k]) for k in range(3)], -1)
    ww, hh = np.interp(f, np.arange(len(P)), w), np.interp(f, np.arange(len(P)), h)
    Q = g(P) + g(S) * (np.cos(a) * (ww + r * .5))[:, None] + g(U) * (np.sin(a) * (hh + r * .5))[:, None]
    Q += np.random.default_rng(1).normal(size=(m, 1)) * jit
    L = Loft(Q, np.full(m, r), up=(0.1, 1, .13), m=10)
    return L.build('cord', mat)


def horn(pts, rad, colf, flat=.8, n=260, m=72, ridges=None, noise=.03, up=(0, 1, 0), e=1., **mk):
    """Horn / claw / tusk: returns (Loft, w)."""
    t = np.linspace(0, 1, n)
    P = spline(t, pts)
    w = curve(t, rad)
    if ridges:
        w = w * (1 + ridges(t))
    L = Loft(P, w, w * flat, up=up, m=m, e=e)
    nz = n3(L.G, 5, 3)
    L.G = L.G + (L.G - P[:, None]) * ((nz - .5) * noise * 2)[..., None]
    uu, vv = L.uv[..., 0], L.uv[..., 1]
    c = colf(uu, vv, n3(L.G * [1, 1, 1], 7, 5), n3(np.stack([uu * 3, vv * 14, vv * 0], -1), 3, 8))
    mk = dict(dict(rough=.32, coat=.35, mottle=(14, .18), bump=(40, .12), ao=.45), **mk)
    L.build('horn', pbr('horn', 'Col', **mk), c)
    return L, w


# ------------------------------------------------------------------------------------------------------- horns
def bear_claw():
    pts = [(-.62, 0, .62), (-.42, 0, .86), (.02, 0, .86), (.42, 0, .5), (.55, 0, -.08), (.42, 0, -.62)]

    def col(u, v, a, s):
        c = mixc(lin('#8A5E38'), lin('#2A1910'), sm(.12, .6, u + (a - .5) * .25))
        c = mixc(c, lin('#D2B083'), sm(.62, .8, s) * (1 - sm(.4, .85, u)) * .6)
        return c * (.6 + .8 * s)[..., None]
    L, w = horn(pts, [(0, .19), (.12, .27), (.35, .26), (.7, .14), (.93, .045), (1, .008)], col, .72, ridges=None, noise=.05,
                edge=('#C9A070', .3, .03))
    lm = leather('#4A2C18')
    rings(L.P, L.T, L.S, L.U, L.w, L.a, 30, 52, 4, .032, lm)
    # fur cuff
    k = 30
    cu = Loft(L.P[:k * 1], np.linspace(.2, .285, k), np.linspace(.17, .215, k), up=(0, 1, 0), m=40)
    cu.build('cuff', pbr('sk', '#2A1A10', mottle=None, bump=None, ao=0))
    F = grid_faces(k, 40)
    T0 = L.T[8]
    fur2('fur', cu.G.reshape(-1, 3), F, 9000, .36, '#4E2F18', '#B98550', comb=-T0, lay=.72, per=60, clump=.8, wild=.14, radius=.006)
    fur2('fur2', cu.G.reshape(-1, 3), F, 3500, .2, '#4E2F18', '#9A6A3C', comb=T0, lay=.8, per=50, clump=.8, wild=.14, radius=.006, seed=5)
    render('bear_claw', (0, -8, 0), fix=1.12)


def basilisk_fang():
    pts = [(-.62, .1, .66), (-.36, .05, .52), (.06, 0, .16), (.36, 0, -.34), (.4, 0, -.92)]

    def col(u, v, a, s):
        c = mixc(lin('#EFE6BE'), lin('#A9C24A'), sm(.35, .95, u + (a - .5) * .3))
        c = mixc(c, lin('#4E6A1C'), sm(.8, 1, u) * .7)
        c = mixc(c, lin('#5E4A22'), (1 - sm(.0, .3, u + (s - .5) * .35)) * .85)
        gv = np.exp(-((v - .47) / .03) ** 2) * sm(.2, .35, u) * (1 - sm(.85, .95, u))
        return mixc(c * (.7 + .55 * s)[..., None], lin('#2F4A10'), gv * .85)
    L, w = horn(pts, [(0, .33), (.15, .32), (.4, .26), (.75, .14), (.95, .045), (1, .008)], col, .8, noise=.04, coat=.7, rough=.2,
                edge=None)
    bz = pbr('bronze', '#8A6A34', rough=.35, metal=.85, mottle=(8, .45), bump=(30, .3), edge=('#F0D48A', .9, .03))
    n = 40
    q = np.linspace(-.3, .72, n)
    P = spline(np.linspace(0, 1, 260), pts)
    for i0, i1, x in ((0, 14, 1.22), (14, 40, 1.12), (40, 52, 1.2)):
        s = L.P[i0:i1]
        Loft(s, L.w[i0:i1] * x, L.a[i0:i1] * x, up=(0, 1, 0), m=48).build('cap', bz)
    for a in np.linspace(0, 2 * np.pi, 9)[:-1]:
        p = L.P[27] + L.S[27] * math.cos(a) * L.w[27] * 1.12 + L.U[27] * math.sin(a) * L.a[27] * 1.12
        ball('rv', bz, p, .035, n=12)
    c = L.P[0] - L.T[0] * .1
    an = np.linspace(0, 2 * np.pi, 9)[:-1]
    tube('ring', bz, [c + L.T[0] * -.06 + L.T[0] * -math.cos(k) * .12 + L.S[0] * math.sin(k) * .12 for k in an], .032, closed=True)
    # venom drops
    v = pbr('ven', '#B6F03A', rough=.05, coat=1, mottle=None, bump=None, ao=0, trans=.4, emit=('#8FE020', .9))
    t = L.P[-1]
    k = np.linspace(0, 1, 30)
    Loft(np.array([t + [0, -.02, .1 - .3 * q] for q in k]), .075 * np.sqrt(np.clip(np.sin(np.pi * k ** 1.8), 0, 1)) + .002, up=(0, 1, 0), m=24).build('drop', v)
    p = L.at(.55, .47)
    render('basilisk_fang', (0, -6, 0))


def imp_horn():
    t = np.linspace(0, 1, 9)
    a = np.radians(200 - 330 * t)
    r = .62 * (1 - .38 * t)
    pts = [(r[i] * math.cos(a[i]) * 1. + .1 * t[i], -.35 * t[i], r[i] * math.sin(a[i]) - .1) for i in range(9)]

    def rid(q):
        f = q * 17
        s = f - np.floor(f)
        return .17 * (s ** .6) * (1 - q) ** .4 * (1 - sm(.8, .95, q)) - .06

    def col(u, v, a, s):
        f = u * 17
        q = f - np.floor(f)
        c = mixc(lin('#8E2A18'), lin('#1C0D0C'), sm(.25, .85, u + (a - .5) * .25))
        c = c * (.35 + .95 * q ** .8)[..., None] * (.6 + .8 * s)[..., None]
        c = mixc(c, lin('#F07A3A'), sm(.8, 1, q) * .45 * (1 - sm(.6, .9, u)))
        return mixc(c, lin('#FF7A1C'), sm(.88, .97, u))
    L, w = horn(pts, [(0, .27), (.2, .26), (.5, .18), (.85, .07), (1, .012)], col, .9, n=520, ridges=rid, noise=.04, edge=None)
    i = -1
    base = pbr('b', '#2A1512', rough=.7, mottle=(12, .5), bump=(25, .8), ao=.6)
    V = L.P[0] - L.T[0] * .03
    Loft(np.array([V, V + L.T[0] * .1]), [.29, .28], [.27, .25], up=(0, 1, 0), m=40).build('base', base)
    lm = leather('#3E2418')
    rings(L.P, L.T, L.S, L.U, L.w, L.a, 14, 44, 3, .03, lm)
    d = L.P[28] + [0, -.3, 0]
    tube('cd', lm, [d, d + [-.1, -.04, -.14], d + [-.06, -.05, -.32], d + [-.14, -.02, -.46]], [.024, .02, .016], n=40)
    render('imp_horn', (6, 10, 0))


def troll_tusk():
    pts = [(-.62, 0, -.62), (-.22, 0, -.68), (.24, 0, -.46), (.5, 0, .02), (.42, 0, .52), (.2, 0, .84)]

    def col(u, v, a, s):
        c = mixc(lin('#A8976A'), lin('#EFE4C4'), sm(.2, .8, u))
        c = mixc(c, lin('#5A5A2A'), (1 - sm(.1, .45, u + (a - .5) * .5)) * .75)
        c = mixc(c, lin('#4A3A1E'), sm(.6, .72, s) * (1 - sm(.6, .95, u)) * .7)
        return c * (.65 + .65 * a)[..., None]
    L, w = horn(pts, [(0, .33), (.2, .34), (.5, .27), (.8, .16), (.95, .09), (.985, .07), (1, .02)], col, .85, noise=.07,
                ridges=lambda t: .03 * np.sin(t * 60) * (1 - t), edge=('#FFF6DC', .35, .03))
    ir = pbr('iron', '#4A4642', rough=.45, metal=.85, mottle=(9, .5), bump=(24, .5), edge=('#C8BFB0', .9, .03))
    for i0, i1, x in ((66, 72, 1.12), (72, 92, 1.06), (92, 98, 1.12)):
        Loft(L.P[i0:i1], L.w[i0:i1] * x, L.a[i0:i1] * x, up=(0, 1, 0), m=48).build('b', ir)
    for a in np.linspace(0, 2 * np.pi, 11)[:-1]:
        ball('r', ir, L.P[82] + L.S[82] * math.cos(a) * L.w[82] * 1.07 + L.U[82] * math.sin(a) * L.a[82] * 1.07, .035, n=12)
    # moss at the root
    k = 58
    fur2('moss', L.G[:k].reshape(-1, 3), grid_faces(k, 72), 9000, .055, '#3E5218', '#8FAE3C', lay=.3, per=12, clump=.5, wild=.6,
         radius=.006, keep=lambda P: n3(P, 3.2, 4) > .56)
    # carved notches (tribal rings)
    dk = pbr('dk', '#3A2A18', rough=.7, mottle=None, bump=None, ao=0)
    for i in (150, 160):
        rings(L.P, L.T, L.S, L.U, L.w - .014, L.a - .014, i, i + .5, 1, .012, dk)
    render('troll_tusk', (0, 0, 0))


# ------------------------------------------------------------------------------------------------------- hides
def strap(mat, c, rx, rz, x, w=.09, th=.03, e=.8, tilt=0., buckle=None):
    """Belt round a bundle lying along X at x."""
    a = np.linspace(0, 2 * np.pi, 90)
    cs, sn = np.cos(a), np.sin(a)
    P = np.stack([np.full(90, x) + tilt * sn, np.sign(cs) * abs(cs) ** e * rx, np.sign(sn) * abs(sn) ** e * rz], -1) + c
    N = norm(np.stack([0 * a, cs / rx, sn / rz], -1))
    X = np.array([1., 0, 0])
    V = np.stack([P - X * w - N * th, P - X * w + N * th * .7, P - X * w * .8 + N * th, P + X * w * .8 + N * th, P + X * w + N * th * .7, P + X * w - N * th], 1)
    return mesh('strap', V.reshape(-1, 3), grid_faces(90, 6), mat)


def mammoth_hide():
    lm = leather('#6A4022')
    n, m = 60, 64
    x = np.linspace(-.8, .8, n)
    for z, ry, rz, sx, sd in ((-.3, .5, .27, 1., 1), (.14, .47, .26, .96, 2)):
        prof = (1 - np.abs(x / .84) ** 5) ** .5
        P = np.stack([x * sx, 0 * x, z + .03 * np.sin(x * 4 + sd)], -1)
        L = Loft(P, ry * (.75 + .25 * prof), rz * (.7 + .3 * prof), m=m, e=.8)
        L.build('b', pbr('skin', '#3A281C', mottle=(8, .4), rough=.8, ao=.6))
        q = L.G.reshape(-1, 3)
        out = lambda S: np.stack([np.sign(S[:, 0]) * (np.abs(S[:, 0]) / .8) ** 4 * 1.2, -.25 + 0 * S[:, 0], -1 + 0 * S[:, 0]], -1)
        near = lambda S: (np.abs(np.abs(S[:, 0]) - .36) > .1)
        fur2('f', q, grid_faces(n, m), 60000, .42, '#54331E', '#C4966A', comb=out, lay=.86, per=70, clump=.72, wild=.1, radius=.0042,
             seed=sd, keep=near, curl=.09)
        fur2('u', q, grid_faces(n, m), 16000, .15, '#3A2414', '#7A5634', comb=out, lay=.7, per=40, clump=.7, wild=.25, radius=.006, seed=sd + 7, curl=.03, keep=lambda S: np.abs(np.abs(S[:, 0]) - .36) > .06)
    gm = pbr('bone', '#E6D8B4', rough=.35, coat=.4, mottle=(10, .3), edge=('#FFFFFF', .3, .02))
    for sx in (-.36, .36):
        strap(lm, (0, 0, -.08), .6, .57, sx, .085, .035, .75)
        horn_ = [(sx - .16, -.68, -.02), (sx, -.72, .03), (sx + .17, -.68, .1)]
        Loft(spline(np.linspace(0, 1, 30), horn_), curve(np.linspace(0, 1, 30), [(0, .02), (.3, .05), (.7, .045), (1, .008)]), up=(0, 1, .1), m=16).build('tg', gm)
    render('mammoth_hide', (24, 0, 26), spp=28, fix=1.55)


def roll(turns=2.3, r0=.1, r1=.4, tail=.75, n=260):
    """Section (y, z) of a rolled sheet with a loose tail lying to -y."""
    a = np.linspace(0, turns * 2 * np.pi, n)
    r = r0 + (r1 - r0) * a / a[-1]
    a0 = a - a[-1] - np.pi / 2
    P = np.stack([-r * np.cos(a0), r * np.sin(a0)], -1)
    k = np.linspace(0, 1, 60)[1:]
    end = P[-1]
    T = np.stack([end[0] - k * tail, end[1] - .03 * np.sin(k * 5) - .0 * k], -1)
    return np.vstack([P, T])


def wyvern_hide():
    Q = roll(2.2, .12, .43, .62)
    ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    s = np.linspace(0, ln[-1], 420)
    Q = np.stack([np.interp(s, ln, Q[:, k]) for k in (0, 1)], -1)
    m = 200
    x = np.linspace(-1, 1, m)
    # ragged outline
    half = .78 + .05 * np.sin(s * 5.1) + .07 * (np.random.default_rng(3).random(60)[(s * 14).astype(int) % 60] - .5) * sm(.6, 1, s / s[-1]) - .18 * sm(.86, 1, s / s[-1])
    V = np.zeros((420, m, 3))
    V[..., 0] = half[:, None] * x
    V[..., 1] = Q[:, None, 0]
    V[..., 2] = Q[:, None, 1] + .012 * np.sin(V[..., 0] * 9 + s[:, None] * 4)
    U = np.stack(np.meshgrid(s / s[-1], (x + 1) / 2, indexing='ij'), -1)
    H, W = 900, 1800
    vv, uu = np.meshgrid(np.linspace(0, 1, H), np.linspace(0, 1, W), indexing='ij')
    st, sr, sh, sid = scales(uu, vv, 58, 17, point=.6)
    mid = np.exp(-((vv - .5) / .16) ** 2)
    nz, nf = vnoise((H, W), (6, 14), 2), vnoise((H, W), (60, 120), 3, 3)
    c = mixc(lin('#5E7034'), lin('#2A3A1E'), mid)
    c = mixc(c, lin('#A8A052'), sm(.62, .95, np.abs(vv - .5) * 2) * .7)
    c = c * ((.35 + .95 * st) * (1 - .75 * sm(.84, .97, sr)) * (.7 + .6 * sid) * (.65 + .7 * nz) * (.7 + .6 * nf))[..., None] * 1.25
    c = c + (np.clip(c * 2.4 + .02, 0, 1) - c) * (sm(.62, .78, sr) * (1 - sm(.82, .9, sr)) * sm(.4, .9, st) * .75)[..., None]
    outer = pbr('sc', image('c', np.clip(c, .003, 1)), rough=.34, coat=.4, metal=.1, mottle=None, bump=(40, .15), himg=image('h', sh * .8 + nf * .1), hs=1., hd=.05, ao=.6)
    inner = pbr('in', '#B08A58', rough=.8, mottle=(7, .35), bump=(30, .4), ao=.75)
    ob = mesh('hide', V.reshape(-1, 3), grid_faces(420, m), outer, U.reshape(-1, 2))
    ob.data.materials.append(inner)
    md = ob.modifiers.new('s', 'SOLIDIFY')
    md.thickness, md.offset, md.material_offset, md.material_offset_rim = .035, 0, 1, 1
    # dorsal spines on the outer turn and the tail
    sp = pbr('spine', '#2A2418', rough=.3, coat=.5, mottle=(10, .3), edge=('#C9BE88', .5, .02))
    i0 = int(420 * .55)
    tg = norm(np.gradient(np.column_stack([0 * s, Q]), axis=0))
    for i in range(i0 - 10, 332, 11):
        nn = np.array([0, -tg[i, 2], tg[i, 1]])
        c0 = np.array([0, *Q[i]])
        if np.dot(nn, c0) < 0:
            nn = -nn
        for dx, k in ((0, 1.), (-.13, .5), (.13, .5)):
            b = c0 + [dx, 0, 0]
            cone('sp', sp, b, b + nn * .17 * k + tg[i] * .12 * k, .046 * k + .008, m=10)
    lm = leather('#5A3418')
    i1 = int(np.argmin(np.abs(s - ln[259])))
    i00 = int(np.argmin(np.abs(s - ln[int(260 * (1 - 1 / 2.2))])))
    C_ = Q[i00:i1]
    C_ = np.vstack([C_, C_[:1]])
    from scipy.ndimage import gaussian_filter1d
    C_ = np.stack([gaussian_filter1d(C_[:, k_], 5, mode='wrap') for k_ in (0, 1)], -1)
    N_ = norm(C_)
    for sx in (-.43, .43):
        X_ = np.array([-.065, -.065, -.05, .05, .065, .065]) + sx
        O_ = np.array([0, .04, .05, .05, .04, 0])
        G_ = np.stack([np.broadcast_to(X_, (len(C_), 6)), C_[:, :1] + N_[:, :1] * O_, C_[:, 1:] + N_[:, 1:] * O_], -1)
        mesh('strap', G_.reshape(-1, 3), grid_faces(len(C_), 6), lm)
    bz = pbr('bz', '#B08A40', rough=.3, metal=.9, mottle=(9, .3), edge=('#FFE8A0', .8, .02))
    for sx in (-.43, .43):
        a = math.radians(215)
        q = np.array([sx, math.cos(a) * .5, -math.sin(a) * .5 * .55 + .0])
        q = np.array([sx, -.43, .25])
        tube('bk', bz, [q + np.array(k) for k in ((-.09, -.04, -.06), (.09, -.04, -.06), (.09, .03, .08), (-.09, .03, .08))], .018, closed=True, n=60)
    render('wyvern_hide', (32, 0, 34), spp=44)


def ent_bark():
    n, m = 300, 260
    z = np.linspace(-1, 1, n)
    x = np.linspace(-1, 1, m)
    Z, X = np.meshgrid(z, x, indexing='ij')
    a = X * 1.15
    w = .62 + .05 * np.sin(Z * 4) + .05 * n3(np.stack([Z * 0, Z, Z * 0], -1), 5, 3)
    top = .1 * n3(np.stack([X, X * 0, X * 0], -1), 6, 9) + .16 * (np.random.default_rng(4).random(40)[((X + 1) * 14).astype(int)] - .5)
    Zs = Z * (.92 + np.where(Z > 0, top, -top[:, ::-1]) * 1.2)
    warp = X * 4.2 + 1.5 * n3(np.stack([X * 1.2, Z * 1.5, 0 * X], -1), 2, 5) + .35 * n3(np.stack([X * 3, Z * 5, 0 * X], -1), 2, 6)
    rid = np.abs(np.mod(warp * 1.15, 1) - .5) * 2
    row = np.floor(warp * 1.15)
    brk = sm(.03, .13, np.abs(np.mod(Z * (1.1 + .35 * np.sin(row * 2.4)) + row * .377 + .5 * n3(np.stack([X, Z, X * 0], -1), 5, 2), 1) - .5))
    pl = np.clip(1 - rid ** 2.2, 0, 1) ** .7 * (.45 + .55 * brk)
    fine = n3(np.stack([X * 6, Z * 1.6, 0 * X], -1), 5, 7)
    h = pl * .16 + fine * .08 + .05 * n3(np.stack([X * 2, Z * 2, 0 * X], -1), 2, 15)
    R = .62 + h
    P = np.stack([np.sin(a) * R * (w / .62), -np.cos(a) * R + .45, Zs], -1)
    c = mixc(lin('#1E140C'), lin('#7A5C38'), sm(.1, .95, pl * .75 + fine * .35))
    c = mixc(c, lin('#B99A6A'), sm(.8, 1.1, pl * .75 + fine * .45) * .8)
    ms = sm(.52, .66, n3(P, 2.2, 21)) * sm(-.7, .5, Z * .5 + X * -.6)
    c = mixc(c, lin('#5C7A26') * (.5 + fine)[..., None], ms * .8)
    glow = (1 - sm(.0, .22, pl)) * sm(.5, .62, n3(P, 1.8, 31))
    out = pbr('bark', 'Col', rough=.85, mottle=(18, .3), bump=(30, .6), ao=.85, aod=.2, spec=.25, emit=('Glow', 1.4))
    P0 = P
    ob = mesh('bark', P.reshape(-1, 3), grid_faces(n, m), out, col=c.reshape(-1, 3))
    ga = ob.data.color_attributes.new('Glow', 'FLOAT_COLOR', 'POINT')
    gc = np.ones((n * m, 4), np.float32)
    gc[:, :3] = (lin('#7ADF2A') * glow[..., None]).reshape(-1, 3)
    ga.data.foreach_set('color', gc.ravel())
    # inner side
    Pi = np.stack([np.sin(a) * .56 * (w / .62), -np.cos(a) * .56 + .45, Zs], -1)
    ci = mixc(lin('#8E6236'), lin('#D9B070'), n3(np.stack([X * 12, Z * 1.2, 0 * X], -1), 3, 11))
    inn = pbr('wood', 'Col', rough=.7, mottle=(10, .25), bump=(30, .4), ao=.7)
    mesh('in', Pi.reshape(-1, 3), grid_faces(n, m, flip=True), inn, col=ci.reshape(-1, 3))
    idx = np.concatenate([np.arange(m), np.arange(1, n) * m + m - 1, (n - 1) * m + np.arange(m - 2, -1, -1), np.arange(n - 2, 0, -1) * m])
    A, B = P.reshape(-1, 3)[idx], Pi.reshape(-1, 3)[idx]
    k = len(idx)
    mesh('rim', np.vstack([A, B]), [(i, (i + 1) % k, (i + 1) % k + k, i + k) for i in range(k)], pbr('w2', '#C99C5E', rough=.75, mottle=(24, .4), bump=(50, .6), ao=.4))
    fur2('moss', P.reshape(-1, 3), grid_faces(n, m), 26000, .07, '#3E5A18', '#A6C24A', lay=.4, per=14, clump=.5, wild=.6, radius=.005,
         keep=lambda S: n3(S, 2.2, 21) + .1 * S[:, 2] - .12 * S[:, 0] > .64)
    # shelf fungus
    fm = pbr('fung', 'Col', rough=.5, coat=.2, mottle=(9, .2), ao=.6)
    for px, pz, r in ((.22, -.12, .2), (.32, -.36, .15), (.1, -.36, .11)):
        an = math.asin(min(.95, px / .75))
        c0 = np.array([px, -math.cos(an) * .74 + .47, pz])
        q = np.linspace(0, 1, 30)
        ph = np.linspace(0, 2 * np.pi, 50)
        A_, B_ = np.meshgrid(q, ph, indexing='ij')
        G = np.stack([np.cos(B_) * A_ * r * 1.2, np.sin(B_) * A_ * r, .07 * (1 - A_ ** 2.5) + .01 * np.sin(B_ * 7) * A_], -1) + c0
        G2 = np.stack([np.cos(B_) * A_ * r * 1.2, np.sin(B_) * A_ * r, -.03 * (1 - A_ ** 2)], -1) + c0
        cc = mixc(lin('#7A3E18'), lin('#E9A050'), sm(.2, .8, A_ + .15 * np.sin(A_ * 22)))
        cc = mixc(cc, lin('#FFF0CC'), sm(.86, .97, A_))
        mesh('f', G.reshape(-1, 3), grid_faces(30, 50), fm, col=cc.reshape(-1, 3))
        mesh('f', G2.reshape(-1, 3), grid_faces(30, 50, flip=True), fm, col=(0 * cc + lin('#D9C29A')).reshape(-1, 3))
    render('ent_bark', (28, 14, 24))


# ------------------------------------------------------------------------------------------- crystals and stones
def rime_crystal():
    m = crystal('ice', '#5FB4E0', '#F2FDFF', glow=.38, trans=.25, er=.025)
    m2 = crystal('ice2', '#2E86C4', '#C8F2FF', glow=.45, trans=.25, er=.025)
    r = np.random.default_rng(6)
    d = np.array([.12, 0, 1.])
    gem('c', m2, (0, 0, 0), d, 1.12, .23, 6, .42)
    gem('c', m2, (0, 0, 0), -d, .85, .22, 6, .5)
    for a, l, y in ((62, .92, -.1), (118, .88, -.15), (28, .74, -.2), (152, .7, -.1), (-30, .7, -.2), (-68, .62, -.25), (208, .72, -.15), (246, .6, -.2)):
        q = math.radians(a - 7)
        dd = np.array([math.cos(q), y - .1, math.sin(q)])
        gem('s', m, dd * .05, dd, l, .095, 6, .6)
        # feathery hoar needles along every arm
        for f in np.linspace(.32, .8, 5):
            for sg in (-1, 1):
                e = q + sg * math.radians(52)
                gem('n', m, dd * l * f, (math.cos(e), -.25 + r.normal() * .1, math.sin(e)), .24 * (1.15 - f) + .05, .026, 5, .7)
    for _ in range(34):
        v = norm(r.normal(size=3) * [1, .7, 1])
        v[1] = -abs(v[1])
        gem('k', m, v * .1, v, r.uniform(.25, .42), .035, 5, .7)
    render('rime_crystal', (0, 0, 0), warm=(1, .93, .84))


def find_frost_shard():
    m = crystal('ice', '#0E5FA8', '#A8ECFF', glow=.42, trans=.3, scale=1.6, er=.03)
    d = norm(np.array([.55, 0, 1.]))
    gem('a', m, (-.28, 0, -.3), d, 1.35, .27, 5, .55, .8)
    gem('b', m, (-.28, 0, -.3), -d + np.array([.1, 0, 0]), .62, .26, 5, .7, .8)
    gem('c', m, (-.1, -.12, -.25), (.95, -.1, .5), .62, .13, 5, .6)
    gem('d', m, (-.35, -.1, -.2), (-.45, -.1, 1), .6, .12, 5, .6)
    sn = crystal('fr', '#8FD0F0', '#FFFFFF', glow=.4, trans=.1, er=.02, scale=5)
    r = np.random.default_rng(2)
    for _ in range(26):
        q = np.array([-.26, -.12, -.3]) + r.normal(size=3) * [.13, .05, .05]
        gem('f', sn, q, (r.normal(), -.6, r.normal()), r.uniform(.12, .24), .045, 5, .6)
    render('find_frost_shard', (0, 0, 0))


def find_ember_shard():
    m = crystal('fire', '#7A1002', '#FF8A26', glow=.75, trans=.1, scale=1.9, er=.03)
    st = pbr('crust', '#231A18', rough=.6, mottle=(8, .5), bump=(20, .8), ao=.6, edge=('#A8603A', .6, .03))
    gem('a', m, (0, 0, -.5), (-.22, 0, 1), 1.55, .24, 5, .7, 1.1)
    gem('b', m, (.1, -.05, -.5), (.5, -.1, 1), 1.05, .17, 5, .7, 1.05)
    gem('c', m, (-.1, -.05, -.5), (-.85, -.1, .8), .75, .14, 5, .7, 1.05)
    gem('d', m, (.1, -.1, -.5), (1, -.1, .45), .58, .11, 5, .7)
    r = np.random.default_rng(4)
    for i in range(15):
        a = r.uniform(0, 6.28)
        q = np.array([math.cos(a) * .34 * r.uniform(.3, 1), math.sin(a) * .22 - .06, -.52 + r.uniform(-.1, .1)])
        rock('r', st, q, r.uniform(.11, .2), i, sub=2, cuts=10)
    em = emissive('sp', '#FF9A3A', 1.6)
    for _ in range(9):
        ball('e', em, r.uniform(-1, 1, 3) * [.5, .1, .6] + [0, -.3, .3], r.uniform(.009, .02), n=8)
    render('find_ember_shard', (4, 0, 0))


def slab_text(im_w, im_h, strokes, width):
    """Distance based carving mask of rune strokes (polylines in 0..1)."""
    y, x = np.mgrid[0:im_h, 0:im_w]
    x, y = x / (im_w - 1), y / (im_h - 1)
    d = np.full((im_h, im_w), 9.)
    asp = im_h / im_w
    for s in strokes:
        for (x0, y0), (x1, y1) in zip(s[:-1], s[1:]):
            dx, dy = x1 - x0, (y1 - y0) * asp
            t = np.clip(((x - x0) * dx + (y - y0) * asp * dy) / (dx * dx + dy * dy), 0, 1)
            d = np.minimum(d, np.hypot(x - x0 - t * dx, (y - y0) * asp - t * dy))
    return d / width


def giant_rune():
    n, m = 330, 240
    z, x = np.linspace(0, 1, n), np.linspace(0, 1, m)
    st = [[(.5, .92), (.72, .77), (.5, .62), (.28, .77), (.5, .92)], [(.5, .62), (.5, .1)], [(.74, .56), (.5, .42), (.26, .56)],
          [(.74, .38), (.5, .24), (.26, .38)], [(.5, .8), (.5, .74)]]  # invented sign, no real rune
    D = slab_text(m, n, st, .032)
    Z, X = np.meshgrid(z, x, indexing='ij')
    p = np.stack([X * 1.4, 0 * X, Z * 2], -1)
    k = n3(p, 3, 3)
    # outline of a broken standing stone
    hw = .62 - .14 * Z ** 2.5 + .07 * (n3(np.stack([Z * 0 + (X > .5), Z * 2, 0 * Z], -1), 3, 8) - .5)
    U = (X - .5) * 2
    Xs = U * hw
    Zs = (Z - .5) * 1.9 + (.16 * (n3(np.stack([X * 2, X * 0, X * 0], -1), 3, 5) - .5) - .12 * U ** 2) * sm(.5, 1, Z) * 1.4
    ed = np.maximum(np.abs(U), np.abs(Z - .5) * 2)
    bev = sm(.8, 1., ed) ** 1.6
    chip = np.round(k * 9) / 9
    groove = 1 - sm(.55, 1.25, D)
    y = -.2 + bev * .16 - chip * .07 + groove * .075 - .03 * n3(p, 9, 6)
    c = mixc(lin('#2E3640'), lin('#7C8894'), sm(.25, .75, n3(p, 5, 12)))
    c = c * (.75 + .5 * n3(p, 14, 13))[..., None]
    fr = sm(.56, .68, n3(p, 3, 17) + .16 * (Z - .5))
    c = mixc(c, lin('#E6F6FF'), fr * .8 * (1 - groove))
    c = mixc(c, lin('#8FE4FF'), groove)
    halo = np.exp(-np.clip(D - 1, 0, None) * .55) * .22
    gl = lin('#3FB8FF') * (groove * 1.6 + halo)[..., None] + lin('#D8FAFF') * (1 - sm(.2, .7, D))[..., None] * 1.3
    P = np.stack([Xs, y, Zs], -1)
    em = image('e', gl)
    mt = pbr('st', 'Col', rough=.75, mottle=(14, .3), bump=(28, .7), ao=.6, aod=.12, emit=(em, 1.1), edge=None)
    mesh('slab', P.reshape(-1, 3), grid_faces(n, m, flip=True), mt, np.stack([X, Z], -1).reshape(-1, 2), c.reshape(-1, 3))
    idx = np.concatenate([np.arange(m), np.arange(1, n) * m + m - 1, (n - 1) * m + np.arange(m - 2, -1, -1), np.arange(n - 2, 0, -1) * m])
    A = P.reshape(-1, 3)[idx]
    B = A * [.97, 1, .97] + [0, .36, 0]
    M_ = (A + B) / 2 + np.random.default_rng(1).normal(size=A.shape) * .008
    q = len(idx)
    side = pbr('sd', '#59636E', rough=.8, mottle=(7, .5), bump=(14, 1.), ao=.6, edge=('#C4D0DA', .6, .03))
    mesh('side', np.vstack([A, M_, B]), [(i + o, (i + 1) % q + o, (i + 1) % q + q + o, i + q + o) for i in range(q) for o in (0, q)], side)
    ic = crystal('ice', '#4AA6DC', '#E8FBFF', glow=.35)
    r = np.random.default_rng(3)
    for i in range(9):
        b = np.array([-.62 + r.uniform(0, .5), -.1 + r.uniform(-.1, .1), -.93])
        gem('i', ic, b, (r.normal() * .5 - .2, -.2, 1), r.uniform(.18, .42), .06, 5, .6)
    for i in range(6):
        b = np.array([.35 + r.uniform(0, .25), -.05 + r.uniform(-.1, .1), -.93])
        gem('i', ic, b, (r.normal() * .4 + .3, -.2, 1), r.uniform(.12, .28), .05, 5, .6)
    render('giant_rune', (8, -5, -24))


def golem_core():
    import bmesh
    lava = pbr('lava', '#FF8A2A', rough=.5, mottle=(5, .5), bump=(8, .4), ao=0, emit=('#FF5A10', 2.6))
    ball('core', lava, (0, 0, 0), .74, n=48)
    st = pbr('st', '#5A524C', rough=.7, mottle=(6, .45), bump=(16, .9), ao=.65, aod=.15, edge=('#C9B49A', .7, .035))
    g = (1 + 5 ** .5) / 2
    ico = [norm(np.array(v, float)) for a in (-1, 1) for b in (-g, g) for v in ((0, a, b), (a, b, 0), (b, 0, a))]
    ico = np.array(ico)
    do = []
    for i in range(12):
        for j in range(i):
            for k in range(j):
                if all(np.dot(ico[p], ico[q]) > .4 for p, q in ((i, j), (j, k), (i, k))):
                    do.append(norm(ico[i] + ico[j] + ico[k]))
    do = np.array(do)
    ln = pbr('ln', '#FF9030', mottle=None, bump=None, ao=0, emit=('#FF4A08', 1.3))
    for i, c in enumerate(ico):
        vs = do[np.argsort(-(do @ c))[:5]]
        a = norm(np.cross(c, (.2, .3, 1)))
        b = np.cross(c, a)
        an = np.argsort(np.arctan2(vs @ b, vs @ a))
        vs = vs[an]
        cen = vs.mean(0)
        rr = np.random.default_rng(i)
        push = 1 + rr.uniform(0, .06)
        o = cen + (vs - cen) * .87
        V = np.vstack([o * .72, o * 1. * push, (cen + (o - cen) * .82) * 1.09 * push + 0])
        F = [(k, (k + 1) % 5, (k + 1) % 5 + 5, k + 5) for k in range(5)] + [(k + 5, (k + 1) % 5 + 5, (k + 1) % 5 + 10, k + 10) for k in range(5)] + [(10, 11, 12, 13, 14)]
        mesh('p', V, F, st, smooth=False)
        # rune ring on every plate
        q = cen * 1.095 * push
        q = c * np.dot((cen * 1.09 * push), c)
        R_ = .24
        # invented signs only (no real runes)
        rn = [[(0, 1), (.55, .35), (0, -.3), (-.55, .35), (0, 1)], [(0, -.3), (0, -1)]], \
             [[(-.6, .9), (.1, 0), (-.6, -.9)], [(.0, .9), (.7, 0), (.0, -.9)]], \
             [[(-.6, .9), (.6, .9), (-.6, -.9), (.6, -.9), (-.6, .9)]], \
             [[(-.65, .65), (.65, .65), (.65, -.65), (-.65, -.65), (-.65, .65)], [(0, .25), (0, -.25)]]
        for st_ in rn[i % 4]:
            pts = np.array([q + (a * x_ + b * y_) * R_ * .85 for x_, y_ in st_])
            for A0, A1 in zip(pts[:-1], pts[1:]):
                Loft(np.array([A0 + (A1 - A0) * k_ for k_ in np.linspace(0, 1, 6)]), .026, .014, up=c, m=8).build('rn', ln)
    r = np.random.default_rng(8)
    for i in range(7):
        a = r.uniform(0, 6.28)
        rock('ch', st, (math.cos(a) * 1.0, -.45, math.sin(a) * 1.0), r.uniform(.045, .09), i, sub=2)
    render('golem_core', (14, 8, 20), fix=.96)


# --------------------------------------------------------------------------------------------------- sea finds
def shell(mat_out, mat_in, half, flip=1, tilt=0., size=1., ribs=16, elong=1., y0=0.):
    """One valve: bowl with growth rings and ribs; hinge at origin, opens to -Z local."""
    n, m = 90, 160
    r = np.linspace(0, 1, n)
    a = np.linspace(0, 2 * np.pi, m)
    A, B = np.meshgrid(r, a, indexing='ij')
    ed = 1 + .035 * np.sin(B * ribs) * A + .03 * np.sin(B * 5 + 1)
    X = np.cos(B) * A * ed * .8 * elong
    Y = np.sin(B) * A * ed * .72
    bowl = .34 * (1 - A ** 2.2) ** .8
    ringz = .022 * np.sin(A * 34 + np.sin(B * 3)) * sm(.15, .4, A) + .02 * np.sin(B * ribs) * A
    out = np.stack([X, Y, -bowl - .035 + ringz], -1)
    inn = np.stack([X * .97, Y * .97, -bowl * .9 + .03 * np.sin(B * ribs) * A ** 6 * .5], -1)
    return out, inn, A, B


def oyster(name, pcol, outc, innc, pearl_hook, pr=.33, ribs=16, elong=1., eul=(0, 0, 0), lid=True):
    out, inn, A, B = shell(None, None, 1, ribs=ribs, elong=elong)
    nz = n3(out, 4, 3)
    co = mixc(lin(outc[0]), lin(outc[1]), sm(.3, .7, nz * .6 + .4 * (.5 + .5 * np.sin(A * 34 + np.sin(B * 3)))))
    ci = mixc(lin(innc[0]), lin(innc[1]), sm(.25, .95, A + (nz - .5) * .5))
    ci = mixc(ci, lin(innc[2]), .45 * sm(.5, .7, n3(inn, 3, 9)))
    mo = pbr('so', 'Col', rough=.6, mottle=(14, .3), bump=(24, .7), ao=.6)
    mi = pbr('si', 'Col', rough=.18, coat=.9, metal=.25, mottle=(5, .12), bump=(9, .12), ao=.6)

    def place(P, ang):
        P = P.reshape(-1, 3) + [0, -.72, 0]          # hinge at the back edge
        P = rot(P, (ang, 0, 0))
        return P + [0, .72, 0]
    for ang, up in ((0, 1), (0, -1))[:2 if lid else 1]:
        o_, i_ = out.copy(), inn.copy()
        if up < 0:
            o_[..., 2] *= -1
            i_[..., 2] *= -1
        ang = 0 if up > 0 else 0
        def pl(P):
            P = P.reshape(-1, 3) - [0, .7, 0]
            P = rot(P, (0 if up > 0 else -74, 0, 0))
            return P + [0, .7, 0]
        mesh('o', pl(o_), grid_faces(90, 160, flip=up < 0), mo, col=co.reshape(-1, 3))
        mesh('i', pl(i_), grid_faces(90, 160, flip=up > 0), mi, col=ci.reshape(-1, 3))
        k = 160
        Ra, Rb = pl(o_[-1]), pl(i_[-1])
        mesh('r', np.vstack([Ra, Rb]), [(i, i + 1, i + 1 + k, i + k) for i in range(k - 1)], mo, col=np.vstack([co[-1], co[-1]]) * 1.4)
    # soft bed + pearl
    bed = pbr('bed', innc[1], rough=.2, coat=.8, mottle=(6, .25), bump=(12, .3), ao=.7)
    q, a = np.meshgrid(np.linspace(0, 1, 40), np.linspace(0, 2 * np.pi, 120), indexing='ij')
    w = 1 + .1 * np.sin(a * 7) * q + .05 * np.sin(a * 13 + 1) * q
    G = np.stack([np.cos(a) * q * w * .56 * elong, np.sin(a) * q * w * .46 - .04, -.17 + .13 * np.sin(q * np.pi) + .035 * np.sin(a * 13) * q ** 2 - .12 * q ** 4], -1)
    mesh('bed', G.reshape(-1, 3), grid_faces(40, 120), bed)
    ball('pearl', pearl_hook, (0, -.1, .1), pr, n=72)
    render(name, eul)


def find_pearl():
    def hk(N, p, c, out):
        f = N.n('LayerWeight', Blend=.45).outputs['Facing']
        N.set(p, 'Base Color', N.ramp(f, [(0, '#FFF9F0'), (.4, '#F2DDD8'), (.7, '#BFC8DC'), (1, '#8A86A8')]))
    m = pbr('pearl', '#F4ECE2', rough=.16, coat=1., mottle=None, bump=None, ao=.45, sss=.1, hook=hk)
    oyster('find_pearl', None, ('#5E5244', '#A8977A'), ('#F6ECE4', '#B9A8B8', '#C8E0E0'), m, .34, 9, 1.08, (28, 0, 16))


def find_black_pearl():
    """Bare black pearl in a silver sea claw setting of black coral, clearly unlike the white one."""
    def hk(N, p, c, out):
        f = N.n('LayerWeight', Blend=.4).outputs['Facing']
        f = N.math('ADD', f, N.math('MULTIPLY', N.math('SUBTRACT', N.noise(1.6, 3, .5, 1.), .5), .35))
        c2 = N.ramp(f, [(0, '#2A2A3C'), (.3, '#0E0E18'), (.5, '#3A2460'), (.65, '#2F8A98'), (.85, '#C07AD8')])
        N.set(p, 'Base Color', c2)
        N.set(p, 'Emission Color', c2)
        N.set(p, 'Emission Strength', .5)
    m = pbr('bp', '#1A1A28', rough=.12, coat=1., metal=.45, mottle=None, bump=None, ao=.3, hook=hk)
    oyster('find_black_pearl', None, ('#3A3346', '#8A7CA0'), ('#8A8CC0', '#3A4468', '#6AC8C0'), m, .44, 16, 1.12, (38, 0, -20), lid=False)


def find_ink():
    gl = bpy.data.materials.new('glass')
    gl.use_nodes = True
    N = NT(gl)
    f = N.n('LayerWeight', Blend=.35).outputs['Facing']
    nz = N.noise(2.2, 5, .6, 2.)
    c = N.mix(N.math('MULTIPLY', nz, .5), lin('#0A0814'), lin('#3A2A6A'))
    c = N.mix(f, c, lin('#8FA8C8'))
    p = N.n('BsdfPrincipled', Base_Color=c, Roughness=.06)
    N.set(p, 'Coat Weight', 1.)
    N.n('OutputMaterial', Surface=p.outputs[0])
    n = 160
    t = np.linspace(0, 1, n)
    z = curve(t, [(0, -.8), (.06, -.82), (.12, -.76), (.5, -.1), (.72, .2), (.8, .28), (.93, .46), (.96, .5), (1, .52)])
    r = curve(t, [(0, .02), (.06, .5), (.12, .62), (.5, .72), (.72, .36), (.8, .22), (.93, .2), (.96, .27), (1, .24)])
    Loft(np.stack([0 * z, 0 * z, z], -1), r, up=(0, 1, 0), m=96).build('gl', gl)
    ck = pbr('cork', '#A8784A', rough=.85, mottle=(16, .5), bump=(26, .9), ao=.5, edge=('#E0B888', .4, .03))
    Loft(np.array([[0, 0, .46], [0, 0, .74], [0, 0, .77]]), [.17, .21, .18], up=(0, 1, 0), m=48).build('ck', ck)
    lm = leather('#6A4A2A')
    P = np.stack([0 * t, 0 * t, np.linspace(.29, .43, n)], -1)
    T, S, U = frames(P, (0, 1, 0))
    rings(P, T, S, U, np.full(n, .22), np.full(n, .22), 0, n - 1, 4, .028, lm)
    # parchment tag with a squid mark
    pa = pbr('pa', 'Col', rough=.8, mottle=(7, .2), bump=(24, .3), ao=.4)
    a = np.linspace(-.62, .62, 200)
    zz = np.linspace(-.54, .0, 200)
    A, Z = np.meshgrid(a, zz, indexing='ij')
    X_, Z_ = A / .62, (Z + .27) / .25
    R = np.interp(Z, z[20:115], r[20:115]) + .012
    G = np.stack([np.sin(A) * R, -np.cos(A) * R, Z], -1)
    d = (np.abs(X_) < .3 * np.sqrt(np.clip((.92 - Z_) / 1.0, 0, 1))) & (Z_ > -.12)
    d = d & ~((np.abs(np.abs(X_) - .1) < .035) & (np.abs(Z_ - .06) < .07))
    f_ = X_ / (.75 - .55 * Z_) * 9 + .22 * np.sin(Z_ * 9)
    ar = (np.abs(f_ - np.round(f_)) < .2) & (Z_ <= -.1) & (Z_ > -.8 + .15 * np.abs(np.round(f_))) & (np.abs(np.round(f_)) < 3.5)
    cc = mixc(lin('#CDB282'), lin('#8A6A3C'), sm(.75, 1.05, np.maximum(np.abs(X_), np.abs(Z_))))
    cc = np.where((d | ar)[..., None], lin('#1E1830'), cc)
    mesh('tag', G.reshape(-1, 3), grid_faces(200, 200), pa, col=cc.reshape(-1, 3))
    ik = pbr('ink', '#0C0A1A', rough=.05, coat=1, mottle=None, bump=None, ao=0, edge=None)
    k = np.linspace(0, 1, 40)
    for x, l in ((-.17, .5), (-.06, .26)):
        zq = .5 - l * k
        R = np.interp(zq, z[100:], r[100:]) + .012
        Loft(np.stack([x * R / .22, -np.sqrt(np.clip(R ** 2 - (x * R / .22) ** 2, 0, 1)), zq], -1), .028 + .022 * sm(.6, .95, k), up=(1, 0, 0), m=12).build('dr', ik)
    hl = emissive('hl', '#D8E6FF', .8)
    q = np.linspace(0, 1, 30)
    zq = -.45 + .5 * q
    Loft(np.stack([-np.interp(zq, z[20:115], r[20:115]) * .84, -np.interp(zq, z[20:115], r[20:115]) * .58, zq], -1), .022 * np.sin(np.pi * q) + .002, up=(0, 1, 0), m=8).build('hl', hl)
    render('find_ink', (12, 0, 12))


def find_reedroot():
    n = 420
    t = np.linspace(0, 1, n)
    pts = [(-.95, 0, -.4), (-.5, -.05, -.5), (0, -.05, -.32), (.4, 0, -.02), (.62, .05, .2)]
    P = spline(t, pts)
    f = t * 11
    q = f - np.floor(f)
    w = (.15 + .05 * np.sin(np.pi * t)) * (1 - .24 * np.exp(-(np.minimum(q, 1 - q) / .09) ** 2)) * (1 + .12 * np.sin(f * 2.1)) * sm(-.03, .05, t) ** .5
    L = Loft(P, w, w * .92, m=60)
    nz = n3(L.G, 6, 2)
    L.G += (L.G - P[:, None]) * ((nz - .5) * .3)[..., None]
    seg = np.exp(-(np.minimum(q, 1 - q) / .1) ** 2)[:, None]
    fib = n3(np.stack([L.uv[..., 0] * 90, L.uv[..., 1] * 8, 0 * nz], -1), 1, 5)
    c = mixc(lin('#8E6A3A'), lin('#D9BC86'), nz * .7 + fib * .4)
    c = mixc(c, lin('#A84A34'), .4 * sm(.5, .8, fib))
    c = mixc(c, lin('#3E2814'), seg * .75)
    c = mixc(c, lin('#8FA84A'), sm(.75, 1, L.uv[..., 0]) * .8)
    L.build('rh', pbr('rh', 'Col', rough=.6, mottle=(16, .25), bump=(30, .6), ao=.7), c)
    cut = pbr('cut', '#F2E2BE', rough=.6, mottle=(14, .25), bump=(20, .3), ao=.3)
    ball('cut', cut, P[0] + [.0, -.02, 0], .125, (.35, 1, 1), n=24)
    rt = pbr('rt', '#B8935C', rough=.6, mottle=(10, .4), ao=.5)
    r = np.random.default_rng(5)
    for u in np.linspace(.05, .85, 26):
        b = L.at(u, .75 + r.uniform(-.17, .17))
        l = r.uniform(.2, .5)
        x = r.normal() * .16
        tube('rt', rt, [b + [0, 0, .04], b + [x * .5, r.normal() * .06, -l * .5], b + [x + r.normal() * .06, r.normal() * .08, -l]], [.022, .015, .004], n=26, m=8)
    # leaf blades, cut short
    lf = pbr('lf', 'Col', rough=.4, coat=.3, mottle=(8, .2), ao=.5, translucent=.3)
    base = P[-1]
    for i, (dx, l, y, bd) in enumerate(((-.62, 1.0, .1, -.1), (-.3, 1.25, .02, .06), (.02, 1.3, .06, .1), (.34, 1.02, -.02, .2), (.62, .72, -.06, .25))):
        k = np.linspace(0, 1, 60)
        d = norm(np.array([dx * .65 - .05, y, 1.]))
        C = base - [.06, 0, .06] + d * (k * l)[:, None] + np.array([bd, -.05, -.05]) * (k ** 2)[:, None]
        wd = .085 * (1 - k ** 2.6) ** .8 + .001
        sd = norm(np.cross(d, (0, 1, 0)) + [0, .15 * (i - 2), 0])
        vv = np.linspace(-1, 1, 11)
        G = C[:, None] + sd * (wd[:, None] * vv)[..., None] + np.array([0, 1, 0]) * (np.abs(vv) * wd[:, None] * -.55)[..., None]
        cc = mixc(lin('#D9B9A0'), lin('#5E8A2E'), np.broadcast_to(sm(.02, .25, k)[:, None], G.shape[:2]))
        cc = mixc(cc, lin('#2E5218'), np.broadcast_to(sm(.4, 1, k)[:, None] * .6, G.shape[:2])) * (.65 + .5 * np.abs(np.cos(vv * 7)))[None, :, None]
        cc = mixc(cc, lin('#C4DC7A'), np.broadcast_to(np.exp(-(vv / .12) ** 2)[None] * .7, G.shape[:2]))
        mesh('lf', G.reshape(-1, 3), grid_faces(60, 11), lf, col=cc.reshape(-1, 3), solid=.012)
    tw = leather('#7A5A34')
    j = 385
    rings(L.P, L.T, L.S, L.U, L.w, L.a, j, j + 22, 3, .026, tw)
    render('find_reedroot', (0, 0, 0))


# ---------------------------------------------------------------------------------------------------- dust, treat
def grave_dust():
    n = 200
    t = np.linspace(0, 1, n)
    z = curve(t, [(0, -.72), (.05, -.72), (.12, -.66), (.42, -.12), (.62, .22), (.74, .38), (.84, .5), (.93, .58), (1, .55)])
    r = curve(t, [(0, .02), (.05, .3), (.12, .33), (.42, .62), (.62, .5), (.74, .31), (.84, .29), (.93, .4), (1, .3)])
    L = Loft(np.stack([0 * z, 0 * z, z], -1), r, up=(0, 1, 0), m=140)
    uu, vv = L.uv[..., 0], L.uv[..., 1]
    nz, nf = n3(L.G, 3, 4), n3(L.G, 12, 5)
    c = mixc(lin('#3E3A40'), lin('#8A8078'), sm(.25, .8, nz)) * (.7 + .6 * nf)[..., None]
    band = (np.abs(uu - .5) < .075).astype(float)
    key = (np.mod(vv * 14 + np.where(uu > .5, .5, 0), 1) < .5).astype(float)
    c = mixc(c, lin('#B9A47E') * (.6 + .6 * nz)[..., None], band * (.35 + .65 * key))
    for q in (.42, .58, .7):
        c = mixc(c, lin('#1A1618'), np.exp(-((uu - q) / .007) ** 2))
    cr = np.exp(-((nz - .5) / .008) ** 2) * sm(.5, .6, n3(L.G, 1.6, 8))
    c = mixc(c, lin('#0C0A0C'), cr)
    def lay(P):
        return rot(np.asarray(P), (0, 68, 0)) + [-.22, .1, .02]
    L.G = lay(L.G)
    L.build('urn', pbr('urn', 'Col', rough=.6, coat=.15, mottle=(12, .25), bump=(30, .5), ao=.7), c)
    hd = pbr('hd', '#6A625C', rough=.6, mottle=(9, .4), bump=(26, .5), ao=.6, edge=('#CFC2AE', .5, .02))
    for s in (-1, 1):
        tube('h', hd, lay([(s * .5, 0, .2), (s * .74, 0, .34), (s * .68, 0, .5), (s * .33, 0, .46)]), [.05, .042, .042, .05], m=12)
    # heap of dust in the mouth and spilled in front
    H = pbr('dust', '#CFC9BE', rough=1., mottle=(26, .28), bump=(70, .8), ao=.5, spec=.1)
    q = np.linspace(0, 1, 40)
    a = np.linspace(0, 2 * np.pi, 80)
    A, B = np.meshgrid(q, a, indexing='ij')

    def heap(c0, rx, ry, h, s):
        w = 1 + .16 * np.sin(B * 3 + s) + .08 * np.sin(B * 7 + s)
        G = np.stack([np.cos(B) * A * rx * w, np.sin(B) * A * ry * w, h * (1 - A) ** 1.15 + .035 * (n3(np.stack([A * np.cos(B), A * np.sin(B), 0 * A], -1), 5, 3) - .5)], -1) + np.asarray(c0)
        mesh('hp', G.reshape(-1, 3), grid_faces(40, 80), H)
    heap((.62, -.12, -.62), .62, .5, .52, 2)
    heap((.2, -.45, -.62), .55, .32, .16, 4)
    r_ = np.random.default_rng(3)
    c0 = lay([[0, 0, .57]])[0]
    ball('fill', H, c0 - norm(lay([[0, 0, 1]])[0] - lay([[0, 0, 0]])[0]) * .1, .3, (.6, 1, 1))
    for _ in range(60):
        ball('g', H, r_.uniform(-1, 1, 3) * [.75, .2, .0] + [.35, -.68, -.6], r_.uniform(.008, .022), n=6)
    render('grave_dust', (20, 0, 14))


def pet_treat_honey():
    a = np.linspace(0, 2 * np.pi, 160)
    hx = 16 * np.sin(a) ** 3 / 17
    hz = (13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a) + 2.5) / 17

    def pill(s, y0, th, mat, colf=None, drop=0., n=60, bev=.18):
        q = np.linspace(0, 1, n)
        A = np.minimum(q / .82, 1)[:, None]
        y = np.where(q < .82, -th, -th * np.cos((q - .82) / .18 * np.pi))[:, None]
        bulge = np.where(q < .82, 1 - bev, 1 - bev + bev * np.sin((q - .82) / .18 * np.pi))[:, None]
        k = A * bulge * s
        X, Z = hx[None] * k, hz[None] * k
        if drop:
            dr = np.clip(.5 + .5 * np.cos(a * 6), 0, 1) ** 3 * sm(.1, .5, -np.cos(a) + .55)
            Z = Z - drop * (dr[None] * sm(.6, 1, A))
        Y = np.broadcast_to(y, X.shape) - .1 * th * (1 - np.broadcast_to(A, X.shape) ** 2) + y0
        G = np.stack([X, Y, Z], -1)
        c = colf(X, Z, np.broadcast_to(A, X.shape)) if colf else None
        return mesh('h', G.reshape(-1, 3), grid_faces(n, 160), mat, col=None if c is None else c.reshape(-1, 3)), G
    # biscuit
    def bc(X, Z, A):  # baked, darker at the rim
        nz = n3(np.stack([X, Z, 0 * X], -1), 5, 2)
        return mixc(lin('#8A4A1A'), lin('#D8964A'), sm(.2, .8, nz + .3 * (1 - A)))
    pill(1., 0, .2, pbr('bis', 'Col', rough=.75, mottle=(18, .35), bump=(26, .9), ao=.6), bc)
    # honey glaze
    def hk(N, p, c, out):
        f = N.n('LayerWeight', Blend=.35).outputs['Facing']
        nn = N.noise(2.4, 4)
        cc = N.ramp(N.math('ADD', N.math('MULTIPLY', f, .7), N.math('MULTIPLY', nn, .45)), [(.05, '#F0A024'), (.38, '#C96C0A'), (.75, '#7A3204')])
        N.set(p, 'Base Color', cc)
        N.set(p, 'Emission Color', cc)
        N.set(p, 'Emission Strength', .16)
    hm = pbr('honey', '#F0A020', rough=.06, coat=1, mottle=None, bump=(6, .1), ao=.45, hook=hk)
    pill(.86, -.12, .16, hm, drop=.24)
    # honeycomb set in the middle
    wx = pbr('wax', '#F2B848', rough=.3, coat=.6, mottle=(9, .25), ao=.75, aod=.12, emit=('#E08A10', .12))
    cl = pbr('cell', '#C86A08', rough=.08, coat=1, mottle=(6, .4), bump=None, ao=.4, emit=('#E07A08', .3))
    R = .135
    for i in range(-2, 3):
        for j in range(-2, 3):
            x = (i + j * .5) * R * 1.74
            z = j * R * 1.5 + .1
            if math.hypot(x, z - .1) > .37:
                continue
            c = np.array([x, -.33, z])
            an = np.radians(np.arange(6) * 60 + 30)
            o = np.stack([np.cos(an), 0 * an, np.sin(an)], -1)
            V = np.vstack([c + o * R, c + o * R - [0, .1, 0], c + o * R * .74 - [0, .1, 0], c + o * R * .7 + [0, .0, 0]])
            F = [(k + 6 * s, (k + 1) % 6 + 6 * s, (k + 1) % 6 + 6 * s + 6, k + 6 * s + 6) for k in range(6) for s in range(3)]
            mesh('w', V, F, wx, smooth=False)
            ball('c', cl, c - [0, .03, 0], R * .74, (1, .35, 1), n=20)
    render('pet_treat_honey', (6, 6, -20))


# ------------------------------------------------------------------------------------------------------ charms
def feather(mat, b, d, l, w, c0, c1, bend=.1, y=0.):
    d = norm(np.asarray(d, float))
    s = np.array([d[2], 0, -d[0]])
    n, m = 90, 21
    k = np.linspace(0, 1, n)
    v = np.linspace(-1, 1, m)
    C = np.asarray(b) + d * (k * l)[:, None] + s * (bend * l * k ** 2)[:, None] + [0, y, 0]
    ww = w * np.sin(np.pi * np.clip(k, 0, 1) ** .75) ** .7 * sm(.08, .25, k)
    ww = ww[:, None] * (1 - .28 * (np.mod(k * 13 + .8 * np.abs(v)[None].T.T[0, 0], 1) > .86)[:, None])
    K, Vv = np.meshgrid(k, v, indexing='ij')
    G = C[:, None] + s * (ww * v)[..., None] - d * (np.abs(v) * ww * -.6)[..., None] + np.array([0, .4, 0]) * (np.abs(v) ** 2 * ww)[..., None]
    c = mixc(lin(c0), lin(c1), sm(.35, .7, K + .1 * np.sin(K * 30)))
    c = c * (.55 + .6 * np.abs(np.sin((K * 60 - np.abs(Vv) * 9))))[..., None]
    mesh('fe', G.reshape(-1, 3), grid_faces(n, m), mat, col=c.reshape(-1, 3), solid=.006)
    q = pbr('qu', '#D9CDB0', rough=.4, mottle=None, ao=.3)
    Loft(C - [0, .012, 0], np.linspace(.016, .003, n), up=(0, 1, 0), m=8).build('q', q)


def shaman_totem():
    wd = pbr('wd', 'Col', rough=.65, mottle=(9, .35), bump=(22, .8), ao=.8, stretch=(3, 3, .5), edge=('#D9A868', .6, .025))
    n = 220
    z = np.linspace(-1, 1, n)
    k = (z + 1) / 2
    w = curve(k, [(0, .1), (.08, .15), (.3, .19), (.36, .3), (.62, .37), (.86, .36), (.97, .28), (1, .22)])
    P = np.stack([0 * z, 0 * z, z * .95], -1)
    L = Loft(P, w * .85, w, up=(1, 0, 0), m=96, e=.75)
    G = L.G
    X, Y, Z = G[..., 0], G[..., 1], G[..., 2]
    front = sm(.0, .5, -Y / w[:, None])
    e1 = np.exp(-(((np.abs(X) - .155) / .1) ** 2 + ((Z - .38) / .085) ** 2) ** 1.4)
    mo = np.exp(-((X / .21) ** 2 + ((Z + .06) / .1) ** 2) ** 2)
    G[..., 1] += front * (e1 * .12 + mo * .14)
    lines = np.exp(-((np.mod(Z * 9, 1) - .5) / .09) ** 2) * (Z < -.36)
    G[..., 1] += front * lines * .03
    nz = n3(np.stack([X * 6, Y * 6, Z], -1), 2, 3)
    c = mixc(lin('#5A3416'), lin('#C08A4C'), sm(.2, .8, nz))
    c = mixc(c, lin('#140A06'), front * np.clip(e1 + mo + lines * .6, 0, 1) * .92)
    pt = front * (np.exp(-((np.abs(X) - .28 + .25 * (Z - .3)) / .028) ** 2) * (Z > .0) * (Z < .34) + np.exp(-((np.abs(X) - .19 + .25 * (Z - .3)) / .022) ** 2) * (Z > .0) * (Z < .25))
    c = mixc(c, lin('#E9E0CC'), pt * .9)
    c = mixc(c, lin('#B83A1C'), front * np.exp(-((Z - .74) / .045) ** 2) * .85)
    L.build('body', wd, c)
    dk = pbr('br', '#7A4A20', rough=.6, mottle=(9, .4), bump=(22, .8), ao=.7, edge=('#E0B070', .8, .03))
    for s in (-1, 1):
        tube('brow', dk, [(s * .02, -.4, .45), (s * .17, -.4, .55), (s * .33, -.24, .53)], [.05, .06, .03], n=40, m=14)
        ball('eye', pbr('e', '#9BFF5A', mottle=None, bump=None, ao=0, emit=('#5FE02A', 1.3)), (s * .15, -.22, .385), .05, n=20)
    Loft(np.array([[0, -.33, .48], [0, -.44, .25], [0, -.46, .17], [0, -.36, .12]]), [.05, .08, .085, .05], up=(0, 1, 0), m=24).build('nose', dk)
    tm = pbr('t', '#EADFBE', rough=.35, coat=.3, mottle=(12, .25), ao=.5)
    for x, u, l in ((-.14, 0, .15), (.14, 0, .15), (-.05, 1, .09), (.05, 1, .09)):
        b = np.array([x, -.33, .01 if u else -.14])
        cone('t', tm, b, b + [0, -.03, -l if u else l], .035, m=10)
    # horns
    hc = lambda u, v, a, s: mixc(lin('#8A7A5A'), lin('#2A2018'), sm(.2, .9, u)) * (.6 + .8 * a)[..., None]
    for s in (-1, 1):
        horn([(s * .22, 0, .78), (s * .5, -.02, .86), (s * .66, -.05, 1.1), (s * .56, -.08, 1.36)], [(0, .1), (.5, .07), (1, .008)], hc, .9, n=80, m=24, ridges=lambda t: .06 * np.sin(t * 70) * (1 - t))
    fm = pbr('fe', 'Col', rough=.55, mottle=None, bump=None, ao=.5, translucent=.3)
    for s in (-1, 1):
        for i, (a, l) in enumerate(((-22, .72), (-46, .86), (-70, .8))):
            q = math.radians(a if s > 0 else 180 - a)
            feather(fm, (s * .2, -.2 - .05 * i, -.32), (math.cos(q), 0, math.sin(q)), l, .13, ('#B8401E', '#2E8A7E', '#D9A034')[i], '#17120E', .08 * s)
    lm = leather('#6A4424')
    rings(P, L.T, L.S, L.U, w * .87, w, 66, 80, 4, .028, lm)
    bd = [pbr('bd', c_, rough=.25, coat=.7, mottle=(9, .2), ao=.5) for c_ in ('#2F8A86', '#C8452A', '#E0C68A')]
    for i, a in enumerate(np.linspace(-2.75, -.4, 11)):
        ball('b', bd[i % 3], (math.cos(a) * .3, math.sin(a) * .34, -.36 - .06 * math.sin(-a)), .048, n=14)
    render('shaman_totem', (6, 0, 14))


def witch_charm():
    tw = [pbr('tw', c_, rough=.75, mottle=(12, .4), bump=(26, .8), ao=.7, edge=('#B08A60', .4, .02)) for c_ in ('#4A3424', '#5E4630', '#38281E')]
    r = np.random.default_rng(3)
    for i in range(6):
        a = np.linspace(0, 2 * np.pi, 15)[:-1] + r.uniform(0, 1)
        rr = .64 + .06 * np.sin(a * 3 + i * 1.05) + r.normal(size=14) * .018
        tube('tw', tw[i % 3], np.stack([np.cos(a) * rr, .05 * np.cos(a * 3 + i * 1.05) + r.normal(size=14) * .01, np.sin(a) * rr + .22], -1), .05, closed=True, n=220, m=10)
    for i in range(14):
        a = r.uniform(0, 6.28)
        b = np.array([math.cos(a) * .64, -.04, math.sin(a) * .64 + .22])
        d = np.array([math.cos(a + r.normal() * .7), r.normal() * .3, math.sin(a + r.normal() * .7)])
        cone('th', tw[i % 3], b, b + d * r.uniform(.1, .2), .022, m=8)
    # web of silver-violet thread and a silver crescent
    th_ = pbr('thr', '#C9B0E6', rough=.3, metal=.4, mottle=None, bump=None, ao=.3, emit=('#8A4AD8', .45))
    an = np.radians(np.arange(9) * 40 + 10)
    for q in an:
        d = np.array([math.cos(q), 0, math.sin(q)])
        tube('th', th_, [d * .17 + [0, -.02, .22], d * .4 + [0, -.01, .22], d * .62 + [0, 0, .22]], .009, n=12, m=6)
    for rr_ in (.33, .47):
        for i in range(9):
            p0, p1 = [np.array([math.cos(q) * rr_, -.015, math.sin(q) * rr_ + .22]) for q in (an[i], an[(i + 1) % 9])]
            tube('th', th_, [p0, (p0 + p1) / 2 * [.9, 1, .9] + [0, 0, .022], p1], .008, n=14, m=6)
    mn = pbr('moon', '#B8B4C4', rough=.28, metal=.85, mottle=(8, .3), bump=(20, .2), edge=('#FFFFFF', .7, .02))
    k = np.linspace(0, 1, 90)
    q = np.radians(130 + 280 * k)
    Loft(np.stack([np.cos(q) * .33, -.09 + 0 * q, np.sin(q) * .33 + .22], -1), .03 + 0 * q, .085 * np.sin(np.pi * k) ** .8 + .004, up=np.stack([np.cos(q), 0 * q, np.sin(q)], -1), m=20, e=.7).build('mn', mn)
    g = crystal('am', '#3E1470', '#E2A8FF', glow=.8, trans=.15, er=.03, scale=3)
    gem('g', g, (0, -.12, .22), (0, 0, 1), .3, .17, 6, .55, 1.)
    gem('g', g, (0, -.12, .22), (0, 0, -1), .36, .17, 6, .65, 1.)
    sv = pbr('sv', '#9A92A0', rough=.3, metal=.9, mottle=(9, .3), edge=('#FFFFFF', .7, .02))
    a = np.linspace(0, 2 * np.pi, 13)[:-1]
    tube('set', sv, [(math.cos(q) * .185, -.12 + math.sin(q) * .185, .22) for q in a], .024, closed=True, n=70, m=10)
    # raven skull free hanging charms: feathers, beads, small bones
    fm = pbr('fe', 'Col', rough=.45, coat=.2, mottle=None, bump=None, ao=.5, translucent=.2)
    bd = [pbr('bd', c_, rough=.25, coat=.8, mottle=(9, .25), ao=.5) for c_ in ('#7A3AB0', '#D8CDB0', '#2A2030')]
    lm = leather('#4A3424')
    for i, (x, l, a_) in enumerate(((-.36, .62, -100), (0, .74, -90), (.36, .62, -80))):
        top = np.array([x, -.05, -.27 - (.12 if x == 0 else 0)])
        tube('cd', lm, [top + [0, 0, .06], top - [0, .02, .1], top - [0, .02, .22]], .014, n=16, m=8)
        for j in range(3):
            ball('b', bd[(i + j) % 3], top - [0, .03, .05 + .085 * j], .05 if j != 1 else .06, n=16)
        q = math.radians(a_)
        feather(fm, top - [0, .02, .2], (math.cos(q), 0, math.sin(q)), l, .15, '#5A3482', '#14101E', .08 * (i - 1))
    tube('lp', lm, [(-.06, 0, .82), (-.13, 0, 1.0), (0, 0, 1.14), (.13, 0, 1.0), (.06, 0, .82)], .022, n=50)
    # nightshade sprig
    lf = pbr('lf', '#4E6A34', rough=.5, coat=.2, mottle=(9, .35), ao=.5)
    for x, z, an in ((-.5, .62, 150), (-.42, .72, 100), (-.6, .5, 200), (.52, -.12, -20), (.58, .0, 30)):
        q = math.radians(an)
        k = np.linspace(0, 1, 24)
        P = np.array([[x + math.cos(q) * .24 * s, -.1 - .05 * math.sin(3 * s), z + math.sin(q) * .24 * s] for s in k])
        Loft(P, .065 * np.sin(np.pi * k ** .8) + .003, .01, up=(0, 1, 0), m=12).build('l', lf)
    be = pbr('be', '#2A1A44', rough=.12, coat=1, mottle=None, bump=None, ao=.3)
    for x, z in ((-.44, .56), (-.37, .62), (-.45, .66), (.46, -.06), (.52, -.1)):
        ball('be', be, (x, -.14, z), .045, n=16)
    render('witch_charm', (0, 0, 10))


ALL = [bear_claw, basilisk_fang, imp_horn, troll_tusk, mammoth_hide, wyvern_hide, ent_bark, rime_crystal, find_frost_shard,
       find_ember_shard, giant_rune, golem_core, find_pearl, find_black_pearl, find_ink, find_reedroot, grave_dust, pet_treat_honey,
       shaman_totem, witch_charm]
if __name__ == '__main__':
    import traceback
    for f in ALL:
        if sys.argv[1:] and f.__name__ not in sys.argv[1:]:
            continue
        t0 = time.time()
        try:
            reset()
            f()
            print('ICON', f.__name__, round(time.time() - t0, 1), flush=True)
        except Exception:
            print('FAIL', f.__name__)
            traceback.print_exc()
