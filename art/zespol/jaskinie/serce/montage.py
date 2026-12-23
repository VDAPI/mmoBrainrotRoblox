"""python3 montage.py renders_dir "footer" : the card v02_karta.jpg and v02_1..6.jpg (o_* = today, w_* 1280x720, x_* 640x360)."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
d, here = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
f = lambda s, b='': ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{b}.ttf', s)
SMALL = (('x__dragon', 'Smok w głębi kryształu'), ('w__near', 'Młody smok z podniesionym skrzydłem, fiolet'), ('x__wyrm', 'Wij: zwoje zmiennej grubości'), ('x__empty', 'Czwarty kryształ: pusty, pęknięty'),
         ('w__side', 'Paszcza nad drogą, z boku'), ('x__organ', 'Lodowe Organy'), ('x__nest', 'Wylęgarnia: gniazdo i jaja w ścianie (nowe)'), ('x__skin', 'Nory: zapadnięta wylinka'),
         ('x__hoard', 'Skarbiec: złoto w bryle lodu'), ('x__prow', 'Skarbiec: dziób statku (nowe)'), ('x__crev', 'Szczelina: jasna szpara nieba'), ('x__ante', 'Przedsionek: po trzy palce na łapę'),
         ('x__beam', 'Z boku: belka zakotwiczona z obu stron'), ('x__druse', 'Z boku: sople na wspólnej nasadzie'))
S = 427; s2 = S * 9 // 16; H = 50 + 360 + 510 + 360 * 2 + s2 * 4 - s2 + 40; rows = SMALL
W2 = 640; im = Image.new('RGB', (1280, 50 + 330 + 500 + 330 * 2 + (s2 + 4) * 4 - 4 + 36), '#0A1220'); dr = ImageDraw.Draw(im)
dr.text((16, 11), 'Serce Lodowca: wnętrze jaskini, v02', '#E4F2FF', f(23, '-Bold'))


def put(n, x, y, w, h, t, z=16):
    q = Image.open(f'{d}/{n}.jpg').resize((w, w * 9 // 16), Image.LANCZOS); o = (q.height - h) // 2; im.paste(q.crop((0, o, w, o + h)), (x, y))
    dr.rectangle((x, y, x + dr.textlength(t, f(z)) + 14, y + z + 9), '#0A1220'); dr.text((x + 7, y + 3), t, '#E4F2FF', f(z))


put('o__rib', 0, 50, 640, 330, 'DZIŚ: Smocze Żebra'); put('w__rib', 640, 50, 640, 330, 'NOWE: ta sama kamera')
put('w__hall', 0, 380, 1280, 500, 'Kryształowa Hala z progu: całe serce, śpiący w kryształach, smocza czaszka w głębi'); y = 880
for i, (n, t) in enumerate(SMALL[:2] + SMALL[4:6]):
    put(n, i % 2 * 640, y + i // 2 * 330, 640, 330, t)
y += 660
for i, (n, t) in enumerate(SMALL[2:4] + SMALL[6:]):
    put(n, i % 3 * 427, y + i // 3 * (s2 + 4), 426, s2, t, 13)
dr.text((16, im.height - 28), sys.argv[2], '#A9BFD6', f(16)); im.save(os.path.join(here, 'v02_karta.jpg'), quality=88); print(im.size)
