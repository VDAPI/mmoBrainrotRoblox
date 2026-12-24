# postac.hrabia: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v2 (`v2_hrabia.glb`, `v2_atlas.png`, `v2_normal.png`, `v2_mr.png`, `v2_maska.png`).
Źródło: `tools/postac/stroje/hrabia.py --variant v2`, `hrabia_kit.py`, `hrabia_wlosy.py` (część geometrii i malowania
importowana z `uczen_akademii*`, `wedrowiec.py`, `zelazny_lord_kit.py`: ich zmiana zmienia ten strój).
Zastępuje skórkę `outfit_lc_tailcoat_count` (każda klasa, id bez zmian).

## Wybór wariantu
- v1a (jaskółczy ogon: przód ścięty w talii, dwie poły do kostek ze spiczastymi końcami) wybrany zamiast v1b (frak dworski
  z połami od przodu i prostym dołem przy kolanie). v1b z tyłu przypomina płaszcz Pogromcy i spódnicę Szlachcica, a jasna
  podszewka jest widoczna tylko w rogach. W v1a wywinięte brzegi rozcięcia rysują jasne widełki czytelne z 35 studów.
- v2: kołnierz schodzi na barki, wyższy żabot z czterech falban, zegarek z tarczą, falujące poły, warstwy rozsunięte.

## Import (Roblox)
- Wspólny atlas 1024 + normal 1024 + MR 512. GLB zawiera części ciała poglądowego `Body_*` (bez głowy): nie importować.
- Wszystko warstwowe, brak części sztywnych: `L1_Spodnie` 680 tr., `L2_Kamizelka` 2013, `L3_Frak` 2664, `L4_Poly` 2770,
  `L5_Buty` 1716. Razem 9843 (limit 12000).
- Warstwa luźna (`loose` w `tools/postac/roblox_b.py`): `L4_Poly`. Kości `Cape1`..`Cape3` (jeden łańcuch na obie poły) idą
  na `UpperTorso` jak w pelerynach; pomocniczy udział uda (36%) rozdziela poły. W grze uginanie da dopiero ClothSway /
  klatka: sprawdzić w Studio, czy poła nad nogą wykopaną w biegu nie wchodzi w but.
- Lewa i prawa strona (rękawy, mankiety, klapy, poły, rękawiczki, buty) dzielą te same miejsca w atlasie.
- **Włosy**: krótkie i upięte (bun, fringe, short, slicked) bez przecięć; długie, grzywa, warkocze i kucyki przechodzą przez
  kołnierz (wyglądają na włożone za kołnierz, `v2_wlosy_bron.png`). Bez ukrywania fryzur; ozdoby głowy bez zmian.
- Broń na plecach: kostur w odległości 0,98 studa za środkiem ciała nie dotyka kołnierza ani pół w spoczynku. W biegu poły
  odlatują do ok. 1,7 studa, więc dół długiej broni może je przeciąć.
- `v2_suwaki.png` to rozciągnięcie siatki w Blenderze, nie klatka Roblox: sprawdzić w Studio.

## Barwienia
- `v2_maska.png` (biały = kolor główny): bordowy aksamit korpusu, rękawów i pół. Złoto, czerń, podszewka i biel bez zmian.
  Przeliczenie: `atlas * (1 - m) + atlas * (nowy / #502A2B) * m`.

## Świecenie
- Brak (bez Neon i PointLight).

## Inne
- Nazwa w katalogu bez zmian: pl „Hrabia”, en „The Count”.
- Cena: brief podaje 500, a wpis w `src/shared/Data/Cosmetics.luau` ma 1200. Do rozstrzygnięcia przy integracji.
- `docs/zespol/postac/KARTA.md`: `postac.hrabia` | modelarz-postaci | `tools/postac/stroje/hrabia.py`;
  `zespol/postac/hrabia-v1` | v2 | – | do krytyka.

## v3 (szlif przy integracji R13, 2026-12-23; wariant domyślny, v2 odtwarza `--variant v2`)
- Tył kołnierza niższy o ok. 40% i bliżej karku: długie włosy leżą na nim. Przedni róg zszyty (nie widać przez niego tła). Góra rękawów
  węższa o 14%, prążki aksamitu słabsze o ponad połowę, spodnie bez plam, ze splotem i szwem przy złotym sznurku. 9855 trójkątów (v2: 9843).
- Włosy: `hair = "all"`. Cena 500. Maska: `v3_maska.png`.
