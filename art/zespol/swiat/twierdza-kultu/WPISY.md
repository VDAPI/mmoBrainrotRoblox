# Wpisy do plików wspólnych: swiat.twierdza-kultu v01

Twierdza Kultu (`duskwood_cultfortress`, Mroczny Bór / Stary Bór, 35–40): teren drużynowy dla 2–4 graczy, 2026-12-25.
Modele są zarejestrowane w `tools/kit/world_models.py` (kolizje, światła, kolory, dane w `Data/WorldModels/Models`),
ale **nie są postawione w świecie**: robi to jeden skrypt (niżej), gdy na gałęzi jest ląd `oldwood`.

## Co to jest
- **Brama** (z południa): dwie wieże z bazaltowych słupów, między nimi rzeźbiona w drewnie czaszka rogatej bestii ze
  świecącymi oczami (rogi do 107 st.), podarte sztandary z Okiem z Cierni, dwa żelazne kosze z fioletowym ogniem, ciernie i zaostrzone pale.
  Przejście: szer. 20, wys. 21.
- **Dziedziniec 1, plac palisady**: cztery namioty, ognisko, słupy ćwiczebne bez ramion, tarcze łucznicze, stojaki z bronią, krąg do walki.
- **Dziedziniec 2, plac rytuału**: palenisko z fioletowym ogniem w pierścieniu cierni, osiem surowych stojących kamieni (bez znaków),
  dwie zakapturzone figury z misami ciepłego ognia, dom starszyzny, wielki krzew cierni.
- **Dziedziniec 3, pod donżonem**: koszary, otwarta kuźnia, dwie rogate bestie z bazaltu przy schodach.
- **Miejsce Elity**: okrągły taras na wysokości 7, szerokie schody i dwie boczne rampy.
- **Donżon**: pęk bazaltowych słupów, balkon, drewniana głowica z wielkim świecącym Okiem, krzywa wieżyca do 201 st., wokół olbrzymie kolce.
- Znak jest wymyślony (Oko z Cierni: oko, pionowa źrenica, gięte kolce). Bez liter, krzyży, szubienic, trumien, run i krwi.

## Pliki
| plik | trójkąty | siatki | największa | światła | kolizje |
|---|---|---|---|---|---|
| `v01_gate.glb` = `world_cult_fortress_gate_01` | 10 108 | 34 | 1 924 | 2 | 23 |
| `v01_yard.glb` = `world_cult_fortress_yard_01` | 14 426 | 40 | 1 814 | 3 | 38 |
| `v01_ritual.glb` = `world_cult_fortress_ritual_01` | 16 419 | 33 | 2 269 | 4 | 34 |
| `v01_keep.glb` = `world_cult_fortress_keep_01` | 28 668 | 37 | 4 948 | 6 | 65 |
Razem **69 621 trójkątów**. Wszystkie cztery mają **jeden początek (0, 0, 0)**: oś wjazdu, poziom dziedzińców; Y w górę w GLB, 1 j. = 1 stud.
Budowa: `/tmp/bpyenv/bin/python build.py` (GLB + rendery), potem
`tools/kit/world_models.py --art art/zespol/swiat --glb art/zespol/swiat/do_importu world_cult_fortress_{gate,yard,ritual,keep}_01`.
`strony/strony.py` na czterech GLB: nic do odwrócenia (0 trójkątów); `zbedne.py` usuwa niewidoczne ściany już w `build.py`.

## Wymiary i miejsca (Blender: x w prawo, y w głąb; brama ku −y)
Obrys murów z wieżami: x −156…155, y −188…204 (z kolcami za donżonem do 227, z drogą przed bramą od −220). To **ok. 311 × 392 st.**,
dłużej niż zlecone 340: trzy place po 70 st. i taras Elity r 25 krócej się nie mieszczą.

| miejsce | środek (x, y) | wolna, równa podłoga | promień okręgu |
|---|---|---|---|
| Droga przed bramą (door) | (0, −214) | | |
| Brama (gate) | (0, −173) | szer. 20 między ścianami (18 dla postaci), wys. 21 | |
| Dziedziniec 1 | (0, −121) | 100 × 70 (x −50…50, y −156…−86) | 35 |
| Przejście 1 → 2, środek | (0, −80) | szer. 20 | |
| Przejście 1 → 2, zachód | (−85, −80) | szer. 14 | |
| Dziedziniec 2 | (0, −37) | 80 × 74 (x −40…40, y −74…0), w środku palenisko r 9.2 w (0, −36) | 36 (pierścień 10…36) |
| Przejście 2 → 3, środek | (0, 7) | szer. 20, wys. 19 pod dachem | |
| Przejście 2 → 3, wschód | (84.5, 7) | szer. 14 | |
| Dziedziniec 3 | (0, 47.5) | 100 × 69 (x −50…50, y 13…82) | 34 |
| Schody | y 83…98 | szer. 44, 7 stopni po 1 (kolizja: pochylnia 26°) | |
| **Miejsce Elity** | **(0, 129), wys. 7** | taras r 31 | **25** |
| Boczne rampy | (±38.5, 129) | szer. 12, 17 st. długości, 22° | |

Za wymienionymi prostokątami też jest miejsce (dziedzińce mają od muru do muru 220–280 st.), tylko z rzeczami przy ścianach.

### Ustawienie w świecie (`rot = 180`, brama na południe)
Świat: `x = X + bx`, `z = Z − by`. Proponowane **X = −2360, Z = −2468, y = 18** (ląd `oldwood`: x −272, z −416, poziom `FORT_Y`):
lico bramy wypada wtedy na z lądu −230, gdzie kończy się droga 1. Współrzędne lądu do rekordu `party`:
```lua
courtyards = {
	{ x = -272, z = -295, r = 34, groups = 2 },
	{ x = -272, z = -379, r = 36, groups = 3 }, -- palenisko r 9.2 w środku: nikogo w r 11
	{ x = -272, z = -463, r = 34, groups = 3 },
},
elite = { kind = "necromancer", x = -272, z = -545 }, -- stoi na tarasie: poziom + 7
```

### Równy grunt (obrys, Blender)
Poziom 0 bez odchyłek (najwyżej ±0.2) w wielokącie: (−26, −222), (26, −222), (92, −190), (148, −130), (136, −80), (128, −36), (136, 7),
(160, 54), (156, 116), (112, 172), (56, 212), (−56, 212), (−112, 172), (−158, 114), (−160, 50), (−132, 7), (−124, −34), (−138, −80),
(−146, −122), (−98, −186). Kolce za donżonem (do y 227) mogą wejść w stok; grunt za y 205 może rosnąć. Najbliższe stoki w lądzie: poziom w
`oldwood` był 300 × 340 wokół (−272, −400), czyli za donżonem brakuje ok. 55 st. (z lądu −570…−625).
- **Teren pod tarasem Elity**: taras jest pełną bryłą modelu. Jeśli potwory biorą wysokość z terenu, dodać w `Data/Terrain` albo jako pad
  `{ x = 0, y = 129, rIn = 25, rOut = 29.5, h = 6.9, material = "Slate" }` (chowa się w bryle r 30.7); schody i rampy zostają na kolizji modelu.
- Materiał podłóg: ziemia (`Ground`/`Mud`), przy murach trawa i mech.

## Wstawienie do gry (jeden krok)
```
python3 art/zespol/swiat/twierdza-kultu/wstaw.py [--x -2360 --z -2468 --y 18]
```
Dopisuje cztery wpisy (`cult_fortress_gate/yard/ritual/keep`, rola `landmark`) do `Data/WorldModels` i do `tests/fixtures/preparedModels.luau`.
Rola `camp` nie pasuje: grupami rządzi rekord `party` terenu. Potem usunąć zastępczy krąg pali z `Logic/LandGenOldwood`.
Sprawdzone na próbnym połączeniu z `swiat/bor-zachod` (0885dc570): po wstawieniu `tests/worldmodels.spec` ma te same dwa błędy co przed nim
(`bat_cliffs`, `bear_hollow`: praca w toku na tamtej gałęzi), żadnego od twierdzy; równości gruntu pod nią test nie mierzy.

## Kolizje i światła
- Kolizje spisuje sam `build.py` (`SOLIDS`), proste kształty: mury jako pudełka 25–27 st., wieże jako walce, namioty i domy pełne, taras walec r 30.7.
  Sztandary, kolce na dachach, płyty, świece, grzyby, płomienie: bez kolizji. Domy są zamknięte (bez wnętrz), na mury i wieże się nie wchodzi.
- `tests/world_cult_fortress.spec.luau` (działa bez ustawienia): budżety; przejście droga → brama → trzy place → schody → Elita w pasie 16 st.;
  boczne przejścia i rampy; wolne place; **mury trzymają skaczącego gracza (skok 7.6), a nigdzie nie da się utknąć**.
- Światła (15, zasięg najwyżej 60): brama 2, dziedziniec 1: 3, rytuał 4, donżon 6. Reszta świeci Neonem. Najmniej ważne przy oszczędzaniu:
  przejście (0, −88, 13), kosze (±62, 22), Oko (0, y 145, 95).
- Efekty: ogień fioletowy (0, −36, 2), dym z kuźni (103.6, 51.2, 36).

## Materiały
`baz*` Basalt; `plyta*`, `wegiel` Slate; `czarne*`, `rzezba*`, `ciern*` Wood; `deski*` WoodPlanks; `dach_*` RoofShingles; `plotno*`, `sztandar*`, `znak`,
`sznur` Fabric; `sloma*` Grass; `metal*` Metal; `ziemia` Ground; `kosc`, `mrok`, `wosk` SmoothPlastic; `ogien*`, `oko`, `okno*`, `krag` Neon.

## Słabe strony (uczciwie)
- Nie oglądane w Studio: kolory Neonu, mgła Boru i drżenie cienkich płyt (0.05–0.1 st. nad ziemią) sprawdzić po imporcie.
- Wieże na murach są jednego rodzaju (różnią się wysokością, dachem i przechyłem).
- Dziedziniec 3 jest najspokojniejszy z trzech; w środku celowo pusty.
- Kolumny pod palisadą są w kolizji jednym prostym pudełkiem: między słupami postać staje do ok. 1.5 st. przed skałą.
- Kły czaszki schodzą w przejściu do 14 st.: nad głową gracza, ale kamera może przez nie przejść.

## docs (PROGRESS / SESJE)
- 2026-12-25 swiat: Twierdza Kultu v01 (Blender, 4 pliki, 69 621 trójkątów, 311 × 392 st., brama z czaszką bestii, trzy dziedzińce, taras Elity,
  donżon 201 st.), montaż `art/zespol/swiat/twierdza-kultu/v01_montaz.png`.
