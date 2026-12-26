# swiat.polana-krolikow v03 (2026-12-26, po krytyce 83)

`build_v03.py` → `v03.glb`, **31 705 trójkątów**, 37 obiektów, 65 siatek w grze. Obrazy: `widoki_v03.py` → `v03_1_wejscie.png` … `v03_4_z_gory.png`.
- Nory są wkopane w kopiec: w skarpie jest wycięty otwór (`cut`), płaskie dno, nierówna ziemna warga, brew z darni i zwisająca
  trawa; najmniejsze nie mają pierścienia. Zamiast 28 nor na kopcu jest 16, na małych kopcach 5 (`mouth`: darniowy daszek wchodzący w stok).
- Ziemia przed norami leży na stoku (raycast), nic nie wystaje w powietrze; kopczyk pod marchwią Króla też idzie po stoku.
- Wodospad płynie po skałach tuż przy skarpie i rozszerza się u stóp; staw i potok to jedna tafla bez nakładających się płatów.
- Nad wielką norą: okap z darni, dwie rany w ziemi, gruby korzeń wchodzący do środka.
- Król Królików: nogi z korzeni wchodzą w ziemię z rozłożonymi palcami, nad norą korona z plecionki: siedem zębów ze stokrotkami, małe marchwie.
- Koła (świat) bez zmian: 31,8 / 20,0, plac 29,1, Elita 19,6, wejście 33, plac do Elity 18.

Poprawki v03 po szóstej krytyce (84), układ bez zmian:
- Górna nora pod drzewem jest jedna: bez dziury w ziemi nad nią, okap z darni tuż nad otworem, oba korzenie krótsze i odsunięte.
- Trzy największe głazy na froncie siedzą głębiej, bez brązowych pęknięć; pod nimi ziemia i darń zamiast łuku cienia. Głaz nad
  ścieżką przy (-17, 7) zostawia co najmniej 9 st. wysokości (`HEADROOM` w wydruku `build_v03.py`).
- Oczy kamiennego zająca wpuszczone w głowę. Dolna tafla wodospadu szersza, bez czarnej szpary, mokre głazy u stóp, mniej
  smug, szersze i zgodne z nurtem.

Poprawki v03 po piątej krytyce (83), układ bez zmian:
- Front kopca: zamiast stosu gładkich bloków na wpół zakopane głazy różnej wielkości (`STONES`, `outcrop`): odłupane płaszczyzny,
  darń na wierzchu i u stóp; te same przy wodospadzie. W dawnej brązowej bliźnie jest nora między korzeniami.
- Staw: zatoczka pod prawą strużką (`BAY`), brzeg tafli liczony z wysokości ziemi, więc dno nie wystaje; niski brzeg dookoła.
- Korzeń nad wielką norą cienki na obu końcach, schodzi wzdłuż łuku. Skraj modelu (`rim_dip`) chowa się pod trawę gry
  (`krolik_rim` w `tools/kit/world_models.py`), nie widać linii.
- Nora Króla to izba (`den`): stos marchwi na słomie, latarnia, trzecie światło; kolizja: tył, boki i strop. Korona z jasnego
  złotawego drewna (`korona`), marchewki wiszą na sznurkach. Ściany ukryte w ziemi i w kopcu są wycięte (`buried`).

Poprawki v03 po czwartej krytyce (80), koła i drogi bez zmian (Elita 19,6, plac 29,1, wejście 33, plac do Elity 18):
- Kopiec: skarpy to luźna siatka z wybrzuszeniami i okapami (`SWELLS`), prawdziwymi wgłębieniami gołej ziemi (`HOLLOWS`),
  nierównym brzegiem darni (`LIPS`), krzakami (`bushes`) i warstwową skałą (`CRAGS`); korzenie wychodzą z ziemi, rozwidlają się i wracają (`ROOTS`).
- Wodospad: nora w skarpie (`SPOUT`), trzy różne tafle i boczna strużka (`sheet`), nieregularna piana; potok kończy okrągły staw z trzciną (`POOL`).
- Wielka nora: pod podłogą jest ziemia modelu, więc teren gry już jej nie przebija; druga latarnia oświetla marchew.
- Dwór: drzwi Króla ok. 7 × 8 studów, siedzisko z krzywych korzeni, złamany łuk z prawej, niskie rzeczy na skraju koła (`low`).
- Kolizje biorą skarpy z `build_v03.py` (`bank`, `lip_of`); kopczyk w przerwie płotu przy (60, −45) jest pełny.

Poprawki v03 po trzeciej krytyce (84), koła i drogi bez zmian (Elita 19,6, plac 29,1, wejście 33, plac do Elity 18):
- Wielka marchew (`giant`): zwężona ku ziemi, ciemne rowki, u Króla lekko pochylona, pęknięte ramię, kopczyk ziemi i pięć korzeni u nasady.
- Wodospad: cztery skalne progi (`BEDS`), cienka szersza woda zawinięta w stronę wejścia, brzegi w skarpie, kamienie po bokach, piana.
- Dwór: łuki różne (cały, złamany, niski i gruby), siedzisko Króla z kamienia i korzeni (`SEAT`).
- Potok kończy się przed skrajem modelu w trzcinach, kamieniach i mokrej ziemi. Koc ze zwykłego płótna. Kopce przy płocie leżą w przerwach.

Poprawki v03 po drugiej krytyce (83):
- Kopiec pod kamiennym zającem ma płaski wierzch (`HARE`), cokół jest w nim zagłębiony. Głaz sprzed nory stoi teraz przy (−54,2, −10,6).
- Kopiec Króla (53,5, 19,5) ma 11,5 wysokości, zwykły za nim obniżony z 17 do 9; portal i korona 1,24 raza większe. Dwór: trzy łuki
  z korzeni (`ARCHES`), omszałe głazy, nadgryzione marchwie, szersza wydeptana ziemia (`court`). Wszystko stoi poza kołem Elity.
- Wodospad wypływa z ciemnego otworu pod kamiennym nadprożem; u stóp pierścień piany i cztery mokre kamienie.
- Dolna skarpa ma wybrzuszenie i wklęsłość (`BULGES`; te same liczby zna `krolik_bulge` w `tools/kit/world_models.py`), a skałki
  są zebrane w wychodnie zamiast równo rozłożonych.

# swiat.polana-krolikow v02 (2026-12-26, po krytyce 82)

`build_v02.py` → `v02.glb`, **30 547 trójkątów**, 36 obiektów, 62 siatki w grze. Obrazy: `widoki_v02.py` → `v02_1_wejscie.png` … `v02_4_z_gory.png`.
- Układ, obrys, skala 1,2, wejście, ścieżka na szczyt, płot i jego przerwy, kamienie w potoku: bez zmian.
- Kopiec: goła ziemia pod darnią, korzenie wiśni po wszystkich skarpach, łuki z korzeni nad wielkimi norami, małe otwory czatowni pod
  krawędziami, skalne żebro zamiast ostrej fałdy przy początku ścieżki, wielka nora w ramie z trzech splecionych korzeni.
- Wydeptane ścieżki są pomalowane w siatce ziemi (`RUNS`, `trod`), nic nie leży na trawie.
- Marchwie i kapusty prawdziwej wielkości, nadgryzione, z dołami w grządkach. Olbrzymie marchwie są trzy: w ogrodzie, na
  kopcu Króla, w wielkiej norze.
- Miejsce Elity: wydeptany dwór przed kopcem Króla Królików (52,5, 17): nora pod koroną z korzeni, marchew na szczycie, małe marchwie
  w darze. W danych Elitą jest nadal wilk (`camp.elite.kind = "wolf"`), bo króliki nie mają Elity.
- Kamienny zając na niskim kopcu z lewej od wejścia. Zniknęły legowiska i tropy wilków (`slady`).
- Koła (świat): plac 28,4 → 29,1, największe 30,4 → 31,8, Elita 18,4 → 19,6, trzecie 18,2 → 19,2; wejście 33, plac do Elity 18 (bez zmian).

Poniżej wpisy v01 (ustawienie w grze, kolory wspólne).

# Wpisy do plików wspólnych: swiat.polana-krolikow v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu duża
i wysoka (lekcja z R13: „trochę wyżej”).

## Co to jest
Polana Królików: Króliczy Kopiec, dom królików i pierwsze expowisko w grze (`meadows_rabbitfields`, 1–4). Słoneczne,
otwarte i czytelne: nowy gracz od razu widzi cel, króliki i wilka.
- **Króliczy Kopiec**: 42 studów wysokości, miękkie trawiaste warstwy, jasne skałki i 21 okrągłych nor różnej wielkości.
  Ścieżka szeroka na ok. 5 okrąża go dwa razy i wchodzi na szczyt. Na szczycie kwitnąca wiśnia (razem 70 studów), płatki
  leżą na ścieżce.
- **Wielka nora** u stóp kopca, na wprost wejścia: otwór 12 × 11, wchodzi się ok. 13 studów w głąb do przytulnej komory z
  korzeniami. W środku stos olbrzymich marchwi, kapusty, gniazdo ze słomy i świecąca latarnia.
- **Splądrowany warzywnik** (30 × 26): marchwie do 7 studów, kapusty, w płocie 5 wygryzionych przerw, pod płotem 6
  podkopów. Jedna marchew utknęła w przerwie, nadgryziona leży w połowie drogi do wielkiej nory.
- Źródło spada z kopca do potoku; **kamienie przez wodę** prowadzą na łączkę z zapomnianym piknikiem (koc, kosz, chleb).
- Trzy mniejsze kopce i jeden niski pagórek z norami, 7 brzóz, okrągłe głazy, łany koniczyny, stokrotki, jaskry i chabry.
- **Ślad wilków**: trzy wygniecione legowiska w trawie i tropy.
- **Otwarta łąka** r 15 i prosta droga wejścia, bez przeszkód.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud): **29 481 trójkątów** (limit ~30 000, każda siatka < 5 000), 29 obiektów
  `krolik_<element>` + sześcian 1 stud `world_rabbit_glade_01__ref` w początku sceny (znacznik, nie renderować). Każdy
  obiekt ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu:

  | obiekt | trójkąty (około) | co to jest |
  |---|---|---|
  | `grunt_p`, `grunt_t` | 1360, 1080 | łąka z mniejszymi kopcami i korytem potoku (przód, tył), fartuch do −5 |
  | `kopiec_d`, `kopiec_s`, `kopiec_g` | 520, 570, 680 | wielki kopiec: dolna, środkowa i górna warstwa ze szczytem |
  | `sciezka`, `skalki` | 860, 1390 | ścieżka na szczyt; jasne skałki w zboczach |
  | `nory_d`, `nory_g` | 1630, 1300 | nory przy ziemi, w małych kopcach i pod płotem; nory wyżej na kopcu |
  | `wielka_nora`, `korzenie`, `spizarnia` | 200, 1240, 990 | komora; korzenie, próg i trawa nad nim; marchwie, kapusty, gniazdo, latarnia |
  | `wisnia`, `kwiaty_w`, `platki` | 370, 820, 70 | pień i konary; kwitnąca korona; płatki |
  | `warzywnik`, `marchewki`, `kapusty`, `plotek` | 360, 2300, 930, 1770 | grządki, warzywa, płot |
  | `potok`, `kamienie` | 270, 1220 | źródło, woda, piana; kamienie przez potok, głazy |
  | `piknik`, `slady` | 910, 390 | koc, oba kosze, jedzenie; legowiska i tropy wilków |
  | `brzozy`, `liscie_b` | 1060, 1570 | pnie i liście brzóz |
  | `koniczyna`, `kwiaty_l`, `kwiaty_p`, `kepki` | 1490, 1890, 2010, 210 | koniczyna, kwiaty (lewa, prawa strona), kępy trawy |

- Proponowana nazwa: `world_rabbit_glade_01` (Data/WorldModels, rola `"camp"`, mapa `meadows`).
- Układ (Blender (x, y, z) → gra (x, z, −y)): początek = środek polany na poziomie łąki, wejście od −Y. Obrys
  x −66…69, y −68…68 = **135 × 135 studów**, wys. 70,2.
- Kolory (do `KitColors`):
  - łąka: `trawa` #7C9E4A, `trawa2` #8DAE55, `trawa3` #698A45, `trawa_j` #A2BE62, `siano` #B7A95E, `siano2` #9E9450,
    `sciezka` #C4A26A, `sciezka2` #B49160, `ziemia` #7A5A3C, `ziemia2` #8C6A48, `grzadka` #5F432E, `nora` #A07A52,
    `nora2` #8A6643, `gleb` #3B291C, `czern` #1E1510;
  - skała i woda: `skala` #C6BCA8, `skala2` #AEA491, `skala3` #D6CDBA, `woda` #5FAFB4 (chrop. 0.12), `piana` #E8F4EE;
  - drewno i drzewa: `korzen` #94744F, `korzen2` #7C5F42, `kora` #6B4C3E, `kora2` #7D5B4A, `kwiat` #F6C6D2, `kwiat2`
    #F0B2C6, `kwiat3` #FBE3E6, `brzoza` #EDE8DC, `brzoza2` #3C3936, `lisc` #8FB544, `lisc_j` #B4CC58, `lisc_d` #6C933A,
    `plot` #C9AE86, `plot2` #B0946C, `drewno_j` #EAD3A4;
  - warzywa: `marchew` #F29A40, `marchew2` #DE8230, `nac` #5C9A3A, `nac2` #76B248, `kapusta` #A9CF78, `kapusta2` #84B45C,
    `kapusta3` #D3E6A6;
  - drobne: `wiklina` #C79A5A, `wiklina2` #A67C44, `koc_n` #4F78B0, `koc_k` #F3E9D2, `chleb` #C88A48, `gliniany` #B8734E,
    `metal` #4A4A4E, `lodyga` #6A9A40, `kon` #4F9446, `kon2` #63A850, `kon_k` #D58AC4, `kon_k2` #F0E2F0, `platek` #FBF7EC,
    `srodek` #F2C43C, `jaskier` #F6D243, `chaber` #5D7EE0.
- Neon: `ogien` #FFB35C (szkło latarni). Jedno światło: latarnia w wielkiej norze (5.5, 1.5, 1.6), #FFAD5C, zasięg ~18.
- Warto dodać w grze: spadające płatki pod wiśnią, plusk źródła przy (−38, 11, 1), motyle nad kwiatami.
- Króliki, wilk, postać, dalsze drzewa i góry na renderach pokazują skalę, nie ma ich w GLB.

## Ustawienie w grze (sprawdzone na danych, do obejrzenia w Studio)
- **at = { x = -625, z = 190 }, rot = 0**, podłoże y = 7.5: wolna łąka na południe od Kupieckiego Traktu, wejście na
  północ, w stronę traktu. Mapa = (−625 − bx, 190 + by). Obrys na mapie: x −694…−559, z 122…258.
- Tło renderów to prawdziwy teren gry próbkowany w tym miejscu.
- Punkty: łąka (0, −27) r 15 → (−625, 163); brama (0, −44) → (−625, 146); próg (0, −66) → (−625, 124); wielka nora
  (0, −8) → (−625, 182); warzywnik (43, −37) → (−668, 153); piknik (−52, −23) → (−573, 167); legowiska wilków (51, −6)
  → (−676, 184).
- Proponowany wpis obozu:
  - `camp = { area = "meadows_rabbitfields", kind = "rabbit", plaza = { { 0, -27, 15 } }, gate = { 0, -44 }, door = { 0, -66 } }`;
  - nowe miejsce w `SITES` (np. `rabbitHill = { x = -625, z = 190, rot = 0 }`), krąg `avoid` r 80, `clear = 80`;
  - w `Data/MeadowsGrounds.meadows_rabbitfields` grupa obozowa `rabbit` na łące (dx 0, dz −27 od miejsca).
- Odległości od środka modelu: przybycie do obszaru (−672, 0) 196, punkt odrodzenia (−700, 30) 176 (krąg r 40),
  kotwica pierwszego polowania `frost_carcass` (−640, 60) 131, kapliczka 253, farma 387 (krąg r 80), posterunek 260,
  Szepczący Krąg 440, Kupiecki Trakt 184, droga do przystani rybaka ok. 125. Najbliższy róg płotu jest 111 od punktu
  odrodzenia. Mira i brama są przy trakcie, farmer i kotwice płotu farmy po jego północnej stronie.
- Dojście: proponowana dróżka (szer. 8, `Ground`) (−620, 7) → (−617, 30) → (−615, 60) → (−618, 95) → (−625, 124); mija
  truchło `frost_carcass` o 25, teren na niej 8,4–9,6, prawie płasko.
- `build.py` sprawdza promieniami: łąka i droga wejścia są płaskie i puste do 14 w górę; cała ścieżka na szczyt ma nad sobą
  8 wolnych studów; środek wielkiej nory jest wolny na 8,5 do ok. 13 studów w głąb (do Blender y 6).

### Co zastępuje
- `replacesBuilds = { "Warren_2", "Warren_3", "Warren_5", "PastureBasket",
  "Ground_carrotPatch_meadows_rabbitfields_1", "Ground_clover_meadows_rabbitfields_2",
  "Ground_clover_meadows_rabbitfields_5" }`: norki z `Logic/MeadowsGen/Homes.luau` (`warrens`), kosz pasterza z
  `Landmarks.luau` (`pastureTraces`), grządka i koniczyna z `Grounds.luau` (`carrotPatch`, `clover`) w obrysie lub na skraju.
  Numery scen `Ground_*` mogą się przesunąć po dodaniu kręgu `avoid`, więc sprawdzić po nim.
- W obrysie leżą też grupy `meadows_rabbitfields_1` (−612, 161), `_2` (−572, 119, na skraju) i punkt trasy watahy
  `meadows_rabbitfields_pack1` (−641, 137): krąg `avoid` powinien je przenieść, potem przejrzeć liczbę grup.
- W obrysie nie ma drzew, krzaków zielarskich ani wody. Pozostałe `warren`, `clover` i norki zostają: niosą ten sam motyw
  po całej Polanie.

## Teren
- Dziś teren w obrysie ma 4,4–10,3. Potrzebne wyrównanie: `pads = { { x = 0, y = 0, rIn = 74, rOut = 98, h = -0.3, material = "Grass" } }`
  (tuż pod modelem, który ma własną ziemię). **Nowych wzgórz nie trzeba**, kopiec jest w modelu. Łagodny garb
  (−560, 210) z `Data/Terrain/meadows` `hills` zostaje pod wyrównaniem.
- Wycięcia `holes` (tylko potok; wielka nora leży nad poziomem 0 i otworu nie potrzebuje):
  { x = −40.5, y = 9, rx = 7, ry = 6.5, depth = 2.5 }, { x = −38, y = −4, rx = 6, ry = 11, depth = 2.6 },
  { x = −32.5, y = −19, rx = 6.5, ry = 11, depth = 2.8 }, { x = −39, y = −35, rx = 9, ry = 7, depth = 3 },
  { x = −55, y = −42, rx = 13, ry = 7, depth = 3.3 }. Potok kończy się na skraju modelu przy (−66, −46): najprościej zasłonić
  koniec sitowiem albo dociągnąć małą plamę wody w terenie.
- `grunt_*`, `kopiec_*` i `sciezka` potrzebują kolizji z siatki (albo ramp wzdłuż ścieżki: funkcja `ledge` w `build.py`).
- Test „camp” mierzący płaskość terenu przejdzie na wyrównanej łące; kopiec to model, nie teren.

## Kolizje / rozgrywka
- Kolizja: ziemia, kopiec, ścieżka, ściany i strop wielkiej nory (pudła; środek pusty), oba łuki korzeni przy wejściu, stos
  marchwi, płot (cienkie pudła, **5 przerw przechodnich**), wielkie marchwie i kapusty (walce), kamienie przez potok (płaski
  wierzch 0.35), głazy, pnie brzóz (walec r 1) i wiśni (r 2.5).
- Bez kolizji: kwiaty, koniczyna, kępy, liście, korona wiśni, płatki, koc, naczynia, legowiska, tropy, trawa nad norą, pierścienie
  nor na ścieżce.
- Potok jest płytki (ok. 1,5), można go przejść w bród.
- Nory (lista `DOORS`) to gotowe punkty, z których króliki mogą wyskakiwać (PLAN §10). Szczyt kopca to dobre miejsce na
  punkt widokowy albo skrytkę dla nowego gracza.
- Bez krwi i kości, bez symboli religijnych, nic nie wisi; celowo nie ma stracha na wróble (kształt krzyża).

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Polana Królików, Króliczy Kopiec v01 (Blender, 29 481 trójkątów, 29 obiektów, obrys 135 × 135 st.,
  kopiec 42 st., z wiśnią 70 st.), montaż `art/zespol/swiat/polana-krolikow/v01_montaz.png`.
