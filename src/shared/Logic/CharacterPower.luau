--!strict
-- Character power and the character card's numbers (audyt R01 postac-okno P1, P5; owner 2026-12-15). Pure.
--   CharacterPower.raw(player)          -> FightSim.power against the generic monster of the player's level (the model
--                                          of /balance and tests/Balance.power)
--   CharacterPower.of(level, values, hooks, magic) -> the shown power (x Data/CharacterPower.scale, whole)
--   CharacterPower.norm(level)          -> the shown power of the convention player of that level (Data/PowerNorm)
--   CharacterPower.rating(power, level) -> "weak" | "fair" | "strong" | "top" (Data/CharacterPower.bands)
--   CharacterPower.reduction(kind, value, level) -> % of a monster's hit of `level` that armour / magic resistance
--                                          takes away (Logic/Damage.reduction; armour as it counts against monsters)
-- Only fight stats feed it (DPS and effective HP), so nothing bought for Robux raises it (no pay2win).

local Data = require("../Data/CharacterPower")
local Damage = require("./Damage")
local FightSim = require("./FightSim")
local MonsterStats = require("./MonsterStats")
local PowerNorm = require("../Data/PowerNorm")

local CharacterPower = {}

-- The generic monster of /balance (Admin/Combat): no family, melee, every multiplier 1.
local GENERIC = table.freeze({ hpMul = 1, atkMul = 1, defMul = 1, speed = 1, attack = "melee" })

local monsters: { [number]: any } = {}
local function monsterAt(level: number): any
	local m = monsters[level]
	if m == nil then
		m = (MonsterStats.compute :: any)(GENERIC, level, "normal")
		monsters[level] = m
	end
	return m
end

local function clampLevel(level: number): number
	return math.clamp(math.floor(level), 1, #PowerNorm.norm)
end

function CharacterPower.raw(p: FightSim.Player): number
	return FightSim.power(p, monsterAt(math.max(1, p.level)), FightSim.SKILL_DPS)
end

function CharacterPower.of(
	level: number,
	values: { [string]: number },
	hooks: { [string]: number }?,
	magic: boolean
): number
	local p: FightSim.Player = { level = level, values = values, hooks = hooks or {}, magic = magic }
	local value = CharacterPower.raw(p) * Data.scale
	return if value == value then math.floor(value + 0.5) else 0
end

function CharacterPower.norm(level: number): number
	return math.floor(PowerNorm.norm[clampLevel(level)] * Data.scale + 0.5)
end

function CharacterPower.rating(power: number, level: number): string
	local norm = CharacterPower.norm(level)
	local ratio = if norm > 0 then power / norm else 1
	for _, band in Data.bands do
		if band.upTo == nil or ratio < band.upTo then
			return band.id
		end
	end
	return Data.bands[#Data.bands].id
end

function CharacterPower.reduction(kind: "armor" | "mres", value: number, level: number): number
	local defense = if kind == "armor" then Damage.playerArmor(value) else math.max(0, value)
	return Damage.reduction(defense, math.max(1, level)) * 100
end

-- Stat points go by the plan on their own (Data/CharacterPower.autoStatsUntil): the player's choice, or below the level
-- while he made none. `asks`: the window asks once whether to go on (from the level, no choice yet).
function CharacterPower.autoStats(choice: boolean?, level: number): (boolean, boolean)
	if choice ~= nil then
		return choice, false
	end
	local below = level < Data.autoStatsUntil
	return below, not below
end

return CharacterPower
