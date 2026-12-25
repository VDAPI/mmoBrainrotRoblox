# Krab skalny (`shoreCrab`): jak go wpuścić do gry

Wpisy w danych są nadal zakomentowane. Odkomentuj je **dopiero, gdy model jest w `Assets.Monsters.shoreCrab`** i miejsce
jest zapisane. Modelu nie oglądano jeszcze w Studio (obrazy są z Blendera, pozy z silnika ruchu gry w Lune).

## 1. Import w Studio (tryb Edit)
1. Import 3D: `shoreCrab.fbx` z plików projektu `/mnt/project-files/potwory/shoreCrab/` (nie z repo, KARTA; Rig Type Custom, „Upload to Roblox” włączone). Zapasowo
   `shoreCrab.glb`. Tekstura koloru i mapa normalnych są w pliku (osobno: `shoreCrab.png`, `shoreCrab_normal.png`).
2. Uruchom cały `tools/studio/import_shore_crab.luau` (Command Bar albo MCP). Sam dobiera skalę i obrót po kościach;
   gdy coś nie pasuje, nic nie zmienia i pisze dlaczego.
3. Zapisz miejsce.

## 2. Odkomentuj
| Plik | Co |
|---|---|
| `src/shared/Data/Monsters.luau` | `kind("shoreCrab", 1, false, 10, 16, { … })` (i skróć komentarz nad nim) |
| `src/shared/Data/MonsterLooks.luau` | `shoreCrab = { plan = "scorpion", … }` |
| `src/shared/Data/MonsterAssets.luau` | `shoreCrab = { rig = "static", … motion = "crab" }` (hitbox poprawiony do modelu) |
| `src/shared/Data/MonsterRelease.luau` | `shoreCrab = { plan = "crawler", up = 0.54, fwd = 0.46 }` |

## 3. Zmień (Zatoka Krabów)
- `src/shared/Data/Areas/coast.luau`, `coast_crabcove`: `kinds = { "shoreCrab", "carrionCrow" }` i
  `mix = { shoreCrab = …, carrionCrow = … }` w miejsce `swampToad` (teraz 0.6 / 0.4), popraw komentarz obok.
- `src/shared/Data/WorldModels/init.luau`, `crab_cove`, `camp.kind = "swampToad"` → `"shoreCrab"`.

## 4. Potem
- `lune run tools/contracts_gen.luau`, `lune run tools/quest_budget.luau`, `npm run data` i `npm run renders` w `wiki/`.
- `bash scripts/check.sh`.

Już są i nie wymagają zmian: `OctoRigs` (kości), `RigidStyles` `crab`, `MotionFx` `crab`, `LootTables`, `Prefabs`, teksty
`monster.shoreCrab.*`.

## Hitbox: co zmierzono
| Pole | Było | Jest | Skąd |
|---|---|---|---|
| `rootSize` | 2.60, 1.10, 2.00 | 2.60, 1.17, 2.00 | pancerz od spodu brzucha (0.58) do czubka (1.75) |
| `hipHeight` | 0.33 | 0.58 | prześwit pod brzuchem |
| `height` | 1.90 | 1.79 | cały model (oczy i kolana nie wystają ponad pancerz o więcej niż parę setnych) |
| `walkSpeed` | 4.4 | 4.4 | nieczytane przy `rig = "static"` |

Pancerz z kolcami ma 3.06 szerokości, bez kolców ok. 2.4; nogi 4.94, od kolców szczypiec do tylnych nóg 4.33.
