"""The two review boards from the rendered mock-ups: python3 plansza.py OUT_DIR -> plansza_pc.png, plansza_telefon.png
(1600 px wide, two views in a row, the caption over each; the PC views are the window alone, cut out of the screen, but for the whole small screen)."""
import sys

from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1]
F = "/usr/share/fonts/opentype/inter/Inter-%s.otf"
H1, H2, TXT = ImageFont.truetype(F % "Bold", 30), ImageFont.truetype(F % "Bold", 21), ImageFont.truetype(F % "Medium", 17)
W, GAP = 1600, 20
CW = (W - 3 * GAP) // 2
PC = [("pc_stroj", "Strój", "Filtr „Moja klasa” wygląda jak wybrany rodzaj. Złoty jest tylko przycisk „Kup”."), ("pc1280_stroj", "Mały ekran 1280 × 720", "Cały ekran. Okno ma 85% wysokości, było 67%."),
      ("pc_swiatla", "Efekty: światła", "Błędne Ogniki na postaci. Kolejne światła dojdą, gdy będą gotowe."), ("pc_efekty", "Efekty: aury", "Rodzaje: Aury, Światła, Ślady, Broń, Awans."),
      ("pc_zwierzaki", "Towarzysze: zwierzaki", "Łapy na podeście, cień pod nimi. Doszły oba wilki."), ("pc_wierzchowce", "Towarzysze: wierzchowce", "Wszystkie kopyta na podeście."),
      ("pc_tytuly", "Wyróżnienia: tytuły", "Tytuł nad głową, tak jak widzą go inni."), ("pc_ramki", "Wyróżnienia: ramki", "Portret w ramce na podglądzie i na każdym kafelku."),
      ("pc_gesty", "Gesty: emotki", "„Pokaż” odtwarza ruch na podglądzie."), ("en/pc_swiatla", "Światła po angielsku", "Te same miejsca, nazwy w jednej linii.")]
TEL = [("tel_stroj", "Strój", "Drugi rząd widać w trzech czwartych."), ("tel_zestawy", "Rozwinięte zestawy", "Przycisk „Zestawy” zamienia półkę w pięć zestawów."),
       ("tel_swiatla", "Efekty: światła", "Pięć rodzajów mieści się w rzędzie."), ("en/tel_swiatla", "Światła po angielsku", "Pięć rodzajów też się mieści."),
       ("tel_zwierzaki", "Towarzysze: zwierzaki", "Łapy na podeście, przyciski niżej."), ("tel_wierzchowce", "Towarzysze: wierzchowce", "Wszystkie kopyta na podeście."),
       ("tel_efekty", "Efekty: aury", "Nazwa działu w tytule okna."), ("tel_tytuly", "Wyróżnienia: tytuły", "Tytuł nad głową."),
       ("tel_ramki", "Wyróżnienia: ramki", "Portret w ramce."), ("tel_gesty", "Gesty: emotki", "„Pokaż” odtwarza ruch."),
       ("en/tel_stroj", "Strój po angielsku", "Te same miejsca."), ("en/tel_zestawy", "Zestawy po angielsku", "Te same miejsca.")]

def board(items, title, note, crop, path):
    cells = []
    for name, head, text in items:
        img = Image.open(f"{OUT}/{name}.png").convert("RGB")
        if crop and "1280" not in name:
            img = img.crop((340 - 6, 180 - 6, 1580 + 6, 900 + 6))
        cells.append((img.resize((CW, round(img.height * CW / img.width)), Image.LANCZOS), head, text))
    row = cells[0][0].height + 66
    out = Image.new("RGB", (W, 92 + row * ((len(cells) + 1) // 2) + 6), (21, 26, 40))
    d = ImageDraw.Draw(out)
    d.text((GAP, 14), title, font=H1, fill=(246, 226, 180))
    d.text((GAP, 54), note, font=TXT, fill=(196, 204, 222))
    for n, (img, head, text) in enumerate(cells):
        x, y = GAP + n % 2 * (CW + GAP), 92 + n // 2 * row
        d.text((x, y), head, font=H2, fill=(255, 255, 255))
        d.text((x, y + 27), text, font=TXT, fill=(196, 204, 222))
        out.paste(img, (x, y + 53))
    out.save(f"{OUT}/{path}", optimize=True)
    print(path, out.size)


board(PC, "Garderoba v3: komputer", "Okno 1240 × 720, na ekranie 1280 × 720 ma 1054 × 612 px. Ceny czterech wspólnych strojów i Ogników są przykładowe.", True, "plansza_pc.png")
board(TEL, "Garderoba v3: telefon", "Ekran 844 × 390 poziomo. Każdy przycisk ma co najmniej 44 px.", False, "plansza_telefon.png")
