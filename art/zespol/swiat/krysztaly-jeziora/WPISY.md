# Wpisy: swiat.krysztaly-jeziora v02 (2026-12-26)

Przebudowa v01 (opis v01 niżej, miejsce w świecie bez zmian). `build_v02.py` → `v02.glb`, obrazy w skali świata: `widoki_v02.py`.

- **Jedna czytelna scena od wejścia:** plac (0, −36), za nim podniesiony krąg Elity (0, 9) ze światłem w pęknięciach, nad nim serce w wachlarzu
  kryształów (do 88 st. w sztuce, 112 w świecie). Setki małych odłamków, słupki i małe żywiołaki usunięte.
- **Trzy olbrzymy:** dwa trzymają serce nad grotą, trzeci wyłazi z wału po prawej. Świecą tylko oczy i odłamek w piersi (mały Neon).
- **Wał ciśnieniowy** z grubych kier na sztorc zamyka nieckę; ciemne, pęknięte ściany do środka, blade krawędzie i śnieg na zewnątrz.
- **Grota niebieskiego lodu** pod sercem prowadzi na wylot na jezioro. Dwie pochyłe kry: na pokład kutra (9,9) i na punkt widokowy (12).
- **Posadzka:** własne, ciemne płyty 0,25 nad zerem modelu (0,4 st. świata nad lodem terenu). Cień ryby, szron i rysy są wycięte w tej samej
  powierzchni (Delaunay), nic nie leży na równi z niczym.
- **Kolizja:** `crystal_heart_collision` w `tools/kit/world_models.py`: kry jako pochylone plastry, olbrzymy, kryształy i grota z siatki, żagiel też.
- Import: `tools/studio/sort_imports.luau` rysuje deski kutra z obu stron.

# Wpisy do plików wspólnych: swiat.krysztaly-jeziora v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu duża
i wysoka (lekcja z R13: „trochę wyżej, więcej klifów”).

## Co to jest
Kryształowe Serce Zamarzniętego Jeziora: miejsce, w którym rodzą się lodowe żywiołaki (`frostpeak_lake`, Lodowe Szczyty,
82–90, `iceElemental` i `iceMammoth`).
- **Erupcja kryształów**: siedem olbrzymich i osiem średnich kryształów przebiło taflę jeziora; niebieskie, turkusowe i trochę
  fioletowych, jasne krawędzie, świecące stopy. Najwyższy sięga **76 st.**
- **Blade serce**: świecący kryształ (28 st.) w kołysce z lodowych szponów, widoczny z placu i ze szlaku. Osobny obiekt, żeby
  mógł pulsować.
- **Lodowa jaskinia**: tunel na wylot pod sercem, od placu do jeziora za kryształami (50 st. długości, ok. 10–14 szerokości,
  10–13 wysokości), pośrodku komora, w której przez strop wchodzi korzeń serca.
- **Pętla po krach**: rampa ze wschodniej strony placu → pomost na 8 st. → pomost na 17 → **dziób widokowy** (25,5 st. nad placem) albo
  dalej za kryształami pomostem na 22 st. nad tylnym wylotem jaskini → pokład kutra → rampa z powrotem na plac.
- **Kuter rybacki** wmarznięty i podniesiony przez kryształy: złamany maszt, zwinięty żagiel leżący na pokładzie, nadbudówka
  z ciepłym oknem, latarnia na dziobie, która wciąż się pali.
- **Nienarodzone żywiołaki**: cztery do połowy uwięzione w lodzie (z najwyższymi szpikulcami ok. 20 st.), jeden w bryle, jedna sama dłoń. Ciemne oczy, bez światła:
  nieaktywne ozdoby.
- **Odłamki na słupkach**: dziewięć kryształów, które wyglądają, jakby wisiały, a stoją na czubkach smukłych lodowych słupków.
- **Czyste okna w lodzie**: cztery, z cieniami ryb i kolumnami zamarzniętych bąbli. Pęknięcia rozchodzą się od kryształów.
- **Plac**: szeroka, płaska tafla przed jaskinią.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **15 001 trójkątów** (limit ~30 000, największy obiekt 2 544), 21 obiektów
  `krysztal_<element>` + sześcian 1 stud `world_crystal_heart_01__ref` w początku sceny (znacznik, nie renderować). Każdy obiekt ma
  własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu:
  `wielkie_przod` 456, `wielkie_tyl` 342, `srednie` 480, `male` 378, `serce` 42, `kolyska` 144; `tunel` 366, `kopiec` 960; `rampy` 524,
  `dziob` 376, `pomosty` 228, `filary` 684, `kra` 784; `tafla` 828; `nienarodzone` 1449, `nienarodzone2` 2544; `odlamki` 1188, `brama` 444,
  `zaspy` 658; `statek` 1496, `pod_statkiem` 630.
- Proponowana nazwa: `world_crystal_heart_01` (Data/WorldModels, rola `"camp"`, mapa `frostpeak`).
- Początek = środek modelu na poziomie lodu; wejście od −Y między dwoma pochylonymi kryształami, serce w (0, 19, 31).
  Obrys x −67,5…66,9, y −66,9…63,9 = **134 × 131 studów**, wys. 76. Spody skał schodzą do −5,4.
- Punkty pętli (środek przejścia, x, y, z):
  - A (21.5, −26, 0) → (42, −13.2, 8), 18°; B (49.7, −1.5, 8) → (47.3, 21.5, 17), 21°; dziób (42, 27.5, 17) → (25.5, −4.5, 25.5), 13°;
  - C (41.5, 34, 17) → (10, 53.5, 22), 8°; D (−3.5, 53, 22) → (−33, 42, 14.6) → rufa (−35.7, 18.9, 9.9), 13° i 12°;
  - pokład → luka w burcie (−46.1, 1.2, 10.7) → E (−30, −34, 0), 15°.
  Krawędzie kry są poszarpane; użyteczna szerokość 9–10 st. (B ok. 9), przy rufie i maszcie ok. 5. Bez poręczy.
- Żywiołaki z oczami, mamut, postacie, brzeg, góry i świerki na renderach są tylko dla skali, **nie ma ich w GLB**.

## Miejsce (sprawdzone na wysokościach z Logic/RegionTerrain i danych mapy)
- **`at = { x = 289, z = 634 }`, `rot = 0`** (Blender −Y = północ, do brzegu i drogi patrolowej; +X = zachód). Wschodni płat
  jeziora: pod całym modelem jest lód na **y = 22,0**; tylko w południowo-wschodnim narożniku (x < −63, y > 55) brzeg wystaje
  do 0,4 st., pod zaspą i odłamkami to nie przeszkadza.
- To dzisiejszy ogród kryształów. Na placu stoi stado `frostpeak_lake_pack2` (298, 608): naturalna grupa obozu.
- Odległości od początku modelu (promień modelu 87): obóz traperów `trapper_camp` 201 (krąg 72), jego przeręble 176–219; przerębel
  wędkarski przy łódce (166, 584) 133 (krąg 20); łódka `frozenBoat` 115 (krąg 16) i kotwica `fp_frozen_boat` 112; skarby w lodzie `iceHoard` 195,
  kotwice `fp_hoard_*` 193–207; Lodowa Straż `ice_watch` 357 (środek), jej brama 280, kotwice `fp_watch_*` 280–296, `squire` ok. 285,
  `halgrim` ok. 314; `icefisher` ok. 274 i odrodzenie (108, 420) 280; przybycie na łowisko (405, 465) 205, przybycie Straży 216;
  droga patrolowa 108 st. od frontu modelu. Poza `crystal_garden` nic nie wypada w modelu.
- **Zastępuje** (`Logic/FrostpeakGen/Lake.luau`, `crystals()`): build **"crystals"** (300, 640) oraz **"LakeCrystals_1"** (360, 612),
  **"LakeCrystals_2"** (256, 688) i **"LakeCrystals_3"** (322, 699). `MammothTrail` (230, 690) to ślady na lodzie; jego wschodni koniec wchodzi
  pod model, można go zostawić. Drzewo z `Trees_2_4` samo ustąpi kręgowi. **Zostają**: `frozenBoat`, `frozenFalls`, `iceHoard`.
  Pierścienie `elementalRing` i `crystalCluster` z `Logic/FrostpeakGen/Homes.luau` same znajdą miejsca poza kręgiem.
- `Data/Areas/frostpeak.luau`: `sites.crystals` przenieść na `{ x = 289, z = 634, rot = 0 }`, krąg `avoid` `at("crystals", 30)` →
  `at("crystals", 90)`. **Kotwica zadania `crystal_garden`** (główne „frozenLake”, „shatter” ×3) liczy się z miejsca: dziś (300, 632)
  wypadłaby w bryle lodu. Zmienić na `anchor("crystal_garden", "crystals", 0, −14, 1.5)` → (289, 620): wolny lód przed wylotem jaskini.
  Kadr przerywnika (`Data/Cutscenes`, dist 22, orbit 20) trzeba po tym obejrzeć.
- Grupa `frostpeak_lake_1` (240, 612) i `pack2` stoją w nowym kręgu i dostaną nowe miejsca (jedna zostaje grupą obozu); `frostpeak_lake_3`
  (205, 683) jest 97 st. od środka, tuż za kręgiem. Trasy stad i węzły zbierania trzeba przeliczyć testami; ja ich nie uruchamiałem.

```lua
{
	id = "crystal_heart",
	model = "world_crystal_heart_01",
	map = "frostpeak",
	role = "camp",
	at = { x = 289, z = 634 },
	rot = 0,
	ground = { y = 22 }, -- the lake's ice (Data/Terrain/frostpeak ICE_Y)
	pads = {},
	clear = 90,
	persistent = false,
	replacesBuilds = { "crystals", "LakeCrystals_1", "LakeCrystals_2", "LakeCrystals_3" },
	sites = { "crystals" },
	camp = {
		area = "frostpeak_lake",
		kind = "iceElemental",
		plaza = { { 0, -32, 15 } },
		gate = { 0, -60 },
		door = { 0, -72 },
	},
}
```
- Zmierzone na siatce GLB: plac ma 18 st. promienia bez przeszkód (okna i pęknięcia są płaskie, do 0,18 st.); na prostej droga → brama →
  plac najbliższa przeszkoda jest 6,6 st. od osi (kryształy bramy). W jaskini od osi do ściany jest min. 2,3 st., zwykle 4–6.

## Teren i kolizje
- **Dziur ani padów nie trzeba.** Model stoi na lodzie, okna z rybami to płaskie nakładki 0,07–0,18 st. nad taflą. Teren pod
  modelem nie może wystawać nad 0 (podłogą placu i jaskini jest lód terenu, nie siatka).
- **Potrzebne zejście z brzegu**: na osi wejścia ląd schodzi z y 29,4 do 22 na ok. 15 st. (do ok. 35°). W `Data/Terrain/frostpeak.luau`
  dodać do `ramps`: `{ w = 12, pts = { { 289, 500, 29.4 }, { 289, 518, 29 }, { 289, 556, 22 } } }` (ok. 10°), a w `Data/Areas/frostpeak.luau` odnogę
  `{ points = { 289, 440, 289, 562 }, width = 8, material = "Salt" }` od drogi patrolowej. Propozycja, nieuruchamiana w generatorze.
- Kolizja z siatki (PreciseConvexDecomposition): `wielkie_przod`, `wielkie_tyl`, `srednie`, `tunel`, `kopiec` (wnętrze jaskini puste), `filary`, `kra`,
  `brama`, `pod_statkiem`, `nienarodzone`, `nienarodzone2`. **Chodzone podłogi**: `rampy`, `dziob`, `pomosty` i pokład `statek` (najlepiej `deck` albo
  pochylone pudełka po punktach wyżej; progi między krami mają do ok. 0,8 st.). Burty kutra: niskie pudełka z luką od strony placu.
- Proste kształty: słupki `odlamki` (walce), maszt i nadbudówka (pudełka).
- Bez kolizji: `serce`, `kolyska`, `male`, `tafla`, `zaspy`, sople, siatka i lina na pokładzie.
- Wyjścia potworów: oba wyloty jaskini (0, −6) i (0, 48). Miejsce dla przywódcy: komora pod sercem (0, 20) albo plac.
  Punkty widokowe: dziób (25.5, −4.5, 25.5), pokład kutra (−46, 7, 11).

## Światła i kolory
- PointLight (Blender x, y, z): serce #8CD9FF zasięg 60 w (0, 8, 27), słabsze w (−9, 18, 46) i (9, 26, 44); jaskinia #59B8FF zasięg 24 w
  (0, 20, 9), zasięg 14 w (0, 4, 7) i (0, 38, 7); latarnia kutra #FF9947 zasięg 18 w (−64.5, −7.8, 25.1), okno nadbudówki zasięg 8 w
  (−55.1, −2.7, 14.8). Mogą lekko migotać tylko dwa ciepłe.
- **Puls serca**: tween jasności światła i przezroczystości `serce` (np. 3 s, ±25%) po stronie klienta; siatka się nie rusza.
- Neon: `serce` #DDF8FF, `serce2` #8FDCFF, `swiatlo` #5CC4F5, `ogien` #FFB35C; słabo świecące `zar_lodu` #3FA6F0, `grota` #2A6FA8, `grota2` #1D4F86
  (Glass/Ice albo Neon z przyciemnieniem).
- Nowe kolory (do `KitColors`), kryształy (Glass): `nieb` #7FBCE8, `nieb2` #4488CC, `nieb3` #27589E, `turk` #7AD6D4, `turk2` #34A3AE, `turk3` #1E6A80,
  `fiol` #A9A2E8, `fiol2` #7A70CC, `fiol3` #4F4798, `krawedz` #D9F1FA; lód (Ice): `tafla` #B4D3E2, `tafla2` #9CC2D6, `lod2` #6FAFCF, `lod3` #3F7FA8,
  `glebia` #1F5F8A (Glass), `ryba` #07192B, `babel` #B9E4F2; `snieg` #E4EAF1, `snieg2` #CBD6E4 (Snow); żywiołaki `zyw` #93C4DE, `zyw2` #6099C0,
  `zyw3` #356A96, `mrok` #0B1424; kuter `drewno` #6B4A30, `deski` #8A6644, `burta` #5A4030, `pas` #8E4A34, `zagiel` #B9A98C, `lina` #A8946C, `siec` #5E6B66,
  `metal` #2B2B30.
- Bez krwi, bez krzyży i symboli religijnych: złamany maszt nie ma rei (nie tworzy krzyża), latarnia stoi na dziobnicy, nic nie
  wisi oprócz sopli.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Kryształy Zamarzniętego Jeziora v01 (Blender, 15 001 trójkątów, 21 obiektów, obrys 134 × 131 st., wys. 76,
  pulsujące serce, jaskinia na wylot, pętla po krach z kutrem), montaż `art/zespol/swiat/krysztaly-jeziora/v01_montaz.png`.
