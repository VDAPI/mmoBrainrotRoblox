# Eleven fish: one parametric body (lofted profile, painted scale texture, rayed fins, jaws), every species with its
# own profile, fins, colours and pose.
import sys
from lib import *

TH, TW = 640, 1280


def fin(name, mat, root, tip, base, end, rays=12, ragged=.12, curl=.0, spiny=False, n=150, k=22, depth=(0, 1, 0),
        belly=0., edgec=None, seed=0, glow=0.):
    """Rayed fin between polylines root and tip ((n,3) each)."""
    r = np.random.default_rng(seed)
    s = np.linspace(0, 1, n)
    root, tip = spline(s, root) if len(root) > 2 else root[0] + np.outer(s, np.subtract(root[1], root[0])), \
        spline(s, tip) if len(tip) > 2 else tip[0] + np.outer(s, np.subtract(tip[1], tip[0]))
    ph = s * rays
    ray = np.abs(np.cos(np.pi * ph))  # 1 on a ray
    tri = 1 - 2 * np.abs(ph - np.round(ph))  # pointed ray ends
    ln = 1 - ragged * (1 - tri ** (1.5 if spiny else .9)) * (1.7 if spiny else 1.) \
        - ragged * .7 * np.interp(s, np.linspace(0, 1, rays * 2), r.random(rays * 2))
    t = np.linspace(0, 1, k)[None, :, None]
    V = root[:, None] + (tip - root)[:, None] * t * ln[:, None, None]
    L = np.linalg.norm(tip - root, axis=1).mean()
    dp = np.asarray(depth, float)
    V += dp * (np.sin(ph * np.pi * 2)[:, None, None] * .018 * L * t + curl * L * t ** 2
               + belly * L * np.sin(np.pi * t) + .05 * L * np.sin(s * 7 + seed)[:, None, None] * t ** 2)
    tt = np.broadcast_to(t[..., 0], (n, k))
    col = mixc(lin(base), lin(end), sm(.05, 1, tt))
    st = vnoise((n, k), (int(rays * 2.5) + 2, 3), seed + 40, 3)
    col = col * ((.34 + .95 * ray[:, None] ** 5 * (1 - .35 * tt) + .1 * r.random((n, 1))) * (.55 + .9 * st))[..., None]
    if edgec:
        col = mixc(col, lin(edgec), sm(.8, 1, tt) * .8)
    return mesh(name, V.reshape(-1, 3), grid_faces(n, k), mat, col=col.reshape(-1, 3), solid=.012)


def eye(name, L, u, v, r, iris, pupil='#050505', slit=False, glow=0., out=.35, side='near', rim='#1a1510'):
    p = L.at(u, v)
    nn = L.normal(u, v)
    cen = L.P[int(u * (L.n - 1))]
    if np.dot(nn, p - cen) < 0:
        nn = -nn
    c = p - nn * r * (1 - out) * .8
    # sphere whose pole (-Y before rotation) looks along the normal
    q = Vector((0, -1, 0)).rotation_difference(Vector(nn)).to_matrix()

    def col(A, B):
        a = np.degrees(A)
        w = 1 if not slit else .45 + .55 * np.abs(np.sin(B)) ** 3
        k = np.zeros(A.shape + (3,)) + lin(iris) * (.95 - .75 * sm(26, 47, a))[..., None]
        k = k * (.8 + .35 * np.sin(B * 23) ** 2)[..., None]
        k = mixc(k, lin(pupil), 1 - sm(23 * w, 28 * w, a))
        return mixc(k, lin(rim), sm(43, 50, a))
    mt = pbr(name, 'Col', rough=.2, coat=.6, mottle=None, bump=None, ao=.5,
             emit=('Col', glow) if glow else None)
    o = ball(name, mt, (0, 0, 0), r, col=col)
    M = q.to_4x4()
    M.translation = Vector(c)
    o.data.transform(M)
    hl = c + (nn * .93 + np.array([-.42, 0, .42])) * r * .97
    ball(name + 'h', emissive('hl', '#FFFFFF', 1.6), hl, r * .13, n=16)
    return o


def fish(sp):
    reset(sp.get('seed', 3))
    n = 200
    t = np.linspace(0, 1, n)
    P = spline(t, sp['spine'])
    if sp.get('len') is not None:
        pass
    top, bot, wid = curve(t, sp['top']), curve(t, sp['bot']), curve(t, sp['wid'])
    T = norm(np.gradient(P, axis=0))
    S = norm(np.array([0, -1., 0]) - T * -T[:, 1:2])  # near side; the back turns with the spine
    U = np.cross(S, T)
    L = Loft(P, wid, top, bot, m=120, e=sp.get('e', .92), fr=(T, -S, U))
    # ---- painted skin
    vv, uu = np.meshgrid(np.linspace(0, 1, TH), np.linspace(0, 1, TW), indexing='ij')
    d = np.sin(2 * np.pi * vv)
    nz = vnoise((TH, TW), (6, 12), 5)
    nf = vnoise((TH, TW), (40, 80), 6, 3)
    dd = d + (nz - .5) * .35
    c = mixc(lin(sp['belly']), lin(sp['side']), sm(-.75, -.15, dd))
    c = mixc(c, lin(sp['back']), sm(.1, .8, dd))
    h = np.full((TH, TW), .5) + nf * .12
    E = np.zeros((TH, TW, 3))
    ug = sp.get('gill', .235) + sp.get('gillc', .085) * (1 - (d - .05) ** 2) - .05
    body = sm(0, .012, uu - ug)
    if sp.get('scales'):
        nu, nv, dep = sp['scales']
        st, sr, sh, sid = scales(uu, vv, nu, nv, point=sp.get('pointy', 0.))
        fade = body * (1 - sm(.93, 1, uu)) * (.35 + .65 * sm(-.95, -.4, d))
        c = c * (1 + fade[..., None] * (dep * (.55 * st - .55 * sm(.8, .98, sr) + .5 * (sid - .5) - .1))[..., None])
        rimm = sm(.62, .8, sr) * (1 - sm(.84, .93, sr)) * sm(.35, .8, st)
        c = c + (np.clip(c * 2.6 + .04, 0, 1) - c) * (rimm * fade * dep * .75)[..., None]
        h = h + fade * (sh - .5) * dep
    else:
        sid = np.zeros_like(uu)
    # lateral line
    if sp.get('lateral', 1):
        ll = np.exp(-((d - .12 - .25 * (1 - sm(.2, .6, uu))) / .035) ** 2) * body
        c = c * (1 - .45 * ll[..., None])
    c = c * (.7 + .55 * nz)[..., None] * (.62 + .76 * nf)[..., None]
    streak = vnoise((TH, TW), (90, 26), 77, 3)
    c = c * (.75 + .5 * streak)[..., None]
    # gill cover: dark slit behind, bright rim in front
    gs = np.exp(-((uu - ug - .004) / .0085) ** 2) * sm(-.98, -.6, d) * (1 - sm(.72, .92, d))
    gr = np.exp(-((uu - ug + .014) / .009) ** 2) * sm(-.98, -.6, d) * (1 - sm(.72, .92, d))
    if sp.get('gillcov', 1):
        g2 = np.exp(-((uu - ug * .74) / .006) ** 2) * sm(-.7, -.2, d) * (1 - sm(.4, .6, d))
        c = c * (1 - .85 * gs - .35 * g2)[..., None]
        c = c + (np.clip(c * 2.2 + .05, 0, 1) - c) * (gr * .6)[..., None]
        h = h + gr * .5 - gs * .8 - g2 * .3
    head = 1 - body
    for e in sp['eyes']:  # eye socket, cheek lines
        eu, ev = e['at']
        du, dv = (uu - eu) / (e['r'] * .62), (vv - ev) / (e['r'] * 1.05)
        q = np.sqrt(du ** 2 + dv ** 2)
        c = c * (1 - .75 * np.exp(-((q - 1.0) / .55) ** 2))[..., None]
        an = np.arctan2(dv, du)
        c = c * (1 - .35 * head * sm(.6, 1, np.abs(np.sin(an * 5 + nz * 5))) * sm(1.4, 2.2, q) * (1 - sm(3.5, 6, q)))[..., None]
    if sp.get('paint'):
        c, h, E = sp['paint'](uu, vv, d, c, h, E, nz, nf, sid, body)
    c = np.clip(c, .002, 1)
    ci, hi = image('col', c), image('hgt', np.clip(h * .5, 0, 1))
    em = (image('em', E), sp.get('emit', 0)) if sp.get('emit') else None
    skin = pbr('skin', ci, rough=sp.get('rough', .34), metal=sp.get('metal', .25), coat=sp.get('coat', .45) * .55,
               mottle=None, bump=(50, .16), himg=hi, hs=sp.get('bumps', .8), hd=.03, ao=.6, aod=.2, emit=em,
               sss=sp.get('sss', 0))
    L.build('body', skin)
    # ---- fins
    fm = pbr('fin', 'Col', rough=.4, coat=.25, mottle=(9, .2), bump=(50, .05), ao=.4, translucent=.35,
             emit=('Col', sp['finglow']) if sp.get('finglow') else None)
    for i, f in enumerate(sp['fins']):
        k = f['kind']
        s = np.linspace(0, 1, 9)
        fc = f.get('c', sp['fin'])
        opt = dict(rays=f.get('rays', 12), ragged=f.get('rag', .12), spiny=f.get('spiny', False), seed=i,
                   edgec=f.get('edge', sp.get('finedge')))
        if k in ('dorsal', 'anal'):
            u = f['u'][0] + (f['u'][1] - f['u'][0]) * s
            va = .25 if k == 'dorsal' else .75
            R = L.at(u, np.full(9, va))
            j = (u * (n - 1)).astype(int)
            dr = U[j] * (1 if k == 'dorsal' else -1)
            R = R - dr * .03
            hh = curve(s, f['h'])
            Q = R + dr * hh[:, None] + T[j] * (np.asarray(f.get('sweep', .5)) * hh)[:, None]
            fin(f'fin{i}', fm, R, Q, *fc, curl=f.get('curl', 0), **opt)
        elif k in ('pect', 'pelv'):
            # paired fin on the near side: root line on the skin, tip fan down and back
            v0 = f['v']
            for sd in ((1, -1) if f.get('both') else (1,)):
                vq = v0 if sd == 1 else np.mod(1.5 - v0 + 0, 1)
                R = L.at(f['u'] + np.linspace(0, f.get('w', .035), 9), np.linspace(vq, vq + .03 * sd, 9))
                a = np.radians(np.linspace(f['a'][0], f['a'][1], 9))
                j = int(f['u'] * (n - 1))
                prof = f['l'] * (.62 + .38 * np.sin(np.pi * np.clip(s * .8 + .25, 0, 1)))
                out = f.get('out', .45) * (-1 if sd == 1 else 1)
                dr = T[j] * np.cos(a)[:, None] + U[j] * np.sin(a)[:, None] + np.array([0, out, 0])
                fin(f'fin{i}{sd}', fm, R, R + dr * prof[:, None], *fc, curl=f.get('curl', .1) * (-1 if sd == 1 else 1), **opt)
        elif k == 'tail':
            R = np.stack([P[-1] - T[-1] * .02 + U[-1] * q for q in np.linspace(top[-1], -bot[-1], 9) * .95])
            a = np.radians(np.linspace(f['a'], -f.get('a2', f['a']), 9))
            ll = curve(s, f['l'])
            dr = T[-1] * np.cos(a)[:, None] + U[-1] * np.sin(a)[:, None]
            fin(f'fin{i}', fm, R, R + dr * ll[:, None], *fc, curl=f.get('curl', .08), **opt)
    # ---- eyes
    for e in sp['eyes']:
        eye('eye', L, *e['at'], e['r'], e['iris'], **e.get('o', {}))
    if sp.get('extra'):
        sp['extra'](L, P, T, U, sp)
    render(sp['name'], sp.get('pose', (0, 0, 0)), **sp.get('render', {}))


def jaw(L, P, T, U, sp, open_=14, u1=.2, w=.8, dep=.55, col=None, teeth=0, tl=.08, tc='#E9DFC6', inner='#2a0d0c',
        upper=0, tw=.17, skin=None):
    """Lower jaw hinged under the head, dark mouth between, optional teeth."""
    j = int(u1 * (L.n - 1))
    k = 40
    s = np.linspace(0, 1, k)
    hinge = P[j] - U[j] * L.b[j] * .45
    front = P[0] - U[0] * L.b[0] * .9
    R = np.array(front - hinge)
    ln = np.linalg.norm(R) * 1.0
    ax = np.cross(norm(R), U[j])
    a = math.radians(open_)
    f = norm(R) * math.cos(a) - norm(U[j] - norm(R) * np.dot(U[j], norm(R))) * math.sin(a)
    upj = norm(U[j] - f * np.dot(U[j], f))
    Q = hinge + f * (s * ln)[:, None] + upj * (np.sin(s * np.pi / 2)[:, None] ** 2 * .02)
    W = L.w[j] * w * np.sqrt(np.clip(1 - (s * .97) ** 3.2, 0, 1))
    H = L.b[j] * dep * np.sqrt(np.clip(1 - (s * .97) ** 3, 0, 1))
    m = pbr('jaw', col or sp['belly'], rough=.35, coat=.4, mottle=(7, .3), bump=(30, .15), ao=.6)
    Loft(Q, W, H * .12, H, up=upj, m=40).build('jaw', m)
    mm = pbr('mouth', inner, rough=.5, mottle=None, bump=None, ao=.8)
    Loft((Q + P[0] + (P[j] - P[0]) * (1 - s)[:, None] - U[0] * .02) / 2, W * .8, H * .5 + .02, up=upj, m=24).build('mouth', mm)
    if teeth:
        tm = pbr('tooth', tc, rough=.25, coat=.5, mottle=(12, .15), bump=None, ao=.5)
        for i in range(teeth):
            q = .35 + .62 * i / max(teeth - 1, 1)
            c = Q[int(q * (k - 1))]
            for sd in (-1, 1):
                b = c + np.array([0, sd, 0]) * W[int(q * (k - 1))] * .82 + upj * .0
                l = tl * (.55 + .8 * ((i * 7 + (sd > 0) * 2) % 4) / 3)
                cone('t', tm, b, b + upj * l + f * l * .15, l * tw, m=10)
                if upper:
                    uq = u1 * (1 - q) + .004
                    b2 = L.at(uq, .5 - .0 + (.17 if sd < 0 else -.17 + 1) + (0 if sd < 0 else 0))
                    b2 = L.at(uq, .67 if sd < 0 else .83)
                    cone('t', tm, b2 + upj * .02, b2 - upj * l * upper + f * l * .1, l * tw, m=10)


def barbel(L, u, v, pts, r, col):
    b = L.at(u, v)
    m = pbr('barbel', col, rough=.35, coat=.4, mottle=(10, .3), ao=.3)
    tube('barb', m, [b + np.array(p) for p in pts], [r, r * .7, r * .12], n=60, m=10)


SP = {}


def spots(uu, d, size, seed, lo=.6, hi=.68):
    n = vnoise(uu.shape, (int(18 / size), int(40 / size)), seed, 2)
    return sm(lo, hi, n)


# --- cod: stout, olive with speckles, three dorsals, chin barbel
def p_cod(uu, vv, d, c, h, E, nz, nf, sid, body):
    s = spots(uu, d, 1., 11, .52, .62) * sm(-.35, .15, d)
    c = mixc(c, lin('#4A3A1C'), s * .75)
    ll = np.exp(-((d - .2 - .3 * (1 - sm(.25, .55, uu))) / .05) ** 2) * body
    return mixc(c, lin('#E8DDB8'), ll * .7), h, E


SP['fish_cod'] = dict(
    spine=[(-.92, .06, -.1), (-.5, -.04, .08), (0, -.1, .1), (.46, .02, .16), (.8, .2, .42)],
    top=[(0, .05), (.05, .115), (.2, .23), (.38, .28), (.6, .2), (.85, .085), (1, .075)],
    bot=[(0, .05), (.05, .12), (.2, .24), (.42, .3), (.62, .19), (.85, .08), (1, .075)],
    wid=[(0, .04), (.05, .1), (.2, .17), (.4, .19), (.65, .11), (1, .03)],
    back='#6B5A2C', side='#A08A4C', belly='#EFE6CE', fin=('#6B5528', '#A8894A'), scales=(46, 60, .45), paint=p_cod,
    fins=[dict(kind='dorsal', u=(.3, .48), h=[(0, .1), (.25, .27), (.7, .16), (1, .03)], rays=9),
          dict(kind='dorsal', u=(.5, .7), h=[(0, .12), (.2, .22), (.7, .12), (1, .03)], rays=10),
          dict(kind='dorsal', u=(.73, .9), h=[(0, .08), (.25, .17), (.7, .1), (1, .03)], rays=8),
          dict(kind='anal', u=(.5, .69), h=[(0, .08), (.25, .19), (.7, .11), (1, .03)], rays=9),
          dict(kind='anal', u=(.72, .89), h=[(0, .08), (.25, .16), (.7, .1), (1, .03)], rays=8),
          dict(kind='tail', a=40, l=[(0, .36), (.5, .3), (1, .36)], rays=13, rag=.08),
          dict(kind='pelv', u=.3, v=.66, a=(-80, -40), l=.24, rays=5),
          dict(kind='pect', u=.31, v=.545, a=(-50, 5), l=.3, rays=9)],
    eyes=[dict(at=(.115, .415), r=.058, iris='#C99A3A')],
    extra=lambda L, P, T, U, sp: (jaw(L, P, T, U, sp, 13, .17, .85, .5, '#D8CDA8'),
                                  barbel(L, .07, .72, [(0, 0, 0), (-.03, 0, -.1), (.01, 0, -.2)], .014, '#CDBB88')),
    pose=(8, 40, -16))


# --- mackerel: slim torpedo, blue-green back with tiger bars, finlets, deep fork
def p_mack(uu, vv, d, c, h, E, nz, nf, sid, body):
    w = np.sin((uu * 34 + 1.6 * np.sin(d * 5 + uu * 9) + nz * 2.2) * np.pi)
    b = sm(.0, .45, w) * sm(.12, .3, d) * sm(.17, .22, uu)
    c = mixc(c, lin('#06202C'), b * .92)
    irid = np.exp(-((d + .02) / .16) ** 2) * body
    return mixc(c, lin('#D9E6C8'), irid * .35), h, E


SP['fish_mackerel'] = dict(
    spine=[(-1, -.05, .2), (-.5, -.02, .2), (0, 0, .12), (.5, .02, -.02), (1, .1, -.22)],
    top=[(0, .012), (.06, .07), (.2, .15), (.42, .185), (.7, .11), (.93, .026), (1, .04)],
    bot=[(0, .012), (.06, .065), (.2, .15), (.42, .19), (.7, .11), (.93, .026), (1, .04)],
    wid=[(0, .01), (.1, .07), (.35, .13), (.7, .07), (1, .02)],
    back='#1F8A8E', side='#9CC8CC', belly='#F4F4EC', fin=('#2F5F68', '#8FB6B8'), scales=(80, 100, .16), paint=p_mack,
    metal=.45, rough=.22, coat=.8, gill=.21,
    fins=[dict(kind='dorsal', u=(.32, .5), h=[(0, .12), (.15, .2), (.6, .1), (1, .02)], rays=9, spiny=True, rag=.2),
          dict(kind='dorsal', u=(.6, .7), h=[(0, .08), (.2, .13), (1, .02)], rays=6),
          dict(kind='anal', u=(.61, .71), h=[(0, .08), (.2, .13), (1, .02)], rays=6)]
    + [dict(kind=k, u=(a, a + .022), h=[(0, .035), (.4, .055), (1, .01)], rays=2, sweep=.9)
       for k in ('dorsal', 'anal') for a in (.74, .785, .83, .875)]
    + [dict(kind='tail', a=52, l=[(0, .46), (.3, .22), (.5, .1), (.7, .22), (1, .46)], rays=14, rag=.05),
       dict(kind='pelv', u=.33, v=.66, a=(-60, -20), l=.15, rays=5),
       dict(kind='pect', u=.245, v=.5, a=(-35, 5), l=.2, rays=7)],
    eyes=[dict(at=(.1, .46), r=.05, iris='#E6D9A0')],
    extra=lambda L, P, T, U, sp: jaw(L, P, T, U, sp, 7, .14, .85, .5, '#C9D6D2'),
    pose=(6, -40, 14))


# --- lanternfish: round deep-sea angler, needle teeth, glowing lure and side lights
def p_lant(uu, vv, d, c, h, E, nz, nf, sid, body):
    g = np.zeros_like(uu)
    for i in range(9):
        g = np.maximum(g, np.exp(-(((uu - .3 - i * .066) / .009) ** 2 + ((vv - .575 - .012 * math.sin(i)) / .012) ** 2)))
    c = mixc(c, lin('#F7FF9A'), g)
    warts = spots(uu, d, .6, 4, .6, .66)
    c = mixc(c, c * 1.7 + .01, warts)
    return c, h + warts * .35, E + g[..., None] * lin('#E8FF70')


def x_lant(L, P, T, U, sp):
    jaw(L, P, T, U, sp, 34, .34, 1., .5, '#2F4A50', teeth=7, tl=.21, tw=.1, upper=1., tc='#E6F0DC', inner='#10181C')
    b = L.at(.2, .25)
    m = pbr('rod', '#39545A', rough=.35, coat=.5, ao=.3)
    tube('rod', m, [b, b + [-.05, -.02, .3], b + [-.3, -.05, .5], b + [-.62, -.1, .38], b + [-.7, -.12, .2]],
         [.035, .022, .016, .012, .014], m=10)
    c = b + [-.7, -.12, .1]
    def glowball(N, p, cc, out):
        f = N.n('LayerWeight', Blend=.5).outputs['Facing']
        f = N.math('ADD', f, N.math('MULTIPLY', N.math('SUBTRACT', N.noise(9, 4), .5), .5))
        em = N.n('Emission', Color=N.ramp(f, [(.0, '#FFFFF0'), (.35, '#F4FF8A'), (.65, '#A8D038'), (1, '#33510F')]), Strength=1.5)
        return N.n('MixShader', _0=.75, _1=out, _2=em.outputs[0]).outputs[0]
    ball('lure', pbr('g', '#B8D048', rough=.15, coat=1, ao=.2, hook=glowball), c, .13, scale=(1, 1, 1.12), n=40)
    for a in (-35, 0, 35):
        q = math.radians(a)
        tube('w', m, [c + [0, 0, -.1], c + [math.sin(q) * .12, 0, -.2], c + [math.sin(q) * .16, -.02, -.3]], [.014, .003], m=8, n=20)
    d = bpy.data.lights.new('l', 'POINT')
    d.energy, d.color, d.shadow_soft_size = 26, (.9, 1, .45), .1
    o = bpy.data.objects.new('l', d)
    bpy.context.scene.collection.objects.link(o)
    o.parent = bpy.data.objects['root']
    o.location = c + [0, -.25, -.02]


SP['fish_lanternfish'] = dict(
    spine=[(-.72, -.08, .02), (-.4, -.04, .02), (0, 0, .0), (.35, .06, .04), (.62, .2, .1)],
    top=[(0, .16), (.08, .3), (.28, .44), (.5, .4), (.75, .2), (1, .1)],
    bot=[(0, .1), (.08, .22), (.28, .42), (.5, .4), (.75, .19), (1, .1)],
    wid=[(0, .12), (.1, .27), (.35, .36), (.65, .22), (1, .05)],
    back='#1B3038', side='#35575C', belly='#5E7F78', fin=('#284850', '#7FB59A'), scales=None, paint=p_lant, gill=.42,
    lateral=0, emit=5., rough=.32, coat=.6, metal=.05,
    fins=[dict(kind='dorsal', u=(.5, .86), h=[(0, .1), (.3, .3), (.7, .26), (1, .08)], rays=9, spiny=True, rag=.22),
          dict(kind='anal', u=(.6, .87), h=[(0, .08), (.35, .26), (1, .08)], rays=7, spiny=True, rag=.22),
          dict(kind='tail', a=48, l=[(0, .36), (.5, .46), (1, .36)], rays=9, spiny=True, rag=.2),
          dict(kind='pect', u=.47, v=.55, a=(-60, 20), l=.3, rays=8, spiny=True, rag=.2, out=.7)],
    eyes=[dict(at=(.13, .37), r=.075, iris='#D9FF8A', o=dict(glow=.5))],
    extra=x_lant, pose=(6, 6, -26))


# --- mist shark
def p_shark(uu, vv, d, c, h, E, nz, nf, sid, body):
    m = sm(.45, .62, nz) * sm(-.1, .5, d)
    c = mixc(c, lin('#C3D2DC'), m * .35)
    c = mixc(lin('#EEF3F4') * (.85 + .2 * nz)[..., None], c, sm(-.3, -.12, d + .12 * (nz - .5)))
    for i in range(5):
        u0 = .24 + i * .022 + .012 * (1 - (d / .6) ** 2)
        g = np.exp(-((uu - u0) / .0035) ** 2) * sm(-.55, -.4, d) * (1 - sm(.3, .45, d))
        c = c * (1 - .92 * g)[..., None]
        h = h - g
    return c, h, E


SP['fish_mistshark'] = dict(
    spine=[(-1.05, -.14, .0), (-.55, -.1, .1), (0, 0, .12), (.5, .1, .02), (1, .05, -.06)],
    top=[(0, .012), (.05, .06), (.2, .15), (.4, .2), (.65, .11), (.9, .035), (1, .04)],
    bot=[(0, .012), (.05, .045), (.2, .13), (.4, .16), (.65, .09), (.9, .03), (1, .03)],
    wid=[(0, .02), (.05, .09), (.2, .16), (.4, .17), (.7, .08), (1, .02)],
    back='#475A6B', side='#7C93A4', belly='#F0F2F0', fin=('#50677A', '#93ABBB'), scales=None, paint=p_shark,
    gillcov=0, lateral=0, rough=.38, coat=.35, metal=.05,
    fins=[dict(kind='dorsal', u=(.36, .52), h=[(0, .04), (.55, .36), (.8, .3), (1, .02)], sweep=.55, rays=1, rag=.02),
          dict(kind='dorsal', u=(.76, .82), h=[(0, .02), (.6, .1), (1, .02)], sweep=.8, rays=1, rag=.02),
          dict(kind='anal', u=(.74, .81), h=[(0, .02), (.6, .1), (1, .02)], sweep=.8, rays=1, rag=.02),
          dict(kind='tail', a=58, a2=50, l=[(0, .62), (.3, .22), (.55, .1), (.8, .2), (1, .33)], rays=1, rag=.02),
          dict(kind='pect', u=.335, v=.6, a=(-62, -30), l=.46, w=.09, rays=1, rag=.02, out=.55),
          dict(kind='pelv', u=.62, v=.64, a=(-55, -20), l=.14, w=.04, rays=1, rag=.02)],
    eyes=[dict(at=(.105, .47), r=.03, iris='#1C2A34', o=dict(rim='#C8D4DA'))],
    extra=lambda L, P, T, U, sp: jaw(L, P, T, U, sp, 20, .175, .8, .42, '#E3E8E6', teeth=8, tl=.045, upper=1.,
                                     tc='#FFFFFF', inner='#3A1A1C'),
    pose=(12, 38, 22))


# --- ember scale: broad, big black plates with fire in the gaps, spiny crest
def p_ember(uu, vv, d, c, h, E, nz, nf, sid, body):
    st, sr, sh, _ = scales(uu, vv, 15, 18, point=.6)
    gap = body * sm(.84, .97, sr) * (1 - sm(.95, 1, uu))
    heat = (.55 + .7 * nz) * (1 - .45 * sm(.2, 1, d))
    hot = mixc(lin('#C22A06'), lin('#FF9A30'), sm(.8, 1.2, sr * heat + .1))
    c = mixc(c, hot, gap * .9)
    crack = (1 - body) * np.exp(-((vnoise(uu.shape, (12, 26), 51, 3) - .5) / .016) ** 2)
    return mixc(c, lin('#FF7A20'), crack * .8), h, E + hot * (gap * heat)[..., None] + lin('#FF5A10') * crack[..., None] * .7


SP['fish_emberscale'] = dict(
    spine=[(-.8, -.16, -.3), (-.45, -.1, -.12), (0, 0, .02), (.45, .04, .16), (.85, .14, .36)],
    top=[(0, .05), (.06, .15), (.22, .33), (.42, .4), (.7, .22), (.9, .1), (1, .11)],
    bot=[(0, .05), (.06, .14), (.22, .3), (.45, .36), (.7, .2), (.9, .09), (1, .11)],
    wid=[(0, .04), (.08, .12), (.3, .2), (.6, .14), (1, .03)],
    back='#1E1614', side='#4A231A', belly='#A03A18', fin=('#E8481A', '#FFB040'), scales=(15, 18, .9), pointy=.6,
    paint=p_ember, emit=2.2, finglow=.35, rough=.38, metal=.1, gill=.25,
    fins=[dict(kind='dorsal', u=(.24, .82), h=[(0, .12), (.2, .34), (.6, .26), (1, .08)], rays=13, spiny=True, rag=.3, sweep=.7),
          dict(kind='anal', u=(.6, .85), h=[(0, .08), (.3, .26), (1, .06)], rays=7, spiny=True, rag=.25),
          dict(kind='tail', a=50, l=[(0, .5), (.5, .26), (1, .5)], rays=13, spiny=True, rag=.22),
          dict(kind='pelv', u=.36, v=.68, a=(-85, -40), l=.28, rays=6, spiny=True, rag=.2),
          dict(kind='pect', u=.31, v=.56, a=(-55, 10), l=.33, rays=9, spiny=True, rag=.2, out=.6)],
    eyes=[dict(at=(.12, .42), r=.055, iris='#FFC23A', o=dict(glow=1.2, slit=True))],
    extra=lambda L, P, T, U, sp: jaw(L, P, T, U, sp, 16, .17, .85, .5, '#3A1A12'),
    pose=(8, 4, -18))


# --- ice catfish: broad flat head, long whiskers, frosted pale skin
def p_icecat(uu, vv, d, c, h, E, nz, nf, sid, body):
    s = spots(uu, d, .8, 21, .55, .63) * sm(-.3, .2, d)
    c = mixc(c, lin('#2E6A94'), s * .65)
    f = sm(.55, .75, vnoise(uu.shape, (60, 120), 8, 2)) * sm(.2, .8, d)
    return mixc(c, lin('#FFFFFF'), f * .7), h + f * .3, E


def cat_extra(col, w=1.):
    def x(L, P, T, U, sp):
        jaw(L, P, T, U, sp, 12, .15, .97, .5, sp['belly'])
        r = .022 * w
        barbel(L, .035, .5, [(0, 0, 0), (-.25, -.12, .12), (-.42, -.2, -.1), (-.38, -.22, -.42)], r, col)
        barbel(L, .05, .56, [(0, 0, 0), (-.08, -.2, -.1), (-.02, -.3, -.35), (.16, -.32, -.52)], r, col)
        barbel(L, .03, .1, [(0, 0, 0), (-.22, .1, .18), (-.45, .15, .12), (-.6, .2, -.1)], r * .9, col)
        barbel(L, .05, .7, [(0, 0, 0), (-.08, 0, -.12), (-.18, -.02, -.24)], r * .6, col)
    return x


SP['fish_icecatfish'] = dict(
    spine=[(-.85, -.28, -.2), (-.45, -.14, -.12), (0, .0, .02), (.38, .02, .24), (.45, .1, .72)],
    top=[(0, .07), (.05, .13), (.18, .2), (.35, .23), (.6, .15), (.85, .075), (1, .05)],
    bot=[(0, .07), (.05, .12), (.18, .2), (.38, .27), (.6, .15), (.85, .07), (1, .05)],
    wid=[(0, .14), (.05, .23), (.18, .28), (.38, .24), (.65, .11), (1, .02)],
    back='#5E9FC4', side='#A9D6EA', belly='#F2FAFC', fin=('#5CA0C6', '#DDF3FB'), scales=None, paint=p_icecat, e=1.,
    rough=.25, coat=.8, metal=.05, sss=.0, gill=.24,
    fins=[dict(kind='dorsal', u=(.36, .47), h=[(0, .18), (.3, .28), (1, .06)], rays=6, spiny=True, rag=.2),
          dict(kind='anal', u=(.5, .92), h=[(0, .1), (.3, .17), (1, .08)], rays=20, rag=.12),
          dict(kind='tail', a=40, l=[(0, .3), (.5, .34), (1, .3)], rays=12, rag=.12),
          dict(kind='pect', u=.27, v=.58, a=(-75, -5), l=.3, rays=8, spiny=True, rag=.15, out=.8)],
    eyes=[dict(at=(.12, .385), r=.032, iris='#12303F', o=dict(rim='#DCEFF6'))],
    extra=cat_extra('#CFE9F4'), pose=(22, 0, -10))


# --- old whisker: huge golden-brown catfish, moss, scars, very long whiskers, ring in the lip
def p_old(uu, vv, d, c, h, E, nz, nf, sid, body):
    s = spots(uu, d, 1.3, 31, .5, .6) * sm(-.4, .3, d)
    c = mixc(c * 1.25, lin('#33260F'), s * .55)
    moss = sm(.52, .7, vnoise(uu.shape, (12, 30), 9)) * sm(.45, .85, d)
    c = mixc(c, lin('#5F7A2C'), moss * .75)
    for u0, v0, sl in ((.42, .42, .5), (.45, .43, .5), (.6, .45, -.4)):
        q = np.exp(-((uu - u0 - sl * (vv - v0)) / .0035) ** 2) * (np.abs(vv - v0) < .05)
        c = mixc(c, lin('#E3CF9C'), q * .8)
    return c, h + moss * .3 * nf, E


def x_old(L, P, T, U, sp):
    cat_extra('#D2AE66', 1.25)(L, P, T, U, sp)
    g = pbr('gold', '#E8B23C', rough=.25, metal=1, mottle=(8, .2), ao=.4)
    c = L.at(.03, .62) + [-.0, -.05, -.07]
    a = np.linspace(0, 2 * np.pi, 9)[:-1]
    tube('ring', g, [c + [math.cos(q) * .075, math.sin(q) * .03, math.sin(q) * .075] for q in a], .018, closed=True, m=12)


SP['fish_oldwhisker'] = dict(
    spine=[(-.8, -.3, .22), (-.42, -.2, .16), (.05, -.02, .02), (.5, .1, -.1), (.86, .0, .12)],
    top=[(0, .1), (.05, .19), (.18, .29), (.36, .33), (.62, .19), (.88, .08), (1, .06)],
    bot=[(0, .1), (.05, .17), (.18, .3), (.38, .38), (.62, .2), (.88, .08), (1, .06)],
    wid=[(0, .2), (.05, .32), (.18, .37), (.38, .32), (.65, .14), (1, .03)],
    back='#5A4218', side='#A67E34', belly='#EBD59A', fin=('#5E4418', '#C0923E'), scales=None, paint=p_old, e=1.,
    rough=.28, coat=.75, metal=.05, gill=.25,
    fins=[dict(kind='dorsal', u=(.36, .48), h=[(0, .2), (.3, .32), (1, .08)], rays=7, spiny=True, rag=.28),
          dict(kind='anal', u=(.52, .92), h=[(0, .1), (.3, .19), (1, .08)], rays=20, rag=.18),
          dict(kind='tail', a=46, l=[(0, .36), (.5, .4), (1, .36)], rays=12, rag=.25),
          dict(kind='pect', u=.27, v=.58, a=(-85, -15), l=.36, rays=8, spiny=True, rag=.2, out=.8)],
    eyes=[dict(at=(.125, .385), r=.042, iris='#E8B030', o=dict(rim='#3A2A10'))],
    extra=x_old, pose=(16, -28, -22))


# --- mist king: legendary sea lord, sail fins, bone crown, silver-teal with glowing runic flank
def p_king(uu, vv, d, c, h, E, nz, nf, sid, body):
    g = np.zeros_like(uu)
    for i in range(7):
        a = (uu - .33 - i * .075) / .022
        b = (d - .1 + .12 * np.sin(i)) / .34
        r = np.sqrt(a * a + b * b)
        g = np.maximum(g, np.exp(-((r - .8) / .16) ** 2) * (a > -.5))
    g *= body
    return mixc(c, lin('#C8FFF4'), g * .8), h, E + lin('#6FF0E0') * (g * .9)[..., None]


def x_king(L, P, T, U, sp):
    jaw(L, P, T, U, sp, 18, .18, .85, .5, '#B9D6DC', teeth=6, tl=.07, upper=1.)
    g = pbr('crown', '#E9C766', rough=.25, metal=.9, mottle=(8, .25), ao=.5, edge=('#FFF2B0', .5, .03))
    for i, (u, l) in enumerate([(.1, .16), (.135, .24), (.17, .34), (.205, .26), (.24, .18)]):
        for v in (.25, .33, .17):
            b = L.at(u, v)
            j = int(u * (L.n - 1))
            dr = U[j] + [.25 + .1 * i, (v - .25) * -5, 0]
            k = 1 if v == .25 else .62
            cone('cr', g, b - dr * .03, b + dr * l * k, .034, bend=T[j] * -.03)
    barbel(L, .05, .56, [(0, 0, 0), (-.1, -.1, -.2), (.05, -.14, -.42), (.3, -.1, -.5)], .02, '#BFEDEA')
    barbel(L, .07, .62, [(0, 0, 0), (0, -.1, -.22), (.16, -.14, -.36), (.42, -.1, -.34)], .017, '#BFEDEA')


SP['fish_mistking'] = dict(
    spine=[(-.92, -.16, .02), (-.5, -.1, .06), (0, 0, .06), (.42, .1, -.08), (.86, .06, -.16)],
    top=[(0, .05), (.06, .14), (.2, .25), (.4, .29), (.7, .16), (.92, .055), (1, .07)],
    bot=[(0, .05), (.06, .13), (.2, .23), (.42, .27), (.7, .14), (.92, .055), (1, .07)],
    wid=[(0, .04), (.08, .12), (.3, .2), (.65, .11), (1, .03)],
    back='#1F5566', side='#7FB8C6', belly='#EAF6F4', fin=('#2A6E80', '#BFF2EE'), finedge='#F0FFFC', scales=(30, 38, .6),
    paint=p_king, emit=1.8, finglow=.12, metal=.45, rough=.26, coat=.7,
    fins=[dict(kind='dorsal', u=(.27, .86), h=[(0, .25), (.2, .56), (.5, .46), (.8, .26), (1, .08)], rays=14, spiny=True, rag=.24, sweep=.45),
          dict(kind='anal', u=(.56, .88), h=[(0, .12), (.25, .38), (1, .06)], rays=8, spiny=True, rag=.24, sweep=.7),
          dict(kind='tail', a=58, l=[(0, .62), (.3, .36), (.5, .24), (.7, .36), (1, .62)], rays=15, spiny=True, rag=.16),
          dict(kind='pelv', u=.36, v=.68, a=(-75, -35), l=.36, rays=5, spiny=True, rag=.25),
          dict(kind='pect', u=.3, v=.56, a=(-60, 10), l=.4, rays=9, spiny=True, rag=.22, out=.6)],
    eyes=[dict(at=(.115, .425), r=.05, iris='#A8FFF0', o=dict(glow=1.4))],
    extra=x_king, pose=(8, 0, -16))


# --- cinderwyrm: long coiled lava eel-dragon with horns
def p_cind(uu, vv, d, c, h, E, nz, nf, sid, body):
    st, sr, sh, _ = scales(uu, vv, 62, 16, point=.5)
    gap = sm(.86, .98, sr) * sm(-1.1, .2, -d + .35 * (nz - .5) * 2)
    bel = 1 - sm(-.75, -.45, d)
    seg = sm(.55, .95, np.abs(np.sin(uu * 70 * np.pi)))
    hot = mixc(lin('#A81C04'), lin('#FF9A34'), sm(.5, 1.05, nz + .25 * -d))
    c = mixc(c, hot, np.maximum(gap * .85, bel * (.35 + .5 * seg)))
    return c, h, E + hot * np.maximum(gap * .55, bel * seg * .6)[..., None]


def x_cind(L, P, T, U, sp):
    jaw(L, P, T, U, sp, 26, .085, .85, .45, '#5A2014', teeth=5, tl=.07, upper=1., inner='#FF6A10')
    m = pbr('horn', '#2A201E', rough=.35, coat=.4, mottle=(10, .3), ao=.4)
    for v, k in ((.36, 1), (.14, .9)):
        for u, l in ((.07, .42), (.085, .26)):
            b = L.at(u, v)
            s = -1 if v > .25 else 1
            tube('h', m, [b, b + [.1 * k, s * .1, .16 * l / .4], b + [.3 * l / .4, s * .16, .2 * l / .4], b + [.46 * l / .4, s * .12, .32 * l / .4]],
                 [.062, .042, .005], m=12, n=40)
    for u in np.linspace(.12, .93, 34):
        j = int(u * (L.n - 1))
        b = L.at(u, .25)
        cone('s', m, b - U[j] * .02, b + (U[j] + T[j] * .7) * (.15 * (1 - .65 * u)), .028)


th = np.linspace(0, 1, 13)
SP['fish_cinderwyrm'] = dict(
    spine=[(-.62, -.42, .42), (-.4, -.4, .5), (-.12, -.36, .42), (-.02, -.3, .12), (-.26, -.22, -.12), (-.62, -.12, -.3),
           (-.62, .0, -.66), (-.15, .08, -.8), (.32, .1, -.62), (.52, .1, -.2), (.42, .08, .22), (.52, .02, .56), (.86, -.05, .66)],
    top=[(0, .06), (.02, .12), (.055, .19), (.1, .145), (.3, .17), (.6, .14), (.85, .07), (1, .02)],
    bot=[(0, .05), (.02, .09), (.055, .15), (.1, .13), (.3, .15), (.6, .13), (.85, .07), (1, .02)],
    wid=[(0, .06), (.02, .12), (.055, .17), (.1, .12), (.3, .14), (.6, .12), (.85, .06), (1, .015)],
    back='#1A1210', side='#3A1812', belly='#E8561A', fin=('#F0501A', '#FFC050'), scales=(62, 16, .9), pointy=.5,
    paint=p_cind, emit=2.4, finglow=.7, gillcov=0, lateral=0, gill=.07, rough=.36, metal=.1,
    fins=[dict(kind='tail', a=50, l=[(0, .3), (.5, .42), (1, .3)], rays=7, spiny=True, rag=.3),
          dict(kind='pect', u=.125, v=.52, a=(-60, 40), l=.3, w=.02, rays=6, spiny=True, rag=.3, out=.6)],
    eyes=[dict(at=(.05, .42), r=.045, iris='#FFE070', o=dict(glow=1.2, slit=True))],
    extra=x_cind, pose=(6, 0, 0))


# --- frostjaw: armoured ice predator, huge underslung jaw with ice fangs
def p_jaw(uu, vv, d, c, h, E, nz, nf, sid, body):
    f = sm(.55, .7, vnoise(uu.shape, (50, 110), 18, 2)) * sm(.0, .7, d)
    c = mixc(c, lin('#FFFFFF'), f * .75)
    cr = np.exp(-((nf - .5) / .012) ** 2) * (1 - body)
    return mixc(c, lin('#A8F0FF'), cr * .6), h + f * .3, E


def x_jaw(L, P, T, U, sp):
    jaw(L, P, T, U, sp, 40, .3, 1.02, .6, '#5E8FAA', teeth=5, tl=.26, tw=.15, upper=.85, tc='#BFE6F2', inner='#0E2A44')
    m = crystal('ice', '#4AA6DC', '#E6FBFF', glow=.35)
    for u, l, v in ((.2, .2, .25), (.27, .32, .27), (.34, .4, .23), (.42, .36, .26), (.5, .28, .24), (.58, .2, .25),
                    (.24, .2, .36), (.33, .24, .37), (.43, .2, .37)):
        j = int(u * (L.n - 1))
        b = L.at(u, v)
        nn = U[j] + T[j] * .75 + [0, (.25 - v) * 5, 0]
        gem('i', m, b - nn * .06, nn, l * 1.25, .05 + l * .05, sides=5, tip=.75, taper=.7)


SP['fish_frostjaw'] = dict(
    spine=[(-.78, -.2, .06), (-.42, -.12, .08), (.02, 0, .04), (.42, .08, -.04), (.8, .02, .1)],
    top=[(0, .09), (.06, .19), (.22, .32), (.4, .33), (.68, .19), (.9, .075), (1, .08)],
    bot=[(0, .03), (.06, .08), (.22, .22), (.42, .3), (.68, .17), (.9, .07), (1, .08)],
    wid=[(0, .11), (.06, .2), (.22, .29), (.42, .26), (.68, .13), (1, .03)],
    back='#2F6E94', side='#86BAD2', belly='#EAF6FA', fin=('#3E86AE', '#DDF6FF'), finedge='#FFFFFF', scales=(22, 26, .75),
    pointy=.4, paint=p_jaw, rough=.24, coat=.7, metal=.15, gill=.3,
    fins=[dict(kind='dorsal', u=(.66, .88), h=[(0, .12), (.3, .24), (1, .06)], rays=7, spiny=True, rag=.25),
          dict(kind='anal', u=(.6, .86), h=[(0, .1), (.3, .28), (1, .06)], rays=8, spiny=True, rag=.25),
          dict(kind='tail', a=52, l=[(0, .5), (.5, .3), (1, .5)], rays=11, spiny=True, rag=.22),
          dict(kind='pect', u=.36, v=.57, a=(-70, 0), l=.38, rays=8, spiny=True, rag=.22, out=.7)],
    eyes=[dict(at=(.17, .41), r=.062, iris='#4AE2FF', o=dict(glow=1.1, slit=True, rim='#0A2030'))],
    extra=x_jaw, pose=(8, 0, -20))


# --- cuttlefish: own model (mantle, skirt fin, W pupil eye, arms)
def cuttlefish():
    reset(5)
    n = 140
    t = np.linspace(0, 1, n)
    P = spline(t, [(.78, .1, .62), (.4, .04, .3), (.02, -.02, .0), (-.28, -.08, -.2)])
    w = curve(t, [(0, .03), (.12, .2), (.45, .37), (.8, .33), (.93, .28), (1, .22)])
    T, S, U = frames(P)
    L = Loft(P, w * .72, w, w * .95, m=120, fr=(T, -S, U))
    vv, uu = np.meshgrid(np.linspace(0, 1, TH), np.linspace(0, 1, TW), indexing='ij')
    d = np.sin(2 * np.pi * vv)
    nz = vnoise((TH, TW), (6, 9), 3)
    z = np.sin((uu * 11 + 2.4 * vnoise((TH, TW), (5, 5), 9, 2) + 1.4 * np.abs(d - .1)) * np.pi * 2)
    c = mixc(lin('#E3BFC4'), lin('#A8607E'), sm(-.6, .3, d + nz * .3 - .1))
    c = mixc(c, lin('#3E1A34'), sm(.05, .55, z) * sm(-.45, .1, d) * .85)
    c = mixc(c, lin('#F6E4D8'), sm(.66, .76, vnoise((TH, TW), (46, 70), 12, 2)) * .75)
    c = c * (.8 + .4 * nz)[..., None]
    c = c * (.6 + .8 * vnoise((TH, TW), (50, 80), 31, 3))[..., None]
    skin = pbr('skin', image('c', np.clip(c * .85, 0, 1)), rough=.45, coat=.22, mottle=None, bump=(40, .4), ao=.6, sss=.1)
    L.build('mantle', skin)
    sk = pbr('skirt', 'Col', rough=.35, coat=.4, mottle=(9, .25), ao=.4, translucent=.4)
    s = np.linspace(0, 1, 9)
    for v, sg in ((.25, 1), (.75, -1)):
        u = .04 + .88 * s
        R = L.at(u, np.full(9, v))
        j = (u * (n - 1)).astype(int)
        hh = curve(s, [(0, .1), (.4, .2), (.8, .17), (1, .05)])
        fin('sk', sk, R - U[j] * sg * .03, R + U[j] * sg * hh[:, None] - [0, .12, 0], '#8E4E72', '#F0C6D2', rays=16, ragged=.05, belly=-.08, edgec='#FFE9EE')
    # head
    hp = P[-1]
    tt = T[-1]
    h2 = Loft(np.array([hp - tt * .06 + tt * q for q in np.linspace(0, .4, 40)]),
              curve(np.linspace(0, 1, 40), [(0, .2), (.3, .235), (.7, .2), (1, .13)]) * .95, m=60)
    h2.build('head', pbr('hs', '#9A5876', rough=.3, coat=.6, mottle=(9, .4), bump=(40, .2), ao=.6))
    ex = pbr('ey', 'Col', rough=.1, coat=1., mottle=None, bump=None, ao=.3)

    def ec(A, B):
        a = np.degrees(A)
        x, y = a * np.cos(B), a * np.sin(B)
        w_ = np.abs(y + 8 - 7 * np.cos(x / 5.2)) < 5
        k = np.zeros(A.shape + (3,)) + lin('#E9B83E') * (1.15 - .6 * sm(10, 44, a))[..., None]
        k = np.where((w_ & (np.abs(x) < 27))[..., None], lin('#080506'), k)
        return mixc(k, lin('#EBC4CC'), sm(40, 48, a))
    e = hp + tt * .13 + U[-1] * .03
    ball('eye', ex, e + [0, -.17, 0], .115, col=ec, uvrot=(-8, 0, -12))
    ball('hl', emissive('h', '#FFFFFF', 1.6), e + [-.045, -.283, .05], .018, n=12)
    # arms
    am = pbr('arm', '#B4708C', rough=.3, coat=.6, mottle=(12, .4), bump=(40, .15), ao=.6)
    su = pbr('suck', '#F2D6D6', rough=.35, coat=.4, mottle=None, ao=.4)
    b = hp + tt * .3
    for i in range(8):
        a = (i - 3.5) / 3.5
        dr = norm(tt * 1. + U[-1] * a * .85)
        y = -.1 + .16 * (i % 2)
        l = .42 + .12 * (1 - abs(a)) + .05 * (i % 3)
        pts = np.array([b + U[-1] * a * .1 + [0, y, 0], b + dr * l * .45 + [0, y * 1.8, 0], b + dr * l * .85 + U[-1] * a * .1 + [0, y * 2.2, .02],
                        b + dr * l + U[-1] * a * .26 + [0, y * 2, .06], b + dr * l * .92 + U[-1] * a * .36 + [0, y * 2, .1]])
        tube('a', am, pts, [.058, .05, .036, .02, .006], n=60, m=12)
        Q = spline(np.linspace(.2, .85, 9), pts)
        if i % 2 == 0:
            for q in Q:
                ball('s', su, q + [0, -.036, 0], .015, n=10)
    for a in (-.5, .35):
        dr = tt * 1. + U[-1] * a
        pts = [b, b + dr * .35 + [0, -.1, 0], b + dr * .62 + [.02, -.12, -.08], b + dr * .74 + [.08, -.12, -.16]]
        tube('t', am, pts, [.03, .024, .022, .05, .045, .008], n=70, m=12)
    render('fish_cuttlefish', (6, 0, 0))


if __name__ == '__main__':
    import time
    for k in sys.argv[1:] or list(SP) + ['fish_cuttlefish']:
        t0 = time.time()
        cuttlefish() if k == 'fish_cuttlefish' else fish(dict(SP[k], name=k))
        print('ICON', k, round(time.time() - t0, 1), flush=True)
