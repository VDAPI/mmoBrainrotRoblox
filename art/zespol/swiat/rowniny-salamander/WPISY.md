# Równiny Salamander v03 (2026-12-26): poprawki po krytyku

Zostają: nazwa, początek, miejsce, skala 1,2, obrys, schody, łaźnia, plac i koło Elity. `v03.glb`, ok. 31 tys. trójkątów,
największa siatka ok. 2 300.

- **Kaskady od nowa** (`falls`, `landing`, `spill`): brzeg misy jest w tym miejscu wytarty, woda wychodzi z tafli,
  przegina się przez próg i spada jedną taflą, której boki leżą na ścianie; na dole piana. Trzy szerokości, dwie główne drogi
  wody od szczytu do dołu. Fala zawsze trafia w wodę niższej misy albo w oczko, z którego zaczyna się strumień.
- **Tarasy**: misy z przodu stoją na różnych wysokościach (`STEP`), różny nawis i grubość brzegu.
- **Wielka salamandra** leży w poprzek stożka: biodra z lewej, ogon zawraca pod nią przodem, cztery łapy z rozstawionymi
  palcami trzymają prawdziwą powierzchnię stożka, głowa z boku, gruba żuchwa, język, małe zęby, żar w gardle.
- **Strażnicy bramy**: niższe i szerzej rozstawione cokoły, dłuższy płaski pysk z linią ust, plamy; wysoki słup nie zasłania grzbietu.
- **Strumień** zwęża się i kończy w oczku; szczelina z żarem kończy się przed nim w czarnej, zastygłej skorupie.
- **Nory** głębokie: ciemny pierścień, tunel, żar w głębi, kamienie na krawędzi. **Wylinki** układają się na skale (`shed_skin`
  bierze wysokość spod każdego punktu). Trzciny nie rosną w słupie ani w kamieniach.
- Kolizja: `tools/kit/world_models.py` (posągi, światła nor i głowy).

---

# Równiny Salamander v02 (2026-12-26): przebudowa

Zostają: nazwa, początek, miejsce, skala 1,2, schody z bazaltu, łaźnia, układ wysokości basenów. `v02.glb`, 30 tys. trójkątów
(v01: 29 831), największa siatka ok. 2 200.

- **Znak miejsca**: wielka kamienna salamandra (ciemny bazalt, plamy ochry, żar w pysku i oczach) owinięta wokół stożka
  gejzeru, głowa ok. 30 st. nad ziemią, zwrócona do placu. Rzeźba z pól odległości (`../rzezba.py`), `salamander()`.
- **Tarasy**: brzegi w okrągłych płatach, cień pod brzegiem, nacieki w pasach mineralnych, szeroka stopa; barwy
  przygaszone (trawertyn #BCA684 zamiast prawie białego); cienkie, półprzezroczyste kaskady; trzy niskie misy u stóp.
- **Plac**: wytarte, fazowane kamienie, które na brzegu nikną w popiele; medalion ze zwiniętą salamandrą; gorący strumień do
  szczeliny z żarem.
- **Miejsce Elity**: popękany bazalt, za kołem płyty nad żarem i wielka skała do wygrzewania z wylinką i jajami.
  Koło (−32, −32) r 15,1 jest puste (kości hien przeniesione pod schron).
- **Brama**: dwie rzeźbione salamandry, cokoły rozsunięte: wejście 26 st. (było 16). Bazalt: odłupane szczyty,
  drugi odcień, pęknięcia. Nowe kosze ognia.
- Kolizja: `salamandry_collision` w `tools/kit/world_models.py` czyta `TOPS`, `ROCK` i `beast_path` z `build.py`.

---

# Wpisy do plików wspólnych: swiat.rowniny-salamander v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu duża.
Ustawienie policzone na danych mapy (skryptem, z obrysu siatki), **nie sprawdzone w Studio ani testami**.

## Co to jest
Gorące źródła Równin Salamander (`ashen_flats`, 45–50, salamandry i hieny): pierwsze miejsce, które gracz widzi po
wyjściu z przełęczy na popielną pustynię. **Góra trawertynowych basenów** wspina się łukami na wysokości ok. 3, 9, 16,
24, 32 i 39.5 st. (31 basenów, najwyższy samotny na szczycie, i 10 małych mis pomiędzy): turkusowe serca, zielony i bursztynowy
pierścień, szerokie kremowe brzegi do chodzenia, kaskady z basenu do basenu. Obok **znak miejsca: stożek gejzeru,
59 st.**, pochylony, z pierścieniami nacieków, wiszącymi misami i bliźniaczą iglicą (34 st.). Za nimi klif z **organów
bazaltowych** (do ok. 40 st.); jego niższe słupy są **naturalnymi schodami** (29 stopni, szer. ok. 7 st.), które od
wschodu tyłem wchodzą na najwyższy basen. Z boku ciepłe **bazaltowe płyty nad żarem** (tu wygrzewają się salamandry),
nory z ciepłym światłem u stóp drugiego klifu, gniazda gładkich jaj, wylinki. Po drugiej stronie **łaźnia królestwa
popiołu**: trzy stojące kolumny z belką, trzy złamane, ciepły basen, apsyda z pękniętą półkopułą, okrągła mozaika
z wymyślonym wirem kafli. W rogu **kąt hien**: skalny schron, żebra i czaszki, czyste i stare. Z przodu plac ze
spękanej gliny popiołu i wyjście między dwiema kamiennymi salamandrami na bazaltowych cokołach.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **29 831 trójkątów** (limit ~30 000, każdy obiekt < 5 000), 17 obiektów
  `salamandry_<element>` + sześcian 1 stud `world_salamander_springs_01__ref` w początku sceny (znacznik, nie renderować).
  Własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu:
  `tarasy_dol` 1932, `tarasy_srodek` 3258, `tarasy_gora` 2250, `tarasy_male` 934 (baseny), `woda` 2340 (kaskady, piana,
  strumień do łaźni), `gejzer` 3960 (stożek, misy, iglica, 5 małych fumaroli), `schody` 1160, `klif_tyl` 1588,
  `klif_boki` 1196, `plac` 538, `plyty` 761 (płyty nad żarem), `gniazda` 2777 (4 nory, 3 gniazda jaj, 4 wylinki),
  `detale` 2028 (osmalone trzciny, skorupy siarki, obsydian, zaspy), `laznia` 2399, `mozaika` 222, `brama` 1196, `hieny` 1292.
- Proponowana nazwa: `world_salamander_springs_01` (Data/WorldModels, rola "camp" jak `dead_oasis`), mapa `ashen`.
- Układ (Blender, droga od −Y): początek = środek modelu na poziomie terenu. Obrys x −67.7…68.2, y −67.8…67.0 =
  **136 × 135 studów**, wys. 59.4, najdalszy róg 90 st. od środka.
  Punkty: plac (0, −30) r 15, brama (0, −56), prześwit między koszami ognia ok. 15 st., droga x −5.5…5.5, stożek
  (−35, 34), oś tarasów (17, 34), początek schodów (55, 14), łaźnia (42, −28), mozaika (24, −28), płyty (−34, −9),
  nory (−51.5, −22.5), (−50.5, −9.5), (−51, 1.5), (−13.5, 41.5), hieny (−40, −43).
- Spody słupów bazaltu i ściany basenów schowane w wyższych basenach są pominięte (oszczędność trójkątów).
- **Para nie jest w GLB**: kłęby na renderach to tylko scena. W grze ParticleEmitter w wylocie stożka (−31, 32.5, 58),
  słabe na 5 fumarolach (z listy świateł) i nad basenami; opcjonalnie wybuch gejzeru co kilka minut.

## Proponowane ustawienie (policzone, do sprawdzenia w Studio)
- `at = { x = -616, z = 180 }`, **`rot = 12`** (ModelFrame: przód (−sin rot, −cos rot), czyli na północ z lekkim skrętem
  na zachód, do przybywających). Punkty na mapie: plac (−622, 151), brama (−628, 125), drzwi (0, −70) → (−631, 111),
  stożek (−577, 205), łaźnia (−663, 161), hieny (−586, 130), schody (−667, 205).
- Prześwity od obrysu modelu: droga główna z przełęczy Spalony Bród (z = 0) 100 st., droga od portalu miasta 23, szlak
  do Martwej Oazy 14 (od krawędzi). Kręgi `avoid`: Gorące Źródło (−680, 300; r 40) 18.6, portal miasta (−770, 160; r 60)
  19.5, respawn (−700, 52; r 40) ponad 29. Kotwica `ash_spring_stones` 30 st. od obrysu (krąg 4 st.), Ghasha
  (−642, 300) ok. 30 lub dalej, posterunek (−728, 0), przybycie (−680, 0), Kesra i Brokk przy zwiadowcy oraz Brama z Żeber
  daleko poza modelem. `world_dead_oasis_01` (−465, 610) ponad 400 st. dalej; inne modele świata też nie sięgają.
- Do modelu nie ma dziś drogi. W `Data/Areas/ashen.luau` dopisać krótką odnogę od drogi miasta, w osi bramy:
  `{ points = { -637, 81, -631, 111 }, width = 8, material = "Ground" }`; dalej prowadzi glina z modelu.
- W `Data/Areas/ashen.luau` dopisać site `salamanderSprings = { x = -616, z = 180, rot = 12 }` i
  `avoid` `at("salamanderSprings", 90)`. Krąg przesunie grupy `ashen_flats`, które dziś losują się w tym miejscu,
  i punkty zbierania; sprawdzić `tests/ashen.spec`.
- **Zastępuje**: w tym miejscu nie stoi żaden nazwany build (`Logic/AshenGen/Flats.luau`: `ribcage`, `hyenaDen`, `GlowPit`,
  `fissures` / `BaskingSlab_2…6`, `HotSpring`, `RunesmithCamp`, `ShamanRest` są poza obrysem i zostają), więc
  `replacesBuilds = {}`. Znikają tylko losowe siedliska `Ground_ashen_flats_*` z `Logic/AshenGen/Grounds.luau`
  (motywy `basking` i `hyenaDen`), drzewa i kamienie w kręgu `clear`. Tematycznie model przejmuje rolę serca
  Równin; płyty `fissures` i `hyenaDen` przy drodze mogą zostać jako zapowiedź.
- Wpis w `Data/WorldModels` (propozycja):
  `ground = { samples = { { 0, 0 }, { 0, -40 }, { -50, -45 }, { 50, -45 }, { -50, 45 }, { 50, 45 } }, sink = 0.05 }`,
  `pads = {}`, `clear = 92`, `persistent = false`, `sites = { "salamanderSprings" }`,
  `camp = { area = "ashen_flats", kind = "salamander", plaza = { { 0, -30, 13 } }, gate = { 0, -56 }, door = { 0, -70 } }`.
  `sink` musi być mały: płyty placu leżą na +0.16, spękania na +0.06, strumień na +0.14.
- **Teren** (`Data/Terrain/ashen.luau`), tylko dla otwartego świata:
  - `flats`: `{ x = -616, z = 180, r = 84, blend = 16, layout = "open" }`; cztery rogi (do 90 st.) stoją na przejściu,
    słupy i skały mają stopy 0.6 st. pod ziemią, więc na przejściu różnica nie może być większa;
  - zimna szczelina `{ -640, 120, -600, 160, -560, 150 }` przecina plac i kąt hien: usunąć z otwartego układu; druga,
    `{ -700, 220, -660, 250, -640, 236 }`, wchodzi pod tył modelu: usunąć albo skrócić do (−700, 220);
  - **bez otworów w terenie i bez wzgórz**: wszystkie baseny są nad ziemią; niecka Gorącego Źródła zostaje bez zmian.

## Kolizje / rozgrywka
- **Puste pola**: plac r 15 i prosta droga plac → brama → odnoga (`build.py` sprawdza to i wypisuje `PLAZA clear`); do
  tego pole x −26…−16, y −45…−14 między placem a płytami i pas x −25…20, y −14…−8 przed tarasami.
- Baseny: walec pełny do wysokości brzegu − 0.6 (tafla, po której się brodzi), brzeg szer. do 2 st. o 0.6 wyżej. Woda
  basenów to jedna nieprzezroczysta tafla bez dna pod spodem, więc kolizja musi leżeć na tafli.
- Schody: 29 par słupów, stopień ok. 1.36 st. co ok. 2.7 st.; najlepiej kolizja jako pochyłe rampy w odcinkach. Z nich
  schodzi się na brzegi basenów po słupach obok. Od przodu różnice między łukami to 6–8 st., czyli na granicy skoku.
- Pudełka/walce: stożek (3–4 walce coraz węższe), iglica, fumarole, słupy klifów (grupami), kolumny, ściany i apsyda
  łaźni, cembrowina, cokoły salamander, kosze ognia, schron hien (pusty w środku), jaja, duże obsydiany.
- Bez kolizji: kaskady i piana, strumień, mozaika, kafle, trzciny, siarka, drobne kości, wylinki, pęknięcia żaru.
  Płyty nad żarem mają 0.5–1.5 st. wysokości: zwykła kolizja, można na nie wejść.
- Nory (4) i schron hien = punkty wyjścia potworów. Modele salamander i hien zostają z gry.

## Kolory i światła
- Do `KitColors`: `trawertyn` #E6DDCA, `trawertyn2` #D2C2A6, `trawertyn3` #BDA584, `ochra` #B88A5C, `rdza` #A06E4C, `siarka` #CDB65E,
  `siarka2` #B89A3E; woda `woda_t` #27A7A8, `woda_g` #7FC49A, `woda_z` #E8B040, `woda_o` #F07A1E, `woda_s` #79C4BC, `piana` #CFEDE6;
  `bazalt` #484750, `bazalt2` #56555F, `bazalt3` #7D7878, `obsydian` #15131B, `obsydian2` #2A2536; `glina` #9A8D80, `glina2` #8A7D71,
  `glina3` #A89B8C, `szczelina` #352B27, `popiol` #8E8780, `czern` #14110F; `kamien` #A39A92, `kamien2` #847B76, `kamien3` #BDB4A8,
  `kafel` #3F9A98, `kafel2` #235A66, `kafel3` #C8863C, `kafel4` #D8CCB4, `braz` #8A6236; `jajo` #E6CBA6, `jajo2` #D3A57E,
  `wylinka` #D6C4A0, `wylinka2` #B98A5C, `trzcina` #4A3A2C, `trzcina2` #6E5638, `kosc` #E2D9C4, `kosc2` #C8BCA2.
- Neon: `zar` #FF5A14, `zar2` #FF9A3A. Woda lekko świeci (na renderach emisja 0.3–0.7): w Roblox Glass albo SmoothPlastic
  o jasnym kolorze, nie pełny Neon.
- Światła (PointLight, Blender (x, y, z)): wylot stożka (−33, 33, 59.5) mocniejsze; fumarole (−57, 15, 13.8), (−52, 7.5, 7.8),
  (−12.5, 8.5, 9.3), (57, 36, 11.8), (−60, 41, 17.8); płyty (−34, −9, 3), (−31, 9, 3); nory (−49.1, −23, 1.8), (−47.1, −9.7, 2.4),
  (−48.9, 2.2, 1.5), (−12.9, 38.6, 2.1); gniazda (−42, 6, 4.6), (−19.5, −8, 4), (54, 7.5, 4); łaźnia turkus #73F2E6
  (44.2, −28, 3); kosze ognia #FF9947 (27.4, −17.4, 5.6), (36.4, −38.2, 6), (±8.8, −61.5, 5.8).

## Twarde zasady
Bez krwi (kości białe i czyste, bez czerwieni obok); bez krzyży i symboli religijnych (mozaika = wir kafli, fryz = krople
ognia, okna-nisze bez szprosów); nic nie wisi, belka łaźni leży na trzech kolumnach.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Równiny Salamander v01 (Blender, 29 831 trójkątów, 17 obiektów, obrys 136 × 135 st., wys. 59), montaż
  `art/zespol/swiat/rowniny-salamander/v01_montaz.png`.
