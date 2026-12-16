--!strict
-- The player profile's numbers and "Compare with me" (audyt R01 postac-okno P6; owner 2026-12-15). Pure (Lune tests).
--   ProfileCompare.vals(values, magic)          -> the few derived values a profile carries (`atk` = the class's attack)
--   ProfileCompare.tiles(vals, level)           -> the profile's three tiles: damage, armour as % of a monster's hit of
--                                                  the character's level, life
--   ProfileCompare.arrow(theirs, mine, tol?)    -> "up" | "down" | nil: theirs above / below mine by more than `tol`
--                                                  (a share, default Config.Profile.compareTolerance)
--   ProfileCompare.slotArrow(theirItem, theirClass, myItem, myClass, tol?) -> the same for one equipment slot: each
--                                                  item scored for the class that wears it (Logic/ItemScore), an empty
--                                                  slot is below any item
--   ProfileCompare.stamp(at, now, utc?)         -> { today: boolean, day: string, time: string } of a saved state
--                                                  ("14:20", or "12.12 14:20" from another day; the viewer's local
--                                                  time, `utc` for tests)
-- Only fight stats and the gear are compared, never anything bought (no pay2win in the comparison either).

local CharacterPower = require("./CharacterPower")
local Config = require("../Config")
local ItemScore = require("./ItemScore")

local ProfileCompare = {}

export type Vals = { atk: number, armor: number, maxHp: number, crit: number, magic: boolean }
export type Tile = { id: string, value: number }
export type Stamp = { today: boolean, day: string, time: string }

local function num(value: any): number
	return if type(value) == "number" and value == value then value else 0
end

function ProfileCompare.vals(values: { [string]: number }?, magic: boolean): Vals
	local v: { [string]: any } = values or {}
	return {
		atk = num(if magic then v.magAtk else v.physAtk),
		armor = num(v.armor),
		maxHp = num(v.maxHp),
		crit = num(v.critChance),
		magic = magic,
	}
end

-- The three tiles in their order (Localization profile.tile.<id>).
function ProfileCompare.tiles(vals: Vals, level: number): { Tile }
	return {
		{ id = "damage", value = vals.atk },
		{ id = "armor", value = CharacterPower.reduction("armor", vals.armor, level) },
		{ id = "life", value = vals.maxHp },
	}
end

function ProfileCompare.arrow(theirs: number, mine: number, tol: number?): string?
	local share = tol or Config.Profile.compareTolerance
	local a, b = num(theirs), num(mine)
	if a == b then
		return nil
	end
	local base = math.max(math.abs(a), math.abs(b))
	if base <= 0 or math.abs(a - b) / base <= share then
		return nil
	end
	return if a > b then "up" else "down"
end

local function scoreOf(item: any, classId: string?): number?
	if type(item) ~= "table" or type(item.id) ~= "string" then
		return nil
	end
	local ok, value = pcall(ItemScore.score, item, classId or "")
	return if ok and type(value) == "number" and value == value then value else 0
end

function ProfileCompare.slotArrow(
	theirItem: any,
	theirClass: string?,
	myItem: any,
	myClass: string?,
	tol: number?
): string?
	local theirs, mine = scoreOf(theirItem, theirClass), scoreOf(myItem, myClass)
	if theirs == nil and mine == nil then
		return nil
	elseif mine == nil then
		return "up"
	elseif theirs == nil then
		return "down"
	end
	return ProfileCompare.arrow(theirs :: number, mine :: number, tol)
end

function ProfileCompare.stamp(at: number, now: number, utc: boolean?): Stamp
	local t = math.max(0, math.floor(at))
	local z = if utc then "!" else ""
	return {
		today = os.date(`{z}%Y-%m-%d`, t) == os.date(`{z}%Y-%m-%d`, math.floor(now)),
		day = os.date(`{z}%d.%m`, t) :: string,
		time = os.date(`{z}%H:%M`, t) :: string,
	}
end

return ProfileCompare
