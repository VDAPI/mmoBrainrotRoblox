# Zgniły Gaj v02 (2026-12-26): przebudowa

W grze (`world_rotting_grove_01`, umiejscowienie `rotting_grove`, skala 1,35, bez zmian). Dom zgniłych entów i tylko ich:
nory ghuli, urny, kości i płyty ze znakami z v01 zniknęły. Układ skarp, półek, ramp, olbrzymów i 12 hub-stopni jak w v01.
- **Matka Gaju** (tylna ściana, w miejscu pniaka): najstarszy ent, martwy na stojąco, pusty pień o średnicy 28 z twarzą
  wrośniętą w korę. Z otwartych ust leje się gęsty szlam: ciemna płachta, na niej grube sznury i trzy jasne nitki.
  Korona złamana; ostatnia huba prowadzi do jej wnętrza (szlam stoi tam na 31).
- **Staw** pod ustami (dno 0,7, kożuch, bąble, liście) za groblą z korzeni; przelewa się do **niecki Elity** między dłońmi
  Matki: płaska, lita podłoga z filmem szlamu, niski wał z korzeni i strąki zarodników. `camp.elite` bez zmian.
- **Plac**: kanały szlamu z niecki, mokre zagłębienia, odciski stóp entów od bramy, zwiane liście. Za jego brzegiem to, co
  gaj pochłonął: wóz, studnia zalana szlamem, skrzynia, topory, hełmy, tarcze, włócznia.
- **Wykroty** (2): tu enty wyszły z ziemi; w lewym śpi młody, zanurzony do pasa.
- Brama i łuki: skręcone sploty korzeni z mchem. Cztery nagrobki bez znaków, z korzeniem u stóp.
- Olbrzymy: przypory u podstawy, płaty kory, pęknięcia, huby piętrami, mech z konarów.

`v02.glb`: **30 777 trójkątów**, 34 obiekty, 47 siatek po scaleniu (największa 4 411). Obrys jak v01. Kolory w `build.py`
(`PAL`). Neon tylko `zywica` (strąki, oczy Matki) i `ogien` (latarnia). `build.py` usuwa ścianki leżące w całości pod ziemią
albo w środku pni.

Wolne koła w świecie (v01 → v02): największe 30,8 → 30,6; plac 26,9 → 26,9; Elita 18,1 → 21,4; wejście 26 → 30;
plac do Elity 34 → 41.

Skrypt v01 jest w historii pliku. Poniżej wpis v01 (ustawienie w świecie nadal aktualne).

---

# Wpisy do plików wspólnych: swiat.zgnily-gaj v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu duża
i wysoka (lekcja z R13: „trochę wyżej, więcej klifów”).

## Co to jest
Zgniły Gaj: dom zgniłych entów i ghuli w Sercu Lasu (`duskwood_heart`, 26–33), miejsce, z którego rozchodzi się choroba
lasu. Uzupełnia dwa drzewa-symbole, a nie konkuruje z nimi: Serce Puszczy (`world_heart_tree_01`) jest żywe, zielone,
ciepłe i jedno, a gaj to krąg martwych, szarych pni bez liści. Od Gawry Czarnych (powalone drzewo, brązy, świerki,
turkusowe grzyby) różni się układem (stojący krąg), kolorem (popielate drewno, bursztynowo-zielona żywica) i dekoracją.
- **Krąg ośmiu martwych, pustych olbrzymów** (45–65 studów, konary do z 94) na ziemnych skarpach, pochylonych do środka.
  W czterech są dziuple, do których można zajrzeć lub wejść. Trzy mają **uśpioną, sękatą twarz** (enty w spoczynku:
  zamknięte powieki, broda z mchu, opuszczone konary jak ręce).
- **Wielki rozłupany pniak** (37 studów) na środku tylnej ściany. Ze szczeliny spływa gęsta świecąca żywica do
  stojącego stawu 26 × 16. Tylko żywica, nic czerwonego.
- **Huby jak platformy**: 6 stopni z lewej półki dookoła pniaka (14 → 30, punkt widokowy) i 6 stopni wokół drzewa na
  prawej półce (9 → 25).
- **Blade łuki korzeni**: dwa splecione nad wejściem (prześwit 15–18), po jednym nad każdą półką; z nich glut.
- **Półki z ziemi**: lewa 0 → 7 → 11, prawa 0 → 5,5 → 10 → 16; skarpy z tyłu do ok. 19, za nimi turnie do 38.
- Ghule: 4 nory w skarpach, 2 rozkopane jamy, 9 starych urn (całe i rozbite), 6 stojących i 2 przewrócone płyty
  z wymyślonymi znakami (fale, łuski, zwój), czyste stare kości, zardzewiała latarnia na krzywym słupku. Purchawki,
  uschnięte paprocie i chude martwe pnie na brzegu.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud): **29 826 trójkątów** (limit ~30 000, każda siatka < 5 000), 27 obiektów
  `gaj_<element>` + sześcian 1 stud `world_rotting_grove_01__ref` w początku sceny (znacznik, nie renderować). Każdy
  obiekt ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu:

  | obiekt | trójkąty | co to jest |
  |---|---|---|
  | `grunt_p`, `grunt_t` | 1336, 1532 | ziemia: dno, skarpy, półki, rampy (przód, tył) i fartuch w dół |
  | `drzewo_l1`, `drzewo_l3`, `drzewo_p1`, `drzewo_t2` | 1330, 1298, 1362, 1314 | olbrzymy z dziuplą |
  | `drzewo_l2`, `drzewo_t1`, `drzewo_p3` | 1732, 1820, 1804 | śpiące enty |
  | `drzewo_p2` | 1122 | olbrzym ze schodami z hub |
  | `pniak`, `pniak_korzenie` | 600, 560 | rozłupany pniak; jego korzenie |
  | `zywica`, `staw_brzeg` | 626, 304 | spływ i staw żywicy; brzeg stawu |
  | `huby` | 1684 | huby-stopnie i duże huby pniaka |
  | `korzenie_luki`, `sluz` | 1272, 720 | łuki korzeni; glut |
  | `skaly`, `turnie` | 310, 1664 | łupki w skarpach; turnie |
  | `nory` | 1600 | 4 nory i 2 rozkopane jamy |
  | `urny`, `plyty`, `kosci` | 1142, 1466, 384 | urny; płyty ze znakami; kości |
  | `latarnia` | 200 | latarnia na słupku |
  | `purchawki`, `runo`, `uschniete` | 1228, 576, 840 | purchawki; uschnięte paprocie; chude martwe pnie |

- Proponowana nazwa: `world_rotting_grove_01` (Data/WorldModels, rola `"camp"`, mapa `duskwood`).
- Układ (Blender (x, y, z) → gra (x, z, −y)): początek = środek dna gaju, wejście od −Y. Obrys x −67…68.4,
  y −67.9…69.2 = **135 × 137 studów**, wys. 94.
- Kolory (do `KitColors`):
  - ziemia i zieleń: `sciolka` #3A2F2C, `sciolka2` #463833, `sciolka3` #54423A, `ziemia` #2F2729, `ziemia2` #3A3032,
    `ciemny` #121114, `sciezka` #5A4A42, `mech` #5A5F38, `mech2` #6B6D40, `mech3` #44492F, `paproc` #665A3A, `paproc2` #524A34;
  - skała: `skala` #4C5159, `skala2` #41464E, `skala3` #5A5F67, `plyta` #6F7276, `plyta2` #5D6065, `glif` #24262B;
  - drewno: `kora` #646269, `kora2` #504E57, `kora_z` #36343D, `kora_s` #817E84, `prochno` #211C20, `korzen` #A39A8E,
    `korzen2` #8A8178;
  - żywica i grzyby: `zywica` #98A80E, `zywica2` #C4820A, `zywica_c` #5A6414, `sluz` #8A9C34, `huba` #B5713C, `huba2` #8C4F32, `huba_j` #E3CDA0, `purchawka` #D8CDB8, `purchawka2` #B9A98F;
  - drobne: `urna` #8A5C44, `urna2` #6E4838, `rdza` #7C4A30, `metal` #3A3234, `kosc` #D9D3C4, `kosc2` #BFB8A6, `ogien` #FFB35C.
- Neon: `zywica`, `zywica2` (słabo, ma być gęsta, nie laserowa), `ogien` (latarnia).
- Światła: staw (0.5, 15.5, 5) #CCF238, zasięg ~22; szczelina (0, 34, 20) i (0, 45, 29) #F2DF40, zasięg ~18;
  latarnia (14.3, −41.9, 7.4) #FF9E4D, zasięg ~18, `lamp = false` (świeci zawsze).
- Efekty: `Kit.life` `spores` nad purchawkami, `mist` nad placem, `bubbles` (fxColor #C9D63A) na stawie.
- Ghule i postać na renderach służą tylko do pokazania skali, nie ma ich w GLB. Mgiełka też jest tylko na renderach.

## Ustawienie w grze (sprawdzone na danych, do obejrzenia w Studio)
- **at = { x = 205, z = 622 }, rot = 15**, podłoże y = 7.8: płaski las na południe od Prastarego Drzewa, tył gaju wchodzi
  na pagórek (220, 680). Wejście patrzy na północ, w stronę Prastarego Drzewa.
  Mapa = (205 − 0.966·bx + 0.259·by, 622 + 0.259·bx + 0.966·by).
- Tło renderów to prawdziwy teren gry próbkowany w tym miejscu.
- Punkty: plac (0, −19) r 14 → (200, 604); brama (0, −46) → (193, 578); próg (0, −66) → (188, 558); staw (0.5, 16.5) →
  (209, 638); pniak (0, 45) → (217, 666); latarnia → (182, 587); nory → (234, 624), (179, 635), (233, 640), (171, 593).
- Proponowany wpis obozu:
  - nowe miejsce `rottingGrove = { x = 205, z = 622, rot = 15 }` w `SITES`, `sites = { "rottingGrove" }`, krąg `avoid` r 80;
  - `camp = { area = "duskwood_heart", kind = "rotEnt", plaza = { { 0, -19, 14 } }, gate = { 0, -46 }, door = { 0, -66 } }`;
  - `clear = 80`, `ground.samples` np. { 0, −18 }, { 0, −48 }, { 0, 0 }, `sink = 0`.
- Odległości od środka modelu:
  - Prastare Drzewo `elderTree` (150, 372) 256; Serce Puszczy `heart_tree` (−305, 62) 757; kryjówka
    `duskwood_hangedring` (258, 228) 398, `duskwood_drownedring` 440;
  - kotwica zadania `dw_burrow_2` (201, 520) 102 (37 od progu), inne kotwice ponad 230; postacie: Ragna 213,
    zielarka 286; przybycie (22, 488) 227; punkty odrodzenia ponad 480; najbliższa droga ok. 385;
  - grupy potworów: (268, 707) 106, (348, 718) 172, (48, 703) 177; żadna ruda ani krzew w promieniu 200;
  - inne modele świata: najbliższa wioska trolli (714, 614) 509. Żaden krąg `avoid` nie jest bliżej niż 200.
- Krąg `avoid` r 80 nie zawiera środka żadnej dzisiejszej grupy, ale zmienia losowanie: sprawdzić sumy w `duskwood.spec`.
- Dojście: od progu do drogi bagiennej (204, 112) da się dojść po chodliwym terenie (sprawdzone na siatce co 4 studia,
  ok. 500 studów), ale **nie ma tu drogi**. Dobrze byłoby dodać wąską ścieżkę do Prastarego Drzewa, np.
  (188, 558) → (150, 500) → (60, 470) → (22, 488), z ominięciem krateru (92, 500).

### Co zastępuje
- W samym miejscu stoją tylko drzewa (`Trees_1_4`, `Trees_1_5`), znikają przez `clear`. **`replacesBuilds` jest puste.**
- Zostają wszystkie elementy `Logic/DuskwoodGen/Heart.luau`: `elderTree`, `EntCrater_1…3`, `GhoulBurrow_1…4`
  (`GhoulBurrow_3` (196, 520) jest potrzebna kotwicy `dw_burrow_2` i testowi `duskwood.spec`), `GiantMushroom_*`,
  `RotPool_*` oraz sceny `Homes` (`rotStump`, `sporeRing`, `uprooted`, `ghoulPit`). Nora i krater po drodze do gaju
  dobrze zapowiadają to miejsce. `landmark` obszaru zostaje na Prastarym Drzewie.

## Teren
- Pod przednią częścią teren jest prawie płaski (−1.7…+1 od poziomu modelu), pagórek z tyłu sięga +8…+9 pod skarpy.
  **Nowych wzgórz nie trzeba.**
- Miejscami teren wystaje ponad dno, więc jedno wycięcie:
  `holes = { { x = 0, y = 0, rx = 50, ry = 50, depth = 0.5, rect = true } }`. Wtedy po całości chodzi się po modelu,
  `grunt_*` potrzebują kolizji z siatki (albo ramp i pudeł z listy `RAMPS` i `FLATS` w `build.py`). Obrys modelu jest
  zaokrąglony (promień ok. 65, w rogach ok. 71), więc wycięcie nie może być większe.
- Próg (0, −66) leży ok. 1.7 nad terenem: `pads = { { x = 0, y = -72, rIn = 9, rOut = 20, h = 0, material = "Ground" } }`.
- Boki modelu schodzą do poziomu terenu, spódnica do −3. Tylny brzeg kończy się na ok. 10:
  na środku o 2 nad pagórkiem, przy rogach (±45, 48) o 6–8 nad terenem (widać ziemną ściankę, bez szpary); można tam
  dosypać `hills` wys. ok. 6 przy (261, 657) i (174, 680).
- Staw i jamy są zrobione **nad** ziemią (0.3–0.5), nie potrzebują otworów.
- Test „camp”, który wymaga płaskiego terenu pod ścianami (różnica < 4), potrzebuje wyjątku jak `cave_cliff`.

## Kolizje / rozgrywka
- `build.py` sprawdza promieniami: plac i pas wejścia płaskie i puste, 5 ramp i oba ciągi hub drożne.
- Kolizja: ziemia (patrz wyżej), pnie olbrzymów (walec r 5–6.5; te z dziuplą `l1`, `l3`, `t2`, `p1`: siatka), pniak
  (siatka albo 2 łuki pudeł, szczelina zamknięta żywicą), **huby-stopnie** (12 płaskich pudeł ok. 8 × 5 × 1, skok co ok. 3;
  zwykły skok wystarcza), łuki korzeni (stopy jako słupki), dwa wielkie korzenie przy stawie, turnie i łupki, płyty, słup latarni.
- Bez kolizji: żywica, glut, konary, małe huby, purchawki, paprocie, kości, urny (albo do rozbicia), cienkie pnie.
- Staw: można dać spowolnienie albo słabą truciznę, w stylu `RotPool`. Dobre miejsce na skrytkę: ostatnia huba na
  pniaku (z ok. 30) i półka (43, 36) na 16.
- Bez krwi, bez krzyży i symboli religijnych: płyty są łamane, nie nagrobne; znaki to fale, łuski i zwój. Latarnia stoi
  na słupku, nic na niczym nie wisi poza glutem.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Zgniły Gaj v01 (Blender, 29 826 trójkątów, 27 obiektów, obrys 135 × 137 st., drzewa 45–65 st., konary
  do 94 st.), montaż `art/zespol/swiat/zgnily-gaj/v01_montaz.png`.
