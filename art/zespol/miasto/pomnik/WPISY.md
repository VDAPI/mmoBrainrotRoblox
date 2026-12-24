# miasto.pomnik v1 (R09): wpisy dla integracji (dyrektor-tech)

Środek Rynku zamiast zwykłej fontanny (dziś `fountain = { 176, 20 }` w `Data/Town/city.luau`, płyty r 21).
Dwie wersje do wyboru przez właściciela: **A** (`vA.glb`) wysoki pomnik-fontanna Założyciela, **B** (`vB.glb`)
szerszy, niższy „plac do siedzenia” z półkolistą kolumnadą. Jedno źródło: `build.py A|B [render N]`.

## Wspólne
- Każda siatka nazwana `<nazwa>__<MateriałRoblox>` = jedna MeshPart z jednym materiałem i kolorem (paleta STYL.md C:
  kamień #A7A49D / #8E8C88 / #5E5C59, dno niecki #46474A, płyty #77756F, posągi `posag__Marble` #B3AEA2 (Założyciel),
  `posag_klasy__Marble` #9D988C (klasy), `posag_ciemny__Marble` #7C786E (peleryny, kaptury, rękojeści),
  `posag_ostrze__Marble` #C6C2B8, złocenia `zloto__SmoothPlastic` #C9A050, ogień `ogien__Neon` #FF9A40,
  latarnie `swiatlo__Neon` #FFB35C, mech `mech__Grass` #3F6136, zacieki `sadza__Slate` #3A3936). GLB bez tekstur.
- **Woda `woda_*` (bez kolizji)**: `woda_niecka__Glass` #17585F (lustro niecek), `woda_strugi__Glass` #4F8E93
  (strugi z rzygaczy), `woda_piana__Glass` #9CC1C2 (piana w miejscu spadku). Wszystkie: **Transparency 0.35,
  CanCollide false, CanQuery false, CastShadow false**, Reflectance 0.1.
- Osie: Blender (x, y, z) → GLB (x, z, −y). Front (główne wejście) = Blender −Y = GLB **+Z**. 1 jednostka = 1 stud.
  Środek modelu = środek fontanny, posadzka placu z = 0 (dysk płyt ma wierzch z 0.05, mozaika z 0.05–0.12, więc
  model może leżeć wprost na bruku Rynku). Pozycje niżej w układzie Blendera.
- **Światła**: puste obiekty (węzły GLB) `light_1..light_6` z własnościami `range` i `brightness`
  → PointLight 255,186,110, Shadows false. Rdzenie latarń i ognia świecą tylko Neonem.
- Posągi to dekoracja w środku niecki (gracz do nich nie dojdzie bez skoku): kolizja to jeden klocek na posąg.

## Wersja A: „Pomnik Założyciela” (`vA.glb`)
- Budżet: **13 746 trójkątów** (limit ≤ 15 000), 20 siatek, **6 świateł**. Bounds x −22..22, y −22..22 (to końce róży
  wiatrów w bruku; bryła ma średnicę 38.7), z −0.1..26.4 (czubek miecza; głowa z korona z ≈ 22.4).
- Układ od środka: niecka dolna r 12 (dno z 0.4, woda z 1.22), murek r 11.9..13.05 do z 1.6, gzyms (szeroki rant,
  po którym da się chodzić) r 11.5..13.5, z 1.6..2.0. Czasza górna r 6.05 na bębnie r 3.4 (woda z 4.86, krawędź z 5.1).
  Cokół: stopa 4.8 × 4.8 (z 4.6..5.45), trzon 3.7 × 3.7 do z 11.85, gzyms 4.8 × 4.8 do z 12.85; z przodu (−Y)
  złocona tablica, na pozostałych bokach romby herbowe. Założyciel (wys. 9.5) od z 12.85: rycerz-król w koronie,
  pelerynie i z tarczą migdałową, miecz uniesiony w prawej ręce do przodu i w górę (nie ostrzem w dół).
- Cztery postacie klas (wys. 5.6) na postumentach 3.2 × 3.2 (z 0.4..4.0) w wodzie, na przekątnych r 9.2, twarzą na
  zewnątrz: wojownik (−6.5, −6.5) okrągła tarcza i topór na ramieniu; mag (6.5, −6.5) spiczasty kapelusz, kostur ze
  świecącą kulą (Neon), księga; łowca (6.5, 6.5) kaptur, łuk naciągnięty, kołczan; kapłan (−6.5, 6.5) szata, kostur
  ze złotą tarczą słońca (12 promieni, bez symboli religijnych), otwarta dłoń.
- Woda: 4 rzygacze (łby bestii) na krawędzi czaszy na osiach → strugi do niecki dolnej (spadek r 10.4), 4 małe
  rzygacze na trzonie cokołu → strugi do czaszy.
- Wejścia: schody z czterech stron (osie ±X, ±Y): 2 stopnie 6.4 szer. (z 0.68 i 1.34) od r 15.5 do muru, potem
  gzyms z 2.0. W niecce przy każdym wejściu zanurzony stopień (z 0.4..0.85).
- Pierścień: 8 ławek kamiennych (łuki r 15.75..17.15, siedzisko z 1.1..1.55) z przerwami na schody; 4 latarnie na
  przekątnych r 16.45 (słup do z 8.2, głowica z 8.2..9.4, wys. całk. ≈ 10.4); 2 kosze ogniowe na gzymsie po bokach
  głównych schodów (±4.6, −12.45). Bruk: dysk płyt r 19.3, ciemny pas r 18.5..19.35, jasny r 13.4..13.9,
  róża wiatrów (osie do r 22, przekątne do r 18, północ (+Y) ze złotym grotem).
- **`arrive` A**: (0, −24, 0), twarzą do +Y (przed głównymi schodami, na osi pomnika).
- **Światła A (PointLight 255,186,110)**: latarnie `light_1..4` (±11.63, ±11.63, 8.45) Range 18, Brightness 2;
  kosze ognia `light_5` (−4.6, −12.45, 4.2) i `light_6` (4.6, −12.45, 4.2) Range 14, Brightness 1.6.
- **Kolizja A (klocki gry albo kolizja siatek z listy)**: dno niecki walec r 12, z 0..0.4; murek z gzymsem jako
  pierścień 16 klocków r 11.5..13.5 do z 2.0 (`kamien__Slate` + `kamien_jasny__Slate`); stopnie (bloki 6.4 × 2.3 × 0.68
  i 6.4 × 1.45 × 1.34 na osiach); bęben + czasza walec r 6.05, z 0.4..5.1; cokół blok 4.8 × 4.8, z 4.6..12.85;
  Założyciel blok 3.2 × 2.4 × 9.5 na cokole (z 12.85..22.4); postumenty klas 3.2 × 3.2 × 3.6 + posąg 2.2 × 2 × 5.6;
  ławki: każda łuk jako 3 klocki 1.4 głęb. do z 1.55; latarnie walec r 0.75 do z 9.4; kosze ognia walec r 0.9 do z 3.7.
  Bez kolizji: `woda_*`, `mech__Grass`, `sadza__Slate`, mozaika (`plyty`, róża, pasy) może mieć CanCollide false,
  bo leży na bruku (wysokość ≤ 0.12).

## Wersja B: „Plac Założyciela” (`vB.glb`)
- Budżet: **14 894 trójkątów** (limit ≤ 15 000), 17 siatek, **6 świateł**. Bounds x −26..26, y −26..26 (końce róży),
  bryła: dysk płyt r 23.6 + stylobat kolumnady do r 22.2; z −0.1..14.1 (korona Założyciela), kolumnada do z 9.8
  (trójkątny szczyt nad osią do z 11.5).
- Niecka szeroka i płytka: r 10 (dno z 0.35, woda z 0.96), murek r 9.9..10.85 do z 1.25, szeroki gzyms-siedzisko
  r 9.35..11.25, z 1.25..1.65. Mała czasza r 4.28 (woda z 3.26) na bębnie r 2.4. Cokół 3.6 × 3.6 (z 3.05..7.65),
  złocona tablica z przodu. Założyciel (wys. 6.4) od z 7.65, trzyma miecz poziomo przed sobą oburącz.
- Woda: 4 rzygacze na czaszy (osie) → niecka; 4 małe rzygacze na gzymsie (przekątne) → do środka niecki.
- Kolumnada półkolista z tyłu (+Y): stylobat r 18.5..21.5, z 0..0.7 (+ stopień r 21.5..22.2, z 0..0.35), łuk 14°..166°;
  9 kolumn r 20 (głowice z 7.9..8.2), architraw i gzyms łukiem r 18.8..21.2, z 7.5..9.8, ząbki, nad osią
  trójkątny szczyt ze złotym rombem. W 8 przęsłach: postacie klas (wys. 4.6, postumenty do z 2.5, twarzą do fontanny)
  w przęsłach 1, 3, 6, 8 (kapłan od wschodu, mag, łowca, wojownik od zachodu), w pozostałych 4 kamienne ławki
  na stylobacie (siedzisko z 1.75..2.2).
- Przód: 4 ławki z oparciem (łuki r 14.4..15.7, kąty 192–218°, 232–258°, 282–308°, 322–348°, siedzisko z 1.1..1.55,
  oparcie do z 2.85) twarzą do fontanny; przejścia na osiach −Y (główne), ±X.
- Schody do niecki z czterech stron (2 stopnie 6 szer., z 0.55 i 1.1).
- **`arrive` B**: (0, −27, 0), twarzą do +Y.
- **Światła B (PointLight 255,186,110)**: latarnie `light_1` (−10.64, −10.64, 8.45), `light_2` (10.64, −10.64, 8.45),
  `light_3` (19.95, 1.4, 8.45), `light_4` (−19.95, 1.4, 8.45) Range 18, Brightness 2; latarnie wiszące pod
  architrawem `light_5` (3.19, 19.04, 5.7), `light_6` (−3.19, 19.04, 5.7) Range 14, Brightness 1.6.
- **Kolizja B**: dno niecki walec r 10, z 0..0.35; murek z gzymsem pierścień 16 klocków r 9.35..11.25 do z 1.65;
  stopnie na osiach; bęben + czasza walec r 4.3 do z 3.45; cokół 3.6 × 3.6 do z 7.65; Założyciel blok 3.2 × 2.2 × 6.4;
  stylobat jako 8 klocków łuku (z 0..0.7); kolumny walce r 0.7 (z 0.7..8.2); architraw bez kolizji albo 8 klocków
  (gracz tam nie dojdzie); postumenty klas 2.1 × 2.1 do z 2.5 + posąg 1.8 × 1.6 × 4.6; ławki jak w A (z oparciem
  klocek 0.5 × do z 2.85); latarnie walec r 0.75.

## Rendery
- `vA_1..3.png`, `vB_1..3.png` (Cycles 24 próbki, Standard, 1280 × 800): 1 z oczu gracza z ok. 40 studów, 2 z góry
  3/4 jak kamera gry, 3 detal posągów. Tło (bruk, domy wokół Rynku, wieża ratusza na północy, sosny, góry, mgła)
  istnieje tylko w renderze; poza słońcem/wypełnieniem jest dokładnie 6 świateł z listy wyżej.
- Kopie: `/mnt/project-files/zespol/miasto/R09/pomnik_v{A,B}_{1,2,3}.png`, kolaż
  `/mnt/project-files/zespol/miasto/R09/kombo/pomnik.jpg`.

## Wersja A2 (po ocenie krytyka, A = 3.8): `vA2.glb`, `build.py A2`
Wszystko jak w A (osie, materiały, kolizja, `arrive` (0, −24, 0)), poza zmianami niżej.
- Budżet: **14 522 trójkątów** (limit ≤ 15 000), 22 siatki, **6 świateł**. Bounds x −22..22, y −22..22, z −0.1..26.2.
- Miecz Założyciela: klinga przechylona w bok (kierunek (−0.55, −0.35, 0.75), ok. 35° od pionu, na zewnątrz w −X),
  jelec krótszy o 40% (pół-długość 0.55 → 0.33). Z punktu wejścia i z kadru 1 nie układa się w krzyż.
- Pierś Założyciela: bez pionowego złotego obszycia poły (zamiast niego poziomy złoty pas u dołu poły), szewron
  zamieniony na złoty romb jak herb z tarczy, klamra pasa w ciemnym kamieniu (`posag_ciemny__Marble`).
- Figury klas wys. **6.5** (było 5.6) na tych samych postumentach (z 4.0 → czubki ok. z 10.5–12.2).
  Nowe siatki: `posag_szata__Marble` #87827A (drugi ton szat: tasset wojownika, rąbek i przedni pas szaty maga,
  pelerynka maga, spódnica łowcy, rąbek i stuła kapłana), `posag_luk__Marble` #5A564F (łuk łowcy, 2 tony ciemniej;
  ramię z łukiem wychylone o 0.8 dalej poza obrys). Tarcza słońca kapłana 30% mniejsza i obrócona bokiem.
  Twarze wszystkich posągów: łuk brwiowy, ciemne oczodoły i cień pod nosem (`posag_ciemny__Marble`).
- Zacieki `sadza__Slate` szer. 0.6–0.76: pod każdym małym rzygaczem na cokole (z 5.45..6.2), po dwa pasy pod gzymsem
  cokołu na każdym boku (z 10.2/10.7..11.85), pod każdym dużym rzygaczem na zewnątrz czaszy i pas na bębnie. Bez kolizji.
- Latarnie przesunięte z r 16.45 na **r 18.5** (za ławki, nic nie zasłania niecki z wejścia).
  **Światła A2**: latarnie `light_1..4` (±13.08, ±13.08, 8.45) Range 18, Brightness 2; kosze ognia `light_5`
  (−4.6, −12.45, 4.2), `light_6` (4.6, −12.45, 4.2) Range 14, Brightness 1.6. Kolizja latarń: walec r 0.75 w nowych
  miejscach (stopa 1.5 × 1.5 sięga r ok. 19.5, czyli tuż za ciemny pas bruku r 19.35).
- Kolizja posągów klas: klocek 2.5 × 2.3 × 6.5 (było 2.2 × 2 × 5.6).
- Rendery: `vA2_1..3.png` (kadry jak A), `vA2_founder.png` (zbliżenie Założyciela z przodu); kopie
  `/mnt/project-files/zespol/miasto/R09/pomnik_vA2_{1,2,3}.png`, kolaż `/mnt/project-files/zespol/miasto/R09/kombo/pomnik.jpg`.

## Wersja 5 (R25, po przeglądzie w grze): `v5.glb`, `build.py 5`
Bez zmian wobec A2: plan, niecka, murek, schody, ławki, róża wiatrów, latarnie, kosze ognia przy schodach, figury klas i
ich postumenty, `arrive`, osie. Zmienia się wszystko wewnątrz r 7 (czasza, cokół, Założyciel).
- **Trójkąty 16 668** (było 14 522, limit +15% = 16 700). **22 siatki, te same nazwy i kolory co A2, żadnych nowych.**
- **Pudło (Blender) min (−22, −22, −0.1), max (22, 22, 43.83)**; było max z 26.2.
- Czasza: r 6.95 (było 6.05), ta sama wysokość (krawędź z 5.12, woda z 4.86); bęben ośmiokąt r 4.4.
- Cokół dolny z 4.5..13.6: ośmiokąt (apotema gzymsu 4.45), na osiach 4 nisze z popiersiami klas (−Y wojownik, +X mag,
  +Y łowca, −X kapłan), na przekątnych filary do r 5.8, z 13.75, na nich 4 misy ognia r 1.62, płomień do z ok. 18.6.
- Cokół górny z 13.6..21.6: ośmiokąt (trzon 2.4, gzyms 3.2), tablica od −Y, złote romby na pozostałych osiach.
- Założyciel ×1.5 (stopy z 21.7, korona z ok. 36): klinga odchylona ok. 31° od pionu w −X, szersza; jelec to dwa krótkie
  haki zagięte w dół wzdłuż rękojeści. Złote obrzeża naramienników, herb na plecach peleryny.
- **Nowe światła** (PointLight jak ogień): `light_7..10` (±3.11, ±3.11, 17.35), Range 24, Brightness 2.2.
  `light_1..6` bez zmian.
- **Kolizja (zmiany)**: czasza walec r 6.95, z 0.4..5.1; cokół dolny walec r 4.8, z 4.6..13.6 + 4 filary 2.7 × 2.6
  (środek r 4.4, przekątne) do z 13.75; misy walec r 1.6 do z 15.5; cokół górny walec r 3.2 do z 21.6; Założyciel blok
  6.5 × 5 × 14.5 od z 21.6. Miecz bez kolizji. Reszta jak A2.
- Sprawdzone przy budowaniu: każda bryła zamknięta i zwrócona na zewnątrz (`CHECK` w build.py nic nie drukuje), promienie
  z góry co 0.5 studa: 0 ścian odwróconych, 0 dziur w posadzce. Nazwa siatki = nazwa obiektu.
- Rendery `v5_1..3.png` 1280 × 720 (z oczu gracza ok. 64 studów, z ukosa z góry, zbliżenie na figurę i misy). Tło tylko
  w renderze; wieża ratusza ustawiona na 75 studów wysokości dla skali.

## Wersja 6 (R25, poprawki po ocenie v5): `v6.glb`, `build.py 6`
Bez zmian wobec v5: plan, niecka, schody, ławki, cokoły, misy, miecz, `arrive`, osie, **wszystkie światła `light_1..10`**.
- **Trójkąty 16 862** (v5: 16 668, limit 17 200). **22 siatki, te same nazwy i te same kolory hex, żadnych nowych.**
  Przyciemnienie zrobione przeniesieniem brył do istniejących ciemniejszych siatek. Pudło jak v5: min (−22, −22, −0.1),
  max (22, 22, 43.83).
- Nisze: popiersia z `posag_ostrze__Marble` (jasne) na tle `kamien_niecka__Slate`, nakrycia głowy `posag_klasy__Marble`.
  Atrybuty na niemal całe światło niszy: wojownik złota tarcza herbowa z ciemną wstęgą (była okrągła, myliła się ze
  słońcem) i grzebień hełmu, mag otwarta księga i świecąca kula (`swiatlo__Neon`, bez PointLight), łowca napięty łuk
  ze strzałą na ciemnej pelerynie, kapłan ośmiopromienne słońce.
- Dolny cokół: ramy nisz i filary z `kamien_ciemny__Slate` / `kamien_niecka__Slate` (były `kamien` / `kamien_jasny`).
- Figury klas wys. **7.8** (było 6.5), czapy postumentów 3.6 × 3.6 (było 3.2; z 3.6..4.0), trzony bez zmian, dalej wewnątrz
  murka niecki. **Kolizja figur**: klocek 3.0 × 2.8 × 7.8 od z 4.0 (było 2.5 × 2.3 × 6.5). Reszta kolizji jak v5.
- Założyciel: złote obrzeża naramienników 0.45 (było 0.62) przy barku, ramię z mieczem i dłoń ×1.2.
- Zacieki `sadza__Slate`: dolny cokół szersze o 50%, na górnym pasy na czterech przekątnych ścianach (z 15.1..19.9).
- Rendery `v6_1..3.png` (1 i 2 kadry v5; 3 to samo miejsce kamery, szerszy obiektyw, cały miecz), `v6_4.png` nisza i figury.
