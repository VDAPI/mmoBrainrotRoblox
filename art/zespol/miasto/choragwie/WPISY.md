# miasto.choragwie (R14): Dziedziniec Chorągwi, wpisy dla integracji (dyrektor-tech)

Prefab `city_guildbanners_01`, przed Halą Gildii (Mistrz Gildii Varek). Jedno źródło: `build.py --version 1|2
[--render 1,2,3] [--samples 28]`, montaż `--karta`. Dwie wersje do wyboru przez właściciela.

## Wspólne
- Osie: Blender (x, y, z) → GLB (x, z, −y). Front (ulica, strona gracza) = Blender −Y = GLB **+Z**; Hala Gildii
  stoi za modelem (+Y Blendera). 1 jednostka = 1 stud. Pivot = środek posadzki na ziemi (z 0); posadzka ma wierzch
  z 0.32, krawężnik z 0.4, spód bloku z −0.3 (wchodzi w teren).
- Siatki `chor_<materiał>__<MateriałRoblox>`, jedna siatka na materiał, kolor w materiale, bez tekstur, **0 świateł**
  (latarnie i ogień tylko Neon: `chor_okna__Neon` #FFB35C, `chor_ogien__Neon` #FF9A45, `chor_zar_ciemny__Neon` #E0662A).
- Chorągwie (gonfanony z wcięciami) wiszą wzdłuż masztu (bez poprzeczek, bez wysięgników), dwustronne
  (sukno ±0.035, haft nad nim po obu stronach), falowanie zapisane w siatce. Maszty: ciemne drzewce, złota kula
  albo grot liściasty ostrzem w górę bez skrzydełek. Żadnych krzyży (także skandynawskich i z pasów), żadnych
  szubienic (latarnie stoją na słupach / filarach).
- Kolizja: posadzka, stół, ławy, misa / palenisko, cokoły masztów, murek (v2) = CanCollide; chorągwie, haft,
  kufle, talerze, płomienie = **CanCollide false, CanQuery false** (dekoracja; płomienie też CastShadow false).
- Sukno `Fabric`: granat #1E2A44, bordo #5E2A2C, zieleń #2B4C35, ochra #A07E3C, morski #2F4F5C, fiolet #43334F,
  rdza #80402C, grafit #2A2B30; haft `Fabric`: złoto #C9A050, krem #CFC7B6, srebro #A9ADB4, czerń #1A1A1D.

## v1 „Półkole chorągwi” (`v1.glb`)
- **4833 trójkątów** (limit 5000), **32 siatki**. Wymiary 26.0 × 18.0 × 18.9 studów (x −13..13, y −9..9,
  z −0.3..18.6; najwyższy grot 18.6).
- 8 masztów na półkolu o środku (0, −2.4), r 10.4, od 160° do 20°, wys. 14.4–16.6 nad cokołem (środkowe najwyższe);
  ośmiokątne kamienne cokoły ø 2.0. Chorągwie 3.1 × 6.6 + 3 ogony 1.7, lecą w +X (lekko ku frontowi).
  Godła od lewej: gwiazda (granat), dwa pale (bordo), dwa szewrony (zieleń), łeb wilka (ochra), dwa pasy faliste
  (morski), wieża (fiolet), skos ze gwiazdą (rdza), ryba (grafit).
- Misa ognia na kamiennym cokole w (0, 2.6), krawędź z 3.55, płomienie do ok. z 5.8. Stół dębowy 11 × 2.5,
  blat z 2.62, środek (0, −3.4), dwie ławy (y −5.25 i −1.55), 6 kufli, 3 talerze, dzban, chleb.
  2 latarnie na słupach (±11.6, −7.6), wys. ok. 7.5.
- **Miejsce NPC (Varek): (0, −7.0)**, twarzą do −Y (do gracza), przed stołem.

## v2 „Murek herbowy” (`v2.glb`)
- **4958 trójkątów** (limit 5000), **31 siatek**. Wymiary 26.0 × 18.0 × 18.9 studów (x −13..13, y −9..9, z −0.3..18.6).
- Murek w kształcie U, wys. 2.5 + czapka do 2.85: tył y 6.4..7.6 (x −12.2..12.2), skrzydła x ±(11.0..12.2),
  y 0.2..7.6; filary z latarniami stojącymi na szczycie na końcach skrzydeł (latarnia ok. z 4.0..5.4).
  8 masztów osadzonych w czapce murku (żelazne obejmy), schodkowo: skrzydła 12.6 / 13.8, tył 15.0 / 16.4 / 16.4 / 15.0.
  Pod każdym masztem na wewnętrznej ścianie tarcza herbowa 1.7 × 2.0 (środek z 1.45) z tym samym godłem co chorągiew.
  Chorągwie 3.0 × 5.8 (środkowe 6.4) + 2 ogony 1.9, lecą ku środkowi.
  Godła: romby (morski), gwiazda (bordo), sosna (zieleń), wieża (granat), wilk (ochra), szewron (fiolet),
  ryba (rdza), pasy faliste (grafit).
- Niskie żelazne palenisko na trójnogu w kamiennym kręgu ø 5.2 w (0, 1.0). Stół 9 × 2.5 w (5.4, −4.9), ława tylko
  po stronie murku (y −3.05). 2 latarnie na słupach (±11.6, −7.6).
- **Miejsce NPC (Varek): (5.4, −6.7)**, twarzą do −Y, przed stołem.

## Rendery i karty
- `v1_1..3.png`, `v2_1..3.png` (1 = 3/4 z przodu, 2 = z tyłu z boku, 3 = z góry), `v1_karta.jpg`, `v2_karta.jpg`.
  Cycles 28 próbek + OIDN. Domy, Hala Gildii w tle, góry, trawa i postać NPC tylko w renderze (nie w GLB).
