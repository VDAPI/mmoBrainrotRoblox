"""Maluje atlas ramki gracza B (Szyld): atlas.png 1024x256 + rects.json. Tylko Pillow + numpy.
Kazda czesc: maska + wysokosc + kolor, oswietlenie z lewej-gory, cien na to, co pod spodem."""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
A = 2.4          # px atlasu na 1 px ramki
SS = 4           # nadprobkowanie
S = A * SS
rng = np.random.default_rng(7)

def box(a, r, ax):
    r = max(1, int(r)); k = 2 * r + 1
    p = [(0, 0)] * 2; p[ax] = (r + 1, r)
    c = np.cumsum(np.pad(a, p, mode="edge").astype(np.float64), axis=ax)
    n = a.shape[ax]
    return ((np.take(c, range(k, k + n), ax) - np.take(c, range(0, n), ax)) / k).astype(np.float32)
def blur(a, u):
    r = u * S / 1.8
    for _ in range(3): a = box(box(a, r, 0), r, 1)
    return a
def tex(gw, gh, seed):
    g = np.random.default_rng(seed).random((gh, gw)).astype(np.float32)
    return g
def sample(t, x, y):
    """gladkie probkowanie szumu (zawijane)"""
    h, w = t.shape
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int)
    fx = x - x0; fy = y - y0; fx = fx*fx*(3-2*fx); fy = fy*fy*(3-2*fy)
    g = lambda i, j: t[(y0 + j) % h, (x0 + i) % w]
    return (g(0,0)*(1-fx)+g(1,0)*fx)*(1-fy)+(g(0,1)*(1-fx)+g(1,1)*fx)*fy
def fbm(x, y, seed, o=4):
    s = 0; a = .5; n = 0
    for i in range(o):
        s = s + a * sample(tex(64, 64, seed + i), x * 2**i, y * 2**i); n += a; a *= .5
    return s / n
def ramp(t, stops):
    t = np.clip(t, 0, 1); xs = [s[0] for s in stops]
    return np.stack([np.interp(t, xs, [int(s[1][i:i+2], 16)/255 for s in stops]) for i in (1, 3, 5)], -1).astype(np.float32)
WOOD = [(0,"#0a0a0d"),(.28,"#171514"),(.5,"#272220"),(.72,"#3a322d"),(.9,"#50463e"),(1,"#6a5e53")]  # stary dab o zmierzchu
IRON = [(0,"#0e1624"),(.4,"#223653"),(.7,"#41608a"),(1,"#86a3c6")]     # granatowa stal
BRASS = [(0,"#4a3013"),(.4,"#8a5f28"),(.7,"#c1914a"),(1,"#ecc983")]

class Piece:
    def __init__(s, w, h):
        s.w, s.h = w, h
        s.W, s.H = round(w*A)*SS, round(h*A)*SS
        yy, xx = np.mgrid[0:s.H, 0:s.W].astype(np.float32)
        s.x, s.y = (xx+.5)/S, (yy+.5)/S
        s.rgb = np.zeros((s.H, s.W, 3), np.float32); s.a = np.zeros((s.H, s.W), np.float32)
    def draw(s, fn):
        im = Image.new("L", (s.W, s.H), 0); fn(ImageDraw.Draw(im)); return np.asarray(im, np.float32)/255
    def poly(s, pts): return s.draw(lambda d: d.polygon([(x*S, y*S) for x, y in pts], fill=255))
    def rr(s, x0, y0, x1, y1, r=0): return s.draw(lambda d: d.rounded_rectangle([x0*S, y0*S, x1*S-1, y1*S-1], r*S, fill=255))
    def circ(s, cx, cy, r): return np.clip((r - np.hypot(s.x-cx, s.y-cy))*S+.5, 0, 1)
    def line(s, pts, w):
        def f(d):
            p = [(x*S, y*S) for x, y in pts]; d.line(p, fill=255, width=round(w*S), joint="curve")
            for q in (p[0], p[-1]): d.ellipse([q[0]-w*S/2, q[1]-w*S/2, q[0]+w*S/2, q[1]+w*S/2], fill=255)
        return s.draw(f)
    def add(s, m, h, alb, spec=0., gloss=12, shadow=.6, sh=(0.6, 1.2), sr=1.2, amb=.42):
        if shadow:
            k = blur(np.roll(m, (round(sh[1]*S), round(sh[0]*S)), (0, 1)), sr) * shadow * (1-m)
            s.rgb *= (1-k)[..., None]
        gy, gx = np.gradient(h, 1/S)
        n = 1/np.sqrt(gx*gx+gy*gy+1); L = np.array([-.42, -.74, .62]); L = L/np.linalg.norm(L)
        d = np.clip((-gx*L[0]-gy*L[1]+L[2])*n, 0, 1)
        H = L+np.array([0, 0, 1]); H /= np.linalg.norm(H)
        sp = np.clip((-gx*H[0]-gy*H[1]+H[2])*n, 0, 1)**gloss*spec
        c = alb*(amb+1.05*d)[..., None]+sp[..., None]*np.array([1, .96, .88])
        s.rgb = s.rgb*(1-m)[..., None]+np.clip(c, 0, 1)*m[..., None]; s.a = np.maximum(s.a, m)
    def bevel(s, m, r, k=1.):
        b = np.clip((blur(m, r)-.5)*2, 0, 1); return np.sqrt(1-(1-b)**2)*r*k
    def wood(s, seed, vert=False, knots=(), tone=0., f=1.):
        u, v = (s.y, s.x) if vert else (s.x, s.y)
        w = v + (fbm(u/38, v/16, seed, 3)-.5)*7
        kn = 0
        for kx, ky, r in knots:
            g = np.exp(-((u-kx)/(r*3.2))**2); dv = v-ky
            w = w - np.sign(dv)*g*r*1.1*np.exp(-np.abs(dv)/(r*2.2))*1.6
            q = np.hypot((u-kx)/1.55, dv)
            kn = kn+np.exp(-(q/r)**4)*(.75+.25*np.cos(q*5))
        g1 = fbm(u/60+3, w*.42*f, seed+20, 2); g2 = fbm(u/34, w*1.35*f, seed+30, 3); g3 = fbm(u/9, w*4*f, seed+40, 2)
        big = fbm(u/45, v/30, seed+50, 2)
        crack = np.clip((g2-.66)*9, 0, 1)+np.clip((.29-g2)*9, 0, 1)
        t = .47+(g1-.5)*.75+(g2-.5)*.6+(g3-.5)*.22+(big-.5)*.35+tone-crack*.2-kn*.3
        return ramp(t, WOOD), (g2-.5)*.5*(1/1)+(g3-.5)*.16-crack*.16-kn*.25
    def plank(s, m, seed, r=2.2, knots=(), tone=0., vert=False, **k):
        alb, h = s.wood(seed, vert, knots, tone)
        e = np.clip((blur(m, 1.6)-.5)*2, 0, 1)
        worn = np.clip(1-e*1.15, 0, 1)*(.4+.9*fbm(s.x/7, s.y/7, seed+70, 3))   # wytarte krawedzie
        alb = alb*(1+worn[..., None]*.75)+worn[..., None]*np.array([.035, .035, .04])
        s.add(m, s.bevel(m, r, .85)+h*.9, alb, .1, 10, **k)
    def iron(s, m, seed, r=1.1, tone=0., **k):
        n = fbm(s.x/2.6, s.y/2.6, seed, 3); b = fbm(s.x/9, s.y/9, seed+9, 2)
        s.add(m, s.bevel(m, r)+(n-.5)*.42, ramp(.42+tone+(b-.5)*.7+(n-.5)*.2, IRON), .36, 16, **k)
    def brass(s, m, seed, r=.8, tone=0., **k):
        n = fbm(s.x/2, s.y/2, seed, 3)
        s.add(m, s.bevel(m, r, 1.1)+(n-.5)*.16, ramp(.5+tone+(n-.5)*.45, BRASS), .4, 14, **k)
    def nail(s, cx, cy, r=1.6, brass=True):
        q = np.hypot(s.x-cx, s.y-cy); m = np.clip((r-q)*S+.5, 0, 1); h = np.sqrt(np.clip(r*r-q*q, 0, None))*.8
        s.add(m, h, ramp(np.full_like(h, .62), BRASS if brass else IRON), .55, 18, shadow=.75, sh=(.3, .7), sr=.7)
    def groove(s, x0, y0, x1, y1, r):
        """zaglebienie na pasek: ciemne dno, jasna dolna krawedz drewna"""
        lip = s.rr(x0-1.1, y0-1.1, x1+1.1, y1+1.1, r+1.1); m = s.rr(x0, y0, x1, y1, r)
        t = np.clip((s.y-y0)/(y1-y0), 0, 1)
        s.rgb *= (1-(lip*(1-t)*.62))[..., None]
        s.rgb += (lip*(1-m)*np.clip(t*1.5-.5, 0, 1)*.2)[..., None]*np.array([.75, .82, 1])
        s.rgb = s.rgb*(1-m)[..., None]+(m*(.045+.035*t))[..., None]*np.array([.8, .88, 1.1])
    def rim(s, u=.55):
        """cienki ciemny obrys, zeby szyld odcinal sie od jasnego nieba"""
        o = np.clip(blur(s.a, u)*3.2, 0, 1); s.rgb = s.rgb*s.a[..., None]+(1-s.a)[..., None]*np.array([.035, .025, .02])
        s.a = np.maximum(s.a, o*.92)
    def img(s):
        k = np.dstack([np.clip(s.rgb, 0, 1)*s.a[..., None], s.a]).reshape(s.H//SS, SS, s.W//SS, SS, 4).mean((1, 3))
        k[..., :3] /= np.maximum(k[..., 3:], 1e-4); return Image.fromarray((np.clip(k, 0, 1)*255+.5).astype(np.uint8), "RGBA")

def bez(p0, p1, p2, p3, n=24):
    return [tuple((1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d for a, b, c, d in zip(p0, p1, p2, p3)) for t in np.linspace(0, 1, n)]
def wob(p, m, seed, k=.55):
    """nierowna, recznie ciosana krawedz"""
    n = (fbm(p.x/6, p.y/6, seed, 3)-.5)*k; b = blur(m, .5)
    return np.clip((b-.5+n*.55)*S*.9+.5, 0, 1)

# ---------------------------------------------------------------- szyld 270 x 104
W, H = 270, 104
def board():
    p = Piece(W, H)
    # dolna, krotsza deska (mana), rzezbiony koniec
    lo = [(58, 56), (206, 56), (206, 76)]+bez((206, 76), (205, 83), (196, 85), (188, 84))+[(58, 84)]
    p.plank(wob(p, p.poly(lo), 3), 11, 2.2, [(140, 83, 2.6)], -.08)
    # gorna, dluga deska (nick, zycie), koniec w ksztalcie wolutki szyldu
    up = [(58, 9)]+bez((58, 9), (120, 7), (200, 7.5), (238, 9))+bez((238, 9), (252, 9.5), (254, 14), (260, 16))+\
         bez((260, 16), (269, 20), (270.5, 27), (264.5, 32))+bez((264.5, 32), (263, 35), (263, 37), (264.5, 40))+\
         bez((264.5, 40), (270, 47), (266, 58), (254, 59.5))+[(58, 59.5)]
    um = wob(p, p.poly(up), 5)
    p.plank(um, 23, 2.4, [(171, 20, 3.0)], .02, shadow=.8, sh=(.3, 2.2), sr=1.6)
    # stalowe okucie calej krawedzi gornej deski + kuta skuwka na prawym koncu
    inn = np.clip((blur(um, 2.0)-.8)*S*.75, 0, 1)
    edge = 233+3.2*np.cos((p.y-34)/25*np.pi*2)
    cap = np.clip((p.x-edge)*S+.5, 0, 1)
    p.iron(um*np.maximum(1-inn, cap), 67, .8, .06-.27*cap*inn, shadow=.7, sh=(.2, .7), sr=.8)
    for nx, ny in ((100, 9.3), (150, 9.0), (200, 9.2), (120, 57.9), (170, 57.9), (216, 57.9)): p.nail(nx, ny, .85)
    lm2 = wob(p, p.poly(lo), 3); li = np.clip((blur(lm2, 1.8)-.8)*S*.75, 0, 1)
    p.iron(lm2*(1-li)*np.clip((p.y-72)*S, 0, 1), 69, .8, .02, shadow=.6, sh=(.2, -.4), sr=.7)
    # rowki
    p.groove(*HP, 3); p.groove(*MP, 2.5)
    # kute okucia: rama obrazu
    # rama obrazu
    fx0, fy0, fx1, fy1 = 2, 4, 66, 98
    ix0, iy0, ix1, iy1 = PORT
    o = [(fx0, fy0), (fx1, fy0), (fx1, fy1), (fx0, fy1)]; i = [(ix0, iy0), (ix1, iy0), (ix1, iy1), (ix0, iy1)]
    hole = p.rr(ix0, iy0, ix1, iy1, 1)
    full = p.rr(fx0, fy0, fx1, fy1, 2.5)
    k = blur(np.roll(full, (round(1.5*S), round(1.2*S)), (0, 1)), 1.8)*.7*(1-full); p.rgb *= (1-k)[..., None]
    p.rgb *= (1-full)[..., None]; p.a = np.maximum(p.a, full)
    for n, sd, vert, tn in ((0, 41, 0, .1), (2, 44, 0, -.02), (3, 47, 1, .06), (1, 53, 1, -.02)):
        a, b = o[n], o[(n+1) % 4]; c, d = i[(n+1) % 4], i[n]
        m = p.poly([a, b, c, d])*full
        p.plank(m, sd, 2.0, tone=tn, vert=bool(vert), shadow=0)
    # mosiezna listwa wokol obrazu
    lm = p.rr(ix0-1.9, iy0-1.9, ix1+1.9, iy1+1.9, 1.8)*(1-hole); p.brass(lm, 61, .7, -.06, shadow=.5, sh=(0, .5), sr=.6)
    # kute narozniki ramy
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        cx = fx0-.8 if sx > 0 else fx1+.8; cy = fy0-.8 if sy > 0 else fy1+.8
        q = lambda dx, dy: (cx+sx*dx, cy+sy*dy)
        pts = [q(0, 0), q(15, 0)]+bez(q(15, 0), q(18, 3), q(14, 5.4), q(9.5, 5.6))+bez(q(8.5, 6), q(6.4, 6.4), q(6, 6.8), q(5.6, 9.5))+\
              bez(q(5.6, 9.5), q(5.4, 14), q(3, 18), q(0, 15))
        m = p.poly(pts); p.iron(m, 71+sx+3*sy, 1.0, .04, shadow=.7, sh=(.2, .8), sr=.8)
        p.nail(*q(11, 2.9), 1.15); p.nail(*q(2.9, 11), 1.15)
    # dno obrazu (pod ViewportFrame), cien od ramy
    p.rgb = p.rgb*(1-hole)[..., None]+(hole*.06)[..., None]
    # mosiezna tabliczka poziomu na dolnej listwie
    pl = LVL; m = p.rr(*pl, 3)
    p.iron(p.rr(pl[0]-1.6, pl[1]-1.6, pl[2]+1.6, pl[3]+1.6, 4), 83, 1.0, .1, shadow=.8)
    m2 = p.rr(*pl, 2.6); t = (p.y-pl[1])/(pl[3]-pl[1])
    p.rgb = p.rgb*(1-m2)[..., None]+(m2*(.06+.05*t))[..., None]*np.array([.75, .9, 1.25])
    # gniazdo na Auto: kuta obrecz (przycisk to osobny obraz)
    p.iron(p.circ(*AUTO, 18.2), 91, 1.4, -.05, shadow=.8, sh=(.3, 1.4), sr=1.4)
    # haki na zwierzaka i ich blaszki
    p.rim(); return p
HP = (76, 33, 258, 55); MP = (76, 62, 181, 76); PORT = (10, 12, 58, 84); LVL = (18, 84, 50, 101); AUTO = (203, 77)

def pet():
    """wiszacy szyldzik zwierzaka 44 x 52 (z lancuszkami)"""
    p = Piece(44, 49)
    for x in (9, 35):
        p.iron(p.rr(x-3, 0, x+3, 5.5, 1.6), 101+x, .8, .05, shadow=0); p.nail(x, 2.6, 1.2)
        for y in (7.0, 9.6):
            m = np.clip((1.05-np.abs(np.hypot((p.x-x)/1.0, (p.y-y)/1.35)-1.9))*S*.7+.5, 0, 1); p.iron(m, 105, .5, .25, shadow=.4)
    b = [(3, 11.5)]+bez((3, 11.5), (14, 9.6), (30, 9.6), (41, 11.5))+[(43.4, 44)]+bez((43.4, 44), (43, 47.6), (30, 46.8), (22, 48.6))+bez((22, 48.6), (14, 46.8), (1, 47.6), (.6, 44))
    m = wob(p, p.poly(b), 9, .35); p.plank(m, 113, 2.0, tone=.04, shadow=.5)
    p.iron(m*(1-np.clip((blur(m, 1.4)-.8)*S*.75, 0, 1)), 115, .7, .05, shadow=.5, sh=(.2, .5), sr=.6)
    o = p.rr(*PETIN, 3); p.brass(p.rr(PETIN[0]-1.5, PETIN[1]-1.5, PETIN[2]+1.5, PETIN[3]+1.5, 4.2)*(1-o), 121, .7, -.05, shadow=.4, sr=.6)
    t = np.clip((p.y-PETIN[1])/(PETIN[3]-PETIN[1]), 0, 1); g = np.exp(-((p.x-24)**2+(p.y-24)**2)/160)
    c = ramp(.9-t*.7+g*.25, [(0, "#66707e"), (.5, "#a3aab0"), (1, "#dfdcca")]); n = fbm(p.x/8, p.y/5, 130, 3)
    c = c*(.86+.28*n)[..., None]*(1-.45*np.clip(1-(p.y-PETIN[1])/2.5, 0, 1))[..., None]
    p.rgb = p.rgb*(1-o)[..., None]+c*o[..., None]
    p.groove(*PETBAR, 2)
    p.rim(); return p
PETIN = (5, 13.6, 39, 35.6); PETBAR = (4.5, 38.7, 39.5, 44.1)

def auto():
    p = Piece(32, 32); c = (16, 16); q = np.hypot(p.x-16, p.y-16)
    p.iron(p.circ(*c, 15.2), 141, 1.0, -.12, shadow=0)
    ring = p.circ(*c, 15.4)*(1-p.circ(*c, 13.2)); p.brass(ring, 143, .8, -.03, shadow=.5, sr=.6)
    p.rgb *= (1-.35*np.clip((q-6)/8, 0, 1)*(q < 13.2))[..., None]
    p.a = p.circ(*c, 15.5); return p
def shield(on):
    p = Piece(32, 34); P = lambda k: [(16+(x-16)*k, 16.6+(y-16.6)*k) for x, y in
        [(3, 3.4)]+bez((3, 3.4), (8, 5), (12, 4.6), (16, 1.8))+bez((16, 1.8), (20, 4.6), (24, 5), (29, 3.4))+
        bez((29, 3.4), (30.5, 17), (27, 27), (16, 32.4))+bez((16, 32.4), (5, 27), (1.5, 17), (3, 3.4))]
    p.iron(p.poly(P(1)), 151, 1.2, .12, shadow=0)
    m = p.poly(P(.80)); n = fbm(p.x/4, p.y/4, 155, 3)
    st = [(0, "#4a0d0c"), (.5, "#96201a"), (1, "#cf4030")] if on else [(0, "#16263f"), (.5, "#2c4a75"), (1, "#4c73a6")]
    half = (p.x < 16)*.16; p.add(m, p.bevel(m, 2.2, .7), ramp(.42+half+(n-.5)*.35, st), .16, 14, shadow=0)
    inner = blur(1-m, .7)*m; p.rgb *= (1-inner*.75)[..., None]
    def sword(sx):
        f = lambda t, o=0: (16+sx*(-7.6+15.2*t)+o*.72, 24.6-15.6*t+sx*o*.72)
        p.iron(p.poly([f(.24, -1.35), f(.92, -1.2), f(1.06, 0), f(.92, 1.2), f(.24, 1.35)]), 157, .8, .5, shadow=.8, sr=.7)
        p.brass(p.line([f(.24, -3.6), f(.24, 3.6)], 1.7), 158, .5, .12, shadow=.6, sr=.6)
        p.brass(p.line([f(.02), f(.2)], 1.9), 159, .6, -.1, shadow=.5, sr=.6)
    if on: sword(1); sword(-1)
    else:   # pokoj: miecz w dol, w pochwie
        p.iron(p.poly([(14.4, 13), (17.6, 13), (17.6, 24), (16, 27.5), (14.4, 24)]), 161, .9, .5, shadow=.8, sr=.7)
        p.brass(p.line([(11.4, 12.4), (20.6, 12.4)], 1.9), 162, .6, .15, shadow=.6, sr=.6)
        p.brass(p.line([(16, 7.6), (16, 11)], 2.1), 163, .7, 0, shadow=.4, sr=.5)
    p.rim(.4); return p
def vip():
    p = Piece(28, 15); m = p.poly([(1, 7.5), (4, 1.2), (24, 1.2), (27, 7.5), (24, 13.8), (4, 13.8)])
    p.brass(m, 171, 1.4, .08, shadow=0); p.rim(.35); return p

if __name__ == "__main__":
    # popiersie: glowa i barki z ostrego zrzutu (bez dolnych 20 px z przyciskami), proporcja 48:72
    Image.open(os.path.join(HERE, "../_wspolne/postac_ostra.png")).convert("RGB").crop((66, 12, 306, 372)).save(os.path.join(HERE, "popiersie.png"))
    at = Image.new("RGBA", (1024, 256)); r = {}
    def put(n, p, x, y):
        im = p.img(); at.paste(im, (x, y)); r[n] = [x, y, im.width, im.height, p.w, p.h]; print(n, im.size)
    put("board", board(), 0, 0)
    put("pet", pet(), 656, 0); put("auto", auto(), 768, 0)
    put("pvp0", shield(False), 852, 0); put("pvp1", shield(True), 936, 0); put("vip", vip(), 768, 84)
    at.save(os.path.join(HERE, "atlas.png")); json.dump(r, open(os.path.join(HERE, "rects.json"), "w"))
