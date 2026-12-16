--!strict
-- Pet levels, PD, daily limits and fight numbers (owner 2026-12-15, pets variant A; data Data/PetLevels,
-- Data/PetCombat, Data/PetTreats). Pure: PetService writes what these return, the pet window and the HUD read the same.
--
-- Save (account, reconcile adds it, no migration; a pet without an entry is level 1 with 0 PD):
--   account.pets.levels = { [petId] = { lv, xp } }        xp = PD gathered towards the next level (0 at MAX_LEVEL)
--   account.pets.daily  = { day, fight, feed, rusk, bought, task, taskDone }   (UTC day; counters of that day)

local MonsterStats = require("./MonsterStats")
local PetCombat = require("../Data/PetCombat")
local PetLevels = require("../Data/PetLevels")
local PetTreats = require("../Data/PetTreats")
local Time = require("./Time")

export type Entry = { lv: number, xp: number }
export type Daily = {
	day: number,
	fight: number, -- PD from kills and the pet task today
	feed: number, -- PD from treats today
	rusk: number, -- Tracker's Rusks fed today
	bought: number, -- Tracker's Rusks bought from the Trainer today
	task: number, -- progress of today's pet task
	taskDone: boolean,
}

local PetProgress = {}

-- The entry of pet `id` (a copy; level 1 / 0 PD without one, clamped to the data's range).
function PetProgress.entry(levels: { [string]: any }?, id: string): Entry
	local raw = if type(levels) == "table" then levels[id] else nil
	local lv = if type(raw) == "table" and type(raw.lv) == "number" then raw.lv else 1
	local xp = if type(raw) == "table" and type(raw.xp) == "number" then raw.xp else 0
	lv = math.clamp(math.floor(lv), 1, PetLevels.MAX_LEVEL)
	xp = if lv >= PetLevels.MAX_LEVEL then 0 else math.max(0, math.floor(xp))
	return { lv = lv, xp = xp }
end

-- PD from `level` to the next (0 at the top).
function PetProgress.toNext(level: number): number
	return if level >= PetLevels.MAX_LEVEL then 0 else PetLevels.costToNext(level)
end

-- PD from level 1 to `level`.
function PetProgress.totalTo(level: number): number
	local sum = 0
	for n = 1, math.min(level, PetLevels.MAX_LEVEL) - 1 do
		sum += PetLevels.costToNext(n)
	end
	return sum
end

-- `entry` after `amount` PD: the new entry and the levels gained (PD past the top are lost).
function PetProgress.addExp(entry: Entry, amount: number): (Entry, number)
	local lv, xp = entry.lv, entry.xp + math.max(0, math.floor(amount))
	local gained = 0
	while lv < PetLevels.MAX_LEVEL and xp >= PetLevels.costToNext(lv) do
		xp -= PetLevels.costToNext(lv)
		lv += 1
		gained += 1
	end
	if lv >= PetLevels.MAX_LEVEL then
		xp = 0
	end
	return { lv = lv, xp = xp }, gained
end

-- Today's counters (a copy; zeroed on a new UTC day).
function PetProgress.today(daily: any, now: number): Daily
	local day = Time.dayNumber(now)
	local d = if type(daily) == "table" then daily else {}
	if d.day ~= day then
		return { day = day, fight = 0, feed = 0, rusk = 0, bought = 0, task = 0, taskDone = false }
	end
	return {
		day = day,
		fight = tonumber(d.fight) or 0,
		feed = tonumber(d.feed) or 0,
		rusk = tonumber(d.rusk) or 0,
		bought = tonumber(d.bought) or 0,
		task = tonumber(d.task) or 0,
		taskDone = d.taskDone == true,
	}
end

-- PD of a kill the pet fought beside (before the daily limit): `variant` normal / elite / elite2 / boss, a normal one
-- only within EXP.levelWindow levels of the character; Auto Hunt x afkMul.
function PetProgress.killExp(variant: string, monsterLevel: number, playerLevel: number, afk: boolean): number
	local E = PetLevels.EXP
	local base = 0
	if variant == "boss" then
		base = E.boss
	elseif variant == "elite2" then
		base = E.elite2
	elseif variant == "elite" then
		base = E.elite
	elseif math.abs(monsterLevel - playerLevel) <= E.levelWindow then
		base = E.kill
	end
	if base <= 0 then
		return 0
	end
	if afk then
		-- fractional (a normal kill gives 0.5): PetService keeps the remainder per player
		return base * E.afkMul
	end
	return base
end

-- How much of `amount` fight PD today's limit lets through, and the counters after it.
function PetProgress.takeFight(daily: Daily, amount: number): (number, Daily)
	local room = math.max(0, PetLevels.DAILY.fight - daily.fight)
	local got = math.min(room, math.max(0, math.floor(amount)))
	local after = table.clone(daily)
	after.fight += got
	return got, after
end

-- Whether a treat may be fed today: (PD it gives, the counters after it) or (0, daily, error key). A treat is never
-- cut: one that would pass the feeding limit waits for tomorrow.
function PetProgress.feed(daily: Daily, treatId: string, level: number): (number, Daily, string?)
	local treat = PetTreats.get(treatId)
	if not treat then
		return 0, daily, "error.badRequest"
	end
	if level >= PetLevels.MAX_LEVEL then
		return 0, daily, "pet.error.max"
	end
	if treat.id == PetTreats.RUSK and daily.rusk >= PetLevels.DAILY.feedRusk then
		return 0, daily, "pet.error.rusk"
	end
	if daily.feed + treat.exp > PetLevels.DAILY.feed then
		return 0, daily, "pet.error.fed"
	end
	local after = table.clone(daily)
	after.feed += treat.exp
	if treat.id == PetTreats.RUSK then
		after.rusk += 1
	end
	return treat.exp, after, nil
end

-- Today's pet task (Data/PetLevels.TASKS, by the UTC day).
function PetProgress.taskOf(day: number): { id: string, kind: string, goal: number }
	local list = PetLevels.TASKS
	return list[(day % #list) + 1]
end

-- Whether a kill of `variant` moves task `task` (an Elite II counts as an Elite; a boss as both).
function PetProgress.taskCounts(task: { kind: string }, variant: string): boolean
	if task.kind == "kill" then
		return true
	end
	return variant == "elite" or variant == "elite2" or variant == "boss"
end

-- HPref (R02 §2): the HP of a normal monster of the character's level (kind x1, variant normal).
function PetProgress.hpRef(level: number): number
	return MonsterStats.baseHp(math.max(1, level))
end

local function t(petLevel: number): number
	return (math.clamp(petLevel, 1, PetLevels.MAX_LEVEL) - 1) / (PetLevels.MAX_LEVEL - 1)
end

-- The pet's HP at `petLevel` beside a character of `level` (shown in the window; nothing hurts the pet yet).
function PetProgress.hp(level: number, petLevel: number): number
	return math.floor(PetProgress.hpRef(level) * (PetCombat.HP.base + PetCombat.HP.perLevel * t(petLevel)) + 0.5)
end

local function classMul(classId: string?): number
	local mul = if classId then (PetCombat.CLASS_MUL :: any)[classId] else nil
	return if type(mul) == "number" then mul else 1
end

-- The basic attack's damage (every BASIC.interval s) before the boss multiplier.
function PetProgress.basicDamage(level: number, petLevel: number, classId: string?): number
	local B = PetCombat.BASIC
	return math.max(
		1,
		math.floor(PetProgress.hpRef(level) * (B.base + B.perLevel * t(petLevel)) * classMul(classId) + 0.5)
	)
end

-- The first skill's damage (from SKILL1.level) before the boss multiplier.
function PetProgress.skillDamage(level: number, classId: string?): number
	return math.max(1, math.floor(PetProgress.hpRef(level) * PetCombat.SKILL1.dmg * classMul(classId) + 0.5))
end

-- The pet's damage per second in a long fight (basic attack and the first skill on cooldown), before the boss
-- multiplier; tests/petbonuses.spec checks it against the reference DPS of docs/BALANS.md.
function PetProgress.dps(level: number, petLevel: number, classId: string?): number
	local dps = PetProgress.basicDamage(level, petLevel, classId) / PetCombat.BASIC.interval
	if petLevel >= PetCombat.SKILL1.level then
		dps += PetProgress.skillDamage(level, classId) / PetCombat.SKILL1.cooldown
	end
	return dps
end

-- Whether the pet may hit a monster of `variant` at all, and its multiplier (bosses, Elite II: BOSS_MUL).
function PetProgress.targetMul(bossLike: boolean): number
	return if bossLike then PetCombat.BOSS_MUL else 1
end

return PetProgress
