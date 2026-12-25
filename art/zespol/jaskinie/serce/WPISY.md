# jaskinie.serce v2 (frostpeak_cave): wpisy do integracji

## Pliki
- `build.py` (bpy) → 45 GLB `cave_heart_<co>_01.glb` (oraz `colossus_02/03/04`, `cliff_02`, `cluster_02`, `mouth_02`, `ribs_02`, `nest_02`); `place.py <view.json>` → `place.json`;
  `light.json`; `montage.py`; `widok.py <view.json>` (tylko podgląd: dolna połowa ścian w materiale ściany, jak w silniku).
- Nowe w v2: `colossus_04`, `strata` (warstwy starego lodu z kamieniami), `mouth_02`, `cradle` (jaja w ścianie), `gnawed` (filar starty przez wije), `prow` (dziób statku), `scales` (zrzucone łuski), `slit` (szpara nieba), `stumps` (złamane żebra przed czaszką). Usunięty `flow`.
- **Liczby**: 131 ustawień, 432 siatki (limit 450), bez `fine` 329 (limit 335), 118,8 tys. trójkątów
  ustawionych, 58,8 tys. unikalnych, największy model 4,0 tys., najwyżej 9 siatek na model, 25 nowych świateł, najwyżej 5 na salę.
- `"lod": "fine"` (103 siatki): `floes`, `crack`, `prints`, `spill`, `treasure`, `druse`, `icicles`, `ledge`, `scales` i małe `cluster`.
- Bez skał z zestawu: cała jaskinia jest z własnego lodu.
- Poprawki po ocenie v2: `skull` (oczodoły wycięte w głąb, okrągłe, bez światła), `shedskin` (leży na posadzce, łuk 5 st. na jasnym garbie; stoi na y = 0,35, nie na wysokości zaspy przy ścianie),
  `claws` (jasna dłoń z kośćmi i kłykciami, przedramię z lodu, szpony ciemne i proste), `colossus` 01–03 (ciała cieniowane po bryle czterema tonami, obwódka o ton ciemniejsza).

## Lód: materiał, kolor, przezroczystość
| Część | Materiał | Kolor | Przezroczystość |
|---|---|---|---|
| `navy` / `deep` / `mid` / `light` / `edge` | Ice | #12294F / #1D4A7C / #2F83A8 / #74C6DA / #BFEFF5 | 0 (głębię robią fazy i jasne krawędzie) |
| `violet` / `lilac` | Ice | #5A41A8 / #A08AE0 | 0 |
| `stone` (kamienie w lodzie) | Slate | #26303F | 0 |
| `skin` (skorupa `heart`, blok `warden`, bryła ze złotem w `hoard`) | Glass | #8FE3F0 | 0,88, bez cienia |
| `membrane` (błona skrzydeł) | Glass | #4FB9D6 | 0,58, bez cienia |
| `shed` / `shed2` (wylinka: z wierzchu / od środka) | Glass | #C6B4E6 / #7F6BC0 | 0,45, bez cienia |
| `dim` / `glow2` / `glow` / `hot` | Neon | #1668B4 / #1B8FD2 / #22B8E6 / #8BEAFA | 0 |
| `vdim` / `vmid` / `vglow` / `vhot` | Neon | #33359A / #4E3FC4 / #6A48E8 / #A98CFF | 0 |
| `sh1` / `sh3` / `sh5` / `sh4` (śpiący w `colossus`: od brzucha do grzbietu; w `sleeper` `sh1` / `sh3` / `sh2` #2C5C9C) | Neon | #17346A / #214A86 / #3176BE / #5CAEE4 | 0: ciemny Neon, żeby lampa przed kryształem ich nie rozjaśniała |
| `sky` / `day` (`slit`) | Neon | #5FB2E2 / #A6DCF6 | 0 |
| `shadow` (`slashes`) | Neon | #132E62 | 0 |

Importer nie bierze przezroczystości: `skin`, `membrane`, `shed`, `shed2` ustawić ręcznie. Przezroczystych siatek jest razem 7. Kryształy `colossus` celowo nie mają szyby: szyba łapała lampę i zasłaniała śpiącego.

## Tag `heart` (bicie co 2,4 s)
- Siatki: `heart_vglow`, `heart_vhot`, `heart_dim`; `colossus*_glow`, `_glow2`, `_vglow`, `_vmid`; `nest*_vglow`, `_vhot` (jaja); `crack_glow` (żyły w lodzie posadzki); `spine_glow` (rdzeń kręgosłupa);
  `cliff*_dim` (żyły); `slashes_glow`; `cradle_vglow`.
- Światła: przy `heart`, `colossus*`, `nest*`, `cradle`, `skull`. Przy `organ` tag `crystal`, przy `hoard`, `prow` i `lantern` tag `lamp`, światło dnia (`mouth` w Szczelinie, `ribs`, `wing`) bez tagu.

## Co zastępuje które buildy (`CaveDress/Heart`)
| Nowe | Usunąć build |
|---|---|
| cliff, cliff_02, slit, lantern, icicles, mouth_02 (1) | CrevasseThreshold |
| colossus ×4 (każdy inny), heart, beam, strata, grove, cluster, ledge, druse, crack, floes (2) | ColossalCrystal_1–4, GuardianBirth_1–4 |
| nest, nest_02, cradle, strata, grove (3) | DragonEggs_1–3, EggShells |
| organ, pipes ×4, strata (4) | IceOrgan, Icefall_1 |
| burrow ×4, shedskin, gnawed ×2, strata (5) | WyrmTraces, RoomTorch_5 |
| hoard, spill, prow, warden, treasure, strata, gnawed (6) | IceHoard_1–3; sekret W24 (tarcza zakonu: pięć płatków i cierń, złamana włócznia w bloku lodu) robi `warden` przy [70,6; 261,6] |
| spine, ribs, ribs_02, stumps, skull, wing (7) | DragonSkeleton, DragonSkull, YoungNest_1–2 |
| claws, sleeper, slashes, prints, scales, strata (8) | VaelgrathTraces, ClawGate, ColdBaskets |
| – | HeartVeins_1–8 (ich rolę ma `crack` i kryształy) |

Zostają: OreVeins, IceShards (rama wyjścia), BarefootSteps_1–2 (sekret Ilvara), portal i brama bossa, „życie” (`snowBeam`, `snowGust`, `drips`, `mist`; `sparkle` przenieść na `heart`).

## Teren: `CaveShapes.byMap.frostpeak_cave` (zmienione w tej gałęzi)
- Wyższe stropy wszystkich sal poza przedsionkiem; Szczelina jest teraz prostokątem 113 × 70 st. (wąwóz); `materials.accent` = Salt (w `light.json` granat o ton jaśniejszy od ściany: pasma lodu zamiast ciemnych schodków ze Slate).
- Cztery filary skalne Kryształowej Hali mają `r = 0` (wpisy zostają, bo numer cechy jest ziarnem szumu). **Scalać razem z modelami.**
- Większe nisze: gniazdo, organy, trzy nory. Na końcu `features`: zatoka skarbu, dwie małe nisze przy szczęce smoka, 19 zasp (żadnej na osi z = 0).
- **Odświeżyć `tests/fixtures/caveShapes.luau`**: `lune run tools/maps/fixture_caveshapes.luau` (pada tylko „matches the frozen shapes”). Eksport wiki (`wikidump --check`) nie dokończył się w 60 s: sprawdzić przy scalaniu.
- v2, na końcu `features`: cztery głębokie wnęki za kolosami, wnęka na dziób statku, sklepienie nad czaszką; zatoka skarbu `r = 18`; tunel z Kryształowej Hali do Smoczych Żeber ma `h = 34` (z progu hali widać czaszkę); `skyhole` łamany. **Kolosy bez tych wnęk stoją w skale: scalać razem.**
- Spawnery bez zmian; żyły rudy przesunęły się razem ze ścianami (kilka st., w Smoczych Żebrach i Skarbcu na inne miejsce).

## Kolizje
- Smocza Droga (z = 0): na niej nic poza rzeczami ponad 14 st. (żebra, kręgosłup, czaszka, serce, belki, łuki przejść).
- Pełne (Hull/Box): `colossus` (pień i kryształ boczny), `grove`, `cluster`, `cliff`, `organ` (ściana piszczałek i naciek), `pipes`, `strata`, `gnawed`, `cradle`, `prow`, `hoard`, `treasure`, `warden`, `sleeper`, `slashes`; `nest` i `nest_02` (stopa z kryształów).
- `colossus` ×4: Hull całej bryły (wnętrze jest puste, nie wpuszczać tam gracza). `scales`: jedna niska bryła.
- `ribs`, `stumps`: tylko dwie stopy do 14 st.; `skull`: tylko dwie gałęzie żuchwy (stoją w łuku kontroli wolnych miejsc: poza rdzeniem sali i poza korytarzem), pod zębami 14+; `claws`: dwie łapy, wolne światło 30 między czubkami szponów; `mouth`, `mouth_02`: dwa piony, wolne 24 (27 na osi) × 20.
- `burrow`: pierścień bez kolizji w środku, tył ślepy (blokuje skała). `wing`: bez kolizji poza zaspą.
- Bez kolizji: `heart` (najniższy punkt 18 st. nad drogą), `beam`, `slit`, `spine`, `ribs_02`, `druse`, `icicles`, `ledge`, `shedskin`, `floes`, `crack`, `prints`, `spill` (≤ 0,5 st.), `lantern`, wszystko z Neonu.

## Ryzyka
- Podgląd nie rysuje bramy bossa: obejrzeć `claws` razem z nią (łapy stoją na x = 390).
- Śpiący to bryły w otwartej komorze kryształu: gracz stojący tuż przy ścianie i patrzący z ostrego boku zobaczy wnętrze komory; cały widok zależy od wnęk w terenie.
- Woksel terenu ma 4 st.: brzegi nisz będą grubsze niż w podglądzie, więc tył gniazd, nor i organów może wejść głębiej w ścianę.

## Poprawki po zrzutach z gry (2026-12-24, gałąź `zespol/jaskinie/serce-gra`)
Gdzie ta część mówi co innego niż wyżej, obowiązuje ta część.
- **Teren wspólny** (`light.json`): lód i ściany o ok. 28 % ciemniejsze i mniej nasycone (`Ice` #264458, `Glacier` #223850, `Salt` #254059, `Slate` #26344A), śnieg `Snow` #66768A (był #A9BCD4). `tools/kit/cave_models.py`: `DARK['frostpeak_cave'] = 0.04`, bo wspólny próg jasności podłóg (`GROUND`) rozjaśniałby je z powrotem.
- **3 Wylęgarnia**: nowy `shells` (rozbite skorupy jaj w gniazdach lodu, ×2) zamiast `strata` przy 180 st. i `cluster_02`. Kamienie w `strata` i `mouth_02` są granatowe, nie czarne (4 i 3 siatki).
- **5 Nory**: `burrow` od nowa: postrzępiony wylot w skale (`cliffr` Glacier, `slate` Slate), czarne gardło (`pit`, Neon #04080F), mała nora obok, śnieg na progu. Trzy sztuki różnej wielkości, sople tylko z jednej strony (dwa równe wyloty z rzędem sopli wyglądały jak twarz). Nowy `trail` (ślad pełzania, ≤ 0,5 st., `fine`, bez kolizji) ×2 zamiast `floes`.
- **6 Skarbiec**: `hoard` od nowa, na osi wejścia z Organów (kierunek 349 st.), złoto w trzech tonach (`goldd` / `gold` Pebble, `goldl` Metal), skrzynie, tarcza, korona, dzbany, sztabki; bez szklanego bloku. Po bokach `treasure` ×2. Nisza skarbu w `CaveShapes` przesunięta na (105, 141), r = 23, h = 44, dwie nisze nor na (107, -156) i (97, -121) (**scalać razem**, `tests/fixtures/caveShapes.luau` odświeżony). Zdjęte: `gnawed`, `cluster`, `ledge` tej sali.
- **7 Smocze Żebra**: kość #8E8574 / #655E52 / #B5A98F z pęknięciami `bone2` (`mottle`, `fissure` w `build.py`). Nad wejściami z Nor i Skarbca wiszą dwie pary `ribs_02` ułamane wysoko (najniżej ok. 32 st.), cała para przesunięta na x = 158; zdjęta druza `cluster_02` przy wejściu ze Skarbca. Światło dnia 0,7–0,9 i zasięg 40 (było 1,25–1,6 i 46–74).
- Rzeczy wiszące (`hang=True`) o 1,5 st. wyżej.
- **Liczby**: 125 ustawień, 422 siatki, bez `fine` 326, 59,9 tys. unikalnych trójkątów.
- Eksport wiki (`npm run data`) nie był puszczany: zmienił się `CaveShapes`.

### Druga poprawka sal 3 i 5 (po krytyku; ma pierwszeństwo przed punktami wyżej)
- **3 Wylęgarnia**: `nest` ok. 1,6 raza większe w kadrze ([2,15; 1,3; 2,0], z = -306,5), środkowe jajo dodatkowo +24 %; nisza w `CaveShapes` r 16 → 27, h 30 → 44 (**scalać razem**). Druza nad gniazdem usunięta. `druse` (wszystkie sztuki) wyrasta teraz z garbu skały (`cliffr`, Glacier), nie z płasko ściętej bryły. `cradle` przesunięta na 328 st. Przednia skrzynka kolizji gniazda jest płytsza (`SOLID` w `tools/kit/cave_models.py`).
- **5 Nory**: `burrow` to jeden duży otwór na osi wejścia: postrzępiony, trzy cofnięte pierścienie skały w ciemniejących tonach (`slate2`, `slate3`), tunel skręca w bok; obok tylko zasypana szpara przy posadzce. Druga duża nora z tego kadru zdjęta (dwie obok siebie wyglądały jak oczodoły), w jej miejscu `cluster_02`; druza stropu zdjęta, bo zasłaniała otwór. Nisze nor: (107, -156) r = 21, h = 36 i (24, -187) r = 10, h = 20.
- `trail` usunięty (wyglądał jak krawężnik). `shedskin` od nowa: wylinka 75 st. wychodzi z otworu, pasy z ciemnymi fałdami, ogon z płetwą; materiał Fabric (`shed` / `shed2` / `shedl`), **nieprzezroczysta** (tabela materiałów wyżej jest w tym miejscu nieaktualna), bez kolizji.
- **Liczby**: 121 ustawień, 418 siatek, bez `fine` 329, 59 980 unikalnych trójkątów, 26 świateł.

### Trzecia poprawka (gałąź `zespol/jaskinie/serce-gra3`; ma pierwszeństwo przed punktami wyżej)
- **3 Wylęgarnia**: jaja w `nest`, `nest_02`, `cradle` mają własne kolory (`OWN` / `EGGS` w `build.py`, nazwy części bez zmian): siatka #C062E6 / #E48EEA, łuski #4A3870 / #8672B8, światła przy nich różowe #E29AFF. Za potworami zaspa (nowy `drift` na końcu `features`) i blade `pipes` przy 216 st. (`fine`).
- **4 Organy i wszystkie przejścia `mouth_02`** (8 sztuk): skała z „pyskiem i okiem” to była ta brama. Nowa: pionowe płyty różnej wysokości i trzy kliny między nimi, bez kamieni w nadprożu i bez sopli pod nim.
- **5 Nory**: mniejsza nora (221 st.) o ok. 1/3 mniejsza, obrócona o 24 st. i zatkana lodem (`cluster`); duża ma jasne, zaśnieżone dno, skałę na końcu zamiast czerni (materiału `pit` już nie ma) i słabe niebieskie światło w głębi.
- **6 Skarbiec**: `hoard` przy 50 st. (nisza w `CaveShapes` na (90, 185), **scalać razem**), większy; `treasure` przy 14 i 340 st., `spill` za skarbem. Zrzut z gry był od strony Smoczych Żeber: stamtąd skarb jest teraz na lewo od osi, od strony Organów na prawo. Złoto: #38230F / #8E6424 / #CF9A40, więcej ciemnych bruzd, dzbany i kielichy żebrowane (`flutes`).
- **Liczby**: 123 ustawienia, 423 siatki, bez `fine` 330, 59556 unikalnych trójkątów, 27 świateł. `tests/fixtures/caveShapes.luau` odświeżony; wiki nie.

### Czwarta poprawka (gałąź `zespol/jaskinie/serce-gra3`; ma pierwszeństwo przed punktami wyżej)
- **`mouth_02` od nowa** (8 przejść): bryła skały wokół krzywego łuku, brzeg wpuszczony w ścianę, więc narożniki nad słupami są pełne (poprzednia wersja była z boku słupem z poziomą belką). Trzy kliny opadają na słupy; lewy słup to stopniowane płyty skalne, prawy to zamarznięty spływ. Tony: `cliffr` Glacier, `slate` Slate, `mid` Ice (zamiast `navy` / `deep` / `edge`). 362 trójkąty (było 480), bez zębów i sopli. Kolizja: dwa słupy, wolne 25,9 na osi.
- **Przejście Skarbiec – Smocze Żebra**: brama przesunięta na (79,3; 144,4), obrót -5 st. (była 82; 139, -26,6): ściana jest tam skośna i lewa połowa łuku siedziała w skale.
- **4 Organy**: kurtyna za `pipes` (5 sztuk, też sala 3) z ciemnego lodu `deep` / `mid` zamiast Neonu `dim`: nie ma płaskich jasnych plam, o 5 siatek mniej. Światło w lodzie zostaje tylko w dużych organach.
- **5 Nory**: głąb nory w najciemniejszych tonach (`slate2`, `slate3`), światło w głębi 2 → 1,1. **6 Skarbiec**: talerz i kielichy w `treasure` i `hoard` bez ciemnych pasów.
- **Liczby**: 123 ustawienia, 418 siatek, bez `fine` 326, 59438 unikalnych trójkątów, 27 świateł. `CaveShapes` bez zmian.

### Piąta poprawka: sala 2 (gałąź `zespol/jaskinie/serce-r07`; ma pierwszeństwo przed punktami wyżej)
- **Smugi na stropie** to był materiał terenu: poziome pasy `accent` (Salt) co 9 st., na prawie płaskim stropie rozlane w plamy jak chmury. `CaveShapes.byMap.frostpeak_cave.materials.accent` = Glacier (w całej jaskini). **Scalać razem z modelami.**
- Nowy `vault`: dziewięć żeber skalnych i pierścień wokół serca, wpuszczone w strop (wysokości z terenu w `VAULT`), 1 siatka, 720 trójkątów, bez kolizji. Po zmianie stropu sali przeliczyć `VAULT`.
- **Kolor**: światło ogólne, mgła i teren szarobłękitne (`light.json`, cała jaskinia), nie ciemniejsze niż były; sala 2 w `Ambience`: nasycenie -0,1, prawie biały odcień. Modele wspólne z innymi salami mają w sali 2 własne kolory przez `paint` (`HALL`, przy progu ciemniejsze `NEAR`, posadzka `FLOOR` w `place.py`), inne sale bez zmian.
- **Kolosy**: wnętrze z ciemnego lodu zamiast Neonu (`CALM` w `build.py`); wij i smok narysowane od nowa (głowa z rogami i paszczą, kolce, rozpostarte skrzydło), jasny kamień z cienką świecącą obwódką. Światła 40 st. zamiast 54, blade.
- **Serce**: jaśniejszy fiolet, pęknięcia świecą.
- **Liczby**: 124 ustawienia, 418 siatek, bez `fine` 326, 59464 unikalnych trójkątów, 27 świateł. Paczkę `cave_pack_heart_01.glb` trzeba wgrać od nowa. Wiki nie eksportowana.

## R09 (druga strona sal): sale 1, 4, 5, 6, 8 (ma pierwszeństwo przed punktami wyżej)
- **`strata` zostaje tylko w sali 2** (tam bez zmian). W salach 4, 6, 8 zastępuje ją `icewall`: wybrzuszenie lodowca z wnęką 32 × 24, brzeg wchodzi 9 st. w skałę. W sali 5 `strata` zdjęta.
  We wnęce stoi osobny model: `icedrake` (sala 4: ciemny smok przed światłem w lodzie), `icehoard` (sala 6: złoto, skrzynia, korona wrośnięte w lód), `icearms` (sala 8: broń i tarcze pokonanych).
- **Sala 5**: `burrow` przy 231 st. powiększony (drugi wylot nory), wychodzi z niego `shedskin_02` (krótsza, odwrócona w drugą stronę wylinka). `cluster`, który go zatykał, zdjęty.
- **Sala 1**: belka z ząbkami to `IceShards` ze starego generatora; dopisany do listy zastąpionych w `tools/kit/cave_models.py`. Nowy `exitfall`: zamarznięta kaskada wokół wyjścia, wolne 26 × 21, za łukiem portalu (x = -381).
- Sala 4: `pipes` z azymutu 180 na 166, `ledge` z 180 na 164; `pipes` przy 322 ma `fine`.
- `CaveShapes`: nisza nory (24; -187) r 10 → 14, h 20 → 27; nowa na końcu (30; 116) r 16 h 26. W sali 4 celowo bez niszy: przesuwała żyłę rudy za ścianę lodu. `tests/fixtures/caveShapes.luau` odświeżony, suma w `terrainprint` bez zmian.
- `build.py`: `turn_out()` i `cull()` (jak w Norze) usuwają ściany, których nie widać; kolosy i modele ze szkłem są z tego wyłączone (`NO_CULL`).
- **Import**: `do_importu/cave_pack_heart_01.glb` od nowa, razem z kodem i terenem.
- Liczby: 127 ustawień, 427 siatek, bez `fine` 332, 59 305 unikalnych trójkątów, 31 świateł (sale 1–8: 3, 5, 4, 3, 4, 4, 4, 4).

### R09, poprawki po krytyku (ma pierwszeństwo przed sekcją wyżej)
- **Sala 4**: `icewall` + `icedrake` → jeden model `icetomb`: osunięte płyty lodu, poszarpana wnęka (nie owal, bez sopli i kryształów z sal 6 i 8), w niej zwinięty śpiący smok (bryła, trzy odcienie łupka `drk1`–`drk3`, pysk i oko zamknięte), przed zadem jaśniejsza pęknięta płyta. Tło bez Neonu. Żyła rudy (-184; 205) stoi wolna między płytami.
- **Sala 5**: `shedskin_02` → `digger`: żywy wij wszedł głową w norę, na wierzchu został ogon z płetwą, obok wyrzucony lód. Druga wylinka usunięta, `shedskin` ma tylko jedną postać. Światło przy tej norze z turkusu na blade.
- **Sala 6**: korona obrócona, wypełniona monetami, jasny kamień pod każdym zębem (nowa część `gem` w `icehoard`); ta sama korona w `hoard` i `treasure`.
- **Sala 8**: tarcze, włócznie i topór wrośnięte w garby lodu od dna wnęki; zakrzywione ostrze zdjęte. `icewall` stoi już tylko w salach 6 i 8, sople i część kryształów wyszły z niego do `icehoard`.
- Usunąć ze Studia: `cave_heart_icedrake_01`, `cave_heart_shedskin_02`. Paczka `cave_pack_heart_01.glb` od nowa.
- Liczby: 126 ustawień, 430 siatek (limit 450), bez `fine` 335 (limit 335, bez zapasu), 59 684 unikalnych trójkątów, 31 świateł.
