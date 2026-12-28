--!strict
-- How good an item is for a class and its main path ("Better item!", DESIGN §5.9; S20, rebuilt in S67). Weights in
-- Data/ItemWeights: every stat, hook and trait lands on one of four axes (damage, survival, support, utility);
-- situational lines (families, classes, bosses, elites) count half; the trait counts once by its STATY 14 estimate;
-- S134g: every skill effect of the context's class once by its Data/ItemEffects score (another class's: nothing).
-- A main path with `itemWeights` multiplies the class weights. Pure.
-- S138 (DESIGN-18 §0.9, §7): the path is the leading direction (Logic/Paths.mainOf) and an effect of a pool other than
-- the context's `poolId` (the equipped weapon's, Logic/SkillPools.activePool) counts ItemWeights.OTHER_POOL; a context
-- without poolId (the balance model) counts every effect in full. ItemScore.contextFor builds the context of a
-- character the same way on the server and the client.

local Bonuses = require("../Data/Bonuses")
local Classes = require("../Data/Classes")
local ItemEffects = require("./ItemEffects")
local ItemRoll = require("./ItemRoll")
local ItemTraits = require("../Data/ItemTraits")
local ItemWeights = require("../Data/ItemWeights")
local Items = require("../Data/Items")
local PathData = require("../Data/Paths")
local Paths = require("./Paths")
local Rarities = require("../Data/Rarities")
local SkillPools = require("./SkillPools")
local Types = require("../Types")

type ItemInstance = Types.ItemInstance
type Weight = ItemWeights.Weight

export type Context = {
	classId: string,
	level: number?,
	pathId: string?,
	weights: ItemWeights.ItemWeights?,
	poolId: string?, -- S138: the equipped weapon's pool (effects of other pools count OTHER_POOL)
}
export type Breakdown = { dmg: number, surv: number, support: number, util: number, total: number }
-- S68: change in % of each axis when the candidate replaces the listed items (percent points, rounded to 0.1).
export type Delta = { dmg: number, surv: number, support: number }

local ItemScore = {}

ItemScore.PCT_POINTS = ItemWeights.PCT_POINTS -- S68 converts points to % with it

local function contextOf(ctx: Context | string): Context
	if type(ctx) == "string" then
		return { classId = ctx }
	end
	return ctx
end

-- S138: the score context of a character (class, level, the leading direction, the pool of the equipped weapon); the
-- character is the save shape or a view of it (class, level, path, equipment).
function ItemScore.contextFor(character: any): Context
	local classId = if type(character) == "table" and type(character.class) == "string" then character.class else ""
	if classId == "" then
		return { classId = classId }
	end
	return {
		classId = classId,
		level = if type(character.level) == "number" then character.level else nil,
		pathId = Paths.mainOf(character),
		poolId = SkillPools.activePool(character),
	}
end

-- A Data/Bonuses line id becomes the stat or hook its value lands under; anything else stays.
local function resolveKey(key: string): string
	local def = Bonuses.get(key)
	if def then
		local read = if def.replacedBy then Bonuses.get(def.replacedBy) or def else def
		return read.hook or read.stat or key
	end
	return key
end

-- Path multipliers with line ids resolved; nil when the context has none.
local function pathWeights(ctx: Context): ItemWeights.ItemWeights?
	local weights = ctx.weights
	if not weights and ctx.pathId then
		local path = PathData.byId[ctx.pathId]
		if path and path.class == ctx.classId then
			weights = path.itemWeights
		end
	end
	if not weights then
		return nil
	end
	local stats: { [string]: number } = {}
	local raw: { [string]: number } = weights.stats or {}
	for key, mul in raw do
		stats[resolveKey(key)] = mul
	end
	return { axes = weights.axes, stats = stats, traits = weights.traits }
end

local function prefixWeight(id: string): Weight?
	for prefix, weight in ItemWeights.prefixHooks do
		if string.sub(id, 1, #prefix) == prefix then
			return weight
		end
	end
	return nil
end

local function statWeight(classId: string, stat: string): Weight?
	local byClass = ItemWeights.class[classId]
	return (byClass and byClass[stat]) or ItemWeights.common[stat]
end

local function hookWeight(classId: string, id: string): Weight
	local byClass = ItemWeights.class[classId]
	return (byClass and byClass[id]) or ItemWeights.hooks[id] or prefixWeight(id) or ItemWeights.HOOK_DEFAULT
end

local function without(source: { [string]: number }, minus: { [string]: number }?): { [string]: number }
	local out = table.clone(source)
	local list: { [string]: number } = minus or {}
	for key, v in list do
		out[key] = (out[key] or 0) - v
	end
	return out
end

local function isMagic(classId: string): boolean
	local class = Classes.get(classId)
	return class ~= nil and class.basicAttack.kind == "magic"
end

-- Weapon damage per second for the class: magic damage for a class with magic basic attacks, else physical,
-- times attacks per second; 0 for items without a weapon block.
function ItemScore.weaponDps(item: ItemInstance, classId: string): number
	local weapon = ItemRoll.itemStats(item).weapon
	if not weapon then
		return 0
	end
	return (if isMagic(classId) then weapon.mdmg else weapon.dmg) * weapon.speed
end

-- S134g: points of one item effect on its axis (score.pct x PCT_POINTS; fixed, like a trait at Common +0).
function ItemScore.effectPoints(effect: ItemEffects.ItemEffectDef): number
	return effect.score.pct * ItemWeights.PCT_POINTS
end

-- S134g: expected effect points of a new item of `rarity` for `classId` (the mean of each pool it rolls from; the
-- model's "expected effects", tests/Balance rarityEdge).
function ItemScore.expectedEffectPoints(classId: string, rarity: number): number
	local rarityDef = Rarities.get(rarity)
	local function mean(tier: ItemEffects.Tier, count: number): number
		local pool = ItemEffects.pool(classId, tier)
		if count <= 0 or #pool == 0 then
			return 0
		end
		local sum = 0
		for _, effect in pool do
			sum += ItemScore.effectPoints(effect)
		end
		return count * sum / #pool
	end
	return mean("legendary", rarityDef.legendaryEffects) + mean("mythic", rarityDef.mythicEffects)
end

-- Points of an item on each axis (before axis multipliers) and the total for the context.
function ItemScore.breakdown(item: ItemInstance, context: Context | string): Breakdown
	local ctx = contextOf(context)
	local classId = ctx.classId
	local path = pathWeights(ctx)
	local pathStats: { [string]: number } = if path then path.stats or {} else {}
	local out: Breakdown = { dmg = 0, surv = 0, support = 0, util = 0, total = 0 }
	local function add(axis: string, points: number)
		(out :: any)[axis] += points
	end

	local stats = ItemRoll.itemStats(item)
	local trait = stats.trait
	local contrib = trait and trait.contrib
	-- Every trait counts once: what itemStats added from it leaves the stats and the trait is valued as a whole.
	local flat = without(stats.flat, contrib and contrib.flat)
	local hooks = without(stats.hooks, contrib and contrib.hooks)

	for stat, value in flat do
		local weight = statWeight(classId, stat)
		if weight and value ~= 0 then
			add(weight.axis, value * weight.w * (pathStats[stat] or 1))
		end
	end
	for stat, value in stats.pct do
		local weight = statWeight(classId, stat)
		if weight and weight.w > 0 then
			add(weight.axis, value * ItemWeights.PCT_POINTS * (pathStats[stat] or 1))
		end
	end
	for id, value in hooks do
		if value ~= 0 then
			local weight = hookWeight(classId, id)
			local situational = if weight.situational then ItemWeights.SITUATIONAL else 1
			add(weight.axis, value * weight.w * situational * (pathStats[id] or 1))
		end
	end
	if trait then
		local weight = ItemWeights.traits[trait.id]
		if weight then
			local mul = if path and path.traits then path.traits[trait.id] or 1 else 1
			add(weight.axis, weight.pct * ItemWeights.PCT_POINTS * trait.power * mul)
		end
	end
	-- S134g: every skill effect of the context's class counts once by its estimate (Data/ItemEffects score: % of one
	-- axis, like a trait); an effect of another class is worth nothing to this one. S138: an effect of another pool than
	-- ctx.poolId counts OTHER_POOL.
	for _, effect in ItemEffects.ofItem(item, classId) do
		if effect.class == classId then
			local other = ctx.poolId ~= nil and effect.pool ~= "common" and effect.pool ~= ctx.poolId
			add(effect.score.axis, ItemScore.effectPoints(effect) * (if other then ItemWeights.OTHER_POOL else 1))
		end
	end
	if stats.weapon then
		add("dmg", ItemScore.weaponDps(item, classId) * ItemWeights.WEAPON)
	end

	local classAxes: { [string]: number } = ItemWeights.axes[classId] or {}
	local pathAxes: { [string]: number } = if path then path.axes or {} else {}
	for _, axis in ItemWeights.AXES do
		out.total += (out :: any)[axis] * (classAxes[axis] or 1) * (pathAxes[axis] or 1)
	end
	return out
end

function ItemScore.score(item: ItemInstance, ctx: Context | string): number
	return ItemScore.breakdown(item, ctx).total
end

-- True when `candidate` is equippable by the character and scores higher than what it would replace
-- (`equipped` nil = empty slot).
function ItemScore.isUpgrade(
	candidate: ItemInstance,
	equipped: ItemInstance?,
	context: Context | string,
	level: number
): boolean
	local ctx = contextOf(context)
	local def = Items.get(candidate.id)
	if not def or not def.slot or def.category ~= "equipment" then
		return false
	end
	if def.classes and not table.find(def.classes, ctx.classId) then
		return false
	end
	if ItemRoll.requiredLevel(candidate) > level then
		return false
	end
	if not equipped then
		return true
	end
	return ItemScore.score(candidate, ctx) > ItemScore.score(equipped, ctx) * ItemWeights.UPGRADE_MARGIN
end

local function round1(value: number): number
	return math.floor(value * 10 + 0.5) / 10
end

-- S68 (STATY 11): the comparison in the tooltip as % of each axis. The weapon part is the relative DPS change; the
-- rest are axis points (before the class / path axis multipliers, which only rank items) over PCT_POINTS. nil for
-- an empty slot (nothing replaced) or an unknown class.
function ItemScore.percentDelta(candidate: ItemInstance, replaced: { ItemInstance }, context: Context | string): Delta?
	local ctx = contextOf(context)
	if #replaced == 0 or not Classes.get(ctx.classId) then
		return nil
	end
	local function axes(item: ItemInstance): (number, number, number, number)
		local b = ItemScore.breakdown(item, ctx)
		local dps = ItemScore.weaponDps(item, ctx.classId)
		return b.dmg - dps * ItemWeights.WEAPON, b.surv, b.support, dps
	end
	local dmg, surv, support, newDps = axes(candidate)
	local oldDps = 0
	for _, item in replaced do
		local d, s, p, dps = axes(item)
		dmg -= d
		surv -= s
		support -= p
		oldDps += dps
	end
	local weaponPart = if newDps > 0 and oldDps > 0 then (newDps / oldDps - 1) * 100 else 0
	return {
		dmg = round1(weaponPart + dmg / ItemWeights.PCT_POINTS),
		surv = round1(surv / ItemWeights.PCT_POINTS),
		support = round1(support / ItemWeights.PCT_POINTS),
	}
end

-- Item the candidate would replace: the slot's item; rings: the weaker of ring1 / ring2 by score, nil while a ring
-- slot is free (the new ring goes there). The "Better item" card, the tooltip and /tooltip all use it.
function ItemScore.replaced(def: Items.ItemDef, equipment: { [string]: any }, context: Context | string): ItemInstance?
	if not def.slot or def.slot == "backpack" then
		return nil
	end
	if def.slot == "ring" then
		local a, b = equipment.ring1, equipment.ring2
		if not a or not b then
			return nil
		end
		local ctx = contextOf(context)
		return if ItemScore.score(a, ctx) <= ItemScore.score(b, ctx) then a else b
	end
	return equipment[def.slot]
end

-- Whether a two-handed weapon in hand keeps an off-hand item from being worn (Logic/EquipFit "twoHanded"): no upgrade
-- while it is held.
function ItemScore.blocked(def: Items.ItemDef, equipment: { [string]: any }): boolean
	local held = equipment.weapon
	local weapon = if def.slot == "offhand" and type(held) == "table" then Items.get(held.id) else nil
	return weapon ~= nil and weapon.weapon ~= nil and weapon.weapon.twoHanded == true
end

-- Whether a stat / hook key (after resolving line ids) has any weight: common, some class, hooks or a prefix.
local function knownKey(key: string): boolean
	if ItemWeights.common[key] or ItemWeights.hooks[key] or prefixWeight(key) then
		return true
	end
	for _, byClass in ItemWeights.class do
		if byClass[key] then
			return true
		end
	end
	return false
end

ItemScore.knownKey = function(key: string): boolean
	return knownKey(resolveKey(key))
end

-- Unknown keys of path weights (paths.spec): axes outside the four, stats without a weight, unknown traits.
function ItemScore.validateWeights(weights: ItemWeights.ItemWeights): { string }
	local problems: { string } = {}
	local axes: { [string]: number } = weights.axes or {}
	local stats: { [string]: number } = weights.stats or {}
	local traits: { [string]: number } = weights.traits or {}
	for axis in axes do
		if not table.find(ItemWeights.AXES, axis :: any) then
			table.insert(problems, `axes.{axis}`)
		end
	end
	for key in stats do
		if not knownKey(resolveKey(key)) then
			table.insert(problems, `stats.{key}`)
		end
	end
	for id in traits do
		if not ItemTraits.get(id) then
			table.insert(problems, `traits.{id}`)
		end
	end
	table.sort(problems)
	return problems
end

return ItemScore
