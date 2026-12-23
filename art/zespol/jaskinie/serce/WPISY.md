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
