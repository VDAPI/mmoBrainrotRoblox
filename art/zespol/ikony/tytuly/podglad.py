# Arkusz podgladu. python podglad.py katalog wynik.png [od:do] [rozmiar] [kolumny]
import sys, json, os
from PIL import Image, ImageDraw, ImageFont
D = os.path.dirname(os.path.abspath(__file__)); sp = json.load(open(D + "/mapa.json", encoding="utf8")); d, out = sys.argv[1:3]
if len(sys.argv) > 3 and sys.argv[3] != ":": a, b = sys.argv[3].split(":"); sp = sp[int(a or 0):int(b) if b else None]
s = int(sys.argv[4]) if len(sys.argv) > 4 else 128; c = int(sys.argv[5]) if len(sys.argv) > 5 else 12
sp = [x for x in sp if os.path.exists(f"{d}/title_{x['id']}.png")]; cw, ch = s + 46, s + 34
S = Image.new("RGBA", (c * cw, (len(sp) + c - 1) // c * ch), (38, 34, 32, 255)); q = ImageDraw.Draw(S)
try: f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 11)
except OSError: f = ImageFont.load_default(11)
for i, x in enumerate(sp):
    im = Image.open(f"{d}/title_{x['id']}.png"); X, Y = i % c * cw, i // c * ch
    S.alpha_composite(im.resize((s, s), 1), (X, Y)); S.alpha_composite(im.resize((40, 40), 1), (X + s + 2, Y + s // 2 - 20))
    q.text((X + 4, Y + s + 1), x["name"], fill=(235, 220, 190), font=f); q.text((X + 4, Y + s + 14), x["id"], fill=(140, 130, 120), font=f)
S.convert("RGB").save(out)
