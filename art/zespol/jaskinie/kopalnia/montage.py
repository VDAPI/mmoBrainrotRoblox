"""python3 montage.py renders_dir footer : the card v01_karta.jpg (o_* = today, x_* = new, same camera; w_* 1280x720)."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
d, here = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
f = lambda s, b='': ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{b}.ttf', s)
im = Image.new('RGB', (1280, 50 + 360 + 510 + 360 * 4 + 40), '#121214'); dr = ImageDraw.Draw(im)
dr.text((16, 11), 'Opuszczona Kopalnia: wnętrze jaskini, v01', '#F2E6CC', f(23, '-Bold'))


def put(n, x, y, w, t, crop=None):
    im.paste(Image.open(f'{d}/{n}.jpg').resize((w, w * 9 // 16), Image.LANCZOS).crop(crop or (0, 0, w, w * 9 // 16)), (x, y))
    dr.rectangle((x, y, x + dr.textlength(t, f(16)) + 18, y + 27), '#121214'); dr.text((x + 9, y + 4), t, '#F2E6CC', f(16))


for i, (n, t) in enumerate((('o_hall', 'DZIŚ: Hala Windy'), ('x_hall', 'NOWE: ta sama kamera'), ('w_hall', 'Hala Windy: wieża wyciągowa w świetle szybu, estakada, maszyna wyciągowa'), ('w_pump', 'Obóz w Komorze Pomp: pompa z miechami'),
                            ('w_chief', 'Komnata Herszta: biuro sztygara, kruszarka'), ('o_chief', 'DZIŚ: Komnata Herszta'), ('w_office', 'Siedziba herszta: mapy, biurko, sejf'), ('w_truss', 'Hala Windy: estakada nad przejściem'),
                            ('w_kennel', 'Psiarnia: wyrwana gródź i magma'), ('w_pens', 'Psiarnia: kojce'), ('w_entry', 'Wejście: przesypownia nad drogą do hali'))):
    if i < 2: put(n, i * 640, 50, 640, t)
    elif i == 2: put(n, 0, 410, 1280, t, (0, 80, 1280, 590))
    else: put(n, (i - 3) % 2 * 640, 920 + (i - 3) // 2 * 360, 640, t)
dr.text((16, 2369), sys.argv[2], '#C9C2B8', f(17))
im.save(os.path.join(here, 'v01_karta.jpg'), quality=88); print(im.size)
