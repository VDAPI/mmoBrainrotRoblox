--!strict
-- items.json, bonuses.json, icons.json (S34). Items: every definition of Data/Items with its name (ItemName),
-- the rarities it can have (found with ItemRoll.rollItem, not listed by hand), stats for every rarity and upgrade
-- +0..+9 (ItemRoll.itemStats on a synthetic instance, ilvl = tier or level), the value a merchant pays
-- (ItemValue.value), and its sources (monster and boss Monte Carlo, shops, blacksmith, alchemy, quest rewards, the
-- fishing chest, gathering, dismantling) and, for materials, what they are used for. Bonuses: definitions, pools,
-- min-max for every tier and rarity (ItemRoll.rollBonusValue with roll 0 and 1) and how often each bonus appears
-- (Monte Carlo of ItemRoll.rollItem). Icons: only after S35 (Logic/ItemIcons).
-- S68: frequency per base type and class (a family / class variant counts under its pool marker), the markers with
-- their variants (`params`), the traits of the types with their line for every rarity and upgrade and the texts of
-- the tooltip details (TooltipModel, the same strings as the game), `affinity` (x3 / x0 pool weights) and
-- `poolClasses` of every base type. Never exported: ItemWeights, nodeHooks, capRef, BonusDef.pvp (only texts).

local Bonuses = require("../../src/shared/Data/Bonuses")
local Classes = require("../../src/shared/Data/Classes")
local Clean = require("./Clean")
local EffectData = require("../../src/shared/Data/ItemEffects")
local Elements = require("../../src/shared/Data/Elements")
local Experiments = require("../../src/shared/Data/Experiments")
local Fish = require("../../src/shared/Data/Fish")
local HuntShopData = require("../../src/shared/Data/HuntShop")
local Leaderboards = require("../../src/shared/Data/Leaderboards")
local LoginReward = require("../../src/shared/Data/LoginReward")
local LootRules = require("../../src/shared/Data/LootRules")
local Wanderer = require("../../src/shared/Data/WanderingMerchant")
local WorldEvents = require("../../src/shared/Data/WorldEvents")
local GatherNodes = require("../../src/shared/Data/GatherNodes")
local ItemEffects = require("../../src/shared/Logic/ItemEffects")
local ItemRoll = require("../../src/shared/Logic/ItemRoll")
local ItemValue = require("../../src/shared/Logic/ItemValue")
local ItemData = require("../../src/shared/Data/Items")
local ItemTraits = require("../../src/shared/Data/ItemTraits")
local Json = require("./Json")
local Names = require("./Names")
local PetTreats = require("../../src/shared/Data/PetTreats")
local Rarities = require("../../src/shared/Data/Rarities")
local Recipes = require("../../src/shared/Data/Recipes")
local Rng = require("../../src/shared/Logic/Rng")
local Rods = require("../../src/shared/Data/Rods")
local Schema = require("./Schema")
local TooltipModel = require("../../src/shared/Logic/TooltipModel")
local UpgradeLogic = require("../../src/shared/Logic/Upgrade")
local CraftData = require("../../src/shared/Data/Crafting")

local S = Schema
local arr, map, rec, enum = S.arr, S.map, S.rec, S.enum

local Items = {}

Items.UPS = 10 -- +0..+9
Items.BONUS_TIER_ROLLS = 10000

local Weapon = rec("ItemWeapon", {
	dmg = arr("number"),
	mdmg = arr("number"),
	speed = "number",
	ranged = "bool",
	twoHanded = "bool",
})

local IconLayer = rec("IconLayer", { image = "int", x = "int", y = "int", ["tint?"] = "color" })

local Sources = rec("ItemSources", {
	-- `byRarity` (equipment): rarity -> lowest and highest chance in percent over the classes that can wear it (WikiData/DropChance)
	monsters = arr(rec("SourceMonster", {
		monster = "ref:monsters",
		variant = "string",
		chance = "number",
		["byRarity?"] = map(arr("number")),
	})),
	bosses = arr(rec("SourceBoss", {
		boss = "ref:bosses",
		chance = "number",
		personal = "bool",
		["byRarity?"] = map(arr("number")),
		["rarities?"] = arr(enum("RarityKey")), -- a world boss's rolled item: the level decides, so no chance
	})),
	shops = arr(rec("SourceShop", { shop = "ref:shops", gold = "int", ["ilvl?"] = "int" })),
	crafting = arr(rec("SourceCraft", { recipe = "string", level = "int", gold = "int" })),
	alchemy = arr("string"),
	quests = arr(rec("SourceQuest", { quest = "string", n = "int" })),
	fishing = arr(rec("SourceFish", { spot = "string", chance = "number" })),
	fishingChest = "bool",
	gathering = arr(rec("SourceGather", { node = "string", chance = "number", min = "int", max = "int" })),
	dismantle = "bool",
	["starting?"] = "bool", -- every new character has it
	-- what the wandering merchant may bring (Data/WanderingMerchant); one price of gold / goldPerLevel (x the buyer's
	-- level) / goldShare (of the alchemist's price) / marks; `map` = only at this region's spots, `rare` = the rarity
	["wanderer?"] = arr(rec("SourceWanderer", {
		n = "int",
		["gold?"] = "int",
		["goldPerLevel?"] = "int",
		["goldShare?"] = "number",
		["marks?"] = "int",
		minLevel = "int",
		["map?"] = "ref:maps",
		["rare?"] = "bool",
	})),
	["page?"] = "string", -- the mechanics topic that tells how to get it (fishing, pets, cauldron)
})

S.file(
	"items",
	rec("ItemsFile", {
		items = arr(rec("Item", {
			id = "string",
			category = enum("Category"),
			type = "string",
			["slot?"] = enum("SlotGroup"),
			["classes?"] = arr(enum("ClassId")),
			level = "int",
			["tier?"] = "int",
			name = "name",
			["nameByElement?"] = map("name"),
			["desc?"] = "name",
			["useHint?"] = "name", -- where it is used ("at the blacksmith, in the ... tab")
			glyph = "string",
			color = "color",
			["iconKey?"] = "string",
			["layers?"] = arr(IconLayer),
			["layersByElement?"] = map(arr(IconLayer)),
			bind = "bool",
			stackable = "bool",
			maxStack = "int",
			elemental = "bool",
			["capacity?"] = "int",
			["use?"] = "data",
			["bonusGroup?"] = "string",
			["fixedBonuses?"] = arr(rec("FixedBonus", { stat = "ref:bonuses", v = "number" })),
			["fixedEffects?"] = map(arr("string")), -- S134g: a named item's fixed effects by class (ItemEffect ids)
			["boss?"] = "ref:bosses",
			noSell = "bool",
			rarities = arr(enum("RarityKey")),
			requiredLevel = "int",
			["stats?"] = map(rec("ItemRarityStats", { base = map(arr("number")), ["weapon?"] = Weapon })),
			value = map(arr("int")),
			sources = Sources,
			["usedFor?"] = rec("ItemUsedFor", {
				upgrade = arr("int"),
				crafting = "int",
				alchemy = arr("string"),
			}),
		})),
		slots = map(rec("SlotInfo", { name = "name" })),
		categories = map(rec("CategoryInfo", { name = "name" })),
		bases = map(rec("BaseInfo", {
			name = "name",
			slot = enum("SlotGroup"),
			["classes?"] = arr(enum("ClassId")),
			elemental = "bool",
			bonusGroup = "string",
			glyph = "string",
			["trait?"] = "string", -- S62: only traits with code (live)
			-- S68: class -> line -> pool weight when not 1 (x3 suits the trait, 0 never on this type); weapons and off-hands
			["affinity?"] = map(map("number")),
			poolClasses = arr(enum("ClassId")), -- S68: classes with a line frequency (bonuses.json frequency[type])
		})),
		-- S68: live traits (STATY 3): line for every rarity key and upgrade +0..+9, tooltip detail texts (what it does
		-- also for every rarity and upgrade, as its numbers grow with them; PvP and cap at Common +0).
		traits = map(rec("TraitInfo", {
			name = "name",
			info = map(arr("name")),
			pvp = "name",
			["cap?"] = "name",
			line = map(arr("name")),
		})),
		-- S134g: skill effects of Legendary and Mythic items (Data/ItemEffects, wiki = true); the line is the game's text
		-- (Logic/ItemEffects.line) with the skill's current name; role and pool from docs/DESIGN-18.md §5-§6.
		effects = arr(rec("ItemEffect", {
			id = "string",
			tier = enum("RarityKey"),
			class = enum("ClassId"),
			skill = "string",
			skillName = "name",
			role = "string",
			pool = "string",
			name = "name",
			line = "name",
		})),
		-- gear that never drops, only the smith makes it (Data/LootRules.craftOnly)
		craftOnly = rec("CraftOnly", { slots = arr(enum("SlotGroup")), rarities = arr(enum("RarityKey")) }),
		-- chests and offers that give an item for the character's own level and class, and its possible rarities
		gearChests = arr(rec("GearChest", { topic = "string", minLevel = "int", rarities = arr(enum("RarityKey")) })),
	})
)

S.file(
	"bonuses",
	rec("BonusesFile", {
		bonuses = arr(rec("Bonus", {
			id = "string",
			name = "name",
			["stat?"] = "string",
			mode = "string",
			["hook?"] = "string",
			percent = "bool",
			decimals = "int",
			scaling = "string",
			min = "number",
			max = "number",
			ranges = map(map(arr("number"))),
			tier = "string", -- S62: regular | legendary | mythic
			["param?"] = "string", -- S68: the pool marker of a family / class variant ("@vsFamily")
			["of?"] = "string", -- S68: family id or class id of a variant
		})),
		pools = map(arr("ref:bonuses")),
		-- S68: pool markers: name with {v}, what they range over and their variants (same range for all)
		params = map(rec("BonusParam", { name = "name", over = "string", variants = arr("ref:bonuses") })),
		frequency = map(map(map(map("number")))), -- S68: base type -> class -> rarity key -> line or marker -> share
		classStats = map(arr(enum("ClassId"))),
	})
)

S.file(
	"icons",
	rec("IconsFile", {
		cell = "number",
		tierTint = "data",
		icons = "data",
		sheets = arr("string"),
	})
)

local function rarityKey(id: number): string
	return Rarities.get(id).key
end

-- Rarities an item can have: every source rarity (+ Common) passed through ItemRoll.rollItem.
function Items.allowedRarities(def: any): { number }
	if def.category ~= "equipment" then
		return { def.rarity or Rarities.COMMON }
	end
	local set: { [number]: boolean } = {}
	local candidates: { [number]: boolean } = { [Rarities.COMMON] = true, [Rarities.MYTHIC] = true }
	for _, weights in Rarities.dropWeights do
		for r in weights do
			candidates[r] = true
		end
	end
	for _, r in Clean.keys(candidates) do
		local item = ItemRoll.rollItem(def.id, def.tier or def.level, r, Rng.new(1), "wiki")
		set[item.rarity] = true
	end
	return Clean.keys(set)
end

local function instance(def: any, rarity: number, up: number, element: string?): any
	return {
		uid = "wiki",
		id = def.id,
		ilvl = def.tier or def.level,
		rarity = rarity,
		up = up,
		bonuses = {},
		bound = false,
		n = 1,
		el = element,
	}
end

local function statsFor(def: any, rarity: number): any
	local base: { [string]: { number } } = {}
	local weapon = nil
	for up = 0, Items.UPS - 1 do
		local s = ItemRoll.itemStats(instance(def, rarity, up))
		for _, stat in Clean.keys(s.base) do
			base[stat] = base[stat] or {}
			table.insert(base[stat], s.base[stat])
		end
		if s.weapon then
			weapon = weapon
				or {
					dmg = {},
					mdmg = {},
					speed = s.weapon.speed,
					ranged = s.weapon.ranged,
					twoHanded = s.weapon.twoHanded,
				}
			table.insert(weapon.dmg, s.weapon.dmg)
			table.insert(weapon.mdmg, s.weapon.mdmg)
		end
	end
	return { base = Json.object(base), weapon = weapon }
end

local function valuesFor(def: any, rarity: number): { number }
	local out = {}
	local ups = if def.category == "equipment" then Items.UPS - 1 else 0
	for up = 0, ups do
		table.insert(out, ItemValue.value(instance(def, rarity, up), def))
	end
	return out
end

-- Upgrade steps that need a material, and alchemy / blacksmith recipes using it.
local function usedForIndex(): { [string]: any }
	local out: { [string]: any } = {}
	local function entry(id: string): any
		out[id] = out[id] or { upgrade = {}, crafting = 0, alchemy = {} }
		return out[id]
	end
	for _, r in Rarities.list do
		for n = 1, UpgradeLogic.MAX do
			local cost = UpgradeLogic.cost(
				{
					uid = "wiki",
					id = "sword1h_1",
					rarity = r.id,
					ilvl = 1,
					bonuses = {},
					up = n - 1,
					bound = false,
					n = 1,
				} :: any,
				n
			)
			for _, m in cost.materials do
				local e = entry(m.id)
				if not table.find(e.upgrade, n) then
					table.insert(e.upgrade, n)
				end
			end
		end
	end
	for _, recipe in CraftData.list do
		for _, m in recipe.materials do
			entry(m.id).crafting += 1
		end
	end
	for _, recipe in Recipes.list do
		for _, ing in recipe.ingredients do
			local e = entry(ing.id)
			if not table.find(e.alchemy, recipe.id) then
				table.insert(e.alchemy, recipe.id)
			end
		end
	end
	for _, e in out do
		table.sort(e.upgrade)
		table.sort(e.alchemy)
	end
	return out
end

-- Items whose source is an activity with its own wiki page: rods, the deep and legendary fish and the finds, pet
-- treats, the potions of the Cauldron of Experiments (never its recipes).
local function activityPages(): { [string]: string }
	local out: { [string]: string } = {}
	for _, rod in Rods.list do
		out[rod.id] = "fishing"
	end
	for _, spot in Fish.spots do
		for _, list in { spot.deep or {}, spot.finds, { spot.legendary } } :: { { any } } do
			for _, entry in list do
				out[entry.id] = "fishing"
			end
		end
	end
	for _, treat in PetTreats.list do
		out[treat.id] = "pets"
	end
	for _, recipe in Experiments.list do
		out[recipe.itemId] = "cauldron"
	end
	return out
end
local PAGES = activityPages()

-- Item id -> the wandering merchant's offers of it.
local function wandererItems(): { [string]: { any } }
	local out: { [string]: { any } } = {}
	local function add(id: string, e: any, mapId: string?, rare: boolean)
		out[id] = out[id] or {}
		table.insert(out[id], {
			n = e.n,
			gold = if e.currency == "gold" and e.kind ~= "potion" then e.price else nil,
			goldPerLevel = if e.currency == "gold" then e.perLevel else nil,
			goldShare = if e.kind == "potion" then e.price else nil,
			marks = if e.currency == "marks" then e.price else nil,
			minLevel = e.minLevel,
			map = mapId,
			rare = if rare then true else nil,
		})
	end
	for _, pool in { Wanderer.materials, Wanderer.consumables, Wanderer.rare } do
		for _, e in pool :: { any } do
			if e.kind == "item" then
				add(e.id, e, nil, pool == Wanderer.rare)
			elseif e.kind == "blessing" then
				for _, line in Wanderer.blessingLines do
					add(`blessing_{line}_{e.rarity or 3}`, e, nil, false)
				end
			elseif e.kind == "potion" then
				-- the class's resource and the level's quality decide (Logic/WanderingMerchant.grant)
				for _, resource in if e.id == "hp" then { "hp" } else { "mana", "energy" } do
					for _, band in LoginReward.potionBands do
						local own = table.clone(e)
						own.minLevel = math.max(e.minLevel, band.from)
						add(`potion_{resource}_{band.quality}`, own, nil, false)
					end
				end
			end
		end
	end
	for _, mapId in Clean.keys(Wanderer.localMaterials) do
		for _, e in Wanderer.localMaterials[mapId] do
			add(e.id, e, mapId, false)
		end
	end
	return out
end

local wandererOf = wandererItems()

local function sourcesFor(
	ctx: any,
	id: string,
	dismantled: { [string]: boolean },
	fishSpots: { [string]: any },
	gather: { [string]: any }
): any
	local monsters = {}
	for _, s in ctx.drops[id] or {} do
		table.insert(monsters, s)
	end
	local alchemy = {}
	for _, recipe in Recipes.list do
		if recipe.result.id == id then
			table.insert(alchemy, recipe.id)
		end
	end
	local chest = false
	for _, entry in Fish.CHEST_LOOT do
		chest = chest or entry.id == id
	end
	return {
		monsters = monsters,
		bosses = ctx.bossDrops[id] or {},
		shops = ctx.shopItems and ctx.shopItems[id] or {},
		crafting = ctx.crafted and ctx.crafted[id] or {},
		alchemy = alchemy,
		quests = ctx.questItems and ctx.questItems[id] or {},
		fishing = fishSpots[id] or {},
		fishingChest = chest,
		gathering = gather[id] or {},
		dismantle = dismantled[id] == true,
		starting = if id == ItemData.startingBackpack then true else nil,
		wanderer = if ctx.hidden.wanderer then nil else wandererOf[id],
		page = PAGES[id],
	}
end

local function sortedDefs(): { any }
	local list = {}
	for _, def in ItemData.byId do
		table.insert(list, def)
	end
	table.sort(list, function(a, b)
		return a.id < b.id
	end)
	return list
end

-- S68: a representative generated item of a base type (tier closest to 50) for the line frequency and the trait texts.
local function sampleOfType(baseType: string): any
	local best = nil
	for _, def in sortedDefs() do
		if def.type == baseType and def.tier and not def.fixedBonuses then
			if not best or math.abs(def.tier - 50) < math.abs(best.tier - 50) then
				best = def
			end
		end
	end
	return best
end

-- Classes a base type rolls its pool for: its own classes, or every class (jewellery and class-free armour).
local function poolClassesOf(base: any): { string }
	return if base.classes then Clean.clean(base.classes) else table.clone(Classes.order)
end

-- S68 (STATY 2B): pool weights different from 1 for each class of a weapon or off-hand type.
local function affinityOf(base: any): { [string]: { [string]: number } }?
	if base.slot ~= "weapon" and base.slot ~= "offhand" then
		return nil
	end
	local pool: { string } = Bonuses.pools[base.bonusGroup or ""] or {}
	local out: { [string]: { [string]: number } } = {}
	local any = false
	for _, classId in poolClassesOf(base) do
		local weights: { [string]: number } = {}
		for _, id in pool do
			local only = Bonuses.classStats[id]
			if not only or table.find(only, classId) then
				local w = ItemTraits.weight(base.type, id, classId)
				if w ~= 1 then
					weights[id] = w
					any = true
				end
			end
		end
		if next(weights) then
			out[classId] = weights
		end
	end
	return if any then out else nil
end

-- S68: a live trait with its line for every rarity and upgrade and the tooltip detail texts (PvP and cap at Common +0).
-- S134g: the published skill effects (Data/ItemEffects, wiki = true, not retired, skill not hidden), in data order.
local function effectList(hidden: { [string]: boolean }): { any }
	local out = {}
	for _, def in EffectData.list do
		-- an effect of an unpublished skill (a path skill hidden on the wiki) waits with its skill (docs/WIKI.md §1)
		if def.wiki and def.replacedBy == nil and not hidden[def.skill] then
			table.insert(out, {
				id = def.id,
				tier = def.tier,
				class = def.class,
				skill = def.skill,
				skillName = Names.of(`skill.{def.skill}.name`),
				role = def.role,
				pool = def.pool,
				name = Names.of(def.nameKey),
				line = Names.combine(function(lang: string): string
					return ItemEffects.line(def, lang)
				end),
			})
		end
	end
	return out
end

-- S134g: a named item's fixed effects by class (every class that can wear it; Logic/ItemEffects.idsOf), nil without.
local function fixedEffectsOf(def: any, hidden: { [string]: boolean }): { [string]: { string } }?
	if def.fx == nil then
		return nil
	end
	local out: { [string]: { string } } = {}
	for _, classId in def.classes or Classes.order do
		local ids: { string } = {}
		for _, effect in ItemEffects.ofItem({ id = def.id }, classId) do
			if effect.class == classId and not hidden[effect.skill] then
				table.insert(ids, effect.id)
			end
		end
		if #ids > 0 then
			out[classId] = ids
		end
	end
	return out
end

-- S134g: the pools a new item rolls from (the legacy legendary / mythic lists are never rolled and stay off the wiki).
local function rolledPools(): { [string]: { string } }
	local out: { [string]: { string } } = {}
	for _, group in Clean.keys(Bonuses.pools) do
		if group ~= "legendary" and group ~= "mythic" then
			out[group] = Clean.clean(Bonuses.pools[group])
		end
	end
	return out
end

local function traitInfo(traitId: string, baseType: string): any
	local def = ItemTraits.get(traitId) :: ItemTraits.TraitDef
	local sample = sampleOfType(baseType)
	local function does(rarity: number, up: number): any
		local item = instance(sample, rarity, up)
		return Names.combine(function(lang: string): string
			for _, r in TooltipModel.details(item, { kind = "trait", id = traitId }, { lang = lang }).rows do
				if r.role == "does" then
					return TooltipModel.plain(r.text)
				end
			end
			return ""
		end)
	end
	local lines = {}
	local infos = {}
	for _, r in Rarities.list do
		local ups = {}
		local texts = {}
		for up = 0, Items.UPS - 1 do
			table.insert(
				ups,
				Names.combine(function(lang: string): string
					return TooltipModel.traitLine(traitId, ItemRoll.traitPower(r.id, up), lang)
				end)
			)
			table.insert(texts, does(r.id, up))
		end
		lines[r.key] = ups
		infos[r.key] = texts
	end
	local item = instance(sample, Rarities.COMMON, 0)
	local function row(role: string): any
		local found = false
		local name = Names.combine(function(lang: string): string
			for _, r in TooltipModel.details(item, { kind = "trait", id = traitId }, { lang = lang }).rows do
				if r.role == role then
					found = true
					return TooltipModel.plain(r.text)
				end
			end
			return ""
		end)
		return if found then name else nil
	end
	return { name = Names.of(def.nameKey), info = infos, pvp = row("pvp"), cap = row("cap"), line = lines }
end

-- WIKI-GRAFIKA: the wiki composes icons from the atlas files in the repository (npm run icons), so every sheet counts
-- as ready. Items show the owner's pictures (Atlas.PNG, nearest lower tier through Logic/ArtTiers; S118: mage weapons
-- too, the game adds an element gem the wiki does not draw) exactly as the game does once their sheets are uploaded;
-- the asset ids never matter here.
function Items.wikiReady(_sheet: number): boolean
	return true
end

local function rarityKeys(keep: (rarity: number) -> boolean): { string }
	local out = {}
	for _, r in Rarities.list do
		if keep(r.id) then
			table.insert(out, r.key)
		end
	end
	return out
end

-- The sources that roll a base for the character's own level with the boss slot weights, by their mechanics topic.
local function gearChests(): { any }
	local function weighted(...: { [number]: number }): { string }
		local tables = { ... }
		return rarityKeys(function(r)
			for _, weights in tables do
				if (weights[r] or 0) > 0 then
					return true
				end
			end
			return false
		end)
	end
	local hunt: { [number]: number } = {}
	local huntLevel = math.huge
	for _, entry in HuntShopData.ENTRIES :: { any } do
		if entry.kind == "chest" then
			hunt[(HuntShopData.CHEST_RARITY :: any)[entry.id]] = 1
			huntLevel = math.min(huntLevel, entry.minLevel or 1)
		end
	end
	local week: { [number]: number } = {}
	for _, tier in Leaderboards.WEEK_TIERS do
		if tier.chest then
			week[tier.chest] = 1
		end
	end
	local gear = Wanderer.gear
	return {
		{ topic = "worldEvents", minLevel = 1, rarities = weighted(WorldEvents.reward.chest.rarity) },
		{ topic = "dailies", minLevel = huntLevel, rarities = weighted(hunt) },
		{ topic = "calendar", minLevel = 1, rarities = weighted(LoginReward.chest.rarity) },
		{ topic = "rankings", minLevel = Leaderboards.WEEK_POINTS.minLevel, rarities = weighted(week) },
		{ topic = "wanderer", minLevel = 1, rarities = weighted(gear.rarity, gear.rareRarity) },
	}
end

function Items.build(ctx: any): any
	local ItemIcons = if ctx.features.itemIcons then (require :: any)("../../src/shared/Logic/ItemIcons") else nil
	local used = usedForIndex()
	local dismantled: { [string]: boolean } = {}
	for _, r in Rarities.list do
		for _, d in r.dismantle do
			dismantled[d.id] = true
		end
	end
	local fishSpots: { [string]: any } = {}
	for _, spotId in Clean.keys(Fish.spots) do
		local spot = Fish.spots[spotId]
		local total = 0
		for _, f in spot.fish do
			total += f.weight
		end
		for _, f in spot.fish do
			fishSpots[f.id] = fishSpots[f.id] or {}
			table.insert(fishSpots[f.id], { spot = spotId, chance = f.weight / total })
		end
	end
	local gather: { [string]: any } = {}
	for _, nodeId in Clean.keys(GatherNodes.kinds) do
		for _, l in GatherNodes.kinds[nodeId].loot do
			gather[l.id] = gather[l.id] or {}
			table.insert(gather[l.id], { node = nodeId, chance = l.chance, min = l.min, max = l.max })
		end
	end

	local list = {}
	for _, def in sortedDefs() do
		if not ctx.hidden[def.id] then
			-- a boss's class weapon only comes as a Legendary (Loot.rollBossItem)
			local rarities = if (def :: any).bossLegend then { Rarities.LEGENDARY } else Items.allowedRarities(def)
			local keys = {}
			local stats = nil
			local value = {}
			for _, r in rarities do
				table.insert(keys, rarityKey(r))
				value[rarityKey(r)] = valuesFor(def, r)
				if def.category == "equipment" then
					stats = stats or {}
					stats[rarityKey(r)] = statsFor(def, r)
				end
			end
			local nameByElement = nil
			if def.elemental then
				nameByElement = {}
				for _, el in Elements.WEAPON do
					nameByElement[el] = Names.item(def.id, el)
				end
			end
			local usedFor = used[def.id]
			-- S35: atlas icon (Logic/ItemIcons.resolve); mage weapons once per weapon element.
			local iconKey, layers, layersByElement = nil, nil, nil
			if ItemIcons then
				local resolved = ItemIcons.resolve(def, nil, Items.wikiReady)
				if resolved then
					iconKey, layers = resolved.key, resolved.layers
				end
				if def.elemental then
					layersByElement = {}
					for _, el in Elements.WEAPON do
						local r = ItemIcons.resolve(def, el, Items.wikiReady)
						if r then
							layersByElement[el] = r.layers
						end
					end
				end
			end
			table.insert(list, {
				id = def.id,
				category = def.category,
				type = def.type,
				slot = def.slot,
				classes = if def.classes then Clean.clean(def.classes) else nil,
				level = def.level,
				tier = def.tier,
				name = Names.item(def.id),
				nameByElement = nameByElement,
				desc = Names.opt(def.descKey),
				useHint = Names.opt(`item.{def.id}.useHint`),
				glyph = def.icon.glyph,
				color = def.icon.color,
				iconKey = iconKey,
				layers = layers,
				layersByElement = layersByElement,
				bind = def.bind == "pickup", -- owner 2026-10-31: the definition's own rule (Data/Binding)
				stackable = def.stackable,
				maxStack = def.maxStack,
				elemental = def.elemental == true,
				capacity = def.capacity,
				use = if def.use then Clean.clean(def.use) else nil,
				bonusGroup = def.bonusGroup,
				fixedBonuses = if def.fixedBonuses then Clean.clean(def.fixedBonuses) else nil,
				fixedEffects = fixedEffectsOf(def, ctx.hidden),
				boss = def.bossId,
				noSell = def.noSell == true,
				rarities = keys,
				requiredLevel = ItemRoll.requiredLevel(instance(def, rarities[1], 0)),
				stats = stats,
				value = value,
				sources = sourcesFor(ctx, def.id, dismantled, fishSpots, gather),
				usedFor = if usedFor and (#usedFor.upgrade > 0 or usedFor.crafting > 0 or #usedFor.alchemy > 0)
					then usedFor
					else nil,
			})
		end
	end

	local slots = {}
	for _, group in Clean.keys(ItemData.slotGroup) do
		local slotGroup = ItemData.slotGroup[group]
		if not slots[slotGroup] then
			slots[slotGroup] = { name = Names.of(if slotGroup == "ring" then "slot.ring1" else `slot.{slotGroup}`) }
		end
	end
	local categories = {}
	for _, def in ItemData.byId do
		categories[def.category] = categories[def.category] or { name = Names.of(`category.{def.category}`) }
	end
	local bases = {}
	local traits = {}
	for _, base in ItemData.bases.list do
		-- S62: a trait id only when it has code (live = false traits are unreleased content).
		local traitDef = ItemTraits.get(base.trait)
		local live = traitDef ~= nil and traitDef.live
		bases[base.type] = {
			name = Names.of(`itemBase.{base.type}`),
			slot = base.slot,
			classes = if base.classes then Clean.clean(base.classes) else nil,
			elemental = base.elemental == true,
			bonusGroup = base.bonusGroup,
			glyph = base.glyph,
			trait = if live and traitDef then traitDef.id else nil,
			affinity = affinityOf(base),
			poolClasses = if sampleOfType(base.type) then poolClassesOf(base) else {},
		}
		if live and traitDef and not traits[traitDef.id] and sampleOfType(base.type) then
			traits[traitDef.id] = traitInfo(traitDef.id, base.type)
		end
	end
	return {
		items = list,
		slots = slots,
		categories = categories,
		bases = bases,
		traits = traits,
		effects = effectList(ctx.hidden),
		craftOnly = {
			slots = Clean.keys(LootRules.craftOnly.slots),
			rarities = rarityKeys(function(r)
				return r >= LootRules.craftOnly.from
			end),
		},
		gearChests = gearChests(),
	}
end

function Items.bonuses(ctx: any): any
	local tiers = ItemData.bases.tiers
	local list = {}
	for _, id in Clean.keys(Bonuses.byId) do
		local b = Bonuses.byId[id]
		if b.wiki ~= true then
			continue -- S62: legacy lines (armorPen) stay off the wiki
		end
		local ranges = {}
		for _, tier in tiers do
			local byRarity = {}
			for _, r in Rarities.list do
				byRarity[r.key] =
					{ ItemRoll.rollBonusValue(id, tier, r.id, 0), ItemRoll.rollBonusValue(id, tier, r.id, 1) }
			end
			ranges[tostring(tier)] = byRarity
		end
		table.insert(list, {
			id = id,
			name = Names.of(b.nameKey),
			stat = b.stat,
			mode = b.mode,
			hook = b.hook,
			percent = b.percent,
			decimals = b.decimals,
			scaling = b.scaling,
			min = b.min,
			max = b.max,
			ranges = ranges,
			tier = b.tier,
			param = b.param,
			of = b.of,
		})
	end
	-- S68: pool markers of the family and class lines.
	local params = {}
	for _, id in Clean.keys(Bonuses.params) do
		local param = Bonuses.params[id]
		params[id] = {
			name = Names.of(`bonusParam.{string.sub(id, 2)}`),
			over = param.over,
			variants = table.clone(Bonuses.variants(id)),
		}
	end
	-- How often each line appears on a rolled item of a base type, for each class it rolls for, and rarity: exact,
	-- from the game's own weighted draw without repeats (ItemRoll.inclusion), averaged over the line counts the rarity
	-- can roll (each equally likely, ItemRoll.rollItem). A variant counts under its marker (S68, STATY 13).
	local frequency = {}
	for _, base in ItemData.bases.list do
		local sample = if base.bonusGroup then sampleOfType(base.type) else nil
		if sample then
			local byClass = {}
			for _, classId in poolClassesOf(base) do
				local weights = ItemRoll.poolWeights(sample.id, classId)
				local byRarity = {}
				for _, r in Rarities.list do
					if r.bonusMax > 0 then -- S134g: no legendary / mythic lines any more
						local shares = {}
						local counts = r.bonusMax - r.bonusMin + 1
						for n = r.bonusMin, r.bonusMax do
							local shown = ItemRoll.inclusion(weights, n)
							for _, stat in Clean.keys(shown) do
								shares[stat] = (shares[stat] or 0) + shown[stat] / counts
							end
						end
						for stat, share in shares do
							shares[stat] = math.round(share * 1e6) / 1e6
						end
						byRarity[r.key] = shares
					end
				end
				byClass[classId] = byRarity
			end
			frequency[base.type] = byClass
		end
	end
	local classStats = {}
	for _, id in Clean.keys(Bonuses.classStats) do
		classStats[id] = Clean.clean(Bonuses.classStats[id])
	end
	return {
		bonuses = list,
		pools = rolledPools(),
		params = params,
		frequency = frequency,
		classStats = classStats,
	}
end

-- icons.json after S35 (Data/ItemIconAtlas); atlas paths only, never asset ids.
function Items.icons(ctx: any): any
	if not ctx.features.itemIconAtlas then
		return nil
	end
	local Atlas = (require :: any)("../../src/shared/Data/ItemIconAtlas")
	local sheets = {}
	for i = 1, Atlas.SHEETS do
		table.insert(sheets, `art/icons/items_{i}.png`)
	end
	return {
		cell = Atlas.CELL,
		tierTint = Clean.clean(Atlas.TIER_TINT),
		icons = Clean.clean(Atlas.ICONS),
		sheets = sheets,
	}
end

-- Enums of items.json.
function Items.registerEnums()
	local categories, slots = {}, {}
	for _, def in ItemData.byId do
		categories[def.category] = true
		if def.slot then
			slots[def.slot] = true
		end
	end
	Schema.setEnum("Category", Clean.keys(categories))
	Schema.setEnum("SlotGroup", Clean.keys(slots))
end

return Items
