# Wpisy do plików wspólnych: swiat.cytadela-lawy v01

Cytadela Lawy (`ashen_lavacitadel`, Pustkowia / ląd `emberlands`, 62–68): teren drużynowy dla 2–4 graczy, 2026-12-25.
Modele są zarejestrowane w `tools/kit/world_models.py` (kolizje, światła, kolory, dane w `Data/WorldModels/Models`),
ale **nie są postawione w świecie**: robi to jeden skrypt (niżej), gdy na gałęzi jest ląd `emberlands`.

## Co to jest
- **Brama** (z południa): dwaj bazaltowi olbrzymi po pas w skale (zachodni ukruszony, z jednym okiem), w piersiach kraty paleniska,
  z których lawa spływa do mis; w dłoniach trzymają pęknięte nadproże, nad nim ząb wulkanu z lawą do 97 st. Podniesiona krata, żelazne skrzydła.
- **Dziedziniec 1, plac zbiórki**: krąg do walki z żelaznych płyt; na zachodzie trzy chaty ze skór na kłach, ognisko, bębny wojenne; na wschodzie
  zagroda z żelaznych prętów z jamą, balista, pieńki ćwiczebne, basen do hartowania; rynna z lawą pod murem.
- **Dziedziniec 2, kuźnia**: olbrzymie kowadło z rozżarzoną klingą i opartym młotem, palenisko z okapem i dwoma kominami, formy, sztaby;
  naprzeciw tygiel wielkości chaty, z którego leje się metal, piec szybowy i nieskończony golem z ręką obok. Środek pusty, w posadzce żar.
- **Dziedziniec 3, straż golemów**: trzy uśpione golemy na cokołach, czwarty siedzi; dom wodza z dachem z żelaznych łusek; dwie rynny z lawą.
- **Miejsce Elity**: taras na wysokości 7 przed paszczą donżonu, szerokie schody z pylonami ognia i dwie boczne rampy.
- **Donżon-piec**: twarz orka z płonącą paszczą, kłami, oczami i rogatym hełmem, z boków lawospady, trzy kominy do 186 st.
- Wieże czterech rodzajów: komin (2), graniasta baszta (2), kieł z bazaltu z lawą (2), okrągła strażnica z dachem ze skór (2). Mury przechodzą
  miejscami w naturalne bazaltowe słupy.
- Znak jest wymyślony (dwa gięte kły wokół żaru). Bez liter, krzyży, szubienic, run i krwi.

## Pliki
| plik | trójkąty | siatki | największa | światła | kolizje |
|---|---|---|---|---|---|
| `v01_gate.glb` = `world_lava_citadel_gate_01` | 5 926 | 21 | 1 078 | 4 | 17 |
| `v01_yard.glb` = `world_lava_citadel_yard_01` | 11 846 | 26 | 1 996 | 3 | 49 |
| `v01_forge.glb` = `world_lava_citadel_forge_01` | 10 002 | 26 | 1 758 | 2 | 46 |
| `v01_keep.glb` = `world_lava_citadel_keep_01` | 16 135 | 24 | 2 514 | 6 | 66 |
Razem **43 909 trójkątów**.
Wszystkie cztery mają **jeden początek (0, 0, 0)**: oś wjazdu, poziom dziedzińców; Y w górę w GLB, 1 j. = 1 stud.
Budowa: `/tmp/bpyenv/bin/python build.py` (GLB + rendery), potem
`tools/kit/world_models.py --art art/zespol/swiat --glb art/zespol/swiat/do_importu world_lava_citadel_{gate,yard,forge,keep}_01`, potem `stylua` na danych.
`strony/strony.py`: 0 trójkątów do odwrócenia. `sprawdz_belki.py` wypisuje tylko płaskie, otwarte kawałki (znak, tafle lawy, pęknięcia): ich
normalne sprawdzone osobno, patrzą na gracza.

## Wymiary i miejsca (Blender: x w prawo, y w głąb; brama ku −y) — jak w twierdza-kultu
| miejsce | środek (x, y) | wolne |
|---|---|---|
| Brama | (0, −173) | szer. 24, wys. 25 |
| Dziedziniec 1 | (0, −121) | r 32, cały |
| Przejście 1 → 2 | (0, −80); zachód (−85, −80) | szer. 30; 20 |
| Dziedziniec 2 | (0, −37) | r 36, cały (nic w środku) |
| Przejście 2 → 3 | (0, 7); wschód (84.5, 7) | szer. 30; 20 |
| Dziedziniec 3 | (0, 47) | r 34, cały |
| Schody | y 83…98 | szer. 44, 7 stopni po 1 (kolizja: pochylnia) |
| **Miejsce Elity** | **(0, 129), wys. 7** | r 25; taras r 31, przód wolny |
| Boczne rampy | (±38.5, 129) | szer. 12 |
| Kraty nad lawą | 10 miejsc (`tests/world_lava_citadel.spec`, `GRATES`) | po 17–18 czystego przejścia, środkowa 44 |

Świat (`rot = 180`): `x = X + bx`, `z = Z − by`; początek **(3560, −2470), y 24**. Lico wałów bramy z −2288, dłonie olbrzymów i misy do z −2270.
Dziedzińce: z −2349, −2433, −2517; Elita z −2599, poziom + 7. Obrys modelu x −156…155, y −224…221 (ze sztandarami i drogą).
Równy grunt: ten sam wielokąt co w `twierdza-kultu/WPISY.md`; słupy za donżonem (do y 221) mogą wejść w stok.

## Rynny z lawą
Rynna to kamienny próg 2.2 st. z lawą na 1.3 (kolizja: pełne pudełko; można na nią wskoczyć i przejść, **nie zadaje obrażeń**). Nad każdą drogą jest
**płaska krata** równo z ziemią (0.4 st., bez własnej kolizji): grunt pod nią zostaje na poziomie 0, więc potwory po niej chodzą.
Nie robić w terenie wgłębień pod rynny.

## Wstawienie do gry (jeden krok)
```
python3 art/zespol/swiat/cytadela-lawy/wstaw.py [--x 3560 --z -2470 --y 24]
```
Dopisuje cztery wpisy (`lava_citadel_gate/yard/forge/keep`, rola `landmark`, `sites = { "lavaCitadel" }`, `throughRoad = 1`, pad pod tarasem Elity)
do `Data/WorldModels` i do `tests/fixtures/preparedModels.luau`. Potem usunąć zastępczy obiekt z generatora lądu, jeśli tam jest.
Teren potrzebuje `party.elite.floor = poziom + 7`.

## Kolizje i światła
- Kolizje spisuje sam `build.py` (`SOLIDS`): mury i domy jako pudełka, wieże jako walce; sztandary, kosze na murach, płyty, kły na murach bez kolizji.
- `tests/world_lava_citadel.spec.luau`: budżety, wejście 16 st. szerokie aż do Elity, boczne przejścia i rampy, wolne place i kraty, mury trzymają skaczącego gracza.
- Światła: 15, zasięg najwyżej 60 (brama 4, plac 3, kuźnia 2, donżon 6). Najmniej ważne: (0, −150, 14), (−50, −96, 7), ogień pylonów (±27.6, 90.5).
- Efekty: dym nad paleniskiem (−103, −41.5, 72) i nad najwyższym kominem (10, 193, 188).

## Materiały
`baz*` Basalt; `golem*`, `plyta*`, `zuzel` Slate; `zel*`, `stal` Metal; `rdza*` CorrodedMetal; `skora*`, `popiel*`, `znak`, `sznur` Fabric; `drewno*` Wood;
`kosc`, `mrok` SmoothPlastic; `lawa*`, `zar`, `okno` Neon.

## Słabe strony (uczciwie)
- Nie oglądane w Studio: Neon świeci tam mocniej niż w renderach, a lawy jest dużo; w razie czego przyciemnić `lawa2` i `okno`.
- Wschodnia połowa placu 1 (zagroda, balista) jest ciemna: stoi w cieniu muru, światło dają tylko basen i kosze.
- Trzy golemy w rzędzie mają tę samą pozę (różnią się młotem, światłem i brakiem ręki).
- Tył olbrzymów i zewnętrzna strona murów są proste.

## docs (PROGRESS / SESJE)
- 2026-12-25 swiat: Cytadela Lawy v01 (Blender, 4 pliki, 43 909 trójkątów, brama z dwoma olbrzymami, trzy dziedzińce, taras Elity, donżon-piec 186 st.),
  montaż `art/zespol/swiat/cytadela-lawy/v01_montaz.png`.
