--!strict
-- Small wiki data files (S34): rarities, elements, classes, stats, progression, mechanics, titles, blessings,
-- cosmetics (no prices), fish, gathering, alchemy recipes. Every number comes from src/shared/Data or a Logic
-- function; names through Names (Util/Locale).

local Blessings = require("../../src/shared/Data/Blessings")
local Classes = require("../../src/shared/Data/Classes")
local Clean = require("./Clean")
local Combat = require("../../src/shared/Data/Combat")
local Activities = require("./Activities")
local AreaAdvice = require("../../src/shared/Logic/AreaAdvice")
local Config = require("../../src/shared/Config")
local Cosmetics = require("../../src/shared/Data/Cosmetics")
local Elements = require("../../src/shared/Data/Elements")
local Damage = require("../../src/shared/Logic/Damage")
local Exp = require("../../src/shared/Logic/Exp")
local KeybindData = require("../../src/shared/Data/Keybinds")
local Keybinds = require("../../src/shared/Logic/Keybinds")
local LevelBand = require("../../src/shared/Logic/LevelBand")
local Maps = require("../../src/shared/Data/Maps")
local PvpRules = require("../../src/shared/Logic/PvpRules")
local Families = require("../../src/shared/Data/Families")
local Fish = require("../../src/shared/Data/Fish")
local Guild = require("../../src/shared/Logic/Guild")
local GuildSkills = require("../../src/shared/Data/GuildSkills")
local GuildProgress = require("../../src/shared/Data/GuildProgress")
local GuildBanners = require("../../src/shared/Data/GuildBanners")
local GuildBank = require("../../src/shared/Logic/GuildBank")
local Bestiary = require("../../src/shared/Data/Bestiary")
local MapMarkers = require("../../src/shared/Logic/MapMarkers")
local Auction = require("../../src/shared/Logic/Auction")
local Market = require("../../src/shared/Data/Market")
local GatherNodes = require("../../src/shared/Data/GatherNodes")
local Places = require("./Places")
local Potions = require("../../src/shared/Logic/Potions")
local Items = require("../../src/shared/Data/Items")
local Names = require("./Names")
local PartyLoot = require("../../src/shared/Logic/PartyLoot")
local Progression = require("../../src/shared/Data/Progression")
local Rarities = require("../../src/shared/Data/Rarities")
local Recipes = require("../../src/shared/Data/Recipes")
local Schema = require("./Schema")
local StatCalc = require("../../src/shared/Logic/StatCalc")
local Stats = require("../../src/shared/Data/Stats")
local Titles = require("../../src/shared/Data/Titles")
local UiPalette = require("../../src/shared/Data/UiPalette")
local ArenaData = require("../../src/shared/Data/Arena")
local Leaderboards = require("../../src/shared/Data/Leaderboards")
local ScheduledEvents = require("../../src/shared/Data/ScheduledEvents")
local World = require("./World")

local S = Schema
local arr, map, rec, enum = S.arr, S.map, S.rec, S.enum

local Basics = {}

-- Config keys the wiki may show (docs/WIKI.md §1): listed one by one, never a pattern. Never RespawnNowCost.
Basics.CONFIG_KEYS = {
	"MaxLevel",
	"CombatTimeout",
	"RespawnBase",
	"RespawnPerLevel",
	"FastRespawnMultiplier",
	"DeathChoiceTimeout",
	"RespawnShieldSeconds",
	"RespawnHereGoldPerLevel",
	"RespawnSearchRadius",
	"PvpToggleDelay",
	"PvpCombatLock",
	"PvpCcMultiplier",
	"PvpKillCredit",
	"DuelCountdown",
	"DuelTimeLimit",
	"DuelInviteSeconds",
	"TradeRange",
	"TradeConfirmDelay",
	"TradeInviteSeconds",
	"LootLifetime",
	"PotionCooldown",
	"DefaultCapacity",
}

-- Schemas ----------------------------------------------------------------------------------------------------

local Amount = rec("Amount", { id = "ref:items", n = "int", ["alt?"] = "ref:items", ["altMax?"] = "int" })
local AmountRange = rec("AmountRange", { id = "ref:items", min = "int", max = "int", ["chance?"] = "number" })

S.file(
	"rarities",
	rec("RaritiesFile", {
		rarities = arr(rec("Rarity", {
			id = "int",
			key = enum("RarityKey"),
			name = "name",
			short = "name",
			color = "color",
			textColor = "color",
			bonusMin = "int",
			bonusMax = "int",
			legendaryEffects = "int", -- S134g: skill effects (were legendaryLines / mythicLines)
			mythicEffects = "int",
			baseMul = "number",
			rangeMul = "number",
			sellMul = "number",
			bindOnPickup = "bool",
			dismantle = arr(AmountRange),
		})),
		sources = map(rec("DropSource", {
			chance = "number",
			min = "int",
			max = "int",
			["extra?"] = "number",
			cap = enum("RarityKey"),
			weights = map("number"),
		})),
		upgradeStatPerLevel = "number",
	})
)

S.file(
	"elements",
	rec("ElementsFile", {
		elements = arr(rec("Element", { id = enum("ElementId"), name = "name", color = "color", weapon = "bool" })),
		default = enum("ElementId"),
	})
)

S.file(
	"classes",
	rec("ClassesFile", {
		classes = arr(rec("ClassInfo", {
			id = enum("ClassId"),
			order = "int",
			name = "name",
			role = "name",
			desc = "name",
			mainStats = arr("string"),
			resource = "string",
			startStats = map("int"),
			weaponTypes = arr("string"),
			offhandTypes = arr("string"),
			basicAttack = rec("BasicAttack", { kind = "string", ranged = "bool", style = "string" }),
			color = "color",
			icon = "string",
			startingGear = arr("ref:items"),
		})),
	})
)

S.file(
	"stats",
	rec("StatsFile", {
		stats = arr(rec("StatInfo", {
			id = "string",
			name = "name",
			group = "string",
			format = "string",
			decimals = "int",
			["cap?"] = "number",
			order = "int",
		})),
		groups = arr(rec("StatGroupInfo", { id = "string", name = "name" })),
		primary = arr("string"),
		primaryNames = map("name"),
		formula = "data",
	})
)

S.file(
	"progression",
	rec("ProgressionFile", {
		expToNext = arr(rec("LevelExp", { level = "int", exp = "int", total = "int" })),
		levelDiff = arr(rec("LevelDiff", { diff = "int", multiplier = "number" })),
		variantExp = map("number"),
		statPointsPerLevel = "int",
		maxLevel = "int",
		-- S42: EXP of a monster per level and variant, the best hunting area of every level, level-gap rules
		monsterExp = arr(rec("MonsterExpRow", { level = "int", exp = map("number") })),
		bestArea = arr(rec("BestArea", { level = "int", map = "ref:maps", area = "ref:areas" })),
		levelDiffRules = rec("LevelDiffRules", {
			freeDiff = "number",
			penaltyPerLevel = "number",
			minMultiplier = "number",
			bonusPerLevel = "number",
			maxBonus = "number",
		}),
		-- a party's share of a monster's EXP (Logic/PartyLoot.expShares), % for each of n fighting members
		party = rec("PartyExp", {
			shares = arr(rec("PartyShare", { members = "int", pct = "number" })),
			carryGap = "int",
			fallenSeconds = "int",
			range = "int",
			varietyPerClass = "number",
			varietyMax = "number",
		}),
	})
)

S.file(
	"mechanics",
	rec("MechanicsFile", {
		combat = "data",
		formula = "data",
		config = map("number"),
		-- owner 2026-10-20 / S157: the level lock on Elites, Elites II and dungeon bosses (Config.LevelLock.gap)
		levelLockGap = "int",
		levelLockElite2 = "int", -- the same for an Elite II (byVariant)
		-- Config.PvpProtection: who is protected from other players outside duels and the arena
		pvpProtection = rec("PvpProtection", { gap = "int", provokeSeconds = "int", noviceLevel = "int", redGap = "int" }),
		-- the weekly ranking (Data/Leaderboards WEEK_*): no amounts of Dragon Shards
		weekRanking = rec("WeekRanking", {
			minLevel = "int",
			dayCap = "int",
			goals = arr(rec("WeekGoal", { id = "string", points = "int", ["goldPerLevel?"] = "int" })),
			topPct = "int",
			mailTop = "int", -- places that get Dragon Shards by mail
			guildTop = "int",
		}),
		zones = map(rec("ZoneInfo", { name = "name", rule = "name", color = "color" })),
		variants = map(rec("VariantInfo", {
			["name?"] = "name",
			levelAdd = "number",
			hpMul = "number",
			dmgMul = "number",
			scale = "number",
			aggroRange = "number",
			expMul = "number",
			goldMul = "number",
		})),
		["areaProfiles?"] = map(rec("AreaProfileInfo", {
			id = "string",
			icon = "string",
			color = "color",
			name = "name",
			desc = "name",
			sizeWeights = arr("number"),
			respawn = rec("Seconds", { min = "number", max = "number" }),
			hpMul = "number",
			atkMul = "number",
			expMul = "number",
			goldMul = "number",
			itemChanceMul = "number",
			topTierMul = "number",
			materialMul = "number",
		})),
		bossDailyRuns = "int",
		-- S42
		keybinds = arr(rec("KeybindInfo", { id = "string", group = "string", key = "string", name = "name" })),
		levelBands = arr(rec("LevelBandInfo", { band = "string", min = "int", max = "int", color = "color" })),
		reduction = rec("ReductionTable", {
			levels = arr("int"),
			rows = arr(rec("ReductionRow", { defense = "int", values = arr("number") })),
		}),
		pvp = rec("PvpInfo", {
			rows = arr(rec("PvpCase", {
				zone = "string",
				relation = "string",
				attackerPvp = "bool",
				targetPvp = "bool",
				allowed = "bool",
				["reason?"] = "string",
				["reasonName?"] = "name",
			})),
			toggleMatters = map("bool"),
		}),
		-- S43
		guild = rec("GuildInfo", {
			skills = arr(rec("GuildSkillInfo", {
				id = "string",
				icon = "string",
				stat = "string",
				name = "name",
				costs = arr("int"),
				effects = arr("number"),
				desc = arr("name"),
				max = "int", -- the skill's own top level (Expansion stops earlier)
			})),
			-- the feasts: % for `hours`, treasury gold = `gold` + `perMember` x active members, from the guild level
			feasts = arr(rec("GuildFeastInfo", {
				id = "string",
				name = "name",
				stat = "string",
				value = "number",
				hours = "number",
				gold = "int",
				perMember = "int",
				guildLevel = "int",
			})),
			maxLevel = "int",
			rules = map("number"),
			memberLimits = arr("int"),
			-- S159g: `gold` / `items` = the default daily bank limits of the rank (the leader has none: -1)
			ranks = arr(rec("GuildRankInfo", {
				id = "string",
				name = "name",
				can = map("bool"),
				["gold?"] = "int",
				["items?"] = "int",
			})),
			actions = arr("string"),
			-- WIKI-3 (S159g): guild level, guild EXP per activity, weekly goals, vault and banner
			["progress?"] = rec("GuildProgressInfo", {
				maxLevel = "int",
				levels = arr(rec("GuildLevelRow", {
					level = "int",
					exp = "int", -- guild EXP from this level to the next (0 at the top)
					total = "int", -- guild EXP from level 1 to this level
					vault = "int", -- vault slots
					skillLevel = "int", -- the highest guild skill level open
					emblems = "int",
					colours = "int",
				})),
				points = map("int"),
				dailyCap = "int",
				greyGap = "int",
				goals = arr(rec("GuildGoalInfo", {
					id = "string",
					group = "string",
					name = "name",
					desc = "name", -- with the target of a guild of `goalMembers` members
					exp = "int",
				})),
				goalMembers = "int",
				goalGoldBase = "int",
				goalGoldPerLevel = "int",
				claimMin = "int",
				graceHours = "int", -- a new rank takes nothing out of the bank this long
				patrons = "int",
				patronDays = "int",
				leaderAwayDays = "int", -- after so long away the leader can be replaced
				rallyExp = "number",
				rallyGold = "number",
				logMax = "int",
				emblems = arr(rec("GuildEmblemInfo", { id = "string", glyph = "string", level = "int" })),
				colours = arr(rec("GuildColourInfo", { id = "string", name = "name", color = "color", level = "int" })),
			}),
		}),
		market = rec("MarketInfo", {
			auction = rec("AuctionRules", {
				depositPct = "number",
				feePct = "number",
				durations = arr("int"),
				maxListings = "int",
			}),
			mail = rec("MailRules", {
				lifetimeDays = "int",
				maxParcels = "int",
				maxItemsPerParcel = "int",
				-- a player's own letters (Config.PlayerMail)
				letterItems = "int",
				lettersPerDay = "int",
				minLevel = "int",
				strangerLevel = "int",
				feeBase = "int", -- postage in gold: feePerLevel x level, at least feeBase, + feePerItem each (Mail.postage)
				feePerLevel = "int",
				feePerItem = "int",
			}),
			tradeLevel = "int", -- Config.Trade.minLevel
			categories = arr(rec("AuctionCategory", { id = "string", name = "name" })),
			examples = arr(rec("AuctionExample", { gold = "int", deposit = "int", fee = "int", payout = "int" })),
		}),
		-- S54: DEX rating level (StatCalc) and the potion interval of every level (Potions.interval).
		dexRatingLevel = "int",
		potionInterval = arr(rec("PotionInterval", { id = "string", level = "int", seconds = "number" })),
		-- S101: world events, a general description (no reward formulas, chest weights, scale or schedule seconds)
		["worldEvents?"] = rec("WorldEventsInfo", {
			intervalMin = "number",
			minute = "number", -- audit R01 P2: the fixed start minute (was jitterMin)
			warnMin = "number",
			kinds = arr(rec("WorldEventKind", {
				id = "string",
				name = "name",
				desc = "name",
				glyph = "string",
				durationMin = "number",
				["waves?"] = "int",
			})),
			minSharePct = "number",
			maxLevelAbove = "int",
			failPct = "number",
			chestMax = "name",
			regions = arr("name"),
		}),
		-- WIKI-3 (S151c): the bestiary of the achievements window (tiers, points, what a tier shows, the family bonus,
		-- the regions with their entries and titles)
		bestiary = rec("BestiaryInfo", {
			monsterTiers = arr("int"),
			bossTiers = arr("int"),
			monsterPoints = arr("int"),
			bossPoints = arr("int"),
			reveal = map("int"), -- what -> tier that shows it
			familyPct = "number",
			familyCap = "number",
			regions = arr(rec("BestiaryRegion", {
				id = "string",
				map = "ref:maps",
				monsters = "int",
				bosses = "int",
				points = "int", -- all tiers of every entry
				["title?"] = "ref:titles",
			})),
		}),
		-- WIKI-3 (map 2026-10-21): the symbol categories of the world map and the minimap (Logic/MapMarkers)
		mapCategories = arr(rec("MapCategory", {
			id = "string",
			glyph = "string",
			shape = "string",
			color = "color",
			name = "name",
			live = "bool", -- a moving marker (party, own marks, quest target, world event)
			["art?"] = "string", -- its picture in the interface atlases
		})),
	})
)

S.file(
	"titles",
	rec("TitlesFile", {
		titles = arr(rec("Title", {
			id = "string",
			name = "name",
			color = "color",
			-- S131: `value` for counted conditions, `tier` for an arena season tier, `days` for a timed title; S148:
			-- `path` for a direction title (kind "mainPath": the leading direction, Paths.mainOf)
			req = rec("TitleReq", {
				kind = "string",
				["value?"] = "int",
				["tier?"] = "string",
				["days?"] = "int",
				["path?"] = "string",
				-- WIKI-3: the achievement that gives the title (kind "achievement") with its goal
				["name?"] = "name",
				["desc?"] = "name",
			}),
		})),
	})
)

S.file(
	"blessings",
	rec("BlessingsFile", {
		blessings = arr(rec("Blessing", {
			id = "string",
			line = "string",
			rarity = enum("RarityKey"),
			name = "name",
			item = "ref:items",
			stats = map("number"),
		})),
		lines = arr("string"),
		duration = "int",
		elixirs = arr(rec("Elixir", { stat = "string", name = "name" })),
		elixirDuration = "int",
		elixirValue = "number",
		oilDuration = "int", -- weapon oils (items oil_<family>): seconds and % damage against the family
		oilValue = "number",
		oils = arr(rec("WeaponOil", { item = "ref:items", family = "name", level = "int" })),
	})
)

S.file(
	"cosmetics",
	rec("CosmeticsFile", {
		cosmetics = arr(rec("Cosmetic", {
			id = "string",
			kind = "string",
			name = "name",
			["desc?"] = "name",
			icon = "string",
			color = "color",
			["color2?"] = "color",
			["parts?"] = arr("string"), -- S43: outfit accessories
			["flies?"] = "bool", -- S43: pets
			["class?"] = enum("ClassId"), -- S132: the class a class outfit is for
		})),
		kinds = arr(rec("CosmeticKind", { id = "string", ["name?"] = "name" })),
		-- S43: wardrobe and shop texts of the game
		texts = rec("CosmeticTexts", { hint = "name", pack = "name", wardrobe = "name" }),
	})
)

S.file(
	"fish",
	rec("FishFile", {
		spots = arr(rec("FishSpot", {
			id = "string",
			chestChance = "number",
			fish = arr(rec("FishCatch", {
				id = "ref:items",
				weight = "number",
				chance = "number",
				rarity = enum("RarityKey"),
				zone = "number",
				speed = "number",
			})),
			-- 2026-12-27: what only a rod that reaches the spot's water brings up (Activities.fishSpot)
			name = "name",
			level = "int",
			water = "string",
			deep = Activities.FishDeep,
			finds = Activities.FishFinds,
			legendary = "ref:items", -- shoals only
		})),
		chest = rec("FishChest", { gold = "int", loot = arr(AmountRange) }),
		rods = Activities.Rods,
		rules = Activities.FishRules,
	})
)

S.file(
	"gather",
	rec("GatherFile", {
		nodes = arr(rec("GatherNode", {
			id = "string",
			name = "name",
			category = "string",
			["tool?"] = "ref:items",
			level = "int",
			time = "number",
			respawn = "number",
			color = "color",
			shape = "string",
			["spot?"] = "string",
			loot = arr(AmountRange),
		})),
		placements = map(arr(Places.Placement)), -- S37: where nodes are on the region maps
	})
)

S.file(
	"recipes",
	rec("RecipesFile", {
		recipes = arr(rec("AlchemyRecipe", {
			id = "string",
			group = "string",
			level = "int",
			gold = "int",
			time = "number",
			result = Amount,
			ingredients = arr(Amount),
		})),
		groups = arr(rec("RecipeGroup", { id = "string", ["name?"] = "name" })),
		queueSlots = "int",
	})
)

-- Builders ---------------------------------------------------------------------------------------------------

function Basics.rarityKey(id: number): string
	return Rarities.get(id).key
end

function Basics.rarities(_ctx: any): any
	local list = {}
	for _, r in Rarities.list do
		table.insert(list, {
			id = r.id,
			key = r.key,
			name = Names.of(r.nameKey),
			short = Names.of(r.shortKey),
			color = r.hex,
			textColor = r.textHex,
			bonusMin = r.bonusMin,
			bonusMax = r.bonusMax,
			legendaryEffects = r.legendaryEffects,
			mythicEffects = r.mythicEffects,
			baseMul = r.baseMul,
			rangeMul = r.rangeMul,
			sellMul = r.sellMul,
			bindOnPickup = r.bindOnPickup,
			dismantle = Clean.clean(r.dismantle),
		})
	end
	local sources = {}
	for _, variant in Clean.keys(Rarities.itemDrops) do
		local drops = Rarities.itemDrops[variant]
		local weights = Rarities.dropWeights[variant] or {}
		local total = 0
		for _, w in weights do
			total += w
		end
		local shares = {}
		for rarity, w in weights do
			shares[Basics.rarityKey(rarity)] = w / total
		end
		sources[variant] = {
			chance = drops.chance,
			min = drops.min,
			max = drops.max,
			extra = drops.extra,
			cap = Basics.rarityKey(Rarities.cap[variant] or Rarities.COMMON),
			weights = shares,
		}
	end
	return { rarities = list, sources = sources, upgradeStatPerLevel = Rarities.upgradeStatPerLevel }
end

function Basics.elements(_ctx: any): any
	local list = {}
	for _, id in Clean.keys(Elements.COLORS) do
		table.insert(list, {
			id = id,
			name = Names.of(Elements.nameKey(id)),
			color = Elements.COLORS[id],
			weapon = Elements.isWeaponElement(id),
		})
	end
	return { elements = list, default = Elements.DEFAULT }
end

function Basics.classes(_ctx: any): any
	local list = {}
	for i, id in Classes.order do
		local c = Classes.get(id) :: Classes.ClassDef
		table.insert(list, {
			id = id,
			order = i,
			name = Names.of(c.nameKey),
			role = Names.of(c.roleKey),
			desc = Names.of(c.descKey),
			mainStats = Clean.clean(c.mainStats),
			resource = c.resource,
			startStats = Clean.clean(c.startStats),
			weaponTypes = Clean.clean(c.weaponTypes),
			offhandTypes = Clean.clean(c.offhandTypes),
			basicAttack = Clean.pick(c.basicAttack :: any, { "kind", "ranged", "style" }),
			color = c.color,
			icon = c.icon,
			startingGear = Clean.clean(Items.startingGear[id] or {}),
		})
	end
	return { classes = list }
end

function Basics.stats(_ctx: any): any
	local list = {}
	for _, def in Stats.list do
		table.insert(list, {
			id = def.id,
			name = Names.of(def.nameKey),
			group = def.group,
			format = def.format,
			decimals = def.decimals,
			cap = def.cap,
			order = def.order,
		})
	end
	-- S41: names of the primary stats (class pages: main and starting stats).
	local primaryNames = {}
	for _, id in Stats.primary do
		primaryNames[id] = Names.of(`stat.{id}`)
	end
	local groups = {}
	for _, id in Stats.groups do
		table.insert(groups, { id = id, name = Names.of(`statGroup.{id}`) })
	end
	return {
		stats = list,
		groups = groups,
		primary = Clean.clean(Stats.primary),
		primaryNames = primaryNames,
		formula = Clean.clean(Stats.Formula),
	}
end

function Basics.progression(_ctx: any): any
	local levels = {}
	local total = 0
	for level = 1, Config.MaxLevel - 1 do
		local need = Exp.expToNext(level)
		total += need
		table.insert(levels, { level = level, exp = need, total = total })
	end
	local diffs = {}
	for diff = -10, 20 do
		local player = 50
		table.insert(diffs, { diff = diff, multiplier = Exp.levelDiffMultiplier(player, player + diff) })
	end
	return {
		expToNext = levels,
		levelDiff = diffs,
		variantExp = Clean.clean(Progression.variantMultiplier),
		statPointsPerLevel = Progression.statPointsPerLevel,
		maxLevel = Config.MaxLevel,
		monsterExp = Basics.monsterExp(),
		bestArea = Basics.bestArea(),
		levelDiffRules = {
			freeDiff = Progression.freeDiff,
			penaltyPerLevel = Progression.penaltyPerLevel,
			minMultiplier = Progression.minMultiplier,
			bonusPerLevel = Progression.bonusPerLevel,
			maxBonus = Progression.maxBonus,
		},
		party = {
			shares = Basics.partyShares(),
			carryGap = Progression.partyCarryGap,
			fallenSeconds = Progression.partyFallenSeconds,
			range = Progression.partyRange,
			varietyPerClass = Progression.varietyPerClass,
			varietyMax = Progression.varietyMax,
		},
	}
end

-- What each of n members of one level who all fight gets of a monster's EXP, before the class bonus.
function Basics.partyShares(): { any }
	local out = {}
	for members = 1, Config.PartyFinder.maxMembers do
		table.insert(out, { members = members, pct = math.round(PartyLoot.poolMul(members) / members * 100) })
	end
	return out
end

Basics.MONSTER_EXP_VARIANTS = { "normal", "elite", "elite2", "boss" }

-- Exp.monsterExp on levels 1, 10, 20, ..., MaxLevel for every variant (S42).
function Basics.monsterExp(): { any }
	local out = {}
	local levels = { 1 }
	for level = 10, Config.MaxLevel, 10 do
		table.insert(levels, level)
	end
	for _, level in levels do
		local exp = {}
		for _, v in Basics.MONSTER_EXP_VARIANTS do
			exp[v] = Exp.monsterExp(level, v :: any)
		end
		table.insert(out, { level = level, exp = exp })
	end
	return out
end

-- Region maps sorted by their minimum level.
function Basics.regionMaps(): { any }
	local regions = {}
	for _, id in Clean.keys(Maps.byId) do
		local m = (Maps.byId :: any)[id]
		if World.mapKind(m) == "region" then
			table.insert(regions, m)
		end
	end
	table.sort(regions, function(a, b)
		return a.minLevel < b.minLevel or (a.minLevel == b.minLevel and a.id < b.id)
	end)
	return regions
end

-- Best region area for every level (S42): among the region maps whose range holds the level, AreaAdvice.best
-- of the map whose area is recommended and nearest by its range middle (the later map on a tie).
function Basics.bestArea(): { any }
	local regions = Basics.regionMaps()
	local out = {}
	for level = 1, Config.MaxLevel do
		local best, bestMap, bestScore = nil, nil, math.huge
		for _, m in regions do
			if level >= m.minLevel and level <= m.maxLevel then
				local area = AreaAdvice.best(level, m.id)
				if area then
					local score = math.abs((area.lv[1] + area.lv[2]) / 2 - level)
					if not AreaAdvice.isRecommended(area, level) then
						score += 1000
					end
					if score <= bestScore then
						best, bestMap, bestScore = area, m.id, score
					end
				end
			end
		end
		if not best and #regions > 0 then
			local nearest = if level < regions[1].minLevel then regions[1] else regions[#regions]
			best, bestMap = AreaAdvice.best(level, nearest.id), nearest.id
		end
		if best then
			table.insert(out, { level = level, map = bestMap, area = best.id })
		end
	end
	return out
end

-- Zone colours from Data/UiPalette.zone (S135; S136 removed the old reading of Theme.luau as text).
function Basics.zoneColors(): { [string]: string }
	local out = {}
	for _, zone in { "green", "yellow", "red" } do
		out[zone] = string.upper((UiPalette.zone :: any)[zone])
	end
	return out
end

-- S54: the potion interval at every level (rounded to 0.1 s for the wiki only); id = the level for <Stat> paths.
function Basics.potionInterval(): { any }
	local rows = {}
	for level = 1, Config.MaxLevel do
		table.insert(rows, {
			id = tostring(level),
			level = level,
			seconds = math.floor(Potions.interval(level) * 10 + 0.5) / 10,
		})
	end
	return rows
end

function Basics.weekRanking(): any
	local goals = {}
	for i, tier in Leaderboards.WEEK_TIERS do
		table.insert(goals, { id = tostring(i), points = tier.points, goldPerLevel = tier.goldPerLevel })
	end
	return {
		minLevel = Leaderboards.WEEK_POINTS.minLevel,
		dayCap = Leaderboards.WEEK_POINTS.dayCap,
		goals = goals,
		topPct = Leaderboards.WEEK_REWARDS.topPct,
		mailTop = Leaderboards.WEEK_REWARDS.band.to,
		guildTop = Config.Leaderboard.guildTop,
	}
end

function Basics.mechanics(ctx: any): any
	local config = {}
	for _, key in Basics.CONFIG_KEYS do
		local value = (Config :: any)[key]
		assert(type(value) == "number", `Config.{key} is not a number`)
		config[key] = value
	end
	local colors = Basics.zoneColors()
	local zones = {}
	for _, zone in { "green", "yellow", "red" } do
		zones[zone] = { name = Names.of(`zone.{zone}`), rule = Names.of(`pvp.rules.{zone}`), color = colors[zone] }
	end
	local variants = {}
	for _, v in Clean.keys(Combat.variants) do
		local mods = (Combat.variants :: any)[v]
		variants[v] = {
			name = Names.opt(`variant.{v}`),
			levelAdd = mods.levelAdd,
			hpMul = mods.hpMul,
			dmgMul = mods.dmgMul,
			scale = mods.scale,
			aggroRange = mods.aggroRange,
			expMul = (Progression.variantMultiplier :: any)[v] or 1,
			goldMul = (Combat.goldVariantMultiplier :: any)[v] or 1,
		}
	end
	local profiles = nil
	if ctx.features.areaProfiles then
		local AreaProfiles = (require :: any)("../../src/shared/Data/AreaProfiles")
		profiles = {}
		for _, id in AreaProfiles.order do
			local p = AreaProfiles.get(id)
			profiles[id] = {
				id = id,
				icon = p.icon,
				color = p.color,
				name = Names.of(p.nameKey),
				desc = Names.of(p.descKey),
				sizeWeights = {
					p.sizeWeights[1] or 0,
					p.sizeWeights[2] or 0,
					p.sizeWeights[3] or 0,
					p.sizeWeights[4] or 0,
				},
				respawn = { min = p.respawn.min, max = p.respawn.max },
				hpMul = p.hpMul,
				atkMul = p.atkMul,
				expMul = p.expMul,
				goldMul = p.goldMul,
				itemChanceMul = p.itemChanceMul,
				topTierMul = p.topTierMul,
				materialMul = p.materialMul,
			}
		end
	end
	return {
		combat = Clean.clean(Combat),
		formula = Clean.clean(Stats.Formula),
		config = config,
		levelLockGap = Config.LevelLock.gap,
		levelLockElite2 = Config.LevelLock.byVariant.elite2,
		pvpProtection = {
			gap = Config.PvpProtection.gap,
			provokeSeconds = Config.PvpProtection.provokeSeconds,
			noviceLevel = Config.PvpProtection.noviceLevel,
			redGap = PvpRules.RED_LEVEL_GAP,
		},
		weekRanking = Basics.weekRanking(),
		zones = zones,
		variants = variants,
		areaProfiles = profiles,
		bossDailyRuns = (Config :: any).Boss and (Config :: any).Boss.dailyRuns or 1,
		keybinds = Basics.keybinds(),
		levelBands = Basics.levelBands(),
		reduction = Basics.reduction(),
		pvp = Basics.pvp(),
		guild = Basics.guild(),
		market = Basics.market(),
		dexRatingLevel = StatCalc.dexRatingLevel(),
		potionInterval = Basics.potionInterval(),
		worldEvents = if ctx.features.worldEvents then Basics.worldEvents() else nil,
		bestiary = Basics.bestiary(ctx),
		mapCategories = Basics.mapCategories(),
	}
end

-- WIKI-3 (S151c): the in-game bestiary in general (Data/Bestiary); region titles only when published.
function Basics.bestiary(ctx: any): any
	local Achievements = (require :: any)("../../src/shared/Data/Achievements")
	local regions = {}
	for _, region in Bestiary.REGIONS do
		local monsters, bosses, points = 0, 0, 0
		for _, entry in Bestiary.forRegion(region) do
			if entry.boss then
				bosses += 1
			else
				monsters += 1
			end
			for _, p in entry.points do
				points += p
			end
		end
		local ach = Achievements.get(`bestiary_{region}`)
		local title = ach and ach.reward and ach.reward.title
		table.insert(regions, {
			id = region,
			map = region,
			monsters = monsters,
			bosses = bosses,
			points = points,
			title = if title and not ctx.hidden[title] then title else nil,
		})
	end
	return {
		monsterTiers = table.clone(Bestiary.TIERS.monster),
		bossTiers = table.clone(Bestiary.TIERS.boss),
		monsterPoints = table.clone(Bestiary.POINTS.monster),
		bossPoints = table.clone(Bestiary.POINTS.boss),
		reveal = table.clone(Bestiary.REVEAL),
		familyPct = Bestiary.FAMILY_PCT,
		familyCap = Bestiary.FAMILY_CAP,
		regions = regions,
	}
end

-- WIKI-3: the symbol categories of the world map in filter order (glyph, shape, colour, name).
function Basics.mapCategories(): any
	local out = {}
	for _, c in MapMarkers.CATEGORIES do
		table.insert(out, {
			id = c.id,
			glyph = c.glyph,
			shape = c.shape,
			color = (UiPalette.map :: any)[c.color], -- hex text
			name = Names.of(`worldmap.cat.{c.id}`),
			live = c.overlay == true,
			art = if c.art then (string.gsub(c.art, "^hudicons/", "")) else nil,
		})
	end
	return out
end

-- S101: world events in general, explicitly picked fields of Data/WorldEvents (never the whole module: no reward
-- formulas, chest weights, scale, thresholds in HP or schedule details). S134c: the chest's best rarity from the data
-- (no new field: the Legendary chance stays off the wiki, the key guard of S83).
function Basics.worldEvents(): any
	local WorldEvents = (require :: any)("../../src/shared/Data/WorldEvents")
	local kinds = {}
	for _, id in WorldEvents.order do
		local def = WorldEvents.kinds[id]
		table.insert(kinds, {
			id = id,
			name = Names.of(def.nameKey),
			desc = Names.of(def.descKey),
			glyph = def.glyph,
			durationMin = def.duration / 60,
			waves = def.phases, -- S134d: the Invasion's intensity phases (the key keeps its S101 name)
		})
	end
	local chestTop = 0
	for rarity, weight in WorldEvents.reward.chest.rarity :: { [number]: number } do
		if weight > 0 then
			chestTop = math.max(chestTop, rarity)
		end
	end
	local regions = {}
	for _, mapId in WorldEvents.regions do
		local map = Maps.get(mapId)
		assert(map, `worldEvents: unknown region {mapId}`)
		table.insert(regions, Names.of(map.nameKey))
	end
	return {
		-- owner 2026-12-27: fixed starts at :minute, each kind every 4 h (Logic/EventCalendar)
		intervalMin = WorldEvents.schedule.hours.invasion.every * 60,
		minute = WorldEvents.schedule.minute,
		warnMin = WorldEvents.schedule.warn / 60,
		kinds = kinds,
		minSharePct = WorldEvents.share.min * 100,
		maxLevelAbove = WorldEvents.share.maxLevelAbove,
		failPct = WorldEvents.reward.failMul * 100,
		chestMax = Names.of(Rarities.get(chestTop).nameKey),
		regions = regions,
	}
end

Basics.GUILD_ACTIONS = {
	"deposit",
	"invite",
	"kick",
	"motd",
	"upgrade",
	"promote",
	"withdrawGold", -- S159g
	"putItem", -- S159g
	"takeItem", -- S159g
	"settings",
	"transfer",
	"disband",
}

-- Guild skills with their effect and cost on every level, rules, member limits and rank permissions (S43).
function Basics.guild(): any
	local skills = {}
	for _, def in GuildSkills.list do
		local effects, desc = {}, {}
		local max = Guild.skillMax(def.id)
		for n = 1, max do
			local value = Guild.skillEffect(def.id, n)
			table.insert(effects, value)
			table.insert(desc, Names.of(def.descKey, { value = value }))
		end
		table.insert(skills, {
			id = def.id,
			icon = def.icon,
			stat = def.stat,
			name = Names.of(def.nameKey),
			costs = table.move(def.costs, 1, max, 1, {}),
			max = max,
			effects = effects,
			desc = desc,
		})
	end
	local rules = {}
	for key, value in GuildSkills.Rules :: any do
		if key ~= "maxDeposit" then
			rules[key] = value
		end
	end
	-- the guild board: requests one character may have waiting, and for how many days
	rules.askMax = Config.GuildRecruit.askMax
	rules.requestDays = Config.GuildRecruit.requestDays
	local limits = {}
	for n = 0, Guild.skillMax("expansion") do
		table.insert(limits, Guild.memberLimit({ expansion = n }))
	end
	local ranks = {}
	for _, rank in Guild.RANKS do
		local can = {}
		for _, action in Basics.GUILD_ACTIONS do
			can[action] = Guild.can(rank, action :: any)
		end
		local defaults = (GuildProgress.RANK_DEFAULTS :: any)[rank]
		table.insert(ranks, {
			id = rank,
			name = Names.of(`guild.rank.{rank}`),
			can = can,
			gold = if rank == "leader" then -1 elseif defaults then defaults.gold else nil,
			items = if rank == "leader" then -1 elseif defaults then defaults.items else nil,
		})
	end
	local feasts = {}
	for _, f in GuildSkills.feasts do
		table.insert(feasts, {
			id = f.id,
			name = Names.of(f.nameKey),
			stat = f.stat,
			value = f.value,
			hours = f.hours,
			gold = f.cost,
			perMember = f.perMember,
			guildLevel = f.guildLevel,
		})
	end
	return {
		skills = skills,
		feasts = feasts,
		maxLevel = GuildSkills.MAX_LEVEL,
		rules = rules,
		memberLimits = limits,
		ranks = ranks,
		actions = table.clone(Basics.GUILD_ACTIONS),
		progress = Basics.guildProgress(),
	}
end

-- WIKI-3 (S159g): a goal's text for a guild of this many members (Logic/GuildProgress rounds the same way).
Basics.GUILD_GOAL_MEMBERS = 10

-- WIKI-3 (S159g): the guild level table, EXP per activity, the weekly goals, the vault and the banner. The Dragon
-- Shards of a goal never leave (S131: no shard amounts on the wiki).
function Basics.guildProgress(): any
	local R = GuildProgress.Rules
	local levels = {}
	local total = 0
	for level = 1, GuildProgress.MAX_LEVEL do
		local skillLevel = 0
		for n = 1, GuildSkills.MAX_LEVEL do
			if Guild.skillUnlock(n) <= level then
				skillLevel = n
			end
		end
		local emblems, colours = 0, 0
		for _, e in GuildBanners.EMBLEMS do
			if e.level <= level then
				emblems += 1
			end
		end
		for _, c in GuildBanners.COLOURS do
			if c.level <= level then
				colours += 1
			end
		end
		local exp = GuildProgress.LEVEL_EXP[level] or 0
		table.insert(levels, {
			level = level,
			exp = exp,
			total = total,
			vault = GuildBank.vaultSize({ exp = total }),
			skillLevel = skillLevel,
			emblems = emblems,
			colours = colours,
		})
		total += exp
	end
	local goals = {}
	local members = Basics.GUILD_GOAL_MEMBERS
	for _, g in GuildProgress.GOALS do
		local target = math.max(g.min, g.perMember * members)
		target = math.ceil(target / g.step) * g.step
		table.insert(goals, {
			id = g.id,
			group = g.group,
			name = Names.of(g.nameKey),
			desc = Names.of(g.descKey, { n = target }),
			exp = g.exp,
		})
	end
	local emblems = {}
	for _, e in GuildBanners.EMBLEMS do
		table.insert(emblems, { id = e.id, glyph = e.glyph, level = e.level })
	end
	local colours = {}
	for _, c in GuildBanners.COLOURS do
		table.insert(colours, { id = c.id, name = Names.of(c.nameKey), color = c.hex, level = c.level })
	end
	return {
		maxLevel = GuildProgress.MAX_LEVEL,
		levels = levels,
		points = table.clone(GuildProgress.POINTS),
		dailyCap = R.dailyCap,
		greyGap = R.greyGap,
		goals = goals,
		goalMembers = members,
		goalGoldBase = R.goalGoldBase,
		goalGoldPerLevel = R.goalGoldPerLevel,
		claimMin = R.claimMin,
		graceHours = R.bankGraceHours,
		patrons = R.patronCount,
		patronDays = R.patronDays,
		leaderAwayDays = Config.GuildRecruit.claimDays,
		rallyExp = R.rallyExp,
		rallyGold = R.rallyGold,
		logMax = R.logMax,
		emblems = emblems,
		colours = colours,
	}
end

Basics.AUCTION_EXAMPLES = { 1000, 100000 }

-- Auction house and mail rules, categories and two payout examples (S43).
function Basics.market(): any
	local categories = {}
	for _, c in Market.categories do
		table.insert(categories, { id = c.id, name = Names.of(c.nameKey) })
	end
	local examples = {}
	for _, price in Basics.AUCTION_EXAMPLES do
		local deposit = Auction.deposit(price)
		table.insert(examples, {
			gold = price,
			deposit = deposit,
			fee = Auction.fee(price),
			payout = Auction.payout(price, deposit),
		})
	end
	return {
		auction = {
			depositPct = Market.Auction.depositPct,
			feePct = Market.Auction.feePct,
			durations = table.clone(Market.Auction.durations),
			maxListings = Market.Auction.maxListings,
		},
		mail = {
			lifetimeDays = Market.Mail.lifetimeDays,
			maxParcels = Market.Mail.maxParcels,
			maxItemsPerParcel = Market.Mail.maxItemsPerParcel,
			letterItems = Config.PlayerMail.maxItems,
			lettersPerDay = Config.PlayerMail.perDay,
			minLevel = Config.PlayerMail.minLevel,
			strangerLevel = Config.PlayerMail.strangerLevel,
			feeBase = Config.PlayerMail.feeBase,
			feePerLevel = Config.PlayerMail.feePerLevel,
			feePerItem = Config.PlayerMail.feePerItem,
		},
		tradeLevel = Config.Trade.minLevel,
		categories = categories,
		examples = examples,
	}
end

local function stripHint(text: string): string
	return (string.gsub(text, "%s*%b()$", ""))
end

-- Default keys of the rebindable actions in data order (S42); names without the " (C)" hint of the HUD texts.
function Basics.keybinds(): { any }
	local out = {}
	for _, a in KeybindData.actions do
		if a.wiki == false then
			continue -- an action kept off the wiki (S96 kept the mount key here until S97)
		end
		local n = Names.of(a.labelKey)
		table.insert(out, {
			id = a.id,
			group = a.group,
			key = Keybinds.label(a.default),
			name = { pl = stripHint(n.pl), en = stripHint(n.en) },
		})
	end
	return out
end

Basics.BAND_RANGE = { -15, 10 }

-- LevelBand.of(L + d, L) for d in BAND_RANGE gathered into ranges (the ends of the scan are open).
function Basics.levelBands(): { any }
	local out = {}
	local player = 50
	for d = Basics.BAND_RANGE[1], Basics.BAND_RANGE[2] do
		local band = LevelBand.of(player + d, player)
		local last = out[#out]
		if last and last.band == band then
			last.max = d
		else
			table.insert(out, { band = band, min = d, max = d, color = (LevelBand.COLORS :: any)[band] })
		end
	end
	return out
end

Basics.REDUCTION_DEFENSE = { 50, 100, 200, 400, 800, 1600 }
Basics.REDUCTION_LEVELS = { 10, 25, 50, 75, 100 }

-- Damage.reduction for a grid of defence x attacker level (S42), rounded to 0.01 %.
function Basics.reduction(): any
	local rows = {}
	for _, def in Basics.REDUCTION_DEFENSE do
		local values = {}
		for _, level in Basics.REDUCTION_LEVELS do
			table.insert(values, math.floor(Damage.reduction(def, level) * 10000 + 0.5) / 10000)
		end
		table.insert(rows, { defense = def, values = values })
	end
	return { levels = table.clone(Basics.REDUCTION_LEVELS), rows = rows }
end

Basics.PVP_RELATIONS = { "stranger", "party", "guild", "guildOpen" }
Basics.ZONES = { "green", "yellow", "red" }

-- PvpRules.canAttack for every zone x relation x own toggle x target toggle (S42).
function Basics.pvp(): any
	local rows = {}
	for _, zone in Basics.ZONES do
		for _, relation in Basics.PVP_RELATIONS do
			for _, mine in { true, false } do
				for _, theirs in { true, false } do
					local ok, reason = PvpRules.canAttack({ pvpEnabled = mine }, { pvpEnabled = theirs }, {
						zone = zone :: any,
						sameParty = relation == "party",
						sameGuild = relation == "guild" or relation == "guildOpen",
						guildProtection = relation ~= "guildOpen",
					})
					table.insert(rows, {
						zone = zone,
						relation = relation,
						attackerPvp = mine,
						targetPvp = theirs,
						allowed = ok,
						reason = if reason then (string.gsub(reason, "^pvp%.deny%.", "")) else nil,
						reasonName = if reason then Names.of(reason) else nil,
					})
				end
			end
		end
	end
	local matters = {}
	for _, zone in Basics.ZONES do
		matters[zone] = PvpRules.toggleMatters(zone :: any)
	end
	return { rows = rows, toggleMatters = matters }
end

-- S131: how many days a timed title lasts, from the data of the reward that gives it (S125, S129, S130).
local function timedDays(): { [string]: number }
	local out: { [string]: number } = {}
	out[Leaderboards.WEEK_REWARDS.title] = Leaderboards.WEEK_REWARDS.titleDays
	local moon = ScheduledEvents.bloodMoon.reward
	out[moon.titleId] = moon.titleDays
	for _, r in ArenaData.TOURNEY.rewards do
		if r.title and r.titleDays then
			out[r.title] = r.titleDays
		end
	end
	return out
end

function Basics.titles(ctx: any): any
	local list = {}
	local days = timedDays()
	for _, t in Titles.list do
		-- S123: bought titles are cosmetics; cosmetics.json lists them, without prices
		if not ctx.hidden[t.id] and t.req.kind ~= "cosmetic" then
			-- S131: the condition field by field (never the whole requirement): no player names, no dates
			local r = t.req :: any
			local req = {
				kind = r.kind,
				value = if type(r.value) == "number" then r.value else nil,
				tier = if type(r.tier) == "string" then r.tier else nil,
				days = if r.kind == "timed" then days[t.id] else nil,
				path = if r.kind == "mainPath" and type(r.path) == "string" then r.path else nil,
			}
			-- WIKI-3: an achievement title names its achievement and what it asks (Data/Achievements, goal from
			-- Logic/Achievements.goalOf)
			if r.kind == "achievement" and type(r.id) == "string" then
				local AchData = (require :: any)("../../src/shared/Data/Achievements")
				local AchLogic = (require :: any)("../../src/shared/Logic/Achievements")
				local ach = AchData.get(r.id)
				if ach then
					req.name = Names.of(`ach.{ach.id}.name`)
					req.desc = Names.of(`ach.{ach.id}.desc`, { goal = AchLogic.goalOf(ach), n = AchLogic.featArg(ach) })
				end
			end
			-- Q-poboczne: a side arc title names its arc (both endings of the flagship read the same here), a region
			-- title its region
			if r.kind == "sideArc" and type(r.arc) == "string" then
				req.name = Names.of(`quest.arc.{r.arc}`)
			elseif r.kind == "bestiary" then
				req.name = Names.of(if type(r.region) == "string" then `map.{r.region}.name` else "title.src.bestiary.any")
			elseif r.kind == "sideRegion" and type(r.region) == "string" then
				req.name = Names.of(`map.{r.region}.name`)
			elseif r.kind == "fishAtlas" and type(r.spot) == "string" then
				req.name = Names.of(`gather.fishing_{r.spot}`)
			end
			-- an arena season title carries the season in game ("{season}"): the wiki shows its plain name (S128)
			local name = if (t :: any).seasonArg then Names.of(`{t.nameKey}.plain`) else Names.of(t.nameKey)
			table.insert(list, { id = t.id, name = name, color = t.color, req = req })
		end
	end
	return { titles = list }
end

function Basics.blessings(ctx: any): any
	local list = {}
	for _, b in Blessings.list do
		if not ctx.hidden[b.id] then
			table.insert(list, {
				id = b.id,
				line = b.line,
				rarity = Basics.rarityKey(b.rarity),
				name = Names.of(b.nameKey),
				item = b.itemId,
				stats = Clean.clean(b.stats),
			})
		end
	end
	local elixirs = {}
	for _, stat in Blessings.ELIXIRS do
		table.insert(elixirs, { stat = stat, name = Names.of(`stat.{stat}`) })
	end
	local oils = {}
	for _, o in Blessings.OILS do
		table.insert(oils, { item = `oil_{o.family}`, family = Names.of(`family.{o.family}`), level = o.level })
	end
	return {
		blessings = list,
		lines = Clean.clean(Blessings.lines),
		duration = Blessings.DURATION,
		elixirs = elixirs,
		elixirDuration = Blessings.ELIXIR_DURATION,
		elixirValue = Blessings.ELIXIR_VALUE,
		oilDuration = Blessings.OIL_DURATION,
		oilValue = Blessings.OIL_VALUE,
		oils = oils,
	}
end

function Basics.cosmetics(ctx: any): any
	local list = {}
	local shown: { [string]: boolean } = {} -- a kind with nothing published stays off the wiki
	for _, c in Cosmetics.list do
		if not ctx.hidden[c.id] then
			shown[c.kind] = true
			-- Never the price (Robux / Dragon Currency).
			table.insert(list, {
				id = c.id,
				kind = c.kind,
				name = Names.of(c.nameKey),
				desc = Names.opt(`{c.nameKey}.desc`),
				icon = c.icon,
				color = c.color,
				color2 = c.color2,
				parts = if c.parts then Clean.clean(c.parts) else nil,
				flies = if c.kind == "pet" then c.flies == true else nil,
				class = c.class, -- S132
			})
		end
	end
	local kinds = {}
	for _, kind in Cosmetics.kinds do
		if shown[kind] then
			table.insert(kinds, { id = kind, name = Names.opt(`wardrobe.kind.{kind}`) })
		end
	end
	return {
		cosmetics = list,
		kinds = kinds,
		texts = {
			hint = Names.of("wardrobe.hint"),
			pack = Names.of("premium.pack.desc"),
			wardrobe = Names.of("premium.wardrobe.desc"),
		},
	}
end

function Basics.fish(_ctx: any): any
	local spots = {}
	for _, id in Clean.keys(Fish.spots) do
		local spot = Fish.spots[id]
		local total = 0
		for _, f in spot.fish do
			total += f.weight
		end
		local fish = {}
		for _, f in spot.fish do
			table.insert(fish, {
				id = f.id,
				weight = f.weight,
				chance = f.weight / total,
				rarity = Basics.rarityKey(f.rarity),
				zone = f.zone,
				speed = f.speed,
			})
		end
		local entry = Activities.fishSpot(id, spot)
		entry.id, entry.chestChance, entry.fish = id, spot.chestChance, fish
		table.insert(spots, entry)
	end
	return {
		spots = spots,
		chest = { gold = Fish.CHEST_GOLD, loot = Clean.clean(Fish.CHEST_LOOT) },
		rods = Activities.rods(),
		rules = Activities.fishRules(),
	}
end

function Basics.gather(ctx: any): any
	local nodes = {}
	for _, id in Clean.keys(GatherNodes.kinds) do
		local n = GatherNodes.kinds[id]
		table.insert(nodes, {
			id = id,
			name = Names.of(n.nameKey),
			category = n.category,
			tool = n.tool,
			level = n.level,
			time = n.time,
			respawn = n.respawn,
			color = (n.look :: any).color,
			shape = (n.look :: any).shape,
			spot = n.spot,
			loot = Clean.clean(n.loot),
		})
	end
	return { nodes = nodes, placements = Places.gather(ctx.readText, ctx.warnings) }
end

function Basics.recipes(ctx: any): any
	local list = {}
	for _, r in Recipes.list do
		if not ctx.hidden[r.result.id] then
			table.insert(list, {
				id = r.id,
				group = r.group,
				level = r.level,
				gold = r.gold,
				time = r.time,
				result = Clean.clean(r.result),
				ingredients = Clean.clean(r.ingredients),
			})
		end
	end
	local groups = {}
	for _, g in Recipes.groups do
		table.insert(groups, { id = g, name = Names.opt(`alchemy.group.{g}`) })
	end
	return { recipes = list, groups = groups, queueSlots = Recipes.QUEUE_SLOTS }
end

-- Enums from the game data (types.ts unions and validation).
function Basics.registerEnums()
	local keys = {}
	for _, r in Rarities.list do
		table.insert(keys, r.key)
	end
	S.setEnum("RarityKey", keys)
	S.setEnum("ElementId", Clean.keys(Elements.COLORS))
	S.setEnum("ClassId", Classes.order)
	S.setEnum("FamilyId", Families.ids) -- S68: monsters.json family
end

return Basics
