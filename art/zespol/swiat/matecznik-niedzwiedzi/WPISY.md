# Wpisy do plików wspólnych: swiat.matecznik-niedzwiedzi v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu duża
i wysoka (lekcja z R13: „trochę wyżej, więcej klifów”).

## Co to jest
Niedźwiedzi Jar: dom brunatnych niedźwiedzi, ostatnie i najbardziej okazałe expowisko Szepczących Łąk
(`meadows_bearridge`, 16–20; PLAN §10: „wodospad, legowisko w jaskini pod skałą, rozbity ul z miodem”). Bez budynków.
- **Klify** z szarej skały gną się podkową wokół zielonego dna. Z tyłu mają 50–62 studów, ramiona schodzą ku wejściu do
  ok. 20. Są na nich przypory, nawisy, półki z mchem, zasłony mchu i małe świerki.
- **Wodospad** 41 studów (z tyłu po lewej) spada z wcięcia w koronie, rozbija się o półkę na 17 i wpada do stawu.
  Ze stawu wzdłuż lewej ściany wypływa płytki strumień.
- **Gawra** (z tyłu pośrodku): jaskinia 13 studów w głąb pod ogromnym nawisem skalnym, który wystaje jeszcze 12 studów
  przed wejście. W środku legowisko z liści i gałęzi, obok mniejsze dla młodych.
- **Wylot Jaskini Mchów** (z tyłu po prawej): omszały łuk nad prawdziwym wejściem do jaskini.
- **Dąb z miodem** (po prawej): martwe, wydrążone drzewo z plastrami w dziupli; bursztynowy miód ścieka po pniu, na
  ziemi dwa rozbite gniazda dzikich pszczół, trzecie leży w rozwidleniu konara.
- Cztery pnie ze śladami pazurów, 9 krzaków borówek (granatowe jagody), powalony świerk jako naturalny most, omszałe
  głazy, 16 świerków i 5 starych dębów na koronie, czyste ości przy stawie, stare kości i czaszka jelenia przed gawrą.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud): **24 848 trójkątów** (limit ~30 000, każda siatka < 5 000), 20 obiektów
  `jar_<element>` + sześcian 1 stud `world_bear_ravine_01__ref` w początku sceny (znacznik, nie renderować). Każdy obiekt
  ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu:

  | obiekt | trójkąty | co to jest |
  |---|---|---|
  | `klif_l`, `klif_t`, `klif_p` | 1404, 732, 820 | klify: lewe ramię, tył, prawe ramię |
  | `korona` | 1054 | murawa na klifach, zewnętrzna skała, turnie, głazy na końcach ramion |
  | `gawra` | 366 | jaskinia niedźwiedzi i nawis |
  | `legowisko` | 1064 | liście i gałęzie |
  | `jaskinia` | 446 | łuk i ściany wylotu Jaskini Mchów |
  | `mrok` | 2 | czarna zasłona w głębi wylotu, **w grze pominąć** |
  | `wodospad` | 918 | kurtyna, piana, mokre skały, źródło na koronie |
  | `woda` | 174 | tafla stawu i strumienia |
  | `dno` | 2060 | trawa, ścieżka, żwir, koryto |
  | `swierki`, `deby` | 2712, 1516 | drzewa |
  | `pnie` | 2330 | pnie z pazurami, most, kłody, pniaki |
  | `barc` | 2673 | dąb z miodem i rozbite gniazda |
  | `glazy`, `krzewy`, `kosci` | 1304, 1708, 687 | głazy i piarg, borówki, ości i kości |
  | `runo`, `pnacza` | 2406, 472 | paprocie, trawa, kwiaty, trzciny; zasłony mchu |

- Proponowana nazwa: `world_bear_ravine_01` (Data/WorldModels, rola `"camp"`, mapa `meadows`).
- Układ (Blender (x, y, z) → gra (x, z, −y)): początek = środek dna na poziomie gruntu, +Y = tył podkowy, wejście od −Y.
  Obrys x −74.5…64.4, y −66.8…64.9 = **139 × 132 studów**; dno koryta −1.4, dno stawu −2.8, najwyższe drzewo 90.5.
- Punkty: środek stawu (−23, 19.5), stopa wodospadu (−29, 31), gawra (−1, 45), wylot Jaskini Mchów (30, 29), dąb
  z miodem (35.5, −11), most (−46, −30.5) → (−19.5, −24).
- Nowe kolory (do `KitColors`):
  - skała: `skala` #6B7075, `skala2` #5C6168, `skala3` #7C8083, `skala_c` #4E545B, `skala_m` #343B40 (mokra, chrop. 0.4),
    `ciemny` #23262A, `mrok` #050608, `zwir` #8B867B, `zwir2` #77736A, `piasek` #A79E86;
  - ziemia i zieleń: `trawa` #557A45, `trawa2` #4A6D3D, `trawa3` #648A4C, `ziemia` #6B5B46, `ziemia2` #5F5242, `dno`
    #5E6358, `mech` #4F7440, `mech2` #5F8449, `mech3` #3F6136, `igly` #24442F, `igly2` #2F5438, `igly3` #1F3A29, `lisc`
    #4F7A3A, `lisc2` #5F8A40, `lisc3` #426832;
  - woda: `woda` #1F6A74, `woda_p` #3F8F9A, `woda_j` #8CC4D2, `piana` #E4F1F5 (w grze przezr. ok. 0.35 / 0.35 / 0.4 / 0.2);
  - drewno i liście: `kora` #4A3A2E, `kora2` #3B2E26, `kora_s` #7A6C5C, `drewno_j` #CDB594, `prochno` #241A14, `liscie`
    #8C7446, `liscie2` #6F5A3A, `liscie3` #A89052, `huba` #C98B4A;
  - miód i gniazda: `miod` #F0AE24, `miod2` #FFD25E (chrop. 0.12, lekko świecą: SmoothPlastic/Glass, nie Neon),
    `plaster` #E3B64C, `plaster2` #96702A, `ul` #B79A66, `ul2` #96794C;
  - drobne: `jagoda` #3E4A9A, `jagoda2` #5B4A8E, `kwiat_b` #F2EFE6, `kwiat_z` #EAC94A, `kosc` #E6DFCE, `kosc2` #CEC5B0,
    `oczodol` #2A2420.
- Światła (Blender; bez latarni, to dzikie miejsce): gawra (−1, 40, 8) i (0, 50, 7), ciepłe #FFE0B0, słabe, zasięg ~16;
  dziupla z miodem (31, −13, 8.5), #FFC060, zasięg ~12. Efekty gry: mgiełka i plusk pod wodospadem, pszczoły przy dębie.
- Niedźwiedzie i postać na renderach służą tylko do pokazania skali, nie ma ich w GLB.

## Ustawienie w grze (sprawdzone na danych, do obejrzenia w Studio)
- Model pasuje do **istniejącej misy jaru** (`Data/Terrain/meadows.luau` `ravine`, ostatnie punkty (690, 296) i (718, 300)):
  **at = { x = 716, z = 300 }, rot = 90**, podłoże y ≈ 4.6. Przeliczenie: mapa = (716 + by, 300 + bx).
- Staw, wodospad, strumień, droga i jaskinia leżą tam, gdzie dziś są w grze:
  - staw modelu ma środek na mapie w (735.5, 277), staw terenu `pond` w (738, 278);
  - stopa wodospadu wypada w (747, 271), niecka `plunge` w (745, 269);
  - strumień idzie po linii `brook` (705, 268) → (655, 264);
  - droga 1 (Trakt Kupiecki) wchodzi środkiem i kończy się w (712, 326), na ścieżce modelu do jaskini → `throughRoad = 1`.
- Proponowany wpis obozu:
  - `camp = { area = "meadows_bearridge", kind = "brownBear", plaza = { { 4, -12, 14 } }, gate = { 5, -44 }, door = { 4, -66 } }`;
  - na mapie: plac (704, 304), brama (672, 305), próg (650, 304), czyli na drodze 1;
  - `clear = 84`, `sites = { "waterfall" }`;
  - `ground.samples` np. { 4, −12 }, { 5, −40 }, { 20, −4 }, { 2, 28 };
  - `Data/MeadowsGrounds` `meadows_bearridge`: `camp = { kind = "brownBear", sizes = SMALL, at = "waterfall", dx = -38, dz = 34 }`.
- `build.py` sprawdza promieniami, że plac r 14, pas x 2…7 od placu do wejścia i ścieżka do jaskini są płaskie i puste.
- **Punkt odrodzenia trzeba przenieść.** Dziś (680, 322) to Blender (22, −36): wejście do jaru, 30 studów od środka placu
  (krąg ma r 35). Propozycja: **(590, 284)**, płasko (y 3.9), 10 studów od drogi, 14 od strumienia, 60 od wejścia.
  Zmienić w `avoidSpots()` (`Data/Areas/meadows.luau`) i w `Build.spawnPoint` (`Layouts/meadows.luau`), dodać `flats` r 10.
- `avoid` przy `waterfall` (r 30) powiększyć do ok. 78 wokół (716, 300).
- Inne miejsca nie kolidują: myśliwy Borys (623, 368) i jego obóz (618, 376) są 115–124 study od środka, najbliższy model
  (`bandit_camp`) 404, żadna kotwica zadań nie leży bliżej niż 150, a wschodni skraj modelu (x ≈ 781) jest w obrysie krainy.

### Co zastępuje
- `replacesBuilds = { "Waterfall", "FallsLedge" }`:
  - `Waterfall`: proceduralny wodospad z `Logic/MeadowsGen/Water.luau`;
  - `FallsLedge`: półka z kamieni i wędka Borysa za wodospadem, z `Landmarks.luau`.
- **Górny strumień** `upperBrook` (`streams` nr 3) i `UpperFalls` (`Dressing.luau`) też muszą zniknąć: woda dochodziłaby na
  y 26 do zewnętrznej skały modelu, a próg modelu jest na y ≈ 46. Wodospad modelu ma własne źródło między głazami na
  koronie. `Water.fallGeometry()` i `tests/waterfall.spec` czytają ten strumień, więc wymagają zmiany.
- Proceduralne legowiska `BearDen_1…3` (`Landmarks.luau` `bearDens`, (704, 476), (610, 610), (720, 690)) stoją na
  płaskowyżu na południu i **zostają**; kotwica `bear_den` (700, 470) też. Można ją przenieść przed nową gawrę
  (Blender (0, 33) → mapa (749, 300)) razem z usunięciem `BearDen_1`, ale to zmiana miejsca zadania `side_den`.
- Sceny `Ground_*_meadows_bearridge_*` (ule, kłody z pazurami, jagody, ości) zostają na reszcie expowiska.

### Prawdziwa jaskinia: musi działać
- W misie stoi **wejście do Jaskini Mchów** (`caves`: `meadows_cave`, (745, 330), rot 45, przejście `Tunnel_meadows_cave`,
  dł. 40, przekrój 18 × 19). Prowadzi do jaskini bossa Łąk i musi zostać otwarte.
- Model ma w tym miejscu wylot, Blender (30, 29), w głąb pod kątem 45°, **prześwit 20 × 19.5**, wyłożony skałą na 12 studów.
  `jar_mrok` pominąć (za nią idzie tunel), łuk i ściany bez kolizji w świetle przejścia.
- Kurtyna wody `CaveCurtain` (8.9 studa za progiem) mieści się w wylocie i zostaje. Skały czoła, które rysuje generator
  przejścia (`Logic/WorldGen/Tunnel`), sprawdzić w Studio: mogą się nakładać na łuk modelu.
- Gawra niedźwiedzi to osobna, ślepa jaskinia (13 studów), bez portalu.

## Teren
- Dno misy jest już na poziomie modelu (−0.3…0 względem y 4.7), płaskowyż wokół sięga 22–32 nad dno i chowa tył klifów,
  więc **nie trzeba nowych wzgórz**; korona wystaje 20–40 ponad płaskowyż i jest obrobiona z każdej strony.
- **Wycięcia** (`holes`, `rect = true`, depth 0.1), bo ściana terenu stoi dziś bliżej niż klif modelu:
  - lewy brzeg: { x = −49, y = −14, rx = 8, ry = 46 };
  - róg za stawem: { x = −38, y = 32, rx = 13, ry = 12 };
  - gawra: { x = −1, y = 48, rx = 14, ry = 12 }.
- **Rampa** od obozu myśliwego (`BASE_RAMPS` nr 1, góra w (676, 346) = Blender (46, −40)) schodzi tuż przy końcu prawego
  ramienia. Przesunąć jej pierwszy punkt na ok. (670, 354) i obejrzeć styk.
- `jar_dno` i `jar_woda` można pominąć: teren ma tu własną trawę, staw i strumień (woda 1–1.5 studa pod dnem). Jeśli mają
  zostać, teren pod nimi trzeba obniżyć o ok. 0.3, a w korycie i stawie poniżej −1.6 i −3. Kurtyna wodospadu sięga −1.6,
  więc wpada także do wody terenu. W obu wariantach jest jedna tafla wody, nie dwie.

## Kolizje / rozgrywka
- Kolizja: klify (duże pudła wzdłuż łuku), nawis i ściany gawry, łuk jaskini (bez światła przejścia), dąb z miodem (walec
  r 4.2), pnie z pazurami (walce r 1.5), most i kłody, głazy r > 1.5, pniaki, pnie dolnych świerków.
- Bez kolizji: woda, piana, mech, paprocie, trawa, borówki, kości, liście i gałęzie legowiska, plastry, miód, `pnacza`.
- **Strumień jest do przejścia**: w modelu głębokość ok. 0.8 studa, szerokość 9, łagodne brzegi. Teren ma tam dziś
  `depth = 2.6` (nie do brodzenia); dodać na odcinku jaru `shallows = { x = 672, z = 265, r = 34, depth = 1.0 }`.
- Most z pnia: wierzch na wysokości ok. 3–4, można pod niego podejść i wejść od strony głazów.
- Łowisko (727, 262) = Blender (−38, 11) wypada na lewym brzegu stawu; `Logic/FishingSpots` powinno je przeliczyć po zmianach.
- Bez krwi (kości stare i czyste, miód bursztynowy), bez symboli religijnych, nic nie wisi na linach ani belkach.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Niedźwiedzi Jar v01 (Blender, 24 848 trójkątów, 20 obiektów, obrys 139 × 132 st., klify do 62 st.,
  wodospad 41 st.), montaż `art/zespol/swiat/matecznik-niedzwiedzi/v01_montaz.png`.
