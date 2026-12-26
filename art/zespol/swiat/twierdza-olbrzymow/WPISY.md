# Wpisy: swiat.twierdza-olbrzymow v03 (2026-12-26, już w grze: Data/WorldModels, tools/kit/world_models.py)

Układ, obrys murów, początek, przejścia, place i kotwice z v02 (opis niżej). Zmienione po ocenie krytyka 83:
- **Mur cyklopowy** zamiast równych skrzynek: krzywe warstwy, pochylone spoiny, bloki od chaty do wozu, wystające półki ze śniegiem,
  wyłomy zatkane pniami w żelaznych obręczach. Baszty, mury i donżon mają na szczycie nierówne głazy i kły; równe blanki i lodowe korony znikły
  (to znak sąsiedniej Lodowej Warowni). Lodowa korona zostaje tylko na głowie króla. Na donżonie i dwóch przednich basztach płoną ognie.
- **Żebra wielkiej bestii** (3 pary, do 95 st.) nad schodami i górnym dziedzińcem, jedno złamane; prowadzą do czaszki i paleniska.
- **Miejsce Elity** (73, −25): krąg z klinów i znak twierdzy, tron z czaszką barana i futrem, dwa ognie, palenisko w murze tarasu, tarcza.
- Poprawki po ocenie 87: topór (53 st.) naprawdę leży trzonkiem na pękniętej krawędzi tarasu; zagroda z pochylonych głazów, pni wiązanych do
  kłów i otwartej furty z ogniem na słupie, słoma i wydeptana ścieżka; na brzegach dziedzińca rozłupana tarcza, sanie, kości, spadłe bloki;
  lód w murze blady i spękany, z soplami, lodospady mają stopy; palenisko i piec kuźni mają głębię, polana i żar; na tronie prawdziwa skóra;
  na murze rampy płaskorzeźba króla, dwie pochodnie i czaszka barana; konsole pod galerią baszty (ciemny blok nad tronem) z trzech kamieni.
- Poprawki po ocenie 90: galerie baszt leżą 0,25 nad gankiem murów (były w jednej płaszczyźnie i migotały), rozsunięte też inne pary
  powierzchni; `sprawdz_plaszczyzny.py v03_a.glb v03_b.glb` szuka takich miejsc w obu plikach naraz (ma być 0). Dolny znak na tronie króla to
  dłoń olbrzyma, nie „M”; futro czempiona leży płasko na siedzisku i jednej poręczy; płaskorzeźba króla to jedna twarz w płytkich stopniach;
  przy zagrodzie drugi ogień, stóg siana, żłób, zaspy pod murami, ślady sań i butów.
- Światła w grze: dodane (57, −26, 16) i (−55, −71, 24), (−63, −36, 21). Kolor `futro` #74675E, nowy `slad` #A3AEC2 (Snow).
- Topór olbrzyma oparty o taras, starte schody ze śniegiem w kątach, większy ogień w sali tronowej.
- `v03_a.glb` 30 518 i `v03_b.glb` 31 117 trójkątów. Zagroda, gniazda i miejsce Elity są w pliku b (limit pliku a), ich kolizje w a.
- Budowa: `build_v03.py --ter teren_v02.csv --exposure 0.75 --shots 523467` (czyta `build_v02.py` i `build.py`, więc zostają), `montage_v03.py`.

---

# Wpisy do plików wspólnych: swiat.twierdza-olbrzymow v02

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. v02 to nowy projekt od zera (v01 dostała
0/100: „Troche mała jak nie twierdze lodowych olbrzymow”). Pliki v01 zostają w folderze; ich opis jest na końcu.

## Co to jest
Prawdziwa twierdza na Przełęczy Olbrzymów (`frostpeak_pass`, Lodowe Szczyty, 78–86), dom mroźnych olbrzymów i harpii szczytów.
Czarny kamień z blokami niebieskiego lodu, wszystko dla istot pięć razy wyższych od gracza (olbrzym ma ok. 27 st., drzwi 48).
- **Mury**: podkowa **293 × 298 studów** (z krami lodu 313 × 330) otwarta tyłem do góry; ganek na 48 st., zęby do 65; 6 baszt po 95 st.
  (lodowe korony do 113), 2 baszty bramne po 107 (118).
- **Brama = głowa króla olbrzymów**: świecące oczy, żelazna obręcz, lodowa korona do 140 st., kościane rogi, a zamarznięta broda
  obramowuje otwór szer. 34, wys. 56 z dwoma skrzydłami drzwi po 48 st., wpół otwartymi (między skrzydłami ok. 23 st. w świetle).
- **Dolny dziedziniec** (poziom 0): plac główny o promieniu 37 bez przeszkód; na zachodzie kuźnia (piec, komin 66, kowadło, młot, koryto, topory
  i włócznia), na wschodzie zagroda lodowych mamutów (krąg głazów, wejście z kłów, siano, koryto).
- **Górny dziedziniec** (poziom 24): schody olbrzymów (4 stopnie po 6) i **rampa gracza** obok (24°), stół, pod którym się przechodzi, dwie
  **rampy na mury** (25°); ganek prowadzi przez galerie baszt aż do baszt bramnych.
- **Donżon**: trzy kondygnacje, mur do 172, zęby do 185, lodowa korona do **208 st.** W środku **sala tronowa** z v01 (palenisko, kocioł, tron, topór) za
  otwartym wejściem 28 × 50 pod czaszką mamuta. Lodowiec rozsadza wschodni bark: zamarznięty wodospad 82 st., strumień przez dziedziniec, drugi
  wodospad 24 st. na dół.
- Donżon jest wyższy niż zlecone 120–160 st. celowo: przy 156 st. brama (140) zasłaniała go w całości z drogi.

## Kit / import
- **Dwa pliki, jeden wspólny początek (0, 0, 0)** (jak Port Mgieł), Y w górę, 1 j. = 1 stud:
  - `v02_a.glb`: brama, mury, baszty, dolny dziedziniec, kuźnia, zagroda, skały; **31 578 trójkątów**, 55 obiektów, znacznik `world_giants_hold_01__ref`;
  - `v02_b.glb`: donżon, lodowiec, taras, schody, rampy, stół, sala tronowa; **18 353 trójkąty**, 39 obiektów, znacznik `world_giants_hold_keep_01__ref`.
- Razem **49 931 trójkątów** (limit 60 000), największa siatka 2 452. Tylko **47 siatek** i **24 materiały**: mury (`mur_a`, `mur_b` po 7 sztuk), baszty (6 i 2), sztandary (8), misy (8),
  ognie (6 + 2), kry (5) i gniazda (6) to powtórzone obiekty tej samej siatki `twierdza_<nazwa>_<n>` (obrót, czasem skala). Przy wgrywaniu warto użyć jednego
  MeshId na nazwę. Po scaleniu przez import siatki powtórzone mają własne obroty; reszta stoi bez obrotu.
- Początek = oś wjazdu, poziom dolnego dziedzińca, 136 st. za licem bramy. Olbrzymy, mamut, harpie i postacie na renderach są tylko dla skali.
- Budowa: `build_v02.py --ter teren_v02.csv --exposure 0.7`, potem `montage_v02.py "49 931"`. `build_v02.py` korzysta z funkcji `build.py` (v01), więc oba zostają.
  `teren_v02.csv` = wysokości z gry (siatka 8 st.) z proponowaną górą, tylko do renderów.

## Miejsce (zmierzone kodem gry: RegionTerrain, Areas, FrostpeakGen, Spawns)
- Stare miejsce (222, 106) mieści obrys do ok. 170 st.: na zachodzie jest ostroga Bramy Olbrzymów. Ta sama równina na wschód od ostrogi jest jednak płaska
  (y 32,3–34) na x 160…410, z 0…280 i kończy się Granią Południową, więc twierdza **zostaje w tej samej okolicy, przesunięta o 40 st. na wschód i 44 na południe**.
- **`at = { x = 262, z = 150 }`, `rot = 0`**, podstawa y = 33. Gra x = 262 − bx, z = 150 + by. Obrys murów: x 114…410, z 7…305.
- Oś bramy celuje w koniec drogi z tundry (260, −40): schodząc nią, widzi się głowę króla na wprost.
- Od lica bramy do osi traktu 53 st.; najbliższa krawędź traktu 20 st. od obrysu prostokątnego. Odległości od prostokąta obrysu: odrodzenie (430, 44) 22 (od ściany baszty 30), przybycie
  `frostpeak_temple` (417, −14) 28, NPC `scholar` 34, `fp_colossus_south` 36, `fp_saga_stone` 40, skald 47, `fp_colossus_north` 81; grupa `frostpeak_temple_5` (433, 193) 25.
- W obrysie leżą tylko: krąg `thrones` (zastępowany) i grupa `frostpeak_pass_6` (244, 20), która zostaje grupą obozu na placu; do tego 3 węzły zbierania (przeliczą się po kręgach).
- **Zastępuje** (`Logic/FrostpeakGen/Pass.luau`, funkcja `thrones`): `giantsFire`, `thrones`, `Throne_1`, `Throne_2`, `RuneStone_0`…`5`, `GiantsMeal` oraz `PassNest_4` (200, 278).
  Muszą też ustąpić: `Rocks_giants_5`, `_9`, `_13`, `_16`, `Trees_1_0`, `Trees_1_1`, `Trees_2_0`, `Trees_2_1`, `Home_giantStatue_frostpeak_pass_5`, `Home_giantCairn_frostpeak_pass_6`,
  `Home_sigilStone_frostpeak_temple_3` (407, 43; 7 st. od baszty).
- `Data/Areas/frostpeak.luau`: `sites.thrones` → `{ x = 262, z = 174, rot = 0 }` (górny dziedziniec przed salą tronową; zadanie `side_fp_thrones`), krąg `at("thrones", 30)` →
  `{ x = 262, z = 150, r = 150 }`, `{ x = 379, z = 50, r = 30 }`, `{ x = 145, z = 48, r = 30 }`. Prostokąt `frostpeak_pass` rozszerzyć do `{ -200, -240, 400, 310 }`.
  Przenieść `patches` Ground r 16 z dawnej sali, dźwięk ognia `Data/Ambience` (196, 104) na palenisko (262, 234) i dym na komin kuźni (173, 92).

```lua
-- wspólne dla obu: map = "frostpeak", role = "camp", at = { x = 262, z = 150 }, rot = 0, persistent = false
{ id = "giants_hold", model = "world_giants_hold_01", clear = 150,
  ground = { samples = { { 0, 0 }, { 0, -66 }, { -90, -60 }, { 90, -60 }, { 0, -170 }, { -100, 40 }, { 90, 40 } }, sink = 0 },
  pads = { { x = 0, y = -60, rIn = 84, rOut = 92, h = 0, material = "Snow" }, { x = -70, y = -50, rIn = 80, rOut = 90, h = 0, material = "Snow" },
           { x = 60, y = -50, rIn = 80, rOut = 90, h = 0, material = "Snow" }, { x = 0, y = -165, rIn = 26, rOut = 36, h = 0, material = "Snow" } },
  replacesBuilds = { "giantsFire", "thrones", "Throne_1", "Throne_2", "GiantsMeal", "RuneStone_0", "RuneStone_1", "RuneStone_2",
                     "RuneStone_3", "RuneStone_4", "RuneStone_5", "PassNest_4" },
  sites = { "thrones" },
  camp = { area = "frostpeak_pass", kind = "frostGiant", plaza = { { 0, -66, 37 }, { 0, 24, 22 } }, gate = { 2, -136 }, door = { 2, -176 } } },
{ id = "giants_hold_keep", model = "world_giants_hold_keep_01", clear = 0, pads = {} },
```
- Drugi plac (0, 24) leży na poziomie 24: jeśli obóz umie tylko poziom ziemi, zostawić sam dolny.
- Zmierzone na GLB: plac r 38 bez przeszkód (tropy i płyty są płaskie); prosta droga → brama → plac przy x = 2 wolna, najwęziej 8,5 st. w obie strony między skrzydłami drzwi;
  przejście schody → próg donżonu bez progów; obie rampy i ganki od górnego dziedzińca do baszt bramnych da się przejść (skoki wysokości poniżej 2,2 st.).
- Krótki odnóg drogi: `{ points = { 260, -40, 260, 12 }, width = 14, material = "Salt" }`.

## Teren (propozycja, `Data/Terrain/frostpeak.luau`)
- **Góra za plecami**: dziś Grań Południowa kończy się przy x 290 (szczyt ok. +50), więc twierdza stałaby tyłem do niczego. W `ridges[2].pts` zamiast dwóch ostatnich punktów dać:
  `{210,312,84,86}, {266,322,116,96}, {332,322,108,96}, {396,314,84,84}, {452,302,46,64}, {492,294,10,46}`. Sprawdzone w RegionTerrain.new: ściana rośnie od z ok. 280 do ok. 110 st.
  nad przełęczą, siodło z drogą nad jezioro (x 82) bez zmian; tak stoi na renderach. Po stronie jeziora stok schodzi do z ok. 400, więc trasy i drogę patrolu (z 436–462) trzeba potwierdzić testami.
- Dziur nie trzeba. Pady wyrównują tylko falowanie; ostroga na zachodzie (x < 160, z > 90) wchodzi pod mury i ma zostać. Taras (24) jest bryłą modelu, teren pod nim zostaje płaski; tylne narożniki tarasu
  i `turnie` wchodzą w górę.

## Kolizje
- **Chodzone** (najlepiej pudełka): taras z = 24 (x ±121, y 1.6…150); schody 4 stopnie po 6; `rampa` środek x 42.5, (y −55, z 0) → (1, 24), szer. 12; rampy murów: wschodnia x −118…−107 i zachodnia 103…114,
  (y 59, z 24) → (6, 48), potem podest y −8…6; ganki murów z 48 (szer. ok. 10) i galerie baszt (pas 9 st. po stronie wewnętrznej).
- Z siatki (PreciseConvexDecomposition): `mur_*`, `baszta_*`, `brama_baszta_*`, `brama`, `brama_wrota`, `donjon_*`, `turnie`, `taras`, `schody`, `zagroda`, `kuznia`, `tron`. Sprawdzić otwór bramy i donżonu
  (domyślne spłaszczenie by je zamknęło).
- Proste kształty: `misa` (walec r 6), `stol` i `lawy` jak w v01 (pod blatem wolno), `kowadlo`, `koryto`, `palenisko` (pierścień r 10). `lodospad_dolny` i `lodospad_gorny`: ściana.
- Bez kolizji: `brama_glowa`, `brama_rogi`, `czaszka`, `sztandar`, `gniazdo`, `ogien_*`, `bruk*`, `plac`, `kufle`, `topor`, `zbrojownia`, sople. Ganek jest od środka bez poręczy: skok w dół 48 st. na dolny dziedziniec.
- Olbrzym (szer. ok. 15 st.) mieści się między skrzydłami drzwi.
- Gniazda harpii (x, y, z): (−108, −109, 99), (120, −27, 99), (−56, −115, 108), (−107, 88, 99), (44, 72, 95), (27, 74, 141). Przywódca: górny dziedziniec (0, 24, 24); w sali miejsca jest mało, palenisko stoi tuż przed tronem.

## Światła i kolory
- PointLight (Blender x, y, z): misy bramy #FF8033 zasięg 45 w (±31, −169, 30); misy dziedzińca (−46, −99, 30), (50, −101, 30); piec kuźni (74, −58, 12) zasięg 30; misy donżonu (±20, 45, 54); zimne misy schodów #66CCFF
  zasięg 40 w (±32, −30, 57); palenisko (3, 83, 33) i sala (0, 98, 64) zasięg 50; lodospad #59ADFF (−40, 40, 62) zasięg 55, (−50, −18, 16), lodowiec (−36, 56, 136). Najmniej ważne przy oszczędzaniu: lodowiec, sala (0, 98).
- Neon: `zar` #FF5A14, `ogien` #FF8A2C, `ogien2` #FFC25C, `okno` #FFB050, `zimny` #66D4FF; `lod_g` #2E9BE6 (Glass/Ice, lekko świeci).
- `kam` #50576A, `kam2` #687086, `kam3` #2F3440, `plyta` #6C7486, `plyta2` #7C8496 (Slate); `lod` #BFE3F0, `lod2` #86BCD6, `lod3` #3F86B4 (Ice); `snieg` #E4EAF1, `snieg2` #CBD6E4 (Snow); `kora` #4A382C, `drewno` #7A5638, `sloj` #B48A5C (Wood);
  `metal` #2B2B30 (Metal); `kosc` #DCD0B4; `futro` #4E3F36, `baner` #6E2438, `znak` #D9C9A0 (Fabric).
- Bez krwi, krzyży, szubienic i prawdziwych run: znak sztandaru (dwa daszki, trzy zęby, linie) jest wymyślony, sztandary wiszą płasko na ścianach, okna są gładkie, kości stare i czyste.

## docs (PROGRESS / SESJE)
- 2026-12-23 swiat: Twierdza Lodowych Olbrzymów v02 (Blender, 2 pliki, 49 931 trójkątów, mury 293 × 298 st., donżon 185 st., brama z głową króla olbrzymów, dwa dziedzińce, chodzone mury), montaż
  `art/zespol/swiat/twierdza-olbrzymow/v02_montaz.png`.

---

# Archiwum: v01 (odrzucona, 0/100)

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
