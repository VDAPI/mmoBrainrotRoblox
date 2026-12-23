# Wpisy do plików wspólnych: swiat.krucze-pole v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Dom wron padlinożernych na Kruczym
Polu (`meadows_crowfield`, 8–12: wrony, dziki, trochę bandytów). Opuszczone pole: zboże zdziczało, płoty się walą, a na skale
stoi olbrzymi martwy dąb pełen gniazd z kradzionymi błyskotkami. Bez krwi, kości stare i czyste, bez krzyży i bez niczego
wiszącego. Ludzie, sosny, góry i trawa na renderach służą tylko do skali i **nie ma ich w GLB**.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **29 627 trójkątów** (limit ~30 000, największy obiekt 3 456), 27 obiektów
  `krucze_<element>` + sześcian 1 stud `world_crow_field_01__ref` w początku sceny (nie renderować). Każdy obiekt ma własne
  sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu.
  - `dab_pien` 949 (pień, dziupla, korzenie, odłamany konar na ziemi), `dab_konary` 574, `dab_galezie` 1820;
  - `gniazda` 1840 (7 w koronie, 1 strącone, 3 jaja), `blyskotki` 1892 (kielichy, korony, lusterka, monety, łyżki, klejnoty);
  - `skala_dab` 966 (skała z rampą), `skalki` 1721 (13 turni, głazy);
  - `wieza_mur` 978, `wieza_polka` 588 (spiralna półka), `wieza_dach` 450 (strop i dach), `wieza_gruz` 380 (kamień młyński, gruz, 2 latarnie);
  - `zboze_p` 3456, `zboze_l` 2754, `bruzdy` 288, `ziemia` 283 (plac, droga, gleba), `ploty` 1040, `brama` 384;
  - `strachy_brama` 1772 (2), `strachy_pole` 2656 (3), `woz` 644, `dynie` 1016 (12), `plug` 374, `snopy` 532 (4);
  - `wrony` 1116 (9 siedzących), `piora` 210, `kosci` 444, `trawy` 500.
- Proponowana nazwa: `world_crow_field_01`, rola `camp`.
- Obrys: x −65…66, y −65…62 = **131 × 127 studów**, wys. **76** (czubek dębu). Sam dąb 62 na skale 14; turnie do ~50;
  baszta: mur do 27, szczyt dachu ~38; strachy 18–27 studów.
- Nowe kolory (do `KitColors`):
  - dąb `kora` #6A635E, `kora2` #565050, `kora3` #7E766F, `drzazga` #B59B78, `dziupla` #120E10 (Wood);
  - skała `skala` #6C7077, `skala2` #595D66, `skala3` #80838A (Slate); `darn` #7C7F45, `darn2` #92894A, `mech` #566B3C (Grass);
  - ziemia `ziemia` #75634E, `ziemia2` #6D5B47, `ziemia3` #7C6A53, `slad` #5E4D3C (Ground);
  - gniazda `patyk` #5C4A3B, `patyk2` #7A6450, `patyk3` #44372E; jaja `jajo` #7FA39A;
  - błyskotki `zloto` #E0A93A, `srebro` #C3CAD4 (Metal), `klejnot` #3FA7B8, `klejnot2` #B2405A (Glass);
  - zboże `zboze` #C6A24C, `zboze2` #AD8B40, `klos` #DFC67C, `zdzblo` #94793C, `sloma` #CDB46E;
  - baszta `mur` #8B8880, `mur2` #76746F, `mur3` #9C978B, `gont` #4B4650, `gont2` #5C5058, `belka` #4A3A2E, `deska` #7B6550, `deska2` #8F7860;
  - strachy `worek` #AE9A78, `szew` #2A211C, `p_rdza` #7A4A3A, `p_granat` #414B5E, `p_mech` #5A6146, `p_wino` #5E3E48,
    `p_szary` #6E6A68, `p_latka` #94784C, `p_latka2` #7C848C, `kapelusz` #3A3034, `kapelusz2` #54443A (Fabric);
  - reszta `dynia` #D0702A, `dynia2` #B65A24, `lodyga` #5E6B38, `zelazo` #4A4C52, `pioro` #1D1E29, `pioro2` #2E3145, `dziob` #4A4640,
    `oko` #E8C24A, `kosc` #D8D0BA, `kosc2` #BDB49C.
- Neon: `ogien` #FFB35C (4 latarnie).
- Ścianki są jednostronne i zwrócone na zewnątrz (sprawdzone 150 000 promieni na GLB). `DoubleSided` warto włączyć tylko dla `zboze_*` i `blyskotki`
  (wnętrza kęp i koron z bliska).

## Wrony w modelu: decyzja właściciela
- 2026-11-01 właściciel kazał usunąć **ozdobne wrony z Kruczego Pola** (wisiały w powietrzu i uciekały; `Nature.inCrowField`,
  `tests/perches.spec`). Tu 9 wron to nieruchoma część modelu, każda siedzi łapami na konarze, kapeluszu, wozie albo murze.
- Dlatego są **osobnym obiektem `krucze_wrony`**: jeśli właściciel ich nie chce albo mylą się z potworami, pominąć ten jeden obiekt.

## Układ (Blender x, y, z; gra = x, z, −y)
- **Plac**: środek (0, −15), r 16, płasko i pusto (sprawdzone promieniami), poziom 0.1.
- **Wyjście**: prosta (0, −15) → brama między słupami (±10.2, −48.5), światło 16 studów → (0, −64). Pas |x| ≤ 7 wolny.
- **Skała z dębem**: środek (4, 31), r ~21, szczyt 14. Rampa szer. ~5: (−14.4, 19.5, 0) → (−5.5, 14.2, 2.6) → (4.2, 13.7, 5.2) →
  (12.2, 17.2, 7.8) → (16.9, 23.4, 10.4) → (17.6, 30, 13) → (14.9, 35.5, 14). Dziupla ze skarbem (3.5, 25.5), z 18–25, od strony placu.
- **Gniazda** (konar): (−15.8, 28.4, 41), (17.5, 29, 44), (−3.9, 31.1, 49), (12, 32.1, 56), (2.4, 30.9, 59), (8.7, 45.8, 47), (4.4, 17.8, 41);
  strącone na ziemi (−21, 9.5).
- **Baszta**: środek (−42, 15), r 9.2. Drzwi od placu (szer. ~4, wys. 8). Półka szer. ~4 okrąża ją raz w prawo: start (−44.9, 4.2, 0) →
  (−52.6, 12.2, 2.8) → (−49.7, 22.7, 5.7) → (−39.2, 25.3, 8.5) → (−31.9, 17.7, 11.3) → (−34.7, 7.7, 14.2) → wyłom (−44.6, 5.3, 17), dalej strop na 17.
- **Strachy**: (−17.5, −40.5), (18, −41) przy bramie, (41, −24) największy, (−41, −21.5), (36, 12). Płaszcz i słoma stoją na ziemi, rękawy
  opadają wzdłuż ciała (kształt dzwonu, nigdy T), głowa uniesiona, rozwidlony kij za plecami.
- **Pola**: prawe x 24…58, y −46…−3; lewe x −58…−24, y −46…−10. Wóz (27.5, −4), pług (−24.5, −20), żebra krowy (−25.5, −7).
- **Światła** (PointLight #FFA352, zasięg ~16): (−10.2, −48.5, 11.9), (10.2, −48.5, 12), (−31, 16.6, 3), (−45.2, 11.4, 19.9).

## Która mapa
- Nazwa „Krucze Pole” jest w dwóch miejscach. **Expowisko `meadows_crowfield` leży na mapie `meadows`** (Szepczące Łąki, prostokąt
  −180…260 × −330…40) i tam idzie ten model.
- Drugie to strefa krajobrazowa Doliny Młyńskiej (`zone.millvale.crowfield`, `Data/Lands/millvale`: zagroda (410, 80), mały strach
  (330, 170), ruina strażnicy (340, 552)), bez potworów. To od niej odchodzi droga 9, czyli **Nadmorski Trakt**. Model jej **nie rusza**:
  droga 5, 6 i 9, stodoła, `CrowField` i `Watchtower` z `Logic/LandGen` zostają bez zmian.
- `wagon_coast` (10 potworów w `meadows_crowfield`), kontrakty na bandytów i `side_mill` (Podpalacz) liczą zabicia po obszarze, więc działają dalej.

## Ustawienie w grze (mapa `meadows`)
- **at = { x = 6, z = −16 }, rot = 100** (front, Blender −Y, na zachód, lekko na południe: na leśną drogę nr 2 i miejsce przybycia).
  Punkt modelu (x, y) → mapa: X = 6 + 0.1736x + 0.9848y, Z = −16 + 0.9848x − 0.1736y.
  Plac (−8.8, −13.4), brama (−41.3, −7.7), wyjście (−57, −4.9), drzwi (0, −70) → (−62.9, −3.8), dąb (37.2, −17.4), baszta (13.5, −60).
- Prosta z placu przez bramę trafia w drogę 2 przy (−99, 2.5): 47 studów wolnej łąki od punktu drzwi. Dąb i turnie widać z drogi 2 i
  z Kupieckiego Traktu; gracz z `arrive` (−110, 24) patrzy niemal prosto w bramę.
- Sprawdzone skryptem (lune) na `Areas/meadows`, `MeadowsTerrain`, `MeadowsGen` i `WorldModels` (odległości od środka modelu):
  - krawędź modelu najbliżej drogi: 20 studów; potoki i jeziora poza obrysem;
  - najbliższe koła `avoid`: młyn (40, −150) r 32 w odległości 138, respawn (−60, −250) r 35 w 243;
  - **kotwica `mill_ruin`** (43, −142) w 131, poza modelem: spalony młyn, główny punkt orientacyjny Łąk, **zostaje**;
  - najbliższa grupa obszaru (−111, −139) w 170; brak NPC i kryjówek w promieniu 260; najbliższy inny model `merchant_waystation` 343.
- Propozycja wpisu w `Data/WorldModels`: `clear = 76`, `ground = { samples = {{0,−20},{−42,−30},{42,−30},{−40,30},{40,35}}, sink = 0 }`,
  `sites = { "crowOak" }`,
  `camp = { area = "meadows_crowfield", kind = "carrionCrow", plaza = {{0, −15, 16}}, gate = {0, −48}, door = {0, −70} }`.
- W `Data/Areas/meadows`: nowe `SITES.crowOak = { x = 6, z = −16, rot = 100 }`, koło `avoid` r **76**. `landmark` obszaru: zostawić młyn.
- W `Data/MeadowsGrounds.meadows_crowfield` dodać grupę obozową wron na placu:
  `camp = { kind = "carrionCrow", sizes = MID, at = "crowOak", dx = −14.8, dz = 2.6 }`. Grup własnych jest 6: jedna z nich staje się obozem,
  bandyci zostają w pozostałych (kontrakty i `side_mill` ich potrzebują).
- `tests/worldmodels.spec` liczy obozy: dopisać ten (+1). Większe koło może przelosować grupy: sprawdzić `tests/meadows.spec`, `tests/coast.spec`.

## Co zastępuje
- `replacesBuilds = { "WitheredField_3" }` (`MeadowsGen/Landmarks.fields`, działka (50, −55) 80 × 40 ze starym strachem w kształcie T, w obrysie modelu).
- `WitheredField_1` (−30, −110): zostaje, najbliższy róg 10 studów za krawędzią modelu. `WitheredField_2`, `WitheredField_4`, `BurntMill`,
  `AbandonedCart` (86, −98): zostają. Przy okazji warto zmienić w nich strachy (poprzeczka = kształt krzyża) na opadające rękawy.
- Drzewa kafli `Trees_0_-1`, `Trees_-1_-1`, `Trees_0_0` w promieniu 76 znikają same przez `clear`. Sceny `Grounds` (`sheaves`, `brokenFence`,
  `carcass`) mają omijać koło; `Ground_sheaves_meadows_crowfield_2` (54, −104) stoi poza nim.

## Teren
- Grunt pod modelem prawie płaski: 5.6–8.7, środek 6.9. Wystarczy pad: `{ x = 0, y = 0, rIn = 74, rOut = 88, h = 0, material = "Grass" }`.
  Narożniki przednie (±65, −65) wystają 18 studów poza rIn, tam są tylko płoty i małe skałki (schodzą 0.5–2 pod ziemię).
- Pad nie sięga płaskiego szczytu wzgórza młyna (tylko skraju jego stoku) ani dróg.
- **Otworów i wzgórz nie trzeba**: skała i turnie są w modelu, stoją na poziomie 0 i schodzą ~0.6–2 poniżej.
- Droga: pas `Ground` szer. 10 od drzwi (−62.9, −3.8) do drogi 2 przy (−99, 2.5), bez latarni na osi (`RoadLantern_12` (−101, 18) stoi z boku).

## Kolizje
- `ziemia`, `bruzdy`: płaskie, chodzi się po padzie; bez kolizji.
- Skała: walec r 14, wys. 14, rampa jako 6 pochylonych pudełek szer. 5.5 po punktach wyżej; zewnętrzna ściana klinami.
- Dąb: pień walec r 5, z 14…33; konary bez kolizji (nad głową), powalony konar pudełko 15 × 3 × 3.
- Turnie: po jednym walcu na turnię (`CRAGS` w `build.py`: x, y, r, wys.).
- Baszta: 11 pudełek muru (grubość 1.5, bok przy drzwiach wolny do z 9), półka jako 12 pochylonych pudełek szer. 4, strop pudełko z 17.
- Strachy: walec r 2.5–4, wys. jak model. Słupy bramy pudełka 4 × 4 × 9. Wóz pudełko 10 × 6 × 5. Płoty: niskie pudełka 4 wys. albo bez.
- Bez kolizji: zboże, trawy, pióra, kości, dynie małe, snopy, gniazda, błyskotki, wrony.

## Pomysły na zachowanie (opcjonalnie)
- Połysk (`sparkle`) nad gniazdami i dziuplą co kilka sekund; wrony-potwory zrywają się z placu stadem (PLAN §10).

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Krucze Pole v01 (Blender, 29 627 trójkątów, 27 obiektów, 131 × 127 st., wys. 76), montaż `v01_montaz.png`,
  czeka na kartę odbioru.
