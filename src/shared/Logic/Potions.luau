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

return Potions
