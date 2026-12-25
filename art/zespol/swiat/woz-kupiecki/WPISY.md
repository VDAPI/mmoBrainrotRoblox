# Wpisy do plików wspólnych: swiat.woz-kupiecki v03

v03 (2026-12-24, po ocenie krytyka 87). Zastępuje v02 pod tą samą nazwą `world_merchant_waystation_01`; układ bez zmian.

- Sznur lampek od słupa przy ognisku kończy się na haku na narożnym słupie wykusza (`BAY_HOOK`), nie w oknie.
- Proporce bramy: ostry koniec, złota listwa i złoty pierścień kupców, na obu stronach słupów.
- Skrzydło stajenne: tablica ze złotą podkową zamiast pustej żółtej deski.
- **Zmiana w danych ustawienia**: `sink` 0.1 → 0 (ubita ziemia leżała na równi z trawą i migotała: 1117 → 48 st. kw.).
- 30 275 trójkątów, 22 obiekty.

---

# v02 (poprzednia wersja; punkty niewymienione wyżej nadal obowiązują)

v02 (2026-12-24, po ocenie krytyków 67: „goły trawnik, brak bruku, brak bramy, pusty środek, zwykła karczma, gołe tyły
kramów”). Zastępuje v01 pod tą samą nazwą `world_merchant_waystation_01`; **ten sam początek układu, skala 1, obrót,
droga na y −57; punkt odrodzenia (0, −14), wędrowny kupiec (1, −34) i jego wóz (−3, −28) wolne jak dotąd.**

## Co się zmieniło
- **Plac**: ubita ziemia z wytartym brukiem w kręgach wokół ogniska, pas bruku do traktu i drugi do ganku karczmy
  (`paving`, bez kolizji, wierzch 0.3 nad trawą).
- **Brama** nad zjazdem (x −12 / 14, y −44.2; za kręgiem Lucjana): dwa słupy na kamiennych stopach, łukowata belka pod daszkiem z gontu,
  szeroka tablica z krytym wozem na dwóch krótkich łańcuchach, latarnie i proporce; przejazd 26 szeroki, 9 st. pod tablicą.
- **Karczma** od nowa (`inn`): kamienny parter, krzywe piętro, ochrowy wykusz z własnym szczytem i kuflem, lukarny,
  okrągła wieżyczka schodowa pod łupkiem (do 39), głęboki ganek; skrzydło stajenne z siennikiem i końmi (`stable_wing`).
- Nowe: skład kupców przy wozach (53, −35.5), studnia (10.5, 12) z korytem, tablica ogłoszeń, niskie murki, sznury
  lampek nad placem, donice, deskowe tyły kramów z dywanami, skrzyniami i dzbanami (`stall_back`).
- Zostały na miejscach: oba kryte wozy z towarem, kramy, ognisko, koniowiąz, zagroda, kamień milowy, drogowskaz.
- Przesunięte: stoły (−43.5, 20) i (−17, 25), wózek (4, 33), latarnie (lista `LAMPS`, wyższe: 7), trzy drzewa.

## Dane
- 30 007 trójkątów, 22 obiekty `postoj_<element>` (każdy < 5 000), obrys x −65.4…63.4, y −51.5…59.7, wys. do 39.
- Nowe materiały: `rdza*`, `lupek*`, `gont*` → RoofShingles; `bruk*` → Cobblestone; `ziemia` → Ground; `tynk_o`, `tynk_z`,
  `dynia`, `kwiat3` → SmoothPlastic; reszta jak w v01.
- **Zmiana w danych ustawienia**: `sink` 0.3 → 0.1 (inaczej bruk ginie pod trawą). Kolizje i światła: `waystation_collision`
  i wpis w `tools/kit/world_models.py`. Wszystko w osobnym commicie „wiring”, razem z importem nowego GLB.
- Dym: komin karczmy (−41.8, 40.9, 33.2). Miejsce (world_room): plac 20.5 st. (było 19.3), wjazd 22 (było 28).

---

# v01 (poprzednia wersja; punkty niewymienione wyżej nadal obowiązują)

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu
w skali przydrożnego postoju (cel 90–120 studów; wyszło 128 × 107 z drzewami i krawężnikiem).

## Co to jest
Postój Kupców: bezpieczny, ciepły i gwarny przystanek karawan przy Kupieckim Trakcie, przeciwwaga dla Obozu Bandytów
dalej przy drodze. Stoi **obok traktu, nie na nim**: żwirowy zjazd prowadzi z drogi na szeroki, otwarty plac z ubitej
ziemi. Na wschodzie dwa duże kryte wozy kupieckie z płóciennymi budami na pałąkach (niebieski w barwach kupca ze złotym
znakiem-pierścieniem i kremowy w czerwone pasy), dyszle opuszczone na ziemię, towar rozładowany obok: skrzynie,
beczki, zwinięte dywany, worki, wiklinowe klatki z kurami (same pionowe pręty). Za nimi koniowiąz (niska żerdź na
4 słupkach) z długim korytem i trzema uwiązanymi końmi oraz ogrodzona zagroda z dwoma końmi, mułem, stogiem siana
i belami. Na zachodnim zapleczu dwukondygnacyjna karczma „Pod Złotym Kuflem”: kamienny parter z ciepłymi oknami
i otwartymi drzwiami, wysunięte piętro z tynku i ciemnych belek (pojedyncze zastrzały, okna z jednym pionowym
szczeblem, okiennice, skrzynki z kwiatami), stromy dach z gontem, lukarna, komin, ławy pod piętrem, latarnie przy
drzwiach, szyld z kuflem przybity płasko do ściany, drewutnia z polanami i pieńkiem. Przed karczmą dwa stoły na
kozłach z ławami, kufle, beczki i ręczny wózek. Od zachodu trzy kramy w pasiaste markizy (sukno i dywany, warzywa
i chleb, garnki i lampa) twarzą do placu. Pośrodku ognisko w kręgu kamieni z kociołkiem na kamieniach i pięcioma
ławami z kłód. Latarnie stoją **na** słupach (nic nie wisi), przy zjeździe i wokół placu. Na poboczu kamień milowy
i drogowskaz (ramiona na trzech różnych wysokościach, w trzy strony, daszek na słupie), niskie kamienne krawężniki
pilnują krawędzi drogi. Dęby i krzewy domykają tył. Środek placu jest celowo pusty.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **26 464 trójkąty** (limit ~30 000, każdy obiekt < 5 000), 14 obiektów
  `postoj_<element>` + sześcian 1 stud `world_merchant_waystation_01__ref` w początku sceny (znacznik do ustawienia,
  nie renderować). Każdy obiekt ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek
  obiektu = środek dołu:
  `karczma` 3772 (kamienny parter, drzwi, schody, ławy, drewutnia), `karczma_pietro` 2240 (piętro z ryglem, okna,
  szczyty, szyld), `karczma_dach` 381 (dach, lukarna, komin), `lawy` 1980 (stoły, ławy, beczki, wózek ręczny),
  `ognisko` 882, `woz` 2508 (niebieski wóz kupca ze znakiem), `woz2` 2292 (kremowy wóz w pasy), `towary` 3304
  (skrzynie, beczki, dywany, worki, klatki z kurami), `kramy` 2671 (3 kramy z towarem), `konie` 1484 (koniowiąz,
  koryto, 3 konie, siodło), `zagroda` 2010 (płot, otwarta brama, stóg, bele, 2 konie i muł), `trakt` 644 (kamień
  milowy, drogowskaz, krawężniki), `latarnie` 1152 (9 latarni na słupach), `drzewa` 1144 (7 dębów, krzewy).
- Proponowana nazwa: `world_merchant_waystation_01` (Data/WorldModels, rola "landmark"), mapa `meadows`,
  id `merchant_waystation`, site `waystation` (nowy).
- Układ (Blender (x, y, z) → gra (x, z, −y)): początek = środek placu na poziomie terenu. Obrys x −65.4…62.1,
  y −49.5…57.4 = **128 × 107 studów**, wys. 31.4 (komin karczmy; kalenica 28). **Trakt biegnie wzdłuż osi X po
  stronie −Y**: oś drogi y = −57, krawędź y = −50 (droga nie jest w modelu). Zjazd żwirowy x −24…16 przy y −50…−36.
- Punkty (Blender x, y): ognisko (−4, 2), karczma środek (−30, 38), drzwi (−30, 29.5), stoły (−40, 21) i (−23, 20),
  kramy (front na x ≈ −40) y −32 / −17.5 / −3, wóz niebieski (30, −27), wóz kremowy (38, −6), koniowiąz y 13
  x 22…42, zagroda x 21…52, y 20…48 (brama x 24…30 od placu), kamień milowy (−34, −47), drogowskaz (20, −46.5).
- **Otwarty plac** (pusty, pod graczy i ewentualny spawn): x −35…20, y −40…14 poza ogniskiem.
- Nowe kolory (do `KitColors`): tynk `tynk` #D8CDB6, dach `dach` #5A3F36 / listwy `dach2` #41302A, okiennice
  #2F4652, kwiaty #C9603A / #E0C050, kupiec #3E5A7A (ten sam niebieski co `MERCHANT` w Logic/MeadowsGen), `zloto`
  #D4A548, płótno wozu `plotno` #E2D6B8, `wiklina` #A88A5A, kury `kura` #EDE6D6 / `kura2` #9A6A3E, ser #E0B850,
  kapusta #7FA05A, chleb #C08A4A, konie `kon3` #3A2A22 (reszta jak w obozie bandytów v02: `kon`, `kon2`, `mul`,
  `grzywa`, siano, płótna `p_*`, dywany, sukno), drzewa `pien` #4A3828, `korona` #3F6136, `korona2` #557A45,
  `korona3` #4A6E3D.
- Neon: `okno` #FFB35C (okna karczmy, lukarna, okienka szczytów), `wnetrze` #E0904A (otwarte drzwi), `ogien`
  (latarnie), `plomien`, `plomien2` (ognisko).
- Światła (PointLight ciepłe #FFA857; Blender (x, y, z)): ognisko (−4, 2, 3.2) zasięg ~30; wnętrze karczmy za
  drzwiami (−30, 31.8, 4.5) ~18; latarnie przy drzwiach (−33.6, 29.4, 7.9) i (−26.4, 29.4, 7.9); latarnie na kozłach
  wozów (36.7, −29.5, 6.9) i (45, −4.5, 6.9); lampa na kramie z garnkami (−42.4, 0.6, 4.2); 9 latarni na słupach
  na wys. 5.9: (−25, −45), (17, −45), (−20, −22), (10, −15), (−15, 14), (14, 22), (−36, 6.5), (50, −27), (−36, −40);
  zasięg 14–18. Pełna lista: `LIGHTS` w `build.py`.

## Proponowane miejsce (Szepczące Łąki, Kupiecki Trakt)
- Trakt (`Data/Areas/meadows.luau`, pierwsza droga, szer. 14) idzie od portalu miasta przez Wilcze Wzgórza
  i kamienny most, potem odcinkami (60, 205) → (130, 250) → (220, 320) do rozstaju bandytów (300, 370); Obóz
  Bandytów stoi dalej na (350, 470) (`Data/WorldModels` `bandit_camp`, rot 26.6). Na tym odcinku jest **punkt
  odrodzenia (120, 300)** (flat r 10 w `Data/Terrain/meadows.luau`, avoid r 35) ok. 46 studów na południe od drogi,
  oraz wrak wozu Lucjana `sites.wagon` (172, 262) tuż przy drodze (Logic/MeadowsGen/Landmarks `wagon()`,
  build "WreckedWagon", NPC `merchant`, kotwica `wagon_goods`). Żadnego istniejącego zajazdu ani postoju karawan
  na trakcie nie ma (jedyny postój wozów to `meadows_post` Jarka przy bramie (−758, 35) w Data/Outposts i zatoczka
  przy Przystani Rybaka).
- **Proponuję**: `at = { x = 111, z = 311 }`, `rot = 322` (−38°). Wtedy oś X modelu biegnie wzdłuż odcinka
  (130, 250) → (220, 320), a strona −Y patrzy na drogę: oś drogi wypada 57 studów od początku, krawędź na y −50.
  **Punkt odrodzenia (120, 300) ląduje na placu w (0, −14)**, tuż na południe od ogniska, czyli gracz odradza się
  w bezpiecznym, oświetlonym postoju (pasuje do „bezpieczny przystanek”). Wrak Lucjana zostaje po drugiej stronie
  drogi (Blender (18, −76)), jego avoid r 26 tylko muska pobocze. Na zachodnim końcu (x −50…−65) droga skręca
  o ~5° na odcinek (60, 205) → (130, 250) i podchodzi ~3 studia bliżej: krawężniki są na y −49, więc ewentualnie
  przesunąć `at` o 2–3 studia od drogi albo dać `rot = 324`. Do sprawdzenia w Studio.
- Proponowany wpis (wzorem `bandit_camp`):
  `{ id = "merchant_waystation", model = "world_merchant_waystation_01", map = "meadows", role = "landmark",
  at = { x = 111, z = 311 }, rot = 322, ground = { samples = { { 0, 0 }, { -30, 38 }, { 30, -27 }, { 36, 34 },
  { -45, -17 } }, sink = 0.3 }, pads = { { x = 0, y = 0, rIn = 54, rOut = 70, h = 0.3, material = "Ground" } },
  clear = 66, persistent = false, replacesBuilds = {}, sites = { "waystation" } }`.
- Nie zastępuje żadnego proceduralnego budynku (na tym miejscu MeadowsGen nic nie stawia). Trzeba za to:
  1. `Data/Areas/meadows.luau`: nowy site `waystation = { x = 111, z = 311, rot = 322 }` i avoid
     `{ x = 111, z = 311, r = 66 }`, żeby sceny `meadows_banditroad` z `Logic/MeadowsGen/Grounds.luau`
     („lootedWagon”, „spikedBarrier”, „cover”, „lookout”) i grupy bandytów nie trafiały na plac.
  2. `Data/Terrain/meadows.luau`: `site("waystation", 56, 24)` w `flats` (teren płaski pod placem; obecny flat
     punktu odrodzenia r 10 zostaje w środku).
  3. Opcjonalnie: NPC kupca/karczmarza w drzwiach karczmy (Blender (−30, 27), twarzą na −Y) i kotwica zadania przy
     wozach; kupiec Lucjan i jego wrak zostają bez zmian (ten sam niebieski i złoto na wozie łączy historię).

## Teren, kolizje, rozgrywka
- Model stoi na płaskim poziomie 0, nic nie jest wkopane: **bez otworów w terenie**. Pad Ground (ubita ziemia)
  pod placem i zjazdem, trawa dalej; zjazd x −24…16 może być Ground albo jaśniejszy żwir.
- Proste pudełka kolizji: karczma (bryła 28 × 16 × 17.6 + dach jako klin), drewutnia, wozy (pudło skrzyni + koła,
  14.6 × 8.9 × 9.6 po skali 1.3), stosy skrzyń i beczek, kramy (słupy + lada), koryto, żerdź koniowiązu, płot
  zagrody (pas 0.6 wzdłuż żerdzi, brama otwarta), stóg, stoły, ławy z kłód, kamień milowy, słup drogowskazu,
  słupy latarni. Bez kolizji: kury, kufle, towar na ladach, dywan na ladzie, liście, krzewy, krawężniki (niskie).
- Konie, muł i kury są częścią siatek `postoj_konie` / `postoj_zagroda` / `postoj_towary` (statyczne).
- Symbole: brak krzyży (okna z jednym lub dwoma pionowymi szczeblami, skrzynie z ramką po krawędziach bez skośnych
  listew, rygiel z pojedynczymi zastrzałami, drogowskaz z ramionami na różnych wysokościach), nic nie wisi (latarnie
  stoją na słupach, szyld przybity płasko do ściany, kociołek na kamieniach, bez trójnogu), znak kupca to złoty
  pierścień. Bez krwi.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Postój Kupców v01 (Blender, 26 464 trójkąty, 14 obiektów, obrys 128 × 107 st.), montaż
  `zespol/swiat/woz-kupiecki/v01_montaz.png`.
