# Wpisy do plików wspólnych: swiat.wiszacy-most v03 (2026-12-25, po ocenie 87)

- Wiszący odłamek (czapka blanki schowanej w iglicy, kąt 37°) usunięty.
- Ogień ma kilka języków różnej wysokości i polana, nie jest stożkiem.
- Mniej łańcuchów: został tylko główny, z większych i rzadszych ogniw; odciągi Pustkowi to kute pręty, poręcze to gładkie drążki,
  łańcuch na dnie przepaści usunięty.

31 883 trójkąty, 37 siatek (największa 3 140). Budować z `--teren teren_gra.txt`. Dane ustawienia bez zmian.
Rendery: `v02_gracz.jpg` (przed), `v03_gracz.jpg`, `v03_przed_po.jpg`.

---

# Wpisy do plików wspólnych: swiat.wiszacy-most v02

## v02 (2026-12-25, po krytyce 79 pkt)
Wady z krytyki: kolumny na ścianach przepaści leżały luzem, dno było puste. Cztery własne, z oczu gracza:
1. twarze na wieżach wyglądały jak z kreskówki, a tablica myta układała się w uśmiech;
2. proporczyki jak na festynie i dzwony pod trójnogami;
3. przyczółek Pustkowi bez rzeźby, oba tarasy z gołą ziemią;
4. skalna iglica była pustym placem w kropki, bez żadnych umocnień.

Zmiany:
- **Ściany:** po stronie Pustkowi pionowe słupy bazaltu wyrastają ze stoku stopniami, po stronie Boru są ławice łupku z mchem.
  Wszystko osadzone w prawdziwym terenie gry (`teren_gra.txt`, zrzut `world_audit` co 1 stud).
- **Dno:** strumień lawy z trzech pęknięć w ścianie, kościec olbrzymiego żmija w potoku, wrak pierwszego mostu (pień, filar,
  oparty pomost), głazy i łańcuch.
- **Liny i łańcuchy:** po stronie Boru kręcona lina, po stronie Pustkowi żelazny łańcuch, w połowie spięte klamrą. Poręcze tak samo.
- **Przyczółki:** cztery oblicza strażników (`warden`, rzeźba z `../rzezba.py`): dwa w pniach Boru, dwa z każdej strony iglic
  bazaltu, jedno z utrąconą połową hełmu. Kamienna droga na obu tarasach. Zamiast dzwonów rogi ostrzegawcze na kamiennych łożach.
- **Iglica:** bruk w dwóch kręgach, blanki, dwa filary bramy (na jednym ogień), kamienna wieżyczka strażnicza.
- **Pokład:** sześć desek pękniętych w środku (szpara ok. 2 studów, zawsze nad pniem nośnym, kolizja pod spodem pełna), łaty z desek
  i okuć. Nie da się wpaść.
- **Wyjście z dna:** drabina na iglicy (kąt 120°), od potoku do niskiego progu w blankach (3 study nad placem). Wcześniej z dna nie
  było wyjścia, chroniły tylko niewidzialne ściany. One zostają. Sprawdzone: z każdego miejsca dna w zrzucie da się dojść do drabiny.

Liczby: **31 964 trójkątów**, 37 siatek po scaleniu, największa 4 146 (`most_metal`); obrys 117 × 162, z −52…61.
Pokład, jego końce, wysokości, początek modelu i dane ustawienia bez zmian. Nowy kolor `kosc` #B7A98A (zastąpił `grzyb`),
`p_ziel` #2C4A40, `p_krem` #9C907A, `p_rdza` #7E3A26; `p_nieb` usunięty.
Światła: doszły ogień na filarze (10.6, −7, 7.2) i cztery żary lawy na dnie; ubyła latarnia na placu iglicy.
Kości, lawa i luźne deski na dnie są bez kolizji (poza czaszką). Lawa nie rani.
Kontrola luźnych części: `loose.py` na modelu z terenem gry, próg 0.06: żadnej grupy dalej niż 0.14 od reszty.

Niżej opis v01. W mocy zostają miejsce, przepaść i kolizje pokładu; opisy dzwonów, twarzy, proporców i dna już nie obowiązują.

---

# v01

Nie edytowałem plików wspólnych. Poniżej jest to, co trzeba dopisać przy wstawianiu do gry.

## Co to jest
Wielki most wiszący na skrócie Mroczny Bór → Spalone Pustkowia (`wiszacy_most`, poziom 45), z całych pni, desek i grubych
lin, nad prawdziwą przepaścią tej drogi. Od strony Boru liny trzymają dwie pochylone wieże z olbrzymich pni,
wyrzeźbione w brodatych strażników lasu. Od strony Pustkowi trzymają je dwie pochylone iglice bazaltu. Pokład jest szeroki
na 14 studów, po bokach ma trzy liny i siatkę. Deski zmieniają się po drodze z omszałych w szare i osmalone, proporce
z zielonych i niebieskich w rdzawe. W połowie drogi z potoku wyrasta skalna iglica: mały plac do walki przy pokładzie,
kamienne stopnie na punkt widokowy z ogniem strażniczym i trzy skalne igły.
Wokół: ciemne świerki, korzenie wchodzące w przepaść, mech i latarnie (Bór), bazaltowe kolumny, żar w szczelinach, zwęglone
drzewa i cierniste krzaki (Pustkowia). Niżej wisi zerwany stary most, a na półce leży rozbity wóz. Na tarasie Boru stoi
chata myta z tablicą. Po jednym dzwonie ostrzegawczym na każdym brzegu. Znaki na tablicach są wymyślone (most, monety,
fale). Bez krwi, bez symboli religijnych. Wieże nie mają poprzeczek, słupki poręczy kończą się na górnej linie, dzwony
wiszą pod trójnogami, a latarnie stoją na słupkach.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **29 816 trójkątów** (limit ~30 000; największy obiekt `liny` 4 618),
  13 obiektów `most_<element>` i sześcian 1 stud `world_hanging_bridge_01__ref` w początku sceny (znacznik, nie renderować).
  Każdy obiekt ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek = środek dołu:
  `poklad` 1604, `liny` 4618 (cięgna, wieszaki, poręcze, siatka, odciągi), `proporce` 320, `wieze_boru` 3020,
  `iglice_pustkowi` 1968, `iglica` 3228 (skała w środku, plac, punkt widokowy), `stary_most` 1480, `woz` 1336,
  `chata_myta` 2122, `dzwony` 1382 (z latarniami), `bor` 3012, `pustkowia` 3658, `skaly` 2068 (krawędzie i ściany przepaści).
- **Liczba siatek:** 38 materiałów, więc po scaleniu wg materiału (jak `spalony-brod`) 38 siatek; 125 slotów,
  jeśli obiekty zostają osobno. Scalać wg materiału. `proporce` i `liny` bez cienia (`shadowless`).
- Proponowana nazwa: `world_hanging_bridge_01` (Data/WorldModels).
- Kolory (`KitColors`): Bór `lupek` #5C6168, `lupek2` #4A5057, `lupek3` #72777D, `mech` #4E6B3A, `mech2` #3C5732, `kora`
  #43362B, `kora2` #58483A, `rzezba2` #7A6650, `igly` #24442F, `igly2` #203C2A, `igly3` #2F5239, `grzyb` #C9B793;
  Pustkowia `bazalt` #3E3D44, `bazalt2` #55535C, `bazalt3` #2C2B31, `popiol` #8E877F, `wegiel` #221D1B, `wegiel2` #3A312C,
  `ciern` #5E4B3C; most `deski_m` #5F6146, `deski` #75604A, `deski2` #64513F, `deski_p` #857A6D, `deski_w` #4A3D34, `belki`
  #3B2A1F, `drewno` #5A4636, `lina` #A8946C, `lina2` #7E6C4E; `dach` #343B47, `metal` #2C2C31 (chrop. 0.5, metal 0.5),
  `mosiadz` #B08A48 (chrop. 0.35, metal 0.7), proporce `p_ziel` #2F6A5E, `p_nieb` #3F5F8A, `p_krem` #CFC0A0, `p_rdza` #B0522E.
- Neon: `ogien` #FFB35C, `plomien` #FF8A2C, `zar` #FF5A14.
- Światła (PointLight), Blender (x, y, z) → gra (x, z, −y) przed obrotem:
  - latarnie #FFA857, zasięg ~16: (±14.7, −50.5, 5.9), (14.4, −72, 5.9), (−14.4, −75, 5.9), (14.4, 50, 5.9),
    (−14.6, 70, 5.9), plac iglicy (12.5, 11.1, 2.3), okno chaty (−23, −55.1, 6.4);
  - ogień strażniczy #FF8F42, zasięg ~24: (36.3, −1.8, 6.8); fx „fire” w tym samym punkcie;
  - żar #FF6B29, słaby, zasięg ~8: iglice (±10, 35, 3), szczeliny (−24, 43), (25, 44), (20.5, 67), (−26, 68), (33, 54) na z 1.6.

## Przepaść (zmierzona w `PassTerrain` / `RegionTerrain` / `PassGap`) i dopasowanie
- Droga przechodzi nad potokiem w punkcie **świat (649.96, −1744.01)**, `s` = 502.8, kierunek (0.981, 0.196): 11° na
  południe od wschodu. To początek modelu.
- Krawędzie: na osi drogi grunt jest pełny do y = −30 (45.1) i od y = +30 (45.3), a potem spada pod kątem ~68°. Przepaść ma
  **58–59 studów szerokości**, tafla potoku leży na −2.5, dno na −4.5, więc od drogi do wody jest 48 studów. Potok biegnie
  skosem: krawędzie leżą na y ≈ 0.14·x ± 29.6.
- z 0 modelu = **45.4 w świecie** = wysokość końców pokładu (`floor` 45…45.5 w punktach 6–8 + 0.1).
- **Pokład zgadza się z punktami drogi:** środek idzie po prostej punktów 6 → 7 → 8, przęsło y −31…31, zwis 3.6:
  `z = −3.6 · 4u(1−u)`, czyli ten sam wzór co `PassTerrain.deckAt`. Przy końcach −0.02, w środku 41.78 z danych wobec
  41.80 w modelu. Największe nachylenie to 13°. Na obu brzegach leżą jeszcze deski na ziemi do |y| ≈ 42.5.
- Obrys x −51.5…50.6, y −82…80 (**102 × 162 studów**), z −51.5…60.8. Wieże Boru z drzazgami ~56 i ~51, iglice Pustkowi do ~61.

## Gdzie postawić i co zastępuje
```lua
{
	id = "hanging_bridge", model = "world_hanging_bridge_01", map = "duskwood", role = "pass",
	way = { id = "wiszacy_most", river = true }, -- +Y wzdłuż drogi, do Pustkowi (rot 78.7)
	ground = { samples = { { 0, -44 }, { 0, 44 } }, sink = 0 },
	pads = {}, persistent = false,
	walk = 7, deck = 0.1,
	replaces = { folder = "Pass_wiszacy_most", names = { "BridgePlank", "BridgeTimber", "BridgeRope", "BridgePier" } },
}
```
- Zastępuje wygenerowany most z `PassTerrain.props` (`bridge`): deski `plank`, belki i słupki `timber`, liny `rope`, dwa filary
  `pier`. Niewidzialne poręcze `barrier` zostają, ale trzeba je zmienić (niżej). Ściany (`walls`) zostają.
- Zmiany w `Data/Terrain/Passes.luau` (`wiszacy_most`):
  - `bridge = { from = { 6, 0.564 }, to = { 7, 0.436 }, half = 7, sag = 3.6 }` (dziś `{ 6, 0.4 }`–`{ 7, 0.6 }`, 3.5, 1.6);
  - **`hollows` + `{ at = { 7, 0 }, half = 44, len = 34, flat = 58 }`** – konieczne. Dziś kanion przy moście ma dno szer.
    24 i ściany +50, więc wieże i tarasy modelu utonęłyby w skale. Po zmianie po obu stronach są płaskie tarasy (±44 przy
    krawędzi, zwężają się do drogi przy |y| ≈ 90), a ściany stoją za nimi.
  - Sprawdzone na kopii z tymi dwiema zmianami: `przelecze_gorne.spec` i `passterrain.spec` przechodzą. Pełnego zestawu
    testów nie uruchamiałem. Rendery używają tego właśnie terenu (`teren.txt`, siatka co 2.5 studa).
- Sąsiedztwo: poza obrysami miejsc obu map. Najbliżej: koło `avoid` w Pustkowiach 282, Gorące Źródło 374, Brama Krypty 350,
  kotwica `crypt_seal` 376 studów. NPC, odrodzenia i inne drogi dalej. Najbliższe modele: Klify Nietoperzy ~450,
  Spalony Bród ~560.
- `Data/WayDangers` (propozycja, liczby ustala `balansista`): elity na tarasy, dziś stoją przed kanionem i daleko za mostem:
  Bór `{ 6, 0.145 }` (y −61), Pustkowia `{ 7, 0.812 }` (y 58). Na plac iglicy pasuje mała grupa lub elita: `{ 7, 0 }`, `off = 18`.
  Spadające kamienie zostają w kanionie Pustkowi, poza modelem.

## Otwarte miejsca (sprawdzane przy budowie)
- Plac Boru: środek (0, −61), r 13. Plac Pustkowi: środek (0, 58), r 13. Plac iglicy: środek (18, 3.2), r 8.5, z −3.55.
- Prosta droga x ±7 jest wolna od y −80 do 80, do 7 studów nad pokładem. Spód cięgna jest najniżej 6.7 nad pokładem.
- Wejście na iglicę: przerwa we wschodniej poręczy, y −6…10. Stopnie wzdłuż południowego brzegu na z 2.6, punkt widokowy
  (34.7, −3), r 4.6.

## Teren i kolizje
- **Bez otworów** w terenie: przepaść już jest. Pod iglicą dno i potok zostają; stopa iglicy (~19 × 15) stoi w nurcie.
- Pokład (wzór jak `spalony-brod`: proste bloki, nie siatka): 8 pochylonych pudeł 14 × 7.75 × 0.6 z górą na łuku pokładu
  i dwa płaskie 14 × 12 przy |y| 31…43. Pęknięte deski przy poręczy (3 szt.) nie robią dziury w kolizji.
- **Niewidzialne poręcze:** `barrier` na x ±8.2, y −33…33, wys. 14. Wschodnią trzeba przerwać na y −6…10, inaczej zamknie
  iglicę (dziś `PassTerrain.props` robi ją w jednym kawałku i `przelecze_gorne.spec` oczekuje dokładnie dwóch).
- Iglica: walec r 12 z górą na −3.55 (plac), klin stopni od (20, −8) do (31, −4) z −3.55 → 2.6, walec r 4.5 z górą na 2.9
  (punkt widokowy), niewidzialny pierścień wys. 8 wokół placu i platformy poza wejściem.
- Krawędzie tarasów: słupki z liną są tylko ozdobą. Dać niewidzialną ścianę wzdłuż y = 0.14·x ± 31 dla |x| 9…44 albo
  powrót gracza po upadku; z dna przepaści nie ma wyjścia.
- Wieże i iglice: walec r 6 do wys. 25, wyżej bez kolizji. Chata: pudło 12 × 10 × 16. Dzwony: walec r 3. Kolumny bazaltu, pnie
  świerków (r 1) i większe głazy: pudła lub walce.
- Bez kolizji: liny, siatka, proporce, mech, paprocie, krzaki, żar, stary most, wóz, skały na ścianach.
- Ograniczenia widoku: ujęcia 1–3 mają ściany kanionu przycięte do 10 studów nad drogą, bo w grze (+50) zasłaniają widok
  z zewnątrz. Ujęcie 4 ma ściany prawdziwe.

## docs (PROGRESS / SESJE)
- 2026-12-23 swiat: Wiszący Most v01 (Blender, 29 816 trójkątów, 13 obiektów, obrys 102 × 162 st., przepaść 58 × 48 st.).
  Montaż `art/zespol/swiat/wiszacy-most/v01_montaz.png`.
