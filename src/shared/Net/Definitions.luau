--!strict
-- Every remote in the game. Add new remotes here only; Net creates the instances on the server.
--
-- kind: "event" (RemoteEvent) | "function" (RemoteFunction, client -> server only)
-- dir:  "c2s" client -> server, "s2c" server -> client, "both"
-- rate: allowed calls per second per player (c2s only; burst = 2x rate)
-- burst: (c2s) calls allowed at once before `rate` applies, instead of 2x rate (moving many items one by one)
-- args: argument spec checked by Net before the handler runs (c2s only), see Net.Check
-- toggle: (functions) W28 a switch: the client sends one call of it per Logic/RequestGuard.TOGGLE_WINDOW at most
-- repeatable: (functions) W28 the same call twice in a row is meant (casts, buying one by one): the client does not
--   answer a repeat from the last call's results (Logic/RequestGuard "reuse")

export type Definition = {
	kind: "event" | "function",
	dir: "c2s" | "s2c" | "both",
	rate: number?,
	burst: number?,
	args: { string }?,
	toggle: boolean?,
	repeatable: boolean?,
}

local Definitions: { [string]: Definition } = {
	-- State replication (server -> owner)
	StateSnapshot = { kind = "event", dir = "s2c" },
	StateDiff = { kind = "event", dir = "s2c" },
	RequestSnapshot = { kind = "event", dir = "c2s", rate = 0.5, args = {} },

	-- Notifications
	Toast = { kind = "event", dir = "s2c" }, -- (key, args?, kind?)
	SystemMessage = { kind = "event", dir = "s2c" }, -- (key, args?) shown in the chat system channel

	-- Character selection
	CheckName = { kind = "function", dir = "c2s", rate = 1, args = { "string" } },
	-- (slot, classId, name, face?, skin?, hair?), S132 look; W10: (..., hairColor?, brows?, beard?, build?, paint?,
	-- paintColor?); owner 2026-12-07: (..., body?) the body editor's code (Logic/CharacterLook.bodyValid), (..., detail?)
	-- the head detail; owner 2026-12-08: (..., eyes?) the eye colour; owner 2026-12-25: (..., sex?) "f" = a
	-- woman; the look in Logic/CharacterLook.WIRE order;
	-- owner 2026-12-24: (..., outfit?) the class's starting outfit (Data/StarterOutfits id), nil keeps what it wears
	CreateCharacter = {
		kind = "function",
		dir = "c2s",
		rate = 0.5,
		args = {
			"integer",
			"string",
			"string",
			"string?",
			"string?",
			"string?",
			"string?",
			"string?",
			"string?",
			"string?",
			"string?",
			"string?",
			"string?",
			"string?",
			"string?",
			"string?",
			"string?",
		},
	},
	DeleteCharacter = { kind = "function", dir = "c2s", rate = 0.5, args = { "integer", "string" } },
	PlayCharacter = { kind = "function", dir = "c2s", rate = 0.5, args = { "integer" } },
	SwitchCharacter = { kind = "function", dir = "c2s", rate = 0.5, args = {} },
	-- start-R02 kreator: a rolled free name for the creator (P4); the creator's "Mój awatar" preview: the server builds
	-- the player's own Roblox avatar figure (P6, Players:CreateHumanoidModelFromDescription is server-only)
	SuggestName = { kind = "function", dir = "c2s", rate = 1, burst = 3, args = {} },
	AvatarPreview = { kind = "function", dir = "c2s", rate = 0.2, burst = 2, args = {} },
	-- Safe placement (Placement): the server holds the character anchored at a spawn / teleport target until the
	-- client has the ground under it streamed in. (token, target position) / (token)
	GroundCheck = { kind = "event", dir = "s2c" },
	GroundReady = { kind = "event", dir = "c2s", rate = 4, args = { "integer" } },

	-- Settings
	SetLanguage = { kind = "event", dir = "c2s", rate = 1, args = { "string" } },
	SetSetting = { kind = "event", dir = "c2s", rate = 2, args = { "string", "any" } }, -- (name, value), whitelisted
	RedeemCode = { kind = "function", dir = "c2s", rate = 0.5, args = { "string" } }, -- (code), S17
	ClaimLoginReward = { kind = "function", dir = "c2s", rate = 0.5, args = {} }, -- S100: () -> (ok, errKey?, result?)
	SetKeybind = { kind = "function", dir = "c2s", rate = 4, args = { "string", "string?" } }, -- (action | "*", key?), S17
	-- audit R01 (ustawienia P6): (tab id of Data/SettingsTabs) puts that tab's settings back to their defaults
	ResetSettings = { kind = "function", dir = "c2s", rate = 1, args = { "string" } },

	-- Stats and progression
	AllocateStats = { kind = "function", dir = "c2s", rate = 2, args = { "table", "integer?" }, repeatable = true }, -- ({ str, dex, int, vit }, buildSlot?)
	-- audyt postac-okno P4 (2026-12-15): stat points by the direction's plan on level-up (true / false: the choice)
	SetAutoStats = { kind = "event", dir = "c2s", rate = 2, args = { "boolean" } },
	LevelUp = { kind = "event", dir = "s2c" }, -- (player, newLevel, statPoints, pathPoints, fromLevel, skillPoints) to nearby players; S59 adds fromLevel, S137 skillPoints

	-- Combat
	-- (entityId or nil to clear, attack: false keeps the target but stops the auto-attack; S18)
	SetTarget = { kind = "event", dir = "c2s", rate = 12, args = { "string?", "boolean?" } },
	SetSprint = { kind = "event", dir = "c2s", rate = 10, args = { "boolean" } }, -- S18
	SetMounted = { kind = "function", dir = "c2s", rate = 4, args = { "boolean" }, toggle = true }, -- S96: (true = mount, false = dismount) -> (ok, errKey?)
	MountUpgrade = { kind = "function", dir = "c2s", rate = 2, args = { "string" } }, -- (mount id) at the stablemaster, S97
	MountSetActive = { kind = "function", dir = "c2s", rate = 2, args = { "string" } }, -- (mount id), S97
	MountFeed = { kind = "function", dir = "c2s", rate = 2, args = { "string" } }, -- (mount id) oats for gold, 2026-12-15
	-- S20: quick sell (npcId, max rarity 1..2), item lock (backpack index); the sold items land in the buyback as one batch (shop audit)
	SellAll = { kind = "function", dir = "c2s", rate = 2, args = { "string", "integer" } },
	ToggleLock = { kind = "function", dir = "c2s", rate = 6, args = { "integer" } },
	AdminClient = { kind = "event", dir = "s2c" }, -- (action, arg?) client-side admin helpers: "mapcache", "perf" (S20), "town" (S21), "portalpick", "anim" (S22), "nav", "navdebug" (S25)
	AdminRun = { kind = "function", dir = "c2s", rate = 6, args = { "string", "table" } }, -- (command, args) dev panel, admins only (S23)
	MobViz = { kind = "event", dir = "s2c" }, -- ("show", {target, variant, anim}) | ("clear") | ("stats"): admin look preview (S24)
	AttackRejected = { kind = "event", dir = "s2c" }, -- (reason locale key), at most one per 2 s (S18)
	SetTitle = { kind = "function", dir = "c2s", rate = 2, args = { "string?" } }, -- (titleId or nil = no title), S16; S59 stores Data/Titles.NONE
	CombatFx = { kind = "event", dir = "s2c" }, -- batched { k = "dmg" | "heal" | "atk" | "tele" | "teleCancel" | "blow" | "reward", ... }

	-- Items (S04). Functions answer (ok, errorKey?).
	MoveItem = { kind = "function", dir = "c2s", rate = 10, args = { "integer", "integer" } }, -- (from, to)
	SplitStack = { kind = "function", dir = "c2s", rate = 4, args = { "integer", "integer" }, repeatable = true }, -- (from, amount)
	SortInventory = { kind = "function", dir = "c2s", rate = 1, args = {}, toggle = true },
	DestroyItem = { kind = "function", dir = "c2s", rate = 4, args = { "integer" } },
	UseItem = { kind = "function", dir = "c2s", rate = 6, args = { "integer" } },
	EquipItem = { kind = "function", dir = "c2s", rate = 6, args = { "integer", "string?" } }, -- (index, slot?)
	UnequipItem = { kind = "function", dir = "c2s", rate = 6, args = { "string", "integer?" } }, -- (slot, index?)
	SwapRings = { kind = "function", dir = "c2s", rate = 4, args = {}, toggle = true }, -- S29: ring1 <-> ring2
	SetPotionSlot = { kind = "function", dir = "c2s", rate = 4, args = { "string", "string?" } }, -- (hp|mana|energy, itemId?)
	UsePotion = { kind = "function", dir = "c2s", rate = 6, args = { "string" }, repeatable = true },
	PickupLoot = { kind = "function", dir = "c2s", rate = 10, args = { "string" } },
	LootSpawn = { kind = "event", dir = "s2c" }, -- (bag) to the owner; after the reservation to players near it
	LootUpdate = { kind = "event", dir = "s2c" }, -- (bagId, items)
	LootRemove = { kind = "event", dir = "s2c" }, -- (bagId)
	LootPicked = { kind = "event", dir = "s2c" }, -- (items) what went into the backpack (legendary reveal)
	Announce = { kind = "event", dir = "s2c" }, -- (key, args) banner + system chat for everyone

	-- Skills (S05)
	SetHotbar = { kind = "function", dir = "c2s", rate = 10, args = { "integer", "string?" } }, -- (slot 1..8, skillId?) the active pool's bar
	PutOnBar = { kind = "function", dir = "c2s", rate = 6, args = { "string", "integer?" } }, -- (skillId, slot 1..8?) S56
	AckRework = { kind = "event", dir = "c2s", rate = 0.5, args = {} }, -- S56: the rework notice was seen
	-- Skill points and weapon pools (S137, DESIGN-18 §11; PathService); every handler returns (ok, errKey?)
	AllocateSkills = { kind = "function", dir = "c2s", rate = 2, args = { "string", "table" }, repeatable = true }, -- (poolId, { [skillId] = +n })
	RefundSkillRank = { kind = "function", dir = "c2s", rate = 4, args = { "string", "string" }, repeatable = true }, -- (poolId, skillId)
	ResetSkills = { kind = "function", dir = "c2s", rate = 0.5, args = {} }, -- S138: the full reset (ranks and nodes; scroll)
	SetPoolBar = { kind = "function", dir = "c2s", rate = 10, args = { "string", "integer", "string?" } }, -- (poolId, slot 1..8, skillId?)
	-- Class paths (S57, PathService; S138: directions, no main path); every handler returns (ok, errKey?)
	BuyNode = { kind = "function", dir = "c2s", rate = 8, args = { "string" } }, -- (nodeId)
	RefundNode = { kind = "function", dir = "c2s", rate = 8, args = { "string" } }, -- (nodeId)
	ResetPaths = { kind = "function", dir = "c2s", rate = 0.5, args = {} }, -- refund every node (S138: gold from L20)
	ChooseBranch = { kind = "function", dir = "c2s", rate = 2, args = { "string", "string" } }, -- drzewka 2.0: (directionId, branchId), layout.branchPick "explicit"
	ChooseBreakpoint = { kind = "function", dir = "c2s", rate = 2, args = { "string", "integer", "string" } }, -- (skillId, 5|10, "a"|"b")
	SwitchBuildSet = { kind = "function", dir = "c2s", rate = 1, args = {}, toggle = true }, -- S58: build set 1 <-> 2 (ROZWOJ 2.9)
	CopyBuildSet = { kind = "function", dir = "c2s", rate = 1, args = {} }, -- S58: copy the active set onto the other one
	CastSkill = { kind = "function", dir = "c2s", rate = 8, args = { "string", "string?", "any?" }, repeatable = true }, -- (skillId, targetId?, aim: Vector3?)
	RerollDice = { kind = "function", dir = "c2s", rate = 2, args = {} }, -- Kaplan A I1 (Die in Hand): reroll my die face once
	SpendPurse = { kind = "function", dir = "c2s", rate = 1, args = {} }, -- Kapłan A K (Purse): every kept coin into one Gold Rush Fever
	SetDiceFace = { kind = "function", dir = "c2s", rate = 2, args = { "string" } }, -- Kaplan A I1 (Loaded Dice): face name, "" = none
	EndBeam = { kind = "event", dir = "c2s", rate = 6, args = {} }, -- Kapłan A (pakiet B, Zenith): the held beam's key was let go
	SkillFx = { kind = "event", dir = "s2c" }, -- skill visuals for players nearby

	-- City (S06). All validate the distance to the NPC on the server.
	Buy = { kind = "function", dir = "c2s", rate = 6, args = { "string", "string", "integer" }, repeatable = true }, -- (npcId, itemId, n)
	BuySet = { kind = "function", dir = "c2s", rate = 1, args = { "string", "table" } }, -- (npcId, { entry key }) class vendor's "Buy upgrades", all or nothing
	Sell = { kind = "function", dir = "c2s", rate = 8, args = { "string", "table" } }, -- (npcId, { index }); S134f: 4 → 8
	-- shop audit 2026-12-15: (npcId, sold item uid); "Sell junk" sells through Sell (SellAll: the backpack's quick sale)
	Buyback = { kind = "function", dir = "c2s", rate = 4, args = { "string", "string" } },
	Refund = { kind = "function", dir = "c2s", rate = 4, args = { "string", "string" } }, -- (npcId, purchase uid), 5 min
	HealMe = { kind = "function", dir = "c2s", rate = 2, args = { "string" } },
	ResetLevelExp = { kind = "function", dir = "c2s", rate = 1, args = { "string" } }, -- owner 2026-12-08: (npcId) the Monk of Oblivion
	BuyExpFreeze = { kind = "function", dir = "c2s", rate = 1, args = { "string", "string" } }, -- owner 2026-12-11: (npcId, option id) the monk's timed EXP freeze
	UnfreezeExp = { kind = "function", dir = "c2s", rate = 1, args = { "string" } }, -- owner 2026-12-11: (npcId) end the freeze early (free)
	BuyBackpack = { kind = "function", dir = "c2s", rate = 2, args = { "string", "string" } }, -- (npcId, itemId)
	-- audyt-plecak2: the third argument moves only part of a stack (nil = all of it)
	DepositItem = { kind = "function", dir = "c2s", rate = 10, args = { "integer", "integer?", "integer?" } }, -- (inv index, vault index?, amount?)
	WithdrawItem = { kind = "function", dir = "c2s", rate = 10, args = { "integer", "integer?", "integer?" } }, -- (vault index, inv index?, amount?)
	MoveDeposit = { kind = "function", dir = "c2s", rate = 10, args = { "integer", "integer" } },
	SortDeposit = { kind = "function", dir = "c2s", rate = 1, args = {}, toggle = true },
	Craft = { kind = "function", dir = "c2s", rate = 4, args = { "string" }, repeatable = true }, -- (recipeId)
	UpgradeItem = {
		kind = "function",
		dir = "c2s",
		rate = 3,
		args = { "string", "string", "boolean" },
		repeatable = true,
	}, -- ("inv"|"eq", key, protect)
	Dismantle = { kind = "function", dir = "c2s", rate = 3, args = { "table" } }, -- ({ index })
	DismantleAll = { kind = "function", dir = "c2s", rate = 1, args = { "integer" } }, -- (max rarity)
	UnbindItem = { kind = "function", dir = "c2s", rate = 2, args = { "string", "string" } }, -- ("inv"|"eq", key)
	-- S134j: ("inv"|"eq", key, line index, expected stat of that line) -> (ok, err, { index, old, new, n }); S160k: the
	-- stone is always taken (no "use stone" flag)
	RerollBonus = {
		kind = "function",
		dir = "c2s",
		rate = 2,
		args = { "string", "string", "integer", "string" },
	},
	-- S160k: ("inv"|"eq", key, effect index in fx, expected effect id) -> (ok, err, { index, old, new })
	RerollEffect = {
		kind = "function",
		dir = "c2s",
		rate = 2,
		args = { "string", "string", "integer", "string" },
	},
	-- S156: ("inv"|"eq", key, the item's line signature Reroll.signature) -> (ok, err, { changes, n })
	RerollAll = { kind = "function", dir = "c2s", rate = 2, args = { "string", "string", "string" }, repeatable = true },

	-- Alchemy, blessings, gathering, fishing, stones (S07)
	-- (npcId, recipeId, size?) ALCH-1: size = 1 | 3 | 5 (Data/Recipes.ORDER_SIZES), the recipe's own alchemist only
	StartRecipe = {
		kind = "function",
		dir = "c2s",
		rate = 3,
		args = { "string", "string", "integer?" },
		repeatable = true,
	},
	CollectAlchemy = { kind = "function", dir = "c2s", rate = 3, args = { "string" } }, -- (npcId) -> collected count
	-- alchemia: kociol (2026-12-15): the Cauldron of Experiments (ExperimentService). BrewExperiment({ itemId x2-3 }) and
	-- BrewKnown(recipeId) -> (ok, err, { id?, found, first, seconds }); the result shows after Experiments.BREW_SECONDS
	BrewExperiment = { kind = "function", dir = "c2s", rate = 1, args = { "table" } },
	BrewKnown = { kind = "function", dir = "c2s", rate = 1, args = { "string" } },
	UseBlessing = { kind = "function", dir = "c2s", rate = 2, args = { "integer" } }, -- (inv index), replaces active
	StartGather = { kind = "function", dir = "c2s", rate = 3, args = { "string" } }, -- (node uid) -> (ok, err, seconds)
	CancelGather = { kind = "event", dir = "c2s", rate = 4, args = {} },
	StartFishing = { kind = "function", dir = "c2s", rate = 1, args = { "string", "any?" } }, -- (node uid, aim: Vector3?) -> (ok, err, sessionId); owner 2026-12-10: the bobber lands at `aim` when it is water near the spot
	StowRod = { kind = "event", dir = "c2s", rate = 2, args = {} }, -- owner 2026-12-10: the rod back into the backpack (an attack starts)
	FishingBite = { kind = "event", dir = "s2c" }, -- (sessionId, { zone, speed, hits, timeLimit })
	FishingResult = { kind = "function", dir = "c2s", rate = 2, args = { "string", "integer" } }, -- (sessionId, hits)
	-- owner 2026-12-15 (Master Angler, AnglerService): (npcId, rod id) buy a rod / upgrade a rod one level (-> ok, err, plus)
	AnglerBuy = { kind = "function", dir = "c2s", rate = 3, args = { "string", "string" } },
	AnglerUpgrade = { kind = "function", dir = "c2s", rate = 3, args = { "string", "string" } },
	-- owner 2026-12-16 (lowienie-R02): the orders board: (npc id) today's orders; (npc id, order index) hand in / swap
	AnglerOrders = { kind = "function", dir = "c2s", rate = 2, args = { "string" } },
	AnglerOrderHandIn = { kind = "function", dir = "c2s", rate = 3, args = { "string", "integer" } },
	AnglerOrderSwap = { kind = "function", dir = "c2s", rate = 2, args = { "string", "integer" } },
	CancelFishing = { kind = "event", dir = "c2s", rate = 2, args = {} },
	UsePortal = { kind = "function", dir = "c2s", rate = 1, args = { "string" } }, -- (portal id) S22; 2026-12-17 no area
	UseCaveShortcut = { kind = "function", dir = "c2s", rate = 1, args = {} }, -- audit 2026-12-15: the rope back in a cave
	MapTransition = { kind = "event", dir = "s2c" }, -- (mapId, reason?) shows the loading screen, (nil) hides it
	-- Own map marks (S25): (map, x, z, icon id) map-relative studs / (index); answer (ok, errorKey?)
	MapMarkAdd = { kind = "function", dir = "c2s", rate = 2, args = { "string", "number", "number", "string" } },
	MapMarkRemove = { kind = "function", dir = "c2s", rate = 4, args = { "integer" } },
	-- (inv index, map id or dungeon region, place id?) S22; owner 2026-12-09: a place on the map (Logic/StonePlaces)
	UseMapStone = { kind = "function", dir = "c2s", rate = 1, args = { "integer", "string", "string?" } },
	-- open world S2 (WagonService, Data/Outposts): (destination outpost id) a wagon ride from the outpost the player
	-- stands at; the server checks the place, both ends open, the gold, combat and PvP, then fades 3 s and teleports
	WagonRide = { kind = "function", dir = "c2s", rate = 1, args = { "string" } },

	-- Parties and dungeons (S09)
	PartyInvite = { kind = "function", dir = "c2s", rate = 1, args = { "string" } }, -- (character or player name)
	PartyInviteUser = { kind = "function", dir = "c2s", rate = 1, args = { "integer" } }, -- (userId)
	PartyInvited = { kind = "event", dir = "s2c" }, -- (fromName, seconds)
	PartyRespond = { kind = "function", dir = "c2s", rate = 2, args = { "boolean" } },
	PartyLeave = { kind = "function", dir = "c2s", rate = 1, args = {}, toggle = true },
	PartyKick = { kind = "function", dir = "c2s", rate = 2, args = { "integer" } },
	PartyPromote = { kind = "function", dir = "c2s", rate = 2, args = { "integer" } },
	DungeonInfo = { kind = "function", dir = "c2s", rate = 2, args = { "string" } }, -- (region) -> info
	EnterDungeon = { kind = "function", dir = "c2s", rate = 1, args = { "string" } }, -- (region)
	BossAnnounce = { kind = "event", dir = "s2c" }, -- (key, args) big centred message (boss fights, duels)
	-- 2026-12-13: the boss's arrival scene in its chamber (region, arena centre: Vector3, spawnAt: server time the boss
	-- rises, first: boolean = the character's first fight with this boss, lochy R01); Controllers/BossIntroController
	BossIntro = { kind = "event", dir = "s2c" },
	-- audit lochy 2026-12-15: a fighter drives the Thorn of Vael into the fallen Vaelgrath (the prompt on the boss while
	-- its model attribute FinisherUntil is ahead; Controllers/BossArenaController)
	BossFinisher = { kind = "event", dir = "c2s", rate = 2, args = {} },
	-- lochy-R01: the note line under the boss bar (key, args?): a threat's hint (Data/Bosses.school) for a fighter who
	-- never beat the boss, or a story line (the queen's name)
	BossHint = { kind = "event", dir = "s2c" },
	-- lochy-R01 (Morvane "the queen's name"): speak the name while the boss falters -> ok
	BossSpeakName = { kind = "function", dir = "c2s", rate = 1, args = {} },
	-- S134f: the ready check at the dungeon gate (the asked member's answer: true = ready) -> (ok, errKey?)
	DungeonReady = { kind = "function", dir = "c2s", rate = 2, args = { "boolean" }, toggle = true },
	-- audit lochy-R01 P5: "Notify me" at a taken gate (region, true = join the queue, false = leave it) -> (ok, errKey?)
	DungeonQueue = { kind = "function", dir = "c2s", rate = 2, args = { "string", "boolean" } },
	-- audit lochy-R01 P2: "Leave now" during the exit countdown after a win -> (ok, errKey?)
	LeaveDungeon = { kind = "function", dir = "c2s", rate = 1, args = {} },
	-- S134f: after a boss / Elite II / Invasion fight, the party's table (FightLogService) { kind, key, nameKey,
	-- outcome, time, rows, deaths, dodged, aimed, drop? }
	FightSummary = { kind = "event", dir = "s2c" },
	-- S149b: the world boss reward card ({ boss, exp?, gold?, items? = { { id, r, up?, n? } }, reason?, level? }): the
	-- winner's loot, or the reason he got none ("level" | "share" | "claimed"); the client checks every field
	WorldBossReward = { kind = "event", dir = "s2c" },
	-- audit lochy R01 P1: "Join the fight" -> (ok, key?): ok with a key = stay (this server holds the most), ok alone =
	-- the teleport to the fullest world server started (WorldBossService)
	WorldBossJoin = { kind = "function", dir = "c2s", rate = 0.5, args = {} },
	-- Kronika (powroty/kronika): a deed ({ id, rank, glory, reward = { title?, cosmetic? } }), a Glory milestone
	-- ({ milestone, reward }), the quiet catch-up on entering ({ backfill = n, glory, rewards }) or a bestiary tier
	-- ({ bestiary, tier, points }); AchievementController shows the toast (or a system chat line with the setting off)
	AchievementDone = { kind = "event", dir = "s2c" },
	-- S134f: the party finder board (PartyFinderService): (kind, target, minLevel, maxLevel, { classId }) -> (ok, errKey?)
	FinderPost = {
		kind = "function",
		dir = "c2s",
		rate = 1,
		args = { "string", "string", "integer", "integer", "table", "boolean", "boolean" }, -- + manual, auto (2026-12-15)
	},
	FinderCancel = { kind = "function", dir = "c2s", rate = 2, args = {}, toggle = true },
	FinderJoin = { kind = "function", dir = "c2s", rate = 2, args = { "integer" } }, -- (listing id) -> (ok, errKey?)
	FinderWatch = { kind = "event", dir = "c2s", rate = 2, args = { "boolean" } }, -- the board is open (state `finder`)
	-- audit 2026-12-15 (party finder): the leader's answer to a join request (requestId, accept) -> (ok, errKey?); the
	-- request (requestId, name, classId, level, seconds); a new member from the board (userId, name, classId, level);
	-- a new listing matching the player ({ id, name, nameKey, kind, min, max, far }: the chat line and the "!")
	FinderAnswer = { kind = "function", dir = "c2s", rate = 2, args = { "integer", "boolean" } },
	FinderRequest = { kind = "event", dir = "s2c" },
	FinderJoined = { kind = "event", dir = "s2c" },
	FinderNotice = { kind = "event", dir = "s2c" },

	-- Quests (S11)
	-- (npcId, questId) the right answer of a quest talk step (Logic/QuestTalk) counts its talk / deliver objective
	QuestTalk = { kind = "function", dir = "c2s", rate = 4, args = { "string", "string" } },
	QuestAccept = { kind = "function", dir = "c2s", rate = 2, args = { "string" } }, -- (npcId)
	-- Q-fundament (Logic/QuestFocus, character.quests.focus): lead the world guide to one quest (key, "main" = the
	-- story): (key) -> (ok, errKey?)
	QuestLead = { kind = "function", dir = "c2s", rate = 4, args = { "string" } },
	-- owner 2026-12-27: (key, hide) take a quest off the tracker or put it back (it stays under way) -> (ok, errKey?)
	QuestHide = { kind = "function", dir = "c2s", rate = 4, args = { "string", "boolean" } },
	-- (npcId, choiceIndex?) Q-nagrody: the index of the chosen reward item of a story quest with reward.choice
	QuestTurnIn = { kind = "function", dir = "c2s", rate = 2, args = { "string", "integer?" } },
	-- (contract index) powroty: a done contract the backpack had no room for, paid anywhere (done ones pay at once)
	DailyClaim = { kind = "function", dir = "c2s", rate = 2, args = { "integer" } },
	-- powroty 2026-12-15: the Daily / weekly chest (once Daily.PER_DAY / Weekly.PER_WEEK are paid, anywhere) and one
	-- free swap of an open weekly contract a week (contract index)
	DailyChest = { kind = "function", dir = "c2s", rate = 2, args = {} },
	WeeklyChest = { kind = "function", dir = "c2s", rate = 2, args = {} },
	WeeklyReroll = { kind = "function", dir = "c2s", rate = 2, args = { "integer" } },
	-- S159: one free reroll of an open daily contract a day (contract index)
	DailyReroll = { kind = "function", dir = "c2s", rate = 2, args = { "integer" } },
	-- S98: weekly contracts and the week's boss contract (powroty: paid at once; these pay one the backpack had no room
	-- for, anywhere)
	WeeklyClaim = { kind = "function", dir = "c2s", rate = 2, args = { "integer" } }, -- (weekly contract index)
	BossContractClaim = { kind = "function", dir = "c2s", rate = 2, args = {} }, -- () the week's boss contract
	-- (titleKey, args?, reward?) big message + sound; Q-nagrody: `reward` = Logic/StoryRewards.Summary (the reward
	-- banner of a hand-in outside the conversation window)
	QuestCompleted = { kind = "event", dir = "s2c" },
	-- Q-nagrody: (Logic/StoryRewards.Card) the chapter card after the hand-in that ends a story chapter
	ChapterDone = { kind = "event", dir = "s2c" },
	-- S101b: (questId, choiceId) the player's answer on a quest page (Logic/Dialogue.canSay, quests.said)
	QuestSay = { kind = "function", dir = "c2s", rate = 4, args = { "string", "string" } },
	-- S102: (sceneId) the client finished or skipped a queued story cutscene
	CutsceneDone = { kind = "function", dir = "c2s", rate = 4, args = { "string" } },
	-- start-R02: ("arrival" | "frostOmen") the client played or skipped an intro moment (IntroService); (kind, arg?) the
	-- server's first kill ("firstKill", position), first skill ("firstSkill", skillId) and the omen's turn ("frostOmen")
	IntroSeen = { kind = "function", dir = "c2s", rate = 2, args = { "string" } },
	IntroMoment = { kind = "event", dir = "s2c" },
	-- Hunting contracts (S99): (npcId) the contract board or the scout of the contract's region. S134k: also the
	-- Huntmaster; ContractAccept takes every contract that NPC gives (-> ok, err, count), ContractTurnIn hands in every
	-- finished one it takes (-> ok, err, sums); (npcId, level) one contract; (level) drops an active one
	ContractAccept = { kind = "function", dir = "c2s", rate = 2, args = { "string" } },
	ContractTurnIn = { kind = "function", dir = "c2s", rate = 2, args = { "string" } },
	ContractAcceptOne = { kind = "function", dir = "c2s", rate = 4, args = { "string", "integer" } },
	ContractAbandon = { kind = "function", dir = "c2s", rate = 4, args = { "integer" } },
	-- S160k: (stone item id of Data/PortalShop, "gold" | "perm", amount of a purchase by the piece) at the Portal
	-- Master: by the piece for gold, everlasting for Dragon Shards (Logic/PortalShop; shop audit 2026-12-15 P4)
	PortalShopBuy = {
		kind = "function",
		dir = "c2s",
		rate = 3,
		args = { "string", "string", "integer" },
		repeatable = true,
	},
	-- S134k: (npcId, entry key of Data/HuntShop, amount) a purchase at the Huntmaster for Hunter's Marks
	HuntShopBuy = {
		kind = "function",
		dir = "c2s",
		rate = 3,
		args = { "string", "string", "integer" },
		repeatable = true,
	},
	-- S159w: (offer key of the visit's stock, amount) a purchase at the wandering merchant (Logic/WanderingMerchant)
	WanderingMerchantBuy = {
		kind = "function",
		dir = "c2s",
		rate = 3,
		args = { "string", "integer" },
		repeatable = true,
	},
	-- Side quests (S27): (questId) / (questId, reward choice 1..3) / (questId) / (quest anchor id) / ()
	SideAccept = { kind = "function", dir = "c2s", rate = 2, args = { "string" } },
	SideTurnIn = { kind = "function", dir = "c2s", rate = 2, args = { "string", "integer?" } },
	SideAbandon = { kind = "function", dir = "c2s", rate = 1, args = { "string" } },
	QuestUse = { kind = "function", dir = "c2s", rate = 2, args = { "string" } },
	CancelQuestUse = { kind = "event", dir = "c2s", rate = 4, args = {} },

	-- PvP, duels and trade (S10)
	KillFeed = { kind = "event", dir = "s2c" }, -- (killerName, victimName)
	DuelChallenge = { kind = "function", dir = "c2s", rate = 1, args = { "integer" } }, -- (userId)
	DuelInvited = { kind = "event", dir = "s2c" }, -- (fromName, seconds)
	DuelRespond = { kind = "function", dir = "c2s", rate = 2, args = { "boolean" } },
	-- Arena (S126): the ranked queue of this server, the ready check of a match offer, watching from the stands and the
	-- window's status (-> { scope, waiting = { [bracket] = n }, busy = { kind, names }?, pending })
	ArenaJoin = { kind = "function", dir = "c2s", rate = 1, args = { "string" }, toggle = true }, -- (mode)
	ArenaLeave = { kind = "function", dir = "c2s", rate = 1, args = {}, toggle = true },
	ArenaRespond = { kind = "function", dir = "c2s", rate = 2, args = { "boolean" } }, -- (accept)
	ArenaSpectate = { kind = "function", dir = "c2s", rate = 0.5, args = {}, toggle = true },
	ArenaStatus = { kind = "function", dir = "c2s", rate = 1, args = {} },
	-- S127: leave the arena server now (after the result); ArenaRespond also answers a global offer (same arguments)
	ArenaReturnNow = { kind = "function", dir = "c2s", rate = 0.5, args = {}, toggle = true },
	-- 2026-12-15 arena_mecz_wdr: after the match "Again" (back + the same mode's queue); "Surrender" (from 30 s of a round)
	ArenaAgain = { kind = "function", dir = "c2s", rate = 0.5, args = {}, toggle = true },
	ArenaSurrender = { kind = "function", dir = "c2s", rate = 0.5, args = {}, toggle = true },
	-- S128: the arena shop at the Arena Master (Data/Arena.SHOP key); 3v3 joins with ArenaJoin("3v3")
	ArenaShopBuy = { kind = "function", dir = "c2s", rate = 2, args = { "string" }, repeatable = true },
	-- 2026-12-15 arena_ranking_wdr (audit P6): the "End of season" card closed (season id)
	ArenaSeasonCardSeen = { kind = "function", dir = "c2s", rate = 1, args = { "string" } },
	-- S130: the Champion's Tournament (TourneyService); the state goes through the runtime branch `tourney`
	TourneySignup = { kind = "function", dir = "c2s", rate = 1, args = { "boolean" }, toggle = true }, -- (true = sign up, false = withdraw)
	TourneyRespond = { kind = "function", dir = "c2s", rate = 1, args = { "boolean" } }, -- (accept the invitation)
	TourneyLeave = { kind = "function", dir = "c2s", rate = 0.5, args = {} }, -- back to the world from a tournament server
	TourneyInfo = { kind = "function", dir = "c2s", rate = 0.5, args = {} }, -- signup count, mode, hall
	-- 2026-12-15 turniej_wdr: "I'm here" (Saturday's confirmation), watch a live bracket (bracket id), the whole Hall
	TourneyHere = { kind = "function", dir = "c2s", rate = 1, args = {} },
	TourneyWatch = { kind = "function", dir = "c2s", rate = 0.5, args = { "string" } },
	TourneyHall = { kind = "function", dir = "c2s", rate = 0.2, args = {} },
	TradeRequest = { kind = "function", dir = "c2s", rate = 1, args = { "integer" } }, -- (userId)
	TradeInvited = { kind = "event", dir = "s2c" }, -- (fromName, seconds)
	TradeRespond = { kind = "function", dir = "c2s", rate = 2, args = { "boolean" } },
	TradeAddItem = { kind = "function", dir = "c2s", rate = 10, args = { "integer", "integer?" } }, -- (inventory index, count?) audit 2026-12-15: a part of a stack
	TradeRemoveItem = { kind = "function", dir = "c2s", rate = 10, args = { "string" } }, -- (item uid)
	TradeSetGold = { kind = "function", dir = "c2s", rate = 6, args = { "number" }, repeatable = true },
	TradeAccept = { kind = "function", dir = "c2s", rate = 4, args = { "boolean" }, toggle = true },
	TradeConfirm = { kind = "function", dir = "c2s", rate = 2, args = {} },
	TradeCancel = { kind = "event", dir = "c2s", rate = 2, args = {} },

	-- Guilds (S12). Member keys are "<userId>:<characterId>".
	GuildCreate = { kind = "function", dir = "c2s", rate = 0.5, args = { "string", "string", "string?", "string?" } }, -- (name, tag, emblem?, colour?) at the guild master
	GuildInvite = { kind = "function", dir = "c2s", rate = 1, args = { "integer" } }, -- (userId)
	GuildInviteName = { kind = "function", dir = "c2s", rate = 1, args = { "string" } }, -- (character name)
	GuildInvited = { kind = "event", dir = "s2c" }, -- (guildName, tag, fromName, seconds)
	GuildRespond = { kind = "function", dir = "c2s", rate = 2, args = { "boolean", "string?" } }, -- (accept, guildId? = the newest)
	GuildLeave = { kind = "function", dir = "c2s", rate = 0.5, args = {} },
	GuildKick = { kind = "function", dir = "c2s", rate = 1, args = { "string" } }, -- (member key)
	GuildSetRank = { kind = "function", dir = "c2s", rate = 1, args = { "string", "string" } }, -- (member key, "officer"|"member")
	GuildTransfer = { kind = "function", dir = "c2s", rate = 0.5, args = { "string" } }, -- (member key)
	GuildDisband = { kind = "function", dir = "c2s", rate = 0.5, args = { "string" } }, -- (guild name as confirmation)
	GuildDeposit = { kind = "function", dir = "c2s", rate = 1, args = { "integer" } }, -- (gold)
	GuildUpgrade = { kind = "function", dir = "c2s", rate = 1, args = { "string" } }, -- (skillId)
	GuildFeast = { kind = "function", dir = "c2s", rate = 1, args = { "string" } }, -- (feastId) 2026-12-10
	GuildSetMotd = { kind = "function", dir = "c2s", rate = 0.5, args = { "string" } },
	GuildSetting = { kind = "function", dir = "c2s", rate = 1, args = { "string", "any" } }, -- (name, value), whitelisted
	GuildChatSend = { kind = "event", dir = "c2s", rate = 1, args = { "string" } }, -- relay of a guild channel line
	GuildChatLine = { kind = "event", dir = "s2c" }, -- (name?, text | key, args?) from other servers / system
	-- S159g: the guild bank (treasury gold, item vault), rank rights, banner, weekly goal rewards
	GuildWithdraw = { kind = "function", dir = "c2s", rate = 1, args = { "integer" } }, -- (gold)
	-- audit 2026-10-21: vault items move in bursts of 5, then 2 a second (each call still one guild write, daily limits)
	GuildPutItem = { kind = "function", dir = "c2s", rate = 2, burst = 5, args = { "integer", "integer?" } }, -- (inv index, vault slot?)
	GuildTakeItem = { kind = "function", dir = "c2s", rate = 2, burst = 5, args = { "integer", "integer?" } }, -- (vault slot, inv index?)
	GuildMoveVault = { kind = "function", dir = "c2s", rate = 2, burst = 5, args = { "integer", "integer" } }, -- (from, to)
	GuildSetPerm = { kind = "function", dir = "c2s", rate = 2, args = { "string", "string", "boolean" } }, -- (rank, action, on)
	GuildSetLimit = { kind = "function", dir = "c2s", rate = 2, args = { "string", "string", "integer" } }, -- (rank, "gold"|"items", n)
	GuildSetBanner = { kind = "function", dir = "c2s", rate = 1, args = { "string", "string" } }, -- (emblem id, colour id)
	GuildClaimGoal = { kind = "function", dir = "c2s", rate = 1, args = { "integer" } }, -- (goal index 1..3)
	-- 2026-12-15 (audyt-spolecznosc, skarbiec): the treasury goal ("skill" | "feast" | "", id) and the bank ledger
	GuildSetBankGoal = { kind = "function", dir = "c2s", rate = 1, args = { "string", "string" } },
	GuildLedger = { kind = "function", dir = "c2s", rate = 1, burst = 3, args = {} },
	-- 2026-12-15 (audyt-spolecznosc guild members): the guild board, requests, recruitment, taking over from an absent leader
	GuildBoardGet = { kind = "function", dir = "c2s", rate = 0.5, burst = 3, args = {} }, -- -> (true, board entries)
	GuildAsk = { kind = "function", dir = "c2s", rate = 1, args = { "string", "boolean" } }, -- (guildId, cancel)
	GuildAnswer = { kind = "function", dir = "c2s", rate = 2, burst = 5, args = { "string", "boolean" } }, -- (member key, accept)
	GuildSetRecruit = { kind = "function", dir = "c2s", rate = 0.5, args = { "string", "integer", "string" } }, -- (mode, minLevel, ad)
	GuildClaim = { kind = "function", dir = "c2s", rate = 0.2, args = {} },
	GuildHintSeen = { kind = "event", dir = "c2s", rate = 0.2, args = {} }, -- the one-time "join a guild" hint

	-- Mail and auction house (S13)
	MailClaim = { kind = "function", dir = "c2s", rate = 2, args = { "string" } }, -- (parcel id) at the mailbox
	MailClaimAll = { kind = "function", dir = "c2s", rate = 0.5, args = {} }, -- -> (ok, err, count)
	MailRefresh = { kind = "function", dir = "c2s", rate = 0.2, args = {} },
	-- S133: a letter to a character by name ({ to, subject, body, gold, items = { backpack slot } }; the body can be
	-- longer than a string argument, so the letter is one table checked by MailService) and sending a letter back
	MailSend = { kind = "function", dir = "c2s", rate = 0.5, args = { "table" } },
	MailReturn = { kind = "function", dir = "c2s", rate = 1, args = { "string" } }, -- (parcel id)
	-- audyt-spolecznosc 2026-12-15: a parcel opened in the mail window (P4, written in bursts) and reporting a
	-- player's letter (P7, logged for the moderators; the client ignores the sender too)
	MailRead = { kind = "event", dir = "c2s", rate = 4, args = { "string" } }, -- (parcel id)
	MailReport = { kind = "function", dir = "c2s", rate = 0.2, args = { "string" } }, -- (parcel id)

	-- Friends, ignored players and whispers (S133, SocialService)
	-- (userId) 2026-12-15 (P2): any server or offline; a player elsewhere gets a request in their record
	FriendInvite = { kind = "function", dir = "c2s", rate = 1, args = { "integer" } },
	FriendInvited = { kind = "event", dir = "s2c" }, -- (fromName, seconds)
	FriendRespond = { kind = "function", dir = "c2s", rate = 2, args = { "boolean" } },
	FriendRemove = { kind = "function", dir = "c2s", rate = 2, args = { "integer" } }, -- (userId)
	IgnoreAdd = { kind = "function", dir = "c2s", rate = 2, args = { "integer" } }, -- (userId)
	IgnoreName = { kind = "function", dir = "c2s", rate = 1, args = { "string" } }, -- (character name)
	-- 2026-12-15 (audyt-spolecznosc P2): a friend request by character name; the answer to a request that waited in
	-- the record (userId, accept); the waiting ones are the runtime branch `friendRequests`
	FriendInviteName = { kind = "function", dir = "c2s", rate = 0.5, args = { "string" } },
	FriendRequestRespond = { kind = "function", dir = "c2s", rate = 2, args = { "integer", "boolean" } },
	IgnoreRemove = { kind = "function", dir = "c2s", rate = 2, args = { "integer" } }, -- (userId)
	WhisperOpen = { kind = "function", dir = "c2s", rate = 1, args = { "integer" } }, -- (userId) -> (ok, err, channel, name)
	WhisperReady = { kind = "event", dir = "s2c" }, -- (channel name, character name, text to send) after "/w"
	WhisperFailed = { kind = "event", dir = "s2c" }, -- (error key, name) after "/w"
	SocialHintSeen = { kind = "event", dir = "c2s", rate = 0.5, args = {} }, -- the one-time player menu hint
	-- Audit czat R01 P3 (ChatService): show an own item in a chat channel; (uid, "general" | "trade" | "party" | "guild"
	-- | "whisper:<userId>"); the server also keeps Config.Chat.linkSeconds between two shown items
	ChatShowItem = { kind = "function", dir = "c2s", rate = 0.5, args = { "string", "string" } },
	ChatItemLine = { kind = "event", dir = "s2c" }, -- (TextChannel, userId, character name, item copy)
	-- S150: friends 2.0 (FriendService). The window gets the runtime branch `friends` while it is open (FriendsWatch);
	-- (friend userId) -> (ok, errKey?) for a join and a party invitation to another server
	FriendJoin = { kind = "function", dir = "c2s", rate = 0.2, args = { "integer" } },
	FriendPartyInvite = { kind = "function", dir = "c2s", rate = 0.2, args = { "integer" } },
	FriendPartyInvited = { kind = "event", dir = "s2c" }, -- (fromName, level, classId, seconds)
	FriendPartyRespond = { kind = "function", dir = "c2s", rate = 1, args = { "boolean" } },
	FriendsWatch = { kind = "event", dir = "c2s", rate = 2, args = { "boolean" } },
	-- user ids of Roblox friends the client sees in this game (Player:GetFriendsOnlineAsync), checked by the server
	FriendsRobloxHint = { kind = "event", dir = "c2s", rate = 0.1, args = { "table" } },
	AuctionSearch = { kind = "function", dir = "c2s", rate = 2, args = { "table", "integer", "boolean" } }, -- (filter, page, descending)
	AuctionDetails = { kind = "function", dir = "c2s", rate = 2, args = { "string" } }, -- (listing id) -> full item
	AuctionList = { kind = "function", dir = "c2s", rate = 1, args = { "integer", "integer", "integer" } }, -- (inv index, price, hours)
	-- (listing id, expected price, pieces?, stack size?): Auction v2 (P5) buys part of a stack when pieces < stack size
	AuctionBuy = { kind = "function", dir = "c2s", rate = 1, args = { "string", "integer", "integer?", "integer?" } },
	AuctionCancel = { kind = "function", dir = "c2s", rate = 1, args = { "string" } },
	AuctionMine = { kind = "function", dir = "c2s", rate = 0.5, args = {} },
	-- (item id, rarity?) -> { average?, lowest? } unit prices (Auction v2, P3: per rarity, the cheapest offer now)
	AuctionPrice = { kind = "function", dir = "c2s", rate = 2, args = { "string", "integer?" } },

	-- Monetisation, premium shop, cosmetics (S14)
	BuyProduct = { kind = "function", dir = "c2s", rate = 1, args = { "string" } }, -- (product key) prompt or simulated grant
	BuyPass = { kind = "function", dir = "c2s", rate = 1, args = { "string" } }, -- (pass key)
	PremiumBuy = { kind = "function", dir = "c2s", rate = 2, args = { "string" } }, -- (shop key) for Dragon Shards
	LureToggle = { kind = "function", dir = "c2s", rate = 2, args = { "boolean" }, toggle = true }, -- (on) Cloak of Luring switch (wears the cape), S122
	LureUse = { kind = "function", dir = "c2s", rate = 4, args = {} }, -- owner 2026-12-11: Cloak of Luring pull (key V / button)
	-- (on, hp %, class resource %) S134d: Auto Potions switch and thresholds (Logic/AutoPotion.clampThreshold)
	AutoPotionSet = { kind = "function", dir = "c2s", rate = 4, args = { "boolean", "number", "number" } },
	AutoGrind = { kind = "function", dir = "c2s", rate = 2, args = { "boolean" }, toggle = true }, -- (on) S134d: Auto Hunt start / stop
	-- (cosmetic id, expected price) S123: the weekly price can change at Monday 00:00 UTC
	PremiumBuyCosmetic = { kind = "function", dir = "c2s", rate = 2, args = { "string", "number?" } },
	-- (chest key, signature of the outcomes shown) -> (ok, errKey?, outcome id), Data/Chests
	PremiumChest = { kind = "function", dir = "c2s", rate = 1, args = { "string", "number" } },
	PremiumRename = { kind = "function", dir = "c2s", rate = 0.5, args = { "string" } }, -- (new character name)
	CosmeticEquip = { kind = "function", dir = "c2s", rate = 4, args = { "string", "string?", "string?" } }, -- (kind, id | nil, mount id: taking a mount look off)
	-- (treat item id) owner 2026-12-15: feed the active pet one treat from the backpack (PetService, Logic/PetProgress.feed)
	PetFeed = { kind = "function", dir = "c2s", rate = 4, args = { "string" } },
	-- (face, skin, hair), S132: free once, then gold at the barber (CosmeticService, Logic/CharacterLook.canChange)
	-- W10: (face, skin, hair, hairColor?, brows?, beard?, build?, paint?, paintColor?): a missing field keeps its value;
	-- owner 2026-12-07: (..., body?) the body editor's code, (..., detail?) the head detail; owner 2026-12-08: (...,
	-- eyes?) the eye colour; owner 2026-12-25: (..., sex?) "f" = a woman, nothing = a man
	-- (Logic/CharacterLook.WIRE); a premium choice needs its "look" cosmetic (look.error.locked)
	SetCharacterLook = {
		kind = "function",
		dir = "c2s",
		rate = 1,
		args = {
			"string",
			"string",
			"string",
			"string?",
			"string?",
			"string?",
			"string?",
			"string?",
			"string?",
			"string?",
			"string?",
			"string?",
			"string?",
		},
	},
	PlayEmote = { kind = "function", dir = "c2s", rate = 2, args = { "string" } }, -- (emote cosmetic id) S123
	-- S155: the hands-on tutorial (TutorialService): a client step (Tutorial.clientAllowed: move, backpack; the server
	-- sees the rest itself) and skipping the rest (the S14 GuideDone is gone)
	TutorialEvent = { kind = "event", dir = "c2s", rate = 2, args = { "string" } }, -- client steps only (Tutorial.clientAllowed)
	TutorialSkip = { kind = "event", dir = "c2s", rate = 0.5, args = {} },
	-- start-R02: a level gift's moment (Data/Tutorial.GIFTS `moment`, "skills": LevelGiftController lights the skills button)
	LevelGift = { kind = "event", dir = "s2c" }, -- (moment)
	BuySubscription = { kind = "function", dir = "c2s", rate = 1, args = { "string" } }, -- (subscription key) prompt or simulated, S121
	VipRecall = { kind = "function", dir = "c2s", rate = 1, args = {}, toggle = true }, -- free return to the city (VIP), S121
	PremiumFunnel = { kind = "event", dir = "c2s", rate = 2, args = { "string", "string" } }, -- (funnel, step) S131: shop/VIP window funnel steps from the client
	VipRespawn = { kind = "function", dir = "c2s", rate = 1, args = {}, toggle = true }, -- free instant respawn once a day (VIP), S121
	OutfitSave = { kind = "function", dir = "c2s", rate = 2, args = { "integer" } }, -- (outfit index) saves the current look, S121
	OutfitWear = { kind = "function", dir = "c2s", rate = 2, args = { "integer" } }, -- (outfit index), S121

	-- Season pass (S152, SeasonService; the state is account.season): the premium track of the running season for
	-- Dragon Shards; one reward (tier, "free" | "premium", season id: nil = the running one, or the previous one in its
	-- grace days) -> (ok, errorKey?, { granted = { Reward } }); every reached reward of both seasons -> the same
	SeasonBuy = { kind = "function", dir = "c2s", rate = 1, args = {} },
	SeasonClaim = { kind = "function", dir = "c2s", rate = 6, args = { "integer", "string", "string?" } },
	SeasonClaimAll = { kind = "function", dir = "c2s", rate = 1, args = {} },

	-- Returning players (S153, ReturningService; the state is account.returning): the "What has changed" letter was read
	-- up to this Data/Changelog id (an id of the log above the saved one; anything else is ignored)
	ChangelogSeen = { kind = "event", dir = "c2s", rate = 0.5, args = { "integer" } }, -- (highest id read)
	ClaimWelcome = { kind = "function", dir = "c2s", rate = 0.5, args = {} }, -- powroty 2026-12-15: () -> (ok, errKey?)

	-- Leaderboards (S124): (board instance id) -> (true, Logic/Leaderboard.Snapshot) | (false, errorKey)
	LeaderboardGet = { kind = "function", dir = "c2s", rate = 2, args = { "string" } },
	-- powroty/rankingi 2026-12-15: claim goal I-III of the week (the next one in order) -> (true, { tier, gold, items,
	-- mailed }) | (false, errorKey); the "Guild" filter of the week -> (true, { Row }) | (false, errorKey); the winners of
	-- the last weeks -> (true, { { week, rows } })
	LeaderboardClaim = { kind = "function", dir = "c2s", rate = 1, args = { "number" } },
	LeaderboardGuildWeek = { kind = "function", dir = "c2s", rate = 1, args = {} },
	LeaderboardHistory = { kind = "function", dir = "c2s", rate = 1, args = {} },

	-- Profiles (S15)
	-- (userId, slot?): the player online, else the last saved state of the slot / the last character (AUD-postac2, P6)
	PlayerProfile = { kind = "function", dir = "c2s", rate = 2, args = { "integer", "string?" } },

	-- PvP and death
	SetPvp = { kind = "function", dir = "c2s", rate = 1, args = { "boolean" }, toggle = true },
	-- 2026-12-15 pvp_ochrona (P2): the novice shield taken off for good (confirmed on the client)
	DropNoviceShield = { kind = "function", dir = "c2s", rate = 1, args = {}, toggle = true },
	RespawnNow = { kind = "function", dir = "c2s", rate = 1, args = {}, toggle = true },
	RespawnChoice = { kind = "function", dir = "c2s", rate = 2, args = { "string" } }, -- ("city" | "here"), S22

	-- przedmioty/lup (audit 2026-12-15): "gather all" takes every bag the player may take in range (one loot line);
	-- the gold of items the loot filter hid (session summary of the loot log)
	PickupLootNear = { kind = "function", dir = "c2s", rate = 4, args = {} },
	LootGold = { kind = "event", dir = "s2c" }, -- (gold)
	-- 2026-12-15 pvp_list_gonczy: "Remember" on the "Defeated by a player" card (the last killer, BountyService)
	PvpRemember = { kind = "function", dir = "c2s", rate = 1, args = {} },

	-- walka-E: a potion was drunk (resource "hp" | "mana" | "energy", restored amount, by Auto Potions): the slot's
	-- flash, the sip sound and the "+N" by the bar (PotionBar / Hud)
	PotionDrunk = { kind = "event", dir = "s2c" },

	-- walka-A: Auto Hunt casts the skills marked "A" on the bar (skillId, on) -> (ok, errKey?); the end-of-hunt card
	MarkAutoSkill = { kind = "function", dir = "c2s", rate = 4, args = { "string", "boolean" }, repeatable = true },
	AutoGrindSummary = { kind = "event", dir = "s2c" }, -- (Logic/AutoGrind.summary table)

	-- walka-F: dead, a party Cleric near: drop the picked place and wait
	DeathWait = { kind = "function", dir = "c2s", rate = 1, args = {} },
	-- przedmioty/plecak (audit 2026-12-15): the whole latest quick-sale batch back (npcId) -> (ok, err?, count);
	-- part of a deposit stack into the backpack (deposit index, amount)
	BuybackBatch = { kind = "function", dir = "c2s", rate = 1, args = { "string" } },
	WithdrawPart = { kind = "function", dir = "c2s", rate = 4, args = { "integer", "integer" } },

	-- przedmioty/depozyt (audyt-plecak2, DepositService, Logic/Deposit; all at the banker)
	DepositStackAll = { kind = "function", dir = "c2s", rate = 1, args = {}, toggle = true }, -- "Add to stacks" -> (ok, err, units moved)
	DepositUpgrade = { kind = "function", dir = "c2s", rate = 1, args = {}, toggle = true }, -- +Config.Deposit.upgradeSlots for gold
	DepositGold = { kind = "function", dir = "c2s", rate = 2, args = { "integer?" } }, -- (amount? nil = all the character's gold)
	WithdrawGold = { kind = "function", dir = "c2s", rate = 2, args = { "integer?" } }, -- (amount? nil = all the vault's gold)

	-- Q-zasadzki (AmbushService): a foe of an escort's ambush shouts (monster model, locale key); CompanionController
	-- says it in a bubble over its head
	AmbushCry = { kind = "event", dir = "s2c" },
	CompanionShot = { kind = "event", dir = "s2c" }, -- 2026-12-31: a companion's arrow at an ambush foe
}

return table.freeze(Definitions)
