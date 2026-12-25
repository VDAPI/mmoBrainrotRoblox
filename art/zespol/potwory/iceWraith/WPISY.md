# Lodowa zjawa (`iceWraith`): jak ją wpuścić do gry

Stan 2026-12-25: model, mapa kości i styl ruchu gotowe; **w grze jej nie ma**. Wpisy niżej są tylko tutaj. Kolejność: import,
potem wpisy (wpis bez modelu pokaże zastępczą bryłę z planu `ghost`).

## Już w kodzie (nic nie włączają)
`Data/MonsterRigs/iceWraith` + wpis w `Data/BipedRigs`, `Data/MonsterStyles/IceWraith` + wpis w `Data/BipedStyles`, ślady i lód
w `Data/MotionFx` (`iceWraith`), szata z łańcuszków kości w `Logic/SpiritMotion` (nowe, opcjonalne pole `trail.chains`),
`tools/anim/rigs/iceWraith.json`, dwie linie „wygląd” w `tools/balance_reasons.luau`, `tests/icewraithmotion.spec.luau`.

## 1. Import w Studio (tryb Edit)
1. Import 3D: `iceWraith.fbx` z plików projektu `/mnt/project-files/potwory/iceWraith/` (nie z repo, KARTA; Rig Type Custom,
   „Upload to Roblox” włączone). Zapasowo `iceWraith.glb`. Tekstura koloru i mapa normalnych są w pliku (osobno:
   `iceWraith.png`, `iceWraith_normal.png`).
2. Uruchom cały `tools/studio/import_ice_wraith.luau` (Command Bar albo MCP). Skalę i obrót dobiera po kościach; gdy coś nie
   pasuje, nic nie zmienia i pisze dlaczego.
3. Zapisz miejsce.

## 2. Wklej

`src/shared/Data/Monsters.luau`, za `kind("frozenKnight", …)` (`size` 0.77 = 1 / 1.3, bo `MonsterAssets.visual` ma dolną
granicę 1.3, a model jest zrobiony od razu w rozmiarze z gry). Cios wręcz, obrażenia magiczne; odporna na magię, krucha na
broń, czyli odwrotnie niż zamarznięty rycerz obok:
<!-- monsters -->
```lua
kind("iceWraith", 4, false, 85, 100, {
	family = "undead",
	rewardMul = 1.1, -- its magic resistance is outside kindReward; check with tools/balance_report
	defence = "warded",
	hpMul = 0.95,
	damageKind = "magic",
	element = "ice",
	moveSpeed = 13,
	ability = "frostNova",
	size = 0.77,
})
```

`src/shared/Data/MonsterLooks.luau`, pod `frozenKnight` (sylwetka z daleka i zapas, gdy modelu brak):
<!-- looks -->
```lua
	iceWraith = {
		plan = "ghost",
		colors = { base = "#262F3C", accent = "#6E8798", detail = "#555E66" },
		parts = { "chains" },
		glow = "#9FE3F5",
		glowEyes = true,
		fx = "frost",
		elite2 = { "runes" },
	},
```

`src/shared/Data/MonsterAssets.luau`, za `iceElemental`:
<!-- assets -->
```lua
	-- 2026-12-25 (art/zespol/potwory/iceWraith, made in Blender): it floats on a robe of bones, 29 in all. The kind's
	-- size is 0.77 (the model is drawn at the game's size, `visual` is at least 1.3): the hitbox here is over it
	iceWraith = {
		rig = "static",
		rootSize = { 1.95, 3.90, 1.75 }, -- in the game 1.50 x 3.00 x 1.35: the robe under the belt to the hood
		hipHeight = 2.86, -- .. 2.20
		height = 6.44, -- the crown's tip (the drawn height: x 0.77 x 1.3)
		walkSpeed = 5,
		motion = "iceWraith",
	},
```

`src/shared/Data/MonsterRelease.luau`, przy `iceElemental = "float"`:
<!-- release -->
```lua
	iceWraith = { plan = "float", up = 0.72, fwd = 0.3 }, -- flung with both hands from over the crown
```

`src/shared/Data/LootTables.luau`, `PARTS` (część rycerza z tej samej warowni):
<!-- part -->
```lua
	iceWraith = "cursed_bone",
```
druga część, `EXTRA_PARTS` (ta sama co żywiołak lodu):
<!-- extra -->
```lua
	iceWraith = "rime_crystal",
```
`ELITE2_SLOTS`: nic, dopóki nie dostanie kryjówki Elity II.

`src/server/World/Prefabs.luau`, za `frozenKnight = "watchtower"`:
<!-- camp -->
```lua
	iceWraith = "graveyard",
```

`src/shared/Data/Localization/pl.luau` (ostatni wiersz przy innych `.lore`):
<!-- pl -->
```lua
	["monster.iceWraith.normal"] = "Lodowa Zjawa",
	["monster.iceWraith.elite"] = "Zjawa Strażnicy",
	["monster.iceWraith.elite2"] = "Klucznik Martwej Warowni",
	["monster.iceWraith.lore"] = "Gdy warownia zamarzła, strażnik nie oddał kluczy. Krąży po murach do dziś i nikogo nie wypuszcza.",
```

`src/shared/Data/Localization/en.luau`:
<!-- en -->
```lua
	["monster.iceWraith.normal"] = "Ice Wraith",
	["monster.iceWraith.elite"] = "Watchtower Wraith",
	["monster.iceWraith.elite2"] = "Warden of the Dead Keep",
	["monster.iceWraith.lore"] = "When the keep froze, its warden would not give up the keys. He still walks the walls and lets no one out.",
```

## 3. Zmień (Lodowa Strażnica)
`src/shared/Data/Areas/frostpeak.luau`, `frostpeak_icewatch`, w miejsce `kinds`:
<!-- area -->
```lua
			kinds = { "frozenKnight", "iceWraith", "iceElemental" },
			mix = { frozenKnight = 0.5, iceWraith = 0.3, iceElemental = 0.2 },
```
Żywiołak zostaje, bo w tym łowisku każe go zabijać quest poboczny (`Quests/Side.luau`) i zlecenie. Poziomy 85–100 i smokowiec
dopiero razem z połączeniem ze świątynią (`docs/zespol/swiat/UKLAD-POTWOROW.md`).
- `tests/frostpeak.spec.luau`: wiersz `frostpeak_icewatch` → `{ "frozenKnight", "iceWraith", "iceElemental" }`.
- `tests/data.spec.luau`: rodzina `undead`: 6 → 7, `warded` + `"iceWraith"`, gatunki regionu 4: 12 → 13.
- `tests/icewraithmotion.spec.luau`: usuń test „the kind is not in the game yet”.

Sprawdzone 2026-12-25 w kopii repo ze wszystkimi wpisami i zmienionymi testami: przechodzą data (po zmianie liczb), frostpeak,
frostpeak_homes, localization, monsterassets, monstermove, monsterbudget, monstercast, elite2loot, monstermind, lookdump,
areaspawns, actionfx, questspawns, bestiary. `contracts` czeka na `contracts_gen` (punkt 4); `balance` nie był oceniany.

## 4. Potem
- Wpis powodu w `tools/balance_reasons.luau` (nowy gatunek, jak `shoreCrab` w tym pliku), `lune run
  tools/contracts_gen.luau`, `lune run tools/quest_budget.luau`, `npm run data` i `npm run renders` w `wiki/`.
- `bash scripts/check.sh`.
- W Studio: `/animlab mob iceWraith clawR` (także `sweep`, `heavy`, `call`, `hurl`, `swoop`, `aggro`, `spawn`, `deathFall`).
  Hitbox sprawdzić na modelu po imporcie. Oczy świecą tylko kolorem tekstury.

## Ruch: co jest pod czym
| Co robi gra | Ruch |
|---|---|
| zwykły cios (0,55 s) | `clawR`, `clawL`, `clawR`, `sweep` (obie ręce z boków) |
| `frostNova` | `call`: ręce nad koronę, drżenie, szarpnięcie w dół, sople z ziemi |
| rzut za uciekającym | `hurl`: sople zza korony |
| `heavyBlow`, `slam`, `crush` | `heavy`: obie dłonie z góry w śnieg |
| `cleave` | `sweep` |
| `pounce`, `leap`, `charge` | `swoop`: nurkuje nad śniegiem |
| chód / pościg | sunie prosto / położona w kierunku lotu, ręce i szata z tyłu |
| spoczynek | powolny obrót kaptura, zaciska szpony raz jednej, raz drugiej ręki |
| pojawienie | wstaje ze sterty szat na śniegu |
| śmierć | `deathFall`: drgawka, opada w rozłożoną szatę, pada na twarz i leży; bez znikania |

## Do dokumentów wspólnych (dopisuje Producent przy scalaniu)
- DECYZJE: „Lodowa zjawa: rodzina `undead`, cecha `warded`, cios wręcz magiczny, `frostNova`, `size` 0.77 (model w rozmiarze z gry);
  żywiołak zostaje w Lodowej Strażnicy, bo wymaga go quest.”
- MAPA-KODU: styl `iceWraith` → `Data/MonsterStyles/IceWraith`, mapa kości `Data/MonsterRigs/iceWraith`, model
  `art/zespol/potwory/iceWraith/`; szata z łańcuszków: `spirit.trail.chains` w `Logic/SpiritMotion`.
