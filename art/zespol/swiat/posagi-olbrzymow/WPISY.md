# Wpisy do plików wspólnych: swiat.posagi-olbrzymow v01

## v02 (2026-12-24, po przeglądzie „z oczu gracza”: 63/100)
Ten sam środek, obrót, skala w grze (1,42), droga, kładka, schody i stół szczytowy.
- **Olbrzymy wyrzeźbione na nowo** (pola SDF z `../rzezba.py`): twarz z brwiami i brodą, barki, fałdy szaty, dłonie. **Plecy**
  warte obejrzenia (gracz ze Szczytów widzi je pierwsze): płaszcz w głębokich fałdach, futrzany kołnierz, warkocz, okrągła
  kamienna tarcza z zygzakiem, śnieg i sople; nadproże zdobione też z tyłu.
- **Ciemne płyty rozbite**: gładki blok 58 za każdym olbrzymem zniknął (został niski pień kamieniołomu przy (±26, 17)); pozostałe
  skały z ławic, z półkami i śniegiem. Filar skalny pod końcem nadproża stoi teraz przy (±42.5, 3).
- **Krawędź szczytu**: niski murek z ciosów i stojące kamienie z ryciną, dwa kamienie bramne przy (±13.5, 64), droga wolna.
- **Sześć wielkich mis ogniowych** (`BOWLS`: (±10.6, −15.6), (±10.4, 14.6), na stole (36.6, 33.4) i (36.6, 48.6)) zamiast
  latarni przy młotach i na stole.
- Plac: brukowany krąg z ryciną wokół (0, 41), r 11 (płaski). Głowa trzeciego olbrzyma stoi zapadnięta po brodę przy drodze (−19.5, 24),
  większa (×1,3); tors z tej samej rzeźby co olbrzymy.
- Przesunięte: sosny (8, 50)→(46, 58), (22, 62)→(24, 58.5), (59, 24)→(57, 24), usunięta (−28, 22); kopce (24, 30)→(27.5, 26.5),
  (−18, 52)→(−28, 58), (52, 62)→(52, 60).
- Kolory skał #626973 / #757C86 / #525963, nowy `zar` #FF7A30 (Neon). Światła mis: 28 / 1,8, #FF9447, na z 6,6 (stół 9,6); latarnie kładki z 6,5.
- Kolizje: misy (walec r 2,3, h 5), każdy kamień krawędzi (murek do 2,7: przeskakiwany), kamienie w narożach stołu, głowa r 5,4 h 12.
- 33 815 trójkątów, 14 obiektów (głowy olbrzymów osobno: `posagi_glowy`), każdy < 5 000. `v02.glb`, `v02_1..4.png`, `v02_montaz.png`.

Nie edytowałem plików wspólnych. Poniżej jest to, co trzeba dopisać przy wstawianiu do gry. To pierwsza wersja i od razu
duża, zgodnie z lekcją z obozów (małe v1 dostały 22–32, powiększone 100).

## Co to jest
Brama na grani Szlaku Olbrzymów (Mroczny Bór → Lodowe Szczyty, poziom 75). Podejście kończy się ostatnim biegiem
wykutych schodów i starą kładką z desek i liny nad szczeliną. Dalej jest mały płaskowyż szczytowy. Droga (12 studów,
wolna) przechodzi tam między dwoma kolosalnymi olbrzymami wykutymi w łupkowej skale. Każdy ma ~50 studów, szatę
z pasem, surową, zmarszczoną twarz, brodę z opaską i gładką kamienną obręcz na głowie. Zewnętrzną dłoń trzyma
na wielkim kamiennym młocie, który stoi obuchem w dół na cokole. Wewnętrzną ręką każdy podtrzymuje nad drogą swoją
połowę pękniętego nadproża. Brakujący środek leży przy drodze, rozbity na dwie części. Śnieg leży na barkach, głowach,
młotach i nadprożu, a sople zwisają z nadproża, dłoni, bród i cokołów. Na płaskowyżu stoi trzeci olbrzym, strzaskany
na wysokości kolan. Jego tors leży na wznak, a głowa na policzku przy drodze. Są też kopce olbrzymów (jak
w PassTerrain), sosny pochylone przez wiatr, zaspy i podwyższony stół szczytowy z kamiennymi schodkami, najwyższym
kopcem i dwiema latarniami. Ornament na nadprożu i pasach to wymyślony zygzak z kropkami. Nie ma tam liter, symboli
religijnych, krzyżujących się belek ani niczego, co wisi (latarnie stoją na słupach).

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **13 566 trójkątów** (limit ~30 000; największy obiekt `sosny` 2 756),
  11 obiektów `posagi_<element>` i sześcian 1 stud `world_giant_statues_01__ref` w początku sceny (znacznik do
  ustawienia, nie renderować). Każdy obiekt ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur).
  Początek obiektu to środek dołu. Obiekty: `olbrzym_zachodni` 1406, `olbrzym_wschodni` 1406 (posąg, cokół, młot,
  śnieg, sople, kamienna latarnia przy drodze), `nadproze` 1438 (dwie połowy nad drogą i zwalony środek z gruzem),
  `olbrzym_obalony` 942 (cokół z nogami, tors, głowa przy drodze), `skaly` 998 (turnie, z których wykuto olbrzymy,
  i zaspy), `plaskowyz` 1718 (płyta szczytu, bruk drogi, zaspy, wychodnie), `schody` 780 (12 stopni, policzki skalne,
  ściany i dno szczeliny), `kladka` 736, `szczyt` 714, `kopce` 672 (6 kopców), `sosny` 2756 (13 sosen).
- Proponowana nazwa: `world_giant_statues_01` (Data/WorldModels).
- Kolory (do `KitColors`): granit olbrzymów `granit` #7A7F88, `granit2` #636872 (fałdy, broda, włosy, młot,
  nadproże), `granit3` #9297A0 (krawędzie, pas, obręcz), `twarz` #848993, `oczy` #1C1F27 (oczodoły, usta), `rzezba`
  #3A3E48 (ornament); łupek `skala` #4E545B, `skala2` #5C6168, `skala3` #3C4149; `bruk` #7E7B76, `bruk2` #6A6762,
  `stopnie` #8A8781; `snieg` #DCE5F0 (chrop. 0.7), `snieg2` #C3CEDD (płyta szczytu), `lod` #8DB8DA (sople, chrop. 0.15);
  `deski` #6B5844, `deski2` #58483A, `belki` #3B2A1F, `lina` #A8946C, `metal` #2A2A2E (chrop. 0.5, metal 0.5);
  sosny `kora` #3E3228, `igly` #24442F, `igly2` #203C2A, `igly3` #2B4C35 (odcienie sosen z kierunku C).
- Neon: `ogien` #FFB35C (szybki latarń). Światła (PointLight #FFA857, zasięg ~16, średnie), Blender (x, y, z) → gra
  (x, z, −y): latarnie przy cokołach (±10, −13.6, 4.2), kładka (±6.7, −49.6, 6.1) i (±6.7, −36.4, 6.1), stół szczytowy
  (35.6, 34, 6.2) i (35.6, 48, 6.2).

## Układ modelu
- Początek to oś drogi między olbrzymami na poziomie płaskowyżu (z 0). Podejście z Boru biegnie od −Y (gra +Z),
  zejście do Szczytów w stronę +Y (gra −Z).
- Obrys x −69…77, y −70…70 (**146 × 140 studów** z koronami sosen; płyta szczytu 130 × 136). Wysokość: nadproże 54.2,
  śnieg na nim 55, turnie za olbrzymami do 58.4. Najniżej leży dno szczeliny (−16.5).
- Strefy (Blender x, y):
  - schody y −70…−48: 12 stopni po 0.7 / 1.6, od −8.4 do 0, szer. 16;
  - szczelina i kładka y −48…−38;
  - przedpole y −38…−14;
  - olbrzymy na x ±17 (cokoły x ±8…±34, y −12…9), a za nimi wąwóz (droga między skałami, 18 wolnych studów)
    do y ≈ 21;
  - plac szczytowy y 21…66;
  - stół szczytowy x 34…56, y 30…52, wys. 3.2, schodki od strony drogi;
  - trzeci olbrzym (−38, 40), tors (−50, 20), głowa (−19.5, 24);
  - kopce (−44, −24), (30, −30), (−46, 10), (24, 30), (−18, 52), (52, 62) i najwyższy na stole (47, 42).
- **Otwarte pola pod spawn** (celowo puste): przedpole x −28…−9 i 9…28, y −36…−16 (poza gruzem nadproża na
  (−15, −23)) oraz plac szczytowy x −28…32, y 22…64 (poza głową, kopcami i dwiema sosnami).

## Proponowane miejsce (Data/Terrain/Passes.luau `szlak_olbrzymow`, Data/WorldWays.luau, Data/WayDangers.luau)
- Na szczyt szlaku: znacznik w **punkcie 11** (x −30, z −3130, podłoga 80), z = 0 modelu na wysokości 80.
  Obrót wokół Y o **+19.7°** (`CFrame.Angles(0, math.rad(19.7), 0)`), żeby oś +Y modelu (gra −Z) szła wzdłuż szlaku
  od punktu 10 do 12. Stopa schodów (y −70, wys. 71.6) wypada wtedy przy punkcie 10. Proponuję `floor[10]` 68 → 72,
  żeby wykute schody `stairs` (7 → 10) dochodziły do pierwszego stopnia modelu.
- Model zastępuje te proceduralne części z `PassTerrain`:
  - `hollows = { { at = { 11, 0 }, half = 24, len = 40 } }`: kotlina jest za mała. Trzeba ją poszerzyć do
    `half = 72, len = 140` z płaskim dnem 79.2 albo dać płaski stół terenu pod obrysem.
  - Kopiec `cairns` `{ at = { 11, 0.45 }, off = 15, h = 16 }`: usunąć, bo model ma 7 własnych kopców.
  - `walls` (gap 6) i `ledges` `{ from = { 8, 0.2 }, to = { 10, 0.6 } }` w obrębie obrysu: ściany zastępują turnie
    modelu, a półkę trzeba skończyć na `{ 10, 0 }`.
- **Schronisko** (`hut = { at = { 11, 0 }, off = -15 }`) stoi w obrysie, w wąwozie za zachodnim olbrzymem. Trzeba je
  przenieść za plac, na `{ 11, 0.9 }` lub `{ 12, 0.1 }` z tym samym `off = -15`. Plac kończy się 66 studów za
  punktem 11.
- WayDangers `szlak_olbrzymow`: elita mroźnego olbrzyma `{ at = { 11, 0.05 }, off = 5 }` trafiłaby między cokoły na
  drodze. Lepiej `{ at = { 11, 0.45 }, off = 0 }` (środek placu szczytowego). Yeti `{ 11, 0.4 }` mogą zostać, bo są
  na placu.

## Teren (dla teren-kompozytora)
- Płyta szczytu (górą z 0, boki do −10, skośne): teren pod jej obrysem najwyżej −0.2 (79.8), a wokół −0.8…0, żeby
  boki płyty schowały się w śniegu. Materiał terenu wokół: Snow (jak `turn.look` szlaku).
- Schody: teren pod blokiem schodów (x ±11, y −70…−48) najwyżej −8.6 (71.4). Policzki skalne siedzą w zboczu.
- **Otwór: szczelina** x −18…18, y −48…−38 (gra z 38…48 po obrocie): teren niżej niż −16.5 (63.5). Model ma
  własne ściany i ośnieżone dno na −16.
- Turnie modelu stoją na z −1.5 i mogą wchodzić w ściany kanionu szlaku.

## Kolizje / rozgrywka
- Proste pudełka kolizji:
  - cokoły olbrzymów 26 × 21 × 3 (x ±8…±34, y −12…9);
  - posąg: walec szaty r 8 do wys. 23, potem pudło 18 × 10 × 14 tułowia;
  - młot: pudło 6 × 11 × 8.5 na cokole;
  - turnie: Hull albo kilka pudeł;
  - kopce: pudło 0.6·h × 0.6·h × h;
  - trzeci olbrzym: cokół 20 × 17 × 3 i szata r 8 do 10; tors 16 × 16 × 8; głowa kula r 5;
  - zwalony środek nadproża: 10 × 6 × 5;
  - stół szczytowy 22 × 22 × 3.2 i schodki jako klin;
  - pnie sosen: walec r 1;
  - słupki latarń.
- Kładka: pokład x ±6.3, y −49.2…−36.8 na z 0.05 (jedna deska krótsza z prawej, bez dziury w kolizji).
  Niewidzialne barierki x ±7.2, wys. 5, od y −50 do −36, żeby nie spaść w szczelinę.
- Schody: klin kolizji od (y −70, z −8.4) do (y −48, z 0) albo terrain stairs.
- Bez kolizji: nadproże (wysoko), śnieg, sople, gruz drobny, korony sosen, zaspy, bruk (podłogą jest teren lub płyta).
  Płyta szczytu: CanCollide false, jeśli podłogę robi teren na −0.2. Inaczej trzeba dodać płaską część kolizji
  górą na z 0, bo zaspy na płycie podnoszą jej „Box” do 2 studów.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Posągi Olbrzymów v01 (Blender, 13 566 trójkątów, 11 obiektów, obrys 146 × 140 st., olbrzymy
  50 st.). Montaż `art/zespol/swiat/posagi-olbrzymow/v01_montaz.png`.
