# Brief: bossy.kurhan-hrimvalda (miejsce walki bossa świata)

## Jak jest dziś (z kodu, 2026-12-23)
- `Data/WorldBoss.spots[1]` `icewatchPlateau`: mapa `frostpeak`, środek **(490, 360)**, promień **70** (arena i smycz), wolne 60 st. środka.
  `fighterReach` 30 (krąg walki r 100, bez PvP), pasek bossa do r 160. Przedsionek bez PvP: d 20, r 16, od północy (lokalne −Z).
- Wygląd: `Logic/WorldGen/WorldBossArena.luau`, jeden Build z klocków: 11 kamieni 9–12 st., 22 ściany 26–36 st., lodowy łuk 20 st., dwa sztandary.
  Boss ma **68 st.** z koroną (`look.size = 6`), więc wystaje ponad całe swoje miejsce, a z drogi widać szarą zagrodę.
- Teren (`teren.csv`, siatka 6 st. z `RegionTerrain`): w r 80 wysokość 30,9–33,2, czyli płasko na ok. 32. Na zachodzie koniec Grani Południowej
  (372, 288; do ok. 51), na północy od z 250 tarasy Świątyni (36–48), na południu wzgórze Strażnicy (43), **wschód pusty** do ok. x 800.
- Drogi: znad jeziora (120, 440) → (260, 436) → (400, 462) → (500, 520) → (562, 570), 133 st. od środka; patrolowa z narożnikiem (548, 476),
  129 st. Przyjścia: (454, 494), (405, 465); odrodzenie (430, 44). Sąsiedzi: Twierdza Lodowych Olbrzymów (262, 150; donżon 185–208 st.),
  Lodowa Strażnica (576, 570), Posągi Olbrzymów na Szlaku, ponad 1300 st. dalej.

## Zasięgi walki
Pięść stożek 16, tupnięcie 16 + fala `hv_stompRing` do 34, kolce 3 × 50 × 7, lawina 5 × r 9, wspólny cios r 10, piętna r 10, zimowy oddech 34 (±60°),
oszczepy 70, deszcz odłamków w r 50, ściany lodowca 140 × 124 (cała arena). Dłonie sięgają 25–39 st. od osi, w ryku na wys. 56.
**Wniosek:** płasko i pusto w r 78, nic wyższego niż 0,1; pionowe rzeczy od r 78.

## Budżet
Zlecenie: ≤45 000 trójkątów z kopiami, ≤300 części, siatka ≤5 000, ≤24 siatki, ≤4 materiały na powtarzany obiekt, ≤10 lamp.
Dla porównania: Twierdza 49 931 (2 pliki), obozy ok. 31 000. `tests/worldmodels.spec` dopuszcza obóz do 32 000, siatkę do 20 000.

## Pomysł
**Korona na śniegu.** Z daleka miejsce jest jedną ogromną koroną; jej zębami są oparcia siedmiu tronów martwych królów olbrzymów. Trony są puste,
na siedziskach leżą złote korony. Od wschodu stoi kurhan: okrągłe wieko pękło na dwie połowy, w bramie sterczą zęby rozbitego lodu, w głębi bije
błękit, a nad bramą wznosi się tron Hrimvalda (216 st.), jedyny bez korony, bo ma ją na głowie. Wzdłuż wejść klęczą zamarznięci hołdownicy.
Od Posągów odróżnia je pustka (nie ma rzeźb postaci), od Twierdzy brak murów, bram i czerwonych sztandarów.

## v4 (właściciel o v3: „Znacznie wieksze, bo to duzy boss”)
Plac o promieniu 135, środek przeniesiony na (680, 304), dziewięć tronów, król 392 st., brama 108 × 120. Liczby wyżej opisują v3 i stan gry; aktualne są w `WPISY.md`.
