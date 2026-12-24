"""The review sheets of the trails (round R14): before and after, the run frame by frame, near, the wardrobe, the icon.

    python3 plansza.py PLATES_DIR FRAMES_DIR OUT_DIR [TRAIL_ID ...]
PLATES_DIR: plates of tlo.py. FRAMES_DIR: files of klatki.luau, <id>_<mode or variant>.json (see klatki.sh). Also writes
v8_ikona_<id>.png, 512 px: the wardrobe's tile, painted from the same pieces. With ids only those trails get their own sheets.
Every name starts with PRE (the version): older sheets stay.
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from slad import Plate, paint  # noqa: E402

plates, frames, out = sys.argv[1:4]
picked = sys.argv[4:]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf"
BIG, MID, LOW = (ImageFont.truetype(FONT % f, n) for f, n in (("-Bold", 30), ("-Bold", 19), ("", 16)))
BACK, INK, DIM = (24, 24, 30), (240, 236, 224), (176, 172, 164)
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../art/vfx")
PAD, PRE = 14, "v8_"
TRAILS = {
    "trail_s2_pawprints": ("Wilczy Trop", "tropiciel", "samotny", 3, 1, 0, [
        "Srebrne odciski wilczych łap, lewa i prawa na zmianę, gasną po 1,5 s.",
        "Po 4 krokach dołącza trop drugiego wilka, po 9 trzeciego: biegnie z tobą niewidzialna wataha."],
        "A: sam trop gracza (odrzucony: za skromny)", "B: niewidzialna wataha (wybrany)"),
    "trail_s1_aurora": ("Ślad Zorzy", "mag", "wstegi", 1, 1, 2, [
        "Dwie kurtyny zorzy, zielona i lodowa, fałdują się za łydkami i gasną ku górze.",
        "W nich pojedyncze iskry i płatki śniegu."],
        "A: dwie cienkie wstęgi (odrzucone: z daleka zwykła smuga)", "B: fałdowane kurtyny (wybrane)"),
    "trail_s2_aurora": ("Ślad Nocnej Zorzy", "astrolog", "nisko", 3, 1, 1, [
        "Każdy krok zapala gwiazdę, a cienka linia łączy ją z poprzednią: za biegnącym rysuje się gwiazdozbiór.",
        "Za liniami niski różowo-fioletowy welon o falującym brzegu i opadający gwiezdny pył."],
        "A: dwie wstęgi przy ziemi (odrzucone: bliźniak Śladu Zorzy)", "B: gwiazdozbiór z kroków (wybrany)"),
    "trail_spark": ("Iskrzący Ślad", "lord", "same", 3, 1, 3, [
        "Pod krokiem ziemia pęka do białości i wyrzuca cztery ostre odłamki, które raz odbijają się od ziemi.",
        "Pęknięcia żarzą się bursztynem, a potem zostaje po nich wypalona ziemia."],
        "A: same iskry (odrzucone: z daleka drobne kropki)", "B: pękająca ziemia i odłamki (wybrane)"),
    "trail_s1_snowdrift": ("Ślad Zawiei", "najemnik", "plaski", 3, 1, 5, [
        "Każdy krok wyrzuca w bok zawiniętą grzywę śniegu, raz w lewo, raz w prawo: zza pleców widać osobne śnieżne haki.",
        "Co 2,5 s wiatr urywa jedną dłuższą grzywę: rozpada się na płatki i grudki, które lecą w bok."],
        "A: same kopczyki (odrzucone: płaskie)", "B: śnieżne haki (wybrane)"),
    "trail_vip_thaw": ("Roztopy", "pielgrzym", "plaski", 3, 4, 4, [
        "Pod każdym krokiem topnieje śnieg: mokra ziemia, kałuża, trawa, a z nich wyrastają kwiaty.",
        "Polany łączy strużka wody. Lewa stopa zostawia przebiśniegi, prawa krokusy, z gasnącej kępy lecą płatki."],
        "A: same polany i strużka (odrzucone: za skromne)", "B: polany z kwiatami (wybrane)"),
    "trail_mist": ("Mglisty Ślad", "rycerz", "plaski", 3, 3, 4, [
        "Za biegnącym płynie rzeka mgły, przy każdym kroku zwija się w wir.",
        "Z niej po obu stronach wstają zakapturzone zjawy, suną za graczem z wyciągniętą ręką i rozpływają się."],
        "A: sama rzeka mgły (odrzucona: znów tylko mgła)", "B: zjawy z mgły (wybrane)"),
}


def load(name):
    return json.load(open(f"{frames}/{name}.json"))["frames"]


def shot(who, sky, view, frame, box=None, scale=1):
    foot = frame["foot"] if view in ("gra", "calosc") else "" if view == "garderoba" else "L"
    name = f"{who}_garderoba" if view == "garderoba" else f"{who}_{sky}_{view}{foot}"
    if view == "ikona":
        name = f"{who}_garderoba_ikona"
    # a tile and the wardrobe show no dust: a viewport has no bursts
    clean = (lambda p: p.get("tex") != "dust") if view in ("ikona", "garderoba") else None
    img = paint(Plate(f"{plates}/{name}.npz"), frame, clean)
    if box:
        img = img.crop(box)
    if scale != 1:
        img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    return img


def hook_icon(who):
    """The tile of the Blizzard: a boot running off and one big crest of snow behind it. In the game's own view a crest is a
    tenth of the tile, so here it is laid over it from its texture."""
    tile = Image.open(f"{plates}/{who}_garderoba_ikona.png").convert("RGB")
    back = tile.getpixel((4, 508))
    img = Image.new("RGB", (512, 512), back)
    img.paste(tile, (62, -34))

    def lay(key, size, at, box=None):
        t = Image.open(os.path.join(ART, f"{key}.png")).convert("RGBA")
        t = (t.crop(box) if box else t).transpose(Image.FLIP_LEFT_RIGHT).resize(size, Image.LANCZOS)
        img.paste(t, at, t)

    lay("snow_band", (420, 150), (120, 366), (100, 0, 340, 170))
    lay("snow_hook", (486, 330), (-4, 160))
    for x, y, size in ((40, 70, 76), (150, 36, 44), (20, 172, 40)):
        t = Image.open(os.path.join(ART, "snowflake.png")).convert("RGBA").resize((size, size), Image.LANCZOS)
        img.paste(Image.new("RGB", t.size, (214, 230, 250)), (x, y), t.getchannel("A"))
    return img


def rows(title, lines, body):
    """A sheet: a title, its lines, then rows of (caption, picture)."""
    wide = max(sum(p.width + PAD for _, p in row) + PAD for row in body)
    high = 60 + 24 * len(lines) + sum(max(p.height for _, p in row) + 34 + PAD for row in body)
    sheet = Image.new("RGB", (wide, high), BACK)
    d = ImageDraw.Draw(sheet)
    d.text((PAD, 10), title, fill=INK, font=BIG)
    y = 52
    for line in lines:
        d.text((PAD, y), line, fill=DIM, font=LOW)
        y += 24
    for row in body:
        x = PAD
        y += 6
        for caption, img in row:
            d.text((x, y), caption, fill=INK, font=MID)
            sheet.paste(img, (x, y + 26))
            x += img.width + PAD
        y += max(p.height for _, p in row) + 28 + PAD
    return sheet


def main():
    os.makedirs(out, exist_ok=True)
    pairs, small = [], []
    near = (95, 75, 305, 395)  # the runner and the trail in the player's picture
    for id, (name, who, variant, pick, still, tile, lines, a, b) in TRAILS.items():
        new, old, other, low, room = (load(f"{id}_{m}") for m in ("nowy", "stary", variant, "niska", "garderoba"))
        small += [(name, shot(who, "noc", "gra", new[pick], near, 1.8))]
        if picked and id not in picked:
            continue
        icon = hook_icon(who) if id == "trail_s1_snowdrift" else shot(who, "", "ikona", new[tile])
        icon.save(f"{out}/{PRE}ikona_{id}.png")
        rows(f"{name}: przed i po", lines + ["Kamera gracza, 35 studów zza pleców, powiększenie 2x."], [
            [("Przed, noc", shot(who, "noc", "gra", old[pick], near, 2)), ("Po, noc", shot(who, "noc", "gra", new[pick], near, 2)),
             ("Przed, dzień", shot(who, "dzien", "gra", old[pick], near, 2)), ("Po, dzień", shot(who, "dzien", "gra", new[pick], near, 2))],
        ]).save(f"{out}/{PRE}{id}_1_przed_po.png")
        run = [(f"{i * 0.13:.2f} s".replace(".", ","), shot(who, "noc", "gra", f, near, 1.5)) for i, f in enumerate(new)]
        day = [("", shot(who, "dzien", "gra", f, near, 1.5)) for f in new]
        snow = [[("", shot(who, "snieg", "gra", f, near, 1.5)) for f in new]] if id == "trail_s1_snowdrift" else []
        rows(f"{name}: bieg", ["Sześć kolejnych klatek z kamery gracza, 1,5x."], [run, day, *snow]).save(f"{out}/{PRE}{id}_2_bieg.png")
        if id == "trail_s1_snowdrift":
            torn = load(f"{id}_zerwanie")
            rows(f"{name}: urwana grzywa", ["Co 9 kroków (2,5 s biegu). Sześć kolejnych klatek co 0,13 s, kamera gracza, 1,5x."], [
                [("", shot(who, sky, "gra", f, (55, 75, 265, 395), 1.5)) for f in torn] for sky in ("snieg", "noc", "dzien")
            ]).save(f"{out}/{PRE}{id}_4_zerwanie.png")
            rows(f"{name}: cały ślad, 1:1", ["Piksel w piksel jak na ekranie 1080p, 35 studów zza pleców."], [
                [("", shot(who, sky, "calosc", new[k])) for sky in ("snieg", "dzien", "noc")] for k in (1, 3)
            ]).save(f"{out}/{PRE}{id}_5_calosc.png")
        rows(f"{name}: z bliska", [], [
            [("17 studów, noc", shot(who, "noc", "blisko", new[still])), ("17 studów, dzień", shot(who, "dzien", "blisko", new[still]))],
            [("Z boku, 35 studów", shot(who, "noc", "bok", new[still])), ("Podgląd w garderobie", shot(who, "", "garderoba", room[2])),
             ("Ikona kafelka", icon.resize((370, 370), Image.LANCZOS)), ("Słaby telefon", shot(who, "noc", "gra", low[pick], (100, 60, 300, 430)))],
        ]).save(f"{out}/{PRE}{id}_3_zblizenie.png")
        pairs.append([(a, shot(who, "noc", "blisko", other[still])), (b, shot(who, "noc", "blisko", new[still]))])
    rows("Dwa kierunki na każdy ślad", [], pairs).save(f"{out}/{PRE}kierunki.png")
    half = (len(small) + 1) // 2
    rows("Nowe ślady", ["Kamera gracza, 35 studów, 1,8x. Każdy ma inny kształt, nie tylko kolor."], [small[:half], small[half:]]).save(f"{out}/v8_razem.png")


if __name__ == "__main__":
    main()
