"""python3 montage.py renders_dir "footer": the card v01_karta.jpg (o_* = today, f_* = new, the same cameras)."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
d, here = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
f = lambda s, b='': ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{b}.ttf', s)
im = Image.new('RGB', (1280, 56 + 360 * 2 + 720 + 360 * 2 + 40), '#141011'); dr = ImageDraw.Draw(im)
dr.text((16, 13), 'Leże Wywerny: wnętrze jaskini, v01', '#F2E6CC', f(24, '-Bold'))


def put(n, x, y, w, t):
    im.paste(Image.open(f'{d}/{n}.jpg').resize((w, w * 9 // 16), Image.LANCZOS), (x, y)); q = dr.textlength(t, f(17))
    dr.rectangle((x, y, x + q + 18, y + 28), '#141011'); dr.text((x + 9, y + 4), t, '#F2E6CC', f(17))


for i, (n, t) in enumerate((('q', 'Gniazdo Wywerny'), ('ro', 'Grzędy'))):
    put('o_' + n, 0, 56 + i * 360, 640, f'dziś: {t}'); put('f_' + n, 640, 56 + i * 360, 640, f'nowe: {t}')
put('f_q2', 0, 776, 1280, 'Gniazdo Wywerny: szkielet pradawnego smoka owinięty wokół świecących jaj')
for i, (n, t) in enumerate((('sa', 'Piaskowe Gniazda: żebra w wydmie, sypiący się piasek'), ('la', 'Spiżarnia: spalony wóz zrzucony na bazalt'), ('ch', 'Kominy: iglice z siarką i lawa'), ('in', 'Wejście: rozbita balista łowców'))):
    put('f_' + n, i % 2 * 640, 1496 + i // 2 * 360, 640, t)
dr.text((16, 2226), sys.argv[2], '#C9C2B0', f(16))
im.save(os.path.join(here, 'v01_karta.jpg'), quality=90); print(im.size)
