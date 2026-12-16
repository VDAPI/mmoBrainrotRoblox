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

local Caves = require("../Areas/Caves")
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

-- Audit "Jaskinie" P6 (owner 2026-12-15): the cave of a level for the daily cave contract: the one whose range holds
-- it (the higher one where two meet), else the nearest by level.
local function caveFor(level: number): string
	local best, bestGap = Caves.list[1], math.huge
	for _, cave in Caves.list do
		local lv = cave.levels
		local gap = if level < lv[1] then lv[1] - level elseif level > lv[2] then level - lv[2] else 0
		if gap <= bestGap then
			best, bestGap = cave, gap
		end
	end
	return best.id
end

local templates: { Types.DailyTemplate } = {
	{
		-- powroty: 12 + L / 10 kills (was 25 + L / 4, 20-40 min)
		id = "hunt",
		tier = 2,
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
		tier = 2,
		minLevel = 1,
		slot = "combat",
		weight = 2,
		objective = function(level, rng)
			return Prey.objective(level, 10 + math.floor(level / 20), 6, rng or Rng.new(level))
		end,
	},
	{
		id = "elites",
		tier = 3,
		minLevel = 14,
		slot = "combat",
		objective = function(level)
			return { type = "kill", n = 3, variant = "elite", lvMin = lvMin(level) }
		end,
	},
	{
		-- Audit "Jaskinie" P6 (owner 2026-12-15): one a day from the first cave's level (its own slot, SLOTS): 3 Elites
		-- or 1 Elite II of the cave of the level (only monsters of that cave count, QuestLogic `area`)
		id = "cave",
		minLevel = 7,
		slot = "cave",
		objective = function(level, rng)
			local area = caveFor(level)
			if rng and rng:chance(1 / 3) then
				return { type = "kill", n = 1, variant = "elite2", area = area }
			end
			return { type = "kill", n = 3, variant = "elite", area = area }
		end,
	},
	{
		-- a won dungeon run (DungeonService fires "boss"), Config.Boss.dailyRuns applies
		id = "boss",
		tier = 3,
		minLevel = 18,
		slot = "combat",
		objective = function(_level)
			return { type = "boss", n = 1 }
		end,
	},
	{
		-- S159: one world event (WorldEventService fires "event" for every rewarded participant). Owner 2026-12-15
		-- (audit R01 powtarzalne): nothing on the daily list may make the player wait for the world, so it is never
		-- drawn any more (kept for today's saves and the texts)
		id = "event",
		hidden = true,
		tier = 2,
		minLevel = 5,
		slot = "combat",
		weight = 0.75,
		objective = function(_level)
			return { type = "event", n = 1 }
		end,
	},
	{
		id = "herbs",
		tier = 1,
		minLevel = 1,
		slot = "gather",
		objective = function(_level)
			return { type = "gather", n = 8, category = "herb" }
		end,
	},
	{
		id = "ore",
		tier = 1,
		minLevel = 1,
		slot = "gather",
		objective = function(_level)
			return { type = "gather", n = 6, category = "ore" }
		end,
	},
	{
		id = "fish",
		tier = 1,
		minLevel = 1,
		slot = "gather",
		objective = function(_level)
			return { type = "fish", n = 4 }
		end,
	},
	{
		id = "upgrade",
		tier = 1,
		minLevel = 5,
		slot = "town",
		objective = function(_level)
			return { type = "upgrade", n = 1, up = 1 }
		end,
	},
	{
		-- S159: items taken apart at the blacksmith (the backpack's junk)
		id = "dismantle",
		tier = 1,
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
		tier = 2,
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
		tier = 2,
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

-- Owner 2026-12-15 (audit R01 powtarzalne, SPOJNE §2): a contract pays by its difficulty `tier` (1-3, ●○○ to ●●●;
-- default 2): TIER_EXP of the level's requirement (was a flat 0.09, S159) and TIER_MARKS Hunter's Marks (the
-- Huntmaster's shop lives past the 99th hunting contract). Merge with powroty (3 of 5): gold TASK.gold +
-- TASK.goldPerLevel x L (3 paid a day instead of 4) and the essence of the level's band.
local TIER_EXP = table.freeze({ 0.04, 0.06, 0.08 })
local TIER_MARKS = table.freeze({ 1, 1, 2 })
local DEFAULT_TIER = 2
local TASK = table.freeze({ gold = 50, goldPerLevel = 25 })

-- The essence of a contract by the level's band: dust x2 below 20, a shard from 20, a crystal from 70.
local function essence(level: number): { id: string, n: number }
	return if level >= 70
		then { id = "essence_crystal", n = 1 }
		elseif level >= 20 then { id = "essence_shard", n = 1 }
		else { id = "essence_dust", n = 2 }
end

-- The difficulty tier of a template id (DEFAULT_TIER for an unknown or untiered one).
local function tierOf(templateId: string?): number
	local template = if templateId then byId[templateId] else nil
	local tier = if template then template.tier else nil
	return math.clamp(tier or DEFAULT_TIER, 1, #TIER_EXP)
end

-- Reward of one contract for a character level and template (nil: the average tier).
local function reward(level: number, templateId: string?): Types.Reward
	local tier = tierOf(templateId)
	return {
		exp = math.floor(Exp.expToNext(level) * TIER_EXP[tier]),
		gold = TASK.gold + level * TASK.goldPerLevel,
		items = { essence(level) },
		marks = TIER_MARKS[tier],
	}
end

-- powroty: the Daily Chest. EXP = expToNext x (exp + expPerDay x day of the streak's 7-day cycle); two blessings of
-- the class line one rarity above the old daily one; Dragon Shards by the cycle day (account, once per UTC day, from
-- SHARD_MIN_LEVEL). TIERS: the chest's look by the cycle day (1-4 wooden, 5-6 iron, 7 gold).
local BONUS = table.freeze({
	exp = 0.12,
	expPerDay = 0.02,
	shards = table.freeze({ 2, 2, 2, 2, 3, 3, 5 }),
	marks = 3, -- owner 2026-12-15: Hunter's Marks of the chest (audit R01 powtarzalne)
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
		marks = BONUS.marks,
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
	tierOf = tierOf,
	TIER_EXP = TIER_EXP,
	TIER_MARKS = TIER_MARKS,
	bonus = bonus,
	capped = capped,
	tier = tier,
	lineOf = lineOf,
	dayExp = dayExp,
	region = region,
	lvMin = lvMin,
	OFFER = 5, -- contracts on the list a day
	PER_DAY = PER_DAY,
	-- the groups every day draws first (in this order; "cave" = the daily cave contract from its level, audit
	-- "Jaskinie" P6; "town" = upgrade, dismantle, hand-in); the rest from any group
	SLOTS = table.freeze({ "combat", "cave", "gather", "town" }),
	caveFor = caveFor,
	MAX_PVP = 1, -- PvP cards a day at most
	REROLLS = 1, -- free swaps of one open contract per character and day, anywhere
	REROLLS_BOARD = 2, -- the swaps a day at a notice board (powroty: a reason to come to town, not a must)
	STREAK_CAP = STREAK_CAP,
	-- owner 2026-12-15 (one series for the account, Logic/DayStreak): the days of the series that give a cosmetic reward
	-- (Data/Achievements streak7..streak60, counter dayStreak); the board shows them under the chest
	STREAK_MILESTONES = table.freeze({ 7, 14, 30, 60 }),
	BONUS = BONUS,
	TASK = TASK,
	CAP = CAP,
	TIERS = TIERS,
	SHARD_MIN_LEVEL = 10, -- the chest pays shards only from this character level (throwaway characters)
})
