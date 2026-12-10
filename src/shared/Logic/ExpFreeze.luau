--!strict
-- Owner 2026-12-10: the Monk of Oblivion (Data/Npcs services "expfreeze" and "leveldown") lets a character stay in a
-- level range for longer (an arena bracket, level-locked content):
--   * EXP freeze: for gold (Config.ExpFreeze) the character gains no EXP from any source until it unfreezes at the monk
--     (free). The EXP is lost, never banked; gold, items and every other reward still come. Not at the top level.
--   * Level down: for gold (Config.LevelDown) one level down (EXP of the new level 0), not below minLevel, once per
--     cooldown, only with no equipped item above the new level (no high gear kept in a low bracket).
-- ExpFreezeService checks and pays with these rules; the monk's confirmations show the same numbers.

local Config = require("../Config")

local ExpFreeze = {}

local function priced(rules: { goldPerLevel: number, goldMin: number }, level: number): number
	return math.max(rules.goldMin, rules.goldPerLevel * math.max(1, math.floor(level)))
end

-- Gold to freeze the EXP at this level (unfreezing is free).
function ExpFreeze.freezeCost(level: number): number
	return priced(Config.ExpFreeze, level)
end

-- Gold to go one level down from this level.
function ExpFreeze.levelDownCost(level: number): number
	return priced(Config.LevelDown, level)
end

-- Whether the freeze can be switched now: (ok, error key, price). Unfreezing is always free and allowed.
function ExpFreeze.checkFreeze(
	level: number,
	frozen: boolean,
	gold: number,
	maxLevel: number?
): (boolean, string?, number)
	if frozen then
		return true, nil, 0
	end
	local price = ExpFreeze.freezeCost(level)
	if level >= (maxLevel or Config.MaxLevel) then
		return false, "expfreeze.error.max", price
	end
	if gold < price then
		return false, "shop.error.gold", price
	end
	return true, nil, price
end

-- Seconds left until the next level down (0 = ready). `last` = unix time of the previous one (nil = never).
function ExpFreeze.cooldownLeft(last: number?, now: number): number
	if type(last) ~= "number" then
		return 0
	end
	return math.max(0, math.ceil(last + Config.LevelDown.cooldown - now))
end

-- Whether a character may go one level down now: (ok, error key, price). `gearLevel` = the highest required level of
-- the equipped items.
function ExpFreeze.checkLevelDown(
	level: number,
	gold: number,
	last: number?,
	now: number,
	gearLevel: number
): (boolean, string?, number)
	local rules = Config.LevelDown
	local price = ExpFreeze.levelDownCost(level)
	if level <= rules.minLevel then
		return false, "leveldown.error.min", price
	end
	if ExpFreeze.cooldownLeft(last, now) > 0 then
		return false, "leveldown.error.cooldownNow", price
	end
	if gearLevel > level - 1 then
		return false, "leveldown.error.gearNow", price
	end
	if gold < price then
		return false, "shop.error.gold", price
	end
	return true, nil, price
end

return ExpFreeze
