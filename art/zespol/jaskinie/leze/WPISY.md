# jaskinie.leze v1: wpisy do integracji

## Pliki
- `build.py <view.json>` (bpy) → 33 GLB `cave_lair_*`; `place.py <view.json>` → `place.json`; `light.json`; `montage.py`.
- `sky_nest / roosts / sands / larder` (niebo, ściana szybu i wieniec wiszących kolumn na krawędzi) są zrobione pod konkretną dziurę w stropie (`rot` 0, y = 0). **Po każdej zmianie terenu tej mapy**:
  eksport (`caveview.luau`) → `build.py` → `place.py`. Reszta modeli jest zwykła (początek = podłoga; `hang` = strop).
- `dragon_body`, `dragon_head`, `dragon_wing_01/02` i `queennest` mają wspólny początek: środek pierścienia lawy (272,7, −218,7).
- `"lod": "fine"`: `hang`, `causeway`, `litter`, `scales`. Skał z `skaly/` ta jaskinia nie używa (własne kolumny bazaltu).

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
- `tests/PerfBudgets` `ashen_lair.lowParts` 170: bez `fine` są 334 siatki, trzeba podnieść jak przy innych jaskiniach.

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
| gate | WyvernRibs (rama wyjścia: ta sama oś, `Kit.atPortal`, wolne 24 × 20) |
| organ_01–04, arch, hang, causeway | nowe (gołe ściany, przejścia, strop, bruk z kolumn) |

Zostają: LavaPool, Vent, Crack, LavaMoat (ze światłami), OreVeins, życie (`Kit.life`). **Dwa ślady fabularne W23 są w nowych
modelach**: skrzynia Brokka ze znakiem krasnoludów (`wagon`, część `sign`, u stóp kolumn) i uprzęże kultu z szarym płatkiem oraz skrzynia broni
(`harness`, na półce obok wielkiej dziury Grzęd).

## Kolizje
- Pełne (Hull / Box na model): `organ_01–04`, `perch`, `wagon` (kolumny do 11 st.), `chimney_*` (bez `steam`), `stash`, `ballista`, `carcass` (Box do 6 st.).
- `arch`: dwa Boxy po bokach (model: |x| 12–22, y ±5, z do 20); środek wolny: ok. 21 × 17 st. przed skalą, ucięte kolumny wiszą wyżej. **Nie Hull całości.**
- `gate`: bez kolizji (żebra przy |x| 12,6–16).
- `causeway`: bez kolizji (głowice do 0,45 st. nad ziemią).
- `sentinel`: Box samej wieży (promień 7,6, wys. 20); wywerna, skrzydła i ogon bez kolizji (ogon od 8 st. nad ziemią).
- `dragon_head`: Box kolumn pod czaszką (środek modelu (28, −5), 15 × 14 × 10) i Box czaszki (środek (19, −15, 15), ok. 9 × 22 × 9, obrót −52°).
- `dragon_body`: Box ogona i miednicy po lewej (x −38…−26, y −14…12, wys. 8); żebra, skrzydła bez kolizji.
- `queennest`: Hull niskiego wału (wys. 5); jaj nie da się dosięgnąć, wyspa stoi w lawie.
- Bez kolizji: `hang`, `sky_*` (wieniec wisi ponad 25 st. nad ziemią), `shaft`, `sandfall` (sam strumień; stożek leży na wydmie), `sandnest`, `roostnest`, `ribs`, `harness`, `litter`, `scales`.

## Znaczniki
- `beam`, `sky`, `egg`: Neon; `egg` może dostać tag `glow` (powolne tętno), `steam` lepiej zastąpić emiterem pary u wylotu (góra modelu
  `chimney_*`), `fall` emiterem piasku (`sandfall` z `Kit.life` już tam jest).

## Ryzyka
- W grze przez dziury widać prawdziwe niebo: jeśli `sky_*` będzie się gryzło z nocą, wyłączyć je, światła i `shaft` zostawić.
- `shaft` to 5 przezroczystych promieni w jednej siatce (0,03): przy słabym sprzęcie można go ukryć.
