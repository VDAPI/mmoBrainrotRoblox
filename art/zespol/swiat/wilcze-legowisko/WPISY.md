# swiat.wilcze-legowisko v03 (2026-12-26, po krytyce 84)

`build_v03.py` → `v03.glb`, **30 861 trójkątów**, 17 obiektów, 37 siatek w grze. Obrazy: `widoki_v03.py` → `v03_1_wejscie.png` … `v03_4_z_gory.png`.
- Wodospad spada do własnej misy u stóp skały, stamtąd strumień z kamieniami na brzegach i małym progiem płynie do sadzawki (`STREAM`).
- Rampa ma jedną skórę z darni z wymalowaną wydeptaną ścieżką, od ziemi po Skałę Wycia (bez luźnych prostokątów).
- Skała przewodnika stoi na skraju koła Elity (`LOOK`), 3,5 studa nad ziemią, z dwoma stopniami; pochylony głaz ze śladami pazurów i
  czaszka wielkiego jelenia za nią. Środek koła (`ELITE`) jest płaski i pusty.
- Skała Wycia to jeden zwężający się nawis wyrastający z turni. Dwa kły ułamane, jeden rozszczepiony, jeden mocno pochylony.
- Ślady pazurów leżą na skale (raycast), każdy zestaw inny. Mech na dachach jam leży na skale (`drape`).
- Kamienny wilk to element zestawu `world_seat_set_wild_01` (`ozdoby-siedzib/build_wild.py`): niższy, pysk prawie zamknięty, uszy
  wyraźne, ogon wzdłuż cokołu; obrócony przodem do wejścia (yaw 130 → 50). Pozostałe 20 elementów zestawu bez zmian.
- Koła (świat): największe 30,4 → 28,8, Elita 29,1 → 28,3, plac 20,8 bez zmian, boczne 26,1 i 25,0; wejście 29 → 40.

Poprawki v03 po trzeciej krytyce (89), koła i wejście bez zmian:
- Głazy na łące osadzone w najniższym punkcie gruntu wokół nich, mech leży na skale (`drape`).
- Skała Wycia: spód z kilku dużych, jaśniejszych płaszczyzn (`skala_w`), bez pęknięć i luźnych bloków, jeden czubek.
- Czaszka jelenia zaklinowana dwoma kamieniami.

Poprawki v03 po drugiej krytyce (85), koła i wejście bez zmian:
- Skały bramy (`gatestone`): trzy warstwy w trzech szarościach, półki z mchem, pęknięcia; ślady pazurów to ciemne rysy leżące na jednej
  ścianie środkowej warstwy (`seam`: każdy róg na skale, nic nie mostkuje szczeliny).
- Wielka czaszka jelenia od nowa (`stag_skull`): zwężony pysk, oczodoły, łuk brwiowy, poroże na grubych nasadach; oparta o wyższy głaz.
- Kły: ostatnia warstwa wyrasta z poprzedniej i jest w tym samym kolorze, bez wystającej krawędzi. Spód Skały Wycia jaśniejszy, z
  pęknięciami, półkami i mchem na krawędziach.
- Wodospad wypływa z ciemnej szczeliny pod omszałym nadprożem.

# swiat.wilcze-legowisko v02 (2026-12-26, po krytyce 83)

`build_v02.py` → `v02.glb`, **29 009 trójkątów**, 17 obiektów, 35 siatek w grze, czubek sosny 78,8. Obrazy: `widoki_v02.py` → `v02_1_wejscie.png` … `v02_4_z_gory.png`.
- Układ, obrys, skala 1,5, rampa, Skała Wycia, sadzawka, trzy jamy: bez zmian miejsca.
- Ziemia i ścieżki pomalowane w siatce trawy (trzy odcienie, lekko wgłębione), koniec płyt z ciemnym brzegiem. Odcisków łap nie ma.
- Turnia ciemniejsza i wyższa o ok. 13; środkowa jama to wielka paszcza jaskini: złamane brwi, skalne zęby, korona odłamków.
- Kości prawdziwej wielkości, czyste; stos przed wielką jamą. Ślady pazurów na głazach bramy, węgarach jam i pniach.
- Świerki w miejscu okrągłych dębów (te same pnie w kolizji), trzy nowe: (−60,5, 12), (−22,5, −53,5), (23, −52,5).
- Skała przewodnika: płaska skała na niskim wzniesieniu (−5, −9), środek koła Elity.
- Usunięta strużka, która szła pod górę wału.
- Koła (świat): plac 20,8 bez zmian, największe 29,5 → 30,4, Elita 28,6 → 29,1; dwa boczne 25,5 → 25,0 i 25,0 → 24,7; wejście 29, plac do Elity 40.

Poniżej wpisy v01 (ustawienie w grze, kolory wspólne).

# Wpisy do plików wspólnych: swiat.wilcze-legowisko v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Dom wilków na Wilczych
Wzgórzach (`meadows_wolfhills`, 3–7, wilki i rysie), PLAN §10: „legowisko w skałach, ogryzione kości zwierzyny,
wydeptane ścieżki w trawie, samotne drzewo do wycia”. Dzikie i naturalne: bez budynków, bez latarni, bez krwi (kości
stare i czyste). Człowiek i wilki na renderach służą tylko do skali i **nie ma ich w GLB**.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **27 273 trójkątów** (limit ~30 000, każdy obiekt < 5 000), 16 obiektów
  `legowisko_<element>` + sześcian 1 stud `world_wolf_den_01__ref` w początku sceny (nie renderować). Każdy obiekt ma
  własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu.
  - `turnia` 3512 (pięć głównych kłów i trzon pod Skałą Wycia);
  - `skrzydla` 2008 (niższe kły po bokach i z tyłu);
  - `skala_wycia` 188; `rampa` 1230 (naturalna rampa i skały pod nią); `nory` 480 (trzy jamy); `glazy` 914 (z bramą);
  - `murawa` 1096 (trawa z wałami kotliny); `sciezki` 598 (plac, ścieżki, odciski łap);
  - `legowiska` 1513 (posłania, sierść); `kosci` 1692 (3 czaszki z porożem, 1 bez, 2 klatki żeber, luźne kości);
  - `zrodlo` 552; `drzewo_wycia` 792 (samotna sosna); `drzewa` 1926 (podrapane dęby, pnie, krzaki);
  - `trawy` 3716 i `trawy2` 3460 (wysoka trawa); `kwiaty` 3596 (polne kwiaty, trawa na półkach skalnych).
- Proponowana nazwa: `world_wolf_den_01`, rola `camp`.
- Obrys: x −63…67, y −62…61 = **130 × 123 studów**. Wysokości: kły turni 20–45, najwyższy szczyt ok. 51, czubek
  sosny **65.7**, Skała Wycia 24.6 → 31.6, skały bramy ok. 10–13, trawiaste wały wokół kotliny do ~7.
- Nowe kolory (do `KitColors`):
  - skała: `skala` #84878A, `skala2` #6F7377, `skala3` #9A9C9A, `skala_c` #53565A (Slate/Rock), `mrok` #0B0A0C;
  - trawa i ziemia: `trawa` #6E9A48, `trawa2` #5D8C3E, `trawa3` #7DA64B, `mech` #55803E, `wygon` #8E9A55 (udeptana),
    `sloma` #B3A062 / `sloma2` #9A8A52 (posłania), `ziemia` #8C7A5E, `ziemia2` #7A6850, `slad` #5E4E3C;
  - drzewa: `kora` #4A3A2E, `kora2` #5E4B3A, `drewno_j` #C9A77A (jasne rysy pazurów), `martwe` #8A7D6C,
    `igly` #35603A, `igly2` #44743F, `lisc` #4F7A3A, `lisc2` #5D8C3E, `trzcina` #7C8A48;
  - kwiaty `kwiat_z` #EAC94A, `kwiat_b` #F2EFE6, `kwiat_f` #9A78C0, `kwiat_n` #6F8FD0;
  - kości `kosc` #E6DFCE, `kosc2` #CFC5AE, `oczodol` #2A2420; sierść `siersc` #A9A8A6, `siersc2` #6F6E70;
  - woda `woda` #5E92AE, `woda2` #DCEFF6 (piana), `woda3` #8EC3DA.
- Neon: tylko `oko` #FFC23A (cztery pary bursztynowych oczu w ciemności jam). Świateł brak.

## Układ (Blender x, y, z; gra = x, z, −y)
- **Plac watahy**: środek (0, −20), r 16 płasko i pusto (sprawdzone promieniami), poziom ~0.5. Udeptana trawa i ziemia.
- **Wejście**: prosta (0, −20) → brama z dwóch pochylonych głazów (±12.5, −49) → (0, −62). Pas |x| ≤ 6 jest wolny.
- **Skała Wycia**: płyta od turni (4, 24, 24.6) do czubka (−6.6, −2, 31.6), szeroka na 9–14, wisi nad skrajem kotliny.
  Przewodnik stada stoi przy ok. (−5, 2, 30.5), pyskiem do −Y.
- **Rampa** (naturalna, szer. ~9): (50, −7) na wale → (48.5, 9, 8.6) → (38.5, 20, 14.4) → (23, 23, 20) → (8, 21.5, 24.6)
  → Skała Wycia. Najwyżej 0.88 studa na stud (krótko), średnio ok. 1:3; bez progów w poprzek.
- **Jamy** (wylot, szer. × wys.): główna (−14, 9) 9 × 7.6, pod rampą (20, 8) 8.2 × 6.8, zachodnia (−41, 9.5) 7.6 × 6.2.
  Głębokość ~5, dalej czarna zasłona `mrok`. W każdej posłanie, sierść, kości i ślady pazurów na skale.
- **Posłania dzienne**: (−26, −15), (24, −27), (22.5, −5.5), (−22, −34).
- **Źródło i sadzawka**: spadek po skale przy (−24.6, 15), sadzawka (−27.5, 4) 11 × 9, strużka ginie w trzcinach (−30, −15).
- **Samotna sosna**: szczyt (2.6, 37.6), wygięta wiatrem na wschód modelu (+x).
- Podrapane pnie: (−55.5, −9), (56.5, −16), (60.5, −3), (29, −44), złamany (−38, −37), powalony (31…42, −24).

## Ustawienie w grze
- **at = { x = −365, z = 190 }, rot = 0** (front, Blender −Y, na północ do traktu kupieckiego). To południowy pagórek
  Wilczych Wzgórz. Punkt modelu (x, y) → mapa (−365 − x, 190 + y): wyjście (−365, 128), plac (−365, 170), rampa (−415, 183).
- Sprawdzone skryptem na `MeadowsTerrain`, `Areas/meadows` i `WorldModels`:
  - najbliższe koło `avoid` (Przystań Rybaka) kończy się 207 studów od środka, wszystkie respawny i NPC dalej;
  - **Krąg Szeptów** (−345, −150): 340 studów; wiatrak (−468, −96): 304; Przystań Rybaka 297;
  - trakt kupiecki ok. 105 studów na północ od wyjścia, droga do przystani ok. 70 od zachodniej krawędzi, przybycie
    `arrive` (−454, 13) 198; strumień 53 od krawędzi; brak kotwic zadań i jaskiń w pobliżu.
- Propozycja wpisu w `Data/WorldModels`: `clear = 76`, `ground = { samples = {{0,−20},{0,−45},{−45,−20},{45,−20},{0,30}}, sink = 0 }`,
  `camp = { area = "meadows_wolfhills", kind = "wolf", plaza = {{0, −20, 16}}, gate = {0, −49}, door = {0, −66} }`.
- W `Data/Areas/meadows`: `SITES.wolfDen = { x = −365, z = 190, rot = 0 }` i koło `avoid` r 74.
- W `Data/MeadowsGrounds` (`meadows_wolfhills`): `camp = { kind = "wolf", sizes = PACK, at = "wolfDen", dx = 0, dz = −20 }`.
- `tests/worldmodels.spec` liczy obozy i ich drogi: trzeba dopisać ten obóz.

## Co zastępuje
- `Logic/MeadowsGen/Landmarks.wolfDens`: **`WolfDen_3`** (−430, 250), 88 studów od środka, na nowej skarpie za
  turnią: do `replacesBuilds` (dublowałaby jamy modelu). `WolfDen_1`, `_2`, `_4` zostają jako mniejsze nory w terenie.
- `Logic/MeadowsGen/Dressing` `TRAILS`: **`WolfTrail_3`** (−306, 118) → (−424, 242) przecina model: usunąć i dać nową
  ścieżkę od wyjścia (−365, 128) przez (−366, 100), (−362, 70) do `WolfTrail_2` przy (−362, 40), a dalej do traktu.
- `MeadowsGen/Grounds` sceny `howlTree`, `den`, `boneHeap` losują miejsca. Samotne drzewo jest teraz w modelu, więc
  `howlTree` wyjąć z listy (inaczej będą dwa); `den` można zmniejszyć do 1.
- Skałki `Nature.rocks` i drzewa w promieniu `clear` znikną same.
- Stada: dziś pętle `meadows_wolfhills_pack2` i `_pack3` przechodzą przez to miejsce. Koło `avoid` wylosuje je na nowo;
  po wstawieniu sprawdzić `tests/meadowsgrounds.spec`. Warto poprowadzić jedną pętlę przez wyjście (−365, 124).

## Teren
- Teraz grunt pod modelem ma od 7 do 22 (średnio 16), po sąsiedzku 9–17. Trzeba **płaskiego** `site("wolfDen", 66, 24, 14)` w
  `Data/Terrain/meadows` (ścina szczyt pagórka, bo jego miejsce zajmuje turnia) i zmniejszyć pagórek (−355, 205) z h 10 do ~5.
- Pad 0.4 pod trawą modelu: `{ x = 0, y = 0, rIn = 58, rOut = 66, h = −0.4, material = "Grass" }`. Krawędź murawy
  modelu schodzi 0.5 poniżej 0, więc szew chowa się w terenie.
- **Otwór** tylko pod sadzawką: `{ x = −27.5, y = 4, rx = 6.5, ry = 5.5, depth = 1.4 }` (dno −0.6, woda na 0.18). Jamy nie
  schodzą pod ziemię, nie potrzebują otworów.
- Droga: wydeptany pas ziemi od (−365, 128) do traktu (−365, 24), grunt 13–17, wszędzie przechodni.

## Kolizje
- `murawa`, `rampa`, `skala_wycia`: dokładna siatka albo rampy z pudełek po punktach wyżej (po nich się chodzi).
- `turnia`, `skrzydla`, głazy: Hull albo walce i pudełka na każdy kieł. Turnia jest niedostępna poza rampą.
- Jamy: dwa pudełka na skały boczne, jedno na płytę stropu, jedno na `mrok` (y od +4.6 w głąb jamy).
- Pnie: walce r ~1.2. Powalony pień: pudełko 11 × 2.2 × 2.
- Bez kolizji: trawy, kwiaty, trzciny, posłania, sierść, kości, woda, `sciezki`, korony drzew.

## Pomysły na zachowanie (opcjonalnie)
- Wieczorem przewodnik stada wchodzi na Skałę Wycia i wyje (dźwięk `WOLF_HOWL` już jest w `Data/Ambience`).
- `oko`: krótkie mrugnięcie co kilka sekund (Transparency 0 → 1 → 0), gaśnie, gdy gracz podejdzie na 10 studów.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Wilcze Legowisko v01 (Blender, 27 273 trójkątów, 16 obiektów, 130 × 123 st., szczyt z sosną
  65.7), montaż `v01_montaz.png`, czeka na kartę odbioru.
