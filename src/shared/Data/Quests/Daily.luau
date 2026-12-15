--!strict
-- Daily contracts (DESIGN §20). Powroty 2026-12-15 (owner accepted the audit "3 z 5 + Skrzynia dnia",
-- docs/zespol/powroty/audyt/dzienne/RAPORT.md): OFFER short contracts a day (5-8 min each) picked from these
-- templates with a seed of (userId, character, UTC day); any PER_DAY of them pay (each the moment it is done, no walk to
-- the board), then the Daily Chest opens with one click anywhere. Its tier follows the account's one streak of days
-- (Logic/DayStreak.current, cycleDay): wooden on days 1-4, iron on 5-6, gold on day 7. The board on the plaza gives a
-- second swap (REROLLS_BOARD). A character at the level cap (or frozen by the Monk) gets gold instead of EXP (`capped`).
-- Draw (Logic/QuestLogic.dailyFor): SLOTS first (two combat, one gather, one town task; never PvP there), at most
-- MAX_PVP PvP card, "handin" only while the character has something to hand in.
-- Outside the quest EXP budget (Data/QuestBudget); the extras model of tests/Balance reads PER_DAY, reward, bonus.

local Exp = require("../../Logic/Exp")
local LoginReward = require("../LoginReward")
local Prey = require("../../Logic/Prey")
local Rng = require("../../Logic/Rng")
local Types = require("./Types")

local function region(level: number): number
	return if level <= 20 then 1 elseif level <= 45 then 2 elseif level <= 70 then 3 else 4
end

-- S159: the lowest monster level a hunt counts: the character's level range (a few levels below and anything above).
local LEVEL_RANGE = 5
local function lvMin(level: number): number
	return math.max(1, level - LEVEL_RANGE)
end

local templates: { Types.DailyTemplate } = {
	{
		-- powroty: 12 + L / 10 kills (was 25 + L / 4, 20-40 min)
		id = "hunt",
		minLevel = 1,
		slot = "combat",
		weight = 2,
		objective = function(level)
			return { type = "kill", n = 12 + math.floor(level / 10), lvMin = lvMin(level) }
		end,
	},
	{
		-- owner 2026-10-23: kill N of one monster kind on a hunting ground of the level (Logic/Prey); the area's kills
		-- (10 + L / 20) scaled by the kind's share, at least 6 (powroty: 6-12)
		id = "prey",
		minLevel = 1,
		slot = "combat",
		weight = 2,
		objective = function(level, rng)
			return Prey.objective(level, 10 + math.floor(level / 20), 6, rng or Rng.new(level))
		end,
	},
	{
		id = "elites",
		minLevel = 14,
		slot = "combat",
		objective = function(level)
			return { type = "kill", n = 3, variant = "elite", lvMin = lvMin(level) }
		end,
	},
	{
		-- a won dungeon run (DungeonService fires "boss"), Config.Boss.dailyRuns applies
		id = "boss",
		minLevel = 18,
		slot = "combat",
		objective = function(_level)
			return { type = "boss", n = 1 }
		end,
	},
	{
		-- S159: one world event (WorldEventService fires "event" for every rewarded participant)
		id = "event",
		minLevel = 5,
		slot = "combat",
		weight = 0.75,
		objective = function(_level)
			return { type = "event", n = 1 }
		end,
	},
	{
		id = "herbs",
		minLevel = 1,
		slot = "gather",
		objective = function(_level)
			return { type = "gather", n = 8, category = "herb" }
		end,
	},
	{
		id = "ore",
		minLevel = 1,
		slot = "gather",
		objective = function(_level)
			return { type = "gather", n = 6, category = "ore" }
		end,
	},
	{
		id = "fish",
		minLevel = 1,
		slot = "gather",
		objective = function(_level)
			return { type = "fish", n = 4 }
		end,
	},
	{
		id = "upgrade",
		minLevel = 5,
		slot = "town",
		objective = function(_level)
			return { type = "upgrade", n = 1, up = 1 }
		end,
	},
	{
		-- S159: items taken apart at the blacksmith (the backpack's junk)
		id = "dismantle",
		minLevel = 5,
		slot = "town",
		objective = function(_level)
			return { type = "dismantle", n = 5 }
		end,
	},
	{
		-- S159: side quests, hunting contracts or story quests handed in; powroty: only while the character has one
		-- to hand in (QuestLogic.dailyFor `ctx.handin`), so the end game never draws an impossible card
		id = "handin",
		minLevel = 3,
		slot = "town",
		needsHandin = true,
		objective = function(_level)
			return { type = "handin", n = 1 }
		end,
	},
	{
		-- duels and arena matches (PvP: never in SLOTS, half the weight, at most MAX_PVP card a day)
		id = "duels",
		minLevel = 10,
		slot = "town",
		pvp = true,
		weight = 0.5,
		objective = function(_level)
			return { type = "duel", n = 2 }
		end,
	},
}

local byId: { [string]: Types.DailyTemplate } = {}
for _, template in templates do
	byId[template.id] = template
end

-- powroty: the blessings of the chest (and the weekly rewards) are of the class's line, like the login reward
-- (Data/LoginReward.classLine), never Fortune.
local function lineOf(classId: string?): string
	return (LoginReward.classLine :: { [string]: string })[classId or ""] or "guardian"
end

-- powroty: one contract's share of the level's EXP requirement (was 0.09 for 4 a day) and its gold.
local TASK = table.freeze({ exp = 0.10, gold = 50, goldPerLevel = 25 })

-- The essence of a contract by the level's band: dust x2 below 20, a shard from 20, a crystal from 70.
local function essence(level: number): { id: string, n: number }
	return if level >= 70
		then { id = "essence_crystal", n = 1 }
		elseif level >= 20 then { id = "essence_shard", n = 1 }
		else { id = "essence_dust", n = 2 }
end

-- Reward of one contract for a character level.
local function reward(level: number): Types.Reward
	return {
		exp = math.floor(Exp.expToNext(level) * TASK.exp),
		gold = TASK.gold + level * TASK.goldPerLevel,
		items = { essence(level) },
	}
end

-- powroty: the Daily Chest. EXP = expToNext x (exp + expPerDay x day of the streak's 7-day cycle); two blessings of
-- the class line one rarity above the old daily one; Dragon Shards by the cycle day (account, once per UTC day, from
-- SHARD_MIN_LEVEL). TIERS: the chest's look by the cycle day (1-4 wooden, 5-6 iron, 7 gold).
local BONUS = table.freeze({
	exp = 0.12,
	expPerDay = 0.02,
	shards = table.freeze({ 2, 2, 2, 2, 3, 3, 5 }),
})
local STREAK_CAP = 7
local TIERS = table.freeze({ "wood", "wood", "wood", "wood", "iron", "iron", "gold" })

local function cycleDay(day: number): number
	return math.clamp(math.floor(day), 1, STREAK_CAP)
end

local function bonus(level: number, day: number, classId: string?): Types.Reward
	local d = cycleDay(day)
	local blessing = if level >= 35 then 4 elseif level >= 15 then 3 else 2
	return {
		exp = math.floor(Exp.expToNext(level) * (BONUS.exp + BONUS.expPerDay * d)),
		gold = 0,
		items = { { id = `blessing_{lineOf(classId)}_{blessing}`, n = 2 } },
		shards = BONUS.shards[d],
	}
end

local function tier(day: number): string
	return TIERS[cycleDay(day)]
end

-- powroty: a reward for a character that gains no EXP (the level cap, the Monk's freeze): the EXP is gone, the gold
-- is GOLD_MUL times and CAP_ITEM joins it; the chest (`chest` true) adds CHEST_CAP_ITEM and gold like a capped
-- contract.
local CAP = table.freeze({
	goldMul = 3,
	item = table.freeze({ id = "essence_crystal", n = 1 }),
	chestItem = table.freeze({ id = "reroll_stone", n = 1 }),
})
local function capped(r: Types.Reward, level: number, chest: boolean?): Types.Reward
	local out = table.clone(r)
	local items = table.clone(r.items or {})
	if chest then
		out.gold = CAP.goldMul * (TASK.gold + level * TASK.goldPerLevel)
		table.insert(items, { id = CAP.chestItem.id, n = CAP.chestItem.n })
	else
		out.gold = r.gold * CAP.goldMul
		table.insert(items, { id = CAP.item.id, n = CAP.item.n })
	end
	out.exp = 0
	out.items = items
	return out
end

-- contracts that pay a day (the rest of the OFFER stays undone)
local PER_DAY = 3

-- EXP of a full day (PER_DAY contracts and the chest on cycle day `day`) for the extras model.
local function dayExp(level: number, day: number): number
	return PER_DAY * reward(level).exp + bonus(level, day).exp
end

return table.freeze({
	templates = templates,
	byId = byId,
	get = function(id: string): Types.DailyTemplate?
		return byId[id]
	end,
	reward = reward,
	bonus = bonus,
	capped = capped,
	tier = tier,
	lineOf = lineOf,
	dayExp = dayExp,
	region = region,
	lvMin = lvMin,
	OFFER = 5, -- contracts on the list a day
	PER_DAY = PER_DAY,
	-- the groups every day draws first (in this order; "town" = upgrade, dismantle, hand-in); the rest from any group
	SLOTS = table.freeze({ "combat", "combat", "gather", "town" }),
	MAX_PVP = 1, -- PvP cards a day at most
	REROLLS = 1, -- free swaps of one open contract per character and day, anywhere
	REROLLS_BOARD = 2, -- the swaps a day at the board on the plaza (powroty: a reason to come to town, not a must)
	STREAK_CAP = STREAK_CAP,
	BONUS = BONUS,
	TASK = TASK,
	CAP = CAP,
	TIERS = TIERS,
	SHARD_MIN_LEVEL = 10, -- the chest pays shards only from this character level (throwaway characters)
})
