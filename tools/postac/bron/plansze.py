"""The review sheets of the weapon signatures from the frames of render.py: python3 plansze.py FRAMES OUT"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

SRC, OUT = sys.argv[1:3]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
NAMES = {"weapon_thorn_head": "Cierń Vaela: Grot", "weapon_s2_iceedge": "Lodowe Ostrze", "weapon_holy": "Święta Broń"}
NOTE = "Broń na planszy to makieta o długości i chwycie z gry (modele są tylko w Studio). Bez bloomu."


def sheet(title, rows, path, zoom=1.0, note=NOTE):
    """rows: [[(file, label)]] of equal length."""
    f, small = ImageFont.truetype(FONT, 26), ImageFont.truetype(FONT, 17)
    cells = [[(Image.open(f"{SRC}/{p}.png").convert("RGB"), t) for p, t in row] for row in rows]
    w, h = (int(v * zoom) for v in cells[0][0][0].size)
    top, cap = 52, 28
    S = Image.new("RGB", (max(map(len, rows)) * (w + 6) + 6, top + len(rows) * (h + cap) + 34), (24, 24, 30))
    d = ImageDraw.Draw(S)
    d.text((10, 10), title, fill=(240, 226, 190), font=f)
    for j, row in enumerate(cells):
        for i, (im, t) in enumerate(row):
            x, y = 6 + i * (w + 6), top + j * (h + cap)
            S.paste(im.resize((w, h), Image.Resampling.LANCZOS), (x, y))
            d.text((x + 4, y + h + 3), t, fill=(235, 232, 220), font=small)
    d.text((10, S.height - 28), note, fill=(150, 150, 165), font=small)
    S.save(path)
    print(path, S.size)


W = [("sword1h", "miecz"), ("axe1h", "topór"), ("staff", "kostur"), ("bow", "łuk"), ("crossbow", "kusza"),
     ("hammer2h", "młot"), ("dagger", "sztylet (nie ma go w grze)")]
RHYTHM = {"weapon_thorn_head": ("grot cały", "pęka", "odłamki krążą", "zatrzask"),
          "weapon_s2_iceedge": ("kikuty, rośnie od chwytu", "fala wzrostu", "pełny grzebień", "odpryska"),
          "weapon_holy": ("rozłożone", "zwijają się", "uderzenie skrzydeł", "z powrotem")}
for i, n in NAMES.items():
    o = f"{OUT}/{i}"
    os.makedirs(o, exist_ok=True)
    sheet(f"{n}: przed (góra) i po (dół)", [[(f"{i}/pp_{w}_{v}", f"{t}, {k}") for w, t in W] for v, k in (("stara", "PRZED"), ("nowa", "PO"))],
          f"{o}/v1_przed_po.png", 0.8)
    sheet(f"{n}: zamach (pierwszy cios z gry, 60 klatek/s)", [
        [(f"{i}/zam_sword1h_{k}", f"miecz, {t} s") for k, t in enumerate(("0,10", "0,15", "0,18 trafienie", "0,25"))],
        [(f"{i}/zam_axe2h_{k}", f"topór dwuręczny, {t} s") for k, t in enumerate(("0,15", "0,20", "0,25", "0,33"))]], f"{o}/v1_zamach.png")
    sheet(f"{n}: kamera gracza, 35 studów, 1080p (powiększone 2x)", [
        [(f"{i}/gra_sword1h_{s}_{v}", f"{a}, {b}") for s, a in (("noc", "noc"), ("dzien", "dzień")) for v, b in (("stara", "PRZED"), ("nowa", "PO"))],
        [(f"{i}/gra_bok_sword1h_{s}_{v}", f"{a}, z boku, {b}") for s, a in (("noc", "noc"), ("dzien", "dzień")) for v, b in (("stara", "PRZED"), ("nowa", "PO"))],
        [(f"{i}/gra_staff", "kostur, PO"), (f"{i}/gra_bow", "łuk, PO")]], f"{o}/v1_kamera_gracza.png", 2)
    sheet(f"{n}: rytm w spoczynku i dzień", [[(f"{i}/rytm_{k}", t) for k, t in enumerate(RHYTHM[i])] + [(f"{i}/dzien", "dzień, jasny strój")]],
          f"{o}/v1_rytm.png")
    sheet(f"{n}: dwa kierunki", [[(f"{i}/pp_sword1h_nowa", "A: wybrany"), (f"{i}/kier_B", "B: szkic, odrzucony")]], f"{o}/v1_kierunki.png")
    Image.open(f"{SRC}/{i}/ikona.png").convert("RGB").save(f"{o}/{i}.png")
O = [("flame", "Płonąca Broń"), ("frost", "Zamarznięta Broń"), ("vip_starlight", "Gwiezdne Ostrze"), ("gladiator", "Ostrze Gladiatora"), ("arenastar", "Gwiazda Areny"),
     ("arena_grandmaster", "Oręż Arcymistrza"), ("s1_rime", "Szadź na Ostrzu"), ("thorn_shaft", "Cierń: Drzewce"), ("thorn_whole", "Cierń: Przysięga"), ("s1_glacier", "Lodowcowe Ostrze")]
if os.path.exists(f"{SRC}/inne/s1_glacier_gra.png"):
    sheet("Pozostałe 10 efektów broni, jak dziś w grze", [[(f"inne/{i}_bok", n) for i, n in O[k:k + 5]] for k in (0, 5)], f"{OUT}/przeglad_pozostale.png")
    sheet("Pozostałe 10 efektów broni z kamery gracza (2x)", [[(f"inne/{i}_gra", n) for i, n in O[k:k + 5]] for k in (0, 5)], f"{OUT}/przeglad_pozostale_kamera.png", 2)
