# Wpisy do plików wspólnych: swiat.spalone-ruiny v02 (2026-12-24)

Plan miasta, początek układu, skala (1,7), brama, most, rynek, koła obozu i działki domów są te same co w v01, więc
**dane ustawienia (`Data/WorldModels` `burnt_ruins`) zostają bez zmian poza jednym polem `deck = 0.5`** (bruk i opaska fosy to podłoga, nie ściana; dopisane w commicie „wiring”). Budowa: `build.py --ver v02` (podstawy z v01
+ `mur.py` + `v02.py`); `build.py --ver v01` nadal odtwarza v01.

## Co nowego
- **Dzwonnica dominuje:** 45,8 st. sztuki (78 w grze), wcześniej 21,5. Pasy gzymsów, stojący zegar, otwarta izba
  dzwonu z wyrwanym narożnikiem, spalony hełm z resztką gontu. Łuk bramy jest znów cały i kadruje ratusz z drogi.
- **Dziesięć różnych domów:** karczma ze spalonym szachulcowym piętrem i zapadniętą podłogą, samotna schodkowa fasada
  kupca, piekarnia pod połową dachu, narożnik trzech pięter, drewniany szkielet przy kominie, spichlerz z krokwiami,
  tynkowany dom narożny, wąska wieża mieszkalna, ceglany warsztat, dom, z którego został komin (palenisko do rynku).
- **Sadza przechodzi stopniowo:** mur jest z bloków, każdy ma jeden z pięciu odcieni zależnie od odległości od okna
  i spalonej korony. Płótna kramów są okopcone; jeden duży pęknięty dzwon zamiast odłamków.
- **Osadzenie w terenie gry** (`sink` 0,2): bruk na 0,44 (nad terenem), opaska z płyt nad postrzępionym brzegiem fosy,
  każda krokiew leży na murłacie, każda opadła podłoga na słupach albo gruzie.
- **Miejsce Elity:** wypalony, popękany żarem krąg na wschód od rynku (płaski, bez kolizji).

## Kit / import
- `v02.glb`: **31 974 trójkąty**, 14 obiektów `ruiny_<element>`, każdy poniżej 5 000, znacznik
  `world_burnt_ruins_01__ref`. Obrys x ±69,4, y −67,6…60, z −4…45,8.
- Nowe kolory w `PAL` (`v02.py`); nowe klucze: `osmal`, `zimny`, `zimny2`, `tynk_o`, `cegla_o`, `gont`, `gont2`.
- Światła i dym: spis `world_burnt_ruins_01` w `tools/kit/world_models.py` (commit „wiring”).
- Kolizja: `SOLID` zapisywane przy budowie murów (drzwi i wyłomy otwarte, okna zamknięte), do tego most, łuk, fontanna,
  dzwon, kramy, bruk i opaska fosy. Wolne koła zmierzone: plac 25,5, Elita 19,8, wejście 16 (v01: 25,5 / 19,4 / 14).

---

# Wpisy do plików wspólnych: swiat.spalone-ruiny v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu
duża (lekcja z obozów: małe modele 22–32, duże 100).

## Co to jest
Spalone Ruiny: niegdyś dumne miasto za murami, spalone przez wulkan, dziś expowisko chochlików i skorpionów
(`ashen_burntruins`, 55–61). Stara droga przychodzi od południa przez **na wpół zawalony kamienny most** nad **suchą
fosą** (wschodnia połowa łuku i pomostu leży w fosie, przejście zostaje zachodnią połową, 3.6 st.) do **rozbitej
bramy**: zachodnia wieża bramy stoi (21 st., blanki z ubytkami, strzelnice, narożniki z ciosów, wsporniki pod
przedpiersiem, okopcony szczyt, zwęglone krokwie dachu), wschodnia **runęła** w kikut z poszarpanym wierzchem
i stok gruzu zsypany do fosy; z łuku bramy została połowa zawieszona przy zachodniej wieży, spalone skrzydło bramy
leży płasko w przejściu (same deski, bez okuć w krzyż). Miasto otaczają **połamane mury** z chodnikiem i blankami,
z wyłomami na zachodzie, wschodzie i północy (gruz) oraz cztery okrągłe baszty narożne (jedna z blankami, dwie
poszarpane, czwarta zniknęła w gruzie). Szeroka brukowana **ulica główna** (14 st.) prowadzi do dużego okrągłego
**rynku** (śr. 46 st.): pęknięta **sucha fontanna** (ośmioboczna cembrowina z pękniętym segmentem, złamana kolumna,
przewrócona czasza oparta o brzeg, popiół i tlący się żar w misie), **przewrócone i zawalone kramy** (lady do góry
nogami, podarte markizy, rozsypane skrzynie, worki, dzbany, przewrócony wózek), **stopione kawałki wielkiego
spiżowego dzwonu** (bok dzwonu na boku, korona do góry dnem, odłamek wieńca, kałuże zastygłego brązu) i sucha
cembrowina studni. Na północy rynku skorupa **ratusza** z arkadą czterech łuków i pustą dzwonnicą (stąd spadł dzwon).
Wokół 9 **zwęglonych domów**: kamienne partery z otworami drzwi i okien, połamane szczyty, smugi sadzy, okopcone
korony murów, **sczerniałe krokwie tylko na jednej połaci i zawsze równoległe** (nigdy na krzyż/X), kikuty słupów
piętra, belki spadłe do środka, piwnice żarzącego się węgla (gniazda chochlików). Na wschód od rynku **samotny
komin** (22.7 st., cegła, żar w palenisku) nad fundamentami domu i drugi, niższy komin dalej na północ. Zaspy
popiołu pod murami, gruz, **żarzące się pęknięcia w bruku** rynku, ulicy i zaułków.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **29 196 trójkątów** (limit ~30 000, każdy obiekt < 5 000),
  11 obiektów `ruiny_<element>` + sześcian 1 stud `world_burnt_ruins_01__ref` w początku sceny (znacznik do ustawienia,
  nie renderować). Każdy obiekt ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek
  obiektu = środek dołu:
  `mury` 4050 (odcinki murów, blanki, wyłomy z gruzem, zaspy popiołu pod murami), `baszty` 1092 (4 baszty narożne),
  `brama` 1812 (wieże bramy, pół łuku, gruz, skrzydło bramy), `fosa` 2354 (sucha fosa, kamienny most, gruz w fosie),
  `bruk` 2532 (bruk rynku, krawężnik, ulica główna, żarzące się pęknięcia), `rynek` 4290 (fontanna, dzwon, kramy,
  wózek, towary, studnia), `ratusz` 2410 (arkada, dzwonnica), `domy_zach` 4186 i `domy_wsch` 3558 (9 domów),
  `komin` 794 (dwa samotne kominy), `zgliszcza` 2118 (zaspy, gruz, pęknięcia i żar w zaułkach).
- Proponowana nazwa: `world_burnt_ruins_01` (Data/WorldModels, rola "camp" jak `dead_oasis`), mapa `ashen`.
- Układ (Blender (x, y, z) → gra (x, z, −y)): początek = środek rynku na poziomie terenu. Obrys x −67.7…65.7,
  y −65…63.6 = **133 × 129 studów**, wys. do 22.7 (komin; wieża bramy 21), dno fosy −3.5 (gruz do −4.0).
  Punkty (Blender): rynek (0, 0) r 23, fontanna r 7.2, brama (0, −50) (przejście x −5…5), most x −4.2…4.2,
  y −65…−51 (pomost na +0.35; nad fosą tylko x −4…−0.4), ulica główna x −7…7, y −46…−23, ratusz (0, 38),
  samotny komin (41, −12), drugi komin (47, 34), dzwon (−12, 6), mury: x ±57, y −50…52.
- **Proponowane ustawienie (do sprawdzenia w Studio):** `at = { x = 0, z = 600 }` (rynek na site `ruinsSquare`),
  **`rot = 11`** (w ModelFrame Blender (0, 1) → mapa (sin rot, cos rot)): brama wypada w (−9.5, 551), koniec mostu
  w (−12.4, 536), czyli na osi drogi od mostu nad Ognistą Żyłą (`lavaBridge` (−60, 281) → `ruinsGate` (−26, 470),
  kierunek ~10°). Site `ruinsGate` w `Data/Areas/ashen.luau` trzeba przesunąć na **(−12, 536)** (koniec mostu), żeby
  droga z `layout` dochodziła do mostu, a `avoid` `at("ruinsSquare", 32)` powiększyć do ok. 70.
- **Zastępuje** proceduralne kawałki z `Logic/AshenGen/Ruins.luau`: `gate()` (build **"ruinsGate"**), `square()`
  (build **"ruinsSquare"**, sucha fontanna z żarem) i dwa domy, które wpadają pod mury/fosę: **"BurntHouse_1"**
  (−70, 556) i **"BurntHouse_4"** (52, 548) → `replacesBuilds = { "ruinsGate", "ruinsSquare", "BurntHouse_1",
  "BurntHouse_4" }`, `sites = { "ruinsGate", "ruinsSquare" }`. Pozostałe domy, aleja kominów (`chimneyRow` (96, 600),
  zaczyna się ~30 st. za wschodnim murem i ładnie przedłuża moje kominy), świątynia z dzwonnicą (`burntTemple`,
  `belltower`) i nory skorpionów zostają poza obrysem. Kotwica zadania `ash_dry_fountain` (10, 600) wypada
  na rynku 3 st. za wschodnim brzegiem fontanny, może zostać (albo (8, 599), dalej od cembrowiny).
- Teren (`Data/Terrain/ashen.luau`): model stoi na zachodniej części kopca spalonego miasta (x 80, z 640, rx 170,
  rz 110, flat 0.3); łata `Cobblestone` r 24 na `ruinsSquare` może zostać (rynek ma własny bruk na +0.12).
- Wpis w `Data/WorldModels` (propozycja):
  `ground = { samples = { { 0, 0 }, { -45, -40 }, { 45, -40 }, { -45, 40 }, { 45, 40 }, { 0, -70 } }, sink = 0.2 }`,
  `pads = { { x = 0, y = 0, rIn = 80, rOut = 94, h = 0, material = "Ground" } }`,
  `holes = { { x = 0, y = -58, rx = 66, ry = 5.6, depth = 3.6, rect = true, edge = 0.3 } }` (fosa),
  `clear = 96`, `persistent = false`,
  `camp = { area = "ashen_burntruins", kind = "fireImp", plaza = { { 0, 0, 14 } }, gate = { 0, -50 }, door = { 0, -70 } }`.
- Nowe kolory (do `KitColors`): kamień miasta (chłodny, okopcony) `kamien` #4F5159, `kamien2` #3C3D44, `kamien3`
  #63646C, `sadza` #1C1B1E, tynk `tynk` #66625F, `tynk2` #55524F; cegła kominów `cegla` #7A4434, `cegla2` #58342A;
  bruk `bruk` #45464C, `bruk2` #53545A, `kraweznik` #36373C; popiół `popiol` #8E8C8E, `popiol2` #77767A, `popiol3`
  #9A989A; węgiel `wegiel` #221D1B, `wegiel2` #332C28, `czern` #141110, `szczelina` #1C1714; drewno `drewno` #4E4034,
  `deski` #66543F, `belki` #3A2F26; płótna `plotno` #8A4A34, `plotno2` #A88A5A, `plotno3` #4E5E6A; `worek` #8E7C5E,
  `lina` #8E7C5C, `dzban` #8A5034, `dzban2` #A8663E, `dzban_c` #4A2C22, `wiklina` #7A6444, `metal` #2E2C2C;
  dzwon: `braz` #9A6A34 i `braz2` #B8843E (metal, chrop. 0.3–0.35), `patyna` #4E7A6A.
- Neon: `zar` #FF5A14 (pęknięcia w bruku, żar w fontannie, piwnicach i paleniskach), `zar2` #FF8A2E (zapas).
- Światła (PointLight #FF7A30, słabe, zasięg ~10–14; Blender (x, y, z)): fontanna (−2, 1.5, 2), komin (38.8, −12, 1.4),
  piwnice domów (−43.8, −32.2, 1.6), (−39.2, 18.8, 1.6), (38.2, 10.2, 1.6), (15.8, −38.8, 1.6), ratusz (6, 38.5, 1.5),
  pęknięcia (−3, −38, 1), (12, 10, 1), (−14, −6, 1), zaułek NW (−30, 40, 1.4), (−34, 30, 0.8). Dym z kominów
  i z dzwonnicy najlepiej jako ParticleEmitter (efekt gry, nie geometria).

## Kolizje / rozgrywka
- **Otwarte pola pod grupy potworów** (celowo puste): rynek pierścień r 8…20 wokół fontanny (kramy stoją na
  obwodzie), ulica główna 14 × 23 st., pierścień ulic między rynkiem a domami (~10 st.), podwórze NW x −36…−16,
  y 24…47, zaułki pod murami (8–9 st.). `plaza` obozu = rynek.
- Proste pudełka kolizji: mury i baszty (odcinki), wieże bramy i kikut, ściany domów i ratusza (pudełka odcinków,
  otwory drzwi zostają przechodnie), cembrowina fontanny, kramy, wózek, studnia, kominy, większy gruz (kopce jako
  kliny/kule), most: pomost (zachodnia połowa nad fosą) i przyczółki, przedpiersia mostu. Fosa: dno to teren
  (otwór w terenie) albo pudło na −3.5; zbocza fosy nachylone ~55°, wyjście z fosy po gruzie pod wschodnią wieżą
  bramy i po zwalonej połowie mostu.
- Bez kolizji: żarzące się pęknięcia, zaspy popiołu (teren), drobne odłamki dzwonu i kałuże brązu, płótna, krokwie
  i belki na dachach, smugi sadzy, krawężnik rynku.
- Piwnice z żarem (4 domy + ratusz) = punkty wyjścia chochlików (`fireImp`); pozycje w `house(... cellar=True)`
  w `build.py`.
- Zgodnie z twardymi zasadami: brak krwi; żadnych krzyży/X (krokwie tylko równoległe na jednej połaci, domy
  z kikutami słupów piętra nie mają krokwi ani kalenicy, skrzydło bramy z samych desek, okna bez szprosów, koła
  wozu sześcioszprychowe), nic nie wisi (dzwonnica pusta, tylko kikuty słupów jarzma, żadnych żurawi ani belek
  z linami).

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Spalone Ruiny v01 (Blender, 29 196 trójkątów, 11 obiektów, obrys 133 × 129 st.), montaż
  `art/zespol/swiat/spalone-ruiny/v01_montaz.png`.
