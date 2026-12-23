# jaskinie.kuznia v2 (ashen_cave): wpisy do integracji

## Pliki
- `build.py` (bpy) → 41 GLB `cave_forge_<co>_01.glb`; `place.py <view.json>` → `place.json` (141 ustawień i 7 samych świateł bez `glb`); `light.json`; `montage.py`;
  `widok.py <view.json>` (tylko podgląd: ściany w materiale ściany, jak w silniku).
- **Liczby**: 380 siatek (limit 450), bez `fine` 324 (≤ 335), 110,4 tys. trójkątów ustawionych (≤ 140), 50,3 tys. unikalnych ze skałami (≤ 60), największy model 3,1 tys. (≤ 9).
- Nowe w v2: `atlantb`, `vaultb`, `gatewayb` (bez znaku), `wreck`, `runner`, `armcart`, `gantry`, `castfloor`, `armorb`, `armorx`, `paving`. Usunięty: `crane`.
- Podgląd świeci dwa razy mocniej niż wartość w GLB (ekspozycja +1), dlatego GLB mają siłę 0,5; w grze Neon w kolorach `hot` #FF8A2E, `ember` #F0601A, `heat` #FFB866 (tylko środek strug).
- Znak dawnych kowali: kowadło pod kroplą metalu. Wpisy bez `glb` w `place.json` to samo światło (zimna poświata z góry).
- `paint`: zbroje (`steel` → ciemne żelazo).
- `"lod": "fine"` (56 siatek): `seal`, `runs`, `road`, `ingots`, `hammers`, `bellows`, `swag`, `castfloor`, `paving`.

## Co zastępuje które buildy (`CaveDress/Forge`)
| Nowe | Usunąć build |
|---|---|
| gateway, doors, pillar, brazier, road, ingots, hammers (1) | GateKings, DwarfPacks, Runes_1 |
| atlant, atlantb, vault, crucible, hearth, bellows, seal, runs, brazier, gateway, gatewayb (2) | GreatCrucible, ForgeBay_1–4, ChiselledKings, Runes_2 |
| atlant w lawie, bridge, bigchain, face, wreck, skały (3) | BasaltColumns_*, GulletLake, RoomTorch_3 |
| tiltpot, furnace, moulds, runner, ingots, bellows, bigchain (4) | SmelterCrucible, IngotMoulds, SmelterProps_*, SmelterChimney, RoomTorch_4 |
| golem, armcart, gantry, mould, vault, pier, castfloor (5) | GolemFrame_*, FoundryCrane, CastingPit, Runes_5, RoomTorch_5 |
| armor, armorb, armorx, shieldwall, vaultb, pier, paving (6) | Armoury_1–8, TornBanners, Runes_6, ArmouryLantern_0–3 |
| heartcore, firstanvil, basin, shieldwall, vault, pier, seal (7) | ForgeHeart, FirstSmithAnvil, MetalBowl, HeartKings, Runes_7 |
| pillar, swag, brazier, kneeler, bossframe, road, gateway (8) | AzgorSign, ChainedKings, FireBaskets, HelmetOffering, Runes_8 |
| – | LavaFace_1–2 (pyski przy wodospadach w kanionach) |

- **AzgorSign trzeba usunąć**: pion z trzema ramionami wygląda jak runa ᛉ (zakaz z lekcji R02).
- Zostają: OreVeins, DwarvenPortal, DeepGate, FireBridge_1–2, cała lawa silnika (LavaStream, LavaPool, Lavafall) i **CaptivePost_forge_chain_1–3** (zadanie).

## Teren: `CaveShapes.byMap.ashen_cave` (zmienione w tej gałęzi)
- Wyższe stropy wszystkich sal; `materials.accent` = Basalt (znikają jasne schodki na sklepieniach); cztery wnęki palenisk i dwie wnęki Serca Kuźni mają proste
  ściany (`plan = "rect"`), misa metalu bliżej sali (z 60 → 54), wyższe wnęki w Gardzieli i Wytapialni.
- v2: Gardziel `h` 36 → 42 (most i kolos nieucięte stropem z progu); lawospad Wytapialni przesunięty (`x` −100 → −78, `z` 242 → 238), żeby obok tygla była jedna struga.
- Na końcu `features`: nowa apsyda golema za północną ścianą Odlewni.
- **Odświeżyć `tests/fixtures/caveShapes.luau`**: `lune run tools/maps/fixture_caveshapes.luau` (dziś pada tylko „matches the frozen shapes”).
- Spawnery bez zmian. Żyły rudy: trzy przesuwają się o 2 st., dwie losują nowe miejsce (Wytapialnia [−80; 196] → [−170; 188], Odlewnia [46; −244] → [66; −148]).

## Światło
`light.json` → preset mapy i kolory terenu. 27 nowych świateł (najwyżej 5 na salę) + 34 silnika lawy = 61 (dziś 60, z czego 26 znika).

## Kolizje
- Pełne (Hull/Box): cokoły i nogi `atlant`, `kneeler`, `golem`; `pier`, `pillar`, `hearth` (dwa policzki + ława; wnęka za nim niedostępna), `furnace`, `tiltpot` (dwa pylony),
  `armor`/`armorb`/`armorx` (cokół i słupki), `shieldwall`, `mould`, `firstanvil` (cokół, kowadło, głowica młota), `basin` (rant), `gantry` (dwa słupy), `armcart` (bryła 22 × 9 × 9), `wreck` (pień filara, płyta pomostu, ogniwo), `runner`, `bossframe` (dwa pylony), `moulds`, `ingots`, `face`, `doors` (dwa skrzydła).
- `gateway`: tylko dwa piony; wolne światło 21 × 20 st. (przy Zbrojowni i Odlewni od strony Serca 25 × 19). `bossframe`: wolne 30 × 25,9 (wargi szczeliny żaru).
- Bez kolizji: `vault`, `crucible`, `heartcore`, `bridge` (nikt na niego nie wejdzie), `bigchain`, `swag`, `seal`, `runs`, `road`, `castfloor`, `paving` (≤ 0,4 st.), wszystko z Neonu, belki i hak `gantry`; rusztowanie golema: cztery słupy pełne, pomost (10,6 st.) i drabina bez kolizji.
- Tag `glow` dla części `hot` i `ember`; `crucible` i `heartcore` mogą się lekko kołysać / obracać.

## Ryzyka
- Podgląd nie rysuje bramy bossa: obejrzeć `bossframe` razem z nią (światło 30 × 26 wokół [381; 0], rama stoi na x = 391).
- Ława węgli w `hearth` zasłania graczowi koryto lawy z silnika we wnęce (jego światło zostaje i podświetla wnętrze).
- Brzegi terenu w grze (woksel 4 st.) będą grubsze niż w podglądzie: w Wytapialni i Gardzieli podstawy pieców i skał mogą wejść głębiej.
