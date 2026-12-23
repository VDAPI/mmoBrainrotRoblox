# Wpisy do plików wspólnych: jaskinie.kryjowka v01 (meadows_hideout)

## Pliki
- `build.py` buduje 30 GLB `cave_smugglers_<co>_01.glb` (`python3 build.py [nazwa…]`), `place.py view.json` liczy z eksportu `place.json`
  (113 ustawień, 24 światła), `light.json` = proponowane światło i kolory terenu.
- Skały wspólne: `place.json` wskazuje `art/zespol/jaskinie/skaly/*.glb` (pliki agenta `skaly`, niecommitowane tutaj). Na renderach mają
  paletę tej jaskini, której nie ma jeszcze w `palety.json`: **`granat`: skala #4C566A Slate, ciemna #262C3A Basalt, nalot #66728A Slate**.

## Co zastępuje
- Usunąć z `CaveDress/Smugglers`: `Lookout`, `LookoutLantern`, `Jetty`, `Contraband_*`, `Sinkhole`, `CouncilTable`, `BoarStakes`, `LookoutRail`,
  `CouncilLantern`, `ChiefLoot_*`, `ChiefChandelier`, `BoarPen`, `PenLantern`.
- Zostają: `SmugglersDoorway`, `StreamPlank` (kładka w przejściu do zagrody), `OreVeins`, `RoomTorch_5`.
- Zachować „życie” z kodu (`drips`, `dustBeam`, `perch`) oraz **sekret z W21 (otwarta księga z pieczęcią mrozu na stole rady)**: nowy stół
  (`table`) go nie ma, księgę trzeba dołożyć w grze. Stoły stoją w sali 3 pod kątami 10° i 178°.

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
- Pełne: pale, palisada, skrzynie, beczki, skały, podesty niższe niż 3 studia. Bez kolizji: `bridge`, `hub`, `garland`, `hang`, `moon`, `chandelier`, wszystkie
  żagle, liny i sieci. Galerie (`gallery_*`) z kolizją tylko na słupach i schodach do poziomu 10; mosty są dekoracją.
- `floor`, `runner`, `rug`: płaskie do 0,3 studa, bez kolizji. Łódź i basen: gracz może wejść do wody (dno 2,5–3 studia pod lustrem).

## Ryzyka
- Snop księżyca (`moon`, siatka `ksiezyc__Neon`) ma w GLB krycie 1,4 %; importer kolor weźmie, przezroczystość trzeba ustawić ręcznie
  (Transparency ok. 0,93–0,96) i wyłączyć CastShadow.
- Budżet jest na styk: 149 068 z 150 000 trójkątów ustawionych, 59 960 z 60 000 unikalnych (z tego ok. 60 tys. ustawionych to skały wspólne).
  Każda skała cięższa niż dziś przekroczy limit; najłatwiej zdjąć drugą `gallery_01` (170°).
