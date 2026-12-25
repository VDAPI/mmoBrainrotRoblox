# Wpisy do plików wspólnych: swiat.mglisty-rozstaj v02 (2026-12-24)

Poprawka po ocenie krytyków. Początek, obrót, skala i poziom gruntu bez zmian; drogi, wejścia, koła placu i Elity,
Jorund i strażnik zostają na swoich miejscach. Opis v01 niżej dalej obowiązuje poza tym, co tu zmienione.

## Co nowego
- **Kamienny Przewodnik** (grupa `przewodnik`) na wysepce skrzyżowania: ogromny zakapturzony wędrowiec z kamienia
  (35 st.), pusty czarny kaptur z dwoma zimnymi światłami, w prawej ręce kostur, a na jego czubku stoi wielka latarnia
  (razem 47 st.), na lewej dłoni zimny płomień. Patrzy na wschodnią drogę; na plecach ma nosidło handlarza z dwiema
  półkami latarni, więc ma co pokazać też drodze zachodniej. Widać go z każdej z czterech dróg.
- Dawny totem z sową (kwestia strażnika Zbyszka mówi o sowie na drogowskazie) stoi mniejszy (19 st.) przy placu,
  Blender (−13, −14). Ramiona jak w v01: każde na innej wysokości, jednostronne, wznoszą się.
- **Drogi** z wytartych płyt, gęstych przy skrzyżowaniu; 10 starych kamieni milowych z jednym okrągłym ćwiekiem, na pięciu latarenki.
- **Latarnie zimne** (`zimne` #A9E4F2, Neon); ciepłe zostały tylko przy schronieniu podróżnych. Wszystkie stoją.
- **Podwórze kultystów** za kręgiem kamieni, na gruncie gry: dwie wpuszczone w ziemię posadzki (r 27 i r 20) z wytartych,
  ciasno ułożonych płyt wzdłuż spirali, wokół potrzaskany krawężnik. Jedna stara linia w rowku, która tylko się zwija:
  przygasła (`linia` #5A7875, Slate, bez Neonu), nierównej szerokości, w ok. 1/3 martwa albo zarośnięta; pełnym światłem
  (`runa`, Neon) świeci dopiero ostatni zwój na kole Elity, przed tronem. W środku obu posadzek zwykły wytarty kamień. Wszystko płaskie (do 0.5 st.),
  plac r 26 i koło Elity r 19 wolne. 12 zakapturzonych strażników wys. 8.5–15.5 w sześciu pozach (kostur, uniesiona
  latarnia, dwóch klęczy, jeden bez głowy, jeden pęknięty w pasie, dwóm zgasły światła); większość patrzy na tron.
  **Stos skradzionych latarni** na wyrwanych kamieniach milowych, trzy jodły i suche drzewo.
- **Tron starszego** (28 st., przedtem 15): na dwóch niskich stopniach, oparcie to kamienna szata z kapturem
  Przewodnika i jego latarnią zamiast korony, po bokach dwa słupy. Stoi teraz w (90.2, 98.8) na równym gruncie; dawne
  miejsce (68.4, 98.6) leżało na brzegu strumienia.
- **Wrak karawany** przy wschodniej drodze: wóz na złamanym kole, kufry, beczka, kapelusz, latarnia na skrzyni.
- **Plecy Przewodnika** (widok z zachodniej drogi): ciężkie fałdy, mech, plisowana peleryna, szew kaptura; nosidło trzyma się
  na linach przez ramiona i wokół pasa, półki mają podpory.
- **Wyloty czterech dróg** schodzą do poziomu gruntu gry i biegną do r ~80 po jej drogach: ta sama szerokość, kolor
  terenu `Ground` #7A6A4E, płyty na złączu. Wylot północny skręca na oś drogi z `Areas` (było 3.6 st. obok).
- **Żadnych kresek ani liter** (uwaga krytyka: grupy kresek wyglądały jak ogham): z podwórza, kamieni milowych, stosu,
  tronu, cokołów, szaty Przewodnika, ramion drogowskazu, menhirów i kamieni drogowych zniknęły wszystkie kreski i glify z
  v01; zostały pojedyncze okrągłe ćwieki.
- **Poprawki po ocenie 87** (2026-12-25): luźne latarnie przed stosem stoją na płytach, nie w nich; `build.py --props` mierzy szczelinę
  pod każdą luźną rzeczą (przy okazji: tobołki i latarenki Przewodnika tkwiły w cokole, stoją teraz na placu przy krawężniku;
  środkowe latarnie nosidła wisiały 0.27 nad półką; zgasła latarnia pękniętego strażnika leżała w jego tułowiu). Znak na oparciu
  tronu to sama spirala wijąca się na zewnątrz wokół ćwieka, bez trzonka (wyglądał jak pastorał). Mech na placu to niskie
  kępy o postrzępionym brzegu, który zachodzi na sąsiednie płyty, z kilkoma źdźbłami trawy.
- Drobne błędy v01: przewrócony menhir nie wisi już poza tarasem, stos drewna ma podmurówkę.

## Technicznie
- 31 924 trójkąty, 18 obiektów (największa siatka 4 012 po złączeniu w grze), obrys x −78…161, y −75…105, wys. 48.2.
- `cull_unseen` w `build.py` usuwa ściany, których nikt nie zobaczy (zakopane albo zamknięte w innych bryłach, spody tuż nad podłożem; ~2 900).
- `teren_podworza.json`: grunt gry wokół modelu (zrzut `world_audit`, co 2 st.), z niego `T(x, y)` stawia podwórze.
  Po zmianie `flats` podwórza w `Data/Terrain/duskwood` trzeba go zrobić od nowa, inaczej strażnicy zawisną.
- W grze (commit „wiring”): kolizje `crossroads_collision` (wał gęściej, stopy mniej grzęzną), `clears` dla wraku,
  stosu, tronu i strażników, z `DuskwoodGen/Crossroads` wychodzą kamienie runiczne, dwa sztandary i ołtarz podwórza
  (zastępuje je model); namioty, krąg rytualny, gniazdo węży i ognik zostają.
- `pads` wylotów: E i W dłuższy zjazd (rOut 24–25), nowe N (17, 67) i S (−21, −65); `keep`/`avoid` podwórza r 46 i 36 oraz
  wrak r 18: żadna grupa nie rodzi się w strażnikach, stosie, tronie ani wraku.
- Światła: latarnia Przewodnika (3.7, −4.1, 42.5) zasięg 45, reszta w specyfikacji modelu w `tools/kit/world_models.py`.

---

# Wpisy do plików wspólnych: swiat.mglisty-rozstaj v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu
duża (lekcja z obozów: małe modele 22–32, duże 100).

## Co to jest
Mglisty Rozstaj: rozstaje czterech dróg w Mrocznym Borze (obszar `duskwood_crossroads`, 30–36, szybki EXP). Polana
jest płytką niecką, w której stoi mgła, otoczoną zalesionym wałem wysokim na 5–10 studów (teren nigdy płaski). Drogi
wychodzą z niej przez cztery wcięcia w wale ze skalnymi bokami: główna droga na zachód (do Bramy Zmierzchu i Łąk)
i na wschód (pod Krwawe Urwiska), droga do wioski kultystów na północ (do kamiennego mostu nad Czarnym Strumieniem)
i wąski stary trakt na południowy zachód. Przy każdym wylocie kamień drogowy z rytymi runami i latarnia na słupie.

Środek: udeptany plac (r ≈ 16) ze starymi płytami bruku, na nim wysepka z kamiennym krawężnikiem i schodkowy
ośmiokątny cokół, a na nim **drogowskaz-totem** (29 st.): ośmiokątny słup z malowanymi pasami, rzeźbiony pysk
niedźwiedzia nisko (patrzy na zachodnią drogę), wąż owinięty wokół słupa i sowa ze złożonymi skrzydłami na szczycie
(świecące bursztynowe oczy). Siedem zaostrzonych ramion-desek wkręca się spiralą w górę słupa: każde na swojej
wysokości (co 2.25 st.), każde wychodzi tylko w jedną stronę i każde wznosi się na zewnątrz o 12–20°, więc dwa
przeciwne ramiona tworzą z słupem „V”, nigdy poprzeczkę (brak krzyża); słup ciągnie się 4+ st. ponad najwyższe ramię
(brak kształtu szubienicy). Na cokole trzy latarenki, ogarki świec i kupka kamyków.

- NW: **stare, sękate, olbrzymie drzewo** (48 st.) na korzennym kopcu: gruby skręcony pień z żebrami kory, 9 korzeni
  przyporowych, 2 długie korzenie pełznące w stronę placu, dziupla ze świecącymi grzybami, huby na pniu, szeroka
  ciemna korona i dwa martwe, nagie konary.
- NE: **taras wcięty w wał** (+3.2) z murkiem oporowym z suchych kamieni i kamiennymi schodami z placu, na nim
  **krąg 11 omszałych menhirów** (8–11 st.; 2 ułamane z odłamanymi czubkami obok, 1 przewrócony) wokół okrągłego
  kamienia-paleniska z pierścieniem i spiralą zimno świecących run.
- SW przy zachodniej drodze: **schronienie podróżnych** (11 × 7, jednospadowy dach z gontu, ściany z pionowych desek,
  ława, stolik ze świecą, latarnia na półce, stos drewna, beczka, worek) i latarnia na słupie przy drodze; obok
  **kamienna studnia** z pokrywą z desek, wiadrem i zwojem liny na cembrowinie (bez kołowrotu, nic nie wisi) i
  kamienne koryto.
- Wszędzie: 8 latarni na słupach przy drogach (latarnia stoi na słupie, nic nie wisi), 6 kamieni runicznych
  (wymyślone glify: zygzak, trzy łuki, łodyga z kreskami po jednej stronie, kropki; zimne turkusowe światło), skałki
  na wale, 11 jodeł, 4 stare drzewa liściaste, 3 martwe kikuty, zwalony pień, kępy grzybów (część świeci), krąg
  bladych grzybów na otwartej polanie SE, paprocie, korzenie.
- **Otwarte pola pod stada** (celowo puste, bez kolizji poza grzybami): plac r ≈ 16 wokół wysepki, polana SE
  x 8…46, y −14…−46 (Blender) oraz pasy między drogami a wałem (W–S i N–E).

Potwory obszaru to `bogSerpent`, `darkCultist`, `forestWraith` (nie wilki ani pająki): polana SE i plac są dla ich
grup (`HuntPacks.duskwood_crossroads`: 2 stada po 4–7, promień 70 — mieści się w niecce).

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **24 276 trójkątów** (limit ~30 000, każdy obiekt < 5 000), 13 obiektów
  `rozstaj_<element>` + sześcian 1 stud `world_misty_crossroads_01__ref` w początku sceny (znacznik do ustawienia, nie
  renderować). Każdy obiekt ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu =
  środek dołu:
  `polana` 3960 (niecka z wałem, taras, kopiec drzewa, fartuch krawędzi do −4), `drogi` 1252 (4 drogi z koleinami,
  plac, płyty bruku), `drogowskaz` 2390 (wysepka, cokół, totem, latarenki), `drzewo` 2560, `krag` 2294 (menhiry,
  palenisko, murek tarasu, schody), `schronienie` 1812, `studnia` 744, `latarnie` 1132 (8 słupów), `runy` 1428
  (6 kamieni), `skaly` 812, `drzewa` 2892 (jodły, drzewa, kikuty, zwalony pień), `grzyby` 2616 (grzyby, paprocie),
  `korzenie` 384.
- Proponowana nazwa: `world_misty_crossroads_01` (Data/WorldModels, rola `"landmark"`), mapa `duskwood`.
- **Zastępuje** proceduralne elementy z `Logic/DuskwoodGen/Crossroads.luau`: `shrine()` (build **"wayShrine"**, site
  `wayShrine` (392, −78)), `gallows()` (build **"gallows"**, site `gallows` (300, −82)) i `signpost()` (build
  **"CrookedSign"** w (372, −24)) → `replacesBuilds = { "wayShrine", "gallows", "CrookedSign" }`. Szubienica znika
  bez zastępstwa (zasada: nic w kształcie szubienicy). Zostają: wylinki węży (`sheds()`), mgła i błędne ogniki
  (`Kit.life "mist"/"wisp"`) oraz wystrój obszaru z `Homes.luau` (`duskwood_crossroads`).
- Układ (Blender (x, y, z) → gra (x, z, −y)): początek = stopa totemu na poziomie drogi. Obrys niecki r 68 =
  **136 × 136 studów** (bbox z fartuchem x −68.4…69.6, y −69.2…68.4), wys. od −4.1 (fartuch) do 48.3 (korona drzewa);
  totem 29 st., menhiry do 14 nad placem (taras +3.2).
- **Ustawienie: `at = { x = 364, z = −30 }`, `rot = 0`** (Blender +Y = północ gry, −Z). Węzeł dróg z
  `Data/Areas/duskwood.luau` (360, −40) przesunąć o 10 st. na południe, bo przy obecnym punkcie Czarny Strumień
  (odcinek (392, −128)–(330, −104), szer. 9 + brzeg 5) wchodziłby w północny wał modelu (odległość 70.5; w (364, −30)
  jest 81.3, koryto + brzeg kończą się ok. r 67–72):
  - droga główna: punkt `360, -40` → `364, -30` (wylot W modelu wypada w (296, −20) → dalej (230, −24); wylot E w
    (430, −14) → (470, −12)),
  - droga do wioski: pierwszy punkt `360, -40` → `364, -30` (wylot N w (383, −95) → most (389, −128) → (392, −150)),
  - nowy (opcjonalny) stary trakt SW: `{ points = { 364, -30, 343, 35, 336, 140 }, width = 6, material = "Ground" }`
    (wylot S modelu w (343, 35), kończy się przy punkcie odrodzenia (336, 140)); bez niego trakt w modelu po prostu
    znika w lesie.
- Punkty w grze (po ustawieniu): totem (364, −30), środek kręgu (398, −60), olbrzymie drzewo (328, −57), schronienie
  (332, −9.5), studnia (345.5, 3), polana SE x 372…410, z −16…16.
- Site `wayShrine` (cel zadania `reachAt("duskwood.wayShrine", 18)`, `landmark` obszaru, wedge w `Dress.luau`)
  przenieść na środek kręgu: **{ x = 398, z = −60, rot = 230 }**; wtedy NPC `jorund` (`spot("wayShrine", -5, -6)`)
  stanie na tarasie między paleniskiem a menhirami (Blender (41.8, 30)). Obecny `jorund` wypadałby na murku tarasu.
  NPC `warden` (304, −66) stoi tuż za północno-zachodnim wałem przy jodle: lepiej pod schronieniem
  **{ x = 332, z = −12 }**, twarzą do placu. Site `gallows` i jego `avoid`/`flats` usunąć.
- `avoid`: zamiast kół wayShrine (r 22) i gallows (r 20) jedno **{ x = 364, z = −30, r = 70 }** (grupy potworów
  `duskwood_crossroads` i tak spawnują w środku: patrz niżej, `HuntPacks` chodzą przez plac). `Data/Terrain/duskwood
  .luau` `flats`: usunąć `site("wayShrine")` i `site("gallows")`.
- Nowe kolory (do `KitColors`): ziemia `mech` #3F5A3A, `mech2` #4A6640, `trawa` #557A45, `trawa2` #3F6136, `ziemia`
  #5F5242, `droga` #6A5A48, `droga2` #54473A, `plac` #655646, `bruk` #7E7B76, `bruk2` #6E6B66; kamień `kamien` #6E7270,
  `kamien2` #5C6168, `kamien3` #7E807A, `mech_k` #4E6A3E, `ryt` #25292B; drewno `drewno` #5B3B26, `drewno2` #4A3020,
  `belki` #3B2A1F, `deski` #6E5038, `stare` #7E6A55, `stare2` #6A5B4B, farby totemu `malowane` #2F4652, `czerwien`
  #7A3A2E, `ochra` #B08A4A (chrop. 0.7), gont `gont` #343B47, `gont2` #2A3039, `polana` #8A6A4A, `sloj` #C9A574;
  drzewa `kora` #3E3328, `kora2` #4A3D30, `lisc` #24442F, `lisc2` #2B4C35, `lisc3` #203C2A, `lisc4` #34503A, `igly`
  #24442F, `igly2` #203C2A, `martwe` #4E463E, `dziupla` #141210; `grzyb` #A8583A, `grzyb2` #D9C9A8, `paproc` #3E6A3A,
  `paproc2` #4F7A44; `metal` #1E1E22 (metal 0.5), `woda` #17585F (chrop. 0.08), `lina` #A8926A, `beczka` #5E4632,
  `obrecz` #2A2826, `worek` #8E7E5E.
- Neon: `ogien` #FFB35C (latarnie), `plomien` #FF9A3C / `plomien2` #FFE2A0 (świece), `oczy` #FFB35C (oczy sowy i
  niedźwiedzia), `runa` #8FE0D0 (runy, słabo), `grzyb_sw` #7FE0C8 (świecące grzyby, słabo).
- Światła (PointLight #FFA857, Blender (x, y, z) → gra (x, z, −y) od początku modelu): latarnie na słupach zasięg ~16:
  (−17, 6, 7.2), (−44, −14.5, 7.3), (17, 4.5, 7.3), (43, −1, 7.2), (−5.5, 17, 7.3), (19, 40, 7.4), (0.5, −24, 7.2),
  (−10.5, −52, 7.6), przy schronieniu (−38.5, −15.4, 7.2) i na półce w środku (−33, −23.4, 5.5) zasięg ~10; dwie
  latarenki na cokole totemu (2.9, 2.5, 2.4) i (0.7, −3.8, 2.4) zasięg ~8. Runy na palenisku kręgu: słaby
  PointLight #8FE0D0 zasięg ~8 w (34, 30, 4.2). Dokładne pozycje drukuje `build.py` (LIGHT …).
- Mgła na renderach to objętość tylko do zdjęć (`--nomist` ją wyłącza); w grze zostaje mgła obszaru (`decor = "mist"`,
  `Kit.life "mist"` z `Crossroads.luau`, najlepiej jedno źródło w (364, −30) r ≈ 60 zamiast (330, −110)).

## Teren / kolizje / rozgrywka
- **Model ma własną ziemię** (niecka r 68: plac i drogi na 0, wał do +9.9 na r ≈ 57, taras +3.2, kopiec drzewa +2.3,
  krawędź r 68 na 0…+1.2, fartuch w dół do −4). Teren pod nim musi być niżej: `pads = { { x = 0, y = 0, rIn = 64,
  rOut = 84, h = -1.5, material = "Ground" } }`, `ground = { samples = { { 0, 0 }, { 0, -40 }, { -40, 0 }, { 40, 0 },
  { 0, 40 } }, sink = 0.2 }`, `clear = 72` (las proceduralny nie wchodzi w nieckę; drzewa wału są w modelu).
  Drogi z `Areas` pod modelem zostaną zakryte jego drogami; ich wyloty na r 68 schodzą się z drogami terenu na 0.
- Kolizja ziemi: `rozstaj_polana` z siatki (`CollisionFidelity = PreciseConvexDecomposition`; niecka jest wklęsła,
  więc nie `Box`/`Hull`); `rozstaj_drogi` bez kolizji (leżą 0.1–0.3 nad polaną). Gdyby siatka była za ciężka:
  polana bez kolizji, a teren pod nią w tym samym kształcie (wał jako `hills`, taras jako `flats` y 3.2).
- Proste pudełka / walce: totem (walec r 1.2, wys. 29) i cokół (walec r 4.5, wys. 2.7), krawężnik wysepki (niski,
  można przejść), menhiry (pudła 3.4 × 1.8), palenisko (walec r 3.2, wys. 0.9), murek tarasu (niski, 1.5) i schody
  (rampa pod 6 stopniami z placu na +3.2, szer. 6.4), pień olbrzymiego drzewa (walec r ≈ 6, korzenie przyporowe bez
  kolizji albo niskie), schronienie (podłoga, słupy, tylna i boczne ściany, ława, dach), studnia (walec r 3, wys. 2.6),
  koryto, beczka, stos drewna, latarnie (walec r 0.3), kamienie runiczne, większe skały wału, pnie jodeł i drzew
  (walec r ≈ 0.8), zwalony pień.
- Bez kolizji: grzyby (także krąg grzybów SE), paprocie, korzenie, płyty bruku, liście koron, świece, latarenki
  na cokole, liny, gałęzie.
- Rozgrywka: totem i palenisko kręgu to dobre punkty zadań (np. „odczytaj drogowskaz”, „zapal runy”); dziupla drzewa
  (Blender (−31.3, 23.5) po skali, ok. 3 st. nad ziemią) może być skrytką z łupem; schronienie = miejsce NPC/odpoczynku.
- Bez symboli religijnych i bez krwi: ramiona drogowskazu wznoszą się i są na różnych wysokościach (brak krzyża),
  słup ma sowę ponad ramionami (brak szubienicy), runy to wymyślone glify (bez krzyży, pentagramów, oka w trójkącie),
  ściany schronienia z samych pionowych desek, studnia bez kołowrotu i nic nie wisi (latarnie stoją na słupach i
  półkach).

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Mglisty Rozstaj v01 (Blender, 24 276 trójkątów, 13 obiektów, niecka 136 × 136 st.), montaż
  `art/zespol/swiat/mglisty-rozstaj/v01_montaz.png`.
