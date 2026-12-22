# postac.zimowe_swieto: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v4 (`v4_zimowe_swieto.glb`, `v4_atlas.png`, `v4_normal.png`, `v4_mr.png`, `v4_maska.png`).
Źródło: `tools/postac/stroje/zimowe_swieto.py --variant v4` (domyślnie). Zestaw geometrii, malowania i renderów jest
importowany z `uczen_akademii*.py`, futro z `najemnik_polnocy_paint.py` (te pliki muszą zostać w repo).
Strój wspólny dla wszystkich klas, sezonowy (zima); bez znaków klasy.

## Wybór wariantu
- v1a: owsiana peleryna, girlanda na skos z lewego barku poza prawy brzeg. v1b: peleryna zmierzch, girlanda zwisająca
  przez oba barki, koniec po lewym brzegu. Wybrany v1a: na jasnej wełnie zielona girlanda i światełka czytają się z 35
  studów, na granacie gubiły się; jeden skos jest prostszym znakiem niż pętla.
- v2: grubsza girlanda, haft (świerki, taśma), kołnierz, naprawa przebić. v3: smuklejsze gałązki i cieplejsza zieleń,
  girlanda pełna także od przodu, gałązka przy szalu, wagi peleryny od nowa (podszewka nie wychodzi na wierzch w ruchu).
- v4: girlanda zaczyna się na piersi i idzie przez lewy bark; gałązki to świerk (wąskie igły, 3 zielenie); dół peleryny
  krótszy (do kolan) i idzie jedną falą, buty w biegu przechodzą pod nim; drobniejsze futro kołnierza; światełka w
  mosiężnych oprawkach; sakwa, dzwonki i gwiazda mają wagi pasa; kaftan z tyłu krótszy (schowany pod peleryną).
- Rendery v1a–v3 powstały z wcześniejszego stanu skryptu; obecny skrypt odtwarza v4.

## Import (Roblox)
- 7 warstw w GLB, każda skinowana do szkieletu ciała B v3, tylko kości R15, jeden materiał na warstwę, wspólny atlas
  1024 + normal 1024 + MR 512 (R: sheen, pominąć; G: roughness; B: metalness). GLB bez głowy-szablonu.
- `L1_Spodnia`, `L2_Kaftan`, `L3_Plaszcz` (peleryna, kołnierz, CAŁA girlanda, zapinka z łańcuszkiem), `L4_Pas`,
  `L5_Szal`, `L6_Rekawice`, `L7_Buty`; trójkąty w `v4_pomiary.json`. Nie ma części sztywnych poza warstwami.
- Luźna warstwa (`OUTFITS[..]["loose"]` w `tools/postac/roblox_b.py`): `L3_Plaszcz`; także `L2_Kaftan`, jeśli dół kaftana
  wychodzi poza klatkę nóg.
- Girlanda musi zostać w `L3_Plaszcz`: leży na pelerynie i ma jej wagi (każda gałązka sztywna, z wagą tkaniny pod nią),
  więc przy suwakach szer. 1,1 / gł. 1,2 nie odkleja się (`v4_suwaki.png`, render ze skalą wszystkich warstw, bez klatek
  Roblox). Wystaje ok. 0,45 studa od pleców, na boki do x ok. 1,85, a z przodu leży na piersi z lewej: sprawdzić, czy zewnętrzna klatka ją obejmuje.
- Gałązki, kosmyki futra i podszewka są jednostronne (rendery mają włączone ukrywanie tylnych ścian jak Roblox).
- ClothSway: pelerynę pochylać najwyżej ok. 15° w chodzie i 30° w biegu (już idzie za nogami).
- Rękawice zakrywają dłonie; broń w dłoni bez zmian. Fryzury i ozdoby głowy: strój nie ma nic na głowie; najwyższe
  gałązki na lewym barku sięgają z ok. 2,1 (poniżej połowy głowy).

## Światło (najwyżej 3 Neony, bez PointLight)
- 9 światełek o różnej wielkości jest namalowanych na bryłkach w warstwie (`garland_bulb_0..8`), każde w mosiężnej oprawce
  (`garland_socket_*`). Strój jest kompletny bez Neonu (`v4_roblox_mapy.png`).
- Opcjonalnie w grze: 3 kulki Neon #FFA23C, Transparency 0,1; pozycje, średnice i wagi w `v4_pomiary.json` → `neon` (osie
  Blendera, ciało B w spoczynku). To trzy górne światełka, które trzymają się (prawie) jednej kości; kość: ta z największą
  wagą. Reszta zostaje samą malowaną bryłką. Bez PointLight.
- Przy suwakach pozycje Neonów mnożyć przez skalę szerokości i głębokości ciała, inaczej odkleją się od girlandy.
- Rendery `v4_widoki/zblizenie/kamera_*` mają na tych 3 bryłkach lekką emisję udającą Neon; `v4_roblox_mapy.png` jest bez niej.

## 4 barwienia (kolor główny = wełna peleryny, `v4_maska.png`: białe = barwić)
- owies #B9AA8C (domyślne), zmierzch #3A5262, jarzębina #6E3438, szron #94979A (chłodna szarość, zamiast „świerku”).
  Wszystkie wyrenderowane: `v4_barwienia.png`. Taśmy, haft, futro, girlanda i kaftan zostają. Pełne przemalowanie
  atlasu: `--dye zmierzch|jarzebina|szron`, plansza: `--dye-sheet`.

## Inne
- Brak wpisów do Localization / Definitions / Config / Data (strój nie ma jeszcze id w grze). Nazwa robocza: pl „Zimowe
  Święto”, en „Winter Feast”; dostępność sezonowa do decyzji Producenta.
- Do `docs/zespol/postac/KARTA.md`: `postac.zimowe_swieto` | modelarz-postaci | `tools/postac/stroje/zimowe_swieto.py`;
  `zespol/postac/zimowe_swieto-v1` | v4 | – | do krytyka.
