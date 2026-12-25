# Wpisy do plików wspólnych: swiat.gawra-czarnych v02 (2026-12-25)

Przebudowa po krytyce (74 pkt). Opis v01 jest niżej; aktualne liczby, światła i kolizje są tutaj.

## Co się zmieniło
- **Krytyka:** leże Elity było ciemną dziurą za gołym blokiem, świerk wisiał w powietrzu, dno leżało równo z terenem.
- **Trzy najsłabsze rzeczy według mnie (podgląd z oczu gracza v01):** czarna plątanina korzeni zasłaniała cały tył i nie było
  widać, że to gawra; nic nie mówiło „niedźwiedzie” (rządziły neonowe grzyby); skały były sześciokątnymi klockami z trawnikiem,
  a dno mozaiką trójkątów.
- **Leże Elity** (8, 54): otwarta paszcza z warstwowej skały (20 × 13, 15 w głąb) pod najstarszym drzewem, na wprost wejścia. Dzikie
  plastry pod okapem, legowisko z liści, ślady pazurów na tylnej ścianie. Nic nie wisi nad kołem Elity.
- **Wydrążony olbrzym** leży na dnie, (−13, 0) → (−16,6, 30): wykrot korzeni to wejście głównej gawry od strony placu. Przechodzi się
  na wylot (9 szer. × 11 wys.), są boczne drzwi do strumienia i dziury w grzbiecie. Na grzbiet prowadzi zwalony pień z lewej skarpy.
- **Splądrowana barć** (−20,8, −14,2): rozdarty pazurami pień z plastrami, ściekający miód, kawałki plastrów na ziemi.
- **Potok:** źródło spada po prawej skale do rozlewiska (25,8, 9,3) i płynie do łowiska (20,6, −27). Na brzegach ości ryb.
- Skały: warstwowe ściany z półkami i mchem, ostańce, głazy. Gąszcze jeżyn, tropy łap w błocie, liście, kępy trawy, mniej i mniejsze
  grzyby. Lewy olbrzym jest złamany przez burzę, dzięki temu słońce dochodzi do leża.
- Zniknęły: bryła korzeni, pień w poprzek parowu, gawra tylna (−22, 45), żebra i czaszki jeleni, szyszki.

## Poprawki po drugiej krytyce (85 pkt, ta sama wersja v02)
- Huby: cztery z bocznych drzwi usunięte, reszta osadzona w korze. Korzonki w wejściu pnia sięgają stropu.
- Barć: lewa strużka miodu biegnie od plastra przez próg, prawy plaster wisi na belce.
- Wodospad: na półce strumyk (ok. 5 st.) spod kamienia, głaz po obu stronach progu, piana u stóp. Góra leży na skale (wisiała ok. 1).
- Głaz wiszący na prawo od leża Elity (22,6, 45) usunięty.
- Osadzone też drobiazgi, które wykazał test luźnych części: gałęzie i liście legowisk, świerczek na pniu, torba na ambonie,
  uchwyt latarni, jagody, kamyki, tropy, kępy trawy.

## Poprawka po kadrze z gry (2026-12-25, ta sama wersja v02)
- Kadr: gawry nie było widać zza jej własnych świerków i turni. Ubyło 7 świerków z 16 (`OPEN_RIM`: środek lewego brzegu, tył prawego,
  jeden stał na rampie nad leżem), cztery turnie są niższe o 3–14 st.
- Plastry miodu (`den_combs`) wiszą w obu bocznych gawrach, każde ze światłem; ciepłe światła mają jasność ok. 2–2,8 (było 0,8–1,4)
  i większy zasięg.
- Drzewa generatora: `views` w `Data/WorldModels` (kręgi bez drzew: dno wąwozu przed wejściem aż po zwalony pień i stok na południu).
- **31 237 trójkątów**, 59 siatek (największa 2 184). Rendery `v02_*.png` są sprzed tej poprawki.

## Bez zmian (umiejscowienie zostaje ważne)
Początek, obrót, podłoże, `scale = 1.7`, plac (−2, −28) r 15,5, brama (0, −48), próg (0, −66), koło Elity (7,7, 37,1) r 10,6, ambona,
latarnia, prawa i lewa droga rampami. Prawa droga kończy się teraz nad leżem (33, 53, 23,4), nie na pniu.

## Kit / import
- `v02.glb`: **30 733 trójkąty**, 23 obiekty `gawra_<element>` + `world_bear_hollow_01__ref`, każda siatka < 4 000. Po podziale na
  materiały: 59 siatek, największa 2 184. Obrys x −67,2…68,4, y −66,8…77,8, wys. 89. Y w górę, 1 j. = 1 stud sztuki.
- Nowe elementy: `glazy`, `miod`, `osci`, `slady`, `woda`. Zniknęły: `bryla`, `gawra`, `kosci`.
- Nowe kolory: `plaster` #C98A34, `plaster_c` #7A4E1E, `miod` #FFB23E (Neon), `woda` #3E7C86 i `woda2` #86BCC4 (szkło), `piana` #DCEBEC,
  `zwir` #6A6C66, `zwir2` #59564C, `blotko` #32271F, `skala_j` #8B929A, `liscie4` #8A5A34, `trawa2` #55784A, `prochno2` #4A382A,
  `prochno3` #5A4533, `jagoda` #5C6CD8, `jagoda2` #8A5FC4.
- Światła: latarnia (14, −40,3, 2); leże (8, 50,5, 7) #FFC070 zasięg 26; pień (−14,1, 8,9, 7,5) #FFC27A 18; barć (−18,6, −19,5, 7)
  #FFB04D 14; trzy grupy grzybów zasięg 8.
- Kolizja: `tools/kit/world_models.py` (`gawra_collision`). Ziemi nie ma w kolizji: jest nią teren (`relief`, 0,35 pod siatką), także
  dno potoku. Miód, ości, jeżyny, paprocie, legowiska i woda są bez kolizji.
- Mgła, niedźwiedzie i czerwony gracz są tylko na renderach.

## Dane do zmiany (zrobione w commicie „wiring”)
- `Data/WorldModels`: `fill` i `pads` puste (teren niesie `relief`). `at`, `rot`, `scale`, `camp`, `clear` bez zmian.
- `tests/fixtures/preparedModels`: `bad` { 0, 40 } → { 28, 28 } (teren idzie z modelem, złe miejsce to teraz ściana wąwozu).
- `Data/WorldModels/Dressing`: wszystkie 4 ozdoby `bear_hollow` usunięte (dwie stały w pniu i w potoku, model ma własne rzeczy).

---

# v01 (2026-12-22), opis pierwszej wersji

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu duża
i wysoka (lekcja z R13: „trochę wyżej, więcej klifów”).

## Co to jest
Gawra Czarnych Niedźwiedzi: dom czarnych niedźwiedzi w Mrocznym Borze (`duskwood_bearhollow`, „Niedźwiedzi Jar”, 21–27),
na ślepym końcu wąwozu. Celowo inna niż słoneczny jar Łąk: zamiast klifów i wodospadu ciemny, zamglony parów, ogromne
korzenie i świecące grzyby.
- **Powalony olbrzym**: prastare drzewo leży w poprzek parowu. Pień ma 14–17,6 studa grubości i 70 długości, spód wisi
  ok. 13 nad dnem (przechodzi się pod nim), a po omszałym wierzchu (z 27–29) można chodzić.
- **Bryła korzeni** stoi jak ściana: ziemia do 46 studów, korzenie do 51. W jej stopie jest **główna gawra**: łuk ok.
  20 × 13, 17 studów w głąb pod pniem, w środku legowisko z liści i gałęzi.
- **Gawry pod żywymi olbrzymami** (drzewa do 97 studów) z odsłoniętymi korzeniami jak klatka: lewa na dnie, prawa na
  półce 8, mała z tyłu na półce 4.
- **Półki i rampy z ziemi**: prawa droga 0 → 8 → 15 → 21 → 28 kończy się na pniu, lewa 0 → 11 → 20 na punkcie widokowym.
  Między nimi omszałe łupki i turnie do 43 studów.
- 6 pni i słupków z pazurami, 4 legowiska, szyszki, jagody, czyste stare kości, ambona myśliwego (prosty podest na
  pniu z drabiną) i upuszczona latarnia, która wciąż świeci. Niebieskozielone grzyby, paprocie, 19 świerków na brzegu.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud): **29 597 trójkątów** (limit ~30 000, każda siatka < 5 000), 21 obiektów
  `gawra_<element>` + sześcian 1 stud `world_bear_hollow_01__ref` w początku sceny (znacznik, nie renderować). Każdy
  obiekt ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu:

  | obiekt | trójkąty | co to jest |
  |---|---|---|
  | `grunt_p`, `grunt_t` | 1473, 1698 | ziemia: dno, skarpy, półki, rampy (przód, tył) i fartuch w dół |
  | `skaly`, `turnie` | 1426, 3598 | łupki w skarpach; turnie i głazy |
  | `pien`, `konary` | 1056, 392 | pień olbrzyma z mchem i hubami; połamane konary |
  | `bryla`, `korzenie` | 1024, 1990 | ziemia i kamienie bryły; korzenie |
  | `gawra`, `legowiska` | 496, 992 | ściany i sklepienie głównej gawry; legowiska |
  | `olbrzym_l`, `olbrzym_p`, `olbrzym_t` | 1578, 1578, 1576 | żywe olbrzymy nad gawrami |
  | `swierki` | 1760 | świerki na brzegu, 3 młode na pniu |
  | `pnie` | 2264 | pnie i słupki z pazurami, kłody |
  | `grzyby`, `runo`, `jagody` | 2400, 1190, 1606 | grzyby; paprocie; krzewy z jagodami i szyszki |
  | `kosci` | 896 | żebra, kości, 2 czaszki jeleni |
  | `ambona`, `latarnia` | 472, 132 | ambona z drabiną i torbą; latarnia |

- Proponowana nazwa: `world_bear_hollow_01` (Data/WorldModels, rola `"camp"`, mapa `duskwood`).
- Układ (Blender (x, y, z) → gra (x, z, −y)): początek = środek dna parowu, wejście od −Y. Obrys x −69.8…68.4,
  y −66.8…74.5 = **138 × 141 studów** (sama ziemia 134 × 134, reszta to korony), wys. 96.9.
- Kolory (do `KitColors`):
  - ziemia i zieleń: `sciolka` #4A3D30, `sciolka2` #54463A, `ziemia` #3B3029, `ziemia2` #463930, `sciezka` #5C4C3C,
    `ciemny` #17171A, `mech` #3E5C40, `mech2` #4B6B45, `mech3` #304A38, `trawa` #3D5442, `paproc` #4A7A5C,
    `paproc2` #3A6650, `igly` #1E3B33, `igly2` #284A3D, `igly3` #182F2B, `lisc` #2B4B42, `lisc2` #35594A, `lisc3` #213C37;
  - skała: `skala` #4E565E, `skala2` #434A52, `skala3` #5B646B;
  - drewno: `kora` #54443A, `kora2` #43362F, `kora_z` #33291F, `kora_s` #77695C, `korzen` #6B5949, `korzen2` #594A3E,
    `drewno_j` #C2AA88, `prochno` #2A2019, `deska` #6E5D4C, `deska2` #5B4B3D, `huba` #B98A55, `szyszka` #6B4C34;
  - drobne: `liscie` #80643E, `liscie2` #644A30, `liscie3` #96793F, `jagoda` #4C5AB0, `jagoda2` #6A5596, `trzon` #9CB8AE,
    `skora` #5E4632, `metal` #2E2D30, `kosc` #D9D3C4, `kosc2` #BFB8A6, `oczodol` #231F1D.
- Neon: `grzyb` #3FE0CC, `grzyb2` #7FF0DA (słabo), `ogien` #FFB35C (latarnia).
- Światła: latarnia (14, −40.3, 2), #FF9E4D, zasięg ~18, `lamp = false` (świeci zawsze); główna gawra (−11.7, 8.9, 9),
  ciepłe #FFCC94, słabe, zasięg ~16; grzyby #40FFDB, zasięg ~10, wystarczy 5: (−26, 3.5, 4.4), (−20.5, 18.5, 4.8),
  (21.5, 31, 5.3), (−7.5, 40.5, 5), (29.5, −12.5, 11.6).
- **Mgła na renderach nie jest w GLB.** W grze: efekt `mist` jak w `Hollow.all`, np. `Kit.life(ctx, "mist", -730, -6.5, 745, 30)`.
- Niedźwiedzie i postać na renderach służą tylko do pokazania skali, nie ma ich w GLB.

## Ustawienie w grze (sprawdzone na danych, do obejrzenia w Studio)
- **at = { x = -736, z = 745.6 }, rot = 301.5**, podłoże y = −7.8: ślepy koniec wąwozu `gorges` (`Data/Terrain/duskwood.luau`,
  punkty (−700, 724) i (−760, 760)), wejście na północny wschód, w stronę obozu zaginionych. Mapa =
  (−736 − 0.522·bx − 0.853·by, 745.6 − 0.853·bx + 0.522·by).
- Tło renderów to prawdziwy teren gry próbkowany w tym miejscu; zarys wąwozu zgadza się z modelem.
- Punkty: plac (−2, −26) r 14 → (−713, 734); brama (0, −48) → (−695, 721); próg (0, −66) → (−680, 711); główna gawra
  (−14, 7) → (−735, 761); lewa → (−710, 770); prawa → (−740, 701); tylna → (−762, 786); latarnia → (−709, 713).
- Proponowany wpis obozu:
  - nowe miejsce `bearHollow = { x = -736, z = 745.6, rot = 301.5 }` w `SITES`, `sites = { "bearHollow" }`, krąg `avoid` r 80;
  - `camp = { area = "duskwood_bearhollow", kind = "blackBear", plaza = { { -2, -26, 14 } }, gate = { 0, -48 }, door = { 0, -66 } }`;
  - `clear = 84`, `ground.samples` np. { −2, −26 }, { 0, −48 }, { 0, 0 }, `sink = 0`.
- Odległości od środka modelu: krąg `avoid` obozu zaginionych 137 (r 30, luz 107), kotwica `lost_camp` 135,
  `dw_hive_3` 143, najbliższa grupa potworów (−611, 743) 125, ruda 217, przybycie (−528, 596) 256. Drogi, postacie
  (pszczelarz (−494, 548)), punkty odrodzenia, jaskinie, kryjówka `duskwood_hangedring` i inne modele są jeszcze dalej;
  Wilcza Jama (`world_cave_cliff_01`, (−420, −745)) leży na drugim końcu krainy.
- Dojście: droga 9 → rampa (−566, 420) → dno wąwozu → obóz zaginionych (−626, 664) → 70 studów dna do progu, wszystko płasko.
- `build.py` sprawdza promieniami: plac i pas wejścia są płaskie i puste (nad skrajem placu najniższy korzeń wisi na
  ok. 9.5), wszystkie 7 ramp i wierzch pnia są drożne na wysokość 7.5.

### Co zastępuje
- W samym miejscu stoją tylko `Rocks_hollow_4` i trochę drzew; znikają przez `clear`.
- `replacesBuilds = { "BearDen_1", "BearDen_2", "BearDen_3" }`: proceduralne legowiska pod bryłami korzeni z
  `Logic/DuskwoodGen/Hollow.luau` (`DENS`: (−700, 486), (−436, 640), (−560, 744)). To ten sam pomysł w małej skali,
  prawdziwa gawra jest teraz tutaj.
- `FallenGiant` (kładka z pnia, miejsce `fallenGiant` (−514, 566)) **zostaje**: stoi przy niej pszczelarz, a test
  `duskwood.spec` szuka tego miejsca. `landmark` obszaru można przestawić na `bearHollow`.
- `lostCamp`, `WolfTrail_*`, `CoffinFrost` i sceny `Homes` (`honeyStump`, `bearBed`, `scratchTrunk`, `berryTorn`) zostają.
  Łaty szronu `CoffinFrost` przy (−700, 724) mogą wejść w obrys bramy; sprawdzić w Studio.

## Teren
- Dno wąwozu jest już na poziomie modelu (−0.6…+0.9), brzegi na 14–17, tył zamknięty. **Nowych wzgórz nie trzeba.**
- Teren wystaje jednak ponad półki i gawry wycięte w skarpach (do 16 studów). Najprościej jedno wycięcie:
  `holes = { { x = 0, y = -1, rx = 57, ry = 54, depth = 0.5, rect = true } }`. Wtedy po całości chodzi się po modelu,
  `grunt_*` potrzebują kolizji z siatki (albo ramp i pudeł z listy `RAMPS` i `FLATS` w `build.py`).
- W narożnikach przodu (|x| 40…63, y −48…−60) i na lewym brzegu teren jest o 1–3 wyżej niż model: `pads` z `h` ok. 14.5
  albo wygładzić na miejscu.
- Prawy tylny brzeg (45, 54) jest na 25, ok. 9 nad terenem za nim; fartuch schodzi do 9, więc nie ma szpary. Można dosypać
  kopiec `hills` przy (−815, 740), wys. ok. 8.
- Test „camp”, który wymaga płaskiego terenu pod ścianami (różnica < 4), potrzebuje wyjątku jak `cave_cliff` i `old_quarry`.

## Kolizje / rozgrywka
- Kolizja: ziemia (patrz wyżej), pień (pudła wzdłuż osi 40°, płaski wierzch), bryła korzeni (pudło 6 × 42 z łukiem
  20 × 12 wolnym), ściany gawry, olbrzymy (walec r 5 od wysokości gawry w górę, 4–5 grubych korzeni jako słupki), turnie
  i duże łupki, pnie z pazurami (walce r 1.5), kłody, podest i słup ambony, świerki (walec r 1).
- Drabina ambony: `truss` (wspinaczka) z miejsca (42.3, −51), podest na 12.5 nad półką. Dobre miejsce na skrytkę.
- Bez kolizji: grzyby, paprocie, jagody, szyszki, kości, legowiska, cienkie korzenie, huby, mech, korony, konary.
- Bez krwi (kości stare i czyste), bez symboli religijnych; ambona to podest wokół pnia, nic na niej nie wisi.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Gawra Czarnych Niedźwiedzi v01 (Blender, 29 597 trójkątów, 21 obiektów, obrys 138 × 141 st., bryła
  korzeni 51 st., pień do 17,6 st.), montaż `art/zespol/swiat/gawra-czarnych/v01_montaz.png`.
