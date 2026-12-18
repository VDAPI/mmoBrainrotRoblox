"""Montage 1920x1080 of the three renders, the plan from above and the cult's four invented marks (system python3 + PIL).
    python3 montage.py [v02] [tris]"""
import math
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v02'
TRIS = sys.argv[2] if len(sys.argv) > 2 else '?'


def font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


# the marks, as in build.py (unit cell x -0.5..0.5, z 0..1)
def _arc(cx, cz, r, a0, a1, n):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cz + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def _spiral(cx, cz, r0, r1, turns, n, a0=0.0, sgn=1):
    return [(cx + (r0 + (r1 - r0) * i / n) * math.cos(a0 + sgn * 2 * math.pi * turns * i / n),
             cz + (r0 + (r1 - r0) * i / n) * math.sin(a0 + sgn * 2 * math.pi * turns * i / n)) for i in range(n + 1)]


def eye():
    top = [(-0.5 + i / 8, 0.5 + 0.27 * math.sin(math.pi * i / 8)) for i in range(9)]
    bot = [(-0.5 + i / 8, 0.5 - 0.27 * math.sin(math.pi * i / 8)) for i in range(9)]
    return [top, bot, _spiral(0, 0.5, 0.02, 0.17, 1.6, 12, math.pi / 2),
            [(-0.2, 0.86), (-0.3, 1.0)], [(0, 0.87), (0, 1.02)], [(0.2, 0.86), (0.3, 1.0)]]


def coil():
    sp = _spiral(-0.2, 0.62, 0.03, 0.26, 1.8, 16, 0.0, -1)
    ex, ez = sp[-1]
    tail = [(ex + (0.62 - ex) * i / 6, ez - (ez - 0.22) * min(1, i / 2) + 0.09 * math.sin(i * 1.6)) for i in range(1, 7)]
    return [sp, [sp[-1]] + tail]


def arches():
    return [_arc(0, 0.25, r, 0.1, math.pi - 0.1, 7) for r in (0.46, 0.31, 0.16)] + [[(0, 0.06), (0, 0.1)]]


def stream():
    return [[(0.16 * math.sin(i * math.pi / 6), 1.0 - i / 18) for i in range(19)],
            [(-0.4, 0.75), (-0.4, 0.8)], [(-0.4, 0.35), (-0.4, 0.4)], [(0.4, 0.55), (0.4, 0.6)]]


ims = [Image.open(os.path.join(HERE, '%s_%d.png' % (VER, k))).convert('RGB') for k in (1, 2, 3)]
M = Image.new('RGB', (1920, 1080), (14, 16, 24))
M.paste(ims[0], (0, 0))                                                  # 1280x800
M.paste(ims[1].resize((636, 398), Image.LANCZOS), (1284, 0))
M.paste(ims[2].resize((636, 398), Image.LANCZOS), (1284, 402))
d = ImageDraw.Draw(M)


def label(x, y, t, sz):
    f = font(sz)
    w = d.textlength(t, font=f)
    d.rectangle((x - 5, y - 4, x + w + 6, y + sz + 5), fill=(10, 12, 18))
    d.text((x, y), t, font=f, fill=(238, 222, 196))


label(12, 10, 'swiat.osada-kultystow %s  ·  Osada Kultystów przy Kurhanie, Mroczny Bór' % VER, 20)
label(12, 770, '1  podejście przez bramę w palisadzie', 15)
label(1294, 372, '2  3/4 z góry (kamera gry): cała osada', 15)
label(1294, 774, '3  zachodnia uliczka, z oczu gracza (postać 5 st.)', 15)
# the band: facts, the four marks, colours, the plan
f1, f2 = font(18), font(15)
d.text((20, 814), 'v02: z 4 chat zrobiła się osada: 13 chat-kapturów w dwóch uliczkach i przy bramie, długi dom zgromadzeń,', font=f2, fill=(220, 210, 190))
d.text((20, 836), 'chata przywódcy z podwójnymi rogami, suszarnie z ziołami i skórami, ogródek dziwnych roślin, ogniska, palisada', font=f2, fill=(220, 210, 190))
d.text((20, 858), 'z bramą i dwoma bocznymi wyjściami, kamienie za kurhanem; kurhan, krąg z ołtarzem i zielono-fioletowy ogień z v01.', font=f2, fill=(220, 210, 190))
d.text((20, 890), '%s trójkątów  ·  ok. 132 × 108 st. w palisadzie, 140 × 120 z ziemią (v01: 70 × 60)  ·  1 GLB' % TRIS,
       font=f1, fill=(200, 215, 230))
d.text((20, 922), 'Znaki kultu są wymyślone (bez liter, bez prawdziwych symboli religijnych, żadne kreski się nie krzyżują):',
       font=f2, fill=(180, 190, 200))
marks = [('Oko w Spirali', eye()), ('Zwój', coil()), ('Łuki', arches()), ('Strumień', stream())]
for k, (name, lines) in enumerate(marks):
    cx, top, s = 90 + k * 300, 955, 90
    for line in lines:
        pts = [(cx + x * s, top + (1 - z) * s) for x, z in line]
        if len(pts) == 2 and math.dist(pts[0], pts[1]) < 8:
            x, y = pts[0]
            d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(157, 255, 138))
        else:
            d.line(pts, fill=(157, 255, 138), width=6, joint='curve')
    d.text((cx + 62, top + 34), name, font=f1, fill=(238, 222, 196))
# key colours
sw = [('drewno', '#3A2A20'), ('deski', '#4C392B'), ('strzecha', '#5A5C46'), ('kamień', '#6E7072'), ('sztandar', '#33243F'),
      ('kość', '#E2D8BE'), ('runa', '#9DFF8A'), ('ogień', '#5CFF3A'), ('ogień 2', '#A050FF'), ('roślina', '#C8FF7A')]
d.text((1290, 812), 'Kolory', font=f1, fill=(238, 222, 196))
for k, (n, hx) in enumerate(sw):
    x, y = 1288 + (k % 5) * 62, 842 + (k // 5) * 112
    d.rectangle((x, y, x + 44, y + 44), fill=tuple(int(hx[i:i + 2], 16) for i in (1, 3, 5)), outline=(90, 90, 100))
    d.text((x - 6, y + 50 + 12 * (k % 2)), n, font=font(11), fill=(200, 200, 205))
# the plan from above (ortho 150 studs across)
pl = Image.open(os.path.join(HERE, '%s_4.png' % VER)).convert('RGB')
ph = 262
pw = round(pl.width * ph / pl.height)
pl = pl.resize((pw, ph), Image.LANCZOS)
px, py = 1920 - pw - 10, 810
M.paste(pl, (px, py))
k_ = pw / 150.0                       # px per stud
bx, by = px + 10, py + ph - 14
d.rectangle((bx - 4, by - 18, bx + 50 * k_ + 4, by + 8), fill=(10, 12, 18))
d.line((bx, by, bx + 50 * k_, by), fill=(238, 222, 196), width=3)
for xx in (bx, bx + 50 * k_):
    d.line((xx, by - 5, xx, by + 5), fill=(238, 222, 196), width=2)
d.text((bx + 8, by - 18), '50 st.', font=font(12), fill=(238, 222, 196))
d.rectangle((px + 4, py + 4, px + 112, py + 22), fill=(10, 12, 18))
d.text((px + 8, py + 6), 'plan, brama ↓', font=font(13), fill=(238, 222, 196))
M.save(os.path.join(HERE, '%s_montaz.png' % VER))
print('MONTAGE ok')
