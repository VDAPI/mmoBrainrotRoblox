# Wpisy do plików wspólnych: swiat.twierdza-olbrzymow v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu duża i
wysoka (lekcja z R13: „trochę wyżej, więcej klifów”).

## Co to jest
Twierdza Lodowych Olbrzymów: dom mroźnych olbrzymów i harpii szczytów na Przełęczy Olbrzymów (`frostpeak_pass`, Lodowe Szczyty, 78–86).
Wszystko jest zrobione dla istot pięć razy wyższych od gracza. To mieszkanie, nie posągi: różni się od Posągów Olbrzymów
(rzeźbione kolosy przy drodze) i od Lodowej Strażnicy (murowany zamek ludzi).
- **Dwór bez dachu** z surowych megalitów i całych pni sosen, ściany **45–60 st.**, pnie do 65. Otwarte wejście szer. 26, wys. 47 st.
  pod czaszką mamuta z wielkimi kłami; przy progu dwa wkopane kły.
- **W środku**: palenisko wielkości pokoju (średnica ok. 25 st.) z żarem, kocioł stojący na kamieniach, kamienny tron 45 st. (siedzisko na
  12, z futrem na 14) i oparty o niego kamienny topór długości ok. 40 st.
- **Podwórze**: stół (blat na 15 st.) i ławy, pod którymi się przechodzi, kufle jak beczki (jeden leży na śniegu), rakiety śnieżne
  po 20 st., stojak z czterema maczugami, stos całych pni (za schodami).
- **Półka do rzucania głazów** na 25 st.: pięć stopni po 5 st. (tyle co gracz) dla olbrzymów, obok śnieżna rampa dla graczy.
- **Wał** z głazów i niebieskiego lodu, skalne zęby 25–36 st., turnia 60 st. z zamarzniętym wodospadem, pięć gniazd harpii.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **28 150 trójkątów** (limit ~30 000, największy obiekt 1 914), 35 obiektów `twierdza_<element>` +
  sześcian 1 stud `world_giants_hold_01__ref` w początku sceny (znacznik, nie renderować). Każdy obiekt ma własne sloty materiałów
  (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu: `brama` 1236, `czaszka` 500, `front` 680, `gniazda` 1848, `kly` 336, `kociol` 410, `kosci` 604, `kufle` 1288, `lawy` 314, `lod_scian` 112, `lodospad` 144, `maczugi` 674, `mur_1` 928, `mur_2` 692, `mur_3` 1244, `mur_4` 966, `palenisko` 758, `plac` 416, `pociski` 238, `polka` 490, `posadzka` 514, `rakiety` 728, `rampa` 1122, `schody` 428, `sciana_tyl` 1278, `sciana_w` 1914, `sciana_z` 1898, `sosny` 1400, `stol` 622, `stos` 1626, `topor` 288, `tron` 724, `turnia` 648, `zaspy` 940, `zwiad` 142.
- Proponowana nazwa: `world_giants_hold_01` (Data/WorldModels, rola `"camp"`, mapa `frostpeak`).
- Początek = środek modelu na poziomie śniegu; wejście od −Y między dwoma kamieniami bramy, dwór w +Y. Obrys x −67.5…69.4,
  y −72.2…70.5 = **137 × 143 studów**, wys. 65.7. Stopy kamieni schodzą do −2.3.
- Rampa (środek, x, y, z): (−31.5, −51, 0) → (−32, −45, 2.4) → (−32.5, −34, 8.3) → (−33, −22, 14.8) → (−33, −10, 21.2) → (−33.5, −2.5, 25) → półka
  (−35, 6, 25); spadek najwyżej ok. 29°, szerokość 8 st.
- Olbrzymy, harpie, postacie i dalekie góry na renderach są tylko dla skali, **nie ma ich w GLB**.

## Miejsce (sprawdzone na wysokościach z Logic/RegionTerrain i danych mapy)
- **`at = { x = 222, z = 106 }`, `rot = 0`**: wejście (Blender −Y) na północ do traktu przez przełęcz, dwór plecami do Grani Południowej.
  Blender +Y → południe (+z), +X → zachód (−x): gra x = 222 − bx, z = 106 + by. Obrys w grze x 153…290, z 34…177, cały
  w prostokącie `frostpeak_pass`, na wschód od ostrogi Bramy Olbrzymów.
- To jest dzisiejsza **Sala Tronów** (`sites.thrones` 196, 104): model ją zastępuje i zostaje nią. Teren jest tu już płaski (y 33.1–34.0).
- Odległości od początku modelu: krawędź traktu (oś z ok. −34) 132 st., od obrysu modelu najbliżej 52; Brama Olbrzymów `giantsGate` 175 (krąg 36),
  `boulderField` 213, NPC skald 184 i `scholar` 233, kotwice `fp_colossus_south` 151, `fp_saga_stone` 179, `fp_colossus_north` 214, punkty odrodzenia
  (430, 44) 217, (108, 420) 334 i (−130, 40) 358, przybycie `frostpeak_temple` 229 i `frostpeak_pass` 420. `world_harpy_rocks_01` 793 st. stąd,
  koniec Szlaku Olbrzymów wchodzi na mapę koło (−560, 470), 863 st. stąd, a `world_giant_statues_01` stoi na tym szlaku, ponad
  1300 st. stąd. Poza zastępowaną Salą Tronów (krąg `thrones`, r 30) żaden krąg `avoid`, NPC, kotwica, odrodzenie ani droga nie wypada
  w modelu.
- **Zastępuje** z `Logic/FrostpeakGen/Pass.luau` (funkcja `thrones`): `giantsFire` (w tym rożen z udźcem), `thrones`, `Throne_1`, `Throne_2`,
  `RuneStone_0`…`RuneStone_5`, `GiantsMeal`. Brama Olbrzymów, głowa, pole głazów, schody w ostrodze i `PassNest_*` **zostają**.
- `Data/Areas/frostpeak.luau`: `sites.thrones` przesunąć na `{ x = 220, z = 78, rot = 0 }` (środek podwórza) i krąg `avoid`
  zmienić z `at("thrones", 30)` na `{ x = 222, z = 106, r = 90 }`. Zadanie `side_fp_thrones` (`reachAt("frostpeak.thrones", 22)`) trafia wtedy na
  podwórze, a znaki, o których mówi skald, są na oparciu tronu i na węgarach. Przenieść też: `patches` Ground r 16 w `Data/Terrain/frostpeak`,
  dźwięk ognia `Data/Ambience` (196, 104) na palenisko (213, 132), dym i parę (`smokeColumn`, `steam`) z buildu `giantsFire`.
- Krąg wypchnie proceduralne `Rocks_giants_9` (261, 69), `Rocks_giants_13` (308, 86), drzewa `Trees_1_0` (192, 64), dom `Home_giantCairn_frostpeak_pass_6`
  (249, 168) i być może `Home_giantStatue_frostpeak_pass_5` (289, 47) oraz krzak `bush_frostleaf` (151, 137). Grupa `frostpeak_pass_6` (244, 20) jest 89 st. od
  środka i jest naturalną grupą obozu. Trasy i węzły zbierania trzeba sprawdzić testami; ja ich nie uruchamiałem.

```lua
{
	id = "giants_hold",
	model = "world_giants_hold_01",
	map = "frostpeak",
	role = "camp",
	at = { x = 222, z = 106 },
	rot = 0,
	ground = { samples = { { 0, 0 }, { 0, -40 }, { -40, -20 }, { 40, -20 }, { -40, 40 }, { 40, 40 }, { 2, -66 } }, sink = 0 },
	pads = { { x = 0, y = 0, rIn = 68, rOut = 78, h = 0, material = "Snow" } },
	clear = 90,
	persistent = false,
	replacesBuilds = {
		"giantsFire", "thrones", "Throne_1", "Throne_2", "GiantsMeal",
		"RuneStone_0", "RuneStone_1", "RuneStone_2", "RuneStone_3", "RuneStone_4", "RuneStone_5",
	},
	sites = { "thrones" },
	camp = {
		area = "frostpeak_pass",
		kind = "frostGiant",
		plaza = { { 2, -28, 16 } },
		gate = { 2, -62 },
		door = { 2, -76 },
	},
}
```
- Zmierzone na siatce GLB: plac ma 20 st. promienia bez przeszkód (tropy i udeptany śnieg są płaskie), na linii droga → brama → plac najbliższa
  przeszkoda jest 9.5 st. od osi. Dalej prosto do paleniska też jest wolno; wokół paleniska zostaje przejście do tronu.
- Od `door` do krawędzi traktu jest ok. 55 st. płaskiego śniegu. Proponuję krótki odnóg drogi
  `{ points = { 220, -34, 220, 34 }, width = 10, material = "Salt" }`.

## Teren i kolizje
- **Dziur, wzgórz i nowych płaskich miejsc nie trzeba**; wystarczy pad (wyrównuje falowanie ±0.4). Udeptany śnieg leży 0.05, tropy 0.09, płyty
  posadzki 0.3 st. nad zerem. Pad nie sięga stromej ostrogi (ta rośnie dopiero na zachód od x ok. 145).
- Kolizja z siatki (PreciseConvexDecomposition): `sciana_z`, `sciana_w`, `sciana_tyl`, `front`, `mur_1`…`mur_4`, `brama`, `turnia`, `schody`, `polka`, `tron`,
  `stos`. **Chodzone podłogi**: `rampa` i wierzch półki (najlepiej pochylone pudełka po punktach wyżej), `posadzka`.
- Proste kształty: `stol` (blat na 13–15.2 + cztery walce nóg, pod spodem wolne), `lawy` (deska na 5.3–8 + dwa kamienie), `kociol` (walec r 5,
  z 1.6–10.3), `palenisko` (pierścień głazów r 10, w środku ewentualnie obrażenia od ognia), `pociski` i `zwiad` (kule), `kly` i kły bramy.
- Bez kolizji: `czaszka`, `gniazda`, `lod_scian`, `lodospad`, `rakiety`, `maczugi`, `topor` (albo jedno cienkie pudełko), `kufle` na stole, `kosci`, `plac`, `zaspy`, gałęzie
  `sosny`, sople.
- Z półki można spaść na obie strony (25 st.); pas między rampą a dworem ma wyjście na podwórze obok rakiet (ok. 4 st. szerokości), sprawdzić
  w grze, czy nikt tam nie utknie.
- Harpie: gniazda w (Blender x, y, z) (−16, 5, 51), (34, 5, 48), (29.5, 63, 52), (55, 47, 61), (19, −60, 33). Miejsce dla przywódcy olbrzymów: przed tronem (9, 38, 0.3).

## Światła i kolory
- PointLight (Blender x, y, z): palenisko #FF8033 zasięg 45 w (12, 25, 9.5) i zasięg 45, słabsze, w (12, 32, 25); misy bramy zasięg 24 w (−20, −69, 14)
  i (24, −69, 14); wodospad #59ADFF zasięg 24 w (45, 13, 9).
- Neon: `zar` #FF5A14, `ogien` #FF8A2C, `ogien2` #FFC25C; słabo świecące `lod_g` #2C86C8 (Glass/Ice albo Neon z przyciemnieniem).
- Nowe kolory (do `KitColors`): megality `megalit` #77757A, `megalit2` #8A8788, `megalit3` #605F68, `plyta` #6C6C74, `plyta2` #7B7A80, `runa` #33343E (Slate); wał `skala` #5F6673, `skala2` #757C89, `skala3` #4A505E (Slate);
  śnieg `snieg` #E4EAF1, `snieg2` #CBD6E4, `udeptany` #B4C0D2, `slad` #8496B4 (Snow); lód `lod` #BFE3F0, `lod2` #86BCD6, `lod3` #4F8DB4 (Ice); drewno `kora` #4A382C, `kora2` #5B4636, `drewno` #7A5638, `drewno2` #8F6843, `sloj` #B48A5C (Wood);
  `igly` #24442F, `igly2` #2F5640; `lina` #A8946C, `futro` #4E3F36, `futro2` #6E5A4A (Fabric); `metal` #2B2B30, `metal2` #45454E (Metal); kość `kosc` #DCD0B4, `kosc2` #B8AA8C, `oczodol` #18161A;
  jedzenie `chleb` #B07A42, `ser` #D9A94E, `piana` #E9DEC4, `zupa` #8A5A2C; gniazda `pioro` #5B6A86, `jajo` #D8D9CF; `wegiel` #231D1B.
- Bez krwi i świeżych zwierząt (kości stare i czyste), bez krzyży i symboli religijnych; znaki na kamieniach to wymyślone daszki, zęby
  i kropki, nie prawdziwe runy. Kocioł stoi na kamieniach, nic nie wisi oprócz sopli i kłów czaszki.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Twierdza Lodowych Olbrzymów v01 (Blender, 28 150 trójkątów, 35 obiektów, obrys 137 × 143 st., dwór bez dachu
  45–60 st., półka z rampą), montaż `art/zespol/swiat/twierdza-olbrzymow/v01_montaz.png`.
