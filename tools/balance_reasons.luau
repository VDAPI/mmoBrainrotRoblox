--!strict
-- Balance ledger (S83, balance plan 2.6): which modules hold balance numbers, and why each changed number changed.
-- Sessions append to `reasons`; never edit an older session's entry. The report shows the latest entry.
--
-- BALANCE_MODULES  path from src/shared ("Data/Combat"); `pick` keeps only numbers whose path has one of these
--                  fields, `omit` drops fields of these names at any depth (looks, geometry, duplicated records).
-- CONFIG_KEYS      the only Config fields in the dump (never Config.AdminUserIds).
-- NOT_BALANCE      every other Data module with a one-word reason; `*` stands for one whole path segment.
-- reasons          key of tests/Balance.dataDump ("Combat:monsterHpBase", "Skills/Warrior:[cleave].values.dmg[2]")
--                  or a prefix ending in `*` (only for a new module or a whole table moved at once) ->
--                  { { session = "S<n>", why = "..." }, ... }. A change is explained by an entry of the snapshot's
--                  session or later (tests/Balance.ledger); `Rangi:` keys (ranks) are derived and need none.
-- Every Data file must be on exactly one list (balance.spec "Balance ledger (S83)").

export type Reason = { session: string, why: string }
export type ModuleEntry = { path: string, pick: { string }?, omit: { string }? }

local LOOKS = { "look", "size", "aura", "color", "icon", "glyph", "parts", "colors", "scale" }

-- walka-E (2026-12-15): expToNext x4.9 and every quest EXP derived from it (shares of expToNext, Data/Quests)
local WALKA_E_EXP: { Reason } = {
	{
		session = "2026-12-15",
		why = "walka-E (owner 2026-12-15: 1 -> 100 in 60-80 h for a player drinking potions): expToNext x4.9 at every level (quest rewards are shares of it); the short rest, potions as a rescue and 4-6 s ordinary monsters made the chain pace ~15 h and the rest pace ~24 h; now chain Warrior ~73 h, Hunter ~62, Mage ~60, Cleric ~96, rest ~110-130 h",
	},
}

local M = {
	BALANCE_MODULES = {
		{ path = "Data/AreaProfiles" },
		-- 2026-12-25: party hunting grounds (groups, the healer's cast, the window of the Elite)
		{ path = "Data/PartyGrounds" },
		-- owner 2026-12-15: fishing rods (prices, levels, fishing numbers, upgrade steps)
		{ path = "Data/Rods" },
		-- owner 2026-12-16 (round lowienie-R02): fish sizes, the atlas's titles, the angler's daily orders
		{ path = "Data/FishAtlas" },
		-- S126: the ranked arena (Elo, tiers, brackets, the queue window, match rules); VENUES are geometry, the
		-- lookups are functions of an id
		{ path = "Data/Arena", omit = { "VENUES", "bracket", "mode", "venue", "shopOf", "shopByKey" } },
		{ path = "Data/Areas/Caves", pick = { "levels", "eliteGroups" } },
		-- 2026-12-17: `packs` (PLAN §11, the open world layout's packs and patrols)
		{ path = "Data/Areas/ashen", pick = { "lv", "packs" } },
		{ path = "Data/Areas/coast", pick = { "lv" } },
		{ path = "Data/Areas/duskwood", pick = { "lv" } },
		{ path = "Data/Areas/frostpeak", pick = { "lv" } },
		{ path = "Data/Areas/meadows", pick = { "lv" } },
		-- open world prototype (PLAN §11): packs and patrols per hunting ground (counts, sizes, reach, pace, respawn)
		{ path = "Data/Packs/frostpeak" },
		-- 2026-12-25: the loose herds of the open country (levels, sizes, cells, respawn); Data/WildRoutes is geometry
		{ path = "Data/Wilds", omit = { "rect", "keep" } },
		{ path = "Data/Blessings", omit = LOOKS },
		{ path = "Data/Bonuses" },
		-- 2026-12-15 pvp_list_gonczy: the killer's brand and the wanted poster (audit pvp_strefy P3)
		{ path = "Data/Bounty" },
		{ path = "Data/BossTuning" },
		-- S149: `all` and `world` repeat the records of `byId` (the world boss is dumped there too)
		-- lochy-R01: `anchors` are arena geometry (where helpers rise), `school` the hint keys
		{ path = "Data/Bosses", omit = { "all", "world", "anchors", "school", table.unpack(LOOKS) } },
		{ path = "Data/BuffCategories" },
		{ path = "Data/Classes", omit = LOOKS },
		{ path = "Data/Combat" },
		-- S159: the bosses' and ranged monsters' dodgeable projectile / wave patterns (speeds, counts, shares of damage)
		{ path = "Data/HazardPatterns", omit = { "byId", "look", "color", "sound", "impactSound" } },
		-- S94: the smith recipes (generated from Bases x tiers): only the materials (S94 K2 adds fur and scale)
		{ path = "Data/Crafting", pick = { "materials" } },
		{ path = "Data/Families", omit = LOOKS },
		-- walka-D (2026-12-15): monster temperaments (aggro, help, flee, spread, catch-up run, light abilities, statuses)
		{ path = "Data/Temperaments" },
		-- 2026-12-10: feastById repeats `feasts`
		{ path = "Data/GuildSkills", omit = { "feastById", table.unpack(LOOKS) } },
		-- S159g: guild levels, guild EXP per activity, weekly goals and their rewards, vault and rank defaults; goalById
		-- repeats GOALS
		{ path = "Data/GuildProgress", omit = { "goalById", "GROUPS" } },
		-- S134k: the Huntmaster's shop (prices in Hunter's Marks, weekly limits); byKey repeats ENTRIES
		{ path = "Data/HuntShop", omit = { "byKey", "GROUPS" } },
		-- exp-bor (2026-12-17): moving packs of the hunting grounds (open world only); byArea gathers the regions' tables
		{ path = "Data/HuntPacks" },
		-- open world S5: the mountain shortcuts' guard groups, elites and falling rocks (places are geometry)
		{ path = "Data/WayDangers", omit = { "at", "off", "from", "to" } },
		-- Hunter A (P0): the rules of Focus, Momentum, Hunter's Snare, the falcon and Trophies (init only gathers them),
		-- P6b the Marksman's node numbers
		{ path = "Data/HunterRules/Falcon" },
		{ path = "Data/HunterRules/Focus" },
		{ path = "Data/HunterRules/Marksman" },
		{ path = "Data/HunterRules/Momentum" },
		{ path = "Data/HunterRules/Scout" }, -- P6d: the Guide and the Skirmisher
		{ path = "Data/HunterRules/Snare" },
		{ path = "Data/HunterRules/Trapper" }, -- Hunter A P6c: the Trapper's venom
		{ path = "Data/HunterRules/Trophies" },
		{ path = "Data/ItemTraits", omit = LOOKS },
		-- S134g: skill effects of Legendary and Mythic items (bp numbers and the ItemScore estimate); byId repeats `list`
		{ path = "Data/ItemEffects", omit = { "byId", "nameKey", "lineKey", "TIERS", table.unpack(LOOKS) } },
		{ path = "Data/ItemValue" },
		{ path = "Data/ItemWeights" },
		{ path = "Data/Items/Backpacks", omit = LOOKS },
		{ path = "Data/Items/Bases", omit = LOOKS },
		{ path = "Data/Items/Consumables", omit = LOOKS },
		{ path = "Data/Items/Materials", omit = LOOKS },
		{ path = "Data/Items/Uniques", omit = LOOKS },
		-- the rest of Items/init is the generated byId (Bases x tiers) and slot lists
		{ path = "Data/Items/init", pick = { "startingPotions" } },
		-- S125: the weekly ranking brackets and rewards; board definitions, tabs and the town board are not balance
		{
			path = "Data/Leaderboards",
			omit = { "list", "byId", "tabs", "TOWN", "HOF_SIZE", "WEEK_SOURCES", "get" },
		},
		{ path = "Data/LevelCurves" },
		-- S100: the login reward (gold unit, potion and essence bands, chest weights)
		{ path = "Data/LoginReward" },
		{ path = "Data/LootRules" },
		{ path = "Data/LootTables" },
		{ path = "Data/Luck" },
		-- S94: the level ranges of the maps and generated caves (S94 E1: the Ice Grotto from 71)
		{ path = "Data/Maps", pick = { "minLevel", "maxLevel", "min", "max" } },
		-- open world (2026-12-17, PLAN §10-11): the Meadows' hunting grounds' group counts and sizes, packs, ambushes
		{ path = "Data/MeadowsGrounds" },
		-- owner 2026-12-17 (PLAN §14 "Straż pól"): the field watch's wake, alarm, drive and patrol numbers (the sites are
		-- geometry)
		{ path = "Data/FieldWatch", pick = { "RULES" } },
		{ path = "Data/Market" },
		{ path = "Data/MonsterAbilities", omit = LOOKS },
		{ path = "Data/Monsters", omit = LOOKS },
		-- S162m: where a monster's shot leaves its body; `fwd` and `side` move the server's start of the projectile (a
		-- slightly shorter flight), `up` is drawn only
		{ path = "Data/MonsterRelease", pick = { "fwd", "side" } },
		-- owner 2026-12-09: the two small bonuses of each pet and their limits
		{ path = "Data/PetBonuses" },
		-- owner 2026-12-15 (pets variant A): pet levels (PD curve, PD per source, daily limits, growth per level), the
		-- fighting pet (shares of HPref, mana, skills) and the treats (PD, drop chances, the Trainer's price)
		{ path = "Data/PetLevels" },
		{ path = "Data/PetCombat" },
		{ path = "Data/PetTreats" },
		-- S96: mount speed and start levels are pace numbers; the look, the riding rules, the rider pose and the real
		-- model hook are not
		-- S97: the look scale is geometry too
		{ path = "Data/Mounts", omit = { "look", "scale", "RULES", "RIDER", "assets" } },
		{ path = "Data/Paths/Cleric" },
		{ path = "Data/Paths/Hunter" },
		{ path = "Data/Paths/Mage" },
		-- drzewka 2.0: the Destroyer's mechanic numbers (heavy spell threshold, Burst charges, chain radius)
		{ path = "Data/Paths/DestroyerRules" },
		{ path = "Data/Paths/Warrior" },
		-- list / byId / byClass are the records of the class files (dumped there)
		{ path = "Data/Paths/init", omit = { "list", "byId", "byClass", "trees" } },
		{ path = "Data/Progression" },
		-- S98: the quest EXP budget and the new quest lists (boss, weekly, the S99 contracts)
		{ path = "Data/QuestBudget" },
		-- Q-typy-zadan: the level, population, credit and encounter rules of quest monsters (Logic/QuestSpawns)
		{ path = "Data/QuestSpawnRules" },
		-- Q-zasadzki: the ambushes on escorts (foe levels, wave sizes, the escorted body's health, fail rules)
		{ path = "Data/AmbushRules" },
		{ path = "Data/Quests/Boss" },
		-- S99: RULES.penalty are the rotation weights of Logic/ContractGen (which area, not how much)
		{ path = "Data/Quests/Contracts", omit = { "penalty" } },
		{ path = "Data/Quests/Daily" },
		-- S101b: dialogue fields, not balance (answers, page variants, comment and companion-line counts, routes)
		{
			path = "Data/Quests/Main",
			-- Q-nagrody: chapterEnd / CHOICE_FROM shape the gear ladder (reward.choice), not an amount
			omit = {
				"choices",
				"recall",
				"barks",
				"companion",
				"pages",
				"via",
				"CHAPTERS",
				"chapterOf",
				"chapterEnd",
				"CHOICE_FROM",
			},
		},
		{ path = "Data/Quests/Side", omit = { "choices", "recall", "barks", "companion" } },
		{ path = "Data/Quests/Weekly" },
		-- open world S2: the wagoners' "Oczyść szlak wozu" (prototype only, Data/Quests init)
		{ path = "Data/Quests/Wagon" },
		-- open world S2: the wagons' fares and the fade (spots, wagons and landings are geometry)
		{ path = "Data/Outposts", pick = { "PRICE", "FADE_SECONDS", "WAGON_RANGE" } },
		{ path = "Data/Rarities", omit = LOOKS },
		{ path = "Data/Recipes" },
		{ path = "Data/Shops" },
		{ path = "Data/SkillCurves" },
		-- S137 (DESIGN-18 §5, §9): the shared ladder of the weapon pools and the pool version of every class (the rest of
		-- the pool files are ids, names and buying orders)
		{ path = "Data/SkillPools/init", pick = { "LADDER", "COMMON_LADDER" }, omit = { "byClass" } },
		{ path = "Data/SkillPools/Cleric", pick = { "version" } },
		{ path = "Data/SkillPools/Hunter", pick = { "version" } },
		{ path = "Data/SkillPools/Mage", pick = { "version" } },
		{ path = "Data/SkillPools/Warrior", pick = { "version" } },
		{ path = "Data/Skills/Cleric" },
		{ path = "Data/Skills/Hunter" },
		{ path = "Data/Skills/Mage" },
		{ path = "Data/Skills/Warrior" },
		-- byId / byClass are the records of the class files (dumped there); the rest: RANKS, GCD, HOTBAR_SLOTS, ...
		{ path = "Data/Skills/init", omit = { "byId", "byClass" } },
		{ path = "Data/Stats" },
		-- S129: wall-clock events (the Blood Moon schedule, points, rewards, the Elite chance); byKey repeats `list`, the
		-- sky is a look
		{ path = "Data/ScheduledEvents", omit = { "byKey", "sky" } },
		-- S101: world events (schedule, scale of the commander / champion, contribution threshold, reward, chest)
		{ path = "Data/WorldEvents" },
		-- S159w: the wandering merchant (schedule, stock pools, prices, limits); spots are geometry, look is looks
		{ path = "Data/WanderingMerchant", omit = { "spots", "look", "dyes", "blessingLines", "groups" } },
		-- S149: the world boss (UTC schedule, the arena spot, contribution threshold, reward, item rarities)
		{ path = "Data/WorldBoss" },
		-- Warrior tree A (art/zespol/drzewka/wojownik/HAKI.md): the fixed parts of the Warrior's new path hooks; skill
		-- lists, keys and weapon types are not balance
		{ path = "Data/WarriorRules", omit = { "skills", "skillKey", "twoHanded" } },
		-- S152: the season pass pace (points per source, tier size, the daily monster limit, the growing cap, the catch-up,
		-- grace days); the seasons themselves (dates, tiers, reward lists) and the lookups are not balance
		{ path = "Data/Seasons", omit = { "SEASONS", "list", "KILL_SOURCES", "WEEK" } },
		-- S155: the tutorial reward at level 5 (bound comfort items, no EXP, no gold); MOVE_STUDS / DONE_SECONDS are hint
		-- timings, not balance
		-- S155b: the first valuable drop (FIRST_DROP: the rarity of a one-time copy of the starting weapon)
		-- owner 2026-12-10 (the first hour): the gifts of levels 2-10 (GIFTS, comfort items like REWARD)
		{ path = "Data/Tutorial", pick = { "REWARD", "REWARD_LEVEL", "FIRST_DROP", "GIFTS" } },
	} :: { ModuleEntry },
	-- S134d: AutoPotion and AutoGrind (premium services with limits, like FullElixir / Lure)
	CONFIG_KEYS = {
		"MaxLevel",
		"PotionCooldown",
		"Upgrade",
		"BossLoot",
		"Mount",
		"FullElixir",
		"Lure",
		"LookChange",
		"AutoPotion",
		"AutoGrind",
		"Reroll", -- S134j: bonus reroll at the smith
		"SkillPools", -- S137: the lock after a weapon pool switch in combat
		"Returning", -- S153: the returning player's bonus (outside the pace model)
		"ExpReset", -- owner 2026-12-08: the Monk of Oblivion's EXP reset (a gold sink outside the pace model)
		"ExpFreeze", -- owner 2026-12-10: the Monk of Oblivion's EXP freeze (a gold sink outside the pace model)
		"Deposit", -- przedmioty/depozyt 2026-12-15: vault upgrades for gold (a gold sink outside the pace model)
		"Tunnels", -- S5 open world: the tunnel ways' groups, Elites and traps (prototype only, outside the pace model)
		"MaxActiveMonsters", -- S6: the server's live monster cap (Logic/MonsterBudget)
		"MonsterBudget", -- S6: which groups live and think near the players (Logic/MonsterBudget)
	},
	NOT_BALANCE = {
		["Data/WildRoutes"] = "geometry",
		["Data/SkillKeys/*"] = "wygląd",
		["Data/SkillFx/*"] = "wygląd", -- 2026-12-23: the look of one skill (entry, specs of its pieces)
		["Data/SkillFxIndex"] = "wygląd",
		["Data/SkillFxTypes"] = "wygląd",
		["Data/SkillMotionTypes"] = "wygląd",
		["Data/AdminCommands"] = "sekret",
		["Data/Codes"] = "sekret",
		["Data/Products"] = "sekret",
		["Data/Chests"] = "premium", -- 2026-12-25: Dragon Shop chests; own rules in tests/chests.spec
		["Data/FilmScenes"] = "sekret", -- admin /film <number>: promo scenes (2026-12-25)
		["Data/FilmShots"] = "sekret", -- admin /film camera shots for promo recordings (2026-12-10)
		["Data/WorldPicture"] = "wygląd", -- 2026-12-25: the painted world map's frame and image ids
		["Data/PortalShop"] = "premium", -- S160k: the Portal Master's teleport stones for Dragon Shards (convenience)
		["Data/Localization/*"] = "teksty",
		["Data/Spawns/*"] = "generowane",
		["Data/ItemIconAtlas"] = "generowane",
		["Data/PowerNorm"] = "generowane", -- audyt postac-okno P5: tools/power_norm.luau from the balance model
		["Data/CharacterPower"] = "wygląd", -- audyt postac-okno P5: the power's display scale and labels, no fight number
		["Data/ItemIconSheets"] = "generowane",
		["Data/Items/Generate"] = "generator",
		["Data/Items/BossLegends"] = "generator", -- audit lochy-R01: generated weapons (Bases) with a boss name
		["Data/Paths/Tree"] = "generator", -- drzewka 2.0: expands a class TreeDef (no numbers)
		["Data/Areas/Absorbed"] = "zamienniki",
		["Data/Areas/init"] = "sklejka",
		["Data/Packs/init"] = "sklejka", -- open world prototype: gathers the region pack modules
		["Data/Quests/init"] = "sklejka",
		["Data/Quests/Talk"] = "sklejka", -- S101b: typed constructors of the dialogue fields
		["Data/Skills/Build"] = "sklejka",
		-- drzewka 2.0: Data/Paths/Mage returns this table, so its numbers are dumped (and explained) as Paths/Mage
		["Data/Paths/MageTree"] = "rekord",
		["Data/HunterRules/init"] = "sklejka", -- Hunter A (P0): gathers the HunterRules modules, hook and skill ids
		["Data/*/Types"] = "typy",
		["Data/Terrain/*"] = "wygląd",
		["Data/BossGates"] = "wygląd", -- 2026-12-13: the boss gates' themes, effects and arrival scene
		["Data/WorldLayout"] = "wygląd", -- open world S1 prototype layout (docs/zespol/swiat/PLAN.md §6)
		["Data/WorldWays"] = "wygląd", -- open world S1 walked ways (Data/WorldLayout)
		["Data/LandDefs"] = "wygląd", -- 2026-12-25: the list of the lands' files
		["Data/Lands/*"] = "wygląd", -- open world S4: lands a map owns outside its square (Mill Vale)
		["Data/LandGreens"] = "wygląd", -- 2026-12-25: places of groves, reeds and rim pines on the lands (Logic/LandFlora)
		["Data/Town/*"] = "wygląd",
		["Data/Town/Models/*"] = "generowane", -- 2026-12-16: whole Blender buildings (tools/kit/town_models.py)
		["Data/Farmland"] = "wygląd", -- 2026-12-17: generated farmland layout (tools/maps/farmland_gen.luau), scenery
		["Data/WorldModels/init"] = "wygląd", -- 2026-12-17: open world landmark placements (Logic/WorldModels)
		["Data/WorldModels/Types"] = "wygląd",
		["Data/WorldModels/Dressing"] = "wygląd", -- 2026-12-24: the props round the monsters' seats
		["Data/WorldModels/Models/*"] = "generowane", -- 2026-12-17: landmark models (tools/kit/world_models.py)
		["Data/CaveModels/init"] = "wygląd", -- 2026-12-23: the caves' Blender rooms (Logic/CaveModels)
		["Data/CaveModels/Models/*"] = "generowane", -- tools/kit/cave_models.py
		["Data/CaveModels/Maps/*"] = "generowane",
		["Data/CaveShapes"] = "wygląd",
		["Data/CaveMouth"] = "wygląd", -- studio review 2026-10-21: the rock slabs of a cave mouth on a region map
		["Data/CaveTunnels"] = "wygląd", -- 2026-12-08: the walk-in caves' passages and halls (Logic/CaveTunnel)
		["Data/MapMarks"] = "wygląd",
		["Data/MonsterLooks"] = "wygląd",
		["Data/MonsterAssets"] = "wygląd", -- W26: imported monster models (hitbox numbers copy the generator's)
		["Data/MonsterAssetVariants"] = "wygląd", -- W26: variants drawn with their base's model in their own colour
		["Data/MonsterFronts"] = "wygląd", -- 2026-12-26: which bones tell the front of a boned model
		["Data/MonsterClips/*"] = "generowane", -- W26: bone clips sampled from the imported models
		["Data/BipedClips/*"] = "generowane", -- template animation: mocap baked by tools/anim/bake_biped.py
		["Data/BipedStyles"] = "wygląd", -- template animation: poses and timelines of the biped styles
		["Data/GrimrokStyle"] = "wygląd", -- template animation: the boss Grimrok's poses and timelines
		["Data/MorvaneStyle"] = "wygląd", -- template animation: the boss Morvane's poses and timelines
		["Data/VaelgrathStyle"] = "wygląd", -- template animation: the boss Vaelgrath's poses and timelines
		["Data/HrimvaldStyle"] = "wygląd", -- template animation: the boss Hrimvald's poses and timelines
		["Data/BossStyles"] = "wygląd", -- template animation: the bosses' keyed actions on the biped template
		["Data/AzgorStyle"] = "wygląd", -- template animation: the boss Azgor's poses and timelines
		["Data/BipedRigs"] = "wygląd", -- template animation: bone maps of the bipeds the name rules miss
		["Data/QuadStyles"] = "wygląd", -- template animation: gaits and keyed actions of the quadrupeds
		["Data/QuadRigs"] = "wygląd", -- template animation: bone roles of the quadruped models
		["Data/MonsterRigs/basilisk"] = "wygląd",
		["Data/MonsterRigs/bogSerpent"] = "wygląd",
		["Data/MonsterRigs/gargoyle"] = "wygląd",
		["Data/MonsterRigs/iceWraith"] = "wygląd",
		["Data/MonsterRigs/lynx"] = "wygląd",
		["Data/MonsterRigs/rabbit"] = "wygląd",
		["Data/MonsterRigs/rotEnt"] = "wygląd",
		["Data/MonsterRigs/salamander"] = "wygląd",
		["Data/MonsterRigs/spectralStag"] = "wygląd",
		["Data/MonsterRigs/swampToad"] = "wygląd",
		["Data/MonsterStyles/Basilisk"] = "wygląd",
		["Data/MonsterStyles/Bear"] = "wygląd",
		["Data/MonsterStyles/Boar"] = "wygląd",
		["Data/MonsterStyles/BogSerpent"] = "wygląd",
		["Data/MonsterStyles/Felid"] = "wygląd",
		["Data/MonsterStyles/Gargoyle"] = "wygląd",
		["Data/MonsterStyles/Hare"] = "wygląd",
		["Data/MonsterStyles/IceWraith"] = "wygląd",
		["Data/MonsterStyles/Mammoth"] = "wygląd",
		["Data/MonsterStyles/RotEnt"] = "wygląd",
		["Data/MonsterStyles/Salamander"] = "wygląd",
		["Data/MonsterStyles/Scarab"] = "wygląd",
		["Data/MonsterStyles/Stag"] = "wygląd",
		["Data/MonsterStyles/Toad"] = "wygląd",
		["Data/MonsterStyles/Wyvern"] = "wygląd",
		["Data/RigidStyles"] = "wygląd", -- template animation: gaits and keyed actions of the rigid (boneless) models
		["Data/RigidRigs"] = "wygląd", -- template animation: bone chains of a rigid kind with a skeleton
		["Data/OctoRigs"] = "wygląd", -- template animation: leg maps of the many-legged crawlers with a skeleton
		["Data/FlyerStyles"] = "wygląd", -- template animation: wingbeats and keyed actions of the flyers
		["Data/MotionFx"] = "wygląd", -- template animation: the effects the actions release (breath, nova, dust)
		["Data/FlyerRigs"] = "wygląd", -- template animation: bone roles of the flyer models
		["Data/WeaponLooks"] = "wygląd",
		["Data/WeaponModels"] = "wygląd", -- themed held models of tiers 25+ (tools/weapons/forge)
		["Data/SkillMotions"] = "wygląd",
		["Data/SkillVfx"] = "wygląd",
		["Data/SgVfxPieces"] = "wygląd", -- owner 2026-12-08: the skill signatures of every class (layer, phase, cost)
		["Data/SkillJuice"] = "wygląd", -- owner 2026-11-10: the shared flare / punch / camera kick of every skill
		["Data/AttackMotions"] = "wygląd",
		["Data/Ambience"] = "wygląd",
		["Data/MapLooks"] = "wygląd", -- W01
		["Data/Horizons"] = "wygląd", -- W12: the land beyond the edge of a map (client-built ring)
		["Data/Kit"] = "wygląd", -- W02: asset kit models for the generators' props
		["Data/KitColors"] = "wygląd", -- miasto R03: colours of the Blender kit models (generated)
		["Data/KitMarks"] = "wygląd", -- 2026-12-25: marker cubes of the Blender kit models (generated)
		["Data/LowCover"] = "wygląd", -- 2026-12-25: where the plants stay low, so nothing hides the monsters
		["Data/Locomotion"] = "wygląd", -- W08: base motion clips of player characters
		["Data/BodyLooks"] = "wygląd", -- W09: the base body, its scale and the Roblox hairstyles
		["Data/OutfitsK"] = "wygląd", -- owner 2026-12-25: the hinges and glows of the outfits' woman's cut
		["Data/BodyK"] = "wygląd", -- owner 2026-12-25: the woman's body parts and attachments
		["Data/Sfx"] = "wygląd", -- S111: sound effect keys (ids, volume, pitch, roll-off)
		["Data/AudioIds"] = "wygląd", -- owner 2026-12-08: ids of the owner's own sound uploads
		["Data/Music"] = "wygląd", -- owner 2026-12-08: music tracks and where they play
		["Data/VfxTextures"] = "wygląd", -- S112: effect texture ids, sizes and flipbooks
		["Data/HitFx"] = "wygląd", -- S113: hit sparks by the target's material
		["Data/MonsterMotions"] = "wygląd", -- S117: attack, death and hit styles of generated monsters
		["Data/BossMotions"] = "wygląd", -- S117: poses, effects and shakes of boss attacks, roars, deaths
		["Data/UiArt"] = "generowane", -- S119: interface picture registry (tools/icons/import_ui.py)
		["Data/UiArtSheets"] = "generowane", -- S119: asset ids of the interface pictures
		["Data/UiPalette"] = "wygląd", -- S135: interface colours (parchment and iron) and their contrast pairs
		["Data/MapLandmarks"] = "wygląd", -- 2026-12-17: the city's important buildings on the map (ids and names)
		["Data/UiWindows"] = "wygląd", -- S135: which windows already use the parchment look
		["Data/Folds/*"] = "wygląd", -- UI plan 2026-11-10: which interface sections stand open by default (per device)
		["Data/DamageNumbers"] = "wygląd",
		["Data/Elements"] = "wygląd",
		-- prices of the older outfits remade on body B: 500 or 600, the remade ones are the cheaper ones (owner 2026-12-23);
		-- R14: outfit_lc_nightlord_black 1400 -> 600, outfit_lc_wanderer_indigo 1100 -> 500; R15: outfit_lc_rose_starry 1300 -> 600;
		-- 2026-12-25: outfit_lc_tailcoat_count 500 -> 600, one price with its pair outfit_lc_rose_starry
		["Data/Cosmetics"] = "wygląd",
		["Data/CosmeticStyles"] = "wygląd", -- 2026-12-12: every aura, trail and weapon effect its own layers (world and wardrobe)
		["Data/CosmeticLights"] = "wygląd", -- 2026-12-22: the pieces of the worn lights (wisps, a lantern)
		["Data/WeaponFx"] = "wygląd", -- 2026-12-23: the solid signatures of the weapon effects
		["Data/WeaponWork"] = "wygląd", -- 2026-12-25: the part of a weapon its effect sits on
		["Data/FaceParts"] = "wygląd", -- owner 2026-12-07: beards, head details and paints drawn from parts
		["Data/FaceKit"] = "wygląd", -- owner 2026-12-08: the Blender face kit (beards, details, face masks)
		["Data/FaceKitPieces"] = "wygląd", -- owner 2026-12-08: its pieces (generated by tools/faces/gen_pieces.py)
		["Data/HeadB"] = "wygląd", -- 2026-12-23: the sculpted heads, their hair, brows and beards (tools/postac/glowa)
		["Data/LookTiles"] = "generowane", -- 2026-12-23: where each creator thumbnail lies on the picture sheets
		["Data/LookTilesK"] = "generowane", -- 2026-12-23: where each creator thumbnail lies on the picture sheets
		["Data/ClassLooks"] = "wygląd", -- S132: class looks, creator choices, catalog hooks (DESIGN-17 §9a)
		["Data/StarterOutfits"] = "wygląd", -- the free starting outfits
		["Data/RewardOutfits"] = "wygląd", -- 2026-12-26: the outfits won in the game, cut from the shop ones
		["Data/ClassIntro"] = "wygląd", -- start-R02 kreator: creator class scene (bars for new players, backdrop, look)
		["Data/NamePools"] = "teksty", -- start-R02 kreator: syllables of the creator's rolled names
		["Data/LayeredLooks"] = "wygląd", -- 2026-12-07/11: layered class looks (cage-fitted layers) over the base kits
		["Data/LayeredOutfits"] = "wygląd", -- 2026-12-12: generated layered looks of the pattern sheet's outfits
		["Data/OutfitsB"] = "wygląd", -- 2026-12-16: generated body B and its outfits (tools/postac/roblox_b.py)
		["Data/OutfitDyes"] = "wygląd", -- 2026-12-23: cloth colours of the dye maps (tools/postac/barwniki.py)
		["Data/LayeredKitSway"] = "wygląd", -- 2026-12-12: generated swinging panels of those outfits' kits
		["Data/AttackBody"] = "wygląd", -- 2026-12-07: the body layer of basic attacks (anticipation, lunge)
		["Data/ClassKits"] = "wygląd", -- 2026-12-07: Blender class kits, colour roles and the block figure
		["Data/ClassKitPieces"] = "wygląd", -- 2026-12-07: generated piece list of the Blender class kits
		["Data/PetFaces"] = "wygląd", -- 2026-12-27: the head squares of the pets' pictures (Hud/PetRing)
		["Data/PetModels"] = "wygląd", -- 2026-12-07: Blender pet models, mesh name scheme and fixed colours
		["Data/PetRigs"] = "wygląd", -- 2026-12-11: skinned pets' bone motion (sit, flight, hops, blinks)
		["Data/NpcLooks"] = "wygląd", -- W31: the outfits of the NPCs without the owner's model
		["Data/GatherLooks"] = "wygląd", -- owner 2026-12-07: ore and herb node looks (Logic/GatherLayout)
		["Data/VfxMeshes"] = "wygląd", -- owner 2026-12-07: Blender skill-effect meshes (client/Vfx/MeshFx)
		["Data/StatusAuras"] = "wygląd", -- owner 2026-12-07: lasting auras of buffs and debuffs (client/Vfx/StatusAura)
		["Data/CharacterLife"] = "wygląd", -- owner 2026-12-07: lean, landing dip, combat stance, head of characters
		["Data/NpcStyles"] = "wygląd", -- NPC animation 2026-10-26: the roles' moves and timings
		["Data/NpcRigs"] = "wygląd", -- NPC animation 2026-10-26: what each NPC model's rig needs
		["Data/Emotes"] = "wygląd", -- S123: emote motions (Data/SkillMotions format), aliases, cooldown
		["Data/Titles"] = "wygląd",
		["Data/GuildBanners"] = "wygląd", -- S159g: guild banner emblems and colours
		["Data/Changelog"] = "teksty", -- S153: the in-game "What has changed" log (ids, days, text keys)
		["Data/Achievements"] = "postęp", -- S151: achievement milestones and rewards (gold checked in balance.spec)
		["Data/Bestiary"] = "postęp", -- S151c: bestiary tiers and points; the family bonus cap checked in balance.spec
		["Data/Binding"] = "reguły", -- owner 2026-10-31: which items bind and when (no numbers but a rarity threshold)
		["Data/Cutscenes"] = "wygląd", -- S102: story cutscenes: camera shots and text keys
		["Data/ArenaPit"] = "geometria", -- S127: the arena server map (sand, stands, start points)
		["Data/BodyGroups"] = "reguły", -- owner 2026-11-10: which bodies collide (players, monsters, their blockers)
		["Data/Portals"] = "świat",
		["Data/QuestPlaces"] = "świat", -- Q-otwarty-swiat: named places of the quest steps (map points, no numbers)
		["Data/Npcs"] = "świat",
		["Data/Voyages"] = "świat", -- Wybrzeże Mgieł: the captain's voyages (all "Wkrótce", no numbers)
		["Data/Mailboxes"] = "świat", -- audyt-spolecznosc 2026-12-15: the mailboxes (service points of the mail)
		["Data/Keybinds"] = "świat",
		["Data/SettingsTabs"] = "świat", -- audit R01: the settings window's tabs and their setting names
		["Data/Fish"] = "zbieractwo",
		["Data/GatherNodes"] = "zbieractwo",
		["Data/Experiments"] = "odkrycia", -- ALCH-2 2026-12-15: the Experiment Cauldron (recipes as sets, looks, short buffs)
		["Data/Items/Strange"] = "odkrycia", -- ALCH-2 2026-12-15: Strange Potions generated from Data/Experiments
	} :: { [string]: string },
	reasons = {
		["Bosses:FEW[1].hp"] = {
			{
				session = "2026-12-09",
				why = 'owner 2026-12-09 (Grimrok solo at 23 in 10 min, "must be hard solo"): a dungeon boss against 1 / 2 players gets more HP and damage (Logic/BossScaling.fewMul); 3+ players and the world boss unchanged',
			},
		},
		["Bosses:FEW[1].damage"] = {
			{
				session = "2026-12-09",
				why = 'owner 2026-12-09 (Grimrok solo at 23 in 10 min, "must be hard solo"): a dungeon boss against 1 / 2 players gets more HP and damage (Logic/BossScaling.fewMul); 3+ players and the world boss unchanged',
			},
		},
		["Bosses:FEW[2].hp"] = {
			{
				session = "2026-12-09",
				why = 'owner 2026-12-09 (Grimrok solo at 23 in 10 min, "must be hard solo"): a dungeon boss against 1 / 2 players gets more HP and damage (Logic/BossScaling.fewMul); 3+ players and the world boss unchanged',
			},
			{
				session = "2026-12-15",
				why = "2026-12-15 dungeon audit (owner accepted 2026-12-15, WSPOLNE 7): every party size has its HP row (5+ = [5]); with skills 3 players ~4-5 min (Grimrok ~3-4 via its partyHp), 2 players ~6-8, solo unchanged and still past the fury wall (lune run tools/diag/boss_solo_diag.luau): 1.15 -> 2.1",
			},
		},
		["Bosses:FEW[2].damage"] = {
			{
				session = "2026-12-09",
				why = 'owner 2026-12-09 (Grimrok solo at 23 in 10 min, "must be hard solo"): a dungeon boss against 1 / 2 players gets more HP and damage (Logic/BossScaling.fewMul); 3+ players and the world boss unchanged',
			},
		},
		["Bosses:FEW[3].hp"] = {
			{
				session = "2026-12-15",
				why = "2026-12-15 dungeon audit (owner accepted 2026-12-15, WSPOLNE 7): every party size has its HP row (5+ = [5]); with skills 3 players ~4-5 min (Grimrok ~3-4 via its partyHp), 2 players ~6-8, solo unchanged and still past the fury wall (lune run tools/diag/boss_solo_diag.luau)",
			},
		},
		["Bosses:FEW[3].damage"] = {
			{
				session = "2026-12-15",
				why = "2026-12-15 dungeon audit (owner accepted 2026-12-15, WSPOLNE 7): every party size has its HP row (5+ = [5]); with skills 3 players ~4-5 min (Grimrok ~3-4 via its partyHp), 2 players ~6-8, solo unchanged and still past the fury wall (lune run tools/diag/boss_solo_diag.luau)",
			},
		},
		["Bosses:FEW[4].hp"] = {
			{
				session = "2026-12-15",
				why = "2026-12-15 dungeon audit (owner accepted 2026-12-15, WSPOLNE 7): every party size has its HP row (5+ = [5]); with skills 3 players ~4-5 min (Grimrok ~3-4 via its partyHp), 2 players ~6-8, solo unchanged and still past the fury wall (lune run tools/diag/boss_solo_diag.luau)",
			},
		},
		["Bosses:FEW[4].damage"] = {
			{
				session = "2026-12-15",
				why = "2026-12-15 dungeon audit (owner accepted 2026-12-15, WSPOLNE 7): every party size has its HP row (5+ = [5]); with skills 3 players ~4-5 min (Grimrok ~3-4 via its partyHp), 2 players ~6-8, solo unchanged and still past the fury wall (lune run tools/diag/boss_solo_diag.luau)",
			},
		},
		["Bosses:FEW[5].hp"] = {
			{
				session = "2026-12-15",
				why = "2026-12-15 dungeon audit (owner accepted 2026-12-15, WSPOLNE 7): every party size has its HP row (5+ = [5]); with skills 3 players ~4-5 min (Grimrok ~3-4 via its partyHp), 2 players ~6-8, solo unchanged and still past the fury wall (lune run tools/diag/boss_solo_diag.luau)",
			},
		},
		["Bosses:FEW[5].damage"] = {
			{
				session = "2026-12-15",
				why = "2026-12-15 dungeon audit (owner accepted 2026-12-15, WSPOLNE 7): every party size has its HP row (5+ = [5]); with skills 3 players ~4-5 min (Grimrok ~3-4 via its partyHp), 2 players ~6-8, solo unchanged and still past the fury wall (lune run tools/diag/boss_solo_diag.luau)",
			},
		},
		["Bosses:FEW[1].channel"] = {
			{
				session = "2026-12-15",
				why = "2026-12-15 dungeon audit: a channel's breakPct counts from the boss HP of the 2026-12-09 rows (x1.4 / x1.15 / x1), so the longer party fight does not make the spell harder to break (BossScaling.channelShare)",
			},
			{
				session = "2026-12-23",
				why = "bossy.pomysly A2: 1.4 -> 0.7, solo only: a damage build alone (berserker at the boss level, x0.75 uptime) breaks the Requiem / Absolute Zero in ~3.8-4.1 s of 4.5, the weak solo farming builds still need more level; before only the boss Mage could. HP and damage solo unchanged (tools/diag/boss_solo_diag.luau)",
			},
		},
		["Bosses:FEW[2].channel"] = {
			{
				session = "2026-12-15",
				why = "2026-12-15 dungeon audit: a channel's breakPct counts from the boss HP of the 2026-12-09 rows (x1.4 / x1.15 / x1), so the longer party fight does not make the spell harder to break (BossScaling.channelShare)",
			},
		},
		["Bosses:FEW[3].channel"] = {
			{
				session = "2026-12-15",
				why = "2026-12-15 dungeon audit: a channel's breakPct counts from the boss HP of the 2026-12-09 rows (x1.4 / x1.15 / x1), so the longer party fight does not make the spell harder to break (BossScaling.channelShare)",
			},
		},
		["Bosses:FEW[4].channel"] = {
			{
				session = "2026-12-15",
				why = "2026-12-15 dungeon audit: a channel's breakPct counts from the boss HP of the 2026-12-09 rows (x1.4 / x1.15 / x1), so the longer party fight does not make the spell harder to break (BossScaling.channelShare)",
			},
		},
		["Bosses:FEW[5].channel"] = {
			{
				session = "2026-12-15",
				why = "2026-12-15 dungeon audit: a channel's breakPct counts from the boss HP of the 2026-12-09 rows (x1.4 / x1.15 / x1), so the longer party fight does not make the spell harder to break (BossScaling.channelShare)",
			},
		},
		["Bosses:SPLIT.inside"] = {
			{
				session = "2026-12-15",
				why = "2026-12-15 dungeon audit (WSPOLNE 1, owner accepted): one golden circle rule for every boss and party size, solo too: each fighter inside takes 0.4 of its own max HP whoever else stands there, nobody inside = 1.2 on every fighter (kills); no defence (Logic/BossMechanics.splitPct)",
			},
		},
		["Bosses:SPLIT.empty"] = {
			{
				session = "2026-12-15",
				why = "2026-12-15 dungeon audit (WSPOLNE 1, owner accepted): one golden circle rule for every boss and party size, solo too: each fighter inside takes 0.4 of its own max HP whoever else stands there, nobody inside = 1.2 on every fighter (kills); no defence (Logic/BossMechanics.splitPct)",
			},
		},
		["Bosses:byId.grimrok.partyHp"] = {
			{
				session = "2026-12-15",
				why = "2026-12-15 dungeon audit (WSPOLNE 7): Grimrok, the first boss, ~3-4 min for 3 players and ~6 for 2 with skills: x0.49 of the FEW party rows",
			},
		},
		["Bosses:byId.grimrok.attacks[boulder].split.missAll"] = {
			{
				session = "2026-12-15",
				why = "2026-12-15 dungeon audit: the per-attack missAll (and the damage shared by the number inside) replaced by the one golden circle rule Data/Bosses.SPLIT",
			},
		},
		["Bosses:byId.azgor.attacks[volcanoHeart].split.missAll"] = {
			{
				session = "2026-12-15",
				why = "2026-12-15 dungeon audit: the per-attack missAll (and the damage shared by the number inside) replaced by the one golden circle rule Data/Bosses.SPLIT",
			},
		},
		["Bosses:byId.vaelgrath.attacks[iceComet].split.missAll"] = {
			{
				session = "2026-12-15",
				why = "2026-12-15 dungeon audit: the per-attack missAll (and the damage shared by the number inside) replaced by the one golden circle rule Data/Bosses.SPLIT",
			},
		},
		["Bosses:byId.hrimvald.attacks[shatterStone].split.missAll"] = {
			{
				session = "2026-12-15",
				why = "2026-12-15 dungeon audit: the per-attack missAll (and the damage shared by the number inside) replaced by the one golden circle rule Data/Bosses.SPLIT",
			},
		},
		["MonsterAbilities:byId.warlordRally.split.missAll"] = {
			{
				session = "2026-12-15",
				why = "2026-12-15 dungeon audit: the per-attack missAll (and the damage shared by the number inside) replaced by the one golden circle rule Data/Bosses.SPLIT",
			},
		},
		["Bosses:FURY.after"] = {
			{
				session = "2026-12-09",
				why = "owner 2026-12-09 (hard solo): the fury a minute after the enrage, every fighter loses a growing share of max HP each pulse (hard wall ~9.3 min; dungeon bosses only)",
			},
		},
		["Bosses:FURY.every"] = {
			{
				session = "2026-12-09",
				why = "owner 2026-12-09 (hard solo): the fury a minute after the enrage, every fighter loses a growing share of max HP each pulse (hard wall ~9.3 min; dungeon bosses only)",
			},
		},
		["Bosses:FURY.pct"] = {
			{
				session = "2026-12-09",
				why = "owner 2026-12-09 (hard solo): the fury a minute after the enrage, every fighter loses a growing share of max HP each pulse (hard wall ~9.3 min; dungeon bosses only)",
			},
		},
		["Bosses:FURY.grow"] = {
			{
				session = "2026-12-09",
				why = "owner 2026-12-09 (hard solo): the fury a minute after the enrage, every fighter loses a growing share of max HP each pulse (hard wall ~9.3 min; dungeon bosses only)",
			},
		},
		["Bosses:STILL.seconds"] = {
			{
				session = "2026-12-09",
				why = "owner 2026-12-09 (punish standing still): a circle under a fighter who stays 5 s in one spot (a big blow to dodge, ~45 % of a Mage's HP)",
			},
		},
		["Bosses:STILL.radius"] = {
			{
				session = "2026-12-09",
				why = "owner 2026-12-09 (punish standing still): a circle under a fighter who stays 5 s in one spot (a big blow to dodge, ~45 % of a Mage's HP)",
			},
		},
		["Bosses:STILL.size"] = {
			{
				session = "2026-12-09",
				why = "owner 2026-12-09 (punish standing still): a circle under a fighter who stays 5 s in one spot (a big blow to dodge, ~45 % of a Mage's HP)",
			},
		},
		["Bosses:STILL.windup"] = {
			{
				session = "2026-12-09",
				why = "owner 2026-12-09 (punish standing still): a circle under a fighter who stays 5 s in one spot (a big blow to dodge, ~45 % of a Mage's HP)",
			},
		},
		["Bosses:STILL.damage"] = {
			{
				session = "2026-12-09",
				why = "owner 2026-12-09 (punish standing still): a circle under a fighter who stays 5 s in one spot (a big blow to dodge, ~45 % of a Mage's HP)",
			},
		},
		["Bosses:byId.grimrok.enrageAfter"] = {
			{
				session = "2026-12-09",
				why = "owner 2026-12-09 (hard solo): enrage 10 -> 8 min (3 players of the model still finish before 0.8 x enrage); the fury follows a minute later",
			},
		},
		["Bosses:byId.morvane.enrageAfter"] = {
			{
				session = "2026-12-09",
				why = "owner 2026-12-09 (hard solo): enrage 10 -> 8 min (3 players of the model still finish before 0.8 x enrage); the fury follows a minute later",
			},
		},
		["Bosses:byId.azgor.enrageAfter"] = {
			{
				session = "2026-12-09",
				why = "owner 2026-12-09 (hard solo): enrage 10 -> 8 min (3 players of the model still finish before 0.8 x enrage); the fury follows a minute later",
			},
		},
		["Bosses:byId.vaelgrath.enrageAfter"] = {
			{
				session = "2026-12-09",
				why = "owner 2026-12-09 (hard solo): enrage 10 -> 8 min (3 players of the model still finish before 0.8 x enrage); the fury follows a minute later",
			},
		},
		-- S87: global balance fixes 20-100 (balance plan C, D; docs/SESJE.md S87). Anchors 45 / 70 / 100 are provisional:
		-- S92 owns 45, S93 70, S94 100.
		["LevelCurves:curves.monsterHp[*"] = {
			{
				session = "S87",
				why = "D1 / G1-G3, G6: new curve 1 / 1.20 / 1.32 / 1.47 (100 raised from 1.43: Mage 1 on 1 5.37 s < 5.5 on 90-100); G1-G3 and G6 272/272 in band",
			},
		},
		["LevelCurves:curves.monsterAtk[*"] = {
			{
				session = "S87",
				why = "D1 / G1-G3: new curve 1 / 1.07 / 1.11 / 1.14 (plan start; HP lost 1 on 1 13-18 %)",
			},
		},
		["LevelCurves:curves.eliteHp[*"] = {
			{
				session = "S87",
				why = "D4: new curve 1 / 1.08 / 1.11 / 1.13; generic Elite for the Warrior 28.2 / 27.2 / 26.5 s and 62 / 59 / 57 % HP at 45 / 70 / 100 (band 20-36 s, 55-95 %)",
			},
		},
		["LevelCurves:curves.eliteDmg[*"] = {
			{
				session = "S87",
				why = "D4: new curve 1 / 1.05 / 1.06 / 1.07 (Warrior Elite in REGION_TARGETS.eliteSingle)",
			},
		},
		["LevelCurves:curves.elite2Hp[*"] = {
			{ session = "S87", why = "D4: new Elite II curve, neutral 1 / 1 / 1 / 1 until the region sessions" },
		},
		["LevelCurves:curves.elite2Dmg[*"] = {
			{ session = "S87", why = "D4: new Elite II curve, neutral 1 / 1 / 1 / 1 until the region sessions" },
		},
		["LevelCurves:curves.manaCost.Mage[2][2]"] = {
			{
				session = "S87",
				why = "G10 / T-SK4: 1.4 -> 1.89, geometric mean of what Destroyer exp (2.36) and Arcanist boss (1.52) need",
			},
			{
				session = "S147",
				why = "manaCost.Mage lowered from 25 (T-SK4 of the element variants: the pools cast every spell of their bar; at 45 / 70 / 100 the Arcanist's variants 2.0-2.4, the Destroyer's 2.0-2.8 but the ice Destroyer at 70); 25: 1.37 -> 1.02 (the curve never falls)",
			},
		},
		["LevelCurves:curves.manaFlow*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11 (at 100 the Mage's spells cost ~50 of 4000 mana): new curve on every mana cost, the mana regeneration and the per-hit returns, so a cast is again a few % of the pool while T-SK4 keeps its tuning; 1-20 unchanged",
			},
		},
		["LevelCurves:curves.manaCost.Mage[3][2]"] = {
			{
				session = "S87",
				why = "G10 / T-SK4: 1.9 -> 2.59, geometric mean of Destroyer exp (3.51) and Arcanist boss (1.91)",
			},
			{
				session = "S147",
				why = "manaCost.Mage lowered from 25 (T-SK4 of the element variants: the pools cast every spell of their bar; at 45 / 70 / 100 the Arcanist's variants 2.0-2.4, the Destroyer's 2.0-2.8 but the ice Destroyer at 70); 30: 1.47 -> 1.04",
			},
		},
		["LevelCurves:curves.manaCost.Mage[4][2]"] = {
			{
				session = "S87",
				why = "G10 / T-SK4: 2.5 -> 3.49, geometric mean of Destroyer exp (6.1) and Arcanist boss (2.0)",
			},
			{
				session = "S147",
				why = "manaCost.Mage lowered from 25 (T-SK4 of the element variants: the pools cast every spell of their bar; at 45 / 70 / 100 the Arcanist's variants 2.0-2.4, the Destroyer's 2.0-2.8 but the ice Destroyer at 70); 40: 1.82 -> 1.08",
			},
		},
		["LevelCurves:curves.heal[2][2]"] = {
			{ session = "S87", why = "G10 / T-SK5: 1 -> 2.33, Healer dungeon on Defender 0.272 -> 0.300 at 45" },
		},
		["LevelCurves:curves.heal[3][2]"] = {
			{ session = "S87", why = "G10 / T-SK5: 1 -> 0.31, Healer dungeon on Defender 0.323 -> 0.300 at 70" },
		},
		["LevelCurves:curves.heal[4][2]"] = {
			{
				session = "S87",
				why = "G10 / T-SK5: 1 -> 0.67, Healer dungeon on Defender 0.365 -> 0.350 at 100 (the HP part alone is 0.319: aim at the top)",
			},
		},
		["LevelCurves:elitePairChance*"] = {
			{
				session = "S87",
				why = "D5: new region table, neutral 0.5 (the old AreaSpawns.cave constant; same Rng use)",
			},
		},
		["LevelCurves:dropFactor*"] = {
			{ session = "S87", why = "D5: new region table, neutral 1 (same table and Rng use as before)" },
		},
		["Bonuses:scaling*"] = {
			{
				session = "S87",
				why = "C1 / G7: scale constants moved from ItemRoll.scaleFor; new pctCapIlvl 20 (pct x1.33 instead of x2.67 at 100): Legendary W 31.7 % at 100 (was 41.1)",
			},
		},
		["BossTuning:extra*"] = {
			{
				session = "S117",
				why = "FIX 2026-10-15 (owner): new table, shield-phase casts and anti-kiting ranged attacks outside the S87 schedule",
			},
		},
		["BossTuning:far*"] = {
			{
				session = "S117",
				why = "FIX 2026-10-15 (owner): new keys, kiting = no fighter within 14 studs for 2.5 s",
			},
		},
		["Progression:variantMultiplier.elite"] = {
			{
				session = "S117",
				why = "FIX 2026-10-15 (owner): 4 -> 1.5, Elites are for drops, not levelling (EXP per HP below a normal monster; pace model counts normals only)",
			},
		},
		["Progression:variantMultiplier.elite2"] = {
			{
				session = "S117",
				why = "FIX 2026-10-15 (owner): 12 -> 4, Elite II is for drops, not levelling (HP x10)",
			},
		},
		["Rarities:dropWeights.elite2*"] = {
			{
				session = "2026-12-09",
				why = "owner: Elite II per kill Heroic ~20 %, Legendary ~2.5 % (was 75 % / 7.5 %); Unique takes the rest",
			},
		},
		["Rarities:twoHandedBonusMul"] = {
			{
				session = "S87",
				why = "C2 / G8: regular lines of a rolled two-handed weapon x2.7 (bez cech 269/280 in band; plan start 1.75 gave 237)",
			},
		},
		["Rarities:upgradeStatPerLevelTwoHanded"] = {
			{
				session = "S87",
				why = "C2 / G8: two-handed base +6.6 % per upgrade level (Common +9 up to 1.035; plan start 7 %)",
			},
		},
		["Config:Upgrade.goldHigh"] = {
			{
				session = "S87",
				why = "C3 / G9: 40 -> 20, +1..+3 / income at 100 1.68 -> 0.84; +1..+9 protected 39.8 -> 19.9 levels",
			},
		},
		["Config:Upgrade.legendCoreFrom"] = {
			{ session = "S87", why = "C4: new key, Legend Core from +8 (was +7): protected +7..+9 10.8 -> 8.3 cores" },
		},
		["Items/Consumables:[potion_hp_4].level"] = { { session = "S87", why = "D3: Great potion from 45 (was 1)" } },
		["Items/Consumables:[potion_hp_5].level"] = { { session = "S87", why = "D3: Mighty potion from 70 (was 1)" } },
		["Items/Consumables:[potion_mana_4].level"] = { { session = "S87", why = "D3: Great potion from 45 (was 1)" } },
		["Items/Consumables:[potion_mana_5].level"] = { { session = "S87", why = "D3: Mighty potion from 70 (was 1)" } },
		["Items/Consumables:[potion_energy_4].level"] = {
			{ session = "S87", why = "D3: Great potion from 45 (was 1)" },
		},
		["Items/Consumables:[potion_energy_5].level"] = {
			{ session = "S87", why = "D3: Mighty potion from 70 (was 1)" },
		},
		["GuildProgress:*"] = {
			{
				session = "S159a",
				why = "new module: guild levels from members' play, weekly guild goals (guild EXP, treasury gold, 5 shards per goal), vault slots and default rank rights (owner: develop guilds)",
			},
		},
		["BossTuning:*"] = {
			{
				session = "S87",
				why = "D3: constants moved from Boss.luau and the scripts without changing their values (new module)",
			},
		},
		-- S88: weapon traits, lines, monster defence and named Mythics 20-100 (docs/SESJE.md S88). Trait values: the
		-- mean over the trait's situations (equal weights) on its path build, Common +0 at 45 / 70 / 100
		-- (SkillModel.traitTarget, Balance.TRAIT_TARGETS); band 0.04-0.06 (STATY 14, answer 6).
		["ItemTraits:byId.swordplay.value"] = {
			{
				session = "S88",
				why = "C2: counter bonus 25 -> 33 %: Swordplay 0.038-0.041 -> 0.041-0.044 (group, elite, boss on Samotnik)",
			},
		},
		["ItemTraits:byId.twinCut.value"] = {
			{
				session = "S88",
				why = "C2: 40 -> 58 %: Twin Cut 0.030-0.034 -> 0.043-0.050 (single, elite on Chorąży)",
			},
		},
		["ItemTraits:byId.reaping.value"] = {
			{
				session = "S88",
				why = "C2: 1 -> 0.7 % max HP per kill: Reaping solo 0.074-0.079 -> 0.050-0.054 (the boss waves only in the report)",
			},
		},
		["ItemTraits:byId.rendingGash.value"] = {
			{
				session = "S88",
				why = "C2: 30 -> 36 %: Rending Gash 0.038-0.039 -> 0.045-0.046 without the bleed nodes, 0.040-0.061 with them (<= 0.08)",
			},
		},
		["ItemTraits:byId.runThrough.value"] = {
			{
				session = "S88",
				why = "C2: 25 -> 55 %: Run Through in a group 0.020-0.025 -> 0.044-0.054 (band width untouched; the boss alone 0)",
			},
		},
		["ItemTraits:byId.parry.value"] = {
			{
				session = "S88",
				why = "C2 / E1: block heal 0.5 -> 0.1 % max HP (one decimal in the tooltip; 0.2 gives 0.126 EHP at 100): Parry tank 0.061 -> 0.054; both traits of sword + shield on Samotnik 0.145-0.159 -> 0.072-0.095 EHP (<= 0.12)",
			},
		},
		["ItemTraits:byId.harrying.value"] = {
			{ session = "S88", why = "C2: chance 15 -> 6 %: Harrying solo 0.114-0.116 -> 0.050-0.051" },
		},
		["ItemTraits:byId.toxicBarbs.value"] = {
			{
				session = "S88",
				why = "C2: 30 -> 38 %: Toxic Barbs 0.033-0.038 -> 0.043-0.048 without the venoms, 0.059-0.066 with them (<= 0.08)",
			},
		},
		["ItemTraits:byId.criticalForce.value"] = {
			{
				session = "S88",
				why = "C2: 25 -> 20 crit points: Critical Force 0.061-0.073 -> 0.049-0.058 (Strzelec Wyborowy, single and group)",
			},
		},
		["ItemTraits:byId.easyPrey.value"] = {
			{ session = "S88", why = "C2: 10 -> 9 %: Easy Prey controlled 0.054-0.061 -> 0.049-0.055 (Traper)" },
		},
		["ItemTraits:byId.fullDraw.value"] = {
			{
				session = "S88",
				why = "C2: 30 -> 45 % x weapon speed: Full Draw 0.028-0.039 -> 0.043-0.059 with every Hunter weapon (Traper bow the lowest)",
			},
		},
		["ItemTraits:byId.elementalSpark.params.burnPct"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: 80 -> 78 (T1 fire Spark on the Executor boss Arcanist at 70: 0.0601 over 0.060)",
			},
			{
				session = "S88",
				why = "C5: burn 30 -> 80 % of the hit: Spark fire 0.016-0.018 -> 0.043-0.049 (mana, group; the chance 35 sits at onHitChanceCap from Legendary)",
			},
		},
		["ItemTraits:byId.elementalSpark.params.arcPct"] = {
			{ session = "S88", why = "C5: arc 40 -> 110 %: Spark lightning 0.015-0.017 -> 0.042-0.048" },
		},
		["ItemTraits:byId.elementalSpark.params.sameTargetPct"] = {
			{ session = "S88", why = "C5: same target 20 -> 55 % (with arcPct; mana window on one target)" },
		},
		["ItemTraits:byId.elementalSpark.fixedHooks.frostbite"] = {
			{
				session = "S88",
				why = "C5: Frostbite 6 -> 11 %: Spark ice 0.000-0.005 -> 0.047-0.051 (STATY 14: 10 like the staff was not enough at 100)",
			},
		},
		["ItemTraits:byId.elementalMight.value"] = {
			{
				session = "S88",
				why = "E6: 30 -> 39 % (x1.3): staff vs wand + orb in MIX was 0.94 at 100; fire 0.053-0.057, ice 0.046-0.048, lightning 0.087-0.118 (band 0.04-0.09, lightning in the report)",
			},
		},
		["ItemTraits:byId.runicSeal.value"] = {
			{
				session = "S88",
				why = "C2 / C9: 8 -> 5.5 %: Runic Seal 0.076-0.078 -> 0.052-0.053; runestaff vs wand + tome 0.027-0.044 (<= 0.05)",
			},
		},
		["ItemTraits:byId.anointment.value"] = {
			{
				session = "S88",
				why = "E4: 8 -> 5 %: Anointment in dungeon 0.080-0.083 -> 0.050-0.052; T-SK5 0.29 / 0.29 / 0.34 on 45 / 70 / 100",
			},
		},
		["ItemTraits:byId.savingBlow.value"] = {
			{
				session = "S88",
				why = "C2: 4 -> 2.5 %: Saving Blow in dungeon 0.078-0.082 -> 0.049-0.051 (the holy staff is above scepter + shield, no x1.3)",
			},
		},
		["ItemTraits:byId.concussion.value"] = {
			{
				session = "S88",
				why = "C6 / F3: chance 6 -> 7 %: Concussion in a group 0.015 -> 0.045 with delayShare 1; PvP stun 0.013 of the fight (<= 0.02)",
			},
		},
		["ItemTraits:byId.concussion.onHit.delayShare"] = {
			{
				session = "S88",
				why = "C6 / F3: 0.5 -> 1 interval after the stun (monsters only): chance 12 % with 0.5 s did not reach 0.04 and 1 s broke the PvP stun limit",
			},
		},
		["Combat:riposteCap"] = {
			{
				session = "S88",
				why = "E1: 30 -> 34 %: Counterattack 12 + Retaliation 12 + Swordplay 10 on Samotnik at 100 (STATY 10)",
			},
		},
		["Families:byId.beast.defences.agile.dodge"] = {
			{
				session = "S88",
				why = "B5: harpy dodge 15 -> 10 %: every class +14 % -> +9 % fight time against GENERIC (at most +10 %)",
			},
		},
		["Monsters:byId.peakHarpy.dodge"] = {
			{ session = "S88", why = "B5: the family trait (Families beast agile 15 -> 10)" },
		},
		["Bonuses:byId.vs_*"] = {
			{
				session = "S88",
				why = "D3 (answer 23): vs_<family> 2-4.4 -> 3.75-9 (Common 5-12 at ilvl 20+, Mythic top 14.4), vs_<class> 1.5-3.5 -> 3-6.75 (4-9, top 10.8)",
			},
		},
		["Bonuses:byId.res_*"] = {
			{
				session = "S88",
				why = "D3 (answer 23): res_<family> 2-4 -> 3.75-8.25 (Common 5-11 at ilvl 20+, Mythic top 13.2), res_<class> 1.5-3.5 -> 3-6.75 (4-9, top 10.8)",
			},
		},
		["Bonuses:byId.pierce.min"] = {
			{ session = "S88", why = "D1 / G7: pierce 3-6 -> 2.5-5 (family lines x2 raised G7 by 1-2 points)" },
		},
		["Bonuses:byId.pierce.max"] = { { session = "S88", why = "D1 / G7: pierce 3-6 -> 2.5-5" } },
		["Bonuses:byId.magicPierce.min"] = {
			{ session = "S88", why = "D1 / G7: magicPierce 3-6 -> 2-4: Mage Heroic 0.257 -> 0.250 at 100" },
		},
		["Bonuses:byId.magicPierce.max"] = { { session = "S88", why = "D1 / G7: magicPierce 3-6 -> 2-4" } },
		["Bonuses:byId.skillDmg.min"] = { { session = "S88", why = "D1 / G7: skillDmg 1-2.2 -> 0.8-1.8" } },
		["Bonuses:byId.skillDmg.max"] = { { session = "S88", why = "D1 / G7: skillDmg 1-2.2 -> 0.8-1.8" } },
		["Bonuses:byId.basicDmg.min"] = {
			{
				session = "S88",
				why = "D1 / G7: basicDmg 1.5-3.3 -> 1-2.2 (D2 parity 0.78-0.98 -> 0.51-0.65 of the attack line)",
			},
		},
		["Bonuses:byId.basicDmg.max"] = { { session = "S88", why = "D1 / G7: basicDmg 1.5-3.3 -> 1-2.2" } },
		["Bonuses:byId.woundChance.min"] = {
			{ session = "S88", why = "D1 / G7: woundChance 2-4 -> 1.2-2.4 (as poisonChance)" },
		},
		["Bonuses:byId.woundChance.max"] = { { session = "S88", why = "D1 / G7: woundChance 2-4 -> 1.2-2.4" } },
		["Bonuses:byId.poisonChance.min"] = {
			{
				session = "S88",
				why = "D1 / G7: poisonChance 2-4 -> 1.2-2.4 (D2 parity 1.30 -> 0.80 of the Hunter's attack line)",
			},
		},
		["Bonuses:byId.poisonChance.max"] = { { session = "S88", why = "D1 / G7: poisonChance 2-4 -> 1.2-2.4" } },
		["Items/Uniques:[unique_grimrok_cleaver].fixedBonuses*"] = {
			{
				session = "S134g",
				why = "G: the legendary line (fixedBonuses[4]) became two fixed skill effects (Data/Items/Uniques fx); Grimrok's cleaver physAtk 7 -> 6, str 8 -> 6, totem vit 8 -> 6, hpPct 6 -> 5, the Fang's 4th line basicDmg 4 removed, Vaelgrath's eye magAtk 8.5 -> 8, int 32 -> 29 and scale hpPct 8 -> 7 (NAMED_LINE_MAX x the lower Mythic top, rangeMul 1.1): named power 1.03-1.08 of the expected Mythic (S88 D4)",
			},
			{
				session = "S88",
				why = "D4: critDmg 15 -> vs_humanoid 12 (Grimrok's family, STATY 9): power 1.033 -> 1.055 of a rolled Mythic",
			},
		},
		["Items/Uniques:[unique_grimrok_fang].fixedBonuses*"] = {
			{
				session = "S134g",
				why = "G: the legendary line (fixedBonuses[4]) became two fixed skill effects (Data/Items/Uniques fx); Grimrok's cleaver physAtk 7 -> 6, str 8 -> 6, totem vit 8 -> 6, hpPct 6 -> 5, the Fang's 4th line basicDmg 4 removed, Vaelgrath's eye magAtk 8.5 -> 8, int 32 -> 29 and scale hpPct 8 -> 7 (NAMED_LINE_MAX x the lower Mythic top, rangeMul 1.1): named power 1.03-1.08 of the expected Mythic (S88 D4)",
			},
			{ session = "S88", why = "D4: goldBonus 10 -> basicDmg 4: power 1.012 -> 1.022" },
		},
		["Items/Uniques:[unique_grimrok_totem].fixedBonuses*"] = {
			{
				session = "S134g",
				why = "G: the legendary line (fixedBonuses[4]) became two fixed skill effects (Data/Items/Uniques fx); Grimrok's cleaver physAtk 7 -> 6, str 8 -> 6, totem vit 8 -> 6, hpPct 6 -> 5, the Fang's 4th line basicDmg 4 removed, Vaelgrath's eye magAtk 8.5 -> 8, int 32 -> 29 and scale hpPct 8 -> 7 (NAMED_LINE_MAX x the lower Mythic top, rangeMul 1.1): named power 1.03-1.08 of the expected Mythic (S88 D4)",
			},
			{
				session = "S88",
				why = "D4: resPoison 15 -> res_humanoid 8: power 1.052 -> 1.070 (mean of the four classes)",
			},
		},
		["Items/Uniques:[unique_morvane_shroud].fixedBonuses*"] = {
			{
				session = "S134g",
				why = "G: the legendary line (fixedBonuses[4]) became two fixed skill effects (Data/Items/Uniques fx); Grimrok's cleaver physAtk 7 -> 6, str 8 -> 6, totem vit 8 -> 6, hpPct 6 -> 5, the Fang's 4th line basicDmg 4 removed, Vaelgrath's eye magAtk 8.5 -> 8, int 32 -> 29 and scale hpPct 8 -> 7 (NAMED_LINE_MAX x the lower Mythic top, rangeMul 1.1): named power 1.03-1.08 of the expected Mythic (S88 D4)",
			},
			{ session = "S88", why = "D4: resIce 18 -> res_undead 10 (Morvane's family): power 0.990 -> 1.011" },
		},
		["Items/Uniques:[unique_morvane_scepter].fixedBonuses*"] = {
			{
				session = "S134g",
				why = "G: the legendary line (fixedBonuses[4]) became two fixed skill effects (Data/Items/Uniques fx); Grimrok's cleaver physAtk 7 -> 6, str 8 -> 6, totem vit 8 -> 6, hpPct 6 -> 5, the Fang's 4th line basicDmg 4 removed, Vaelgrath's eye magAtk 8.5 -> 8, int 32 -> 29 and scale hpPct 8 -> 7 (NAMED_LINE_MAX x the lower Mythic top, rangeMul 1.1): named power 1.03-1.08 of the expected Mythic (S88 D4)",
			},
			{ session = "S88", why = "D4: hpRegen 6 -> healPower 8 (the scepter's affinity): power 1.070" },
		},
		["Items/Uniques:[unique_morvane_bow].fixedBonuses*"] = {
			{
				session = "S134g",
				why = "G: the legendary line (fixedBonuses[4]) became two fixed skill effects (Data/Items/Uniques fx); Grimrok's cleaver physAtk 7 -> 6, str 8 -> 6, totem vit 8 -> 6, hpPct 6 -> 5, the Fang's 4th line basicDmg 4 removed, Vaelgrath's eye magAtk 8.5 -> 8, int 32 -> 29 and scale hpPct 8 -> 7 (NAMED_LINE_MAX x the lower Mythic top, rangeMul 1.1): named power 1.03-1.08 of the expected Mythic (S88 D4)",
			},
			{
				session = "S88",
				why = "D4: critChance 6 (over the Mythic top) -> poisonChance 5, physAtk 8 -> 6, dex 14 -> 10: power 1.094 -> 1.073",
			},
		},
		["Items/Uniques:[unique_azgor_heart].fixedBonuses*"] = {
			{
				session = "S134g",
				why = "G: the legendary line (fixedBonuses[4]) became two fixed skill effects (Data/Items/Uniques fx); Grimrok's cleaver physAtk 7 -> 6, str 8 -> 6, totem vit 8 -> 6, hpPct 6 -> 5, the Fang's 4th line basicDmg 4 removed, Vaelgrath's eye magAtk 8.5 -> 8, int 32 -> 29 and scale hpPct 8 -> 7 (NAMED_LINE_MAX x the lower Mythic top, rangeMul 1.1): named power 1.03-1.08 of the expected Mythic (S88 D4)",
			},
			{
				session = "S88",
				why = "D4: critDmg 25 (over 2.5 x the Mythic top) -> vs_elemental 12: power 1.019 -> 1.035",
			},
		},
		["Items/Uniques:[unique_azgor_staff].fixedBonuses*"] = {
			{
				session = "S134g",
				why = "G: the legendary line (fixedBonuses[4]) became two fixed skill effects (Data/Items/Uniques fx); Grimrok's cleaver physAtk 7 -> 6, str 8 -> 6, totem vit 8 -> 6, hpPct 6 -> 5, the Fang's 4th line basicDmg 4 removed, Vaelgrath's eye magAtk 8.5 -> 8, int 32 -> 29 and scale hpPct 8 -> 7 (NAMED_LINE_MAX x the lower Mythic top, rangeMul 1.1): named power 1.03-1.08 of the expected Mythic (S88 D4)",
			},
			{
				session = "S88",
				why = "D4: critChance 8 (over the Mythic top) -> dotPower 15 (affinity): power 1.050 -> 1.030",
			},
		},
		["Items/Uniques:[unique_azgor_helm].fixedBonuses*"] = {
			{
				session = "S134g",
				why = "G: the legendary line (fixedBonuses[4]) became two fixed skill effects (Data/Items/Uniques fx); Grimrok's cleaver physAtk 7 -> 6, str 8 -> 6, totem vit 8 -> 6, hpPct 6 -> 5, the Fang's 4th line basicDmg 4 removed, Vaelgrath's eye magAtk 8.5 -> 8, int 32 -> 29 and scale hpPct 8 -> 7 (NAMED_LINE_MAX x the lower Mythic top, rangeMul 1.1): named power 1.03-1.08 of the expected Mythic (S88 D4)",
			},
			{ session = "S88", why = "D4: resFire 25 -> res_elemental 10 (Azgor's family): power 1.013 -> 1.034" },
		},
		["Items/Uniques:[unique_vaelgrath_fang].fixedBonuses*"] = {
			{
				session = "S134g",
				why = "G: the legendary line (fixedBonuses[4]) became two fixed skill effects (Data/Items/Uniques fx); Grimrok's cleaver physAtk 7 -> 6, str 8 -> 6, totem vit 8 -> 6, hpPct 6 -> 5, the Fang's 4th line basicDmg 4 removed, Vaelgrath's eye magAtk 8.5 -> 8, int 32 -> 29 and scale hpPct 8 -> 7 (NAMED_LINE_MAX x the lower Mythic top, rangeMul 1.1): named power 1.03-1.08 of the expected Mythic (S88 D4)",
			},
			{ session = "S88", why = "D4: leg_bossDamage 12 -> 10 (the legendary range): power 1.053" },
		},
		["Items/Uniques:[unique_vaelgrath_scale].fixedBonuses*"] = {
			{
				session = "S134g",
				why = "G: the legendary line (fixedBonuses[4]) became two fixed skill effects (Data/Items/Uniques fx); Grimrok's cleaver physAtk 7 -> 6, str 8 -> 6, totem vit 8 -> 6, hpPct 6 -> 5, the Fang's 4th line basicDmg 4 removed, Vaelgrath's eye magAtk 8.5 -> 8, int 32 -> 29 and scale hpPct 8 -> 7 (NAMED_LINE_MAX x the lower Mythic top, rangeMul 1.1): named power 1.03-1.08 of the expected Mythic (S88 D4)",
			},
			{
				session = "S88",
				why = "D4: hpPct 10 -> 8 (2.5 x the Mythic top), resIce 30 -> res_dragon 10: power 1.027 -> 1.039",
			},
		},
		["Items/Uniques:[unique_vaelgrath_eye].fixedBonuses*"] = {
			{
				session = "S134g",
				why = "G: the legendary line (fixedBonuses[4]) became two fixed skill effects (Data/Items/Uniques fx); Grimrok's cleaver physAtk 7 -> 6, str 8 -> 6, totem vit 8 -> 6, hpPct 6 -> 5, the Fang's 4th line basicDmg 4 removed, Vaelgrath's eye magAtk 8.5 -> 8, int 32 -> 29 and scale hpPct 8 -> 7 (NAMED_LINE_MAX x the lower Mythic top, rangeMul 1.1): named power 1.03-1.08 of the expected Mythic (S88 D4)",
			},
			{
				session = "S88",
				why = "D4: magAtk 10 -> 8.5, int 35 -> 32 (2.5 x the Mythic top), manaRegen 12 -> magicPierce 10 (affinity): power 1.045 -> 1.046",
			},
		},
		["ItemWeights:traits.runThrough.pct"] = { { session = "S88", why = "C10: 3 -> 5, measured 4.4-5.4 % (group)" } },
		["ItemWeights:traits.harrying.pct"] = { { session = "S88", why = "C10: 7 -> 5, measured 5.0-5.1 % (solo)" } },
		["ItemWeights:traits.learnedFormulae.pct"] = {
			{ session = "S88", why = "C10: 4 -> 2, measured 0.4-5.4 % (mana binds only at 45; report row)" },
		},
		["ItemWeights:traits.elementalMight.pct"] = {
			{
				session = "S88",
				why = "C10: 5 -> 6.5, measured fire 5.3-5.7, ice 4.6-4.8, lightning 8.7-11.8 % (mean 6.6)",
			},
		},
		["ItemWeights:traits.anointment.pct"] = {
			{ session = "S88", why = "C10: 8 -> 5, measured 5.0-5.2 % (dungeon)" },
		},
		["ItemWeights:traits.concussion.pct"] = { { session = "S88", why = "C10: 3 -> 4.5, measured 4.5 % (group)" } },
		-- S89: Cleric and Warrior paths at 45 / 70 / 100 (model tests/SkillModel.luau; numbers 45 / 70 / 100)
		["SkillCurves:knots.mightyStrike.dmg[5]"] = {
			{ session = "S89", why = "B3: rank 5 (L17) pinned at 220 so rank 10 can move without changing 1-20" },
		},
		["SkillCurves:knots.charge.dmg[5]"] = { { session = "S89", why = "B3: rank 5 (L19) pinned at 160" } },
		["SkillCurves:knots.bladeWhirl.dmg[4]"] = { { session = "S89", why = "B3: rank 4 (L18) pinned at 47" } },
		["SkillCurves:knots.cleave.dmg[3]"] = { { session = "S89", why = "B3: rank 3 (L18) pinned at 164.4" } },
		["SkillCurves:knots.battleCry.atk[3]"] = { { session = "S89", why = "B3: rank 3 (L18) pinned at 14" } },
		["Skills/Warrior:[mightyStrike].values.dmg[2]"] = {
			{
				session = "S89",
				why = "B R1: rank 10 295 -> 222; Furia R1 2.89 / 3.12 / 3.35 -> 2.41 / 2.51 / 2.60 (<= 1.15 x L20 2.27)",
			},
			{
				session = "S146",
				why = "222 -> 200 (rank 6 knot 196): R1 of Sword and Shield (the Defender) at 45 / 100 in band; Brutal Strike (the two-handed S1) keeps 222",
			},
		},
		["Skills/Warrior:[mightyStrike].breakpoints[10].b.effect.value"] = {
			{ session = "S89", why = "B R1 / R4: bleed 90 -> 45, 10B gain 0.27 -> 0.18 (band 0.17-0.28)" },
		},
		["Skills/Warrior:[charge].values.dmg[2]"] = {
			{ session = "S89", why = "B R1: rank 10 210 -> 165 (shared base)" },
		},
		["Skills/Warrior:[cleave].values.dmg[2]"] = {
			{ session = "S89", why = "B R1: rank 10 250 -> 168 (shared base)" },
		},
		["Skills/Warrior:[bladeWhirl].values.dmg[2]"] = {
			{ session = "S89", why = "B R1 / Furia x base: rank 10 67 -> 52; x base 1.14 -> 1.25 at 45" },
		},
		["Skills/Warrior:[bladeWhirl].breakpoints[10].b.values.dmg"] = {
			{ session = "S89", why = "R4: 10B -7 -> -4 per blow, gain 0.15 -> 0.23 (band 0.17-0.28)" },
		},
		["Skills/Warrior:[battleCry].values.atk[2]"] = {
			{ session = "S89", why = "B R1: rank 10 28 -> 16 (the cry is outside R1's basic fight); Furia R1 -0.1" },
		},
		["Skills/Warrior:[bloodlust].values.speed[2]"] = {
			{ session = "S89", why = "B R1: rank 10 35 -> 20 % attack speed" },
		},
		["Skills/Warrior:[bloodlust].breakpoints[10].b.values.speed"] = {
			{ session = "S89", why = "B R1 / Furia x base: 10B +8 -> +4 (x base at 100 1.36 -> 1.35)" },
		},
		["Skills/Warrior:[earthquake].values.dmg[2]"] = {
			{ session = "S89", why = "B R1: rank 10 280 -> 175 (R1 growth 70-100)" },
		},
		["Skills/Warrior:[earthquake].breakpoints[10].b.values.dmg"] = {
			{ session = "S89", why = "R4: 10B +60 -> +38, gain 0.34 -> 0.22 = 10A (|A - B| 0)" },
		},
		["Skills/Warrior:[rend].values.dmg[1]"] = {
			{
				session = "S89",
				why = "B Furia x base: 140 -> 280 flat (the only Berserker lever at 45): 1.14 -> 1.25 at 45",
			},
		},
		["Skills/Warrior:[rend].values.dmg[2]"] = {
			{ session = "S89", why = "B: 250 -> 280 flat (x base 1.31 / 1.35 at 70 / 100)" },
		},
		["Skills/Warrior:[rend].values.bleed"] = {
			{ session = "S89", why = "B R1: bleed 40 -> 10 (armour-free bleed grows R1 70-100)" },
		},
		["Skills/Warrior:[rend].values.furyDmg"] = {
			{ session = "S89", why = "B: +8 -> +6 % per Fury stack (R1 at 100 2.65 -> 2.60)" },
		},
		["Skills/Warrior:[rend].breakpoints[10].a.values.bleed"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: DoT/HoT deliver every tick (tick = total / Traits.ticks); total trimmed to keep the band",
			},
			{ session = "S89", why = "R4: 10A +30 -> +70 bleed, gain 0.07 -> 0.18 (band 0.17-0.28)" },
		},
		["Skills/Warrior:[titansWrath].values.dmg[1]"] = {
			{
				session = "S89",
				why = "C pace: 180 -> 105; Furia group 8 s at 100 31.8k -> 23k (57 % was Titan's Wrath), Samotnik pace 2.40 -> 1.45",
			},
		},
		["Skills/Warrior:[titansWrath].values.dmg[2]"] = {
			{ session = "S89", why = "C pace: 320 -> 150 (group 8 s, ROZWOJ 10.6)" },
		},
		["Skills/Warrior:[titansWrath].breakpoints[5].b.values.dmg"] = {
			{ session = "S89", why = "R4: 5B +25 -> +18, gain 0.19 -> 0.14 (band 0.08-0.17)" },
		},
		["Skills/Warrior:[titansWrath].breakpoints[10].b.values.dmg"] = {
			{ session = "S89", why = "R4: 10B -25 -> -15 per blow, gain 0.14 -> 0.21 (band 0.17-0.28)" },
		},
		["Skills/Warrior:[carnage].values.perFury[1]"] = {
			{ session = "S89", why = "B R1 / x base at 100: 1.5 -> 0.6 % per stack (R1 at 100 2.66 -> 2.60)" },
		},
		["Skills/Warrior:[carnage].values.perFury[2]"] = { { session = "S89", why = "B: 2.5 -> 0.9 % per stack" } },
		["Skills/Warrior:[warBanner].cost"] = {
			{
				session = "S89",
				why = "C Standard-Bearer S: 30 -> 15 energy (S 0.57 at 70; support at 100 4.79 -> 4.93)",
			},
		},
		["Skills/Warrior:[crushingBlow].cost"] = {
			{ session = "S89", why = "C Standard-Bearer S: 50 -> 35 energy (S at 70 0.54 -> 0.55+)" },
		},
		["Skills/Warrior:[crushingBlow].values.armorBreak"] = {
			{ session = "S89", why = "C B: armour break 30 -> 40 % (support at 100 +0.02)" },
		},
		["Skills/Warrior:[crushingBlow].breakpoints[5].b.values.dmg"] = {
			{ session = "S89", why = "R4: 5B +40 -> +48, gain at 100 0.077 -> 0.092 (band 0.08-0.17)" },
		},
		["Skills/Warrior:[advanceOrder].cost"] = {
			{ session = "S89", why = "C B: 35 -> 20 energy (the order cast on cooldown, support at 100 4.80 -> 4.88)" },
		},
		["Skills/Warrior:[advanceOrder].values.crit[1]"] = { { session = "S89", why = "C B: crit 10 -> 12 points" } },
		["Skills/Warrior:[advanceOrder].values.crit[2]"] = {
			{
				session = "S89",
				why = "C B: crit 20 -> 24 points; support at 100 4.93 / 4.95 (sword / sabre, band 4.9-5.1)",
			},
			{
				session = "S146",
				why = "24 -> 21 points: with the banner on the bar and Fervor 5-15 the support at 100 5.11 > 5.1 with the sabre; now 5.07 / 5.09 (sword / sabre)",
			},
		},
		["Paths/Warrior:[berserker].rows[4].nodes[berserker_executioner].values.executioner[1]"] = {
			{ session = "S89", why = "B x base: 5 -> 1.5 % (x base 1.33 / 1.42 at 70 / 100 -> 1.31 / 1.35)" },
		},
		["Paths/Warrior:[berserker].rows[4].nodes[berserker_executioner].values.executioner[2]"] = {
			{ session = "S89", why = "B x base: 15 -> 4.5 %" },
		},
		["Paths/Warrior:[berserker].rows[5].nodes[berserker_rendingCuts].values.rendingCuts[1]"] = {
			{ session = "S89", why = "R4: +1 -> +1.5 s, Cleave 10A gain 0.31 -> 0.27 (band 0.17-0.28)" },
		},
		["Paths/Warrior:[berserker].rows[5].nodes[berserker_rendingCuts].values.rendingCuts[2]"] = {
			{ session = "S89", why = "R4: +3 -> +4.5 s" },
		},
		["Paths/Warrior:[berserker].rows[5].nodes[berserker_might].values.might[1]"] = {
			{ session = "S89", why = "B x base: 3 -> 1 % physical attack (x base at 100 <= 1.35)" },
		},
		["Paths/Warrior:[berserker].rows[5].nodes[berserker_might].values.might[2]"] = {
			{ session = "S89", why = "B x base: 9 -> 3 %" },
		},
		["Paths/Warrior:[berserker].rows[10].nodes[berserker_openWounds].values.openWounds[1]"] = {
			{
				session = "S89",
				why = "B R1 / x base at 100: +10 -> +1 % bleed (bleeds skip armour and grow R1 to 100)",
			},
		},
		["Paths/Warrior:[berserker].rows[10].nodes[berserker_openWounds].values.openWounds[2]"] = {
			{ session = "S89", why = "B: +30 -> +3 %" },
		},
		["Paths/Warrior:[berserker].rows[10].nodes[berserker_hardened].values.hardened[1]"] = {
			{
				session = "S89",
				why = "D Inquisitor HP at 100: Furia max HP +4 -> +2 % (Inquisitor / Berserker HP 1.25 -> 1.33)",
			},
		},
		["Paths/Warrior:[berserker].rows[10].nodes[berserker_hardened].values.hardened[2]"] = {
			{ session = "S89", why = "D: +12 -> +6 %" },
		},
		["Paths/Warrior:[guardian].reference[defender].stats.str"] = {
			{
				session = "S89",
				why = "C statPlan 2 : 3 -> 7 : 5 (EHP 1.89 / 2.15 / 2.22 -> 1.63 / 1.77 / 1.77, DPS 0.39 -> 0.48 Furia)",
			},
		},
		["Paths/Warrior:[guardian].reference[defender].stats.vit"] = {
			{ session = "S89", why = "C statPlan 2 : 3 -> 7 : 5" },
		},
		["Paths/Warrior:[guardian].rows[5].nodes[guardian_menace].values.menaceDamage[1]"] = {
			{
				session = "S89",
				why = "C group: +1 -> +2 % per enemy (Samotnik group at 100 0.53 -> 0.56; T-SK3 2.18, exception in DECYZJE)",
			},
		},
		["Paths/Warrior:[guardian].rows[5].nodes[guardian_menace].values.menaceDamage[2]"] = {
			{ session = "S89", why = "C: +3 -> +6 %" },
		},
		["Paths/Warrior:[guardian].rows[5].nodes[guardian_shieldMastery].values.shieldMastery[1]"] = {
			{ session = "S89", why = "C EHP at 70: +3 -> +2 points block (1.84 -> 1.77)" },
		},
		["Paths/Warrior:[guardian].rows[5].nodes[guardian_shieldMastery].values.shieldMastery[2]"] = {
			{ session = "S89", why = "C: +9 -> +6" },
		},
		["Paths/Warrior:[guardian].rows[10].nodes[guardian_veteran].values.veteran[1]"] = {
			{ session = "S89", why = "C EHP at 100: 4 -> 1.5 % armour and HP (1.89 -> 1.77)" },
		},
		["Paths/Warrior:[guardian].rows[10].nodes[guardian_veteran].values.veteran[2]"] = {
			{ session = "S89", why = "C: 12 -> 4.5 %" },
		},
		["Paths/Warrior:[standard].rows[5].nodes[standard_grit].values.bearerGrit[1]"] = {
			{ session = "S89", why = "R6: 4 -> 3 % max HP (first third 1.56 -> 1.29 of the mean)" },
		},
		["Paths/Warrior:[standard].rows[5].nodes[standard_grit].values.bearerGrit[2]"] = {
			{ session = "S89", why = "R6: 12 -> 9 %" },
		},
		["Paths/Warrior:[standard].rows[10].nodes[standard_veteran].values.campaign[1]"] = {
			{ session = "S89", why = "R6: 4 -> 6 % armour (last third 0.61 -> 0.84 of the mean)" },
		},
		["Paths/Warrior:[standard].rows[10].nodes[standard_veteran].values.campaign[2]"] = {
			{ session = "S89", why = "R6: 12 -> 18 %" },
		},
		["Skills/Cleric:[brandOfLight].values.dmg[1]"] = {
			{
				session = "S89",
				why = "D Inquisitor / Furia: 100 -> 120 (0.80 / 0.81 / 0.86 after statPlan 1 : 2 -> 0.84 / 0.87 / 0.93)",
			},
		},
		["Skills/Cleric:[brandOfLight].values.dmg[2]"] = {
			{ session = "S89", why = "D: 170 -> 260 (rank 10 at 62: 70 and 100)" },
		},
		["Skills/Cleric:[brandOfLight].values.dot[1]"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: DoT/HoT deliver every tick (tick = total / Traits.ticks); total trimmed to keep the band",
			},
			{ session = "S89", why = "D: burn 140 -> 170" },
		},
		["Skills/Cleric:[brandOfLight].values.dot[2]"] = {
			{ session = "S89", why = "D: burn 240 -> 320 (ratio at 100 0.925, band 0.87-0.93)" },
		},
		["Skills/Cleric:[brandOfLight].breakpoints[5].a.values.dot"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: DoT/HoT deliver every tick (tick = total / Traits.ticks); total trimmed to keep the band",
			},
			{ session = "S89", why = "R4: 5A +30 -> +80 burn, gain 0.04 -> 0.11-0.16 (band 0.08-0.17)" },
		},
		["Skills/Cleric:[hammerOfHeaven].values.dmg[1]"] = {
			{
				session = "S89",
				why = "D Fortune solo pace: 200 -> 160; the Inquisitor's group at 100 (Fortuna 1.51 -> 1.36 x Inquisitor, T-SK3 2.16 -> 1.87)",
			},
		},
		["Skills/Cleric:[hammerOfHeaven].values.dmg[2]"] = { { session = "S89", why = "D: 340 -> 260" } },
		["Skills/Cleric:[hammerOfHeaven].breakpoints[5].b.lingering.pct"] = {
			{ session = "S89", why = "R4: 5B 10 -> 5 % per second, gain 0.27 -> 0.16 (band 0.08-0.17)" },
		},
		["Skills/Cleric:[hammerOfHeaven].breakpoints[10].b.echo.pct"] = {
			{ session = "S89", why = "R4: 10B echo 50 -> 25 %, gain 0.50 -> 0.25 (band 0.17-0.28)" },
		},
		["Skills/Cleric:[radiance].breakpoints[10].b.echo.pct"] = {
			{ session = "S89", why = "R4: 10B echo 40 -> 25 %, gain 0.40 -> 0.25" },
		},
		["Skills/Cleric:[circleOfLight].breakpoints[10].b.healZone.pct"] = {
			{ session = "S89", why = "R4: 10B field 25 -> 6 % per second, gain 1.00 -> 0.24" },
		},
		["Skills/Cleric:[shieldOfFaith].breakpoints[10].b.values.shieldHp"] = {
			{ session = "S89", why = "R4: 10B +3 -> +7 % max HP, gain 0.09 -> 0.20" },
			{
				session = "2026-12-15",
				why = "+7 -> +5 % max HP: drzewka 2.0 Kapłana, Bastion (berło + tarcza) bez węzłów Inteligencji starego pnia, R4 10B 0.32 -> 0.23 na 70",
			},
		},
		["Skills/Cleric:[purify].breakpoints[10].b.mul.cooldown"] = {
			{ session = "S89", why = "R4: 10B cooldown x0.6 -> x0.85, gain 0.80 -> 0.20" },
		},
		["Paths/Cleric:[inquisitor].reference[solo].stats.int"] = {
			{
				session = "S89",
				why = "D statPlan 3 : 2 -> 1 : 2 (HP 1.06 / 1.09 / 1.00 -> 1.32 / 1.38 / 1.33 Furia; at 45 only the plan acts)",
			},
		},
		["Paths/Cleric:[inquisitor].rows[4].nodes[inquisitor_ember].values.ember[1]"] = {
			{ session = "S89", why = "D ratio at 70 / 100: crit +1 -> +2 points" },
		},
		["Paths/Cleric:[inquisitor].rows[4].nodes[inquisitor_ember].values.ember[2]"] = {
			{ session = "S89", why = "D: +3 -> +6" },
		},
		["Paths/Cleric:[inquisitor].rows[5].nodes[inquisitor_grit].values.grit[1]"] = {
			{ session = "S89", why = "D HP at 100: 2 -> 2.5 % (1.30 -> 1.33)" },
		},
		["Paths/Cleric:[inquisitor].rows[5].nodes[inquisitor_grit].values.grit[2]"] = {
			{ session = "S89", why = "D: 6 -> 7.5 %" },
		},
		["Paths/Cleric:[healer].rows[5].nodes[healer_grace].values.grace[1]"] = {
			{ session = "S89", why = "D Fortune heals less at 70: 5 -> 8 % (0.17 -> 0.22, band 0.20-0.25)" },
		},
		["Paths/Cleric:[healer].rows[5].nodes[healer_grace].values.grace[2]"] = {
			{ session = "S89", why = "D: 15 -> 24 %" },
		},
		["Paths/Cleric:[healer].rows[10].nodes[healer_hope].values.hope[1]"] = {
			{ session = "S89", why = "D T-SK5 at 100 under 0.35 with Grace 24: 5 -> 2 % (T-SK5 0.347, Fortune 0.247)" },
		},
		["Paths/Cleric:[healer].rows[10].nodes[healer_hope].values.hope[2]"] = {
			{ session = "S89", why = "D: 15 -> 6 %" },
		},
		-- S90: Hunter and Mage paths at 45 / 70 / 100 (model tests/SkillModel.luau); "before -> after: why"
		["Items/Bases:byType.crossbow.weapon.f(1).dmg"] = {
			{
				session = "S90",
				why = "12 -> 13: B1: Kusza dmgMul 1.45 -> 1.54 (Trapper with the crossbow and the bow in band on 1 target and area 8 s, T2 MIX <= 5 %; ROZWOJ 11.1); 1-20 too (list S91)",
			},
		},
		["Items/Bases:byType.crossbow.weapon.f(100).dmg"] = {
			{
				session = "S90",
				why = "328 -> 348: B1: Kusza dmgMul 1.45 -> 1.54 (Trapper with the crossbow and the bow in band on 1 target and area 8 s, T2 MIX <= 5 %; ROZWOJ 11.1); 1-20 too (list S91)",
			},
		},
		["Items/Bases:byType.crossbow.weapon.f(20).dmg"] = {
			{
				session = "S90",
				why = "73 -> 77: B1: Kusza dmgMul 1.45 -> 1.54 (Trapper with the crossbow and the bow in band on 1 target and area 8 s, T2 MIX <= 5 %; ROZWOJ 11.1); 1-20 too (list S91)",
			},
		},
		["Items/Bases:byType.crossbow.weapon.f(45).dmg"] = {
			{
				session = "S90",
				why = "152 -> 162: B1: Kusza dmgMul 1.45 -> 1.54 (Trapper with the crossbow and the bow in band on 1 target and area 8 s, T2 MIX <= 5 %; ROZWOJ 11.1); 1-20 too (list S91)",
			},
		},
		["Items/Bases:byType.crossbow.weapon.f(70).dmg"] = {
			{
				session = "S90",
				why = "232 -> 246: B1: Kusza dmgMul 1.45 -> 1.54 (Trapper with the crossbow and the bow in band on 1 target and area 8 s, T2 MIX <= 5 %; ROZWOJ 11.1); 1-20 too (list S91)",
			},
		},
		["Paths/Hunter:[marksman].rows[10].nodes[marksman_coldBlood].values.coldBlood[1]"] = {
			{
				session = "S90",
				why = "5 -> 7: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[marksman].rows[10].nodes[marksman_coldBlood].values.coldBlood[2]"] = {
			{
				session = "S90",
				why = "15 -> 21: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[marksman].rows[10].nodes[marksman_grit].values.grit[2]"] = {
			{
				session = "S90",
				why = "12 -> 11: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[marksman].rows[11].nodes[marksman_heartseeker2].values.kingslayer[1]"] = {
			{
				session = "S90",
				why = "60 -> 15: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[marksman].rows[11].nodes[marksman_heartseeker2].values.kingslayer[2]"] = {
			{
				session = "S90",
				why = "120 -> 30: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[marksman].rows[4].nodes[marksman_heldBreath].values.heldBreath[1]"] = {
			{
				session = "S90",
				why = "1 -> 0.25: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[marksman].rows[4].nodes[marksman_heldBreath].values.heldBreath[2]"] = {
			{
				session = "S90",
				why = "3 -> 0.75: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[marksman].rows[5].nodes[marksman_keenSight].values.keenSight[1]"] = {
			{
				session = "S90",
				why = "1 -> 0.3: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[marksman].rows[5].nodes[marksman_keenSight].values.keenSight[2]"] = {
			{
				session = "S90",
				why = "3 -> 0.9: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[marksman].rows[5].nodes[marksman_longShot].values.longShot[1]"] = {
			{
				session = "S90",
				why = "10 -> 3: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[marksman].rows[5].nodes[marksman_longShot].values.longShot[2]"] = {
			{
				session = "S90",
				why = "30 -> 8: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[marksman].rows[6].nodes[marksman_coupDeGrace].values.coupDeGrace[1]"] = {
			{
				session = "S90",
				why = "5 -> 1.7: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[marksman].rows[6].nodes[marksman_coupDeGrace].values.coupDeGrace[2]"] = {
			{
				session = "S90",
				why = "15 -> 5: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[marksman].rows[7].nodes[marksman_tempest].values.tempest[1]"] = {
			{
				session = "S90",
				why = "0.93 -> 0.92: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[marksman].rows[7].nodes[marksman_tempest].values.tempest[2]"] = {
			{
				session = "S90",
				why = "0.8 -> 0.78: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[marksman].rows[9].nodes[marksman_deadlyTip].values.deadlyTip[2]"] = {
			{
				session = "S90",
				why = "35 -> 36: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[scout].rows[10].nodes[scout_beater].values.beater[1]"] = {
			{
				session = "S90",
				why = "2 -> 1.8: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[scout].rows[10].nodes[scout_beater].values.beater[2]"] = {
			{
				session = "S90",
				why = "6 -> 5.5: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[scout].rows[11].nodes[scout_royalFalcon2].values.sovereignMark[1]"] = {
			{
				session = "S90",
				why = "1 -> 0.1: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[scout].rows[11].nodes[scout_royalFalcon2].values.sovereignMark[2]"] = {
			{
				session = "S90",
				why = "2 -> 0.2: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[scout].rows[11].nodes[scout_royalFalcon2].values.sovereignPace[1]"] = {
			{
				session = "S90",
				why = "10 -> 19: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[scout].rows[11].nodes[scout_royalFalcon2].values.sovereignPace[2]"] = {
			{
				session = "S90",
				why = "20 -> 38: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[scout].rows[4].nodes[scout_talons].values.talons[1]"] = {
			{
				session = "S90",
				why = "5 -> 10: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[scout].rows[4].nodes[scout_talons].values.talons[2]"] = {
			{
				session = "S90",
				why = "15 -> 29: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[scout].rows[5].nodes[scout_bond].values.bondDive[1]"] = {
			{
				session = "S90",
				why = "20 -> 13: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[scout].rows[5].nodes[scout_bond].values.bondDive[2]"] = {
			{
				session = "S90",
				why = "60 -> 38: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[scout].rows[5].nodes[scout_bond].values.bond[1]"] = {
			{
				session = "S90",
				why = "2 -> 1.3: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[scout].rows[5].nodes[scout_bond].values.bond[2]"] = {
			{
				session = "S90",
				why = "6 -> 3.8: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[scout].rows[5].nodes[scout_hardy].values.hardy[1]"] = {
			{
				session = "S90",
				why = "3 -> 0.8: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[scout].rows[5].nodes[scout_hardy].values.hardy[2]"] = {
			{
				session = "S90",
				why = "9 -> 2.5: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[scout].rows[9].nodes[scout_quickMark].values.quickMark[1]"] = {
			{
				session = "S90",
				why = "0.93 -> 0.91: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[scout].rows[9].nodes[scout_quickMark].values.quickMark[2]"] = {
			{
				session = "S90",
				why = "0.8 -> 0.74: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[trapper].rows[10].nodes[trapper_basilisk].values.basilisk[1]"] = {
			{
				session = "S90",
				why = "10 -> 2.5: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[trapper].rows[10].nodes[trapper_basilisk].values.basilisk[2]"] = {
			{
				session = "S90",
				why = "30 -> 7.5: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[trapper].rows[10].nodes[trapper_woodsman].values.woodsman[1]"] = {
			{
				session = "S90",
				why = "4 -> 5: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[trapper].rows[10].nodes[trapper_woodsman].values.woodsman[2]"] = {
			{
				session = "S90",
				why = "12 -> 14: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[trapper].rows[11].nodes[trapper_snarefield2].values.deathField[1]"] = {
			{
				session = "S90",
				why = "60 -> 24: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[trapper].rows[11].nodes[trapper_snarefield2].values.deathField[2]"] = {
			{
				session = "S90",
				why = "120 -> 47: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[trapper].rows[4].nodes[trapper_huntingGround].values.huntingGround[1]"] = {
			{
				session = "S90",
				why = "7 -> 2: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[trapper].rows[4].nodes[trapper_huntingGround].values.huntingGround[2]"] = {
			{
				session = "S90",
				why = "20 -> 5: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[trapper].rows[5].nodes[trapper_bitingRain].values.bitingField[1]"] = {
			{
				session = "S90",
				why = "10 -> 2.5: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[trapper].rows[5].nodes[trapper_bitingRain].values.bitingField[2]"] = {
			{
				session = "S90",
				why = "30 -> 7.5: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[trapper].rows[5].nodes[trapper_bitingRain].values.bitingWave[1]"] = {
			{
				session = "S90",
				why = "15 -> 4: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[trapper].rows[5].nodes[trapper_bitingRain].values.bitingWave[2]"] = {
			{
				session = "S90",
				why = "45 -> 11: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[trapper].rows[5].nodes[trapper_spoils].values.spoils[1]"] = {
			{
				session = "S90",
				why = "2 -> 1: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[trapper].rows[5].nodes[trapper_spoils].values.spoils[2]"] = {
			{
				session = "S90",
				why = "4 -> 2: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[trapper].rows[6].nodes[trapper_blastTrap].values.blastDmg[1]"] = {
			{
				session = "S90",
				why = "50 -> 12: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[trapper].rows[6].nodes[trapper_blastTrap].values.blastDmg[2]"] = {
			{
				session = "S90",
				why = "150 -> 38: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[trapper].rows[6].nodes[trapper_blastTrap].values.blastPoison[1]"] = {
			{
				session = "S90",
				why = "35 -> 9: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Hunter:[trapper].rows[6].nodes[trapper_blastTrap].values.blastPoison[2]"] = {
			{
				session = "S90",
				why = "100 -> 25: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6); rows 4-11 node",
			},
		},
		["Paths/Mage:[arcanist].rows[10].nodes[arcanist_archmage].values.archmage[1]"] = {
			{
				session = "S90",
				why = "-0.5 -> -0.44: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[10].nodes[arcanist_archmage].values.archmage[2]"] = {
			{
				session = "S90",
				why = "-1.5 -> -1.31: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[10].nodes[arcanist_masterMind].values.masterMind[1]"] = {
			{
				session = "S90",
				why = "4 -> 5.6: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[10].nodes[arcanist_masterMind].values.masterMind[2]"] = {
			{
				session = "S90",
				why = "12 -> 16.9: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[4].nodes[arcanist_fullDischarge].values.fullDischarge[2]"] = {
			{
				session = "S90",
				why = "10 -> 9.9: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[5].nodes[arcanist_might].values.might[1]"] = {
			{
				session = "S90",
				why = "1 -> 0.3: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[5].nodes[arcanist_might].values.might[2]"] = {
			{
				session = "S90",
				why = "3 -> 1: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[5].nodes[arcanist_reclaim].values.reclaim[1]"] = {
			{
				session = "S90",
				why = "0.1 -> 0.035: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[5].nodes[arcanist_reclaim].values.reclaim[2]"] = {
			{
				session = "S90",
				why = "0.3 -> 0.105: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[6].nodes[arcanist_mounting].values.mounting[1]"] = {
			{
				session = "S90",
				why = "0.5 -> 0.17: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[6].nodes[arcanist_mounting].values.mounting[2]"] = {
			{
				session = "S90",
				why = "1.5 -> 0.52: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[7].nodes[arcanist_invocation].values.invocation[1]"] = {
			{
				session = "S90",
				why = "5 -> 3.9: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[7].nodes[arcanist_invocation].values.invocation[2]"] = {
			{
				session = "S90",
				why = "15 -> 11.7: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[9].nodes[arcanist_rending].values.rending[1]"] = {
			{
				session = "S90",
				why = "0.5 -> 0.84: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[9].nodes[arcanist_rending].values.rending[2]"] = {
			{
				session = "S90",
				why = "1.5 -> 2.53: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[9].nodes[arcanist_well].values.well[1]"] = {
			{
				session = "S90",
				why = "-0.25 -> -0.12: F3: the drain stays above 0 after the S90 drain 0.73 (Deep Well takes half of it, as before)",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[9].nodes[arcanist_well].values.well[2]"] = {
			{
				session = "S90",
				why = "-0.75 -> -0.37: F3: the drain stays above 0 after the S90 drain 0.73 (Deep Well takes half of it, as before)",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[10].nodes[destroyer_flow].values.flow[1]"] = {
			{
				session = "S90",
				why = "-3 -> -1.2: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[10].nodes[destroyer_flow].values.flow[2]"] = {
			{
				session = "S90",
				why = "-9 -> -3.7: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[10].nodes[destroyer_grit].values.grit[1]"] = {
			{
				session = "S90",
				why = "4 -> 1.4: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[10].nodes[destroyer_grit].values.grit[2]"] = {
			{
				session = "S90",
				why = "12 -> 4.2: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[5].nodes[destroyer_might].values.might[1]"] = {
			{
				session = "S90",
				why = "2 -> 4: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[5].nodes[destroyer_might].values.might[2]"] = {
			{
				session = "S90",
				why = "6 -> 12: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[5].nodes[destroyer_tempered].values.tempered[1]"] = {
			{
				session = "S90",
				why = "4 -> 2.3: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[5].nodes[destroyer_tempered].values.tempered[2]"] = {
			{
				session = "S90",
				why = "12 -> 6.8: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[5].nodes[destroyer_veins].values.veins[1]"] = {
			{
				session = "S90",
				why = "10 -> 4.4: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[5].nodes[destroyer_veins].values.veins[2]"] = {
			{
				session = "S90",
				why = "30 -> 13.1: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[6].nodes[destroyer_frail].values.frailDmg[1]"] = {
			{
				session = "S90",
				why = "2 -> 2.7: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[6].nodes[destroyer_frail].values.frailDmg[2]"] = {
			{
				session = "S90",
				why = "6 -> 8: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[7].nodes[destroyer_wrath].values.wrath[1]"] = {
			{
				session = "S90",
				why = "1 -> 1.15: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[7].nodes[destroyer_wrath].values.wrath[2]"] = {
			{
				session = "S90",
				why = "3 -> 3.44: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[9].nodes[destroyer_raging].values.raging[1]"] = {
			{
				session = "S90",
				why = "0.5 -> 0.49: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[9].nodes[destroyer_raging].values.raging[2]"] = {
			{
				session = "S90",
				why = "1.5 -> 1.47: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[9].nodes[destroyer_swift].values.swift[1]"] = {
			{
				session = "S90",
				why = "0.93 -> 0.935: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[9].nodes[destroyer_swift].values.swift[2]"] = {
			{
				session = "S90",
				why = "0.8 -> 0.814: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7); rows 4-11 node",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["SkillCurves:knots.aimedShot.dmg[5]"] = {
			{
				session = "S90",
				why = "- -> 232.222: C3 / F1: rank 5 pinned at today's 232.222 so rank 10 can move without changing 1-20",
			},
		},
		["SkillCurves:knots.chainLightning.dmg[3]"] = {
			{
				session = "S90",
				why = "- -> 152.222: C3 / F1: rank 3 pinned at today's 152.222 so rank 10 can move without changing 1-20",
			},
		},
		["SkillCurves:knots.disengage.bonus[4]"] = {
			{
				session = "S90",
				why = "- -> 30: C3 / F1: rank 4 pinned at today's 30 so rank 10 can move without changing 1-20",
			},
		},
		["SkillCurves:knots.doubleShot.dmg[5]"] = {
			{
				session = "S90",
				why = "- -> 113.889: C3 / F1: rank 5 pinned at today's 113.889 so rank 10 can move without changing 1-20",
			},
		},
		["SkillCurves:knots.fireball.dmg[5]"] = {
			{
				session = "S90",
				why = "- -> 203.333: C3 / F1: rank 5 pinned at today's 203.333 so rank 10 can move without changing 1-20",
			},
		},
		["SkillCurves:knots.firebolt.dmg[5]"] = {
			{
				session = "S90",
				why = "- -> 232.222: C3 / F1: rank 5 pinned at today's 232.222 so rank 10 can move without changing 1-20",
			},
		},
		["SkillCurves:knots.iceShard.dmg[4]"] = {
			{
				session = "S90",
				why = "- -> 176.667: C3 / F1: rank 4 pinned at today's 176.667 so rank 10 can move without changing 1-20",
			},
		},
		["SkillCurves:knots.piercingArrow.dmg[3]"] = {
			{
				session = "S90",
				why = "- -> 235.556: C3 / F1: rank 3 pinned at today's 235.556 so rank 10 can move without changing 1-20",
			},
		},
		["Skills/Hunter:[aimedShot].breakpoints[10].a.execute"] = {
			{
				session = "S90",
				why = "30 -> 21: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
			{
				session = "2026-12-16",
				why = "Łowca A P8: R4 (10A vs 10B) with Dead Eye and Focus in the fight",
			},
		},
		["Skills/Hunter:[aimedShot].values.dmg[2]"] = {
			{
				session = "S90",
				why = "310 -> 233: C R1: rank > 20 nearly flat (R1 of every Hunter build; rank <= 20 pinned in SkillCurves)",
			},
		},
		["Skills/Hunter:[camouflage].cooldown"] = {
			{
				session = "S90",
				why = "60 -> 67: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6)",
			},
		},
		["Skills/Hunter:[disengage].values.bonus[2]"] = {
			{
				session = "S90",
				why = "50 -> 35: C R1: rank > 20 nearly flat (R1 of every Hunter build; rank <= 20 pinned in SkillCurves)",
			},
		},
		["Skills/Hunter:[doubleShot].breakpoints[10].b.values.dmg"] = {
			{
				session = "S90",
				why = "30 -> 28: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Hunter:[doubleShot].values.dmg[2]"] = {
			{
				session = "S90",
				why = "150 -> 114: C R1: rank > 20 nearly flat (R1 of every Hunter build; rank <= 20 pinned in SkillCurves)",
			},
		},
		["Skills/Hunter:[drawBead].values.critDmg[1]"] = {
			{ session = "S90", why = "15 -> 26.5: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6)" },
		},
		["Skills/Hunter:[drawBead].values.critDmg[2]"] = {
			{ session = "S90", why = "30 -> 28: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6)" },
		},
		["Skills/Hunter:[drawBead].values.crit[1]"] = {
			{ session = "S90", why = "12 -> 20: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6)" },
		},
		["Skills/Hunter:[drawBead].values.crit[2]"] = {
			{ session = "S90", why = "20 -> 23: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6)" },
		},
		["Skills/Hunter:[drive].breakpoints[10].a.values.dmg"] = {
			{
				session = "S90",
				why = "25 -> 20: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Hunter:[drive].breakpoints[5].b.mul.cooldown"] = {
			{
				session = "S90",
				why = "0.8 -> 0.9: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Hunter:[drive].cooldown"] = {
			{
				session = "S90",
				why = "30 -> 33: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6)",
			},
		},
		["Skills/Hunter:[drive].values.dmg[1]"] = {
			{
				session = "S90",
				why = "80 -> 102: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6)",
			},
		},
		["Skills/Hunter:[drive].values.dmg[2]"] = {
			{
				session = "S90",
				why = "120 -> 108: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6)",
			},
		},
		["Skills/Hunter:[falcon].breakpoints[10].a.values.dmg"] = {
			{
				session = "S90",
				why = "15 -> 14: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
			{
				session = "2026-12-16",
				why = "Łowca A P8: R4 with the permanent falcon (the second bird is measured alone)",
			},
		},
		["Skills/Hunter:[falcon].breakpoints[10].b.splash.pct"] = {
			{
				session = "S90",
				why = "50 -> 10: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
			{
				session = "2026-12-16",
				why = "Łowca A P8: R4 with the permanent falcon (the second bird is measured alone)",
			},
		},
		["Skills/Hunter:[falcon].cooldown"] = {
			{
				session = "S90",
				why = "30 -> 36: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6)",
			},
		},
		["Skills/Hunter:[falcon].values.dmg[1]"] = {
			{
				session = "S90",
				why = "15 -> 27: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6)",
			},
		},
		["Skills/Hunter:[falcon].values.dmg[2]"] = {
			{
				session = "S90",
				why = "30 -> 44: E: Łowczy drużyny 4 x (1 + B) + S 4.9-5.1, S >= 0.55, solo pace <= 1.5 (ROZWOJ 7.5, 11.6)",
			},
		},
		["Skills/Hunter:[frostTrap].breakpoints[5].b.values.poison"] = {
			{
				session = "S90",
				why = "60 -> 9: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Hunter:[hawkEye].values.critDmg[2]"] = {
			{
				session = "S90",
				why = "30 -> 16: C R7: crit ranks 2-5 lower (Marksman 1.15-1.35 Furia at 70-100 with x base >= 1.25)",
			},
		},
		["Skills/Hunter:[hawkEye].values.crit[2]"] = {
			{
				session = "S90",
				why = "10 -> 4: C R7: crit ranks 2-5 lower (Marksman 1.15-1.35 Furia at 70-100 with x base >= 1.25)",
			},
		},
		["Skills/Hunter:[heartseeker].breakpoints[10].b.splash.pct"] = {
			{
				session = "S90",
				why = "50 -> 18: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
			{
				session = "2026-12-16",
				why = "Łowca A P8: R4 (10A vs 10B) with Focus charges",
			},
		},
		["Skills/Hunter:[heartseeker].breakpoints[5].a.values.dmg"] = {
			{
				session = "S90",
				why = "60 -> 37: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Hunter:[heartseeker].breakpoints[5].b.pierce"] = {
			{
				session = "S90",
				why = "60 -> 11: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
			{
				session = "2026-12-16",
				why = "Łowca A P8: R4 (5A vs 5B) beside Focus's pierce (the larger counts)",
			},
		},
		["Skills/Hunter:[heartseeker].cooldown"] = {
			{ session = "S90", why = "30 -> 31: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6)" },
		},
		["Skills/Hunter:[heartseeker].values.dmg[1]"] = {
			{ session = "S90", why = "400 -> 220: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6)" },
		},
		["Skills/Hunter:[heartseeker].values.dmg[2]"] = {
			{ session = "S90", why = "650 -> 290: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6)" },
		},
		["Skills/Hunter:[huntersMark].breakpoints[10].b.values.vuln"] = {
			{
				session = "S90",
				why = "2 -> 1: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Hunter:[huntersMark].breakpoints[5].a.add.effectDuration"] = {
			{
				session = "S90",
				why = "5 -> 1: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Hunter:[piercingArrow].values.dmg[2]"] = {
			{
				session = "S90",
				why = "360 -> 410: C R1: rank > 20 nearly flat (R1 of every Hunter build; rank <= 20 pinned in SkillCurves)",
			},
		},
		["Skills/Hunter:[predatorInstinct].values.speed[1]"] = {
			{
				session = "S90",
				why = "3 -> 17: C R1 / R7: attack speed of the base above 45 (Dexterity gives less, ROZWOJ 8, 11.2): Hunter R1 down, Marksman R7 in band",
			},
		},
		["Skills/Hunter:[predatorInstinct].values.speed[2]"] = {
			{
				session = "S90",
				why = "15 -> 34: C R1 / R7: attack speed of the base above 45 (Dexterity gives less, ROZWOJ 8, 11.2): Hunter R1 down, Marksman R7 in band",
			},
		},
		["Skills/Hunter:[snarefield].breakpoints[10].a.values.dmg"] = {
			{
				session = "S90",
				why = "25 -> 14: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
			{ session = "S147", why = "+14 -> +6: R4 of 10A 0.34 -> 0.19 with the base 12-14" },
			{
				session = "2026-12-16",
				why = "Łowca A P8: R4 with Killing Field's ring",
			},
		},
		["Skills/Hunter:[snarefield].breakpoints[5].b.values.vuln"] = {
			{
				session = "S90",
				why = "2 -> 1: Snarefield 5B vulnerability <= Hunter's Mark with 10B (ROZWOJ 11.4, 11.5)",
			},
		},
		["Skills/Hunter:[snarefield].cooldown"] = {
			{
				session = "S90",
				why = "40 -> 35: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6)",
			},
		},
		["Skills/Hunter:[snarefield].values.dmg[1]"] = {
			{
				session = "S90",
				why = "90 -> 30: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6)",
			},
			{
				session = "S147",
				why = "30 -> 12: R3 of the Trapper at 100 2.05 -> 1.996 (<= 2.0) after the stronger Venom Snare poison",
			},
		},
		["Skills/Hunter:[snarefield].values.dmg[2]"] = {
			{
				session = "S90",
				why = "150 -> 38: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6)",
			},
			{ session = "S147", why = "38 -> 14: see dmg[1]" },
		},
		["Skills/Hunter:[stormArrow].breakpoints[5].b.values.dmg"] = {
			{
				session = "S90",
				why = "80 -> 37: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Hunter:[stormArrow].cooldown"] = {
			{ session = "S90", why = "40 -> 29: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6)" },
		},
		["Skills/Hunter:[stormArrow].values.dmg[1]"] = {
			{ session = "S90", why = "400 -> 200: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6)" },
		},
		["Skills/Hunter:[stormArrow].values.dmg[2]"] = {
			{ session = "S90", why = "650 -> 400: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6)" },
		},
		["Skills/Hunter:[stormArrow].values.splash"] = {
			{ session = "S90", why = "120 -> 75: C: Królobójca x base 1.25-1.35 and R7 1.15-1.35 (ROZWOJ 11.6)" },
		},
		["Skills/Hunter:[venomArrow].breakpoints[10].a.splash.pct"] = {
			{
				session = "S90",
				why = "40 -> 19: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
			{ session = "S147", why = "19 -> 21: R4 of 10A 0.166 -> 0.18 with the lower dmg (|A - B| <= 0.05)" },
			{
				session = "2026-12-16",
				why = "Łowca A P8: R4 with Venom Tips 30%",
			},
		},
		["Skills/Hunter:[venomArrow].breakpoints[10].b.values.poison"] = {
			{
				session = "S90",
				why = "70 -> 60: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Hunter:[venomArrow].breakpoints[5].a.values.poison"] = {
			{
				session = "S90",
				why = "40 -> 21: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Hunter:[venomArrow].breakpoints[5].b.values.dmg"] = {
			{
				session = "S90",
				why = "40 -> 28: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Hunter:[venomArrow].values.dmg[2]"] = {
			{
				session = "S90",
				why = "210 -> 152: C R1: rank > 20 nearly flat (R1 of every Hunter build; rank <= 20 pinned in SkillCurves)",
			},
			{ session = "S147", why = "152 -> 137 (rank 2 pinned): the Crossbow's damage moves to its poison (R9)" },
		},
		["Skills/Hunter:[venomArrow].values.poison[2]"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: DoT/HoT deliver every tick (tick = total / Traits.ticks); total trimmed to keep the band",
			},
			{
				session = "S90",
				why = "120 -> 50: C R1: rank > 20 nearly flat (R1 of every Hunter build; rank <= 20 pinned in SkillCurves)",
			},
			{ session = "S147", why = "50 -> 57.5 (rank 2 pinned): R9 of the Crossbow, damage over time >= 25 %" },
		},
		["Skills/Hunter:[venomSnare].breakpoints[10].a.echo.pct"] = {
			{
				session = "S90",
				why = "60 -> 38: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Hunter:[venomSnare].breakpoints[10].b.values.poison"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: DoT/HoT deliver every tick (tick = total / Traits.ticks); total trimmed to keep the band",
			},
			{
				session = "S90",
				why = "50 -> 98: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Hunter:[venomSnare].cooldown"] = {
			{
				session = "S90",
				why = "10 -> 14: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6)",
			},
		},
		["Skills/Hunter:[venomSnare].cost"] = {
			{
				session = "S90",
				why = "25 -> 16: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6)",
			},
		},
		["Skills/Hunter:[venomSnare].values.dmg[1]"] = {
			{
				session = "S90",
				why = "130 -> 232: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6)",
			},
			{
				session = "S147",
				why = "232 -> 80: the trap's damage moves to its poison (R9 of the Crossbow, R3 of the Trapper)",
			},
		},
		["Skills/Hunter:[venomSnare].values.dmg[2]"] = {
			{
				session = "S90",
				why = "220 -> 236: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6)",
			},
			{ session = "S147", why = "236 -> 82: see dmg[1]" },
		},
		["Skills/Hunter:[venomSnare].values.poison[1]"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: DoT/HoT deliver every tick (tick = total / Traits.ticks); total trimmed to keep the band",
			},
			{
				session = "S90",
				why = "60 -> 285: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6)",
			},
			{
				session = "S147",
				why = "285 -> 405: R9 of the Crossbow, damage over time >= 25 % (the Poacher 0.20 -> 0.26 at 70)",
			},
		},
		["Skills/Hunter:[venomSnare].values.poison[2]"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: DoT/HoT deliver every tick (tick = total / Traits.ticks); total trimmed to keep the band",
			},
			{
				session = "S90",
				why = "110 -> 290: D: Kłusownik area 8 s >= 1.15 Marksman, 1 target 1.05-1.15 base, R3 <= 2.0 (ROZWOJ 11.6)",
			},
			{ session = "S147", why = "290 -> 412: see poison[1]" },
		},
		["Skills/Hunter:[volley].breakpoints[10].b.values.dmg"] = {
			{
				session = "S90",
				why = "20 -> 9: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Hunter:[volley].breakpoints[5].a.add.hits"] = {
			{
				session = "S90",
				why = "3 -> 1: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Hunter:[volley].breakpoints[5].b.values.dmg"] = {
			{
				session = "S90",
				why = "15 -> 5: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Hunter:[volley].cooldown"] = {
			{
				session = "S90",
				why = "14 -> 13: C R1: Salwa (unlock 30) per arrow lower; Hunter base R1 / Marksman x base",
			},
		},
		["Skills/Hunter:[volley].values.dmg[1]"] = {
			{
				session = "S90",
				why = "70 -> 25: C R1: Salwa (unlock 30) per arrow lower; Hunter base R1 / Marksman x base",
			},
		},
		["Skills/Hunter:[volley].values.dmg[2]"] = {
			{
				session = "S90",
				why = "120 -> 34: C R1: Salwa (unlock 30) per arrow lower; Hunter base R1 / Marksman x base",
			},
		},
		["Skills/Mage:[arcaneDischarge].breakpoints[10].a.execute"] = {
			{
				session = "S90",
				why = "35 -> 40: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[arcaneDischarge].breakpoints[10].b.splash.pct"] = {
			{
				session = "S90",
				why = "40 -> 11: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[arcaneDischarge].cost"] = {
			{
				session = "S90",
				why = "20 -> 5: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[arcaneDischarge].values.dmg[1]"] = {
			{
				session = "S90",
				why = "140 -> 57: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[arcaneDischarge].values.dmg[2]"] = {
			{
				session = "S90",
				why = "230 -> 69: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[arcaneDischarge].values.perCharge"] = {
			{
				session = "S90",
				why = "12 -> 4.1: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[arcaneMind].values.critDmg[1]"] = {
			{
				session = "S90",
				why = "3 -> 1: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[arcaneMind].values.critDmg[2]"] = {
			{
				session = "S90",
				why = "8 -> 2.8: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[arcaneMind].values.crit[1]"] = {
			{
				session = "S90",
				why = "1 -> 0.35: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[arcaneMind].values.crit[2]"] = {
			{
				session = "S90",
				why = "3 -> 1.05: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[counterspell]*"] = {
			{
				session = "2026-12-15",
				why = "new skill of the Mage tree A (Arcanist / Duelist row 40, zespol/drzewka/mag/WDROZENIE.md): a fast bolt 45-70% (a utility shot, under Arcane Discharge 57-69% with charges), cooldown 14 s, cost 25; its hit breaks a channel / aim / cast and locks it 3 s; 5A +1 s lock / 5B cooldown x0.8, 10A +25 dmg / 10B 50% cooldown back on a landed interrupt. Not on any bar before Data/Paths/Mage switches to MageTree",
			},
		},
		["Skills/Mage:[arcaneTorrent].breakpoints[10].a.values.dmg"] = {
			{
				session = "S90",
				why = "30 -> 32: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[arcaneTorrent].breakpoints[10].b.splash.pct"] = {
			{
				session = "S90",
				why = "35 -> 10: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[arcaneTorrent].breakpoints[5].a.values.growth"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: 4.37 -> 3.8 (R4 5A 0.184 -> 0.160 on the Executor boss build at 100)",
			},
			{
				session = "S90",
				why = "1 -> 4.37: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[arcaneTorrent].values.dmg[1]"] = {
			{
				session = "S90",
				why = "160 -> 122: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[arcaneTorrent].values.dmg[2]"] = {
			{
				session = "S90",
				why = "170 -> 140: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[arcaneTorrent].values.drain"] = {
			{
				session = "S90",
				why = "1.5 -> 0.73: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[arcaneTorrent].values.growth"] = {
			{
				session = "S90",
				why = "2 -> 1.62: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[cataclysm].breakpoints[10].a.lingering.pct"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: 34 -> 70 (one zone with Skyfire: Logic/Skills merges two zones of a kind; R4 10A 0 -> 0.18, |A - B| 0.004)",
			},
			{
				session = "S90",
				why = "25 -> 34: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[cataclysm].breakpoints[10].b.echo.pct"] = {
			{
				session = "S90",
				why = "100 -> 136: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[cataclysm].breakpoints[5].b.values.dmg"] = {
			{
				session = "S90",
				why = "7 -> 6: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[cataclysm].cost"] = {
			{
				session = "S90",
				why = "90 -> 119: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7)",
			},
			{
				session = "S147",
				why = "119 -> 220: T-SK4 of the Destroyer's variants at 100 with the lower curve (the Arcanist never casts it)",
			},
		},
		["Skills/Mage:[cataclysm].values.dmg[1]"] = {
			{
				session = "S90",
				why = "60 -> 36.6: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[cataclysm].values.dmg[2]"] = {
			{
				session = "S90",
				why = "70 -> 36.6: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[chainLightning].breakpoints[10].b.mul.cooldown"] = {
			{
				session = "S90",
				why = "0.8 -> 0.83: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[chainLightning].breakpoints[5].b.values.dmg"] = {
			{
				session = "S90",
				why = "25 -> 22: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[chainLightning].values.dmg[2]"] = {
			{
				session = "S90",
				why = "230 -> 163.5: F1 R1: rank > 20 nearly flat (Mage base R1; rank <= 20 pinned in SkillCurves)",
			},
		},
		["Skills/Mage:[elementalVortex].breakpoints[5].b.values.dmg"] = {
			{
				session = "S90",
				why = "2 -> 1.2: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[elementalVortex].cost"] = {
			{
				session = "S90",
				why = "40 -> 12: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[elementalVortex].values.dmg[1]"] = {
			{
				session = "S90",
				why = "12 -> 6.2: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[elementalVortex].values.dmg[2]"] = {
			{
				session = "S90",
				why = "13 -> 8.3: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[evocation].values.mana[1]"] = {
			{
				session = "S90",
				why = "30 -> 25: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[evocation].values.mana[2]"] = {
			{
				session = "S90",
				why = "50 -> 49: F3: arcanistBoss boss 180 s x base 1.20-1.45 and 1.15-1.25 Destroyer, T-SK4 2.0-2.4 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[fireball].values.dmg[2]"] = {
			{
				session = "S90",
				why = "270 -> 221.8: F1 R1: rank > 20 nearly flat (Mage base R1; rank <= 20 pinned in SkillCurves)",
			},
		},
		["Skills/Mage:[firebolt].breakpoints[10].a.splash.pct"] = {
			{
				session = "S90",
				why = "50 -> 12: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
			{ session = "S147", why = "12 -> 13: R4 of 10A at 45-100 0.16 -> 0.17 (1-20 unchanged)" },
		},
		["Skills/Mage:[firebolt].breakpoints[10].b.values.dmg"] = {
			{ session = "S142", why = "-104 -> -75 (x0.72 with the ranks: two bolts still 18 % more in total)" },
			{
				session = "S90",
				why = "-124 -> -104: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[firebolt].values.dmg[2]"] = {
			{
				session = "S142",
				why = "255.7 -> 184: Fire Bolt x0.72 at every rank with its new burn stack (S142, Logic/Burn: the fire weapon's adaptive burn became the fire school's burn, a stack pays 30 % of each hit): the fire variants' R1 at 20 2.38 / 2.44, lightning 1.11-1.14 x fire on one target at 20-70",
			},
			{
				session = "S90",
				why = "310 -> 255.7: F1 R1: rank > 20 nearly flat (Mage base R1; rank <= 20 pinned in SkillCurves)",
			},
		},
		["Skills/Mage:[firewall].breakpoints[10].b.values.dmg"] = {
			{
				session = "S90",
				why = "18 -> 13.9: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[firewall].breakpoints[5].a.add.hits"] = {
			{
				session = "S90",
				why = "4 -> 1: G1 R4: +4 / +2 hits were +40-50 %; one more hit fits 0.08-0.17 (as Volley 5A, ROZWOJ 11.7 point 4)",
			},
		},
		["Skills/Mage:[firewall].breakpoints[5].b.mul.cooldown"] = {
			{
				session = "S90",
				why = "0.75 -> 0.93: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[firewall].cost"] = {
			{
				session = "S90",
				why = "55 -> 43: F1 R1 / F4: unlock > 20 skill of the Mage base (R1, T-SK4 2.0-2.8 / 2.0-2.4)",
			},
		},
		["Skills/Mage:[firewall].values.dmg[1]"] = {
			{
				session = "S90",
				why = "50 -> 24.9: F1 R1 / F4: unlock > 20 skill of the Mage base (R1, T-SK4 2.0-2.8 / 2.0-2.4)",
			},
		},
		["Skills/Mage:[firewall].values.dmg[2]"] = {
			{
				session = "S90",
				why = "90 -> 49.8: F1 R1 / F4: unlock > 20 skill of the Mage base (R1, T-SK4 2.0-2.8 / 2.0-2.4)",
			},
		},
		["Skills/Mage:[focus].values.reserve[1]"] = {
			{
				session = "S90",
				why = "4 -> 3.1: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[focus].values.reserve[2]"] = {
			{
				session = "S90",
				why = "20 -> 15.4: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7)",
			},
		},
		["Skills/Mage:[frostNova].breakpoints[10].a.lingering.pct"] = {
			{
				session = "S90",
				why = "10 -> 5: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[frostNova].breakpoints[10].b.echo.pct"] = {
			{
				session = "S90",
				why = "40 -> 19: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[frostNova].values.dmg[2]"] = {
			{
				session = "S90",
				why = "220 -> 141.3: F1 R1: rank > 20 nearly flat (Mage base R1; rank <= 20 pinned in SkillCurves)",
			},
		},
		["Skills/Mage:[iceShard].breakpoints[10].a.pierce"] = {
			{
				session = "S90",
				why = "60 -> 27: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[iceShard].breakpoints[10].b.mul.cooldown"] = {
			{
				session = "S90",
				why = "0.85 -> 0.84: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[iceShard].breakpoints[5].b.values.dmg"] = {
			{
				session = "S90",
				why = "20 -> 23: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[iceShard].values.dmg[2]"] = {
			{
				session = "S90",
				why = "250 -> 213: F1 R1: rank > 20 nearly flat (Mage base R1; rank <= 20 pinned in SkillCurves)",
			},
		},
		["Skills/Mage:[meteorStorm].breakpoints[10].b.values.dmg"] = {
			{
				session = "S90",
				why = "22 -> 4.4: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
			{ session = "S147", why = "+4.4 -> +24: R4 of 10B 0.035 -> 0.22 with the base 81-107" },
		},
		["Skills/Mage:[meteorStorm].breakpoints[5].a.add.hits"] = {
			{
				session = "S90",
				why = "2 -> 1: G1 R4: +4 / +2 hits were +40-50 %; one more hit fits 0.08-0.17 (as Volley 5A, ROZWOJ 11.7 point 4)",
			},
		},
		["Skills/Mage:[meteorStorm].breakpoints[5].b.mul.cooldown"] = {
			{
				session = "S90",
				why = "0.75 -> 0.88: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[meteorStorm].cost"] = {
			{
				session = "S90",
				why = "120 -> 174: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7)",
			},
			{
				session = "S147",
				why = "174 -> 460: T-SK4 of the Destroyer's fire variant at 100 >= 2.0 with the lower curve and the stronger storm",
			},
		},
		["Skills/Mage:[meteorStorm].values.dmg[1]"] = {
			{
				session = "S90",
				why = "60 -> 24: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7)",
			},
			{
				session = "S147",
				why = "24 -> 81 (7 impacts): R9 fire with its burn >= lightning on 3 targets 8 s at 100 (1.22 -> 1.02)",
			},
		},
		["Skills/Mage:[meteorStorm].values.dmg[2]"] = {
			{
				session = "S90",
				why = "80 -> 24: F2: destroyerExp area 60 s x base 1.20-1.45, destroyerBoss 1.05-1.20, T-SK4 2.0-2.8 (ROZWOJ 12.7)",
			},
			{ session = "S147", why = "24 -> 107: see dmg[1]" },
		},
		["Skills/Mage:[meteor].breakpoints[10].a.lingering.pct"] = {
			{
				session = "S90",
				why = "20 -> 6: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[meteor].breakpoints[10].b.values.dmg"] = {
			{
				session = "S90",
				why = "100 -> 45: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[meteor].breakpoints[5].b.values.dmg"] = {
			{
				session = "S90",
				why = "45 -> 23: G1 R4: option gain into 0.08-0.17 (5) / 0.17-0.28 (10), |A - B| <= 0.05 (ROZWOJ 0, 2.7)",
			},
		},
		["Skills/Mage:[meteor].cost"] = {
			{
				session = "S90",
				why = "60 -> 72: F1 R1 / F4: unlock > 20 skill of the Mage base (R1, T-SK4 2.0-2.8 / 2.0-2.4)",
			},
		},
		["Skills/Mage:[meteor].values.dmg[1]"] = {
			{
				session = "S90",
				why = "280 -> 98: F1 R1 / F4: unlock > 20 skill of the Mage base (R1, T-SK4 2.0-2.8 / 2.0-2.4)",
			},
		},
		["Skills/Mage:[meteor].values.dmg[2]"] = {
			{
				session = "S90",
				why = "480 -> 174: F1 R1 / F4: unlock > 20 skill of the Mage base (R1, T-SK4 2.0-2.8 / 2.0-2.4)",
			},
		},
		["Skills/init:ARCANE_CHARGES.cost"] = {
			{
				session = "S90",
				why = "15 -> 4.3: F4: Arcane Charge cost / damage per charge (Arcanist T-SK4 2.0-2.4, Przeciążenie 2.6-2.8; ROZWOJ 12.0, 12.7)",
			},
		},
		["Skills/init:ARCANE_CHARGES.damage"] = {
			{
				session = "S90",
				why = "2 -> 1: F4: Arcane Charge cost / damage per charge (Arcanist T-SK4 2.0-2.4, Przeciążenie 2.6-2.8; ROZWOJ 12.0, 12.7)",
			},
		},
		["Paths/Mage:[arcanist].rows[6].nodes[arcanist_coolHead].values.coolHead[1]"] = {
			{
				session = "S90",
				why = "-4 -> -1.15: the charge surcharge 15 -> 4.3 (F4); Cool Head keeps its share (4 / 15)",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[6].nodes[arcanist_coolHead].values.coolHead[2]"] = {
			{ session = "S90", why = "-12 -> -3.44: the same share (12 / 15) of the S90 surcharge 4.3" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		-- S91: levels 1-20 retuned and frozen (docs/SESJE.md S91; model: tests/Balance.luau, tests/SkillModel.luau)
		["Bosses:byId.grimrok.hpMul"] = {
			{
				session = "S91",
				why = "1.4 -> 1.2: D1 Grimrok in the S83 / S87 model 6.15-6.33 -> 5.33-5.57 min (band 4-6); S32 model 4.36-4.56 min",
			},
		},
		["Bosses:byId.grimrok.attacks[sweep].damage"] = {
			{
				session = "S91",
				why = "4.5 -> 6: D2 T-SK6 (dungeon Healer on the Defender) 2.04 -> 1.83 with heal cost 12 (band 1.0-2.0); the sweep hits only the tank, the Mage L20 keeps 64 % (S32) / 55 % (S83)",
			},
		},
		["LevelCurves:elitePairChance.meadows"] = {
			{
				session = "S91",
				why = "0.5 -> 0.3: C4 Elite encounters of the real spawners (q 0.75 / 0.5 / 0.2 -> 0 / 0.25 / 0): Warrior 1.49-2.26 -> <= 1.04, Mage 1.69-2.43 -> <= 1.18 (caps 1.10 / 1.25)",
			},
		},
		["Monsters:byId.boar.hpMul"] = {
			{
				session = "S91",
				why = "1.25 -> 1.05: C4 boar Elite 7-10 (W / Ł / M) 92-114 % HP and 40-43 s -> 78-96 % and 26-36 s (eliteSingle, HP <= 110 %); EXP/s / generic 0.92 -> 0.98",
			},
		},
		["Monsters:byId.boar.defMul"] = {
			{
				session = "S91",
				why = "1.2 -> 1.1: C4 with hpMul: boar Elite of the Hunter and the Mage at 7 below 110 % HP (eliteSingle)",
			},
		},
		["Monsters:byId.goblinShaman.hpMul"] = {
			{
				session = "S91",
				why = "0.8 -> 0.95: C4 shaman Elite 16-20 for the Hunter and the Mage 17-19 s and 54-58 % -> 21-22 s and 63-68 % (band 20-36 s, 55-95 %); EXP/s / generic 1.06 -> 1.01",
			},
		},
		["Paths/Cleric:[inquisitor].rows[1].nodes[inquisitor_zeal].values.zeal[1]"] = {
			{
				session = "S91",
				why = "4 -> 3: C1 Cleric with Zeal at 20 (Fortune, Inquisitor) average group 29.7 -> 30.4 % HP (S32 Cleric >= 30 %); S89 Inquisitor rows 45-100 in band",
			},
		},
		["Paths/Cleric:[inquisitor].rows[1].nodes[inquisitor_zeal].values.zeal[2]"] = {
			{ session = "S91", why = "10 -> 7: the same (Zeal rank 3 magic attack +10 -> +7 %)" },
		},
		["Paths/Mage:[arcanist].rows[3].nodes[arcanist_overload].values.overloadCost[1]"] = {
			{
				session = "S91",
				why = "10 -> 9: list S90 (row 3 owned by S91): Przeciążenie T-SK4 2.84 / 2.85 -> 2.77 / 2.78 at 45 / 100 (band 2.6-2.8, ROZWOJ 12.7)",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[3].nodes[arcanist_overload].values.overloadCost[2]"] = {
			{ session = "S91", why = "30 -> 27: the same (cost +30 -> +27 %)" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Quests/Main:byId.gearUp.reward.exp"] = {
			{
				session = "S91",
				why = "125 -> 83: F1 tempo of the window model: gearUp 0.6 -> 0.4 of level 2 (h(3) > 0, m(8) / m(7) 1.58 -> 1.20)",
			},
		},
		["Quests/Main:byId.wolves.reward.exp"] = {
			{
				session = "S91",
				why = "268 -> 76: F1 tempo: wolves 0.7 -> 0.2 of level 3 (the tutorial pays 1.6 levels; h(3) 0 -> 0.05 h, m(8) / m(7) <= 1.30)",
			},
		},
		["Quests/Main:byId.wolfFangs.reward.exp"] = {
			{
				session = "S91",
				why = "493 -> 617: F1 tempo: wolfFangs 0.8 -> 1 of level 4 (quest share of 4-5 about 0.6, as every window from 4)",
			},
		},
		["Quests/Main:byId.boars.reward.exp"] = {
			{
				session = "S91",
				why = "1011 -> 505: F1 tempo: boars 0.8 -> 0.4 of level 6 (level 6 was paid in full, h(6) 0 -> 0.10 h)",
			},
		},
		["Quests/Main:byId.herbs.reward.exp"] = {
			{
				session = "S91",
				why = "1338 -> 2593: F1 tempo: herbs 0.8 -> 1.55 of level 7 (window 7-9, quest share 0.4 -> 0.6)",
			},
		},
		["Quests/Main:byId.banditRoad.reward.exp"] = {
			{
				session = "S91",
				why = "2589 -> 2848: F1 tempo: banditRoad 0.8 -> 0.88 of level 10 (window 10-11, share 0.56 -> 0.6)",
			},
		},
		["Quests/Main:byId.banditOrders.reward.exp"] = {
			{
				session = "S91",
				why = "4097 -> 3961: F1 tempo: banditOrders 0.9 -> 0.87 of level 12 (window 12-13, share 0.61 -> 0.6)",
			},
		},
		["Quests/Main:byId.goblinCamp.reward.exp"] = {
			{
				session = "S91",
				why = "5472 -> 5229: F1 tempo: goblinCamp 0.9 -> 0.86 of level 14 (window 14-15, share 0.62 -> 0.6)",
			},
		},
		["Quests/Main:byId.mosshollow.reward.exp"] = {
			{
				session = "S91",
				why = "7820 -> 14858: F1 tempo: mosshollow 1 -> 1.9 of level 16 (window 16-19 without the boss quest, share 0.41 -> 0.6; h(16..19) 0.30-0.34 -> 0.21-0.23 h)",
			},
		},
		["Quests/Main:byId.grimrok.reward.exp"] = {
			{
				session = "S91",
				why = "14301 -> 9534: F1 report variant with the boss quest: grimrok 1.2 -> 0.8 of level 20 (h(20) / h(19) 6.7 -> 1.2, levels 18-19 not free)",
			},
		},
		["Quests/Main:byId.wolfFangs.reward.gold"] = {
			{
				session = "S91",
				why = "240 -> 480: F4 gold(L) x2 of the quests 4-16 (more quest EXP = fewer kills: +1..+3 / level income at 4-8 1.06-1.19 -> 0.88-0.99, band <= 1.05)",
			},
		},
		["Quests/Main:byId.boars.reward.gold"] = {
			{
				session = "S91",
				why = "330 -> 660: F4 gold(L) x2 of the quests 4-16 (more quest EXP = fewer kills: +1..+3 / level income at 4-8 1.06-1.19 -> 0.88-0.99, band <= 1.05)",
			},
		},
		["Quests/Main:byId.herbs.reward.gold"] = {
			{
				session = "S91",
				why = "375 -> 750: F4 gold(L) x2 of the quests 4-16 (more quest EXP = fewer kills: +1..+3 / level income at 4-8 1.06-1.19 -> 0.88-0.99, band <= 1.05)",
			},
		},
		["Quests/Main:byId.banditRoad.reward.gold"] = {
			{
				session = "S91",
				why = "510 -> 1020: F4 gold(L) x2 of the quests 4-16 (more quest EXP = fewer kills: +1..+3 / level income at 4-8 1.06-1.19 -> 0.88-0.99, band <= 1.05)",
			},
		},
		["Quests/Main:byId.banditOrders.reward.gold"] = {
			{
				session = "S91",
				why = "600 -> 1200: F4 gold(L) x2 of the quests 4-16 (more quest EXP = fewer kills: +1..+3 / level income at 4-8 1.06-1.19 -> 0.88-0.99, band <= 1.05)",
			},
		},
		["Quests/Main:byId.goblinCamp.reward.gold"] = {
			{
				session = "S91",
				why = "690 -> 1380: F4 gold(L) x2 of the quests 4-16 (more quest EXP = fewer kills: +1..+3 / level income at 4-8 1.06-1.19 -> 0.88-0.99, band <= 1.05)",
			},
		},
		["Quests/Main:byId.mosshollow.reward.gold"] = {
			{
				session = "S91",
				why = "780 -> 1560: F4 gold(L) x2 of the quests 4-16 (more quest EXP = fewer kills: +1..+3 / level income at 4-8 1.06-1.19 -> 0.88-0.99, band <= 1.05)",
			},
		},
		["Skills/Cleric:[heal].cost"] = {
			{
				session = "S91",
				why = "20 -> 12: D2 T-SK6 Grimrok 0.29 -> 1.83: at a cost above Holy Strike's 12 the heal never had the mana (10 heals in 448 s)",
			},
		},
		["Skills/Cleric:[holyStrike].values.dmg[1]"] = {
			{
				session = "S91",
				why = "190 -> 167: E2 R1 Inquisitor solo at L20 2.21 -> 2.06 (<= 1.15 x D1 = 2.10); ranks 1-5 x0.88, rank 6 pinned",
			},
		},
		["Skills/Hunter:[aimedShot].values.dmg[1]"] = {
			{
				session = "S91",
				why = "170 -> 144: E2 R1 Kingslayer 2.48 / 2.49 -> 2.28 / 2.29 (<= 2.44), T-SK2 longbow 3.50 -> 3.20 (<= 3.23); ranks 1-5 x0.845, rank 6 pinned",
			},
		},
		["Skills/Hunter:[doubleShot].values.dmg[1]"] = {
			{
				session = "S91",
				why = "85 -> 62: E2 T-SK2 of the Kingslayer (longbow 3.50 -> 3.20, cap 3.23) with Aimed Shot; ranks 1-5 x0.73, rank 6 pinned",
			},
		},
		["Skills/Hunter:[doubleShot].breakpoints[5].b.mul.cooldown"] = {
			{ session = "S91", why = "0.7 -> 0.87: E5 R4 of 5B 0.50 -> 0.17 at 20 / 45 / 70 / 100 (band 0.08-0.17)" },
			{
				session = "2026-12-16",
				why = "Łowca A P8: R4 (5A vs 5B) with the Focus charge in the cooldown window",
			},
		},
		["Skills/Mage:[firebolt].values.dmg[1]"] = {
			{
				session = "S91",
				why = "170 -> 128: E2 R1 at L20 destroyerExp 2.93 -> 2.47, destroyerBoss 3.18 -> 2.66, arcanistBoss 3.07 -> 2.58 (<= 1.15 x D1 = 2.73); ranks 1-5 x0.75, rank 6 pinned",
			},
		},
		["Skills/Mage:[firebolt].breakpoints[5].a.pierce"] = {
			{
				session = "S91",
				why = "40 -> 17: E5 R4 of 5A 0.39 -> 0.165 at 20, 0.19 -> 0.083 at 45-100 (band 0.08-0.17)",
			},
		},
		["Skills/Mage:[fireball].values.dmg[1]"] = {
			{
				session = "S91",
				why = "150 -> 128: E2 R1 of the Mage builds at L20 (with Bolt); ranks 1-5 x0.85, rank 6 pinned",
			},
		},
		["Skills/Mage:[fireball].breakpoints[5].a.lingering.pct"] = {
			{
				session = "S91",
				why = "15 -> 5.5: E5 R4 of 5A 0.44 / 0.41 -> 0.16 / 0.15 at 20 / 45-100 (5B 0.16, |A - B| <= 0.05)",
			},
		},
		["Skills/Mage:[iceShard].values.dmg[1]"] = {
			{
				session = "S91",
				why = "140 -> 119: E2 R1 of the Mage builds at L20 (with Bolt); ranks 1-4 x0.85, rank 5 pinned",
			},
		},
		["Skills/Mage:[chainLightning].values.dmg[1]"] = {
			{
				session = "S91",
				why = "130 -> 110: E2 R1 of the Mage builds at L20 (with Bolt); ranks 1-3 x0.85, rank 4 pinned",
			},
		},
		["Skills/Warrior:[mightyStrike].values.dmg[1]"] = {
			{
				session = "S91",
				why = "160 -> 136: E2 R1 Fury at L20 2.27 -> 2.14 (<= 1.15 x D1 = 2.19), T-SK2 3.00 -> 2.81 (<= 2.89); ranks 1-5 x0.85, rank 6 pinned",
			},
		},
		["Skills/Warrior:[charge].values.dmg[1]"] = {
			{
				session = "S91",
				why = "120 -> 102: E2 R1 / T-SK2 of the Fury at L20 (with Mighty Strike); ranks 1-5 x0.85, rank 6 pinned",
			},
		},
		["Skills/Warrior:[charge].breakpoints[5].b.mul.cooldown"] = {
			{ session = "S91", why = "0.8 -> 0.88: E5 R4 of 5B 0.25 -> 0.17 at 20 / 45 / 70 / 100 (band 0.08-0.17)" },
		},
		["Skills/Warrior:[bladeWhirl].values.dmg[1]"] = {
			{ session = "S91", why = "37 -> 33: E2 R1 / T-SK2 of the Fury at L20; ranks 1-4 x0.9, rank 5 pinned" },
		},
		-- S91 (E3): the knots of the ranks reached at <= 20 (x the factor of the rank-1 entry) and the pinned first rank
		-- above 20 (its value before S91, so the ranks above 20 stay)
		["SkillCurves:knots.mightyStrike.dmg[5]"] = {
			{ session = "S91", why = "220 -> 187 (x0.85, R1 Fury at L20)" },
		},
		["SkillCurves:knots.mightyStrike.dmg[6]"] = {
			{ session = "S91", why = "new, 220.4 pinned (rank 6 before S91)" },
			{
				session = "S146",
				why = "220.4 -> 196 (with rank 10 222 -> 200): R1 of Sword and Shield (the Defender) at 45 / 100 <= 1.15 x its R1 at 20 (2.26 / 2.30 -> 2.19 / 2.24, limit 2.26)",
			},
		},
		["SkillCurves:knots.charge.dmg[5]"] = {
			{ session = "S91", why = "160 -> 136 (x0.85, R1 Fury at L20)" },
		},
		["SkillCurves:knots.charge.dmg[6]"] = {
			{ session = "S91", why = "new, 161 pinned (rank 6 before S91)" },
		},
		["SkillCurves:knots.bladeWhirl.dmg[4]"] = {
			{ session = "S91", why = "47 -> 42 (x0.9, R1 Fury at L20)" },
		},
		["SkillCurves:knots.bladeWhirl.dmg[5]"] = {
			{ session = "S91", why = "new, 47.83 pinned (rank 5 before S91)" },
		},
		["SkillCurves:knots.holyStrike.dmg[5]"] = {
			{ session = "S91", why = "new, 226 (x0.88 of 256.7, R1 Inquisitor at L20)" },
			{
				session = "S145",
				why = "226 -> 190: R1 of the Mace and Flail pool at 20 in the S91 band with Brand of Light from 15 (DESIGN-18 §6.4)",
			},
		},
		["SkillCurves:knots.holyStrike.dmg[6]"] = {
			{ session = "S91", why = "new, 273.33 pinned (rank 6 before S91)" },
			{ session = "S145", why = "273.33 -> 240: no jump at 21 after the lower rank 5 (190)" },
		},
		["SkillCurves:knots.aimedShot.dmg[5]"] = {
			{ session = "S91", why = "232.2 -> 196 (x0.845, R1 / T-SK2 Kingslayer at L20)" },
		},
		["SkillCurves:knots.aimedShot.dmg[6]"] = {
			{ session = "S91", why = "new, 232.38 pinned (rank 6 before S91)" },
		},
		["SkillCurves:knots.doubleShot.dmg[5]"] = {
			{ session = "S91", why = "113.9 -> 83 (x0.73, T-SK2 Kingslayer at L20)" },
		},
		["SkillCurves:knots.doubleShot.dmg[6]"] = {
			{ session = "S91", why = "new, 113.91 pinned (rank 6 before S91)" },
		},
		["SkillCurves:knots.firebolt.dmg[5]"] = {
			{ session = "S91", why = "232.2 -> 174 (x0.75, R1 Mage builds at L20)" },
		},
		["SkillCurves:knots.firebolt.dmg[6]"] = {
			{
				session = "S142",
				why = "236.9 -> 170.6 (x0.72): Fire Bolt x0.72 at every rank with its new burn stack (S142, Logic/Burn: the fire weapon's adaptive burn became the fire school's burn, a stack pays 30 % of each hit): the fire variants' R1 at 20 2.38 / 2.44, lightning 1.11-1.14 x fire on one target at 20-70",
			},
			{ session = "S91", why = "new, 236.92 pinned (rank 6 before S91)" },
		},
		["SkillCurves:knots.fireball.dmg[5]"] = {
			{ session = "S91", why = "203.3 -> 173 (x0.85, R1 Mage builds at L20)" },
		},
		["SkillCurves:knots.fireball.dmg[6]"] = {
			{ session = "S91", why = "new, 207.03 pinned (rank 6 before S91)" },
		},
		["SkillCurves:knots.iceShard.dmg[4]"] = {
			{ session = "S91", why = "176.7 -> 150 (x0.85, R1 Mage builds at L20)" },
		},
		["SkillCurves:knots.iceShard.dmg[5]"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: 130 -> 111 (rank 5: the ice Arcanist at 20 within 0.95 x fire after the Brand's single-target bonus)",
			},
			{ session = "S91", why = "new, 182.72 pinned (rank 5 before S91)" },
		},
		["SkillCurves:knots.chainLightning.dmg[3]"] = {
			{ session = "S91", why = "152.2 -> 129 (x0.85, R1 Mage builds at L20)" },
		},
		["SkillCurves:knots.chainLightning.dmg[4]"] = {
			{ session = "S91", why = "new, 153.83 pinned (rank 4 before S91)" },
		},
		-- S92: the Dark Forest 20-45 and Morvane (docs/archiwum/sesje/S92.md, docs/SESJE.md S92; the R.duskwood.* rows of
		-- tests/Balance.luau targetsS92 and targetsRegion)
		["Bosses:byId.morvane.hpMul"] = {
			{
				session = "S92",
				why = "new 1.2 (C2): 3 / 4 / 5 players L44 4.6-4.8 -> 4.7-5.0 min in the S83 / S87 model (band 4-6)",
			},
		},
		["Bosses:byId.morvane.atkMul"] = {
			{
				session = "S92",
				why = "1.1 -> 0.42 (C2): basic hit 28 % -> 11 % of a level 45 Mage (7-12 %), S32 tank 770 -> 338 %/min",
			},
		},
		["Bosses:byId.morvane.speed"] = {
			{
				session = "S92",
				why = "1 -> 1.15 (C4): more basic hits on the tank for T-SK6 within the S32 tank <= 350 %/min (338 %)",
			},
		},
		["Bosses:byId.morvane.attacks[shadowBolt].damage"] = {
			{ session = "S92", why = "1.8 -> 4.5 (C2): 49 % of a level 45 Mage, ~4 x the basic hit after atkMul 0.42" },
		},
		["Bosses:byId.morvane.attacks[shadowBoltFast].damage"] = {
			{ session = "S92", why = "1.9 -> 4.5 (C2): phase 3 like the phase 1-2 bolt" },
		},
		["Bosses:byId.morvane.attacks[curseField].damage"] = {
			{
				session = "S92",
				why = "2.4 -> 11.5 (C4): the nearest member's attack carries the tank damage (T-SK6 2.70 -> 2.68); without support the biggest hit is 93 % of the Berserker",
			},
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Morvane P1): the curse field is a ground trap to dodge, about half the blow, windup 1.8 s, 8 s of cursed ground",
			},
		},
		["Bosses:byId.morvane.attacks[curseField].cooldown"] = {
			{ session = "S92", why = "11 -> 6.5 (C4, C7): tank damage; G11 phase 3 0.62 (>= 0.5)" },
		},
		["Bosses:byId.morvane.attacks[deathRing].damage"] = {
			{
				session = "S92",
				why = "3.5 -> 5.8 (C2): the biggest hit 68 % of a level 45 Mage (<= 70 %), 71 % of a level 43 Mage",
			},
		},
		["Bosses:byId.morvane.summons[1].level"] = {
			{
				session = "S92",
				why = "44 -> 36 (C6): a party of 3 loses 88 % HP per member per wave (helpers without the group reduction like the server, Balance.summonHelpers; 223 % at 44, limit 110 %)",
			},
		},
		["Bosses:byId.morvane.summons[2].level"] = {
			{ session = "S92", why = "45 -> 37 (C6): 106 % per member for a party of 3 (239 % at 45, limit 110 %)" },
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Morvane P4): phase 2 = two Crypt Wardens (Elite skeleton guards) at two sarcophagi, no wave in phase 3",
			},
		},
		["Areas/Caves:byId.duskwood_den.levels[1]"] = {
			{ session = "S92", why = "24 -> 21 (D1): Elites on every level 21-45 (spawner levels 18/25 -> 25/25)" },
		},
		["Areas/duskwood:areas[duskwood_witchmarsh].lv[2]"] = {
			{ session = "S92", why = "42 -> 44 (D6): a second hunting ground on 43-44 (1 -> 2 areas)" },
		},
		["Monsters:byId.werewolf.levels.max"] = {
			{ session = "S92", why = "28 -> 31 (D1): the den's Elites cover 21-31" },
		},
		["Monsters:byId.blackBear.levels.max"] = {
			{ session = "S92", why = "27 -> 31 (D1): the den's Elites cover 21-31" },
		},
		["Monsters:byId.darkCultist.levels.max"] = {
			{ session = "S92", why = "37 -> 38 (D1): the barrow's Elites and Elite II cover 31-38" },
		},
		["Monsters:byId.ghoul.levels.max"] = {
			{ session = "S92", why = "33 -> 38 (D1): the barrow's Elites cover 31-38" },
		},
		["Monsters:byId.skeletonGuard.levels.max"] = {
			{ session = "S92", why = "41 -> 45 (D1): the crypt's Elites cover 38-45" },
		},
		["Monsters:byId.specter.levels.max"] = {
			{ session = "S92", why = "43 -> 45 (D1): the crypt's Elites cover 38-45" },
		},
		["Monsters:byId.necromancer.levels.min"] = {
			{ session = "S92", why = "39 -> 38 (D1): the crypt's Elite II covers 38-45" },
		},
		["Monsters:byId.marshWitch.levels.max"] = {
			{ session = "S92", why = "42 -> 44 (D6): the witch marsh holds 43-44 (second hunting ground)" },
		},
		["Monsters:byId.rotEnt.rewardMul"] = {
			{
				session = "S92",
				why = "new 1.25 (E1, E2): EXP/s 0.80 -> 1.00 x GENERIC at 30 (band 0.85-1.20; its armour is outside kindReward)",
			},
		},
		["Monsters:byId.swampTroll.rewardMul"] = {
			{ session = "S92", why = "new 1.1 (E2): EXP/s 0.86 -> 0.95 x GENERIC at 36 (band 0.85-1.20)" },
		},
		["Monsters:byId.skeletonGuard.rewardMul"] = {
			{ session = "S92", why = "new 1.1 (E2): EXP/s 0.87 -> 0.96 x GENERIC at 40 (armoured undead, S88)" },
		},
		["Monsters:byId.darkCultist.atkMul"] = {
			{
				session = "S92",
				why = "1 -> 0.8 (D3): the barrow's Elite pairs (q 0.5 from its seed) W 1.34 -> 1.06, M 1.44 -> 1.15 of HP per encounter; EXP/s 0.95 x GENERIC, Elite II trio 0.66-0.68",
			},
		},
		["Monsters:byId.ghoul.atkMul"] = {
			{
				session = "S92",
				why = "1 -> 0.8 (D3): the barrow's ghoul Elite pairs (q 0.5); EXP/s 0.98 x GENERIC, Elite II trio 0.62-0.64",
			},
		},
		["LevelCurves:elitePairChance.duskwood"] = {
			{
				session = "S92",
				why = "0.5 -> 0.3 (D3): pair share den 0.5 -> 0.25, crypt 0.6 -> 0.2 (the barrow's seed keeps 0.5)",
			},
		},
		["LevelCurves:dropFactor.duskwood"] = {
			{
				session = "S92",
				why = "1 -> 0.85 (H1): Uniques for the class per hour of grinding up to 4.5 -> 3.8 (band 2-4), Heroics 0.7-1.1 per hour of Elites",
			},
		},
		["LevelCurves:curves.expToNext[*"] = {
			{
				session = "S92",
				why = "anchor 45 1.0 -> 0.92 (F3): pace 20 -> 45 16.07 -> 14.45 h (11.9-16.1), h(44) 0.93 -> 0.86 (0.72-0.98); 46-69 x0.92-1.0 (S93)",
			},
		},
		["LevelCurves:curves.manaCost.Mage[*"] = {
			{
				session = "S92",
				why = "knots 25 / 30 / 40 (1.37 / 1.47 / 1.82), 45-100 unchanged (G2): T-SK4 destroyerExp 1.79 -> 2.06 at 25, 1.98 -> 2.09 at 40, arcanistBoss 1.77 -> 2.03 at 25",
			},
			{
				session = "S93",
				why = "knots 50 / 55 / 60 (2.0375 / 2.25 / 2.3204), 45-50 and 60-100 unchanged (G2): T-SK4 at 55 arcanistOverload 2.54 -> 2.62 (2.6-2.8), arcanistBoss 2.00 -> 2.06, destroyerExp 2.42 -> 2.50, destroyerBoss 2.29 -> 2.37",
			},
		},
		["LevelCurves:curves.heal[*"] = {
			{
				session = "S92",
				why = "knot 25 = 2.05, 45-100 unchanged (G2): T-SK5 of the dungeon Healer on the Defender 0.230 -> 0.254 at 25 (with the Heal knot)",
			},
		},
		["SkillCurves:knots.heal.healHp[5]"] = {
			{ session = "S92", why = "new, 16.89 pinned (rank 5 at 19 before S92)" },
			{
				session = "2026-12-15",
				why = "16.89 -> 18.9: drzewka 2.0 Kapłana, +12 % Leczenia jak para wartości (węzły leczenia starego pnia zniknęły); T-SK5 na 20 w paśmie",
			},
		},
		["SkillCurves:knots.heal.healHp[6]"] = {
			{ session = "S92", why = "new 17.9 (G2): rank 6 (L23) near rank 10; T-SK5 0.249 -> 0.269 at 30" },
			{
				session = "2026-12-15",
				why = "17.9 -> 20: drzewka 2.0 Kapłana, +12 % Leczenia jak para wartości (węzły leczenia starego pnia zniknęły); T-SK5 na 20 w paśmie",
			},
		},
		["SkillCurves:knots.heal.healMag[5]"] = {
			{ session = "S92", why = "new, 9.78 pinned (rank 5 at 19 before S92)" },
			{
				session = "2026-12-15",
				why = "9.78 -> 10.95: drzewka 2.0 Kapłana, +12 % Leczenia jak para wartości (węzły leczenia starego pnia zniknęły); T-SK5 na 20 w paśmie",
			},
		},
		["SkillCurves:knots.heal.healMag[6]"] = {
			{ session = "S92", why = "new 11.6 (G2): rank 6 (L23) with the heal knot of 25" },
			{
				session = "2026-12-15",
				why = "11.6 -> 13: drzewka 2.0 Kapłana, +12 % Leczenia jak para wartości (węzły leczenia starego pnia zniknęły); T-SK5 na 20 w paśmie",
			},
		},
		["Quests/Main:byId.werewolves.reward.exp"] = {
			{ session = "S92", why = "fraction 0.9 -> 1.7 (F2): h(21) / h(20) 1.89 -> 1.24 (<= 1.30)" },
			{ session = "S103", why = "S103: story budget, chapter II (share of TARGET.main of band 20-44 by weight)" },
		},
		["Quests/Main:byId.ruins.reward.exp"] = {
			{ session = "S92", why = "fraction 1 -> 1.4 (F2): h(24) / h(23) 1.32 -> 1.22" },
			{ session = "S103", why = "S103: story budget, chapter II (share of TARGET.main of band 20-44 by weight)" },
		},
		["Quests/Main:byId.ents.reward.exp"] = {
			{ session = "S92", why = "fraction 1 -> 1.1 (F2): h(27) / h(26) <= 1.19" },
			{ session = "S103", why = "S103: story budget, chapter II (share of TARGET.main of band 20-44 by weight)" },
		},
		["Quests/Main:byId.cult.reward.exp"] = {
			{ session = "S92", why = "fraction 1 -> 1.2 (F2, F3): pace 20 -> 45 15.3 -> 14.4 h with swamp and crypt" },
			{ session = "S103", why = "S103: story budget, chapter II (share of TARGET.main of band 20-44 by weight)" },
		},
		["Quests/Main:byId.swamp.reward.exp"] = {
			{ session = "S92", why = "fraction 1 -> 1.3 (F2, F3): h(33) / h(32) 1.15" },
			{ session = "S103", why = "S103: story budget, chapter II (share of TARGET.main of band 20-44 by weight)" },
		},
		["Quests/Main:byId.crypt.reward.exp"] = {
			{ session = "S92", why = "fraction 1 -> 1.6 (F3): h(44) 0.93 -> 0.86 (0.72-0.98), h(37) / h(36) 1.21" },
			{ session = "S103", why = "S103: story budget, chapter II (share of TARGET.main of band 20-44 by weight)" },
		},
		["Items/Backpacks:[backpack_100].buyPrice"] = {
			{ session = "S92", why = "80 000 -> 50 000 (I2): 11.4 -> 7.1 levels of income at 35 (band 3-8)" },
		},
		["Items/Backpacks:[backpack_100].price"] = { { session = "S92", why = "derived: buyPrice / 4" } },
		["Items/Materials:[cursed_bone]*"] = {
			{
				session = "S92",
				why = "new part (J1): the ghoul's and the marsh witch's, level 27, price 26 (between the claw and the ectoplasm)",
			},
		},
		["LootTables:byId.blackBear.materials*"] = { { session = "S92", why = "new part thick_hide (J1, SWIAT §2)" } },
		["LootTables:byId.bogSerpent.materials*"] = { { session = "S92", why = "new part toad_venom (J1, SWIAT §2)" } },
		["LootTables:byId.bloodBat.materials*"] = { { session = "S92", why = "new part crow_feather (J1, SWIAT §2)" } },
		["LootTables:byId.ghoul.materials*"] = { { session = "S92", why = "new part cursed_bone (J1, SWIAT §2)" } },
		["LootTables:byId.marshWitch.materials*"] = {
			{ session = "S92", why = "new part cursed_bone (J1, SWIAT §2)" },
		},
		["Recipes:byId.stone_map_perm.gold"] = {
			{
				session = "ALCH-1",
				why = "owner 2026-12-15: everlasting Map Stone 500k -> 200k, still a prestige item (150-200k)",
			},
		},
		["Recipes:byId.blessing_warrior_3.ingredients*"] = {
			{ session = "S92", why = "Rare blessing with a Dark Forest part (J2, LINE_INGREDIENT_RARE)" },
			{
				session = "ALCH-1",
				why = "audit P2: the herb of the tier's level, the Moonpetal (30) instead of the Firebloom",
			},
		},
		["Recipes:byId.blessing_hunter_3.ingredients*"] = {
			{ session = "S92", why = "Rare blessing with a Dark Forest part (J2, LINE_INGREDIENT_RARE)" },
			{
				session = "ALCH-1",
				why = "audit P2: the herb of the tier's level, the Moonpetal (30) instead of the Firebloom",
			},
		},
		["Recipes:byId.blessing_sage_3.ingredients*"] = {
			{ session = "S92", why = "Rare blessing with a Dark Forest part (J2, LINE_INGREDIENT_RARE)" },
			{
				session = "ALCH-1",
				why = "audit P2: the herb of the tier's level, the Moonpetal (30) instead of the Firebloom",
			},
		},
		["Recipes:byId.blessing_guardian_3.ingredients*"] = {
			{ session = "S92", why = "Rare blessing with a Dark Forest part (J2, LINE_INGREDIENT_RARE)" },
			{
				session = "ALCH-1",
				why = "audit P2: the herb of the tier's level, the Moonpetal (30) instead of the Firebloom",
			},
		},
		["Recipes:byId.blessing_fortune_3.ingredients*"] = {
			{ session = "S92", why = "Rare blessing with a Dark Forest part (J2, LINE_INGREDIENT_RARE)" },
			{
				session = "ALCH-1",
				why = "audit P2: the herb of the tier's level, the Moonpetal (30) instead of the Firebloom",
			},
		},
		-- S93: the Scorched Wastes 45-70 and Azgor (docs/archiwum/sesje/S93.md, docs/SESJE.md S93; the R.ashen.* rows of
		-- tests/Balance.luau targetsS93 and targetsRegion)
		["Bosses:byId.azgor.hpMul"] = {
			{
				session = "S93",
				why = "new 1.25 (C2): 3 / 4 / 5 players L69 4.9 / 5.2 / 5.1 min, with nodes 4.4 / 4.6 / 4.6 (band 4-6; 4.4-4.7 / 3.9-4.1 with nodes at 1.0 after the waves 58 / 59)",
			},
		},
		["Bosses:byId.azgor.atkMul"] = {
			{
				session = "S93",
				why = "1.25 -> 0.36 (C2): basic hit 35 % -> 10 % of a level 70 Mage (7-12 %), S32 tank 816 -> 235 %/min before the attack lifts",
			},
		},
		["Bosses:byId.azgor.speed"] = {
			{
				session = "S93",
				why = "0.9 -> 1.35 (C6): more basic hits on the tank within the S32 tank <= 350 %/min (346 %); counters of S88 swordplay at 45 (guardian.loner 0.041)",
			},
		},
		["Bosses:byId.azgor.attacks[fireWave].damage"] = {
			{
				session = "S93",
				why = "2.4 -> 5.2 (C2): ~52 % of a level 70 Mage per wave after atkMul 0.36, below the inferno",
			},
		},
		["Bosses:byId.azgor.attacks[flameCleave].damage"] = {
			{
				session = "S93",
				why = "2.2 -> 3 (C2, C6): 3 x the basic hit on the tank; S32 tank 346 %/min with speed 1.35 (<= 350 %)",
			},
		},
		["Bosses:byId.azgor.attacks[meteor].damage"] = {
			{ session = "S93", why = "2.6 -> 4 (C4 a): one meteor ~40 % of a level 70 Mage (x randomMax), dodgeable" },
		},
		["Bosses:byId.azgor.attacks[meteor].cooldown"] = {
			{
				session = "S93",
				why = "10 -> 18 (C4 a): meteor per minute 258 % (3f935c1) / 215 % (S92 data) -> 54 % of a level 70 Mage (<= 60 %); G11 phase 3 0.81",
			},
		},
		["Bosses:byId.azgor.attacks[inferno].damage"] = {
			{
				session = "S93",
				why = "3.4 -> 6.6 (C2): the biggest hit 66 % of a level 70 Mage (<= 70 %), 68 % of a level 68 Mage (< 100 %); G11 phase 3 0.65",
			},
		},
		["Bosses:byId.azgor.summons[1].level"] = {
			{
				session = "S93",
				why = "69 -> 58 (C7): a party of 3 loses 85 % HP per member per wave (helpers without the group reduction like the server; 263 % at 69, limit 110 %)",
			},
		},
		["Bosses:byId.azgor.summons[2].level"] = {
			{ session = "S93", why = "70 -> 59 (C7): 98 % per member for a party of 3 (275 % at 70, limit 110 %)" },
		},
		["BossTuning:hazards.azgor.lava"] = {
			{
				session = "S93",
				why = "0.7 -> 2.2 (C2): one lava tick 6.5 % -> 20 % of a level 70 Mage after atkMul 0.36 (15-25 %)",
			},
		},
		["Areas/Caves:byId.ashen_mine.levels[1]"] = {
			{
				session = "S93",
				why = "49 -> 46 (D1): Elites and Elite II of the mine from 46 (ilvl 46-48 dropped by Elites)",
			},
		},
		["Areas/ashen:areas[ashen_ashroad].lv[2]"] = {
			{ session = "S93", why = "67 -> 69 (D2): a second hunting ground on 68-69 (1 -> 2 areas)" },
		},
		["Monsters:byId.ashOrc.levels.min"] = {
			{ session = "S93", why = "48 -> 46 (D1): the mine's Elites and Elite II from 46" },
		},
		["Monsters:byId.wyvern.levels.min"] = {
			{ session = "S93", why = "58 -> 56 (D1): the lair's Elite and Elite II from 56" },
		},
		["Monsters:byId.renegadeDwarf.levels.max"] = {
			{ session = "S93", why = "65 -> 70 (D1): the Deepforge's Elites up to 70 (ilvl 69-70)" },
		},
		["Monsters:byId.magmaGolem.levels.max"] = {
			{ session = "S93", why = "68 -> 70 (D1): the Deepforge's Elites up to 70" },
		},
		["Monsters:byId.flameSmith.levels.min"] = {
			{ session = "S93", why = "64 -> 63 (D1): the Deepforge's Elite II over the whole cave (63-70)" },
		},
		["Monsters:byId.basilisk.levels.max"] = {
			{ session = "S93", why = "67 -> 69 (D2): the basilisks of the Ash Road hold 68-69" },
		},
		["Monsters:byId.ashOrc.atkMul"] = {
			{
				session = "S93",
				why = "1.1 -> 0.95 (D3): the mine's Elite pairs (q 0.25) W 1.58 -> 1.06, M 1.63 -> 1.10 of HP per encounter; Elite II trio 0.95 -> 0.80-0.83",
			},
		},
		["Monsters:byId.ashOrc.rewardMul"] = {
			{
				session = "S93",
				why = "new 1.15 (E1): EXP/s 0.88 -> 0.98 x GENERIC at 51 after atkMul 0.95 (armoured orc, S88)",
			},
		},
		["Monsters:byId.fireGolem.rewardMul"] = {
			{ session = "S93", why = "new 1.45 (E1): EXP/s 0.70 -> 1.01 x GENERIC at 56 (golem armour x2.0, S88)" },
		},
		["Monsters:byId.magmaGolem.rewardMul"] = {
			{ session = "S93", why = "new 1.45 (E1): EXP/s 0.69 -> 0.99 x GENERIC at 66 (golem armour x2.0, S88)" },
		},
		["Monsters:byId.fireImp.atkMul"] = {
			{
				session = "S93",
				why = "1 -> 0.9 (E2): caster HP per EXP 1.21 -> 1.13 of the region mean (<= 1.25) after the orc's cut; EXP/s 1.03",
			},
		},
		["LevelCurves:elitePairChance.ashen"] = {
			{
				session = "S93",
				why = "0.5 -> 0.25 (D4): pair share mine 0.5 -> 0.25, lair 0.25 -> 0, Deepforge 0.6 -> 0 (encounters W <= 1.07, M <= 1.10)",
			},
		},
		["LevelCurves:dropFactor.ashen"] = {
			{
				session = "S93",
				why = "1 -> 0.9 (H1): Uniques for the class per hour of grinding up to 4.17 -> 3.68 (band 2-4), Heroics 0.77-0.97 per hour of Elites",
			},
		},
		["Items/Backpacks:[backpack_130].buyPrice"] = {
			{ session = "S93", why = "200 000 -> 76 000 (I3): 13.2 -> 5.0 levels of income at 50 (band 3-8)" },
		},
		["Items/Backpacks:[backpack_130].price"] = { { session = "S93", why = "derived: buyPrice / 4" } },
		["Items/Consumables:[potion_hp_4].buyPrice"] = {
			{
				session = "S93",
				why = "900 -> 700 (I2): gold per HP 0.225 -> 0.175 (Large 0.167 <= Great <= Mighty 0.30); chain potions 0.36-1.0 -> 0.28-0.82 of income",
			},
		},
		["Items/Consumables:[potion_mana_4].buyPrice"] = { { session = "S93", why = "PRICES[4] shared with HP (I2)" } },
		["Items/Consumables:[potion_energy_4].buyPrice"] = {
			{ session = "S93", why = "PRICES[4] shared with HP (I2)" },
		},
		["Items/Consumables:[potion_hp_4].price"] = { { session = "S93", why = "derived: buyPrice / 4" } },
		["Items/Consumables:[potion_mana_4].price"] = { { session = "S93", why = "derived: buyPrice / 4" } },
		["Items/Consumables:[potion_energy_4].price"] = { { session = "S93", why = "derived: buyPrice / 4" } },
		["Recipes:byId.elixir_resFire.level"] = {
			{
				session = "S93",
				why = "30 -> 45 (J3, ELIXIR_LEVEL): the fire elixir with its scale (salamanders from 45); the only intended change below 46",
			},
		},
		["LootTables:byId.wasteHyena.materials*"] = { { session = "S93", why = "new part thick_hide (J1, SWIAT §2)" } },
		["LootTables:byId.ashVulture.materials*"] = {
			{ session = "S93", why = "new part crow_feather (J1, SWIAT §2)" },
		},
		["LootTables:byId.fireImp.materials*"] = { { session = "S93", why = "new part magma_shard (J1, SWIAT §2)" } },
		["LootTables:byId.basilisk.materials*"] = { { session = "S93", why = "new part toad_venom (J1, SWIAT §2)" } },
		["LootTables:byId.desertMummy.materials*"] = {
			{ session = "S93", why = "new part cursed_bone (J1, SWIAT §2)" },
		},
		["Recipes:byId.blessing_warrior_4.ingredients*"] = {
			{
				session = "S93",
				why = "Epic blessing with a Scorched Wastes part (J2, LINE_INGREDIENT_EPIC: magma_shard)",
			},
			{
				session = "ALCH-1",
				why = "audit P2: the herb of the tier's level, the Firebloom (45) instead of the Frostleaf",
			},
		},
		["Recipes:byId.blessing_hunter_4.ingredients*"] = {
			{ session = "S93", why = "Epic blessing with a region part (J2, LINE_INGREDIENT_EPIC: toad_venom)" },
			{
				session = "ALCH-1",
				why = "audit P2: the herb of the tier's level, the Firebloom (45) instead of the Frostleaf",
			},
		},
		["Recipes:byId.blessing_sage_4.ingredients*"] = {
			{ session = "S93", why = "Epic blessing with a region part (J2, LINE_INGREDIENT_EPIC: cursed_bone)" },
			{
				session = "ALCH-1",
				why = "audit P2: the herb of the tier's level, the Firebloom (45) instead of the Frostleaf",
			},
		},
		["Recipes:byId.blessing_guardian_4.ingredients*"] = {
			{ session = "S93", why = "Epic blessing with a region part (J2, LINE_INGREDIENT_EPIC: thick_hide)" },
			{
				session = "ALCH-1",
				why = "audit P2: the herb of the tier's level, the Firebloom (45) instead of the Frostleaf",
			},
		},
		["Recipes:byId.blessing_fortune_4.ingredients*"] = {
			{ session = "S93", why = "Epic blessing with a region part (J2, LINE_INGREDIENT_EPIC: crow_feather)" },
			{
				session = "ALCH-1",
				why = "audit P2: the herb of the tier's level, the Firebloom (45) instead of the Frostleaf",
			},
		},
		-- S94: the Frost Peaks 70-100, Vaelgrath and the endgame (docs/archiwum/sesje/S94.md; docs/SESJE.md S94)
		["Bosses:byId.vaelgrath.atkMul"] = {
			{
				session = "S94",
				why = "C2: 1.3 -> 0.38: basic hit 33 % -> 9.7 % of a level 100 Mage's HP (target 7-12 %, like Grimrok, Morvane, Azgor)",
			},
		},
		["Bosses:byId.vaelgrath.hpMul"] = {
			{
				session = "S94",
				why = "C2: new 1.3: 3-5 players of level 99 need 4.8-5.1 min (with nodes 4.2-4.5) with waves and flight (target 4-6)",
			},
		},
		["Bosses:byId.vaelgrath.attacks[frostBreath].damage"] = {
			{
				session = "S94",
				why = "C2: 2.6 -> 3.6 after atkMul 0.38: specials stronger than the basic hit, S32 tank 3.45 HP / min (<= 3.5)",
			},
		},
		["Bosses:byId.vaelgrath.attacks[wingBuffet].damage"] = {
			{ session = "S94", why = "C2: 2.2 -> 3.7 after atkMul 0.38 (draft direction 4.3 at atkMul 0.33)" },
		},
		["Bosses:byId.vaelgrath.attacks[tailSwipe].damage"] = {
			{ session = "S94", why = "C2: 2.4 -> 4.1 after atkMul 0.38 (draft direction 4.7 at atkMul 0.33)" },
		},
		["Bosses:byId.vaelgrath.attacks[blizzard].damage"] = {
			{
				session = "S94",
				why = "C3 (variant a, as the meteor in S93): 2.6 -> 4.4, blizzard 34 % of a level 100 Mage's HP per minute (<= 60 %)",
			},
		},
		["Bosses:byId.vaelgrath.attacks[glacialRing].damage"] = {
			{
				session = "S94",
				why = "C2: 3.6 -> 6.2: biggest hit 65 % of a level 100 Mage (<= 70 %), 67 % of a level 98 Mage (< 100 %)",
			},
		},
		["Bosses:byId.vaelgrath.summons[1].level"] = {
			{
				session = "S94",
				why = "C7: shield wave 99 -> 86: a party of 3 loses 95 % HP per member per wave (<= 110 %; 290 % at 99)",
			},
		},
		["Bosses:byId.vaelgrath.summons[2].level"] = {
			{ session = "S94", why = "C7: shield wave 100 -> 87 (boss level - 14 / - 13, like Azgor's 58 / 59)" },
		},
		["BossTuning:hazards.vaelgrath.freezingStorm"] = {
			{
				session = "S94",
				why = "C4: 1.4 -> 3.9: one storm tick 38 % of a level 100 Mage's HP after atkMul 0.38 (30-45 %)",
			},
		},
		["LootTables:bosses.vaelgrath.mythicChance"] = {
			{
				session = "S94",
				why = "D2 (plan 8.4): own 0.003 instead of BOSS_ROLL 0.01: ~77 kills to a Mythic against Grimrok's 50 (x1.54, band 1.4-1.6)",
			},
		},
		["Areas/Caves:byId.frostpeak_grotto.levels[1]"] = {
			{ session = "S94", why = "E1: the Ice Grotto 74 -> 71 (Elites and Elite II from 71, item levels 71-73)" },
		},
		["Maps:byId.frostpeak_grotto.minLevel"] = { { session = "S94", why = "E1: the Ice Grotto's map from 71" } },
		["Areas/frostpeak:areas[frostpeak_slopes].lv[1]"] = {
			{ session = "S94", why = "E2: the Yeti Slopes 74 -> 71 (a second hunting ground on 71-73)" },
		},
		["Areas/frostpeak:areas[frostpeak_icewatch].lv[2]"] = {
			{
				session = "S94",
				why = "E2: the Icewatch 95 -> 100 (a second hunting ground on 96-100, the Frozen Knight to 100)",
			},
		},
		["Monsters:byId.yeti.levels.min"] = {
			{ session = "S94", why = "E1: yeti 74 -> 71 (Grotto and Slopes from 71)" },
		},
		["Monsters:byId.frozenKnight.levels.min"] = {
			{ session = "S94", why = "E1: Frozen Knight 88 -> 83 (Elite and Elite II of the Frozen Hold from 83)" },
		},
		["Monsters:byId.frozenKnight.levels.max"] = {
			{ session = "S94", why = "E2: Frozen Knight 95 -> 100 (Icewatch to 100)" },
		},
		["Monsters:byId.youngFrostDragon.levels.min"] = {
			{ session = "S94", why = "E1: young frost dragon 93 -> 92 (the Glacier Heart's Elite II from 92)" },
		},
		["Monsters:byId.yeti.hpMul"] = {
			{
				session = "S94",
				why = "E3: 1.4 -> 1.25: Elite yeti for the Warrior 38 -> 34 s (20-36 s), Mage 102 -> 88 % HP",
			},
		},
		["Monsters:byId.yeti.atkMul"] = {
			{
				session = "S94",
				why = "E4: 1.1 -> 1.05: the Mage's Elite encounter in the Grotto 1.26 -> 1.20 (<= 1.25)",
			},
		},
		["Monsters:byId.frostGiant.hpMul"] = {
			{
				session = "S94",
				why = "E3: 1.8 -> 1.3: Elite frost giant for the Warrior 48.8 -> 35.2 s (20-36 s); EXP/s 0.83 -> 0.90",
			},
		},
		["Monsters:byId.frostGiant.rewardMul"] = {
			{ session = "S94", why = "F1: new 1.1: EXP/s 0.90 -> 0.99 of GENERIC (0.85-1.20)" },
		},
		["Monsters:byId.crystalGuardian.hpMul"] = {
			{
				session = "S94",
				why = "E3: 1.7 -> 1.15: Elite crystal guardian (armour x2.0, S88) for the Warrior 54.6 -> 36.9 s; Elite II trio 0.63-0.65",
			},
		},
		["Monsters:byId.crystalGuardian.rewardMul"] = {
			{ session = "S94", why = "F1: new 1.3: EXP/s 0.77 -> 1.00 of GENERIC (0.85-1.20)" },
		},
		["Monsters:byId.youngFrostDragon.hpMul"] = {
			{
				session = "S94",
				why = "E3, E5: 1.5 -> 1.2: Elite HP lost 114-128 % -> 76-87 %, Elite II trio 1.23-1.27 -> 0.83-0.86",
			},
		},
		["Monsters:byId.youngFrostDragon.atkMul"] = {
			{
				session = "S94",
				why = "E3, E5: 1.25 -> 1.05 (with hpMul 1.2): Elite II duo 1.87-1.93 -> 1.26-1.30 (<= 1.50)",
			},
		},
		["Monsters:byId.youngFrostDragon.rewardMul"] = {
			{ session = "S94", why = "F1: new 1.1: EXP/s 0.90 -> 0.99 of GENERIC after the shorter fight" },
		},
		["Monsters:byId.frozenKnight.rewardMul"] = {
			{ session = "S94", why = "F1: new 1.15: the armoured undead (S88) EXP/s 0.84 -> 0.96 of GENERIC" },
		},
		["Monsters:byId.frostWyrm.rewardMul"] = {
			{ session = "S94", why = "F1: new 1.1: the scaled dragon (S88) EXP/s 0.87 -> 0.96 of GENERIC" },
		},
		["Monsters:byId.iceMammoth.rewardMul"] = {
			{ session = "S94", why = "F1: new 1.1: EXP/s 0.88 -> 0.96 of GENERIC" },
		},
		["LevelCurves:elitePairChance.frostpeak"] = {
			{
				session = "S94",
				why = "E4: 0.5 -> 0.12: one pair group per cave on the real spawners (q 0.25 / 0.25 / 0.20); encounter W <= 1.05, M <= 1.20",
			},
		},
		["LevelCurves:dropFactor.frostpeak"] = {
			{
				session = "S94",
				why = "I1: 1 -> 0.9: Uniques for the class 4.03-4.19 -> 3.63-3.77 per hour on 70-80 (2-4)",
			},
		},
		["Items/Consumables:[potion_hp_5].buyPrice"] = {
			{
				session = "S94",
				why = "J2: 3000 -> 1800 (0.18 gold per HP, just above the Great's 0.175): chain potions 71-99 max 1.40 -> 1.04 of income",
			},
		},
		["Items/Consumables:[potion_mana_5].buyPrice"] = { { session = "S94", why = "PRICES[5] shared with HP (J2)" } },
		["Items/Consumables:[potion_energy_5].buyPrice"] = {
			{ session = "S94", why = "PRICES[5] shared with HP (J2)" },
		},
		["Items/Consumables:[potion_hp_5].price"] = { { session = "S94", why = "derived: buyPrice / 4" } },
		["Items/Consumables:[potion_mana_5].price"] = { { session = "S94", why = "derived: buyPrice / 4" } },
		["Items/Consumables:[potion_energy_5].price"] = { { session = "S94", why = "derived: buyPrice / 4" } },
		["Items/Backpacks:[backpack_160].buyPrice"] = {
			{
				session = "S94",
				why = "J3: 500 000 -> 185 000: 21.7 -> 8.0 levels of income at 65 (5-12); from 65 (rule 6)",
			},
		},
		["Items/Backpacks:[backpack_200].buyPrice"] = {
			{ session = "S94", why = "J3: 1 200 000 -> 285 000: 33.8 -> 8.0 levels of income at 80 (5-12)" },
		},
		["Items/Backpacks:[backpack_160].price"] = { { session = "S94", why = "derived: buyPrice / 4" } },
		["Items/Backpacks:[backpack_200].price"] = { { session = "S94", why = "derived: buyPrice / 4" } },
		["Shops:byId.blacksmith.entries[1]*"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: no NPC sells ore (mined or bought from players); the smith and the merchant keep the essence dust and their tools",
			},
		},
		["Shops:byId.blacksmith.entries[2]*"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: no NPC sells ore (mined or bought from players); the smith and the merchant keep the essence dust and their tools",
			},
		},
		["Shops:byId.blacksmith.entries[3]*"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: no NPC sells ore (mined or bought from players); the smith and the merchant keep the essence dust and their tools",
			},
		},
		["Shops:byId.blacksmith.entries[4]*"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: no NPC sells ore (mined or bought from players); the smith and the merchant keep the essence dust and their tools",
			},
		},
		["Shops:byId.merchant.entries*"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: no NPC sells ore (mined or bought from players); the smith and the merchant keep the essence dust and their tools",
			},
		},
		["Shops:byId.blacksmith.entries[5]*"] = {
			{ session = "S94", why = "J4: mithril ore at the smith, 320 (~4 x Materials 80) from 70" },
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: no NPC sells ore (mined or bought from players); the smith and the merchant keep the essence dust and their tools",
			},
		},
		["Shops:byId.blacksmith.entries[6]*"] = {
			{ session = "S94", why = "J4: adamantite ore at the smith, 640 (~4 x Materials 160) from 90" },
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: no NPC sells ore (mined or bought from players); the smith and the merchant keep the essence dust and their tools",
			},
		},
		["Recipes:byId.elixir_resIce.level"] = {
			{
				session = "S94",
				why = "K3: 30 -> 70 (ELIXIR_LEVEL): the ice elixir with its yeti fur (Frost Peaks from 70); the only intended change below 71",
			},
		},
		["LootTables:byId.snowLeopard.materials*"] = {
			{ session = "S94", why = "K1: new part thick_hide (SWIAT §2)" },
		},
		["LootTables:byId.peakHarpy.materials*"] = {
			{ session = "S94", why = "K1: new part crow_feather (SWIAT §2)" },
		},
		["LootTables:byId.iceMammoth.materials*"] = { { session = "S94", why = "K1: new part yeti_fur (SWIAT §2)" } },
		["LootTables:byId.frozenKnight.materials*"] = {
			{ session = "S94", why = "K1: new part cursed_bone (SWIAT §2)" },
		},
		["LootTables:byId.frostWyrm.materials*"] = { { session = "S94", why = "K1: new part frost_scale (SWIAT §2)" } },
		["Crafting:byId.*"] = {
			{
				session = "S94",
				why = "K2: chest pieces, gloves and boots of tiers 75-85 take 2 yeti fur, of 90-100 2 frost scale (first use of the scale)",
			},
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: crafting makes Unique and Heroic items (no more Common copies of the vendors' goods) from the tier's ore, the region's monster part of the slot group and Elite essence (Unique: shards, Heroic: 2.5x the ore and parts + crystals); gold = the item's value x craftMul",
			},
		},
		["Recipes:byId.stone_*"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: the alchemist brews the everlasting stones (very expensive: 30-350k gold, 40-60 ore, herbs, shards / crystals / a Legend Core, 2-6 h) instead of the cheap Map and dungeon stones the Portal Master sells for gold",
			},
		},
		["Recipes:list*"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: the alchemist brews the everlasting stones (very expensive: 30-350k gold, 40-60 ore, herbs, shards / crystals / a Legend Core, 2-6 h) instead of the cheap Map and dungeon stones the Portal Master sells for gold",
			},
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): 14 teleport stones -> 4; the dungeon stones are a place of the Stone of Travel (stone_map), old copies renamed 1:1 (Logic/StoneRenames), rewards give stone_map in the same count",
			},
		},
		["Recipes:dungeons*"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: the alchemist brews the everlasting stones (very expensive: 30-350k gold, 40-60 ore, herbs, shards / crystals / a Legend Core, 2-6 h) instead of the cheap Map and dungeon stones the Portal Master sells for gold",
			},
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): 14 teleport stones -> 4; the dungeon stones are a place of the Stone of Travel (stone_map), old copies renamed 1:1 (Logic/StoneRenames), rewards give stone_map in the same count; the dungeon recipe table is gone",
			},
		},
		-- ALCH-1 (alchemia wariant B, owner 2026-12-15): three alchemists (Ysolde, Fabian, Orvel), new recipes and items
		["Blessings:OIL*"] = {
			{
				session = "ALCH-1",
				why = "new: weapon oils (Fabian), +6 % damage against one monster family for 30 min real time like a blessing, one per family from the family's level (animal 15, beast 25, humanoid 30, undead 35, elemental 50, dragon 70); about one vs_ affix line",
			},
		},
		["Items/Consumables:[oil_*"] = {
			{
				session = "ALCH-1",
				why = "new: the six weapon oils (Blessings.OILS), bound, never sold, level = the family's",
			},
		},
		["Items/Consumables:[herbal_*"] = {
			{
				session = "ALCH-1",
				why = "new: Fabian's herbal draughts, Large / Great / Mighty HP, mana and energy: the ordinary potion's level and sell price, +15 % restored, bound, not in any shop",
			},
		},
		["Recipes:byId.herbal_*"] = {
			{
				session = "ALCH-1",
				why = "new: herbal draughts in batches of 20 for the healer's price of 20 ordinary potions + 6 herbs of the potion's level, 10 min (the gain is for gathering, not a discount)",
			},
		},
		["Recipes:byId.oil_*"] = {
			{
				session = "ALCH-1",
				why = "new: weapon oils: 4 herbs of the family's region + 2-3 parts its monsters drop + 50 gold x level, 10 min",
			},
		},
		["Recipes:byId.exchange_*"] = {
			{
				session = "ALCH-1",
				why = "new: Orvel's rare material exchange, 3 of a higher region's rare for 1 of a lower one's (never up, never into the frost core, star metal or a Legend Core), 100 gold x the source's level, 10 min",
			},
		},
		["Recipes:byId.blessing_*"] = {
			{
				session = "ALCH-1",
				why = "audit P7: Blessing V from level 85 (7 Frostleaf, a frost core, a Legend Core, 15 000 gold, 30 min); audit P2: herbs of the tier's level (II Meadowsweet, III Moonpetal, IV Firebloom), sage's line part the goblin ear (13) instead of the Moonpetal (30)",
			},
		},
		["Recipes:byId.scroll_protection*"] = {
			{
				session = "ALCH-1",
				why = "audit P2/P6: the Scroll of Protection (level 20) takes the Nightshade (20) instead of the Moonpetal (30), moved to Orvel's 'Inne' tab",
			},
		},
		["Recipes:ORDER_SIZES*"] = {
			{
				session = "ALCH-1",
				why = "audit P3: an order of 1, 3 or 5 takes one queue place, its cost, time and result x n (not the everlasting stones)",
			},
		},
		["Skills/Mage:[meteorStorm].breakpoints[10].a.add.radius"] = {
			{
				session = "S94",
				why = "4 -> -5: H4 R4: a wider storm spread the impacts (-0.04); a tighter one gives 0.21 at 84-100 (10B 0.18)",
			},
		},
		-- S95 (DESIGN-15 §1): the class vendors replace the shared weaponsmith (whole shops moved at once)
		["Shops:byId.weaponsmith*"] = {
			{
				session = "S95",
				why = "removed: the weaponsmith's weapons and off-hands moved to the four class vendors (same items, levels and prices)",
			},
		},
		["Shops:byId.vendor_warrior*"] = {
			{
				session = "S95",
				why = "new class vendor: weapons and off-hands moved from the weaponsmith (same items, levels, value x buyMul); heavy armour new in a shop, Common as the smith's recipe, price value x buyMul >= the recipe's gold (I2)",
			},
		},
		["Shops:byId.vendor_cleric*"] = {
			{
				session = "S95",
				why = "new class vendor: weapons and off-hands moved from the weaponsmith (same items, levels, value x buyMul); heavy armour and robes new in a shop, Common as the smith's recipe, price >= the recipe's gold (I2)",
			},
		},
		["Shops:byId.vendor_hunter*"] = {
			{
				session = "S95",
				why = "new class vendor: weapons and off-hands moved from the weaponsmith (same items, levels, value x buyMul); medium armour new in a shop, Common as the smith's recipe, price value x buyMul >= the recipe's gold (I2)",
			},
		},
		["Shops:byId.vendor_mage*"] = {
			{
				session = "S95",
				why = "new class vendor: weapons (every element) and off-hands moved from the weaponsmith (same items, levels, value x buyMul); light armour (robes) new in a shop, Common as the smith's recipe, price >= the recipe's gold (I2)",
			},
		},
		["Shops:byId.fence*"] = { { session = "S95", why = "the dealer: buys and sells back only (no entries)" } },
		-- S96 (DESIGN-15 §2): mounts 1 (the stablemaster's horse, riding, combat and place rules)
		["Config:Mount*"] = {
			{
				session = "S96",
				why = "new table: a mount from level 20, walk speed x1.6 -> x2.0 over mount levels 1-10 (DESIGN-15 §2), mounting 1.5 s (1.0 s from mount level 5), 2.5 studs of movement break it",
			},
			{
				session = "S156",
				why = "owner: horses too slow next to the sprint (x1.35): riding speed x1.6 -> x2.0 at mount level 1, x2.0 -> x2.6 at level 10",
			},
			{
				session = "2026-12-15",
				why = "owner 'calmer' tier variant: 5 mount levels, tier t from x2.0 + 0.15 (t - 1) to the next tier's start, best x2.75; mounting 1.0 s from level 3; gear moveSpeed x0.5 in the saddle (max +15%)",
			},
		},
		["Mounts:*"] = {
			{
				session = "S96",
				why = "new module: the stablemaster's bay horse starts at mount level 1 (x1.6 walk speed, DESIGN-15 §2)",
			},
			{
				session = "2026-12-15",
				why = "mount tiers: the horse = tier 1 (x2.0 -> x2.15 over 5 levels)",
			},
		},
		["Quests/Side:byArc.stable*"] = {
			{
				session = "S96",
				why = "new stable arc 21-22 (taken from 20 through minLevel, 1-20 untouched): 0.1 of a level's EXP per quest (the mount is the reward; S98 budgets the arc), gold as side quests (gold(level)), 3 harness pieces at 40%, 6 bears, a 3 s use, reach the stable within 14 studs",
			},
		},
		["Quests/Side:STABLE_MIN"] = {
			{ session = "S96", why = "the stable arc is offered from level 20 (= Config.Mount.minLevel)" },
		},
		-- S106 (docs/DESIGN-15.md §3.4): the Duskwood side arcs; EXP from the band budget (TARGET.side of 20-44 by
		-- expToNext x weight, the stable arc fixed and counted), gold(level) x GOLD_FROM_20, 3-4 quests per arc
		["Quests/Side:byArc.lanterns*"] = {
			{
				session = "S106",
				why = "S106: Duskwood side arc lanterns: the Dusk Lanterns 20-24 (Wanda; Werewolf Thicket, Wolfden Hollow); kills 6-10, drops 5-6 at 0.35-0.4, uses 2-3 s, Elites in the arc's cave",
			},
		},
		["Quests/Side:byArc.apiary*"] = {
			{
				session = "S106",
				why = "S106: Duskwood side arc apiary: the Ravine Hives 22-27 (Maciej; Bear Hollow, Wolfden Hollow); kills 6-10, drops 5-6 at 0.35-0.4, uses 2-3 s, Elites in the arc's cave",
			},
		},
		["Quests/Side:byArc.cemetery*"] = {
			{
				session = "S106",
				why = "S106: Duskwood side arc cemetery: the Nameless 24-29 (Bogumił; Haunted Ruins); kills 6-10, drops 5-6 at 0.35-0.4, uses 2-3 s, Elites in the arc's cave",
			},
		},
		["Quests/Side:byArc.rot*"] = {
			{
				session = "S106",
				why = "S106: Duskwood side arc rot: the Cold Rot 27-31 (Dobrawa; Forest Heart); kills 6-10, drops 5-6 at 0.35-0.4, uses 2-3 s, Elites in the arc's cave",
			},
		},
		["Quests/Side:byArc.waymarks*"] = {
			{
				session = "S106",
				why = "S106: Duskwood side arc waymarks: False Waymarks 30-34 (Zbyszko; Misty Crossroads, Cultist Village); kills 6-10, drops 5-6 at 0.35-0.4, uses 2-3 s, Elites in the arc's cave",
			},
		},
		["Quests/Side:byArc.ferry*"] = {
			{
				session = "S106",
				why = "S106: Duskwood side arc ferry: the Swamp Toll 34-38 (Ołdrzych; Troll Swamp); kills 6-10, drops 5-6 at 0.35-0.4, uses 2-3 s, Elites in the arc's cave",
			},
		},
		["Quests/Side:byArc.charms*"] = {
			{
				session = "S106",
				why = "S106: Duskwood side arc charms: Hexes of the Marsh 37-40 (Kalina; Witch Marsh); kills 6-10, drops 5-6 at 0.35-0.4, uses 2-3 s, Elites in the arc's cave",
			},
		},
		["Quests/Side:byArc.masons*"] = {
			{
				session = "S106",
				why = "S106: Duskwood side arc masons: the Stonemason's Apprentice 41-44 (Wojsław; Blood Cliffs, Crypt of the Forgotten); kills 6-10, drops 5-6 at 0.35-0.4, uses 2-3 s, Elites in the arc's cave",
			},
		},
		-- S107 (docs/DESIGN-15.md §3.4): the Ashen side arcs; EXP from the band budget (TARGET.side of 45-69 by
		-- expToNext x weight, S106 settleBands), gold(level) x GOLD_FROM_20, 2-4 quests per arc
		["Quests/Side:byArc.ashSalamanders*"] = {
			{
				session = "S107",
				why = "S107: Ashen side arc ashSalamanders: Fire in the Cracks 45-48 (Kesra, Ysolde; Salamander Flats); kills 12, drops 6 at 0.5, a delivery, uses 2-3 s; EXP from the 45-69 band's side budget (S106 settleBands, BAND_SCALE[45]), gold half of the story's x GOLD_FROM_20",
			},
		},
		["Quests/Side:byArc.ashOasis*"] = {
			{
				session = "S107",
				why = "S107: Ashen side arc ashOasis: the Last Water 46-49 (Orren, Wacław; Dead Oasis); kills 8, drops 5 at 0.4, a delivery, an escort, uses 2-3 s; EXP from the 45-69 band's side budget (S106 settleBands, BAND_SCALE[45]), gold half of the story's x GOLD_FROM_20",
			},
		},
		["Quests/Side:byArc.ashSpring*"] = {
			{
				session = "S107",
				why = "S107: Ashen side arc ashSpring: Blood and Ash 50-53 (Ghasha after warcampCages; Hot Spring, Ash Orc Warcamp); kills 8-10, gathers 4, uses 3 s; EXP from the 45-69 band's side budget (S106 settleBands, BAND_SCALE[45]), gold half of the story's x GOLD_FROM_20",
			},
		},
		["Quests/Side:byArc.ashProspector*"] = {
			{
				session = "S107",
				why = "S107: Ashen side arc ashProspector: Silver and Mithril 50-56 (Dragan, Dorgan; Ash Orc Warcamp, Abandoned Mine, Golem Fields); kills 8-10, drops 3 at 0.5 (Elites in the mine), gathers 4-6, uses 2-3 s; EXP from the 45-69 band's side budget (S106 settleBands, BAND_SCALE[45]), gold half of the story's x GOLD_FROM_20",
			},
		},
		["Quests/Side:byArc.ashRuins*"] = {
			{
				session = "S107",
				why = "S107: Ashen side arc ashRuins: Names of the Dead 57-61 (Kaspar after burntTemple, Anzelm; Burnt Ruins); kills 8-10, drops 5 at 0.4, a delivery, uses 2-3 s; EXP from the 45-69 band's side budget (S106 settleBands, BAND_SCALE[45]), gold half of the story's x GOLD_FROM_20",
			},
		},
		["Quests/Side:byArc.ashCrags*"] = {
			{
				session = "S107",
				why = "S107: Ashen side arc ashCrags: the Crag Hunt 58-62 (Wiesława, Ysolde; Wyvern Crags); kills 10, drops 4 at 0.4, a delivery, uses 2-3 s; EXP from the 45-69 band's side budget (S106 settleBands, BAND_SCALE[45]), gold half of the story's x GOLD_FROM_20",
			},
		},
		["Quests/Side:byArc.ashTombs*"] = {
			{
				session = "S107",
				why = "S107: Ashen side arc ashTombs: the Sleep of Kings 63-68 (Ezra; Scorpion Dunes, Desert Tombs); kills 8-12, drops 3 at 0.35, an escort, uses 2-3 s; EXP from the 45-69 band's side budget (S106 settleBands, BAND_SCALE[45]), gold half of the story's x GOLD_FROM_20",
			},
		},
		["Quests/Side:byArc.ashCaravans*"] = {
			{
				session = "S107",
				why = "S107: Ashen side arc ashCaravans: the Salt Caravans 64-67 (Bogna; Ash Road); kills 10-12, drops 5 at 0.4, uses 2-3 s; EXP from the 45-69 band's side budget (S106 settleBands, BAND_SCALE[45]), gold half of the story's x GOLD_FROM_20",
			},
		},
		-- S108 (docs/DESIGN-15.md §3.4): the Frost Peaks side arcs; EXP from the band budget (TARGET.side of 70-99 by
		-- expToNext x weight, S106 settleBands), gold(level) x GOLD_FROM_20, 3-4 quests per arc
		["Quests/Side:byArc.fp_cairn*"] = {
			{
				session = "S108",
				why = "S108: Frost Peaks side arc fp_cairn: the Horned Cairn 70-73 (Halvar, Ingrid; Ice Wolf Valley); kills 10, drops 6 at 0.4, a delivery, uses 2-3 s; EXP from the 70-99 band's side budget (S106 settleBands, BAND_SCALE[70]), gold half of the story's x GOLD_FROM_20",
			},
		},
		["Quests/Side:byArc.fp_trappers*"] = {
			{
				session = "S108",
				why = "S108: Frost Peaks side arc fp_trappers: the Trappers' Last Catch 74-78 (Sigrun after trappersCamp and iceGrotto; Ice Wolf Valley, Yeti Slopes); kills 8-10, a drop at 0.3, an escort, uses 2-3 s; EXP from the 70-99 band's side budget (S106 settleBands, BAND_SCALE[70]), gold half of the story's x GOLD_FROM_20",
			},
		},
		["Quests/Side:byArc.fp_horn*"] = {
			{
				session = "S108",
				why = "S108: Frost Peaks side arc fp_horn: the Avalanche Horn 77-80 (Eskil; Yeti Slopes, Ice Grotto); kills 8-10, Elites in the Grotto, uses 2-3 s; EXP from the 70-99 band's side budget (S106 settleBands, BAND_SCALE[70]), gold half of the story's x GOLD_FROM_20",
			},
		},
		["Quests/Side:byArc.fp_saga*"] = {
			{
				session = "S108",
				why = "S108: Frost Peaks side arc fp_saga: the Giants' Saga 82-86 (Ragnvald; Giants' Pass); kills 10, drops 3-4 at 0.35-0.4, a companion, uses 3 s; EXP from the 70-99 band's side budget (S106 settleBands, BAND_SCALE[70]), gold half of the story's x GOLD_FROM_20",
			},
		},
		["Quests/Side:byArc.fp_icefish*"] = {
			{
				session = "S108",
				why = "S108: Frost Peaks side arc fp_icefish: the Ice Hole 85-89 (Torvi; Frozen Lake); fishing 3, kills 8, drops 4 at 0.4, an escort, uses 2-3 s; EXP from the 70-99 band's side budget (S106 settleBands, BAND_SCALE[70]), gold half of the story's x GOLD_FROM_20",
			},
		},
		["Quests/Side:byArc.fp_bones*"] = {
			{
				session = "S108",
				why = "S108: Frost Peaks side arc fp_bones: the Mammoth Graveyard 87-91 (Gunnar; Mammoth Tundra, Frozen Hold); kills 6-12, drops 5 at 0.4, Elites in the Hold, uses 2 s; EXP from the 70-99 band's side budget (S106 settleBands, BAND_SCALE[70]), gold half of the story's x GOLD_FROM_20",
			},
		},
		["Quests/Side:byArc.fp_squire*"] = {
			{
				session = "S108",
				why = "S108: Frost Peaks side arc fp_squire: the Squire of the Watch 90-93 (Asmund after iceWatch; Ice Watch); kills 8-10, drops 4 at 0.35, uses 2-3 s; EXP from the 70-99 band's side budget (S106 settleBands, BAND_SCALE[70]), gold half of the story's x GOLD_FROM_20",
			},
		},
		["Quests/Side:byArc.fp_wyrms*"] = {
			{
				session = "S108",
				why = "S108: Frost Peaks side arc fp_wyrms: Wyrm Bones 94-99 (Anzelm after dragonTemple, Vigdis; Wyrm Spire); kills 10-12, drops 3 at 0.35, two deliveries, uses 3 s; EXP from the 70-99 band's side budget (S106 settleBands, BAND_SCALE[70]), gold half of the story's x GOLD_FROM_20",
			},
		},
		["Quests/Side:BAND_FROM"] = {
			{
				session = "S106",
				why = "S106: side quest EXP from the band budget from level 20 (the Meadows 1-19 keep their shares)",
			},
		},
		["Quests/Side:WEIGHT*"] = {
			{
				session = "S106",
				why = "S106: weights of the band budget, normal 1, the arc's end 1.8 (as the Meadows 0.45 / 0.25)",
			},
		},
		["Quests/Side:BAND_SCALE*"] = {
			{
				session = "S106",
				why = "S106: derived by settleBands (band 20-44: 6% of its EXP minus the stable arc, by expToNext x weight)",
			},
			{
				session = "S107",
				why = "S107: BAND_SCALE[45] derived by settleBands (band 45-69: 6% of its EXP, 26 Ashen side quests by expToNext x weight, no fixed quests)",
			},
			{
				session = "S108",
				why = "S108: BAND_SCALE[70] derived by settleBands (band 70-99: 6% of its EXP, 25 Frost Peaks side quests by expToNext x weight, no fixed quests)",
			},
		},
		["Quests/Side:GOLD_FROM_20"] = {
			{
				session = "S106",
				why = "S106 E5: gold of the banded side quests x0.8 (with 1.0 G9.up3 at 40 is 0.449 < 0.45; 0.9 leaves 0.4507)",
			},
		},
		-- S97 (DESIGN-15 §2): mounts 2 (upgrades, boss and premium mounts); income = Balance.levelIncome at the step's
		-- character level (S84 model, mean of the classes), table in docs/BALANS.md "Wierzchowce (S97)"
		["Mounts:UPGRADE[2]*"] = {
			{
				session = "S97",
				why = "new table: mount level 2 from character level 20 (= Config.Mount.minLevel), gold 1500 = 0.48 of the level-20 income (0.4 rounded up to 500), 15 goblin ears + 10 thick hides (late Meadows / bears, ~34 kills)",
			},
			{
				session = "2026-12-15",
				why = "mount tiers (owner, LICZBY §4): UPGRADE[tier][level], tier 2 = Grimrok's warg and the royal mount, 4 steps 2000-6000 gold from character level 25-40",
			},
		},
		["Mounts:UPGRADE[3]*"] = {
			{
				session = "S97",
				why = "new table: level 3 from 25, gold 2000 = 0.45 of the level-25 income, 12 werewolf claws (~27 kills)",
			},
			{
				session = "2026-12-15",
				why = "mount tiers: tier 3 = Morvane's stag, 4 steps 7000-12500 gold from character level 45-60",
			},
		},
		["Mounts:UPGRADE[4]*"] = {
			{
				session = "S97",
				why = "new table: level 4 from 30, gold 2500 = 0.46 of the level-30 income, 20 werewolf claws + 10 ectoplasm (~45 kills)",
			},
			{
				session = "2026-12-15",
				why = "mount tiers: tier 4 = Azgor's lion, 4 steps 22000-28000 gold from character level 70-85",
			},
		},
		["Mounts:UPGRADE[5]*"] = {
			{
				session = "S97",
				why = "new table: level 5 (mounting 1.0 s) from 40, gold 6000 = 0.59 of the level-40 income (0.55 rounded up), 20 ectoplasm (~45 kills)",
			},
			{
				session = "2026-12-15",
				why = "mount tiers: tier 5 = Vaelgrath's frosthorn, 4 steps 32000-40000 gold at character level 100 (LICZBY's 20 yeti fur of step 2 -> frost scales: no level 90+ monster drops yeti fur)",
			},
		},
		["Mounts:UPGRADE[6]*"] = {
			{
				session = "S97",
				why = "new table: level 6 from 50, gold 8500 = 0.56 of the level-50 income, 15 salamander scales (~34 kills)",
			},
			{
				session = "2026-12-15",
				why = "mount tiers (owner, LICZBY §4): 5 levels per mount, the old one-curve steps 6-10 removed (kept as LEGACY_UPGRADE for the save migration's refund)",
			},
		},
		["Mounts:UPGRADE[7]*"] = {
			{
				session = "S97",
				why = "new table: level 7 from 60, gold 12500 = 0.57 of the level-60 income, 15 salamander scales + 15 magma shards (~34 kills each)",
			},
			{
				session = "2026-12-15",
				why = "mount tiers (owner, LICZBY §4): 5 levels per mount, the old one-curve steps 6-10 removed (kept as LEGACY_UPGRADE for the save migration's refund)",
			},
		},
		["Mounts:UPGRADE[8]*"] = {
			{
				session = "S97",
				why = "new table: level 8 from 70, gold 22000 = 0.71 of the level-70 income (0.7 rounded up), 20 magma shards + 10 yeti fur (~45 / 23 kills)",
			},
			{
				session = "2026-12-15",
				why = "mount tiers (owner, LICZBY §4): 5 levels per mount, the old one-curve steps 6-10 removed (kept as LEGACY_UPGRADE for the save migration's refund)",
			},
		},
		["Mounts:UPGRADE[9]*"] = {
			{
				session = "S97",
				why = "new table: level 9 from 80, gold 25500 = 0.71 of the level-80 income, 25 yeti fur (~56 kills)",
			},
			{
				session = "2026-12-15",
				why = "mount tiers (owner, LICZBY §4): 5 levels per mount, the old one-curve steps 6-10 removed (kept as LEGACY_UPGRADE for the save migration's refund)",
			},
		},
		["Mounts:UPGRADE[10]*"] = {
			{
				session = "S97",
				why = "new table: level 10 (x2.0, the cap of every mount) from 90, gold 32000 = 0.70 of the level-90 income, 20 yeti fur + 15 frost scales (~45 / 34 kills); 1 -> 10 = 112 500 gold, about 5.2 levels of income over levels 20-90",
			},
			{
				session = "2026-12-15",
				why = "mount tiers (owner, LICZBY §4): 5 levels per mount, the old one-curve steps 6-10 removed (kept as LEGACY_UPGRADE for the save migration's refund)",
			},
		},
		["Mounts:BOSS_DROPS*"] = {
			{
				session = "S97",
				why = "new table: flat personal rolls of every winner, no kills-today ladder or luck: mounts 2 / 1.5 / 1.2 / 1% (50 / 67 / 83 / 100 kills, 17-33 days at 3 kills a day), Morvane's and Azgor's skins 3% (33 kills)",
			},
			{
				session = "2026-12-15",
				why = "mount tiers: chances unchanged, the mount is sure on kill ceil(BOSS_PITY / chance) (100 / 134 / 167 / 200)",
			},
		},
		["Mounts:byId.mount_grimrok*"] = {
			{ session = "S97", why = "new boss mount: starts at mount level 3 (DESIGN-15 §2)" },
			{
				session = "2026-12-15",
				why = "mount tiers: tier 2 (x2.15 -> x2.30), starts at level 1 (startLevel removed)",
			},
		},
		["Mounts:byId.mount_morvane*"] = {
			{ session = "S97", why = "new boss mount: starts at mount level 4 (DESIGN-15 §2)" },
			{
				session = "2026-12-15",
				why = "mount tiers: tier 3 (x2.30 -> x2.45), starts at level 1 (startLevel removed)",
			},
		},
		["Mounts:byId.mount_azgor*"] = {
			{ session = "S97", why = "new boss mount: starts at mount level 5 (DESIGN-15 §2)" },
			{
				session = "2026-12-15",
				why = "mount tiers: tier 4 (x2.45 -> x2.60), starts at level 1 (startLevel removed)",
			},
		},
		["Mounts:byId.mount_vaelgrath*"] = {
			{ session = "S97", why = "new boss mount: starts at mount level 6 (DESIGN-15 §2)" },
			{
				session = "2026-12-15",
				why = "mount tiers: tier 5 (x2.60 -> x2.75), starts at level 1 (startLevel removed)",
			},
		},
		["Mounts:byId.mount_royal*"] = {
			{
				session = "S97",
				why = "new premium mount (Data/Products.mounts, disabled): starts at mount level 4 like Morvane's, below the best boss mount (6), the same speed cap",
			},
			{
				session = "2026-12-15",
				why = "mount tiers: premium = tier 2 like the first boss's warg (never faster), starts at level 1",
			},
		},
		-- 2026-12-15 (owner, docs/zespol/pety/R02/LICZBY.md §4): mount tiers, Condition and the save migration
		["Mounts:UPGRADE[1]*"] = {
			{
				session = "2026-12-15",
				why = "mount tiers: tier 1 = the bay horse, 4 steps 1500-4000 gold from character level 20-35 (10 000 in all, was 112 500 over 9 steps)",
			},
		},
		["Mounts:LEGACY_*"] = {
			{
				session = "2026-12-15",
				why = "the S97 curve and start levels kept only for the one-time migration's refund (old shoeing minus the new levels reached)",
			},
		},
		["Mounts:CONDITION*"] = {
			{
				session = "2026-12-15",
				why = "new: Condition 300 / 400 / 500 / 600 per level (1800 in all), 1 per 100 studs ridden, 300 a day from riding",
			},
		},
		["Mounts:OATS*"] = {
			{
				session = "2026-12-15",
				why = "new: oats +50 Condition, twice a day, 15 gold x character level (no golden apple: one feed, no new item)",
			},
		},
		["Mounts:BOSS_PITY"] = {
			{
				session = "2026-12-15",
				why = "new: a boss mount is sure on the kill 2 x its average (personal counter per boss)",
			},
		},
		-- S98 (docs/DESIGN-15.md §3.1-§3.2): quest categories, boss and weekly quests, the quest EXP budget
		["QuestBudget:*"] = {
			{
				session = "S98",
				why = "S98: new quest EXP budget; MONSTER_EXP_MUL generated by tools/quest_budget.luau (boss quests 2% of each band)",
			},
		},
		["Quests/Boss:*"] = {
			{
				session = "S98",
				why = "new module: one Slayer quest per boss from the dungeon entry level (15 / 40 / 65 / 95), EXP = 2% of the band's EXP (QuestBudget.bossQuestExp), gold 1.5x the main-quest gold, 2 dungeon stones of the region",
			},
		},
		["Quests/Contracts:*"] = {
			{ session = "S98", why = "new module: the empty skeleton of the S99 hunting contracts (MAX_LEVEL 99)" },
			{
				session = "S99",
				why = "S99: hunting contracts 1-99 generated from the hunting grounds (Logic/ContractGen), 12% expToNext(L) (QuestBudget.TARGET.contract), gold 20 + 4 L (12 per level broke G9.up3 at 25), kills 10 -> 30 on 1-20 and 30 -> 60 on 20-99, a fortune blessing and stones every 10th; DESIGN-15 §3.3",
			},
		},
		-- S99 (docs/DESIGN-15.md §3.3): hunting contracts
		["QuestBudget:MONSTER_EXP_MUL*"] = {
			{
				session = "S99",
				why = "S99: compensation of the hunting contracts' EXP (DESIGN-15 §3.2), hours of grinding per level unchanged (regenerated by tools/quest_budget.luau)",
			},
			{
				session = "S104",
				why = "regenerated: chapter III story (10 new main quests, story budget 10% of band 45-69, the four old quests without a boss on the rule); 45-69 0.76-0.96 (was 0.83-0.85), 70-71 0.856 (coldFire's window 69-71), no level clamped, 1-20 unchanged",
			},
			{
				session = "S105",
				why = "regenerated: chapter IV and the finale (15 new main quests, story budget 10% of band 70-99, the old frostpeak, giants and glacier on the rule); 72-98 0.75-0.91 (was 0.84-0.85), 99 0.546 (dragonsBrood and voiceOfWinter both at 99), no new clamp, 1-71 unchanged",
			},
		},
		-- S159 (owner 2026-10-20): daily and weekly sets reworked
		["Quests/Daily:*"] = {
			{
				session = "S159",
				why = "owner 2026-10-20: 4 daily contracts by groups (combat, gather first; PvP half weight in the free slots), hunts in the level range (lvMin = L - 5), new templates event / dismantle / handin, 1 free reroll a day; a contract 0.09 of expToNext (was 0.15 for 3), gold 40 + 20 L, 2 dust; set bonus (0.04 + 0.01 x streak days, cap 7) of expToNext, 2 blessings one rarity above, shards 2 (+1 from day 5) once per account and day from level 10. A full day 0.41-0.47 of a level (was 0.45), a full week of sets 4.74 levels (was 4.55), shards <= 29 a week (tests/dailies.spec)",
			},
			{
				session = "2026-12-15",
				why = "Q-powtarzalne (owner, SPOJNE §2): a daily notice pays by difficulty tier 0.04 / 0.06 / 0.08 of expToNext (was a flat 0.09) and 1 / 1 / 2 Hunter's Marks, the set chest 3 marks; the world event never drawn (hidden); series milestones 7/14/30/60 (cosmetic). A full week of sets 0.86 of the pre-S159 pace (was 1.04)",
			},
			{
				session = "2026-12-15",
				why = "powroty-dzienne (owner accepted the audit '3 z 5 + Skrzynia dnia'): 5 short contracts offered (hunt 12 + L/10, prey 6-12, elites 3, herbs 8, ore 6, fish 4), any 3 pay at once; a contract 0.10 of expToNext, gold 50 + 25 L, essence by band (dust x2 / shard / crystal from 70); the Daily Chest 0.12 + 0.02 x day of the 7-day streak cycle, 2 class-line blessings, shards 2/2/2/2/3/3/5 (27 a week with the weekly 8, was 29); at the level cap gold x3 + a crystal (chest + a Stone of Transmutation). A full day 0.42-0.56 of a level in ~20 min (was 0.41-0.47 in 60-90 min), a week of the cycle 4.95 levels (was 4.74)",
			},
			{
				session = "2026-12-15",
				why = "merge powroty-dzienne + Q-powtarzalne (both owner-accepted): 5 offered, any 3 pay at once at their tier 0.04 / 0.06 / 0.08 of expToNext and 1 / 1 / 2 Hunter's Marks (gold 50 + 25 L, essence by band), the Daily Chest 0.12 + 0.02 x cycle day with 3 marks; SLOTS combat, cave, gather, town. A week of the 7-day cycle 0.90 of the pre-S159 pace at the average tier (Q-powtarzalne band 0.80-0.95), 0.996 with three tier-3 notices every day (powroty allowed 1.10); shards 27 a week",
			},
		},
		["Seasons:POINTS.daily"] = {
			{ session = "S159", why = "4 daily contracts a day (was 3): 60 a contract keeps 240 points a full day" },
		},
		["Quests/Weekly:*"] = {
			{
				session = "S98",
				why = "new module: 3 weekly contracts (0.30 of expToNext = 2x the daily, gold 2x, a blessing one rarity above the daily, essences) and the boss contract (2 wins, 0.50 of expToNext, gold 5x the daily, a fortune blessing 3 / 4, essences; no Legend Cores or dungeon stones), outside the quest EXP budget",
			},
			{
				session = "S159",
				why = "owner 2026-10-20: a weekly contract 0.25 of expToNext (was 0.30), hunts in the level range, a hand-in template (8); set bonus 0.20 of expToNext, essence, 8 shards once per account and week from level 10, no gold (T-EC3); the boss contract unchanged",
			},
			{
				session = "2026-12-15",
				why = "Q-powtarzalne: a weekly notice pays 2 Hunter's Marks, the set chest 5 (MARKS)",
			},
			{
				session = "2026-12-15",
				why = "powroty-dzienne: 5 offered, any 3 pay at once (rewards unchanged); hunt 60 + L/2 (was 120 + L), prey 45 + L/2 min 15 (was 90 + L min 30), elites 10 (was 20); duels PvP at half weight (at most one PvP card), hand-in only with something to hand in; blessings of the class line (the boss contract's too, never Fortune)",
			},
		},
		-- S100 (docs/DESIGN-15.md §5): the login reward
		["LoginReward:*"] = {
			{
				session = "S100",
				why = "new module: login reward 7-day streak (DESIGN-15 §5); week 0.27-0.47 h of income at 10-99 (0.33-0.39 h at 45, 0.27-0.30 h at 99), dearest day <= 0.11 h; Great potions from 70, shards instead of crystals (a crystal ~3 900 gold), chest Unique 85 / Heroic 15 (T-LR5 <= 5% of D5)",
			},
			{
				session = "2026-12-15",
				why = "powroty-logowanie, audit powroty (owner 2026-12-15): the Wanderer's Calendar, 28 fields repeating the 7-day rhythm (a break takes nothing away), cosmetics on 14 / 21 / 28 (looks only), the flame of the day streak +10% gold from 3 days, +20% from 7; 2 + 2 Great potions from 70 (one was not felt at 80). Model with the flame: week 0.22-0.51 h, dearest day 0.16 h (Mage 80, day 5; T-LR2 cap 0.17)",
			},
		},
		["LoginReward:chest.*"] = {
			{
				session = "2026-12-15",
				why = "start-R02 (owner, audit start_wow P6): the day 7 chest is always Heroic (was Unique 85 / Heroic 15), the goal a new player sees on day 1; 1 Heroic a week = 28.6% of the D5 floor over 7 h (T-LR5 cap 30%)",
			},
		},
		-- S101 (docs/DESIGN-15.md §4): world events
		["WorldEvents:*"] = {
			{
				session = "S101",
				why = "new module: world events (DESIGN-15 §4): one an hour per server (60 +- 10 min, first 15-35 min, 2 min warning), Invasion 12 min (6 waves of 4 + 2 per player, max 16, commander at 8 min) and Wandering Champion 15 min, Elite II scaled by players (commander 0.45-1.4 HP for 1-5+, champion 0.7-2.3), reward threshold min(3% of all points, 3 monster HP), 10 levels above the event without reward, EXP 1.9 kills (F2: one event every 2 h <= 3% of every level 1-99, worst L3 2.86%), gold 12 kills, defeat 50%, chest Unique 80 / Heroic 20 bound",
			},
		},
		["WorldEvents:reward.expKills"] = {
			{
				session = "S101",
				why = "S101 F2: event EXP = 1.9 normal monsters of the event level (8 planned), the largest one-decimal value with one event every 2 h of play <= 3% of every level 1-99 (Balance.worldEventShare; worst L3 Hunter 2.86%, L3 grinds at monsterExpMul 0.5; 1.3-2.2% from 10 up); no quest budget multiplier",
			},
		},
		-- S102 (docs/FABULA.md §2): story chapter I and the story EXP rule (B2a)
		["QuestBudget:MONSTER_EXP_MUL*"] = {
			{
				session = "S102",
				why = "S102: compensation for the chapter I story quests (frostRuins, frostSign, warrenCharms, warCouncil); time per level unchanged (regenerated by tools/quest_budget.luau)",
			},
			{
				session = "S103",
				why = "regenerated: chapter II story (9 new main quests, story budget 10% of band 20-44); 21-36 up to 1.10-1.24 (the old quests of 21-36 paid 1.1-1.7 levels, now 0.12-0.33), 37-43 0.96-0.99, 44 0.77, no level clamped",
			},
			{
				session = "S105",
				why = "regenerated: chapter IV and the finale (15 new main quests, story budget 10% of band 70-99, the old frostpeak, giants and glacier on the rule); 72-98 0.75-0.91 (was 0.84-0.85), 99 0.546 (dragonsBrood and voiceOfWinter both at 99), no new clamp, 1-71 unchanged",
			},
			{
				session = "S106",
				why = "regenerated: 27 Duskwood side quests (levels 20-44, 6% of the band's EXP)",
			},
			{
				session = "S107",
				why = "regenerated: Ashen side arcs (26 quests, 45-68, 6% of the band's EXP); 45-69 0.73-0.92 (was 0.76-0.96), no new clamp, 1-44 and 70-99 unchanged",
			},
			{
				session = "S108",
				why = "regenerated: Frost Peaks side arcs (25 quests, 6% of band 70-99); 70-99 0.51-0.87 (was 0.55-0.91), no new clamp, 1-69 unchanged",
			},
			{
				session = "S109",
				why = "regenerated (S109 audit): story weights of 20-99 and contracts 1-3 without EXP; 1-19 unchanged but L3 0.500 (clamped) -> 0.875, 20 0.575 -> 1.231, 21-36 1.04-1.15, 37-44 0.90-0.98, 45-71 0.843-0.844, 72-99 0.803-0.804 (L99 0.512 -> 0.804); no level clamped, hours of grinding per level x1.000",
			},
			{
				session = "2026-12-15",
				why = "walka-E: regenerated (lune run tools/quest_budget.luau) after expToNext x4.9, the short rest, percent potions and faster ordinary monsters",
			},
		},
		["Quests/Main:STORY_STEP"] = {
			{
				session = "S102",
				why = "S102 (B2a): story EXP step of the band 1-19 = 0.05 of expToNext per weight (0.25 and 0.15 clamped the window model at MUL_MIN, 0.10 dropped S32.drops.unique.10 to 0.468 < 0.5; 1-19 main is already 42 percent of the band)",
			},
		},
		["Quests/Main:STORY_SCALE*"] = {
			{ session = "S102", why = "S102 (B2a): derived by settleStory (band 1-19 = STORY_STEP)" },
			{
				session = "S103",
				why = "S103: band 20-44 derived by settleStory (TARGET.main of the band minus toDuskwood, by weight)",
			},
			{
				session = "S104",
				why = "S104: band 45-69 derived by settleStory (TARGET.main of the band, every quest without a boss weighted)",
			},
			{
				session = "S105",
				why = "S105: band 70-99 derived by settleStory (TARGET.main of the band, every quest without a boss weighted; firstSpring at 100 outside)",
			},
			{
				session = "S109",
				why = "S109: derived by settleStory from the audit weights (20: 0.0499, 45: 0.1250, 70: 0.1200; toDuskwood joined the rule of band 20)",
			},
		},
		["Quests/Main:STORY_WEIGHT*"] = {
			{
				session = "S102",
				why = "S102 (B2a): weights of the chapter I quests: 1 a plain quest, 1.5 the chapter's end (warCouncil)",
			},
			{
				session = "S103",
				why = "S103 (A3): weights of chapter II: 21-24 1.6-1.8 and houseOfVael 2.2 (the S94 pace model has the band's story EXP on 21-26: monsters give 48-57% there), turncoat 1.4 (window 31-32), queensLegacy 1.5, the rest 0.8; with 1 / 1.2 / 1.5 the compensation hit MUL_MAX on 21-26 and 31-32",
			},
			{
				session = "S104",
				why = "S104 (E1): weights of chapter III as planned: 1 a plain quest (and the old ashen, orcs, golems, deepforge), 1.2 a discovery (warcampCages, emberCores, burntTemple, ashRoad, forgeChains), 1.5 the chapter's end (coldFire); the compensation stays in 0.76-0.96, no clamp",
			},
			{
				session = "S105",
				why = "S105 (C1): weights of chapter IV and the finale as planned: 1 a plain quest (and the old giants), 1.2 a discovery (the old frostpeak and glacier, iceGrotto, frozenHold), 1.3 dragonTemple, 1.5 the ends (oathWords, voiceOfWinter), 0.8 the talks (eveOfBattle, snowInSummer); no clamp",
			},
			{
				session = "S109",
				why = "S109 audit (D1): story weights shape monsterExpMul inside each band (T-QB3 moving mean <= 0.50, T-QB5 steps <= 0.10, no clamp, >= 0.55): 20-44 per window to the S94 kill shares with 20-23 kept under the S94 story (unit 0.05), 45-69 flat 0.844 (unit 0.125), 70-99 flat 0.803 (unit 0.12); toDuskwood on the rule (6.76; its 60% of level 20 broke T-QB3 and the 0.10 step to 21); band shares unchanged (TARGET.main)",
			},
		},
		["Quests/Main:indexOf*"] = {
			{ session = "S102", why = "S102: list positions shifted by inserted story quests, values unchanged" },
			{ session = "S103", why = "S103: list positions shifted by the nine chapter II quests, values unchanged" },
			{ session = "S104", why = "S104: list positions shifted by the ten chapter III quests, values unchanged" },
			{
				session = "S105",
				why = "S105: list positions shifted by the fifteen chapter IV / finale quests, values unchanged",
			},
		},
		["Quests/Main:byId.frostRuins*"] = {
			{
				session = "S102",
				why = "S102 main story: chapter I quest (docs/FABULA.md §2.2), reward = STORY_STEP x expToNext(level) x weight (settleStory), gold(level); level = the window start of the quest before it (herbs 7, banditOrders 12, goblinCamp 14, mosshollow 16) so the pace windows of the old story stay whole",
			},
		},
		["Quests/Main:byId.frostSign*"] = {
			{
				session = "S102",
				why = "S102 main story: chapter I quest (docs/FABULA.md §2.2), reward = STORY_STEP x expToNext(level) x weight (settleStory), gold(level); level = the window start of the quest before it (herbs 7, banditOrders 12, goblinCamp 14, mosshollow 16) so the pace windows of the old story stay whole",
			},
			{
				session = "2026-12-16",
				why = "miasto R06 (plan B): the escort ends before the Cathedral of Dawn's steps (Data/QuestPlaces city.temple -118, -128 -> -128, 46); not a balance number, a place in the rebuilt city",
			},
		},
		["Quests/Main:byId.warrenCharms*"] = {
			{
				session = "S102",
				why = "S102 main story: chapter I quest (docs/FABULA.md §2.2), reward = STORY_STEP x expToNext(level) x weight (settleStory), gold(level); level = the window start of the quest before it (herbs 7, banditOrders 12, goblinCamp 14, mosshollow 16) so the pace windows of the old story stay whole",
			},
		},
		["Quests/Main:byId.warCouncil*"] = {
			{
				session = "S102",
				why = "S102 main story: chapter I quest (docs/FABULA.md §2.2), reward = STORY_STEP x expToNext(level) x weight (settleStory), gold(level); level = the window start of the quest before it (herbs 7, banditOrders 12, goblinCamp 14, mosshollow 16) so the pace windows of the old story stay whole",
			},
		},
		-- S103 (docs/FABULA.md §2.3): story chapter II and the band 20-44 on the story rule
		["Quests/Main:STORY_BANDS*"] = {
			{ session = "S103", why = "S103 (A3): band 20-44 on the story rule (chapter II)" },
			{ session = "S104", why = "S104 (E1): band 45-69 on the story rule (chapter III)" },
			{ session = "S105", why = "S105 (C1): band 70-99 on the story rule (chapter IV and the finale)" },
		},
		["Quests/Main:byId.moonstone*"] = {
			{
				session = "S103",
				why = "S103 main story: chapter II quest (docs/FABULA.md §2.3), reward = STORY_SCALE[20] x expToNext(level) x weight (settleStory), gold(level) (queensLegacy gold(44) x 2), items of the plan (A4); level between the old quests of the chapter",
			},
		},
		["Quests/Main:byId.lostHunters*"] = {
			{
				session = "S103",
				why = "S103 main story: chapter II quest (docs/FABULA.md §2.3), reward = STORY_SCALE[20] x expToNext(level) x weight (settleStory), gold(level) (queensLegacy gold(44) x 2), items of the plan (A4); level between the old quests of the chapter",
			},
		},
		["Quests/Main:byId.houseOfVael*"] = {
			{
				session = "S103",
				why = "S103 main story: chapter II quest (docs/FABULA.md §2.3), reward = STORY_SCALE[20] x expToNext(level) x weight (settleStory), gold(level) (queensLegacy gold(44) x 2), items of the plan (A4); level between the old quests of the chapter",
			},
		},
		["Quests/Main:byId.elderHeart*"] = {
			{
				session = "S103",
				why = "S103 main story: chapter II quest (docs/FABULA.md §2.3), reward = STORY_SCALE[20] x expToNext(level) x weight (settleStory), gold(level) (queensLegacy gold(44) x 2), items of the plan (A4); level between the old quests of the chapter",
			},
		},
		["Quests/Main:byId.turncoat*"] = {
			{
				session = "S103",
				why = "S103 main story: chapter II quest (docs/FABULA.md §2.3), reward = STORY_SCALE[20] x expToNext(level) x weight (settleStory), gold(level) (queensLegacy gold(44) x 2), items of the plan (A4); level between the old quests of the chapter",
			},
		},
		["Quests/Main:byId.barrow*"] = {
			{
				session = "S103",
				why = "S103 main story: chapter II quest (docs/FABULA.md §2.3), reward = STORY_SCALE[20] x expToNext(level) x weight (settleStory), gold(level) (queensLegacy gold(44) x 2), items of the plan (A4); level between the old quests of the chapter",
			},
		},
		["Quests/Main:byId.witchCounsel*"] = {
			{
				session = "S103",
				why = "S103 main story: chapter II quest (docs/FABULA.md §2.3), reward = STORY_SCALE[20] x expToNext(level) x weight (settleStory), gold(level) (queensLegacy gold(44) x 2), items of the plan (A4); level between the old quests of the chapter",
			},
		},
		["Quests/Main:byId.cryptGate*"] = {
			{
				session = "S103",
				why = "S103 main story: chapter II quest (docs/FABULA.md §2.3), reward = STORY_SCALE[20] x expToNext(level) x weight (settleStory), gold(level) (queensLegacy gold(44) x 2), items of the plan (A4); level between the old quests of the chapter",
			},
		},
		["Quests/Main:byId.queensLegacy*"] = {
			{
				session = "S103",
				why = "S103 main story: chapter II quest (docs/FABULA.md §2.3), reward = STORY_SCALE[20] x expToNext(level) x weight (settleStory), gold(level) (queensLegacy gold(44) x 2), items of the plan (A4); level between the old quests of the chapter",
			},
		},
		-- S104 (docs/FABULA.md §2.4): story chapter III and the band 45-69 on the story rule
		["Quests/Main:byId.ashen.reward.exp"] = {
			{
				session = "S104",
				why = "S104: story budget, chapter III (share of TARGET.main of band 45-69 by weight)",
			},
		},
		["Quests/Main:byId.orcs.reward.exp"] = {
			{
				session = "S104",
				why = "S104: story budget, chapter III (share of TARGET.main of band 45-69 by weight)",
			},
		},
		["Quests/Main:byId.golems.reward.exp"] = {
			{
				session = "S104",
				why = "S104: story budget, chapter III (share of TARGET.main of band 45-69 by weight)",
			},
		},
		["Quests/Main:byId.deepforge.reward.exp"] = {
			{
				session = "S104",
				why = "S104: story budget, chapter III (share of TARGET.main of band 45-69 by weight)",
			},
		},
		["Quests/Main:byId.deadOasis*"] = {
			{
				session = "S104",
				why = "S104 main story: chapter III quest (docs/FABULA.md §2.4), reward = STORY_SCALE[45] x expToNext(level) x weight (settleStory), gold(level), items of the plan (B1); level between the old quests of the chapter",
			},
		},
		["Quests/Main:byId.warcampCages*"] = {
			{
				session = "S104",
				why = "S104 main story: chapter III quest (docs/FABULA.md §2.4), reward = STORY_SCALE[45] x expToNext(level) x weight (settleStory), gold(level), items of the plan (B1); level between the old quests of the chapter",
			},
		},
		["Quests/Main:byId.mineDepths*"] = {
			{
				session = "S104",
				why = "S104 main story: chapter III quest (docs/FABULA.md §2.4), reward = STORY_SCALE[45] x expToNext(level) x weight (settleStory), gold(level), items of the plan (B1); level between the old quests of the chapter",
			},
		},
		["Quests/Main:byId.emberCores*"] = {
			{
				session = "S104",
				why = "S104 main story: chapter III quest (docs/FABULA.md §2.4), reward = STORY_SCALE[45] x expToNext(level) x weight (settleStory), gold(level), items of the plan (B1); level between the old quests of the chapter",
			},
		},
		["Quests/Main:byId.burntTemple*"] = {
			{
				session = "S104",
				why = "S104 main story: chapter III quest (docs/FABULA.md §2.4), reward = STORY_SCALE[45] x expToNext(level) x weight (settleStory), gold(level), items of the plan (B1); level between the old quests of the chapter",
			},
		},
		["Quests/Main:byId.wyvernLair*"] = {
			{
				session = "S104",
				why = "S104 main story: chapter III quest (docs/FABULA.md §2.4), reward = STORY_SCALE[45] x expToNext(level) x weight (settleStory), gold(level), items of the plan (B1); level between the old quests of the chapter",
			},
		},
		["Quests/Main:byId.ashRoad*"] = {
			{
				session = "S104",
				why = "S104 main story: chapter III quest (docs/FABULA.md §2.4), reward = STORY_SCALE[45] x expToNext(level) x weight (settleStory), gold(level), items of the plan (B1); level between the old quests of the chapter",
			},
		},
		["Quests/Main:byId.runesOfBinding*"] = {
			{
				session = "S104",
				why = "S104 main story: chapter III quest (docs/FABULA.md §2.4), reward = STORY_SCALE[45] x expToNext(level) x weight (settleStory), gold(level), items of the plan (B1); level between the old quests of the chapter",
			},
		},
		["Quests/Main:byId.forgeChains*"] = {
			{
				session = "S104",
				why = "S104 main story: chapter III quest (docs/FABULA.md §2.4), reward = STORY_SCALE[45] x expToNext(level) x weight (settleStory), gold(level), items of the plan (B1); level between the old quests of the chapter",
			},
		},
		["Quests/Main:byId.coldFire*"] = {
			{
				session = "S104",
				why = "S104 main story: chapter III quest (docs/FABULA.md §2.4), reward = STORY_SCALE[45] x expToNext(level) x weight (settleStory), gold(level), items of the plan (B1); level between the old quests of the chapter",
			},
		},
		-- S105 (docs/FABULA.md §2.5): story chapter IV, the finale and the band 70-99 on the story rule
		["Quests/Main:byId.frostpeak.reward.exp"] = {
			{ session = "S105", why = "S105: story budget, chapter IV (share of TARGET.main of band 70-99 by weight)" },
		},
		["Quests/Main:byId.giants.reward.exp"] = {
			{ session = "S105", why = "S105: story budget, chapter IV (share of TARGET.main of band 70-99 by weight)" },
		},
		["Quests/Main:byId.glacier.reward.exp"] = {
			{ session = "S105", why = "S105: story budget, chapter IV (share of TARGET.main of band 70-99 by weight)" },
		},
		["Quests/Main:byId.trappersCamp*"] = {
			{
				session = "S105",
				why = "S105 main story: chapter IV / finale quest (docs/FABULA.md §2.5), reward = STORY_SCALE[70] x expToNext(level) x weight (settleStory), gold(level) (oathWords gold(90) x 2, voiceOfWinter gold(99) x 2), items of the plan (B2); levels 74-99 between the old quests, anchors held 3 s (the ceremonial ones 5 s), escorts and reach points from Areas/frostpeak",
			},
		},
		["Quests/Main:byId.iceGrotto*"] = {
			{
				session = "S105",
				why = "S105 main story: chapter IV / finale quest (docs/FABULA.md §2.5), reward = STORY_SCALE[70] x expToNext(level) x weight (settleStory), gold(level) (oathWords gold(90) x 2, voiceOfWinter gold(99) x 2), items of the plan (B2); levels 74-99 between the old quests, anchors held 3 s (the ceremonial ones 5 s), escorts and reach points from Areas/frostpeak",
			},
		},
		["Quests/Main:byId.harpyRocks*"] = {
			{
				session = "S105",
				why = "S105 main story: chapter IV / finale quest (docs/FABULA.md §2.5), reward = STORY_SCALE[70] x expToNext(level) x weight (settleStory), gold(level) (oathWords gold(90) x 2, voiceOfWinter gold(99) x 2), items of the plan (B2); levels 74-99 between the old quests, anchors held 3 s (the ceremonial ones 5 s), escorts and reach points from Areas/frostpeak",
			},
		},
		["Quests/Main:byId.mammothTundra*"] = {
			{
				session = "S105",
				why = "S105 main story: chapter IV / finale quest (docs/FABULA.md §2.5), reward = STORY_SCALE[70] x expToNext(level) x weight (settleStory), gold(level) (oathWords gold(90) x 2, voiceOfWinter gold(99) x 2), items of the plan (B2); levels 74-99 between the old quests, anchors held 3 s (the ceremonial ones 5 s), escorts and reach points from Areas/frostpeak",
			},
		},
		["Quests/Main:byId.frozenHold*"] = {
			{
				session = "S105",
				why = "S105 main story: chapter IV / finale quest (docs/FABULA.md §2.5), reward = STORY_SCALE[70] x expToNext(level) x weight (settleStory), gold(level) (oathWords gold(90) x 2, voiceOfWinter gold(99) x 2), items of the plan (B2); levels 74-99 between the old quests, anchors held 3 s (the ceremonial ones 5 s), escorts and reach points from Areas/frostpeak",
			},
		},
		["Quests/Main:byId.frozenLake*"] = {
			{
				session = "S105",
				why = "S105 main story: chapter IV / finale quest (docs/FABULA.md §2.5), reward = STORY_SCALE[70] x expToNext(level) x weight (settleStory), gold(level) (oathWords gold(90) x 2, voiceOfWinter gold(99) x 2), items of the plan (B2); levels 74-99 between the old quests, anchors held 3 s (the ceremonial ones 5 s), escorts and reach points from Areas/frostpeak",
			},
		},
		["Quests/Main:byId.iceWatch*"] = {
			{
				session = "S105",
				why = "S105 main story: chapter IV / finale quest (docs/FABULA.md §2.5), reward = STORY_SCALE[70] x expToNext(level) x weight (settleStory), gold(level) (oathWords gold(90) x 2, voiceOfWinter gold(99) x 2), items of the plan (B2); levels 74-99 between the old quests, anchors held 3 s (the ceremonial ones 5 s), escorts and reach points from Areas/frostpeak",
			},
		},
		["Quests/Main:byId.oathWords*"] = {
			{
				session = "S105",
				why = "S105 main story: chapter IV / finale quest (docs/FABULA.md §2.5), reward = STORY_SCALE[70] x expToNext(level) x weight (settleStory), gold(level) (oathWords gold(90) x 2, voiceOfWinter gold(99) x 2), items of the plan (B2); levels 74-99 between the old quests, anchors held 3 s (the ceremonial ones 5 s), escorts and reach points from Areas/frostpeak",
			},
		},
		["Quests/Main:byId.dragonTemple*"] = {
			{
				session = "S105",
				why = "S105 main story: chapter IV / finale quest (docs/FABULA.md §2.5), reward = STORY_SCALE[70] x expToNext(level) x weight (settleStory), gold(level) (oathWords gold(90) x 2, voiceOfWinter gold(99) x 2), items of the plan (B2); levels 74-99 between the old quests, anchors held 3 s (the ceremonial ones 5 s), escorts and reach points from Areas/frostpeak",
			},
		},
		["Quests/Main:byId.wyrmSpire*"] = {
			{
				session = "S105",
				why = "S105 main story: chapter IV / finale quest (docs/FABULA.md §2.5), reward = STORY_SCALE[70] x expToNext(level) x weight (settleStory), gold(level) (oathWords gold(90) x 2, voiceOfWinter gold(99) x 2), items of the plan (B2); levels 74-99 between the old quests, anchors held 3 s (the ceremonial ones 5 s), escorts and reach points from Areas/frostpeak",
			},
		},
		["Quests/Main:byId.eveOfBattle*"] = {
			{
				session = "S105",
				why = "S105 main story: chapter IV / finale quest (docs/FABULA.md §2.5), reward = STORY_SCALE[70] x expToNext(level) x weight (settleStory), gold(level) (oathWords gold(90) x 2, voiceOfWinter gold(99) x 2), items of the plan (B2); levels 74-99 between the old quests, anchors held 3 s (the ceremonial ones 5 s), escorts and reach points from Areas/frostpeak",
			},
		},
		["Quests/Main:byId.snowInSummer*"] = {
			{
				session = "S105",
				why = "S105 main story: chapter IV / finale quest (docs/FABULA.md §2.5), reward = STORY_SCALE[70] x expToNext(level) x weight (settleStory), gold(level) (oathWords gold(90) x 2, voiceOfWinter gold(99) x 2), items of the plan (B2); levels 74-99 between the old quests, anchors held 3 s (the ceremonial ones 5 s), escorts and reach points from Areas/frostpeak",
			},
		},
		["Quests/Main:byId.dragonsBrood*"] = {
			{
				session = "S105",
				why = "S105 main story: chapter IV / finale quest (docs/FABULA.md §2.5), reward = STORY_SCALE[70] x expToNext(level) x weight (settleStory), gold(level) (oathWords gold(90) x 2, voiceOfWinter gold(99) x 2), items of the plan (B2); levels 74-99 between the old quests, anchors held 3 s (the ceremonial ones 5 s), escorts and reach points from Areas/frostpeak",
			},
		},
		["Quests/Main:byId.voiceOfWinter*"] = {
			{
				session = "S105",
				why = "S105 main story: chapter IV / finale quest (docs/FABULA.md §2.5), reward = STORY_SCALE[70] x expToNext(level) x weight (settleStory), gold(level) (oathWords gold(90) x 2, voiceOfWinter gold(99) x 2), items of the plan (B2); levels 74-99 between the old quests, anchors held 3 s (the ceremonial ones 5 s), escorts and reach points from Areas/frostpeak",
			},
		},
		["Quests/Main:byId.firstSpring*"] = {
			{
				session = "S105",
				why = "S105 story finale (docs/FABULA.md §2.5): firstSpring at level 100 (the objective `level` 100; level 100 earns no EXP, so exp = 0 and no weight), gold(100) x 3, the title thornbearer and the skin mountskin_spring; the Thorn's anchor held 5 s",
			},
		},
		-- S109 (docs/DESIGN-15.md §3.2): the audit of quests 1-100 (D1 story weights, D3 contracts 1-3 without EXP)
		["Quests/Contracts:byId.contract_1.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D3): contracts below RULES.expFrom give no EXP (L3 was clamped at MUL_MIN)",
			},
		},
		["Quests/Contracts:byId.contract_2.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D3): contracts below RULES.expFrom give no EXP (L3 was clamped at MUL_MIN)",
			},
		},
		["Quests/Contracts:byId.contract_3.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D3): contracts below RULES.expFrom give no EXP (L3 was clamped at MUL_MIN)",
			},
		},
		["Quests/Main:byId.ashRoad.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.ashen.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.barrow.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.burntTemple.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.coldFire.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.crypt.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.cryptGate.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.cult.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.deadOasis.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.deepforge.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.dragonTemple.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.dragonsBrood.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.elderHeart.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.emberCores.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.ents.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.eveOfBattle.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.forgeChains.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.frostpeak.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.frozenHold.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.frozenLake.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.giants.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.glacier.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.golems.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.harpyRocks.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.houseOfVael.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.iceGrotto.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.iceWatch.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.lostHunters.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.mammothTundra.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.mineDepths.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.moonstone.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.oathWords.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.orcs.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.queensLegacy.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.ruins.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.runesOfBinding.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.snowInSummer.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.swamp.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.toDuskwood.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.trappersCamp.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.turncoat.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.voiceOfWinter.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.warcampCages.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.werewolves.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.witchCounsel.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.wyrmSpire.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Main:byId.wyvernLair.reward.exp"] = {
			{
				session = "S109",
				why = "S109 audit (D1): story EXP from the new weights (settleStory, band share unchanged: TARGET.main); toDuskwood 7150 -> 4023 on the story rule",
			},
		},
		["Quests/Contracts:RULES.expFrom"] = {
			{
				session = "S109",
				why = "S109 audit (D3): contracts 1-3 give gold only; the tutorial pays levels 1-2 in full (no grinding in the S94 base), so their EXP (12 + 25 + 45) only carried into level 3 and clamped monsterExpMul(3) at MUL_MIN (raw 0.14); now 0.875 as in S98",
			},
		},
		-- S122 (DESIGN-17 §3): Elixir of Wholeness and Cloak of Luring
		["Items/Consumables:[potion_full]*"] = {
			{
				session = "S122",
				why = "DESIGN-17 §3: new premium Elixir of Wholeness (level 1, tier 5 for the icon, maxStack 999, sell price 1, noSell); no NPC price",
			},
		},
		["Config:FullElixir*"] = {
			{ session = "S122", why = "DESIGN-17 §3: own 180 s cooldown, 10 uses per character and UTC day" },
		},
		["Config:Lure*"] = {
			{
				session = "S122",
				why = "DESIGN-17 §3: every 8 s, radius 25, ±10 levels, at most 6 fighting; pullThreat 1 and tick 1 s technical",
			},
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: used on a key (V) instead of pulses: one use pulls every ordinary monster within 40 studs, at most 15 fighting, 30 s cooldown",
			},
		},
		-- S132 (DESIGN-17 §9a): the paid look change at the barber, gold only (never shards or Robux)
		["Config:LookChange.goldPerLevel"] = {
			{
				session = "S132",
				why = "look change at the barber = 15 x level gold: 300 / 675 / 1050 / 1500 at 20 / 45 / 70 / 100 = 13.3 / 4.5 / 3.1 / 2.4% of a level's income (Balance.levelIncome 2260 / 14926 / 33468 / 61396), inside the 2-15% band of tests/balance.spec S132; a gold sink, the first change is free",
			},
		},
		["Config:LookChange.goldMin"] = {
			{
				session = "S132",
				why = "300 gold below level 20 (= 15 x 20, the price of level 20): a new character pays no more than at 20; the free first change covers the creator's regrets",
			},
		},
		-- owner 2026-12-08 (POPRAWKI1 #14): the Monk of Oblivion, the current level's EXP back to 0 for gold
		["Config:ExpReset*"] = {
			{
				session = "2026-12-08",
				why = "new: EXP reset within the level = 60 x level gold, at least 600: 1200 / 2700 / 4200 at 20 / 45 / 70 = 53 / 18 / 12.5% of a level's income (Balance.levelIncome 2260 / 14926 / 33468); dearest low, where holding a level is cheapest to abuse; a sink that only takes progress away, outside the pace model",
			},
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the monk is too cheap: EXP reset 60 -> 200 gold per level (min 2000)",
			},
		},
		-- owner 2026-12-10: the Monk of Oblivion freezes the EXP and takes a level down (stay in a level range)
		["Config:ExpFreeze*"] = {
			{
				session = "2026-12-10",
				why = "new: EXP freeze = 40 x level gold, at least 400 (800 / 1800 / 2800 at 20 / 45 / 70, below the EXP reset: one payment holds a level for as long as wanted, unfreezing free); the frozen EXP is lost, never banked",
			},
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the EXP freeze is a time bought for gold, not a switch: 1 h / 6 h / 1 day / 1 week for 100 / 450 / 1400 / 7000 x level (min 10x), at most 14 days stacked",
			},
		},
		["Config:LevelDown*"] = {
			{
				session = "2026-12-10",
				why = "new: one level down = 250 x level gold, at least 2500 (5000 / 11250 / 17500 at 20 / 45 / 70, about 2 / 0.75 / 0.5 of a level's income), not below 10, once per 20 h, no equipped item above the new level: rare and dear so brackets are not farmed from above",
			},
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the monk is too cheap: level down 250 -> 1200 gold per level (min 12000), ~4-6 h of farming",
			},
		},
		-- S125 (DESIGN-17 §5): the weekly EXP ranking
		["Leaderboards:WEEK_BRACKETS*"] = {
			{
				session = "S125",
				why = "weekly ranking (DESIGN-17 §5): brackets 1-19 / 20-44 / 45-69 / 70-100 follow the region bands, so new characters compete with their peers",
			},
			{
				session = "2026-12-13",
				why = "owner 2026-12-13: brackets removed (a character crossed one within a day); one ranking of levels gained, each EXP portion / expToNext of its level, so level 20 and 90 have equal chances",
			},
		},
		["Leaderboards:WEEK_SCALE"] = {
			{
				session = "2026-12-13",
				why = "new: the weekly score (levels gained, a fraction) is stored as a whole number x 10000 (SortedMap sort keys, 2 decimals shown)",
			},
			{
				session = "2026-12-15",
				why = "powroty-rankingi: the week scores Diligence Points (minutes of typical EXP gain), kept in tenths (x 10)",
			},
		},
		-- powroty-rankingi 2026-12-15 (owner accepted the audit): Diligence Points
		["Leaderboards:WEEK_RATE*"] = {
			{
				session = "2026-12-15",
				why = "powroty-rankingi: EXP per minute of grinding per level from the pace model (tools/week_rate.luau, Warrior, the hunting-ground kind of the level): 1 point = 1 minute of typical EXP gain, so level 20 and 90 have equal chances",
			},
			{
				session = "2026-12-16",
				why = "walka/scalenie: regenerated (tools/week_rate.luau) after walka-E's pace (expToNext x4.9 with the quest budget's monster EXP, ordinary monsters HP x0.7, short rest): 1 point stays 1 minute of typical EXP gain",
			},
		},
		["Leaderboards:WEEK_POINTS*"] = {
			{
				session = "2026-12-15",
				why = "powroty-rankingi: at most 360 points (6 h) a UTC day, so the week rewards coming back daily, not a 16 h weekend; counted from level 10, so fresh characters do not farm the week",
			},
		},
		["Leaderboards:WEEK_TIERS*"] = {
			{
				session = "2026-12-15",
				why = "powroty-rankingi: goals for everyone at 2 / 5 / 10 h of play: gold 50 x level and one login-day of potions, two login-days of essence, one Unique item for the class; game rewards only, no shards",
			},
		},
		["Leaderboards:WEEK_REWARDS*"] = {
			{
				session = "S125",
				why = "top 3 weekly rewards 100/50/25 Dragon Shards = cosmetic currency, about one premium skin per month for a weekly winner, no stats (DESIGN-17 §0.2); the timed title lasts 7 days from the next Monday",
			},
			{
				session = "2026-12-13",
				why = "owner 2026-12-13: one ranking instead of four brackets, 3 winners instead of 12: 300/200/100 (600 shards a week, the old 4 x 175 = 700)",
			},
			{
				session = "2026-12-15",
				why = "powroty-rankingi: places 4-10 get 40 shards (880 a week), the top 10% a 7-day title; top 3 unchanged",
			},
		},
		-- S126 (DESIGN-17 §6): the ranked arena
		["Arena:ELO*"] = {
			{
				session = "S126",
				why = "DESIGN-17 §6: Elo start 1000, K 32 (48 for the first 10 rated matches of a season), minimum 0, the usual 400-point scale",
			},
		},
		["Arena:MODES*"] = {
			{
				session = "S126",
				why = "DESIGN-17 §6 1v1 rules: first to 2 of at most 3 rounds, 180 s a round, 3 potions a match, the duel countdown of 3 s; 5 s between rounds is an S126 decision",
			},
		},
		["Arena:TIERS*"] = {
			{
				session = "S126",
				why = "DESIGN-17 §6 tiers: Bronze below 1100, Silver 1100, Gold 1300, Diamond 1500, Master 1700",
			},
		},
		["Arena:BRACKETS*"] = {
			{
				session = "S126",
				why = "DESIGN-17 §6 level brackets 20-39 / 40-59 / 60-79 / 80-100: matches only within a bracket, no gear levelling",
			},
		},
		["Arena:QUEUE*"] = {
			{
				session = "S126",
				why = "DESIGN-17 §6 rating window ±100 widened by 100 every 15 s; 15 s to accept and 300 s penalty for declining come from §6 S127 and are used locally already; 1 s queue tick technical",
			},
		},
		["Arena:SEASON*"] = {
			{
				session = "S126",
				why = "DESIGN-17 §6 monthly season with the soft reset 1000 + (rating - 1000) x 0.5",
			},
		},
		["Arena:LIMITS*"] = {
			{
				session = "S126",
				why = "DESIGN-17 §6 anti-farming: more than 3 matches a UTC day against the same opponent do not change the rating; the window shows the last 10 matches",
			},
		},
		["Arena:MIN_LEVEL"] = {
			{ session = "S126", why = "DESIGN-17 §6: the ranked arena opens at level 20 (the first bracket)" },
		},
		-- S128 (DESIGN-17 §6): 3v3, Arena Tokens, the arena shop and the season rewards
		["Arena:MODES.3v3*"] = {
			{
				session = "S128",
				why = "DESIGN-17 §6 3v3: one round of at most 240 s, teams of 3, the team with fighters left wins; potions (3) and the countdown (3 s) copied from 1v1, no break between rounds (one round)",
			},
		},
		["Arena:TOKENS*"] = {
			{
				session = "S128",
				why = "DESIGN-17 §6: 1v1 win 10 / loss 4, 3v3 win 12 / loss 5, the first 3 matches of a UTC day x2; 3 matches a day at 50% wins = 3 x 7 x 2 = 42 a day, ok. 294 a week; 10 matches a day = 42 + 7 x 7 = 91 a day (the cap in 6.6 days)",
			},
		},
		["Arena:tokensWeekCap"] = {
			{
				session = "S128",
				why = "DESIGN-17 §6: 600 a week (Monday 00:00 UTC) = 2.04 weeks of the 3-matches-a-day income (294): the cap stops farming (about 15 matches a day for 6 days), not normal play",
			},
		},
		["Arena:SHOP*"] = {
			{
				session = "S128",
				why = "arena shop (DESIGN-17 §6) at 42 tokens a day (3 matches, 50%): 5 Return Stones 10 = 0.24 day (100 gold at the merchant); blessings 15 / 35 / 70 = 0.4 / 0.8 / 1.7 days (Heroic <= 2 days); frames 250 = 6 days, titles 400 / 600 = 9.5 / 14.3 days, the Gladiator aura 1200 = 28.6 days (4.1 weeks); everything bought here is bound",
			},
			{
				session = "2026-12-09",
				why = "owner: the arena shop felt useless; new groups. Upgrade (weekly limits, bound): Bonus Transmutation Stone 40 x2/week, Effect Transmutation Stone 60 x1 (the Dragon Shop sells them for 100 shards, 10 a day: the arena gives 3 a week, a side road), essence by the Huntmaster's bands once a week: 10 dust 15, 5 shards 50 (45-69), 1 crystal 80 (70+); at most 235 tokens a week = 39% of the 600 cap, the rest stays for looks. Looks only for tokens: Gladiator's Edge 1500, Gladiator's Barding (mount) 2000, Arena Star 2400 = 2.5 / 3.3 / 4 weeks at the cap, 5-8 weeks of 3 matches a day: the long goal of the arena. No Dragon Shard exchange, no stats",
			},
			{
				session = "2026-12-15",
				why = "shop audit (owner accepted): upgrades 25% cheaper (stone 30 x2, effect stone 45, dust 10, shards 40, crystal 60: at most 165 a week instead of 235) and Gladiator's Edge 1000 (was 1500): at 294 tokens a week (3 matches a day, 50% wins) the first look takes about 7 weeks instead of about 17 after the upgrades; the other looks stay the long goal",
			},
		},
		["Arena:BLESSING_PRICE*"] = {
			{
				session = "S128",
				why = "arena blessings of every line by rarity 1-3: 15 / 35 / 70 tokens = 0.4 / 0.8 / 1.7 days of 3 matches; the gold price 20 x rarity^2 (20 / 80 / 180) is not comparable, they are bound",
			},
		},
		["Arena:SHOP_MAX_BLESSING_RARITY"] = {
			{ session = "S128", why = "DESIGN-17 §6: blessings in the arena shop up to Heroic (rarity 3)" },
		},
		["Arena:SEASON_REWARDS*"] = {
			{
				session = "S128",
				why = "DESIGN-17 §6 season rewards: Diamond 150 and Master 300 Dragon Shards = about 2-4 of the smallest packs (100 SO), once a month for Diamond / Master; free shards for play, never sold",
			},
		},
		["Arena:seasonMinPlayed"] = {
			{
				session = "S128",
				why = "5 rated matches (1v1 + 3v3) in a season before any season reward (S128 decision): without it every character that queued once would get Bronze",
			},
		},
		-- S129 (DESIGN-17 §7): the Blood Moon
		["ScheduledEvents:*"] = {
			{
				session = "S129",
				why = "new module (DESIGN-17 §7): the Blood Moon Tuesday and Thursday 19:00 UTC (weekday 2 / 4, hour 19, minute 0), 30 min, warnings 10 min and 1 min before; quietBefore 600 s = no S101 world event in the 10 min before (S129 decision); points: player 10, Elite 1, Elite II 5, 0 for a victim 8+ levels lower, the same victim at most 2 times; rewards: participation from 5 points = 20 Arena Tokens (3.3% of the 600 week cap, outside it) + a Unique blessing (rarity 2), title for the region top 100 for 7 days, frame for the top 10, 100 Dragon Shards for the 1st place (the smallest shop pack); eliteChance 0.15 (S129 decision, odejście from eliteMul 1.5): open regions have no Elites, so a normal group respawning during the event comes back as one Elite with 0.15; a group killed at every respawn (30-45 s) brings about 7 Elites in 30 min, see BALANS.md Blood Moon",
			},
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: Blood Moon regions without the Meadows (levels 1-20): high levels could gank new players twice a week",
			},
		},
		-- S130 (DESIGN-17 §8): the Champion's Tournament
		["Arena:TOURNEY*"] = {
			{
				session = "S130",
				why = "new table (DESIGN-17 §8): 32 per bracket, at least 4, signups 18:00-18:50 UTC (open -3600, close -600 s), organizer 18:55 (-300), 120 s to accept, 4 fields on a tournament server; restBetween 30 s and hallWeeks 4 are S130 decisions. Rewards: a weekly reward for 1 of 32 in a bracket; 200 SO (champion) = about the price of an average cosmetic, 100 (finalist) and 50 (each semifinal loser) less, looks and the cosmetic shop's currency only; 30 Arena Tokens to every fighter who showed up = 5% of the 600 week cap (outside it, like the S129 event tokens); a 7-day title, an aura and a frame never sold",
			},
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: place shards x clamp(players / fullAt 16, minShare 0.25, 1); 4 friends in an empty bracket shared 400 shards a week",
			},
			-- 2026-12-15 turniej_wdr
			{
				session = "2026-12-15",
				why = 'owner 2026-12-15 (tournament audit P3/P4/P6/P7 accepted): signups all week (open -6 d 20 h = Sunday 00:00 PL), "I\'m here" 19:30-19:55 PL (close -1800, organizer -300 unchanged); a group under mergeBelow 8 confirmed merges with the next bracket (within cap 32); announcements 24 h and 1 h before (remind), 15 min before the confirmation ends (confirmWarn 1200); the Hall keeps hallKeep 260 champions a bracket (the full history), the board still shows hallWeeks 4. No reward number changed; a confirmed player of a cancelled group gets the existing participantTokens',
			},
		},
		["ScheduledEvents:list[2]*"] = {
			{
				session = "S130",
				why = "the Champion's Tournament slot (DESIGN-17 §8): Saturday 19:00 UTC (weekday 6, hour 19, minute 0), an upper bound of 3 h for a bracket of 32 on 4 fields (usually 45-90 min), no general warnings (the tournament announces its signups itself), no block of S101 world events (quietBefore 0)",
			},
			{
				session = "2026-12-15",
				why = "PvP audit 2026-12-15: the owner's time is Saturday 20:00 Polish time (2026-10-13); 19:00 UTC was 21:00 PL in summer. Slot 20:00 local with tz std 1 / dst 2 (EU rule, Logic/Schedule.utcOffset): 19:00 UTC in winter, 18:00 UTC in summer",
			},
		},
		-- S127 (DESIGN-17 §6): the arena server map; its level range is the arena's brackets (not a hunting ground)
		["Maps:byId.arena_pit*"] = {
			{
				session = "S127",
				why = "the arena server map arena_pit: levels 20-100 = Data/Arena brackets, built only on arena and tournament servers",
			},
		},
		-- S134: bosses 2.0 (no party scaling, big blows to dodge, party mechanics; docs/SESJE.md S134)
		["Bosses:HP_BASE"] = {
			{
				session = "S134",
				why = "new: the boss HP multiplier for every party (BossScaling.hpMultiplier() = 84 = the old 30 x 2.8 for 4 players); bosses 2.0 never scale with the party, 5 players beat a boss in 3.7-4.2 min, 3 in 5.3-6.2 (S134 E2)",
			},
		},
		["Bosses:SUMMON_PER_PLAYER"] = {
			{
				session = "S134",
				why = "removed: no extra helpers per player (bosses 2.0 do not get harder with a bigger party; S134 A2)",
			},
		},
		["Bosses:byId.grimrok.summons[1].count"] = {
			{
				session = "S134",
				why = "10 -> 8 for every party (was 10 + 2 per extra player): a party of 3 loses <= 0.91 HP per member per wave (<= 1.10), a lone player does not survive a wave on equal gear (S134 A2)",
			},
		},
		["Bosses:byId.grimrok.summons[2].count"] = {
			{
				session = "S134",
				why = "10 -> 8 for every party (was 10 + 2 per extra player): a party of 3 loses <= 0.91 HP per member per wave (<= 1.10), a lone player does not survive a wave on equal gear (S134 A2)",
			},
			{
				session = "2026-12-23",
				why = "bossy.pomysly B4: phase 3 is no second identical shield wave: two war drums call scouts every 8 s until silenced: 2 a call solo, 4 for a party (old wave 4 / 8 behind a shield)",
			},
		},
		["Bosses:byId.morvane.summons[1].count"] = {
			{
				session = "S134",
				why = "10 -> 8 for every party (was 10 + 2 per extra player): a party of 3 loses <= 0.91 HP per member per wave (<= 1.10), a lone player does not survive a wave on equal gear (S134 A2)",
			},
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Morvane P4): phase 2 = two Crypt Wardens (Elite skeleton guards) at two sarcophagi, no wave in phase 3",
			},
		},
		["Bosses:byId.morvane.summons[2].count"] = {
			{
				session = "S134",
				why = "10 -> 8 for every party (was 10 + 2 per extra player): a party of 3 loses <= 0.91 HP per member per wave (<= 1.10), a lone player does not survive a wave on equal gear (S134 A2)",
			},
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Morvane P4): phase 2 = two Crypt Wardens (Elite skeleton guards) at two sarcophagi, no wave in phase 3",
			},
		},
		["Bosses:byId.azgor.summons[1].count"] = {
			{
				session = "S134",
				why = "10 -> 8 for every party (was 10 + 2 per extra player): a party of 3 loses <= 0.91 HP per member per wave (<= 1.10), a lone player does not survive a wave on equal gear (S134 A2)",
			},
		},
		["Bosses:byId.azgor.summons[2].count"] = {
			{
				session = "S134",
				why = "10 -> 8 for every party (was 10 + 2 per extra player): a party of 3 loses <= 0.91 HP per member per wave (<= 1.10), a lone player does not survive a wave on equal gear (S134 A2)",
			},
		},
		["Bosses:byId.vaelgrath.summons[1].count"] = {
			{
				session = "S134",
				why = "10 -> 8 for every party (was 10 + 2 per extra player): a party of 3 loses <= 0.91 HP per member per wave (<= 1.10), a lone player does not survive a wave on equal gear (S134 A2)",
			},
		},
		["Bosses:byId.vaelgrath.summons[2].count"] = {
			{
				session = "S134",
				why = "10 -> 8 for every party (was 10 + 2 per extra player): a party of 3 loses <= 0.91 HP per member per wave (<= 1.10), a lone player does not survive a wave on equal gear (S134 A2)",
			},
		},
		["Bosses:byId.grimrok.attacks[groundSplitter]*"] = {
			{
				session = "S134",
				why = "new big blow to dodge: a line 40 x 6 at a random fighter, windup 1.8, 8.2 = ~75 % of a level 20 Mage's HP, cooldown 16 (G11)",
			},
		},
		["Bosses:byId.grimrok.attacks[boulder]*"] = {
			{
				session = "S134",
				why = "new split mechanic: a circle 6 under a random fighter, windup 3, 21 = ~200 % of a Mage shared by those inside (3 players 67 %, alone 122 % of the Fury Warrior's HP), nobody inside = 25 % on everyone; phases 2-3, cooldown 24",
			},
		},
		["Bosses:byId.morvane.attacks[soulReap]*"] = {
			{
				session = "S134",
				why = "new big blow to dodge: a cone 26 / 70 at a random fighter, windup 1.8, 6.2 = ~74 % of a level 45 Mage (the Warrior 69 % <= 70 %), phases 1-2 and cooldown 16 (G11)",
			},
		},
		["Bosses:byId.morvane.attacks[cryptBrand]*"] = {
			{
				session = "S134",
				why = "new mark mechanic: a random fighter marked for 5 s, then a circle 9 at its position: others 6 = ~70 %, the marked one x0.43 = ~30 %; phases 1-2, cooldown 22 (G11)",
			},
		},
		["Bosses:byId.morvane.attacks[requiem]*"] = {
			{
				session = "S134",
				why = "new channel mechanic: 5 s spell, broken by 1.2 % of the max HP (3 players in 3.8 s <= 4.5, alone on equal gear 5.6 s), staggered 3 s, else 7.7 = ~90 % of a Mage on everyone; phases 2-3, cooldown 36",
			},
		},
		["Bosses:byId.azgor.attacks[eruption]*"] = {
			{
				session = "S134",
				why = "new big blow to dodge: circles 7 under 3 random fighters, windup 2, 7.3 = ~73 % of a level 70 Mage (Warrior 69 %), phases 1-2 and cooldown 16 (G11)",
			},
		},
		["Bosses:byId.azgor.attacks[volcanoHeart]*"] = {
			{
				session = "S134",
				why = "new split mechanic: a circle 7, windup 3, 17.5 = ~175 % of a Mage shared (3 players 59 %, alone 116 % of the Fury Warrior, Mythic +9 96 %), nobody inside = 25 %; phases 1-2, cooldown 26",
			},
		},
		["Bosses:byId.azgor.attacks[cinderBrand]*"] = {
			{
				session = "S134",
				why = "new mark mechanic: 5 s, circle 10: others 7 = ~70 %, the marked one x0.43 = ~30 %; phases 2-3, cooldown 24",
			},
		},
		["Bosses:byId.vaelgrath.attacks[avalanche]*"] = {
			{
				session = "S134",
				why = "new big blow to dodge: a cone 30 / 90 at a random fighter, windup 2, 7 = ~74 % of a level 100 Mage (Warrior 69 %), phases 2-3, cooldown 14",
			},
		},
		["Bosses:byId.vaelgrath.attacks[iceComet]*"] = {
			{
				session = "S134",
				why = "new split mechanic: a circle 7, windup 3.2, 17.7 = ~180 % of a Mage shared (3 players 63 %, alone 116 % of the Fury Warrior, Mythic +9 96 %), nobody inside = 25 %; phases 1 and 3, cooldown 26 (G11)",
			},
		},
		["Bosses:byId.vaelgrath.attacks[frostTomb]*"] = {
			{
				session = "S134",
				why = "new mark mechanic: 5 s, circle 10: others 7.1 = ~75 %, the marked one x0.4 = ~30 %; phases 1-2, cooldown 24 (G11)",
			},
		},
		["Bosses:byId.vaelgrath.attacks[absoluteZero]*"] = {
			{
				session = "S134",
				why = "new channel mechanic (phase 3): 5 s, broken by 1.2 % of the max HP (3 players 4.1 s <= 4.5, alone on equal gear 5.1 s), staggered 3 s, else 8.6 = ~90 % of a Mage on everyone; cooldown 36",
			},
		},
		["Bosses:byId.grimrok.attacks[leap].windup"] = {
			{
				session = "S134",
				why = "big blow to dodge (avoid): windup 1.5 -> 1.8 (time to react on a phone), 6 -> 7.6 = ~70 % of a level 20 Mage, cooldown 13 -> 15 (G11 with the new attacks)",
			},
		},
		["Bosses:byId.grimrok.attacks[leap].damage"] = {
			{
				session = "S134",
				why = "big blow to dodge (avoid): windup 1.5 -> 1.8 (time to react on a phone), 6 -> 7.6 = ~70 % of a level 20 Mage, cooldown 13 -> 15 (G11 with the new attacks)",
			},
		},
		["Bosses:byId.grimrok.attacks[leap].cooldown"] = {
			{
				session = "S134",
				why = "big blow to dodge (avoid): windup 1.5 -> 1.8 (time to react on a phone), 6 -> 7.6 = ~70 % of a level 20 Mage, cooldown 13 -> 15 (G11 with the new attacks)",
			},
		},
		["Bosses:byId.grimrok.attacks[whirlwind].windup"] = {
			{
				session = "S134",
				why = "big blow to dodge (phase 3, circle 10 around the boss): windup 1.6 -> 2, 7 -> 9.2 = ~85 % of a Mage, cooldown 10 -> 14 (G11)",
			},
		},
		["Bosses:byId.grimrok.attacks[whirlwind].damage"] = {
			{
				session = "S134",
				why = "big blow to dodge (phase 3, circle 10 around the boss): windup 1.6 -> 2, 7 -> 9.2 = ~85 % of a Mage, cooldown 10 -> 14 (G11)",
			},
		},
		["Bosses:byId.grimrok.attacks[whirlwind].cooldown"] = {
			{
				session = "S134",
				why = "big blow to dodge (phase 3, circle 10 around the boss): windup 1.6 -> 2, 7 -> 9.2 = ~85 % of a Mage, cooldown 10 -> 14 (G11)",
			},
		},
		["Bosses:byId.grimrok.attacks[sweep].damage"] = {
			{
				session = "S134",
				why = "6 -> 7.2: T-SK6 of the dungeon Healer 2.12 -> <= 2.0 (the big blows no longer hit the tank in the model)",
			},
		},
		["Bosses:byId.morvane.attacks[deathRing].windup"] = {
			{
				session = "S134",
				why = "big blow to dodge (safe centre): windup 2.2 -> 2.5, 5.8 -> 6.8 = ~80 % of a Mage, cooldown 15 -> 16 (G11)",
			},
		},
		["Bosses:byId.morvane.attacks[deathRing].damage"] = {
			{
				session = "S134",
				why = "big blow to dodge (safe centre): windup 2.2 -> 2.5, 5.8 -> 6.8 = ~80 % of a Mage, cooldown 15 -> 16 (G11)",
			},
		},
		["Bosses:byId.morvane.attacks[deathRing].cooldown"] = {
			{
				session = "S134",
				why = "big blow to dodge (safe centre): windup 2.2 -> 2.5, 5.8 -> 6.8 = ~80 % of a Mage, cooldown 15 -> 16 (G11)",
			},
		},
		["Bosses:byId.morvane.attacks[shadowBolt].damage"] = {
			{
				session = "S134",
				why = "4.5 -> 4.2: a regular attack <= 50 % of a level 45 Mage (49 %); cooldown 6 -> 7 (G11 with the new attacks)",
			},
		},
		["Bosses:byId.morvane.attacks[shadowBolt].cooldown"] = {
			{
				session = "S134",
				why = "4.5 -> 4.2: a regular attack <= 50 % of a level 45 Mage (49 %); cooldown 6 -> 7 (G11 with the new attacks)",
			},
		},
		["Bosses:byId.morvane.attacks[shadowBoltFast].damage"] = {
			{
				session = "S134",
				why = "4.5 -> 4.2 (<= 50 % of a Mage); cooldown 4 -> 6 (G11 in phase 3)",
			},
		},
		["Bosses:byId.morvane.attacks[shadowBoltFast].cooldown"] = {
			{
				session = "S134",
				why = "4.5 -> 4.2 (<= 50 % of a Mage); cooldown 4 -> 6 (G11 in phase 3)",
			},
		},
		["Bosses:byId.azgor.attacks[fireWave].windup"] = {
			{
				session = "S134",
				why = "big blow to dodge: windup 1.3 -> 1.8, 5.2 -> 7 = ~70 % of a level 70 Mage, cooldown 7 -> 10 and phases 1, 3 (phase 2 has the eruption and the volcano heart; G11)",
			},
		},
		["Bosses:byId.azgor.attacks[fireWave].damage"] = {
			{
				session = "S134",
				why = "big blow to dodge: windup 1.3 -> 1.8, 5.2 -> 7 = ~70 % of a level 70 Mage, cooldown 7 -> 10 and phases 1, 3 (phase 2 has the eruption and the volcano heart; G11)",
			},
		},
		["Bosses:byId.azgor.attacks[fireWave].cooldown"] = {
			{
				session = "S134",
				why = "big blow to dodge: windup 1.3 -> 1.8, 5.2 -> 7 = ~70 % of a level 70 Mage, cooldown 7 -> 10 and phases 1, 3 (phase 2 has the eruption and the volcano heart; G11)",
			},
		},
		["Bosses:byId.azgor.attacks[fireWave].phases[2]"] = {
			{
				session = "S134",
				why = "big blow to dodge: windup 1.3 -> 1.8, 5.2 -> 7 = ~70 % of a level 70 Mage, cooldown 7 -> 10 and phases 1, 3 (phase 2 has the eruption and the volcano heart; G11)",
			},
		},
		["Bosses:byId.azgor.attacks[fireWave].phases[3]"] = {
			{
				session = "S134",
				why = "big blow to dodge: windup 1.3 -> 1.8, 5.2 -> 7 = ~70 % of a level 70 Mage, cooldown 7 -> 10 and phases 1, 3 (phase 2 has the eruption and the volcano heart; G11)",
			},
		},
		["Bosses:byId.azgor.attacks[inferno].windup"] = {
			{
				session = "S134",
				why = "big blow to dodge (phase 3 ring): windup 2 -> 2.4, 6.6 -> 8 = ~80 % of a Mage, cooldown 14 -> 16 (G11)",
			},
		},
		["Bosses:byId.azgor.attacks[inferno].damage"] = {
			{
				session = "S134",
				why = "big blow to dodge (phase 3 ring): windup 2 -> 2.4, 6.6 -> 8 = ~80 % of a Mage, cooldown 14 -> 16 (G11)",
			},
		},
		["Bosses:byId.azgor.attacks[inferno].cooldown"] = {
			{
				session = "S134",
				why = "big blow to dodge (phase 3 ring): windup 2 -> 2.4, 6.6 -> 8 = ~80 % of a Mage, cooldown 14 -> 16 (G11)",
			},
		},
		["Bosses:byId.vaelgrath.attacks[tailSwipe].windup"] = {
			{
				session = "S134",
				why = "big blow to dodge: windup 1.2 -> 1.8, 4.1 -> 6.2 = ~70 % of a level 100 Mage, cooldown 9 -> 14, phases 1-2 (phase 3 has the glacial ring and the avalanche; G11)",
			},
		},
		["Bosses:byId.vaelgrath.attacks[tailSwipe].damage"] = {
			{
				session = "S134",
				why = "big blow to dodge: windup 1.2 -> 1.8, 4.1 -> 6.2 = ~70 % of a level 100 Mage, cooldown 9 -> 14, phases 1-2 (phase 3 has the glacial ring and the avalanche; G11)",
			},
		},
		["Bosses:byId.vaelgrath.attacks[tailSwipe].cooldown"] = {
			{
				session = "S134",
				why = "big blow to dodge: windup 1.2 -> 1.8, 4.1 -> 6.2 = ~70 % of a level 100 Mage, cooldown 9 -> 14, phases 1-2 (phase 3 has the glacial ring and the avalanche; G11)",
			},
		},
		["Bosses:byId.vaelgrath.attacks[tailSwipe].phases[3]"] = {
			{
				session = "S134",
				why = "big blow to dodge: windup 1.2 -> 1.8, 4.1 -> 6.2 = ~70 % of a level 100 Mage, cooldown 9 -> 14, phases 1-2 (phase 3 has the glacial ring and the avalanche; G11)",
			},
		},
		["Bosses:byId.vaelgrath.attacks[glacialRing].windup"] = {
			{
				session = "S134",
				why = "big blow to dodge (phase 3 ring): windup 2.2 -> 2.5, 6.2 -> 8.1 = ~85 % of a Mage, cooldown 15 -> 18 (G11)",
			},
		},
		["Bosses:byId.vaelgrath.attacks[glacialRing].damage"] = {
			{
				session = "S134",
				why = "big blow to dodge (phase 3 ring): windup 2.2 -> 2.5, 6.2 -> 8.1 = ~85 % of a Mage, cooldown 15 -> 18 (G11)",
			},
		},
		["Bosses:byId.vaelgrath.attacks[glacialRing].cooldown"] = {
			{
				session = "S134",
				why = "big blow to dodge (phase 3 ring): windup 2.2 -> 2.5, 6.2 -> 8.1 = ~85 % of a Mage, cooldown 15 -> 18 (G11)",
			},
		},
		["Bosses:byId.vaelgrath.attacks[wingBuffet].cooldown"] = {
			{
				session = "S134",
				why = "cooldown 11 -> 14 and phase 1 only: nine attacks in phase 3 starved each other (G11 0.35); phases 2-3 have the avalanche and the mechanics",
			},
		},
		["Bosses:byId.vaelgrath.attacks[wingBuffet].phases[2]"] = {
			{
				session = "S134",
				why = "cooldown 11 -> 14 and phase 1 only: nine attacks in phase 3 starved each other (G11 0.35); phases 2-3 have the avalanche and the mechanics",
			},
		},
		["Bosses:byId.vaelgrath.attacks[wingBuffet].phases[3]"] = {
			{
				session = "S134",
				why = "cooldown 11 -> 14 and phase 1 only: nine attacks in phase 3 starved each other (G11 0.35); phases 2-3 have the avalanche and the mechanics",
			},
		},
		["Bosses:byId.vaelgrath.attacks[frostBreath].cooldown"] = {
			{
				session = "S134",
				why = "8 -> 10: G11 with the new attacks (0.33 -> 0.58 of its rate in phase 3)",
			},
		},
		["Bosses:byId.azgor.hpMul"] = {
			{
				session = "S134",
				why = "1.25 -> 1.3: 3 players with nodes 5.13 -> 5.32 min (band 5-7.5), 5 players 4.08 (3-4.5) with HP no longer scaled by the party",
			},
		},
		["Bosses:byId.vaelgrath.hpMul"] = {
			{
				session = "S134",
				why = "1.3 -> 1.35: 3 players with nodes 5.13 -> 5.32 min (band 5-7.5), 5 players 4.24 (3-4.5) with HP no longer scaled by the party",
			},
		},
		["Progression:partyPoolPerMember"] = {
			{
				session = "S134b",
				why = "new: owner request 2026-10-15, the monster's EXP/gold pool +50 % per extra credited player, split equally (2: 150 % / 75 % each, 3: 200 % / 67 %, 5: 300 % / 60 %); solo unchanged",
			},
		},
		["Progression:partyCarryGap"] = {
			{
				session = "S134b",
				why = "new: a member more than 10 levels below the monster is carried, does not grow the pool and gets total / n (anti power-levelling of the S134b pool)",
			},
		},
		-- S134c: boss from boss level - 10 (full loot), a harder Invasion (docs/SESJE.md S134c)
		["Bosses:ENTRY_GAP"] = {
			{
				session = "S134c",
				why = "new: owner request 2026-10-15 (answer 1a), a character enters a boss dungeon from boss level - 10 (Grimrok 10, Morvane 35, Azgor 60, Vaelgrath 90; before - 5) to beat the boss together with stronger friends; = partyCarryGap of S134b, so a member on the entry level is not carried",
			},
		},
		["Bosses:QUEST_GAP"] = {
			{
				session = "S134c",
				why = "new: the old entry level (boss level - 5) kept for the boss quest, the weekly boss contract (S98 quest budget bands unchanged) and the lower winner's EXP rule (Exp.bossExpFor: below it the share of the own level a winner on the old entry level gets)",
			},
		},
		["Maps:byId.dungeon_*"] = {
			{
				session = "S134c",
				why = "the dungeon maps' minLevel = boss level - Bosses.ENTRY_GAP (the entry level shown on the map; before boss level - 5)",
			},
		},
		["Recipes:byId.stone_dungeon_*"] = {
			{
				session = "S134c",
				why = "the dungeon stones from the level the dungeon opens (boss level - Bosses.ENTRY_GAP; before boss level - 5)",
			},
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: the alchemist brews the everlasting dungeon stones (1,500 x the dungeon's level gold, 40 ore, 15 herbs, shards / crystals, 3 h) instead of the cheap ones the Portal Master sells for gold",
			},
		},
		["MonsterAbilities:byId.warlordCleave*"] = {
			{
				session = "S134c",
				why = "new: the Invasion commander's Warlord's Cleave, a big blow to dodge (S134 avoid): cone 16 / 100 deg at its target, windup 1.8, x7.5 = 0.65-0.74 of a Mage's HP at the event level (S134 band 0.60-0.85, Balance.targetsS134c), cooldown 12",
			},
		},
		["MonsterAbilities:byId.warlordLeap*"] = {
			{
				session = "S134c",
				why = "new: the Invasion commander's Warlord's Leap, a big blow to dodge: circle 8 under a random fighter, windup 2.0, x8.7 (the commander lands there), cooldown 16",
			},
		},
		["MonsterAbilities:byId.warlordRally*"] = {
			{
				session = "S134c",
				why = "new: the Invasion commander's Warlord's Command, the S134 split: circle 6 under a random fighter from 60 % HP, windup 3.0, x17.5 = 1.3-1.5 of a Mage's HP alone (kills), 0.43-0.50 each for 3 together (<= 0.60), nobody inside missAll 0.33 = 0.43-0.49 on everyone (<= 0.50), cooldown 24",
			},
		},
		["WorldEvents:kinds.invasion.duration"] = {
			{
				session = "S134c",
				why = "720 -> 900: bigger waves need more time; 3 players end in 0.46-0.61 of it (<= 0.8, Balance.invasion), solo on equal gear runs out of time (1.09-1.43)",
			},
		},
		["WorldEvents:kinds.invasion.waveEvery"] = {
			{
				session = "S134c",
				why = "80 -> 90 with the bigger waves (owner answer 4a)",
			},
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): removed: phaseEvery 120 (6 phases over 15 min, the commander at the latest at 600 s)",
			},
		},
		["WorldEvents:kinds.invasion.commanderAt"] = {
			{
				session = "S134c",
				why = "480 -> 630: the commander at the latest after 10.5 min of the 15 (the waves need longer)",
			},
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): removed: the commander comes with the last phase, at the latest (phases - 1) x phaseEvery = 600 s (Logic/WorldEvents.commanderLatest; S134c 630)",
			},
		},
		["WorldEvents:kinds.invasion.commanderGap"] = {
			{
				session = "S134c",
				why = "new: the gap after each of the commander's casts = Data/BossTuning.globalGap (the bosses 2.0 cadence)",
			},
		},
		["WorldEvents:kinds.invasion.wave*"] = {
			{
				session = "S134c",
				why = "owner answer 4a (about 10 a wave, up to about 25): base 10 + 3 per player, max 25, clusters of 5 (1 player 13, 3 players 19, 5 players 25; S101: 4 + 2, max 16, clusters of 4)",
			},
		},
		["WorldEvents:kinds.invasion.eliteWaves*"] = {
			{
				session = "S134c",
				why = "removed: replaced by elitesPerWave (an Elite in every wave, owner answer 4)",
			},
		},
		["WorldEvents:kinds.invasion.elitesPerWave*"] = {
			{
				session = "S134c",
				why = "new: Elites per wave 1 / 1 / 1 / 1 / 2 / 2 (owner answer 4: an Elite in every wave; S101: one in waves 3 and 6), plus one Elite II in the last wave (lastWaveElite2)",
			},
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): removed: Elites per phase (elitesPerPhase)",
			},
		},
		["WorldEvents:scale.commander*"] = {
			{
				session = "S134c",
				why = "owner answer 4c, no solo discount: one entry hp 1.6 / atk 1.0 for every party (bosses 2.0: a bigger party only has it easier; S101: hp 0.45-1.4, atk 0.85-1 by players); 3 players beat it in 60-80 s of the model, 5 in 33-45",
			},
		},
		["WorldEvents:reward.goldKills"] = {
			{
				session = "S134c",
				why = "12 -> 18 (+50 %) for the harder event; Full income (S109) blocks stay green",
			},
		},
		["WorldEvents:reward.chest.rarity*"] = {
			{
				session = "S134c",
				why = "owner answer 5 (a chance at an Epic = Legendary, the game has no Epic): Unique 60 / Heroic 37 / Legendary 3 (half the boss's base 6 %, an event every hour without a daily limit), never Mythic (S101: 80 / 20)",
			},
		},
		-- S134d invasion zone (owner 2026-10-20, docs/SESJE.md "S134d: Inwazja jako strefa"); session S156 = the ledger's
		-- numbered session after the S154 snapshot
		["WorldEvents:kinds.invasion.waves"] = {
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): removed: the waves became 6 intensity phases (phases)",
			},
		},
		["WorldEvents:kinds.invasion.minWaveGap"] = {
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): removed: minPhase 60",
			},
		},
		["WorldEvents:kinds.invasion.clearShare"] = {
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): removed: a phase ends early on phaseKills x the population killed in it",
			},
		},
		["WorldEvents:kinds.invasion.wave.*"] = {
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): removed: waves of 10 + 3 per player became a live population refilled in place (population)",
			},
		},
		["WorldEvents:kinds.invasion.phases"] = {
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): new: 6 intensity phases (owner: waves as phases over 15 min, each stronger)",
			},
		},
		["WorldEvents:kinds.invasion.phaseEvery"] = {
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): new: a phase lasts at most 120 s (1-3 players reach the commander at 600 s, 5 players at 490-600 s; 3 players end in 0.75-0.78 of 15 min, <= 0.8)",
			},
		},
		["WorldEvents:kinds.invasion.minPhase"] = {
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): new: a phase ends early at the soonest after 60 s (a big party does not rush the commander in 5 min)",
			},
		},
		["WorldEvents:kinds.invasion.phaseKills"] = {
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): new: a phase ends early once the party killed 1 x the population in it (5 players: 87-120 s a phase)",
			},
		},
		["WorldEvents:kinds.invasion.elitesPerPhase*"] = {
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): new: live Elites of the population by phase 0 / 1 / 1 / 2 / 2 / 3 (more Elites each phase), refilled first",
			},
		},
		["WorldEvents:kinds.invasion.elite2Phase"] = {
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): new: phase 5 brings one Elite II of the ground (it holds an early end of the phase), phase 6 the commander",
			},
		},
		["WorldEvents:kinds.invasion.population.*"] = {
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): new: owner 'many more monsters': live population min(60, 18 + 6 x players in the radius) = 24 / 36 / 48 for 1 / 3 / 5 (S134c waves 13 / 19 / 25), 60 the per-server cap of one event",
			},
		},
		["WorldEvents:kinds.invasion.refillEvery"] = {
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): new: the zone is topped up every 3 s",
			},
		},
		["WorldEvents:kinds.invasion.refillBatch"] = {
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): new: at most 8 monsters a refill (no pop-in of a whole population; technical)",
			},
		},
		["WorldEvents:kinds.invasion.mods.*"] = {
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): new: the zone's monsters (not the commander) hp x1.3, atk x1.2 (owner's e.g.): a pull + Elite of the zone 0.04-0.18 of the sustain for 3 players, solo ends on the edge (0.91-1.01 of the limit)",
			},
		},
		["WorldEvents:kinds.invasion.expMul"] = {
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): new: EXP of the zone's kills x1.4 (owner's e.g. x1.25 gave 0.92-1.01 of grinding the same ground with potions, the commander's part kills slower): 3 players 1.02-1.11 x potion grinding, 4.2-5.4 x resting grinding (Balance.targetsS134c S134d rows)",
			},
		},
		["WorldEvents:kinds.invasion.zone.*"] = {
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): new: the zone (owner: spawn in one area, no long runs): radius 70, 28 spread spawn points from 16 to 64 studs, none within 18 of a player, aggro 25, soft leash 30 from the own spot, hard leash to radius + 15 from the centre, points 18 above / below the centre dropped",
			},
			{
				session = "S160",
				why = "owner 2026-10-21 (everyone who enters the Invasion zone gets attacked): zone aggro 25 -> 40 for any player inside the circle (no level rule; world event monsters are never level-locked), spread 10 studs per zone monster already on a player so the zone shares its monsters out; aggro only, no damage, HP or EXP change",
			},
		},
		["WorldEvents:kinds.invasion.radius"] = {
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): 160 -> 100: participants, heals and the population count within the zone + 30",
			},
		},
		["WorldEvents:kinds.invasion.leash"] = {
			{
				session = "S156",
				why = "S134d invasion zone (owner 2026-10-20, commit S134d; ledger session S156 because the snapshot is S154): 120 -> 100: the commander's leash from the centre (the zone + 30)",
			},
		},
		-- S134d: fight back, Auto Potions, Auto Hunt (docs/SESJE.md S134d)
		["Config:AutoPotion*"] = {
			{
				session = "S134d",
				why = "new: Auto Potions thresholds 10-90 % in steps of 5 (0 = off), defaults HP 50 / class resource 30, loop 0.25 s (the potion cooldown of PotionService decides how often it drinks), 'no potion' said at most every 60 s per kind; no pace number (the same potions and cooldown as the key)",
			},
		},
		["Config:AutoGrind*"] = {
			{
				session = "S134d",
				why = "new: Auto Hunt (owner 2026-10-15): at most 3 h a UTC day (answer 4c 'a few hours'; a capped day = about 1.7 h of hand play at x0.7 and 0.8 walking efficiency), Scroll of the Hunt 30 min, ordinary monsters of the ground within 10 levels (= Config.Lure.levelGap), seek 60 studs, stops: Elite II / boss within 90, HP under 30 % without Auto Potions, 1 free slot with autoLoot, no kill for 180 s, 40 studs off the ground; tick 1 s, bank saved every 60 s, a group visited within 12 studs (technical)",
			},
			{
				session = "2026-12-11",
				why = "owner 2026-12-11 ('hits once and runs off'): the target is fought until it dies; only one whose HP has not gone down for 20 s (unreachable) is given up and left alone 30 s (technical, no pace number)",
			},
			-- walka-A
			{
				session = "2026-12-15",
				why = "walka-A (audit walka-autoatak P4/P5, owner 2026-12-15): no kill for 60 s ends the hunt (180 s burned paid time), up to 3 marked skills cast by the hunt, a marked heal only under 60 % HP (no pace number: the reward share keeps EXP per hour)",
			},
		},
		["Progression:autoGrindExpPct"] = {
			{
				session = "S134d",
				why = "new: owner answer 4d, EXP of kills while Auto Hunt walks for the player x0.7 (source autoGrind, outside the weekly EXP ranking); pace solo 1-100 unchanged (hand play)",
			},
			-- walka-A
			{
				session = "2026-12-15",
				why = "walka-A (SPOJNE pkt 16, decision S134d kept): the hunt casts 1-3 marked skills, fights are 1.2x shorter (FightSim.SKILL_DPS); per kill fight + rest + break + walk (tests/Balance.pace, 4 classes, levels 10-40) falls to 0.86, so x0.7 -> x0.6 keeps EXP and gold per hour of the hunt as before (the audit's 35-40 % read SKILL_DPS as x2.2)",
			},
		},
		["Progression:autoGrindGoldPct"] = {
			{
				session = "S134d",
				why = "new: gold of kills while hunting x0.7 like the EXP (AFK gold would flood the economy); item drops unchanged",
			},
			-- walka-A
			{
				session = "2026-12-15",
				why = "walka-A (SPOJNE pkt 16, decision S134d kept): the hunt casts 1-3 marked skills, fights are 1.2x shorter (FightSim.SKILL_DPS); per kill fight + rest + break + walk (tests/Balance.pace, 4 classes, levels 10-40) falls to 0.86, so x0.7 -> x0.6 keeps EXP and gold per hour of the hunt as before (the audit's 35-40 % read SKILL_DPS as x2.2)",
			},
		},
		["Items/Consumables:[scroll_hunt]*"] = {
			{
				session = "S134d",
				why = "new: Scroll of the Hunt (boss loot only, bound, noSell; sell price 1 is never paid), +30 min of Auto Hunt",
			},
		},
		["LootTables:bosses.grimrok.materials[scroll_hunt]*"] = {
			{
				session = "S134d",
				why = "new: Scroll of the Hunt 15 % per winner (the free way to Auto Hunt: 3 runs a day = 0.45 scrolls = about 13 min a day, slower than buying)",
			},
		},
		["LootTables:bosses.morvane.materials[scroll_hunt]*"] = {
			{
				session = "S134d",
				why = "new: Scroll of the Hunt 20 % per winner (3 runs = 0.6 scrolls = about 18 min a day)",
			},
		},
		["LootTables:bosses.azgor.materials[scroll_hunt]*"] = {
			{
				session = "S134d",
				why = "new: Scroll of the Hunt 25 % per winner (3 runs = 0.75 scrolls = about 22 min a day)",
			},
		},
		["LootTables:bosses.vaelgrath.materials[scroll_hunt]*"] = {
			{
				session = "S134d",
				why = "new: Scroll of the Hunt 30 % per winner (3 runs = 0.9 scrolls = about 27 min a day)",
			},
		},
		-- S134e: Crushing Blow of the Elite II, no more free kiting, Heavy Blow of the Elite (docs/SESJE.md S134e)
		["MonsterAbilities:byId.crush*"] = {
			{
				session = "S134e",
				why = "new: owner 2026-10-15 (a blow that nearly one-shots at the monster's level advantage): circle 9 frozen under the target, announced up to 45 studs (past the Mage's 35), windup 2.2, x10.8 never a crit = 0.61-0.79 of a Mage's HP at the Elite II's level, <= 0.94 at 5 levels below, 1.27-1.60 at 10 below (Balance.targetsS134e); gap ramp +2 %/level for 1-5 levels (the flameSmith Mage 5 below at 0.94 <= 0.95, the Warrior 10 below >= 0.85), cooldown 16, first after 6-9 s",
			},
		},
		["MonsterAbilities:byId.pounce*"] = {
			{
				session = "S134e",
				why = "new: Pounce at a target fleeing for 2.5 s, 12-45 studs away: circle 6 under it, windup 1.4, x3.2 (about 0.20 of a Mage's HP at the level), the Elite II lands there (not in a safe zone, not past its hard leash), cooldown 10",
			},
		},
		["MonsterAbilities:byId.heavyBlow*"] = {
			{
				session = "S134e",
				why = "new: the Elite's Heavy Blow, a cone 10 / 90 deg to dodge, windup 1.8 (the S134 avoid rule; the session's 1.6 was below it), x7 never a crit (0.40-0.42 of a Mage's HP at the Elite's level, 0.70-0.83 at 10 below; x6 gave 0.34-0.36 under the 0.35-0.50 aim), cooldown 14; dodged in the model (S32 Elite rows unchanged)",
			},
		},
		["MonsterAbilities:KITS*"] = {
			{
				session = "S134e",
				why = "new: the kits: Elite II Crushing Blow + Pounce, 2.5 s after each blow, fleeing = 2.5 s out of reach, the throw at a fleeing target up to 42 studs every attack interval x1.3, x1.25 +30 %/level of the monster's advantage up to 15 levels (a kiting solo 15 below dies even dodging every telegraph: one or two throws between two potions, Balance.elite2Kite); Elite Heavy Blow",
			},
		},
		["Combat:elite2RespawnBase"] = {
			{
				session = "S134e",
				why = "480 -> 300: owner 2026-10-15 ('too long a wait for the Elite II', answer a): level 66 cave about 8 min instead of about 21",
			},
		},
		["Combat:elite2RespawnPerLevel"] = {
			{
				session = "S134e",
				why = "12 -> 3 with the base: level 20 ~6 min, 100 ~10 min (was ~12 / ~28); loot per hour checked in balance.spec (S33 / S84 rows)",
			},
		},
		["Rarities:get.f(1).legendaryEffects"] = {
			{
				session = "S134g",
				why = "new / removed: S134g: the legendary / mythic lines became skill effects (Data/ItemEffects, owner 2026-10-15): legendaryLines / mythicLines -> legendaryEffects / mythicEffects (Legendary 1, Mythic 1 legendary + 1 mythic)",
			},
		},
		["Rarities:get.f(1).legendaryLines"] = {
			{
				session = "S134g",
				why = "new / removed: S134g: the legendary / mythic lines became skill effects (Data/ItemEffects, owner 2026-10-15): legendaryLines / mythicLines -> legendaryEffects / mythicEffects (Legendary 1, Mythic 1 legendary + 1 mythic)",
			},
		},
		["Rarities:get.f(1).mythicEffects"] = {
			{
				session = "S134g",
				why = "new / removed: S134g: the legendary / mythic lines became skill effects (Data/ItemEffects, owner 2026-10-15): legendaryLines / mythicLines -> legendaryEffects / mythicEffects (Legendary 1, Mythic 1 legendary + 1 mythic)",
			},
		},
		["Rarities:get.f(1).mythicLines"] = {
			{
				session = "S134g",
				why = "new / removed: S134g: the legendary / mythic lines became skill effects (Data/ItemEffects, owner 2026-10-15): legendaryLines / mythicLines -> legendaryEffects / mythicEffects (Legendary 1, Mythic 1 legendary + 1 mythic)",
			},
		},
		["Rarities:get.f(20).legendaryEffects"] = {
			{
				session = "S134g",
				why = "new / removed: S134g: the legendary / mythic lines became skill effects (Data/ItemEffects, owner 2026-10-15): legendaryLines / mythicLines -> legendaryEffects / mythicEffects (Legendary 1, Mythic 1 legendary + 1 mythic)",
			},
		},
		["Rarities:get.f(20).legendaryLines"] = {
			{
				session = "S134g",
				why = "new / removed: S134g: the legendary / mythic lines became skill effects (Data/ItemEffects, owner 2026-10-15): legendaryLines / mythicLines -> legendaryEffects / mythicEffects (Legendary 1, Mythic 1 legendary + 1 mythic)",
			},
		},
		["Rarities:get.f(20).mythicEffects"] = {
			{
				session = "S134g",
				why = "new / removed: S134g: the legendary / mythic lines became skill effects (Data/ItemEffects, owner 2026-10-15): legendaryLines / mythicLines -> legendaryEffects / mythicEffects (Legendary 1, Mythic 1 legendary + 1 mythic)",
			},
		},
		["Rarities:get.f(20).mythicLines"] = {
			{
				session = "S134g",
				why = "new / removed: S134g: the legendary / mythic lines became skill effects (Data/ItemEffects, owner 2026-10-15): legendaryLines / mythicLines -> legendaryEffects / mythicEffects (Legendary 1, Mythic 1 legendary + 1 mythic)",
			},
		},
		["Rarities:get.f(20).rangeMul"] = {
			{
				session = "S134g",
				why = "1.2 -> 1.1: the lines of a Mythic about Heroic +10 % (ItemScore Mythic / Heroic 1.081-1.099, band 1.08-1.12); baseMul 1.22 kept (1.21 gave weapons 1.077)",
			},
		},
		["Rarities:list[2].legendaryEffects"] = {
			{
				session = "S134g",
				why = "new / removed: S134g: the legendary / mythic lines became skill effects (Data/ItemEffects, owner 2026-10-15): legendaryLines / mythicLines -> legendaryEffects / mythicEffects (Legendary 1, Mythic 1 legendary + 1 mythic)",
			},
		},
		["Rarities:list[2].legendaryLines"] = {
			{
				session = "S134g",
				why = "new / removed: S134g: the legendary / mythic lines became skill effects (Data/ItemEffects, owner 2026-10-15): legendaryLines / mythicLines -> legendaryEffects / mythicEffects (Legendary 1, Mythic 1 legendary + 1 mythic)",
			},
		},
		["Rarities:list[2].mythicEffects"] = {
			{
				session = "S134g",
				why = "new / removed: S134g: the legendary / mythic lines became skill effects (Data/ItemEffects, owner 2026-10-15): legendaryLines / mythicLines -> legendaryEffects / mythicEffects (Legendary 1, Mythic 1 legendary + 1 mythic)",
			},
		},
		["Rarities:list[2].mythicLines"] = {
			{
				session = "S134g",
				why = "new / removed: S134g: the legendary / mythic lines became skill effects (Data/ItemEffects, owner 2026-10-15): legendaryLines / mythicLines -> legendaryEffects / mythicEffects (Legendary 1, Mythic 1 legendary + 1 mythic)",
			},
		},
		["Rarities:list[3].legendaryEffects"] = {
			{
				session = "S134g",
				why = "new / removed: S134g: the legendary / mythic lines became skill effects (Data/ItemEffects, owner 2026-10-15): legendaryLines / mythicLines -> legendaryEffects / mythicEffects (Legendary 1, Mythic 1 legendary + 1 mythic)",
			},
		},
		["Rarities:list[3].legendaryLines"] = {
			{
				session = "S134g",
				why = "new / removed: S134g: the legendary / mythic lines became skill effects (Data/ItemEffects, owner 2026-10-15): legendaryLines / mythicLines -> legendaryEffects / mythicEffects (Legendary 1, Mythic 1 legendary + 1 mythic)",
			},
		},
		["Rarities:list[3].mythicEffects"] = {
			{
				session = "S134g",
				why = "new / removed: S134g: the legendary / mythic lines became skill effects (Data/ItemEffects, owner 2026-10-15): legendaryLines / mythicLines -> legendaryEffects / mythicEffects (Legendary 1, Mythic 1 legendary + 1 mythic)",
			},
		},
		["Rarities:list[3].mythicLines"] = {
			{
				session = "S134g",
				why = "new / removed: S134g: the legendary / mythic lines became skill effects (Data/ItemEffects, owner 2026-10-15): legendaryLines / mythicLines -> legendaryEffects / mythicEffects (Legendary 1, Mythic 1 legendary + 1 mythic)",
			},
		},
		["Rarities:list[4].baseMul"] = {
			{
				session = "S134g",
				why = "1.16 -> 1.17: owner 2026-10-15 (a Legendary L36 beat a Heroic L48): stats about Heroic +5 % (ItemScore Legendary / Heroic 1.039-1.053, Balance.targetsS134g stats 1.03-1.07; at 1.16 a Hunter bow L45 had 1.030); the edge is one skill effect",
			},
		},
		["Rarities:list[4].legendaryEffects"] = {
			{
				session = "S134g",
				why = "new / removed: S134g: the legendary / mythic lines became skill effects (Data/ItemEffects, owner 2026-10-15): legendaryLines / mythicLines -> legendaryEffects / mythicEffects (Legendary 1, Mythic 1 legendary + 1 mythic)",
			},
		},
		["Rarities:list[4].legendaryLines"] = {
			{
				session = "S134g",
				why = "new / removed: S134g: the legendary / mythic lines became skill effects (Data/ItemEffects, owner 2026-10-15): legendaryLines / mythicLines -> legendaryEffects / mythicEffects (Legendary 1, Mythic 1 legendary + 1 mythic)",
			},
		},
		["Rarities:list[4].mythicEffects"] = {
			{
				session = "S134g",
				why = "new / removed: S134g: the legendary / mythic lines became skill effects (Data/ItemEffects, owner 2026-10-15): legendaryLines / mythicLines -> legendaryEffects / mythicEffects (Legendary 1, Mythic 1 legendary + 1 mythic)",
			},
		},
		["Rarities:list[4].mythicLines"] = {
			{
				session = "S134g",
				why = "new / removed: S134g: the legendary / mythic lines became skill effects (Data/ItemEffects, owner 2026-10-15): legendaryLines / mythicLines -> legendaryEffects / mythicEffects (Legendary 1, Mythic 1 legendary + 1 mythic)",
			},
		},
		["Rarities:list[4].rangeMul"] = {
			{
				session = "S134g",
				why = "1.1 -> 1.05: the lines of a Legendary about Heroic +5 % (the legendary line is gone; with rangeMul 1.1 and the 4th line it was +25-42 % power over Common, Heroic +15-26 %)",
			},
		},
		-- S134g: Legendary and Mythic with skill effects instead of the legendary / mythic lines (docs/SESJE.md S134g)
		["ItemEffects:*"] = {
			{
				session = "S134g",
				why = "new module: 36 skill effects (6 legendary + 3 mythic per class) on today's skills of the DESIGN-18 roles and pools; bp numbers fixed (they grow with the skill, never with the item), from the session plan and the skills' own breakpoints (echo 30-40 %, split 3 x 35 %, execute 25 %, splash 25-30 %, lifesteal 15-20 %, pull 8-14 studs, Charge stun +0.7 s); score = ItemScore estimate, legendary 3-5 % of an axis, mythic 6-7 % (like the STATY 14 trait estimates)",
			},
		},
		["Items/Uniques:*"] = {
			{
				session = "S134g",
				why = "G: each named Mythic's legendary line (fixedBonuses[4], leg_*; the Fang's basicDmg 4) became two fixed skill effects like a rolled Mythic; UNIQUE_MUL 1.3 -> 1.26 (the rolled Mythic lost its 3 extra lines, so the named items stood at 1.03-1.10 of it) and Grimrok's cleaver physAtk 7 -> 6, str 8 -> 6, totem vit 8 -> 6, hpPct 6 -> 5, Vaelgrath's eye magAtk 8.5 -> 8, int 32 -> 29, scale hpPct 8 -> 7: named power 1.03-1.08 of the expected Mythic (S88 D4 band 1.00-1.08)",
			},
		},
		-- S134h: Elite II loot assigned to the kind, two Elite IIs in every cave (docs/SESJE.md S134h)
		["LootTables:ELITE2_BANDS*"] = {
			{
				session = "S134h",
				why = "new table: two level bands per region (7-14, 14-20, 21-33, 33-45, 46-58, 58-70, 71-86, 86-100); in every band the Elite IIs of the caves together drop all nine slot groups (tests/elite2loot.spec)",
			},
		},
		["Rarities:itemDrops.elite2.min"] = {
			{
				session = "S134h",
				why = "2 -> 1: two Elite IIs in every cave (each with its own respawn) instead of one; 1-2 items a kill keep the Heroics and Legendaries for the class per hour of a cave at 1.18-1.22 of before (Balance.targetsS134h 0.85-1.25)",
			},
		},
		["Rarities:itemDrops.elite2.max"] = {
			{
				session = "S134h",
				why = "3 -> 2: with the min 1-2 items a kill (see min)",
			},
		},
		["LootTables:byId.ashOrc.variantMaterials.elite2[essence_shard].chance"] = {
			{
				session = "S134h",
				why = "0.8 -> 0.4 (every kind's table shares VARIANT_MATERIALS): two Elite IIs a cave, crystal equivalents per hour 1.12 of before (<= 1.25)",
			},
		},
		["LootTables:byId.ashOrc.variantMaterials.elite2[essence_crystal].chance"] = {
			{
				session = "S134h",
				why = "0.3 -> 0.15: halved with the shards (two Elite IIs a cave)",
			},
		},
		["LootTables:byId.ashOrc.variantMaterials.elite2[scroll_protection].chance"] = {
			{
				session = "S134h",
				why = "0.08 -> 0.04: halved with the essence (two Elite IIs a cave: the same protection scrolls per hour as one before)",
			},
		},
		-- S134i: Elite II hideouts on the region maps (docs/SESJE.md S134i)
		["Areas/meadows:lairs*"] = {
			{
				session = "S134i",
				why = "new table: two hideouts (Snarers' Camp 7-8 in Toad Pond with the Mire Queen, Poachers' Pen 9-11 in the Old Forest with the boar Elite II), levels within their areas; the Elite II on the top level within its kind (8, 10) so the S32 Elite II rows hold (the wolf, lynx and brown bear are too strong)",
			},
		},
		["Areas/duskwood:lairs*"] = {
			{
				session = "S134i",
				why = "new table: three hideouts 30-32 (rot ent), 35-37 (bog serpent: the swamp troll fails the duo / trio Elite II rows), 42-44 (blood bat), one band each but 33-45 with two (band hour 1.33 of the caves alone, <= 1.35)",
			},
		},
		["Areas/ashen:lairs*"] = {
			{
				session = "S134i",
				why = "new table: three hideouts 55-57 (fire golem; 56-58 reached the 58-70 band, then three hideouts there: 1.78 of the caves), 62-64 (basilisk), 67-69 (desert mummy)",
			},
		},
		["Areas/frostpeak:lairs*"] = {
			{
				session = "S134i",
				why = "new table: three hideouts 73-75 (snow leopard), 83-85 (ice mammoth; 86-88 sat in both 71-86 and 86-100), 93-95 (dragonspawn)",
			},
		},
		["Combat:lairElite2RespawnMul"] = {
			{
				session = "S134i",
				why = "new: a hideout's Elite II respawns 1.5 x slower than a cave's of its top level (no red zone, near a road): Heroics / Legendaries for the class per hour of every band 1.00-1.35 of the caves alone (Balance.targetsS134i <= 1.35), one hideout 0.65-0.69 of one cave Elite II of its band (<= 1)",
			},
		},
		["Config:Reroll*"] = {
			{
				session = "S160k",
				why = 'new effectGoldMul 3 and effectEssence dust 4 / 6 (Legendary / Mythic) (owner 2026-10-21): "Change effect" of one skill effect costs gold, essence and a Stone of Effect Transmutation together, no growth (the stone\'s 10 a day is the cap); outside the pace model like the bonus reroll',
			},
			{
				session = "S156",
				why = "new allGoldMul 3 (owner 2026-10-20): the Scroll of Transformation rerolls every regular line for 3 attempts' gold and counts one attempt (the scroll replaces the essence)",
			},
			{
				session = "S134j",
				why = "new: bonus reroll at the smith, essence dust 1 / 1 / 2 / 3 (Unique / Heroic / Legendary / Mythic), gold ilvl x goldPerIlvl x 1.8, +25% an attempt up to x3: 10 attempts 0.8-1.0 h at L20 (Unique) and 1.2-3.4 h at L45-100 (Heroic / Legendary / Mythic), the sink of 10 attempts on every worn item 24-34% of the band's essence, a stone on a capped attempt 6-8% of 2 h (x4 and Mythic 4 dust put it at 10-14%; Balance.targetsS134j); shards or crystals put 10 attempts at 8-60 h",
			},
		},
		["Items/Consumables:[transmute_scroll]*"] = {
			{
				session = "S156",
				why = "new item (owner 2026-10-20): Scroll of Transformation (premium shop, 1 a day): price 1 with noSell, stack 999, level 1",
			},
		},
		["Items/Consumables:[effect_stone]*"] = {
			{
				session = "S160k",
				why = "new item (owner 2026-10-21): Stone of Effect Transmutation (premium shop, 10 a day): price 1 with noSell, stack 999, level 1",
			},
		},
		["Items/Consumables:[stone_return_perm]*"] = {
			{
				session = "S160k",
				why = "new item (owner 2026-10-21): the Portal Master's everlasting Stone of Return (Data/PortalShop, never used up): price 1 with noSell, stack 999, level 1",
			},
		},
		["Items/Consumables:[stone_map_perm]*"] = {
			{ session = "S160k", why = "new item: the everlasting Map Stone (as stone_return_perm)" },
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): the Everlasting Map Stone becomes the Everlasting Stone of Travel (also every old everlasting dungeon stone, set to its dungeon); its own sign",
			},
		},
		["Items/Consumables:[stone_dungeon_perm]*"] = {
			{ session = "S160k", why = "new item: the everlasting Dungeon Stone (as stone_return_perm)" },
		},
		["Items/Consumables:[stone_dungeon_meadows_perm]*"] = {
			{
				session = "S160k",
				why = "new item: the everlasting Dungeon Stone of the Meadows (as stone_return_perm)",
			},
		},
		["Items/Consumables:[stone_dungeon_duskwood_perm]*"] = {
			{ session = "S160k", why = "new item: the everlasting Dungeon Stone of Duskwood (as stone_return_perm)" },
		},
		["Items/Consumables:[stone_dungeon_ashen_perm]*"] = {
			{
				session = "S160k",
				why = "new item: the everlasting Dungeon Stone of the Ashen Wastes (as stone_return_perm)",
			},
		},
		["Items/Consumables:[stone_dungeon_frostpeak_perm]*"] = {
			{
				session = "S160k",
				why = "new item: the everlasting Dungeon Stone of the Frost Peaks (as stone_return_perm)",
			},
		},
		["Items/Consumables:[reroll_stone]*"] = {
			{
				session = "S134j",
				why = "new item: Stone of Transmutation (premium shop, 1 a day): price 1 with noSell (never sold, like scroll_hunt), stack 999, level 1",
			},
		},
		-- S134k (docs/DESIGN-15.md §3.3): hunting contracts on a monster kind, Hunter's Marks and the Huntmaster's shop
		["Quests/Contracts:byId.*"] = {
			{
				session = "S134k",
				why = "regenerated list: n = the kills of one monster kind (max(minKindKills, round(killsAt x the kind's share of the area))), a contract takes 0.95-1.19 x the S99 time on 4-99 (Balance.targetsS134k time); reward.marks = Logic/Contracts.marksFor(L) (2-11, +10 on every 10th, 738 over 1-99); EXP and gold unchanged",
			},
		},
		["Quests/Contracts:RULES.minKindKills"] = {
			{
				session = "S134k",
				why = "new: at least 4 kills of the kind (6, the start, made contracts 5 and 8 1.8-4.3 x as long as in S99; 4 keeps every level 4-99 <= 1.2 x)",
			},
		},
		["Quests/Contracts:RULES.minKindShare"] = {
			{
				session = "S134k",
				why = "new: a kind under 20% of the area's normal monsters is not the target while the area has another (the Bandit of the Crow Field, 8%: 2 kills took 25 kills of the area)",
			},
		},
		["Quests/Contracts:RULES.marks*"] = {
			{
				session = "S134k",
				why = "new: Hunter's Marks per contract base 2 + 1 per 10 levels + 10 on every 10th (2 / 13 / 14 / 6 / 19 / 11 at L1 / 10 / 20 / 45 / 70 / 99, 738 over 1-99): 10-15 marks an hour of contracts of the own level (decade mean), the shop's value of that hour 6-13% of its gold (Balance.targetsS134k value)",
			},
		},
		-- S137 (DESIGN-18): skill points per weapon pool instead of ranks from the level
		["Progression:skillPoints.perLevel"] = {
			{
				session = "S137",
				why = "new (DESIGN-18 §3.1, owner 2026-10-15): one skill point per level in every weapon pool, one point = one rank, the old rank curve (Skills.rankAt) is the limit",
			},
		},
		["Progression:skillPoints.bonus"] = {
			{
				session = "S137",
				why = "new: +7 points in every pool (27 at 20, 107 at 100) so the reference builds of 1-20 keep the ranks of the old automatic curve (balance1_20.spec without ALLOWED_1_20_DIFFS, session rule 5): path skills cost skill points too and the base build needs 27 ranks at 19-20 (bonus 6 left 4 diffs, the Warrior base's Fortitude)",
			},
		},
		["Progression:freeRespecLevel"] = {
			{
				session = "S137",
				why = "new (DESIGN-18 §3.2, owner 2026-10-15): below level 20 a rank refund and the full reset are free anywhere out of combat",
			},
		},
		["Progression:rankRefundGold"] = {
			{
				session = "S137",
				why = "new (DESIGN-18 §3.1): from level 20 one rank back costs 10 x level gold (200 at 20, 1000 at 100), in town or at a dungeon gate",
			},
		},
		["Skills/init:HOTBAR_SLOTS"] = {
			{
				session = "S137",
				why = "10 -> 8 (DESIGN-18 §4.1, owner 2026-10-15): 8 slots per weapon pool, keys 1-8; migration 12 keeps the old bar's first 8 slots",
			},
			{
				session = "S156",
				why = "8 -> 10 (owner 2026-10-20: the pools have more actives than 8): keys 1-9 and 0, bars keep their slots",
			},
		},
		["Skills/init:MODEL_BAR"] = {
			{
				session = "S156",
				why = "new: the balance model keeps casting the first 8 actives of a build (S146-S147 tuning) with 10 bar slots",
			},
		},
		["Config:SkillPools.swapLock"] = {
			{
				session = "S137",
				why = "new (DESIGN-18 §4.1): a weapon pool switched in combat refuses casts for 2 s (no cooldown is reset by switching)",
			},
		},
		["SkillPools/init:*"] = {
			{
				session = "S137",
				why = "new module (DESIGN-18 §5): the shared ladder, school S1 1, A1 3, K1 6, O1 10, S2 15, P1 20, A2 26, K2 33, S3 40, P2 50, U 60, common C1 4, C2 12, C3 30, C4 45; asserted for classes past their transitional pools (S140-S145)",
			},
		},
		["SkillPools/Cleric:*"] = {
			{ session = "S137", why = "new module (DESIGN-18 §4.2): pool version 1 (light, hammer; transitional)" },
		},
		["SkillPools/Hunter:*"] = {
			{ session = "S137", why = "new module (DESIGN-18 §4.2): pool version 1 (bow, crossbow; transitional)" },
		},
		["SkillPools/Mage:*"] = {
			{
				session = "S137",
				why = "new module (DESIGN-18 §4.2): pool version 1 (fire, ice, lightning; transitional)",
			},
		},
		["SkillPools/Warrior:*"] = {
			{ session = "S137", why = "new module (DESIGN-18 §4.2): pool version 1 (onehand, twohand; transitional)" },
		},
		["HuntShop:*"] = {
			{
				session = "S134k",
				why = "new module: the Huntmaster's shop for Hunter's Marks: 5 potions of the level's quality 4 / 6 / 10 / 20 marks (50-175 gold a mark), 5 Return Stones 4, 2 Map Stones 16, Fortune blessings 6 / 14 / 30, essence 10 dust a week (8), 5 shards a week 45-69 (6 each), 1 crystal a week from 70 (15): 1-10% of 14 h of the band's essence; Hunter's Chest (Unique) 60 = 4.6-5.3 h of contracts, Heroic chest 200 once a week (the loot gives 11-13 Heroics a week at 14 h); title 200, frame 400",
			},
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: teleport stones x4-5 in gold, so the marks keep 25 gold per mark: 5 Return Stones 4 -> 20 marks, 1 Map Stone 32 (was 2 for 16)",
			},
		},
		-- S138 (DESIGN-18 §7): directions instead of the main path
		["Paths/init:CAPSTONES_MAX"] = {
			{
				session = "S138",
				why = "new (DESIGN-18 §7): one capstone (row 8) per build set; the upgrade (row 11) only in the direction with it",
			},
		},
		["Paths/init:MAIN_MIN_POINTS"] = {
			{
				session = "S138",
				why = "new (DESIGN-18 §7): the leading direction (title, stat plan, item weights, party sign) needs 12 ranks, the most of the class's directions (a tie goes to the lower order)",
			},
		},
		["Paths/init:TEAM_FULL_POINTS"] = {
			{
				session = "S138",
				why = "new (DESIGN-18 §7, 12 proposed): team nodes of rows 1-2 work in full from 6 ranks in their direction; 6 is the highest threshold that keeps 1-20 unchanged (the Scout reference builds hold 6 Scout ranks at level 20, where the old main path gave Spotting in full; 12 cut their L20 anchor DPS by 2.5 %, 4 frozen 1-20 rows)",
			},
		},
		["Paths/init:SKILL_ROWS[1]"] = {
			{
				session = "S138",
				why = "new (DESIGN-18 §7): target rows of skill nodes (4 and 8); asserted for classes past their transitional pools (S140-S145)",
			},
		},
		["Paths/init:SKILL_ROWS[2]"] = {
			{ session = "S138", why = "new (DESIGN-18 §7): the second skill node row (8, the capstone row)" },
		},
		["ItemWeights:OTHER_POOL"] = {
			{
				session = "S138",
				why = "new (DESIGN-18 §0.9): a skill effect of a weapon pool other than the equipped weapon's counts half in the item score (the model scores without a pool, so every effect in full as before)",
			},
		},
		["SkillPools/Cleric:version"] = {
			{
				session = "S138",
				why = "1 -> 2 (DESIGN-18 §10): directions replace the main path, a free reset to rethink the talents",
			},
		},
		["SkillPools/Hunter:version"] = {
			{
				session = "S138",
				why = "1 -> 2 (DESIGN-18 §10): directions replace the main path, a free reset to rethink the talents",
			},
		},
		["SkillPools/Mage:version"] = {
			{
				session = "S138",
				why = "1 -> 2 (DESIGN-18 §10): directions replace the main path, a free reset to rethink the talents",
			},
		},
		["SkillPools/Warrior:version"] = {
			{
				session = "S138",
				why = "1 -> 2 (DESIGN-18 §10): directions replace the main path, a free reset to rethink the talents",
			},
		},
		-- S140 (DESIGN-18 §6.1, §7): the Mage's fire pool, common skills and directions
		["Skills/Mage:[flameWave]*"] = {
			{
				session = "S140",
				why = "new (K1 of the fire pool, 6): a cone that throws back and burns; rank 1 45 % (the fire variants' R1 at 20 in the S91 band), breakpoints in the R4 bands at 45-100",
			},
		},
		["Skills/Mage:[emberShield]*"] = {
			{
				session = "S140",
				why = "new (O1 of the fire pool, 10): a self shield like Shield of Faith (8-12 % HP + 10-15 % magic attack), melee attackers burn for 20-40 % magic attack; options are utility (R4_UTILITY)",
			},
		},
		["Skills/Mage:[pyroblast]*"] = {
			{
				session = "S140",
				why = "new (S2 of the fire pool, 15): 1 s aim, two burn stacks, cooldown 10 s; rank 1 90 % for the S91 band at 20, rank 10 380 %; 5A splash 12 % / 5B +45 and 10A +1 stack / 10B +80 in the R4 bands",
			},
		},
		["Skills/Mage:[kindling]*"] = {
			{
				session = "S140",
				why = "new (P1 of the fire pool, 20): the burn stacks up to 3 (+2), +1..5 % fire damage per own stack (rank 1 low for the S91 band at 20)",
			},
		},
		["Skills/Mage:[combustion]*"] = {
			{
				session = "S140",
				why = "new (K2 of the fire pool, 33): 80-140 % hit, then the target's burn stacks burst for 60-105 % each within 6 studs, a 1 s stun at 3 stacks; 5B +14 / 10B cooldown x0.8 in the R4 bands",
			},
		},
		["Skills/Mage:[immolate]*"] = {
			{
				session = "S140",
				why = "new (S3 of the fire pool, 40): the finisher, 180-300 %, +10-16 % per own burn stack, x1.5 below 30 % HP; 5A splash 8 % / 5B +5 per stack, 10A sure crit below 50 % / 10B +60 in the R4 bands",
			},
		},
		["Skills/Mage:[phoenixHeart]*"] = {
			{
				session = "S140",
				why = "new (P2 of the fire pool, 50): a lethal blow leaves 1 HP once per 180 s, 2 s invulnerability, a 150-300 % magic attack fire blast",
			},
		},
		["Skills/Mage:[elementalist]*"] = {
			{
				session = "S140",
				why = "a 3-rank passive node of the Destroyer now (Paths/Mage destroyer_elementalist, the old ranks 1 / 3 / 5); the skill points come back through SkillPoints.clean",
			},
		},
		["Skills/Mage:[arcaneMind]*"] = {
			{
				session = "S140",
				why = "a 3-rank passive node of the Arcanist now (Paths/Mage arcanist_arcaneMind, the old ranks 1 / 3 / 5); the skill points come back through SkillPoints.clean",
			},
		},
		["Skills/Mage:[blink].unlock"] = {
			{ session = "S140", why = "14 -> 4: C1 of the common ladder (DESIGN-18 §5)" },
		},
		["Skills/Mage:[manaShield].unlock"] = {
			{ session = "S140", why = "10 (row 1 of the Arcanist) -> 12: C2 of the common ladder, a common skill now" },
		},
		["Skills/Mage:[evocation].unlock"] = {
			{ session = "S140", why = "48 (row 7 of the Arcanist) -> 30: C3 of the common ladder, a common skill now" },
		},
		["Skills/Mage:[focus].unlock"] = {
			{
				session = "S140",
				why = "80 (row 10 of the Destroyer) -> 45: C4 of the common ladder, a common passive now",
			},
		},
		["Skills/Mage:[meteor].unlock"] = { { session = "S140", why = "30 -> 26: A2 of the ladder (DESIGN-18 §5)" } },
		["Skills/Mage:[meteor].values.dmg[1]"] = {
			{
				session = "S140",
				why = "98 -> 89.6: rank 1 at 26 one step below; the knot keeps rank 2 (level 30) at the old rank 1 (98)",
			},
		},
		["Skills/Mage:[meteor].breakpoints[5].b.values.dmg"] = {
			{ session = "S140", why = "23 -> 20: rank 5 now at 42, R4 at 45 0.182 -> 0.158 (band 0.08-0.17)" },
		},
		["Skills/Mage:[meteorStorm].unlock"] = {
			{ session = "S140", why = "48 (row 7 of the Destroyer) -> 60: U of the fire pool (Rain of Meteors)" },
		},
		["Skills/Mage:[meteorStorm].burnStacks"] = {
			{
				session = "S140",
				why = "new: fire (no longer adaptive), one burn stack per impact (the adaptive burn it had with a fire weapon)",
			},
		},
		["Skills/Mage:[firebolt].values.dmg[1]"] = {
			{
				session = "S142",
				why = "118 -> 85: Fire Bolt x0.72 at every rank with its new burn stack (S142, Logic/Burn: the fire weapon's adaptive burn became the fire school's burn, a stack pays 30 % of each hit): the fire variants' R1 at 20 2.38 / 2.44, lightning 1.11-1.14 x fire on one target at 20-70",
			},
			{
				session = "S140",
				why = "128 -> 118 (ranks <= 20 x0.92 with the knot): the fire variants' R1 at 20 in the S91 band (2.6-2.65 of 2.73)",
			},
		},
		["Skills/Mage:[fireball].values.dmg[1]"] = {
			{
				session = "S140",
				why = "128 -> 120 (ranks <= 20 x0.94 with the knot): the fire variants' R1 at 20 in the S91 band",
			},
		},
		["SkillCurves:knots.firebolt.dmg[5]"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: 115 -> 99 (rank 5, levels 18-22 only: the fire Arcanist at 20 under the lightning one / 1.1, S91 r1 and S147 r9)",
			},
			{
				session = "S142",
				why = "160 -> 115: Fire Bolt x0.72 at every rank with its new burn stack (S142, Logic/Burn: the fire weapon's adaptive burn became the fire school's burn, a stack pays 30 % of each hit): the fire variants' R1 at 20 2.38 / 2.44, lightning 1.11-1.14 x fire on one target at 20-70",
			},
			{
				session = "S140",
				why = "174 -> 160: Magic Bolt's ranks <= 20 x0.92 (the fire variants' R1 at 20), rank 6 pinned",
			},
		},
		["SkillCurves:knots.fireball.dmg[5]"] = {
			{
				session = "S140",
				why = "173 -> 162: Fireball's ranks <= 20 x0.94 (the fire variants' R1 at 20), rank 6 pinned",
			},
		},
		["SkillCurves:knots.meteor.dmg[2]"] = {
			{ session = "S140", why = "new: Meteor unlocks at 26, rank 2 (level 30) keeps the old rank 1 (98)" },
		},
		["Skills/init:ADAPTIVE.burnPct"] = {
			{
				session = "S140",
				why = "30 -> 15: the weapon's fire burn is one stack of the player's one burn (Logic/Burn) beside the fire pool's own burns; the fire variants' R1 at 20 in the S91 band",
			},
		},
		["Skills/init:BURN*"] = {
			{
				session = "S140",
				why = "new (Logic/Burn): a stack is 30 % of its hit over 4 s, 1 stack without Kindling, Combustion stuns at 3",
			},
		},
		["Skills/init:EMBER*"] = {
			{ session = "S140", why = "new: Ember Shield burns one attacker at most once per 1 s" },
		},
		["Skills/init:PHOENIX*"] = { { session = "S140", why = "new: Phoenix Heart's fire blast reaches 8 studs" } },
		["Skills/init:HEALER*"] = {
			{
				session = "2026-12-15",
				why = "drzewka/kaplan G1: new Healer trunk rules (Soothing Hand below 35 % for 3 s, Calm Breath after 3 s without a cast)",
			},
		},
		["Skills/init:MARK*"] = {
			{
				session = "2026-12-15",
				why = "drzewka/kaplan M: new Slayer mark (8 s; Last Mark blast 6 studs, Torch 10 studs, Execution jump 12 studs)",
			},
		},
		["Skills/init:HAMMER*"] = {
			{
				session = "2026-12-15",
				why = "drzewka/kaplan C: Slayer Hammer road (stun spread 6 studs; Embers 10 s, Holy Nova radius x2; Forge of Wrath -0.5 s, 3 per cast)",
			},
		},
		["Skills/init:SUN*"] = {
			{
				session = "2026-12-15",
				why = "drzewka/kaplan B: Slayer Sun road (pierce line 3 studs wide; Scorch resets after 8 s; Zenith beam 0.5 s ticks for 6 s at 25 % of the ray, 0.6 % max mana a tick, jumps 50 %)",
			},
		},
		["Skills/init:HEX*"] = {
			{
				session = "2026-12-15",
				why = "drzewka/kaplan J: Fortune's Enemy's Misfortune road (stacks 6 s, max 3, x0.5 on bosses; Black Cat 8 studs; Ill Omen stun 0.5 s, 6 s per enemy; Cursed Chance 30 studs)",
			},
		},
		["Combat:pvp.missCap"] = {
			{
				session = "2026-12-15",
				why = "drzewka/kaplan J: SPEC risk 3, misfortune misses of a player on a player at most 25%",
			},
		},
		["Skills/init:FRONTLINE*"] = {
			{
				session = "2026-12-15",
				why = "drzewka/kaplan H: Healer Frontline road (Sacrifice keeps 10% HP; Leap to the Wounded lands 2 studs before the ally; Poured Light 15 studs)",
			},
		},
		["Combat:pvp.phoenix"] = {
			{
				session = "S140",
				why = "new: Phoenix Heart saves from a player's blow too, its invulnerability x0.5 then",
			},
		},
		["SkillPools/Mage:version"] = {
			{
				session = "S140",
				why = "2 -> 3 (DESIGN-18 §10): the fire pool, the common skills and the directions' new nodes, a free reset",
			},
		},
		["Skills/Mage:[arcaneDischarge].order"] = {
			{ session = "S140", why = "data order of the new file (not balance)" },
		},
		["Skills/Mage:[arcaneTorrent].order"] = {
			{ session = "S140", why = "data order of the new file (not balance)" },
		},
		["Skills/Mage:[cataclysm].order"] = { { session = "S140", why = "data order of the new file (not balance)" } },
		["Skills/Mage:[elementalVortex].order"] = {
			{ session = "S140", why = "data order of the new file (not balance)" },
		},
		["Skills/Mage:[evocation].order"] = { { session = "S140", why = "data order of the new file (not balance)" } },
		["Skills/Mage:[focus].order"] = { { session = "S140", why = "data order of the new file (not balance)" } },
		["Skills/Mage:[manaShield].order"] = { { session = "S140", why = "data order of the new file (not balance)" } },
		["Skills/Mage:[meteorStorm].order"] = { { session = "S140", why = "data order of the new file (not balance)" } },
		["Paths/Mage:[destroyer].reference*"] = {
			{
				session = "S140",
				why = "the moved skill nodes replaced (Elemental Echo, Elemental Surge), Elementalist 3 ranks, the points of 10-14 in the Arcanist's row 1 (Ward, Precision 2), Grit 2, no Tempered; the fire variant destroyerFire (staff, fire, ranks order)",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].reference*"] = {
			{
				session = "S140",
				why = "Arcane Ward and Quick Discharge for the moved skill nodes, Arcane Mind 3 ranks, Will 3 -> 1; the fire variant arcanistFire (runestaff, fire, ranks order)",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[1].nodes[destroyer_elementalist]*"] = {
			{
				session = "S140",
				why = "the skill node of Elementalist became a 3-rank passive node (elementDamage 3 / 9 / 15 = the old ranks 1 / 3 / 5)",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[7].nodes[destroyer_meteorStorm]*"] = {
			{ session = "S140", why = "Wrath of Elements left the Destroyer for the fire pool (U, Rain of Meteors)" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[7].nodes[destroyer_echo]*"] = {
			{
				session = "S140",
				why = "new, one rank in place of the skill node: Elemental Vortex strikes once more for 100 % of a wave",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[7].nodes[destroyer_wrath]*"] = {
			{
				session = "S140",
				why = "Storm's Wrath shortens Elemental Vortex now (cooldown 12 s): 1.15-3.44 -> 0.3-0.9 s per enemy",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[10].nodes[destroyer_focus]*"] = {
			{ session = "S140", why = "Focus is the Mage's common C4 now" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[10].nodes[destroyer_surge]*"] = {
			{ session = "S140", why = "new, one rank in place of Focus: +3 % area damage on 2+ enemies" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[destroyer].rows[10].nodes[destroyer_grit].maxRank"] = {
			{
				session = "S140",
				why = "3 -> 2 (the same top value): one whole direction stays within 50 points with Elementalist's 3 ranks",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[1].nodes[arcanist_manaShield]*"] = {
			{ session = "S140", why = "Mana Shield is the Mage's common C2 now" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[1].nodes[arcanist_ward]*"] = {
			{
				session = "S140",
				why = "new, one rank in place of Mana Shield: +3 % max HP (no mana or damage change: T-SK4 and 1-20 stay)",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[5].nodes[arcanist_will].maxRank"] = {
			{
				session = "S140",
				why = "3 -> 2 (the same top value): one whole direction stays within 50 points with Arcane Mind's 3 ranks",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[7].nodes[arcanist_evocation]*"] = {
			{ session = "S140", why = "Evocation is the Mage's common C3 now" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[7].nodes[arcanist_quickening]*"] = {
			{ session = "S140", why = "new, one rank in place of Evocation: Arcane Discharge's cooldown x0.85" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].rows[10].nodes[arcanist_arcaneMind]*"] = {
			{
				session = "S140",
				why = "the skill node of Arcane Mind became a 3-rank passive node (the old ranks 1 / 3 / 5)",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		-- S141 (DESIGN-18 §6.1): the Mage's ice pool (Logic/Chill)
		["Skills/Mage:[hailstorm]*"] = {
			{
				session = "S141",
				why = "new (A1 of the ice pool, 3): three waves on a 7-stud circle, each slows 30 % (waveEffects); rank 1 18 % a wave for the ice variants' R1 at 20 in the S91 band; 5B +7 / 10B +16 in the R4 bands, A options control",
			},
		},
		["Skills/Mage:[iceBarrier]*"] = {
			{
				session = "S141",
				why = "new (O1 of the ice pool, 10): Ember Shield's shield (8-12 % HP + 10-15 % magic attack), melee attackers slowed 40-55 % for 2 s; options are utility (R4_UTILITY)",
			},
		},
		["Skills/Mage:[glacialSpike]*"] = {
			{
				session = "S141",
				why = "new (S2 of the ice pool, 15): 0.8 s aim, x1.5 on frozen, x1.25 on a boss with Deep Chill; rank 1 70 % for the S91 band at 20, rank 10 330 (ice 0.85-0.95 x fire on one target); 5A splash 9 % / 5B +45, 10B +75 in the R4 bands, 10A a freeze (control)",
			},
		},
		["Skills/Mage:[wintersGrip]*"] = {
			{
				session = "S141",
				why = "new (P1 of the ice pool, 20): 4 ice hits on a slowed enemy freeze it for 1.5-2.5 s; bosses get Deep Chill +10-18 % for 4 s (Logic/Chill)",
			},
		},
		["Skills/Mage:[frozenOrb]*"] = {
			{
				session = "S141",
				why = "new (A2 of the ice pool, 26): an orb flying 20 studs, 10 waves of 12-24 % in 5 studs every 0.4 s, a slow of up to 5 stacks of 8 %; 5B +2.5 / 10B +5 in the R4 bands, A options control and geometry",
			},
		},
		["Skills/Mage:[deepFreeze]*"] = {
			{
				session = "S141",
				why = "new (K2 of the ice pool, 33): 70-120 %, a 3 s freeze and 30 % slower attacks for 4 s (bosses: Deep Chill); 5B +13, 10A cooldown x0.85 / 10B +30 in the R4 bands, 5A +1 s (control)",
			},
		},
		["Skills/Mage:[shatter]*"] = {
			{
				session = "S141",
				why = "new (S3 of the ice pool, 40): the finisher, 160-230 %, x2 on frozen (ends the freeze), x1.6 on a boss spending Deep Chill; 5A splash 12 % / 5B +30 shatter, 10B +55 in the R4 bands, 10A a refreeze (control)",
			},
		},
		["Skills/Mage:[iceBlood]*"] = {
			{
				session = "S141",
				why = "new (P2 of the ice pool, 50): 4-12 % less damage from slowed or frozen attackers (own reduction)",
			},
		},
		["Skills/Mage:[blizzard]*"] = {
			{
				session = "S141",
				why = "new (U of the ice pool, 60): 8 waves of 17-21 % on a 12-stud circle, a slow of up to 8 stacks of 6 %, a 1 s freeze once from wave 5; options like Rain of Meteors (hits, cooldown, radius, damage)",
			},
		},
		["Skills/Mage:[iceShard].unlock"] = { { session = "S141", why = "6 -> 1: S1 of the ice pool (DESIGN-18 §5)" } },
		["Skills/Mage:[iceShard].values.dmg[1]"] = {
			{
				session = "S141",
				why = "119 -> 70 at level 1 (with the knots): beside the adaptive Magic Bolt the ice variants' R1 at 20 stays in the S91 band (2.69 of 2.73); ranks above 20 keep their values",
			},
		},
		["SkillCurves:knots.iceShard*"] = {
			{
				session = "S141",
				why = "Ice Shard unlocks at 1: rank 5 (level 17) 80 for the S91 band, rank 6 (level 21) keeps the old rank 5 (182.7); the old knot of rank 4 goes",
			},
		},
		["Skills/Mage:[frostNova].unlock"] = {
			{ session = "S141", why = "18 -> 6: K1 of the ice pool (DESIGN-18 §5)" },
		},
		["Skills/Mage:[frostNova].values.dmg[1]"] = {
			{
				session = "S141",
				why = "120 -> 90: rank 1 at 6 below the old rank 1; the knot keeps rank 4 (level 18) at the old 120",
			},
		},
		["Skills/Mage:[frostNova].values.freeze*"] = {
			{
				session = "S141",
				why = "1.5-2.5 -> 1-2 s (session plan): the freeze comes at 6 now, Winter's Grip and Deep Freeze add more",
			},
		},
		["Skills/Mage:[frostNova].effects[1].duration*"] = {
			{ session = "S141", why = "1.5-2.5 -> 1-2 s with values.freeze (the effect's own pair)" },
		},
		["Skills/Mage:[frostNova].cost"] = { { session = "S141", why = "45 -> 40: a K1 at 6 (Flame Wave's cost)" } },
		["Skills/Mage:[frostNova].cooldown"] = {
			{ session = "S141", why = "18 -> 16: a K1 at 6 (near Flame Wave's 14)" },
		},
		["SkillCurves:knots.frostNova*"] = {
			{
				session = "S141",
				why = "new: Frost Nova unlocks at 6, rank 4 (level 18) keeps the old rank 1 (120), rank 5 (level 22) the old rank 2",
			},
		},
		["Skills/init:CHILL*"] = {
			{
				session = "S141",
				why = "new (Logic/Chill): Winter's Grip freezes at 4 counted hits (the counter lasts 5 s), Deep Chill +10 % for 4 s, Ice Barrier slows 2 s at most once per 1 s per attacker",
			},
		},
		["SkillPools/Mage:version"] = {
			{ session = "S141", why = "3 -> 4 (DESIGN-18 §10): the ice pool, a free reset" },
		},
		["Paths/Mage:[destroyer].reference[destroyerIce]*"] = {
			{
				session = "S141",
				why = "new: the Destroyer with an ice weapon (staff, ice, the ice pool alone; rank order, area B options)",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].reference[arcanistIce]*"] = {
			{
				session = "S141",
				why = "new: the Arcanist with an ice weapon (runestaff, ice, the ice pool alone; rank order, B options)",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		-- S142 (DESIGN-18 §6.1): the Mage's lightning pool (Logic/Shock), the end of the transitional Mage
		["Skills/Mage:[firebolt].burnStacks"] = {
			{
				session = "S142",
				why = "new: Fire Bolt is the fire pool's S1 (no longer adaptive), one burn stack per hit (DESIGN-18 §6.1, the burn it had with a fire weapon)",
			},
		},
		["Skills/Mage:[lightningBolt]*"] = {
			{
				session = "S142",
				why = "new (S1 of the lightning pool, 1): Fire Bolt's shape, +10 crit points; rank 1 112 % (knots: rank 5 170, rank 6 265) for the lightning variants' R1 at 20 in the S91 band (2.63 / 2.70) and lightning 1.08-1.19 x fire on one target; 5A +25 crit / 5B cooldown x0.88, 10A splash 13 % / 10B two bolts in the R4 bands",
			},
		},
		["Skills/Mage:[staticShock]*"] = {
			{
				session = "S142",
				why = "new (K1 of the lightning pool, 6): 70-150 % and a 0.8 s paralysis (stun, bosses immune), cooldown 12 below Frost Nova's 16; 5B +16 / 10A cooldown x0.8 / 10B +38 in the R4 bands, 5A +0.4 s (control)",
			},
		},
		["Skills/Mage:[stormArmor]*"] = {
			{
				session = "S142",
				why = "new (O1 of the lightning pool, 10): a small own reduction 6-10 % for 10 s (no shield: lightning has the least defence) and a strike back of 30-60 % magic attack on melee attackers; options are utility (R4_UTILITY)",
			},
		},
		["Skills/Mage:[thunderStrike]*"] = {
			{
				session = "S142",
				why = "new (S2 of the lightning pool, 15): the bolt falls 0.5 s after the cast, 100-400 % (cooldown 9), the Mage's heaviest S2; 5A splash 7 % / 5B +50, 10B +90 in the R4 bands, 10A a stun (control)",
			},
		},
		["Skills/Mage:[overcharge]*"] = {
			{
				session = "S142",
				why = "new (P1 of the lightning pool, 20): +3-8 crit points and +10-30 crit damage points on lightning spells (Logic/Shock.critOf)",
			},
		},
		["Skills/Mage:[ballLightning]*"] = {
			{
				session = "S142",
				why = "new (K2 of the lightning pool, 33): a ball flying 16 studs, 8 waves of 16-30 % in 4 studs every 0.5 s, the last knocks back 6 studs and stuns 1 s (bosses immune); 5B +3.5, 10A cooldown x0.8 / 10B +7 in the R4 bands, 5A radius (geometry)",
			},
		},
		["Skills/Mage:[lightningLance]*"] = {
			{
				session = "S142",
				why = "new (S3 of the lightning pool, 40): a 26 x 3 line, 140-200 %, a sure crit on the main hit, x1.5 below 30 % HP; 5B +22, 10A cooldown x0.8 / 10B +50 in the R4 bands, 5A width (geometry)",
			},
		},
		["Skills/Mage:[conductor]*"] = {
			{
				session = "S142",
				why = "new (P2 of the lightning pool, 50): a single-target lightning spell's main hit jumps to a second enemy within 10 studs for 20-40 % (a secondary hit)",
			},
		},
		["Skills/Mage:[tempest]*"] = {
			{
				session = "S142",
				why = "new (U of the lightning pool, 60): 12 bolts of 40-48 % on random enemies in a 12-stud circle (randomTarget), cost 170, cooldown 50 like Blizzard; 5A +2 bolts / 5B cooldown x0.88, 10B +8.5 in the R4 bands, 10A a stun (control)",
			},
		},
		["Skills/Mage:[chainLightning].unlock"] = {
			{ session = "S142", why = "10 -> 3: A1 of the lightning pool (DESIGN-18 §5, the owner's complaint)" },
		},
		["Skills/Mage:[chainLightning].cooldown"] = {
			{ session = "S142", why = "9 -> 8: an A1 like Fireball and Hailstorm" },
		},
		["Skills/Mage:[chainLightning].values.dmg*"] = {
			{
				session = "S142",
				why = "rank 1 110 -> 100 at level 3 and rank 10 163.5 -> 200 (lightning has the highest area damage; with the knots rank 5 at 19 is 140)",
			},
		},
		["Skills/Mage:[chainLightning].values.jumps*"] = {
			{ session = "S142", why = "jumps 3 -> 6 became 3 -> 5 (the session plan; 5A still adds 2)" },
		},
		["SkillCurves:knots.chainLightning*"] = {
			{
				session = "S142",
				why = "Chain Lightning unlocks at 3: rank 5 (level 19) 140 (the old rank 3 at 18 was 129: lightning's area at 20), rank 6 (level 23) keeps the old rank 4 (level 22)",
			},
		},
		["Skills/Mage:[firewall].unlock"] = {
			{ session = "S142", why = "45 -> 26: A2 of the lightning pool (DESIGN-18 §5)" },
		},
		["Skills/Mage:[firewall].values.dmg*"] = {
			{
				session = "S142",
				why = "rank 1 24.9 -> 24 at level 26, rank 10 49.8 -> 58 (the lightning pool's A2 against Meteor and Frozen Orb)",
			},
		},
		["SkillCurves:knots.firewall*"] = {
			{
				session = "S142",
				why = "new: Thunderstorm unlocks at 26, rank 6 (level 46) 32 near the old rank 1 at 45 x 1.3",
			},
		},
		["SkillCurves:knots.lightningBolt*"] = {
			{
				session = "S142",
				why = "new: Lightning Bolt's ranks <= 20 cut like Fire Bolt's (rank 5 170 at 17 for the S91 band), rank 6 265 near rank 10",
			},
		},
		["Skills/Mage:[iceShard].cost"] = {
			{
				session = "S142",
				why = "15 -> 12: Fire Bolt left the ice pool, Ice Shard is its only bolt (like Fire Bolt's 12)",
			},
		},
		["Skills/Mage:[iceShard].cooldown"] = {
			{
				session = "S142",
				why = "5 -> 3: the ice pool's only bolt without the adaptive Fire Bolt (ice 0.86-0.89 x fire on one target)",
			},
		},
		["Skills/Mage:[iceShard].values.dmg[1]"] = {
			{
				session = "S142",
				why = "70 -> 90 at level 1 (the S141 cut was for the adaptive Fire Bolt beside it; ice variants' R1 at 20 2.16-2.21)",
			},
		},
		["SkillCurves:knots.iceShard*"] = {
			{
				session = "S142",
				why = "rank 5 80 -> 130 (Fire Bolt left the ice pool; ice 0.85-0.95 x fire on one target), rank 6 pinned",
			},
		},
		["Skills/init:SHOCK*"] = {
			{
				session = "S142",
				why = "new (Logic/Shock): Conductor's jump within 10 studs, Storm Armor strikes back at most once per 1 s per attacker",
			},
		},
		["SkillPools/Mage:version"] = {
			{
				session = "S142",
				why = "4 -> 5 (DESIGN-18 §10): the lightning pool, Fire Bolt fire only, a free reset",
			},
			{
				session = "2026-12-07",
				why = "pool version +1 (2026-12-07, new common passives C5-C8): one free skill reset on load (respecFree), the bought ranks stay",
			},
		},
		["Paths/Mage:[destroyer].reference[destroyerLightning]*"] = {
			{
				session = "S142",
				why = "new: the Destroyer with a lightning weapon (staff, lightning, the lightning pool alone; rank order, area A options)",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		["Paths/Mage:[arcanist].reference[arcanistLightning]*"] = {
			{
				session = "S142",
				why = "new: the Arcanist with a lightning weapon (runestaff, lightning, the lightning pool alone; rank order, B options)",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the old Mage paths and their builds are replaced by Data/Paths/MageTree (Data/Paths/Mage returns it)",
			},
		},
		-- S143 (DESIGN-18 §6.2): the Warrior's pools Sword and Shield (onehand) and Two-Handed (twohand), the common
		-- skills, the directions with skill nodes only in rows 4 and 8
		["Skills/Warrior:[shieldSweep]*"] = {
			{
				session = "S143",
				why = "new (A1 of Sword and Shield, 3): a 6-stud 100° cone, knockback 4, 100-160 % (+20 % with a shield, Logic/Block), cost 25, cooldown 7 like Cleave; 5B +18 / 10B +36 in the R4 bands, 5A +40° and 10A a 0.8 s stun (geometry, control)",
			},
		},
		["Skills/Warrior:[shieldBash]*"] = {
			{
				session = "S143",
				why = "new (K1 of Sword and Shield, 6): one target 70-130 % and a 1.5 s stun (bosses immune), needs a shield (SkillDef.weapon), cost 20, cooldown 12; 5B +14, 10A cooldown x0.8 / 10B +32 in the R4 bands, 5A +0.5 s (control)",
			},
		},
		["Skills/Warrior:[vindicate]*"] = {
			{
				session = "S143",
				why = "new (S3 of Sword and Shield, 40): the shield's finisher 200-300 %, +15 % for each block of the last 6 s (at most 3, Logic/Block), cost 30, cooldown 10; 5A +5 % per block / 5B +30, 10A splash 50 % / 10B +66 in the R4 bands",
			},
		},
		["Skills/Warrior:[brutalStrike]*"] = {
			{
				session = "S143",
				why = "new (S1 of Two-Handed, 1): Mighty Strike's numbers and S91 knots (136-222 %) with 2 Fury stacks per hit (Rage); 5A execute 30 / 5B +28, 10A splash 50 % / 10B +50 in the R4 bands",
			},
		},
		["Skills/Warrior:[sunder]*"] = {
			{
				session = "S143",
				why = "new (K1 of Two-Handed, 6): 60-110 % (a control skill below Brutal Strike), the target's defence -10-20 % for 6 s (enemyArmor) and slowed 30 % for 3 s; 80-140 % pushed the Berserker (the damage reference) too far above S142 at 70; 5B +15, 10A +10 armour break / 10B +34, 5A +2 s",
			},
		},
		["Skills/Warrior:[rage]*"] = {
			{
				session = "S143",
				why = "new (P1 of Two-Handed, 20): Fury exists only with Rage (Logic/Fury.cap): 6 stacks alone, the Berserker's nodes raise the cap to 10; +0.2-0.5 % damage per stack (0.4-1.2 put the Berserker, the damage reference of every class, 22 % above S142 at 70 and broke the Hunter's R7 and the Inquisitor's ratio)",
			},
		},
		["Skills/Warrior:[warStomp]*"] = {
			{
				session = "S143",
				why = "new (K2 of Two-Handed, 33): a 6-stud circle around the Warrior, 60-110 %, a 1 s stun (bosses immune) and 20 % slower attacks for 4 s (enemyAttackSlow, bosses too; the category cap, 30 was clamped to 20), cost 35, cooldown 18; 5B +12 / 10B +26 in the R4 bands, 5A radius, 10A +0.5 s",
			},
		},
		["Skills/Warrior:[execute]*"] = {
			{
				session = "S143",
				why = "new (S3 of Two-Handed, 40): the finisher 180-260 %, x2 below 30 % HP (finisher), consumes all Fury for +4 % per stack (Rend's 6 % is the bigger spender), cost 25, cooldown 10; 5A execute 30 / 5B +26, 10A lifesteal 15 / 10B +3 % per stack",
			},
		},
		["Skills/Warrior:[unstoppable]*"] = {
			{
				session = "S143",
				why = "new (P2 of Two-Handed, 50): at full Fury immune to stuns and knockbacks (own) and 3-9 % less damage taken (the furyGuard hook of the Berserker's Relentless)",
			},
		},
		["Skills/Warrior:[charge].unlock"] = {
			{ session = "S143", why = "3 -> 4: C1 of the Warrior (DESIGN-18 §5 common ladder)" },
		},
		["Skills/Warrior:[taunt].unlock"] = {
			{ session = "S143", why = "10 -> 12: C2 of the Warrior (common ladder)" },
		},
		["Skills/Warrior:[battleCry].unlock"] = {
			{ session = "S143", why = "the Standard-Bearer's row 1 (10) -> 30: C3 of the Warrior (common ladder)" },
		},
		["Skills/Warrior:[battleCry].values.atk[1]"] = {
			{
				session = "S143",
				why = "10 -> 14.9: rank 1 at 30 keeps the old rank 6 at 30 (no drop for a level 30 Warrior)",
			},
		},
		["Skills/Warrior:[steelSkin].unlock"] = {
			{ session = "S143", why = "14 -> 45: C4 of the Warrior (common ladder)" },
		},
		["Skills/Warrior:[steelSkin].values.armor[1]"] = {
			{ session = "S143", why = "5 -> 20: rank 1 at 45 keeps the old rank 4 at 41" },
		},
		["Skills/Warrior:[cleave].unlock"] = {
			{ session = "S143", why = "the Berserker's row 1 (10) -> 3: A1 of Two-Handed" },
		},
		["Skills/Warrior:[cleave].values.dmg[1]"] = {
			{
				session = "S143",
				why = "140 -> 115 at level 3: rank 3 (11) near the old rank 1 at 10, rank 5 (19) keeps the old rank 3 (knot)",
			},
		},
		["Skills/Warrior:[bloodlust].unlock"] = { { session = "S143", why = "18 -> 10: O1 of Two-Handed" } },
		["Skills/Warrior:[bloodlust].values.speed[1]"] = {
			{ session = "S143", why = "15 -> 13 at level 10: rank 3 (18) keeps the old rank 1 (knots)" },
		},
		["Skills/Warrior:[rend].unlock"] = {
			{ session = "S143", why = "the Berserker's row 4 (26) -> 15: S2 of Two-Handed" },
		},
		["Skills/Warrior:[rend].values.dmg[1]"] = {
			{
				session = "S143",
				why = "280 -> 200 at level 15 (rank 4 at 27 226.7; the S91 band of the two-handed R1 at 20)",
			},
		},
		["Skills/Warrior:[bladeWhirl].unlock"] = { { session = "S143", why = "6 -> 26: A2 of Two-Handed" } },
		["Skills/Warrior:[bladeWhirl].values.dmg[1]"] = {
			{ session = "S143", why = "33 -> 48: rank 1 at 26 keeps the old rank 6 at 26" },
		},
		["Skills/Warrior:[titansWrath].unlock"] = {
			{ session = "S143", why = "the Berserker's row 7 (48) -> 60: U of Two-Handed" },
		},
		["Skills/Warrior:[titansWrath].values.dmg[1]"] = {
			{ session = "S143", why = "105 -> 120: rank 1 at 60 keeps the old rank 4 at 60" },
		},
		["Skills/Warrior:[intercept].unlock"] = {
			{ session = "S143", why = "the Guardian's row 4 (26) -> 10: O1 of Sword and Shield" },
		},
		["Skills/Warrior:[intercept].values.share[1]"] = {
			{ session = "S143", why = "20 -> 12 at level 10: rank 5 (26) keeps the old rank 1 (knots)" },
		},
		["Skills/Warrior:[intercept].values.guard[1]"] = {
			{ session = "S143", why = "10 -> 6 at level 10: rank 5 (26) keeps the old rank 1 (knots)" },
		},
		["Skills/Warrior:[crushingBlow].unlock"] = {
			{ session = "S143", why = "the Standard-Bearer's row 7 (48) -> 15: S2 of Sword and Shield" },
		},
		["Skills/Warrior:[crushingBlow].values.dmg*"] = {
			{
				session = "S143",
				why = "300-520 -> 220-324.4 from 15: the one-handed S2 below Rend's 280 at rank 10; rank 9 (47) keeps the old rank 1 at 48 (knot), rank 10 the old rank 2",
			},
		},
		["Skills/Warrior:[earthquake].unlock"] = { { session = "S143", why = "30 -> 26: A2 of Sword and Shield" } },
		["Skills/Warrior:[earthquake].values.dmg[1]"] = {
			{ session = "S143", why = "150 -> 147 at 26: rank 2 (30) keeps the old rank 1 (knot)" },
		},
		["Skills/Warrior:[fortitude].unlock"] = {
			{ session = "S143", why = "the Guardian's row 1 (10) -> 20: P1 of Sword and Shield" },
		},
		["Skills/Warrior:[fortitude].values.hp[1]"] = {
			{
				session = "S143",
				why = "4 -> 6: rank 1 at 20, below the old rank 2 at 19 (8): with the new 1-3 block points 8 put the Warrior's Elite fight at 20 under the S32 band (0.54 < 0.55)",
			},
		},
		["Skills/Warrior:[fortitude].values.block*"] = {
			{ session = "S143", why = "new: 1-3 block points (the shield school's P1; the blocks feed Vindicate)" },
		},
		["Skills/Warrior:[warBanner].unlock"] = {
			{ session = "S143", why = "the Standard-Bearer's row 4 (26) -> 33: K2 of Sword and Shield" },
		},
		["Skills/Warrior:[warBanner].values.haste[1]"] = {
			{ session = "S143", why = "5 -> 5.5: rank 1 at 33 keeps the old rank 2 at 30" },
		},
		["Skills/Warrior:[riposte].unlock"] = { { session = "S143", why = "45 -> 50: P2 of Sword and Shield" } },
		["Skills/Warrior:[lastBastion].unlock"] = {
			{
				session = "S143",
				why = "the Guardian's row 7 (48) -> 60: the Guardian's capstone in row 8 (DESIGN-18 §7)",
			},
		},
		["Skills/Warrior:[lastBastion].values.reduction[1]"] = {
			{ session = "S143", why = "40 -> 46.7: rank 1 at 60 keeps the old rank 4 at 60" },
		},
		["Skills/init:BLOCK*"] = {
			{ session = "S143", why = "new (Logic/Block): Vindicate counts the blocks of the last 6 s, at most 3" },
		},
		["SkillCurves:knots.battleCry*"] = {
			{ session = "S143", why = "removed: Battle Cry unlocks at 30 (rank 1 = the old rank 6)" },
		},
		["SkillCurves:knots.bladeWhirl*"] = {
			{ session = "S143", why = "removed: Blade Whirl unlocks at 26 (rank 1 = the old rank 6)" },
		},
		["SkillCurves:knots.cleave*"] = {
			{
				session = "S143",
				why = "Cleave unlocks at 3: the knot moves from rank 3 (18) to rank 5 (19), the same 164.4",
			},
		},
		["SkillCurves:knots.brutalStrike*"] = {
			{ session = "S143", why = "new: Brutal Strike on Mighty Strike's S91 knots (rank 5 187, rank 6 pinned)" },
		},
		["SkillCurves:knots.bloodlust*"] = {
			{
				session = "S143",
				why = "new: Bloodlust unlocks at 10, rank 3 (18) and rank 4 (22) keep the old ranks 1 and 2",
			},
		},
		["SkillCurves:knots.earthquake*"] = {
			{ session = "S143", why = "new: Earthquake unlocks at 26, rank 2 (30) keeps the old rank 1" },
		},
		["SkillCurves:knots.intercept*"] = {
			{
				session = "S143",
				why = "new: Intercept unlocks at 10, ranks 5 and 6 (26, 30) keep the old ranks 1 and 2",
			},
		},
		["SkillCurves:knots.crushingBlow*"] = {
			{ session = "S143", why = "new: Crushing Blow unlocks at 15, rank 9 (47) keeps the old rank 1 (300)" },
		},
		["SkillPools/Warrior:version"] = {
			{
				session = "S143",
				why = "2 -> 3 (DESIGN-18 §10): both pools on the ladder and the directions' new nodes, a free reset",
			},
			{
				session = "2026-12-07",
				why = "pool version +1 (2026-12-07, new common passives C5-C8): one free skill reset on load (respecFree), the bought ranks stay",
			},
		},
		["Paths/Warrior:[guardian].rows[1].nodes[guardian_fortitude]*"] = {
			{ session = "S143", why = "removed: Fortitude is the one-handed P1" },
		},
		["Paths/Warrior:[guardian].rows[1].nodes[guardian_stalwart]*"] = {
			{
				session = "S143",
				why = "new: Stalwart (+1 % max HP) takes Fortitude's one rank (rows and need unchanged)",
			},
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: the Warrior tree is a TreeDef; the old node / reference build is gone or rewritten (Paths/Warrior:*)",
			},
		},
		["Paths/Warrior:[guardian].rows[4].nodes[guardian_intercept]*"] = {
			{ session = "S143", why = "removed: Intercept is the one-handed O1" },
		},
		["Paths/Warrior:[guardian].rows[4].nodes[guardian_twinGuard]*"] = {
			{ session = "S143", why = "new: Twin Guard (Intercept covers a second ally) takes Intercept's one rank" },
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: the Warrior tree is a TreeDef; the old node / reference build is gone or rewritten (Paths/Warrior:*)",
			},
		},
		["Paths/Warrior:[guardian].rows[7].nodes[guardian_lastBastion]*"] = {
			{ session = "S143", why = "moved to row 8 (the capstone, DESIGN-18 §7)" },
		},
		["Paths/Warrior:[guardian].rows[7].nodes[guardian_bashMastery]*"] = {
			{ session = "S143", why = "new: Shield Bash Mastery (+0.5 s stun) takes Last Bastion's rank in row 7" },
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: the Warrior tree is a TreeDef; the old node / reference build is gone or rewritten (Paths/Warrior:*)",
			},
		},
		["Paths/Warrior:[guardian].rows[8].nodes[guardian_shieldWall]*"] = {
			{ session = "S143", why = "removed: Shield Wall is the one-handed U" },
		},
		["Paths/Warrior:[guardian].rows[8].nodes[guardian_lastBastion]*"] = {
			{ session = "S143", why = "Last Bastion is the Guardian's capstone (row 8)" },
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: the Warrior tree is a TreeDef; the old node / reference build is gone or rewritten (Paths/Warrior:*)",
			},
		},
		["Paths/Warrior:[berserker].rows[1].nodes[berserker_cleave]*"] = {
			{ session = "S143", why = "removed: Cleave is the two-handed A1" },
		},
		["Paths/Warrior:[berserker].rows[1].nodes[berserker_scars]*"] = {
			{ session = "S143", why = "new: Scars (+1 % max HP) take Cleave's one rank" },
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: the Warrior tree is a TreeDef; the old node / reference build is gone or rewritten (Paths/Warrior:*)",
			},
		},
		["Paths/Warrior:[berserker].rows[4].nodes[berserker_rend]*"] = {
			{ session = "S143", why = "removed: Rend is the two-handed S2" },
		},
		["Paths/Warrior:[berserker].rows[4].nodes[berserker_frenzy]*"] = {
			{
				session = "S143",
				why = "new: Frenzy (+0.3 % damage per Fury stack, only with Rage) takes Rend's one rank",
			},
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: the Warrior tree is a TreeDef; the old node / reference build is gone or rewritten (Paths/Warrior:*)",
			},
		},
		["Paths/Warrior:[berserker].rows[7].nodes[berserker_titansWrath]*"] = {
			{ session = "S143", why = "removed: Titan's Wrath is the two-handed U" },
		},
		["Paths/Warrior:[berserker].rows[7].nodes[berserker_reaper]*"] = {
			{
				session = "S143",
				why = "new: Reaper (Execute below 35 % instead of 30 %) takes Titan's Wrath's one rank",
			},
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: the Warrior tree is a TreeDef; the old node / reference build is gone or rewritten (Paths/Warrior:*)",
			},
		},
		["Paths/Warrior:[standard].rows[1].nodes[standard_battleCry]*"] = {
			{ session = "S143", why = "removed: Battle Cry is the Warrior's common C3" },
		},
		["Paths/Warrior:[standard].rows[1].nodes[standard_pennant]*"] = {
			{ session = "S143", why = "new: Pennant (+3 % armour) takes Battle Cry's one rank" },
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: the Warrior tree is a TreeDef; the old node / reference build is gone or rewritten (Paths/Warrior:*)",
			},
		},
		["Paths/Warrior:[standard].rows[4].nodes[standard_warBanner]*"] = {
			{ session = "S143", why = "removed: War Banner is the one-handed K2" },
		},
		["Paths/Warrior:[standard].rows[4].nodes[standard_herald]*"] = {
			{ session = "S143", why = "new: Herald (Battle Cry +4 s) takes War Banner's one rank" },
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: the Warrior tree is a TreeDef; the old node / reference build is gone or rewritten (Paths/Warrior:*)",
			},
		},
		["Paths/Warrior:[standard].rows[7].nodes[standard_crushingBlow]*"] = {
			{ session = "S143", why = "removed: Crushing Blow is the one-handed S2" },
		},
		["Paths/Warrior:[standard].rows[7].nodes[standard_drill]*"] = {
			{ session = "S143", why = "new: Drill (War Banner cooldown x0.85) takes Crushing Blow's one rank" },
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: the Warrior tree is a TreeDef; the old node / reference build is gone or rewritten (Paths/Warrior:*)",
			},
		},
		["Paths/Warrior:[guardian].rows[11].nodes[guardian_shieldWall2]*"] = {
			{ session = "S143", why = "removed: row 11 upgrades the capstone, and Shield Wall is the one-handed U" },
		},
		["Paths/Warrior:[guardian].rows[11].nodes[guardian_lastBastion2]*"] = {
			{
				session = "S143",
				why = "new: the capstone's upgrade (Last Bastion +1 / 2 s, reduction +2.5 / 5 points; Unbroken Wall's numbers)",
			},
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: the Warrior tree is a TreeDef; the old node / reference build is gone or rewritten (Paths/Warrior:*)",
			},
		},
		["Paths/Warrior:[berserker].rows[2].nodes[berserker_rhythm].values.rhythmMax*"] = {
			{
				session = "S143",
				why = "4-10 -> 2-4: on top of Rage's 6 stacks the cap is 8 / 9 / 10 (with 4-10 every rank hit maxStacks 10)",
			},
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: the Warrior tree is a TreeDef; the old node / reference build is gone or rewritten (Paths/Warrior:*)",
			},
		},
		["Paths/Warrior:[guardian].reference[defender]*"] = {
			{ session = "S143", why = "Unbroken Wall (Shield Wall) -> Unyielding Bastion (Last Bastion) in row 11" },
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: the Warrior tree is a TreeDef; the old node / reference build is gone or rewritten (Paths/Warrior:*)",
			},
		},
		["Paths/Warrior:[guardian].reference[loner]*"] = {
			{ session = "S143", why = "Unbroken Wall (Shield Wall) -> Unyielding Bastion (Last Bastion) in row 11" },
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: the Warrior tree is a TreeDef; the old node / reference build is gone or rewritten (Paths/Warrior:*)",
			},
		},
		["Paths/Warrior:[berserker].reference[fury]*"] = {
			{
				session = "S143",
				why = "the Two-Handed build: Battle Rhythm before the other directions' rows 1-2 (Fury from Rage at 20), the replaced nodes, Sunder / Execute / War Stomp in the rotation",
			},
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: the Warrior tree is a TreeDef; the old node / reference build is gone or rewritten (Paths/Warrior:*)",
			},
		},
		["Paths/Warrior:[berserker].reference[butcher]*"] = {
			{
				session = "S143",
				why = "the Two-Handed build: Battle Rhythm before the other directions' rows 1-2, the replaced nodes",
			},
		},
		-- S144 (DESIGN-18 §6.3): the Hunter's pools Bow (bow) and Crossbow (crossbow), the common skills, the directions
		-- with a skill node only in row 8 of the Scout (the Drive) and keystones in row 8 of the Marksman and the Trapper
		["Skills/Hunter:[heavyBolt]*"] = {
			{
				session = "S144",
				why = "new (S1 of the Crossbow, 1): Aimed Shot x1.3 on its S91 knots (187.2-302.9 %), cost 20, cooldown 5.2 (x1.3: the same damage per cooldown, slower); 5A poison 30 % over 6 s / 5B +39, 10A pierce 60 % (area option) / 10B +60 in the R4 bands",
			},
		},
		["Skills/Hunter:[pinningShot]*"] = {
			{
				session = "S144",
				why = "new (K1 of the Bow, 6): one target 70-130 % and a 2 s root (bosses and Elite IIs: a 40 % slow, Logic/Snare), cost 20, cooldown 12 like Shield Bash; 5B +14, 10A cooldown x0.8 / 10B +32 in the R4 bands, 5A +0.5 s (control)",
			},
		},
		["Skills/Hunter:[windstep]*"] = {
			{
				session = "S144",
				why = "new (O1 of the Bow, 10): +10-20 dodge points and +20-35 % movement for 4 s (own), cost 20, cooldown 20; 5A +2 s / 5B +5 dodge, 10A the next shot +25 % / 10B cooldown x0.75 (defence and movement, R4_UTILITY)",
			},
		},
		["Skills/Hunter:[toxicTips]*"] = {
			{
				session = "S144",
				why = "new (P1 of the Crossbow, 20): every main hit of a Crossbow skill adds a stack of the tip poison worth 10-20 % of the attack over 6 s (Data/Skills.CROSSBOW: at most 5 stacks, once a second per target); it feeds the Executioner's Bolt",
			},
		},
		["Skills/Hunter:[netShot]*"] = {
			{
				session = "S144",
				why = "new (K2 of the Crossbow, 33): a 5-stud circle at up to 30 studs, 60-110 % and a 2.5 s root (bosses: a 40 % slow, Logic/Snare), cost 30, cooldown 18; 5B +12 / 10B +26 in the R4 bands, 5A radius, 10A +0.5 s (control)",
			},
		},
		["Skills/Hunter:[deadlyBolt]*"] = {
			{
				session = "S144",
				why = "new (S3 of the Crossbow, 40): the finisher 180-260 %, x1.5 on a target with at least 3 stacks of the Hunter's poisons (Logic/Crossbow.venomMul), cost 25, cooldown 10; 5A +20 / 10A +35 bonus points (the threshold option gave 0 in the rotation), 5B +26 / 10B +52",
			},
		},
		["Skills/Hunter:[quickReload]*"] = {
			{
				session = "S144",
				why = "new (P2 of the Crossbow, 50): the Crossbow's skills only 4-12 % shorter cooldowns (Logic/Crossbow.cdrFor, one cap with the items' cooldown reduction)",
			},
		},
		["Skills/Hunter:[disengage].unlock"] = {
			{ session = "S144", why = "6 -> 4: C1 of the Hunter (DESIGN-18 §5 common ladder)" },
		},
		["Skills/Hunter:[huntersMark].unlock"] = {
			{
				session = "S144",
				why = "the Scout's row 7 (48) -> 12: C2 of the Hunter (common ladder); the values stay (rank 1 = the old rank 1)",
			},
		},
		["Skills/Hunter:[drawBead].unlock"] = {
			{ session = "S144", why = "the Marksman's row 4 (26) -> 30: C3 of the Hunter (common ladder)" },
		},
		["Skills/Hunter:[drawBead].values.crit[1]"] = {
			{ session = "S144", why = "20 -> 20.33: rank 1 at 30 keeps the old rank 2 at 30" },
		},
		["Skills/Hunter:[drawBead].values.critDmg[1]"] = {
			{ session = "S144", why = "26.5 -> 26.67: rank 1 at 30 keeps the old rank 2 at 30" },
		},
		["Skills/Hunter:[arrowRain].unlock"] = { { session = "S144", why = "10 -> 3: A1 of the Bow" } },
		["Skills/Hunter:[arrowRain].values.dmg[1]"] = {
			{
				session = "S144",
				why = "45 -> 36 at level 3: rank 3 (11) near the old rank 1 at 10, rank 5 (19) keeps the old rank 3 (knot)",
			},
		},
		["Skills/Hunter:[doubleShot].unlock"] = { { session = "S144", why = "3 -> 15: S2 of the Bow" } },
		["Skills/Hunter:[doubleShot].values.dmg[1]"] = {
			{
				session = "S144",
				why = "62 -> 77.75: rank 1 at 15 keeps the old rank 4 at 15 (rank 2 the old rank 5, rank 3 the old rank 6: knots)",
			},
		},
		["Skills/Hunter:[hawkEye].unlock"] = {
			{ session = "S144", why = "14 -> 20: P1 of the Bow (rank 1 at 20 = the old rank 1 at 20)" },
		},
		["Skills/Hunter:[venomArrow].unlock"] = {
			{ session = "S144", why = "18 -> 15: S2 of the Crossbow (the values stay: no drop at 18)" },
		},
		["Skills/Hunter:[venomArrow].breakpoints[5].a.values.poison"] = {
			{
				session = "S144",
				why = "5A 21 -> 15: R4 on the Crossbow's Trapper (stacks and poison nodes) 0.19 -> 0.14 (band 0.08-0.17)",
			},
			{
				session = "2026-12-16",
				why = "Łowca A P8: R4 with Venom Tips 30%",
			},
		},
		["Skills/Hunter:[venomArrow].breakpoints[10].b.values.poison"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: DoT/HoT deliver every tick (tick = total / Traits.ticks); total trimmed to keep the band",
			},
			{
				session = "S144",
				why = "10B 60 -> 28: R4 on the Crossbow's Trapper 0.45 -> 0.22 (band 0.17-0.28, |A - B| <= 0.05)",
			},
			{
				session = "2026-12-16",
				why = "Łowca A P8: R4 with Venom Tips 30%",
			},
		},
		["Skills/Hunter:[volley].unlock"] = { { session = "S144", why = "30 -> 26: A2 of the Bow" } },
		["Skills/Hunter:[volley].values.dmg[1]"] = {
			{ session = "S144", why = "25 -> 24 at 26: rank 2 (30) keeps the old rank 1 (knot)" },
		},
		["Skills/Hunter:[volley].breakpoints[5].b.values.dmg"] = {
			{ session = "S144", why = "5B 5 -> 4: R4 0.176 -> 0.14 at 70 (rank 5 at 42 from 26)" },
		},
		["Skills/Hunter:[piercingArrow].unlock"] = {
			{ session = "S144", why = "the Marksman's row 1 (10) -> 3: A1 of the Crossbow (Piercing Bolt)" },
		},
		["Skills/Hunter:[piercingArrow].values.dmg[1]"] = {
			{
				session = "S144",
				why = "200 -> 164.4 at level 3: rank 3 (11) keeps the old rank 1 at 10, rank 5 (19) the old rank 3 (knot)",
			},
		},
		["Skills/Hunter:[piercingArrow].breakpoints[5].b.effect.value"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: DoT/HoT deliver every tick (tick = total / Traits.ticks); total trimmed to keep the band",
			},
			{
				session = "S144",
				why = "5B bleed 50 -> 40: rank 5 is reached at 19 now, R4 at 20 0.20 -> 0.16 (the S91 band 0.08-0.17)",
			},
		},
		["Skills/Hunter:[stormArrow].unlock"] = {
			{ session = "S144", why = "the Marksman's row 7 (48) -> 60: U of the Bow" },
		},
		["Skills/Hunter:[stormArrow].values.dmg[1]"] = {
			{ session = "S144", why = "200 -> 266.7: rank 1 at 60 keeps the old rank 4 at 60" },
		},
		["Skills/Hunter:[heartseeker].unlock"] = {
			{ session = "S144", why = "the Marksman's capstone (60) -> 40: S3 of the Bow" },
		},
		["Skills/Hunter:[heartseeker].values.dmg[1]"] = {
			{ session = "S144", why = "220 -> 170 at 40: rank 6 (60) keeps the old rank 1 (knot)" },
		},
		["Skills/Hunter:[frostTrap].unlock"] = {
			{
				session = "S144",
				why = "the Trapper's row 1 (10) -> 6: K1 of the Crossbow (the root grows with the rank: no drop at 10)",
			},
		},
		["Skills/Hunter:[camouflage].unlock"] = {
			{
				session = "S144",
				why = "the Trapper's row 7 (48) -> 10: O1 of the Crossbow (no rank-dependent numbers)",
			},
		},
		["Skills/Hunter:[venomSnare].breakpoints[10].a.echo.pct"] = {
			{
				session = "S144",
				why = "10A 38 -> 44: R4 on the Crossbow's Trapper 0.15 -> 0.18 at 100 (band 0.17-0.28)",
			},
			{
				session = "S147",
				why = "44 -> 135: the echo repeats the trap's hit, a third of what it was (R4 of 10A 0.06 -> 0.18-0.22)",
			},
			{
				session = "2026-12-16",
				why = "Łowca A P8: R4 with Venom Tips 30%",
			},
		},
		["Skills/Hunter:[agility].unlock"] = {
			{ session = "S144", why = "the Scout's row 1 (10) -> 50: P2 of the Bow" },
		},
		["Skills/Hunter:[agility].values*"] = {
			{
				session = "S144",
				why = "dodge 2-10 -> 10-12, move 3-15 -> 15-18: rank 1 at 50 keeps the old rank 5 at 46",
			},
		},
		["Skills/Hunter:[falcon].unlock"] = {
			{ session = "S144", why = "the Scout's row 4 (26) -> 33: K2 of the Bow" },
		},
		["Skills/Hunter:[falcon].values.dmg[1]"] = {
			{ session = "S144", why = "27 -> 28.9: rank 1 at 33 keeps the old rank 2 at 30" },
		},
		["Skills/Hunter:[drive].unlock"] = {
			{ session = "S144", why = "the Scout's row 10 (80) -> row 8 (60): the Scout's capstone (DESIGN-18 §7)" },
		},
		["Skills/Hunter:[drive].values.dmg[1]"] = {
			{ session = "S144", why = "102 -> 90 at 60: rank 6 (79) keeps the old rank 1 at 80 (knot)" },
		},
		["Skills/init:CROSSBOW*"] = {
			{
				session = "S144",
				why = "new (Logic/Crossbow): Toxic Tips' stack 6 s, at most 5, once a second per target",
			},
		},
		["SkillCurves:knots.heavyBolt*"] = {
			{ session = "S144", why = "new: Heavy Bolt on Aimed Shot's S91 knots x1.3" },
		},
		["SkillCurves:knots.doubleShot*"] = {
			{
				session = "S144",
				why = "Double Shot unlocks at 15: the S91 knots move from ranks 5 / 6 (19 / 23) to ranks 2 / 3 (19 / 23), the same numbers",
			},
		},
		["SkillCurves:knots.piercingArrow*"] = {
			{
				session = "S144",
				why = "Piercing Arrow unlocks at 3: the knot moves from rank 3 (18) to rank 5 (19), the same 235.6",
			},
		},
		["SkillCurves:knots.arrowRain*"] = {
			{ session = "S144", why = "new: Arrow Rain unlocks at 3, rank 5 (19) keeps the old rank 3 (18)" },
		},
		["SkillCurves:knots.volley*"] = {
			{ session = "S144", why = "new: Volley unlocks at 26, rank 2 (30) keeps the old rank 1" },
		},
		["SkillCurves:knots.heartseeker*"] = {
			{ session = "S144", why = "new: Heartseeker unlocks at 40, rank 6 (60) keeps the old rank 1" },
		},
		["SkillCurves:knots.drive*"] = {
			{ session = "S144", why = "new: the Drive unlocks at 60 (row 8), rank 6 (79) keeps the old rank 1 at 80" },
		},
		["SkillPools/Hunter:version"] = {
			{
				session = "S144",
				why = "2 -> 3 (DESIGN-18 §10): both pools on the ladder and the directions' new nodes, a free reset",
			},
			{
				session = "2026-12-07",
				why = "pool version +1 (2026-12-07, new common passives C5-C8): one free skill reset on load (respecFree), the bought ranks stay",
			},
		},
		["Paths/Hunter:[marksman].rows[1].nodes[marksman_piercingArrow]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "removed: Piercing Arrow is the Crossbow's A1" },
		},
		["Paths/Hunter:[marksman].rows[1].nodes[marksman_fletching]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{
				session = "S144",
				why = "new: True Fletching (+3 crit damage points) takes Piercing Arrow's one rank (rows and need unchanged)",
			},
		},
		["Paths/Hunter:[marksman].rows[4].nodes[marksman_drawBead]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "removed: Draw a Bead is the Hunter's common C3" },
		},
		["Paths/Hunter:[marksman].rows[4].nodes[marksman_patience]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "new: Patience (Draw a Bead +1 crit point) takes Draw a Bead's one rank" },
		},
		["Paths/Hunter:[marksman].rows[7].nodes[marksman_stormArrow]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "removed: Storm Arrow is the Bow's U" },
		},
		["Paths/Hunter:[marksman].rows[7].nodes[marksman_poise]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "new: Poise (+0.5 crit points) takes Storm Arrow's one rank" },
		},
		["Paths/Hunter:[marksman].rows[8].nodes[marksman_heartseeker]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "removed: Heartseeker is the Bow's S3" },
		},
		["Paths/Hunter:[marksman].rows[8].nodes[marksman_deadEye]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{
				session = "S144",
				why = "new keystone (the Marksman's capstone, DESIGN-18 §7): one-target main hits on a target at 80 % health or more always crit (Logic/DeadEye) and +10 crit damage points, with any weapon",
			},
		},
		["Paths/Hunter:[trapper].rows[1].nodes[trapper_frostTrap]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "removed: Frost Trap is the Crossbow's K1" },
		},
		["Paths/Hunter:[trapper].rows[1].nodes[trapper_leathers]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "new: Hunter's Leathers (+1 % max HP) take Frost Trap's one rank" },
		},
		["Paths/Hunter:[trapper].rows[4].nodes[trapper_venomSnare]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "removed: Venom Snare is the Crossbow's A2" },
		},
		["Paths/Hunter:[trapper].rows[4].nodes[trapper_bait]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "new: Bait (Venom Snare's poison +10 points) takes Venom Snare's one rank" },
		},
		["Paths/Hunter:[trapper].rows[7].nodes[trapper_camouflage]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "removed: Camouflage is the Crossbow's O1" },
		},
		["Paths/Hunter:[trapper].rows[7].nodes[trapper_stalker]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "new: Stalker (+1 dodge point) takes Camouflage's one rank" },
		},
		["Paths/Hunter:[trapper].rows[8].nodes[trapper_snarefield]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "removed: Snarefield is the Crossbow's U" },
		},
		["Paths/Hunter:[trapper].rows[8].nodes[trapper_masterTrapper]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{
				session = "S144",
				why = "new keystone (the Trapper's capstone, DESIGN-18 §7): every trap hit adds a tip poison stack worth at least 15 % without the gap (Logic/Crossbow.tipFor) and every poison +10 %",
			},
		},
		["Paths/Hunter:[scout].rows[1].nodes[scout_agility]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "removed: Agility is the Bow's P2" },
		},
		["Paths/Hunter:[scout].rows[1].nodes[scout_fleet]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "new: Fleet Foot (+3 % movement) takes Agility's one rank" },
		},
		["Paths/Hunter:[scout].rows[4].nodes[scout_falcon]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "removed: the Falcon is the Bow's K2" },
		},
		["Paths/Hunter:[scout].rows[4].nodes[scout_falconer]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "new: Falconer (the Falcon +2 s) takes the Falcon's one rank" },
		},
		["Paths/Hunter:[scout].rows[7].nodes[scout_huntersMark]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "removed: Hunter's Mark is the Hunter's common C2" },
		},
		["Paths/Hunter:[scout].rows[7].nodes[scout_keenMark]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "new: Keen Mark (+0.5 vulnerability points) takes Hunter's Mark's one rank" },
		},
		["Paths/Hunter:[scout].rows[8].nodes[scout_royalFalcon]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "moved to row 10: the Drive is the Scout's capstone (row 8, DESIGN-18 §7)" },
		},
		["Paths/Hunter:[scout].rows[8].nodes[scout_drive]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "the Drive moved from row 10 to row 8 (the capstone)" },
		},
		["Paths/Hunter:[scout].rows[10].nodes[scout_drive]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "moved to row 8 (the capstone)" },
		},
		["Paths/Hunter:[scout].rows[10].nodes[scout_royalFalcon]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{
				session = "S144",
				why = "the Royal Falcon keystone moved from row 8 to row 10 (the Drive's old place, the same rank)",
			},
		},
		["Paths/Hunter:[marksman].reference[kingslayer]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{
				session = "S144",
				why = "the Bow build with a longbow (was the heavy crossbow), the replaced nodes, the rotation and rank order of both pools",
			},
		},
		["Paths/Hunter:[marksman].reference[eliteHunter]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{
				session = "S144",
				why = "the replaced nodes, the rotation and rank order of both pools (Piercing Bolt on 3 enemies)",
			},
		},
		["Paths/Hunter:[trapper].reference[poacher]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{
				session = "S144",
				why = "the Crossbow build: the replaced nodes, Net Shot, the Executioner's Bolt and Heavy Bolt in the rotation, the rank order",
			},
		},
		["Paths/Hunter:[trapper].reference[poisoner]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{
				session = "S144",
				why = "the Crossbow build with a crossbow (was the bow: the traps and poison are the Crossbow's), the replaced nodes and rotation",
			},
		},
		["Paths/Hunter:[scout].reference[partyHunter]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{
				session = "S144",
				why = "the Bow build: the replaced nodes (the Drive in row 8, the Royal Falcon in row 10), Pinning Shot and the other pool's skills in the rotation",
			},
		},
		["Paths/Hunter:[scout].reference[tracker]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (the old rows, nodes and model builds replaced)",
			},
			{ session = "S144", why = "the Bow build with a shortbow: the replaced nodes and the rotation of S144" },
		},
		-- S145 (DESIGN-18 §6.4): the Cleric's pools Scepter and Staff (light) and Mace and Flail (hammer), the common skills
		-- (Heal 4, Circle of Light 12, Resurrection 30, Devotion 45), the directions with skill nodes only in rows 4 and 8
		-- (the Healer: Prayer, Divine Intervention; Fortune: Roll of the Dice, Wheel of Fortune) and the Inquisitor's keystone
		["Skills/Cleric:[lightRay]*"] = {
			{
				session = "S145",
				why = "new (S1 of the light pool, 1): a holy projectile on Holy Strike's knots before S145 x0.85 (142-289 %), 25 % of the hit heals the most wounded ally (the caster solo), cost 12, cooldown 3; 5A heal +10 points (utility) / 5B +30, 10A +60 / 10B splash 40 % (area option) in the R4 bands",
			},
		},
		["Skills/Cleric:[blindingLight]*"] = {
			{
				session = "S145",
				why = "new (K1 of the light pool, 6): a 90-degree cone 60-110 %, the enemies miss their regular attacks for 3 s (misfortune, enemyMiss), cost 25, cooldown 12; 5B +14, 10A cooldown x0.8 in the R4 bands, 5A +1 s and 10B the wider cone (control, geometry)",
			},
		},
		["Skills/Cleric:[grace]*"] = {
			{
				session = "S145",
				why = "new (P1 of the light pool, 20): heals +7-12 % (what Devotion gave the dungeon Healer before 45: T-SK5 at 20 0.221, the S91 value), heal crits 20-60 % of the crit chance, +10-30 % on a target below LOW_HP_HEAL",
			},
		},
		["Skills/Cleric:[miracle]*"] = {
			{
				session = "S145",
				why = "new (S3 of the light pool, 40): the biggest single heal (26-32 % of the target's max HP + 13-18 % magic), a 1.2 s prayer, cost 40, cooldown 15; 5A +4 / 10B +8 in the R4 bands on the dungeon Healer, 5B -0.4 s and 10A a second target (utility)",
			},
		},
		["Skills/Cleric:[guidingLight]*"] = {
			{
				session = "S145",
				why = "new (P2 of the light pool, 50): every heal of a heal skill leaves a ward of 10-20 % of the HP it restored for 6 s, at most FAITH.wardCap % of the target's max HP (Logic/Faith.ward)",
			},
		},
		["Skills/Cleric:[consecrate]*"] = {
			{
				session = "S145",
				why = "new (A1 of the hammer pool, 3): 4 waves of 34-70 % in a 6-stud circle under the caster, cost 25, cooldown 10; 5B +6, 10B +1 wave in the R4 bands, 5A radius and 10A slow (geometry, control)",
			},
		},
		["Skills/Cleric:[holyChains]*"] = {
			{
				session = "S145",
				why = "new (K1 of the hammer pool, 6): one target 70-130 % and a 2 s root (bosses and Elite IIs: a 40 % slow, Logic/Snare) like Pinning Shot, cost 25, cooldown 12; 5B +14, 10A cooldown x0.8 in the R4 bands, 5A +0.5 s and 10B vulnerability (control, weakening)",
			},
		},
		["Skills/Cleric:[holyNova]*"] = {
			{
				session = "S145",
				why = "new (A2 of the hammer pool, 26): an 8-stud burst 120-200 % and a heal of the allies in the circle (3-5 % of their max HP + magic) in one cast, cost 45, cooldown 14; 10A echo 22 % / 10B +44 at 0.22 (R4 band, |A - B| 0), 5A radius and 5B +1 heal point (utility)",
			},
		},
		["Skills/Cleric:[rebuke]*"] = {
			{
				session = "S145",
				why = "new (K2 of the hammer pool, 33): a 100-degree cone 90-160 %, knockback 8 and the interrupt of an enemy player's channel (never a boss's), cost 30, cooldown 16; 5B +18, 10B cooldown x0.8 in the R4 bands, 5A radius and 10A stun (control)",
			},
		},
		["Skills/Cleric:[zeal]*"] = {
			{
				session = "S145",
				why = "new (P2 of the hammer pool, 50): every offensive cast of a Mace and Flail skill takes 0.3-0.8 s off the running cooldowns of the pool's other skills (Logic/Faith.zealCut)",
			},
		},
		["Skills/Cleric:[heal].unlock"] = {
			{ session = "S145", why = "3 -> 4: C1 of the Cleric (DESIGN-18 §5 common ladder)" },
		},
		["Skills/Cleric:[circleOfLight].unlock"] = {
			{ session = "S145", why = "14 -> 12: C2 of the Cleric; rank 3 (level 20) keeps the old rank 2 (knot)" },
		},
		["Skills/Cleric:[resurrection].unlock"] = {
			{ session = "S145", why = "Fortune's row 1 (10) -> 30: C3 of the Cleric" },
		},
		["Skills/Cleric:[resurrection].cooldown[1]"] = {
			{ session = "S145", why = "120 -> 86.67: rank 1 at 30 keeps the old rank 6 at 30" },
		},
		["Skills/Cleric:[resurrection].values.hp[1]"] = {
			{ session = "S145", why = "20 -> 42.22: rank 1 at 30 keeps the old rank 6 at 30" },
		},
		["Skills/Cleric:[devotion].unlock"] = { { session = "S145", why = "10 -> 45: C4 of the Cleric" } },
		["Skills/Cleric:[devotion].values.heal[1]"] = {
			{ session = "S145", why = "5 -> 20: rank 1 at 45 keeps the old rank 4 at 37" },
			{
				session = "S146",
				why = "20 -> 6 (rank 5 25 -> 9): T-SK5 of the light pool at 95-100 0.37 / 0.38 -> 0.33 / 0.34 (<= 0.35; the dungeon Healer buys Devotion at 95)",
			},
		},
		["Skills/Cleric:[radiance].unlock"] = { { session = "S145", why = "6 -> 3: A1 of the light pool" } },
		["Skills/Cleric:[radiance].values.dmg[1]"] = {
			{
				session = "S145",
				why = "130 -> 120 at 3: rank 5 (19) keeps the old rank 4 (18), rank 6 (23) the old rank 5 (22; knots)",
			},
		},
		["Skills/Cleric:[shieldOfFaith].unlock"] = { { session = "S145", why = "18 -> 10: O1 of the light pool" } },
		["Skills/Cleric:[shieldOfFaith].values.shieldHp[1]"] = {
			{ session = "S145", why = "12 -> 10 at 10: rank 3 (18) keeps the old rank 1 (knot)" },
		},
		["Skills/Cleric:[shieldOfFaith].values.shieldMag[1]"] = {
			{ session = "S145", why = "10 -> 8 at 10: rank 3 (18) keeps the old rank 1 (knot)" },
		},
		["Skills/Cleric:[renew].unlock"] = {
			{ session = "S145", why = "the Healer's row 1 (10) -> 15: S2 of the light pool" },
		},
		["Skills/Cleric:[renew].values*"] = {
			{
				session = "S145",
				why = "healHp 16 -> 16.89, healMag 10 -> 10.56: rank 1 at 15 keeps the old rank 2 at 14",
			},
		},
		["Skills/Cleric:[purify].unlock"] = {
			{ session = "S145", why = "the Inquisitor's row 1 (10) -> 33: K2 of the light pool" },
		},
		["Skills/Cleric:[purify].values*"] = {
			{ session = "S145", why = "healHp 8 -> 10.22, healMag 6 -> 8.22: rank 1 at 33 keeps the old rank 6 at 30" },
		},
		["Skills/Cleric:[brandOfLight].unlock"] = {
			{ session = "S145", why = "the Inquisitor's row 4 (26) -> 15: S2 of the hammer pool" },
		},
		["Skills/Cleric:[brandOfLight].values*"] = {
			{
				session = "S145",
				why = "dmg 120 -> 30, dot 170 -> 35 at 15: rank 4 (27) keeps the old rank 1 (knots); ranks 1-3 low, R1 of the hammer pool at 20 (2.09) under the S91 cap 2.104",
			},
		},
		["Skills/Cleric:[auraOfEndurance].unlock"] = {
			{ session = "S145", why = "the Inquisitor's row 7 (48) -> 10: O1 of the hammer pool" },
		},
		["Skills/Cleric:[auraOfEndurance].values*"] = {
			{
				session = "S145",
				why = "hp 5-15 -> 4-12: from level 10 (was 48) rank 10 comes at 46, a party aura of the whole pool",
			},
		},
		["Skills/Cleric:[divineWrath].unlock"] = { { session = "S145", why = "30 -> 20: P1 of the hammer pool" } },
		["Skills/Cleric:[divineWrath].values.bonus[1]"] = {
			{ session = "S145", why = "4 -> 2 at 20: rank 2 (29) keeps the old rank 1 (knot)" },
		},
		["Skills/Cleric:[judgement].unlock"] = { { session = "S145", why = "45 -> 40: S3 of the hammer pool" } },
		["Skills/Cleric:[judgement].values.dmg[1]"] = {
			{ session = "S145", why = "320 -> 300 at 40: rank 2 (44) keeps the old rank 1 (knot)" },
			{
				session = "S146",
				why = "300 -> 270 (rank 2 knot 320 -> 290, rank 10 kept): R9 of the hammer pool at 45 <= 0.86 x Furia (0.862 -> 0.855)",
			},
		},
		["Skills/Cleric:[prayer].unlock"] = {
			{ session = "S145", why = "Fortune's row 7 (48) -> the Healer's row 4 (26), DESIGN-18 §6.4" },
		},
		["Skills/Cleric:[prayer].values.mana[1]"] = {
			{ session = "S145", why = "25 -> 20: from 26 (was 48) the mana grows with the ranks bought earlier" },
		},
		["Skills/Cleric:[divineIntervention].unlock"] = {
			{ session = "S145", why = "the Healer's row 7 (48) -> row 8 (60): the Healer's capstone (DESIGN-18 §7)" },
		},
		["Skills/Cleric:[divineIntervention].values.invuln[1]"] = {
			{ session = "S145", why = "2 -> 2.5: rank 1 at 60 near the old rank 4 at 60" },
		},
		["Skills/Cleric:[divineIntervention].effects[1].duration[1]"] = {
			{ session = "S145", why = "2 -> 2.5: the invulnerability of values.invuln" },
		},
		["Skills/init:FAITH*"] = {
			{
				session = "S145",
				why = "new (Logic/Faith): Guiding Light's ward 6 s, at most 20 % of the target's max HP; the Wandering Brand's jump radius 8 studs",
			},
		},
		["Skills/init:BASTION*"] = {
			{
				session = "2026-12-15",
				why = "new (Logic/Bastion, Cleric A Bastion road): Passing Shield 30 studs, Warden's shield 6 s, Last Ward 30 studs and 60 s cooldown, Living Fortress fuse 60 s",
			},
		},
		["Luck:coin*"] = {
			{
				session = "2026-12-15",
				why = "new (Logic/Coin, Cleric A Golden Loot road): a coin lies 20 s, is picked up from 3 studs, the Magnet pulls at 40 studs/s, Golden Fever lasts at most 60 s, at most 10 coins on the ground per player",
			},
		},
		["Skills/init:SPRING*"] = {
			{
				session = "2026-12-15",
				why = "new (Logic/Spring, Cleric A Spring road): Stream copies Renew within 20 studs, Dormant Renew waits up to 20 s, Eternal Spring hops 30 studs below 90 % HP at most 4 times, Dew at most 2 % mana per second",
			},
		},
		["SkillCurves:knots.lightRay*"] = {
			{ session = "S145", why = "new: Light Ray on Holy Strike's knots before S145 x0.85" },
		},
		["SkillCurves:knots.radiance*"] = {
			{
				session = "S145",
				why = "new: Radiance unlocks at 3, ranks 5 / 6 (19 / 23) keep the old ranks 4 / 5 (18 / 22)",
			},
		},
		["SkillCurves:knots.shieldOfFaith*"] = {
			{ session = "S145", why = "new: Shield of Faith unlocks at 10, rank 3 (18) keeps the old rank 1" },
		},
		["SkillCurves:knots.circleOfLight*"] = {
			{ session = "S145", why = "new: Circle of Light unlocks at 12, rank 3 (20) keeps the old rank 2 (18)" },
		},
		["SkillCurves:knots.brandOfLight*"] = {
			{ session = "S145", why = "new: Brand of Light unlocks at 15, rank 4 (27) keeps the old rank 1 (26)" },
		},
		["SkillCurves:knots.divineWrath*"] = {
			{ session = "S145", why = "new: Divine Wrath unlocks at 20, rank 2 (29) keeps the old rank 1 (30)" },
		},
		["SkillCurves:knots.judgement*"] = {
			{ session = "S145", why = "new: Judgement unlocks at 40, rank 2 (44) keeps the old rank 1 (45)" },
		},
		["SkillPools/Cleric:version"] = {
			{
				session = "S145",
				why = "2 -> 3 (DESIGN-18 §10): both pools on the ladder and the directions' new nodes, a free reset",
			},
			{
				session = "2026-12-07",
				why = "pool version +1 (2026-12-07, new common passives C5-C8): one free skill reset on load (respecFree), the bought ranks stay",
			},
		},
		["Paths/Cleric:[healer].rows[1].nodes[healer_renew]*"] = {
			{ session = "S145", why = "removed: Renew is the light pool's S2" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[healer].rows[1].nodes[healer_solace]*"] = {
			{ session = "S145", why = "new: Solace (+2 % healing) takes Renew's one rank (rows and need unchanged)" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[healer].rows[4].nodes[healer_sanctuary]*"] = {
			{ session = "S145", why = "removed: Sanctuary is the light pool's A2" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[healer].rows[4].nodes[healer_prayer]*"] = {
			{ session = "S145", why = "new: Prayer is the Healer's row 4 skill (was Fortune's row 7)" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[healer].rows[7].nodes[healer_divineIntervention]*"] = {
			{ session = "S145", why = "moved to row 8 (the Healer's capstone)" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[healer].rows[7].nodes[healer_halo]*"] = {
			{ session = "S145", why = "new: Halo (Circle of Light +2 studs) takes Divine Intervention's one rank" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[healer].rows[8].nodes[healer_guardianAngel]*"] = {
			{ session = "S145", why = "removed: Guardian Angel is the light pool's U" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[healer].rows[8].nodes[healer_divineIntervention]*"] = {
			{ session = "S145", why = "Divine Intervention moved from row 7 to row 8 (the capstone)" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[fortune].rows[1].nodes[fortune_resurrection]*"] = {
			{ session = "S145", why = "removed: Resurrection is the Cleric's common C3" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[fortune].rows[1].nodes[fortune_clover]*"] = {
			{ session = "S145", why = "new: Four-Leaf Clover (+0.5 crit points) takes Resurrection's one rank" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[fortune].rows[7].nodes[fortune_prayer]*"] = {
			{ session = "S145", why = "removed: Prayer is the Healer's row 4 skill" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[fortune].rows[7].nodes[fortune_coin]*"] = {
			{
				session = "S145",
				why = "new: Coin Toss (Roll of the Dice's Wind face +1 attack speed point) takes Prayer's one rank",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[inquisitor].rows[1].nodes[inquisitor_purify]*"] = {
			{ session = "S145", why = "removed: Purify is the light pool's K2" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[inquisitor].rows[1].nodes[inquisitor_vow]*"] = {
			{
				session = "S145",
				why = "new: Vow (+1 % holy damage) takes Purify's one rank; not HP: the S32 group of the Cleric at 20 stays >= 0.30",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[inquisitor].rows[4].nodes[inquisitor_brandOfLight]*"] = {
			{ session = "S145", why = "removed: Brand of Light is the hammer pool's S2" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[inquisitor].rows[4].nodes[inquisitor_conviction]*"] = {
			{ session = "S145", why = "new: Conviction (+0.5 crit points) takes Brand of Light's one rank" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[inquisitor].rows[7].nodes[inquisitor_auraOfEndurance]*"] = {
			{ session = "S145", why = "removed: the Aura of Endurance is the hammer pool's O1" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[inquisitor].rows[7].nodes[inquisitor_enduring]*"] = {
			{ session = "S145", why = "new: Enduring Faith (the aura +1 % HP) takes the aura's one rank" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[inquisitor].rows[8].nodes[inquisitor_hammerOfHeaven]*"] = {
			{ session = "S145", why = "removed: Hammer of Heaven is the hammer pool's U" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[inquisitor].rows[8].nodes[inquisitor_wanderingBrand]*"] = {
			{
				session = "S145",
				why = "new keystone (the Inquisitor's capstone, DESIGN-18 §7): a brand skill's burn lands on the nearest other enemy within 8 studs for 60 % (Logic/Faith.brandShare) and holy damage +5 %, with any weapon",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[healer].reference[dungeon]*"] = {
			{
				session = "S145",
				why = "the light pool build (a scepter): the replaced nodes, Miracle and Light Ray in the rotation, the rank order",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[healer].reference[solo]*"] = {
			{
				session = "S145",
				why = "the light pool build with the holy staff: the replaced nodes, Light Ray and Blinding Light in the rotation, damage ranks first",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[fortune].reference[plunder]*"] = {
			{
				session = "S145",
				why = "the hammer pool build (a mace and a relic): the replaced nodes, Brand of Light, Judgement, Holy Chains and Consecrate in the rotation, the rank order",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[inquisitor].reference[solo]*"] = {
			{
				session = "S145",
				why = "the hammer pool build: the replaced nodes, Heal below 50 % for Purify's self heal, the pool's new skills in the rotation, the rank order",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		["Paths/Cleric:[inquisitor].reference[bulwark]*"] = {
			{ session = "S145", why = "the hammer pool build with a shield: the same changes as the solo build" },
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): całe drzewko Kapłana od nowa (TreeDef)",
			},
		},
		-- S146 (DESIGN-18 §13): balance 21-100 after the rework, the Warrior and the Cleric (docs/SESJE.md S146)
		["Skills/Warrior:[fortitude].values.hp[2]"] = {
			{
				session = "S146",
				why = "20 -> 14: the Guardian's EHP / Furia 1.87 / 2.18 / 2.17 -> 1.68 / 1.78 / 1.78 at 45 / 70 / 100 (1.6-1.8), ehpRed 1.3-1.5",
			},
		},
		["Skills/Warrior:[rage].values.hp[1]"] = {
			{
				session = "S146",
				why = "new: Rage +maxHp, rank 1 (20) 0 (1-20 unchanged): the two-handed pool's life after Fortitude went to Sword and Shield (S143)",
			},
		},
		["Skills/Warrior:[rage].values.hp[2]"] = {
			{
				session = "S146",
				why = "new: rank 5 (56) +17 % maxHp: Morvane's biggest blow on the Berserker 1.06 -> 0.98 HP (no support), the Inquisitor's HP / Furia 1.39-1.40 (1.3-1.4), the Guardian's EHP band",
			},
		},
		["Paths/Warrior:[standard].rows[3].nodes[standard_fervor].values.fervor[1]"] = {
			{
				session = "S146",
				why = "4 -> 5 (rank 3 12 -> 15): the Standard-Bearer's own damage S at 70 >= 0.55 with the banner and the cries on its bar (0.529 -> 0.554)",
			},
		},
		["Paths/Warrior:[standard].rows[3].nodes[standard_fervor].values.fervor[2]"] = {
			{ session = "S146", why = "12 -> 15: see fervor[1]" },
		},
		["Paths/Warrior:[berserker].reference[fury].nodes*"] = {
			{
				session = "S146",
				why = "the node order: Rending Cuts (row 5) before Amok and the Standard-Bearer's row 1 (Cleave 10A's bleed stacks need its duration: R4 at 45 0 -> 0.26)",
			},
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: the Warrior tree is a TreeDef; the old node / reference build is gone or rewritten (Paths/Warrior:*)",
			},
		},
		["Paths/Warrior:[berserker].reference[butcher].nodes*"] = {
			{ session = "S146", why = "the node order of the fury build (Rending Cuts before Amok)" },
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: the Warrior tree is a TreeDef; the old node / reference build is gone or rewritten (Paths/Warrior:*)",
			},
		},
		["Skills/Cleric:[devotion].values.heal[2]"] = {
			{ session = "S146", why = "25 -> 9: see heal[1] (T-SK5 at 95-100)" },
		},
		["Skills/Cleric:[grace].values.heal[2]"] = {
			{ session = "S146", why = "12 -> 10 (rank 1 at 20 kept): T-SK5 of the light pool at 100 0.347 -> 0.343" },
		},
		["Skills/Cleric:[divineWrath].values.bonus[2]"] = {
			{
				session = "S146",
				why = "20 -> 22 (rank 4 at 47 pinned by a knot): R9 of the hammer pool at 70 / 100 0.89 / 0.91 x Furia (0.85-0.91 / 0.87-0.93) with the reference builds' ranks in the bar's order",
			},
		},
		["Skills/Warrior:[cleave].breakpoints[5].b.values.bleed"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: DoT/HoT deliver every tick (tick = total / Traits.ticks); total trimmed to keep the band",
			},
			{
				session = "S146",
				why = "+20 -> +15: R4 of 5B 0.22 -> 0.16 at 45-100 (10A's stacks with Rending Cuts first), 0.12 -> 0.09 at 20 (0.08-0.17); R4_REPORT entry removed",
			},
		},
		["Skills/Cleric:[zeal].values.zeal[1]"] = {
			{
				session = "S146",
				why = "0.3 -> 0.1 s: the Inquisitor buys Zeal at 100 (ranks in the bar's order); 0.8 s a cast made R9 of the hammer pool 1.08 x Furia (0.87-0.93)",
			},
		},
		["Skills/Cleric:[zeal].values.zeal[2]"] = {
			{ session = "S146", why = "0.8 -> 0.2 s: see zeal[1] (R9 of the hammer pool at 100 0.91)" },
		},
		["SkillCurves:knots.divineWrath.bonus[4]"] = {
			{ session = "S146", why = "new, 14.67 pinned (rank 4 at 47 before S146) for the rank 5 20 -> 22" },
		},
		["SkillCurves:knots.brandOfLight.dmg[8]"] = {
			{
				session = "S146",
				why = "new: rank 8 (43) 213.3 -> 186, rank 10 kept: R9 of the hammer pool at 45 <= 0.86 x Furia",
			},
		},
		["SkillCurves:knots.brandOfLight.dot[8]"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: DoT/HoT deliver every tick (tick = total / Traits.ticks); total trimmed to keep the band",
			},
			{ session = "S146", why = "new: rank 8 (43) 270 -> 237 with dmg[8]" },
		},
		["SkillCurves:knots.judgement.dmg[2]"] = {
			{ session = "S146", why = "320 -> 290 with the rank 1 300 -> 270 (R9 of the hammer pool at 45)" },
		},
		-- S147 (DESIGN-18 §13): balance 21-100 after the rework, the Hunter, the Mage and the bosses (docs/SESJE.md S147)
		["LevelCurves:curves.manaCost.Mage[5][2]"] = {
			{
				session = "S147",
				why = "manaCost.Mage lowered from 25 (T-SK4 of the element variants: the pools cast every spell of their bar; at 45 / 70 / 100 the Arcanist's variants 2.0-2.4, the Destroyer's 2.0-2.8 but the ice Destroyer at 70); 45: 1.89 -> 1.096 (4.80 / 3.47 -> 2.78 / 2.01 Destroyer / Arcanist fire)",
			},
		},
		["LevelCurves:curves.manaCost.Mage[6][2]"] = {
			{
				session = "S147",
				why = "manaCost.Mage lowered from 25 (T-SK4 of the element variants: the pools cast every spell of their bar; at 45 / 70 / 100 the Arcanist's variants 2.0-2.4, the Destroyer's 2.0-2.8 but the ice Destroyer at 70); 50: 2.0375 -> 1.3",
			},
		},
		["LevelCurves:curves.manaCost.Mage[7][2]"] = {
			{
				session = "S147",
				why = "manaCost.Mage lowered from 25 (T-SK4 of the element variants: the pools cast every spell of their bar; at 45 / 70 / 100 the Arcanist's variants 2.0-2.4, the Destroyer's 2.0-2.8 but the ice Destroyer at 70); 55: 2.25 -> 1.4",
			},
		},
		["LevelCurves:curves.manaCost.Mage[8][2]"] = {
			{
				session = "S147",
				why = "manaCost.Mage lowered from 25 (T-SK4 of the element variants: the pools cast every spell of their bar; at 45 / 70 / 100 the Arcanist's variants 2.0-2.4, the Destroyer's 2.0-2.8 but the ice Destroyer at 70); 60: 2.3204 -> 1.55",
			},
		},
		["LevelCurves:curves.manaCost.Mage[9][2]"] = {
			{
				session = "S147",
				why = "manaCost.Mage lowered from 25 (T-SK4 of the element variants: the pools cast every spell of their bar; at 45 / 70 / 100 the Arcanist's variants 2.0-2.4, the Destroyer's 2.0-2.8 but the ice Destroyer at 70); 70: 2.59 -> 1.865",
			},
		},
		["LevelCurves:curves.manaCost.Mage[10][2]"] = {
			{
				session = "S147",
				why = "manaCost.Mage lowered from 25 (T-SK4 of the element variants: the pools cast every spell of their bar; at 45 / 70 / 100 the Arcanist's variants 2.0-2.4, the Destroyer's 2.0-2.8 but the ice Destroyer at 70); 100: 3.49 -> 2.1 (the Arcanist's variants 2.4 at most)",
			},
		},
		["SkillCurves:knots.deadlyBolt.dmg[8]"] = {
			{ session = "S147", why = "new: rank 8 (level 68) pinned for the rank 10 260 -> 248" },
		},
		["SkillCurves:knots.glacialSpike.dmg[7]"] = {
			{ session = "S147", why = "new: rank 7 (level 39) pinned for the rank 10 330 -> 360" },
		},
		["SkillCurves:knots.heavyBolt.dmg[6]"] = {
			{
				session = "S147",
				why = "x0.93 (level 21): with the rank 10 302.9 -> 281.7, the Crossbow's damage moves to its poison (R9: damage over time >= 25 % from 45; R7 of the heavy crossbow <= 1.35 at 100)",
			},
		},
		["SkillCurves:knots.immolate.dmg[8]"] = {
			{ session = "S147", why = "new: rank 8 (level 68) pinned for the rank 10 300 -> 283.3" },
		},
		["SkillCurves:knots.lightningLance.dmg[8]"] = {
			{ session = "S147", why = "new: rank 8 (level 68) pinned for the rank 10 200 -> 280" },
		},
		["SkillCurves:knots.shatter.dmg[8]"] = {
			{ session = "S147", why = "new: rank 8 (level 68) of the x1.15 pair pinned for the rank 10 265 -> 420" },
		},
		["SkillCurves:knots.thunderStrike.dmg[7]"] = {
			{ session = "S147", why = "new: rank 7 (level 39) pinned for the rank 10 400 -> 460" },
		},
		["SkillCurves:knots.venomArrow.dmg[2]"] = {
			{ session = "S147", why = "new: rank 2 (level 19) pinned (1-20 frozen) for the rank 10 152 -> 137" },
		},
		["SkillCurves:knots.venomArrow.poison[2]"] = {
			{ session = "S147", why = "new: rank 2 (level 19) pinned for the poison 50 -> 57.5 at rank 10" },
		},
		["Skills/Hunter:[deadlyBolt].values.dmg[2]"] = {
			{
				session = "S147",
				why = "260 -> 248: R7 of the Marksman with a heavy crossbow at 100 1.356 -> 1.343 (1.15-1.35) after the stronger Toxic Tips",
			},
		},
		["Skills/Hunter:[heavyBolt].values.dmg[2]"] = {
			{
				session = "S147",
				why = "302.9 -> 281.7 (x0.93 from 21, knot 6): the Crossbow's direct damage moves to its poison (R9 of the Crossbow)",
			},
		},
		["Skills/Hunter:[toxicTips].values.tip[2]"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: DoT/HoT deliver every tick (tick = total / Traits.ticks); total trimmed to keep the band",
			},
			{
				session = "S147",
				why = "20 -> 30 (ranks 2-5 from 29): R9 of the Crossbow, damage over time 0.20-0.24 -> 0.26-0.32 at 45-100",
			},
		},
		["Skills/Mage:[blizzard].breakpoints[10].b.values.dmg"] = {
			{ session = "S147", why = "+3.5 -> +3.8: R4 of 10B at 100 0.167 -> 0.18" },
		},
		["Skills/Mage:[blizzard].cost"] = {
			{
				session = "S147",
				why = "170 -> 270: T-SK4 of the Destroyer's ice variant at 100 1.64 -> 2.0 with the lower curve",
			},
		},
		["Skills/Mage:[deepFreeze].breakpoints[10].b.values.dmg"] = {
			{ session = "S147", why = "+30 -> +36: R4 |A - B| of 10 0.068 -> <= 0.05 with the higher base" },
		},
		["Skills/Mage:[deepFreeze].breakpoints[5].b.values.dmg"] = {
			{ session = "S147", why = "+13 -> +15: R4 of 5B 0.077 -> 0.09 with the higher base" },
		},
		["Skills/Mage:[deepFreeze].values.dmg[1]"] = {
			{
				session = "S147",
				why = "70 -> 80 (x1.15): R9 ice / fire on one target 0.85-0.95 at 70 / 100 (0.83 / 0.78 before)",
			},
		},
		["Skills/Mage:[deepFreeze].values.dmg[2]"] = {
			{ session = "S147", why = "120 -> 138: see dmg[1]" },
		},
		["Skills/Mage:[glacialSpike].values.dmg[2]"] = {
			{ session = "S147", why = "330 -> 360 (rank 7 pinned): R9 ice / fire on one target at 70 0.852 -> 0.862" },
		},
		["Skills/Mage:[immolate].values.dmg[2]"] = {
			{
				session = "S147",
				why = "300 -> 283.3 (rank 8 pinned): R9 lightning / fire on one target at 100 >= 1.10",
			},
		},
		["Skills/Mage:[lightningLance].breakpoints[10].b.values.dmg"] = {
			{ session = "S147", why = "+50 -> +65: R4 of 10B at 100 0.166 -> 0.21 with the higher base" },
		},
		["Skills/Mage:[lightningLance].breakpoints[5].b.values.dmg"] = {
			{ session = "S147", why = "+22 -> +30: R4 of 5B at 100 0.067 -> 0.087 with the higher base" },
		},
		["Skills/Mage:[lightningLance].values.dmg[2]"] = {
			{
				session = "S147",
				why = "200 -> 280 (rank 8 pinned): R9 lightning / fire on one target at 100 1.05 -> 1.10",
			},
		},
		["Skills/Mage:[meteorStorm].hits"] = {
			{ session = "S147", why = "6 -> 7: R4 of 5A (+1 impact) 0.174 -> 0.148" },
		},
		["Skills/Mage:[shatter].breakpoints[10].b.values.dmg"] = {
			{ session = "S147", why = "+55 -> +85: R4 of 10B at 100 0.131 -> 0.20 with the higher base" },
		},
		["Skills/Mage:[shatter].values.dmg[1]"] = {
			{ session = "S147", why = "160 -> 184 (x1.15): R9 ice / fire on one target at 70 / 100 >= 0.85" },
		},
		["Skills/Mage:[shatter].values.dmg[2]"] = {
			{
				session = "S147",
				why = "230 -> 420 (rank 8 pinned at the x1.15 value): R9 ice / fire on one target at 100 0.78 -> 0.86",
			},
		},
		["Skills/Mage:[tempest].cost"] = {
			{
				session = "S147",
				why = "170 -> 360: T-SK4 of the Destroyer's lightning variant at 100 1.55 -> 2.0 with the lower curve",
			},
		},
		["Skills/Mage:[tempest].values.dmg[1]"] = {
			{ session = "S147", why = "40 -> 29: R9 fire with its burn >= lightning on 3 targets 8 s at 100" },
		},
		["Skills/Mage:[tempest].values.dmg[2]"] = {
			{ session = "S147", why = "48 -> 34: see dmg[1]" },
		},
		["Skills/Mage:[thunderStrike].values.dmg[2]"] = {
			{
				session = "S147",
				why = "400 -> 460 (rank 7 pinned): R9 lightning / fire on one target at 100 >= 1.10 (70: 1.16)",
			},
		},
		["Bosses:byId.hrimvald.enrageAfter"] = {
			{
				session = "S156",
				why = "owner 2026-10-20: enrage at 60 min, boss stays 2 h (780 -> 3600; commit S149c, ledger session S156 because the snapshot is S154)",
			},
			{
				session = "2026-12-27",
				why = "60 -> 30 min with the 45 min window",
			},
		},
		["Bosses:byId.hrimvald.timeLimit"] = {
			{
				session = "S156",
				why = "owner 2026-10-20: the world boss stays until it is killed, at most 2 h (was 15 min)",
			},
			{
				session = "2026-12-15",
				why = "audyt lochy R01 P7 (owner 2026-12-15): the window 2 h -> 90 min (5400 s); with 18:00 added and the gathering across servers the fight takes 6-23 min (Balance.targetsS149)",
			},
			{
				session = "2026-12-27",
				why = "90 -> 45 min with the 19:00 start: gone before the Blood Moon and the tournament at 20:00 (a fight takes 6-23 min)",
			},
		},
		["Rarities:get.f(1).frame.thickness"] = {
			{ session = "S156", why = "looks only (owner 2026-10-20): thicker rarity frames on item slots" },
		},
		["Rarities:get.f(20).frame.thickness"] = {
			{ session = "S156", why = "looks only (owner 2026-10-20): thicker rarity frames on item slots" },
		},
		["Rarities:list[2].frame.thickness"] = {
			{ session = "S156", why = "looks only (owner 2026-10-20): thicker rarity frames on item slots" },
		},
		["Rarities:list[3].frame.thickness"] = {
			{ session = "S156", why = "looks only (owner 2026-10-20): thicker rarity frames on item slots" },
		},
		["Rarities:list[4].frame.thickness"] = {
			{ session = "S156", why = "looks only (owner 2026-10-20): thicker rarity frames on item slots" },
		},
		["WorldEvents:kinds.invasion.focus"] = {
			{
				session = "S156",
				why = "owner 2026-10-20 (the Invasion was thin and easy, monsters ran in from all over): waves 14 + 4 a player up to 36 in clusters of 7, on the 3 spawners nearest the ground's centre",
			},
		},
		["WorldEvents:kinds.invasion.wave.base"] = {
			{
				session = "S156",
				why = "owner 2026-10-20 (the Invasion was thin and easy, monsters ran in from all over): waves 14 + 4 a player up to 36 in clusters of 7, on the 3 spawners nearest the ground's centre",
			},
		},
		["WorldEvents:kinds.invasion.wave.cluster"] = {
			{
				session = "S156",
				why = "owner 2026-10-20 (the Invasion was thin and easy, monsters ran in from all over): waves 14 + 4 a player up to 36 in clusters of 7, on the 3 spawners nearest the ground's centre",
			},
		},
		["WorldEvents:kinds.invasion.wave.max"] = {
			{
				session = "S156",
				why = "owner 2026-10-20 (the Invasion was thin and easy, monsters ran in from all over): waves 14 + 4 a player up to 36 in clusters of 7, on the 3 spawners nearest the ground's centre",
			},
		},
		["WorldEvents:kinds.invasion.wave.perPlayer"] = {
			{
				session = "S156",
				why = "owner 2026-10-20 (the Invasion was thin and easy, monsters ran in from all over): waves 14 + 4 a player up to 36 in clusters of 7, on the 3 spawners nearest the ground's centre",
			},
		},
		["WorldBoss:schedule*"] = {
			{
				session = "S156",
				why = "owner 2026-10-20: the world boss twice a day (every 12 h from 08:00 UTC = 10:00 and 22:00 Polish summer time) instead of every 3 h",
			},
			{
				session = "S156",
				why = "S149c (owner 2026-10-20): 10:00 and 22:00 Polish time all year: local `times` {10, 0} / {22, 0} in the zone `tz` (CET +1, CEST +2 by the EU rule; 08 / 20 UTC in summer, 09 / 21 UTC in winter) instead of everyHours / offsetHour / minute; the loot model keeps ~0.67 fights a day for 2 h of play (Balance.S149)",
			},
			{
				session = "2026-12-15",
				why = "audyt lochy R01 P7/P3 (owner 2026-12-15, changes 2026-10-20): 18:00 and 22:00 every day, 10:00 on Saturday and Sunday only (times { h, m, weekend }); warnings 1800 / 600 / 120 s (a 30 min reminder, the gathering opens 15 min before)",
			},
			{
				session = "2026-12-27",
				why = "owner: one start every other day (`everyDays`, `fromDay`), 19:00 Polish time (was 18:00 and 22:00 daily, 10:00 at the weekend)",
			},
		},
		["WorldBoss:reward*"] = {
			{
				session = "S156",
				why = "S149c (owner 2026-10-20): EXP and gold x2 (expKills 16 -> 32, goldKills 24 -> 48: one fight ~25 % of a level at 80-99, he comes twice a day); the item Heroic 60 / Legendary 34 / Mythic 6 (was 72 / 24 / 4), the Legendary and Mythic weights times the contribution factor f = clamp(0.5 + 0.5 x own points / (all points / fighters), 0.5, 2) (factor lo 0.5, slope 0.5, hi 2); his own named item on top: chance 4 % x f + 1 % per rewarded fight without one, certain after 30 (named chance 0.04, step 0.01, pityAt 30; one per ~13 fights of an even share). Legendaries + Mythics per hour of play with the named item stay under 0.5 x Vaelgrath's (Balance.targetsS149 loot.*)",
			},
			{
				session = "2026-12-15",
				why = "audyt lochy R01 (owner 2026-12-15): P3 failMul 0 -> failByPhase { 0, 0.25, 0.5 }: a boss who left after the fighters broke phase 2 / 3 pays 25 % / 50 % of the EXP and gold (no item, no materials, the pity kept), so an empty morning server is no wasted hour; P4 expFactor lo 0.5 hi 1: EXP and gold times clamp(f, 0.5, 1) (x0.5 for 1 % of the points, x1 from an even share; the chances keep f up to x2); P5 the Hunter and the Mage roll a ring / an amulet as their second item (their chest armours are smith-only), a character under level 100 gets the seal in the item's place",
			},
			{
				session = "2026-12-27",
				why = "named.pityAt 30 -> 15: the boss comes every other day now, so a certain named item after ~30 days instead of ~60",
			},
		},
		["Items/Uniques:[unique_hrimvald_*"] = {
			{
				session = "S156",
				why = "S149c (owner 2026-10-20): eight named items of the world boss (two per class: the class weapon and an armour piece or shield), Mythic, bound, level 100, base stats x1.40 (1.15 x a rolled Mythic's 1.22; dungeon named 1.26), lines about 1.1 x Vaelgrath's within the S88 cap (2.5 x a rolled Mythic line); ItemScore >= 1.15 x the mean rolled Mythic of the base and above every dungeon named item of the slot (tests/worldboss.spec)",
			},
			{
				session = "2026-12-15",
				why = "audyt lochy R01 P5 (owner 2026-12-15): + the Hunter's ring (dex 26, crit 4 %, ice res 16) and the Mage's amulet (int 26, magic pierce 9, ice res 16), the second item those classes can drop (the mantle and the robe are smith-only); lines like the class weapon's minus its attack line, base x1.40 like the other eight",
			},
		},
		["WorldBoss:antechamber*"] = {
			{
				session = "S156",
				why = "new (owner 2026-10-20): the barrow's vestibule in front of the opening (centre r + 20, radius 16) is always free of PvP",
			},
			{
				session = "2026-12-23",
				why = "kurhan R07: r + 25, radius 26 (the main entrance is 62 wide, was 40) and the direction as data (dirX, dirZ: towards the main entrance, middle (532, 364)); it was always -Z",
			},
		},
		["WorldBoss:*"] = {
			{
				session = "S149",
				why = "new module: the world boss every 3 h from 02:00 UTC (warnings 600 / 120 s, marker 60 s), the Icewatch spot (490, 360, r 70; fighters r + 30), threshold 2 % of all points or 3 normal monsters' HP of level 100, reward 16 kills of EXP and 24 of gold of the character's level (one fight ~12-14 % of a level at 80-99), 2-4 essence crystals and a 25 % Legend Core, one item Heroic 72 / Legendary 24 / Mythic 4 with class bias 0.8: Legendaries and Mythics per hour of play 0.15 x Vaelgrath's per hour of fighting him (Balance.targetsS149)",
			},
		},
		["WorldBoss:spots[icewatchPlateau].free"] = {
			{
				session = "S149b",
				why = "new field: the middle of the arena (r - 10 studs) holds no prop of the barrow (room for the blows and brands)",
			},
		},
		["WorldBoss:players[1]"] = {
			{
				session = "S149b",
				why = "new field: the party size of the S149 model (10-20 players) on the map card and the wiki",
			},
		},
		["WorldBoss:players[2]"] = {
			{ session = "S149b", why = "new field: see players[1]" },
		},
		["WorldBoss:crowdLow"] = {
			{
				session = "2026-12-15",
				why = "audyt lochy R01 P2: the HUD's crowd count is orange up to 7, yellow 8-9, green from players[1] (10)",
			},
		},
		["WorldBoss:gather*"] = {
			{
				session = "2026-12-15",
				why = "audyt lochy R01 P1 (owner 2026-12-15): the gathering across world servers from 15 min before the start (before 900), a message every 20 s, forgotten after 60 s, at most 25 players of the reward's level per server (cap), 30 s between two joins of one player",
			},
		},
		["Items/Consumables:[hrimvald_seal*"] = {
			{
				session = "2026-12-15",
				why = "audyt lochy R01 P5 (owner 2026-12-15): Hrimvald's Seal, the named item of a character under level 100 (used from 100 it turns into one of the class's Hrimvald items); bound, never sold (price 1 like the other bound scrolls), a stack of 999",
			},
		},
		["WorldBoss:crowdHp*"] = {
			{
				session = "2026-12-15",
				why = "audyt lochy R01 P3 (owner 2026-12-15): the boss's HP follows the crowd, a line through 5 fighters = 45 % and 20 = 100 % (10 = 63 %, 15 = 82 %), never under 30 %, from the most fighters of the last 60 s at the spawn, while untouched and at every phase. Model (Balance.targetsS149): 5 players L100 ~9-10 min and win before the enrage, 10 L99 6.5-7.4 min (was 10-11.6 at full HP), 20 unchanged 5.1-5.8 min, more players always faster; the channel breaks from the same HP (5 players 4.3 s of 5.5)",
			},
		},
		["WorldBoss:spots[icewatchPlateau]*"] = {
			{
				session = "2026-12-23",
				why = "kurhan R07 (owner: much bigger, he is a big boss): the spot (490, 360) r 70 -> (680, 304) r 135, free 0 (the whole plaza is empty); leash and fighters' circle follow r (135 and 165)",
			},
		},
		["WorldBoss:reengage"] = {
			{
				session = "2026-12-23",
				why = "new: the world boss going home from a runaway fights on when hit within 0.6 x r (81 studs) of the middle: the way home is up to 135 studs = 12 s without a blow (70 studs, 8 s before), free damage for whoever drags him out",
			},
		},
		["WorldBoss:barReach"] = {
			{
				session = "2026-12-15",
				why = "audyt lochy R01 P1: the top boss bar shows within the fighters' circle + 60 studs of the boss (r 70 + 30 + 60)",
			},
			{
				session = "2026-12-23",
				why = "kurhan R07: 60 -> 80: with the plaza's r 135 the bar shows from 245 studs, the start of the barrow's alley",
			},
		},
		["WorldBoss:share*"] = {
			{
				session = "2026-12-15",
				why = "audyt lochy R01 P4 (owner 2026-12-15): the reward threshold is 1 % of all points (was 2 % or 3 normal monsters' HP of level 100, whichever was lower: ~0.5 % of his HP, one blow paid the full EXP); P2: the boss's blows on his target count at 0.5 (takenMul: the tank who takes the Forefather's Fist earns points, not only for blows intercepted for others)",
			},
		},
		["WorldBoss:emptyHeal*"] = {
			{
				session = "2026-12-15",
				why = "audyt lochy R01 (problem 9, five never win): the boss heals 1 % of his HP a second once his circle stood empty for 60 s (no wearing him down in turns between deaths)",
			},
		},
		["Seasons:*"] = {
			{
				session = "S152",
				why = "new module: the season pass pace. Points: kill 2, elite 10, elite2 40, boss 150, worldBoss 200, quest 60, side 40, contract 40, daily 80, weekly 250, worldEvent 120, bloodMoon 150, arena 20, achievement 50; 1000 a tier (40 tiers); 400 monster points a UTC day; growing cap 6500 x week of the season; catch-up x1.5 below 0.6 x tiers x elapsed share; 14 grace days. Model (Balance.targetsS152): 1 h a day finishes 40 tiers in week 8, 2-4 h a day in week 7 (the cap), 2 h a day from week 5 35-36 tiers, monster points 27 % at 2 h a day",
			},
			{
				session = "2026-12-15",
				why = "powroty/przepustka (Przepustka 2.0, owner accepted the audit): 50 tiers of 1000; monsters 300 a UTC day (was 400, with a toast); weekly cap 7000 x week (was 6500); dayGoal 1000 (the window's today line); new sources firstWin 150 (once a UTC day: a won boss, world boss, world event, Blood Moon or arena match) and challenge 300 (7 weekly challenges from a pool of 12, goals 1-300, open until the season ends); achievement 50 -> deed 50 (the Chronicle of Deeds, off while DEED_ACTIVE is false); STARS: points over the cap and after the last tier are season stars, 2000 each, 10 give the season star aura. Model (Balance.targetsS152, the standard 8-week season 2): 1-4 h a day reach the cap every week and finish 50 tiers in week 8, 1 h from week 5 41-45 tiers, 2 h from week 5 50, monster points 22-30 %",
			},
		},
		["Config:Returning*"] = {
			{
				session = "S153",
				why = "new: the returning bonus outside the pace model (like the login reward S100): after 7 days away, once per 14 days, an account with a character of level 10+ gets 3600 s of play in the world with +100 expBonus points (added to Fortune), the letter shows at most 6 changelog entries. Model (Balance.targetsS153): the bonus = 1 h of grinding EXP, the mean of the classes 0.5-0.8 of a level at 45 / 70 / 99 (asserted <= 0.8), about 2 levels at 10 / 20 (a level takes under an hour there; report)",
			},
			{
				session = "2026-12-15",
				why = "powroty-logowanie, audit powroty (owner 2026-12-15): a welcome card after 3+ days away with 3 + 3 potions of the level's quality (HP and class resource) and 1 Return Stone, once per break (outside the pace model, like the login reward); the letter opens on its own only after 7+ days",
			},
		},
		["Bosses:byId.hrimvald.minLevel"] = {
			{
				session = "S154",
				why = "owner 2026-10-18: world boss reward from level 70 (was 80; frostpeak opens at 70)",
			},
		},
		["Bosses:byId.hrimvald.moveSpeed"] = {
			{
				session = "2026-12-23",
				why = "kurhan R07: 13 -> 16 (the ways on the plaza r 135 are twice as long): a player's walk; phase 3 x1.2 = 19.2, under the sprint 21.6. In the 2.2 s between two attacks he gains at most 7 studs on a walking fighter, who still reaches him (18.7 studs from his middle)",
			},
		},
		["Bosses:byId.hrimvald.attacks[glacierStomp].radius"] = {
			{
				session = "2026-12-23",
				why = "kurhan R07: 16 -> 24: a melee fighter hits him from up to 18.7 studs, so the old circle was escaped by standing at arm's length; from his side to the edge 1.0 s of walking in a 2.2 s windup",
			},
		},
		["Bosses:byId.hrimvald.attacks[iceSpikes].length"] = {
			{
				session = "2026-12-23",
				why = "kurhan R07: 50 -> 80, as long as the pattern that replaces it (hv_spikeWave): past the ranged fighters' reach (47)",
			},
		},
		["Bosses:byId.hrimvald*"] = {
			{
				session = "S149",
				why = "new boss: the world boss, numbers from the S149 model (Balance.targetsS149): hpMul 7.8 (10 players L99 11.6 min, 20 players 5.8 min, with nodes 10.2 / 5.1), the blows on a Mage L100: fist 0.40 (tank), boulder 0.43, stomp 0.83, spikes 0.73, avalanche 0.71, the shared stone 7.2 Mage HP in all (10 in the circle 0.73, 7 in the circle 1.05), three brands 0.72 / 0.31, the winter 0.90 unless 0.7 % of its HP breaks it (10 players 4.8 s, 5 players 9.6 s), helpers 6 a phase at 95, enrage 13 min, leave at 15 min",
			},
		},
		["Tutorial:FIRST_DROP*"] = {
			{
				session = "S155b",
				why = "new: the first monster a new character kills drops once a Heroic, bound copy of the weapon it wields (same kind and element, so the skill pool stays) at its level: the first exciting drop of the first minutes and the item the gearUp quest asks to equip; a starting-weapon base at level 1-2, outgrown by ordinary drops within a few levels (no EXP, no gold)",
			},
		},
		["Tutorial:*"] = {
			{
				session = "S155",
				why = "new module: the tutorial reward at level 5 for every character made from S155 on (skipped or not): the title First Steps, 3 Stones of Return and 10 Small Health Potions, all bound; no EXP and no gold, so the pace of levels 1-20 is unchanged (balance1_20 without new entries). The stones are worth about one trip each, the potions one start pack (the arrival quest gives 5, Items.startingPotions 10): comfort, not power",
			},
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (the first hour): GIFTS, a small gift on levels 2-4 and 6-10: 20 Small / Medium Health Potions, 4 Stones of Return, 1 Map Stone, a Guardian blessing and two blessings of the class's line (rarity 1 and 2, 30 min each); no EXP, gold, Fortune or essence, so the pace and the upgrade economy of 1-20 are unchanged (balance1_20 without new entries): comfort, not power",
			},
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (audit 'pierwsza godzina' P5, fewer gifts but visible): GIFTS from eight packs to three milestones: level 3 the first skill's moment with 5 Small Health Potions (the first fights use them), level 7 the Scout's Trail (a look, price 0), level 10 a borrowed horse for 30 min of play (travel only, below Config.Mount.minLevel); stones, blessings and 15 potions dropped, still no EXP, gold, Fortune or power, old saves keep their count (no back pay)",
			},
		},
		["Stats:Formula.energyRegenBase"] = {
			{
				session = "S158",
				why = "owner 2026-10-20: slower regen so potions matter: energy 8 -> 4 per second out of combat (pool 101-200, a refill 25-50 s); with the in-combat x0.6 Warrior / Hunter sustained 60 s without potions -25 to -36 %, with potions -0 to -5 % (SkillModel.fight, potions as PotionService); grind kill times unchanged",
			},
		},
		["Stats:Formula.energyRegenCombatMul"] = {
			{
				session = "S158",
				why = "owner 2026-10-20: slower regen so potions matter: in combat (Config.CombatTimeout) the energy base x0.6 (2.4/s), gear and path energy regen in full; mana keeps its rate (0.5 % of the pool a second is already 2-8x slower than energy, Mage T-SK4 2-3 by design)",
			},
		},
		["Items/Consumables:[potion_energy_1].use.amount"] = {
			{
				session = "S158",
				why = "owner 2026-10-20: slower regen so potions matter: Small energy potion 30 -> 40 (40 % of the level-1 pool 101; the larger tiers already give 50 % or more of the pool where they start)",
			},
		},
		["Stats:byId.energyRegenCombat.decimals"] = {
			{
				session = "S158",
				why = "new derived stat: energy regeneration in combat (Logic/StatCalc, character window), shown after the energy regen",
			},
		},
		["Stats:byId.energyRegenCombat.order"] = {
			{
				session = "S158",
				why = "new derived stat: energy regeneration in combat (Logic/StatCalc, character window), shown after the energy regen",
			},
		},
		["Stats:byId.costReduce.order"] = {
			{ session = "S158", why = "display order only: the new energyRegenCombat stat sits after energyRegen" },
		},
		["Stats:byId.moveSpeed.order"] = {
			{ session = "S158", why = "display order only: the new energyRegenCombat stat sits after energyRegen" },
		},
		["Stats:byId.expBonus.order"] = {
			{ session = "S158", why = "display order only: the new energyRegenCombat stat sits after energyRegen" },
		},
		["Stats:byId.dropBonus.order"] = {
			{ session = "S158", why = "display order only: the new energyRegenCombat stat sits after energyRegen" },
		},
		["Stats:byId.goldBonus.order"] = {
			{ session = "S158", why = "display order only: the new energyRegenCombat stat sits after energyRegen" },
		},
		["Stats:byId.potionDiscount.order"] = {
			{ session = "S158", why = "display order only: the new energyRegenCombat stat sits after energyRegen" },
		},
		["HazardPatterns:*"] = {
			{
				session = "S159",
				why = "new module: dodgeable hazard patterns of the bosses (projectiles, lobs, waves, rings, breath) and real arrows / bolts of ranged monsters and Elite II throws; owner COMBAT 2026-10-21; every pattern warns >= 0.6 s, flies <= 70 studs/s, per-hit share of a Mage's HP <= 0.45 (tests/hazards.spec)",
			},
			{
				session = "2026-12-23",
				why = "kurhan R07 (owner: a boss this big on a plaza r 135, was 70): Hrimvald's patterns use the plaza and reach the ranged fighters (up to 47 studs from him): glacier walls 270 wide with three gaps of 20 at 17 studs/s, a second fall of ten ice blocks a second after the first, 22 shards within 90 studs, a breath of 64 studs with a longer warning (1.5 -> 2.2 s), javelins 125 studs far, spikes 80, a second, weaker stomp ring (share 0.7) out to 90; every one can be walked out of (16 studs/s) after 0.6 s of standing still from any place (tests/hrimvaldplaza.spec); at most one hit a cast as before",
			},
		},
		["BossTuning:patterns*"] = {
			{
				session = "S159",
				why = "new: which boss attacks fly as dodgeable patterns (replace: same damage, one hit), extra patterns after area attacks and timed ambient patterns per phase (phase 2+ escalation); damage = x the boss attack per hit, capped by tests/hazards.spec (owner COMBAT 2026-10-21)",
			},
			{
				session = "2026-12-23",
				why = "kurhan R07: Hrimvald's javelins at 3 fighters instead of 2 (the plaza is almost four times the area, 10-20 players stand wider apart); the damage per hit stays",
			},
		},
		["BossTuning:arenaRadius*"] = {
			{
				session = "S159",
				why = "new: studs of the circle bouncing projectiles reflect off (dungeon floor 74 with nothing solid within 50; world boss spot 70)",
			},
			{
				session = "2026-12-23",
				why = "kurhan R07: the world boss's circle 64 -> 125 (plaza r 135, 10 studs inside its edge); none of his projectiles bounces today",
			},
		},
		["BossTuning:extra.morvane.shield.every"] = {
			{
				session = "S159",
				why = "the shield extra is now a 3-arm spiral of soul bolts (mv_spiral), longer than the old single area: every 6 s instead of 4 so the shield phase keeps the same pressure",
			},
		},
		["Combat:basicWind*"] = {
			{
				session = "S159",
				why = "new: a monster's basic attack draws back for this long before it lands (melee 0.45 s, ranged 0.35 s) so it can be read and stepped out of; the blow lands only if the target is still in reach",
			},
			{
				session = "S159a",
				why = "new throw = 0.5: an Elite II's throw at a fleeing target is drawn back (a visible throw / spell pose) before the rock or bolt flies; the throw's interval, damage and reach are unchanged, it only leaves 0.5 s later",
			},
			{
				session = "S160r",
				why = "studio review 2026-10-21 (monsters struck with no visible wind-up): melee 0.45 -> 0.55, ranged 0.35 -> 0.5, throw 0.5 -> 0.6, so the draw before the strike (windup - Gait.STRIKE_SECONDS 0.14) lasts 0.41 / 0.36 / 0.46 s. DPS: the interval between blows is unchanged (sustained damage on a target that stands is the same); the first blow of a fight lands 0.1-0.15 s later and a target has that much longer to step out of reach (windReach), so damage taken by players who move drops a little",
			},
		},
		["Combat:basicWindVariant*"] = {
			{
				session = "S160r",
				why = "new: an Elite draws its regular blow 1.2x, an Elite II and a boss 1.35x as long (0.66 / 0.74 s melee): heavier monsters read heavier; intervals unchanged (same sustained DPS), the first blow a little later and easier to step out of",
			},
		},
		["Combat:windReach"] = {
			{
				session = "S159",
				why = "new: reach x this at the end of the windup (a target that stepped back escapes the blow)",
			},
		},
		["Combat:windSlack"] = {
			{
				session = "S159",
				why = "new: studs added to the reach at the end of the windup (latency slack)",
			},
		},
		["WanderingMerchant:*"] = {
			{
				session = "S159w",
				why = "new module (owner 2026-10-20): the wandering merchant every 3 h for 45 min; gear of the band's levels Unique 70 / Heroic 27 / Legendary 3 (never Mythic), Unique 360 x ilvl and Heroic 1080 x ilvl gold (about 120 / 360 kills of that level), Legendary 400 Hunter's Marks, 1 each a visit; 2 materials (essences 1 a visit, ores and herbs ~3-4x their value), a caravan dye 12000 gold, 3 consumables (potions at 80 % of the alchemist, a Heroic blessing 60 x level, stones, a Scroll of Protection 400 x level); everything bound and never sold back",
			},
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: teleport stones dearer: 3 Map Stones 480 -> 2100, a Dungeon Stone 450 -> 2100 (Portal Master 800 / 2400)",
			},
			{
				session = "2026-12-15",
				why = "SKLEPY-2026-12-15, shops audit P2-P4 (owner accepted): no Unique gear (Heroic 97 / Legendary 3), Heroic 1080 -> 260 x level (about 3x the smith's ~86 x L instead of 12x), item level = the buyer's level (not the map's); a rarity a stop (gear 6: Heroic 85 / Legendary 15, legend core 150 marks 1, Scroll of Protection 400 x level 2, caravan dye 12000 2), the core and the scroll left the pools, the dye is only a rarity; one local material a region visit (the region's rare material 1 for ~8x value, a Legendary recipe part 5 for ~4x value)",
			},
		},
		["WanderingMerchant:consumables[stone_dungeon]*"] = {
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): the wandering merchant's Dungeon Stone offer is gone with the dungeon stones; 3 Stones of Travel stay",
			},
		},
		["Quests/Main:byId.gearUp.reward.items[backpack_30].n"] = {
			{
				session = "S161",
				why = "1 -> none: owner 2026-10-23, the bigger backpack of gearUp comes on accept (start) instead of on hand-in; the same item, given earlier",
			},
		},
		["Quests/Main:byId.gearUp.start[backpack_30].n"] = {
			{
				session = "S161",
				why = "new: the gearUp backpack on accept (the quest asked to equip an item and players read it as the new backpack)",
			},
		},
		["Combat:wanderSpeedMul"] = {
			{
				session = "S162m",
				why = "new (owner 2026-10-25, ANIM-WZORCE R1): wandering and patrolling walk at 0.4 x moveSpeed (wolf 5.6 studs/s) so the walk is seen; the chase runs at x1 as before. A world event champion walks its route at this pace too (it covers less of its loop in 15 min, the fight is the same); no damage or fight-time change",
			},
		},
		["Combat:meleeApproach"] = {
			{
				session = "S162m",
				why = "new (ANIM-WZORCE R2): a melee monster walks on to 0.6 x its reach (wolf 5.1 instead of 8.5 studs) before it stands, so blows meet the target; a blow still starts anywhere within the reach and its hit rule (reach x 1.5 + 3) stays: same DPS and first-hit time; stepping back out of a blow needs ~0.4 x reach more (the monster stands closer)",
			},
		},
		["Combat:returnSpeedMultiplier"] = {
			{
				session = "S162m",
				why = "1.25 -> 0.7 (ANIM-WZORCE R1): going home is a calm trot (wolf 9.8 studs/s) instead of a sprint; no healing on the way as before, a hit within the hard leash still turns it back. Players catch a leaving monster more easily; no damage change",
			},
		},
		["Combat:returnTimeout"] = {
			{
				session = "S162m",
				why = "12 -> 20 s: the slower trot home from the hard leash (150 studs, ~16.5 s at 13 x 0.7) still ends on foot instead of in a teleport",
			},
		},
		["MonsterAbilities:byId.leap.dash*"] = {
			{
				session = "S162m",
				why = "new (owner 2026-10-25, ANIM-WZORCE Q6): the Elite II wolf's (cat's, hyena's) leap really leaps the last 0.35 s of its windup, a short hop (1-4 studs) to 0.6 x reach in front of its circle; damage, area and windup unchanged, the next blow comes from where it landed (a few studs closer: no measurable DPS change)",
			},
		},
		["MonsterAbilities:byId.charge.dash*"] = {
			{
				session = "S162m",
				why = "new (ANIM-WZORCE Q6): the Elite II boar's charge really runs its line the last 0.4 s (up to 20 studs, ~37 studs/s, arc 0) to stand in front of where the target was; damage, line and windup unchanged. It then stands at its target, so its next blow (0.5 x interval after the cast) comes up to ~1 s sooner than walking back in: a little more Elite II boar DPS",
			},
		},
		["MonsterAbilities:byId.pounce.dash*"] = {
			{
				session = "S162m",
				why = "new: the flight the clients draw before Pounce's teleport (0.4 s, arc 0.25 x distance within 2-6 studs x scale); the server still moves it at the blow: no fight change",
			},
		},
		["MonsterAbilities:byId.warlordLeap.dash*"] = {
			{
				session = "S162m",
				why = "new: the flight the clients draw before the commander's leap lands (0.5 s, arc 0.25 x distance within 3-8 studs x scale); the server still moves it at the blow: no fight change",
			},
		},
		["MonsterRelease:*"] = {
			{
				session = "S162m",
				why = "new module (ANIM-WZORCE §1.3 rule 8): a ranged shot and the Elite II throw start at the mouth, beak or hand (`fwd` x the drawn height ahead, `side` to the right) instead of the root's centre: 0.6-2.9 studs closer to the target, at most ~15 % of a ranged kind's range (wyvern 2.9 of 22): the projectile lands ~0.02-0.07 s sooner, damage unchanged",
			},
		},
		["Combat:stuckTime"] = {
			{
				session = "S162e",
				why = "S162e (owner's tester 2026-10-31: monsters stuck on obstacles were cheesed from behind rocks and ledges; Logic/Pursuit): removed: the S22 stuck rule (5 s without moving or attacking = home, still hittable, and a hit turned it back into the fight) became the evade (pursuit*): a monster that cannot reach a target hitting it heals to full and goes home immune; fights a monster can win are unchanged",
			},
		},
		["Combat:pursuitProgress"] = {
			{
				session = "S162e",
				why = "S162e (owner's tester 2026-10-31: monsters stuck on obstacles were cheesed from behind rocks and ledges; Logic/Pursuit): new: studs towards where it walks (its target or its path's next point) that count as progress; sliding along a wall or jittering counts nothing, a chase at 13 studs/s gains it in ~0.1 s; no fight change",
			},
		},
		["Combat:pursuitRepath"] = {
			{
				session = "S162e",
				why = "S162e (owner's tester 2026-10-31: monsters stuck on obstacles were cheesed from behind rocks and ledges; Logic/Pursuit): new: 1.75 s without progress = a new path (owner's ~1.5-2 s); no fight change",
			},
		},
		["Combat:pursuitEvade"] = {
			{
				session = "S162e",
				why = "S162e (owner's tester 2026-10-31: monsters stuck on obstacles were cheesed from behind rocks and ledges; Logic/Pursuit): new: 4.5 s without progress (or no path after 1.75 s) while its blow, shot or Elite II throw cannot reach = evade (immune, full HP, damage record cleared, home); a cheesing player loses the kill and its EXP, fights in the open are unchanged (standing in reach is progress)",
			},
		},
		["Combat:evadeCalm"] = {
			{
				session = "S162e",
				why = "S162e (owner's tester 2026-10-31: monsters stuck on obstacles were cheesed from behind rocks and ledges; Logic/Pursuit): new: 6 s after an evade the monster takes no aggro by sight (a hit still starts a fight): no ping-pong with a player on an unreachable spot next to its home; no fight change",
			},
		},
		["Combat:pathPerSecond"] = {
			{
				session = "S162e",
				why = "S162e (owner's tester 2026-10-31: monsters stuck on obstacles were cheesed from behind rocks and ledges; Logic/Pursuit): new: the server's PathfindingService budget, 8 paths a second (server cost only; phones are clients); no fight change",
			},
		},
		["Combat:pathBurst"] = {
			{
				session = "S162e",
				why = "S162e (owner's tester 2026-10-31: monsters stuck on obstacles were cheesed from behind rocks and ledges; Logic/Pursuit): new: at most 4 saved paths of that budget at once; no fight change",
			},
		},
		["Combat:pathGap"] = {
			{
				session = "S162e",
				why = "S162e (owner's tester 2026-10-31: monsters stuck on obstacles were cheesed from behind rocks and ledges; Logic/Pursuit): new: one path per monster every 1.5 s at most; no fight change",
			},
		},
		["Combat:pathMove"] = {
			{
				session = "S162e",
				why = "S162e (owner's tester 2026-10-31: monsters stuck on obstacles were cheesed from behind rocks and ledges; Logic/Pursuit): new: a new path once the target moved 8 studs from the old path's end; no fight change",
			},
		},
		["Combat:meleeUp"] = {
			{
				session = "S162e",
				why = "S162e (Studio test 2026-10-31: a wolf under a perched target never evaded; Logic/Pursuit): new: a melee blow reaches a target at most 2.5 studs over the monster's feet (a tall body: half its height); before, any height within the flat reach was hit (a wolf under a roof hit a player 34 studs up). Fights on even ground are unchanged; a player on a roof, rock or ledge 3+ studs up is out of a small monster's reach and it evades",
			},
		},
		["Combat:meleeDown"] = {
			{
				session = "S162e",
				why = "S162e (Studio test 2026-10-31: a wolf under a perched target never evaded; Logic/Pursuit): new: a melee blow reaches a target at most 4 studs below the monster's feet; fights on even ground are unchanged",
			},
		},
		["Combat:pathFailEvade"] = {
			{
				session = "S162e",
				why = "S162e (Studio test 2026-10-31: a wolf under a perched target never evaded; Logic/Pursuit): new: 3 path answers in a row with no way make a monster that cannot hit its target evade; fights it can reach are unchanged",
			},
		},
		["Combat:pathPerFrame"] = {
			{
				session = "S162e",
				why = "S162e (Studio test 2026-10-31: a wolf under a perched target never evaded; Logic/Pursuit): new: at most 1 path computation started per server frame (performance only); no fight change",
			},
		},
		["Quests/Main:byId.harpyRocks.reward.items[stone_map_perm].n"] = {
			{
				session = "S162t",
				why = "S162t (owner 2026-11-01, DESIGN §13a): the level 78 main quest also gives one Everlasting Map Stone (unset, set by the character on its first use, rests 30 min after a teleport); travel comfort, no EXP, gold or power",
			},
		},
		["Combat:packLeader*"] = {
			{
				session = "2026-12-15",
				why = "elites audit P4 (owner accepted 2026-12-15 14:03): new: one pack leader (an Elite of the group's main kind with at least 2 followers) in every hunting ground of a region map from level 3, back 180-300 s after its death (since 2026-12-23 Combat.eliteRespawn); the Elite's own numbers (Data/Combat.variants) unchanged",
			},
		},
		["Combat:respawn.*"] = {
			{
				session = "2026-12-23",
				why = "owner 2026-12-23: an ordinary monster comes back after 1 minute, an Elite after 2 (E2 unchanged); solo EXP/h stays (tools/spawn_sim.luau: a lone hunter never empties a ground), more groups per ground for parties",
			},
		},
		["Combat:eliteRespawn.*"] = {
			{
				session = "2026-12-23",
				why = "owner 2026-12-23: an ordinary monster comes back after 1 minute, an Elite after 2 (E2 unchanged); solo EXP/h stays (tools/spawn_sim.luau: a lone hunter never empties a ground), more groups per ground for parties",
			},
		},
		["MonsterAbilities:ELITE_OWN*"] = {
			{
				session = "2026-12-15",
				why = "elites audit P3 (owner accepted 2026-12-15 14:03): new: an Elite also uses its kind's ability at 0.7 x the damage, +0.5 s windup and 1.3 x the cooldown of its Elite II's (telegraphed, dodgeable like Heavy Blow; the balance model counts neither)",
			},
		},
		["Skills/Warrior:[battleHardened]*"] = {
			{
				session = "2026-12-07",
				why = "new common passive C5 (owner 2026-12-07: too many skill points, too few passives): out-of-combat health regeneration +5..50 %, 10 ranks, a rank every 2 levels from 2; comfort, no fight change; the balance model buys it only with points left over",
			},
		},
		["Skills/Warrior:[spoilsOfWar]*"] = {
			{
				session = "2026-12-07",
				why = "new common passive C6 (owner 2026-12-07: too many skill points): gold from monsters +1..8 % (Warrior, Hunter) or potions -1..10 % (Mage, Cleric), 10 ranks, a rank every 2 levels from 5; economy comfort, no fight change",
			},
		},
		["Skills/Warrior:[warriorStamina]*"] = {
			{
				session = "2026-12-07",
				why = "new common passive C7 (owner 2026-12-07: points must be scarce): max energy +2..20 or max mana +1..10 %, 10 ranks from 25 (rank 10 at 61); a sink competing with skill ranks, the model buys it last",
			},
		},
		["Skills/Warrior:[weaponMastery]*"] = {
			{
				session = "2026-12-07",
				why = "new common passive C8 (owner 2026-12-07: points must be scarce): +1..6 % attack (physical / magic), +2..15 % crit damage (Hunter) or +1..6 % healing (Cleric), 10 ranks from 55 (rank 10 at 91); with 107 points on 100 a pool fills ~61 % of its 175 base ranks",
			},
		},
		["Skills/Hunter:[fieldDressing]*"] = {
			{
				session = "2026-12-07",
				why = "new common passive C5 (owner 2026-12-07: too many skill points, too few passives): out-of-combat health regeneration +5..50 %, 10 ranks, a rank every 2 levels from 2; comfort, no fight change; the balance model buys it only with points left over",
			},
		},
		["Skills/Hunter:[skinning]*"] = {
			{
				session = "2026-12-07",
				why = "new common passive C6 (owner 2026-12-07: too many skill points): gold from monsters +1..8 % (Warrior, Hunter) or potions -1..10 % (Mage, Cleric), 10 ranks, a rank every 2 levels from 5; economy comfort, no fight change",
			},
		},
		["Skills/Hunter:[trackerStamina]*"] = {
			{
				session = "2026-12-07",
				why = "new common passive C7 (owner 2026-12-07: points must be scarce): max energy +2..20 or max mana +1..10 %, 10 ranks from 25 (rank 10 at 61); a sink competing with skill ranks, the model buys it last",
			},
		},
		["Skills/Hunter:[deadlyAim]*"] = {
			{
				session = "2026-12-07",
				why = "new common passive C8 (owner 2026-12-07: points must be scarce): +1..6 % attack (physical / magic), +2..15 % crit damage (Hunter) or +1..6 % healing (Cleric), 10 ranks from 55 (rank 10 at 91); with 107 points on 100 a pool fills ~61 % of its 175 base ranks",
			},
		},
		["Skills/Mage:[calmMind]*"] = {
			{
				session = "2026-12-07",
				why = "new common passive C5 (owner 2026-12-07: too many skill points, too few passives): out-of-combat health regeneration +5..50 %, 10 ranks, a rank every 2 levels from 2; comfort, no fight change; the balance model buys it only with points left over",
			},
		},
		["Skills/Mage:[potionLore]*"] = {
			{
				session = "2026-12-07",
				why = "new common passive C6 (owner 2026-12-07: too many skill points): gold from monsters +1..8 % (Warrior, Hunter) or potions -1..10 % (Mage, Cleric), 10 ranks, a rank every 2 levels from 5; economy comfort, no fight change",
			},
		},
		["Skills/Mage:[deepWell]*"] = {
			{
				session = "2026-12-07",
				why = "new common passive C7 (owner 2026-12-07: points must be scarce): max energy +2..20 or max mana +1..10 %, 10 ranks from 25 (rank 10 at 61); a sink competing with skill ranks, the model buys it last",
			},
		},
		["Skills/Mage:[arcaneMastery]*"] = {
			{
				session = "2026-12-07",
				why = "new common passive C8 (owner 2026-12-07: points must be scarce): +1..6 % attack (physical / magic), +2..15 % crit damage (Hunter) or +1..6 % healing (Cleric), 10 ranks from 55 (rank 10 at 91); with 107 points on 100 a pool fills ~61 % of its 175 base ranks",
			},
		},
		["Skills/Cleric:[serenity]*"] = {
			{
				session = "2026-12-07",
				why = "new common passive C5 (owner 2026-12-07: too many skill points, too few passives): out-of-combat health regeneration +5..50 %, 10 ranks, a rank every 2 levels from 2; comfort, no fight change; the balance model buys it only with points left over",
			},
		},
		["Skills/Cleric:[pilgrimsGift]*"] = {
			{
				session = "2026-12-07",
				why = "new common passive C6 (owner 2026-12-07: too many skill points): gold from monsters +1..8 % (Warrior, Hunter) or potions -1..10 % (Mage, Cleric), 10 ranks, a rank every 2 levels from 5; economy comfort, no fight change",
			},
		},
		["Skills/Cleric:[innerLight]*"] = {
			{
				session = "2026-12-07",
				why = "new common passive C7 (owner 2026-12-07: points must be scarce): max energy +2..20 or max mana +1..10 %, 10 ranks from 25 (rank 10 at 61); a sink competing with skill ranks, the model buys it last",
			},
		},
		["Skills/Cleric:[blessedHands]*"] = {
			{
				session = "2026-12-07",
				why = "new common passive C8 (owner 2026-12-07: points must be scarce): +1..6 % attack (physical / magic), +2..15 % crit damage (Hunter) or +1..6 % healing (Cleric), 10 ranks from 55 (rank 10 at 91); with 107 points on 100 a pool fills ~61 % of its 175 base ranks",
			},
		},
		["SkillPools/init:COMMON_LADDER[5].level"] = {
			{
				session = "2026-12-07",
				why = "new rung C5 at level 2: the extra common passives (owner 2026-12-07: too many skill points; Data/SkillPools COMMON_LADDER)",
			},
		},
		["SkillPools/init:COMMON_LADDER[6].level"] = {
			{
				session = "2026-12-07",
				why = "new rung C6 at level 5: the extra common passives (owner 2026-12-07: too many skill points; Data/SkillPools COMMON_LADDER)",
			},
		},
		["SkillPools/init:COMMON_LADDER[7].level"] = {
			{
				session = "2026-12-07",
				why = "new rung C7 at level 25: the extra common passives (owner 2026-12-07: too many skill points; Data/SkillPools COMMON_LADDER)",
			},
		},
		["SkillPools/init:COMMON_LADDER[8].level"] = {
			{
				session = "2026-12-07",
				why = "new rung C8 at level 55: the extra common passives (owner 2026-12-07: too many skill points; Data/SkillPools COMMON_LADDER)",
			},
		},
		["AreaProfiles:byId.exp.respawn.min"] = {
			{
				session = "2026-12-09",
				why = "owner 2026-12-09: monsters barely come back on the hunting grounds; every respawn window ~40 % shorter (exp 20-30 -> 11-17, loot 45-60 -> 28-38, gold and neutral 30-45 -> 18-28), the profiles keep their order (exp fastest, loot slowest); with the server's extra groups (AreaSpawns.EXTRA_GROUPS) and the refill of half-killed groups the EXP/h of a crowded ground rises on purpose",
			},
		},
		["AreaProfiles:byId.exp.respawn.max"] = {
			{
				session = "2026-12-09",
				why = "owner 2026-12-09: monsters barely come back on the hunting grounds; every respawn window ~40 % shorter (exp 20-30 -> 11-17, loot 45-60 -> 28-38, gold and neutral 30-45 -> 18-28), the profiles keep their order (exp fastest, loot slowest); with the server's extra groups (AreaSpawns.EXTRA_GROUPS) and the refill of half-killed groups the EXP/h of a crowded ground rises on purpose",
			},
		},
		["AreaProfiles:byId.loot.respawn.min"] = {
			{
				session = "2026-12-09",
				why = "owner 2026-12-09: monsters barely come back on the hunting grounds; every respawn window ~40 % shorter (exp 20-30 -> 11-17, loot 45-60 -> 28-38, gold and neutral 30-45 -> 18-28), the profiles keep their order (exp fastest, loot slowest); with the server's extra groups (AreaSpawns.EXTRA_GROUPS) and the refill of half-killed groups the EXP/h of a crowded ground rises on purpose",
			},
		},
		["AreaProfiles:byId.loot.respawn.max"] = {
			{
				session = "2026-12-09",
				why = "owner 2026-12-09: monsters barely come back on the hunting grounds; every respawn window ~40 % shorter (exp 20-30 -> 11-17, loot 45-60 -> 28-38, gold and neutral 30-45 -> 18-28), the profiles keep their order (exp fastest, loot slowest); with the server's extra groups (AreaSpawns.EXTRA_GROUPS) and the refill of half-killed groups the EXP/h of a crowded ground rises on purpose",
			},
		},
		["AreaProfiles:byId.gold.respawn.min"] = {
			{
				session = "2026-12-09",
				why = "owner 2026-12-09: monsters barely come back on the hunting grounds; every respawn window ~40 % shorter (exp 20-30 -> 11-17, loot 45-60 -> 28-38, gold and neutral 30-45 -> 18-28), the profiles keep their order (exp fastest, loot slowest); with the server's extra groups (AreaSpawns.EXTRA_GROUPS) and the refill of half-killed groups the EXP/h of a crowded ground rises on purpose",
			},
		},
		["AreaProfiles:byId.gold.respawn.max"] = {
			{
				session = "2026-12-09",
				why = "owner 2026-12-09: monsters barely come back on the hunting grounds; every respawn window ~40 % shorter (exp 20-30 -> 11-17, loot 45-60 -> 28-38, gold and neutral 30-45 -> 18-28), the profiles keep their order (exp fastest, loot slowest); with the server's extra groups (AreaSpawns.EXTRA_GROUPS) and the refill of half-killed groups the EXP/h of a crowded ground rises on purpose",
			},
		},
		["PetBonuses:*"] = {
			{
				session = "2026-12-09",
				why = "owner 2026-12-09: every pet gives two small bonuses (gold/loot/EXP 1-3 %, speed 2 %, crit 0.5 %, a resistance 3 %, potions 3-4 % cheaper), never damage or defence that decides a fight",
			},
			{
				session = "2026-12-15",
				why = "powroty/przepustka: five season pass pets (s1 snow pup, ice wolf; s2 wolf pup, night owl, dusk wolf) get their own pair inside the same limits (a resistance, gold, loot, EXP 1 %, speed)",
			},
		},
		["AreaProfiles:byId.gold.goldMul"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: drops sell for more, so the loot grounds caught up with the gold grounds; 1.9 -> 2.3 keeps the gold profile at 1.5x the gold/h (drops sold) of the others",
			},
		},
		["GuildSkills:MAX_LEVEL"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.expansion.costs[10]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.expansion.costs[6]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.expansion.costs[7]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.expansion.costs[8]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.expansion.costs[9]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.expansion.maxLevel"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.fortune.costs[10]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.fortune.costs[6]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.fortune.costs[7]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.fortune.costs[8]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.fortune.costs[9]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.healer.costs[10]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.healer.costs[6]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.healer.costs[7]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.healer.costs[8]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.healer.costs[9]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.luck.costs[10]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.luck.costs[6]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.luck.costs[7]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.luck.costs[8]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.luck.costs[9]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.wisdom.costs[10]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.wisdom.costs[6]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.wisdom.costs[7]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.wisdom.costs[8]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:byId.wisdom.costs[9]"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10 (a tester: gold should go into the guild, the guild must give good bonuses): guild skills 5 -> 10 levels, levels 6-10 cost 0.9-4 M x the skill's multiplier and wait for guild level 12-20; expansion stops at 5 (45 members)",
			},
		},
		["GuildSkills:feasts*"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: guild feasts, 2 h of +15 % gold / +10 % EXP / +5 % drops for every member, paid by the treasury (cost + per member), the repeatable guild gold sink",
			},
		},
		["ItemValue:buyMul"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: items are worth nothing and the market means nothing; equipment value = 8 x ilvl x sellMul (once, not squared): Common 1, Unique 2.5, Heroic 6, Legendary 15, Mythic 40; buyMul 4 -> 3 and craftMul 3 -> 2.25 keep the NPC price and the crafting gold of Common gear exactly",
			},
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: ordinary items too cheap in the NPC shops: buyMul 3 -> 5 (Common class-vendor gear +67 %, sell value unchanged)",
			},
		},
		["ItemValue:craftMul"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: items are worth nothing and the market means nothing; equipment value = 8 x ilvl x sellMul (once, not squared): Common 1, Unique 2.5, Heroic 6, Legendary 15, Mythic 40; buyMul 4 -> 3 and craftMul 3 -> 2.25 keep the NPC price and the crafting gold of Common gear exactly",
			},
		},
		["ItemValue:perLevel"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: items are worth nothing and the market means nothing; equipment value = 8 x ilvl x sellMul (once, not squared): Common 1, Unique 2.5, Heroic 6, Legendary 15, Mythic 40; buyMul 4 -> 3 and craftMul 3 -> 2.25 keep the NPC price and the crafting gold of Common gear exactly",
			},
		},
		["Items/Backpacks:[backpack_160].buyPrice"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: drops sell for more (Data/ItemValue), the backpacks 160 / 200 stay at 5+ levels of full income (T-EC5)",
			},
		},
		["Items/Backpacks:[backpack_160].price"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: drops sell for more (Data/ItemValue), the backpacks 160 / 200 stay at 5+ levels of full income (T-EC5)",
			},
		},
		["Items/Backpacks:[backpack_200].buyPrice"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: drops sell for more (Data/ItemValue), the backpacks 160 / 200 stay at 5+ levels of full income (T-EC5)",
			},
		},
		["Items/Backpacks:[backpack_200].price"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: drops sell for more (Data/ItemValue), the backpacks 160 / 200 stay at 5+ levels of full income (T-EC5)",
			},
		},
		["Rarities:get.f(20).sellMul"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: items are worth nothing and the market means nothing; equipment value = 8 x ilvl x sellMul (once, not squared): Common 1, Unique 2.5, Heroic 6, Legendary 15, Mythic 40; buyMul 4 -> 3 and craftMul 3 -> 2.25 keep the NPC price and the crafting gold of Common gear exactly",
			},
		},
		["Rarities:list[2].sellMul"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: items are worth nothing and the market means nothing; equipment value = 8 x ilvl x sellMul (once, not squared): Common 1, Unique 2.5, Heroic 6, Legendary 15, Mythic 40; buyMul 4 -> 3 and craftMul 3 -> 2.25 keep the NPC price and the crafting gold of Common gear exactly",
			},
		},
		["Rarities:list[3].sellMul"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: items are worth nothing and the market means nothing; equipment value = 8 x ilvl x sellMul (once, not squared): Common 1, Unique 2.5, Heroic 6, Legendary 15, Mythic 40; buyMul 4 -> 3 and craftMul 3 -> 2.25 keep the NPC price and the crafting gold of Common gear exactly",
			},
		},
		["Rarities:list[4].sellMul"] = {
			{
				session = "2026-12-10",
				why = "owner 2026-12-10: items are worth nothing and the market means nothing; equipment value = 8 x ilvl x sellMul (once, not squared): Common 1, Unique 2.5, Heroic 6, Legendary 15, Mythic 40; buyMul 4 -> 3 and craftMul 3 -> 2.25 keep the NPC price and the crafting gold of Common gear exactly",
			},
		},
		["Items/Consumables:[stone_return].buyPrice"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: NPC prices too low: teleport stones x4-5 (Data/PortalShop gold 100 / 800 / 2400), pickaxe and fishing rod 100 -> 300",
			},
		},
		["Items/Consumables:[stone_map].buyPrice"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: NPC prices too low: teleport stones x4-5 (Data/PortalShop gold 100 / 800 / 2400), pickaxe and fishing rod 100 -> 300",
			},
		},
		["Items/Consumables:[stone_dungeon].buyPrice"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: NPC prices too low: teleport stones x4-5 (Data/PortalShop gold 100 / 800 / 2400), pickaxe and fishing rod 100 -> 300",
			},
		},
		["Items/Consumables:[pickaxe].buyPrice"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: NPC prices too low: teleport stones x4-5 (Data/PortalShop gold 100 / 800 / 2400), pickaxe and fishing rod 100 -> 300",
			},
		},
		["Items/Consumables:[fishing_rod].buyPrice"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: NPC prices too low: teleport stones x4-5 (Data/PortalShop gold 100 / 800 / 2400), pickaxe and fishing rod 100 -> 300",
			},
		},
		["Items/Materials:[basilisk_fang]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: more crafting materials from monsters; 14 parts for the Legendary smith recipes and 5 rare materials (region rares, Star Metal) for Legendary / Mythic; noSell (crafting and the auction only)",
			},
		},
		["Items/Materials:[bear_claw]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: more crafting materials from monsters; 14 parts for the Legendary smith recipes and 5 rare materials (region rares, Star Metal) for Legendary / Mythic; noSell (crafting and the auction only)",
			},
		},
		["Items/Materials:[ent_bark]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: more crafting materials from monsters; 14 parts for the Legendary smith recipes and 5 rare materials (region rares, Star Metal) for Legendary / Mythic; noSell (crafting and the auction only)",
			},
		},
		["Items/Materials:[giant_rune]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: more crafting materials from monsters; 14 parts for the Legendary smith recipes and 5 rare materials (region rares, Star Metal) for Legendary / Mythic; noSell (crafting and the auction only)",
			},
		},
		["Items/Materials:[golem_core]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: more crafting materials from monsters; 14 parts for the Legendary smith recipes and 5 rare materials (region rares, Star Metal) for Legendary / Mythic; noSell (crafting and the auction only)",
			},
		},
		["Items/Materials:[grave_dust]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: more crafting materials from monsters; 14 parts for the Legendary smith recipes and 5 rare materials (region rares, Star Metal) for Legendary / Mythic; noSell (crafting and the auction only)",
			},
		},
		["Items/Materials:[harpy_plume]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: more crafting materials from monsters; 14 parts for the Legendary smith recipes and 5 rare materials (region rares, Star Metal) for Legendary / Mythic; noSell (crafting and the auction only)",
			},
		},
		["Items/Materials:[imp_horn]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: more crafting materials from monsters; 14 parts for the Legendary smith recipes and 5 rare materials (region rares, Star Metal) for Legendary / Mythic; noSell (crafting and the auction only)",
			},
		},
		["Items/Materials:[mammoth_hide]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: more crafting materials from monsters; 14 parts for the Legendary smith recipes and 5 rare materials (region rares, Star Metal) for Legendary / Mythic; noSell (crafting and the auction only)",
			},
		},
		["Items/Materials:[rare_emberheart]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: more crafting materials from monsters; 14 parts for the Legendary smith recipes and 5 rare materials (region rares, Star Metal) for Legendary / Mythic; noSell (crafting and the auction only)",
			},
		},
		["Items/Materials:[rare_frostcore]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: more crafting materials from monsters; 14 parts for the Legendary smith recipes and 5 rare materials (region rares, Star Metal) for Legendary / Mythic; noSell (crafting and the auction only)",
			},
		},
		["Items/Materials:[rare_heartwood]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: more crafting materials from monsters; 14 parts for the Legendary smith recipes and 5 rare materials (region rares, Star Metal) for Legendary / Mythic; noSell (crafting and the auction only)",
			},
		},
		["Items/Materials:[rare_moonshard]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: more crafting materials from monsters; 14 parts for the Legendary smith recipes and 5 rare materials (region rares, Star Metal) for Legendary / Mythic; noSell (crafting and the auction only)",
			},
		},
		["Items/Materials:[rare_starmetal]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: more crafting materials from monsters; 14 parts for the Legendary smith recipes and 5 rare materials (region rares, Star Metal) for Legendary / Mythic; noSell (crafting and the auction only)",
			},
		},
		["Items/Materials:[rime_crystal]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: more crafting materials from monsters; 14 parts for the Legendary smith recipes and 5 rare materials (region rares, Star Metal) for Legendary / Mythic; noSell (crafting and the auction only)",
			},
		},
		["Items/Materials:[shaman_totem]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: more crafting materials from monsters; 14 parts for the Legendary smith recipes and 5 rare materials (region rares, Star Metal) for Legendary / Mythic; noSell (crafting and the auction only)",
			},
		},
		["Items/Materials:[troll_tusk]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: more crafting materials from monsters; 14 parts for the Legendary smith recipes and 5 rare materials (region rares, Star Metal) for Legendary / Mythic; noSell (crafting and the auction only)",
			},
		},
		["Items/Materials:[witch_charm]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: more crafting materials from monsters; 14 parts for the Legendary smith recipes and 5 rare materials (region rares, Star Metal) for Legendary / Mythic; noSell (crafting and the auction only)",
			},
		},
		["Items/Materials:[wyvern_hide]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: more crafting materials from monsters; 14 parts for the Legendary smith recipes and 5 rare materials (region rares, Star Metal) for Legendary / Mythic; noSell (crafting and the auction only)",
			},
		},
		["LootRules:craftOnly*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: Legendary / Mythic chest armour never drops, only the smith crafts it",
			},
		},
		["LootTables:bosses.azgor.materials[rare_emberheart]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:bosses.azgor.materials[rare_starmetal].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:bosses.azgor.materials[rare_starmetal]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:bosses.grimrok.materials[rare_heartwood]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:bosses.grimrok.materials[rare_starmetal].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:bosses.grimrok.materials[rare_starmetal]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:bosses.morvane.materials[rare_moonshard]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:bosses.morvane.materials[rare_starmetal].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:bosses.morvane.materials[rare_starmetal]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:bosses.vaelgrath.materials[rare_frostcore]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:bosses.vaelgrath.materials[rare_starmetal].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:bosses.vaelgrath.materials[rare_starmetal]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.ashOrc.variantMaterials.elite2[reroll_stone]*"] = {
			{
				session = "2026-12-15",
				why = "shop audit (owner accepted): a small free PvE road to the Stone of Bonus Transmutation, 2% from every Elite II (respawn 5-8 min: about one stone per 3-5 hours of one Elite II); the arena (2 a week) stays the faster free road, the Dragon Shop (10 a day) the paid one",
			},
		},
		["LootTables:byId.ashOrc.variantMaterials.elite2[rare_emberheart].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.ashOrc.variantMaterials.elite2[rare_emberheart]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.ashOrc.variantMaterials.elite2[rare_starmetal].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.ashOrc.variantMaterials.elite2[rare_starmetal]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.ashOrc.variantMaterials.elite[rare_emberheart].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.ashOrc.variantMaterials.elite[rare_emberheart]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.bandit.variantMaterials.elite2[rare_heartwood].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.bandit.variantMaterials.elite2[rare_heartwood]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.bandit.variantMaterials.elite2[rare_starmetal].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.bandit.variantMaterials.elite2[rare_starmetal]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.bandit.variantMaterials.elite[rare_heartwood].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.bandit.variantMaterials.elite[rare_heartwood]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.basilisk.materials[basilisk_fang].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.basilisk.materials[basilisk_fang]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.blackBear.variantMaterials.elite2[rare_moonshard].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.blackBear.variantMaterials.elite2[rare_moonshard]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.blackBear.variantMaterials.elite2[rare_starmetal].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.blackBear.variantMaterials.elite2[rare_starmetal]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.blackBear.variantMaterials.elite[rare_moonshard].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.blackBear.variantMaterials.elite[rare_moonshard]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.brownBear.materials[bear_claw].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.brownBear.materials[bear_claw]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.crystalGuardian.variantMaterials.elite2[rare_frostcore].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.crystalGuardian.variantMaterials.elite2[rare_frostcore]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.crystalGuardian.variantMaterials.elite2[rare_starmetal].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.crystalGuardian.variantMaterials.elite2[rare_starmetal]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.crystalGuardian.variantMaterials.elite[rare_frostcore].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.crystalGuardian.variantMaterials.elite[rare_frostcore]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.fireGolem.materials[golem_core].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.fireGolem.materials[golem_core]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.fireImp.materials[imp_horn].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.fireImp.materials[imp_horn]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.frostGiant.materials[giant_rune].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.frostGiant.materials[giant_rune]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.goblinShaman.materials[shaman_totem].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.goblinShaman.materials[shaman_totem]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.iceElemental.materials[rime_crystal].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.iceElemental.materials[rime_crystal]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.iceMammoth.materials[mammoth_hide].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.iceMammoth.materials[mammoth_hide]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.magmaGolem.materials[golem_core].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.magmaGolem.materials[golem_core]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.marshWitch.materials[witch_charm].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.marshWitch.materials[witch_charm]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.peakHarpy.materials[harpy_plume].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.peakHarpy.materials[harpy_plume]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.rotEnt.materials[ent_bark].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.rotEnt.materials[ent_bark]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.skeletonGuard.materials[grave_dust].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.skeletonGuard.materials[grave_dust]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.swampTroll.materials[troll_tusk].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.swampTroll.materials[troll_tusk]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.wyvern.materials[wyvern_hide].chance nil 0*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["LootTables:byId.wyvern.materials[wyvern_hide]*"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: the new crafting parts (12 % from their kind) and the rare materials (Elite 4 %, Elite II 30 % + Star Metal 2 %, every region boss) of the Legendary / Mythic smith recipes",
			},
		},
		["Quests/Main:byId.witchCounsel.reward.items[potion_hp_3].n"] = {
			{
				session = "2026-12-11",
				why = "audit 2026-12-11: witchCounsel (lvl 39) gave Great potions that need lvl 45; same 5 as Large potions (potions of its level)",
			},
		},
		["Quests/Main:byId.witchCounsel.reward.items[potion_hp_4].n"] = {
			{
				session = "2026-12-11",
				why = "audit 2026-12-11: witchCounsel (lvl 39) gave Great potions that need lvl 45; same 5 as Large potions (potions of its level)",
			},
		},
		["Skills/Hunter:[toxicTips].values.tip[1]"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: DoT/HoT deliver every tick (tick = total / Traits.ticks); total trimmed to keep the band",
			},
		},
		["Skills/Hunter:[venomArrow].values.poison[1]"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: DoT/HoT deliver every tick (tick = total / Traits.ticks); total trimmed to keep the band",
			},
		},
		["Combat:playerArmorMul"] = {
			{
				session = "2026-12-11",
				why = "new lever (owner: stronger armour), 1 = no change yet; 2.2 hits the target but breaks the survival bands",
			},
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: armour x2.2 (Warrior ~37%), monster damage compensated (physical monster hits on players x1.15, PvP keeps x1)",
			},
		},
		["Combat:monsterAtkArmourComp"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: armour x2.2 (Warrior ~37%), monster damage compensated (physical monster hits on players x1.15, PvP keeps x1)",
			},
		},
		["Market:Mail.warnDays"] = {
			{
				session = "2026-12-15",
				why = "audyt-spolecznosc: a parcel 2 days from going back to its sender turns red, with a notice at login",
			},
		},
		["Market:Auction.levelBand"] = {
			{
				session = "2026-12-15",
				why = "AUD-aukcja P2: equipment indexed per 10 levels so the scan limit no longer hides offers",
			},
		},
		["Market:Auction.forMeLevels"] = {
			{
				session = "2026-12-15",
				why = "AUD-aukcja P1: 'Dla mnie' shows items from 9 levels under the character up to its level",
			},
		},
		["Market:Auction.priceWarnLowPct"] = {
			{
				session = "2026-12-15",
				why = "AUD-aukcja P3/P7: listing warns under 40% of the average unit price (typo guard)",
			},
		},
		["Market:Auction.priceWarnHighPct"] = {
			{
				session = "2026-12-15",
				why = "AUD-aukcja P3/P7: listing warns over 300% of the average unit price",
			},
		},
		["Market:Mail.maxParcelsGame"] = {
			{
				session = "2026-12-15",
				why = "audyt-spolecznosc: game/auction parcels always fit (hard cap 300), the 100 limit is for player letters only",
			},
		},
		-- 2026-12-15 pvp_list_gonczy
		["Bounty:*"] = {
			{
				session = "2026-12-15",
				why = "audit pvp_strefy P3: brand 10 min, 3 different unprovoked victims = wanted 30 min; reward 20 x level (x2 max), about 5 min of grinding gold (BALANS gold/h), one paid poster per hour",
			},
		},
		["Combat:pvp.armor"] = {
			{
				session = "2026-12-11",
				why = "owner 2026-12-11: PvP keeps the old armour weight (x1) while monster hits use playerArmorMul",
			},
		},
		["GuildSkills:HIGH_FROM"] = {
			{
				session = "2026-12-15",
				why = "audyt-spolecznosc: guild skill levels 6-10 step higher (wisdom +3, fortune +4, luck +2 per level), costs unchanged",
			},
		},
		["GuildSkills:byId.wisdom.perLevelHigh"] = {
			{
				session = "2026-12-15",
				why = "audyt-spolecznosc: guild skill levels 6-10 step higher (wisdom +3, fortune +4, luck +2 per level), costs unchanged",
			},
		},
		["GuildSkills:byId.fortune.perLevelHigh"] = {
			{
				session = "2026-12-15",
				why = "audyt-spolecznosc: guild skill levels 6-10 step higher (wisdom +3, fortune +4, luck +2 per level), costs unchanged",
			},
		},
		["GuildSkills:byId.luck.perLevelHigh"] = {
			{
				session = "2026-12-15",
				why = "audyt-spolecznosc: guild skill levels 6-10 step higher (wisdom +3, fortune +4, luck +2 per level), costs unchanged",
			},
		},
		["GuildSkills:byId.healer.perLevel"] = {
			{
				session = "2026-12-15",
				why = "audyt-spolecznosc: Healer's Grace = +2% potion healing per level (stat potionHeal, max +20%) instead of -4% potion prices",
			},
		},
		["Stats:byId.potionHeal.*"] = {
			{
				session = "2026-12-15",
				why = "audyt-spolecznosc: new derived stat potionHeal (% more from ordinary potions; guild skill Healer's Grace), cap 50",
			},
		},
		["GuildProgress:Rules.feastActiveDays"] = {
			{
				session = "2026-12-15",
				why = "audyt-spolecznosc: the feast cost counts only members seen in the last 7 days",
			},
		},
		["GuildProgress:Rules.feastMinPaying"] = {
			{
				session = "2026-12-15",
				why = "audyt-spolecznosc: the feast cost counts at least 3 members",
			},
		},
		["WarriorRules:*"] = {
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: fixed rules of the new Warrior hooks (parry x0.5, challenged memory/cap, Duel circle, bleed burst, interrupt lock, exposed, ward, Arena Law, still stance, shared last stand lock)",
			},
		},
		["Skills/Warrior:[duel]*"] = {
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: new Champion skill Duel (level 26, +15/20% both ways, others -20/25%, 30 s, 25 energy)",
			},
		},
		["GuildProgress:Rules.ledgerMax"] = {
			{
				session = "2026-12-15",
				why = "audyt-spolecznosc: skarbiec, the bank ledger keeps 250 lines (only bank moves)",
			},
		},
		["GuildProgress:Rules.bankGraceHours"] = {
			{
				session = "2026-12-15",
				why = "audyt-spolecznosc: skarbiec, a rank given less than 48 h ago takes nothing out of the bank",
			},
		},
		["GuildProgress:Rules.bigWithdrawShare"] = {
			{
				session = "2026-12-15",
				why = "audyt-spolecznosc: skarbiec, a withdrawal over 10% of the treasury is a red line in the guild log",
			},
		},
		["GuildProgress:Rules.stackUnit"] = {
			{
				session = "2026-12-15",
				why = "audyt-spolecznosc: skarbiec, a vault stack counts one item of the daily limit per 25 pieces",
			},
		},
		["GuildProgress:Rules.patronCount"] = {
			{
				session = "2026-12-15",
				why = "audyt-spolecznosc: skarbiec, the 3 biggest givers of a week are its patrons (cosmetic title, no guild EXP)",
			},
		},
		["GuildProgress:Rules.patronDays"] = {
			{
				session = "2026-12-15",
				why = "audyt-spolecznosc: skarbiec, the patron title lasts 7 days",
			},
		},
		["GuildProgress:FEAST_BONUS_MIN*"] = {
			{
				session = "2026-12-15",
				why = "audyt-spolecznosc: guild levels 11/13/17/19 (only vault slots before) lengthen every feast by 15 min",
			},
		},
		["Skills/Mage:[elementalBurst]*"] = {
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Mag: new Destroyer skill Elemental Burst (Storm row 40, 3 charges), PROJEKT A v2",
			},
		},
		["Skills/Mage:[weaveRune]*"] = {
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Mag: the Runist direction (rune system, its three skills, the allyFocus aura)",
			},
		},
		["Skills/Mage:[wovenShields]*"] = {
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Mag: the Runist direction (rune system, its three skills, the allyFocus aura)",
			},
		},
		["Skills/Mage:[sealCage]*"] = {
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Mag: the Runist direction (rune system, its three skills, the allyFocus aura)",
			},
		},
		["Skills/init:RUNE*"] = {
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Mag: the Runist direction (rune system, its three skills, the allyFocus aura)",
			},
		},
		["BuffCategories:*"] = {
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Mag: the Runist direction (rune system, its three skills, the allyFocus aura)",
			},
		},
		["Progression:partyFallenSeconds"] = {
			{
				session = "2026-12-15",
				why = "audyt-spolecznosc: a member killed in the fight (hit or healed, died within 15 s, in range) keeps the EXP share and quest credit",
			},
		},
		["Paths/init:CLASS_AURAS*"] = {
			{
				session = "2026-12-15",
				why = "audyt-spolecznosc: one small party aura per class for the other members (Warrior +3% HP, Cleric 3% less damage, Mage +3% attack, Hunter +2 crit), radius 30",
			},
		},
		["Progression:partyRange"] = {
			{
				session = "2026-12-15",
				why = "audyt-spolecznosc: the party kill range (80, unchanged) moved from CombatService into data for the party frames and window",
			},
		},
		["LootTables:bosses.grimrok.legendaryPerEmpty"] = {
			{
				session = "2026-12-15",
				why = "audyt lochy-R01 P2 (owner 2026-12-15): +1.5 points to the Legendary chance per kill without one, no reset at midnight",
			},
		},
		["LootTables:bosses.grimrok.legendaryPityAt"] = {
			{
				session = "2026-12-15",
				why = "audyt lochy-R01 P2 (owner 2026-12-15): the 15th kill without a Legendary is a certain one",
			},
		},
		["LootTables:bosses.grimrok.mythicPityAt"] = {
			{
				session = "2026-12-15",
				why = "audyt lochy-R01 P2 (owner 2026-12-15): a certain Mythic on the 60th kill without one (Vaelgrath 90)",
			},
		},
		["LootTables:bosses.morvane.legendaryPerEmpty"] = {
			{
				session = "2026-12-15",
				why = "audyt lochy-R01 P2 (owner 2026-12-15): +1.5 points to the Legendary chance per kill without one, no reset at midnight",
			},
		},
		["LootTables:bosses.morvane.legendaryPityAt"] = {
			{
				session = "2026-12-15",
				why = "audyt lochy-R01 P2 (owner 2026-12-15): the 15th kill without a Legendary is a certain one",
			},
		},
		["LootTables:bosses.morvane.mythicPityAt"] = {
			{
				session = "2026-12-15",
				why = "audyt lochy-R01 P2 (owner 2026-12-15): a certain Mythic on the 60th kill without one (Vaelgrath 90)",
			},
		},
		["LootTables:bosses.azgor.legendaryPerEmpty"] = {
			{
				session = "2026-12-15",
				why = "audyt lochy-R01 P2 (owner 2026-12-15): +1.5 points to the Legendary chance per kill without one, no reset at midnight",
			},
		},
		["LootTables:bosses.azgor.legendaryPityAt"] = {
			{
				session = "2026-12-15",
				why = "audyt lochy-R01 P2 (owner 2026-12-15): the 15th kill without a Legendary is a certain one",
			},
		},
		["LootTables:bosses.azgor.mythicPityAt"] = {
			{
				session = "2026-12-15",
				why = "audyt lochy-R01 P2 (owner 2026-12-15): a certain Mythic on the 60th kill without one (Vaelgrath 90)",
			},
		},
		["LootTables:bosses.vaelgrath.legendaryPerEmpty"] = {
			{
				session = "2026-12-15",
				why = "audyt lochy-R01 P2 (owner 2026-12-15): +1.5 points to the Legendary chance per kill without one, no reset at midnight",
			},
		},
		["LootTables:bosses.vaelgrath.legendaryPityAt"] = {
			{
				session = "2026-12-15",
				why = "audyt lochy-R01 P2 (owner 2026-12-15): the 15th kill without a Legendary is a certain one",
			},
		},
		["LootTables:bosses.vaelgrath.mythicPityAt"] = {
			{
				session = "2026-12-15",
				why = "audyt lochy-R01 P2 (owner 2026-12-15): a certain Mythic on the 60th kill without one (Vaelgrath 90)",
			},
		},
		["LootTables:BOSS_LEGEND_SHARE"] = {
			{
				session = "2026-12-15",
				why = "audyt lochy-R01 P4 (owner 2026-12-15): 1/3 of a boss's Legendaries are its named class weapon",
			},
		},
		-- 2026-12-15 pvp_ochrona
		["ScheduledEvents:bloodMoon.levelGap"] = {
			{
				session = "2026-12-15",
				why = "audit pvp_strefy P8: 8 -> 10 = Config.PvpProtection.gap; nobody hits a player 10+ levels lower unless provoked, so a victim that pays is one the killer could hunt freely",
			},
		},
		-- 2026-12-15 arena_mecz_wdr
		["Arena:SURRENDER*"] = {
			{
				session = "2026-12-15",
				why = "audit arena_mecz P4 (owner 2026-12-15): surrender from the 30th second of a round, a loss without tokens like leaving",
			},
		},
		["Arena:WAIT*"] = {
			{
				session = "2026-12-15",
				why = "audit arena_mecz P5: the queue's 'usually about N min' (1v1 60 s, 3v3 180 s until this server has 3 offers of the last hour, mean of the last 12); 'searching wider' after 120 s",
			},
		},
		-- 2026-12-15 arena_ranking_wdr
		["Arena:SEASON_REWARDS.bronze.tokens"] = {
			{
				session = "2026-12-15",
				why = "owner accepted audit arena_ranking P5: Bronze loses its title (titles from Silver), gets 50 Arena Tokens (one day of matches, outside the week cap); the frame and aura of every tier come from a set that turns each month (SEASON_LOOKS), looks only, no stats",
			},
		},
		-- Q-typy-zadan (2026-12-15): quest monsters by rule, new encounter objective types (docs/zespol/questy/R01/zabij.md)
		["AmbushRules:*"] = {
			{
				session = "2026-12-31",
				why = "owner (level 8, story quests are taken 2 levels early): foes at the player's level +0..+1 (was the quest's +1..+2); the companion beside a wagon shoots: 9 % of a foe's health every 2 s",
			},
			{
				session = "2026-12-16",
				why = "zasadzki: escort ambushes: foes at quest level +1..+2, waves of 4 + 2 per extra player (max 12), half of them raid the escorted body (100 hp, 1.5 per blow every 2 s), a lost fight = back to the last checkpoint",
			},
		},
		["QuestSpawnRules:*"] = {
			{
				session = "2026-12-15",
				why = "typy-zadan: quest monsters at quest level +1..+3 (Elites +2..+3), 1.5 x N living targets in the goal area refilled every 3 s (+3 per extra player, max 18), quest credit for >= 10% of the damage, the pack / defence / trail / guardian / mini-boss encounter rules",
			},
		},
		["Quests/Main:byId.banditRoad.objectives[1].*"] = {
			{
				session = "2026-12-16",
				why = "zasadzki: banditRoad kill 12 bandits -> walk the merchants' wagon with Mira; at the bandit crossroads 2 waves of bandits (4 + 2 per extra player) jump out, a scout runs to the camp",
			},
		},
		["Quests/Main:byId.iceWatch.objectives[2].*"] = {
			{
				session = "2026-12-15",
				why = "typy-zadan: iceWatch kill 12 frozen knights -> defend the keep, 3 waves (6 + 3 per extra player) with the Frost Commander",
			},
		},
		["Quests/Side:byArc.fp_bones[side_fp_stampede].objectives[2].*"] = {
			{
				session = "2026-12-15",
				why = "typy-zadan: side_fp_stampede kill 6 frost giants -> the pack leader Old Drover (Elite frost giant) with 3 mammoths",
			},
		},
		["Items/Consumables:[stone_dungeon*"] = {
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): 14 teleport stones -> 4; the dungeon stones are a place of the Stone of Travel (stone_map), old copies renamed 1:1 (Logic/StoneRenames), rewards give stone_map in the same count",
			},
		},
		["Quests/Boss:byId.boss_azgor.reward.items[*"] = {
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): 14 teleport stones -> 4; the dungeon stones are a place of the Stone of Travel (stone_map), old copies renamed 1:1 (Logic/StoneRenames), rewards give stone_map in the same count",
			},
		},
		["Quests/Boss:byId.boss_grimrok.reward.items[*"] = {
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): 14 teleport stones -> 4; the dungeon stones are a place of the Stone of Travel (stone_map), old copies renamed 1:1 (Logic/StoneRenames), rewards give stone_map in the same count",
			},
		},
		["Quests/Boss:byId.boss_morvane.reward.items[*"] = {
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): 14 teleport stones -> 4; the dungeon stones are a place of the Stone of Travel (stone_map), old copies renamed 1:1 (Logic/StoneRenames), rewards give stone_map in the same count",
			},
		},
		["Quests/Boss:byId.boss_vaelgrath.reward.items[*"] = {
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): 14 teleport stones -> 4; the dungeon stones are a place of the Stone of Travel (stone_map), old copies renamed 1:1 (Logic/StoneRenames), rewards give stone_map in the same count",
			},
		},
		["Quests/Contracts:RULES.milestones[30][*"] = {
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): 14 teleport stones -> 4; the dungeon stones are a place of the Stone of Travel (stone_map), old copies renamed 1:1 (Logic/StoneRenames), rewards give stone_map in the same count",
			},
		},
		["Quests/Contracts:RULES.milestones[50][*"] = {
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): 14 teleport stones -> 4; the dungeon stones are a place of the Stone of Travel (stone_map), old copies renamed 1:1 (Logic/StoneRenames), rewards give stone_map in the same count",
			},
		},
		["Quests/Contracts:RULES.milestones[70][*"] = {
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): 14 teleport stones -> 4; the dungeon stones are a place of the Stone of Travel (stone_map), old copies renamed 1:1 (Logic/StoneRenames), rewards give stone_map in the same count",
			},
		},
		["Quests/Contracts:RULES.milestones[90][*"] = {
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): 14 teleport stones -> 4; the dungeon stones are a place of the Stone of Travel (stone_map), old copies renamed 1:1 (Logic/StoneRenames), rewards give stone_map in the same count",
			},
		},
		["Quests/Contracts:byId.contract_30.reward.items[*"] = {
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): 14 teleport stones -> 4; the dungeon stones are a place of the Stone of Travel (stone_map), old copies renamed 1:1 (Logic/StoneRenames), rewards give stone_map in the same count",
			},
		},
		["Quests/Contracts:byId.contract_50.reward.items[*"] = {
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): 14 teleport stones -> 4; the dungeon stones are a place of the Stone of Travel (stone_map), old copies renamed 1:1 (Logic/StoneRenames), rewards give stone_map in the same count",
			},
		},
		["Quests/Contracts:byId.contract_70.reward.items[*"] = {
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): 14 teleport stones -> 4; the dungeon stones are a place of the Stone of Travel (stone_map), old copies renamed 1:1 (Logic/StoneRenames), rewards give stone_map in the same count",
			},
		},
		["Quests/Contracts:byId.contract_90.reward.items[*"] = {
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): 14 teleport stones -> 4; the dungeon stones are a place of the Stone of Travel (stone_map), old copies renamed 1:1 (Logic/StoneRenames), rewards give stone_map in the same count",
			},
		},
		["Quests/Main:byId.azgor.reward.items[*"] = {
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): 14 teleport stones -> 4; the dungeon stones are a place of the Stone of Travel (stone_map), old copies renamed 1:1 (Logic/StoneRenames), rewards give stone_map in the same count",
			},
		},
		["Quests/Main:byId.dragonTemple.reward.items[*"] = {
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): 14 teleport stones -> 4; the dungeon stones are a place of the Stone of Travel (stone_map), old copies renamed 1:1 (Logic/StoneRenames), rewards give stone_map in the same count",
			},
		},
		["Quests/Main:byId.grimrok.reward.items[*"] = {
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): 14 teleport stones -> 4; the dungeon stones are a place of the Stone of Travel (stone_map), old copies renamed 1:1 (Logic/StoneRenames), rewards give stone_map in the same count",
			},
		},
		["Quests/Main:byId.morvane.reward.items[*"] = {
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): 14 teleport stones -> 4; the dungeon stones are a place of the Stone of Travel (stone_map), old copies renamed 1:1 (Logic/StoneRenames), rewards give stone_map in the same count",
			},
		},
		["Recipes:byId.stone_map_perm*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 22:40: the Everlasting Stone of Travel is a prestige item, recipe gold 100k -> 200k (owner's compromise 150-200k); the Meadows dungeon trip at 800 gold confirmed",
			},
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): one recipe for the Everlasting Stone of Travel, brewed as the cheapest old one it replaces (the Meadows dungeon stone: 100k gold, copper, shards, heartwood, 4 h, from level 10), so the gold way never costs more",
			},
		},
		["Recipes:byId.stone_dungeon*"] = {
			{
				session = "2026-12-15",
				why = "audit R01 teleporty P2 (owner 2026-12-15): 14 teleport stones -> 4; the dungeon stones are a place of the Stone of Travel (stone_map), old copies renamed 1:1 (Logic/StoneRenames), rewards give stone_map in the same count",
			},
		},
		["Shops:BUYBACK_SIZE"] = {
			{
				session = "2026-12-15",
				why = "SKLEPY shop audit P1: the buyback keeps 20 sold items (valuable ones pinned) instead of 10",
			},
		},
		["Shops:BUYBACK_SECONDS"] = {
			{
				session = "2026-12-15",
				why = "SKLEPY shop audit P1: the buyback is saved in the character for 24 h (relog, character switch, Arena)",
			},
		},
		["Shops:REFUND_SECONDS"] = {
			{
				session = "2026-12-15",
				why = "SKLEPY shop audit P8: a purchase is returned for the full price within 5 minutes while unused",
			},
		},
		["Shops:REFUND_KEEP"] = {
			{
				session = "2026-12-15",
				why = "SKLEPY shop audit P8: the last 10 purchases can be returned",
			},
		},
		-- 2026-12-15 lochy azgor-vaelgrath
		["BossTuning:chains*"] = {
			{
				session = "2026-12-15",
				why = "audyt-lochy Azgor P3: the Chains (three golden runes, 6 s window, 8 s bound, +25 % damage taken, every 30 s for 15 s)",
			},
			{
				session = "2026-12-23",
				why = "bossy.pomysly A1: the rune circle moved from the script (22) and gets a limit of 30 studs in phase 3 (45 before: ~140 studs of running in 6 s, impossible solo)",
			},
		},
		["BossTuning:thorn*"] = {
			{
				session = "2026-12-23",
				why = "bossy.pomysly A7: the reach of the Thorn's prompt (30, only on the client before) is checked by the server too, 8 studs of slack for the way since the key",
			},
		},
		["BossTuning:hazards.vaelgrath.flightBreath"] = {
			{
				session = "2026-12-15",
				why = "audyt-lochy Vaelgrath P3: the flight's breath pass (a line to step out of), like the tail swipe's blow",
			},
		},
		["BossTuning:braziers*"] = {
			{
				session = "2026-12-23",
				why = "bossy.pomysly B2: 2 of the 4 braziers burn, every 10 s the older one goes out (3 s of flicker) and the next flares: one run of ~46 studs (~3 s, two chill marks at most) every 20 s instead of standing by one fire to the end",
			},
		},
		["BossTuning:hazards.vaelgrath.landing"] = {
			{
				session = "2026-12-15",
				why = "audyt-lochy Vaelgrath P3: the shock wave of the landing after the flight",
			},
		},
		["Bosses:byId.azgor.summons*"] = {
			{
				session = "2026-12-15",
				why = "audyt-lochy Azgor P6: 4 helpers at the boss's level instead of 8 weak ones (each leaves slag safe from the lava)",
			},
		},
		["Bosses:byId.vaelgrath.attacks[avalanche].phases*"] = {
			{
				session = "2026-12-15",
				why = "audyt-lochy Vaelgrath P4: one thought per phase (the avalanche belongs to phase 2)",
			},
		},
		["Bosses:byId.vaelgrath.attacks[blizzard].phases*"] = {
			{
				session = "2026-12-15",
				why = "audyt-lochy Vaelgrath P4: one thought per phase (the hail of ice belongs to the sky, phase 2)",
			},
		},
		["Bosses:byId.vaelgrath.attacks[frostTomb].phases*"] = {
			{
				session = "2026-12-15",
				why = "audyt-lochy Vaelgrath P4: one thought per phase (the tomb belongs to the ground, phase 1)",
			},
		},
		["Bosses:byId.vaelgrath.attacks[iceComet].phases*"] = {
			{
				session = "2026-12-15",
				why = "audyt-lochy Vaelgrath P4: one thought per phase (the ice comet belongs to the sky, phase 2)",
			},
		},
		["Bosses:byId.vaelgrath.attacks[tailSwipe].phases*"] = {
			{
				session = "2026-12-15",
				why = "audyt-lochy Vaelgrath P4: one thought per phase (the tail belongs to the ground, phase 1)",
			},
		},
		["Items/Uniques:[unique_vaelgrath_bow]*"] = {
			{
				session = "2026-12-15",
				why = "audyt-lochy Vaelgrath P7: the Hunter's named bow (a one-handed weapon's lines like the Eye of Winter)",
			},
		},
		["HunterRules/*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P0: new rules of Focus, Momentum, Hunter's Snare, the falcon and Trophies (lowca/A/PROJEKT §1-3, §6); active only with their hooks",
			},
			{
				session = "2026-12-15",
				why = "Łowca A P6c: the Trapper's venom (Venom Tips, Virulent Venom, Venom Burst, Paralysis, Toxic Cloud, Basilisk, Corrosive, Reaper, Forest Cure, Plague; lowca/A/PROJEKT §2); active only with their hooks",
			},
			{
				session = "2026-12-15",
				why = "Łowca A P6e: Hunter's Eye, Thorn Rain, Exposed, Guardian Falcon and Snare Master's charges (lowca/A/PROJEKT §1-3); active only with their hooks",
			},
		},
		["HunterRules/Focus:chargeTime"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: Focus charges in 1.55 s (was 1): the trunk's basic-attack loop matches the S134 boss skill share and the Marksman bands (R7 1.17-1.35)",
			},
		},
		["HunterRules/Focus:bonus"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: the Focus shot +10% (was 30): every Hunter has it from row 1, 30% put all Hunter builds over R7/R9 (lowca/A P8 model)",
			},
		},
		["HunterRules/Focus:crossbowBonus"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: the crossbow's Focus shot +8% (was 50): bow and crossbow within T2 with the slower crossbow cadence",
			},
		},
		["HunterRules/Focus:pierce"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: Focus pierce 3 (was 50): Offense.pierce takes the larger of skill and Focus pierce, 50 erased the S3 pierce breakpoint (R4 heartseeker 5B)",
			},
		},
		["HunterRules/Marksman:weakSpotPerStack"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: Weak Spot +1% a stack (was 2): with Focus the Marksman's single target sat over marksman.base/R7",
			},
		},
		["HunterRules/Marksman:weakSpotMax"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: Weak Spot up to +5% (was 10), with the per-stack change",
			},
		},
		["HunterRules/Marksman:loneBonus"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: Lone Wolf +5% (was 15): always active in the solo model fight, the largest flat Marksman bonus",
			},
		},
		["HunterRules/Marksman:oneShotMul"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: One Shot ×1 with its sure crit (was ×2.5): the crossbow S3 (cooldown 10) took ~3× the bow's (31) value, T2 marksman 0.12+; the keystone keeps the sure crit and the drawback",
			},
		},
		["HunterRules/Marksman:oneShotOthers"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: One Shot's other skills −2% (was −25), paired with ×1 (the drawback stays felt in the skill rotation)",
			},
		},
		["HunterRules/Marksman:finisherMul"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: Finisher ×1.15 (was 1.5): the execute window with Dead Eye's 10A execute put the Kingslayer over Basilisk +10% on the boss",
			},
		},
		["HunterRules/Marksman:deadlyMul"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: Deadly Head ×1.2 (was 2): same reason as Finisher (boss target Basilisk ±10%)",
			},
		},
		["HunterRules/Marksman:kingsArmor"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: King's Arrow armour shred 10% (was 20): the Kingslayer keystone on a boss within Basilisk ±10%",
			},
		},
		["HunterRules/Trapper:tipPct"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: Venom Tips 30% (was 12): the Poisoner's poison share (dotShareGroup) and the bow Trapper's damage over 0.85 of the other branches",
			},
		},
		["HunterRules/Trapper:plagueDirectPenalty"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: Plague −10% direct damage (was 35): the drawback stays felt, at 35 the Poisoner's L100 farm fell under 85%",
			},
		},
		["HunterRules/Trapper:reaperMul"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: Reaper ×3 (was 2): the Basilisk Poisoner's boss damage within Kingslayer ±10%",
			},
		},
		["HunterRules/Trapper:cloudLife"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: Toxic Cloud 6 s (was 4): the Poacher's group farm",
			},
		},
		["HunterRules/Trapper:cloudTick"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: Toxic Cloud ticks every 0.5 s (was 1), with cloudLife",
			},
		},
		["HunterRules/Trapper:burstPerStack"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: Venom Burst 20% a stack (was 12): it removes the poisons, at 12 the node was a net loss in every model fight",
			},
		},
		["HunterRules/Snare:blastPct"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: kept equal to the Blast Snares node (30); the logic reads the node value",
			},
		},
		["HunterRules/Falcon:strikePct"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: the permanent falcon's strike 30% (was 25): Falconer shortbow at L45 under scout.support 4.9",
			},
		},
		["Paths/Hunter:directions[trapper].branches[snarer].rows[1].nodes[trapper_blastSnares].values.snareBlast"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: Blast Snares 30% (was 60), hits only the snare's caught targets: at 60 trapper.r3 and region T-SK3 out of band",
			},
		},
		["Skills/Hunter:[heartseeker].breakpoints[10].a.mul.cooldown"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: R4 (10A vs 10B) with Focus charges",
			},
		},
		["Skills/Hunter:[huntersSnare].breakpoints[5].b.mul.cooldown"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: R4 of the Trapper's direction skill (5A vs 5B)",
			},
		},
		["Skills/Hunter:[falconDive].breakpoints[5].b.mul.cooldown"] = {
			{
				session = "2026-12-16",
				why = "Łowca A P8: R4 of the Falconer's direction skill (5A vs 5B)",
			},
		},
		["Skills/Hunter:[huntersSnare]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P0: seed of the Trapper's direction skill Hunter's Snare (no node opens it yet; P3 sets the numbers)",
			},
		},
		["Skills/Hunter:[falconDive]*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P0: seed of the Falconer's direction skill Dive (no node opens it yet; P4 sets the numbers)",
			},
		},
		["Quests/Main:byId.arrival.objectives[1].n"] = {
			{
				session = "2026-12-15",
				why = "start-R02 (owner 2026-12-15, audit 'pierwsza godzina'): the arrival quest is the goblin raid on the market, 3 kills",
			},
		},
		["Quests/Main:indexOf.firstHunt"] = {
			{
				session = "2026-12-15",
				why = "start-R02 (owner 2026-12-15): the healer and the smith follow the first hunt (portal straight after the raid)",
			},
		},
		["Quests/Main:indexOf.healer"] = {
			{
				session = "2026-12-15",
				why = "start-R02 (owner 2026-12-15): the healer and the smith follow the first hunt (portal straight after the raid)",
			},
		},
		["Quests/Main:indexOf.portal"] = {
			{
				session = "2026-12-15",
				why = "start-R02 (owner 2026-12-15): the healer and the smith follow the first hunt (portal straight after the raid)",
			},
		},
		["Quests/Main:indexOf.smith"] = {
			{
				session = "2026-12-15",
				why = "start-R02 (owner 2026-12-15): the healer and the smith follow the first hunt (portal straight after the raid)",
			},
		},
		["Paths/Hunter:*"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Hunter's tree is a Drzewka 2.0 TreeDef (lowca/A/PROJEKT: 3 directions, trunk 10-34, 2 branches 40-76, keystone 82, cost 3 / 8, hooks instead of +%); new model builds (2 per direction, PROJEKT §5)",
			},
		},
		["Skills/Hunter:[drive].unlock"] = {
			{
				session = "2026-12-15",
				why = "Łowca A P6a: the Drive is the Falconer's trunk skill of row 4 (28), was the Scout's capstone (60)",
			},
		},
		["BossTuning:hazards.morvane.curseField"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Morvane P1): the curse field is a ground trap to dodge, about half the blow, windup 1.8 s, 8 s of cursed ground",
			},
		},
		["Bosses:byId.grimrok.attacks[boulder].phases[1]"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Grimrok as the school of bosses): phase 1 only the sweep and the leap, the splitter and the bombs from phase 2, the boulder and the whirlwind in phase 3, the kiting axes from phase 2",
			},
		},
		["Bosses:byId.grimrok.attacks[boulder].phases[2]"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Grimrok as the school of bosses): phase 1 only the sweep and the leap, the splitter and the bombs from phase 2, the boulder and the whirlwind in phase 3, the kiting axes from phase 2",
			},
		},
		["Bosses:byId.grimrok.attacks[groundSplitter].phases[1]"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Grimrok as the school of bosses): phase 1 only the sweep and the leap, the splitter and the bombs from phase 2, the boulder and the whirlwind in phase 3, the kiting axes from phase 2",
			},
		},
		["Bosses:byId.grimrok.attacks[groundSplitter].phases[2]"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Grimrok as the school of bosses): phase 1 only the sweep and the leap, the splitter and the bombs from phase 2, the boulder and the whirlwind in phase 3, the kiting axes from phase 2",
			},
		},
		["Bosses:byId.grimrok.attacks[groundSplitter].phases[3]"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Grimrok as the school of bosses): phase 1 only the sweep and the leap, the splitter and the bombs from phase 2, the boulder and the whirlwind in phase 3, the kiting axes from phase 2",
			},
		},
		["Bosses:byId.grimrok.farFrom"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Grimrok as the school of bosses): phase 1 only the sweep and the leap, the splitter and the bombs from phase 2, the boulder and the whirlwind in phase 3, the kiting axes from phase 2",
			},
		},
		["Bosses:byId.grimrok.summons[1].byParty[1]"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Grimrok P6): a shorter shield solo, 4 goblins (8 from two: the pair keeps the 6-8 min goal)",
			},
		},
		["Bosses:byId.grimrok.summons[2].byParty[1]"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Grimrok P6): a shorter shield solo, 4 goblins (8 from two: the pair keeps the 6-8 min goal)",
			},
			{
				session = "2026-12-23",
				why = "bossy.pomysly B4: phase 3 is no second identical shield wave: two war drums call scouts every 8 s until silenced: 2 a call solo, 4 for a party (old wave 4 / 8 behind a shield)",
			},
		},
		["Bosses:byId.grimrok.summons[2].every"] = {
			{
				session = "2026-12-23",
				why = "bossy.pomysly B4: phase 3 is no second identical shield wave: two war drums call scouts every 8 s until silenced: 2 a call solo, 4 for a party (old wave 4 / 8 behind a shield)",
			},
		},
		["BossTuning:drums*"] = {
			{
				session = "2026-12-23",
				why = "bossy.pomysly B4: the drums stand 80 studs east and west (foot of the galleries), silenced within 6 studs, and rest while 8 called scouts live",
			},
		},
		["Bosses:byId.morvane.attacks[soulReap].cooldown"] = {
			{
				session = "2026-12-23",
				why = "bossy.pomysly B5: 16 -> 20 with the reap in phase 3 too: every attack of phase 3 keeps at least half its rate (G11)",
			},
		},
		["Bosses:byId.morvane.attacks[soulReap].phases[3]"] = {
			{
				session = "2026-12-23",
				why = "bossy.pomysly B5: the soul reap stays in phase 3 (from phase 2 on it comes out of a sarcophagus), a big blow to dodge",
			},
		},
		["BossTuning:sarcophagi*"] = {
			{
				session = "2026-12-23",
				why = "bossy.pomysly B5: the reap from the sarcophagus nearest to the target: 1.2 s of glowing lid, a long narrow cone (130 studs, 18 degrees: ~26 studs wide in the middle of the hall, out of it in ~0.8 s of the 1.8 s windup)",
			},
		},
		["Bosses:byId.morvane.attacks[curseField].linger"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Morvane P1): the curse field is a ground trap to dodge, about half the blow, windup 1.8 s, 8 s of cursed ground",
			},
		},
		["Bosses:byId.morvane.attacks[curseField].windup"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Morvane P1): the curse field is a ground trap to dodge, about half the blow, windup 1.8 s, 8 s of cursed ground",
			},
		},
		["Bosses:byId.morvane.attacks[requiem].channel.finale.phase"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Morvane P2): a requiem broken in phase 3 makes her falter 6 s and take +25 % damage",
			},
		},
		["Bosses:byId.morvane.attacks[requiem].channel.finale.stagger"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Morvane P2): a requiem broken in phase 3 makes her falter 6 s and take +25 % damage",
			},
		},
		["Bosses:byId.morvane.attacks[requiem].channel.finale.taken"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Morvane P2): a requiem broken in phase 3 makes her falter 6 s and take +25 % damage",
			},
		},
		["Bosses:byId.grimrok.feats.fast"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Grimrok P8): mastery achievements without power, Grimrok in 4 min and no death in a party of 3+",
			},
		},
		["Bosses:byId.grimrok.feats.flawless"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Grimrok P8): mastery achievements without power, Grimrok in 4 min and no death in a party of 3+",
			},
		},
		["Bosses:byId.morvane.summons[2].phase"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Morvane P4): phase 2 = two Crypt Wardens (Elite skeleton guards) at two sarcophagi, no wave in phase 3",
			},
		},
		["Items/Uniques:[unique_morvane_warden].*"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 (owner 2026-12-15, Morvane P8): the Warrior's named piece of Morvane, Crypt Warden's Plate (heavy armour, 45)",
			},
		},
		-- drzewka 2.0 (owner 2026-12-15): the Warrior tree, variant A (zespol/drzewka/wojownik/A/PROJEKT.md)
		["Paths/Warrior:*"] = {
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: the Warrior file is a TreeDef (Guardian / Berserker / Champion, trunk 5 rows + branches of 9, keystones with drawbacks); every node and reference build rewritten",
			},
		},
		["Skills/Warrior:[lastBastion].unlock"] = {
			{ session = "2026-12-15", why = "drzewka wojownik A: 60 -> 26, the Guardian trunk's skill row" },
		},
		-- drzewka woj-haki-berserker (2026-12-16): the Berserker's hooks work, the reference and the nodes tuned
		["Paths/Warrior:directions[berserker].branches[hurricane].rows[4].nodes[berserker_furyWhirl].values.furyWhirl"] = {
			{
				session = "2026-12-16",
				why = "60 -> 15: T-SK3 of the Hurricane reference (berserker.fury) at 69-100 <= areaCap 2.0 (95: 1.44 -> 0.99; 3 targets 8 s reach full Fury, the base already 0.93 there)",
			},
		},
		["Paths/Warrior:directions[berserker].branches[hurricane].rows[9].nodes[berserker_steelHurricane].values.furyWave"] = {
			{
				session = "2026-12-16",
				why = "60 -> 20: T-SK3 of the Hurricane reference (berserker.fury) at 69-100 <= areaCap 2.0 (95: 1.44 -> 0.99; 3 targets 8 s reach full Fury, the base already 0.93 there)",
			},
		},
		["Paths/Warrior:directions[berserker].branches[hurricane].rows[6].nodes[berserker_eternalWhirl].values.eternalWhirl"] = {
			{
				session = "2026-12-16",
				why = "+3 -> +1 % per enemy: T-SK3 of the Hurricane reference (berserker.fury) at 69-100 <= areaCap 2.0 (95: 1.44 -> 0.99; 3 targets 8 s reach full Fury, the base already 0.93 there)",
			},
		},
		["Paths/Warrior:directions[berserker].branches[hurricane].rows[8].nodes[berserker_eyeOfStorm].values.eyeOfStorm[1]"] = {
			{
				session = "2026-12-16",
				why = "5 -> 10 (rank 3 10 -> 20, the whole drawback): the Hurricane reference takes Eye of the Storm instead of Storm of Steel; -10 % left on one target kept T-SK3 at 95-100 at 1.07 x areaCap",
			},
			{
				session = "2026-12-16",
				why = "10 -> 2 (rank 3 20 -> 5, still the whole drawback): Eternal Whirl's lonePenalty 20 -> 5 (merge with main, R7 at 69-70)",
			},
		},
		["Paths/Warrior:directions[berserker].branches[hurricane].rows[8].nodes[berserker_eyeOfStorm].values.eyeOfStorm[2]"] = {
			{ session = "2026-12-16", why = "10 -> 20: see eyeOfStorm[1]" },
			{ session = "2026-12-16", why = "20 -> 5: see eyeOfStorm[1] (merge with the Guardian and the Champion)" },
		},
		["Paths/Warrior:directions[berserker].branches[hurricane].rows[6].nodes[berserker_eternalWhirl].values.lonePenalty"] = {
			{
				session = "2026-12-16",
				why = "20 -> 5 (merge of the Berserker hooks with main): the Hurricane reference (berserker.fury) has the keystone from 60 and Eye of the Storm only from 80, so -20 % on one target put R7 Marksman / Fury at 69-70 at 1.53-1.57 > 1.35 (bow and crossbow 70 asserted since Hunter A P8); with 5: 1.32; PROJEKT §10 'Hurricane on one target <= 0.80' stays an owner decision",
			},
		},
		["Paths/Warrior:directions[berserker].branches[butcher].rows[1].nodes[berserker_rendingCuts].values.rendingCuts"] = {
			{
				session = "2026-12-16",
				why = "{ 1, 3 } -> 1 s at every rank: bleeds tick every second (half a second rounds up to a tick); +2 / +3 s gave R4 Rend 10A 0.31 / 0.41 > 0.28, Cleave 5B at 100 0.26 > 0.17, rendingGash with the nodes at 70 0.092 > 0.080",
			},
		},
		["Paths/Warrior:directions[berserker].branches[butcher].rows[1].nodes[berserker_rendingCuts].values.rendingCuts[1]"] = {
			{ session = "2026-12-16", why = "the ranked pair became one number (see rendingCuts)" },
		},
		["Paths/Warrior:directions[berserker].branches[butcher].rows[1].nodes[berserker_rendingCuts].values.rendingCuts[2]"] = {
			{ session = "2026-12-16", why = "the ranked pair became one number (see rendingCuts)" },
		},
		["Skills/Warrior:[carnage].unlock"] = {
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: 60 -> 26, the Berserker trunk's skill row, any weapon",
			},
		},
		["Skills/Warrior:[advanceOrder].unlock"] = {
			{
				session = "2026-12-15",
				why = "drzewka wojownik A: 60 -> 52, the skill row of the Guardian's Banner branch",
			},
		},
		["Quests/Main:byId.miraSign.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest miraSign (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.miraLetters.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest miraLetters (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.ribcageSpy.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest ribcageSpy (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.springDefence.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest springDefence (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.emberWatch.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest emberWatch (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.miraFountain.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest miraFountain (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.wyvernMother.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest wyvernMother (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.miraTaken.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest miraTaken (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.miraTrail.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest miraTrail (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.ghashaVision.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest ghashaVision (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.azgorGate.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest azgorGate (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.miraNorth.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest miraNorth (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.ribbonCairn.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest ribbonCairn (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.sigrunSnares.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest sigrunSnares (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.avalancheWatch.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest avalancheWatch (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.colossusRoad.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest colossusRoad (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.tundraStone.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest tundraStone (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.breachWatch.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest breachWatch (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.miraRescue.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest miraRescue (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.miraBlood.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest miraBlood (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.vaelBanner.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest vaelBanner (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.pilgrimCamp.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest pilgrimCamp (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.stairsCamp.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest stairsCamp (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:byId.endAndBeginning.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): new story quest endAndBeginning (Mira's arc / a bridge of 45-99), weight-driven EXP and a quarter of the story gold",
			},
		},
		["Quests/Main:indexOf.*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): 24 story quests inserted 16-100, every later index moves",
			},
			{
				session = "2026-12-16",
				why = "Q-pierwsza-godzina: wolfAlpha inserted at 7, every later index moves",
			},
		},
		["QuestBudget:MONSTER_EXP_MUL*"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): the story share 10% -> 14%, MONSTER_EXP_MUL regenerated (lune run tools/quest_budget.luau)",
			},
			{
				session = "2026-12-16",
				why = "Q-integracja: regenerated after merging Q-poboczne (side 8%) and Q-fabula (story 14%) together (lune run tools/quest_budget.luau)",
			},
			{
				session = "2026-12-16",
				why = "Q-pierwsza-godzina: regenerated after wolfAlpha (7), the bandit chief (12) and kill counts -30% in 1-14 (lune run tools/quest_budget.luau)",
			},
			{
				session = "2026-12-16",
				why = "walka/scalenie: regenerated after merging the quests of main with walka-E (expToNext x4.9, potion gifts below their new level moved to Medium); third decimal only (lune run tools/quest_budget.luau)",
			},
			{
				session = "2026-12-16",
				why = "Q-integracja 3: regenerated after merging Q-pierwsza-godzina (wolfAlpha 7, kill counts -30%) with walka-E (lune run tools/quest_budget.luau)",
			},
		},
		["QuestBudget:TARGET.main"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): the story share of EXP 10% -> 14% (SPOJNE §1)",
			},
		},
		["Quests/Main:STORY_SCALE[20]"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): derived from the story share 14% and the new weights",
			},
		},
		["Quests/Main:STORY_SCALE[45]"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): derived from the story share 14% and the new weights",
			},
		},
		["Quests/Main:STORY_SCALE[70]"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): derived from the story share 14% and the new weights",
			},
		},
		["Quests/Main:STORY_WEIGHT.ashRoad"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.avalancheWatch"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.azgorGate"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.barrow"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.breachWatch"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.burntTemple"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.coldFire"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.colossusRoad"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.crypt"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.cryptGate"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.cult"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.deadOasis"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.deepforge"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.elderHeart"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.emberCores"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.emberWatch"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.ents"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.eveOfBattle"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.firstSpring"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.forgeChains"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.frostpeak"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.frozenHold"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.frozenLake"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.ghashaVision"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.golems"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.harpyRocks"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.houseOfVael"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.iceGrotto"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.iceWatch"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.lostHunters"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.mammothTundra"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.mineDepths"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.miraBlood"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.miraFountain"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.miraLetters"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.miraNorth"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.miraRescue"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.miraSign"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.miraTaken"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.miraTrail"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.moonstone"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.oathWords"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.orcs"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.pilgrimCamp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.queensLegacy"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.ribbonCairn"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.ribcageSpy"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.ruins"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.runesOfBinding"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.sigrunSnares"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.snowInSummer"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.springDefence"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.stairsCamp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.swamp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.toDuskwood"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.trappersCamp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.tundraStone"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.vaelBanner"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.warcampCages"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.werewolves"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.witchCounsel"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.wyvernLair"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:STORY_WEIGHT.wyvernMother"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weights retuned for the story 14% and the new quests (T-QB3/T-QB5 within targets)",
			},
		},
		["Quests/Main:byId.ashRoad.objectives[2].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.ashRoad.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.ashen.objectives[2].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.ashen.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.barrow.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.burntTemple.objectives[2].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.burntTemple.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.coldFire.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.crypt.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.cryptGate.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.cult.objectives[1].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.cult.objectives[2].chance"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.cult.objectives[2].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.cult.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.deadOasis.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.deepforge.objectives[2].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.deepforge.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.dragonTemple.objectives[1].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.dragonTemple.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.dragonsBrood.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.elderHeart.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.emberCores.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.ents.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.eveOfBattle.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.firstSpring.level"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): the epilogue right after the finale without the level-100 objective; level 100 is endAndBeginning",
			},
		},
		["Quests/Main:byId.firstSpring.objectives[2].level"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): the epilogue right after the finale without the level-100 objective; level 100 is endAndBeginning",
			},
		},
		["Quests/Main:byId.firstSpring.objectives[2].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): the epilogue right after the finale without the level-100 objective; level 100 is endAndBeginning",
			},
		},
		["Quests/Main:byId.firstSpring.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.firstSpring.reward.items[stone_return].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): the epilogue right after the finale without the level-100 objective; level 100 is endAndBeginning",
			},
		},
		["Quests/Main:byId.forgeChains.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.frostpeak.level"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): chapter IV opens at 70 so the bridges fit 70-99",
			},
		},
		["Quests/Main:byId.frostpeak.objectives[2].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.frostpeak.objectives[3].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.frostpeak.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.frozenHold.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.frozenLake.objectives[1].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.frozenLake.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.giants.objectives[1].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.giants.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.glacier.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.golems.objectives[1].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.golems.objectives[2].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.golems.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.harpyRocks.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.houseOfVael.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.iceGrotto.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.iceWatch.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.lostHunters.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.mammothTundra.objectives[2].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.mammothTundra.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.mineDepths.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.moonstone.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.oathWords.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.orcs.objectives[1].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.orcs.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.queensLegacy.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.ruins.objectives[1].chance"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.ruins.objectives[1].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.ruins.objectives[2].chance"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.ruins.objectives[2].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.ruins.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.runesOfBinding.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.snowInSummer.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.swamp.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.toDuskwood.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.trappersCamp.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.turncoat.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.voiceOfWinter.objectives[2].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): Ilvar as a three-phase fight (miniboss with phases at 66% / 33% HP), the rite after his fall",
			},
		},
		["Quests/Main:byId.voiceOfWinter.objectives[2].phases[1].at"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): Ilvar as a three-phase fight (miniboss with phases at 66% / 33% HP), the rite after his fall",
			},
		},
		["Quests/Main:byId.voiceOfWinter.objectives[2].phases[1].guards"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): Ilvar as a three-phase fight (miniboss with phases at 66% / 33% HP), the rite after his fall",
			},
		},
		["Quests/Main:byId.voiceOfWinter.objectives[2].phases[2].at"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): Ilvar as a three-phase fight (miniboss with phases at 66% / 33% HP), the rite after his fall",
			},
		},
		["Quests/Main:byId.voiceOfWinter.objectives[2].phases[2].guards"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): Ilvar as a three-phase fight (miniboss with phases at 66% / 33% HP), the rite after his fall",
			},
		},
		["Quests/Main:byId.voiceOfWinter.objectives[2].x"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): Ilvar as a three-phase fight (miniboss with phases at 66% / 33% HP), the rite after his fall",
			},
		},
		["Quests/Main:byId.voiceOfWinter.objectives[2].z"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): Ilvar as a three-phase fight (miniboss with phases at 66% / 33% HP), the rite after his fall",
			},
		},
		["Quests/Main:byId.voiceOfWinter.objectives[3].after"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): Ilvar as a three-phase fight (miniboss with phases at 66% / 33% HP), the rite after his fall",
			},
		},
		["Quests/Main:byId.voiceOfWinter.objectives[3].hold"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): Ilvar as a three-phase fight (miniboss with phases at 66% / 33% HP), the rite after his fall",
			},
		},
		["Quests/Main:byId.voiceOfWinter.objectives[3].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): Ilvar as a three-phase fight (miniboss with phases at 66% / 33% HP), the rite after his fall",
			},
		},
		["Quests/Main:byId.voiceOfWinter.objectives[4].hold"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): Ilvar as a three-phase fight (miniboss with phases at 66% / 33% HP), the rite after his fall",
			},
		},
		["Quests/Main:byId.voiceOfWinter.objectives[4].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): Ilvar as a three-phase fight (miniboss with phases at 66% / 33% HP), the rite after his fall",
			},
		},
		["Quests/Main:byId.voiceOfWinter.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.warcampCages.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.werewolves.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.witchCounsel.objectives[2].chance"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.witchCounsel.objectives[2].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.witchCounsel.objectives[3].chance"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.witchCounsel.objectives[3].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): plain kill-N cut to <=30% of a chapter and <=1 per quest; the rest replaced by packs / miniboss / defend / track",
			},
		},
		["Quests/Main:byId.witchCounsel.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.wyrmSpire.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.wyvernLair.reward.exp"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): weight-driven EXP after the story 14% and the new weights",
			},
		},
		["Quests/Main:byId.harpyRocks.objectives[2].n"] = {
			{
				session = "2026-12-15",
				why = "Q-fabula (questy R01 SPOJNE §1/§9): harpyRocks kills 10 harpies -> the Nest Mother's pack (one kill-N per quest)",
			},
		},
		-- przedmioty/slot
		["Rarities:get.f(1).frame.pips"] = {
			{
				session = "2026-12-15",
				why = "audyt-plecak2: rarity diamonds on the slot (look only, not balance): Unique 1 ... Mythic 4, a second sign besides colour",
			},
		},
		["Rarities:get.f(20).frame.pips"] = {
			{
				session = "2026-12-15",
				why = "audyt-plecak2: rarity diamonds on the slot (look only, not balance): Unique 1 ... Mythic 4, a second sign besides colour",
			},
		},
		["Rarities:list[2].frame.pips"] = {
			{
				session = "2026-12-15",
				why = "audyt-plecak2: rarity diamonds on the slot (look only, not balance): Unique 1 ... Mythic 4, a second sign besides colour",
			},
		},
		["Rarities:list[3].frame.pips"] = {
			{
				session = "2026-12-15",
				why = "audyt-plecak2: rarity diamonds on the slot (look only, not balance): Unique 1 ... Mythic 4, a second sign besides colour",
			},
		},
		["Rarities:list[4].frame.pips"] = {
			{
				session = "2026-12-15",
				why = "audyt-plecak2: rarity diamonds on the slot (look only, not balance): Unique 1 ... Mythic 4, a second sign besides colour",
			},
		},
		-- przedmioty/plecak
		["Items/Backpacks:[backpack_premium_100].price"] = {
			{
				session = "2026-12-15",
				why = "audyt-plecak2: owner 2026-12-15 (audit przedmioty-plecak q2): a Dragon Shop backpack sells to a merchant for 1 gold once replaced (was noSell)",
			},
		},
		-- przedmioty/plecak
		["Items/Backpacks:[backpack_premium_150].price"] = {
			{
				session = "2026-12-15",
				why = "audyt-plecak2: owner 2026-12-15 (audit przedmioty-plecak q2): a Dragon Shop backpack sells to a merchant for 1 gold once replaced (was noSell)",
			},
		},
		-- przedmioty/plecak
		["Items/Backpacks:[backpack_premium_200].price"] = {
			{
				session = "2026-12-15",
				why = "audyt-plecak2: owner 2026-12-15 (audit przedmioty-plecak q2): a Dragon Shop backpack sells to a merchant for 1 gold once replaced (was noSell)",
			},
		},
		-- przedmioty/depozyt (audyt-plecak2)
		["Config:Deposit*"] = {
			{
				session = "2026-12-15",
				why = "audyt-plecak2: new vault upgrades 60 -> 100 in 4 steps of +10 for 5k / 20k / 60k / 150k gold (~2 levels of income at 20, ~1.3-4 at 45, ~1.8-4.5 at 70; backpacks 60 / 100 / 160 cost 5k / 50k / 205k), Skarbiec pass keeps +60; account gold in the vault capped at 1e9",
			},
		},
		-- Q-poboczne (2026-12-15)
		["Quests/Side:byArc.apiary[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.ashCaravans[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.ashCrags[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.ashOasis[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.ashProspector[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.ashRuins[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.ashSalamanders[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.ashSpring[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.ashTombs[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.cemetery[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.charms[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.farm[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.ferry[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.forest[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.fp_bones[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.fp_cairn[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.fp_horn[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.fp_icefish[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.fp_saga[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.fp_squire[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.fp_trappers[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.fp_wyrms[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.goblins[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.lanterns[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.masons[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.mill[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.pond[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.quarry[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.ravine[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.road[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.rot[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.shrine[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.stable[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:byArc.waymarks[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side arcs reworked: plain kills swapped for encounters (pack leader, defend, track, mechanic, mini-boss), levels shifted to fill the 1-99 gaps, new quests (lanternTrail, lastLight, cairnNight, snareThief, giantThane, watchNight, broodWarden), EXP to the 8 % side share",
			},
		},
		["Quests/Side:BAND_SCALE[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): band scales re-settled after the side quests moved levels (side 8 % of a level, SPOJNE 1)",
			},
		},
		["QuestBudget:MONSTER_EXP_MUL[*"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): regenerated by quest_budget after the side share went 6 -> 8 % (SPOJNE 1) and the side arcs were reworked",
			},
		},
		["QuestBudget:TARGET.side"] = {
			{
				session = "2026-12-15",
				why = "Q-poboczne (2026-12-15): side quests 8 % of a level's EXP (SPOJNE 1; the audit asked 9 %, SPOJNE wins)",
			},
		},
		["Bosses:byId.vaelgrath.attacks[wingBuffet].windup"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 telegrafy P4 (owner 2026-12-15): 1.2 -> 1.4 s so a phone player has time to leave the cone",
			},
		},
		["Combat:areaGrace"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 telegrafy P3 (owner 2026-12-15): a player leaving an area within 0.12 s of the hit is spared (ping compensation; never the gold together circle)",
			},
		},
		["MonsterAbilities:byId.charge.windup"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 telegrafy P4 (owner 2026-12-15): Elite charge 1 -> 1.3 s, reaction time on a phone",
			},
		},
		["MonsterAbilities:byId.cleave.windup"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 telegrafy P4 (owner 2026-12-15): Elite cleave 1 -> 1.3 s, reaction time on a phone",
			},
		},
		["MonsterAbilities:byId.leap.windup"] = {
			{
				session = "2026-12-15",
				why = "lochy-R01 telegrafy P4 (owner 2026-12-15): Elite leap 1.2 -> 1.4 s, reaction time on a phone",
			},
		},
		-- 2026-12-15 pvp_balans
		["Combat:pvp.level*"] = {
			{
				session = "2026-12-15",
				why = "owner accepted audit pvp_strefy P5 (2026-12-15): same-level time to kill was 3.4-13.3 s at 45 and 1.3-7.5 s at 100 (Marksman on Destroyer 1.3 s); a hit falling 0.75 at 20 -> 0.35 at 100 (levelMul 1.25 -> 7/12 of pvpModifier 0.6, ticks the same) and the part of one hit above 5 % of the target's max HP x0.2 give 11.7-16.7 s at 20, 8.4-13.6 at 45, 6.7-13.3 at 70, 6.5-13.6 at 100 (balance.spec F.ttk 5-18 s); a multiplier alone cannot (the class spread grows from x2.8 at 20 to x5.9 at 100); armour x1 unchanged",
			},
		},
		["Combat:pvp.hit*"] = {
			{
				session = "2026-12-15",
				why = "owner accepted audit pvp_strefy P5 (2026-12-15): same-level time to kill was 3.4-13.3 s at 45 and 1.3-7.5 s at 100 (Marksman on Destroyer 1.3 s); a hit falling 0.75 at 20 -> 0.35 at 100 (levelMul 1.25 -> 7/12 of pvpModifier 0.6, ticks the same) and the part of one hit above 5 % of the target's max HP x0.2 give 11.7-16.7 s at 20, 8.4-13.6 at 45, 6.7-13.3 at 70, 6.5-13.6 at 100 (balance.spec F.ttk 5-18 s); a multiplier alone cannot (the class spread grows from x2.8 at 20 to x5.9 at 100); armour x1 unchanged",
			},
		},
		["FishAtlas:*"] = {
			{
				session = "2026-12-16",
				why = "owner 2026-12-16 (round lowienie-R02, rated 100/90/88): fish weights and stars, Fish Atlas titles per spot, 3 daily orders at the Master Angler (gold x3 of the fish price, Essence Dust, no EXP)",
			},
		},
		["MeadowsGrounds:*"] = {
			{
				session = "2026-12-17",
				why = "open world only (owner 2026-12-15/16, PLAN §10-11: every hunting ground is its monsters' home, 2-4 groups of 4-8, ~1.5-2x the monsters): the Meadows grounds' own group counts (6-10, no extra copies) and sizes (4-6 loot, 4-6 neutral/gold, 5-8 exp), wolf packs of a leader and 3-5 walking loops, a bandit camp and two ambush pairs on the merchant road, a goblin hoard camp and patrol; mean monsters per ground 1.6-1.9x today (tests/meadowsgrounds.spec); the live game keeps Logic/AreaSpawns",
			},
		},
		["FieldWatch:*"] = {
			{
				session = "2026-12-17",
				why = "owner 2026-12-17 (PLAN §14 'Straż pól', new table): a site wakes at 260 studs and sleeps past 320 (past the monster budget's look range, the hysteresis as S6), checked once a second; the alarm when a monster comes within 110 of the watch point (a chaser dragged off Polana Królików reaches ~150 from its home, so the sound is rare), 25 s between horns; the belt = 16 studs round every crop strip; a guard within 40 studs drives a monster in the belt home unless a player hit it in the last 8 s (more than the 5 s leash grace: the fight and its EXP stay the player's); patrols walk 4 studs/s (a slow walk, the guard's own stride 3.2) and look 6 s at the alarm",
			},
		},
		["Outposts:*"] = {
			{
				session = "2026-12-17",
				why = "open world S2 (owner 2026-12-15 'wóz za drobne złoto', map audit: fade 3 s, 10-60 gold by distance): a ride costs 10 gold up to 400 studs, 60 from 4400, linear between (S2 pairs ~480-4350 studs = 11-59 gold); a 3 s fade channel; 16 studs reach to a wagon",
			},
		},
		["Quests/Wagon:*"] = {
			{
				session = "2026-12-17",
				why = "open world S2 (owner 2026-12-15): four wagon-road quests (levels 3, 21, 46, 71; 8-12 kills on the road's hunting grounds) paying 0.12 of expToNext and 0.25 of the base main-quest gold; prototype only, outside the side band split (under 5% of each band's side budget, tests/outposts.spec)",
			},
		},
		["WayDangers:*"] = {
			{
				session = "2026-12-17",
				why = "new table, open world layout only (owner 2026-12-15, PLAN §12: the mountain shortcuts are faster but risky, stronger groups, elites, traps): Wiszący Most (lvl 45) 3 packs of 5 hyenas and salamanders at 47-52 + 2 Elites at the bridgeheads, Szlak Olbrzymów (lvl 75) 4 packs of 4-5 yetis, leopards and harpies at 76-82 + a frost giant Elite by the Schronisko and a harpy Elite (the grounds' groups are 1-4); packs respawn 30-45 s (the grounds 18-28), Elites 150-270 s; falling rocks: 18% of max HP within 6 studs after a 1.6 s shadow, one every 5-9 s while a player stands in the zone",
			},
		},
		["HuntPacks:*"] = {
			{
				session = "2026-12-17",
				why = "exp-bor (owner, PLAN §10-§11: every hunting ground the home of its monsters, 2-4 groups of 4-8 moving together, ~1.5-2x the monsters): open world only, the Duskwood's 9 grounds get 2-4 moving packs of 4-8 on top of today's groups, ~227 -> ~363 monsters live (x1.6); better-drop grounds (Bear Hollow, Witch Marsh) smaller packs",
			},
		},
		["Rods:*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Items/Consumables:[rod_*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Items/Materials:[find_*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Items/Materials:[fish_cinderwyrm*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Items/Materials:[fish_cod*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Items/Materials:[fish_cuttlefish*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Items/Materials:[fish_emberscale*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Items/Materials:[fish_frostjaw*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Items/Materials:[fish_icecatfish*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Items/Materials:[fish_lanternfish*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Items/Materials:[fish_mackerel*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Items/Materials:[fish_mistking*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Items/Materials:[fish_mistshark*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Items/Materials:[fish_oldwhisker*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Recipes:byId.transmute_emberheart*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Recipes:byId.transmute_frostcore*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Recipes:byId.blessing_fortune_1.ingredients[herb_meadowsweet].altMax"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Recipes:byId.blessing_guardian_1.ingredients[herb_meadowsweet].altMax"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Recipes:byId.blessing_hunter_1.ingredients[herb_meadowsweet].altMax"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Recipes:byId.blessing_sage_1.ingredients[herb_meadowsweet].altMax"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Recipes:byId.blessing_warrior_1.ingredients[herb_meadowsweet].altMax"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Recipes:byId.scroll_protection.ingredients[herb_moonpetal].altMax"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (round lowienie-R01, variant B 'Żywe łowiska'): fishing rods, water finds, shoals",
			},
		},
		["Paths/Mage:*"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance (owner 2026-12-16): Brand ice / lightning give single 8 / 3 % to single-target spells (S147 r9), Focus Ring 25 -> 90 (destroyer.single at 45), Last Drop lastDropMax 60 -> 5 s and Mana Well 8 -> 55 (T-SK4 of a Last Drop build counts only Evocation and Recoup, finite 1.26-1.46 at 72-100, report-only row; a longer Torrent breaks T1 elementalSpark L100, R4 Torrent and Vaelgrath 3-team, less mana breaks Vaelgrath), rows 30 / 88 back to bridges / polish (engine 958c4bb9); reference builds: the boss Arcanist plays the Executor, Combustion ranked earlier in both fire builds",
			},
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the Mage moves to the new tree (Data/Paths/MageTree, variant A v2: Destroyer, Arcanist, Runist; 99 one-rank nodes costing 2-8); the old paths and their builds are replaced",
			},
		},
		["Paths/DestroyerRules:*"] = {
			{
				session = "2026-12-15",
				why = "drzewka 2.0: the Destroyer's mechanic numbers become live with the Mage tree switch",
			},
		},
		["Skills/Mage:[elementalVortex].unlock"] = {
			{
				session = "2026-12-15",
				why = "drzewka 2.0: Elemental Vortex is the Destroyer's trunk skill of row 10 (was 26)",
			},
		},
		["Skills/Mage:[arcaneDischarge].unlock"] = {
			{
				session = "2026-12-15",
				why = "drzewka 2.0: Arcane Discharge is the Arcanist's trunk skill of row 10 (was 26)",
			},
		},
		["Skills/Mage:[cataclysm].unlock"] = {
			{ session = "2026-12-15", why = "drzewka 2.0: Cataclysm is the skill of the Doom branch, row 40 (was 60)" },
		},
		["Skills/Mage:[arcaneTorrent].unlock"] = {
			{
				session = "2026-12-15",
				why = "drzewka 2.0: Arcane Torrent is the skill of the Executor branch, row 40 (was 60)",
			},
		},
		["LevelCurves:curves.manaCost.Mage[5][2]"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: knot 45 1.096 -> 1.22 (T-SK4 of the Destroyer and the Arcanist with ice >= 2.0 at 45; the tree has no cost passive on one dummy)",
			},
		},
		["LevelCurves:curves.manaCost.Mage[6][2]"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: knot 50 1.3 -> 1.41 (T-SK4 of the ice variants >= 2.0 at 50)",
			},
		},
		["LevelCurves:curves.manaCost.Mage[7][2]"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: knot 55 1.4 -> 1.47 (keeps the curve rising after 50)",
			},
		},
		["LevelCurves:curves.manaCost.Mage[8][2]"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: knot 60 1.55 -> 1.5 (the Arcanist with lightning <= 2.4 at 60, where Lightning Lance joins the bar)",
			},
		},
		["LevelCurves:curves.manaCost.Mage[9][2]"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: knot 70 1.865 -> 1.6 (the Destroyer's variants <= 2.8 at 69-70: Cascade's mana returns are gone after Apocalypse and the area-cost passive works only on 4+ enemies)",
			},
		},
		["LevelCurves:curves.manaCost.Mage[10][2]"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: knot 100 2.1 -> 1.95 (with the cheaper ultimates the Destroyer's variants <= 2.8 at 90-100; manaCost x manaFlow still never falls)",
			},
		},
		["Skills/Mage:[meteorStorm].cost"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: 460 -> 230; S147 raised it against Cascade's returns, which the tree's Destroyer loses with Apocalypse (T-SK4 <= 2.8 at 90-100)",
			},
		},
		["Skills/Mage:[blizzard].cost"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: 270 -> 135, as Rain of Meteors (T-SK4 of the Destroyer with ice at 90-100)",
			},
		},
		["Skills/Mage:[tempest].cost"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: 360 -> 180, as Rain of Meteors (T-SK4 of the Destroyer with lightning at 90-100)",
			},
		},
		["Skills/Mage:[cataclysm].cost"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: 220 -> 120 (back near the pre-S147 119): Cataclysm from 40 with Doom Echo put destroyerBoss at 2.97 on 45-55 (band 1.6-2.8)",
			},
		},
		["Skills/Mage:[deepFreeze].cost"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: 45 -> 60 (T-SK4 of the Arcanist with ice >= 2.0 at 45 and 90-100)",
			},
		},
		["Skills/init:ARCANE_CHARGES.cost"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: 4.3 -> 8 % per charge (the Arcanist's T-SK4 into 2.0-2.4 with Recoup's returns; the Destroyer has no charges)",
			},
		},
		["Skills/Mage:[arcaneDischarge].breakpoints[5].a.values.perCharge"] = {
			{ session = "2026-12-16", why = "drzewka 2.0 balance: 5 -> 4.8 (R4 0.172 -> 0.165, band 0.08-0.17)" },
		},
		["Skills/Mage:[arcaneDischarge].breakpoints[10].b.splash.pct"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: 11 -> 13 (R4 0.151 -> 0.178 at 100, band 0.17-0.28)",
			},
		},
		["Skills/Mage:[combustion].breakpoints[10].b.mul.cooldown"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: 0.8 -> 0.785 (R4 of the Destroyer with fire: 0.255 / 0.106 -> 0.255 / 0.189 at 70 / 100; the cast count is whole)",
			},
		},
		["Skills/Mage:[elementalVortex].breakpoints[10].a.add.hits"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: +3 -> +2 hits (R4 0.302 -> 0.201 with the tree's Vortex from 10)",
			},
		},
		["Skills/Mage:[frostNova].breakpoints[10].a.lingering.pct"] = {
			{ session = "2026-12-16", why = "drzewka 2.0 balance: 5 -> 6 (R4 0.147 -> 0.177 on destroyerIce)" },
		},
		["Skills/Mage:[immolate].breakpoints[5].a.splash.pct"] = {
			{ session = "2026-12-16", why = "drzewka 2.0 balance: 8 -> 11 (R4 0.061 -> 0.086 on arcanistFire at 100)" },
		},
		["Skills/Mage:[pyroblast].breakpoints[5].a.splash.pct"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: 12 -> 11.5 (|A - B| 0.052 -> 0.046 on arcanistFire)",
			},
		},
		-- drzewka 2.0 (2026-12-15): the Cleric tree rebuilt as a TreeDef (zespol/drzewka/kaplan/A SPEC): every node, road,
		-- crown and model build is new (one rank per node, costs 1-6), so the whole module moves at once
		["Paths/Cleric:*"] = {
			{
				session = "2026-12-15",
				why = "drzewka 2.0 Kapłana (projekt A v2, SPEC): Uzdrowiciel / Pogromca / Fortuna, 3 drogi każdy, węzły 1 rangi, koszty 1/2/2, 3/4/4/5/6, korona 3; Fortuna bez relikwii, szczęście w limitach Data/Luck, sumy w drodze = sufity: bossLegendary 6 (znak) + 7 (Złota Gorączka) = 13, bossExtra 17 (Los Bossa) + 8 (Złoty Dotyk) = 25, bossUpgrade 35 (Uszlachetnienie), gold 15, elite2 20 (Sakwa lub Magnes)",
			},
		},
		["Skills/Cleric:[fortuneDice].unlock"] = {
			{
				session = "2026-12-15",
				why = "26 -> 10: drzewka 2.0 Kapłana (projekt A v2, SPEC), umiejętność kierunku w pniu Fortuny",
			},
		},
		["Skills/Cleric:[prayer].unlock"] = {
			{
				session = "2026-12-15",
				why = "26 -> 15: drzewka 2.0 Kapłana (projekt A v2, SPEC), umiejętność kierunku w pniu Uzdrowiciela",
			},
		},
		["Skills/Cleric:[wheelOfFortune].unlock"] = {
			{
				session = "2026-12-15",
				why = "60 -> 40: drzewka 2.0 Kapłana (projekt A v2, SPEC), umiejętność drogi Szczęście Drużyny",
			},
		},
		["Skills/Cleric:[divineIntervention].unlock"] = {
			{
				session = "2026-12-15",
				why = "60 -> 48: drzewka 2.0 Kapłana (projekt A v2, SPEC), umiejętność drogi Bastion (Zasłona Światła)",
			},
		},
		["Skills/Cleric:[heal].values.healHp[1]"] = {
			{
				session = "2026-12-15",
				why = "16 -> 18: drzewka 2.0 Kapłana, węzły leczenia starego pnia (Ukojenie, Błogosławione Dłonie, do +11 %) zniknęły; T-SK5 na 20 w paśmie [0,22; 0,35]",
			},
		},
		["Skills/Cleric:[heal].values.healHp[2]"] = {
			{
				session = "2026-12-15",
				why = "18 -> 20.8: jak healHp[1] (+12 % Leczenia) i +4 % rangi 10 (T-SK5 Bastionu >= 0,25 na 65-80)",
			},
		},
		["Skills/Cleric:[heal].values.healMag[1]"] = {
			{ session = "2026-12-15", why = "8 -> 9: jak healHp[1] (+12 % Leczenia)" },
		},
		["Skills/Cleric:[heal].values.healMag[2]"] = {
			{
				session = "2026-12-15",
				why = "12 -> 14: jak healHp[1] (+12 % Leczenia) i +4 % rangi 10 (T-SK5 Bastionu >= 0,25 na 65-80)",
			},
		},
		["PetLevels:*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (pets variant A, docs/zespol/pety/R02/LICZBY.md): pet levels 1-30 (30 + 6n PD, 3480 in all = 23 h at 150 PD/h), PD per kill 1/5/10/30, daily limits 400 fight / 400 feed, growth per category up to gold 15 / loot 6 / EXP 8 / speed 10 (the free pet the best of each), the pet task of the day 150 PD",
			},
			{
				session = "2026-12-15",
				why = "merge of powroty with Pets A: the five season pets of the pass get categories and growth below each category's free best: snowpup gold 12 / frost 6, icewolf speed 8 / frost 6, wolfpup speed 7 / loot 4, nightowl EXP 6 / lightning 6, duskwolf gold 11 / fire 6",
			},
		},
		["PetCombat:*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (pets variant A, docs/zespol/pety/R02/LICZBY.md): the fighting pet: basic 1.4-2.0 % HPref every 2 s, skill 3 % at Lv 10, utility at Lv 20, class multipliers 1 / 1.15 / 1.15 / 0.8, x0.5 on bosses: 8-12 % of the player's DPS at pet level 30",
			},
		},
		["PetTreats:*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (pets variant A, docs/zespol/pety/R02/LICZBY.md): treats 30 / 120 / 400 PD; rusk 1 % from normal monsters, 2 a day from the Trainer at 15 gold x level; honey from Elites 15 %, Elite II 30 %, fishing chests 25 %, herbs 2 %; bone from bosses 40 %, the world boss 100 %",
			},
		},
		["PetBonuses:LIMITS.*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (pets variant A, docs/zespol/pety/R02/LICZBY.md): the most a pet gives at level 30: EXP 8, gold 15, loot 6, speed 10 (on foot), potions 12, resistances 10, quest items 25; level 1 stays the old pair",
			},
		},
		["Items/Consumables:[pet_treat_rusk]*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (pets variant A, docs/zespol/pety/R02/LICZBY.md): the Tracker's Rusk: a tradable treat, sells for 5",
			},
		},
		["Items/Consumables:[pet_treat_honey]*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (pets variant A, docs/zespol/pety/R02/LICZBY.md): the Honey Heart: a bound treat, never sold",
			},
		},
		["Items/Consumables:[pet_treat_bone]*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (pets variant A, docs/zespol/pety/R02/LICZBY.md): the Dragon Bone: a bound treat, never sold",
			},
		},
		["Shops:byId.trainer*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (pets variant A, docs/zespol/pety/R02/LICZBY.md): the Trainer sells Tracker's Rusks, 2 a day per account, 15 gold x level",
			},
		},
		["Stats:byId.questDrop*"] = {
			{
				session = "2026-12-15",
				why = "owner 2026-12-15 (pets variant A, docs/zespol/pety/R02/LICZBY.md): a new stat: a higher chance of quest items from kills (the travel pets, up to +25 %)",
			},
		},
		-- walka-E (2026-12-15): resources and pace (rest, potions, ordinary monsters, level advantage, Elite pairs)
		["Items/Consumables:[potion_hp_1].use.amount"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_mana_1].use.amount"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_energy_1].use.amount"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_hp_1].use.pct"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_hp_2].use.pct"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_hp_2].use.amount"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_hp_3].use.pct"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_hp_3].use.amount"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_hp_4].use.pct"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_hp_4].use.amount"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_hp_5].use.pct"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_hp_5].use.amount"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_hp_2].level"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_hp_3].level"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_mana_1].use.pct"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_mana_2].use.pct"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_mana_2].use.amount"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_mana_3].use.pct"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_mana_3].use.amount"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_mana_4].use.pct"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_mana_4].use.amount"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_mana_5].use.pct"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_mana_5].use.amount"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_mana_2].level"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_mana_3].level"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_energy_1].use.pct"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_energy_2].use.pct"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_energy_2].use.amount"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_energy_3].use.pct"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_energy_3].use.amount"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_energy_4].use.pct"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_energy_4].use.amount"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_energy_5].use.pct"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_energy_5].use.amount"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_energy_2].level"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Items/Consumables:[potion_energy_3].level"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Config:PotionCooldown"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["LevelCurves:curves.potionCooldown*"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of its pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70) instead of a flat amount, one 6 s interval at every level: a rescue in a fight, not a tap replacing the rest (chain potions were 4x faster than resting)",
			},
		},
		["Stats:Formula.hpRegenPct"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 12): the rest after a fight is short: HP and mana 3 % a second 5 s after the last hit, reached over a 3 s ramp (ResourceService), ~30 s to full instead of ~90 s; standing on a hunting ground falls from ~78 % to ~40 % of the time (Balance.pace restShare)",
			},
		},
		["Stats:Formula.manaRestPct"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 12): the rest after a fight is short: HP and mana 3 % a second 5 s after the last hit, reached over a 3 s ramp (ResourceService), ~30 s to full instead of ~90 s; standing on a hunting ground falls from ~78 % to ~40 % of the time (Balance.pace restShare)",
			},
		},
		["Stats:Formula.regenRamp"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, SPOJNE 12): the rest after a fight is short: HP and mana 3 % a second 5 s after the last hit, reached over a 3 s ramp (ResourceService), ~30 s to full instead of ~90 s; standing on a hunting ground falls from ~78 % to ~40 % of the time (Balance.pace restShare)",
			},
		},
		["Combat:variants.normal.hpMul"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, walka-tempo P4): ordinary monsters fall in 4-6 s (Warrior / Hunter / Mage; Cleric ~8 s) instead of 6-8 s: their HP x0.7; Elites, Elite II and bosses unchanged",
			},
		},
		["Combat:levelGapFrom"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, walka-tempo P5): the level advantage counts from 3 levels, +6 % damage and +3 % crit a level (was from 6, +10 % / +5 %): 5 levels above ~ +18 %, the cap of 10 steps at 12 levels (+60 %); the player feels growing stronger on lower grounds, the EXP penalty from 6 levels below keeps the hunting grounds",
			},
		},
		["Combat:levelGapDmg"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, walka-tempo P5): the level advantage counts from 3 levels, +6 % damage and +3 % crit a level (was from 6, +10 % / +5 %): 5 levels above ~ +18 %, the cap of 10 steps at 12 levels (+60 %); the player feels growing stronger on lower grounds, the EXP penalty from 6 levels below keeps the hunting grounds",
			},
		},
		["Combat:levelGapCrit"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, walka-tempo P5): the level advantage counts from 3 levels, +6 % damage and +3 % crit a level (was from 6, +10 % / +5 %): 5 levels above ~ +18 %, the cap of 10 steps at 12 levels (+60 %); the player feels growing stronger on lower grounds, the EXP penalty from 6 levels below keeps the hunting grounds",
			},
		},
		["Combat:elitePairMul"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, walka-tempo P3): each Elite of a cave pair has x0.6 HP and damage (in place of the group damage x0.85): a pair costs ~110-130 % of the player's HP instead of 150-227 %, winnable with a potion",
			},
		},
		["Config:Lure.maxPulled"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, walka-tempo P6): the Cloak of Luring pulls at most 6 monsters (was 15: 9 of them killed a Warrior in ~9 s, while potions made him immortal)",
			},
		},
		["Config:AutoPotion.dungeonDelay"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, walka-zasoby Q3): Auto Potions stay in the boss dungeon but react like a human: a kind is drunk 0.5 s after it is wanted and the HP threshold counts at most 60 %",
			},
		},
		["Config:AutoPotion.dungeonMaxPct"] = {
			{
				session = "2026-12-15",
				why = "walka-E (owner 2026-12-15, walka-zasoby Q3): Auto Potions stay in the boss dungeon but react like a human: a kind is drunk 0.5 s after it is wanted and the HP threshold counts at most 60 %",
			},
		},
		-- walka-E: expToNext x4.9 and the quest EXP derived from it
		["LevelCurves:curves.expToNext[1][2]"] = WALKA_E_EXP,
		["LevelCurves:curves.expToNext[2][2]"] = WALKA_E_EXP,
		["LevelCurves:curves.expToNext[3][2]"] = WALKA_E_EXP,
		["LevelCurves:curves.expToNext[4][2]"] = WALKA_E_EXP,
		["Quests/Boss:byId.boss_azgor.reward.exp"] = WALKA_E_EXP,
		["Quests/Boss:byId.boss_grimrok.reward.exp"] = WALKA_E_EXP,
		["Quests/Boss:byId.boss_morvane.reward.exp"] = WALKA_E_EXP,
		["Quests/Boss:byId.boss_vaelgrath.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:STORY_SCALE[20]"] = WALKA_E_EXP,
		["Quests/Main:STORY_SCALE[45]"] = WALKA_E_EXP,
		["Quests/Main:STORY_SCALE[70]"] = WALKA_E_EXP,
		["Quests/Main:byId.arrival.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.ashRoad.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.ashen.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.azgor.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.banditOrders.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.banditRoad.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.barrow.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.boars.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.burntTemple.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.coldFire.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.crypt.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.cryptGate.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.cult.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.deadOasis.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.deepforge.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.dragonTemple.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.dragonsBrood.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.elderHeart.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.emberCores.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.ents.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.eveOfBattle.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.firstHunt.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.forgeChains.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.frostRuins.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.frostSign.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.frostpeak.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.frozenHold.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.frozenLake.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.gearUp.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.giants.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.glacier.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.goblinCamp.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.golems.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.grimrok.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.harpyRocks.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.healer.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.herbs.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.houseOfVael.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.iceGrotto.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.iceWatch.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.lostHunters.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.mammothTundra.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.mineDepths.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.moonstone.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.morvane.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.mosshollow.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.oathWords.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.orcs.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.portal.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.queensLegacy.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.ruins.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.runesOfBinding.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.smith.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.snowInSummer.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.swamp.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.toDuskwood.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.trappersCamp.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.turncoat.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.vaelgrath.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.voiceOfWinter.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.warCouncil.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.warcampCages.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.warrenCharms.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.werewolves.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.witchCounsel.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.wolfFangs.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.wolves.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.wyrmSpire.reward.exp"] = WALKA_E_EXP,
		["Quests/Main:byId.wyvernLair.reward.exp"] = WALKA_E_EXP,
		["Quests/Side:BAND_SCALE[20]"] = WALKA_E_EXP,
		["Quests/Side:BAND_SCALE[45]"] = WALKA_E_EXP,
		["Quests/Side:BAND_SCALE[70]"] = WALKA_E_EXP,
		["Quests/Side:byArc.apiary[side_clayJars].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.apiary[side_oldShaggy].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.apiary[side_smokedHives].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.apiary[side_stolenHoney].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashCaravans[side_ash_avenue].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashCaravans[side_ash_mirror].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashCaravans[side_ash_wagons].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashCrags[side_ash_eyes].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashCrags[side_ash_lookout].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashCrags[side_ash_nest].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashOasis[side_ash_cask].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashOasis[side_ash_seals].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashOasis[side_ash_wells].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashProspector[side_ash_claim].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashProspector[side_ash_columns].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashProspector[side_ash_partners].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashProspector[side_ash_silver].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashRuins[side_ash_chimneys].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashRuins[side_ash_heirlooms].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashRuins[side_ash_names].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashSalamanders[side_ash_den].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashSalamanders[side_ash_glands].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashSalamanders[side_ash_salve].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashSpring[side_ash_drum].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashSpring[side_ash_fang].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashSpring[side_ash_rite].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashTombs[side_ash_altar].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashTombs[side_ash_king].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashTombs[side_ash_masks].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ashTombs[side_ash_wards].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.cemetery[side_householdRoll].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.cemetery[side_nameless].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.cemetery[side_restingPlace].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.cemetery[side_servantTokens].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.charms[side_hexCharms].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.charms[side_hexPouches].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.charms[side_witchCauldron].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.farm[side_fence].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.farm[side_grainCart].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.farm[side_granary].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.farm[side_rabbits].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.farm[side_sheep].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ferry[side_eelTraps].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ferry[side_trollHoard].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ferry[side_trollToll].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.forest[side_logs].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.forest[side_roast].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.forest[side_shiny].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.forest[side_woodcutter].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_bones[side_fp_stampede].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_bones[side_fp_tusks].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_bones[side_fp_warhorn].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_cairn[side_fp_flask].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_cairn[side_fp_howl].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_cairn[side_fp_ribbons].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_horn[side_fp_boulders].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_horn[side_fp_horn].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_horn[side_fp_matriarch].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_icefish[side_fp_boat].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_icefish[side_fp_hoard].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_icefish[side_fp_icehole].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_saga[side_fp_colossi].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_saga[side_fp_thrones].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_saga[side_fp_verse].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_squire[side_fp_shields].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_squire[side_fp_spurs].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_squire[side_fp_squire].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_trappers[side_fp_ledge].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_trappers[side_fp_sledge].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_trappers[side_fp_snares].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_wyrms[side_fp_bonetrail].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_wyrms[side_fp_clutches].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_wyrms[side_fp_letter].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.fp_wyrms[side_fp_treatise].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.goblins[side_foreman].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.goblins[side_totem].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.lanterns[side_boneTree].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.lanterns[side_darkLanterns].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.lanterns[side_lampLighter].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.lanterns[side_moonOil].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.masons[side_apprentice].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.masons[side_batRoost].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.masons[side_roadCut].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.mill[side_mill].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.mill[side_smugglers].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.pond[side_father].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.pond[side_net].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.pond[side_toads].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.pond[side_venom].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.quarry[side_ore].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.quarry[side_tools].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.quarry[side_tunnels].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ravine[side_bears].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ravine[side_den].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.ravine[side_hunter].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.road[side_goods].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.road[side_wagon].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.road[side_wanted].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.rot[side_ghoulBurrows].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.rot[side_rotCure].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.rot[side_rotSap].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.shrine[side_shrine].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.shrine[side_stoneCircle].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.stable[side_stable_harness].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.stable[side_stable_ride].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.stable[side_stable_stallion].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.waymarks[side_cultCages].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.waymarks[side_falseMarks].reward.exp"] = WALKA_E_EXP,
		["Quests/Side:byArc.waymarks[side_lostLetters].reward.exp"] = WALKA_E_EXP,
		-- walka-E (2026-12-15): ordinary monster loot x0.3 and potion gifts one tier lower
		["Combat:goldVariantMultiplier.normal"] = {
			{
				session = "2026-12-15",
				why = "walka-E: ordinary monsters fall ~3.4x more often per hour (4-6 s fights, a 30 s rest instead of minutes), so each pays x0.3 gold, item chance and materials: gold, items and materials per hour of hunting stay where the owner set the prices",
			},
		},
		["Combat:normalMaterialMul"] = {
			{
				session = "2026-12-15",
				why = "walka-E: ordinary monsters fall ~3.4x more often per hour (4-6 s fights, a 30 s rest instead of minutes), so each pays x0.3 gold, item chance and materials: gold, items and materials per hour of hunting stay where the owner set the prices",
			},
		},
		["Rarities:itemDrops.normal.chance"] = {
			{
				session = "2026-12-15",
				why = "walka-E: ordinary monsters fall ~3.4x more often per hour (4-6 s fights, a 30 s rest); item chance 0.20 -> 0.057 keeps a Unique for the class every 1-2 levels (0.44 a level at 10, S32 floor 0.4 there) (d5 2-4 per hour of grinding) and the items per hour of hunting",
			},
		},
		["Quests/Main:byId.herbs.reward.items[potion_hp_1].n"] = {
			{
				session = "2026-12-15",
				why = "walka-E: potions are now a share of the pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25); a gift one tier lower so it is usable at the quest's level",
			},
		},
		["Quests/Main:byId.herbs.reward.items[potion_hp_2].n"] = {
			{
				session = "2026-12-15",
				why = "walka-E: potions are now a share of the pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25); a gift one tier lower so it is usable at the quest's level",
			},
		},
		["Quests/Main:byId.moonstone.reward.items[potion_hp_2].n"] = {
			{
				session = "2026-12-15",
				why = "walka-E: potions are now a share of the pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25); a gift one tier lower so it is usable at the quest's level",
			},
		},
		["Quests/Main:byId.moonstone.reward.items[potion_hp_3].n"] = {
			{
				session = "2026-12-15",
				why = "walka-E: potions are now a share of the pool (Small 30 %, Medium 40 % from 10, Large 50 % from 25); a gift one tier lower so it is usable at the quest's level",
			},
		},
		["Rarities:dropWeights.elite[2]"] = {
			{
				session = "2026-12-15",
				why = "walka-E: the short rest makes cave Elites fall ~3x more often per hour; Heroic weight 6 -> 2 (freed share to Unique) keeps a Heroic about every 1-2 h of Elites (d5, S32 drops)",
			},
		},
		["Rarities:dropWeights.elite[3]"] = {
			{
				session = "2026-12-15",
				why = "walka-E: the short rest makes cave Elites fall ~3x more often per hour; Heroic weight 6 -> 2 (freed share to Unique) keeps a Heroic about every 1-2 h of Elites (d5, S32 drops)",
			},
		},
		["WorldEvents:reward.expKills"] = {
			{
				session = "2026-12-15",
				why = "walka-E: 1.9 -> 8.6 (worst L19 Cleric 2.97 %), the S101 rule (largest one-decimal value keeping one event every 2 h <= 3 % of every level) after expToNext x4.9 and the faster kills",
			},
			{
				session = "2026-12-16",
				why = "Q-integracja 3: 8.6 -> 8.1 (worst L9 Mage 2.97 %), the same S101 rule after Q-pierwsza-godzina (kill counts -30%, wolfAlpha) moved MONSTER_EXP_MUL 7-9 0.620 -> 0.571",
			},
		},
		["WorldEvents:reward.goldKills"] = {
			{
				session = "2026-12-15",
				why = "walka-E: 18 -> 60, the same event gold after Combat.goldVariantMultiplier.normal 1 -> 0.3",
			},
		},
		["WorldEvents:kinds.invasion.expMul"] = {
			{
				session = "2026-12-15",
				why = "walka-E: 1.4 -> 1.45, 3 players in an invasion still earn >= 1.0 x grinding with potions (4-6 s ordinary monsters, the short rest)",
			},
		},
		-- walka-D
		["Temperaments:*"] = {
			{ session = "2026-12-31", why = "owner: bandits ran oddly away: humanoids no longer flee at 25 % health" },
			{
				session = "2026-12-15",
				why = "walka-ai/telegrafy/statusy (owner accepted): family temperaments, light abilities of normal monsters and Elites, Elite statuses",
			},
		},
		["WorldEvents:schedule*"] = {
			{
				session = "2026-12-15",
				why = "audyt-wydarzenia P2: fixed world event starts every hour at :40 (Logic/EventCalendar) instead of interval 3600 +-600 per server; warning 5 min (was 2), retry 30 s until the slot's start",
			},
			{
				session = "2026-12-27",
				why = "owner: the Invasion every 4 h (it farmed too fast): each kind has its own hours (0:40, 4:40, ... and the Champion an hour later, Polish time) instead of a draw every hour",
			},
		},
		["WorldEvents:notice*"] = {
			{
				session = "2026-12-15",
				why = "audyt-wydarzenia P4: the warning and start banners only for characters from 10 levels under to maxLevelAbove over the event",
			},
		},
		["WanderingMerchant:schedule.warn*"] = {
			{
				session = "2026-12-15",
				why = "audyt-wydarzenia P4: the merchant warns once, 10 min before (the 1 min banner dropped; 2 banners a visit)",
			},
		},
		["ScheduledEvents:bloodMoon.points.elite"] = {
			{
				session = "2026-12-15",
				why = "audyt-krwawy-ksiezyc P4: a PvE way to the ranking, Elite 1 -> 3 points (credit: the party in range)",
			},
		},
		["ScheduledEvents:bloodMoon.points.elite2"] = {
			{
				session = "2026-12-15",
				why = "audyt-krwawy-ksiezyc P4: a PvE way to the ranking, Elite II 5 -> 10 points (credit: the party in range)",
			},
		},
		["SkillCurves:knots.lightningBolt.dmg[5]"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: 170 -> 149 (rank 5: S91.r1 arcanistLightning at 20 2.797 -> 2.708 <= 2.7255)",
			},
		},
		["Skills/Mage:[combustion].cost"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: 45 -> 38 (T-SK4 of the fire Destroyer at 50 2.81 -> 2.75 with Combustion ranked before Meteor)",
			},
		},
		["Skills/Mage:[combustion].values.stun"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: 1 -> 1.5 s (S147 r9: damage taken lightning / fire >= 1 on the Elite at 45 / 70; fire's own control against Static Shock)",
			},
		},
		["Skills/init:CHILL.deepDuration"] = {
			{
				session = "2026-12-16",
				why = "drzewka 2.0 balance: 4 -> 6 s (S147 r9 deepChill of the ice Arcanist at 20 0.38 -> 0.55 >= 0.5; the tree Arcanist has no Elemental Trail freeze)",
			},
		},
		-- Q-pierwsza-godzina (2026-12-16)
		["Quests/Main:STORY_WEIGHT.wolfAlpha"] = {
			{
				session = "2026-12-16",
				why = "Q-pierwsza-godzina (questy R01 SPOJNE §9, audit pierwsza-godzina P3/P5/P6/P9): the first mini-boss quest (Basior, 7) on the story rule of chapter I, weight 1.5",
			},
		},
		["Quests/Main:byId.wolfAlpha*"] = {
			{
				session = "2026-12-16",
				why = "Q-pierwsza-godzina (questy R01 SPOJNE §9, audit pierwsza-godzina P3/P5/P6/P9): new quest wolfAlpha (7): the Basior pack leader of the Wolf Hills, gold of a level-7 story quest + 5 potions",
			},
		},
		["Quests/Main:byId.banditOrders*"] = {
			{
				session = "2026-12-16",
				why = "Q-pierwsza-godzina (questy R01 SPOJNE §9, audit pierwsza-godzina P3/P5/P6/P9): the orders are on the bandit chief (a mini-boss at the camp, 12) instead of a 25% drop",
			},
		},
		["Quests/Main:byId.banditRoad*"] = {
			{
				session = "2026-12-16",
				why = "Q-pierwsza-godzina (questy R01 SPOJNE §9, audit pierwsza-godzina P3/P5/P6/P9): kill counts -30%: 12 -> 9 bandits",
			},
		},
		["Quests/Main:byId.boars*"] = {
			{
				session = "2026-12-16",
				why = "Q-pierwsza-godzina (questy R01 SPOJNE §9, audit pierwsza-godzina P3/P5/P6/P9): kill counts -30%: 10 -> 7 boars",
			},
		},
		["Quests/Main:byId.goblinCamp*"] = {
			{
				session = "2026-12-16",
				why = "Q-pierwsza-godzina (questy R01 SPOJNE §9, audit pierwsza-godzina P3/P5/P6/P9): kill counts -30%: 15 -> 10 goblins",
			},
		},
		["Quests/Main:byId.wolves*"] = {
			{
				session = "2026-12-16",
				why = "Q-pierwsza-godzina (questy R01 SPOJNE §9, audit pierwsza-godzina P3/P5/P6/P9): kill counts -30%: 8 -> 6 wolves, the first potion drunk here (moved from the healer quest)",
			},
		},
		["Quests/Main:byId.healer*"] = {
			{
				session = "2026-12-16",
				why = "Q-pierwsza-godzina (questy R01 SPOJNE §9, audit pierwsza-godzina P3/P5/P6/P9): no full-HP potion drink in the city: the healer quest is one talk (the potion moved to the wolves)",
			},
		},
		["Quests/Main:byId.firstHunt*"] = {
			{
				session = "2026-12-16",
				why = "Q-pierwsza-godzina (questy R01 SPOJNE §9, audit pierwsza-godzina P3/P5/P6/P9): the frosted carcass (a 2 s use objective) as the story hook in the 4th-5th minute",
			},
		},
		["Packs/frostpeak:*"] = {
			{
				session = "2026-12-17",
				why = "open world prototype (PLAN §10-§11, owner 2026-12-15: 2-4 groups of 4-8 per hunting ground, ~1.5-2x the monsters, packs and patrols moving): Frost Peaks packs on top of the area groups, only while Data/WorldLayout.proto is on (2-3 packs of 4-8 per hunting ground, about 1.5-1.8x the monsters of each; walk 3 studs/s, rest 8-16 s, respawn 30-45 s)",
			},
		},
		["Items/Materials:[essence_shard].rarity"] = {
			{
				session = "2026-12-16",
				why = "owner 2026-12-16: dismantle materials show the rarity of what they come from (look only: frame, name colour, pips)",
			},
		},
		["Items/Materials:[essence_crystal].rarity"] = {
			{
				session = "2026-12-16",
				why = "owner 2026-12-16: dismantle materials show the rarity of what they come from (look only: frame, name colour, pips)",
			},
		},
		["Items/Materials:[legend_core].rarity"] = {
			{
				session = "2026-12-16",
				why = "owner 2026-12-16: dismantle materials show the rarity of what they come from (look only: frame, name colour, pips)",
			},
		},
		["Areas/ashen:areas[ashen_flats].packs*"] = {
			{
				session = "2026-12-17",
				why = "new table, open world layout only (owner 2026-12-15, PLAN §10-§11: 2-4 groups of 4-8 per place, 1.5-2x the monsters, packs and patrols moving): 6 home packs + 4 patrols of 5-8 (exp: bigger groups) over 4 homes (2 salamander basking pools, 2 hyena dens): ~65 monsters vs ~38 of 13 roaming groups (1.7x); patrols rest 6-12 s at each home",
			},
		},
		["Areas/ashen:areas[ashen_oasis].packs*"] = {
			{
				session = "2026-12-17",
				why = "new table, open world layout only (owner 2026-12-15, PLAN §10-§11: 2-4 groups of 4-8 per place, 1.5-2x the monsters, packs and patrols moving): 3 home packs + 3 patrols of 4-7 (loot: fewer, tougher) over 3 homes (2 vulture roosts, a hyena den): ~33 vs ~20 (1.65x); patrols rest 6-12 s at each home",
			},
		},
		["Areas/ashen:areas[ashen_warcamp].packs*"] = {
			{
				session = "2026-12-17",
				why = "new table, open world layout only (owner 2026-12-15, PLAN §10-§11: 2-4 groups of 4-8 per place, 1.5-2x the monsters, packs and patrols moving): 5 home packs + 3 patrols of 4-8 over 4 homes (drum yard, forge pit, trophy yard, vulture roost): ~48 vs ~28 (1.7x); the orcs patrol their camp (PLAN §10); patrols rest 6-12 s at each home",
			},
		},
		["Areas/ashen:areas[ashen_golemfields].packs*"] = {
			{
				session = "2026-12-17",
				why = "new table, open world layout only (owner 2026-12-15, PLAN §10-§11: 2-4 groups of 4-8 per place, 1.5-2x the monsters, packs and patrols moving): 5 home packs + 3 patrols of 4-8 over 4 homes (2 half-buried golem statues, a rune circle, an imp nest): ~48 vs ~28 (1.7x); patrols rest 6-12 s at each home",
			},
		},
		["Areas/ashen:areas[ashen_burntruins].packs*"] = {
			{
				session = "2026-12-17",
				why = "new table, open world layout only (owner 2026-12-15, PLAN §10-§11: 2-4 groups of 4-8 per place, 1.5-2x the monsters, packs and patrols moving): 4 home packs + 4 patrols of 5-8 (exp) over 3 homes (2 imp nests, scorpion burrows): ~52 vs ~29.5 (1.75x); patrols rest 6-12 s at each home",
			},
		},
		["Areas/ashen:areas[ashen_dunes].packs*"] = {
			{
				session = "2026-12-17",
				why = "new table, open world layout only (owner 2026-12-15, PLAN §10-§11: 2-4 groups of 4-8 per place, 1.5-2x the monsters, packs and patrols moving): 5 home packs + 3 patrols of 4-8 over 4 homes (2 burrow fields, 2 tomb entrances): ~48 vs ~28 (1.7x); patrols rest 6-12 s at each home",
			},
		},
		["Areas/ashen:areas[ashen_crags].packs*"] = {
			{
				session = "2026-12-17",
				why = "new table, open world layout only (owner 2026-12-15, PLAN §10-§11: 2-4 groups of 4-8 per place, 1.5-2x the monsters, packs and patrols moving): 5 home packs + 3 patrols of 5-8 (exp) over 4 homes (3 wyvern spires with nests, a basilisk lair): ~52 vs ~29.5 (1.75x); patrols rest 6-12 s at each home",
			},
		},
		["Areas/ashen:areas[ashen_ashroad].packs*"] = {
			{
				session = "2026-12-17",
				why = "new table, open world layout only (owner 2026-12-15, PLAN §10-§11: 2-4 groups of 4-8 per place, 1.5-2x the monsters, packs and patrols moving): 3 home packs + 2 patrols of 4-8 over 3 homes (2 basilisk lairs, a wyvern spire): ~30 vs ~16.8 (1.8x); patrols rest 6-12 s at each home",
			},
		},
		["Areas/ashen:areas[ashen_tombs].packs*"] = {
			{
				session = "2026-12-17",
				why = "new table, open world layout only (owner 2026-12-15, PLAN §10-§11: 2-4 groups of 4-8 per place, 1.5-2x the monsters, packs and patrols moving): 3 home packs + 2 patrols of 5-8 over 3 homes (a tomb entrance, sarcophagi, a basilisk lair): ~32.5 vs ~19 (1.7x); patrols rest 6-12 s at each home",
			},
		},
		-- S5 open world (PLAN §1 passes 2-3, §12): the tunnel ways' groups, Elites and traps
		["Config:Tunnels*"] = {
			{
				session = "2026-12-17",
				why = "new table, open world layout only (owner 2026-12-15, PLAN §12: the shortcuts through the mountains are faster but riskier: stronger groups, Elites, traps): 5 and 3 groups of 4 at the top of the band the way opens (Ścieżka Przemytników 22-26 for the lvl 20 pass, Stara Sztolnia 47-52 for lvl 45; the land round the mouths is 11-20 and 45-63) and 2 Elites each 1-2 levels over; respawn 150-210 s (a corridor, not a hunting ground); traps take 12 / 15% of max HP 0.8 / 0.7 s after the creak (a step aside avoids them), rest 8 s",
			},
		},
		-- S6 density (PLAN §11, Logic/MonsterBudget; measured by tools/diag/monster_budget.luau, notes in docs/DECYZJE.md)
		["Config:MaxActiveMonsters"] = {
			{
				session = "2026-12-17",
				why = "S6: kept at 700 (now in the ledger). Measured in Lune: the server runs 739 groups that hold 3239 monsters at most, ~2290 on average; one player's 300-stud ring wants 61 (p50) / 85 (p90) at most; players spread over the grounds want on average ~390 (10 players), ~530-620 (15), ~700-785 (20). 700 less the 60 reserve = 640 for groups: 15 hunting spots full (a 50-player server: the city, parties and AFK leave ~10-15 spots); more spread players share it nearest-first. Not raised: the server's cost per monster (Humanoid physics, replication) is not measurable in Lune; MonsterBudget.adapt lowers the cap if the AI pass or physics runs hot",
			},
		},
		["Config:MonsterBudget*"] = {
			{
				session = "2026-12-17",
				why = "S6 new table: wake 300 / keep 360 studs (was sleepRadius 250: a group now spawns past the full-look range 160 and the 200-stud hide radius, so it walks into view; 60 studs of hysteresis stop flapping at the edge; 360 = ~1.5x the old area per player, 61 monsters p50); reserve 60 (a world event's waves of 25 overlapping, quest monsters, lures); 24 spawns per 1 s pass (a full ring of 61-85 in 3-4 s, no 100-monster hitch on arrival); sleepDespawn 90 (as before); hide radius 200 / cone cos 0.34 (~70 degrees each side of the facing) / wait 12 s (a camp never stays empty longer); arrival grace 6 s after a 120-stud jump (the loading hides spawns); adapt: AI pass > 4 ms per frame or physics < 45 FPS lowers the cap by 50 a minute down to 400, under 2.5 ms brings it back",
			},
		},
		["Combat:bossFxRadius"] = {
			{
				session = "2026-12-23",
				why = "bossy.pomysly A6: a boss's telegraphs are sent to its whole hall (80 studs before: a fighter by the wall never saw the golden circle that kills); a view distance, no damage",
			},
			{
				session = "2026-12-23",
				why = "kurhan R07: 240 -> 340: the fighters' circle of the world boss is 330 studs across, the empty golden circle hits everybody in it, so everybody must see it (the dungeon halls are smaller: nothing changes there)",
			},
		},
		["Combat:sleepRadius"] = {
			{
				session = "2026-12-17",
				why = "S6: removed; Config.MonsterBudget.wakeRadius / keepRadius (300 / 360) took its place",
			},
		},
	} :: { [string]: { Reason } },
}

-- walka-E (2026-12-15): every hunting contract's EXP is a share of expToNext (tools/contracts_gen.luau), so x4.9 too
for n = 1, 99 do
	local key = `Quests/Contracts:byId.contract_{n}.reward.exp`
	local list = table.clone(M.reasons[key] or {})
	table.insert(list, WALKA_E_EXP[1])
	M.reasons[key] = list
end

-- one world (owner 2026-12-17: the open world is the only version): the hunting grounds' own groups (Logic/GroundSpawns,
-- the herds) are live, so the kind shares of the areas changed; tools/contracts_gen.luau re-picked every contract's kind
-- and kills from them (the rules unchanged)
local ONE_WORLD = {
	session = "2026-12-17",
	why = "one world (owner 2026-12-17): the hunting grounds' groups are live, contracts_gen re-picked the kinds and kills from the new shares",
}
for n = 1, 99 do
	local key = `Quests/Contracts:byId.contract_{n}.objectives[1].n`
	local list = table.clone(M.reasons[key] or {})
	table.insert(list, ONE_WORLD)
	M.reasons[key] = list
end

-- R05 (2026-12-17): the Ice Watch's Blender model replaces the generated keep; Brother Halgrim (and the quest's place
-- "frostpeak.keep") moved into its courtyard before the keep's door
local R05_HALGRIM = {
	session = "2026-12-17",
	why = "R05: Halgrim's spot moved into the Ice Watch model's courtyard (Data/Areas/frostpeak npcSpots.halgrim)",
}
for _, axis in { "x", "z" } do
	local key = `Quests/Main:byId.iceWatch.objectives[1].{axis}`
	local list = table.clone(M.reasons[key] or {})
	table.insert(list, R05_HALGRIM)
	M.reasons[key] = list
end

-- R09 (2026-12-18): the Dead Oasis's Blender model stands over the caravans' graveyard; the third dry well moved beside
-- its well and the escort's end ("ashen.caravanRemains") into its open south field
local R09_OASIS = {
	session = "2026-12-18",
	why = "R09: the caravan remains moved into the Dead Oasis model's south field (Data/QuestPlaces ashen.caravanRemains)",
}
for _, axis in { "x", "z" } do
	local key = `Quests/Main:byId.deadOasis.objectives[1].{axis}`
	local list = table.clone(M.reasons[key] or {})
	table.insert(list, R09_OASIS)
	M.reasons[key] = list
end

-- Wybrzeże Mgieł (2026-12-22): the new map south of Mill Vale (levels 10-20) with its two hunting grounds, Zatoka
-- Krabów (10-16) and Wrak Przemytników (14-20), in the Meadows' band (PLAN §2: the coast 10-20)
local COAST = { session = "2026-12-22", why = "Wybrzeże Mgieł: new map (levels 10-20) and its two hunting grounds" }
for _, key in
	{
		"Maps:byId.coast.minLevel",
		"Maps:byId.coast.maxLevel",
		"Areas/coast:areas[coast_crabcove].lv[1]",
		"Areas/coast:areas[coast_crabcove].lv[2]",
		"Areas/coast:areas[coast_wreck].lv[1]",
		"Areas/coast:areas[coast_wreck].lv[2]",
	}
do
	M.reasons[key] = { COAST }
end
M.reasons["Shops:byId.overseas*"] = {
	{
		session = "2026-12-22",
		why = "new shop, Port Mgieł's overseas trader: 4 goods a week of what other NPCs always sell, at their prices",
	},
}
M.reasons["Shops:byId.fishmonger*"] = {
	{
		session = "2026-12-22",
		why = "new shop, Port Mgieł's fishmonger: the rod and potions of the fisher, the merchant and the healer, at their prices",
	},
}

-- R12 (2026-12-22): the Misty Crossroads' Blender model stands on the roads' junction; the way shrine's site (the
-- turncoat quest's reach point, Data/QuestPlaces duskwood.wayShrine) moved onto its stone ring's terrace
local R12_SHRINE = {
	session = "2026-12-22",
	why = "R12: the way shrine moved onto the Misty Crossroads model's stone ring (Data/QuestPlaces duskwood.wayShrine)",
}
for _, axis in { "x", "z" } do
	local key = `Quests/Main:byId.turncoat.objectives[1].{axis}`
	local list = table.clone(M.reasons[key] or {})
	table.insert(list, R12_SHRINE)
	M.reasons[key] = list
end

-- Camps (owner 2026-12-24): small packs instead of one large group, members a body apart
M.reasons["Combat:pullLimit*"] = {
	{
		session = "2026-12-24",
		why = "owner (Studio): one hit at the wolves' camp pulled six; a pack holds at most 3 monsters on grounds up to level 20 and 4 above, the ground's total stays",
	},
}
M.reasons["Combat:placeWander"] = {
	{
		session = "2026-12-24",
		why = "owner (Studio): the camp's wolves stood inside one another; a member strolls 2.5 studs round its own place (Logic/GroupSpots)",
	},
}

-- 2026-12-25 (owner: monster kinds and numbers are ours to change, "zeby tylko gierka smigala lepiej")
do
	local function add(key: string, why: string)
		local list = table.clone(M.reasons[key] or {})
		table.insert(list, { session = "2026-12-25", why = why })
		M.reasons[key] = list
	end
	local kinds =
		"new kind for the coast, whose places had none of their own: the shore crab (cove, 10-16; hard shell x1.2 DEF, slower) and the smuggler (wreck, 14-20; the Meadows' bandits end at 14), drops of the region's existing parts"
	for _, id in { "shoreCrab", "smuggler" } do
		add(`Monsters:byId.{id}.*`, kinds)
		add(`LootTables:byId.{id}.*`, kinds)
	end
	local king =
		"2026-12-26: the Rabbits' Glade gets the rabbits' king for its Elite instead of a wolf (a manor stands there): the wolf's HP, a softer blow, level 5 instead of 6, peaceful; a rabbit gives an Elite's drops"
	add("Monsters:byId.rabbit.*", king)
	add("LootTables:byId.rabbit.*", king)
	local stag =
		"new kind of the larger Duskwood (docs/zespol/swiat/UKLAD-POTWOROW.md): a charging undead stag beside the werewolves and the bears, its HP and pace, the wraith's part"
	add("Monsters:byId.spectralStag.*", stag)
	add("LootTables:byId.spectralStag.*", stag)
	local stone =
		"new kind of the Blood Cliffs in place of the marsh witch: living stone, slow and armoured, as the golems (reward x1.3 for the armour); the bats start at the ground's 38"
	add("Monsters:byId.gargoyle.*", stone)
	add("LootTables:byId.gargoyle.*", stone)
	add("Monsters:byId.bloodBat.*", stone)
	local scarab =
		"new kind of the dunes and the desert tombs (UKLAD-POTWOROW, 60-70): a slow armoured beetle beside the scorpion and the mummy, the tombs' existing parts"
	add("Monsters:byId.tombScarab.*", scarab)
	add("LootTables:byId.tombScarab.*", scarab)
	add(
		"Areas/ashen:areas[ashen_warcamp].lv[*",
		"48-56 -> 46-56: a second hunting ground on 46-47 now that the oasis is a seat of the flats"
	)
	add(
		"Monsters:byId.fireImp.*",
		"EXP +2 %: the armoured scarab lowered the Wastes' average HP per EXP, the caster stays within 1.25 of it"
	)
	local wraith =
		"new kind of the Ice Watch (UKLAD-POTWOROW, 85-100): the keep's warden beside the frozen knights, warded against magic, the ground's existing parts"
	add("Monsters:byId.iceWraith.*", wraith)
	add("LootTables:byId.iceWraith.*", wraith)
	for _, id in { "forestWraith", "specter", "necromancer", "marshWitch" } do
		add(
			`Monsters:byId.{id}.*`,
			"EXP +2 %: the armoured gargoyle lowered the Duskwood's average HP per EXP, the casters stay within 1.25 of it"
		)
	end
	add(
		"HuntPacks:*",
		"one or two packs more on Bear Hollow, Ruins, Crossroads, Witch Marsh (4 packs of 4), Blood Cliffs, Crab Cove and the Wreck: with the 60 s respawn three players found 27-53% of the monsters alive (tools/spawn_sim.luau), now 38-55%"
	)
	add(
		"Packs/frostpeak:*",
		"one pack more on Harpy Rocks, the Lake, Ice Watch and Wyrm Spire (three players found 40-48% of the monsters alive, now 43-50%, tools/spawn_sim.luau)"
	)
	add(
		"PartyGrounds:*",
		"new module (owner: grounds for 2-4 players with roles): groups of 5-6 of a healer, two defenders and shooters; the heal, 20% of an ally's HP every 14.5 s at most, is under a tenth of the damage of two players of the level, so it never makes a group unkillable; 15 minutes to clear the courtyards (8 groups take two players of the level ~8, one 8 levels above ~9)"
	)
	add(
		"AreaProfiles:PARTY.*",
		"new record (owner: x2 HP, own drop for everyone, rarer items, more EXP together): x1.6 EXP is the kills' time at x2 HP (kindReward gives x1.68), so 2-4 players gain more than on an ordinary ground and one of the level does not; everyone rolls its own drop, hence chance and materials x0.4 and gold x0.8 (per player-hour near an ordinary ground for two, below a gold ground's x1.5 for four), the top rarity x2.5"
	)
	add(
		"Wilds:*",
		"new table (owner 2026-12-25: monsters on every side and on most of the land, except where people live and trade): loose herds of 2-3 round the city, over Mill Vale and the coast, one per 90-140 studs square of free land, levels rising away from the gates (1-16, the coast 10-20), the hunting grounds' 60 s respawn; at most 70 within 300 studs"
	)
	add(
		"Areas/meadows:areas[meadows_banditroad]*",
		"the ground moved to its own land (Zbójecki Kanion, Data/Lands/banditlands): bandits and kobolds 10-15 instead of 9-14, the step between the Old Forest and the goblins"
	)
	local bigger = "bigger Meadows (owner 2026-12-25: fewer and larger grounds round the whole city): "
	add(
		"Areas/meadows:areas[meadows_toadmire].lv[*",
		bigger .. "the toads' level, 4-8 (5-8 from 2026-12-25 to 12-29: the levels rise along the road from each gate)"
	)
	add(
		"Areas/meadows:areas[meadows_oldforest].lv[*",
		bigger .. "8-12, with the old crow field's room; 2026-12-29: 6-10, it lies before the diggings on the road"
	)
	local rising =
		"the Meadows' levels rise along the road from each gate (owner 2026-12-29: the ranges were oddly spread): "
	add("Areas/meadows:areas[meadows_diggings].lv[*", rising .. "11-15 -> 10-14, between the oakwood and the goblins")
	add("Areas/meadows:lairs[meadows_poacherspen].lv[*", rising .. "9-11 -> 8-10, within the oakwood's 6-10")
	add("Areas/meadows:areas[meadows_wolfhills]*", bigger .. "moved to Mill Vale (Data/Lands/millvale), 3-7 -> 4-8")
	add("Areas/meadows:areas[meadows_crowfield]*", bigger .. "moved to Mill Vale (Data/Lands/millvale), 8-12 -> 7-11")
	local dusk = "bigger Duskwood (owner 2026-12-25: fewer and larger grounds, docs/zespol/swiat/UKLAD-POTWOROW.md): "
	add(
		"Areas/duskwood:areas[duskwood_crossroads]*",
		dusk .. "the crossroads (30-36) joined the cultists' ground (29-37), the same monsters"
	)
	add(
		"Areas/duskwood:areas[duskwood_werethicket].lv[*",
		dusk .. "20-25 -> 20-27, with the gorge the black bears left (21-27)"
	)
	add(
		"Areas/duskwood:areas[duskwood_swamp].lv[*",
		dusk .. "32-40 -> 32-44, over the cliffs' southern half; its witches are 36-44"
	)
	for _, id in { "bearhollow", "bloodcliffs" } do
		add(
			`Areas/duskwood:areas[duskwood_{id}]*`,
			dusk .. "moved to the new land in the west (Data/Lands/oldwood): the bears 21-29, the bats 38-45"
		)
	end
	add(
		"Areas/duskwood:lairs[duskwood_gallowsknoll]*",
		dusk .. "the bats' hideout went with their cliffs to the new land (Data/Lands/oldwood)"
	)
	add("Quests/Main:byId.lostHunters.objectives[1].*", dusk .. "the lost hunters' camp stands in the bears' new gorge")
	add(
		"HuntPacks:*",
		"bigger regions (owner 2026-12-25): packs by the grounds' new room (Duskwood: the same monsters a stud as before; the Wastes' two on their land: 5 of 4-6 and 6 of 5-8 for the square's home packs and patrols)"
	)
	local ember = "bigger Wastes (owner 2026-12-25: fewer and larger grounds): "
	add(
		"Areas/ashen:areas[ashen_ashroad]*",
		ember .. "moved to the new land in the east (Data/Lands/emberlands), 61-69 as before"
	)
	add(
		"Areas/ashen:areas[ashen_tombs]*",
		ember .. "moved to the new land in the east (Data/Lands/emberlands), 66-70 -> 63-70 over its whole south"
	)
	add(
		"Areas/ashen:lairs[ashen_sunkengrave]*",
		ember .. "the sunken grave went with the desert tombs to the new land (Data/Lands/emberlands)"
	)
	local ash =
		"bigger Ashen Wastes (owner 2026-12-25: fewer and larger grounds, docs/zespol/swiat/UKLAD-POTWOROW.md): "
	add("Areas/ashen:areas[ashen_oasis]*", ash .. "the oasis (46-52) joined the Flats (45-52), the same monsters")
	add("Areas/ashen:areas[ashen_burntruins]*", ash .. "the ruins (55-61) joined the Golem Fields (52-61)")
	add("Areas/ashen:areas[ashen_flats].lv[*", ash .. "45-50 -> 45-52, with the oasis")
	add("Areas/ashen:areas[ashen_golemfields].lv[*", ash .. "52-60 -> 52-61, with the ruins")
	add("Areas/ashen:areas[ashen_crags].lv[*", ash .. "58-66 -> 58-67, over the old royal road")
	for _, id in { "flats", "warcamp", "golemfields", "dunes", "crags" } do
		add(`Areas/ashen:areas[ashen_{id}].packs*`, ash .. "packs by the grounds' new room: the same monsters a stud")
	end
	add("Areas/meadows:areas[meadows_bearridge].lv[*", bigger .. "16-20 -> 15-20, over the old bandit road's room")
	local frost =
		"bigger Frost Peaks (owner 2026-12-25: fewer and larger grounds, docs/zespol/swiat/UKLAD-POTWOROW.md): "
	add("Areas/frostpeak:areas[frostpeak_valley].lv[*", frost .. "70-75 -> 70-76, the whole west of the square")
	add("Areas/frostpeak:areas[frostpeak_pass].lv[*", frost .. "78-86 -> 78-89, with the tundra (82-89) taken in")
	add("Areas/frostpeak:areas[frostpeak_lake].lv[*", frost .. "82-90 -> 82-92, the whole south of the square")
	add("Areas/frostpeak:areas[frostpeak_icewatch].lv[*", frost .. "88-100 -> 85-100, with the temple (85-95) taken in")
	for _, id in { "tundra", "temple" } do
		add(`Areas/frostpeak:areas[frostpeak_{id}]*`, frost .. "joined its larger neighbour, the same monsters")
	end
	for _, id in { "slopes", "harpyrocks" } do
		add(
			`Areas/frostpeak:areas[frostpeak_{id}]*`,
			frost .. "moved to the new land in the west (Data/Lands/rimewilds)"
		)
	end
	add(
		"Areas/duskwood:areas[duskwood_thicketedge]*",
		"new ground (owner 2026-12-29: the ranges were oddly spread; he said yes to the plan): the first one on the road from the city is 20-25 now, over the west half the Heart (26-33) had"
	)
	add(
		"WayDangers:*",
		"2026-12-29: Szlak Olbrzymów is the main way into the Frost Peaks from 70 (a shortcut at 75 before): threes at 70-74 and one Elite instead of fours and fives at 76-82, two Elites and a second rockfall"
	)
	add(
		"Config:Tunnels*",
		"2026-12-29: the smugglers' path opens at 32 (20 before), like the swamp it comes out in: ghouls and serpents 33-36, Elites 35-36"
	)
	add("Packs/frostpeak:*", frost .. "packs by the grounds' new room: the same monsters a stud as before")
end

return M
