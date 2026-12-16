# Elementy mapy z Blendera (2026-12-08)

Model, który leży w `ReplicatedStorage.Assets.Kit.<folder>.<nazwa>`, sam zastępuje klocki generatora. Folder to
pierwszy człon nazwy (`common_barrel_01` → `Kit.common`). Wpisy są w `src/shared/Data/Kit.luau`, a wywołania
`bp:beginProp` / `bp:beginKit` w generatorach. Gdy modelu brak, zostają klocki, a Output pokazuje jedno ostrzeżenie
`[Kit] no model ...`.

Każdy model jest skalowany do rozmiaru generatora (`fit`: wysokość albo najszerszy bok w poziomie). Proporcje mają
więc znaczenie, a skala bezwzględna nie. Punkt odniesienia to środek dolnej krawędzi bryły modelu (pivot liczy gra).
Kolizję zostawiają niewidzialne klocki. Model nie potrzebuje kolizji ani skryptów. Ogień i światło latarni robi gra
(niewidzialny klocek efektu zostaje w miejscu płomienia), więc model ma tylko żar, polana i szkło latarni.

| Nazwa | Gdzie | Fit | Rozmiar generatora | Kierunek i kształt |
|---|---|---|---|---|
| `common_campfire_01`, `_02` | ogniska w obozach (wszystkie regiony) | szerokość | krąg kamieni Ø 4,7 | losowy obrót; kamienie w kręgu, polana w środku |
| `common_lantern_01` | latarnie na słupie (obozy, wieże, drogi Łąk) | wysokość | słup 6 | słup w środku, ramię do **+X** z latarnią na końcu (ok. 1,5 od słupa przy wysokości 6); wgrany model ma ramię do −X, gniazdo `prop:lantern` obraca go o 180° (2026-12-08) |
| `common_barrel_01`, `_02` | beczki (wieś, obozy, kopalnie, kuźnia) | wysokość | 2,2 (średnica ok. 1,9) | losowy obrót, stoi pionowo |
| `common_crate_01`, `_02` | skrzynie (wieś, Popieliska, Mroczna Puszcza) | wysokość | sześcian, bok 1 (skala z boku skrzyni) | losowy obrót |
| `common_tent_01` | namioty obozu bandytów (Łąki) | wysokość | kalenica 4,75, długość 8,6, szerokość ok. 7 | kalenica wzdłuż **X**, wejście z boku ±X; linki z kołkami do ±6,5 na X |
| `common_fencerail_01`, `common_fencepicket_01`, `common_fencewattle_01` | płoty (wieś, ogrody, pastwiska) | wysokość | 3,8 (słupek 1 w ziemi + 2,8 nad ziemią) | przęsło wzdłuż **X**, słupek na końcu −X (środek −2,5), żerdzie do +2,7; rozciągane do przęsła 4–8 |
| `common_fencepost_01` | ostatni słupek płotu | wysokość | 3,8 | sam słupek |
| `common_gravestone_01`, `_02`, `common_gravestele_01`, `common_gravewood_01` | groby na cmentarzu miasta | wysokość | 3 (drewniany 2,6) | znak na tylnym końcu (**+Y** w Blenderze = −Z w grze), kopczyk ziemi do −Y; środek bryły 1,25 przed kamieniem |
| `city_questboard_01` | tablica zadań w mieście | wysokość | 8,3 | front (karteczki, latarnia po prawej z przodu) do **+Y** w Blenderze = −Z w grze |
| `common_brazier_01`, `_02` | kosz ogniowy na słupku (arena), trójnóg (Mroźny Szczyt) | wysokość | 1,9 / 3,7 | płomień robi gra |
| `city_wall_01` | odcinek muru miasta | wysokość | od ziemi do blanków (mur 16 + blanki), grubość 6 | mur wzdłuż **X**, zewnętrzna strona do **−Z**; rozciągany 0,6–1,6× na długość odcinka |
| `city_tower_01` | okrągła wieża muru | wysokość | Ø 15, ok. 6 wyżej niż mur | symetryczna |
| `city_gate_01` | brama miasta | szerokość | 34 = przejazd 14 + 2 wieże po 10, głębokość 12 | wieże na ±X, przejazd w środku na wylot przez Z, zewnątrz **−Z**; podłoga przejazdu, krata i pochodnie zostają z gry; chorągiew nad wewnętrznym wylotem (pręt, rozcięty dół, mosiężny romb) jest w modelu |
| `city_greatforge_01` | Kuźnia pod Górą (`kuznia`, -196, 80, rot 0, schody na Ulicę Popielną) | brak: skala 1:1 z bryły Blendera | 96 × 110 × 89 | front do **−Y** w Blenderze; całość z `Data/Town/models.luau` + `Data/Town/Models/` (generowane `tools/kit/town_models.py`) |
| `city_barracks_01` | Dziedziniec Żelaznej Przysięgi z placem (`donzon`, -176, -212, rot 180, schody na południe do górnego miasta) | brak: 1:1 | 92 × 140 × 40 | jak wyżej; zastępuje wzgórze zamkowe |
| `city_champions_01` | Plac Czempionów (`placCzempionow`, 144, -252, rot 180, schody i tablice Galerii Sław na południe do Ristalle) | brak: bryła już w studach (gra bierze v04 ze skalą 0,65) | 48 × 57 × 31 | jak wyżej; zastępuje dwie Galerie Sław generatora (`props`) |
| `city_champion_warrior`, `_mage`, `_hunter`, `_cleric` | posągi czempionów z brązu na cokołach placu (po klasie mistrza) | wysokość | 8–11 | stopy w (0, 0, 0), twarz do **−Y**; stawia je `World/ChampionSquare` |

Eksport: GLB jak dotąd (`do_wgrania\mapa\<nazwa>.glb`). Import 3D nazywa korzeń „Scene”, więc model musi mieć znacznik
`<nazwa>__ref` (jak stroje), po którym `tools/studio/sort_imports.luau` go rozpozna. Dla `common_*` i `city_*`
sortowanie musi kłaść model do `Assets.Kit.<folder>`.

## Całe budynki (2026-12-16)

Kuźnia i koszary to całe budynki z terenem, nie klocki generatora. `Data/Town/models.luau` stawia model (punkt
początku układu Blendera na mapie, `y` = wysokość z = 0, `rot` jak w mieście, skala 1:1) i mówi, co z planu miasta
znika (domy, ogrody, ulice, rampa i mury zamku). `python3 tools/kit/town_models.py --forge <art> --barracks <art>
--glb <out>` czyta `build.py` i `v04.glb` każdego modelu i pisze `Data/Town/Models/<nazwa>.luau` (siatka gruntu,
obrys, kolizja: klocki, kliny schodów, walce; światła, stanowiska NPC, tabliczka, punkt dojścia, kolory, siatki do
ukrycia) oraz GLB do wgrania: ze znacznikiem `<nazwa>__ref` i ścianami kuźni nad halą rozciętymi na `kuznia_dach_*`
(chowa je `TownInteriorController`, gdy gracz stoi w strefie `interior`). Teren miasta przejmuje siatkę modelu
(`Logic/TownModels.ground`, przejście `blend`), a własny grunt modelu (trawa, ziemia) jest ukryty. Bez modelu w
`Assets.Kit.city` zostaje stary budynek generatora na tym samym miejscu.

Plac Czempionów (`--square <art/zespol/pvp/plac>`, gałąź plac-v2) idzie przez `build_game.py`: cięcie v04 do gry bez
miasteczka i dziedzińca, z mniejszą liczbą ścianek i zdecymowanymi dużymi siatkami (≈42 tys. trójkątów, posąg ≈4,5
tys.), tablice Galerii Sław jako stele przy schodach. Dane mają dodatkowe pole `fame` (tablice, cokoły, tabliczki,
posągi); `World/ChampionSquare` kładzie na nich tablice i tabliczki z tagami starych galerii (ArenaService,
TourneyService i kontrolery piszą je jak dotąd) i posąg klasy mistrza na każdym cokole.
