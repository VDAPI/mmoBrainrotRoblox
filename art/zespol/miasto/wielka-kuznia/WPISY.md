# Wielka Kuźnia v4 „Kuźnia pod Górą”: wpisy dla integracji (dyrektor-tech)

Model: `v04.glb` (z `build.py`, 24 990 trójkątów, 36 siatek). 1 stud = 1 jednostka. Stopa urwiska z = 0, taras
przed wejściem i posadzka hali z = 3, ulica u stóp schodów z ≈ -7.4 (teren opada ku ulicy). Współrzędne poniżej
w Blenderze (x, y, z; front do -Y). W GLB (Y w górę) to (x, z, -y), więc front patrzy na +Z; przy wstawianiu obróć
model frontem do ulicy z rynku. Obrys: ok. 96 × 108 (x -48..48, y -64..44 z podstawą terenu), szczyt komina z ≈ 65.

## Części GLB
- Jedna siatka na materiał, nazwa `kuznia_<część>__<MateriałRoblox>`: po imporcie każda MeshPart dostaje materiał
  z końcówki nazwy i kolor z GLB. Neon: `lawa`, `lawa_jasna`, `zar`, `runy`, `klejnot_*`.
  `skorupa__CrackedLava` = zastygła skorupa na lawie. `szklo__Glass` = gablota (Transparency ok. 0.6).
  `fuga__SmoothPlastic` = ciemne fugi (posadzka, fasada, kominy; CastShadow off).
- Nowe w v3: `trawa__Grass`, `trawa_ciemna__Grass`, `ziemia__Ground` = podstawa terenu wokół tarasu i schodów
  (spadek ~7 studów do ulicy); można ją zastąpić Terrain (wtedy usuń te 3 siatki i wypełnij teren wg tej samej
  wysokości). `skala_szara__Slate` (#5C6168) = jasne ściany i półki góry.
- Nowe w v4: `polka__Slate` (#30343A, ciemne półki góry i filary hali), `sklepienie__Slate` (#222938, chłodne
  sklepienie hali). Szczeliny lawy na zboczu to paski w siatkach `lawa`, `lawa_jasna`, `skorupa` (z obu stron
  sadza). Nad portalem kamienna attyka z panelem run (`runy`, Neon) i szczyt z godłem kuźni (zamiast młota-szyldu).
  W tunelu dwa rowki lawy wzdłuż ścian (x = ±3.4, z = 3.2): portal świeci od środka. Rynna żaru z v3 usunięta.
- Siatki jednostronne (skała zewnętrzna na zewnątrz, sklepienie hali do środka). Brak animowanych części.

## NPC (wolne pola 3×3, stopy na z = 3.5 = podest 0.5, twarzą do środka lawy (0, 13))
- kowal-ulepszacz: (-10.5, 3.6), za kowadłem z runami (3 studa przed nim w stronę lawy). Gra dodaje animację
  wykuwania, iskry i dźwięk; na kowadle leży żarzące się ostrze.
- mistrz oręża: (10.5, 3.6), szlifierka przed nim, stojaki broni pod ścianą (14.2, -0.6).
- zbrojmistrzyni: (-10.5, 22.4), stół z napierśnikiem przed nią, manekiny za nią, stojak tarcz (-17.6, 17.6).
- jubiler: (10.5, 22.4), stół z lupą przed nim, gablota z kamieniami (15.6, 24.0).
- Każde stanowisko: podest (r 4.6, wys. 0.5), stojący sztandar z godłem 2.5 studa za NPC, własna latarnia
  (Neon `runy`) na słupie: (-9.7, 1.8, 7.4), (12.2, 4.6, 7.4), (-12.2, 21.4, 7.4), (9.7, 24.2, 7.4).

## Droga gracza i kolizja (klockami gry)
- Schody 13 szer.: bieg 1 z z = 3 (y -24) w dół 6 stopni po 0.75, spocznik y -34..-30.6 na z = -1.5, bieg 2 do
  ulicy (y ≈ -42.8, z ≈ -7.4). Stopnie 0.75 wys.: kolizja jako klin (WedgePart) na każdy bieg.
- Taras y -24..-9 (x ±24), mury oporowe schodkowe od terenu do z = 3. Fasada 22 szer., portal 10 szer. (łuk do
  z = 15), tunel y -9..-2, hala x -20..20, y -2..28, sklepienie 9 przy ścianach do ok. 21 w środku.
- Rzeka lawy y 11..15 (lawa z = 2), przejście tylko mostkami x = ±12.8 (szer. 3.2). Niecka r = 4.6 z murkiem.
- Kolizja: posadzka hali i tarasu, ściany jaskini jako klocki / wedge wzdłuż obrysu (superelipsa 20×15), filary
  (±15.6, 5.2), (±15.4, 21.2), (±6.5, 26), podesty, mur niecki, schody. Góra z zewnątrz: CollisionFidelity Box.

## Świetliki (2 szyby w stropie, chłodne światło)
- Pochyłe szyby r = 2.3 od sklepienia do półek góry: lewy (-9, 7, 18.8) → (-14.6, 7, 34.3), prawy (9, 19, 18.8) →
  (20, 19, 49.4). W grze: SpotLight u wylotu w dół osi, kolor ok. #6B8FFF, Brightness 2, Angle 30, zasięg 40,
  plus opcjonalny Beam (Transparency 0.9). To jedyne chłodne światło w hali: kontrast z lawą.

## Efekty (cząsteczki, poza modelem)
- Model nie ma dymu (v4 usunięte też z renderów): dym robi gra.
- Dym + iskry z trzech kominów (wyloty pod czapą): (0, 13, 66.3), (-15.5, 20, 51.3), (15, 24.5, 60.2).
- Ogień w koszach przy fasadzie: (±12.5, -14.9, 8); misy przy schodach (±7.4, -23.4, 7) i na spoczniku.
- Para nad kadzią do hartowania: (-13.4, -0.4, 5.2). Iskry przy szlifierce mistrza oręża.
- Żar / bąble nad lawą: niecka środkowa (0, 13, 2.5), rzeka x -18..18, niecka przy wejściu (18.5, -13.8, 3.5),
  lawospad w hali (-19, 13, 3..13).
- Szczeliny lawy na zboczu (góra -> dół, opcjonalnie żar / iskry wzdłuż): zachód (-14.1, 16.6, 38.2) -> środek (-17.6, -1.0, 25.6) ->
  (-17.8, -7.7, 3.9) do rowka z kratą przy stopie urwiska; wschód (5.0, 20.6, 47.5) -> (18.4, -8.6, 4.0) do niecki
  przy wejściu; bok zachodni (-14.8, 13.0, 37.1) -> (-34.7, 4.5, 1.3) do małego jeziorka na łące.

## Światła (≤ 8 PointLight + 2 SpotLight świetlików), lawa ok. #FF7A30
1. niecka środkowa: (0, 13, 6.5), zasięg 30, Brightness 2.5
2. lawospad w hali / rzeka zachód: (-17, 13, 9), zasięg 20
3. stanowisko kowala (palenisko): (-14.6, 2.0, 5), zasięg 16
4. stanowiska tylne: (0, 23, 9), zasięg 22
5. kosze ognia + attyka z runami: (0, -15, 10), zasięg 26, ciepłe #FFB35C
6. szczelina wschodnia + niecka: (18, -12, 10), zasięg 22
7. wylot tunelu (portal świeci na taras): (0, -8, 6), zasięg 18, Brightness 2
8. szczelina zachodnia, środek zbocza: (-19.5, -4, 25.6), zasięg 20
Latarnie stanowisk, kosze żaru i miski przy schodach świecą samym Neonem.
