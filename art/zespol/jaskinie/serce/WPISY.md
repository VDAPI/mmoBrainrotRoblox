# jaskinie.serce v1 (frostpeak_cave): wpisy do integracji

## Pliki
- `build.py` (bpy) → 37 GLB `cave_heart_<co>_01.glb` (oraz `colossus_02/03`, `cliff_02`, `cluster_02`, `ribs_02`, `nest_02`); `place.py <view.json>` → `place.json`;
  `light.json`; `montage.py`; `widok.py <view.json>` (tylko podgląd: dolna połowa ścian w materiale ściany, jak w silniku).
- **Liczby**: 140 ustawień, 450 siatek (limit 450), bez `fine` 331 (limit 335), 127,9 tys. trójkątów
  ustawionych, 49,9 tys. unikalnych, największy model 4,4 tys., najwyżej 8 siatek na model, 25 nowych świateł, najwyżej 5 na salę.
- `"lod": "fine"` (119 siatek): `floes`, `crack`, `prints`, `spill`, `treasure`, `druse`, `icicles`, `ledge` i małe `cluster`.
- Bez skał z zestawu: cała jaskinia jest z własnego lodu.

## Lód: materiał, kolor, przezroczystość
| Część | Materiał | Kolor | Przezroczystość |
|---|---|---|---|
| `navy` / `deep` / `mid` / `light` / `edge` | Ice | #12294F / #1D4A7C / #2F83A8 / #74C6DA / #BFEFF5 | 0 (głębię robią fazy i jasne krawędzie) |
| `violet` / `lilac` | Ice | #5A41A8 / #A08AE0 | 0 |
| `skin` (skorupa `heart`, blok `warden`) | Glass | #8FE3F0 | 0,88, bez cienia |
| `membrane` (błona skrzydeł) | Glass | #4FB9D6 | 0,58, bez cienia |
| `shed` (skóra wija) | Glass | #B9A6DC | 0,38, bez cienia |
| `dim` / `glow2` / `glow` / `hot` | Neon | #1668B4 / #1B8FD2 / #22B8E6 / #8BEAFA | 0 |
| `vdim` / `vmid` / `vglow` / `vhot` | Neon | #33359A / #4E3FC4 / #6A48E8 / #A98CFF | 0 |
| `shadow` (śpiący w lodzie) | Neon | #132E62 | 0: ciemny Neon, żeby lampa przed kryształem nie rozjaśniała cienia |

Importer nie bierze przezroczystości: `skin`, `membrane`, `shed` ustawić ręcznie. Przezroczystych siatek jest razem 5.

## Tag `heart` (bicie co 2,4 s)
- Siatki: `heart_vglow`, `heart_vhot`, `heart_dim`; `colossus*_glow`, `_hot`, `_vglow`, `_vhot`; `nest*_vglow`, `_vhot` (jaja); `crack_glow` (żyły w lodzie posadzki); `spine_glow` (rdzeń kręgosłupa);
  `cliff*_glow`; `slashes_glow`; `shedskin_vmid`.
- Światła: przy `heart`, `colossus*`, `nest*`, `skull`. Przy `organ` tag `crystal`, przy `hoard` i `lantern` tag `lamp`, światło dnia (`mouth` w Szczelinie, `ribs`, `wing`) bez tagu.

## Co zastępuje które buildy (`CaveDress/Heart`)
| Nowe | Usunąć build |
|---|---|
| cliff, cliff_02, lantern, icicles, mouth (1) | CrevasseThreshold |
| colossus ×4, heart, beam, grove, cluster, ledge, druse, crack, floes (2) | ColossalCrystal_1–4, GuardianBirth_1–4 |
| nest, nest_02 ×2, grove (3) | DragonEggs_1–3, EggShells |
| organ, pipes, grove (4) | IceOrgan, Icefall_1 |
| burrow ×4, shedskin (5) | WyrmTraces, RoomTorch_5 |
| hoard, spill, warden, treasure (6) | IceHoard_1–3; sekret W24 (tarcza zakonu: pięć płatków i cierń, złamana włócznia w bloku lodu) robi `warden` przy [70,6; 261,6] |
| spine, ribs, ribs_02, skull, wing (7) | DragonSkeleton, DragonSkull, YoungNest_1–2 |
| claws, sleeper, slashes, prints (8) | VaelgrathTraces, ClawGate, ColdBaskets |
| – | HeartVeins_1–8 (ich rolę ma `crack` i kryształy) |

Zostają: OreVeins, IceShards (rama wyjścia), BarefootSteps_1–2 (sekret Ilvara), portal i brama bossa, „życie” (`snowBeam`, `snowGust`, `drips`, `mist`; `sparkle` przenieść na `heart`).

## Teren: `CaveShapes.byMap.frostpeak_cave` (zmienione w tej gałęzi)
- Wyższe stropy wszystkich sal poza przedsionkiem; Szczelina jest teraz prostokątem 113 × 70 st. (wąwóz); `materials.accent` = Glacier (znikają ciemne schodki z Slate).
- Cztery filary skalne Kryształowej Hali mają `r = 0` (wpisy zostają, bo numer cechy jest ziarnem szumu). **Scalać razem z modelami.**
- Większe nisze: gniazdo, organy, trzy nory. Na końcu `features`: zatoka skarbu, dwie małe nisze przy szczęce smoka, 19 zasp (żadnej na osi z = 0).
- **Odświeżyć `tests/fixtures/caveShapes.luau`**: `lune run tools/maps/fixture_caveshapes.luau` (pada tylko „matches the frozen shapes”). Eksport wiki (`wikidump --check`) nie dokończył się w 60 s: sprawdzić przy scalaniu.
- Spawnery bez zmian; żyły rudy przesunęły się razem ze ścianami (kilka st., w Smoczych Żebrach i Skarbcu na inne miejsce).

## Kolizje
- Smocza Droga (z = 0): na niej nic poza rzeczami ponad 14 st. (żebra, kręgosłup, czaszka, serce, belki, łuki przejść).
- Pełne (Hull/Box): `colossus` (pień i kryształ boczny), `grove`, `cluster`, `cliff`, `organ` (stopnie i ściana piszczałek), `pipes`, `flow`, `hoard`, `treasure`, `warden`, `sleeper`, `slashes`; `nest` i `nest_02` (stopa z kryształów).
- `ribs`: tylko dwie stopy do 14 st.; `skull`: tylko dwie gałęzie żuchwy (stoją w łuku kontroli wolnych miejsc: poza rdzeniem sali i poza korytarzem), pod zębami 14+; `claws`: dwie łapy, wolne światło 31 × 28; `mouth`: dwa piony, wolne 24 (27 na osi) × 20.
- `burrow`: pierścień bez kolizji w środku, tył ślepy (blokuje skała). `wing`: bez kolizji poza zaspą.
- Bez kolizji: `heart`, `beam`, `spine`, `ribs_02`, `druse`, `icicles`, `ledge`, `shedskin`, `floes`, `crack`, `prints`, `spill` (≤ 0,5 st.), `lantern`, wszystko z Neonu.

## Ryzyka
- Podgląd nie rysuje bramy bossa: obejrzeć `claws` razem z nią (łapy stoją na x = 390).
- Cienie śpiących są płaskie, 0,3 st. przed ścianą kryształu: z ostrego boku widać krawędź; w Neonie z bloomem ciemny kontur może się lekko rozmyć.
- Woksel terenu ma 4 st.: brzegi nisz będą grubsze niż w podglądzie, więc tył gniazd, nor i organów może wejść głębiej w ścianę.
