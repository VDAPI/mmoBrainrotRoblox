# Unique items: painted cells of the game (art/icons/items_*.png) enlarged, regraded to the boss's theme and dressed
# with rendered ice, frost, wisps and an aura.
import sys
sys.path.insert(0, '/tmp/ikony/materialy/work')
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter as G, distance_transform_edt as D, zoom
from cells import cell

RAW = '/tmp/ikony/materialy/raw/'
S = 512
FIT = .84     # the painting leaves room for ornaments; post.finish crops again


def V(x, y):
    """Point of a 400 px view of the cell -> canvas."""
    o = S * (1 - FIT) / 2
    return o + x / 400 * S * FIT, o + y / 400 * S * FIT


def hx(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def base(key):
    q = int(S * FIT)
    im = Image.new('RGBA', (S, S))
    im.paste(cell(key).convert('RGBa').resize((q, q), Image.BICUBIC).convert('RGBA'), ((S - q) // 2, (S - q) // 2))
    a = np.asarray(im, float) / 255
    al = np.clip((a[..., 3] - .5) * 2.2 + .5, 0, 1) * np.clip(a[..., 3] * 3, 0, 1)   # crisp edge after enlarging
    rgb = np.asarray(im.convert('RGB').filter(ImageFilter.UnsharpMask(3, 25, 2)), float) / 255
    return np.dstack([rgb, np.maximum(al, a[..., 3] * .35)])


def hsv(rgb):
    mx, mn = rgb.max(-1), rgb.min(-1)
    d = np.maximum(mx - mn, 1e-5)
    r, g, b = np.moveaxis(rgb, -1, 0)
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return h, d / np.maximum(mx, 1e-4), mx


def ramp(L, stops):
    x = [p for p, _ in stops]
    c = np.array([hx(h) for _, h in stops])
    return np.stack([np.interp(L, x, c[:, k]) for k in range(3)], -1)


def noise(seed, cells=10, octv=4):
    r = np.random.default_rng(seed)
    o, a, t, c = 0, 1., 0, cells
    for _ in range(octv):
        o = o + a * zoom(r.random((c + 2, c + 2)), S / c + .01, order=3)[:S, :S]
        t += a
        a *= .55
        c *= 2
    return np.clip(o / t, 0, 1)


def grade(a, stops, mix=.84, warm=None, warm_h=(0, 70), warm_s=(.45, .7), warm_v=.35, gain=1., box=None):
    """Luminance ramp for the whole picture; saturated pixels of hue warm_h (gem, runes) get the `warm` ramp."""
    rgb = a[..., :3]
    h, s, v = hsv(rgb)
    L = np.clip((rgb @ [.35, .5, .15]) * gain, 0, 1)
    out = rgb * (1 - mix) + ramp(L, stops) * mix
    if warm:
        lo, hi = warm_h
        inh = (h >= lo) & (h <= hi) if lo <= hi else (h >= lo) | (h <= hi)
        m = G(inh * np.clip((s - warm_s[0]) / (warm_s[1] - warm_s[0]), 0, 1) * np.clip((v - warm_v) / .15, 0, 1), 1.2)
        if box:
            y, x = np.mgrid[0:S, 0:S]
            m = m * np.clip(1.4 - ((x - box[0]) / box[2]) ** 2 - ((y - box[1]) / box[3]) ** 2, 0, 1)
        m = np.clip(m * 1.3, 0, 1)[..., None]
        out = out * (1 - m) + ramp(v, warm) * m
    return np.dstack([np.clip(out, 0, 1), a[..., 3]])


ICE = [(0, '#070C14'), (.14, '#17304A'), (.34, '#3D708F'), (.56, '#86B9D2'), (.8, '#D6EEF8'), (1, '#FFFFFF')]
DARKICE = [(0, '#05080E'), (.18, '#142434'), (.42, '#2F5068'), (.64, '#6A9AB4'), (.86, '#CBE8F4'), (1, '#FFFFFF')]
SNOW = [(0, '#0A101A'), (.14, '#263C52'), (.34, '#5F8299'), (.56, '#AEC9D7'), (.8, '#EAF4F9'), (1, '#FFFFFF')]
CYAN = [(0, '#062A4A'), (.45, '#0E86D8'), (.75, '#52E0FF'), (1, '#F0FFFF')]
GRAVE = [(0, '#08060E'), (.16, '#251D34'), (.38, '#51455F'), (.6, '#978A8C'), (.82, '#DCCFB6'), (1, '#FFF8EA')]
VIOLET = [(0, '#1C0838'), (.4, '#6A24C8'), (.72, '#B878FF'), (1, '#FBEFFF')]
BONE = [(0, '#0E0C0C'), (.18, '#38322C'), (.4, '#857862'), (.62, '#C9BA96'), (.85, '#F2E9D0'), (1, '#FFFFFF')]
EMBER = [(0, '#0A0506'), (.2, '#3A1210'), (.4, '#8E3218'), (.6, '#D9842E'), (.8, '#FFD27A'), (1, '#FFF6D8')]
FIRE = [(0, '#4A0A02'), (.45, '#E03A08'), (.75, '#FFA02A'), (1, '#FFF3C0')]


def over(d, s):
    a = s[..., 3:]
    ra = a + d[..., 3:] * (1 - a)
    rgb = (s[..., :3] * a + d[..., :3] * d[..., 3:] * (1 - a)) / np.maximum(ra, 1e-4)
    return np.dstack([rgb, ra])


def sprite(name, x, y, size, rot=0, flip=False, tint=None, bright=1.):
    im = Image.open(RAW + name + '.png').convert('RGBA')
    im = im.crop(im.getchannel('A').getbbox())
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    k = size / max(im.size)
    im = im.convert('RGBa').resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
    im = im.rotate(rot, expand=True, resample=Image.BICUBIC).convert('RGBA')
    o = Image.new('RGBA', (S, S))
    o.paste(im, (int(x - im.width / 2), int(y - im.height / 2)))
    r = np.asarray(o, float) / 255
    rgb = np.clip((r[..., :3] - .66) * 1.7 + .55, 0, 1) * bright
    if tint:
        rgb = ramp(rgb @ [.3, .5, .2], tint)
    al = r[..., 3]
    ed = np.clip(G(al, 2.4) * 1.6, 0, 1) * .85          # own dark contour, so that it sits on the painting
    sh = np.dstack([np.zeros((S, S, 3)) + [.02, .05, .1], ed * (1 - al)])
    return over(sh, np.dstack([rgb, al]))


def frost(a, seed=1, amount=.75, top=.6, color='#E8F8FF', cells=22):
    amount, top = amount * .5, top * .62
    """Rime that settles on upper edges and in patches."""
    al = a[..., 3]
    L = G(a[..., :3] @ [.3, .59, .11], 2)
    gy = np.gradient(G(al, 5))[0]
    ly = np.gradient(G(L, 3))[0]
    d = D(al > .5)
    edge = np.clip(gy * 22, 0, 1) * np.exp(-d / 9) + np.clip(ly * 14, 0, 1) * .5
    n = noise(seed, cells)
    m = np.clip(edge * top * 1.6 + (n - .57) * 3.2 * amount, 0, 1) * np.clip((noise(seed + 1, 60, 3) - .3) * 2.6, 0, 1) * al
    m = np.clip(m, 0, .92)[..., None]
    c = hx(color) * (.78 + .3 * noise(seed + 2, 70, 3))[..., None]
    return np.dstack([a[..., :3] * (1 - m) + np.clip(c, 0, 1) * m, al])


def light(a, x, y, r, col, k=1., behind=False):
    k = k * .62
    """Soft glow; adds to the picture and to its aura."""
    yy, xx = np.mgrid[0:S, 0:S]
    d = np.sqrt((xx - x) ** 2 + (yy - y) ** 2) / r
    g = (np.exp(-d ** 2 * 2.2) * k)[..., None]
    if behind:
        return over(np.dstack([np.zeros((S, S, 3)) + hx(col), np.clip(g[..., 0], 0, 1)]), a)
    rgb = 1 - (1 - a[..., :3]) * (1 - np.clip(hx(col) * g, 0, 1))
    return np.dstack([rgb, np.maximum(a[..., 3], np.clip(g[..., 0] * .55, 0, 1))])


def sparkles(a, col, n, seed, r=(2, 5), spread=26):
    rs = np.random.default_rng(seed)
    near = np.argwhere((D(a[..., 3] < .4) < spread) & (a[..., 3] < .3))
    near = near[(near.min(1) > 26) & (near.max(1) < S - 26)]
    yy, xx = np.mgrid[0:S, 0:S]
    for y, x in near[rs.choice(len(near), n)]:
        q = rs.uniform(*r)
        dx, dy = abs(xx - x) / q, abs(yy - y) / q
        g = np.clip(np.exp(-(dx ** 2 + dy ** 2)) + np.exp(-(dx * 3) ** 2 - dy / 1.6) * .8 + np.exp(-(dy * 3) ** 2 - dx / 1.6) * .8, 0, 1)
        a = over(a, np.dstack([np.zeros((S, S, 3)) + hx(col), g]))
    return a


def wisps(a, pts, col, seed=0, light_c='#F4E4FF'):
    """Ghostly flames rising from the given points (x, y, height, width)."""
    yy, xx = np.mgrid[0:S, 0:S].astype(float)
    n1, n2 = noise(seed, 9), noise(seed + 5, 18)
    m = np.zeros((S, S))
    for x, y, h, w in pts:
        t = (y - yy) / h
        cx = x + (np.sin(t * 5 + x) * .35 + (n1 - .5) * 2.2) * w * np.clip(t, 0, 1)
        ww = w * np.clip(1 - t, 0, 1) ** .8 * (.45 + .8 * np.clip(t * 4, 0, 1)) + 1e-3
        f = np.exp(-((xx - cx) / ww) ** 2 * 1.6) * (t > -.08) * (t < 1) * np.clip((t + .08) * 8, 0, 1) * (.55 + .9 * n2)
        m = np.maximum(m, f)
    c = hx(col) + (hx(light_c) - hx(col)) * np.clip((m - .55) * 2, 0, 1)[..., None]
    return np.dstack([c, np.clip(m * 1.15, 0, 1)])


GRADES = dict(
    unique_hrimvald_amulet=('eq/necklace@70', dict(stops=DARKICE, warm=CYAN, warm_h=(340, 60), warm_v=.4, gain=1.2)),
    unique_hrimvald_axe=('eq/axe2h@100', dict(stops=ICE, gain=1.15)),
    unique_hrimvald_bow=('eq/longbow@95', dict(stops=ICE, gain=.95)),
    unique_hrimvald_crozier=('eq/holystaff@60', dict(stops=ICE, gain=1.15)),
    unique_hrimvald_helm=('eq/helmet_heavy@65', dict(stops=ICE, gain=1.3)),
    unique_hrimvald_mantle=('eq/armor_medium@75', dict(stops=SNOW, gain=1.1)),
    unique_hrimvald_ring=('eq/ring@70', dict(stops=ICE, warm=CYAN, warm_h=(340, 60), warm_v=.45, gain=1.15)),
    unique_hrimvald_robe=('eq/armor_light@90', dict(stops=ICE, gain=.84)),
    unique_hrimvald_shield=('eq/shield@40', dict(stops=DARKICE, warm=CYAN, warm_h=(150, 200), warm_s=(.3, .5), warm_v=.35, gain=1.3)),
    unique_hrimvald_staff=('eq/staff@55', dict(stops=DARKICE, warm=CYAN, warm_h=(340, 60), warm_v=.4, gain=1.3)),
    unique_morvane_warden=('eq/armor_heavy@40', dict(stops=GRAVE, warm=VIOLET, warm_h=(130, 200), warm_s=(.25, .45), warm_v=.35, gain=1.15)),
    unique_vaelgrath_bow=('eq/bow@80', dict(stops=BONE, gain=1.1)),
)



def sp(a, name, x, y, size, rot=0, behind=False, **k):
    s = sprite(name, *V(x, y), size, rot, **k)
    return over(s, a) if behind else over(a, s)


def amulet(a):
    a = frost(a, 3, .6, .5)
    a = sp(a, 'sp_shard', 152, 296, 105, -24, behind=True)
    a = sp(a, 'sp_shard', 248, 296, 105, 24, behind=True)
    a = sp(a, 'sp_shard', 200, 318, 190)
    a = light(a, *V(200, 300), 70, '#48CFFF', .55)
    return sparkles(a, '#E8FBFF', 3, 4), dict(glow='#3FB8F0', bloom=.7)


def axe(a):
    a = sp(a, 'sp_fan', 338, 62, 150, -48, behind=True)
    a = sp(a, 'sp_fan', 190, 128, 100, 118, behind=True)
    a = sp(a, 'sp_fan', 318, 222, 95, -165, behind=True)
    a = frost(a, 5, .8, .8)
    a = sp(a, 'sp_shard', 280, 100, 78, -45)
    a = light(a, *V(280, 100), 60, '#48CFFF', .8)
    a = light(a, *V(60, 350), 40, '#48CFFF', .4)
    return sparkles(a, '#E8FBFF', 4, 2), dict(glow='#3FB8F0', bloom=.6)


def bow(a):
    for x, y, r, k in ((352, 118, -118, 78), (300, 192, -128, 92), (208, 292, -140, 92), (130, 338, -155, 74)):
        a = sp(a, 'sp_fan', x, y, k, r, behind=True)
    a = frost(a, 8, .6, .7)
    a = sp(a, 'sp_shard', 246, 226, 62, -45)
    a = light(a, *V(246, 226), 60, '#48CFFF', .8)
    return sparkles(a, '#E8FBFF', 4, 7), dict(glow='#58C4F4', bloom=.65)


def crozier(a):
    a = sp(a, 'sp_star', 300, 98, 262, 0, behind=True)
    a = frost(a, 9, .6, .6)
    a = sp(a, 'sp_star', 300, 98, 128, 45)
    a = light(a, *V(300, 98), 70, '#8FE4FF', .75)
    return sparkles(a, '#F2FDFF', 3, 5), dict(glow='#7FD4F8', bloom=.65)


def helm(a):
    a = sp(a, 'sp_spires', 200, 62, 214, 2, behind=True)
    a = frost(a, 12, .9, .9)
    a = sp(a, 'sp_fan', 104, 128, 92, 62, behind=True)
    a = sp(a, 'sp_fan', 304, 122, 92, -62, behind=True)
    a = sp(a, 'sp_shard', 243, 108, 74, 0)
    a = light(a, *V(243, 110), 42, '#48CFFF', .6)
    a = light(a, *V(188, 172), 24, '#38C8FF', 1.)
    a = light(a, *V(272, 176), 24, '#38C8FF', 1.)
    return sparkles(a, '#E8FBFF', 3, 3), dict(glow='#3FB8F0', bloom=.55)


def mantle(a):
    a = frost(a, 15, .7, .8)
    a = sp(a, 'sp_fan', 62, 82, 104, 42, behind=True)
    a = sp(a, 'sp_fan', 322, 66, 96, -40, behind=True)
    a = sp(a, 'sp_shard', 232, 128, 62, 0)
    a = light(a, *V(232, 128), 46, '#48CFFF', .7)
    return sparkles(a, '#F2FDFF', 4, 11), dict(glow='#9FDCF6', bloom=.5)


def ring(a):
    a = sp(a, 'sp_fan', 200, 40, 190, 0, behind=True)
    a = sp(a, 'sp_fan', 92, 128, 92, 48, behind=True)
    a = sp(a, 'sp_fan', 308, 128, 92, -48, behind=True)
    a = frost(a, 18, .5, .7)
    a = light(a, *V(210, 145), 70, '#48D0FF', .45)
    return sparkles(a, '#E8FBFF', 3, 6), dict(glow='#3FB8F0', bloom=.6)


def robe(a):
    a = frost(a, 21, .6, .8)
    a = sp(a, 'sp_fan', 128, 52, 96, 40, behind=True)
    a = sp(a, 'sp_fan', 268, 52, 96, -40, behind=True)
    a = sp(a, 'sp_shard', 200, 92, 66, 0)
    a = light(a, *V(200, 92), 50, '#48CFFF', .85)
    return sparkles(a, '#F2FDFF', 6, 9), dict(glow='#6FCDF4', bloom=.65)


def shield(a):
    a = sp(a, 'sp_fan', 90, 62, 120, 38, behind=True)
    a = sp(a, 'sp_fan', 308, 62, 120, -38, behind=True)
    a = sp(a, 'sp_fan', 232, 366, 110, 180, behind=True)
    a = frost(a, 24, .9, .9)
    a = sp(a, 'sp_star', 222, 172, 175, 8)
    a = light(a, *V(222, 172), 80, '#48CFFF', .6)
    return sparkles(a, '#E8FBFF', 3, 8), dict(glow='#3FB8F0', bloom=.55)


def staff(a):
    a = sp(a, 'sp_fan', 314, 88, 150, -45, behind=True)
    a = frost(a, 27, .45, .6)
    a = sp(a, 'sp_shard', 318, 76, 172, -45)
    a = light(a, *V(318, 76), 80, '#38C0FF', .7)
    a = light(a, *V(72, 344), 40, '#38C0FF', .6)
    return sparkles(a, '#D8F6FF', 4, 12), dict(glow='#2FA8F0', bloom=.8)


def warden(a):
    w = wisps(a, [(*V(92, 80), 92, 24), (*V(118, 66), 70, 18), (*V(290, 72), 92, 24), (*V(312, 96), 66, 18), (*V(62, 280), 60, 14),
                  (*V(348, 270), 60, 14), (*V(200, 40), 60, 20)], '#8A3CF0', 3)
    a = over(w, a)
    a = sp(a, 'sp_chain', 196, 120, 196, 9, tint=GRAVE)
    a = light(a, *V(230, 175), 60, '#9A4CFF', .75)
    a = light(a, *V(230, 320), 60, '#9A4CFF', .4)
    return sparkles(a, '#E8D0FF', 3, 14, r=(2, 4)), dict(glow='#7A34D8', bloom=.7)


def dragonbow(a, ramp_=BONE, glow='#4FBFF4', gold=EMBER, ice=True):
    y, x = np.mgrid[0:S, 0:S]
    m = np.zeros((S, S))
    for px, py, r in ((205, 200, 30), (372, 40, 24), (32, 360, 24), (262, 122, 20), (130, 278, 20)):
        q = V(px, py)
        m = np.maximum(m, np.exp(-(((x - q[0]) ** 2 + (y - q[1]) ** 2) / (r * 1.6) ** 2) ** 2))
    g = ramp(np.clip(a[..., :3] @ [.3, .59, .11] * .95, 0, 1), gold)
    a = np.dstack([a[..., :3] * (1 - m[..., None]) + g * m[..., None], a[..., 3]])
    if ice:
        for px, py, r, k in ((300, 72, 28, 66), (242, 128, 38, 74), (158, 230, 42, 74), (92, 282, 48, 60)):
            a = sp(a, 'sp_fan', px, py, k, r, behind=True)
        a = frost(a, 31, .45, .45)
    a = light(a, *V(205, 200), 58, glow, .8)
    a = light(a, *V(300, 70), 50, glow, .3)
    a = light(a, *V(100, 300), 50, glow, .3)
    return sparkles(a, '#E8FBFF' if ice else '#FFC060', 5, 15, r=(2, 4)), dict(glow=glow, bloom=.75)


FN = dict(zip(GRADES, (amulet, axe, bow, crozier, helm, mantle, ring, robe, shield, staff, warden, dragonbow)))


def make(k):
    from post import finish
    b, g = GRADES[k]
    a, p = FN[k](grade(base(b), **g))
    return finish(Image.fromarray(np.uint8(np.clip(a, 0, 1) * 255)), sat=1.12, contrast=.96, local=.1, rim=.1, fill=.95, **p)


def make_ember_bow():
    """Second version of the Vaelgrath bow (fire theme)."""
    from post import finish
    a, p = dragonbow(grade(base('eq/bow@80'), stops=[(0, '#0A0506'), (.25, '#4A1510'), (.5, '#A8321A'), (.75, '#E8925A'), (1, '#FFF0D0')], gain=1.2),
                     glow='#FF6A1C', ice=False)
    return finish(Image.fromarray(np.uint8(np.clip(a, 0, 1) * 255)), sat=1.15, contrast=.96, local=.1, rim=.1, fill=.95, **p)
