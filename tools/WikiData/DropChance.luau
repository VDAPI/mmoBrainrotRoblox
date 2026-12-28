--!strict
-- The exact chance that a character of a class gets an item of a rarity from one kill (2026-12-28, critic round 4):
-- the same steps as Logic/Loot (level of the drop -> slot -> base of the class -> rarity, craft-only slots moved to
-- the others) counted instead of rolled. tests/wikidump.spec compares it with Loot.rollMonsterLoot / rollBossItem.

local Classes = require("../../src/shared/Data/Classes")
local Config = require("../../src/shared/Config")
local ItemRoll = require("../../src/shared/Logic/ItemRoll")
local Items = require("../../src/shared/Data/Items")
local Loot = require("../../src/shared/Logic/Loot")
local LootTables = require("../../src/shared/Data/LootTables")
local Rarities = require("../../src/shared/Data/Rarities")

type Weights = { [string]: number }

local DropChance = {}

-- A base a drop picks from (as in Logic/Loot: no named items).
local function isBase(def: any): boolean
	return def.slot ~= nil and def.tier ~= nil and not def.fixedBonuses and not def.bossLegend
end

-- slot -> tier -> its bases
local BASES: { [string]: { [number]: { any } } } = {}
for _, def in Items.byId :: { [string]: any } do
	if def.category == "equipment" and isBase(def) then
		BASES[def.slot] = BASES[def.slot] or {}
		BASES[def.slot][def.tier] = BASES[def.slot][def.tier] or {}
		table.insert(BASES[def.slot][def.tier], def)
	end
end

local function wears(def: any, class: string): boolean
	return def.classes == nil or table.find(def.classes, class) ~= nil
end

local counted: { [string]: { number } } = {}
local function usableCount(slot: string, tier: number, class: string): (number, number)
	local key = `{slot}:{tier}:{class}`
	if not counted[key] then
		local list = BASES[slot] and BASES[slot][tier] or {}
		local n = 0
		for _, def in list do
			n += if wears(def, class) then 1 else 0
		end
		counted[key] = { n, #list }
	end
	return counted[key][1], counted[key][2]
end

local function shareOf(slots: Weights, slot: string): number
	local total = 0
	for _, w in slots do
		total += w
	end
	return if total > 0 then (slots[slot] or 0) / total else 0
end

-- Loot.pickItem: the class's bases with `bias`, else every base of the slot.
local function pickItem(def: any, slots: Weights, tier: number, bias: number, class: string): number
	if def.tier ~= tier or not isBase(def) then
		return 0
	end
	local usable, all = usableCount(def.slot, tier, class)
	if all == 0 then
		return 0
	end
	local own = if usable == 0 then 1 / all elseif wears(def, class) then 1 / usable else 0
	return shareOf(slots, def.slot) * (bias * own + (1 - bias) / all)
end

-- Loot.pickUsable: only slots and bases of the class.
local function pickUsable(def: any, slots: Weights, tier: number, class: string): number
	if def.tier ~= tier or not isBase(def) or not wears(def, class) then
		return 0
	end
	local open: Weights = {}
	for slot, w in slots do
		if w > 0 and usableCount(slot, tier, class) > 0 then
			open[slot] = w
		end
	end
	return shareOf(open, def.slot) / (usableCount(def.slot, tier, class))
end

-- One item of `rarity` picked by Loot.pickItem and passed through Loot.keepDroppable.
local function kept(def: any, slots: Weights, tier: number, bias: number, class: string, rarity: number): number
	if Loot.isCraftOnly(def.id, rarity) then
		return 0
	end
	local p = pickItem(def, slots, tier, bias, class)
	for slot in slots do
		local base = BASES[slot] and BASES[slot][tier] and BASES[slot][tier][1]
		if base and Loot.isCraftOnly(base.id, rarity) then
			p += shareOf(slots, slot) * pickUsable(def, Loot.droppableSlots(slots), tier, class)
		end
	end
	return p
end

local function normalized(weights: { [number]: number }): { [number]: number }
	local total, out = 0, {}
	for _, w in weights do
		total += w
	end
	for rarity, w in weights do
		out[rarity] = w / total
	end
	return out
end

-- Mean of `f(tier)` over the item levels a drop of base level `level` can have (ItemRoll.dropLevel).
local function overLevels(level: number, f: (tier: number) -> number): number
	local low, high = ItemRoll.dropLevelRange(level)
	local sum = 0
	for ilvl = low, high do
		sum += f(Items.generate.tierFor(ilvl))
	end
	return sum / (high - low + 1)
end

-- At least one `def` of `rarity` from a kill: `baseLevels` = the drop levels of the spawns (an equal share each).
function DropChance.monster(
	defId: string,
	monster: any,
	variant: string,
	baseLevels: { number },
	class: string,
	weights: { [number]: number },
	rarity: number
): number
	local def = Items.get(defId) :: any
	local share = normalized(weights)[rarity] or 0
	if share <= 0 or not def.slot then
		return 0
	end
	local slots = LootTables.slotsFor(monster.id, variant)
	local bias = (LootTables.get(monster.lootTable) :: any).classBias
	local drops = Rarities.itemDrops[variant] or Rarities.itemDrops.normal
	local sum = 0
	for _, level in baseLevels do
		local p = share
			* overLevels(level, function(tier)
				return kept(def, slots, tier, bias, class, rarity)
			end)
		local extra = drops.extra or 0
		local any = 0
		for n = drops.min, drops.max do
			any += (1 - extra) * (1 - (1 - p) ^ n) + extra * (1 - (1 - p) ^ (n + 1))
		end
		sum += drops.chance * any / (drops.max - drops.min + 1)
	end
	return sum / #baseLevels
end

-- The one item of a dungeon boss on the first kill of the day, without counters (Loot.rollBossItem): a rolled item,
-- one of its named Mythics or its Legendary weapon of the class.
function DropChance.boss(defId: string, bossId: string, class: string, rarity: number): number
	local def = Items.get(defId) :: any
	local boss = LootTables.bosses[bossId]
	local chances = Loot.bossChances(bossId, 0)
	local slots = LootTables.bossSlots
	local bias = Config.BossLoot.legendaryClassShare
	if rarity == Rarities.MYTHIC then
		local named = {}
		for _, id in Loot.droppableNamed(boss.named, rarity) do
			if wears(Items.get(id), class) then
				table.insert(named, id)
			end
		end
		local namedShare = if #named > 0 then Config.BossLoot.mythicNamedShare else 0
		if table.find(named, defId) then
			return chances.mythic * namedShare / #named
		end
		return chances.mythic
			* (1 - namedShare)
			* pickUsable(
				def,
				Loot.droppableSlots(slots),
				Items.generate.tierFor(boss.level),
				class
			)
	elseif rarity == Rarities.LEGENDARY then
		local own = boss.legends[class]
		local namedShare = if own and Items.get(own) then LootTables.BOSS_LEGEND_SHARE else 0
		if defId == own then
			return chances.legendary * namedShare
		end
		return chances.legendary
			* (1 - namedShare)
			* kept(def, slots, Items.generate.tierFor(boss.level), bias, class, rarity)
	end
	local share = normalized(Rarities.dropWeights.boss)[rarity] or 0
	return (1 - chances.mythic - chances.legendary)
		* share
		* overLevels(boss.level, function(tier)
			return pickItem(def, slots, tier, bias, class)
		end)
end

-- rarity key -> { lowest, highest } chance in percent (the export keeps 4 decimals) over the classes that can wear the item (rarities without a chance left out).
function DropChance.table(defId: string, chance: (class: string, rarity: number) -> number): { [string]: { number } }
	local def = Items.get(defId) :: any
	local out: { [string]: { number } } = {}
	for _, r in Rarities.list do
		local low, high = math.huge, 0
		for _, class in Classes.order do
			if wears(def, class) then
				local p = chance(class, r.id)
				if p > 0 then
					low, high = math.min(low, p), math.max(high, p)
				end
			end
		end
		if high > 0 then
			out[r.key] = { low * 100, high * 100 }
		end
	end
	return out
end

return DropChance
