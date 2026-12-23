# jaskinie.leze v1: wpisy do integracji

## Pliki
- `build.py <view.json>` (bpy) → 31 GLB `cave_lair_*`; `place.py <view.json>` → `place.json`; `light.json`; `montage.py`.
- `sky_nest / roosts / sands / larder` są zrobione pod konkretną dziurę w stropie (`rot` 0, y = 0). **Po każdej zmianie terenu tej mapy**:
  eksport (`caveview.luau`) → `build.py` → `place.py`. Reszta modeli jest zwykła (początek = podłoga; `hang` = strop).
- `dragon_body`, `dragon_head`, `dragon_wing_01/02` i `queennest` mają wspólny początek: środek pierścienia lawy (272,7, −218,7).
- `"lod": "fine"`: `hang`, `litter`, `scales`. Skał z `skaly/` ta jaskinia nie używa (własne kolumny bazaltu).

## Teren: `CaveShapes.byMap.ashen_lair` (zmienione w tej gałęzi)
- ściany bez pasów łupka; Piaskowe Gniazda całe w piasku, 4 wydmy przy ścianach; piasek pod dziurą Grzęd i wokół pierścienia lawy.
- wyższe: nisza lawy w Kominach, sala i nisza Gniazda; nowa nisza Spiżarni z małą dziurą; ścięty róg, który zasłaniał gniazdo z progu.
- **poprawiony błąd**: półka Grzęd (+8 st.) przecinała przejście Kominy → Grzędy (uskok w środku drogi). Dodana przerwa 170–208 st.
- Lawa, sale i rdzenie bez zmian. Nowe cechy dopisane na końcu listy.
- **Odświeżyć `tests/fixtures/caveShapes.luau`**: `lune run tools/maps/fixture_caveshapes.luau`; do tego czasu pada jeden test („matches the frozen shapes”).

## Inne pliki do poprawy przy wstawianiu
- `Data/Maps`: światło i kolory terenu mapy z `light.json`.
- `Data/Ambience`: można dodać wiatr w nowej dziurze Spiżarni (−96, −206 w układzie `CaveShapes`); istniejące punkty zostają.
- `tests/PerfBudgets` `ashen_lair.lowParts` 170: bez `fine` jest 317 siatek, trzeba podnieść jak przy innych jaskiniach.

## Co zastępuje które buildy (`CaveDress/Lair`)
| Nowe | Zamiast |
|---|---|
| dragon_*, queennest, shaft, stash (sala 6) | QueenNest, QueenTreasure |
| sentinel, perch, roostnest | WyvernNests, ClawPillar_1–3, RoomTorch_4 |
| ribs, sandnest, sandfall | WyvernSkeleton, ScorpionBurrows, SandFall |
| harness | CultHarnesses |
| wagon, carcass, stash (sala 5) | Larder_1–4 |
| chimney_01/02 | ImpNest_0–4, SootPrints |
| ballista, scales, litter | ScorchedMaw, CrackedEgg, BlownSand |
| organ_01–04, arch, hang | nowe (gołe ściany, przejścia, strop) |

Zostają: WyvernRibs (rama wyjścia), LavaPool, Vent, Crack, LavaMoat (ze światłami), OreVeins, życie (`Kit.life`). **Dwa ślady fabularne W23 są w nowych
modelach**: skrzynia Brokka ze znakiem krasnoludów (`wagon`, część `sign`, u stóp kolumn) i uprzęże kultu z szarym płatkiem oraz skrzynia broni
(`harness`, na półce obok wielkiej dziury Grzęd).

## Kolizje
- Pełne (Hull / Box na model): `organ_01–04`, `perch`, `wagon` (kolumny do 11 st.), `chimney_*` (bez `steam`), `stash`, `ballista`, `carcass` (Box do 6 st.).
- `arch`: dwa Boxy po bokach (model: |x| 10,9–20, y ±5, z do 20); środek wolny: 21,7 × 17 st. przed skalą. **Nie Hull całości.**
- `sentinel`: Box samej wieży (promień 7,6, wys. 20); wywerna, skrzydła i ogon bez kolizji (ogon od 8 st. nad ziemią).
- `dragon_head`: Box kolumn pod czaszką (środek modelu (26, −5), 15 × 14 × 10) i Box czaszki (środek (17, −15, 15), ok. 9 × 22 × 9, obrót −52°).
- `dragon_body`: Box ogona i miednicy po lewej (x −38…−26, y −14…12, wys. 8); żebra, skrzydła bez kolizji.
- `queennest`: Hull niskiego wału (wys. 5); jaj nie da się dosięgnąć, wyspa stoi w lawie.
- Bez kolizji: `hang`, `sky_*`, `shaft`, `sandfall` (sam strumień; stożek leży na wydmie), `sandnest`, `roostnest`, `ribs`, `harness`, `litter`, `scales`.

## Znaczniki
- `beam`, `sky`, `sky_d`, `egg`: Neon; `egg` może dostać tag `glow` (powolne tętno), `steam` lepiej zastąpić emiterem pary u wylotu (góra modelu
  `chimney_*`), `fall` emiterem piasku (`sandfall` z `Kit.life` już tam jest).

## Ryzyka
- W grze przez dziury widać prawdziwe niebo: jeśli `sky_*` będzie się gryzło z nocą, wyłączyć je, światła i `shaft` zostawić.
- `shaft` to 2 przezroczyste stożki (0,03): przy słabym sprzęcie zostawić jeden.
