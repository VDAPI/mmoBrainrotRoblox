--!strict
-- Owner 2026-12-08 (POPRAWKI1 #14): the Monk of Oblivion (Data/Npcs service "expreset") takes the EXP of the current
-- level back to 0 for gold: level 40 at 99% becomes level 40 at 0%, never a level down. Price: Config.ExpReset
-- goldPerLevel x level, at least goldMin. ExpResetService checks and pays with these rules; the NPC's confirmation
-- shows the same numbers.

local Config = require("../Config")

local ExpReset = {}

-- Gold for one reset at this level.
function ExpReset.cost(level: number): number
	local rules = Config.ExpReset
	return math.max(rules.goldMin, rules.goldPerLevel * math.max(1, math.floor(level)))
end

-- Whether a character may reset now: (ok, error key, price). Max level keeps no EXP; 0 EXP has nothing to reset.
function ExpReset.check(level: number, exp: number, gold: number, maxLevel: number?): (boolean, string?, number)
	local price = ExpReset.cost(level)
	if level >= (maxLevel or Config.MaxLevel) then
		return false, "expreset.error.max", price
	end
	if exp <= 0 then
		return false, "expreset.error.nothing", price
	end
	if gold < price then
		return false, "shop.error.gold", price
	end
	return true, nil, price
end

return ExpReset
