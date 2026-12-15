# Wielka Kuźnia v2 „Kuźnia pod Górą”: wpisy dla integracji (dyrektor-tech)

Model: `v02.glb` (z `build.py`). 1 stud = 1 jednostka. Ziemia z = 0, taras przed wejściem i posadzka hali z = 3.
Współrzędne poniżej w Blenderze (x, y, z; front do -Y). W GLB (Y w górę) to (x, z, -y), więc front patrzy na +Z;
przy wstawianiu obróć model frontem do ulicy z rynku. Obrys: ok. 99 × 78 (x -48..51, y -33..45 ze schodami),
szczyt komina z = 53.7.

## Części GLB
- Jedna siatka na materiał, nazwa `kuznia_<część>__<MateriałRoblox>` (31 obiektów): po imporcie każda MeshPart
  dostaje materiał z końcówki nazwy i kolor z GLB. Neon: `lawa`, `lawa_jasna`, `zar`, `runy`, `klejnot_*`.
  `skorupa__CrackedLava` = zastygła skorupa na lawie. `szklo__Glass` = gablota (Transparency ok. 0.6).
  `fuga__SmoothPlastic` = ciemne fugi pod płytami posadzki (CastShadow off).
- Siatki są jednostronne, normalne na zewnątrz (skała zewnętrzna) i do środka (sklepienie hali). Brak animowanych
  części w v2 (koło wodne z v1 wypadło z budżetu).

## NPC (wolne pola 3×3, stopy na z = 3, twarzą do środka lawy (0, 13))
- kowal-ulepszacz: (-10.5, 3.6), za kowadłem z runami (kowadło 3 studa przed nim w stronę lawy). Gra dodaje
  animację wykuwania, iskry i dźwięk; na kowadle leży żarzące się ostrze (z ≈ 7).
- mistrz oręża: (10.5, 3.6), szlifierka przed nim, stojaki broni pod ścianą (14.2, -0.6).
- zbrojmistrzyni: (-10.5, 22.4), stół z napierśnikiem przed nią, manekiny za nią, stojak tarcz (-17.6, 17.6).
- jubiler: (10.5, 22.4), stół z lupą przed nim, gablota z kamieniami (15.6, 24.0).

## Droga gracza i kolizja (klockami gry)
- Schody 13 szer. od z = 0 (y ≈ -32) na taras (y -24..-9), portal 10 szer. (łuk do z = 15), tunel y -9..-2,
  hala x -20..20, y -2..28, sklepienie 9 przy ścianach do ok. 21 w środku (otwór szybu r = 2.6 nad kadzią).
- Rzeka lawy y 11..15 (lawa z = 2, 1 stud pod posadzką), przejście tylko mostkami x = ±12.8 (szer. 3.2).
  Niecka środkowa r = 4.6 z murkiem do z = 4.2. Lawa: obrażenia albo blokada (klocek nad lawą).
- Kolizja: posadzka hali i tarasu, ściany jaskini jako kilka klocków / wedge wzdłuż obrysu (superelipsa 20×15),
  filary (±15.6, 5.2), (±15.4, 21.2), (±6.5, 26), mur niecki, schody. Zewnętrzna góra: CollisionFidelity Box
  wystarczy dla zboczy poza ścieżką (gracz nie wchodzi na górę).

## Efekty (cząsteczki, poza modelem)
- Ciemny dym + iskry z komina na szczycie (0, 13, 53.8) i z szybów: (-17, 21, 38.1), (17.5, 23, 37.2), (-25, 6, 30.6).
- Para nad kadzią do hartowania: (-13.4, -0.4, 5.2). Iskry przy szlifierce mistrza oręża.
- Żar / bąble nad lawą: niecka środkowa (0, 13, 2.5), rzeka x -18..18, lawospad zewnętrzny (13, -10, 4..36),
  niecka przy wejściu (13.5, -13.8, 3.5), lawospad w hali (-19, 13, 3..13).
- Strumień z kadzi wisi statycznie (siatka); gra może dodać krople.

## Światła (≤ 6 PointLight, LightBudget), kolor ok. #FF7A30
1. niecka środkowa: (0, 13, 6.5), zasięg 30, Brightness 3
2. lawospad w hali / rzeka zachód: (-17, 13, 9), zasięg 20
3. stanowisko kowala (palenisko): (-14.6, 2.0, 5), zasięg 16
4. stanowiska tylne: (0, 23, 9), zasięg 22
5. lawospad zewnętrzny + niecka: (12, -13, 10), zasięg 26
6. wylot tunelu: (0, -6, 7), zasięg 14
Kosze żaru i miski przy schodach świecą samym Neonem.
