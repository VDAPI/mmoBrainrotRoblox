"""The review sheets of the weapon signatures from the frames of render.py (klatki_lista.py lists them):
    python3 plansze.py FRAMES OUT VERSION [FRAMES_OF_THE_LAST_VERSION]
Sheets of the effects that have frames, beside the last version's (without its folder: beside the look before)."""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

SRC, OUT, VER = sys.argv[1:4]
OLD = sys.argv[4] if len(sys.argv) > 4 else None
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
NAMES = {"weapon_holy": "Święta Broń", "weapon_thorn_head": "Cierń Vaela: Grot", "weapon_s2_iceedge": "Lodowe Ostrze",
         "weapon_s1_glacier": "Lodowcowe Ostrze", "weapon_gladiator": "Ostrze Gladiatora", "weapon_frost": "Zamarznięta Broń"}
NOTE = "Broń na planszy to makieta o długości i chwycie z gry (modele są tylko w Studio). Bez bloomu."


def sheet(title, rows, path, zoom=1.0, note=NOTE):
    """rows: [[(file, label)]] of equal length."""
    f, small = ImageFont.truetype(FONT, 26), ImageFont.truetype(FONT, 17)
    cells = [[(Image.open(p if p.startswith("/") else f"{SRC}/{p}.png").convert("RGB"), t) for p, t in row] for row in rows]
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


W = [("sword1h", "miecz"), ("axe1h", "topór"), ("hammer2h", "młot"), ("staff", "kostur"), ("bow", "łuk"), ("crossbow", "kusza")]
RHYTHM = {"weapon_thorn_head": ("grot cały", "pęka", "odłamki krążą", "zatrzask"),
          "weapon_s2_iceedge": ("kikuty, rośnie od chwytu", "fala wzrostu", "pełny grzebień", "odpryska: 4 duże kawałki"),
          "weapon_holy": ("spoczynek", "zwinięte, 15°", "uderzenie, 70°", "otwarte, pióra opadają"),
          "weapon_s1_glacier": ("zwarty lodowiec", "bryły zgrzytają, szczelina", "otwarty, widać światło", "zatrzask, lecą kry"),
          "weapon_gladiator": ("krążą", "pół obrotu", "wzięły zamach", "uderzenie, iskry"),
          "weapon_frost": ("warstwy w przeciwne strony", "obrót", "zatrzask, pierścień szronu", "stoi zamrożony")}
LAST = f"v{int(VER[1:]) - 1}"
for i, n in NAMES.items():
    if not os.path.isdir(f"{SRC}/{i}"):
        continue
    o, old = f"{OUT}/{i}", OLD is not None
    os.makedirs(o, exist_ok=True)

    def was(name):
        return (f"{OLD}/{i}/{name}_nowa.png", LAST.upper()) if old else (f"{i}/{name}_stara", "PRZED")
    sheet(f"{n}: {LAST if old else 'przed'} (góra) i {VER if old else 'po'} (dół)",
          [[(was(f"pp_{w}")[0], f"{t}, {was('')[1]}") for w, t in W], [(f"{i}/pp_{w}_nowa", f"{t}, {VER.upper() if old else 'PO'}") for w, t in W]],
          f"{o}/{VER}_przed_po.png", 0.8)
    sheet(f"{n}: zamach (pierwszy cios z gry, 60 klatek/s)", [
        [(f"{i}/zam_sword1h_{k}", f"miecz, {t} s") for k, t in enumerate(("0,10", "0,15", "0,18", "0,25"))]
        + [(f"{i}/zam_axe2h_{k}", f"topór dwuręczny, {t} s") for k, t in enumerate(("0,20", "0,25"))]], f"{o}/{VER}_zamach.png", 0.8)
    sheet(f"{n}: kamera gracza, 35 studów, 1080p (powiększone 2x)", [
        [(was("gra_bok_sword1h_noc")[0], f"noc, z boku, {was('')[1]}"), (f"{i}/gra_bok_sword1h_noc_nowa", f"noc, z boku, {VER.upper()}"), (f"{i}/gra_bok_sword1h_dzien_nowa", f"dzień, z boku, {VER.upper()}")],
        [(f"{i}/gra_sword1h_noc_nowa", "noc, zza pleców"), (f"{i}/gra_staff", "kostur, zza pleców"), (f"{i}/gra_bow", "łuk")]], f"{o}/{VER}_kamera_gracza.png", 2)
    sheet(f"{n}: rytm w spoczynku i dzień", [[(f"{i}/rytm_{k}", t) for k, t in enumerate(RHYTHM[i])] + [(f"{i}/dzien", "dzień, jasny strój")]],
          f"{o}/{VER}_rytm.png")
    Image.open(f"{SRC}/{i}/ikona.png").convert("RGB").save(f"{o}/{VER}_{i}.png")
ICE = ("weapon_s2_iceedge", "weapon_s1_glacier", "weapon_frost")


def ice(name):  # the last version's frame of an effect left as it was
    return name if os.path.exists(f"{SRC}/{name}.png") else f"{OLD}/{name}.png"


sheet("Trzy efekty lodu obok siebie", [[(ice(f"{i}/pp_sword1h_nowa"), NAMES[i]) for i in ICE], [(ice(f"{i}/gra_bok_sword1h_noc_nowa"), "z 35 studów (powiększone)") for i in ICE]],
      f"{OUT}/{VER}_trzy_lody.png")
