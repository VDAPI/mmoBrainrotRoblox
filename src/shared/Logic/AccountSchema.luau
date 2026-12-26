--!strict
-- Persistent data templates and migrations (pure). DataService feeds these to ProfileStore.
-- When the shape changes: bump CURRENT, add MIGRATIONS[CURRENT], extend the templates.

local ArenaRules = require("./ArenaRules")
local Binding = require("./Binding")
local CharacterLook = require("./CharacterLook")
local ClassLooks = require("../Data/ClassLooks")
local Classes = require("../Data/Classes")
local Cosmetics = require("../Data/Cosmetics")
local Config = require("../Config")
local ContractRules = require("./Contracts")
local Contracts = require("../Data/Quests/Contracts")
local Exp = require("./Exp")
local Experiment = require("./Experiment")
local ItemEffects = require("./ItemEffects")
local MountRules = require("./Mounts")
local Items = require("../Data/Items")
local Rarities = require("../Data/Rarities")
local SkillPoints = require("./SkillPoints")
local SkillPools = require("./SkillPools")
local Skills = require("./Skills")
local Time = require("./Time")
local Types = require("../Types")
local StarterGear = require("./StarterGear")
local RetiredOutfits = require("./RetiredOutfits")
local StoneRenames = require("./StoneRenames")
local StoryProgress = require("./StoryProgress")
local TableUtil = require("../Util/TableUtil")
local WorldAtlas = require("./WorldAtlas")

type AccountData = Types.AccountData
type CharacterData = Types.CharacterData

local AccountSchema = {}

AccountSchema.CURRENT = 15

function AccountSchema.accountTemplate(): AccountData
	return {
		schema = AccountSchema.CURRENT,
		characters = {},
		lastCharacter = nil,
		dragonShards = 0,
		-- audyt-plecak2: gold = the account's gold in the vault (Logic/Deposit); no migration (reconcile)
		deposit = { size = Config.Deposit.baseSize, items = {}, gold = 0 },
		-- S132: classOutfits = the worn outfit per class (migration 9 moved equipped.outfit here)
		-- 2026-12-25: classOutfitsF = the same for a woman, classOutfits stays the man's (reconcile, no migration)
		-- owner 2026-12-13: mountSkins = the worn look per mount (mount id -> mountskin id; moved from equipped.mountskin on load)
		cosmetics = { owned = {}, equipped = {}, classOutfits = {}, classOutfitsF = {}, mountSkins = {} },
		-- owner 2026-12-15 (pets variant A, Logic/PetProgress): levels / PD per owned pet and today's counters (reconcile,
		-- no migration: a pet without an entry is level 1 with 0 PD)
		pets = {
			owned = {},
			equipped = nil,
			levels = {},
			daily = { day = 0, fight = 0, feed = 0, rusk = 0, bought = 0, task = 0, taskDone = false },
		},
		settings = {
			lang = "",
			volume = 0.8,
			masterVolume = 1, -- audit R01 (ustawienia P2): the main volume over the three groups (reconcile)
			mute = false, -- audit R01 (ustawienia P2): "Mute all" (reconcile)
			dmgNumbers = true,
			bindConfirm = true,
			quickCast = false,
			musicVolume = 0.6,
			ambientVolume = 0.7,
			uiVolume = 0.8, -- audit R01 P7: the interface's own group (clicks, rewards; reconcile)
			quality = "high",
			qualityPicked = false, -- W29: the player chose the level in the menu (before 2026-12-09 also the device pick)
			qualityByDevice = false, -- 2026-12-09: the level came from the device pick (Logic/AutoQuality; reconcile)
			minimapRotate = false,
			minimapZoom = 2, -- owner 2026-12-15 (minimap audit P5): the minimap's zoom step (reconcile)
			cameraSens = 1,
			shake = 1,
			sellConfirm = true,
			autoTarget = true,
			autoGrindElite = false, -- elites audit 2026-12-15: Auto Hunt stops when an Elite attacks (reconcile)
			groupRings = true,
			betterItem = true,
			lootHideBelow = 0,
			lootAutoFrom = 0,
			decor = "mid",
			keys = {},
			devPins = {},
			mapCloseOnWalk = true,
			mapHide = {}, -- owner 2026-10-20: hidden world map symbol categories (Logic/MapMarkers; reconcile)
			barks = true, -- S101b: NPC comments during quests (reconcile adds it to old accounts)
			questGuideFull = false, -- R01 znaczniki: full guidance past the story guide's level (reconcile)
			robloxAvatar = false, -- S132: "Show my Roblox avatar" (reconcile adds it to old accounts)
			whispers = "all", -- S133: whispers from everyone or only friends and guild mates (reconcile)
			tradeFrom = "all", -- audit 2026-12-15 (handel P6): trade invitations from all / friends and guild / none
			friendAlerts = true, -- S133: "<name> is in the game" toast (reconcile)
			duels = "all", -- 2026-12-15 pvp_pojedynek: who may challenge me to a duel (reconcile)
			lowHpWarn = true, -- S134f: red vignette and heartbeat below 25 % HP (reconcile)
			fightCard = true, -- S134f: the small after-fight card for Elite II and Invasion (reconcile)
			petRing = true, -- owner 2026-12-15: the pet's PD ring on the HUD portrait (reconcile)
			clickMove = true, -- owner 2026-12-09: left click on the ground walks there (reconcile)
			-- W01: free camera or from above (reconcile). walka-G: a new account starts "auto" = from above on a touch
			-- screen, free on PC (CameraController); older accounts keep their "free".
			cameraMode = "auto",
			appearOffline = false, -- S150: "Appear offline" (reconcile)
			friendJoin = "friends", -- S150: who may join my server: friends or nobody (reconcile)
			finderChat = true, -- 2026-12-15: the chat line of a matching party finder listing (reconcile)
			achToasts = true, -- S151: achievement toasts (false = one line in the system chat; reconcile)
			achHint = false, -- S151b: the one-time "star an achievement" hint of the achievements window was shown
			seen = {}, -- start-R02: one-time hints and cards already shown (Logic/FirstTime; reconcile)
			unlockFresh = {}, -- start-R02: unlocked HUD views whose window was not opened yet (Logic/FirstTime)
			hud = {}, -- S156: the player's HUD layout (Logic/HudLayout; reconcile)
			hudBar = {}, -- owner 2026-12-07: the HUD bar (Logic/HudBar.read: {} = DEFAULT; 2026-12-16 a versioned record)
			trackerFold = {}, -- owner 2026-10-21: folded quest tracker groups (Logic/TrackerFold; reconcile)
			sections = {}, -- owner 2026-11-10: open and folded window sections (Logic/SectionFold; reconcile)
			chatBubbles = true, -- audit czat 2026-12-15: speech bubbles over heads (ChatController; reconcile)
			chatLoot = true, -- audit czat 2026-12-15: party loot lines in the chat (LootService; reconcile)
			chatBig = false, -- audit czat 2026-12-15: larger chat text (ChatController; reconcile)
		},
		purchases = {},
		dailyLimits = { day = 0, protectScrolls = 0 },
		-- S120: premium shop counters per entry (Logic/Premium.limitsOf); dailyLimits above is the pre-S120 counter, read
		-- once, never written
		shopLimits = { day = 0, week = 0, daily = {}, weekly = {} },
		-- S100: login reward (Logic/LoginReward): last claimed field and its UTC day; powroty 2026-12-15: the Wanderer's
		-- Calendar of 28 fields (day 0..28, an S100 save keeps its field) and the finished calendars (cycle)
		login = { day = 0, last = 0, cycle = 0 },
		-- S149: the last world boss occurrence rewarded on this account (Logic/WorldBoss); no migration (reconcile)
		worldBoss = { last = "" },
		-- S121: VIP state (Logic/Vip): UTC day of the last daily shards, free respawns used on respawnDay,
		-- last free recall (Clock seconds), months whose VIP cosmetic was given ("YYYYMM" -> true).
		vip = { shardDay = 0, respawnDay = 0, respawnN = 0, recallAt = 0, months = {} },
		-- S121: saved looks (Garderoba+): { equipped = { [kind] = id }, pet = id? }, index 1..Products.OUTFITS_PLUS.
		outfits = {},
		-- S122: Cloak of Luring (Logic/Lure): real-time end (os.time) and the switch; no migration (reconcile)
		lure = { untilTs = 0, on = false },
		-- S134d: Auto Potions (Logic/AutoPotion) and the Auto Hunt time bank (Logic/AutoGrind); no migration (reconcile)
		autoPotion = {
			untilTs = 0,
			permanent = false,
			on = false,
			hp = Config.AutoPotion.hp,
			res = Config.AutoPotion.res,
		},
		autoGrind = { bank = 0, day = 0, used = 0 },
		-- S123: starter packs bought once per account; passes granted by a pack, honoured by HasPass (no migration)
		packs = {},
		grantedPasses = {},
		stats = { createdAt = 0, playtime = 0, lastSeen = 0 }, -- S153: lastSeen (Logic/Returning; reconcile, no migration)
		redeemed = {},
		-- S133: friends and ignored players (Logic/Social), keys tostring(userId); reconcile adds it, no migration
		social = { friends = {}, ignored = {} },
		legendRework = false, -- S134g: migration 10 converted a Legendary / Mythic (one toast, EquipmentService clears it)
		-- S151 / powroty-kronika: the account's counters, the account totals of the character counters and the deeds and
		-- Glory milestones done (Logic/Achievements); no migration (reconcile), old progress is counted by
		-- Achievements.backfill on every entry (S151's `paid` stays in old saves, unread)
		ach = { c = {}, s = {}, done = {} },
		-- S152: the season pass (Logic/Season; read through Season.sanitize); no migration (reconcile). seasonPrev (the
		-- previous season during its grace days) is optional and has no default.
		season = {
			id = "",
			points = 0,
			day = 0,
			dayKill = 0,
			dayPts = 0, -- powroty/przepustka 2026-12-15: dayPts, win, over, star, ch (reconcile, no migration)
			win = 0,
			over = 0,
			star = false,
			premium = false,
			free = {},
			prem = {},
			mailed = {},
			ch = {},
		},
		-- S153: the returning player's bonus and the last changelog entry read (Logic/Returning; read through
		-- Returning.sanitize); no migration (reconcile)
		-- powroty 2026-12-15: away = whole days of the last break, gift = the welcome gift waits (Config.Returning)
		returning = { left = 0, at = 0, seen = 0, away = 0, gift = false },
		-- S159: the streak of full daily sets and the account's bonus shards (Logic/Dailies; read through
		-- Dailies.sanitize); no migration (reconcile)
		dailies = { streak = 0, last = 0, shardDay = 0, shardWeek = 0 },
		-- 2026-12-15: one account-wide streak of days (Logic/DayStreak; login calendar flame, daily chest tier)
		dayStreak = { count = 0, last = 0, best = 0, shieldWeek = 0 },
		-- audit 2026-10-21: the guild goal groups whose shards the account took this week (Logic/GuildProgress
		-- .shardsTaken); no migration (reconcile)
		guildShards = { week = 0, groups = {} },
		-- S160k: the Portal Master's everlasting stones the account bought (Data/PortalShop item id -> true; read
		-- through Logic/PortalShop.owned); no migration (reconcile)
		portalStones = {},
		-- powroty/rankingi 2026-12-15: the account's weekly Diligence Points (Logic/WeekPoints; read through
		-- WeekPoints.sanitize); no migration (reconcile): the new week board starts from 0
		weekPts = { w = 0, p = 0, day = 0, dp = 0, at = 0, got = 0, pw = 0, pp = 0, top = 0, seen = 0 },
	}
end

-- Default values for every character field; used to reconcile characters saved by older versions.
function AccountSchema.characterTemplate(): CharacterData
	return {
		id = "",
		name = "",
		class = "Warrior",
		level = 1,
		exp = 0,
		stats = { str = 0, dex = 0, int = 0, vit = 0 },
		statPoints = 0,
		-- stays empty: reconcile would copy a template skill into every empty slot 1; CharacterFactory fills it
		hotbar = {},
		path = { nodes = {}, bp = {} },
		-- S137 (DESIGN-18 §9): bought ranks per weapon pool, the other pools' bars, whose bar `hotbar` is ("" = none yet:
		-- the active pool), the free reset and the pool version (migration 12; CharacterFactory fills them)
		ranks = {},
		bars = {},
		barPool = "",
		respecFree = false,
		poolsVersion = 0,
		-- drzewka 2.0 (KONTRAKT §5): classId -> TreeDef.version of the nodes (PathService migrates on a new version)
		treeVersion = {},
		buildSlot = 1,
		reworkNotice = false,
		autoSkills = {}, -- walka-A (reconcile adds it to old characters, no migration)
		potionBar = {},
		equipment = {},
		inventory = {},
		gold = 0,
		location = { map = Config.StartingMap, x = 0, y = 0, z = 0 },
		hp = 0,
		mana = 0,
		energy = 0,
		blessing = nil,
		bossRuns = {},
		bossPity = {},
		alchemy = {},
		-- alchemia: kociol (2026-12-15): the Cauldron of Experiments (Logic/Experiment); reconcile adds it to older
		-- characters and every load cleans it (Experiment.sanitize), no schema step
		cauldron = { found = {}, fx = {}, since = 0, brews = 0 },
		quests = {
			main = nil,
			mainDone = 0,
			daily = { day = 0, list = {}, rerolls = 0 },
			weekly = { week = 0, list = {}, rerolls = 0 }, -- S98 (reconcile adds it to old characters)
			-- S98; S99: hunting contracts (Logic/Contracts), migration 7; S134k: several active, marks, migration 11
			contract = {
				done = 0,
				extra = {},
				active = {},
				marks = 0,
				auto = false,
				shopWeek = { week = 0, counts = {} },
			},
			side = { active = {}, done = {} },
			said = {}, -- S101b: dialogue answers (reconcile adds it to old characters, no migration)
			scenes = {}, -- S102: story cutscenes (false = queued, true = watched); mainLast has no default (nil)
		},
		guildId = nil,
		guildWork = { day = 0, today = 0, week = 0, claimed = {} }, -- S159g: Logic/GuildProgress (no migration, reconcile)
		-- S132 (DESIGN-17 §9a): the creator's face, skin and hair; every character (old ones through reconcile, new ones
		-- from CharacterFactory) has one free look change
		look = {
			face = ClassLooks.DEFAULT_LOOK.face,
			skin = ClassLooks.DEFAULT_LOOK.skin,
			hair = ClassLooks.DEFAULT_LOOK.hair,
		},
		lookFree = true,
		expFrozen = nil, -- owner 2026-12-10: the Monk of Oblivion's EXP freeze (no migration)
		expFrozenUntil = nil, -- owner 2026-12-11: the end of the bought EXP freeze (no migration)
		angler = nil, -- owner 2026-12-15: fishing rods' upgrades and the day's shards (Logic/Angler, no migration)
		fishAtlas = nil, -- owner 2026-12-16: the Fish Atlas (Logic/FishAtlas, no migration)
		levelDownAt = nil, -- owner 2026-12-10: the last level down at the monk (no migration)
		reached100At = nil, -- S124: set by LevelService at Config.MaxLevel (no migration)
		lbHidden = nil, -- S124: /lb hide (no migration)
		expWeek = { week = 0, exp = 0, b = 0 }, -- S125: unused since powroty/rankingi 2026-12-15 (account.weekPts)
		timedTitles = {}, -- S125: timed titles, title id -> until (no migration, reconcile)
		-- S129: the last Blood Moon (Logic/BloodMoon.newState); no migration, reconcile adds it to older characters
		bloodMoon = { id = "", points = 0, kills = {}, regions = {}, at = 0, paid = false },
		-- S130: the Champion's Tournament (Logic/Tourney); no migration, reconcile adds it to older characters
		tourney = { played = 0, won = 0, best = 0 },
		auctions = {},
		guideDone = true, -- S14; S155: legacy, read by nothing (no migration)
		-- S155: the hands-on tutorial (Logic/Tutorial); reconcile gives older characters a finished one with the reward
		-- taken, CharacterFactory starts new ones at step 1 (Tutorial.newState)
		tutorial = { step = 1, done = true, skipped = false, reward = true },
		playerMenuHint = false, -- S133: the one-time "Actions" hint (reconcile: old characters see it once too)
		mailSent = { day = 0, n = 0 }, -- S133: letters to players today (Logic/Social.countSent)
		pvpEnabled = false,
		elixirs = {},
		-- S122: Elixir of Wholeness counter (Logic/FullElixir); no migration (reconcile)
		fullElixir = { day = 0, used = 0, readyAt = 0 },
		pvp = { kills = 0, deaths = 0, duelsWon = 0, duelsLost = 0 },
		-- S126: the ranked arena (Data/Arena.ELO.start); no migration, reconcile adds it to older characters
		arena = ArenaRules.emptyState(),
		-- Hunter A (Data/HunterRules.Trophies): bound Trophies; no migration, reconcile adds it to older characters
		hunt = { trophies = 0, week = 0, weekGot = 0 },
		visitedMaps = { [Config.StartingMap] = true },
		foundPlaces = {}, -- owner 2026-12-25 (Logic/WorldAtlas); older characters: rememberPlaces (no schema step)
		buyback = {}, -- shop audit 2026-12-15 (Logic/ShopSell; reconcile, no migration)
		bought = {},
		mapMarks = {},
		-- S96: no migration; reconcile adds owned = {} and riding = false to older characters
		-- owner 2026-12-15: v = the tier levels (an older save without it is moved once, Logic/Mounts.migrateState)
		mounts = { owned = {}, active = nil, riding = false, v = MountRules.VERSION },
		-- S151: character counters (the statistics book; Logic/Achievements); no migration (reconcile). powroty-kronika:
		-- deeds are done on the account; S151's `done` / `track` / `paidHere` stay in old saves (old character titles)
		-- S151c: `b` / `bd` = the bestiary's kills and drops seen (Logic/Bestiary; reconcile adds them)
		-- powroty/bestiariusz: `bv` = the named variants slain (Logic/Bestiary), `rec` = the records (Logic/Records)
		ach = { c = {}, s = {}, done = {}, b = {}, bd = {}, bv = {}, rec = {} },
		createdAt = 0,
		playtime = 0,
	}
end

-- schema N -> N+1 upgrade functions. MIGRATIONS[2] upgrades data saved with schema 1, etc.
-- `newId` creates item uids (GUIDs on the server, counters in tests).
local MIGRATIONS: { [number]: (data: any, newId: () -> string) -> () } = {}

-- 2 (S04): items exist now; give characters from S01–S03 their starting gear and potions.
MIGRATIONS[2] = function(data, newId)
	for _, character in data.characters do
		TableUtil.reconcile(character, AccountSchema.characterTemplate())
		-- S137: migration 12 reads a missing `ranks` as "not migrated yet"; the current template must not pre-create
		-- the skill point fields for a schema 1 save
		character.ranks = nil
		character.bars = nil
		character.barPool = nil
		character.respecFree = nil
		character.poolsVersion = nil
		character.foundPlaces = nil -- rememberPlaces reads a missing field as "not migrated yet"
		StarterGear.apply(character, newId)
	end
end

-- 3 (S25): own map marks on every character (reconcile would add the empty list too; explicit for clarity and
-- so a broken value from an old test build becomes a list).
MIGRATIONS[3] = function(data, _newId)
	for _, character in data.characters do
		if type(character) == "table" and type(character.mapMarks) ~= "table" then
			character.mapMarks = {}
		end
	end
end

-- 4 (S27): side quests. Reconcile adds `quests.side` too; explicit so a broken value becomes empty tables.
MIGRATIONS[4] = function(data, _newId)
	for _, character in data.characters do
		if type(character) == "table" and type(character.quests) == "table" then
			local side = character.quests.side
			if type(side) ~= "table" then
				character.quests.side = { active = {}, done = {} }
			else
				if type(side.active) ~= "table" then
					side.active = {}
				end
				if type(side.done) ~= "table" then
					side.done = {}
				end
			end
		end
	end
end

-- Clock for migrations that depend on the day (tests may replace it).
AccountSchema.now = function(): number
	return os.time()
end

local function upgradeItems(list: any)
	if type(list) ~= "table" then
		return
	end
	for _, item in list do
		if type(item) == "table" and type(item.id) == "string" then
			Rarities.upgradeItem(item, Items.get(item.id))
		end
	end
end

-- Legacy rarity setting (0 = off) -> the new ladder.
local function upgradeSetting(value: any): number
	local n = math.floor(tonumber(value) or 0)
	if n <= 0 then
		return 0
	end
	return Rarities.fromLegacy[n] or Rarities.MAX
end

-- 5 (S30): the new rarity ladder (Data/Rarities.fromLegacy) on every saved item (equipment, inventory, side
-- quest reward choices, deposit), the loot log and the loot filter settings; `bossLockouts` (one kill per day)
-- becomes `bossRuns` (today's lockout = the daily limit used up), and empty `bossPity`.
MIGRATIONS[5] = function(data, _newId)
	local today = Time.dayNumber(AccountSchema.now())
	for _, character in data.characters do
		if type(character) ~= "table" then
			continue
		end
		upgradeItems(character.equipment)
		upgradeItems(character.inventory)
		local quests = character.quests
		if type(quests) == "table" and type(quests.side) == "table" and type(quests.side.active) == "table" then
			for _, entry in quests.side.active do
				if type(entry) == "table" then
					upgradeItems(entry.choice)
				end
			end
		end
		if type(character.lootLog) == "table" then
			for _, entry in character.lootLog do
				if type(entry) == "table" then
					entry.rarity = Rarities.fromLegacy[tonumber(entry.rarity) or 1] or Rarities.COMMON
				end
			end
		end
		local runs = {}
		if type(character.bossLockouts) == "table" then
			for bossId, day in character.bossLockouts do
				local lockedDay = tonumber(day)
				if type(bossId) == "string" and lockedDay ~= nil and lockedDay >= today then
					runs[bossId] = { day = today, n = Config.Boss.dailyRuns }
				end
			end
		end
		character.bossLockouts = nil
		if type(character.bossRuns) ~= "table" then
			character.bossRuns = runs
		end
		if type(character.bossPity) ~= "table" then
			character.bossPity = {}
		end
	end
	if type(data.deposit) == "table" then
		upgradeItems(data.deposit.items)
	end
	if type(data.settings) == "table" then
		data.settings.lootHideBelow = upgradeSetting(data.settings.lootHideBelow)
		data.settings.lootAutoFrom = upgradeSetting(data.settings.lootAutoFrom)
	end
end

-- 6 (S56, ROZWOJ 5): ranks come from the character level and skill points are gone. Every character drops
-- `skills` / `skillPoints`, gets the class start stats back with every stat point to spend again
-- (5 x (level - 1)), an empty path state (S57), build slot 1, a hotbar rebuilt from the actives unlocked at
-- its level (S143: of the weapon's pool) and the one-time notice. Idempotent.
MIGRATIONS[6] = function(data, _newId)
	if type(data.characters) ~= "table" then
		return
	end
	for _, character in data.characters do
		if type(character) ~= "table" then
			continue
		end
		character.skills = nil
		character.skillPoints = nil
		local level = math.clamp(math.floor(tonumber(character.level) or 1), 1, Config.MaxLevel)
		-- a save without a class reconciles to the template's "Warrior" right after the migrations
		local classId = if type(character.class) == "string" then character.class else "Warrior"
		local class = Classes.get(classId)
		if class then
			character.stats = table.clone(class.startStats)
			character.statPoints = Exp.pointsForLevels(1, level)
			-- S143: the actives of the pool of the equipped weapon (default pool without one); a bar of every pool
			-- mixed the Warrior's Sword and Shield with Two-Handed (Logic/SkillPools)
			character.hotbar = Skills.startHotbar(
				classId,
				level,
				SkillPools.activePool({ class = classId, equipment = character.equipment })
			)
		else
			character.hotbar = {} -- unknown class: stats untouched, nothing on the bar
		end
		character.path = { nodes = {}, bp = {} }
		character.buildSlot = 1
		character.buildOther = nil
		character.reworkNotice = true
	end
end

-- 7 (S99): hunting contracts (DESIGN-15 §3.3): existing characters skip the contracts far below their level, without
-- rewards (done = max(done, level - 3)); new characters start at contract 1. Idempotent.
MIGRATIONS[7] = function(data, _newId)
	if type(data.characters) ~= "table" then
		return
	end
	for _, character in data.characters do
		if type(character) ~= "table" or type(character.quests) ~= "table" then
			-- no quests: the reconcile after the migrations adds the template's { done = 0 }
			continue
		end
		local contract = character.quests.contract
		if type(contract) ~= "table" then
			contract = { done = 0 }
			character.quests.contract = contract
		end
		local level = math.clamp(math.floor(tonumber(character.level) or 1), 1, Config.MaxLevel)
		local done = math.clamp(
			math.max(math.floor(tonumber(contract.done) or 0), level - Config.Quest.contractBacklog),
			0,
			Contracts.MAX_LEVEL
		)
		contract.done = done
		local active = contract.active
		if type(active) ~= "table" or active.level ~= done + 1 then
			contract.active = nil
		end
	end
end

-- 8 (S102, docs/FABULA.md §2.1): story insertions. mainDone counted the 32 quests of LEGACY_ORDER; mainLast = the id of
-- the last one handed in, so Logic/StoryProgress can recount mainDone in the new Main.list (inserted quests before that
-- point count as done, without rewards). Idempotent.
MIGRATIONS[8] = function(data, _newId)
	if type(data.characters) ~= "table" then
		return
	end
	for _, character in data.characters do
		if type(character) ~= "table" or type(character.quests) ~= "table" then
			continue
		end
		local quests = character.quests
		if type(quests.mainLast) ~= "string" then
			quests.mainLast = StoryProgress.legacyId(quests.mainDone)
		end
		if type(quests.scenes) ~= "table" then
			quests.scenes = {}
		end
		if type(quests.said) ~= "table" then
			quests.said = {}
		end
		if type(quests.main) ~= "table" then
			quests.main = nil
		elseif quests.main.used ~= nil and type(quests.main.used) ~= "table" then
			quests.main.used = nil
		end
	end
end

-- 9 (S132, DESIGN-17 §9a): the account-wide outfit becomes one outfit per class. A known outfit in
-- cosmetics.equipped.outfit goes to cosmetics.classOutfits[class] for every class of Data/Classes that may wear it,
-- then equipped.outfit is removed (an unknown id is dropped). Saved looks (account.outfits) stay: Logic/Premium.applySet
-- reads their outfit. Idempotent.
MIGRATIONS[9] = function(data, _newId)
	local cosmetics = data.cosmetics
	if type(cosmetics) ~= "table" then
		-- a broken value: reconcile keeps anything that is not nil, so the template goes in here
		data.cosmetics = { owned = {}, equipped = {}, classOutfits = {}, mountSkins = {} }
		return
	end
	if type(cosmetics.classOutfits) ~= "table" then
		cosmetics.classOutfits = {}
	end
	local equipped = cosmetics.equipped
	if type(equipped) ~= "table" then
		return
	end
	local id = equipped.outfit
	local def = if type(id) == "string" then Cosmetics.get(id) else nil
	if def then
		for _, classId in Classes.order do
			if CharacterLook.allowed(def, classId) and cosmetics.classOutfits[classId] == nil then
				cosmetics.classOutfits[classId] = def.id
			end
		end
	end
	equipped.outfit = nil
end

-- Owner 2026-12-16: a stack of a non-equipment item shows its definition's rarity (dismantle materials got one); every
-- load brings saved stacks to it, so no schema step. Idempotent.
local function stackRarity(list: any)
	if type(list) ~= "table" then
		return
	end
	for _, item in list do
		if type(item) == "table" and type(item.id) == "string" then
			local def = Items.get(item.id)
			if def and def.category ~= "equipment" and def.stackable then
				item.rarity = def.rarity or 1
			end
		end
	end
end

-- S134g: Logic/ItemEffects.migrateItem on every item of a list (type-safe); true when any changed.
local function legendItems(list: any, classHint: string?): boolean
	if type(list) ~= "table" then
		return false
	end
	local changed = false
	for _, item in list do
		if type(item) == "table" and type(item.id) == "string" then
			if ItemEffects.migrateItem(item, Items.get(item.id), classHint) then
				changed = true
			end
		end
	end
	return changed
end

-- 10 (S134g, docs/STATY.md 12): Legendary and Mythic items carry skill effects instead of the legendary / mythic lines.
-- Every Legendary / Mythic of every character (equipment, backpack, side quest reward choices) and of the deposit
-- loses those lines, keeps its regular lines and gets its effects (Logic/ItemEffects.migrateItem: seed from the uid,
-- the character's class when the item fits it). Rarities.RV stays 2. A converted item sets account.legendRework (the
-- one-time toast). Idempotent.
MIGRATIONS[10] = function(data, _newId)
	local changed = false
	if type(data.characters) == "table" then
		for _, character in data.characters do
			if type(character) ~= "table" then
				continue
			end
			local classId = if type(character.class) == "string" then character.class else nil
			changed = legendItems(character.equipment, classId) or changed
			changed = legendItems(character.inventory, classId) or changed
			local quests = character.quests
			if type(quests) == "table" and type(quests.side) == "table" and type(quests.side.active) == "table" then
				for _, entry in quests.side.active do
					if type(entry) == "table" then
						changed = legendItems(entry.choice, classId) or changed
					end
				end
			end
		end
	end
	if type(data.deposit) == "table" then
		changed = legendItems(data.deposit.items, nil) or changed
	end
	if changed then
		data.legendRework = true
	end
end

-- 11 (S134k, DESIGN-15 §3.3): several hunting contracts active at once and Hunter's Marks. The S99 shape
-- { done, active? } becomes { done, extra = {}, active = { ... }, marks, auto, shopWeek }: contracts 1..done stay
-- handed in, the old active contract (a kill of any monster of its area) stays active with min(its progress, the new
-- n of its kind), retro marks = Logic/Contracts.retroMarks(done) (the marks of 1..done, no milestone items), auto =
-- something was ever taken. A branch already in the new shape (extra and marks present) is left alone: idempotent.
MIGRATIONS[11] = function(data, _newId)
	if type(data.characters) ~= "table" then
		return
	end
	for _, character in data.characters do
		if type(character) ~= "table" or type(character.quests) ~= "table" then
			-- no quests: the reconcile after the migrations adds the template
			continue
		end
		local branch = character.quests.contract
		if type(branch) == "table" and type(branch.extra) == "table" and type(branch.marks) == "number" then
			continue
		end
		local old: any = if type(branch) == "table" then branch else {}
		local doneRaw = tonumber(old.done) or 0
		local done = if doneRaw == doneRaw then math.clamp(math.floor(doneRaw), 0, Contracts.MAX_LEVEL) else 0
		local active = {}
		local entry = old.active
		local level = if type(entry) == "table" then tonumber(entry.level) else nil
		local contract = if level and level == math.floor(level) then Contracts.forLevel(level) else nil
		if contract and contract.level > done then
			local need = contract.objectives[1].n
			local have = if type(entry.progress) == "table" then tonumber(entry.progress[1]) or 0 else 0
			if have ~= have then
				have = 0
			end
			active = { { level = contract.level, progress = { math.clamp(math.floor(have), 0, need) } } }
		end
		character.quests.contract = {
			done = done,
			extra = {},
			active = active,
			marks = ContractRules.retroMarks(done),
			auto = done > 0 or #active > 0,
			shopWeek = { week = 0, counts = {} },
		}
	end
end

-- 12 (S137, DESIGN-18 §10): skill ranks are bought with skill points per weapon pool. Both build sets of every
-- character (the active one in the character fields, buildOther) get Logic/SkillPoints.migrate: the old automatic
-- ranks of every pool cut to its points (the old bar's skills first, then passives, then the rest), the bar of the
-- equipped weapon's pool (the old bar kept to that pool and 8 slots, filled up), the other pools' bars, respecFree and
-- the class's pool version; reworkNotice shows the "skill progression has changed" window (rework2.*). A set that
-- already has `ranks` (a table) is left alone: idempotent. path.nodes and path.bp stay.
local function migrateSet(classId: string, level: number, equipment: any, set: any)
	if type(set.ranks) == "table" then
		return
	end
	local path = if type(set.path) == "table" then set.path else nil
	local moved = SkillPoints.migrate(classId, level, equipment, path, set.hotbar)
	set.ranks = moved.ranks
	set.hotbar = moved.hotbar
	set.bars = moved.bars
	set.barPool = moved.barPool
	set.respecFree = moved.respecFree
	set.poolsVersion = moved.poolsVersion
end

MIGRATIONS[12] = function(data, _newId)
	if type(data.characters) ~= "table" then
		return
	end
	for _, character in data.characters do
		if type(character) ~= "table" then
			continue
		end
		local level = math.clamp(math.floor(tonumber(character.level) or 1), 1, Config.MaxLevel)
		local classId = if type(character.class) == "string" then character.class else "Warrior"
		local equipment = if type(character.equipment) == "table" then character.equipment else {}
		local fresh = type(character.ranks) ~= "table"
		migrateSet(classId, level, equipment, character)
		if type(character.buildOther) == "table" then
			migrateSet(classId, level, equipment, character.buildOther)
		end
		if fresh then
			character.reworkNotice = true
		end
	end
end

-- 13 (owner 2026-10-31, Logic/Binding): binding by rule ("none" / "equip" / "pickup"). Stacks bound only by the old
-- rules (the level 5 potions and stones, the Huntmaster's, the arena's and the wandering merchant's consumables, the
-- merchant's gold materials) and every ordinary backpack, worn or not, come free in the backpack, the worn backpack
-- slot and the account deposit (Binding.migrateItem). Equipment keeps its state: equipped stays bound, and a bound
-- piece in the backpack may have been worn. Parcels sent before go through the same rule when claimed (Mail `bv`).
MIGRATIONS[13] = function(data, _newId)
	if type(data.characters) == "table" then
		for _, character in data.characters do
			if type(character) == "table" then
				Binding.migrateAll(character.inventory)
				if type(character.equipment) == "table" then
					Binding.migrateItem(character.equipment.backpack)
				end
			end
		end
	end
	if type(data.deposit) == "table" then
		Binding.migrateAll(data.deposit.items)
	end
end

-- 2026-12-09 (Logic/AutoQuality): until now the device pick also set qualityPicked, so one session on a phone (or in
-- Studio's phone emulator) left the account below the default for good, on the PC too (no skill ribbons, a third of the
-- particles). A saved level below the default goes back to the device pick: a keyboard device returns to the default,
-- a phone or a tablet picks its own level again, and the player can still choose any level in the menu.
MIGRATIONS[14] = function(data, _newId)
	local settings = data.settings
	if type(settings) ~= "table" or settings.qualityPicked ~= true then
		return
	end
	if settings.quality == "low" or settings.quality == "medium" then
		settings.qualityPicked = false
		settings.qualityByDevice = true
	end
end

-- 15 (2026-12-26, Logic/RetiredOutfits): the outfits of the old block body are gone, from the owned list and from
-- everything worn or saved with them.
MIGRATIONS[15] = function(data, _newId)
	RetiredOutfits.strip(data)
end

-- Owner 2026-12-13: a mount look fits one mount (Data/Cosmetics `mount`), so the one account-wide slot became one per
-- mount: a known skin in cosmetics.equipped.mountskin goes to cosmetics.mountSkins[its mount] (unless that mount already
-- wears one), then the old slot is cleared (an unknown id is dropped). Runs on every load after reconcile (idempotent,
-- no schema step).
local function mountSkinsPerMount(data: any)
	local cosmetics = data.cosmetics
	if type(cosmetics) ~= "table" or type(cosmetics.equipped) ~= "table" then
		return
	end
	if type(cosmetics.mountSkins) ~= "table" then
		cosmetics.mountSkins = {}
	end
	local id = cosmetics.equipped.mountskin
	if id == nil then
		return
	end
	local def = if type(id) == "string" then Cosmetics.get(id) else nil
	if def and def.kind == "mountskin" and def.mount and cosmetics.mountSkins[def.mount] == nil then
		cosmetics.mountSkins[def.mount] = def.id
	end
	cosmetics.equipped.mountskin = nil
end

-- Owner 2026-12-15 (audit R01 teleporty P2): the old dungeon stones of a character become the Stone of Travel and its
-- everlasting copy (Logic/StoneRenames, idempotent, no schema step). A single stone that led to one boss dungeon counts
-- its cave as visited, so the Stone of Travel still goes there (an everlasting one keeps the place itself).
local function renameStones(character: any)
	local lists = { character.inventory }
	local quests = character.quests
	if type(quests) == "table" and type(quests.side) == "table" and type(quests.side.active) == "table" then
		for _, entry in quests.side.active do
			if type(entry) == "table" then
				table.insert(lists, entry.choice)
			end
		end
	end
	for _, list in lists do
		if type(list) ~= "table" then
			continue
		end
		for _, item in list do
			local cave = StoneRenames.caveOf(item)
			if StoneRenames.apply(item) and cave and item.id == "stone_map" then
				if type(character.visitedMaps) ~= "table" then
					character.visitedMaps = {}
				end
				character.visitedMaps[cave] = true
			end
		end
	end
end

-- Owner 2026-12-25: item looks (S154) are gone. A save from before loses the account's collection and the look put on
-- an item (`tm`), so the item shows its own model again. Runs on every load (idempotent, no schema step): a mail or an
-- auction from before may still bring an item with `tm`, which nothing reads.
local function dropItemLooks(data: any)
	data.transmog = nil
	local function clear(list: any)
		if type(list) == "table" then
			for _, item in list do
				if type(item) == "table" then
					item.tm = nil
				end
			end
		end
	end
	for _, character in data.characters do
		if type(character) == "table" then
			clear(character.equipment)
			clear(character.inventory)
			local quests = character.quests
			if type(quests) == "table" and type(quests.side) == "table" and type(quests.side.active) == "table" then
				for _, entry in quests.side.active do
					if type(entry) == "table" then
						clear(entry.choice)
					end
				end
			end
		end
	end
	if type(data.deposit) == "table" then
		clear(data.deposit.items)
	end
end

-- Owner 2026-12-25: exact places of the world map are found on the way; a character from before keeps every place of the
-- lands it has been to. Runs once, before reconcile adds the empty field: a new character has it from the template (no
-- schema step).
local function rememberPlaces(character: any)
	if type(character.foundPlaces) ~= "table" then
		character.foundPlaces =
			WorldAtlas.fromVisited(if type(character.visitedMaps) == "table" then character.visitedMaps else {})
	end
end

-- Upgrades and reconciles account data in place. Returns the list of applied migration numbers.
function AccountSchema.migrate(data: any, newId: (() -> string)?): { number }
	local counter = 0
	local makeId = newId or function(): string
		counter += 1
		return `migrated-{counter}`
	end
	local applied = {}
	local schema = tonumber(data.schema) or 1
	while schema < AccountSchema.CURRENT do
		schema += 1
		local migration = MIGRATIONS[schema]
		if migration then
			migration(data, makeId)
		end
		table.insert(applied, schema)
	end
	data.schema = AccountSchema.CURRENT

	TableUtil.reconcile(data, AccountSchema.accountTemplate())
	mountSkinsPerMount(data)
	local template = AccountSchema.characterTemplate()
	for _, character in data.characters do
		if type(character) == "table" then
			-- owner 2026-12-15: mount levels 1..10 -> the tiers' 1..5 once (before reconcile adds `v`; no schema step)
			MountRules.migrateState(character.mounts)
			rememberPlaces(character)
			TableUtil.reconcile(character, template)
			-- S102: every load recounts the story from mainLast / the active quest, so inserted story quests need no
			-- migration (Logic/StoryProgress)
			StoryProgress.apply(character.quests)
			-- owner 2026-10-20: a weapon carries only skill effects of its own pool (a bow had a crossbow effect); every
			-- load brings the Legendary / Mythic items to the rule (Logic/ItemEffects.migrateItem, idempotent), so no
			-- schema step
			local classId = if type(character.class) == "string" then character.class else nil
			legendItems(character.equipment, classId)
			legendItems(character.inventory, classId)
			stackRarity(character.inventory)
			renameStones(character)
			-- alchemia: kociol (2026-12-15): unknown recipes and broken numbers out of the cauldron state (idempotent)
			character.cauldron = Experiment.sanitize(character.cauldron)
		end
	end
	if type(data.deposit) == "table" then
		legendItems(data.deposit.items, nil)
		stackRarity(data.deposit.items)
		StoneRenames.applyAll(data.deposit.items)
	end
	dropItemLooks(data)
	return applied
end

-- Exposed for tests.
AccountSchema._migrations = MIGRATIONS

return AccountSchema
