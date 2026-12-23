# jaskinie.grota v2: wpisy do integracji

## Pliki
- `field.py` (bryły jako pole odległości: lód, skała i śnieg zlewają się w jedną siatkę) + `build.py` (bpy) → GLB `cave_grotto_*`; `place.py <view.json>` → `place.json`;
  `ground.py <view.json>` → `ground.json` (linie brzegów i droga do tronu, z terenu); `light.json`; `montage.py <katalog renderów> <stopka>` → karta.
- Początek modelu = podłoga; `icicles_*` = strop (nasada siedzi 4 st. w skale); `shaft` = brzeg dziury w stropie (`y` w `place.json`).
- `ground_lake`, `ground_brook`, `ground_pond`, `ground_path` są w układzie mapy: stoją w (0, 0, 0) bez obrotu, wysokości wierzchołków z terenu.
- `"lod": "fine"`: `icicles_*`, `floe_01/03`, `shards`, `tracks`, `bones`, `furbed`, `bankdrift`, `ground_*`.
- Po zmianie terenu: eksport (`caveview.luau`) → `ground.py` → `build.py ground_lake,ground_brook,ground_pond,ground_path` → `place.py` → `cavespots.py --check`.
- **Normalne**: modele z `field.py` mają własne normalne w GLB (gładkie przejście przez granicę dwóch kolorów). Przy imporcie ich nie przeliczać.
- **Poprawki po ocenie (v02)**: `needles`: liny wchodzą prosto na haki (bez zwojów), prawa ma ok. 2 st. zwisu i drugi hak pod gniazdem, wolne końce postrzępione;
  sople trójkami tylko pod wałkami śniegu na krawędziach czap (`eaves` w `build.py`); jaja w dwóch wyższych gniazdach o 1,3 i 1,1 st. wyżej, nic nie przebija wieńca.
  `mammoth`: nasada bliższego ciosu ok. 2 st. w głowie, zakryta 4 kosmykami. Stan: 449 siatek, 59 883 unikalne trójkąty, `cavespots.py --check` 0 złych.

## Lód w grze (materiał, kolor, przezroczystość)
Cały lód jest **nieprzezroczysty** (Transparency 0): nic nie kosztuje dodatkowo.
| Część | Materiał | Kolor | |
|---|---|---|---|
| `abyss` / `ice_d` / `ice` / `ice_l` | Ice | #0E2A45 / #1D4C70 / #2C6F90 / #76B4CE | szczeliny, cień, ciało, sople i cienkie żebra; Reflectance 0,05 |
| `glow_h`, `glow`, `glow_m`, `glow_d`, `glow_n` | Neon | #4FE0E6, #19AFC6, #1A8CA6, #125F80, #0E3D5C | od dna szczeliny do jej brzegu; tło mamuta w 5 stopniach (#19AFC6 to 17%) |
| `sky`, `sky_d` | Neon | #A9CDEC, #5C8DBD | niebo nad szybem i w rozpadlinie `rift`; jeśli gryzie się z prawdziwym niebem, przyciemnić razem |
| `hole` | SmoothPlastic | #0C1119 | głąb nor |
| `rock`, `rock_d`, `snow` | Slate, Basalt, Snow | #343D52, #1D2433, #BCCBDC | |
| teren `Glacier`, `Ice`, `Snow` | teren | z `light.json` `colors` | ciemniejszy niż w v1 |

## Teren: `CaveShapes.byMap.frostpeak_grotto` (bez zmian od v1)
- podłoga Snow (była Glacier), ściany bez pasów łupka; wyższe sale 2 (32 → 42), 3 (36 → 40), 4 (32 → 36), 5 (18 → 23).
- dwa duże lodospady przesunięte naprzeciw wejścia, trzeci (największy, z przeręblem) dopisany; mały przy starym przeręblu zostaje w niszy.
- mała dziura w stropie zostaje w (20, 80), promień 4,5, bez modelu; wielka (67, 79), promień 11, w niszy o wys. 52, za półką z iglicami.
- nowe nisze: wielki lodospad, prawy lodospad, szyb, ściana z mamutem, nora watahy; okno mamuta przeniesione do (168, 26); malowane pasy lodu.
- **Odświeżyć `tests/fixtures/caveShapes.luau`**: `lune run tools/maps/fixture_caveshapes.luau`; do tego czasu pada jeden test („matches the frozen shapes”).

## Inne pliki do poprawy przy wstawianiu
- `Data/Maps`: światło i kolory terenu mapy z `light.json` (jasność ambient 0,13, outdoorAmbient 0,07: w granicach testu).
- `Data/Ambience` (punkty w układzie `CaveShapes`): UNDER_ICE (−90, −42) → (−61, −28); RAPTOR (50, 80) → (67, 76); LANTERN_SWAY (−160, 20) → (−167, −19).
- **`Data/Cutscenes`, scena `grottoTrappers` (ok. linii 716)** stoi przy starym oknie (129, −52): przenieść do nowej ściany mamuta. W układzie
  `CaveShapes`: punkt (165, 23), trzej traperzy o 4 st. od siebie wzdłuż ściany, `yaw` w stronę środka sali (129, −12), latarnia między nimi.
- **Sekret W24** (trzej traperzy zamarznięci obok mamuta, latarnia u ich stóp) jest w modelu `mammoth`: części `cloak`, `cloak_l`, latarnia `lamp`.
- `tests/PerfBudgets`: siatek bez `fine` ok. 300, limit trzeba podnieść jak przy innych jaskiniach.

## Co zastępuje które buildy (`CaveDress/Grotto`)
| Nowe | Zamiast |
|---|---|
| fall_great / left / right, icehole, floe, arch, ground_lake | Icefall_* (wszystkie), YetiIceHole |
| needles, rift, crag, bivouac, shaft, stone | HarpyChimney, HarpyNests |
| throne, mammoth, furbed, bones, ground_pond, ground_path | MountainThrone, MammothWindow, KingDen_1–3, RoomTorch |
| packden, burrow, hump, ground_brook | WolfBurrows |
| camp, fangs, tracks, bankdrift | TrappersCamp, IcicleFangs, SnowTracks |

Zostają: OreVeins, życie (`Kit.life`); płatki śniegu z HarpyChimney przenieść do dziury (90,5, 106,7) w studiach. Haki z tuszami z KingDen znikają i nie wracają.

## Kolizje
- Pełne (Hull / Box na model): `serac_*`, `hump`, `stone`, `curtain`, `column` (walec r 4), `crag`, `bivouac` (tylko skały do 12 st.), `burrow`, `fall_*` (Box głębokości 10 st.).
- `packden`: Box całego wału o głębokości od y = −4 w tył, nory zamknięte (posłania w nich to tylko widok). `throne`: walec r 9 wys. 2,5 i r 7 wys. 7 oraz Box 34 × 5 × 18 za siedziskiem, kły bez kolizji.
- `needles`: trzy walce (r 8, 6, 6); stoją na półce 12 st., na którą nie da się wejść. `rift`, `shaft`: bez kolizji. `mammoth`: Box 60 × 6 × 30.
- `arch`: tylko stopy (dwa Boxy 12 × 12 × 14 przy x = ±60), łuk i sople bez kolizji, wolne nad głową 25+ st. `door`: dwa Boxy przy |x| 16–26, środek wolny 26 × 18.
- `fangs`: Boxy przy |x| > 14; wolne wyjście 27 × 15. `camp`: namiot, sanie, skrzynie; ogień z tagiem ognia. `icehole`: bez kolizji poza blokami lodu.
- Bez kolizji: `icicles_*`, `floe_*`, `ground_*`, `bankdrift`, `shards`, `tracks`, `bones`, `furbed`, wszystkie sople, futra, liny, drabinka, gniazda.

## Ryzyka
- Rzeczy płaskie na śniegu (`ground_*`, `tracks`) leżą 0,05–0,3 st. nad wokselami; po wstawieniu sprawdzić, czy teren w grze ich miejscami nie przykrywa, i podnieść o 0,1.
- Strop z wokseli w grze jest grubszy: górne 1–2 st. lodospadów, kolumn i nasad sopli schowa się w skale, tak ma być.
