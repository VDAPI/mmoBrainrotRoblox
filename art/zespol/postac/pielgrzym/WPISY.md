# postac.pielgrzym: wpisy do plików wspólnych i uwagi do integracji

Źródła: `tools/postac/stroje/pielgrzym.py` (stroje, malowanie, budowa), `pielgrzym_kit.py`, `pielgrzym_geo.py`,
`pielgrzym_paint.py` (zestaw z Wyroczni v4, z niego też pomocnicze warstwy malowania; łatki i szwy jak w Zakonie
Lampy v5). Ciało: `tools/postac/cialo_b.py` v3.

Uruchomienie: `/tmp/bpyenv/bin/python -I tools/postac/stroje/pielgrzym.py --templates <szablony> --out <dir> --variant v4`
(`v1a`, `v2`, `v3` też; `--no-render --fast` = tylko liczby i test przebić; `PG_DEBUG=front,back,player` = szybkie
ujęcia).

## Strój
Strój startowy Kapłana. Pokorny wędrowiec, zakurzony. Podpis: kaptur założony ze szpicem pochylonym do tyłu i ogonem
(liripipą) spadającym na plecy, do tego kij pielgrzymi z tykwą, który wystaje nad lewy bark. Z przodu i z boku widać
różaniec z dużymi paciorkami i drewnianym symbolem.

## Warstwy (layered clothing, chyba że napisano inaczej)
- L1_Spodnia: lniana koszula z rolowanym kołnierzem, lniana spódnica spodnia (wystaje 0.14 spod habitu), spodnie
  z malowanymi owijaczami na łydkach, rzemień oplatający łydkę na krzyż (dwie spirale) z wiązaniem pod kolanem.
- L2_Habit: wełniany habit, spódnica w kształcie litery A do połowy łydki, z rozcięciem z przodu. Szerokie rękawy
  z wywiniętym lnem, 5 łatek na spódnicy, łatka na łokciu, kurz i postrzępiony dół.
- L3_Pas: błękitna szarfa (jedyny kolor) z dwoma końcami i frędzlem, sznur konopny z węzłem i dwoma końcami
  z węzłami (3 i 2), miedziany dzwonek na rzemieniu, krótki różaniec przy prawym biodrze (13 paciorków + 1 na ogonie) z drewnianym krzyżykiem,
  pasek torby.
- L4_Torba: torba podróżna z prawej strony pleców (skóra, klapa, miedziana sprzączka). Bryła sztywna, wagi
  LowerTorso 0.8 / UpperTorso 0.2. Zostaje w warstwie L4 (layered clothing), nie jako akcesorium.
- L5_Ozdoby: różaniec na szyi (16 paciorków na sznurze w różnych rozmiarach, losowe odstępy, duże paciorki co 5–7, zwis z 3
  paciorkami i drewnianym kołem słonecznym z miedzianym ćwiekiem) oraz muszla pielgrzymia (0.42) na plecach
  pelerynki. Wagi sztywne (UpperTorso).
- L5_Glowa: **sztywne akcesorium** (wagi 100% `Head`, `HatAttachment`): korona kaptura z miękkim szpicem pochylonym do
  tyłu i niebieskim brzegiem nad czołem, mała muszelka na brzegu. 774 trójkąty (limit 1500).
- L5_Kij: **sztywne akcesorium** na `UpperTorso` (`BodyBackAttachment`): jesionowy kij od lewego biodra nad lewy bark
  (z -0.42 do 3.62 w układzie ciała B), gałka, 2 miedziane obręcze, miedziane okucie, tykwa na sznurku przy głowie,
  dwie błękitne wstążki. Kij się nie kołysze. ~~Opcjonalnie tykwa na własnej kości~~ (wykreślone w v4: tykwa zostaje
sztywno na kiju, bez kości).
- L6_Kaptur: kaptur z pelerynką do łokci z jednego kawałka wełny (Head nad żuchwą, niżej UpperTorso jak mozzetta),
  podszewka błękitna przy krawędziach, a dalej od krawędzi w kolorze wełny, żeby w zgięciach nie było widać plam.
  Ogon kaptura z węzłem i błękitnym chwostem.
  **Kaptur chowa włosy**: przy tym stroju fryzura powinna być ukryta (jak czepiec Wyroczni / zawój Biegacza), bo
  korona i kaptur leżą 0.03–0.075 od głowy.
- L7_Sandaly: sandały na butach ciała z rzemieniami i miedzianymi ćwiekami (z Wyroczni v4).

## Świecenie
Brak. Strój nie ma Neon ani PointLight.

## Paleta (maks. 3 kolory + metal)
Ciepły brąz wełny #6B5641 (pelerynka #776650, łatki #937B5A / #4F3E2E; skóra, drewno, tykwa, sznur są w tej samej
rodzinie brązu), niebielony len #CDBF9F, jeden kolor: wyblakły błękit #526C85 (szarfa, podszewka i brzeg kaptura,
wstążki, chwost). Metal: miedź #A3653F z grynszpanem w zagłębieniach. ~~Wariant v1b (popielata wełna #6C6963)~~
odrzucony w v1, nie wchodzi do gry (kod zostaje tylko jako historia).
Czym się różni od innych strojów: Kapłan Świtu ma biel, złoto i aureolę, Zakon Lampy kolczugę i latarnię, Wyrocznia
turkus, monety i welony. Pielgrzym to brąz, len i błękit, łatki, kurz, tykwa i muszla.

## Do rejestrów (dyrektor-tech)
- Wpis stroju w garderobie: id `pielgrzym`, klasa Kapłan, strój startowy, nazwa PL „Pielgrzym”, EN „Pilgrim”
  (klucze Localization do nadania przy integracji).
- GLB w repo jest bez głowy-szablonu (repo publiczne).

## Tekstury
Atlas koloru 1024, normal 1024 (z wysokości łatek, szwów i lin), MR 512 (R sheen, G szorstkość, B metal; wełna
matowa 0.93, miedź metal 0.85). Atlas pakowany gilotyną, zajęte 76% pola, gęstość 91 px/stud.

## Pomiary (v2)
- Trójkąty: 11453 / 11700. Warstwy: L1 1748, L2 1936, L3 2606, L4 296, L5_Glowa 774, L5_Kij 695, L5_Ozdoby 1516,
  L6 1266, L7 616. Każda warstwa ≤ 4000.
- Sylwetka bez rąk: barki 2.49 (pelerynka), talia 1.60. Spódnica rozszerza się w literę A do dołu habitu (-1.30).
  Kij i tykwa wychodzą poza obrys z lewej i nad głową.
- Przebicia 21 (spoczynek 8, chód 6, bieg 7), wszystkie to pojedyncze wierzchołki, każdy zakryty:
  - koszula i habit pod pachą (pod pelerynką i rękawem);
  - sznur przy przedramieniu w spoczynku (1 wierzchołek na stronę, pod rękawem);
  - spodnie i spódnica spodnia w kroku w biegu (pod habitem).
  Szarfa, końce sznura, różańce, kaptur, kij i torba: 0.

## Wybór wariantu
- v1a: brąz, wyższy szpic z ogonem kaptura. v1b: popiół, niższy szpic, bez ogona.
- Wybrany v1a. Z kamery gracza od tyłu szpic z ogonem tworzy pionową oś kaptura. Ciepły brąz ma
  wyraźny kontrast z błękitną szarfą i lnem. Szara wełna v1b zlewała się z szarym brukiem, a kaptur bez ogona był
  od tyłu gładką bryłą.
- v2 = v1a z poprawkami samokontroli:
  - podszewka spódnicy w kolorze wełny (w chodzie od tyłu wychodziły ciemne prostokąty);
  - muszla 0.36 → 0.42;
  - duże paciorki 8-boczne zamiast 6-bocznych (z bliska wyglądały jak nakrętki).

## v3 (poprawki po krytyku R05, ocena v2 3.6)
- Kaptur jako podpis z tyłu: ogon kaptura (`liripipe_v3`) to teraz płaski pas wełny 0.27 → 0.19 szerokości, od
  szpica do szarfy (węzeł na z 0.40, czyli na pasie; chwost niżej), zawieszony 0.12 od pelerynki i pleców, lekko na
  prawo od kręgosłupa (x -0.15), jaśniejszy od kaptura, z błękitną lamówką wzdłuż obu brzegów. Chwost 2x (0.26 × 0.09).
  Wagi: powyżej z 1.3 jak kaptur (Head / ramiona), niżej 100% UpperTorso. Szpic odchylony o dodatkowe 22°. Tył kaptura
  przy szyi 15% węższy (widać linię pelerynki na barkach).
- Korona (`crown_v3`): 30 kolumn × 16 rzędów, przekrój okrąglejszy (superelipsa 2.7 → 2.2), łagodne fałdy. L5_Glowa
  1118 trójkątów (limit ozdoby głowy 1500); muszelka na rondzie 7 żeber zamiast 9.
- Boki kaptura przy twarzy zebrane w 2–3 fałdy (gęstsze kolumny przy twarzy: 31 zamiast 25), brzeg przy policzkach
  0.03 od głowy, podszewka z dala od brzegu ciepły brąz #6A5440: w otworze twarzy nie ma już czarnej szczeliny.
- Muszla: len przyciemniony #B3A585, brązowe bruzdy między żebrami #6E5A40, ciemniej przy zawiasie (AO w rowkach),
  bez rozjaśnienia krawędzi. Muszla przeniesiona z pleców na prawy przód pelerynki (0.30): plecy należą teraz do ogona
  kaptura i kija, pasek torby biegnie przez lewy bark.
- Kij (`STAFF3`): góra 0.4 dalej w lewo (x 1.26), skos 17.9° zamiast 7.9°, drzewce r 0.095 (1.4x), gałka i obręcze
  w dawnym rozmiarze; tykwa niżej, na wysokości barku (środek z ~2.0). Dół kija przy środku pleców, z dala od ogona.
- Łatki: 0.5–1.5x, obrót ±25°, połowa ciemniejsza od wełny (#4F3E2E); łatka na łokciu mniejsza, na zewnętrznym boku.
  Z habitu usunięte szwy księżniczkowe (łuki łopatek), AO tułowia habitu łagodne jak na lnie.
- L3 2606 → 1894: paciorki różańca przy pasie 12 × 5 boków (było 16 × 6), sznur i jego końce 4 boki, frędzle 4 boki,
  dzwonek i węzeł szarfy 6 boków, pasek torby 14 przekrojów zamiast 26.
- Pomiary v3: 11411 / 11700 (L1 1748, L2 1936, L3 1894, L4 296, L5_Glowa 1118, L5_Kij 695, L5_Ozdoby 1352,
  L6 1756, L7 616). Przebicia 21 (8/6/7), te same pojedyncze wierzchołki co w v2, wszystkie zakryte; ogon, kij,
  korona: 0.

## v4 (poprawki po dwóch krytykach R05, ocena v3 3.6: kaptur nie niósł sylwetki)
Ta sekcja nadpisuje opisy L3, L5_Glowa i L6 wyżej.
- **Korona kaptura (`crown_v4`, L5_Glowa, sztywne akcesorium na `Head`, `HatAttachment`)**: bez niebieskiej obręczy
  i bez szwów południkowych. Rondo nad czołem w ciemniejszym tonie tej samej wełny. Kopuła niska (szczyt z 3.30, czyli
  ~0.15 niżej niż v3, 0.16 nad głową), z miękkim zapadnięciem nad lewą brwią. 6 nierównych fałd biegnie z boków
  w szpic. Szpic (liripipa) wychodzi z tyłu kopuły i opada łukiem do tyłu i w dół. Koniec (tępy, r 0.10) jest w
  (-0.27; 1.27; 2.27), czyli 0.67 za tyłem głowy i ~0.4 za tyłem kaptura, nad karkiem, lekko na prawo od osi.
  Z kamery gracza (zza lewego barku) wystaje „dziobem” poza obrys kaptura. Brzeg korony schodzi ukośnie
  od czoła nad uszami (-0.13) do z ~2.5 z tyłu i nachodzi na kaptur, więc z boku nie widać poziomej krawędzi „czapki”. Odstęp od kaptura 0.025 (push_out).
  1448 trójkątów (limit 1500).
- **Ogon kaptura (`liripipe_v4`, L6_Kaptur)** wychodzi z wnętrza końca szpicu, łukiem dochodzi do pleców i wisi
  0.02–0.05 od pelerynki i habitu. Zwęża się z 0.19 do 0.08 do węzła (z 0.46, nad szarfą). Przekrój 12-boczny
  spłaszczony, 3 wzdłużne fałdy lekko skręcone, łuk S w bok (od -0.27 przy szpicu do ok. -0.13, z wygięciem do -0.20) i w głąb. Kolor #8B775E (~17%
  jaśniej od wełny kaptura #776650). Węzeł i błękitny chwost 0.30 × 0.085.
- **Kości ogona (nie R15, jak `Cape` / `TurbanTailL`)**: `HoodTail` (rodzic `UpperTorso`, zawias na łopatkach
  z 1.62, na osi ogona) i `HoodTailEnd` (rodzic `HoodTail`, zawias w węźle). Wagi: nad z 1.62 jak kaptur (Head
  przy szpicu, niżej UpperTorso), od 1.62 do 1.24 przejście UpperTorso → HoodTail, węzeł i chwost 100% HoodTailEnd.
  Kołysanie jak ClothSway (pitch do tyłu): HoodTail chód 9°, bieg 24°; HoodTailEnd dodatkowo chód 8°, bieg 16°.
  W biegu chwost wychodzi za obrys pleców. Jeśli gra nie dostanie tych kości, ogon zostaje w pozycji spoczynkowej
  (na UpperTorso) i nie przebija.
- **Kaptur (`hood_cape`)**: tył przy karku węższy o kolejne ~22% (razem z bokami, więc z tyłu widać przewężenie
  między głową a barkami). 2 miękkie pionowe fałdy od korony do łopatek z płytkim rowkiem między nimi. 35 kolumn
  zamiast 31. Górny rząd 0.715 (był 0.735), żeby korona nie odstawała jak beret.
- **Błękit od tyłu**: dół pelerynki dookoła obszyty błękitną lamówką (0.075, przeszycie kropkami), widoczny zza pleców
  w 1x. Do tego niebieski chwost ogona.
- **Usunięty różaniec przy pasie** (dublował różaniec na szyi). L3 1894 → 1388, trójkąty poszły na kaptur i ogon.
- **Bieg od tyłu**: podszewka spódnicy spodniej (lnianej) i jej ukryty tył w kolorze cieniowanego lnu #8A7A5E zamiast
  prawie czarnego #46372A. Czarna plama przy nodze wykopanej do tyłu zniknęła.
- Korona: AO korony zastąpione jasnym, płaskim cieniem 0.93. Wypiekane AO dawało plamy na bokach kopuły, a fałdy
  i tak są w malowaniu i normal mapie.
- Pomiary v4: 11671 / 11700 (L1 1748, L2 1936, L3 1388, L4 296, L5_Glowa 1448, L5_Kij 695, L5_Ozdoby 1352,
  L6 2192, L7 616). Przebicia 21 (8/6/7): te same pojedyncze wierzchołki co w v3, wszystkie zakryte. Korona, ogon,
  węzeł i chwost: 0.

## v5 (ostatnia iteracja R05, ocena v4 3.8: od tyłu kaptur był gładką ciemną bryłą)
Ta sekcja nadpisuje opisy ogona, korony i tyłu kaptura z v4. Kości `HoodTail` / `HoodTailEnd` i wagi bez zmian.
- **Jasny pas jako pionowa oś od tyłu** (połączenie v3 i v4). Szpic z v4 kończy się teraz na osi pleców
  (koniec (0; 1.37; 2.13), r 0.135). Na zewnętrznej stronie szpicu zaczyna się jasny pas #9C866A (0.17 → 0.26)
  z błękitną lamówką ~0.035 wzdłuż obu brzegów i ciemnym przeszyciem obok. Pas przechodzi w ogon (`liripipe_v5`):
  płaski pas wełny 0.26 → 0.13 do węzła nad szarfą, przekrój 10-boczny spłaszczony, prawie prosto w dół
  (x 0 → -0.20, na prawo od dołu kija), 0.045–0.065 od pelerynki i pleców, z tą samą lamówką (`lay_tail_band5`). Tylna ściana rozjaśniona jak w v3.
  Koniec szpicu wystaje 0.43 poza obrys kaptura w ujęciu kamery gracza i 0.48 za tył kaptura z boku
  (`szpic_kaptura` w `v5_pomiary.json`).
- **Korona bez beretu**: rondo tylko o ton ciemniejsze (x0.90 od #776650) i rozmyte na ~0.08, bez twardej krawędzi
  na skroniach. Brzeg korony podwinięty do głowy (prawie bez wałka). Przód kopuły wyżej o 0.05. Jedna miękka fałda
  biegnie od czoła przez kopułę w szpic, a boczne fałdy są łagodniejsze.
- **Tył kaptura ciepły** (`lay_hood_back5`): malowany od nowa ton pelerynki #7A6449 (nieco nasycone #776650, bo tył
  stoi w chłodnym świetle nieba), zagłębienia fałd #5F4C37, jeden szew środkowy z przeszyciem i jedna mała ciemna
  łatka #4F3E2E. AO tyłu kaptura łagodne (0.70–1.0), bez szarego płaskiego cienia.
- **Atlas**: najjaśniejsza łatka na tyle habitu #A2937A → #937B5A. W ujściu każdego rękawa jest lejek z cieniowanego
  lnu #8A7A5E (od mankietu do nadgarstka, ściany do środka, 48 trójkątów na rękaw, w warstwie L2), więc w biegu wokół
  dłoni nie ma już czarnego pierścienia.
- **Zapas trójkątów**: sandały 616 → 426 (bez przekroju łuku stopy, 9 punktów w przekroju, pasek z 3 pierścieni,
  ćwieki 5-boczne). L5_Ozdoby 1352 → 1148 (paciorki dalej 6- i 8-boczne, sznur różańca co drugi punkt, muszla
  9 żeber × 3 rzędy).
- Pomiary v5: 11147 / 11700 (L1 1748, L2 2032, L3 1388, L4 296, L5_Glowa 1448, L5_Kij 695, L5_Ozdoby 1148,
  L6 1966, L7 426). Przebicia 21 (8/6/7). To te same pojedyncze wierzchołki co w v2–v4, wszystkie zakryte. Korona,
  ogon, węzeł, chwost, lejki w rękawach i sandały: 0.

## v6 (po R05: v2–v5 dostawały 3.6–3.8 za sylwetkę, bo z kamery gracza kaptur był gładką kopułą)
Ta sekcja nadpisuje opisy korony, szpicu, ogona i przodu kaptura z v4–v5. Kości `HoodTail` / `HoodTailEnd` i wagi bez zmian.
- **Róg kaptura nad głową** (`crown_v4` z `V6()`, L5_Glowa, sztywne akcesorium na `Head`, `HatAttachment`). Szpic
  wychodzi teraz z górnej części kopuły (nasada pod 50°, nie 22°). Unosi się nad koroną, do tyłu i lekko na prawo.
  Koniec jest w (-0.52; 0.88; 3.80): 0.50 nad szczytem kopuły (3.30), 0.28 za tyłem głowy i 0.88 za tyłem kaptura
  w widoku z boku. Jest tępy (r 0.10) i zaokrąglony (osobny pierścień 0.62 r przed czapką), środek rogu 15–20%
  pełniejszy niż proste zwężenie. W kamerze gracza (zza lewego barku, 35°) koniec wystaje 0.19 poza obrys głowy
  i kaptura (`szpic_kaptura` w `v6_pomiary.json`). Odchyłka 0.28 za głowę zamiast ~0.45 z notatki jest celowa: róg
  bardziej w tył schodzi w kamerze pod 35° na tło kopuły i nie łamie obrysu (sprawdzone w v6, wersja z (-0.30; 1.02;
  3.52) miała -0.12, czyli była schowana). Lekki skręt w prawo wynosi go poza obrys w kamerze zza lewego barku.
  Z przodu widać go jako miękki szpic nad prawą stroną kaptura. Trójkąty: 1448 (limit 1500), bez zmian, bo szpic ma
  9 rzędów + 1 rząd końca.
- **Ogon zaczyna się na rogu**: jasny pas wychodzi z końca rogu, biegnie po jego tylnej stronie (tej, którą widzi
  kamera) do nasady, potem po tyle korony do kręgosłupa i dalej jak w v5, do węzła nad szarfą (x od -0.10 do -0.20).
  Szerokość: 0.20 przy końcu rogu, 0.30 na rogu, 0.13 przy węźle. Kolor pasa #8A765C (był #9C866A), błękitna lamówka
  0.06 (była 0.035), ciemne przeszycie obok. Na samym rogu nie ma już malowanego pasa, bo leży na nim pas ogona.
- **Bez beretu**: kaptur obejmuje twarz. Brzeg kaptura przy twarzy przesunięty do przednich narożników głowy (zakres
  kolumn 136–141° zamiast 111–126°). Dolna krawędź korony opada w narożnikach twarzy na brzeg kaptura, więc otwór
  na twarz to łuk. Nad czołem korona ma tę samą błękitną lamówkę co brzegi kaptura (tylko łuk z przodu, |su| < 0.66,
  to nie obręcz dookoła), więc twarz obrysowuje jeden brzeg kaptura. Dolne 6 rzędów korony położone na kapturze
  (odstęp 0.010 przy krawędzi, rośnie o 0.008 na rząd), bez progu dookoła głowy. Rondo prawie bez przyciemnienia
  (0.95).
- **Boczne panele przy policzkach**: 2 nowe rzędy kaptura nad głową (z 2.45 i 2.13). Brzeg przy twarzy łamie się
  na przemian do przodu i do tyłu (+5.5°, -4.5°, +3.5°), z wałkiem fałdy na z 2.28. Skośna fałda biegnie od skroni
  w dół i do tyłu. Pionowe „pasma” przy twarzy mają połowę dawnej głębokości.
- **Walory od tyłu**: dolna błękitna lamówka pelerynki 0.12 (była 0.075), więc pelerynka i habit nie zlewają się
  w jedną brązową masę. Kolory wełny bez zmian.
- **Torba**: tylko warstwa L4 (layered clothing). Opis L4 wyżej poprawiony.
- Pomiary v6: 11547 / 11700 (L1 1748, L2 2032, L3 1388, L4 296, L5_Glowa 1448, L5_Kij 695, L5_Ozdoby 1148,
  L6 2366, L7 426). Przebicia 21 (8/6/7). To te same pojedyncze wierzchołki co w v2–v5 (koszula i habit pod pachą,
  sznur przy przedramieniu, spodnie w kroku w biegu), wszystkie zakryte. Korona, róg, ogon, węzeł, chwost: 0.

## v7 (nowy podpis: kaptur opuszczony na plecy; v2–v6 utknęły na 3.6–3.8 przez kaptur na głowie)
Ta sekcja nadpisuje opisy L5_Glowa, L6_Kaptur, kija z tykwą, dzwonka i rękawów z v1–v6. Kości `HoodTail` /
`HoodTailEnd` zostają (inne miejsce zawiasu).
- **Głowa odkryta, bez L5_Glowa.** Korona, róg i muszelka na rondzie usunięte. Fryzura gracza jest widoczna, kaptur nie
  chowa już włosów (uwaga o ukrywaniu fryzury z v1–v6 nie obowiązuje). Warstw jest 8 zamiast 9.
- **Zwał kaptura (L6_Kaptur, `hood_roll`)**: miękki wałek wełny w kształcie podkowy od przodu lewego barku, przez kark,
  do przodu prawego. Za szyją ma 0.58 × 0.58, na barkach jest płaski i szeroki, końce zwężają się i chowają przy
  obojczykach. Szerokość 2.64, czyli więcej niż pelerynka nad z 1.55 (2.33), od z 1.61 do 2.23. Ma nierówne zgrubienia
  wzdłuż (±16%) i 2 fałdy wokół przekroju, a spód jest spłaszczony na pelerynce (odstęp 0.025, bez przenikania).
  Wierzch zewnętrzny jaśniejszy (#A08C6C w 45%), a wewnętrzny wierzch, od strony szyi, to błękitna podszewka #526C85
  z jasną lamówką i przeszyciem. Wagi: jak pelerynka 0.12 niżej (UpperTorso, daleko na barku udział UpperArm).
- **Worek kaptura (`hood_bag`)**: kaptur leży na plecach jako miękka sakwa, od zwału (z 1.96, pod nim) do czubka
  na z 1.04. Szeroki na 1.4, zaokrąglony do czubka, odstaje od pelerynki do 0.33 i ma 3 luźne fałdy. Podszewka jak
  w pelerynce (0.014). Boki przyciemnione (podwinięcie), szew środkowy, jedna łatka.
- **Znak Kapłana**: drewniane koło słoneczne (8 promieni, 0.30, jasny jesion #C29A66, piasta #A9834F, miedziany ćwiek)
  na worku na środku pleców (z 1.42), na malowanym ciemnoniebieskim krążku #36495C (0.52) z jasnym przeszyciem.
  L5_Ozdoby, wagi stałe jak pelerynka (UpperTorso).
- **Ogon kaptura** wychodzi spod czubka worka: jasny pas #8A765C z błękitną lamówką (z v6), szerokość 0.22 → 0.28 →
  0.15, od z 1.14 do węzła na z 0.46 (x od -0.05 do -0.18), z niebieskim chwostem. Kości: `HoodTail` (rodzic
  `UpperTorso`) z zawiasem na z 1.02 pod czubkiem worka, `HoodTailEnd` przy węźle. Kołysanie bez zmian (chód 9°/8°,
  bieg 24°/16°).
- **Pelerynka**: kołnierz w 2 rzędach (z 1.915 i 1.85) 0.045 od kołnierza habitu, rozcięta z przodu. Rzędy kaptura
  nad głową usunięte. Wełna pelerynki i kaptura #7E6B54 (CAPE_D #544636, CAPE_L #A08C6C), ok. 12% jaśniejsza
  od habitu #6B5641.
- **Różaniec**: sznur obiega teraz szyję (z tyłu pod zwałem), bo nie ma już kaptura, który chował jego końce.
- **Kij (L5_Kij, sztywny, UpperTorso)**: tykwa 1.3x (wys. ~0.80) w ochrze #B98A4E, przywiązana wyżej (0.775 długości
  kija), wisi nad lewym barkiem nad zwałem. Sznur i oplot w kolorze marzanny #A2442F (ciemny #6E2A1C), grubsze (0.02).
  Kij dalej wystaje nad bark i głowę.
- **Dzwonek**: miedziany, 1.2x, przeniesiony na lewy tył sznura (kąt 40°, z 0.20). Wagi LowerTorso 0.85 / LeftUpperLeg 0.15.
- **Rękawy dzwonowe**: od łokcia (0.215) rozszerzają się do 0.33 przy mankiecie. Mankiet lniany 1.3x w poprzek
  i 1.1x w głąb, przyrost idzie na zewnątrz (wewnętrzna krawędź jak w v6, z dala od spódnicy). Lejek lnu w ujściu
  dopasowany do nowego mankietu.
- Pomiary v7: 11077 / 11700 (L1 1748, L2 2032, L3 1414, L4 296, L5_Kij 699, L5_Ozdoby 1360, L6 3102, L7 426), każda
  warstwa ≤ 4000. Atlas 1024 (74%), normal 1024, MR 512. Przebicia 21 (8/6/7): te same pojedyncze wierzchołki co
  w v2–v6 (koszula i habit pod pachą, sznur przy przedramieniu, spodnie w kroku w biegu), wszystkie zakryte. Zwał,
  worek, koło, ogon, rękawy dzwonowe, tykwa: 0.
