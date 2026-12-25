# Wpisy do plików wspólnych: swiat.lodowa-warownia v01

Lodowa Warownia (`frostpeak_icehold`, Lodowe Szczyty / Szronowa Dzicz, 90–95): teren drużynowy dla 2–4 graczy, 2026-12-25.
Modele są zarejestrowane w `tools/kit/world_models.py` (kolizje, światła, kolory, dane w `Data/WorldModels/Models`), ale
**nie są postawione w świecie**: robi to jeden skrypt (niżej), gdy na gałęzi jest ląd `rimewilds`.

## Co to jest
- **Brama**: dwa smoki z lodu, zamarznięte w chwili, gdy oplatały wieże; głowy wiszą nad drogą, paszcze otwarte, skrzydła
  rozłożone (do 110 st.). Między wieżami łuk z tarczą Lodowej Korony i pęknięta krata z lodu: całe tylko boki, nad drogą same zęby.
  Zachodnią wieżę rozsadził lód. Przed bramą dwa kamienne rycerze (jeden bez głowy), ciepłe kosze z ogniem. Przejście: szer. 27, wys. 25 (kolizja).
- **Dziedziniec 1, plac ćwiczeń pod śniegiem**: krąg do walki z płyt, żerdzie z tarczami, słupy ćwiczebne bez ramion, tarcze łucznicze,
  wielka balista, dom straży z ogniskiem, wiata ze słomą, gruz z rozsadzonej wieży, dwaj rycerze zamknięci w bryłach lodu.
- **Dziedziniec 2, zamarznięta fontanna**: dwie misy, woda zastygła w biegu, korona z lodu, rozlewisko i kanał w pierścieniu, osiem
  kamiennych rycerzy na cokołach (dwóch rozbitych), świerki i ławki po zachodniej stronie, zbrojownia po wschodniej.
- **Dziedziniec 3, wielka sala bez dachu**: fasada ze schodkowym szczytem i pękniętym nadprożem, posadzka w szachownicę, filary z resztkami
  belek, długie stoły pod śniegiem, dwa wielkie paleniska (zachodnie płonie, wschodnie zatkane lodem). Za ścianami dwa boczne dziedzińce:
  zachodni z domem kapituły i drwalnią, wschodni tam, gdzie lód wdarł się do środka.
- **Miejsce Elity**: okrągły taras na wysokości 7, szerokie schody między dwoma kolosami, dwie boczne rampy, **lodowy tron** pod zamarzniętym wodospadem.
- **Donżon**: czworoboczny, cztery różne wieżyczki, górna kondygnacja rozsadzona przez koronę z lodu (do 186 st.).
- Wieże na murach są czterech rodzajów: okrągła z blankami i stożkiem, kwadratowa z drewnianym piętrem, rozsadzona lodem, latarnia z zimnym światłem.
- Znak jest wymyślony (Lodowa Korona: pięć zębów lodu na giętej obręczy). Bez liter, krzyży, szubienic, trumien, run i krwi;
  rycerze mają włócznie, topory i tarcze, nigdy miecza ostrzem w dół.

## Pliki
| plik | trójkąty | siatki | największa | światła | kolizje |
|---|---|---|---|---|---|
| `v01_gate.glb` = `world_ice_hold_gate_01` | 17 069 | 30 | 3 641 | 4 | 23 |
| `v01_yard.glb` = `world_ice_hold_yard_01` | 13 347 | 34 | 2 648 | 3 | 55 |
| `v01_hall.glb` = `world_ice_hold_hall_01` | 17 994 | 33 | 2 729 | 3 | 62 |
| `v01_keep.glb` = `world_ice_hold_keep_01` | 20 619 | 33 | 4 313 | 5 | 61 |
Razem **69 029 trójkątów**. Wszystkie cztery mają **jeden początek (0, 0, 0)**, ten sam co twierdza-kultu: oś wjazdu, poziom
dziedzińców; Y w górę w GLB, 1 j. = 1 stud. Plik `hall` to dziedziniec 2 razem z ruiną sali (dziedziniec 3 do y 83).
Budowa: `/tmp/bpyenv/bin/python build.py`, potem
`tools/kit/world_models.py --art art/zespol/swiat --glb art/zespol/swiat/do_importu world_ice_hold_{gate,yard,hall,keep}_01`
i trzy wiersze `world_ice_hold_*` z `tools/kit/model_marks.py` w `Data/KitMarks` (skrypt uruchomiony na płytkim klonie gubi przy tym
dwa cudze wpisy: `city_market_priceboard_01`, `city_rynek_floor_03`; zostawić je).
`strony/strony.py` na czterech GLB: 0 trójkątów do odwrócenia. `sprawdz_belki.py` wymienia ok. 20 kawałków: to płaskie znaki i tafle
(grubość 0, normalna w stronę patrzącego, sprawdzone) i wklęsłe oczodoły smoków, czyli fałszywe alarmy.

## Wymiary i miejsca (Blender: x w prawo, y w głąb; brama ku −y)
Obrys murów z wieżami: x −154…153, y −188…213 (**ok. 307 × 400 st.**); głowy smoków nad drogą do y −229, na wysokości ponad 40.

| miejsce | środek (x, y) | wolna, równa podłoga | promień okręgu |
|---|---|---|---|
| Droga przed bramą (door) | (0, −214) | | |
| Brama (gate) | (0, −173) | szer. 27, wys. 25 | |
| Dziedziniec 1 | (0, −121) | 100 × 70 (x −50…50, y −156…−86) | 35 |
| Przejście 1 → 2, środek | (0, −80) | szer. 30 | |
| Przejście 1 → 2, zachód | (−85, −80) | szer. 29 | |
| Dziedziniec 2 | (0, −37) | 68 × 73, w środku fontanna r 9.2 w (0, −36) | 36 (pierścień 10…36) |
| Przejście 2 → 3, środek | (0, 7) | szer. 30, wys. 23 | |
| Przejście 2 → 3, wschód | (84.5, 7) | szer. 28 | |
| Dziedziniec 3 | (0, 47.5) | 84 × 69 (x −42…42, y 13…82) | 34 |
| Drzwi sali na boki | (±63, 74.5) | szer. 5.8 | |
| Schody | y 83…98 | szer. 44, 7 stopni po 1 (kolizja: pochylnia) | |
| **Miejsce Elity** | **(0, 129), wys. 7** | taras r 31, przód wolny | **25** |
| Boczne rampy | (±39.5, 129) | szer. 16, 19 st. długości | |

Równy grunt, `courtyards`, `elite`, pad pod tarasem (`floor`): jak w `../twierdza-kultu/WPISY.md` (te same miejsca). Różnice: mury i donżon
sięgają y 213 (tam 204), smocze głowy wystają nad drogę 20 st. dalej niż lico bramy. Materiał podłóg: `Snow`, na drodze i w sali płyty z modelu.

## Wstawienie do gry (jeden krok)
```
python3 art/zespol/swiat/lodowa-warownia/wstaw.py [--x -1530 --z -4300 --y 40 --rot 270]
```
Dopisuje `ice_hold_gate/yard/hall/keep` (rola `landmark`, `sites = { "iceHold" }`, droga 1 kończy się w bramie) do `Data/WorldModels` i do
`tests/fixtures/preparedModels.luau`. Przy obrocie 270 brama patrzy na wschód: świat `x = X − by`, `z = Z − bx`.

Sprawdzone 2026-12-25 na próbnym połączeniu z `swiat/szczyty-zachod` (6e1c77e95), po wstawieniu:
- dziedzińce i Elita wypadają co do studa na rekordzie `party` lądu (x −305, −389, −473, −555), a grunt pod całym obrysem jest równy
  (poziom 40, odchyłki 0 pod wszystkimi kolizjami; jedyny wyjątek, cokoły dwóch rycerzy przed bramą, poprawiony),
- `world_land_models`, `world_ice_hold`, `rimewilds`, `landgrounds`, `lakidookola`, `kitmarks`: zielone,
- `worldmodels`: 72 zielone, **1 czerwony**: „landmarks well inside its square" (wiersz 366) chce 100 st. od krawędzi lądu, a tył donżonu
  (y 213) stoi 73 st. od zachodniej krawędzi (ląd: x −639, granica −612). To skutek ustalonego początku (−1530): twierdza tej długości nie
  mieści się w 100 st. Do decyzji agenta lądu: przesunąć warownię, poziom i drogę o 28 st. na wschód (`--x -1502`: wtedy `worldmodels` ma 73 zielone, 0 czerwonych) albo zmienić ten warunek.

## Kolizje i światła
- Kolizje spisuje `build.py` (`SOLIDS`), proste kształty: mury i domy jako pudełka, wieże jako walce, taras walec r 30.7, schody i rampy jako pochylnie.
  Bez kolizji: smoki (zaczynają się przy wieży, nad przejściem od wys. 27), sople, zaspy, sztandary, płyty, żerdzie między słupkami.
- `tests/world_ice_hold.spec.luau` (działa bez ustawienia): budżety; droga → brama → trzy place → schody → Elita w pasie 22 st.; boczne przejścia,
  rampy i drzwi sali; wolne place; mury trzymają skaczącego gracza, a nigdzie nie da się utknąć.
- Światła (15, zasięg najwyżej 60). Reszta świeci Neonem. Najmniej ważne przy oszczędzaniu: zimne światła pod głowami smoków, latarnia (−128, −118).

## Materiały
`kam`, `kam2` Limestone; `kam3`, `cokol`, `plyta*`, `posag*` Slate; `lod*` Ice; `bryla` Glass (przezroczystość 0.6); `snieg*` Snow; `lupek*` RoofShingles;
`belki`, `drewno` Wood; `deski` WoodPlanks; `stal*`, `metal`, `zloto` Metal; `granat*`, `znak`, `futro` Fabric; `sloma`, `igly` Grass; `mrok`
SmoothPlastic; `blask*`, `ogien`, `plomien`, `zar`, `okno` Neon.

## Słabe strony (uczciwie)
- Nie oglądane w Studio: jasność Neonu w lodzie, wygląd materiału Ice, przezroczystość brył z rycerzami i drżenie cienkich płyt sprawdzić po imporcie.
- Długie proste mury są od środka spokojne: ratują je pilastry, sztandary, sople i zaspy, ale z bliska widać duże gładkie płaszczyzny.
- Środek dziedzińca 1 jest celowo pusty i to on wygląda najskromniej z trzech.
- Smoki nie mają łap ani ogona rozłożonego na ziemi: ciało to skręt wokół wieży, z bliska od tyłu widać prostą rurę z kolcami.
- Mury, wieże i głowy smoków nie mają kolizji dokładnej: strzały i kamera przejdą przez smoka.
