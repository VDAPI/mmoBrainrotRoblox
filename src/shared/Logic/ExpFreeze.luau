--!strict
-- Owner 2026-12-10: the Monk of Oblivion (Data/Npcs service "expfreeze") lets a character stay in a
-- level range for longer (an arena bracket, level-locked content):
--   * EXP freeze: owner 2026-12-11: a time bought for gold (Config.ExpFreeze.options: 1 h, 6 h, 1 day, 1 week). Until
--     character.expFrozenUntil (Util/Clock seconds) the character gains no EXP from any source; the EXP is lost, never
--     banked; gold, items and every other reward still come. A purchase while frozen adds to the time left (up to
--     maxSeconds). Unfreezing early at the monk is free, without a refund. Not at the top level. The old switch
--     (character.expFrozen = true, 2026-12-10) still counts as frozen until the player unfreezes.
--   * The level down (2026-12-10) was removed by the owner 2026-12-12.
-- ExpFreezeService checks and pays with these rules; the monk's confirmation shows the same numbers.

local Config = require("../Config")

local ExpFreeze = {}

export type Option = { id: string, seconds: number, goldPerLevel: number, goldMin: number }

local function priced(rules: { goldPerLevel: number, goldMin: number }, level: number): number
	return math.max(rules.goldMin, rules.goldPerLevel * math.max(1, math.floor(level)))
end

-- The freeze option of this id (Config.ExpFreeze.options), or nil.
function ExpFreeze.option(id: string): Option?
	for _, option in Config.ExpFreeze.options do
		if option.id == id then
			return option
		end
	end
	return nil
end

-- Gold to freeze the EXP at this level for the option (0 for an unknown option).
function ExpFreeze.freezeCost(level: number, optionId: string): number
	local option = ExpFreeze.option(optionId)
	return if option then priced(option, level) else 0
end

-- Shop audit 2026-12-15 (P3): the option's gold for one hour of freeze at this level, rounded (the window's comparison
-- line; 0 for an unknown option).
function ExpFreeze.perHour(level: number, optionId: string): number
	local option = ExpFreeze.option(optionId)
	if not option or option.seconds <= 0 then
		return 0
	end
	return math.floor(priced(option, level) * 3600 / option.seconds + 0.5)
end

-- Seconds of freeze left: math.huge for the old switch (expFrozen = true), 0 when not frozen.
function ExpFreeze.left(frozen: boolean?, frozenUntil: number?, now: number): number
	if frozen == true then
		return math.huge
	end
	if type(frozenUntil) == "number" and frozenUntil > now then
		return frozenUntil - now
	end
	return 0
end

-- The freeze time left as a text key and its args ("expfreeze.left.days" / ".hours" / ".forever"; Localization).
function ExpFreeze.leftText(seconds: number): (string, { [string]: number })
	if seconds == math.huge then
		return "expfreeze.left.forever", {}
	end
	local total = math.max(0, math.ceil(seconds / 60)) -- minutes
	local days, hours, minutes = total // 1440, (total % 1440) // 60, total % 60
	if days > 0 then
		return "expfreeze.left.days", { d = days, h = hours }
	end
	return "expfreeze.left.hours", { h = hours, m = minutes }
end

-- Whether the EXP is frozen now.
function ExpFreeze.isFrozen(frozen: boolean?, frozenUntil: number?, now: number): boolean
	return ExpFreeze.left(frozen, frozenUntil, now) > 0
end

-- The new end of the freeze after buying the option now (the time left plus the option, capped at maxSeconds).
function ExpFreeze.extendedUntil(frozenUntil: number?, now: number, optionId: string): number
	local option = ExpFreeze.option(optionId)
	local base = if type(frozenUntil) == "number" and frozenUntil > now then frozenUntil else now
	local until_ = base + (if option then option.seconds else 0)
	return math.min(until_, now + Config.ExpFreeze.maxSeconds)
end

-- Whether the freeze option can be bought now: (ok, error key, price). `left` = ExpFreeze.left now.
function ExpFreeze.checkFreeze(
	level: number,
	optionId: string,
	left: number,
	gold: number,
	maxLevel: number?
): (boolean, string?, number)
	local option = ExpFreeze.option(optionId)
	if not option then
		return false, "error.badRequest", 0
	end
	local price = priced(option, level)
	if level >= (maxLevel or Config.MaxLevel) then
		return false, "expfreeze.error.max", price
	end
	if left == math.huge or left + option.seconds > Config.ExpFreeze.maxSeconds then
		return false, "expfreeze.error.long", price
	end
	if gold < price then
		return false, "shop.error.gold", price
	end
	return true, nil, price
end

return ExpFreeze
