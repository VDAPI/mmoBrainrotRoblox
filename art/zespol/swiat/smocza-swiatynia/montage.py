# Montaż 1280x1080 z czterech renderów: python3 montage.py v02 (montaż v01 powstał z poprzedniej wersji skryptu)
import sys, os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v02'
TRIS = open(os.path.join(HERE, 'stats.txt')).read().split('tris=')[1].split()[0]
im = [Image.open(os.path.join(HERE, f'{V}_{i}.png')).convert('RGB') for i in (1, 2, 3, 4)]
M = Image.new('RGB', (1280, 1080), (16, 20, 34))
M.paste(im[0].crop((0, 60, 1280, 750)), (0, 40))
for k, i in enumerate(((2, 100), (1, 100), (3, 60))):          # Elita, sala, z góry: wycinki 424 x 344
    a = im[i[0]].resize((562, 351), Image.LANCZOS)
    M.paste(a.crop((i[1] - 30, 3, i[1] + 394, 347)), (k * 428, 734))
d = ImageDraw.Draw(M)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
d.text((14, 9), f'Ruiny Smoczej Świątyni  {V}', font=fb, fill=(230, 236, 250))
d.text((360, 12), f'Lodowe Szczyty (80–90) · siedziba smoczych pomiotów · w grze 156 × 216 × 116 studów · {int(TRIS):,} tri'.replace(',', ' '),
       font=fs, fill=(170, 182, 210))
for x, y, t in ((10, 50, '1  z głównej drogi (czerwony gracz: 5 studów)'), (8, 742, '2  miejsce Elity'), (436, 742, '3  sala z jajem'), (864, 742, '4  z góry')):
    w = d.textlength(t, font=fs)
    d.rectangle((x - 4, y - 3, x + w + 6, y + 19), fill=(16, 20, 34))
    d.text((x, y), t, font=fs, fill=(230, 236, 250))
M.save(os.path.join(HERE, f'{V}_montaz.png'))
print('ok')
