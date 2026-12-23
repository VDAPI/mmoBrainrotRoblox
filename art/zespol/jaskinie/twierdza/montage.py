"""python3 montage.py renders_dir "footer": the card v01_karta.jpg (o_* = today, f_* = new) and v01_1..10.jpg."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
d, here = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
f = lambda s, b='': ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{b}.ttf', s)
im = Image.new('RGB', (1280, 2400), '#10141C'); dr = ImageDraw.Draw(im); dr.text((16, 12), 'Zamarznięta Twierdza: wnętrze jaskini, v01', '#EAF0FA', f(22, '-Bold'))


def put(n, x, y, w, t, h=None):
    p = Image.open(f'{d}/{n}.jpg'); p = p.resize((w, w * 9 // 16), Image.LANCZOS); h = h or p.height; c = (p.height - h) // 2; im.paste(p.crop((0, c, w, c + h)), (x, y))
    dr.rectangle((x, y, x + dr.textlength(t, f(16)) + 16, y + 26), '#10141C'); dr.text((x + 8, y + 3), t, '#EAF0FA', f(16))


y = 50
for row in ((('o_court', 'DZIŚ: Dziedziniec'), ('f_court', 'NOWE: ta sama kamera')), (('f_cup', 'Lodowy Kwiat z bliska: korzenie lodu na sklepieniu, krużganki'),), (('f_breach', 'Wyłom z progu: zamarznięta fala wyrywa mur'), ('f_wave', 'Pod grzebieniem fali')),
            (('f_fallen', 'Komandoria: Ściana Poległych'), ('f_chair', 'Krzesło komendanta, sztandar, mapa Szczytów')), (('f_chapel', 'Sala przysięgi: pęknięta tarcza zakonu, okna lodu'), ('f_barr', 'Koszary: północna ściana wyłamana')), (('f_exit', 'Brama: krata przymarzła w górze'), ('f_camp', 'Wyłom: ognisko i siedzisko olbrzymów'))):
    for i, (n, t) in enumerate(row): put(n, i * 640, y, 1280 if len(row) == 1 else 640, t, 510 if len(row) == 1 else None)
    y += 510 if len(row) == 1 else 360
dr.text((16, 2368), sys.argv[2], '#B9C4D6', f(16)); im.save(os.path.join(here, 'v01_karta.jpg'), quality=90)
for k, n in enumerate('court cup breach wave fallen chair chapel barr exit camp'.split(), 1): Image.open(f'{d}/f_{n}.jpg').save(os.path.join(here, f'v01_{k}.jpg'), quality=88)
