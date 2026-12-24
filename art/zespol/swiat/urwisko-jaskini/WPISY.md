# Wpisy do plików wspólnych: swiat.urwisko-jaskini v02 (Wilcza Nora)

v02 (2026-12-24, po ocenie krytyka 70: goły dziedziniec, pajęczyny mówią „pająki”, kamienie pod ziemią, śmietnik z desek).
Plik `v02.glb`, **26 415 trójkątów**, 28 obiektów `urwisko_<element>` (największy 3 788) i znacznik `world_cave_cliff_01__ref`;
w grze 26 403 (bez zasłony `urwisko_mrok`). Obrys x −75,8…75,6, y −83,6…33,2, wys. od −2,3 do 81. Montaż: `v02_montaz.png`.

## Co jest nowe
- Skała nad wylotem to **wilczy łeb** (`glowa`, `glowa_rysy`, `szczeka`): uszy (jedno złamane), bursztynowe ślepia, kły wokół
  wejścia. Sam wylot i korytarz bez zmian: **20 × 19,5 st. wolne**, początek układu i linia ściany jak w v01.
- Podejście: dwa ogromne **podrapane pnie** z czaszkami łosi i strzępami sukna, złamane pale, zwalony pień z pazurami.
- Dziedziniec: wydeptana ziemia ze śladami łap (`ziemia`, `tropy`), szkielet olbrzymiego łosia (`los`), **skała wycia** Alfy na
  zachodzie (`polka`), menhir z zerwanymi łańcuchami, łupy pokonanych (podarty sztandar, tarcza, włócznie, latarnia).
- Księżycowe kryształy (`ksiezyc`) zamiast grzybów i pajęczyn; mech narzucony na skałę. Bez krwi, krzyży i szubienic.
- Zniknęło: pajęczyny, kokony, grzyby, strumień i kaskada, deski, drzwi palisady, półka z rampą i pagór z tarasami.

## Import i gra
- Nazwa i miejsce bez zmian (`world_cave_cliff_01`, skala 1, bo wylot i teren są docięte do modelu).
- Kolizje: `cave_collision` (kolumny skały, ościeża, przypory) i lista `SOLIDS` z `build.py`. Bez kolizji: korzenie, mech, drobne
  kości, łańcuchy, włócznie, trawa, wydeptana ziemia.
- `camp.plaza` { 17, −25, 16 } → { 18, −30, 16 } (dalej od dolnych kłów). **Tablica jaskini** stała w paszczy: `Data/Areas/duskwood`
  ma teraz przy wejściu `sign = { x = −21, z = −72 }` (przy podrapanych pniach), czyta to `Logic/SignSpots`.
- Światła: 2 bursztynowe pod brwiami (22), 5 chłodnych przy kryształach (16), latarnia (14). Neon: `slepie`, `ksiezyc*`, `ogien`.
- Render: `python build.py --samples 20`, montaż `python3 montage.py v02 "26 415"`.

---
# v01 (historia, już nie w grze)

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu
duża (lekcja z obozów: małe modele 22–32, duże 100).

## Co to jest
Urwisko z Jaskinią: wejście do jaskini w Mrocznym Borze (20–45). Ciemne łupkowe urwisko (korona ok. 58 st. nad
dziedzińcem, skrzydła schodzą do ok. 20 st.) wygina się łukiem wokół skalnego dziedzińca jak amfiteatr: warstwy skały
z półkami, mech na półkach, wystające ostrogi skalne, piarg u stóp. U podstawy ogromny wylot jaskini: **prześwit
20 × 19,5 st.** (prostokąt całkiem wolny, nad nim łuk do 27 st.), w środku ciemne, wyłożone mokrą skałą wnętrze
12 st. głębokie, zakończone czarną zasłoną (`urwisko_mrok`). Na koronie trzy olbrzymie, poskręcane drzewa; ich
korzenie przelewają się przez krawędź i wiją po ścianie (dwa wielkie korzenie obramowują wylot, boczne odrosty idą
skośnie, żaden nie tworzy poprzeczki). Z łuku i z półek zwisają postrzępione zasłony mchu (płaty, nie liny), z łuku
kapie woda, po wschodniej ścianie spływa cienka kaskada do sadzawki, a z jaskini wypływa strumień przez dziedziniec
(kamienie w bród na ścieżce). Przy wylocie świecące niebiesko-zielone grzyby (dwa olbrzymie po bokach, kępy, huby na
ścianie) i kępy cyjanowych kryształów. Po bokach wylotu resztki starej palisady: kilka stojących pali (zaostrzone
i złamane), przewrócone segmenty, rozrzucone pale i deski, wyrwane drzwi z desek; jedna stara latarnia myśliwych
(jedyne ciepłe światło). Kości małych zwierząt (czaszki lisa/zająca, żebra), bez krwi. Pajęczyny (7–9 nici
promienistych, nigdy 4) w narożach łuku, między głazami i na ścianie; kokony z jajami leżą na kamieniach (nic nie
wisi). Dziedziniec nie jest płaski: na zachodzie skalna półka (5 st.) z rampą żwirową, na wschodzie pagór
z dwoma tarasami (3 i 6 st.), głazy z mchem, trzy zwalone pnie (jeden z talerzem korzeni), pniaki.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **25 164 trójkąty** (limit ~30 000, każdy obiekt < 5 000), 21 obiektów
  `urwisko_<element>` + sześcian 1 stud `world_cave_cliff_01__ref` w początku sceny (znacznik do ustawienia, nie
  renderować). Każdy obiekt ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu =
  środek dołu:
  `skala_l` 856, `skala_p` 890 (masywy po bokach wylotu, ostrogi, przypory na końcach skrzydeł), `skala_g` 266 (łuk
  i skała nad wylotem), `korona` 742 (mchowo-trawiasta korona urwiska), `jaskinia` 506 (ościeża, brwi łuku,
  sklepienie i ściany wnętrza, stalaktyty, podłoga), `mrok` 12 (czarna zasłona na końcu wnętrza), `drzewa` 1440,
  `korzenie` 852 (dwa wielkie korzenie przy wylocie), `korzenie2` 2224 (korzenie na ścianie), `mech` 906 (zasłony
  i poduchy mchu), `woda` 656 (strumień, kaskada, sadzawka, brzegi), `krople` 260, `grzyby` 3700, `krysztaly` 1396,
  `teren` 588 (półka zachodnia, pagór wschodni, rampy, płaskie wychodnie), `piarg` 600, `glazy` 406, `pnie` 1042,
  `barykady` 892, `kosci` 3152, `pajeczyny` 3778.
- Proponowana nazwa: `world_cave_cliff_01` (Data/WorldModels, rola `"landmark"` albo `"camp"`, mapa `duskwood`).
- Układ (Blender (x, y, z) → gra (x, z, −y)): **początek = środek podłogi wylotu na linii ściany**, czyli dokładnie
  punkt wpisu `caves` w `Data/Areas/duskwood.luau`. Wnętrze i skała w +Y Blendera, dziedziniec i podejście w −Y.
  Obrys x −75.4…75.3, y −75.0…33.2 = **151 × 108 studów** (samo urwisko 132 st. szerokości), wys. od −2.3 (stopy
  drzew na koronie) do 88.3 (korony drzew); korona skały ok. 58 st. nad wylotem.
- Obrót: w ModelFrame Blender (0, 1) → mapa (sin rot, cos rot), więc „w głąb skały” = kierunek, w który idzie
  korytarz jaskini. Dla obu jaskiń poniżej **rot modelu = rot wpisu `caves`** (do sprawdzenia w Studio).

### Gdzie postawić (dwie możliwości)
- Zlecenie wskazało `duskwood_cave`. Sprawdziłem: jej wejście to **Brama Krypty** (`Logic/DuskwoodGen/Cliffs.luau`
  `cryptGate()`, build **"cryptGate"**, site `cryptGate` { x = 768, z = 0, rot = 90 }, jaskinia
  { cave = "duskwood_cave", x = 748.5, z = 0, rot = 90 }) — rzeźbiona fasada z czerwonego kamienia z niszami,
  postaciami w kapturach i niebieskimi koszami ognia, na płaskowyżu Krwawych Urwisk (CLIFF_Y 21). Ten model jest
  naturalną jaskinią w ciemnym łupku z korzeniami i grzybami, więc **do Krypty pasuje słabo** (inna skała, inny
  nastrój). Jeżeli właściciel chce tam ten model: `replacesBuilds = { "cryptGate" }`, `at` = (748.5, 0), rot 90,
  podłoga wylotu na wysokości gruntu przy wpisie `caves` (płaskowyż 21, flat { x = 742, z = 0, r = 28 } w
  `Data/Terrain/duskwood.luau` powiększyć do r ≈ 60 i przesunąć ok. 30 st. na zachód), skała modelu jest szara, nie
  czerwona (ew. przemalować `skala*` na `Kit.redRock`).
- **Polecam Wilczą Norę** (`duskwood_den`, poz. 21–31): naturalna jaskinia u stóp skalnej krawędzi mapy, dziś
  generowana jako **build "WolfDen"** (`Logic/DuskwoodGen/Thicket.luau` `wolfDen()`: otwór między korzeniami
  martwego dębu, wały ziemi) w { cave = "duskwood_den", x = −420, z = −745, rot = 180 }. Model robi to samo, tylko
  dużo większe: `at = { x = −420, z = −745 }`, `rot = 180`, `replacesBuilds = { "WolfDen" }`.
  W `Data/Terrain/duskwood.luau`: flat Wilczej Nory { x = −420, z = −745, r = 24 } powiększyć do ok. r 48 ze
  środkiem przesuniętym na dziedziniec (≈ −420, −712); obrys `rim` przy Norze ({ −470, −774 }, { −420, −765 },
  { −370, −774 }) rozszerzyć do ok. ±70 od −420 i wygiąć jak łuk modelu (skrzydła urwiska wychodzą do 24 st. przed
  linię wylotu), żeby skała krawędzi (MapRim, cliff h 24 ± 10) nie wystawała przed ścianę modelu; strefa `calm`
  { −420, −752, 70, 6 } może zostać.

### Wejście do jaskini (wyzwalacz / portal)
- Jaskinie są dziś „wejściowe” (`Data/CaveTunnels.luau` `duskwood_duskwood_den`: len 34, turn 26, down 3, front 8,
  w 18, h 19; `Logic/CaveTunnel` drąży korytarz w terenie, portal stoi w hali na końcu). Prześwit modelu (x ±10,
  z 0…19.5) = szerokość korytarza 18 + `Tunnel.OPENING_PAD` 1 z każdej strony, wysokość 19 + zapas, więc korytarz
  zaczyna się dokładnie w wylocie modelu. **W tym wariancie model nie potrzebuje wyzwalacza**, a `urwisko_mrok`
  (czarna zasłona na y 12…12.4) trzeba usunąć albo zostawić bez kolizji i przezroczystą, bo zasłania korytarz.
  `TunnelCover` (skała nad korytarzem) jest zbędny pod modelem: korytarz przykrywa `skala_g`/`jaskinia`
  (front = 8 może zostać; wnętrze modelu ma 12 st. głębokości, dalej teren).
- **Jeśli wejście ma być wyzwalaczem przy wylocie** (bez korytarza): niewidzialna część `CaveEntrance`
  (CanCollide false, Touched / ProximityPrompt „E”) **18 × 17 × 3 st.**, środek Blender **(0, 10, 8.5)** = gra lokalnie
  **(0, 8.5, −10)** od początku modelu, tuż przed czarną zasłoną; zasłona zostaje (wygląda jak głęboka ciemność).
  Malowany łuk portalu (`Data/Portals.ARCH.model` 21 × 18 × 16.5) **nie mieści się** we wnętrzu 20 × 12 — przy
  wyzwalaczu portal nie stoi w wylocie (najwyżej fioletowa poświata na zasłonie), a punkt powrotu z jaskini
  (`arrive`, dziś `entrance.x − 24`) powinien wypaść na dziedzińcu: Blender (0, −24) = gra lokalnie (0, 24).

### Pole dla potworów, światła, kolory
- **Otwarte pole pod spawn** (celowo puste, płaskie): środek dziedzińca x −24…24, y −20…−70 (Blender), czyli
  plac ok. 48 × 50; tylko strumień (woda na 0.12, bez kolizji) i niskie płaskie wychodnie (0.55). Propozycja `camp`
  (gra lokalnie, x, z): `plaza = { { 0, 42, 20 } }`, `gate = { 0, 70 }`. Mieszkańcy: rodzaje Nory (wilkołaki,
  czarne niedźwiedzie, ghule — `Data/Areas/Caves`), a jeśli mają być pająki, to tu jest ich gniazdo (pajęczyny,
  kokony); w Mrocznym Borze nie ma dziś pająka (`caveSpider` jest tylko na Łąkach).
- Neon: `grzyb_g` #4FE0C4, `grzyb_g2` #5AB8F0 (kapelusze), `krysztal` #7FF0E0, `krysztal2` #4AC8E8, `ogien` #FFB35C
  (latarnia), `woda_j` #6FA4AE (kaskada, bardzo słaby).
- Światła (Blender x, y, z): PointLight #55FFD9 Brightness ~2, zasięg 18 przy wielkich grzybach (−15.5, −6.8, 6.0)
  i (15.5, −6.8, 4.7); słabe (#5AFFD9 / #73D9FF, zasięg ~8) przy kępach grzybów i kryształów (pełna lista drukowana
  przez `build.py`, linia LIGHTS); ciepła latarnia #FFA857 zasięg 12 w (−17, −4, 4.4). Wnętrze bez światła (czerń).
- Nowe kolory (do `KitColors`): skała `skala` #4E545B, `skala2` #5C6168, `skala3` #454A51, mokra `skala_m` #2E3437
  (chrop. 0.45), `ciemny` #1A1D22, `mrok` #050608, `zwir` #5F5A55, `zwir2` #6E6A64, `kamyk` #6B6F72; mech `mech`
  #3F6136, `mech2` #4F6E45, `mech3` #34452F, `mech_z` #2C3D28; drewno drzew `kora` #3B2E26, `kora2` #2E241E,
  `korzen` #4A3A2E; liście `igly` #1F3A29, `igly2` #24442F, `igly3` #2B4C35; woda `woda` #17585F (chrop. 0.08),
  `kropla` #7FC4D0; grzyby `grzyb_n` #BDB8A4 (trzon), `grzyb_s` #2F6F6A (blaszki); kryształy `krysztal_p` #2A4A55
  (podstawa); palisada `drewno` #5E5246, `deski` #6E604E, `belki` #3F352C, `drzazga` #8A7A62, `metal` #1E1E22;
  `kosc` #D6CFBE, `kosc2` #BEB5A0, `oczodol` #1A1512, `siec` #C9CFD4, `kokon` #D9D6CC.

## Kolizje / rozgrywka
- Kolizja z siatki (PreciseConvexDecomposition albo kilka pudełek): `skala_l`, `skala_p`, `skala_g`, `jaskinia`
  (ściany wnętrza, podłoga −0.4…0), `teren` (półka zachodnia 5 st. z rampą żwirową od wschodu, pagór wschodni 3 i 6
  st. z rampą od zachodu — obie da się wejść), `korona` (gdyby gracz miał tam dojść; zwykle nie). Proste kształty:
  `glazy` (kadłub), `pnie` (walce pni, bez kolizji na drzazgach i korzeniach talerza), pnie drzew na koronie (walec
  r ≈ 3.5), stojące pale palisady (walce r 0.45) i oba wielkie grzyby (trzon r ≈ 1).
- Bez kolizji: `korzenie`, `korzenie2` (leżą na ścianie), `mech`, `krople`, `woda`, `grzyby` (poza 2 trzonami),
  `krysztaly`, `kosci`, `pajeczyny`, `barykady` leżące, `piarg` (drobny), `mrok`.
- **Wylot zostaje wolny**: w prostokącie x ±10, z 0…19.5 nie ma żadnej geometrii z kolizją; nad przejściem wiszą
  tylko zasłony mchu (dolny koniec ≥ 14.5) i kapiące krople — bez kolizji.
- **Teren**: cały model stoi na poziomie 0; nie trzeba dziur. Spody płyt półki i pagóra sięgają −0.6, strumień leży
  na +0.12 (teren pod nim wyrównać do ≤ 0, inaczej przebije wodę). Teren nie może wystawać przed ścianę urwiska
  (łuk y = −0.0055·x², skrzydła na x ±66 wychodzą do y ≈ −24) ani do wnętrza wylotu; za urwiskiem (y > 26) teren
  krawędzi mapy może być dowolny (korona modelu ma 22–26 st. głębokości).
- Żadnych symboli religijnych ani szubienic: korzenie bez poprzeczek, pajęczyny z 7–9 nici, palisada bez krzyżaków
  i zastrzałów X, latarnia stoi na głazie, kokony leżą (żadnych wiszących przedmiotów poza mchem); brak krwi.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Urwisko z Jaskinią v01 (Blender, 25 164 trójkąty, 21 obiektów, obrys 151 × 108 st., urwisko
  58 st., wylot 20 × 19.5), montaż `zespol/swiat/urwisko-jaskini/v01_montaz.png`.
