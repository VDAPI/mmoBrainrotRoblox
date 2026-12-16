--!strict
-- Potion interval (S54, ROZWOJ 8): walka-E (owner 2026-12-15, changes answer 28 / S54) one Config.PotionCooldown
-- (6 s) at every level; before, 1.5 s up to 20 growing to ~10 s from 70. The only source of the interval for
-- PotionService, the potion bar and the wiki. S87: the level a potion needs (requiredLevel, canDrink). walka-E: how
-- much a potion restores (restore: a share of the pool). Pure.

local Config = require("../Config")
local Items = require("../Data/Items")

local Potions = {}

-- S87 (balance plan D3): the character level a potion needs (its definition's level: Great 45, Mighty 70); 1 for
-- anything that is not a potion. Old stacks carry ilvl 1, so the rule reads the definition, never the stack.
function Potions.requiredLevel(def: Items.ItemDef?): number
	if def and def.use and def.use.kind == "potion" then
		return def.level or 1
	end
	return 1
end

-- Whether a character of `level` may drink the potion `def` (PotionService.drink; the shop, the backpack and the
-- tooltip show the same threshold).
function Potions.canDrink(def: Items.ItemDef?, level: number): boolean
	return level >= Potions.requiredLevel(def)
end

-- Whether `def` may sit in the potion bar slot `kind` ("hp" | "mana" | "energy"): a potion of that resource.
-- S122: the Elixir of Wholeness fits every potion slot. PotionService.setPotionSlot, the drop on a slot
-- (ItemController) and the slot's choice list (PotionBar) use this one rule.
function Potions.fitsSlot(def: Items.ItemDef?, kind: string): boolean
	local use = def and def.use
	if not use then
		return false
	end
	return (use.kind == "potion" and use.resource == kind) or use.kind == "fullElixir"
end

-- Seconds between two potions of the same kind at character level `level` (walka-E: the same at every level).
function Potions.interval(_level: number): number
	return Config.PotionCooldown
end

-- walka-E: the share of the pool (0-1) the potion `def` restores; 0 for anything that is not a potion.
function Potions.share(def: Items.ItemDef?): number
	local use = def and def.use
	if not use or use.kind ~= "potion" then
		return 0
	end
	return (use.pct or 0) / 100
end

-- walka-E: what the potion `def` restores to a pool of `maxPool` (whole number, PotionService and the tooltip).
function Potions.restore(def: Items.ItemDef?, maxPool: number): number
	return math.floor(Potions.share(def) * math.max(0, maxPool) + 0.5)
end

-- 2026-12-15 (audyt-spolecznosc P7): what an ordinary potion of `amount` restores with the derived stat potionHeal
-- (% more; guild skill "healer"), rounded.
function Potions.restored(amount: number, potionHeal: number?): number
	return math.floor(amount * (1 + math.max(0, potionHeal or 0) / 100) + 0.5)
end

-- Audit R01 (mikstury P2): the ordinary potions of `resource`, by quality (tier, then id). Built once.
local byResource: { [string]: { Items.ItemDef } } = {}
function Potions.ofResource(resource: string): { Items.ItemDef }
	local list = byResource[resource]
	if list then
		return list
	end
	local found: { Items.ItemDef } = {}
	for _, def in Items.byId do
		if def.use and def.use.kind == "potion" and def.use.resource == resource then
			table.insert(found, def)
		end
	end
	table.sort(found, function(a, b)
		local ta, tb = a.tier or 0, b.tier or 0
		if ta ~= tb then
			return ta < tb
		end
		return a.id < b.id
	end)
	byResource[resource] = found
	return found
end

-- Audit R01 (mikstury P2, owner 2026-12-15): a bar slot is a kind, not one quality. When the slot's potion `anchorId`
-- is gone, the nearest quality the player carries (`owned`) and may drink at `level`: lower ones first (nearest down),
-- then higher (nearest up). With no ordinary potion of `resource` in the slot (empty, or the Elixir of Wholeness) the
-- best one carried. nil: none carried. PotionService (key, bar, Auto Potions, Auto Hunt) uses this one rule.
function Potions.fallback(
	anchorId: string?,
	resource: string,
	level: number,
	owned: (itemId: string) -> boolean
): string?
	local list = Potions.ofResource(resource)
	local anchorIndex: number? = nil
	for i, def in list do
		if def.id == anchorId then
			anchorIndex = i
			break
		end
	end
	local function usable(def: Items.ItemDef): boolean
		return def.id ~= anchorId and Potions.canDrink(def, level) and owned(def.id)
	end
	if anchorIndex then
		for i = anchorIndex - 1, 1, -1 do
			if usable(list[i]) then
				return list[i].id
			end
		end
		for i = anchorIndex + 1, #list do
			if usable(list[i]) then
				return list[i].id
			end
		end
		return nil
	end
	for i = #list, 1, -1 do
		if usable(list[i]) then
			return list[i].id
		end
	end
	return nil
end

return Potions
