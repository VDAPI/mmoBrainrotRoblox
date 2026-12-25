# Wpisy do plików wspólnych: swiat.kuznia-lawy v02 (2026-12-25)

Nowy projekt w tym samym układzie co v01: ten sam początek, zwrot, wysokość gruntu, droga, kanał lawy, most, plac i miejsce
Elity. Pliki `v01*` zostają obok, opis v01 jest niżej.

## Co opowiada miejsce
Krasnoludowie zbroili tu kamiennego kolosa. Znakiem kuźni jest twarz kowala (brwi, świecące oczy, wąsy, pleciona broda): wraca na
pylonach bramy, wieżach, śluzie, tyglu i toporze.
- **Wejście:** dwa pylony z twarzą, świecącą szczeliną, brązowymi obręczami i misą ognia, mur po bokach. Nic nad drogą.
- **Dziedziniec:** bruk w kręgach, w środku kowadło odlane w brązie, dookoła rowek z żarem między brązowymi obręczami.
- **Kuźnia:** otwarty plac zamiast hali. Wielkie kowadło z rozgrzaną klingą na tle Wielkiego Pieca: głowy kowala wielkości domu,
  z ogniem w ustach i kominem na hełmie. Po bokach olbrzymie miechy, łańcuchy od pieca do wież, dach wschodni spalony.
- **Tył pieca** (od strony drogi z północy): rozżarzone pęknięcia, okna, drzwi żużlowe z rynną i świeżą hałdą.
- **Miejsce Elity:** żelazna odlewnia, siedem świecących szczelin i krąg żaru; od wschodu i południa opływa ją rynna z tygla, za nią
  łańcuchy na słupkach oraz hełm, topór i klinga kolosa. Od strony placu i drogi otwarte. Tarcza stoi przy zachodnim murze.
- **Kolos** na kołysce: hełm z twarzą, palenisko w piersi, łuskowy naramiennik po jednej stronie, ręka i noga czekają obok.
- Dwie skrzynie formierskie (głowica topora, sztaby), wieża śluzy z kołem zasuwy, sztolnia, dwa wózki, hałdy, węglarnia, skład wzorów.

## Pliki
- `build.py` (`--shots 1234 --samples 24`, `--no-render`), `v02.glb`, `v02_1..4.png`, `montage.py`, `v02_montaz.png`, `stats.txt`.
- 31 741 trójkątów, 25 obiektów `kuznia_<element>` (największy ok. 3 tys.), znacznik `world_lava_forge_01__ref`.
  Plik do gry: 42 siatki po materiałach, największa 4 126 (przed bieżnikami buta kolosa).
- Obrys x −67,9…77,8; y −74,0…80,6; wys. 57 (komin), dym do 72; lawa −2,0; dno −4,8.
- Nowe materiały: `stal` #7C8088 (Metal), `popiol` #7A6756 (Slate). Skóra miechów jaśniejsza.
- Kolizje: `SOLIDS` w `build.py` (`build_scene()`), czyta je `tools/kit/world_models.py`.

## Zmiany w danych miejsca (osobny commit „wiring”)
- `fill` usunięte (stopień wschodniego podwyższenia nie istnieje).
- `camp.door` z (0, −66) na (0, −78): przed pylonami, nie między nimi. Reszta (`at`, `rot`, `scale`, `sink`, `holes`, plac, Elita,
  brama) bez zmian.
- Ozdoby siedzib (`Dressing.luau`): trzy elementy kuźni usunięte, model ma własne (83 → 80 elementów, 26 → 25 miejsc).

## Miary (świat, `tools/world_room.py`, `tools/swiat/styk_z_terenem.py`)
| | v01 | v02 |
| --- | --- | --- |
| największe wolne koło | 27,5 | 31,0 |
| plac, wolny promień | 26,2 | 28,2 |
| miejsce Elity, wolny promień | 19,0 | 18,7 |
| wejście, szerokość | 16 | 18 |
| posadzka pod terenem | 0 (830 przy dawnym `sink` 0,3) | 0 |

## Kontrola treści
- Bez krzyży: okna i szczeliny bez poprzeczek, klinga bez jelca, hełm bez pasa przez nosal, koło zasuwy i drzwi serca kolosa mają pięć
  szprych, sztaby w formie zasila rynienka z boku. Bez dźwigów i belek nad głową; tygiel wisi na osi w połowie filarów.

---
# Opis v01 (historia)

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu
duża (lekcja z obozów: małe 22–32, duże 100).

## Co to jest
Kuźnia przy Lawie: prastara kuźnia krasnoludów zbudowana nad kamiennym kanałem lawy (Ognista Żyła), dziś opanowana
przez golemy ognia i stwory popiołu. Na północ od kanału monumentalna hala kuźni na cokole (bazaltowe mury,
krasnoludzkie pilastry, brama z kroksztynami, brązowy znak kowadła, okrągły świecący wywietrznik), wschodnia połowa
dachu spalona do zwęglonych krokwi, trzy kominy z dymem. W środku ogromne kowadło na schodkowym podeście z rozżarzonym
prętem, wielkie palenisko pod kamiennym okapem, olbrzymi miech, koryto do hartowania, sztaby, wielki młot, łańcuchy.
Kanał (10 st. szer.) przecina miejsce ze wschodu na zachód; na wschodzie zasila go wieża śluzy (zbiornik lawy na
szczycie, wylew lawy spod brązowej zasuwy). Z wieży kamienna rynna niesie lawę do kadzi przy suwnicy-pomoście tygla:
brązowo-żelazny tygiel przechylony między dwoma filarami czopowymi (oś w połowie wysokości, **nic nad tyglem, nic nie
wisi**), z kołem zębatym, leje lawę do kamiennej rynny, która rozprowadza ją do trzech form odlewniczych (sztaby,
pręty-palce golema, tarcza naramiennika). Szeroki kamienny most prowadzi z dziedzińca na ganek hali. Na zachód od
dziedzińca kolosalny tors golema z kamienia i żelaza leży odchylony na drewnianej kołysce roboczej, przykuty
łańcuchami, nieaktywny (ciemne rowki run, ledwie tlący się rdzeń i oczy); obok na klockach jego lewe ramię z pięścią
i noga. Na południowym wschodzie wózki z rudą na torach od krasnoludzkiej sztolni do hałdy żużlu (jeden wywrócony);
hałdy żużlu i obsydianu; rozbite mury warsztatów na SW i NW; brukowany dziedziniec z brązowym pierścieniem w posadzce
zostaje pusty pod potwory.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **19 980 trójkątów** (limit ~30 000; każda siatka < 5 000),
  16 obiektów `kuznia_<element>` + sześcian 1 stud `world_lava_forge_01__ref` w początku sceny (znacznik do
  ustawienia, nie renderować). Każdy obiekt ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur),
  początek obiektu = środek dołu:
  `dziedziniec` 2768 (posadzka, pierścień, droga, krawężniki, 2 pylony z ogniem), `kowadlo` 2240 (wnętrze hali:
  kowadło, palenisko z okapem, miech, koryto, sztaby, młot, łańcuchy), `kanal` 2084 (koryto, lawa, kra, obsydian,
  jaz zachodni), `golem` 1948, `tory` 1898 (tory, 3 wózki, odbojnica), `hala` 1788 (cokół, ganek, mury, brama,
  okna, gruz), `ruiny` 1314 (warsztaty SW i NW, mury południowe, 2 pylony przy bramie hali), `dym` 1008,
  `most` 1002, `tygiel` 900, `formy` 840, `zuzel` 788, `sluza` 566 (wieża śluzy, rynna do kadzi), `dach` 324,
  `sztolnia` 308, `kominy` 204.
- Proponowana nazwa: `world_lava_forge_01` (Data/WorldModels), id `lava_forge`, rola `camp`, mapa `ashen`.
- Układ (Blender (x, y, z) → gra (x, z, −y)): początek = środek dziedzińca na poziomie terenu. Obrys modelu
  x −67.9…77.6, y −67.7…73.0 (gra: z −73…67.7) = **146 × 141 studów** (bez skał tła i dymu ok. 136 × 140),
  wys. 31.4 (kalenica), 50 (komin), dym do 77; lawa na −2.0, dno kanału −4.4.
  Strefy (Blender x, y): dziedziniec elipsa środek (0, −12) półosie 28 × 24; droga od południa x −5…5, y −68…−36;
  kanał x −66…62, y 13…23; most x −7.5…7.5, y 3.5…25.4; hala x −30…30, y 32…70 (podłoga 1.8, brama x −9…9,
  wys. 15–17); wieża śluzy x 62…69, y 6…30; pomost tygla x 31…58, y −7…10 (góra 3.0, schody od zachodu);
  formy x 29…42, y −9…−29; golem (−44, −14); ramię (−29, −34); noga (−55, −38); sztolnia (64, −36);
  tory (64, −36) → (24, −58); warsztaty SW x −62…−40, y −60…−44 i NW x −62…−40, y 36…62.
- **Otwarte pole pod spawn** (celowo puste): cały dziedziniec poza pierścieniem (ok. 56 × 48 st.), pas między
  golemem a kanałem x −64…−30, y −4…10 (poza hałdą (−54, 4)), plac przed sztolnią x 30…60, y −46…−30.
- **Teren**: kanał jest zamodelowany poniżej 0 (lawa −2.0, dno −4.4). Teren-kompozytor musi zostawić otwór w pasie
  x −67…62.5, y 10.4…25.6 (gra: z −25.6…−10.4) albo obniżyć tam teren poniżej −4.5. `holes` w WorldModels to
  elipsy, więc albo łańcuch elips ry ≈ 7.6 co ~12 st. wzdłuż osi y = 18, albo nowy typ otworu prostokątnego.
  Reszta stoi na płaskim 0; hala na własnym cokole 1.8.
- Kolory (nowe do `KitColors`, nazwy jak sloty): bazalt `bazalt` #2E2C31, `bazalt2` #3B383E, `bazalt3` #4A464C;
  posadzka `plyty` #57514D, `plyty2` #4B4643, `fuga` #1E1B1C; kamień krasnoludzki `kamien_k` #6E655C,
  `kamien_k2` #5A524B; dach `dach` #34303A, `dach2` #2A2730; metal `braz` #A0703A, `braz2` #7A532C, `rdza` #7A4A32,
  `rdza2` #5C3A2A, `zelazo` #38353A; żużel `zuzel` #3A3330, `zuzel2` #4E4440; obsydian `obsydian` #1A1620,
  `obsydian2` #2C2438 (chrop. 0.15–0.2); ruda `ruda` #6E5A4E, `ruda2` #A86A3A; `wegiel` #1E1A19; drewno `drewno`
  #5A4434, `belki` #33261E (zwęglone); skóra miecha `skora` #6A4632, `skora2` #52372A; golem `golem` #6E6A64,
  `golem2` #585550, `golem_m` #46494F, `runa_c` #2A2422; `czern` #120F10, `olej` #16141A; dym `dym` #4A4448,
  `dym2` #5C5458.
- Materiały Roblox (propozycja): bazalt, posadzka, kamień → Basalt / Slate; `kamien_k*` → Limestone lub Slate;
  `dach*` → Slate; `braz*` → Metal; `rdza*`, `zelazo`, `golem_m` → CorrodedMetal; `drewno`, `belki` → Wood;
  `skora*` → Fabric; `golem*` → Rock; `obsydian*` → Glass (Transparency 0) albo SmoothPlastic, Reflectance 0.1;
  `zuzel*` → Basalt; `dym*` → SmoothPlastic, Transparency 0.35, CastShadow off.
- Neon: `lawa` #FF4E0C, `lawa2` #FF8A22 (strugi, wylew, struga z tygla), `zar` #FF4E12 (palenisko, pręt na
  kowadle, szczyty kominów, misy ognia), `zar_c` #A8340E (pęknięcia w posadzce, rdzeń i oczy golema, tlące się
  grudy żużlu — słabe), `okno` #FFB35C (okna hali, wywietrznik), `ogien` #FFB35C / `plomien` #FF8A2A (płomienie mis).
  Lawa w kanale może dostać tag `lava` (pulsujący kolor, Lava.luau), jeśli to jedna płyta.
- Światła (PointLight, Blender x, y, z): misy ognia ciepłe #FF9A4C zasięg ~16: (±8, −38, 6.6), (±8.9, 8.4, 6.0),
  (±12.5, 27.8, 7.8), (60, −42, 5.6); wnętrze hali #FF7333 zasięg ~20: palenisko (0, 60, 7.8), kowadło
  (0, 44.5, 13.1), przy bramie (0, 38, 12); tygiel (46, −3, 7); formy (34, −11.5/−18.5/−25.5, 3) słabe; szczyty
  kominów (0, 67, 51), (±19, 68, 41) słabe. Kanał: 4 światła lawy #FF6A26 na (−48/−16/16/48, 18, 0) albo wspólny
  system świateł lawy (co ~40 st., RegionLightController).

## Proponowane miejsce
- Spalone Pustkowia, **Pola Golemów** (`ashen_golemfields`, 52–60, golemy ognia i chochliki): na **niższej
  Ognistej Żyle** (`Data/Terrain/ashen` rivers `fireVeinLow`, punkty (24, 266) → (−150, 298), szer. 9–10, czyli
  tyle co kanał modelu) przy obecnym moście `lavaBridge` (−60, 281, `Data/Areas/ashen` SITES). Propozycja:
  `at = { x = -60, z = 299 }` (kanał modelu na z ≈ 281), `rot` ok. 11° tak, by oś kanału szła za rzeką; dziedziniec
  i droga od południa (strona Spalonych Ruin, `ruinsGate`), hala na północ w stronę pól golemów.
- `replacesBuilds = { "lavaBridge" }` (most modelu zastępuje proceduralny most z Logic/AshenGen; droga do ruin idzie
  przez most modelu, x = 0). W pobliżu zostają bez zmian: `colossus` (Śpiący Kolos, −150, 150), golemy-posągi
  `StoneGolem_i`, `crater` / `lavafall`, `impChimneys` (Logic/AshenGen/Lava.luau). Kuźnia orków `orcForge`
  (Warcamp) i brama Głębokiej Kuźni `forgeGate` to inne miejsca — nie dotykam.
- Grupa obozu (`camp`, współrzędne Blendera jak w `dead_oasis`): obszar `ashen_golemfields`, rodzaj `fireGolem`
  (+ `fireImp`); `plaza = { { 0, -12, 20 } }` (dziedziniec), `gate = { 0, -40 }` (wylot drogi), `door = { 0, -66 }`.

## Kolizje / rozgrywka
- Proste pudełka kolizji: mury hali (front z otworem bramy x −9…9 do wys. 15), cokół i ganek (wchodzi się z mostu
  albo bocznymi stopniami), kowadło (pudło 18 × 6 × 10 na podeście), palenisko z okapem, miech, koryto, wieża śluzy,
  filary tygla i sam tygiel, pomost tygla (schody od zachodu), formy (płyty 1.1 wys., chodzi się po nich), rynna
  (niski murek), tors golema (pudło ok. 12 × 20 × 18, pochylone) z kołyską, ramię, noga, mury warsztatów, wózki,
  skały za wieżą i sztolnią, hałdy żużlu (niskie kopce).
- Kanał: brzegi mają kamienną krawędź 0.7 wys.; lawa w kanale (−2.0) = strefa obrażeń/natychmiastowej śmierci
  jak lawa terenu; most i ganek to jedyna droga na północ w obrębie modelu (wieża śluzy zamyka wschód).
- Bez kolizji: dym, płomienie, strugi lawy z tygla i wylewu, kra, pęknięcia w posadzce, łańcuchy, drobne odłamki,
  obsydian drobny, ruda w wózkach, krokwie spalonego dachu (lub tylko kolizja ścian — dach można przeskoczyć).
- Wnętrze hali jest otwarte (brama 18 × 13), da się wejść; tył hali zamknięty, wschodnia ściana z tyłu rozbita
  (gruz na zewnątrz można przeskoczyć).

## Kontrola treści
- Bez krwi i gore. Brak prawdziwych symboli religijnych: okna to gładkie świecące szczeliny bez szczebli, emblemat
  nad bramą to sylwetka kowadła, pierścień w posadzce to dwa koła z 12 kreskami (podłoga odlewni), runy na golemie to
  ciemne jodełki. Krokwie spalonego dachu idą tylko w jedną stronę od kalenicy (bez płatwi w poprzek, więc bez
  krzyży). Tygiel: dwa filary i oś w połowie wysokości, bez belki nad nim, nic nie wisi — **nie wygląda jak
  szubienica**; brak dźwigów i wciągarek; misy ognia stoją na słupach (bez ramion). Łańcuchy tylko jako zwisy między
  dwoma punktami (barki golema → pierścienie w ziemi, ściany → okap).
- Z góry most przecina kanał jak zwykły most nad rzeką (droga N–S, kanał W–E); w kamerze gry tego nie widać.

## Pliki
- `build.py` (bpy 5.3, `/tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234]`,
  Cycles, 1 wątek), `montage.py` (`python3 montage.py v01`), `stats.txt`, `v01.glb`, rendery `v01_1.png` (3/4 z
  góry), `v01_2.png` (od SE nad torami i tyglem), `v01_3.png` (oczy gracza na drodze), `v01_4.png` (z góry),
  `v01_montaz.png` (1280 × 1080, karta odbioru).

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Kuźnia przy Lawie v01 (Blender, 19 980 trójkątów, 16 obiektów, obrys 146 × 141 st.), montaż
  `art/zespol/swiat/kuznia-lawy/v01_montaz.png`.
