# Gargulec (`gargoyle`): jak go wpuścić do gry

W kodzie (2026-12-25) są już tylko: mapa kości `Data/MonsterRigs/gargoyle`, ruch `Data/MonsterStyles/Gargoyle`, ślady i kurz
`MotionFx` `gargoyle`. Nic z tego nie działa, dopóki nie ma wpisów niżej: potwór jest wyłączony.

## 1. Import w Studio (tryb Edit)
1. Import 3D: `gargoyle.fbx` z plików projektu `/mnt/project-files/potwory/gargoyle/` (nie z repo, KARTA; Rig Type Custom,
   „Upload to Roblox” włączone). Zapasowo `gargoyle.glb`. Tekstura koloru i mapa normalnych są w pliku (osobno:
   `gargoyle.png`, `gargoyle_normal.png`).
2. Uruchom cały `tools/studio/import_gargoyle.luau` (Command Bar albo MCP). Sam dobiera skalę i obrót po kościach; gdy coś
   nie pasuje, nic nie zmienia i pisze dlaczego.
3. Zapisz miejsce.

## 2. Wklej

`src/shared/Data/Monsters.luau`, na koniec regionu 2 (pod `bloodBat`). Żywy kamień: rodzina golemów, pancerz z cechy
(×2,0 obrony), wolny; siła jak u ognistego golema, życie mniejsze, bo to zwykły stwór łowiska:
<!-- monsters -->
```lua
kind("gargoyle", 2, false, 38, 45, {
	family = "elemental",
	defence = "armored",
	hpMul = 1.2,
	speed = 0.75,
	rewardMul = 1.3, -- its armour is outside kindReward (as the fire golem's); check with tools/balance_report
	moveSpeed = 9,
	ability = "slam",
})
```

`src/shared/Data/MonsterLooks.luau` (sylwetka z daleka i zapas, gdy modelu brak):
<!-- looks -->
```lua
	gargoyle = {
		plan = "golem",
		build = { cracks = 1 },
		colors = { base = "#6E675A", accent = "#5C6B48", detail = "#4A463E" },
		materials = { base = "Slate", accent = "Slate", detail = "Slate" },
		glow = "#C8642A",
		glowEyes = true,
	},
```

`src/shared/Data/MonsterAssets.luau` (`static`: bez dawnych klipów, kości prowadzi styl; jak salamandra):
<!-- assets -->
```lua
	-- 2026-12-25 (art/zespol/potwory/gargoyle, made in Blender): a biped with wings on 22 bones
	gargoyle = {
		rig = "static",
		rootSize = { 2.40, 2.75, 2.00 }, -- the trunk, from the groin (1.60) to the shoulders, without arms and wings
		hipHeight = 1.60,
		height = 6.14, -- the wings' tips; the horns 5.35
		walkSpeed = 4.2,
		motion = "gargoyle",
	},
```

`src/shared/Data/MonsterRelease.luau`, przy dwunogach:
<!-- release -->
```lua
	gargoyle = { plan = "biped", up = 0.72, fwd = 0.3, side = -0.2 }, -- the lump of rock leaves the left hand
```

`src/shared/Data/LootTables.luau`: `ELITE2_SLOTS`, region 2:
<!-- slots -->
```lua
	gargoyle = { "armor", "necklace" }, -- duskwood_bloodcliffs
```
część regionu (tablica z `bloodBat = "crow_feather"`):
<!-- part -->
```lua
	gargoyle = "cursed_bone",
```
druga część, `EXTRA_PARTS`:
<!-- extra -->
```lua
	gargoyle = "grave_dust",
```

`src/server/World/Prefabs.luau`, obozy gatunków:
<!-- camp -->
```lua
	gargoyle = "ruins",
```

`src/shared/Data/Localization/pl.luau` (ostatni wiersz przy innych `.lore`):
<!-- pl -->
```lua
	["monster.gargoyle.normal"] = "Gargulec",
	["monster.gargoyle.elite"] = "Gargulec Strażnik",
	["monster.gargoyle.elite2"] = "Kamienny Czuwający",
	["monster.gargoyle.lore"] = "Gargulce strzegły kiedyś bram krypty. Potrafią stać bez ruchu całe lata, aż ktoś podejdzie za blisko.",
```

`src/shared/Data/Localization/en.luau`:
<!-- en -->
```lua
	["monster.gargoyle.normal"] = "Gargoyle",
	["monster.gargoyle.elite"] = "Gargoyle Sentinel",
	["monster.gargoyle.elite2"] = "The Stone Watcher",
	["monster.gargoyle.lore"] = "Gargoyles once guarded the crypt gates. They can stand still for years, until someone comes too close.",
```

## 3. Zmień (Krwawe Urwiska)
`src/shared/Data/Areas/duskwood.luau`, `duskwood_bloodcliffs`, w miejsce `lv` i `kinds` (zamiast bagiennej wiedźmy, układ:
`docs/zespol/swiat/UKLAD-POTWOROW.md`):
<!-- area -->
```lua
			lv = { 38, 45 },
			kinds = { "bloodBat", "gargoyle" },
			mix = { bloodBat = 0.6, gargoyle = 0.4 },
```
- `tests/duskwood.spec.luau`: wiersz `duskwood_bloodcliffs` → `{ 38, 45 }, { "bloodBat", "gargoyle" }`.
- `tests/data.spec.luau`: gatunki regionu 2: 13 → 14, rodzina `elemental`: 6 → 7.
- Nietoperz w `Monsters.luau` jest od 40; przy łowisku od 38 zmień go na 38 albo zostaw `lv = { 40, 45 }`.

Sprawdzone 2026-12-25 w kopii repo ze wszystkimi wpisami: przechodzą data (po zmianie liczb), duskwood, monstermove,
localization, monsterassets, monsterbudget, monstercast, elite2loot, monstermind, lookdump, areaspawns, duskwoodhomes.

## 4. Potem
- Wpisy powodów w `tools/balance_reasons.luau` (nowy gatunek, jak `shoreCrab` w tym pliku), `lune run
  tools/contracts_gen.luau`, `lune run tools/quest_budget.luau`, `npm run data` i `npm run renders` w `wiki/`.
- `bash scripts/check.sh`.
- W Studio: `/animlab mob gargoyle clawR` (także `buffet`, `heavy`, `crush`, `pounce`, `throw`, `aggro`, `spawn`, `deathFwd`).

## Ruch: co jest pod czym
| Co robi gra | Ruch |
|---|---|
| zwykły cios (0,55 s) | `clawR`, `clawL`, `clawR`, `buffet` (rozłożone skrzydła) |
| `slam` / `crush` | `crush`: podskok i pięści w ziemię |
| `cleave` | `buffet` |
| `heavyBlow` | `heavy`: obie pięści znad rogów |
| `pounce`, `leap` | `pounce`: skok jak spadająca bryła, nie lot |
| spoczynek | posąg; co ok. 4,6 s nagły zwrot głowy |
| śmierć | `deathFwd`: zastyga, kolana, pada na twarz i leży |

Skrzydła chodzą na zapasowych kluczach pozy (obojczyki i palce stóp, `Data/MonsterRigs/gargoyle`); wspólne silniki bez zmian.
