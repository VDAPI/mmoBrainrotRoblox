"""Karta odbioru 1280 x 1440: python3 montage.py v1"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1] if len(sys.argv) > 1 else 'v1'
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'
M = Image.new('RGB', (1280, 1440))
d = ImageDraw.Draw(M)
for k, x, y, w, t in (('1', 0, 0, 1280, 'Palenisko Azgora · wejście, kamera gry (0, 14, 62), FOV 70'),
                      ('2', 0, 720, 640, 'kamera walki, 30 studów za graczem'), ('3', 640, 720, 640, 'półlot z góry (bez kopuły)'),
                      ('4', 0, 1080, 640, 'Paszcza Pieca'), ('5', 640, 1080, 640, 'zakuty kowal, łańcuch i słup Kajdan')):
    im = Image.open(os.path.join(HERE, f'{V}_{k}.png')).convert('RGB')
    M.paste(im.resize((w, w * 9 // 16), Image.LANCZOS), (x, y))
    f = ImageFont.truetype(F % ('-Bold' if w > 640 else ''), 20 if w > 640 else 14)
    d.rectangle((x, y, x + d.textlength(t, font=f) + 20, y + (34 if w > 640 else 26)), fill=(14, 15, 22))
    d.text((x + 10, y + 5), t, font=f, fill=(238, 224, 204))
for l in ((640, 720, 640, 1440), (0, 720, 1280, 720), (0, 1080, 1280, 1080)):
    d.line(l, fill=(14, 15, 22), width=3)
M.save(os.path.join(HERE, f'{V}_karta.jpg'), quality=90)
