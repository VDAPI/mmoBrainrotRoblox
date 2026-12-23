# Modele przygotowane, czekają na ocenę (gałąź `przygotowane/razem`)

Dwadzieścia modeli jest w całości podpiętych w kodzie (teren, drogi, grupy, kolizja, testy), ale do gry wchodzą dopiero
po ocenie właściciela. Gałąź łączy `przygotowane/laki`, `borpust`, `szczyty` i `skroty`; każdy model ma swój commit.
Pliki GLB leżą w `art/zespol/swiat/<nazwa>/import/`. Póki pliku nie ma w Studio, stoją budowle z generatora, ale zmiany
terenu, dróg i łowisk działają od razu po wejściu gałęzi na `main`.

| Nazwa (folder) | Model | Id w `Data/WorldModels` | Commit | Gdzie | Od czego zależy i co zmienia | Stan |
|---|---|---|---|---|---|---|
| `wilcze-legowisko` | `world_wolf_den_01` | `wolf_den` | `c124df40` | Łąki | relief gruntu (af713bb3); miejsce `wolfTor`, ścięty pagórek, `MeadowsGen/Grounds` (ścieżka watahy), dom watahy w `MeadowsGrounds`, `tests/meadowsgrounds` | czeka |
| `matecznik-niedzwiedzi` | `world_bear_ravine_01` | `bear_ravine` | `9a3c793a` | Łąki | relief (af713bb3); punkt odrodzenia (590, 284), bród, dom niedźwiedzi; kontrakty `bearridge` | czeka |
| `ropuszy-mokradel` | `world_toad_mire_01` | `toad_mire` | `5c253e58` | Łąki | relief (af713bb3); miejsce `toadHall`, wskazówka i tekst (pl, en) w `side_venom`, `QuestPlaces`, `tests/questplace`; kontrakt `toadmire` | czeka |
| `krucze-pole` | `world_crow_field_01` | `crow_field` | `e912e3b0` | Łąki | relief (af713bb3); miejsce `crowOak`, dom wron | czeka |
| `debowy-las` | `world_old_oakwood_01` | `old_oakwood` | `f7ad86b3` | Łąki | relief (af713bb3); miejsce `wallow`, dróżka od leśnej ścieżki, dom dzików | czeka |
| `polana-krolikow` | `world_rabbit_glade_01` | `rabbit_glade` | `7b59a6cb` | Łąki | relief (af713bb3); miejsce `rabbitHill`, dom królików; kontrakty `rabbitfields` | czeka |
| `klify-nietoperzy` | `world_bat_cliffs_01` | `bat_cliffs` | `86049610` | Bór | wspólna baza (b6bcf9ed); źródło Czarnego Strumienia, odnoga drogi, suma węzłów i wysokości w `tests/duskwood` | czeka |
| `gawra-czarnych` | `world_bear_hollow_01` | `bear_hollow` | `63e5dc27` | Bór | wspólna baza (b6bcf9ed); dno wąwozu, `DuskwoodGen/Hollow`, suma węzłów w `tests/duskwood` | czeka |
| `zgnily-gaj` | `world_rotting_grove_01` | `rotting_grove` | `2c46b57a` | Bór | wspólna baza (b6bcf9ed); ścieżka omijająca krater, `DuskwoodGen/Heart`, suma węzłów w `tests/duskwood` | czeka |
| `gniazda-skorpionow` | `world_scorpion_nests_01` | `scorpion_nests` | `56bddf6b` | Pustkowia | wspólna baza (b6bcf9ed); dolina wydm, odnoga drogi, `roll = 42` wydm w `Data/Areas/ashen`, liczby w `tests/ashen` | czeka |
| `leze-bazyliszka` | `world_basilisk_lair_01` | `basilisk_lair` | `7b374add` | Pustkowia | wspólna baza (b6bcf9ed); przesunięte `basiliskDen` i kotwica `ash_basilisk_den`, lustro (`QuestAnchorController`) | czeka |
| `rowniny-salamander` | `world_salamander_springs_01` | `salamander_springs` | `ec17ea89` | Pustkowia | wspólna baza (b6bcf9ed); miejsce `salamanderSprings`, odnoga drogi, sumy w `tests/ashen` | czeka |
| `jaskinie-yeti` | `world_yeti_caves_01` | `yeti_caves` | `c16243bc` | Szczyty | kolizja piętrami (7d3fae8d, ae1b63ec, aff36301); przesunięte `yetiDen`, sumy w `tests/frostpeak`; kontrakty `slopes` | czeka |
| `dolina-wilkow` | `world_ice_wolf_valley_01` | `ice_wolf_valley` | `54f097c6` | Szczyty | kolizja piętrami (jw.); miejsce `iceWolfValley`, sumy w `tests/frostpeak`; kontrakty `valley` | czeka |
| `twierdza-olbrzymow` | `world_giants_hold_01` | `giants_hold` | `75f596ea` | Szczyty | kolizja piętrami (jw.); przesunięte `thrones` (cel `side_fp_thrones`), `Ambience`, `tests/sidequests`, `tests/questplace`; kontrakty `pass` | czeka |
| `krysztaly-jeziora` | `world_crystal_heart_01` | `crystal_heart` | `f93f06e9` | Szczyty | kolizja piętrami (jw.); kotwica `crystal_garden`, rampa na lód, `tests/questplace`, sumy w `tests/frostpeak`; kontrakty `lake` | czeka |
| `wiszacy-most` | `world_hanging_bridge_01` | `hanging_bridge` | `a4b2da0e` | Bór/Pustkowia | a525483e, 642de1d3; tarasy ±44 na `wiszacy_most` (`Data/Terrain/Passes`), `WayDangers` | czeka |
| `kryjowka-przemytnikow` | `world_smuggler_den_01` | `smuggler_den` | `7f90c8c2` | tunel Łąki/Bór | a525483e; hala r 45 i laguna r 22 w `Data/Terrain/Tunnels` | czeka |
| `stara-sztolnia` | `world_old_adit_01` | `old_adit` | `7f14f52f` | tunel Łąki/Pustkowia | a525483e; hala r 42 i szyb (`Hall.shafts`) w `Data/Terrain/Tunnels`, dwie pułapki | czeka |
| `wies-mlynska` | `world_mill_village_01` | `mill_village` | `9fce61c8` | Dolina Młyńska | a04e9da7 (koła), 11a89685 (`keep`), a525483e (`replacesBuilds` na ziemi) | czeka |

Commity bez modelu to wspólna baza: zostają, nawet gdy odpada model, który z nich korzysta. Od modelu do modelu nie ma
zależności, poza sumami w testach (niżej).

## Jak wydać po ocenie

1. Odrzucone modele wypisać (następny punkt), każdy osobno.
2. Przyjęte przenieść jednym poleceniem:
   `python3 tools/swiat/wydaj_przygotowane.py krucze-pole wiszacy-most` (albo `--wszystkie`).
   Skrypt przenosi GLB z `import/` do `do_importu/`, dopisuje ich opis na końcu `do_importu/CO-WGRAC.txt`, zdejmuje
   `prepared = true` z wpisu w `Data/WorldModels` i zmienia stan w tabeli na „wydany”.
3. `lune run tests/run.luau worldmodels`, commit, `git merge main` w tej gałęzi, pełne testy, wypchnięcie na `main`.
4. Właściciel wgrywa pliki z `do_importu/` (Import 3D, potem `tools/studio/sort_imports.luau`).

Model, który jeszcze czeka, może wejść na `main` razem z resztą: bez GLB w `do_importu/` nikt go nie wgra. Teren i drogi
zmienią się jednak już wtedy, więc lepiej poczekać albo go wypisać.

## Jak wypisać jeden model

1. Czyste drzewo robocze na `przygotowane/razem`, model jeszcze nie wydany.
2. `python3 tools/swiat/usun_przygotowane.py <nazwa>`: cofa commit modelu, wycina jego części między znacznikami
   `prepared: <nazwa>` i `(end <nazwa>)` i usuwa wiersz z tej tabeli. Nic nie commituje.
3. Pliki, które skrypt wypisał jako konflikt, rozstrzygnąć ręcznie: zostaje wersja gałęzi bez linii tego modelu. To sumy
   i liczby w `tests/ashen`, `tests/duskwood`, `tests/frostpeak`: wartość podaje test po uruchomieniu, bo sumy liczą
   wszystkie modele krainy razem. W `Data/Areas/frostpeak` zostają wpisy pozostałych modeli.
4. Odświeżyć dane narzędziami, w tej kolejności: `python3 tools/arrivals_apply.py`, `lune run tools/contracts_gen.luau`,
   `lune run tools/quest_budget.luau`, `bash scripts/wikidump.sh`.
5. Testy: `lune run tests/run.luau worldmodels world_ ashen duskwood frostpeak questplace contracts areaarrival`, potem
   pełny zestaw. Commit „swiat (prepared): bez <nazwa>”.
6. Jeśli kontrakt łowiska skoczy o połowę lub więcej: krąg modelu (`avoid`) przelosował grupy. Udział potworów przywraca
   `roll` łowiska w `Data/Areas`, nie ręczna zmiana liczby.

## Co sprawdza grunt pod obozami

`tests/worldmodels.spec` liczy grunt tak, jak rysuje go serwer (`tests/DrawnGround`: pady, relief modelu, dziury): nic, co
stoi na ziemi, nie wisi wyżej niż 1,5 studa; grunt nie wchodzi w ściany wyżej niż 4 (poza promieniem `flat`, gdzie skała
stoi w zboczu); wejście od placu do bramy trzyma poziom do 1 studa. Test sprawdza też 12 obozów przesuniętych o 40 studów
albo bez padów i musi tam znaleźć błąd (`tests/fixtures/preparedModels`, pole `bad`).

## Koszt (kolizja i siatki względem `main`)

| Kraina | Kolizje na `main` | Dochodzi | Siatki dochodzą | Światła dochodzą |
|---|---|---|---|---|
| Szepczące Łąki (z tunelami i Doliną Młyńską) | 734 | 3161 | 485 | 69 |
| Mroczna Puszcza (z Wiszącym Mostem) | 864 | 2055 | 161 | 38 |
| Spalone Pustkowia | 1096 | 1429 | 128 | 37 |
| Lodowe Szczyty | 928 | 2218 | 147 | 25 |

Kolizje to nieruchome, niewidzialne części, wczytywane razem z modelem (strumieniowanie). Każdy model ma poniżej 30 tys.
trójkątów. Najwięcej przybywa na Łąkach.
