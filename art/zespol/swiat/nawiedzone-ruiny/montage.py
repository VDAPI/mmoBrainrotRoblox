"""Montage 1920x1080 of the three renders and the plan from above, with a soft bloom on the ghost lights
(system python3 + PIL).
    python3 montage.py [v01] [tris]"""
import os
import sys
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v01'
TRIS = sys.argv[2] if len(sys.argv) > 2 else '?'
PLAN_W = 132.0           # studs across the plan render (ortho scale in build.py)


def font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def bloom(im):
    """Glow round the bright cold lights (lantern cores, wisps, ghosts)."""
    im = im.convert('RGB')
    r, g, b = im.split()
    cold = ImageChops.subtract(g, r).point(lambda v: 255 if v > 40 else (0 if v < 12 else (v - 12) * 9))
    bright = im.convert('L').point(lambda v: 255 if v > 170 else (0 if v < 110 else (v - 110) * 4))
    mask = ImageChops.multiply(bright, cold)
    hot = Image.composite(im, Image.new('RGB', im.size), mask)
    out = ImageChops.add(im, ImageEnhance.Brightness(hot.filter(ImageFilter.GaussianBlur(4))).enhance(0.45))
    return ImageChops.add(out, ImageEnhance.Brightness(hot.filter(ImageFilter.GaussianBlur(16))).enhance(0.35))


ims = []
for k in (1, 2, 3):
    p = os.path.join(HERE, '%s_%d.png' % (VER, k))
    im = bloom(Image.open(p))
    im.save(p)
    ims.append(im)
M = Image.new('RGB', (1920, 1080), (14, 16, 24))
M.paste(ims[1], (0, 0))                                                  # the 3/4 game camera, big
M.paste(ims[0].resize((636, 398), Image.LANCZOS), (1284, 0))
M.paste(ims[2].resize((636, 398), Image.LANCZOS), (1284, 402))
d = ImageDraw.Draw(M)


def label(x, y, t, sz):
    f = font(sz)
    w = d.textlength(t, font=f)
    d.rectangle((x - 5, y - 4, x + w + 6, y + sz + 5), fill=(10, 12, 18))
    d.text((x, y), t, font=f, fill=(226, 236, 232))


label(12, 10, 'swiat.nawiedzone-ruiny %s  ·  Nawiedzone Ruiny (dawny dwór), Mroczny Bór' % VER, 20)
label(12, 770, '2  3/4 z góry (kamera gry): całe ruiny, widma krążą po dziedzińcach', 15)
label(1294, 372, '1  podejście starą drogą do bramy', 15)
label(1294, 774, '3  dziedziniec z oczu gracza (postać 5 st.)', 15)
f1, f2 = font(18), font(15)
lines = [
    'Strefy: brama z basztą i łukiem · zarośnięty dziedziniec z suchą fontanną · zawalona wielka sala (kominek z widmowym',
    'ogniem, jedna więźba, belka kalenicowa runęła na posadzkę, drzewo w ścianie) · półzburzona okrągła wieża · krużganek',
    'z łukami i studnia w ogrodzie · stary cmentarz (nagrobki gładkie albo z wymyślonymi znakami, grobowce, płot) · zejście do',
    'krypty (schody w dół, ciemne wejście) · ruina kuchni · mur obwodowy z wyrwami. Bluszcz i korzenie na kamieniach,',
    'zimne niebiesko-zielone latarnie, ogniki i płaty mgły. Duże puste place zostają dla widm (widma na renderach tylko poglądowo).',
]
for k, t in enumerate(lines):
    d.text((20, 812 + k * 22), t, font=f2, fill=(214, 220, 214))
d.text((20, 930), '%s trójkątów  ·  mur 112 × 100 st., całość z ziemią 124 × 115 st., wys. do 30 st. (wieża)  ·  1 GLB, 30 siatek'
       % TRIS, font=f1, fill=(196, 216, 232))
d.text((20, 962), 'Bez krzyży, dzwonnic i symboli religijnych; bez krwi. Mgła (ruiny_mgla) w grze półprzezroczysta.',
       font=f2, fill=(180, 190, 200))
sw = [('kamień', '#686B6F'), ('kamień 2', '#55585C'), ('mech', '#4B6436'), ('bluszcz', '#2D4A31'), ('belki', '#3E332A'),
      ('łupek', '#3A3F48'), ('duch', '#6CFFD8'), ('duch 2', '#78C8FF'), ('znak', '#9CFFE0'), ('mgła', '#9DB8C6')]
d.text((20, 994), 'Kolory', font=f1, fill=(226, 236, 232))
for k, (n, hx) in enumerate(sw):
    x, y = 100 + k * 100, 994
    d.rectangle((x, y, x + 34, y + 34), fill=tuple(int(hx[i:i + 2], 16) for i in (1, 3, 5)), outline=(90, 90, 100))
    d.text((x + 40, y + 10), n, font=font(12), fill=(200, 200, 205))
# the plan from above
pl = Image.open(os.path.join(HERE, '%s_4.png' % VER)).convert('RGB')
ph = 262
pw = round(pl.width * ph / pl.height)
pl = pl.resize((pw, ph), Image.LANCZOS)
px, py = 1920 - pw - 10, 810
M.paste(pl, (px, py))
k_ = pw / PLAN_W
bx, by = px + 10, py + ph - 14
d.rectangle((bx - 4, by - 18, bx + 50 * k_ + 4, by + 8), fill=(10, 12, 18))
d.line((bx, by, bx + 50 * k_, by), fill=(226, 236, 232), width=3)
for xx in (bx, bx + 50 * k_):
    d.line((xx, by - 5, xx, by + 5), fill=(226, 236, 232), width=2)
d.text((bx + 8, by - 18), '50 st.', font=font(12), fill=(226, 236, 232))
d.rectangle((px + 4, py + 4, px + 112, py + 22), fill=(10, 12, 18))
d.text((px + 8, py + 6), 'plan, brama ↓', font=font(13), fill=(226, 236, 232))
M.save(os.path.join(HERE, '%s_montaz.png' % VER))
print('MONTAGE ok', M.size)
