"""The review sheets of the trails (round R14): before and after, the run frame by frame, near, the wardrobe, the icon.

    python3 plansza.py PLATES_DIR FRAMES_DIR OUT_DIR
PLATES_DIR: plates of tlo.py. FRAMES_DIR: files of klatki.luau, <id>_<mode or variant>.json (see klatki.sh). Also writes
ikona_<id>.png, 512 px: the wardrobe's tile, painted from the same pieces.
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from slad import Plate, paint  # noqa: E402

plates, frames, out = sys.argv[1:4]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf"
BIG, MID, LOW = (ImageFont.truetype(FONT % f, n) for f, n in (("-Bold", 30), ("-Bold", 19), ("", 16)))
BACK, INK, DIM = (24, 24, 30), (240, 236, 224), (176, 172, 164)
PAD = 14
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
        "Pod liniami niski różowo-fioletowy welon zorzy i opadający gwiezdny pył."],
        "A: dwie wstęgi przy ziemi (odrzucone: bliźniak Śladu Zorzy)", "B: gwiazdozbiór z kroków (wybrany)"),
    "trail_spark": ("Iskrzący Ślad", "lord", "same", 3, 1, 3, [
        "Krok pęka na żarzące się płyty i wyrzuca cztery iskry, które raz odbijają się od ziemi.",
        "Płyty stygną od złota do ciemnej czerwieni i gasną."],
        "A: same iskry (odrzucone: z daleka drobne kropki)", "B: pękająca ziemia i iskry (wybrane)"),
}


def load(name):
    return json.load(open(f"{frames}/{name}.json"))["frames"]


def shot(who, sky, view, frame, box=None, scale=1):
    foot = frame["foot"] if view == "gra" else "" if view == "garderoba" else "L"
    name = f"{who}_garderoba" if view == "garderoba" else f"{who}_{sky}_{view}{foot}"
    if view == "ikona":
        name = f"{who}_garderoba_ikona"
    img = paint(Plate(f"{plates}/{name}.npz"), frame)
    if box:
        img = img.crop(box)
    if scale != 1:
        img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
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
        icon = shot(who, "", "ikona", new[tile])
        icon.save(f"{out}/ikona_{id}.png")
        rows(f"{name}: przed i po", lines + ["Kamera gracza, 35 studów zza pleców, powiększenie 2x."], [
            [("Przed, noc", shot(who, "noc", "gra", old[pick], near, 2)), ("Po, noc", shot(who, "noc", "gra", new[pick], near, 2)),
             ("Przed, dzień", shot(who, "dzien", "gra", old[pick], near, 2)), ("Po, dzień", shot(who, "dzien", "gra", new[pick], near, 2))],
        ]).save(f"{out}/{id}_1_przed_po.png")
        run = [(f"{i * 0.13:.2f} s".replace(".", ","), shot(who, "noc", "gra", f, near, 1.5)) for i, f in enumerate(new)]
        day = [("", shot(who, "dzien", "gra", f, near, 1.5)) for f in new]
        rows(f"{name}: bieg", ["Sześć kolejnych klatek z kamery gracza, 1,5x."], [run, day]).save(f"{out}/{id}_2_bieg.png")
        rows(f"{name}: z bliska", [], [
            [("17 studów, noc", shot(who, "noc", "blisko", new[still])), ("17 studów, dzień", shot(who, "dzien", "blisko", new[still]))],
            [("Z boku, 35 studów", shot(who, "noc", "bok", new[still])), ("Podgląd w garderobie", shot(who, "", "garderoba", room[2])),
             ("Ikona kafelka", icon.resize((370, 370), Image.LANCZOS)), ("Słaby telefon", shot(who, "noc", "gra", low[pick], (100, 60, 300, 430)))],
        ]).save(f"{out}/{id}_3_zblizenie.png")
        pairs.append([(a, shot(who, "noc", "blisko", other[still])), (b, shot(who, "noc", "blisko", new[still]))])
        small += [(name, shot(who, "noc", "gra", new[pick], near, 2))]
    rows("Dwa kierunki na każdy ślad", [], pairs).save(f"{out}/kierunki.png")
    rows("Nowe ślady", ["Kamera gracza, 35 studów, 2x. Każdy ma inny kształt, nie tylko kolor."], [small]).save(f"{out}/razem.png")


if __name__ == "__main__":
    main()
