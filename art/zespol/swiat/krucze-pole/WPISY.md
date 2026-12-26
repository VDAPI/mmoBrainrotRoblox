# Wpisy: swiat.krucze-pole v03 (2026-12-26): spalone gospodarstwo na tarasach

**Dlaczego v03:** v02 było płaskie (312 × 252), z drobiazgami rozsianymi po równo, bez zamknięcia i bez miejsca dla Elity. v03 to zamknięte
miejsce z różnicami wysokości: **wąwóz drogi** między suchymi murkami, pod dwoma martwymi cierniami → **plac** ze starym klepiskiem z płyt;
tarasy 7–8 nad placem z niskim spalonym zbożem; na północy **stodoła ze złamanym grzbietem**, na południu na pagórku (11) **wypalony wiatrak
wieżowy** (jedno całe skrzydło, dwa ułamane, nigdy naprzeciw siebie); na wprost **czarny dąb** (87 nad polem) na rzeźbionej skale ze ścieżką do
dziupli; za przejściem **krąg Elity**: położone zboże, mur 8 i **ogromny strach na wróble** (ok. 50; ze słomy, desek i łachmanów, płaszcz z
piór, jedno ramię zwisa, drugie zgięte z sierpem) i trzy małe, które mu się kłaniają. Wrony: gniazda z jajami, pióra wielkości człowieka,
trójpalczaste ślady. Dziki: rozryta ziemia na końcach tarasów. Zbóje: zimne palenisko i szałas z desek stodoły za skałą.
Żadnych wron, krzyży ani rzeczy wiszących. Zadanie „Spalony młyn” zostaje przy osobnym spalonym koźlaku generatora (`Logic/LandCrows`).

## Pliki i kolejność
1. `build_v03.py` → `v03.glb`, `v03_teren.json` (teren co 4 studia, tuż pod glebą modelu), `v03_kolizja.json` (bryły, ścieżka na skałę,
   latarnie, koła `keep`). Bierze narzędzia z `build.py` i `build_v02.py` (nie kasować), dawny teren z `v02_teren.json`.
2. `teren_do_gry.py` → `src/shared/Data/Lands/CrowGround.luau` i `keep` w `Data/WorldModels`.
3. `tools/kit/world_models.py … world_crow_field_01 world_crow_field_grain_01` → oba GLB w `do_importu` i dane.

- **Trzeba zaimportować oba pliki jeszcze raz** (`world_crow_field_01.glb`, `world_crow_field_grain_01.glb`).
- Trójkąty: 28 348 + 4 951 = 33 299 (v02: 27 619 + 17 216 = 44 835). Model zboża jest ponad trzy razy mniejszy i nadal potrzebny:
  spalone źdźbła do 1,9, bruzdy, położone zboże kręgu, sucha trawa; nic już nie jest w nim pomijane (`leave`) ani zakopane.
- Początek i układ jak w v02. Obrys ok. 266 × 241 × 87.
- Pióra, źdźbła i blaszki to pojedyncze arkusze: obie strony rysuje `tools/studio/sort_imports.luau`.
- Koła: plac 24 → 26, Elita 20 → 25, dziki 13/14 → 14/15, zbóje 11 → 13; wejście 24, plac do Elity 32.
- Elita przeniesiona z (−66, 78) do kręgu (58, −50), dziki z (50, −46) na jej dawne miejsce.

# Wpisy do plików wspólnych: swiat.krucze-pole v02

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Dom wron padlinożernych na Kruczym
Polu (`meadows_crowfield`, 8–12: wrony, dziki, trochę bandytów).

**Dlaczego v02:** właściciel ocenił v01 na 25/100: „pole wokol moze byc badziej rozproszone + wieksze”. v02 to krajobraz, nie
zestaw: 13 osobnych, nieregularnych pól na ok. 280 × 225 studach (v01: 131 × 127), rozrzuconych po łące po obu stronach drogi,
każde o innym kształcie i stanie; między nimi ścieżki, rowy, żywopłoty, martwe drzewa, kamienie i płoty. Pola nie kończą się
linią: łany rzedną do pojedynczych źdźbeł, a gleba schodzi pod darń. Całość leży na prawdziwym terenie gry.
Opis v01: commit 7da105a0; pliki `v01*` i `build.py` zostają (v02 bierze z `build.py` dąb, skałę, basztę i narzędzia).

Na renderach tylko dla skali, **poza GLB**: ludzie, wrony (potwory), sosny, góry, trawa, droga i ciemny pień spalonego młyna.
**W modelu nie ma żadnych wron** (decyzja z 2026-11-01), są pióra i gniazda. Bez krwi, kości, krzyży i rzeczy wiszących.

## Pliki
- `v02.glb`, `v02_1..4.png`, `v02_montaz.png`, `build_v02.py`, `montage_v02.py`.
- `v02_teren.json`: wysokości, drogi i woda mapy co 6 studów, zrzut z kodu gry (`v02_teren.luau`, lune, main 8870f9ee).
  Jeśli teren Łąk się zmieni w tym miejscu, zrobić zrzut i zbudować od nowa.

## Kit / import
- **44 835 trójkątów** (limit tego modelu 45 000), 47 obiektów `krucze_<element>`, największy 3 573, + sześcian 1 stud
  `world_crow_field_01__ref` w początku sceny (nie renderować). Y w górę, 1 j. = 1 stud, materiały: kolor + chropowatość.
  - zboże stojące `zboze_a` 3573, `zboze_f` 1768, `zboze_g` 2040, `zboze_j` 1450, `zboze_l` 628, `zboze_m` 992; położone i stratowane
    `zboze_b` 1577, `zboze_h` 1475; ścierniska `pole_c` 936, `pole_i` 279; zalane `pole_d` 417 + `woda` 130; chwasty `pole_e` 631, `pole_k` 310;
  - ziemia: `gleba_wschod` 2114, `gleba_zachod` 1639, `bruzdy_wschod` 672, `bruzdy_zachod` 508, `sciezki` 976, `rowy` 492;
  - dąb ze skałą: `dab_pien` 949, `dab_konary` 574, `dab_galezie` 1820, `skala_dab` 966, `gniazda` 1436, `blyskotki` 812, `skalki` 432;
  - `stodola` 1060 (zawalona), `wieza_mur` 978, `wieza_polka` 588, `wieza_dach` 450, `wieza_gruz` 380 (przechylona baszta), `woz` 620, `dynie` 308;
  - `strachy_zachod` 2062 (6), `strachy_wschod` 1284 (4), `stogi` 1741 (9 stogów, snopki), `plug` 326, `slupy` 216, `latarnie` 378, `ploty` 1020;
  - `drzewa` 1098 (9 martwych), `zywoploty` 772, `kamienie` 662, `trawy_wschod` 542, `trawy_zachod` 598, `piora` 156.
- Proponowana nazwa: `world_crow_field_01`, rola `camp`.
- Obrys pól i rekwizytów: ok. 280 × 225; z zanikającym skrajem darni x −159…154, y −123…129. Wysokość 75 (czubek dębu), największy strach ~20.
- `DoubleSided` włączyć dla `zboze_*`, `pole_*`, `trawy_*`, `rowy`, `blyskotki` (pojedyncze źdźbła). Reszta: normalne na zewnątrz (sprawdzone).
- Cienie (`CastShadow`) wyłączyć dla `zboze_*`, `pole_*`, `trawy_*`, `gleba_*`, `bruzdy_*`, `sciezki`, `woda`: dużo źdźbeł, tańszy render.
- Kolory (do `KitColors`, ta sama nazwa = ten sam kolor; zmienione względem v01: `zboze`, `zboze2`, `klos`, `zdzblo`): `klejnot` #3FA7B8, `klejnot2` #B2405A, `srebro` #C3CAD4, `zloto` #E0A93A, `gleba` #6A5743, `gleba2` #5C4B3B, `gleba3` #786450, `podloze` #8B7547, `podloze2` #7B673F, `sciern` #B49A5E, `kora` #6A635E, `kora2` #565050, `drzazga` #B59B78, `kora3` #7E766F, `dziupla` #120E10, `dynia` #D0702A, `dynia2` #B65A24, `lodyga` #5E6B38, `bloto` #4A4038, `obrzeze` #7E7D4C, `skraj` #66754A, `jajo` #7FA39A, `patyk` #5C4A3B, `patyk2` #7A6450, `patyk3` #44372E, `skala` #6C7077, `skala2` #595D66, `skala3` #80838A, `ogien` #FFB35C, `zelazo` #4A4C52, `pioro` #1D1E29, `pioro2` #2E3145, `belka` #4A3A2E, `deska` #7B6550, `deska2` #8F7860, `zdzblo` #8A7549, `klos` #D8BF7E, `zboze` #BF9D52, `zboze2` #A08346, `zwiedle` #8E8160, `chwast` #5F6E3E, `chwast2` #73743F, `oset` #7B5C7C, `trzcina` #8B8450, `woda` #37434A, `darn` #7C7F45, `darn2` #92894A, `ziemia` #75634E, `ziemia3` #7C6A53, `mur` #8B8880, `mur2` #76746F, `mur3` #9C978B, `sloma` #CDB46E, `strzecha` #776A4C, `strzecha2` #655A42, `strzecha3` #877753, `kapelusz` #3A3034, `kapelusz2` #54443A, `p_latka` #94784C, `p_latka2` #7C848C, `p_mech` #5A6146, `p_rdza` #7A4A3A, `p_szary` #6E6A68, `p_wino` #5E3E48, `szew` #2A211C, `worek` #AE9A78, `p_granat` #414B5E, `gont` #4B4650, `gont2` #5C5058, `ziemia2` #6D5B47, `zywoplot` #46563A, `zywoplot2` #56603C, `zywoplot3` #6A5E40.
- Materiały: zboże, słoma, trawy, `skraj`, `obrzeze` Grass; gleba, `podloze*`, `ziemia*` Ground; `bloto` Mud; skały i mury Slate; deski, belki,
  kora Wood; strzecha Grass; ubrania, `worek` Fabric; `zloto`, `srebro`, `zelazo` Metal; `klejnot*` Glass; `woda` Glass lub SmoothPlastic. Neon: `ogien`.

## Ustawienie w grze (mapa `meadows`)
- **at = { x = 6, z = −16 }, rot = 180, wysokość y = 6.92** (stała: grunt gry w początku modelu). Punkt modelu (x, y) → mapa
  **X = 6 + x, Z = −16 − y** (`ModelFrame.point`). Każdy kawałek stoi już na swojej wysokości gruntu, więc nie używać `samples` ani obrotu.
- `ground = { y = 6.92 }`; `WorldModelWriter` ma postawić całość jako jeden model, bez dosuwania części do ziemi.
- **Otwarte miejsca** (model x, y, r → mapa), sprawdzone promieniami, bez przeszkód; ścieżki też wolne:

| miejsce | model | mapa | r | dla |
|---|---|---|---|---|
| wielki majdan pod dębem | (−30, 4) | (−24, −20) | 22 | obóz wron |
| ściernisko ze stogami | (50, −46) | (56, 30) | 14 | wrony albo dziki |
| polana za dębem | (78, 47) | (84, −63) | 13 | bandyci |
| koniec północnej ścieżki | (−66, 77) | (−60, −93) | 11 | dziki |
| przy rowie | (−80, −80) | (−74, 64) | 10 | mała grupa |

- Przez łany da się swobodnie przejść, źdźbła bez kolizji.
- **Prosta majdan → słupy → droga 2:** (−30, 4) → (−89, −1) → (−106, −2), na mapie (−24, −20) → (−83, −15) → (−100, −14); szer. 8, pusta.
- Ścieżki: na południe do baszty (−22, −12) → (3, −70), na wschód do stodoły (−9, −37) → (80, −51), wzdłuż zalanego pola
  (54, −35) → (78, 44), na północ (−40, 22) → (−66, 76).
- Propozycja wpisu w `Data/WorldModels`: `camp = { area = "meadows_crowfield", kind = "carrionCrow", plaza = {{−30, 4, 22}, {50, −46, 14}, {78, 47, 13},
  {−66, 77, 11}}, gate = {−89, −1}, door = {−104, −2} }`, `sites = { "crowOak" }`.
- **`clear`**: jedno koło nie pasuje do takiego kształtu (r 130 sięga młyna i dróg). Lepiej kilka: (6, −16) r 85, (56, 40) r 75, (100, −60) r 55,
  (−50, −90) r 45, (−40, 60) r 50, (−125, −20) r 30. Dziś `clear` to jedna liczba, więc potrzebna mała zmiana w `Logic/WorldModels.clearings`.
  W obrysie rosną teraz tylko 2 drzewa: (−128, −114) i (−74, −65).
- Koła `avoid` w `Data/Areas/meadows` tylko na bryły, żeby zwykłe grupy mogły stać na polach: dąb (34, −42) r 28, baszta (8, 68) r 14,
  stodoła (110, 42) r 19, zalane pole (114, −20) r 24.

### Sprawdzone na terenie gry
- Droga 2 (na zachodzie) przechodzi między polami, nic na niej nie stoi. Dwa pola leżą po jej drugiej stronie: (−126, −18) i (−122, −78).
- `arrive` (−110, 24) i 15 studów wokół: wolne. `RoadLantern_12` (−101, 18) zostaje. Potok na południu ma ok. 45 studów od najbliższego pola.
- Młyn (40, −150), jego koło r 32, kotwica `mill_ruin` (43, −142): poza polami. Pole `zboze_m` (32, −98) wchodzi tylko na stok pod wzgórzem.
- W obrysie nie ma NPC, legowisk ani innych modeli. Różnica wysokości pod polami: −2.8…+3.9 względem początku modelu.
- **Decyzja do podjęcia:** obszar `meadows_crowfield` kończy się na Z = 40, a pola sięgają Z ≈ 100. Proponuję `rect = { −180, −330, 260, 105 }`
  (między Z 40 a 120 nie ma innego obszaru dla X < 260), żeby zabicia na południowych polach liczyły się do zadań i kontraktów.
  Bez tego miejsce (−74, 64) jest poza obszarem, a pozostałe cztery są w środku.

## Co zastępuje
- `replacesBuilds = { "WitheredField_1", "WitheredField_3" }` (`MeadowsGen/Landmarks`, stare prostokątne pola w obrysie modelu).
- Zostają: `WitheredField_2`, `WitheredField_4`, `BurntMill`, `AbandonedCart` (86, −98; w `zboze_g` zostawiona luka r 9), latarnie drogi.
- `Ground_sheaves_meadows_crowfield_2` (54, −104) stoi na skraju `zboze_m`: usunąć albo zostawić, nie zasłania niczego. Nowe sceny `Grounds` mają
  omijać koła `clear`.
- Doliny Młyńskiej (`zone.millvale.crowfield`, `CrowField` w `Logic/LandGen`) model nie rusza.

## Teren
- **Wyrównań, otworów i wzgórz nie trzeba.** Warto namalować teren pod polami: Ground pod `gleba_*` i ścieżkami, Mud pod `pole_d` i rowami,
  żeby trawa terenu nie wyrastała przez glebę (gleba leży 0.1–0.2 nad gruntem; wokseli nie sprawdzałem w Studio).
- Jeśli po wstawieniu trawa przebija glebę: podnieść cały model o 0.15 albo pominąć `gleba_*` i zostawić sam namalowany teren.
- Opcjonalnie rowy: obniżyć teren o 1 wzdłuż `DITCHES` z `build_v02.py`. Bez tego działają jako płytkie rowy między wałkami.

## Kolizje
- Bez kolizji: całe `zboze_*`, `pole_*`, `trawy_*`, `gleba_*`, `bruzdy_*`, `sciezki`, `rowy`, `woda`, `piora`, `gniazda`, `blyskotki`, `dab_konary`, `dab_galezie`.
- Skała: walec (28, 26) r 14, wys. 14, z rampą jak w v01. Układ v01 (dąb, skała, rampa) jest obrócony o −69° wokół środka skały: punkt v01 (4, 31) → (28, 26).
  Pień: walec r 5, z 14…33.
- Baszta: środek (2, −84), skala 0.92, przechylona ok. 8°. Mur jako walec r 9, wys. 22. **Półka jest skośna, więc nie traktować jej jako drogi na górę.**
- Stodoła: (104, −58), obrót 200°, 3 pudełka: szczyt 1 × 19 × 15 i dwa pochylone dachy. Do środka się nie wchodzi.
- Strachy: walec r 0.4 × skala (sam słup). Stogi: walec o promieniu z `HAY`. Skałki: walce. Pnie drzew: walec r 1.5. Słupy: pudełka 3.4 × 3.4 × 7.
- Wóz: pudełko 10 × 6 × 4. Płoty i żywopłoty: bez kolizji albo niskie pudełka, żeby potwory się nie zacinały. Kamienie poniżej 1.5: bez kolizji.
- Światła (PointLight #FFA352, zasięg ~14), model x, y, z: słup (−87.8, 8.1, 8.6), (−52, 26, 4.1), (66, 40, 3.6), (87, −61.5, 4.5), baszta (−6.5, −90, 1.4) i (3.3, −82.4, 18.2).

## docs (PROGRESS / SESJE)
- 2026-12-23 swiat: Krucze Pole v02 po ocenie 25/100 (za małe i zbyt zwarte pole): 13 rozrzuconych pól na ok. 280 × 225 st., 44 835 trójkątów,
  montaż `v02_montaz.png`, czeka na kartę odbioru.
