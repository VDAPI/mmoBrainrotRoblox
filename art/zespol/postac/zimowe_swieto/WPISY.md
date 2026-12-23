# postac.zimowe_swieto: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v5 (`v5_zimowe_swieto.glb`, `v5_atlas.png`, `v5_normal.png`, `v5_mr.png`, `v5_maska.png`).
Źródło: `tools/postac/stroje/zimowe_swieto.py --variant v5` (domyślnie). Zestaw geometrii, malowania i renderów jest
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
- v5: girlanda leży na ciele: rdzeń i gałązki rzutowane punkt po punkcie na pierś kaftana i pelerynę (spód rdzenia
  najwyżej ok. 0,1 studa nad tkaniną), nad barkiem gałązki krótsze o połowę i ułożone wzdłuż; dolny koniec opada z brzegiem
  peleryny, dzwoneczki na sznurkach, na obu końcach gałązki skrzyżowane po trzy. Peleryna bliżej pleców (dół od środka
  ciała 1,16 zamiast 1,45 studa), krótsza o ok. 0,2, z nowymi wagami dołu.
- Rendery v1a–v3 powstały z wcześniejszego stanu skryptu; v4 odtwarza commit 4383742fb; obecny skrypt odtwarza v5.

## Import (Roblox)
- 7 warstw w GLB, każda skinowana do szkieletu ciała B v3, tylko kości R15, jeden materiał na warstwę, wspólny atlas
  1024 + normal 1024 + MR 512 (R: sheen, pominąć; G: roughness; B: metalness). GLB bez głowy-szablonu.
- `L1_Spodnia`, `L2_Kaftan`, `L3_Plaszcz` (peleryna, kołnierz, CAŁA girlanda, zapinka z łańcuszkiem), `L4_Pas`,
  `L5_Szal`, `L6_Rekawice`, `L7_Buty`; trójkąty w `v5_pomiary.json`. Nie ma części sztywnych poza warstwami.
- Luźna warstwa (`OUTFITS[..]["loose"]` w `tools/postac/roblox_b.py`): `L3_Plaszcz`; także `L2_Kaftan`, jeśli dół kaftana
  wychodzi poza klatkę nóg.
- Girlanda zostaje w `L3_Plaszcz` (3987 z 4000 trójkątów, osobna warstwa nie była potrzebna). Każdy wierzchołek rdzenia i
  gałązek ma wagi trójkąta tkaniny, na którym leży (peleryna; na piersi: przód kaftana), więc rusza się i skaluje razem
  z nią; szyszki, światełka i dzwoneczki są sztywne z wagą tkaniny w punkcie zaczepienia. Kto kiedyś wydzieli girlandę do
  osobnej warstwy, musi przenieść te same wagi. Suwaki szer. 1,1 / gł. 1,2: `v5_suwaki.png` (render ze skalą wszystkich
  warstw, bez klatek Roblox). Zewnętrzna klatka powinna objąć ok. 0,25 studa nad peleryną i koniec wiszący 0,2 pod jej dołem.
- Gałązki, kosmyki futra i podszewka są jednostronne (rendery mają włączone ukrywanie tylnych ścian jak Roblox).
- ClothSway: pelerynę pochylać najwyżej ok. 15° w chodzie i 30° w biegu (już idzie za nogami).
- Rękawice zakrywają dłonie; broń w dłoni bez zmian. Fryzury i ozdoby głowy: strój nie ma nic na głowie; girlanda
  na barku kończy się pod kołnierzem.

## Światło (najwyżej 3 Neony, bez PointLight)
- 9 światełek o różnej wielkości jest namalowanych na bryłkach w warstwie (`garland_bulb_0..8`), każde w mosiężnej oprawce
  (`garland_socket_*`). Strój jest kompletny bez Neonu (`v5_roblox_mapy.png`).
- Opcjonalnie w grze: 3 kulki Neon #FFA23C, Transparency 0,1; pozycje, średnice i wagi w `v5_pomiary.json` → `neon` (osie
  Blendera, ciało B w spoczynku). To trzy górne światełka, które trzymają się (prawie) jednej kości; kość: ta z największą
  wagą. Reszta zostaje samą malowaną bryłką. Bez PointLight.
- Przy suwakach pozycje Neonów mnożyć przez skalę szerokości i głębokości ciała, inaczej odkleją się od girlandy.
- Rendery `v5_widoki/zblizenie/kamera_*` mają na tych 3 bryłkach lekką emisję udającą Neon; `v5_roblox_mapy.png` jest bez niej.

## 4 barwienia (kolor główny = wełna peleryny, `v5_maska.png`: białe = barwić)
- owies #B9AA8C (domyślne), zmierzch #3A5262, jarzębina #6E3438, szron #94979A (chłodna szarość, zamiast „świerku”).
  Wszystkie wyrenderowane: `v5_barwienia.png`. Taśmy, haft, futro, girlanda i kaftan zostają. Pełne przemalowanie
  atlasu: `--dye zmierzch|jarzebina|szron`, plansza: `--dye-sheet`.

## Inne
- Brak wpisów do Localization / Definitions / Config / Data (strój nie ma jeszcze id w grze). Nazwa robocza: pl „Zimowe
  Święto”, en „Winter Feast”; dostępność sezonowa do decyzji Producenta.
- Do `docs/zespol/postac/KARTA.md`: `postac.zimowe_swieto` | modelarz-postaci | `tools/postac/stroje/zimowe_swieto.py`;
  `zespol/postac/zimowe_swieto-v1` | v5 | – | do krytyka.
