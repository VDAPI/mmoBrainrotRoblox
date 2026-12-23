# jaskinie.grota v1: wpisy do integracji

## Pliki
- `build.py` (bpy) → GLB `cave_grotto_*`; `place.py <view.json>` → `place.json`; `light.json`; `montage.py <katalog renderów> <stopka>` → karta.
- Początek modelu = podłoga; `icicles_*` = strop; `shaft` = brzeg dziury w stropie (`y` w `place.json`). `arch` ma stopy 122 st. od siebie, stoi na stałe w sali 2.
- `"lod": "fine"`: `icicles_*`, `floe_01/03`, `shards`, `tracks`, `bones`, `furbed`, mały `shaft` (0,4), głazy zestawu.
- Po zmianie terenu: eksport (`caveview.luau`) → `place.py` → `cavespots.py --check`.

## Lód w grze (materiał, kolor, przezroczystość)
Cały lód jest **nieprzezroczysty** (Transparency 0): nic nie kosztuje dodatkowo.
| Część | Materiał | Kolor | |
|---|---|---|---|
| `ice_d` / `ice` / `ice_l` | Ice | #24658A / #4296B4 / #84C3DA | ciało, jasne ściany, krawędzie i zasłony; Reflectance 0,05 |
| `abyss` | Ice | #123B58 | wnętrza nor, głębia tafli |
| `glow`, `glow_h`, `glow_m`, `glow_d` | Neon | #19AFC6, #4FE0E6, #1A8CA6, #125F80 | światło w szczelinach lodospadów, tronu i za mamutem; na słabym sprzęcie bez zmian |
| `sky` | Neon | #B9D9F2 | tarcza nieba 29 st. nad dziurą; jeśli gryzie się z prawdziwym niebem, ukryć |
| `shade` | SmoothPlastic | #0B2638 | cień mamuta i szczupaka pod lodem |
| teren `Glacier`, `Ice`, `Snow` | teren | z `light.json` `colors` | granat ścian, turkus jeziora, śnieg nie biały |

## Teren: `CaveShapes.byMap.frostpeak_grotto` (zmienione w tej gałęzi)
- podłoga Snow (była Glacier, ten sam kolor co ściany), ściany bez pasów łupka; wyższe sale 2 (32 → 42), 3 (36 → 40), 4 (32 → 36), 5 (18 → 23).
- dwa duże lodospady przesunięte naprzeciw wejścia, trzeci (największy, z przeręblem) dopisany; mały przy starym przeręblu zostaje jako zamarznięta sadzawka w niszy.
- mała dziura w stropie zostaje w (20, 80), promień 11 → 4,5; nowa wielka (67, 79), promień 11, w niszy o wys. 52, za półką z iglicami.
- nowe nisze: wielki lodospad, prawy lodospad, szyb, ściana z mamutem, nora watahy; większe nisze tronu i lewego lodospadu. Okno mamuta przeniesione do (168, 26).
- malowane pasy lodu: jezioro Lodospadów (także w rdzeniu, płaskie), lód przed mamutem, strumień wilków. Nowe cechy na końcu listy.
- **Odświeżyć `tests/fixtures/caveShapes.luau`**: `lune run tools/maps/fixture_caveshapes.luau`; do tego czasu pada jeden test („matches the frozen shapes”).

## Inne pliki do poprawy przy wstawianiu
- `Data/Maps`: światło i kolory terenu mapy z `light.json`.
- `Data/Ambience` (punkty w układzie `CaveShapes`): UNDER_ICE (−90, −42) → (−61, −28); RAPTOR (50, 80) → (67, 76); LANTERN_SWAY (−160, 20) → (−167, −19).
- **`Data/Cutscenes`, scena `grottoTrappers` (ok. linii 716)** stoi przy starym oknie (129, −52): przenieść do nowej ściany mamuta. W układzie
  `CaveShapes`: punkt (165, 23), trzej traperzy o 4 st. od siebie wzdłuż ściany, `yaw` w stronę środka sali (129, −12), latarnia między nimi.
- **Sekret W24** (trzej traperzy zamarznięci obok mamuta, latarnia u ich stóp) jest w nowym modelu `mammoth`: trzy ciemne sylwetki pod ogonem i część `lamp`.
- `tests/PerfBudgets`: siatek bez `fine` ok. 310, limit trzeba podnieść jak przy innych jaskiniach.

## Co zastępuje które buildy (`CaveDress/Grotto`)
| Nowe | Zamiast |
|---|---|
| fall_great / left / right, icehole, floe, arch | Icefall_* (wszystkie), YetiIceHole |
| needles, crag, bivouac, shaft | HarpyChimney, HarpyNests |
| throne, mammoth, furbed, bones | MountainThrone, MammothWindow, KingDen_1–3, RoomTorch |
| packden, burrow | WolfBurrows |
| camp, fangs, tracks | TrappersCamp, IcicleFangs, SnowTracks |

Zostają: OreVeins, życie (`Kit.life`); płatki śniegu z HarpyChimney przenieść do nowej dziury (90,5, 106,7) w studiach. Haki z tuszami z KingDen
znikają i nie wracają. 

## Kolizje
- Pełne (Hull / Box na model): `serac_*`, `curtain`, `column` (walec r 4), `crag`, `bivouac` (tylko skały do 12 st.), `burrow`, skały zestawu, `fall_*` (Box głębokości 9 st.).
- `packden`: Box całego wału, nory są za płytkie na wejście. `throne`: trzy stopnie (Box: 26 × 17 × 1,9; 20 × 14 × 3,8; 15 × 11 × 6,4), kły bez kolizji.
- `needles`: trzy walce (r 7, 5, 5); stoją na półce 12 st., na którą nie da się wejść. `mammoth`: Box 44 × 5 × 28.
- `arch`: tylko stopy (dwa Boxy 12 × 12 × 14 przy x = ±60), łuk i sople bez kolizji, wolne nad głową 27+ st. `door`: dwa Boxy przy |x| 15–25, środek wolny 26 × 20.
- `fangs`: Boxy przy |x| > 13,5; wolne wyjście 27 × 16. `camp`: namiot, sanie, skrzynie; ogień z tagiem ognia. `icehole`: bez kolizji poza blokami lodu.
- Bez kolizji: `icicles_*`, `floe_*`, `shards`, `tracks`, `bones`, `furbed`, `shaft`, wszystkie sople, futra, liny, drabinka, gniazda.

## Ryzyka
- Lodospady żyją z 5 świateł turkusowych i ciepłej latarni; bez cieni i przy niskiej jakości świateł zostaje sam Neon w szczelinach, będzie spokojniej.
- W grze strop z wokseli jest grubszy: góra lodospadów (48 st.) i kolumn schowa się w skale o 1–2 st. więcej, tak ma być.
