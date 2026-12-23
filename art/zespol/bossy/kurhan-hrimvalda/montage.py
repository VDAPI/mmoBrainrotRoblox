# Karta z renderów v5: python3 montage.py [plik]. Rzut z góry ma 2 piksele na stud.
import os
import re
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = 'v5'
BG, FG, ICE, OR, YE = (12, 18, 28), (226, 238, 246), (140, 214, 255), (255, 168, 90), (255, 236, 130)
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans'
font = lambda n, b=False: ImageFont.truetype(F + ('-Bold.ttf' if b else '.ttf'), n)
im = {i: Image.open(os.path.join(HERE, f'{V}_{i}.jpg')).convert('RGB') for i in range(1, 8)}
im['old'] = Image.open(os.path.join(HERE, f'{V}_v3_7.jpg')).convert('RGB')


def tag(d, x, y, t, f, fill=FG):
    w = d.textlength(t, font=f)
    d.rectangle((x - 7, y - 4, x + w + 7, y + f.size + 6), fill=BG)
    d.text((x, y), t, font=f, fill=fill)


# the plan: Blender (x, y) -> pixel of the whole square
g = im[2].copy()
d = ImageDraw.Draw(g)
P = lambda x, y: (620 + 2 * x, 620 - 2 * (y - 30))
src = open(os.path.join(HERE, 'build.py')).read()
for x, y, _ in eval(re.search(r'fight = (\[.*?\])\n', src, re.S).group(1)):
    a, b = P(x, y)
    d.ellipse((a - 11, b - 11, a + 11, b + 11), outline=YE, width=3)
f = font(27, True)


def span(r, y, c, t):
    a, b = P(-r, y), P(r, y)
    d.line((a[0], a[1], b[0], b[1]), fill=c, width=4)
    for x, s in ((a[0], 1), (b[0], -1)):
        d.polygon([(x, a[1]), (x + 16 * s, a[1] - 9), (x + 16 * s, a[1] + 9)], fill=c)
    tag(d, P(0, 0)[0] - d.textlength(t, font=f) / 2, a[1] - 15, t, f, c)


span(135, -14, ICE, 'plac 270')
span(76, -52, OR, 'stary 156')
W, H = 1600, 8
HERO, PAIR, MID, LOW = 980, 470, 480, 330
top, crop = 214, 1240 * MID / 796                    # the strip of the plan that the card shows
g = g.crop((0, top, 1240, round(top + crop)))
x0 = 60
d = ImageDraw.Draw(g)
d.rectangle((x0 - 14, g.height - 78, x0 + 230, g.height - 14), fill=BG)
for i in range(4):
    d.rectangle((x0 + 50 * i, g.height - 34, x0 + 50 * i + 50, g.height - 22), fill=FG if i % 2 == 0 else (90, 110, 130))
d.text((x0, g.height - 72), '100 studów', font=font(25), fill=FG)


def fit(i, w, h):
    r = i if not isinstance(i, (int, str)) else im[i]
    k = max(w / r.width, h / r.height)
    r = r.resize((round(r.width * k), round(r.height * k)), Image.LANCZOS)
    a, b = (r.width - w) // 2, (r.height - h) // 2
    return r.crop((a, b, a + w, b + h))


y0 = 52
y1 = y0 + HERO + H
y2 = y1 + PAIR + H
y3 = y2 + MID + H
M = Image.new('RGB', (W, y3 + LOW), BG)
M.paste(fit(1, W, HERO), (0, y0))
M.paste(fit('old', 796, PAIR), (0, y1))
M.paste(fit(7, 796, PAIR), (804, y1))
M.paste(fit(6, 796, MID), (0, y2))
M.paste(fit(g, 796, MID), (804, y2))
for k, i in enumerate((3, 4, 5)):
    M.paste(fit(i, 528, LOW), (k * 536, y3))
d = ImageDraw.Draw(M)
d.text((16, 10), 'Kurhan Hrimvalda', font=font(26, True), fill=FG)
d.text((300, 14), 'plac 270 studów (było 156), najwyższy tron 392 (było 216), Hrimvald 68', font=font(21), fill=(180, 200, 214))
tag(d, 14, y1 + 10, 'poprzednio', font(28, True), OR)
tag(d, 818, y1 + 10, 'teraz', font(28, True), ICE)
t = 'ta sama kamera, ten sam boss i gracze'
tag(d, 14, y1 + PAIR - 32, t, font(18))
f = font(19)
tag(d, 12, y2 + 10, 'gracz biegnie przy bossie', f)
tag(d, 816, y2 + 10, 'z góry, 20 graczy w kółkach', f)
for k, t in enumerate(('z drogi', 'boczne wejście', 'Hrimvald wychodzi z bramy')):
    tag(d, k * 536 + 12, y3 + 10, t, f)
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, f'{V}_karta.jpg')
M.save(out, quality=89)
print(M.size)
