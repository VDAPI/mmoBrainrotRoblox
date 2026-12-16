"""Vaelthorn open-world sketch v2: whole world + region close-ups with roads, side roads and trails.

Usage: python tools/swiat/mapa_v2.py OUT_DIR
Writes swiat_v2.png (whole world) and laki/bor/pustkowia/szczyty.png (close-ups). Pure PIL, studs in data.
x = east, z = south (as in the game), world studs.
"""
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans{}.ttf"
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"


def font(size, bold=False):
    return ImageFont.truetype(FONT.format("-Bold" if bold else ""), size)


# ---------------------------------------------------------------- world data
REGIONS = {  # id: centre, radii, colour, seed, name, levels
    "laki": ((0, 650), (2900, 1800), (120, 162, 84), 14, "Szepczące Łąki", "lvl 1–20"),
    "bor": ((-2700, -3250), (2250, 1750), (50, 92, 60), 12, "Mroczny Bór", "lvl 20–45"),
    "pustkowia": ((2750, -3250), (2250, 1750), (152, 98, 62), 13, "Spalone Pustkowia", "lvl 45–70"),
    "szczyty": ((0, -6950), (5300, 1750), (214, 226, 236), 11, "Lodowe Szczyty", "lvl 70–100"),
    "wybrzeze": ((0, 2950), (2700, 520), (204, 196, 140), 15, "Wybrzeże Mgieł", "port, bez limitu lvl"),
}
SEA_Z = 2450  # open sea south of the coast (visible from the port)
SHIPS = [(-350, 3650, 0.0), (400, 3700, 0.3), (1100, 3900, -0.2), (-1400, 4100, 0.1)]
PIERS = [[(-150, 3400), (-150, 3640)], [(150, 3420), (150, 3700)], [(450, 3420), (450, 3620)]]
FUTURE = [  # dashed outlines: room for later regions
    ((-6400, -2400), (1100, 2600), "Zachodnie\nBagniska\n(przyszła\nkraina)"),
    ((6400, -2400), (1100, 2600), "Wschodnie\nStepy\n(przyszła\nkraina)"),
]
CITY = (0, 0)
# city layout B (docs/zespol/miasto/UKLAD.md §2): river in at Wodna Brama (N), out at Krata Rzeczna (S)
CITY_RIVER = [(-135, -470), (-90, -330), (-50, -250), (-20, -120), (0, -60), (5, 250), (60, 330), (125, 470)]
CITY_ARMS = [[(0, -60), (-60, 40), (-60, 200), (5, 250)], [(0, -60), (65, 40), (70, 200), (5, 250)]]
CITY_GATES = [(-400, -285, "Brama Wąwozu"), (-465, 45, "Brama Wilcza"), (470, 60, "Brama Kupiecka"),
              (-60, 450, "Brama Młyńska"), (350, 330, "Furtka Królicza"), (-135, -470, "Wodna Brama")]

# terrain features inside regions (blockers that shape the roads)
FORESTS = [  # dense forest with collision: (x, z, rx, rz)
    (-1700, 1350, 650, 420), (-2300, 200, 380, 520), (1500, -650, 420, 260),
    (-3400, -2300, 700, 450), (-1800, -2600, 420, 380), (-2900, -4100, 520, 420), (-1200, -3800, 300, 420),
    (-4200, -3200, 300, 600),
]
LAKES = [(1050, 1250, 300, 200), (-1200, -6100, 600, 260), (-3700, -4000, 380, 260)]
CLIFFS = [  # cliff lines inside regions (you cannot climb them)
    [(-900, -700), (-300, -900), (300, -800)],
    [(2100, 1100), (2600, 900)],
    [(-500, 1900), (300, 2150), (1100, 2000)],
    [(-3600, -1700), (-3000, -1500)],
    [(-2100, -4300), (-1500, -4600), (-900, -4500)],
    [(1300, -4000), (1700, -4400)],
    [(3900, -2600), (4400, -2900)],
    [(-3000, -6700), (-2400, -6500)],
    [(1500, -7200), (2200, -7000), (2700, -7300)],
]
RIVERS = [
    [(-150, -5100), (-60, -4400), (40, -3700), (-40, -3000), (60, -2200), (-80, -1500)],  # canyon river
    [(-80, -1500), (-140, -1150), (-100, -870), (-135, -460), (-60, -150), (0, 0), (60, 200), (125, 450), (60, 800), (-280, 1080), (-650, 1250), (-900, 1500), (-700, 2400), (-850, 3000), (-800, 3400)],  # Meadows river to the sea
]
LAVA = [[(2950, -3300), (3300, -2800), (3700, -2500)], [(2950, -3300), (2500, -2900), (2300, -2500)]]
VOLCANO = (2950, -3350)
GLACIER = [(-500, -8200, 1400, 380)]

# places: name, level label, x, z, kind (hunt | cave | boss | post | town | mark)
PLACES = [
    # Meadows
    ("Polana Królików", "1–3", 650, 650, "hunt"),
    ("Wilcze Wzgórza", "2–6", -1250, 350, "hunt"),
    ("Żabie Oczko", "4–8", 1350, 1450, "hunt"),
    ("Dębowy Las", "5–10", -1750, 1000, "hunt"),
    ("Krucze Pole", "6–11", 250, 1600, "hunt"),
    ("Kryjówka Przemytników", "7–12", -2500, -500, "cave"),
    ("Kupiecki Trakt", "9–14", 1700, 250, "hunt"),
    ("Obóz Bandytów", "9–14", 2350, 500, "hunt"),
    ("Stare Wyrobisko", "10–15", 1950, -750, "hunt"),
    ("Gobliński Kopiec", "12–16", 2500, 1500, "cave"),
    ("Gobliński Obóz", "13–18", 1900, 2050, "hunt"),
    ("Niedźwiedzi Jar", "16–20", -700, -650, "hunt"),
    ("Jaskinia Mchów", "16–20", -250, -950, "cave"),
    ("Komnata Grimroka", "boss 20", 600, -1000, "boss"),
    ("Wieś Młyńska", "", -450, 1150, "town"),
    ("Posterunek Wąwozu", "", -1250, -950, "post"),
    ("Przystań Rybaka", "", 950, 1500, "post"),
    ("Wodospad spod gór", "", -100, -760, "mark"),
    # Duskwood
    ("Wilcze Ostępy", "20–25", -1700, -2000, "hunt"),
    ("Wilcza Nora", "21–31", -1250, -2300, "cave"),
    ("Niedźwiedzi Jar Boru", "21–27", -3150, -1900, "hunt"),
    ("Nawiedzone Ruiny", "24–31", -4100, -2700, "hunt"),
    ("Serce Puszczy", "26–33", -2650, -3100, "mark"),
    ("Osada Kultystów", "29–37", -1250, -3150, "hunt"),
    ("Kurhan Kultystów", "31–38", -900, -3500, "cave"),
    ("Mglisty Rozstaj", "30–36", -2200, -3750, "hunt"),
    ("Trolle Bagno", "32–40", -3800, -3550, "hunt"),
    ("Wiedźmie Moczary", "36–44", -3400, -4550, "hunt"),
    ("Krwawe Urwiska", "40–45", -1500, -4300, "hunt"),
    ("Krypta Zapomnianych", "40–45", -1900, -4750, "cave"),
    ("Grobowiec Morvane", "boss 45", -800, -4700, "boss"),
    ("Osada Leśna", "", -2450, -2450, "town"),
    # Ashen
    ("Martwa Oaza", "45–52", 1250, -2700, "hunt"),
    ("Równiny Salamander", "45–52", 1050, -3700, "hunt"),
    ("Obóz Popielnych Orków", "46–56", 2050, -1850, "hunt"),
    ("Opuszczona Kopalnia", "46–56", 1700, -1450, "cave"),
    ("Pola Golemów", "52–63", 2550, -2600, "hunt"),
    ("Spalone Ruiny", "52–63", 1900, -3500, "hunt"),
    ("Wydmy Skorpionów", "52–63", 3950, -2250, "hunt"),
    ("Leże Wywerny", "56–63", 4500, -3000, "cave"),
    ("Turnie Wywern", "58–69", 3750, -3800, "hunt"),
    ("Szlak Popiołu", "58–69", 2500, -4350, "hunt"),
    ("Grobowce Pustyni", "63–70", 4100, -4550, "hunt"),
    ("Kuźnia Głębin", "63–70", 4600, -4300, "cave"),
    ("Palenisko Azgora", "boss 70", 3300, -4800, "boss"),
    ("Oaza Karawan", "", 1450, -2900, "town"),
    # Frostpeak
    ("Dolina Lodowych Wilków", "70–75", 2300, -5800, "hunt"),
    ("Zbocza Yeti", "71–83", 3700, -6100, "hunt"),
    ("Lodowa Grota", "71–83", 3200, -6600, "cave"),
    ("Skały Harpii", "76–83", 4500, -6900, "hunt"),
    ("Przełęcz Olbrzymów", "78–92", 900, -6400, "hunt"),
    ("Zamarznięte Jezioro", "78–92", -1200, -5800, "hunt"),
    ("Mamucia Tundra", "78–92", -3200, -6100, "hunt"),
    ("Zamarznięta Twierdza", "83–92", -4300, -6900, "cave"),
    ("Ruiny Smoczej Świątyni", "85–95", -2100, -7400, "hunt"),
    ("Lodowa Strażnica", "88–100", 2600, -7700, "hunt"),
    ("Iglica Wyrmów", "92–100", 0, -7650, "mark"),
    ("Serce Lodowca", "92–100", 650, -8000, "cave"),
    ("Leże Vaelgratha", "boss 100", -200, -8300, "boss"),
    ("Obóz Traperów", "", 1700, -6000, "town"),
    ("Schronisko", "", -2400, -5600, "post"),
    # Coast
    ("Kapitan: rejsy wkrótce", "", 650, 3420, "post"),
    ("Latarnia", "", 2100, 3250, "mark"),
    ("Zatoka Krabów", "10–16", -1700, 3050, "hunt"),
    ("Wrak Przemytników", "14–20", 1500, 2850, "hunt"),
]

# roads: (kind, points). main = trakt, side = boczna droga, trail = ścieżka
ROADS = [
    # city gates
    ("main", [(-400, -285), (-750, -620), (-1050, -850), (-1250, -950)]),  # NW Brama Wąwozu -> Wolf Gorge outpost
    ("main", [(470, 60), (900, 150), (1700, 250), (2350, 500)]),  # E Brama Kupiecka -> Merchant Road
    ("side", [(-60, 450), (-200, 800), (-450, 1150)]),  # S Brama Młyńska -> mill village
    ("side", [(-465, 45), (-900, 250), (-1250, 350)]),  # W Brama Wilcza -> Wolf Hills
    # Meadows loops
    ("side", [(-450, 1150), (100, 1300), (250, 1600)]),
    ("side", [(-450, 1150), (-1100, 1050), (-1750, 1000)]),
    ("side", [(250, 1600), (700, 1500), (950, 1500), (1350, 1450)]),
    ("side", [(2350, 500), (2600, 1000), (2500, 1500), (1900, 2050), (1350, 1450)]),
    ("side", [(1700, 250), (1900, -300), (1950, -750)]),
    ("trail", [(650, 650), (350, 330)]),  # SE Furtka Królicza
    ("trail", [(-1250, 350), (-1900, 0), (-2500, -500)]),
    ("trail", [(-1750, 1000), (-2300, 700), (-2500, 200), (-2500, -500)]),
    ("trail", [(-1250, -950), (-700, -650), (-250, -950)]),
    ("trail", [(-250, -950), (300, -1050), (600, -1000)]),
    ("trail", [(1950, -750), (1800, -1150), (1700, -1450)]),  # through the old mine (tunnel) to Ashen
    ("trail", [(-700, 2400), (300, 2400), (1900, 2050)]),
    # Coast road (Meadows -> Wybrzeże Mgieł) and coast loop
    ("main", [(250, 1600), (100, 2200), (-50, 2650), (150, 3150)]),
    ("side", [(150, 3150), (-800, 3100), (-1700, 3050)]),
    ("side", [(150, 3150), (900, 3000), (1500, 2850), (2100, 3250)]),
    ("trail", [(1500, 2850), (1900, 2050)]),
    ("trail", [(150, 3150), (650, 3420)]),
    # Wolf Gorge pass -> Duskwood
    ("main", [(-1250, -950), (-1500, -1450), (-1700, -2000), (-2450, -2450)]),
    # Smugglers' path (cave tunnel) -> Duskwood west
    ("trail", [(-2500, -500), (-2900, -1200), (-3150, -1900)]),
    # Duskwood
    ("main", [(-2450, -2450), (-2650, -3100), (-2200, -3750)]),
    ("main", [(-2200, -3750), (-1250, -3150), (-600, -3250), (0, -3300)]),  # to the Burnt Ford
    ("side", [(-2450, -2450), (-3150, -1900)]),
    ("side", [(-2650, -3100), (-3500, -2900), (-4100, -2700)]),
    ("side", [(-2200, -3750), (-3000, -3600), (-3800, -3550)]),
    ("side", [(-3800, -3550), (-3400, -4550)]),
    ("side", [(-2200, -3750), (-1500, -4300), (-800, -4700)]),
    ("trail", [(-1700, -2000), (-1250, -2300), (-1250, -3150)]),
    ("trail", [(-1250, -3150), (-900, -3500)]),
    ("trail", [(-1500, -4300), (-1900, -4750)]),
    ("trail", [(-4100, -2700), (-4200, -3300), (-3800, -3550)]),
    ("trail", [(-800, -4700), (-300, -4550), (0, -4550)]),  # to the hanging bridge
    # Giants' Trail: Duskwood -> Frostpeak (high, lvl 75)
    ("side", [(-3400, -4550), (-2900, -4950), (-2400, -5600)]),
    # Burnt Ford + Hanging Bridge -> Ashen
    ("main", [(0, -3300), (600, -3200), (1050, -3700)]),
    ("main", [(600, -3200), (1250, -2700), (1450, -2900)]),
    ("side", [(0, -4550), (600, -4450), (1050, -3700)]),
    # Ashen
    ("main", [(1450, -2900), (1900, -3500), (2500, -4350), (2700, -4900)]),
    ("side", [(1250, -2700), (2050, -1850)]),
    ("side", [(2050, -1850), (2550, -2600), (3950, -2250)]),
    ("side", [(1900, -3500), (2550, -2600)]),
    ("side", [(2500, -4350), (3750, -3800), (4100, -4550)]),
    ("trail", [(1700, -1450), (2050, -1850)]),
    ("trail", [(3950, -2250), (4500, -3000), (3750, -3800)]),
    ("trail", [(4100, -4550), (4600, -4300)]),
    ("trail", [(2500, -4350), (3300, -4800)]),
    ("trail", [(1050, -3700), (1900, -3500)]),
    # Ash Stairs -> Frostpeak
    ("main", [(2700, -4900), (2500, -5350), (2300, -5800), (1700, -6000)]),
    # Frostpeak
    ("main", [(1700, -6000), (900, -6400), (300, -7000), (0, -7650)]),
    ("side", [(2300, -5800), (3700, -6100), (4500, -6900)]),
    ("side", [(900, -6400), (-400, -6050), (-1200, -5800), (-2400, -5600)]),
    ("side", [(-2400, -5600), (-3200, -6100), (-4300, -6900)]),
    ("side", [(-3200, -6100), (-2100, -7400), (0, -7650)]),
    ("side", [(0, -7650), (1300, -7800), (2600, -7700)]),
    ("trail", [(3700, -6100), (3200, -6600)]),
    ("trail", [(2600, -7700), (3800, -7500), (4500, -6900)]),
    ("trail", [(0, -7650), (650, -8000)]),
    ("trail", [(0, -7650), (-200, -8300)]),
    ("trail", [(-1200, -5800), (-1500, -6400), (-2100, -7400)]),
]

PASSES = [  # (x, z, number, name, sub, main?)
    (-1450, -1300, "1", "Wilczy Wąwóz", "Łąki → Bór, lvl 20, główny trakt", True),
    (-2800, -1100, "2", "Ścieżka Przemytników", "Łąki → Bór, tunel przez jaskinię", "L"),
    (1800, -1200, "3", "Stara Sztolnia", "Łąki → Pustkowia, tunel, od lvl 45", False),
    (0, -3300, "4", "Spalony Bród", "Bór → Pustkowia, lvl 45, główny trakt", True),
    (0, -4550, "5", "Wiszący Most", "Bór → Pustkowia, nad kanionem", False),
    (2600, -5150, "6", "Popielne Schody", "Pustkowia → Szczyty, lvl 70, główny trakt", True),
    (-2650, -5250, "7", "Szlak Olbrzymów", "Bór → Szczyty, wysoka ścieżka, lvl 75", False),
    (-50, 2600, "8", "Nadmorski Trakt", "Łąki → Wybrzeże Mgieł, port, bez limitu", True),
]

COL = {
    "main": ((246, 220, 150), (70, 50, 30), 1.0),
    "side": ((222, 200, 150), (70, 50, 30), 0.62),
    "trail": ((240, 236, 220), None, 0.34),
}
KIND_COL = {
    "hunt": (214, 58, 52), "cave": (30, 24, 36), "boss": (120, 20, 20), "post": (70, 120, 210),
    "town": (240, 200, 70), "mark": (255, 255, 255),
}


class View:
    def __init__(self, x0, x1, z0, z1, scale):
        self.x0, self.z0, self.s = x0, z0, scale
        self.W, self.H = int((x1 - x0) * scale), int((z1 - z0) * scale)

    def p(self, x, z):
        return ((x - self.x0) * self.s, (z - self.z0) * self.s)


def blob(v, cx, cz, rx, rz, seed, n=120, j=0.12):
    r = random.Random(seed)
    ph = [r.uniform(0, 6.28) for _ in range(4)]
    pts = []
    for i in range(n):
        a = i / n * 2 * math.pi
        k = 1 + j * (math.sin(3 * a + ph[0]) * 0.6 + math.sin(5 * a + ph[1]) * 0.3 + math.sin(9 * a + ph[2]) * 0.15)
        pts.append(v.p(cx + math.cos(a) * rx * k, cz + math.sin(a) * rz * k))
    return pts


def text(d, xy, t, f, fill="white", anchor="la", sw=3):
    d.text(xy, t, font=f, fill=fill, anchor=anchor, stroke_width=sw, stroke_fill=(18, 18, 22))


def draw_town(d, v, r, ui, x, z, radius, name):
    cx, cy = v.p(x, z)
    rr = radius * v.s
    d.ellipse([cx - rr - 5, cy - rr - 5, cx + rr + 5, cy + rr + 5], fill=(70, 62, 55))
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(178, 164, 142))
    for _ in range(int((rr / (9 * ui)) ** 2 * 0.7)):
        a = r.uniform(0, 6.28)
        t = r.uniform(0, 0.8)
        hx, hy = cx + math.cos(a) * rr * t, cy + math.sin(a) * rr * t
        q = 5 * ui
        d.rectangle([hx - q, hy - q * 0.8, hx + q, hy + q * 0.8], fill=(140, 70, 55))
    text(d, (cx, cy + rr + 14 * ui), name, ImageFont.truetype(SERIF, int(24 * ui)), anchor="mt")


def render(v, detail, title, sub, out):
    img = Image.new("RGB", (v.W, v.H), (44, 48, 56))
    d = ImageDraw.Draw(img, "RGBA")
    r = random.Random(3)
    ui = max(1.0, min(v.W / 1600, v.H / 1150))  # label scale
    # future regions
    for (cx, cz), (rx, rz), name in FUTURE:
        pts = blob(v, cx, cz, rx, rz, 99, j=0.08)
        d.polygon(pts, fill=(60, 66, 74))
        for a, b in zip(pts, pts[1:] + pts[:1]):
            if int(a[0] + a[1]) // 9 % 2 == 0:
                d.line([a, b], fill=(170, 175, 185), width=max(2, int(3 * ui)))
        d.multiline_text(v.p(cx, cz), name, font=font(int(17 * ui), True), fill=(200, 205, 215), anchor="mm",
                         align="center", stroke_width=3, stroke_fill=(18, 18, 22))
    # sea
    if v.p(0, SEA_Z)[1] < v.H:
        top = [v.p(x, SEA_Z + 120 * math.sin(x / 700) + 60 * math.sin(x / 230)) for x in range(-9000, 9001, 100)]
        d.polygon([(0, v.H), *top, (v.W, v.H)], fill=(52, 104, 150))
    for i in range(int(v.W / (40 * ui))):
        x = i * 40 * ui + r.randint(-8, 8)
        for k in range(6):
            y = v.p(0, SEA_Z + 150 + k * 260)[1] + r.randint(-10, 10)
            if y < v.H:
                d.arc([x, y, x + 22 * ui, y + 10 * ui], 200, 340, fill=(120, 170, 210), width=max(1, int(2 * ui)))
    # mountain base + regions
    for key, ((cx, cz), (rx, rz), col, sd, *_) in REGIONS.items():
        if key == "wybrzeze":
            continue
        d.polygon(blob(v, cx, cz, rx * 1.1, rz * 1.13, sd + 50, j=0.08), fill=(94, 94, 100))
    d.polygon([v.p(-1000, -5300), v.p(1000, -5300), v.p(1000, -1100), v.p(-1000, -1100)], fill=(94, 94, 100))
    for (cx, cz), (rx, rz), col, sd, *_ in REGIONS.values():
        d.polygon(blob(v, cx, cz, rx, rz, sd), fill=col)
    # coast: beach line, piers, ships
    for pts in PIERS:
        d.line([v.p(*q) for q in pts], fill=(110, 72, 40), width=max(3, int(26 * v.s)))
    for x, z, rot in SHIPS:
        L, Wd = 260, 70
        c, s_ = math.cos(rot), math.sin(rot)
        hull = [(-L / 2, -Wd / 2), (L / 2 - 40, -Wd / 2), (L / 2, 0), (L / 2 - 40, Wd / 2), (-L / 2, Wd / 2)]
        d.polygon([v.p(x + a * c - b * s_, z + a * s_ + b * c) for a, b in hull], fill=(96, 60, 34), outline=(40, 24, 14))
        for m in (-50, 40):
            mx, my = v.p(x + m * c, z + m * s_)
            q = 55 * v.s
            d.polygon([(mx, my - q * 1.6), (mx + q * 0.9, my - q * 0.2), (mx, my)], fill=(236, 230, 210), outline=(90, 90, 90))
    # glacier, forests, lakes, rivers, lava, cliffs
    for x, z, rx, rz in GLACIER:
        d.polygon(blob(v, x, z, rx, rz, 5), fill=(180, 210, 235))
    for x, z, rx, rz in FORESTS:
        pts = blob(v, x, z, rx, rz, int(x + z), j=0.2)
        d.polygon(pts, fill=(36, 74, 44))
        for _ in range(int(rx * rz / 9000)):
            a = r.uniform(0, 6.28)
            t = math.sqrt(r.random()) * 0.9
            px, py = v.p(x + math.cos(a) * rx * t, z + math.sin(a) * rz * t)
            rad = max(2, 40 * v.s)
            d.ellipse([px - rad, py - rad, px + rad, py + rad], fill=(28 + r.randint(0, 22), 62 + r.randint(0, 30), 36))
    for x, z, rx, rz in LAKES:
        d.polygon(blob(v, x, z, rx, rz, int(x), j=0.15), fill=(84, 140, 196))
    for pts in RIVERS:
        d.line([v.p(*q) for q in pts], fill=(84, 140, 196), width=max(4, int(70 * v.s)), joint="curve")
    for pts in LAVA:
        d.line([v.p(*q) for q in pts], fill=(255, 110, 30), width=max(3, int(45 * v.s)), joint="curve")
    for pts in CLIFFS:
        q = [v.p(*p) for p in pts]
        d.line(q, fill=(70, 66, 66), width=max(5, int(90 * v.s)), joint="curve")
        for a, b in zip(q, q[1:]):
            n = max(1, int(math.dist(a, b) / (14 * ui)))
            for i in range(n):
                t = (i + 0.5) / n
                x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                h = 9 * ui
                d.polygon([(x - 7 * ui, y + 5 * ui), (x, y - h), (x + 7 * ui, y + 5 * ui)], fill=(55, 52, 52))
    # volcano
    vx, vy = v.p(*VOLCANO)
    k = ui * (1.6 if detail else 1.0)
    d.polygon([(vx - 60 * k, vy + 40 * k), (vx - 14 * k, vy - 40 * k), (vx + 14 * k, vy - 40 * k), (vx + 60 * k, vy + 40 * k)], fill=(70, 50, 45))
    d.ellipse([vx - 14 * k, vy - 48 * k, vx + 14 * k, vy - 34 * k], fill=(255, 120, 40))
    for i in range(5):
        d.ellipse([vx - (18 + i * 6) * k, vy - (80 + i * 30) * k, vx + (18 + i * 8) * k, vy - (56 + i * 30) * k], fill=(90, 90, 90, 130))
    # mountain peaks on the grey (not on roads)
    mask = Image.new("L", (v.W, v.H), 0)
    md = ImageDraw.Draw(mask)
    for (cx, cz), (rx, rz), col, sd, *_ in REGIONS.values():
        md.polygon(blob(v, cx, cz, rx, rz, sd), fill=255)
    for kind, pts in ROADS:
        md.line([v.p(*q) for q in pts], fill=255, width=int(30 * ui))
    step = int(30 * ui)
    for yy in range(0, v.H, step):
        for xx in range(0, v.W, step):
            x = xx + r.randint(-6, 6)
            y = yy + r.randint(-6, 6)
            if not (0 <= x < v.W and 0 <= y < v.H) or mask.getpixel((x, y)):
                continue
            if img.getpixel((x, y)) != (94, 94, 100):
                continue
            h = r.randint(10, 18) * ui
            d.polygon([(x - 10 * ui, y + 7 * ui), (x, y - h), (x + 10 * ui, y + 7 * ui)], fill=(66, 66, 74))
            snow = (238, 242, 248) if (v.z0 + y / v.s) < -4600 else (125, 125, 132)
            d.polygon([(x - 3.5 * ui, y - h + 6 * ui), (x, y - h), (x + 3.5 * ui, y - h + 6 * ui)], fill=snow)
    # roads
    for kind in ("trail", "side", "main"):
        fill, edge, w = COL[kind]
        for k2, pts in ROADS:
            if k2 != kind:
                continue
            q = [v.p(*p) for p in pts]
            width = max(2, int(w * 9 * ui))
            if edge:
                d.line(q, fill=edge, width=width + int(4 * ui), joint="curve")
                d.line(q, fill=fill, width=width, joint="curve")
            else:  # dashed trail
                for a, b in zip(q, q[1:]):
                    L = math.dist(a, b)
                    n = max(1, int(L / (12 * ui)))
                    for i in range(0, n, 2):
                        t0, t1 = i / n, min(1, (i + 1) / n)
                        d.line([(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0),
                                (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)],
                               fill=(40, 30, 20), width=width + 2)
                        d.line([(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0),
                                (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)],
                               fill=fill, width=width)
    # bridges where a road crosses a river (owner: nice bridges over the Meadows river)
    def cross(a, b, c, e):
        den = (b[0] - a[0]) * (e[1] - c[1]) - (b[1] - a[1]) * (e[0] - c[0])
        if abs(den) < 1e-9:
            return None
        t = ((c[0] - a[0]) * (e[1] - c[1]) - (c[1] - a[1]) * (e[0] - c[0])) / den
        u = ((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / den
        return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), math.atan2(b[1] - a[1], b[0] - a[0])) if 0 <= t <= 1 and 0 <= u <= 1 else None

    for kind, pts in ROADS:
        if kind == "trail":
            continue
        for a, b in zip(pts, pts[1:]):
            for riv in RIVERS:
                for c, e in zip(riv, riv[1:]):
                    hit = cross(a, b, c, e)
                    if not hit:
                        continue
                    x, z, ang = hit
                    L, Wd = 140, 46 if kind == "main" else 34
                    ca, sa = math.cos(ang), math.sin(ang)
                    corners = [(-L / 2, -Wd / 2), (L / 2, -Wd / 2), (L / 2, Wd / 2), (-L / 2, Wd / 2)]
                    poly = [v.p(x + p * ca - q * sa, z + p * sa + q * ca) for p, q in corners]
                    d.polygon(poly, fill=(150, 150, 156), outline=(40, 40, 44), width=max(2, int(3 * ui)))
    # port boardwalks over the water and harbour houses
    for x0, z0, x1, z1 in [(-500, 3480, 700, 3480), (-500, 3480, -500, 3700), (700, 3480, 700, 3640)]:
        d.line([v.p(x0, z0), v.p(x1, z1)], fill=(120, 80, 45), width=max(3, int(30 * v.s)))
    for hx, hz in [(-420, 3560), (-260, 3540), (300, 3540), (620, 3560), (-500, 3640)]:
        q = 32 * v.s
        cx_, cy_ = v.p(hx, hz)
        d.rectangle([cx_ - q, cy_ - q * 0.7, cx_ + q, cy_ + q * 0.7], fill=(150, 90, 60), outline=(50, 30, 20))
    # city and port town
    for (tx_, tz_), trad, tname in [(CITY, 470, "MIASTO"), ((150, 3200), 190, "PORT MGIEŁ")]:
        draw_town(d, v, r, ui, tx_, tz_, trad, tname)
    # city layout B "Miasto Dwóch Brzegów": the river crosses the city N->S, pond, two arms round the island
    wr = max(3, int(50 * v.s))
    d.line([v.p(*q) for q in CITY_RIVER], fill=(84, 140, 196), width=wr, joint="curve")
    d.polygon(blob(v, -50, -250, 150, 95, 7, j=0.08), fill=(84, 140, 196))  # Staw Maga
    d.polygon(blob(v, -40, -255, 55, 38, 8, j=0.05), fill=(120, 110, 100))  # Skała Maga
    for arm in CITY_ARMS:
        d.line([v.p(*q) for q in arm], fill=(84, 140, 196), width=max(2, int(32 * v.s)), joint="curve")
    d.polygon(blob(v, 5, 90, 55, 140, 9, j=0.05), fill=(196, 180, 150))  # Wyspa Sukiennic
    if detail:
        for gx, gz, gname in CITY_GATES:
            px, py = v.p(gx, gz)
            q = 8 * ui
            d.rectangle([px - q, py - q, px + q, py + q], fill=(60, 50, 45), outline=(255, 226, 120), width=2)
            if v.s > 0.3:
                right = gx > 0
                text(d, (px + (12 if right else -12) * ui, py), gname, font(int(12 * ui), True), (255, 226, 120),
                     "lm" if right else "rm")
    # places
    if detail:
        for name, lv, x, z, kind in PLACES:
            px, py = v.p(x, z)
            if not (0 <= px < v.W and 0 <= py < v.H):
                continue
            c = KIND_COL[kind]
            s = 9 * ui
            if kind == "hunt":
                for i in range(4):
                    a = i / 4 * 6.28 + 0.4
                    ox, oy = px + math.cos(a) * s * 1.3, py + math.sin(a) * s
                    d.ellipse([ox - s * 0.6, oy - s * 0.6, ox + s * 0.6, oy + s * 0.6], fill=c, outline=(60, 10, 10), width=2)
            elif kind == "cave":
                d.pieslice([px - s * 1.4, py - s * 1.4, px + s * 1.4, py + s * 1.4], 180, 360, fill=c, outline=(200, 180, 255), width=3)
                d.rectangle([px - s * 1.4, py, px + s * 1.4, py + s * 0.5], fill=c, outline=(200, 180, 255), width=3)
            elif kind == "boss":
                d.regular_polygon((px, py, s * 1.4), 6, fill=c, outline=(255, 200, 80), width=3)
            elif kind in ("post", "town"):
                d.rectangle([px - s, py - s * 0.6, px + s, py + s * 0.9], fill=c, outline=(30, 30, 30), width=2)
                d.polygon([(px - s * 1.3, py - s * 0.6), (px, py - s * 1.6), (px + s * 1.3, py - s * 0.6)], fill=(110, 50, 40))
            elif kind == "mark":
                d.regular_polygon((px, py, s * 1.5), 5, fill=c, outline=(30, 30, 30), width=2)
            label = name if not lv else f"{name}  {lv}"
            text(d, (px + 16 * ui, py - 9 * ui), label, font(int(15 * ui), kind in ("town", "mark", "boss")))
    # passes
    for x, z, num, name, subt, main in PASSES:
        left = main == "L" and v.p(x, z)[0] > 420 * ui
        main = main is True
        px, py = v.p(x, z)
        if not (0 <= px < v.W and 0 <= py < v.H):
            continue
        s = (15 if main else 11) * ui
        d.ellipse([px - s, py - s, px + s, py + s], fill=(255, 206, 70) if main else (150, 210, 255), outline=(30, 30, 30), width=3)
        text(d, (px, py), num, font(int(s * 1.1), True), (20, 20, 20), "mm", sw=0)
        tx, an = (px - s - 6 * ui, "ra") if left else (px + s + 6 * ui, "la")
        text(d, (tx, py - 14 * ui), name, font(int(17 * ui), True), (255, 226, 120) if main else (190, 230, 255), an)
        text(d, (tx, py + 6 * ui), subt, font(int(13 * ui)), anchor=an)
    # region names
    if not detail:
        for (cx, cz), _, _, _, name, lv in REGIONS.values():
            px, py = v.p(cx, cz + {"Lodowe Szczyty": -200, "Wybrzeże Mgieł": 1000}.get(name, 300))
            text(d, (px, py), name, ImageFont.truetype(SERIF, int(30 * ui)), anchor="mm", sw=4)
            text(d, (px, py + 30 * ui), lv, font(int(17 * ui), True), (255, 240, 200), "mm")
    # legend + title
    f = font(int(15 * ui))
    lx, ly = 24 * ui, v.H - 230 * ui
    d.rounded_rectangle([lx - 12 * ui, ly - 12 * ui, lx + 470 * ui, ly + 218 * ui], int(10 * ui), fill=(18, 22, 26, 225))
    rows = [("main", "główny trakt (prowadzi przez krainy)"), ("side", "boczna droga (pętle, wioski, jaskinie)"),
            ("trail", "ścieżka (skróty, sekrety, tunele)")]
    for i, (k2, t) in enumerate(rows):
        fill, edge, w = COL[k2]
        y = ly + i * 28 * ui + 8 * ui
        d.line([(lx, y), (lx + 46 * ui, y)], fill=(40, 30, 20), width=int(w * 9 * ui) + 4)
        d.line([(lx, y), (lx + 46 * ui, y)], fill=fill, width=int(w * 9 * ui))
        text(d, (lx + 58 * ui, y - 9 * ui), t, f)
    y = ly + 3 * 28 * ui + 8 * ui
    d.ellipse([lx + 12 * ui, y - 10 * ui, lx + 32 * ui, y + 10 * ui], fill=(255, 206, 70), outline=(30, 30, 30), width=2)
    d.ellipse([lx + 36 * ui, y - 8 * ui, lx + 52 * ui, y + 8 * ui], fill=(150, 210, 255), outline=(30, 30, 30), width=2)
    text(d, (lx + 58 * ui, y - 9 * ui), "przejście: główne / boczne", f)
    y += 28 * ui
    d.ellipse([lx + 14 * ui, y - 7 * ui, lx + 28 * ui, y + 7 * ui], fill=KIND_COL["hunt"])
    text(d, (lx + 58 * ui, y - 9 * ui), "expowisko (poziomy)", f)
    y += 28 * ui
    d.rectangle([lx + 12 * ui, y - 7 * ui, lx + 30 * ui, y + 7 * ui], fill=KIND_COL["post"])
    text(d, (lx + 58 * ui, y - 9 * ui), "posterunek / wioska (wóz, odrodzenie)", f)
    y += 28 * ui
    d.line([(lx, y), (lx + 46 * ui, y)], fill=(70, 66, 66), width=int(9 * ui))
    text(d, (lx + 58 * ui, y - 9 * ui), "klif, góry, gęsty las: tu nie przejdziesz", f)
    d.rectangle([0, 0, v.W, 88 * ui], fill=(18, 22, 26, 200))
    text(d, (22 * ui, 18 * ui), title, ImageFont.truetype(SERIF, int(32 * ui)))
    text(d, (24 * ui, 60 * ui), sub, font(int(15 * ui)), (235, 235, 235))
    # scale bar
    L = 1000 * v.s
    sx, sy = v.W - L - 40 * ui, v.H - 40 * ui
    d.line([(sx, sy), (sx + L, sy)], fill="white", width=int(3 * ui))
    text(d, (sx + L, sy - 26 * ui), "1000 studów ≈ 1 min pieszo", font(int(14 * ui)), anchor="ra")
    img.save(out)
    print(out, img.size)


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    out.mkdir(parents=True, exist_ok=True)
    render(View(-7600, 7600, -9000, 4700, 0.165), False, "Vaelthorn: świat v3",
           "8 przejść (4 główne trakty + 4 boczne), pętle w każdej krainie, Wybrzeże Mgieł z portem, miejsce na 2 przyszłe krainy.",
           out / "swiat_v3.png")
    render(View(-3200, 3200, 1500, 4600, 0.40), True, "Wybrzeże Mgieł (port, bez limitu lvl)",
           "Nadmorski Trakt z Łąk do Portu Mgieł. Molo, statki, kupcy. Kapitan: rejsy na nowe wyspy WKRÓTCE.",
           out / "wybrzeze.png")
    render(View(-3300, 3300, -1900, 2700, 0.38), True, "Szepczące Łąki v4 (lvl 1–20): rzeka przez miasto",
           "Rzeka Łąk spod gór płynie przez miasto (Miasto Dwóch Brzegów), potem obok Wsi Młyńskiej do morza. Mosty na każdej drodze.",
           out / "laki.png")
    render(View(-1700, 1700, -1300, 1500, 0.75), True, "Okolice miasta: 5 bram, rzeka przez miasto",
           "Wodna Brama (N) i Krata Rzeczna (S) z układu B. Bramy: Wąwozu, Wilcza, Kupiecka, Młyńska, Furtka Królicza.",
           out / "okolice_miasta.png")
    render(View(-5200, 600, -5500, -1100, 0.42), True, "Mroczny Bór v2 (lvl 20–45)",
           "Trakt przez Serce Puszczy do Mglistego Rozstaju. Do Pustkowi: Spalony Bród albo Wiszący Most. Wysoko: Szlak Olbrzymów.",
           out / "bor.png")
    render(View(-600, 5200, -5500, -1100, 0.42), True, "Spalone Pustkowia v2 (lvl 45–70)",
           "Wulkan w środku, lawa dzieli krainę. Trakt wokół wulkanu do Popielnych Schodów, odnogi do wydm i turni.",
           out / "pustkowia.png")
    render(View(-5600, 5600, -9100, -4300, 0.28), True, "Lodowe Szczyty v2 (lvl 70–100)",
           "Dwa wejścia (Popielne Schody, Szlak Olbrzymów). Pętla przez tundrę i świątynię do Iglicy Wyrmów.",
           out / "szczyty.png")


if __name__ == "__main__":
    main()
