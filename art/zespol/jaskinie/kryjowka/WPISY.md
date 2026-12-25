# Wpisy do plików wspólnych: jaskinie.kryjowka v02 (meadows_hideout)

## Pliki
- `build.py` buduje 31 GLB `cave_smugglers_<co>_01.glb` (`python3 build.py [nazwa…]`), `place.py view.json` liczy z eksportu `place.json`
  (114 ustawień, 25 świateł), `light.json` = proponowane światło i kolory terenu.
- Skały wspólne (zestaw v2): `place.json` wskazuje `art/zespol/jaskinie/skaly/*.glb` (pliki agenta `skaly`, niecommitowane tutaj). Kolor idzie z pola
  `paint` (paleta `granat`: skala #4C566A Slate, ciemna #262C3A Basalt, nalot #66728A Slate). Wymaga `caveview.py` z obsługą `paint`.
- **Podgląd latarni:** GLB mają kolor #FFB35C i emisję 0,55, a `caveview.py` podnosi każdą emisję do min. 1,5 (stąd biel w v01). Rendery v02 są z kopii
  `caveview.py`, w której `e = siła × max(kolor emisji)` i `emit = min(e, 4)`; tę poprawkę trzeba wnieść do wspólnego pliku. W grze: zwykły Neon #FFB35C,
  ogień w koszach Neon #FF7A2E.

## Co zastępuje
- Usunąć z `CaveDress/Smugglers`: `Lookout`, `LookoutLantern`, `Jetty`, `Contraband_*`, `Sinkhole`, `CouncilTable`, `BoarStakes`, `LookoutRail`,
  `CouncilLantern`, `ChiefLoot_*`, `ChiefChandelier`, `BoarPen`, `PenLantern`.
- Zostają: `SmugglersDoorway`, `StreamPlank` (kładka w przejściu do zagrody), `OreVeins`, `RoomTorch_5`.
- Zachować „życie” z kodu (`drips`, `dustBeam`, `perch`).
- **Sekret z W21** (otwarta księga z pieczęcią mrozu, płatek i cierń) jest teraz osobnym modelem `ledger`: leży na stole rady pod galerią (stół 178°),
  [-50,9; 3,3; 57,7]. Jest jeden na całą jaskinię; drugi stół (10°) księgi nie ma. Bez kolizji.

## `tests/fixtures/caveShapes.luau` (świadoma zmiana kształtu)
- Zmieniony jest tylko wpis `byMap.meadows_hideout` w `CaveShapes` (basen i zatoka w sali 2, alkowa herszta, więcej stalaktytów, błoto i łupek w
  podłogach). Zamrożone punkty tej mapy trzeba przeliczyć: **`lune run tools/maps/fixture_caveshapes.luau`**, raz, po scaleniu wszystkich jaskiń
  (gałęzie zmieniałyby ten sam plik, dlatego go tu nie ma).
- Bez tego `tests/run.luau cave`: 58 przechodzi, 1 pada („matches the frozen shapes”). Sprawdzone z przeliczonym plikiem: 59 przechodzi, 0 pada,
  a zmienia się w nim wyłącznie `meadows_hideout`.
- Potwory, przejścia i punkty odrodzenia bez zmian; jedna żyła miedzi w sali 4 przesunęła się o 2 studia.

## `Data/Maps.luau`, preset `caveSmugglers`
ambient #56647C, outdoorAmbient #4A5468, fogColor #121A2B, fogEnd 420, atmosphere { density .34, haze .2, color #16213A, decay #0B111E },
tint #F2EADF, saturation .04. Kolory terenu mapy: Rock #4A566C, Slate #3F4A60, Ground #5A4E43, Mud #3E342B, Salt #3A4048.

## Kolizje
- Pełne: pale, palisada, skrzynie, beczki, skały, podesty niższe niż 3 studia. Bez kolizji: `bridge`, `hub`, `garland`, `hang`, `moon`, `chandelier`, `ledger`, wszystkie
  żagle, liny i sieci. Galerie (`gallery_*`) z kolizją tylko na słupach i schodach do poziomu 10; mosty są dekoracją.
- `floor`, `runner`, `rug`: płaskie do 0,3 studa, bez kolizji. Łódź i basen: gracz może wejść do wody (dno 2,5–3 studia pod lustrem).

## Ryzyka
- Snop księżyca (`moon`, siatka `ksiezyc__Neon`) ma w GLB krycie 1,4 %; importer kolor weźmie, przezroczystość trzeba ustawić ręcznie
  (Transparency ok. 0,93–0,96) i wyłączyć CastShadow.
- Budżet: 492 ustawione siatki (340 modele + 152 skały; v01: 742), 135 899 trójkątów ustawionych (w tym skały 51 479), 56 578 unikalnych; najwięcej 8 siatek na model.

## Zmiany v01 → v02
- Proporczyki usunięte; na linach i mostach wiszą sieci, worki i zwój liny (len #94805C, granat #24345A). Daszek budki, baldachim, żagle, markizy i dachy: jedno
  łatane płótno #5A5046, bez pasów. Sztandary: granat i zgaszone wino, bez złotych i kremowych pól.
- Latarnie: 3 pod budką (było 6), 2 na most (było 5), 3 na linę (było 7), 4 na żyrandolu (było 8), mniej na galeriach i przy boksach.
- Baldachim tronu niżej o 2,7 studa i cały pod stropem; lampa przy mapie odsunięta od sztandaru.

## Po zrzutach z gry (R05, gałąź `kryjowka-gra`)
- **Sala 5**: nowy model `boarhouse` (dom szampionów, 76 × 20 st.) naprzeciw wejścia: szczyt z czaszką odyńca nad zakratowaną bramą i dwa skrzydła
  boksów pod strzechą; zastępuje oba `stable`. Nowy `pit` w środku: krąg z zagłębionych bali, wdeptana słoma, deski, palik z łańcuchem; wszystko
  ≤ 0,5 st., bez kolizji. Druga lina `garland` wzdłuż prawej ściany (nie wisi przed czaszką).
- **Liny**: każdy koniec `garland` jest owinięty wokół kawałka masztu wbitego w strop (do z = 31), ze zwisającym końcem. `hang`: rozpora przywiązana
  do lin, liny do z = 31. `hub`: liny do z = 41. `moon`: korzenie wyrastają ze skały wokół dziury. Stalaktyty 1,5 st. głębiej (`DEEP`).
- `cavehang` zgłasza jeszcze cztery `bridge`: to mosty przywiązane do budki `hub` i galerii, nie do stropu.
- **Pomost** `dock`: pokład nabrzeża, pomostu i podestu żurawia z kolizją na 0,95 st. (`BOXES` w `cave_models.py`); testy dróg przechodzą.
- Mniej siatek: połączone kolory w `cargo`, `garland`, `bridge`, `bar`, `rack`, `crane`, `hub`, `gate`, `table`, `mapwall`; zdjęte dwa stosy
  `cargo_01` schowane w skale (sale 3 i 4), po jednym gruzie, stalaktycie i kolumnie. `fine`: liny, stalaktyty, `hang`, dywany, `pit`, `floor`, gruz.
- **Do importu od nowa**: `do_importu/cave_pack_smugglers_01.glb`.

## Po uwagach krytyka (R05, druga poprawka)
- **Sala 2, suchy dok**: nowy model `repair` (skala 1,22): lugier na kozłach, dziura w burcie z żebrami i dwiema jasnymi deskami, ładunek pod plandeką na
  pokładzie, maszt z owiniętym żaglem położony wzdłuż burty, dwie własne latarnie. Zastępuje `cargo_02` (318°) i `cargo_01` (14°) oraz skały 300° i 326°.
  Stoi po lewej stronie przejścia do herszta: rdzeń walki tej sali ma 47,7 st. promienia, a w osi jest samo przejście, więc na środku kadru nie może nic stać.
- **`CaveShapes`**: płytka nisza (`rect`, 306°) w północno-wschodniej ścianie sali 2, żeby łódź zmieściła się poza rdzeniem; `tests/fixtures/caveShapes.luau`
  przeliczony (zmienia się tylko `meadows_hideout`). Nisza dostaje własne miękkie światło.
- **`garland`**: maszt krótszy od dołu o 0,6 st., dwa zwoje zamiast trzech, nad nimi skalny kołnierz (`skala__Slate`) od 20,85 st. aż w strop.
- **Sala 4**: `runner` ma 62 st. i leży od wejścia (138°) do stopni tronu. **Sala 5**: `kosc` #7E7462 (było #CFC6AE), czaszka na tablicy w kolorze plandeki,
  lampa trybun odsunięta od tablicy.
- **Budżet**: 421 siatek, bez `fine` 326. Połączone kolory w `loot`, `bar`, `gallery_01`, `bridge`, `bell`, `frame`, `mapwall`, `table`, `stand`; liny, obręcze
  i skrzynie bez ukrytych ścian. Mosty nie są `fine`.
- **Do importu od nowa**: `do_importu/cave_pack_smugglers_01.glb`.

## Druga strona sal (R09, gałąź `kryjowka-r09`)
- **Sala 1, wyjście:** nowy model `exitgate` w osi portalu wyjścia (-284.85, 0; obrót 90): odwrócona łódź na palach jako dach bramy (22 × 17,8 st. w świetle),
  otwarte wrota, tarcza z hakiem, sieć, wiosła, skrzynie. Zastępuje klocki generatora `SmugglersDoorway` (goła rama ze znakiem X; dopisane do listy w
  `cave_models.py`) i skały 150°. `deska*` tego modelu jest w `BOTH_SIDES` (`sort_imports.luau`).
- **Sala 5:** nowy model `tribune` (ławy po łuku, loża kapitana, daszki z żagla) przy 49° (skala 1,1) i 199°; zastępuje dwa płotki, wóz z sianem i skały 45° i 168°.
- **Światła sali 5:** pięć; dwa ze skrzydeł domu dzików przeszły na trybuny, pochodnia generatora `RoomTorch_5` zdjęta.
- **Oszczędności:** `column_02`, `buttress_02`, `hang_02` zamienione na bliźniaki używane w tej jaskini.
- **Budżet:** 427 siatek, 332 bez `fine`, 59 697 trójkątów unikalnych. **Do importu od nowa:** `cave_pack_smugglers_01.glb`.
