# jaskinie.leze v2: wpisy do integracji

## Pliki
- `build.py <view.json>` (bpy) → 34 GLB `cave_lair_*` (nowy: `slag`); `place.py <view.json>` → `place.json`; `light.json`; `montage.py`.
- `sky_nest / roosts / sands / larder` (niebo, ściana szybu i wieniec wiszących kolumn na krawędzi) są zrobione pod konkretną dziurę w stropie (`rot` 0, y = 0). **Po każdej zmianie terenu tej mapy**:
  eksport (`caveview.luau`) → `build.py` → `place.py`. Reszta modeli jest zwykła (początek = podłoga; `hang` = strop).
- `dragon_body`, `dragon_head`, `dragon_wing_01/02`, `slag` i `queennest` mają wspólny początek: środek pierścienia lawy (272,7, −218,7);
  ogon, stopy, prawe skrzydło i `slag` czytają podłogę i brzeg lawy z eksportu (też: po zmianie terenu zbudować na nowo).
- `"lod": "fine"`: `hang`, `causeway`, `litter`, `scales` i dwie niskie dysze w Kominach. Skał z `skaly/` ta jaskinia nie używa (własne kolumny bazaltu).

## Teren: `CaveShapes.byMap.ashen_lair` (zmienione w tej gałęzi)
- ściany bez pasów łupka; Piaskowe Gniazda całe w piasku, 4 wydmy przy ścianach; piasek pod dziurą Grzęd i wokół pierścienia lawy.
- wyższe: nisza lawy w Kominach, sala i nisza Gniazda; nowa nisza Spiżarni z małą dziurą; ścięty róg, który zasłaniał gniazdo z progu.
- **poprawiony błąd**: półka Grzęd (+8 st.) przecinała przejście Kominy → Grzędy (uskok w środku drogi). Dodana przerwa 170–208 st.
- ostatnia cecha: nisza (217, −145) na szyję szkieletu między barkami a czaszką.
- Lawa, sale i rdzenie bez zmian. Nowe cechy dopisane na końcu listy.
- **Odświeżyć `tests/fixtures/caveShapes.luau`**: `lune run tools/maps/fixture_caveshapes.luau`; do tego czasu pada jeden test („matches the frozen shapes”).

## Inne pliki do poprawy przy wstawianiu
- `Data/Maps`: światło i kolory terenu mapy z `light.json`.
- `Data/Ambience`: można dodać wiatr w nowej dziurze Spiżarni (−96, −206 w układzie `CaveShapes`); istniejące punkty zostają.
- `tests/PerfBudgets` `ashen_lair.lowParts` 170: bez `fine` jest 330 siatek, trzeba podnieść jak przy innych jaskiniach.

## Co zastępuje które buildy (`CaveDress/Lair`)
| Nowe | Zamiast |
|---|---|
| dragon_*, queennest, shaft, stash (sala 6) | QueenNest, QueenTreasure |
| sentinel, roost, fallen | WyvernNests, ClawPillar_1–3, RoomTorch_4 |
| ribs, sandnest, sandfall | WyvernSkeleton, ScorpionBurrows, SandFall |
| harness | CultHarnesses |
| wagon, carcass, stash (sala 5) | Larder_1–4 |
| chimney_01/02 | ImpNest_0–4, SootPrints |
| ballista, scales, litter | ScorchedMaw, CrackedEgg, BlownSand |
| gate | WyvernRibs (rama wyjścia: ta sama oś, `Kit.atPortal`, wolne 24 × 20) |
| organ_01–04, arch, hang, causeway | nowe (gołe ściany, przejścia, strop, bruk z kolumn) |

Zostają: LavaPool, Vent, Crack, LavaMoat (ze światłami), OreVeins, życie (`Kit.life`). **Dwa ślady fabularne W23 są w nowych
modelach**: skrzynia Brokka z wytłoczonym znakiem klanu, górą na okrągłej płytce (`wagon`, część `brass`, u stóp kolumn) i uprzęże kultu z szarym płatkiem oraz skrzynia broni
(`harness`: jedna leży płasko na skrzyni, druga na płycie skalnej; u stóp piasku, na lewo od wielkiej dziury Grzęd).

## Kolizje
- `roost`: Box tylko długich kolumn przy ścianie; `fallen`: Box stosu kolumn; `brood`: Box kopca; `chimney_02`: Box stożków i Box szczeliny.
- Pełne (Hull / Box na model): `organ_01–04`, `wagon` (kolumny do 11 st.), `chimney_*`, `stash`, `ballista`, `carcass` (Box do 6 st.).
- `arch`: dwa Boxy po bokach (model: |x| 12–22, y ±5, z do 20); środek wolny: ok. 21 × 17 st. przed skalą, ucięte kolumny wiszą wyżej. **Nie Hull całości.**
- `gate`: bez kolizji (żebra przy |x| 12,6–16, głazy i kikuty kolumn przy |x| 12,5–20, do 4 st.; środek wolny 24 st.).
- `causeway`: bez kolizji (głowice do 0,45 st. nad ziemią).
- `sentinel`: Box samej wieży (promień 7,6, wys. 20); wywerna, skrzydła i ogon bez kolizji (ogon od 8 st. nad ziemią).
- `dragon_head`: Box kolumn pod czaszką (środek modelu (28, −5), 15 × 14 × 10) i Box czaszki (środek (19, −15, 15), ok. 9 × 22 × 9, obrót −52°).
- `dragon_body`: Box miednicy po lewej (x −33…−20, y 4…20, wys. 14); ogon leży na piasku wokół lawy od lewej do przodu (do 2–4 st. wys., bez kolizji); żebra i skrzydła bez kolizji.
- `queennest`: Hull niskiego wału (wys. 5); jaj nie da się dosięgnąć, wyspa stoi w lawie.
- `harness`: Box skrzyni (5 × 3,5 × 2,6).
- Bez kolizji: `slag`, `hang`, `sky_*` (wieniec wisi ponad 25 st. nad ziemią), `shaft`, `sandfall` (sam strumień; stożek leży na wydmie), `sandnest`, `ribs`, `harness`, `litter`, `scales`.

## Znaczniki
- `beam`, `sky`, `egg`, `egg_m` (żar w pęknięciach jaj i lawa w szczelinie): Neon; `egg` i `egg_m` mogą dostać tag `glow` (powolne tętno).
- **Para** (osie modelu Blendera): `LIFE` w `tools/kit/cave_models.py`; `chimney_02` to teraz wielki komin (wylot 42 st.).
- `fall` można zastąpić emiterem piasku (`sandfall` z `Kit.life` już tam jest).

## Ryzyka
- W grze przez dziury widać prawdziwe niebo: jeśli `sky_*` będzie się gryzło z nocą, wyłączyć je, światła i `shaft` zostawić.
- `shaft` to 3 przezroczyste promienie w jednej siatce (Neon, krycie 0,006 na ścianę, w Studio Transparency ok. 0,98); jasną plamę robi światło nad gniazdem: przy słabym sprzęcie można go ukryć.
- Fragment ogona i `slag` leżą na poziomie piasku z eksportu; po innym wygładzeniu terenu w grze mogą się zagłębić o ok. 0,5 st.

## Poprawka po zrzutach z gry (R05, sale 2, 4, 6)
- **Grzędy**: `perch` + `roostnest` → jeden `roost`: występ z uciętych kolumn wyrastający ze ściany, gniazda 27–31 st. (były 17–21, każde ok. 1,5 raza większe), wysokości 16, 18, 21, 22 i 29 st.
  Nowy `fallen`: szkielet wywerny zwisający z kolumn (lewa strona). Kamienna wywerna ciemna (Slate), o 10–18 % większa, światła stoją za nią; brunatny „zaciek” był
  błoną jej skrzydeł, teraz kolor sadzy. Zdjęte: kiść `hang` i dwa `organ_01`.
- **Gniazdo Królowej**: jaja z ciemnych płyt skalnych z żarem w szczelinach (`egg()`), zwęglone pnie, słabsze lampy (kości się przepalały).
  Nowy `brood` ×3 wzdłuż lewej ściany: kopiec bazaltu, trzy jaja, stare żebra.
- **Kominy**: `chimney_02` to nowy wielki komin (44 st., było ok. 34) ze szczeliną lawy 14 × 15 st. spływającą do sadzawki; kominy z warstw o nierównych wargach, z ciemnymi pęknięciami.
  `CaveShapes`: nisza lawy większa i wyższa (x −49, z −87, r 21, h 43); fixture odświeżony.
- We wszystkich salach jaskini: głowice kolumn (`dust`) ciemniejsze, bo na zrzutach wyglądały jak jasne naklejone paski.
- Liczby: 412 siatek, bez `fine` 329, 59 929 unikalnych trójkątów, światła ≤ 40. **Paczkę `cave_pack_lair_01.glb` trzeba zaimportować od nowa.**
- Rendery `vgra_2/4/6.jpg` mają przyciemnione otoczenie, żeby były bliżej gry; to nadal Blender, nie zrzut.

## Poprawka po drugich zrzutach (R06, sale 2, 3, 5, 6)
- **Schodkowe łaty na ścianach = `hang`** (potwierdzone rzutem na zrzuty): początek stał przy najwyższym stropie, więc na skośnej ścianie kiść tonęła w skale i wystawały same końce.
  Nowy `hang`: mniej, grubsze i dłuższe kolumny, korzenie 9 st. w górę; `place.py: ceil()` przesuwa kiść w głąb sali, aż strop nad nią jest równy (do ok. 5 st.),
  i stawia ją przy najniższym stropie. Z sali 3 obie kiście zdjęte. Druga przyczyna: ucięte kolumny `arch` nad przejściami (sala 2 przy (430, 150), sala 3 po lewej): zdjęte, zostały całe kolumny po bokach wejść. Łata nad wozem to wieniec dziury `sky_larder`: zdjęty (dziura jest mała i z sali jej nie widać).
- **Czarne plamy w piasku** nie są od kształtu wydm. `CaveTerrain.voxels` kładzie materiał podłogi 3 st. w głąb, a `LIFT` (2 st.) zjada z tego większość: gdzie górna komórka jest
  wypełniona w ok. 25–37 %, pod cienkim piaskiem leży bazalt i Roblox go pokazuje (4 z 4 plam na zrzucie to dokładnie takie komórki). Dotyczy każdego zbocza z innym materiałem podłogi, też w innych jaskiniach.
  Tu zakrywa je `drift`: jedna niska siatka piasku (do 0,7 st., środek świata w `build.py`), budowana z eksportu, więc **po zmianie terenu zbudować na nowo**.
  Właściwa poprawka, poza zakresem tej gałęzi: w `voxels` warunek `y + V > c.floor - 3` → `y + V > c.floor - 3 - V` (zawsze pełna komórka materiału podłogi pod wierzchem); potem `drift` można zdjąć.
- **Piaskowe Gniazda**: szkielet szerszy 1,3 raza i wyższy 1,45 raza, bliżej środka i przodem do wejścia, końce w wydmie i pod stożkiem piasku.
- **Spiżarnia**: pudło wozu 1,5 raza większe i niżej, zaklinowane między wysokimi kolumnami; pod nim beczki, skrzynie i worki; skrzynia Brokka przed kolumnami po lewej. Szkielet wołu 1,36 raza większy.
  Kolizja wozu: dwa Boxy w `SOLID` (kolumny do 11 st., ładunek do 3 st.).
- **Gniazdo Królowej**: przed prawą krawędzią ciemnej niszy kolumny (`organ_01`), nad nią kiść `hang`, wieniec dziury z kolumn różnej długości (2–8 st.).
- Kolor `dune` (#FFD28B) jest celowo jasny: gra ściemnia go do koloru piasku terenu.
- **Paczkę `cave_pack_lair_01.glb` trzeba zaimportować od nowa.** `CaveShapes` i fixture bez zmian.
- Rendery `vgra_2/3/5/6.jpg` pokazują teren z wokseli (taki, jaki rysuje gra), ale to nadal Blender, nie zrzut.
- Liczby: 413 siatek, bez `fine` 332, 58801 unikalnych trójkątów, światła ≤ 40.

## Poprawka po krytyku (R06, sale 5 i 6)
- **Lawa w Spiżarni** to nie był model, tylko dwie płaskie deski `Crack_*` z `CaveDress/Kit` i ścieżka lawy w terenie, która wspinała się na zbocze (do ok. 3 st. w górę).
  `CaveShapes`: linia `crack` przesunięta na płaski grunt u stóp ściany. Nowy `fissure` zastępuje `Crack_*` (lista w `cave_models.py`, światło w `place.json`): lawa w trzech tonach
  (`egg`, `egg_m`, nowy `ember`) najwyżej 0,31 st. nad narysowaną podłogą, pod połamanymi płytami czarnej skorupy (do 0,7 st.). **Liczony z eksportu terenu: po jego zmianie zbudować na nowo.**
  W innych salach tego modelu nie ma; krążki `Vent_*` i `LavaPool_*` leżą na płaskiej podłodze, bez zmian.
- **`drift` zdjęty**: przy piasku głębszym o 2 st. (`CaveTerrain`) siatka wokseli nie ma już bazaltu w podłodze sali 3.
- **Gniazdo Królowej**: prawe kolumny o 7,5 st. dalej w prawo; nowy `backdrop` (czarne kolumny wzdłuż tylnej ściany niszy, bez kolizji, też liczony z eksportu); `shaft` zdjęty w tej sali
  (w Piaskowych Gniazdach zostaje); zdjęty `organ_01` przy 330 st., bo zasłania go `backdrop`. Odłamek w ścianie był skrajną kolumną `arch` 4–6: łuk węższy (1,16).
- **`hang`**: każda kolumna pęknięta na trzy części różnej długości (wszystkie sale, ten sam model).
- **Paczkę `cave_pack_lair_01.glb` trzeba zaimportować od nowa.** Fixture `caveShapes` przeliczony, bez różnic.
- Liczby: 415 siatek, bez `fine` 334, 59 881 unikalnych trójkątów, światła ≤ 40. `vgra_3.jpg` jest sprzed tej poprawki.

## Poprawka po zrzutach z wersji 822 (R07, tylko sala 2)
- **Pasy na kominach** brały się z siatki: warstwy na przemian `crust` / `sulfur` (beż) i czarne kliny `hole`, do tego lampy 1,8–2,0. Nowy `spire()`: jedna nieregularna bryła z żłobieniami,
  boczne ujścia, nalot języczkami od wylotu; kolory `bas_m` (Basalt), `lip`, `crack` (ciemny brąz, wąskie rysy). `sulfur` zniknął. Lampy przy kominach 1,0–1,5.
- **Lawa**: `chimney_02` nie ma już płaskiego klina. Wąski spływ `ember` z przerwanym rdzeniem `egg` i żużlem na brzegach schodzi do sadzawki `LavaPool_2` (jej środek w osiach modelu (1,1, −11,5));
  sadzawkę przykrywa ciemnoczerwony kożuch z jasnymi dziurami i płytami skorupy. **Po przesunięciu sadzawki albo komina poprawić `PX, PY`.** Box szczeliny w `SOLID` zmniejszony do stopy komina.
- **Strop**: tylko tu nowy `hang_02` (całe grube kolumny, dłuższe w środku, skośne końce w kolorze kolumny), 1,5 st. głębiej; stary `hang` w innych salach bez zmian.
- **Prawa strona**: „wiszące półki” to jasne głowice (`dust`) `organ_02` w ciemności. Zamiast niego `seam` (przypora z całych kolumn, żar w wąskich pęknięciach, światło 1,3);
  komin z miejsca za plecami gracza (122 st.) stoi teraz między dwoma przejściami (30 st.). Przejście do Piaskowych Gniazd zostaje wolne.
- **Paczkę `cave_pack_lair_01.glb` trzeba zaimportować od nowa.** `CaveShapes`, `light.json` i `Ambience` bez zmian.
- Liczby: 413 siatek, bez `fine` 335, 59 990 unikalnych trójkątów, światła ≤ 40.

## Druga poprawka po krytyku (R07, sala 2)
- **Lawa**: spływ na `chimney_02` ok. 1,4 raza szerszy, jasny rdzeń `egg` zajmuje 64 % szerokości (było 45 %), światło 2,0. Szczeliny w `seam` o 1/3 krótsze i węższe, rdzeń ciemniejszy (`egg_m`), światło 0,8 (zasięg 26).
- **Kominy**: `bas_m` #605046 i `lip` #6E5A4A (o ton jaśniej i cieplej niż w pierwszej poprawce, daleko od dawnego beżu); lampy ciepłe (#DCC2AA) z przodu. `chimney_01` ma głębsze żłobienia i łamane krawędzie.
- **Lewy pierwszy plan**: zamiast komina `organ_03` (niskie schodki kolumn) z ciemnymi głowicami (`paint`). Był tam komin z dymem: jeden emiter mniej.
- **„Kość” po prawej** to żyła srebra z `CaveDress` (`OreVeins`, przy węźle rudy (-115, -26)), nie model. Zostaje, bo pokazuje rudę; w `seam` doszła bryła bazaltu, w której żyła siedzi.
  **Po przesunięciu węzła albo `seam` poprawić bryłę.** Własne Boxy w `SOLID`, żeby przed rudą było wolne miejsce.
- **Jasne pasy** nad lewymi kominami to kolumny `arch` przejścia 2–5, doświetlone lampą komina: lampa przesunięta, kolumny ciemne (`paint`).
- Trójkąty oddały: tył wielkiego komina i dwóch prawych (przy skale), część obrzeża sadzawki, krótsze szczeliny.
- **Paczkę `cave_pack_lair_01.glb` trzeba zaimportować od nowa.** Liczby: 413 siatek, bez `fine` 335, 59 978 unikalnych trójkątów, światła ≤ 40.

## Druga strona sal (R09, sale 1, 2, 4)
- **Kominy, ściana od wejścia (`perch`)**: skalna grzęda z trzech ław zamiast `organ_02` i `organ_04`: gniazdo z trzema jajami (24 st.), osmalona skała za nim, zrzucona skóra skrzydła przewieszona przez krawędź,
  ślady pazurów; jedna ciepła lampa. **Kominy, cypel między przejściami (`moult`)**: cała zrzucona skóra wywerny na skale, zamiast rdzawej iglicy.
  Iglice `chimney_*` szare (`bas_m` #514C4A, `lip` #67605A), ich ciepłe lampy zdjęte; czerwień zostaje tylko od lawy.
- **Wejście (`redoubt`)**: szaniec łowców obok przejścia do Kominów: zwęglone bale i pale, druga balista rozbita na wale, skała z czterema śladami pazurów, jedna latarnia. Cała balista większa (1,45) i na innym tle: `organ_01` za nią zdjęty.
  Płyta w kadrze r1b była balistą, w której stała kamera; po jej przesunięciu ten sam kadr jest wolny.
- **Grzędy (`roost`)**: pod każdym gniazdem filar z kolumn do ziemi, tylko wierzch wystaje. Drugi Box w `SOLID` na ten filar.
- **`cull()` w `build.py`**: wyrzuca ściany, do których nie dochodzi wzrok (styki kolumn, wnętrza stosów), po odwróceniu brył na właściwą stronę (`turn_out`). Ok. 4,6 tys. trójkątów mniej bez zmiany wyglądu; działa na wszystkie modele poza płatami i `sky_*`.
- `wheel` (złamane koło) i spiczasta tarcza były odwrócone tyłem; poprawione. `wagon_01_burnt` (plandeka) dopisany do `BOTH_SIDES` w `sort_imports.luau`.
- **Paczkę `cave_pack_lair_01.glb` trzeba zaimportować od nowa** (z nowym `sort_imports.luau`). `CaveShapes`, `light.json` i `Ambience` bez zmian.
- Liczby: 412 siatek, bez `fine` 334, 59 410 unikalnych trójkątów, światła ≤ 40.

## Poprawka po krytyku (R09, sala 2)
- **`perch`**: skóra skrzydła liczona z kształtu skały (`relief()`): ok. 1/3 leży na półce, reszta zgina się na krawędzi i wisi ok. 0,5 st. od ściany, najdłuższy palec na ziemi. Płaska płyta sadzy i skała za jajami zdjęte;
  zamiast nich całe bazaltowe kolumny (szer. ok. 4,5 st.), ciemne (`bas_d`) tylko za gniazdem.
- **`moult`** od nowa, o 18 % większy w `place.py`: pusta skóra pęknięta wzdłuż grzbietu (ciemne wnętrze, nowy kolor `hollow`, Fabric), skręcona po stopniach skały, głowa na ziemi, lewe skrzydło złożone, prawe opadłe do ziemi.
  Skóra leży przed Boxem w `SOLID` bez kolizji (do ok. 10 st. przed skałą).
- **`cull()`**: w modelach wiszących (`AIR`) nie pomija już punktów niżej niż 1,5 st. pod początkiem. Dotyczyło `roost` (+24 trójkąty) i `sentinel` (+60); `hang` i `hang_02` nic nie straciły (tyle samo trójkątów co na main).
- **`sentinel`**: ogon schodzi teraz po przodzie wieży, od biodra do końca na widoku; przedtem jego górna część chowała się w ścianie i koniec wyglądał na oderwany.
- **Paczkę `cave_pack_lair_01.glb` trzeba zaimportować od nowa.** Liczby: 413 siatek, bez `fine` 335, 59 800 unikalnych trójkątów, światła ≤ 40.

## Druga poprawka po krytyku (R09, sala 2)
- **`moult`**: skóra ma teraz cały ogon: od bioder przez szczyt skały i w dół po jej lewej stronie, coraz cieńszy, koniec leży na ziemi. Rozcięcie na grzbiecie szersze, z grubymi, wywiniętymi brzegami (rurka koloru `shell`);
  wnętrze (`hollow` #7A6B59 zamiast #34302D) jaśniejsze i pofałdowane w poprzek. Lewe skrzydło wychodzi z barku, jak prawe, i wisi na środku skały. Skała szersza z lewej, pod ogonem.
- **`perch`**: skóra skrzydła odsunięta o 0,4 st. od krawędzi półki: skała nie przebija już przez nią („oko”).
- Bez przezroczystości: siatka zasłaniałaby samą siebie w złej kolejności; „papier” robią kolor, fałdy i brzegi.
- **Paczkę `cave_pack_lair_01.glb` trzeba zaimportować od nowa.** Liczby: 413 siatek, bez `fine` 335, 59 947 unikalnych trójkątów, światła ≤ 40.
