# Wpisy do plików wspólnych: swiat.oboz-goblinow v03

v03 zastępuje v02 po przeglądzie krytyków (75 pkt). Pliki i rendery v01 i v02 zostają; skrypt v02 jest w historii gita tego
pliku.

## Cztery najsłabsze rzeczy w v02 (z podglądu z oczu gracza) i co jest zamiast nich
1. **Skarb ginął**: dwa gładkie stożki i fotel na skrzyni. Teraz wzgórze złota (28 × 14 j.) z zegarem, harfą, lustrem, portretem,
   popiersiem i wanną monet, schody z wysuniętych szuflad na tron ze skrzyni, drzwi i koła od wozu, nad tym łatana płachta
   zszyta ze wszystkiego (szczyt ok. 27 st. w grze), widoczna znad bramy.
2. **Dziesięć podobnych chat.** Teraz osiem różnych: beczka browarna, dom z samych drzwi, krzywa wieża z trzech pięter, łatany
   namiot, wóz handlarza bez koła, nora w darni z obręczą koła, wiata pod blachą, chata na palach. Do tego kradziony stragan.
3. **Pusty trawnik z wielkimi monetami.** Teraz wydeptana ziemia (jedna powierzchnia, bez warstw), dywany od bramy do tronu,
   słoma, deski, góra gratów (−25, 13), wózek z nocnym łupem (18, −31), kuchnia z kanapą. Monety są mniejsze o jedną trzecią.
4. **Brama jak szubienica z garnkami, Elita na środku placu.** Brama to głowa goblina z łodzi wiosłowej na szafie i na postawionym
   wozie (zęby, tace jako oczy, uszy z łat). Elita ma własny krąg z ogrodzeniem z łóżek, burt, drzwi i kół, przed tronem.

## Druga runda po krytyku (83 pkt), ten sam plik v03
- Nic nie wisi w powietrzu: lunety czatowni leżą na widełkach przy klepkach beczki, dach domu z drzwi (z krzesłem i kominem) siedzi na
  ścianach, szyld z podkową i maska nad jaskinią dotykają podpory, kielichy i monety leżą na złocie, obręcze beczek na klepkach.
  Sprawdza to `luzne.py v03.glb` (grupy części, które niczego nie dotykają): 0.
- Plac: koleiny wozów od bramy do skarbca i osiem ciemniejszych, zadeptanych łat wycięte w samej powierzchni ziemi (bez warstw,
  nic nie migocze), wzdłuż kolein szlak monet gęstniejący ku skarbowi, trzy niskie sterty łupu przy krawędzi (nowy obiekt
  `oboz_lupy_placu`): skrzynie z dywanem (13,4, −20,7), rozbity kufer (−21,6, −3,6), baryłka ze świecznikiem (12,6, −41,2).
- Twarz bramy: oczy z zaśniedziałych mosiężnych tac z mniejszym o ponad jedną trzecią blaskiem, ciężkie skośne brwi, nierówne, wyłamane zęby.
- Nowe klucze: `bloto3` (koleiny), `bloto4` (zadeptane łaty).

## Kit / import
- `v03.glb` (Y w górę), 31 976 trójkątów, 27 obiektów `oboz_<element>` (największy ok. 2,7 tys.) i znacznik
  `oboz_goblinow__ref`: `palisada`, `lupy_palisady`, `brama`, `czatownia`, `zloto`, `skarb`, `tron`, `baldachim`, `krag`,
  `chata_tun`, `chata_doors`, `chata_tower`, `chata_tent`, `chata_wagon`, `chata_turf`, `chata_deski`, `stragan`, `woz`, `kociol`,
  `kuchnia`, `nora`, `pulapki`, `podloga`, `graty`, `drobiazgi`, `lupy_placu`, `choragwie`.
- Ścianki, których nikt nie zobaczy (spody, wnętrza brył), usuwa `cull_hidden`.
- Nazwa w grze bez zmian: `world_goblin_camp_01`. Nowe klucze: `farba_z`, `farba_f`, `plotno`, `plotno2`, `bloto`, `bloto2`,
  `sloma`, `mech_c`. Zniknęły: `farba_c`, `ubranie_c` (czerwienie). Aksamit jest śliwkowy, klejnot `klejnot_r` bursztynowy.
- Początek, zwrot i wysokość podstawy jak w v02. Obrys x −61,0…60,7, y −57,9…61,2, wys. 22,2.
- Gra stawia model w skali 1,5, gracz (5 st.) ma tu 3,33 j. W grze: drzwi 6,4 st., beczka 3,1, skrzynia 2,4, płot kręgu 3,7.

## Dane miejsca
- `Data/WorldModels` (`goblin_camp`): bez zmian (skala, pady, `plaza`, `gate`, `door`, `elite`).
- `Data/WorldModels/Dressing`: cztery ozdoby (`palisada`, `kosci`, `stol`, `drzewo`) usunięte, stały w nowym modelu; liczba
  ozdób w `worldmodels_dressing.spec` 83 → 79, w `worldmodels.spec` 26 → 25 siedzib.
- Pomiar w grze: plac 25,0 (cel 24), krąg Elity 19,1 (cel 18), wejście 16, z placu do Elity 16.

## Kolizje i światła
- Kolizje zapisuje sam `build.py` podczas budowania (`solid`, `solid_cyl`, lista `SOLIDS`), a czyta je `goblin_solids()` w
  `tools/kit/world_models.py`. Czatownie i ich drabiny: `goblin_lookouts()`, bez zmian (podłogi 14,36 i 11,05).
- Światła: `goblin_lights()` (ogień kuchni, blask nad skarbem i w jaskini, 11 pochodni, latarnie, okna).

## Rozgrywka
- Brama (0, −45), przejście 11. Plac wokół (−10, −25). Krąg Elity (12, −5): wejście z placu od południowego zachodu, drugie od kuchni
  na wschodzie, cała północ otwarta na tron. Tron herszta (10, 18): po szufladach da się wejść na podest 3,3 j.
- Totem z generatora stoi jak dotąd w (−14, −2), kotwica `totem_goblin` przed nim jest wolna.
- Jaskinia (0, 41), nory (−19,5, 40) i (21, 40), kuchnia (37, −10), stragan (−34, −9).
- Gobliny i czerwony gracz są tylko na renderach.

# (archiwum) v02

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. v02 zastępuje v01 (ocena 22:
„Bardzo małe, większe i w środku potwory”).

## Kit / import
- Plik `v02.glb` (Y w górę, 1 j. = 1 stud), 30 395 trójkątów (cel ~30 tys.), 10 obiektów `oboz_<element>` (kolor bazowy +
  chropowatość/metaliczność, bez tekstur), początek obiektu = środek dołu, plus `oboz_goblinow__ref` (1 stud, magenta)
  w początku sceny: `palisada` 4648, `chaty` 9126 (10 chat), `skarb` 4442 (tron, 2 kopce złota, zbroja na palu,
  4 sztandary z krążkiem złota), `drobiazgi` 3520 (15 pochodni, beczki, skrzynie, monety na ścieżkach), `nora` 1816
  (skarpa Kopca, jaskinia 7.7 × 7.4, 2 małe nory), `kociol` 1536 (kocioł + rożen, ławy, stos drewna), `brama` 1464
  (brama ×1.4, 4 kozły z kolcami, tablica), `pulapki` 1427, `woz` 1298, `czatownia` 1118 (2 czatownie).
- Gobliny na renderach (43 figurki ~2.9 st.) i postać 5 st. są tylko w scenie renderu, NIE w GLB.
- Proponowana nazwa: `world_goblin_camp_02` (Data/WorldModels), miejsce: Szepczące Łąki, Gobliński Obóz / Kopiec.
- Obrys: x −61.5…61.9, y −59.1…59.4 (gra: z −59.4…59.1), czyli 123 × 118 st., wys. 21.8 (skarpa/czatownia). Palisada =
  elipsa 120 × 89 (środek y −1, półosie 60 / 44), od bramy do skarpy na y 38. Brama y −45 (gra: z +45), przejście
  11 st. (słupy x ±5.5). Pułapki przed palisadą: y −49…−59. Tył zamyka skarpa (y 37…59, do 17 st. wysokości).
- Strefy (Blender x, y → gra x, −y): brama + pułapki (0, −45…−59); duża czatownia (−28, −33), platforma z 14.3;
  mała czatownia (30, −36), z 11; ognisko (30, −12) i rożen (37.5, −2.5); magazyn z wozem (−30, −12); plac łupów:
  tron herszta (0, 10.5, siedzisko z ~4.9) przodem do bramy, kopiec złota (7, 19), drugi kopiec (−13, 19);
  jaskinia (0, 39.5), nory (−17, 40) i (17.5, 40); wolny plac do walki x −22…22, y −38…2.
- Kolory jak v01 (bez nowych). Neon: `ogien`, `plomien`, `plomien2`.
- Światła: 34 PointLight, lista `LIGHTS` w `build.py` (pochodnie, latarnie bramy i jaskini, okna chat, ogień pod
  kotłem zasięg ~25, rożen ~18, nad skarbem i tronem ~18–22).

## Kolizje / rozgrywka (PLAN §10)
- Spawner goblinów: środek placu (0, −15) promień ~18 (gra: z +15) — to jest arena; drugi przy ognisku (30, −12),
  trzeci przy kopcu złota (5, 16). `MeadowsGrounds.camp` ma `dx = −14, dz = 6` z v01 — przy v02 lepiej ok. dx 0, dz 15.
- Zwiadowcy: beczka dużej czatowni (−28, −33, podłoga 14.3) i małej (30, −36, podłoga 11). Herszt: tron (0, 10.5).
  Goblin z workiem ucieka do jaskini (0, 39.5) albo nor (±17, 40).
- Proste pudełka kolizji: palisada (pas 1.0 wzdłuż elipsy), chaty, nogi czatowni, wóz, kocioł, oba kopce złota,
  tron na skrzyniach, skarpa (kilka dużych pudeł), kozły z kolcami przy bramie; drobiazgi, monety i pułapki bez kolizji.

## docs (PROGRESS / SESJE)
- 2026-12-17 swiat R08: Obóz Goblinów v02 (Blender, 30 395 trójkątów, 123 × 118 st., 10 chat, plac do walki), po ocenie
  v01 = 22; montaż `zespol/swiat/R08/oboz-goblinow/v02_montaz.png`.

## (archiwum) v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), 17 456 trójkątów (cel 15–20 tys.), 10 osobnych obiektów `oboz_<element>`
  (każdy z własnymi slotami materiałów: kolor bazowy + chropowatość/metaliczność, bez tekstur), początek obiektu =
  środek dołu, plus sześcian-znacznik 1 stud `oboz_goblinow__ref` w początku sceny (magenta, do usunięcia
  albo ukrycia po imporcie; `tools/kit/world_models.py` i tak dokłada własny `<name>__ref`):
  `palisada` 3234, `brama` 752 (blaszana korona na belce, grzechotki z garnków i łyżek, 2 latarnie),
  `czatownia` 559 (trójnóg z beczką-gniazdem, gong z garnka), `nora` 582 (skarpa z mchem, drzwi nory herszta),
  `skarb` 2896 (kopiec złota, kielichy, świeczniki, korony, talerze, lustro, tron z aksamitu na skrzyniach,
  3 skrzynie z wyłamanymi zamkami, worki z rozsypanymi monetami), `chaty` 3888 (4 krzywe chaty, jedna na palach,
  jedna z daszkiem jednospadowym, sznur z kradzionym praniem), `kociol` 954 (kocioł na trójnogu nad ogniem, rzepa),
  `woz` 1298 (przeładowany wózek dwukołowy, niedobrane koła), `pulapki` 1427 (4 wnyki, linka z puszkami przed bramą,
  dół przykryty liśćmi, kosz na patyku z monetą), `drobiazgi` 1866 (pochodnie, beczki, skrzynie, łopata i kilof,
  monety na ścieżkach).
- Proponowana nazwa: `world_goblin_camp_01` (Data/WorldModels), miejsce: Szepczące Łąki, Gobliński Obóz / Kopiec.
- Układ: początek sceny = środek obozu. Brama od −Y (Blender) na y = −25 (gra: z = +25), przejście 7 studów
  (słupy x ±3.9). Obrys x −31…31, y −36…32 (gra: z −32…36), wys. 16.8 (czatownia). Pułapki leżą przed palisadą
  (y −27…−36). Tył (y > 20) zamyka skarpa skalna z modelu (`oboz_nora`); teren-kompozytor może za nią podnieść
  pagórek (Kopiec), boki palisady kończą się na y 20.5.
- Nowe kolory (do `KitColors`): deski `deski_s` #7E776A, `deski_z` #6A6E4C, `deski_c` #5A4232; łaty `lata_z` #5E7A3A,
  `lata_m` #B89A3E, `lata_f` #6E4E7A, `lata_r` #9A5A36, `lata_n` #4A6280; blacha #8C8F94, rdza #8A4E2C, miedź #B0683A;
  złoto #DDB24E / #B5852F, srebro #C4C8CE, aksamit tronu #7A2440 / #5A1A30, szkło-klejnoty #C0303E, #3A6EC8, #3EA06A.
- Neon: `ogien` (latarnie, okna chat), `plomien`, `plomien2` (ogień pod kotłem, pochodnie, świece przy tronie).
- Światła (PointLight ciepłe #FFA857; Blender (x, y, z) → gra (x, z, −y)): ogień pod kotłem (−9.5, −6.5, 2.6) zasięg
  ~25; nad skarbem (1.5, 7.5, 8) i przy tronie (−4, 3.1, 4.5) zasięg ~18; pochodnie (−6.5, −19), (6.5, −22.5),
  (−11.5, 6.5), (12.5, 3), (−6, 19), (6, 19.5) na wys. ~6; latarnie bramy (−4.9, −25.6, 5) i (5.3, −25.7, 5.5),
  latarnia nory (−3.4, 19, 3.6), czatownia (−10.5, −22, 15); 3 okna chat. Lista: `LIGHTS` w `build.py`.

## Kolizje / rozgrywka (PLAN §10)
- Zwiadowca stoi w beczce-gnieździe czatowni (środek x −10.5, y −21, podłoga z 11.0); obok gong z garnka → miejsce na
  dźwięk alarmu. Gobliny kręcą się przy kopcu złota (x 1.5, y 12.5) i przy kotle (x −9.5, y −6); herszt na tronie
  (x −4, y 5.8, siedzisko z 3.8). Goblin z workiem ucieka w stronę nory (drzwi x 0, y 19.7, otwór 4.8 × 4.6).
- Pułapki to dekoracja; jeśli mają działać: wnyki (−9, −30.5), (8, −31.5), (−21, −27.5), (20, −27); dół (−15.5, −31);
  linka z puszkami y −29, x −5.5…5.8 (dźwięk przy przejściu); kosz z monetą (13.5, −31).
- Proste pudełka kolizji: palisada (pas 1.0 wzdłuż linii pali), chaty, czatownia (nogi), wóz, kocioł, kopiec złota
  (stożek/półkula), skarpa z norą; drobiazgi, monety i pułapki bez kolizji.

## docs (PROGRESS / SESJE)
- 2026-12-17 swiat R07: Obóz Goblinów v01 (Blender, 17 456 trójkątów, 10 obiektów + `__ref`), czeka na krytyka i
  kartę; montaż `zespol/swiat/R07/oboz-goblinow/v01_montaz.png`.
