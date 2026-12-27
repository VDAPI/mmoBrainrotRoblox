--!strict
-- Activities outside the main fight (2026-12-27): fishing with rods, finds, shoals and orders (extra fields of
-- fish.json, built by Basics.fish), pets.json (levels, bonuses, treats), cauldron.json (the Cauldron of Experiments)
-- and grounds.json (party hunting grounds and the wild herds). Numbers from Data/* or the game's own Logic (Angler,
-- PetProgress, PetBonuses, AreaSpawns, WildHerds). Never: a pet's price or its pack, the season pets
-- (`wiki = false`), the hidden recipes of the cauldron (neither their ingredients nor their hints).

local AchData = require("../../src/shared/Data/Achievements")
local AchLogic = require("../../src/shared/Logic/Achievements")
local Angler = require("../../src/shared/Logic/Angler")
local AreaProfiles = require("../../src/shared/Data/AreaProfiles")
local AreaSpawns = require("../../src/shared/Logic/AreaSpawns")
local Areas = require("../../src/shared/Data/Areas")
local Clean = require("./Clean")
local Cosmetics = require("../../src/shared/Data/Cosmetics")
local Experiments = require("../../src/shared/Data/Experiments")
local Fish = require("../../src/shared/Data/Fish")
local FishAtlas = require("../../src/shared/Data/FishAtlas")
local GatherNodes = require("../../src/shared/Data/GatherNodes")
local Lands = require("../../src/shared/Data/Lands")
local Names = require("./Names")
local PartyGrounds = require("../../src/shared/Data/PartyGrounds")
local PetBonuses = require("../../src/shared/Data/PetBonuses")
local PetCombat = require("../../src/shared/Data/PetCombat")
local PetLevels = require("../../src/shared/Data/PetLevels")
local PetProgress = require("../../src/shared/Logic/PetProgress")
local PetTreats = require("../../src/shared/Data/PetTreats")
local Rods = require("../../src/shared/Data/Rods")
local Schema = require("./Schema")
local WildHerds = require("../../src/shared/Logic/WildHerds")
local Wilds = require("../../src/shared/Data/Wilds")

local S = Schema
local arr, rec = S.arr, S.rec

local Activities = {}

local function round(n: number, digits: number): number
	local k = 10 ^ digits
	return math.floor(n * k + 0.5) / k
end

local function weightOf(list: { any }): number
	local total = 0
	for _, entry in list do
		total += entry.weight
	end
	return total
end

-- fish.json --------------------------------------------------------------------------------------------------------

-- Fields of a FishSpot beside the fish every rod catches.
Activities.FishDeep = arr(rec("FishDeep", { id = "ref:items", chance = "number" })) -- of a fish, rod reaching the water
Activities.FishFinds = arr(rec("FishFind", {
	id = "string", -- an item, or a chest that is no item (chest)
	chance = "number", -- share among the spot's finds
	min = "int",
	max = "int",
	chest = "bool", -- opens at once: the chest loot and gold
	shard = "bool", -- counts in rules.shardDaily
}))

local RodNumbers = rec("RodNumbers", { zone = "number", bite = "number", find = "number" })
Activities.Rods = arr(rec("FishingRod", {
	id = "ref:items",
	level = "int",
	gold = "int",
	trophy = "bool",
	waters = arr("string"),
	range = "int",
	base = RodNumbers, -- +0: green zone and bite delay multipliers, chance of a find
	top = RodNumbers, -- the same at the highest upgrade
	upgradeFish = "ref:items",
	upgrades = arr(rec("RodUpgrade", { plus = "int", gold = "int", n = "int" })),
}))
Activities.FishRules = rec("FishRules", {
	hits = "int",
	misses = "int",
	timeLimit = "int",
	biteMin = "number",
	biteMax = "number",
	shardDaily = "int",
	shoalEveryMin = "int",
	shoalEveryMax = "int",
	shoalMinutes = "int",
	shoalFindMul = "number",
	shoalBiteMul = "number",
	shoalLegend = "number",
	orders = "int",
	orderSwaps = "int",
	maxPlus = "int",
	carry = "number",
	trophyRodPlus = "int", -- the plus of the previous rod the last one asks for
	trophyRod = "ref:items",
})

-- The rod-only part of a spot: { level, name, water, deep, finds, legendary }.
function Activities.fishSpot(id: string, spot: any): { [string]: any }
	local node = assert(GatherNodes.get(`fishing_{id}`), `no fishing node of {id}`)
	local all = weightOf(spot.fish) + weightOf(spot.deep or {})
	local deep, finds = {}, {}
	for _, f in spot.deep or {} do
		table.insert(deep, { id = f.id, chance = f.weight / all })
	end
	local findsTotal = weightOf(spot.finds)
	for _, f in spot.finds do
		table.insert(finds, {
			id = f.id,
			chance = f.weight / findsTotal,
			min = f.min,
			max = f.max,
			chest = f.chest == true,
			shard = f.shard == true,
		})
	end
	return {
		name = Names.of(node.nameKey),
		level = node.level,
		water = spot.water,
		deep = deep,
		finds = finds,
		legendary = spot.legendary.id,
	}
end

function Activities.rods(): { any }
	local function numbers(id: string, plus: number): any
		local stats = assert(Angler.stats(id, plus), id)
		-- any spot of a water the rod reaches gives the same chance
		local chance = 0
		for _, spot in Fish.spots do
			chance = math.max(chance, Angler.findChance(stats, spot, false))
		end
		return { zone = round(stats.zone, 4), bite = round(stats.bite, 4), find = round(chance, 4) }
	end
	local out = {}
	for _, rod in Rods.list do
		local upgrades = {}
		for plus = 1, Rods.MAX_PLUS do
			local cost = assert(Angler.upgradeCost(rod.id, plus), rod.id)
			table.insert(upgrades, { plus = plus, gold = cost.gold, n = cost.n })
		end
		table.insert(out, {
			id = rod.id,
			level = rod.level,
			gold = rod.price,
			trophy = rod.trophy == true,
			waters = Clean.keys(rod.waters),
			range = rod.range,
			base = numbers(rod.id, 0),
			top = numbers(rod.id, Rods.MAX_PLUS),
			upgradeFish = rod.fish,
			upgrades = upgrades,
		})
	end
	return out
end

function Activities.fishRules(): any
	return {
		hits = Fish.HITS,
		misses = Fish.MISSES,
		timeLimit = Fish.TIME_LIMIT,
		biteMin = Fish.BITE_MIN,
		biteMax = Fish.BITE_MAX,
		shardDaily = Fish.SHARD_DAILY,
		shoalEveryMin = Fish.SHOAL_EVERY_MIN,
		shoalEveryMax = Fish.SHOAL_EVERY_MAX,
		shoalMinutes = Fish.SHOAL_MINUTES,
		shoalFindMul = Fish.SHOAL_FIND_MUL,
		shoalBiteMul = Fish.SHOAL_BITE_MUL,
		shoalLegend = Fish.SHOAL_LEGEND,
		orders = FishAtlas.ORDERS,
		orderSwaps = FishAtlas.ORDER_SWAPS,
		maxPlus = Rods.MAX_PLUS,
		carry = Rods.CARRY,
		trophyRodPlus = Rods.LEVIATHAN_NEEDS.plus,
		trophyRod = Rods.LEVIATHAN_NEEDS.rod,
	}
end

-- pets.json --------------------------------------------------------------------------------------------------------

S.file(
	"pets",
	rec("PetsFile", {
		rules = rec("PetRules", {
			maxLevel = "int",
			totalExp = "int", -- PD from level 1 to the top
			expKill = "int",
			expElite = "int",
			expElite2 = "int",
			expBoss = "int",
			levelWindow = "int",
			autoHuntMul = "number",
			dailyFight = "int",
			dailyFeed = "int",
			taskExp = "int",
			attackEvery = "number",
			bossMul = "number",
			skill1Level = "int",
			skill2Level = "int",
			slow = "int",
			slowSeconds = "int",
			ward = "number",
			wardBelow = "number",
			wardSeconds = "int",
			roadSpeed = "int",
			roadSeconds = "int",
		}),
		tasks = arr(rec("PetTask", { id = "string", name = "name", goal = "int" })),
		categories = arr(rec("PetCategory", { id = "string", name = "name", skill1 = "name", skill2 = "name" })),
		pets = arr(rec("Pet", {
			id = "ref:cosmetics",
			name = "name",
			category = "string",
			bonuses = arr(rec("PetBonus", { stat = "ref:stats", from = "number", to = "number" })),
			-- the achievement that gives the pet for free
			["free?"] = rec("PetDeed", { name = "name", desc = "name" }),
		})),
		treats = arr(rec("PetTreat", {
			id = "ref:items",
			exp = "int",
			tradable = "bool",
			["feedPerDay?"] = "int",
			["shop?"] = rec("PetTreatShop", { npc = "ref:npcs", perDay = "int", goldPerLevel = "int" }),
			drops = arr(rec("PetTreatDrop", { source = "string", chance = "number" })),
		})),
	})
)

local CATEGORIES: { PetLevels.Category } = { "treasure", "hunt", "travel", "guard" }

function Activities.pets(ctx: any): any
	local E, D, C, U = PetLevels.EXP, PetLevels.DAILY, PetCombat, PetCombat.UTILITY
	local tasks = {}
	for _, task in PetLevels.TASKS do
		table.insert(tasks, { id = task.id, name = Names.of(`pet.task.{task.id}`), goal = task.goal })
	end
	local categories = {}
	for _, id in CATEGORIES do
		table.insert(categories, {
			id = id,
			name = Names.of(`pet.cat.{id}`),
			skill1 = Names.of(`pet.skill.{id}.1`),
			skill2 = Names.of(`pet.skill.{id}.2`),
		})
	end
	local pets = {}
	for _, c in Cosmetics.list do
		local category = PetLevels.categoryOf(c.id)
		if c.kind ~= "pet" or not category or ctx.hidden[c.id] then
			continue
		end
		-- a stat that starts at 0 is missing from level 1's list
		local first = PetBonuses.flatAt(c.id, 1) or {}
		local bonuses = {}
		for _, b in PetBonuses.atLevel(c.id, PetLevels.MAX_LEVEL) do
			table.insert(bonuses, { stat = b.stat, from = first[b.stat] or 0, to = b.value })
		end
		local deed = AchData.get(PetLevels.FREE[c.id] or "")
		table.insert(pets, {
			id = c.id,
			name = Names.of(c.nameKey),
			category = category,
			bonuses = bonuses,
			free = if deed
				then {
					name = Names.of(`ach.{deed.id}.name`),
					desc = Names.of(`ach.{deed.id}.desc`, { goal = AchLogic.goalOf(deed) }),
				}
				else nil,
		})
	end
	local treats = {}
	for _, t in PetTreats.list do
		local drops = {}
		for _, source in { "normal", "elite", "elite2", "boss", "worldBoss", "fishChest", "herb" } do
			local chance = (t.drop :: any)[source]
			if chance then
				table.insert(drops, { source = source, chance = chance })
			end
		end
		table.insert(treats, {
			id = t.id,
			exp = t.exp,
			tradable = t.tradable,
			feedPerDay = if t.id == PetTreats.RUSK then D.feedRusk else nil,
			shop = if t.shop
				then { npc = t.shop.npc, perDay = t.shop.perDay, goldPerLevel = t.shop.pricePerLevel }
				else nil,
			drops = drops,
		})
	end
	return {
		rules = {
			maxLevel = PetLevels.MAX_LEVEL,
			totalExp = PetProgress.totalTo(PetLevels.MAX_LEVEL),
			expKill = E.kill,
			expElite = E.elite,
			expElite2 = E.elite2,
			expBoss = E.boss,
			levelWindow = E.levelWindow,
			autoHuntMul = E.afkMul,
			dailyFight = D.fight,
			dailyFeed = D.feed,
			taskExp = PetLevels.TASK_EXP,
			attackEvery = C.BASIC.interval,
			bossMul = C.BOSS_MUL,
			skill1Level = C.SKILL1.level,
			skill2Level = C.SKILL2.level,
			slow = U.hamstringSlow,
			slowSeconds = U.hamstringSec,
			ward = U.wardPct,
			wardBelow = U.wardBelowHp,
			wardSeconds = U.wardSec,
			roadSpeed = U.roadMove,
			roadSeconds = U.roadSec,
		},
		tasks = tasks,
		categories = categories,
		pets = pets,
		treats = treats,
	}
end

-- cauldron.json ----------------------------------------------------------------------------------------------------

S.file(
	"cauldron",
	rec("CauldronFile", {
		goldPerLevel = "int",
		brewSeconds = "int",
		minIngredients = "int",
		maxIngredients = "int",
		murkySeconds = "int",
		recipes = "int", -- hidden recipes in the book
		looks = "int", -- of them potions that only change the look
		lookMinutesMin = "int",
		lookMinutesMax = "int",
		-- the helpers outside combat; the ingredients and hints stay for the player to find
		useful = arr(rec("StrangePotion", { id = "ref:items", effect = "name", minutes = "int" })),
	})
)

function Activities.cauldron(_ctx: any): any
	local useful = {}
	local looks, low, high = 0, math.huge, 0
	for _, r in Experiments.list do
		if r.useful then
			table.insert(useful, { id = r.itemId, effect = Names.of(`cauldron.fx.{r.id}`), minutes = r.minutes })
		else
			looks += 1
			low, high = math.min(low, r.minutes), math.max(high, r.minutes)
		end
	end
	return {
		goldPerLevel = Experiments.GOLD_PER_LEVEL,
		brewSeconds = Experiments.BREW_SECONDS,
		minIngredients = Experiments.MIN_INGREDIENTS,
		maxIngredients = Experiments.MAX_INGREDIENTS,
		murkySeconds = Experiments.MURKY_SECONDS,
		recipes = #Experiments.list,
		looks = looks,
		lookMinutesMin = low,
		lookMinutesMax = high,
		useful = useful,
	}
end

-- grounds.json -----------------------------------------------------------------------------------------------------

S.file(
	"grounds",
	rec("GroundsFile", {
		party = rec("PartyRules", {
			playersMin = "int",
			playersMax = "int",
			groupMin = "int",
			groupMax = "int",
			hpMul = "number",
			expMul = "number",
			goldMul = "number",
			itemChanceMul = "number",
			topTierMul = "number",
			respawnMin = "int",
			respawnMax = "int",
			window = "int", -- seconds: every group must fall within them for the Elite to come
			healPct = "number",
			healBelow = "number",
			healCast = "number",
			healCooldown = "int",
		}),
		grounds = arr(rec("PartyGround", {
			area = "ref:areas",
			levelMin = "int",
			levelMax = "int",
			courtyards = "int",
			groups = "int",
			guard = "ref:monsters",
			shooter = "ref:monsters",
			healer = "ref:monsters",
			elite = "ref:monsters",
		})),
		herds = rec("HerdRules", { sizeMin = "int", sizeMax = "int", respawn = "int" }),
		wilds = arr(rec("WildGround", {
			map = "ref:maps",
			["land?"] = "name",
			levelMin = "int",
			levelMax = "int",
			herds = "int",
			kinds = arr("ref:monsters"),
		})),
	})
)

function Activities.grounds(ctx: any): any
	local P, heal = AreaProfiles.PARTY, (PartyGrounds.MEND :: any).heal
	local playersMin, playersMax = math.huge, 0
	local groupMin, groupMax = math.huge, 0
	local grounds, wilds = {}, {}
	for _, mapId in Clean.keys(Areas.byMap) do
		if ctx.hidden[mapId] then
			continue
		end
		for _, area in Areas.byMap[mapId].areas do
			local party = area.party
			if not party then
				continue
			end
			playersMin, playersMax = math.min(playersMin, party.min), math.max(playersMax, party.max)
			local groups = 0
			for _, s in AreaSpawns.partyGround(mapId, area) do
				if s.court ~= 0 then -- 0 = the Elite
					groups += 1
					groupMin, groupMax = math.min(groupMin, s.count), math.max(groupMax, s.count)
				end
			end
			table.insert(grounds, {
				area = area.id,
				levelMin = area.lv[1],
				levelMax = area.lv[2],
				courtyards = #party.courtyards,
				groups = groups,
				guard = party.roles.guard,
				shooter = party.roles.shooter,
				healer = party.roles.healer,
				elite = party.elite.kind,
			})
		end
		-- the herds as the game places them, by the ground they walk (`wild_<ground>_<n>`)
		local spawners = WildHerds.spawners(mapId)
		for _, g in Wilds.grounds do
			if g.map ~= mapId then
				continue
			end
			local n, low, high = 0, math.huge, 0
			for _, s in spawners do
				if string.match(s.id, `^wild_{g.id}_%d+$`) then
					n += 1
					local level = assert(s.level, s.id)
					low, high = math.min(low, level.min), math.max(high, level.max)
				end
			end
			if n > 0 then
				local land = if g.land then Lands.get(g.land) else nil
				table.insert(wilds, {
					map = mapId,
					land = if land then Names.of(land.nameKey) else nil,
					levelMin = low,
					levelMax = high,
					herds = n,
					kinds = Clean.clean(g.kinds),
				})
			end
		end
	end
	local function byLevel(a: any, b: any): boolean
		if a.levelMin ~= b.levelMin then
			return a.levelMin < b.levelMin
		end
		return a.levelMax < b.levelMax
	end
	table.sort(grounds, byLevel)
	table.sort(wilds, byLevel)
	return {
		party = {
			playersMin = playersMin,
			playersMax = playersMax,
			groupMin = groupMin,
			groupMax = groupMax,
			hpMul = P.hpMul,
			expMul = P.expMul,
			goldMul = P.goldMul,
			itemChanceMul = P.itemChanceMul,
			topTierMul = P.topTierMul,
			respawnMin = P.respawn.min,
			respawnMax = P.respawn.max,
			window = PartyGrounds.WINDOW,
			healPct = heal.pct,
			healBelow = heal.below,
			healCast = PartyGrounds.MEND.windup,
			healCooldown = PartyGrounds.MEND.cooldown,
		},
		grounds = grounds,
		herds = { sizeMin = Wilds.size[1], sizeMax = Wilds.size[2], respawn = Wilds.respawn[1] },
		wilds = wilds,
	}
end

return Activities
