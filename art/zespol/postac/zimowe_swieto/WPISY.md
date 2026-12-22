# postac.zimowe_swieto: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v3 (`v3_zimowe_swieto.glb`, `v3_atlas.png`, `v3_normal.png`, `v3_mr.png`, `v3_maska.png`).
Źródło: `tools/postac/stroje/zimowe_swieto.py --variant v3` (domyślnie). Zestaw geometrii, malowania i renderów jest
importowany z `uczen_akademii*.py`, futro z `najemnik_polnocy_paint.py` (te pliki muszą zostać w repo).
Strój wspólny dla wszystkich klas, sezonowy (zima); bez znaków klasy.

## Wybór wariantu
- v1a: owsiana peleryna, girlanda na skos z lewego barku poza prawy brzeg. v1b: peleryna zmierzch, girlanda zwisająca
  przez oba barki, koniec po lewym brzegu. Wybrany v1a: na jasnej wełnie zielona girlanda i światełka czytają się z 35
  studów, na granacie gubiły się; jeden skos jest prostszym znakiem niż pętla.
- v2: grubsza girlanda, haft (świerki, taśma), kołnierz, naprawa przebić. v3: smuklejsze gałązki i cieplejsza zieleń,
  girlanda pełna także od przodu, gałązka przy szalu, wagi peleryny od nowa (podszewka nie wychodzi na wierzch w ruchu).
- Rendery v1a, v1b, v2 powstały z wcześniejszego stanu skryptu; obecny skrypt odtwarza v3.

## Import (Roblox)
- 7 warstw w GLB, każda skinowana do szkieletu ciała B v3, tylko kości R15, jeden materiał na warstwę, wspólny atlas
  1024 + normal 1024 + MR 512 (R: sheen, pominąć; G: roughness; B: metalness). GLB bez głowy-szablonu.
- `L1_Spodnia`, `L2_Kaftan`, `L3_Plaszcz` (peleryna, kołnierz, CAŁA girlanda, zapinka z łańcuszkiem), `L4_Pas`,
  `L5_Szal`, `L6_Rekawice`, `L7_Buty`; trójkąty w `v3_pomiary.json`. Nie ma części sztywnych poza warstwami.
- Luźna warstwa (`OUTFITS[..]["loose"]` w `tools/postac/roblox_b.py`): `L3_Plaszcz`; także `L2_Kaftan`, jeśli dół kaftana
  wychodzi poza klatkę nóg.
- Girlanda musi zostać w `L3_Plaszcz`: leży na pelerynie i ma jej wagi (każda gałązka sztywna, z wagą tkaniny pod nią),
  więc przy suwakach szer. 1,1 / gł. 1,2 nie odkleja się (`v3_suwaki.png`, render ze skalą wszystkich warstw, bez klatek
  Roblox). Wystaje ok. 0,45 studa od pleców i na boki do x = 1,85: sprawdzić, czy zewnętrzna klatka ją obejmuje.
- Gałązki, kosmyki futra i podszewka są jednostronne (rendery mają włączone ukrywanie tylnych ścian jak Roblox).
- ClothSway: pelerynę pochylać najwyżej ok. 15° w chodzie i 30° w biegu (już idzie za nogami).
- Rękawice zakrywają dłonie; broń w dłoni bez zmian. Fryzury i ozdoby głowy: strój nie ma nic na głowie; najwyższe
  gałązki na lewym barku sięgają z ok. 2,1 (poniżej połowy głowy).

## Światło (Neon, poza warstwą)
- 7 światełek jest namalowanych na bryłkach w warstwie (`garland_bulb_0..6`, ciepły bursztyn), więc strój jest kompletny
  bez Neonu. Reszta stroju bez emisji.
- Opcjonalnie w grze: 7 kulek Neon #FFA23C, średnica 0,17 (większe od bryłki 0,156, więc ją zakrywają), Transparency 0,1,
  pozycje i wagi w `v3_pomiary.json` → `neon` (osie Blendera, ciało B w spoczynku). Kość: ta z największą wagą.
  Pewne są 0–3 (barki i plecy). 4–6 leżą na dole peleryny, który się rusza: Neon się od nich odsunie; tam lepiej zostawić
  samą malowaną bryłkę albo mały `Attachment` + `BillboardGui`/poświata.
- Przy suwakach pozycje Neonów mnożyć przez skalę szerokości i głębokości ciała, inaczej odkleją się jak łeb wilka.
- PointLight najwyżej jeden: na `UpperTorso`, przy lewym barku (1,3; 0,8; 1,4), kolor #FFB35C, Range 5, Brightness 0,6.
- Rendery `v3_widoki/zblizenie/kamera_*` mają na bryłkach lekką emisję udającą Neon; `v3_roblox_mapy.png` jest bez niej.

## 4 barwienia (kolor główny = wełna peleryny, `v3_maska.png`: białe = barwić)
- owies #B9AA8C (domyślne, wyrenderowane), zmierzch #3A5262, jarzębina #6E3438, świerk #5C6A50. Taśmy, haft, futro, girlanda i
  kaftan zostają. Pełne przemalowanie atlasu: `--dye zmierzch|jarzebina|swierk` (nie renderowane, nieocenione). Przy
  „świerk” girlanda ma najmniejszy kontrast; przy „jarzębina” najbliżej do kostiumu świątecznego.

## Inne
- Brak wpisów do Localization / Definitions / Config / Data (strój nie ma jeszcze id w grze). Nazwa robocza: pl „Zimowe
  Święto”, en „Winter Feast”; dostępność sezonowa do decyzji Producenta.
- Do `docs/zespol/postac/KARTA.md`: `postac.zimowe_swieto` | modelarz-postaci | `tools/postac/stroje/zimowe_swieto.py`;
  `zespol/postac/zimowe_swieto-v1` | v3 | – | do krytyka.
