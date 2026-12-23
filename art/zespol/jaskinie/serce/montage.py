"""python3 montage.py renders_dir "footer" : the card v01_karta.jpg (o_* = today, w_* 1280x720, x_* 640x360)."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
d, here = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
f = lambda s, b='': ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{b}.ttf', s)
H = 50 + 360 + 510 + 360 * 4 + 40; im = Image.new('RGB', (1280, H), '#0A1220'); dr = ImageDraw.Draw(im)
dr.text((16, 11), 'Serce Lodowca: wnętrze jaskini, v01', '#E4F2FF', f(23, '-Bold'))


def put(n, x, y, w, t, crop=None):
    im.paste(Image.open(f'{d}/{n}.jpg').resize((w, w * 9 // 16), Image.LANCZOS).crop(crop or (0, 0, w, w * 9 // 16)), (x, y))
    dr.rectangle((x, y, x + dr.textlength(t, f(16)) + 18, y + 27), '#0A1220'); dr.text((x + 9, y + 4), t, '#E4F2FF', f(16))


for i, (n, t) in enumerate((('o_rib', 'DZIŚ: Smocze Żebra'), ('w_rib', 'NOWE: ta sama kamera'), ('w_hall', 'Kryształowa Hala z progu: serce lodowca i śpiący w kryształach'), ('w_near', 'Kryształowa Hala: strażnik w fiolecie'),
                            ('w_head', 'Smocze Żebra: paszcza nad drogą do bossa'), ('w_organ', 'Lodowe Organy z progu'), ('x_nest', 'Wylęgarnia: jaja świecą spod łusek'), ('x_skin', 'Nory: zrzucona skóra wija'), ('x_hoard', 'Skarbiec: złoto w lodzie, jedyne ciepło'),
                            ('x_crev', 'Szczelina: wąwóz pod pasem nieba'), ('x_ante', 'Przedsionek: szpony wokół wolnej bramy'))):
    if i < 2: put(n, i * 640, 50, 640, t)
    elif i == 2: put(n, 0, 410, 1280, t, (0, 60, 1280, 570))
    else: put(n, (i - 3) % 2 * 640, 920 + (i - 3) // 2 * 360, 640, t)
dr.text((16, H - 31), sys.argv[2], '#A9BFD6', f(17)); im.save(os.path.join(here, 'v01_karta.jpg'), quality=88); print(im.size)
