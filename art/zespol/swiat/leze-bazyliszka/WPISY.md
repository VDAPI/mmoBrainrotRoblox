# Wpisy do plików wspólnych: swiat.leze-bazyliszka v02

Przebudowa z 2026-12-26. Nazwa, miejsce (118, −246), obrót 203 i skala 1,4 bez zmian. Wpisy w kodzie są już zrobione na
gałęzi `swiat/bazyliszek-v2`. Niżej, pod kreską, zostaje opis v01 (historia: układ, koła i kolizje są tam nieaktualne).

- Plik `v02.glb`, **30 136 trójkątów**, 46 siatek w grze (największa 3 660), 545 części kolizji. Świat: 173 × 201, wys. 83.
- **Jedna siatka sześciokątów** (`HEX` 2,3) na podłogę, stopnie, tarasy i mury. Poziomy sceny: 0,3 / 0,7 / 1,1 / 1,49.
- **Podwórze stada** (0, −37), r 21 w sztuce, za bramą. **Scena Elity** (0, 7,5), r 17,4, na dwóch stopniach, z obrzeżem z kikutów.
- Wolne koła w świecie, tą samą miarą: stado 22,0 → **31,3** (1,42×), Elita 24,5 → **25,6**; wejście 41 → 36 szer.
- Głowa węża: rzędy łusek, brwi, rogi, rozwidlony język; ciało na lewym murze, ogon wokół wieży bramy (−27, −60).
- Posągi: tarczownik, miecznik i włócznik, jeden rozbity, wywerna z podniesionym skrzydłem. Suchy kamień, bez krwi.
- Wylinka z maską głowy przewieszona przez kolumny prawego muru. Gniazdo z 5 jajami przy scenie.
- Kolizje: lista `SOLIDS` w `build.py`, zestaw czyta ją przez `art_scene_solids`. Podłogę też niesie model.
- Dwa pudełka `fill` usunięte (audyt bez `TRAP`). Zostały 4 pojedyncze stopnie `STEP` na skok: końce języka i prawa brama.
- Teren: płaskie koło r 103, `avoid` 110, `clear` 80. Kotwica `ash_basilisk_den` (97,2, −275,2) między językiem a kłami,
  `basiliskJaw` (92,8, −305,3).
- Słabe strony: wylinka ma kolizję z pudełek, więc na jej załamaniach postać miejscami wchodzi w nią do 4,5 studa (333 studów²
  zagłębień w całym modelu); kratki przy gnieździe i pod ramieniem wywerny stoją trochę ponad rysunkiem. W Studio nieoglądane.
- Rendery `v02_1…5` w skali świata: wejście, podwórze, scena, z góry, wywerna. Czerwona postać (5 st.) nie jest w GLB.

---

# Wpisy do plików wspólnych: swiat.leze-bazyliszka v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Dom bazyliszków na Szlaku Popiołu
(`ashen_ashroad`, 61–69, bazyliszki i wywerny). Bazyliszek zamienia ofiary w kamień: scenę opowiadają szare, suche
posągi (część przewrócona i pęknięta jak stary mur). Bez krwi, bez szczątków, bez krzyży i wiszących rzeczy. Ludzie,
bazyliszki, para nad kominami, wulkan i teren na renderach służą tylko do skali i **nie ma ich w GLB**.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **26 193 trójkątów** (limit ~30 000, największy obiekt 3 816), 20 obiektów
  `bazyl_<element>` + sześcian 1 stud `world_basilisk_lair_01__ref` w początku sceny (nie renderować). Każdy obiekt ma
  własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu.
  - `kolumny_l` 1500, `kolumny_p` 1508, `kolumny_tyl` 1918 (wał z bazaltowych kolumn), `tarasy` 3456 (kolumny, po których się chodzi);
  - `glowa_weza` 1389 (skalna głowa: paszcza, kły, oczy, korona z kolców), `gardziel` 262 (wnętrze leża, zielone kryształy);
  - `brama` 640 (dwie pochylone wiązki kolumn), `zwaly` 826 (powalone kolumny, gruz);
  - `posagi_ludzie` 2370, `posagi_zwalone` 838, `posagi_zwierzeta` 1298 (12 skamieniałych);
  - `gniazdo` 730, `jaja` 924 (6 jaj), `wylinka` 3816 (dwie wylinki, obustronne);
  - `dno` 528, `slady` 560 (ślady ciągnięcia), `zaspy` 216, `siarka` 1730 (7 kominów), `zar_szczeliny` 148, `ciernie` 1536.
- Proponowana nazwa: `world_basilisk_lair_01`, rola `camp`.
- Obrys: x −64…64, y −62…68 = **128 × 130 studów**, najwyższa kolumna **64.6**. Wał 16–65, szczyty po obu stronach głowy;
  głowa węża 38, z koroną ~52; brama do 27; głowa 36 szer.
- Nowe kolory (do `KitColors`):
  - bazalt `bazalt` #30333D, `bazalt2` #3D404B, `bazalt3` #262830 (Basalt); wierzchy `szczyt` #53545D, `szczyt_p` #787572,
    `stopien` #8A8580 (popiół na stopniach, po nich się chodzi);
  - głowa `glowa` #47494A, `glowa2` #3A3D3F, `glowa3` #565A57, `luska` #5F655D, `kiel` #B8B09C, `mrok` #0A0D0B;
  - popiół `popiol` #6C6867, `popiol2` #605C5C, `popiol3` #7A7573, `slad` #494648, `wal` #8A8580;
  - posągi `posag` #A3A29C, `posag2` #8D8D89, `posag3` #B6B4AC, `zlom` #CBC8BE (jasny przełom) — Slate;
  - gniazdo `gruz` #6A655F, `gruz2` #857F77, `gruz3` #524E4B; jaja `jajo` #A9AD86, `jajo_c` #5F6B4C, `jajo_j` #C9C8A4;
  - wylinka `wylinka` #B9BC98, `wylinka2` #9FA67E, `wylinka3` #D0CFB0 (SmoothPlastic, można dać przezroczystość ~0.1);
  - siarka `siarka` #B9AE3E, `siarka2` #8E9A3C, `siarka3` #D6CB62; `zuzel` #1C1819; ciernie `ciern` #2E2623, `ciern2` #41352F.
- Neon: `zar` #FF5A14 (szczeliny żaru), `zielen` #59C46A (oczy, kryształy), `zielen2` #2E7A48 (kryształy, słabo).

## Układ (Blender x, y, z; gra = x, z, −y)
- **Plac bazyliszków**: środek (0, −12), r 16, płasko i pusto (sprawdzone promieniami), poziom 0.1. Dno kotliny ma r ~38.
- **Wejście**: prosta (0, −12) → brama między wiązkami kolumn (±20, −47) → (0, −62). Pas |x| ≤ 7 jest wolny aż do paszczy.
- **Leże**: otwarta paszcza od (0, 15) do ściany mroku (0, 52.6). Szer. ~22, między kłami ~15, wys. ~14 przy kłach, 16–17 w środku.
- **Lewe ramię, spirala z kolumn** (szer. ~7, stopnie ≤ 0.6 studa, zwykły chód): start (−33, −22, 0) → (−38, 4, 4.7) →
  (−32, 31, 9) → (−13, 42, 9), zawrót na drugą półkę → (−38, 34, 11.5) → (−49, 9, 16.6) → punkt widokowy (−44, −17, 18).
- **Prawe ramię, tarasy**: 3.4 → 6.8 → 10.2 → 13.6 (krótkie skoki, niższe niż skok postaci).
- **Gniazdo**: pierścień kruszonego kamienia (22, 15.5) r 8–9, 6 jaj (4.8–6.4 studa), niższy brzeg od strony placu.
- **Posągi**: rycerz za tarczą (−11.5, 8), kupiec przewrócony na plecy (−6.4, 15.8), łowca z włócznią (9.4, 6.4), wędrowiec
  zasłaniający twarz (14.2, 3.6), dwaj biegnący (−18.5, −20) i (−23, −26.5), klęczący uczony (20.4, −21.5), złamany w pasie
  (−26.5, −15.2), przewrócony strażnik (27.6, −27.6), koń stający dęba (−17, −32.5), hiena (−24.6, 3.8), przewrócona hiena (−31, −4.2).
- **Kominy siarkowe** (wylot x, y, z): (30.6, 13.6, 2.1), (34.4, −13, 1.7), (−33, 8.6, 1.9), (−34.6, 13.4, 1.2),
  (−17.6, −42.6, 1.5), (26.4, −33.4, 1.4), (35, 17.6, 1.2). Efekt `smoke`, kolor blady żółtoszary, wysokość ~8.
- **Światła** (PointLight): zielone #5CFF7A (0, 47.5, 6) zasięg 24 i (0, 40, 9) zasięg 16, przygaszone; żar #FF6B24, zasięg ~10,
  słabe: (30.4, 1.6, 1.6), (−29.4, 15.4, 1.6), (−24.4, −39.4, 1.6), (24, −40.4, 1.6), (20.8, 27, 1.6), (−20.4, 27.4, 1.6).

## Ustawienie w grze
- **at = { x = 118, z = −246 }, rot = 203** (front, Blender −Y, na południe z lekkim odchyleniem na wschód, prostopadle do starej drogi
  królewskiej). Miejsce dzisiejszej jamy bazyliszka (`basiliskDen` 120, −252). Tył patrzy na skarpę Kowadła (krawędź mapy).
  Punkt modelu (x, y) → mapa: X = 118 + 0.9205x − 0.3907y, Z = −246 − 0.3907x − 0.9205y.
  Plac (122.7, −235), brama (136.4, −202.7), wyjście (142.2, −188.9), drzwi (0, −70) → (145.4, −181.6), paszcza ok. (110, −264).
- Sprawdzone skryptem (lune) na `MapTerrain`, `Areas/ashen` i `WorldModels`:
  - od drzwi do drogi królewskiej 55 studów, od krawędzi modelu co najmniej 60; prosta z bramy na drogę mija dwóch królów Alei
    (w układzie modelu x = 17.5 i −22), środek jest wolny;
  - najbliższe koła `avoid`: `kingsAvenue` 108 studów od środka, `stoneCaravan` 226, krater 266, `wyvernCrags` 316 (za skarpą);
    `world_lava_forge_01` i `world_desert_tombs_01` ponad 400 (do środka kuźni 572, grobowców 539);
  - kryjówki: `ashen_bonepit` 251, `ashen_bonenest` 525, `ashen_sunkengrave` 557; NPC najbliżej 362 (Dragan), 364 (Bogna);
    respawny powyżej 340.
- **Kotwica zadania `ash_basilisk_den`** (146, −246) wypada w modelu przy (25.8, −10.9), na śladzie obok wylinki i szczeliny
  żaru. Przenieść przed paszczę: model (0, 8) → **(114.9, −253.4)**: poza placem, 9 studów od najbliższego posągu, dobre
  miejsce na zadanie z lustrem i Matkę Bazyliszków (`basiliskMother`).
- Propozycja wpisu w `Data/WorldModels`: `clear = 76`,
  `ground = { samples = {{0,−45},{−40,−20},{40,−20},{−30,30},{30,35}}, sink = 0 }`, `sites = { "basiliskDen" }`,
  `camp = { area = "ashen_ashroad", kind = "basilisk", plaza = {{0, −12, 16}}, gate = {0, −47}, door = {0, −70} }`.
- W `Data/Areas/ashen`: `SITES.basiliskDen = { x = 118, z = −246, rot = 203 }`, koło `avoid` r 30 → **76**.
- `tests/worldmodels.spec` liczy obozy i ich drogi: dopisać ten obóz (17 → 18, jeśli wchodzi sam).

## Co zastępuje
- `Logic/AshenGen/Road.den` (build `basiliskDen`: skałki, zwinięta wylinka, skamieniałe woły i sęp): do `replacesBuilds`.
- `Logic/AshenGen/Details` (kamienne zwierzęta zwrócone do jamy, `env.sites.basiliskDen`): zostają, jeśli stoją poza `clear`
  (mają patrzeć na nową bramę); te w promieniu 76 usunąć.
- `QuestAnchorController` (ok. wiersza 1154) czyta `sites.basiliskDen`: sprawdzić efekt po zmianie obrotu i kotwicy.
- `AshenGen/Grounds` `ashen_ashroad`: jeden z dwóch zestawów `basiliskLair` można wyjąć (posągi i głazy są w modelu);
  grupa obozowa bazyliszków staje na placu modelu.
- Zostają: Aleja Królów, skamieniała karawana (352, −168), ograbione wozy, obeliski.
- Patrole (`packs`) `ashen_ashroad` wylosują się na nowo przez większe koło: sprawdzić `tests/ashen.spec`.

## Teren
- Grunt pod modelem jest prawie płaski: 1–2 study, poza jamą (basen (120, −252), głęb. 3, dno −1.9) i zimną szczeliną
  (60, −230) → (120, −200) → (170, −215), głęb. 1, która przecina bramę. Oba miejsca trzeba wyrównać.
- Wystarczy pad 0 pod całym modelem: `{ x = 0, y = 2, rIn = 66, rOut = 76, h = 0, material = "Asphalt" }` (zasypuje jamę i
  szczelinę, zamrożone wysokości zostają). Gdyby pad nie objął szczeliny, dać płaskie
  `{ x = 118, z = −246, r = 70, blend = 16, y = 1.4, layout = "open" }` w `Data/Terrain/ashen`.
- **Otworów nie trzeba**: nic nie schodzi pod ziemię, leże jest na poziomie 0. Dno modelu leży 0.1 nad padem, a jego brzeg schodzi 0.8 poniżej 0.
- Wzgórz nie trzeba. Droga: pas ziemi szer. 10 z drzwi (145.4, −181.6) prosto do drogi królewskiej (166.8, −131).

## Kolizje
- `dno`, `slady`: płaskie, chodzi się po padzie; ślady (wały do 0.6) bez kolizji.
- Spirala: rampy z pudełek szer. 7 po punktach wyżej (gładszy chód niż po stopniach). Tarasy: pudełka po łuku, wys. jak wyżej.
- Wał: ok. 12 pudełek po łuku r 52–61, wys. 20–60; brama: 2 walce r 6 w (−27, −47) i (28, −46).
- Głowa: strop pudełko x ±17, y 15…47, z 16…36; boki po 2 pudełka przy x = ±(11…19), y 18…43; kły walce r 1.2 przy
  (±8.7, 19.4), od z 5.4. Gardziel: ściany x = ±11, y 40…56, tył y 52.6.
- Posągi: walce r 1.2–1.5, wys. 6; koń pudełko 4 × 9 × 11; gniazdo pierścień 8 pudełek wys. 3; duże jaja walce.
- Kominy: walec r 1.7, wys. 1.5. Bez kolizji: wylinki (jedna przechodzi w poprzek spirali), ciernie, siarka płaska, żar, gruz, zaspy, zęby, kryształy.
- Szczeliny żaru to ozdoba: bez obrażeń.

## Pomysły na zachowanie (opcjonalnie)
- `zielen` w oczach: powolne przygasanie co kilka sekund; gdy Matka Bazyliszków żyje, oczy świecą mocniej.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Leże Bazyliszka v01 (Blender, 26 193 trójkątów, 20 obiektów, 128 × 130 st., wys. 64.6), montaż
  `v01_montaz.png`, czeka na kartę odbioru.
