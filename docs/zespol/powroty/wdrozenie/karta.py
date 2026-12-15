# Schematic of the entry cards (powroty/logowanie 2026-12-15): the day's reward card and the welcome card, as
# Hud/EntryCard lays them out in UI/Notify's card slot (318 x 152, iron, brass edge). Not a screenshot.
from PIL import Image, ImageDraw, ImageFont
S = 2
W, H = 318, 152
F = "/usr/share/fonts/truetype/dejavu/"
def font(name, size): return ImageFont.truetype(F + name, size * S)
title, body, small = font("DejaVuSans-Bold.ttf", 17), font("DejaVuSans.ttf", 14), font("DejaVuSans-Bold.ttf", 13)
IRON, BRASS, TEXT, MUTED, GREEN, STONE = (34, 36, 42), (232, 196, 106), (230, 226, 214), (160, 156, 148), (76, 140, 66), (88, 84, 78)
img = Image.new("RGB", ((W * 2 + 60) * S, (H + 70) * S), (16, 20, 34))
d = ImageDraw.Draw(img)
def r(x, y, w, h, fill, outline=None, rad=6, width=2):
	d.rounded_rectangle([x * S, y * S, (x + w) * S, (y + h) * S], rad * S, fill=fill, outline=outline, width=width * S)
def t(x, y, s, f, c, anchor="la"): d.text((x * S, y * S), s, font=f, fill=c, anchor=anchor)
def slot(x, y, label, n):
	r(x, y, 36, 36, (52, 50, 46), (120, 110, 90), 4, 1)
	t(x + 18, y + 18, label, small, TEXT, "mm")
	t(x + 33, y + 33, n, small, TEXT, "rb")
def card(ox, oy, head, line, slots, buttons):
	r(ox, oy, W, H, IRON, BRASS, 8)
	t(ox + 14, oy + 10, head, title, BRASS)
	t(ox + W - 22, oy + 8, "×", title, MUTED, "ma")
	t(ox + 14, oy + 38, line, body, TEXT)
	x = ox + 14
	for kind, label, n in slots:
		if kind == "gold":
			d.ellipse([x * S, (oy + 70) * S, (x + 20) * S, (oy + 90) * S], fill=(222, 178, 60))
			t(x + 26, oy + 80, label, small, TEXT, "lm"); x += 70
		else:
			slot(x, oy + 62, label, n); x += 46
	bx = ox + W - 8
	for text, primary in reversed(buttons):
		w = 120 if primary else 112
		bx -= w
		r(bx, oy + H - 52, w, 44, GREEN if primary else STONE, None, 6)
		t(bx + w / 2, oy + H - 30, text, small, TEXT, "mm")
		bx -= 8
card(20, 40, "Kalendarz: dzień 9 z 28", "Seria dni: 4 · złoto +10%", [("item", "HP", "2"), ("item", "MP", "2")], [("Kalendarz", False), ("Odbierz", True)])
card(W + 40, 40, "Witaj po 12 dniach!", "Podwójne EXP przez 60 min gry", [("item", "HP", "3"), ("item", "MP", "3"), ("item", "◆", "1")], [("Prowadź", False), ("Odbierz", True)])
t(20, 12, "Karta nagrody dnia (1 klik: Odbierz)", small, MUTED)
t(W + 40, 12, "Karta „Witaj” (przerwa 3+ dni)", small, MUTED)
t(20, H + 52, "Schemat (nie zrzut): prawy dolny róg HUD, jedna karta naraz; po 20 s zwija się do ☆ z „!”. Telefon: linia w strefie M.", font("DejaVuSans.ttf", 11), MUTED)
img.save(__file__.replace("karta.py", "karta.png"))
