# miasto.karczma v01: wpisy dla integracji (dyrektor-tech)

- GLB `v01.glb`: 45 siatek, każda nazwana `<nazwa>__<MateriałRoblox>` = jedna MeshPart z jednym materiałem i kolorem
  (kolor bazowy z GLB, jeden materiał na siatkę). Budżet: 19 871 trójkątów (limit KARTA „budynek-znak” ≤ 20 000), wnętrze i zewnętrze razem; GLB bez świateł.
- **Siatki `dach_*` (chowane, gdy gracz jest w środku)**: `dach__Slate`, `dach_listwy__Slate`, `dach_belki__Wood`,
  `dach_szczyt__Plaster` (szczyty powyżej z = 18), `dach_strop__WoodPlanks` (strop nad salą na z = 18 z belkami),
  `dach_okna__Neon`, `dach_szyby_noc__SmoothPlastic`, `dach_szyby_ciemne__SmoothPlastic`, `dach_okiennice__WoodPlanks`
  (okna szczytu i lukarn). Komin nie jest `dach_` (zostaje). Po schowaniu `dach_*` kamera z góry widzi całą salę
  i antresolę (piętro jest otwarte nad salą, belki wiązarów na z ≈ 9.6 trzymają tylko 2 kandelabry).
- Okna mają dwie szyby: zewnętrzna `okna__Neon` (świeci ciepło) albo `szyby_ciemne__SmoothPlastic`, wewnętrzna
  `szyby_noc__SmoothPlastic` (#2B3A5E, „granat przez okno” od środka). To pojedyncze płaszczyzny: DoubleSided = false
  (domyślne), żeby z zewnątrz nie było widać granatu, a ze środka Neonu.
- Wymiary i układ (Blender, 1 = 1 stud, Z w górę, wejście do −Y; po eksporcie Y w górę, wejście do −Z):
  dom 28 × 21 (parter), piętro wysunięte do 29.6 × 22.6, okap 50°, kalenica z ≈ 31.6, komin do 35.6.
  Model z terenem 54 × 51 (x −27..27, y −27..24). Podłoga sali z = 0, taras z = −0.2, ulica z ≈ −7.2 (przed schodami
  y ≈ −23), podwórze za domem z = 0.4, mur oporowy na y = 17.5, za nim zbocze do z ≈ 5–6. Działka z briefu (30 × 26)
  to sam dom + ogródek; schody i mury oporowe wychodzą przed nią o ok. 9 studów w stronę ulicy.
- Drzwi: otwór 3.6 × 6.4 w ścianie frontowej (środek x = 0, y = −7.5), skrzydła otwarte do środka. Sala 26 × 19,
  wys. 18 w części otwartej, antresola na z = 10.6 (y 6.5..12.5, cała szerokość), schody wzdłuż zachodniej ściany
  (x −13..−10.5, od y −5.5 do 6.5).
- Kolizja z klocków gry (nie z siatki): podłoga, 4 ściany parteru (grubość 1, wys. 10, otwory drzwi i okien zamknięte),
  ściany piętra, antresola (płyta 26 × 6 na z 10.2–10.6 + balustrada 3.3), schody jako rampa 2.5 × 12 (spadek
  10.6 / 12), lada (7.2 × 1.6 × 3.6), kominek (blok 2.6 × 9 × 5.7 przy x = 11..13.4, y −3..6), taras i schody frontowe
  (10 stopni po 0.68), mury oporowe. Meble (stoły, ławy, beczki) mogą mieć CanCollide = false poza ladą i sceną.
- NPC: karczmarz za ladą ok. (−6.4, 6.6, 0) twarzą do −Y; bard na scenie (10.5, 10.6, 1.0) twarzą do −Y.
- Światła (≤ 6, LightBudget), PointLight 255,186,110, pozycje w Blenderze (x, y, z):
  1. kominek (11.6, 1.5, 1.8): kolor 255,150,80, zasięg 22, Brightness 3 (najmocniejsze);
  2. kandelabr zachodni (−3.5, −1.6, 7.5): zasięg 18;
  3. kandelabr wschodni (3.5, 1.4, 7.5): zasięg 18;
  4. lada (−6.4, 4.1, 5.0): zasięg 12;
  5. latarnie przy drzwiach (±3.1, −8.7, 5.4): jedno światło na obie (0, −8.7, 5.4), zasięg 16;
  6. latarnie u stóp schodów (±3.1, −22.5, −0.9): jedno światło (0, −22.5, −0.9), zasięg 16.
  Scena barda, świece na stołach i latarnie wewnątrz: tylko Neon (bez PointLight).
- Animacja (opcjonalnie, ≤ 30 klocków efektów): ogień w kominku (Fire/ParticleEmitter w (12.2, 1.5, 0.6)), migotanie
  Brightness światła 1 (±15%), dym z komina (ParticleEmitter w (16.3, 1.5, 35.6)).
- Rendery (`build.py render N`) używają dokładnie tych 6 świateł (`GAME_LIGHTS` w build.py) + słońca/wypełnienia
  nieba; w ujęciach wnętrza jedno słabe, szerokie światło zastępuje `Lighting.Ambient`. Świece, okna i latarnie
  świecą tylko Neonem. Ujęcie 4 = kamera gry z ukrytymi `dach_*` (tak, jak gra pokaże salę z góry).
