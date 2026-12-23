# jaskinie.kuznia v1 (ashen_cave): wpisy do integracji

## Pliki
- `build.py` (bpy) → 32 GLB `cave_forge_<co>_01.glb`; `place.py <view.json>` → `place.json` (145 ustawień i 4 same światła bez `glb`); `light.json`; `montage.py`;
  `widok.py <view.json>` (tylko podgląd: ściany w materiale ściany, jak w silniku).
- Znak dawnych kowali: kowadło pod kroplą metalu. Wpisy bez `glb` w `place.json` to samo światło (zimna poświata z góry).
- `paint`: zbroje (`steel` → ciemne żelazo) i pieczęcie w podłodze Odlewni i Zbrojowni (`hot` → Slate, żeby nie świeciły).
- `"lod": "fine"` (54 siatki): `seal`, `runs`, `road`, `ingots`, `hammers`, `bellows`, `swag`.

## Co zastępuje które buildy (`CaveDress/Forge`)
| Nowe | Usunąć build |
|---|---|
| gateway, doors, pillar, brazier, road, ingots, hammers (1) | GateKings, DwarfPacks, Runes_1 |
| atlant, vault, crucible, hearth, bellows, seal, runs, brazier, gateway (2) | GreatCrucible, ForgeBay_1–4, ChiselledKings, Runes_2 |
| atlant w lawie, bridge, bigchain, face, skały (3) | BasaltColumns_*, GulletLake, RoomTorch_3 |
| tiltpot, furnace, moulds, ingots, bellows, bigchain (4) | SmelterCrucible, IngotMoulds, SmelterProps_*, SmelterChimney, RoomTorch_4 |
| golem, crane, mould, vault, pier, seal (5) | GolemFrame_*, FoundryCrane, CastingPit, Runes_5, RoomTorch_5 |
| armor, shieldwall, vault, pier, seal (6) | Armoury_1–8, TornBanners, Runes_6, ArmouryLantern_0–3 |
| heartcore, firstanvil, basin, shieldwall, vault, pier, seal (7) | ForgeHeart, FirstSmithAnvil, MetalBowl, HeartKings, Runes_7 |
| pillar, swag, brazier, kneeler, bossframe, road, gateway (8) | AzgorSign, ChainedKings, FireBaskets, HelmetOffering, Runes_8 |
| – | LavaFace_1–2 (pyski przy wodospadach w kanionach) |

- **AzgorSign trzeba usunąć**: pion z trzema ramionami wygląda jak runa ᛉ (zakaz z lekcji R02).
- Zostają: OreVeins, DwarvenPortal, DeepGate, FireBridge_1–2, cała lawa silnika (LavaStream, LavaPool, Lavafall) i **CaptivePost_forge_chain_1–3** (zadanie).

## Teren: `CaveShapes.byMap.ashen_cave` (zmienione w tej gałęzi)
- Wyższe stropy wszystkich sal; `materials.accent` = Basalt (znikają jasne schodki na sklepieniach); cztery wnęki palenisk i dwie wnęki Serca Kuźni mają proste
  ściany (`plan = "rect"`), misa metalu bliżej sali (z 60 → 54), wyższe wnęki w Gardzieli i Wytapialni.
- Na końcu `features`: nowa apsyda golema za północną ścianą Odlewni.
- **Odświeżyć `tests/fixtures/caveShapes.luau`**: `lune run tools/maps/fixture_caveshapes.luau` (dziś pada tylko „matches the frozen shapes”).
- Spawnery bez zmian. Żyły rudy: trzy przesuwają się o 2 st., dwie losują nowe miejsce (Wytapialnia [−80; 196] → [−170; 188], Odlewnia [46; −244] → [66; −148]).

## Światło
`light.json` → preset mapy i kolory terenu. 23 nowe światła + 34 silnika lawy = 57 (dziś 60, z czego 26 znika).

## Kolizje
- Pełne (Hull/Box): cokoły i nogi `atlant`, `kneeler`, `golem`; `pier`, `pillar`, `hearth` (dwa policzki + ława; wnęka za nim niedostępna), `furnace`, `tiltpot` (dwa pylony),
  `armor`, `shieldwall`, `mould`, `firstanvil` (cokół, kowadło, głowica młota), `basin` (rant), `crane` (stopa, maszt), `bossframe` (dwa pylony), `moulds`, `ingots`, `face`, `doors` (dwa skrzydła).
- `gateway`: tylko dwa piony; wolne światło 21 × 20 st. (przy Zbrojowni i Odlewni od strony Serca 25 × 19). `bossframe`: wolne 30 × 26.
- Bez kolizji: `vault`, `crucible`, `heartcore`, `bridge` (nikt na niego nie wejdzie), `bigchain`, `swag`, `seal`, `runs`, `road` (≤ 0,4 st.), wszystko z Neonu, rusztowanie golema, wysięgnik `crane`.
- Tag `glow` dla części `hot` i `ember`; `crucible` i `heartcore` mogą się lekko kołysać / obracać.

## Ryzyka
- Podgląd nie rysuje bramy bossa: obejrzeć `bossframe` razem z nią (światło 30 × 26 wokół [381; 0], rama stoi na x = 391).
- Ława węgli w `hearth` zasłania graczowi koryto lawy z silnika we wnęce (jego światło zostaje i podświetla wnętrze).
- Brzegi terenu w grze (woksel 4 st.) będą grubsze niż w podglądzie: w Wytapialni i Gardzieli podstawy pieców i skał mogą wejść głębiej.
