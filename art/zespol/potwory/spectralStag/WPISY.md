# Widmowy jeleń (`spectralStag`): jak go wpuścić do gry

Stan 2026-12-25: model, mapa kości i styl ruchu gotowe; **w grze go nie ma**. Wpisy niżej są tylko tutaj. Kolejność: import, potem
wpisy (wpis bez modelu pokaże zastępczą bryłę z planu `boar`).

## Już w kodzie (nic nie włączają)
`Data/MonsterRigs/spectralStag` + wpis w `Data/QuadRigs`, `Data/MonsterStyles/Stag` + styl `stag` w `Data/QuadStyles`,
`tools/anim/rigs/spectralStag.json`, dwie linie „wygląd” w `tools/balance_reasons.luau`, `tests/stagmotion.spec.luau`.

## 1. Import w Studio (tryb Edit)
1. Import 3D: `spectralStag.fbx` z plików projektu `/mnt/project-files/potwory/spectralStag/` (nie z repo; Rig Type Custom,
   „Upload to Roblox” włączone). Zapasowo `spectralStag.glb`. Tekstury są w pliku (osobno: `spectralStag.png`,
   `spectralStag_normal.png`).
2. Uruchom cały `tools/studio/import_spectral_stag.luau`. Skalę i obrót dobiera po kościach; gdy coś nie pasuje, nic nie
   zmienia i pisze dlaczego.
3. Zapisz miejsce.

## 2. Wklej
`src/shared/Data/Monsters.luau`, za `kind("werewolf", …)` (`size` 0.77 = 1 / 1.3, bo `MonsterAssets.visual` ma dolną granicę
1.3, a model jest zrobiony od razu w rozmiarze z gry):
```lua
kind("spectralStag", 2, false, 20, 31, {
	family = "undead",
	hpMul = 1.1,
	moveSpeed = 14,
	ability = "charge",
	size = 0.77,
})
```
`src/shared/Data/MonsterLooks.luau`, sekcja Region 2:
```lua
	spectralStag = {
		plan = "boar", -- only until the model is in the place
		colors = { base = "#39454F", accent = "#93A2A3", detail = "#1B2229" },
		glow = "#86D3C8",
		glowEyes = true,
		fx = "mist",
		elite = ANIMAL_ELITE,
		elite2 = ANIMAL_ELITE2,
	},
```
`src/shared/Data/MonsterAssets.luau`:
```lua
	spectralStag = {
		rig = "static",
		rootSize = { 1.70, 2.36, 3.90 },
		hipHeight = 3.29,
		height = 9.53,
		walkSpeed = 5.6,
		motion = "stag",
	},
```
`src/shared/Data/MonsterRelease.luau`, F2 quadrupeds:
```lua
	spectralStag = { plan = "quadruped", up = 0.64, fwd = 0.38 }, -- the muzzle, well under the antlers
```
`src/shared/Data/LootTables.luau`, `PARTS` (część regionu 2, ta sama co leśna zjawa):
```lua
	spectralStag = "ectoplasm",
```
`src/server/World/Prefabs.luau`, przy `werewolf = "nest"`:
```lua
	spectralStag = "nest",
```
`src/shared/Data/MotionFx.luau`: tabela przy `BOAR`, a na liście stylów `stag = freezeAll(STAG),`:
```lua
local STAG: { [string]: { Fx } } = {
	charge = { fx("dust", "feet", "S0.5", nil, { size = 0.8 }), fx("wisps", "front", "W") },
	stomp = { fx("slam", "front", "W", nil, { size = 0.9 }) },
	leap = { fx("dust", "feet", "W", nil, { size = 0.8 }) },
	bell = { fx("wisps", "mouth", "W") },
	deathL = { fx("dust", "body", "F1"), fx("wisps", "body", "R0.3") },
	deathR = { fx("dust", "body", "F1"), fx("wisps", "body", "R0.3") },
}
```
`src/shared/Data/Localization/pl.luau` / `en.luau`:
```lua
	["monster.spectralStag.normal"] = "Widmowy Jeleń",
	["monster.spectralStag.elite"] = "Jeleń Bladego Światła",
	["monster.spectralStag.elite2"] = "Pan Martwego Poroża",
	["monster.spectralStag.lore"] = "Leśnicy przestali na niego polować, gdy zobaczyli światło między żebrami. Kto idzie za nim we mgle, ten nie wraca na ścieżkę.",
```
```lua
	["monster.spectralStag.normal"] = "Spectral Stag",
	["monster.spectralStag.elite"] = "Palelight Stag",
	["monster.spectralStag.elite2"] = "Lord of Dead Antlers",
	["monster.spectralStag.lore"] = "The foresters stopped hunting it once they saw the light between its ribs. Whoever follows it into the mist does not find the path again.",
```
`src/shared/Data/Areas/duskwood.luau`, `duskwood_werethicket` (poziomy 20–27 dopiero razem z układem łowisk):
```lua
			kinds = { "werewolf", "blackBear", "spectralStag" },
			mix = { werewolf = 0.5, blackBear = 0.25, spectralStag = 0.25 },
```
`tools/balance_reasons.luau`, w bloku z `shoreCrab` (`add` z sesją dnia włączenia):
```lua
	local stag = "new kind of the Werewolf Thicket (UKLAD-POTWOROW): a charging undead stag beside the werewolf, its HP and pace, the wraith's part"
	add("Monsters:byId.spectralStag.*", stag)
	add("LootTables:byId.spectralStag.*", stag)
```
`tests/duskwood.spec.luau`: lista `duskwood_werethicket` → `{ "werewolf", "blackBear", "spectralStag" }`.
`tests/stagmotion.spec.luau`: usuń test „the kind is not in the game yet”.

## 3. Potem
`lune run tools/contracts_gen.luau`, `lune run tools/quest_budget.luau`, w `wiki/` `npm run data` i `npm run renders`,
`bash scripts/check.sh`. Hitbox sprawdzić w Studio na modelu po imporcie.

## Hitbox: co zmierzono (model = rozmiar w grze, studs)
| Pole | Wartość | Skąd |
|---|---|---|
| `rootSize` | 1.70, 2.36, 3.90 | tułów bez nóg, szyi i poroża: szerokość 1.77, od brzucha 3.29 do kłębu 5.65, od piersi do zadu |
| `hipHeight` | 3.29 | prześwit pod brzuchem |
| `height` | 9.53 | czubek poroża (kłąb 5.65, oczy ok. 6.4); pasek życia wisi nad porożem |
| `walkSpeed` | 5.6 | chód bez ślizgu (0.4 × `moveSpeed`); nieczytane przy `rig = "static"` |

## Do dokumentów wspólnych (dopisuje Producent przy scalaniu)
- DECYZJE: „Widmowy jeleń: rodzina `undead`, zdolność `charge`, `size` 0.77 (model w rozmiarze z gry, bo `visual` ≥ 1.3); do gry
  razem z układem łowisk Boru.”
- MAPA-KODU: styl `stag` → `Data/MonsterStyles/Stag`, mapa kości `Data/MonsterRigs/spectralStag`, model
  `art/zespol/potwory/spectralStag/`.
