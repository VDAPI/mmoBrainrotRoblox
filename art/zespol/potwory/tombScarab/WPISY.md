# Skarabeusz grobowy (`tombScarab`): jak go wpuścić do gry

W kodzie (2026-12-25) są już tylko: mapa kości w `Data/OctoRigs`, ruch `Data/MonsterStyles/Scarab` (styl `scarab` w
`Data/RigidStyles`), kurz w `MotionFx`. Nic z tego nie działa, dopóki nie ma wpisów niżej: potwór jest wyłączony.

## 1. Import w Studio (tryb Edit)
1. Import 3D: `tombScarab.fbx` z plików projektu `/mnt/project-files/potwory/tombScarab/` (nie z repo, KARTA; Rig Type
   Custom, „Upload to Roblox” włączone). Zapasowo `tombScarab.glb`. Tekstura koloru i mapa normalnych są w pliku (osobno:
   `tombScarab.png`, `tombScarab_normal.png`).
2. Uruchom cały `tools/studio/import_tomb_scarab.luau` (Command Bar albo MCP). Sam dobiera skalę i obrót po kościach; gdy
   coś nie pasuje, nic nie zmienia i pisze dlaczego.
3. Zapisz miejsce.

## 2. Wklej

`src/shared/Data/Monsters.luau`, na koniec regionu 3 (pod `desertMummy`). Twardy i wolny: obrona wyższa niż u bazyliszka
(1,3), niższa niż u golema (×2,0). `size` 0.77 = 1 / 1.3, bo `MonsterAssets.visual` ma dolną granicę 1.3, a model jest
zrobiony od razu w rozmiarze z gry:
<!-- monsters -->
```lua
kind("tombScarab", 3, false, 60, 70, {
	family = "beast",
	hpMul = 1.3,
	defMul = 1.6,
	speed = 0.8,
	rewardMul = 1.2, -- its shell is outside kindReward; check with tools/balance_report
	moveSpeed = 9,
	ability = "slam",
	size = 0.77,
})
```

`src/shared/Data/MonsterLooks.luau` (sylwetka z daleka i zapas, gdy modelu brak):
<!-- looks -->
```lua
	tombScarab = {
		plan = "scorpion", -- only until the model is in the place
		colors = { base = "#443122", accent = "#977436", detail = "#222028" },
		materials = { base = "SmoothPlastic", accent = "SmoothPlastic", detail = "SmoothPlastic" },
		glow = "#C47A2A",
	},
```

`src/shared/Data/MonsterAssets.luau`:
<!-- assets -->
```lua
	-- 2026-12-25 (art/zespol/potwory/tombScarab, made in Blender): six legs, a horned head, mandibles and wing covers
	tombScarab = {
		rig = "static",
		rootSize = { 3.10, 2.28, 4.40 }, -- the shell, from its belly (0.62) to its crown, without the legs and the horn
		hipHeight = 0.62,
		height = 3.00,
		walkSpeed = 3.6,
		motion = "scarab",
	},
```

`src/shared/Data/MonsterRelease.luau`, przy `shoreCrab`:
<!-- release -->
```lua
	tombScarab = { plan = "crawler", up = 0.55, fwd = 0.44 }, -- the face plate under the horn
```

`src/shared/Data/LootTables.luau`, tablica części regionu (z `desertMummy = "cursed_bone"`):
<!-- part -->
```lua
	tombScarab = "cursed_bone",
```
druga część, `EXTRA_PARTS` (pył z grobowców, już jest w grze):
<!-- extra -->
```lua
	tombScarab = "grave_dust",
```

`src/server/World/Prefabs.luau`, obozy gatunków (przy `desertMummy = "graveyard"`):
<!-- camp -->
```lua
	tombScarab = "graveyard",
```

`src/shared/Data/Localization/pl.luau` (ostatni wiersz przy innych `.lore`):
<!-- pl -->
```lua
	["monster.tombScarab.normal"] = "Skarabeusz Grobowy",
	["monster.tombScarab.elite"] = "Skarabeusz Strażnik",
	["monster.tombScarab.elite2"] = "Pancerz Zapomnianych",
	["monster.tombScarab.lore"] = "Skarabeusze grobowe wychodzą z piasku tam, gdzie pod wydmą leży komnata. Ich pancerze ktoś kiedyś okuł złotem, żeby strzegły wejścia.",
```
`src/shared/Data/Localization/en.luau`:
<!-- en -->
```lua
	["monster.tombScarab.normal"] = "Tomb Scarab",
	["monster.tombScarab.elite"] = "Warden Scarab",
	["monster.tombScarab.elite2"] = "Shell of the Forgotten",
	["monster.tombScarab.lore"] = "Tomb scarabs rise from the sand where a chamber lies under the dune. Someone once bound their shells in gold so that they would guard the way in.",
```

## 3. Zmień (Wydmy Skorpionów)
`src/shared/Data/Areas/ashen.luau`, `ashen_dunes` (razem z układem łowisk, `docs/zespol/swiat/UKLAD-POTWOROW.md`: poziom rośnie
w głąb, skorpion 55–63, skarabeusz 60–70, mumia 66–70):
<!-- area -->
```lua
			lv = { 55, 70 },
			kinds = { "desertScorpion", "tombScarab", "desertMummy" },
			mix = { desertScorpion = 0.4, tombScarab = 0.3, desertMummy = 0.3 },
```
- `tests/ashen.spec.luau`: wiersz `ashen_dunes` → `{ 55, 70 }, { "desertScorpion", "tombScarab", "desertMummy" }`.
- `tests/data.spec.luau`: liczba gatunków regionu 3: 13 → 14, rodziny `beast`: 5 → 6.
- `tests/scarabmotion.spec.luau`: usuń test „is not in the game yet”.
- Sprawdzone 2026-12-25 w kopii repo z wklejonymi wpisami: wybrane testy danych i ruchu przechodzą poza tymi czterema miejscami;
  pełnego `check.sh`, balansu i wiki z wpisami nie uruchamiano.
- `tools/balance_reasons.luau`, w bloku z `shoreCrab`:
```lua
	local scarab = "new kind of the dunes (UKLAD-POTWOROW, 60-70): a slow armoured beetle beside the scorpion and the mummy, the tombs' existing parts"
	add("Monsters:byId.tombScarab.*", scarab)
	add("LootTables:byId.tombScarab.*", scarab)
```

## 4. Potem
- `lune run tools/contracts_gen.luau`, `lune run tools/quest_budget.luau`, w `wiki/` `npm run data` i `npm run renders`,
  `bash scripts/check.sh`.
- W Studio: `/animlab mob tombScarab horn` (także `jaws`, `slam`, `heavy`, `crush`, `pounce`, `fling`, `alert`, `groom`, `covers`,
  `deathFlip`, `deathDrop`).

## Hitbox: co zmierzono (model = rozmiar w grze, studs)
| Pole | Wartość | Skąd |
|---|---|---|
| `rootSize` | 3.10, 2.28, 4.40 | pancerz bez nóg, głowy i rogu: szerokość 3.11, od brzucha 0.59–0.62 do grzbietu 2.90, od tarczy karku (-2.09) do końca pokryw (2.5) |
| `hipHeight` | 0.62 | prześwit pod brzuchem |
| `height` | 3.00 | czubek rogu |
| `walkSpeed` | 3.6 | chód bez ślizgu (0.4 × `moveSpeed`); nieczytane przy `rig = "static"` |

Cały model: 5.78 szerokości (z nogami), 3.00 wysokości, 6.05 długości (od żuwaczek do tylnych nóg).

## Ruch: co jest pod czym
| Co robi gra | Ruch |
|---|---|
| zwykły cios (0,55 s) | na zmianę `horn` (róg od dołu, przednie nogi w górze) i `jaws` (żuwaczki szeroko, zamknięte w chwili trafienia) |
| `slam` | staje na czterech nogach, cały pancerz spada w chwili trafienia, pokrywy odskakują |
| `crush` (Elita II) | to samo, wyżej, z trzema zamachami |
| `heavyBlow`, `cleave` | `heavy`: róg nisko, kołysze się, wyrzut w górę na ukos |
| spoczynek | `chew` (żuwaczki), `covers` (drgnięcie pokryw), `groom` (przednie nogi czyszczą głowę) |
| śmierć | `deathFlip` (na grzbiet, nogi podwinięte), `deathDrop` (nogi puszczają, pancerz opada) |

## Do dokumentów wspólnych (dopisuje Producent przy scalaniu)
- DECYZJE: „Skarabeusz grobowy: rodzina `beast`, obrona 1,6, zdolność `slam`, `size` 0.77 (model w rozmiarze z gry); do gry razem z
  układem łowisk Pustkowi. `Data/OctoRigs` ma nowe opcjonalne pole `axes` (własna oś i udział kości szczęk, odwłoka, ogona).”
- MAPA-KODU: styl `scarab` → `Data/MonsterStyles/Scarab`, mapa kości w `Data/OctoRigs`, model `art/zespol/potwory/tombScarab/`,
  import `tools/studio/import_tomb_scarab.luau`, test `tests/scarabmotion.spec.luau`.
