"""python3 montage.py renders_dir "footer": the card v02_karta.jpg (o_* today, w_* 1280x720, x_* small)."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
d, here = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
f = lambda s, b='': ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{b}.ttf', s)
im = Image.new('RGB', (1280, 50 + 360 + 510 + 360 * 4 + 40), '#121318'); dr = ImageDraw.Draw(im)
dr.text((16, 11), 'Kuźnia Głębin: wnętrze jaskini, v02', '#F2E6CC', f(23, '-Bold'))


def put(n, x, y, w, t, crop=None):
    im.paste(Image.open(f'{d}/{n}.jpg').resize((w, w * 9 // 16), Image.LANCZOS).crop(crop or (0, 0, w, w * 9 // 16)), (x, y))
    dr.rectangle((x, y, x + dr.textlength(t, f(16)) + 18, y + 27), '#121318'); dr.text((x + 9, y + 4), t, '#F2E6CC', f(16))


for i, (n, t) in enumerate((('o_today', 'DZIŚ: Wielka Kuźnia z progu'), ('n_x_today', 'NOWE: ta sama kamera'), ('n_w_forge', 'Wielka Kuźnia: olbrzymy dźwigają sklepienie, nad salą tygiel'), ('n_w_gul', 'Gardziel z progu: kolos po pas w lawie trzyma most'),
                            ('n_w_sme', 'Wytapialnia z progu: tygiel, rynna, formy, piece'), ('n_w_fou', 'Odlewnia: niedokończony golem, jego forma i ręka'), ('n_x_gol', 'Golem z bliska: żar między żebrami, rusztowanie'),
                            ('n_w_arm', 'Zbrojownia: zbroje olbrzymów, jedna nisza pusta'), ('n_w_heart', 'Serce Kuźni: metal pod pękniętą skorupą'), ('n_x_anvil', 'Serce Kuźni: kowadło i młot pierwszego kowala'), ('n_x_ant', 'Przedsionek: spętani kowale przy bramie bossa'))):
    if i < 2: put(n, i * 640, 50, 640, t)
    elif i == 2: put(n, 0, 410, 1280, t, (0, 40, 1280, 550))
    else: put(n, (i - 3) % 2 * 640, 920 + (i - 3) // 2 * 360, 640, t)
dr.text((16, 2369), sys.argv[2], '#C4C4CC', f(17))
im.save(os.path.join(here, 'v02_karta.jpg'), quality=88); print(im.size)
