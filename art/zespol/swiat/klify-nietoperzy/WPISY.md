# Klify Nietoperzy v02 (2026-12-26): co się zmieniło

Ta sama nazwa (`world_bat_cliffs_01`), miejsce, obrót i skala (1,1). **ok. 29 900 trójkątów** (v01: 29 032), obrys 142 × 133, wys. 73.
- **Skała** to jedna bryła z pola odległości (`../rzezba.py`), pocięta pochylonymi warstwami różnej grubości (twarde wystają,
  miękkie są podjedzone) i pionowymi spękaniami: prawdziwe półki, nawisy i szczeliny. Zostały łuk, okno i układ wież.
- **Wielkie Gniazdo** z tyłu, pod oknem: jaskinia 24 × 21, ok. 25 w głąb, wchodzi się do niej. 31 nietoperzy w gromadach pod stropem (43 z łukiem
  i nawisem), słabe oczy, guano na dnie. Niebieskie dziuple zniknęły; w kilku szczelinach zostały same oczy.
- **Miejsce Elity** przed Gniazdem: ciemniejsza, poplamiona ziemia, dwa kamienne kły, trzy duże złamane stalagmity
  (6–11 st.), ciemniejszy pierścień kości i odchodów, malowane tarcze, hełm i włócznia z proporcem (czytelne z placu).
- **Półka wiedźmy** na zachodzie (6,4 nad ziemią, pięć stopni, latarnia z jej znakiem na dole): zadaszenie ze skór, kocioł, zioła, słoje, posłanie.
- **Dno**: wydeptana ścieżka od łuku do Gniazda z odnogami do krętej półki i do stopni wiedźmy, kałuże, skarpy pod ścianami, spadłe
  stalaktyty. Wszystko, o co można się potknąć, leży poza kołami `CIRCLES` w `build.py`; `check()` to sprawdza.
- Kręta półka i punkt widokowy bez zmian wymiarów; wydeptany pas ma boki zagłębione w skałę (bez szczeliny pod krawędzią).
- **Po uwagach krytyka (84)**: smugi guana (`streak`) to teraz cienkie, zwężające się kształty rzutowane na ściany skały, w nierównych
  grupach od krawędzi półek w dół (43 zamiast ok. 70), bardziej szare; plamy na dnie to niskie, poszarpane rozbryzgi (`splash`).
  Dno poza kołami walk lekko faluje (do 0,85), wychodzą z niego niskie płyty skały.
- **Wiedźma widoczna od wejścia**: kocioł z zielonym wywarem i oparem, zielone światła, krzywy słup z amuletem (14 st. nad półką, słój
  światła, skrzydło ze skóry po jednej stronie); zadaszenie bez belki, zioła przywiązane do słupków.
- **Gra**: ziemię niesie teren (`relief` z `klify_niecka`), `pads` są puste; kolizje czyta `klify_collision` ze skały i ze stałych `build.py`.
  Zestaw ozdób (`Dressing.luau`) zdjęty, bo model ma własne.
- **Pułapka**: grupa wierzchołków przy `DECIMATE` z wagą 0 blokuje wierzchołek; reszta skały robi się wtedy płaska. Stąd najmniejsza waga 0,05.

| | v01 | v02 |
| --- | --- | --- |
| plac / elita (zmierzone, studia świata) | 25,6 / 18,9 | 26,9 / 22,5 |
| największe koło | 30,1 | 31,0 |
| wejście / plac do elity | 28 / 35 | 36 / 44 |

Dalej: opis v01 (historia; współrzędne na mapie sprzed przeniesienia do Starego Boru).

# Wpisy do plików wspólnych: swiat.klify-nietoperzy v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu duża
i wysoka (lekcje: małe modele 22–32, duże 100; R13 „wyżej, więcej klifów”).

## Co to jest
Klify Nietoperzy: dom krwawych nietoperzy (i wiedźm z moczarów) na płaskowyżu Krwawych Klifów w Mrocznym Borze (40–45).
Pierścień poszarpanych iglic z rdzawej skały żelazistej i łupku (17–72 st., ze szczytem 75; najwyższa sylwetka w lesie) wokół szerokiej,
płaskiej niecki. Warstwy skały biegną na jednej wysokości przez wszystkie iglice, więc całość czyta się jako jedna góra.
- **Brama**: wielki naturalny łuk skalny nad wejściem (prześwit min. 26 st. na szerokości 26), pod nim stalaktyty
  i dwa śpiące nietoperze. Drugi łuk („okno”) łączy na wysokości ok. 45 st. dwie najwyższe iglice na północy.
- **143 dziuple** wycięte w ścianach (ciemna gardziel, słaba zimna poświata w głębi), pod nimi blade smugi guana.
- 6 nawisów ze stalaktytami; **14 śpiących nietoperzy** trzyma się wprost skały (nic nie wisi na linach ani belkach).
- **Kręta półka** po wschodniej stronie: 3 odcinki szer. ok. 7 st. (0→9, 9→18, 18→27 st.), 2 podesty, kamienie na
  krawędzi, na końcu **punkt widokowy** 27 st. nad niecką, wysunięty nad pierwszy podest.
- 9 martwych, poskręcanych drzew w szczelinach, fioletowe świecące huby i grzyby, cienka mgła u stóp ścian, piarg.
- Drobiazgi: 4 stare latarnie na kamieniach wzdłuż półki (jedyne ciepłe światło), kącik wiedźmy (głaz ze słojami
  i świecami, zimny kociołek), stare czyste kości małych zwierząt.
- Czerwień to wyłącznie rdzawa, matowa, brązowawa skała: **bez krwi, czerwonych kałuż i zacieków** (smugi są jasne).

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **29 032 trójkąty** (limit ~30 000, każdy obiekt < 5 000), 18 obiektów
  `klify_<element>` + sześcian 1 stud `world_bat_cliffs_01__ref` w początku sceny (znacznik do ustawienia, nie
  renderować). Każdy obiekt ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu =
  środek dołu:
  `iglice_n` 4445, `iglice_z` 4270, `iglice_w` 3113 (północ, zachód, wschód), `brama` 1559 (filary i łuk wejścia),
  `okno` 96 (wysoki łuk), `polka` 944 (kręta półka, podesty, punkt widokowy), `krawedz` 1014 (kamienie na krawędzi,
  latarnie), `nawisy` 420, `stalaktyty` 806, `nietoperze` 840, `guano` 2192, `niecka` 562 (podłoga i ścieżka),
  `piarg` 912, `drzewa` 3672, `grzyby` 2604, `kosci` 420, `zakatek` 491 (kącik wiedźmy), `mgla` 672.
- Proponowana nazwa: `world_bat_cliffs_01` (Data/WorldModels, rola `"camp"`, mapa `duskwood`).
- Układ (Blender (x, y, z) → gra (x, z, −y)): **początek = środek niecki na poziomie podłogi**, wejście od −Y.
  Obrys x −66,6…74,3, y −64,4…65,1 = **141 × 130 studów**, wys. −1,8…74,7.
- `transparent = { klify_mgla = 0.85 }`, `shadowless`: `klify_mgla` (i najlepiej `klify_guano`).
- Neon: `grzyb` #8E3CF5, `grzyb2` #6A2CC8, `chlod` #6FA6CC (dno dziupli; przygasić, np. przezroczystość 0,3), `ogien`
  #FFB35C (latarnie). Głąb dziupli `dziupla` #33506A = zwykły SmoothPlastic.
- Nowe kolory (do `KitColors`): rdzawa skała `rdza` #6C433B, `rdza2` #5B3A35, `rdza3` #7A5148, `rdza_c` #46302F;
  łupek `lupek` #5C6168, `lupek2` #4A4F57, `lupek3` #6E7076; wierzchy `polka` #7C6A62; `gardziel` #2A2A33; guano `guano`
  #C2BCAC, `guano2` #A8A294; podłoga `ziemia` #5A4E4C, `ziemia2` #665753, `ziemia3` #4E4648, `sciezka` #7D6B61,
  `sciezka2` #8A776B; drzewa `kora` #4A413E, `kora2` #5E5350; nietoperze `nietoperz` #2B2530, `skrzydlo` #3D3442;
  `trzon` #8E86A0, `mgla` #AEB9CC, `kosc` #D6CFBE, `kosc2` #BEB5A0, `metal` #26262B, `glina` #6A5A58, `glina2`
  #4C5260, `ziolo` #4F5E45, `swieca` #CFC7B6, `wegiel` #2A2628. Skała: Slate albo Sandstone (sąsiednia Brama Krypty
  ma `Kit.redRock` #6E2F2A Sandstone; celowo bardziej brązowo, żeby nie kojarzyła się z krwią).

## Gdzie postawić (współrzędne mapy `duskwood`)
- **`at = { x = 738, z = -120 }`, `rot = 160`**: płaski płaskowyż Krwawych Klifów (CLIFF_Y 21) na północ od Bramy
  Krypty, wejściem (Blender −Y) na południowy zachód, do traktu. Policzone w `Logic/RegionTerrain` i `ModelFrame`: grunt pod
  modelem 20…27,5 (podnosi się tylko ku krawędzi mapy na wschodzie, za iglicami). Wysokość 0 modelu = 21.
- Odległości od początku modelu (promień modelu ok. 75):
  Brama Krypty (768, 0) 123 st. — między obrysem modelu a jej kołem `avoid` r 30 zostaje **ok. 23 st.**, a do płaskiego
  dziedzińca (742, 0, r 28) ok. 26 st.; wejście do Krypty (748,5, 0) i kotwica `crypt_seal` (747, −15) 105 st.; odrodzenie
  (684, 44) 172; NPC `mason` (668, 30) 165; `blackFall` (612, −142) 127 (do jego koła ok. 38 st. od obrysu); `batRoost`
  (616, −40) 145; kryjówka **`duskwood_gallowsknoll`** (564, 50, r 22) 243 — wolna. Trakt i przejście Wiszący Most (na
  południe od z −10) wolne; inne modele tej mapy są daleko (najbliższy Mglisty Rozstaj 364, −30).
- **Jedyny konflikt: `blackStreamHead`** (Data/Areas/duskwood `STREAMS`): dziś { 700, −176, 664, −158, 618, −142 },
  dotyka północno-zachodniego rogu modelu. Przesunąć na np. **{ 672, −200, 650, −170, 618, −142 }** (ok. 30 st.
  od obrysu; ujście do Czarnego Wodospadu bez zmian).
- Droga: nowe odgałęzienie od traktu do wejścia { 696, −2, 707, −35, 714, −54 }, szer. 10, `Ground`. Trakt leży tam
  na ok. 17,5, płaskowyż na 20,8, więc odcinek z −2…−18 zrobić łagodnym podjazdem (rampa / `grade`).
- Obóz (Blender): `camp = { area = "duskwood_bloodcliffs", kind = "bloodBat", plaza = { { 0, -6, 16 } }, gate = { 0, -46 },
  door = { 0, -66 } }`. Plac = mapa ok. (736, −114), brama ok. (722, −77). Sprawdzone promieniami: w kole r 24 wokół
  (0, −6) nie ma nic poza płaską podłogą, linia plac → brama → droga jest prosta i wolna. Nurkujące nietoperze mają
  nad niecką otwarte niebo (nawisy tylko przy ścianach).
- Teren (Data/Terrain/duskwood): `pads = { { x = 0, y = 0, rIn = 68, rOut = 78, h = -0.3, material = "Ground" } }` (nie sięga
  dziedzińca Krypty) — zdejmuje też stopę krawędzi mapy, która na wschodzie wchodzi pod iglice (do +6,5). **Dziury
  nie są potrzebne**, nic nie schodzi niżej niż −1,8. Podłoga niecki 0,1 w środku, 2,7 przy ścianach (teren zostaje pod nią).
- Do kół `avoid`: { x = 738, z = −120, r = 80 }, `clear` = 80. Prostokąt obszaru (520, −300, 780, 160) obejmuje plac i bramę;
  wschodni skraj iglic wychodzi za x = 780, bez znaczenia dla spawnów.

### Co z dzisiejszego generatora zastępuje
- Dziś w tym miejscu nie stoi żaden duży build; nietoperzom służą drobne elementy
  `Logic/DuskwoodGen/Cliffs.luau` `overhangs()` (`Overhang_1…3`, `BatBones_1…3`) wzdłuż skarpy x ≈ 606–612 oraz
  `Homes.luau` `batTree`, `guanoRock`, `drainedBones`, `charmCairn`. Klify mogą stać obok nich; niczego nie trzeba kasować.
- W obrysie leżą (usunie je `clear`/`avoid`): `Rocks_cliffs_6` (741, −99), `Rocks_cliffs_9` (735, −171), `Rocks_edge_39`
  (792, −101), `Home_bloodcliffs_8_drainedBones` (756, −176), `Home_bloodcliffs_9_charmCairn` (676, −99),
  `Trees_5_-1`; tuż za skrajem `Rocks_cliffs_10` i `Trees_5_-2`. Żyła srebra (753, −108) musi się przelosować.
- Życie `Kit.life "bats"` (690, −110) przenieść nad nieckę (738, −120, +35), a znaczniki `batRoost` dać pod nawisy
  i łuk; `cryptGate()` zostaje bez zmian.

## Światła
- PointLight ciepłe #FFA857 (latarnie, `lamp`, zasięg ~12), Blender: (31, −25.5, 1.7), (41.2, 27.5, 10.5), (55, −28.6, 19.6),
  (38.4, 31, 28.6).
- Fioletowe #8033FF, słabe, zasięg ~10 (grzyby): (−41.4, 4.3, 5.4), (−41.9, −9.2, 7.1), (−26.8, 35.5, 6), (−7.2, 29.8, 5),
  (−38.3, 25.7, 7.7), (1.8, 38, 6.8), (19.8, 36.4, 6.2), (−20.3, −38.4, 6.6), (21, −40.4, 7.9), (−17.5, −53, 2.4), kącik
  (−25.1, 18.9, 5).
- Zimne #73B8FF, bardzo słabe (dziuple; można pominąć dla wydajności): (−11.4, 42.1, 60.6), (15.7, 49.2, 51.4),
  (−35.8, 34.4, 44.4), (59.4, 1.5, 43.6), (−20, 44.6, 43.6), (−48.9, 3.6, 40.3), (50.1, 36.5, 36.5), (47.5, −33.1, 36).

## Kolizje / rozgrywka
- Kręta półka = rampy i pudła (`ramp`/`box`), szer. 7: (35.5, −24, 0) → (37.2, 19.5, 9); (45.2, 20.5, 9) → (45.2, −22, 18);
  (52.8, −23, 18) → (52.6, 21, 27). Podesty: x 33…50, y 19…30, z 9; x 41…57, y −31…−21, z 18; punkt widokowy x 36…58,
  y 20…36, z 27 (płyta 21,4…27: pod nią 12 st. prześwitu, ok. 9 przy stalaktytach). Nachylenie ok. 12°. Środek całej
  trasy sprawdzony promieniami (wysokość ±0,4, prześwit ≥ 7).
- Iglice i ściany: walce/pudła (24 iglice + 9 szerokich mas, `spire()`/`wall()` w `build.py`: środek, promienie,
  wysokość). Filary bramy: walce (−28, −46, r 10) i (29, −48, r 10). Oba łuki bez kolizji albo pudła powyżej 26 st.
- Podłoga niecki: teren wystarczy w środku; brzeg (r 27…40) wznosi się do 2,7 — pierścień niskich ramp albo teren
  podniesiony padem. Duże głazy piargu: pudełka; drzewa: walec pnia r ≈ 0.9.
- Bez kolizji: `guano`, `stalaktyty`, `nietoperze`, `grzyby`, `mgla`, `kosci`, `krawedz` (niskie kamienie), gałęzie.
- Bez symboli religijnych i bez kształtów szubienicy: łuki są ze skały, drzewa mają gałęzie w górę i skosem, nic
  nie wisi poza stalaktytami i nietoperzami trzymającymi się skały.
- Tylko w renderze: teren, drogi, sosny, góry, latające nietoperze, postacie 5 st.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Klify Nietoperzy v01 (Blender, 29 032 trójkąty, 18 obiektów, obrys 141 × 130 st., wys. 75), montaż
  `art/zespol/swiat/klify-nietoperzy/v01_montaz.png`.
