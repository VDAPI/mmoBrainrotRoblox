"""python3 montage.py renders_dir "footer": the card v02_karta.jpg (o_* = today, a close camera, f_* = new) and v02_1..10.jpg."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
d, here = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
f = lambda s, b='': ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{b}.ttf', s)
im = Image.new('RGB', (1280, 2400), '#10141C'); dr = ImageDraw.Draw(im); dr.text((16, 12), 'Zamarznięta Twierdza: wnętrze jaskini, v02', '#EAF0FA', f(22, '-Bold'))


def put(n, x, y, w, t, h=None):
    p = Image.open(f'{d}/{n}.jpg'); p = p.resize((w, w * 9 // 16), Image.LANCZOS); h = h or p.height; c = 40 if h < p.height else 0; im.paste(p.crop((0, c, w, c + h)), (x, y))
    dr.rectangle((x, y, x + dr.textlength(t, f(16)) + 16, y + 26), '#10141C'); dr.text((x + 8, y + 3), t, '#EAF0FA', f(16))


y = 50
for row in ((('o_court', 'DZIŚ: Dziedziniec'), ('f_court', 'NOWE: z progu, cały Kwiat w kadrze')), (('f_wave', 'Wyłom: zamarznięta fala wali się na salę i wyrywa mur'),), (('f_cup', 'Lodowy Kwiat: jasny kielich, kryształy, korzenie na sklepieniu'), ('f_camp', 'Obóz olbrzymów: powalony posąg komendanta')),
            (('f_fallen', 'Ściana Poległych: walka zamknięta w lodzie'), ('f_chair', 'Krzesło komendanta, sztandar, mapa Szczytów')), (('f_chapel', 'Sala przysięgi: każdy rycerz w innej pozie'), ('f_barr', 'Koszary: bruk do wyłomu, wywrócone prycze')),
            (('f_exit', 'Brama: opuszczona niżej krata, dzień za lodem'), ('f_torch', 'Koszary: pochodnia olbrzyma przy wyłomie'))):
    for i, (n, t) in enumerate(row): put(n, 640 * i, y, 1280 if len(row) == 1 else 640, t, 510 if len(row) == 1 else None)
    y += 510 if len(row) == 1 else 360
dr.text((16, 2368), sys.argv[2], '#B9C4D6', f(16)); im.save(os.path.join(here, 'v02_karta.jpg'), quality=90)
for k, n in enumerate('court cup breach wave camp fallen chair chapel barr torch exit side_flower side_wave side_truss'.split(), 1): Image.open(f'{d}/f_{n}.jpg').save(os.path.join(here, f'v02_{k}.jpg'), quality=88)
