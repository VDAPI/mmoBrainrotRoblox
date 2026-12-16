# miasto.sukiennice: wpisy do plików wspólnych (nie edytowane, do przeniesienia)

Model: `build.py A` -> `vA01.glb` (24 986 trójkątów, 44 siatki), `VER=02 build.py B` -> `vB02.glb` (24 918 trójkątów,
46 siatek; `build.py B` odtwarza `vB01.glb`, 24 980). Dwa warianty bryły, ten sam cokół, arkady, nawa i podest.
1 stud = 1 jednostka Blendera. GLB Y w górę: Blender (x, y, z) -> Roblox (x, z, -y). Początek modelu = środek hali,
posadzka nawy z = 0. Wszystkie siatki `<część>__<MateriałRoblox>`; znikające przy wejściu: `dach__Slate`,
`dach_gont__Slate`, `dach_listwy__Slate` (B także `dach_strop__WoodPlanks`, strop nad skrzyżowaniem pod wieżą). Iglice
wieżyczek i wieży są `iglica__Slate` / `iglica_listwy__Slate` i NIE znikają.

## city.luau / plan.py (teren-kompozytor, `miasto.uklad`)
- `hala` (marketHall) -> model Sukiennic, środek bez zmian (20, -14), oś długa wschód-zachód. Obrys z arkadami 74.4 x 34.4
  (cokół x -37.2..37.2, y -17.2..17.2), plus schody: zachodnie 4.6 w stronę spawnu, środkowe po obu długich bokach
  ok. 9 studów, wschodnie schody dwubiegowe (podest x 37.2..44.8, biegi do y +-20.5). Razem ok. 82 x 52.
- Posadzka nawy = wysokość rynku przy zachodnich schodach + ok. 1.6. Rynek wokół ma opadać na wschód o ok. 7 studów
  na 96: w modelu grunt `gz(x, y) = -0.8 - 7.0 * (x + 48) / 96 + 0.03 * y` (Blender y = -Roblox z), czyli zachodni
  koniec ok. -1.6, środek -4.3, wschodni koniec -7. Bruk wokół jest tylko w renderze (`x_bruk_*` nie trafia do GLB):
  teren rynku robi generator.
- Wejścia: portal zachodni (8 szer., 10.8 wys.) i wschodni (7 x 10.3) na osi nawy, przejście poprzeczne przez środkowe
  portale długich ścian (7 x 10.3) i środkowe przęsła arkad; arkady otwarte na obu końcach (łuk 3.6).
- `auctioneer` (Licytatorka Selma): przenieść na podest licytacji. A: model (0, 0, 1.35) -> świat (20, -14),
  B: model (-12, 0, 1.35) -> świat (8, -14), w obu twarzą na zachód (do portalu od strony spawnu). Podest ma wejście
  od zachodu; pulpit z młotkiem i mosiężny dzwon stoją za nią na wschodzie.
- Ściana przegródek pocztowych: południowa arkada, przęsło przy zachodnim końcu (model x -32, y -11.8): miejsce na
  przyszłą skrzynkę poczty, jeśli poczta dostanie własny punkt interakcji.

## Światła (PointLight, 8 = limit wnętrza; ciepłe 255,186,110, zasięg 18-24, Brightness 2)
Pozycje w układzie modelu (Blender x, y, z):
1. latarnie portalu zachodniego (-39, 0, 7.8)
2. arkada południowa, zachód (A: -20, -14.2, 7.8; B: -20, -14.2, 6.4)
3. arkada południowa, wschód (A: 16, -14.2, 7.8; B: 16, -14.2, 6.4)
4. arkada północna (A: -4, 14.2, 7.8; B: -20, 14.2, 6.4)
5. podest licytacji (A: 0, 0, 6.3; B: -12, 0, 6.3)
6. żyrandol zachodni (A: -18, 0, 13.6; B: -24, 0, 13.0)
7. żyrandol wschodni (A: 18, 0, 13.6; B: 24, 0, 13.0)
8. A: łuk piwnicy pod wschodnim podestem (40.2, 0, -5.1), pomarańczowe 255,160,90; B: dzwon w latarni wieży
   (0, 0, 43.6), pomarańczowe, zasięg 30 (widać z rynku).
Latarnie wiszące w arkadach (16 szt.) i okna to tylko Neon, bez PointLight.

## Kolizja (dla generatora)
Klocki kolizji: cokół, posadzka nawy i arkad, ściany nawy z otworami portali, filary arkad, schody (kliny albo klocki
co 0.6), podest licytacji (walec 3.8). Dach, attyka, iglice, kramy i chorągwie: CanCollide false.

## DECYZJE / SESJE (krótko)
- 2026-12-16 R05 miasto.sukiennice: hala kupiecka z domem aukcyjnym zastępuje generatorową `hala`; dwa warianty bryły
  (A attyka z czterema wieżyczkami, B wieża zegarowa nad krytym przejściem) do wyboru przez właściciela.

## vB03 (`VER=03 build.py B` -> `vB03.glb`, 24 668 trójkątów, 62 siatki, 8 PointLight) - zmiany względem vB02
A (`vA01`) i B v02 zostają bez zmian (skrypt odtwarza je z tą samą liczbą trójkątów: 24 986 / 24 918).
- Obrys B szerszy: arkady 3 studa dalej (zewnętrzne lico y +-19.8, cokół y -20.2..20.2), przejście w arkadzie 6.1
  studa od lady kramu do filara. Razem z schodami ok. 82 x 61 (środkowe schody do y +-30.3, wschodnie biegi do +-21).
- Nowe siatki: `ciosy*__Limestone`, `ciosy_dol*__Limestone`, `fugi_ciosow__Limestone`, `sadza_jasna__Limestone`,
  `sadza_ciemna__Limestone` (licowanie z fugami, pojedyncze płaszczyzny 0.08 przed murem: CanCollide false, kolizję
  dają ściany), `wiazania__Wood` (więźba nawy), `markiza_*__Fabric` (8 markiz), `kotara__Fabric`.
  `dach_strop__WoodPlanks` to teraz także spód całego dachu (deskowanie widziane z nawy); jeśli dach znika po wejściu,
  znika i ono (nawa jest wysoka, więc lepiej, żeby dach Sukiennic w ogóle nie znikał).
- Licytatorka Selma: podest ma teraz 2.4 wysokości: model (-12, 0, 2.4) -> świat (8, -14), twarzą na zachód; wejście
  schodami od zachodu (4 stopnie po 0.6). Kolizja podestu: ośmiokąt r 4.4 do 0.8, r 4.0 do 1.6, r 3.6 do 2.4, schody.
- Światła (układ modelu x, y, z): 1 (-39, 0, 7.8), 2 (-20, -15.4, 6.4), 3 (16, -15.4, 6.4), 4 (-20, 15.4, 6.4),
  5 żyrandol nad podestem (-12, 0, 10.7), 6 żyrandol (-20, 0, 13.0), 7 żyrandol (20, 0, 13.0), 8 dzwon w latarni wieży (0, 0, 46.1).
- Wieża wyższa o 2.5 (gałka iglicy ok. 71 nad posadzką nawy), dach główny ciągły (kalenica 32) z dwoma schodkowymi
  szczytami poprzecznymi nad środkowym przejściem.
