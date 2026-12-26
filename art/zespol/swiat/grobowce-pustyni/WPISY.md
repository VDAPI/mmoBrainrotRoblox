# Wpisy: swiat.grobowce-pustyni v02 (2026-12-26)

Przebudowa od nowa (v01: małe pudełkowe grobowce w jednym beżu, ciasna aleja, goła ziemia Elity). Ta sama nazwa
`world_desert_tombs_01`, ten sam początek (środek dziedzińca), obrót, skala 1,48 i miejsce.

- **Wielki grobowiec**: fasada 52 st. sztuki (77 w świecie) w samotnej skale (do 94, w świecie 139): schodkowy portal, maska
  króla w koronie nad zapieczętowanymi drzwiami z turkusową pieczęcią, galerie, żłobiony gzyms, dwa siedzące kolosy w malowanych
  niszach (wschodni bez głowy, głowa leży pod podium), wschodni narożnik urwany. Podium 3 st., schody z rampą w kolizji.
- **Droga**: 20 st. szeroka (30 w świecie), dwa pylony (jeden złamany), sześciu bazaltowych strażników z tarczami (4 z głowami,
  1 bez głowy, 1 złamany), niskie mury. Bez zapadniętej alei: **nie ma już dziury w terenie** (`holes` usunięte).
- **Dziedziniec**: pieczęć z koroną, złamana kolumnada, dwie pary kolumn z architrawem.
- **Miejsce Elity**: okrągła arena z promienistych płyt, sześć malowanych stel, cztery paleniska, popiersie trzeciego króla po
  pierś w piasku.
- **Boczne grobowce**: otwarty (wschód, można wejść, zimne światło nad trumną), zawalony (zachód), zasypany do nadproża (SW).
- Znak królestwa: korona o pięciu ostrzach (wymyślona; żadnych hieroglifów, run ani symboli religijnych).
- **Piasek**: wydmy to teren gry (`pads`, `Sand`), model niesie tylko piasek na kamieniach (`piasek`, materiał Sand).
- Posadzki 0,3 nad ziemią, `sink = -0.12`; kolizje spisuje sam `build.py` (`SOLIDS`), światła `TOMB_FIRES` w `world_models.py`.

**Poprawki po krytyce (ta sama wersja v02):**
- Włócznie strażników: ciemny brąz, odchylone na zewnątrz, grot pod opaską, zawsze po stronie dalszej od wejścia (żaden
  drzewiec nie krzyżuje się z opaską; pas strażnika malowany, nie złoty).
- Król areny (`ruined_head`): inna, zniszczona twarz (jedno oko, ułamany nos i broda, pół korony), z tyłu plisowana chusta
  z trzema ciemnymi opaskami i pęknięciem, zaspa po północnym barku, ostrze korony w piasku.
- Trzy otwarte stojące trumny z owiniętymi postaciami (`coffins`): dwie przy drodze, jedna przy schodach. Bez krwi.
- Nowe znaki: klepsydra popiołu, żmija piaskowa, misa ognia (wymyślone); korona została na mniej więcej połowie miejsc.
- Urwane mury to schodkowe warstwy ciosów (`broken`), pojedyncze kamienie mają tępy przełom (`snapped`).

30 088 trójkątów, 36 siatek, największa 4 568. Koła (świat, zmierzone środkiem ciała): plac 16,0 → 23,7, Elita 24,5 → 24,8,
wejście 22 → 30, plac do Elity 22 → 36. Ozdoby `wywerna` i `runa2` przeniesione na zachód.

Budowa: `build.py --ver v02`, potem `tools/kit/world_models.py … world_desert_tombs_01`.

---

# Historia: v01

# Wpisy do plików wspólnych: swiat.grobowce-pustyni v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu
duża (lekcja z obozów: małe modele 22–32, duże 100).

## Co to jest
Nekropolia wymyślonego królestwa pustyni popiołu, w połowie zasypana popiołem wulkanu. Od południa stara droga
schodzi rampą do **zapadniętej alei procesyjnej** (20 st. szerokości, dno 2.4 st. pod terenem, mury oporowe
z tablicami glifów), wzdłuż której stoi 10 strażników z głową wymyślonej bestii (popielny smok z baranimi rogami
i grzebieniem, żarzące się oczy u całych): 4 całe, 2 bez głów (głowa leży obok), 2 złamane w pasie (tułów leży na
płytach), 2 z samych stóp na cokole. Schody prowadzą na **dziedziniec**: szeroki plac z popękanych płyt,
z wpuszczoną w posadzkę pieczęcią (pierścienie i trzy pary szewronów, trójdzielna), 4 kamienne paleniska z żarem
i zrujnowana kolumnada po bokach (2 kolumny z architrawem, kolumny złamane, jedna przewrócona w rząd bębnów).
Na północy **wielki grobowiec**: 3 stopnie na podium, portal-pylon, **zapieczętowane bazaltowe drzwi** z zimnym
turkusowym pierścieniem-pieczęcią (rabusie odłupali róg, łom leży na stopniu), 2 leżące bestie-strażnicy przy
schodach, 2 bazaltowe obeliski na rogach podium, wielkie palenisko na szczycie (~30 st.), zawalony róg drugiego
stopnia z gruzem. Trzy **mniejsze mauzolea** ze stopniami i ciemnymi otwartymi wejściami (W, E, SW; SW w połowie
zawalone), drzwi leżą rozbite przed wejściem. **Obeliski** z wymyślonymi glifami (szewrony, zygzaki, fale,
sześciokąt z szewronem, „ziarno”, trójkąt z belką, pazury, podwójny pierścień) stoją lub przechylają się
w wydmach popiołu; przy wylocie alei para bazaltowa (jeden cały, drugi złamany, czubek leży w popiele).
Na SE **porzucony wykop rabusiów**: dół do zakopanego nadproża grobowca, trójnóg z linką i koszem, drabina,
łopata wbita w hałdę, kilof, zwoje liny, latarnia na skrzyni, worki, wyciągnięte urny na płachcie, pęknięte
wieko sarkofagu. Urny (gliniane i alabastrowe, całe, leżące, rozbite) rozrzucone po całości.

Bez krwi i gore, bez prawdziwych symboli religijnych: żadnych krzyży (sprawdzone ramy, drabina, trójnóg, kilof,
kolumny z architrawem), ankh, oka w trójkącie, dysku słońca z kropką ani pentagramów. Głowy strażników to
wymyślona bestia, nie bóstwa egipskie.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **27 261 trójkątów** (limit ~30 000; największa siatka 3 376 < 5 000),
  15 obiektów `grob_<element>` + sześcian 1 stud `world_desert_tombs_01__ref` w początku sceny (znacznik, nie
  renderować). Każdy obiekt ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek
  obiektu = środek dołu:
  `aleja` 3376 (płyty, rampa, schody, mury, słupy bramy), `straznicy_z` 2898 / `straznicy_w` 2894 (po 5 posągów),
  `grobowiec` 3282, `dziedziniec` 1460, `kolumny` 1464, `paleniska` 2124 (9 palenisk), `obeliski` 1576 (7 obelisków + złamany z czubkiem w popiele),
  `mauzoleum_z` 742, `mauzoleum_w` 766, `mauzoleum_pd` 733, `urny` 2402, `wykop` 1484, `wydmy` 992, `gruz` 1068.
- Proponowana nazwa: `world_desert_tombs_01` (Data/WorldModels).
- Układ (Blender (x, y, z) → gra (x, z, −y)): początek = **środek dziedzińca na poziomie terenu**. Obrys z wydmami
  x −73.7…72.5, y −81.8…72.4 (gra: z −72.4…81.8) = **146 × 154 studów**; zabudowa bez wydm ok. 130 × 150.
  Wysokość 30.5 (płomień na szczycie grobowca; dach korony 25), najniżej −4.8 (zakopane podstawy obeliskow).
  Strefy (Blender x, y): dziedziniec x −27…27, y −10…10; wielki grobowiec x −24…24, y 10…56 (drzwi (0, 21));
  aleja x −10…10, y −72…−10 (rampa y −72…−58, schody y −15…−10); mauzolea W (−50, 30), E (50, 32), SW (−46, −44);
  wykop (40, −46); obeliski przy wylocie (±18.5, −79).
- **Otwarte pola pod spawn** (celowo puste): dziedziniec (środek 40 × 16 bez przeszkód), zachód x −66…−30,
  y −24…16, wschód x 30…66, y −26…18, aleja (12 st. wolnego przejścia między cokołami).
- Kolory (nowe do `KitColors`): kamień `piaskowiec` #B9A98D, `piaskowiec2` #A08F74, `piaskowiec3` #CDBD9E,
  `rzezba` #5E5042 (glify), `sadza` #3A322C, `bazalt` #3E3D44, `bazalt2` #55535C, `czern` #0C0A09 (wnętrza wejść,
  nisze, dół wykopu); płyty `plyta` #9C9282, `plyta2` #928878, `plyta3` #A69C8D, `szczelina` #2A231E;
  popiół `popiol` #A8A097, `popiol2` #8E877F, `popiol3` #B5AEA4, `popiol4` #948D84, `ziemia` #6A5E52,
  `ziemia2` #7E7062; brąz palenisk `braz` #8A6A44 (metal 0.25), `metal` #3A3836; drewno `drewno` #7A6A58,
  `belki` #5A4C3E, `deski` #8E7E68, `kora` #5E5246, `lina` #A8946C, `worek` #A8966E, `plotno` #CFC2A2,
  `plotno2` #B3A584; urny `dzban` #A8603E, `dzban2` #C47C52, `dzban_c` #5A3426, `alabaster` #D8CFBC; `wegiel`
  #221D1B, `wegiel2` #332C28.
- Neon: `zar` #FF5A14 (żar w misach, oczy strażników i bestii), `plomien` #FF7A1E i `plomien2` #FFB04A (płomienie),
  `ogien` #FFB35C (latarnia), `tur` #6BE0FF (pieczęć na drzwiach; ten sam turkus co piramida w `AshenGen/Necropolis`).
- Światła (PointLight, Blender x, y, z): paleniska dziedzińca (±19, −7.5, 5.9) i (±19, 7, 5.9), przy drzwiach
  (±6.2, 16.4, 5.8), przy wylocie alei (±13.6, −74.6, 5.1) — ciepłe #FF8C40, zasięg ~16; palenisko na szczycie
  (0, 40, 30.5) mocniejsze, zasięg ~30; latarnia rabusiów (37.5, −52.6, 2.8) słaba, zasięg ~10. Opcjonalnie słabe
  turkusowe światło przed drzwiami (0, 18, 5.6), zasięg 10. Lista: `LIGHTS` w `build.py` (wypisuje ją przy budowie).
  Opcjonalnie ParticleEmitter iskier nad paleniskami (lekki).

## Gdzie w grze (Spalone Pustkowia, `ashen_tombs` 66–70)
- Obszar `ashen_tombs` (`Data/Areas/ashen.luau`, `decor = "necropolis"`) ma dziś proceduralną nekropolię z
  `Logic/AshenGen/Necropolis.luau`: piramidę (`pyramid` 610, 178, punkt orientacyjny), aleję strażników
  `ProcessionAvenue` (603, 66), dwa zapadnięte dziedzińce `courtyardWest` (470, 196) i `courtyardEast` (724, 214)
  oraz grobowce w skarpie `rockTombs` (520, 286). Ten model **zastępuje `courtyardWest` i `ProcessionAvenue`**
  (aleja strażników z bazyliszkowymi głowami); piramida, wschodni dziedziniec i grobowce w skarpie zostają.
- Propozycja: początek modelu w **(455, 175)**, obrót Y **−90°** (`CFrame.Angles(0, math.rad(-90), 0)`), czyli
  wylot alei na zachód, ku przybyciu obszaru (346, 185); tył wielkiego grobowca patrzy na piramidę (~55 st. odstępu
  do jej podstawy). Kryjówka `ashen_sunkengrave` (540, 138) zostaje poza obrysem; `Env.clear` na obrysie modelu.
- Wykop rabusiów pasuje na miejsce zadania („co rabusie wyciągnęli z grobu”), zapieczętowane drzwi na przyszły
  loch/wejście (dziś ściana).

## Teren (dla teren-kompozytora)
- Aleja jest zamodelowana poniżej 0 (płyty na −2.4, podsypka do −3.15): teren musi zostawić **otwór w prostokącie
  x −11.6…11.6, y −72…−10** (gra: x −11.6…11.6, z 10…72 przed obrotem) albo obniżyć tam teren poniżej −3.2.
  Rampa schodzi od 0 przy y −72 do −2.4 przy y −58, schody wracają na 0 przy y −10.
- Reszta stoi na płaskim 0: posadzka dziedzińca wystaje 0.15, podium grobowca 1.2. Dół wykopu to czarny dysk na 0
  (nie trzeba dziury w terenie). Wydmy `grob_wydmy` sięgają −0.25 — można je zastąpić wzgórkami terenu.

## Kolizje / rozgrywka
- Proste pudełka: mury alei (pudło na każdy bok, x ±10…±11.6, do 0.9), cokoły strażników (3.8 × 3.8 do 1.8)
  i posągi (pudło 4 × 2 do wys. ~11), leżące tułowie (pudła), słupy bramy, schody (rampa jako klin),
  podium i stopnie grobowca (pudła po stopniach), pylon i drzwi (drzwi pełne), bestie (pudło 5.8 × 10 × 6),
  mauzolea (pudło na stopień), kolumny (walce r 1.1) i architraw, obeliski (pudła), paleniska (walec r 1.7),
  trójnóg i skrzynie wykopu, duże bloki gruzu.
- Bez kolizji: płyty posadzki (teren / jedna płyta), glify, płótna, liny, drobne urny i skorupy, drobny gruz,
  bębny przewróconych kolumn (albo niskie pudło), dół wykopu, wydmy (teren), drabina.
- Ciemne wejścia mauzoleów (`czern`) to płaszczyzny na ścianie: wejść się nie da; mogą być punktami wyjścia mumii.
  Nisze w ścianach grobowca też tylko dekor.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Grobowce Pustyni v01 (Blender, 27 261 trójkątów, 15 obiektów, obrys 146 × 154 st.),
  montaż `art/zespol/swiat/grobowce-pustyni/v01_montaz.png`.
