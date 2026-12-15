--!strict
-- Daily contracts from the board on the plaza (DESIGN §20): PER_DAY per day picked from these templates with a
-- seed of (userId, character, UTC day); amounts and the monster levels scale with the character level.
-- S159 (owner 2026-10-20, docs/DESIGN.md §20): 4 a day, one from every group of SLOTS ("combat", "gather"), the rest
-- from any group (weighted; PvP only in the free slots), one free reroll of one contract a day (REROLLS), and the set
-- bonus once every contract of the day is collected: EXP growing with the account's streak of full days
-- (Logic/Dailies), a blessing and a few Dragon Shards (once per account and UTC day, from SHARD_MIN_LEVEL).
-- Rewards of one contract: EXP (a share of the level's requirement), gold and essence dust. Outside the quest EXP
-- budget (Data/QuestBudget); the extras model of tests/Balance (extrasExpPerHour) reads `dayExp`.

local Caves = require("../Areas/Caves")
local Exp = require("../../Logic/Exp")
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
		id = "hunt",
		tier = 2,
		minLevel = 1,
		slot = "combat",
		weight = 2,
		objective = function(level)
			return { type = "kill", n = 25 + math.floor(level / 4), lvMin = lvMin(level) }
		end,
	},
	{
		-- owner 2026-10-23: kill N of one monster kind on a hunting ground of the level (Logic/Prey); the kills of the
		-- whole area (22 + L / 5, a bit under the open hunt) scaled by the kind's share, at least 8
		id = "prey",
		tier = 2,
		minLevel = 1,
		slot = "combat",
		weight = 2,
		objective = function(level, rng)
			return Prey.objective(level, 22 + math.floor(level / 5), 8, rng or Rng.new(level))
		end,
	},
	{
		id = "elites",
		tier = 3,
		minLevel = 14,
		slot = "combat",
		objective = function(level)
			return { type = "kill", n = 5, variant = "elite", lvMin = lvMin(level) }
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
			return { type = "gather", n = 10, category = "herb" }
		end,
	},
	{
		id = "ore",
		tier = 1,
		minLevel = 1,
		slot = "gather",
		objective = function(_level)
			return { type = "gather", n = 8, category = "ore" }
		end,
	},
	{
		id = "fish",
		tier = 1,
		minLevel = 1,
		slot = "gather",
		objective = function(_level)
			return { type = "fish", n = 5 }
		end,
	},
	{
		id = "upgrade",
		tier = 1,
		minLevel = 5,
		slot = "craft",
		objective = function(_level)
			return { type = "upgrade", n = 1, up = 1 }
		end,
	},
	{
		-- S159: items taken apart at the blacksmith (the backpack's junk)
		id = "dismantle",
		tier = 1,
		minLevel = 5,
		slot = "craft",
		objective = function(_level)
			return { type = "dismantle", n = 5 }
		end,
	},
	{
		-- S159: side quests, hunting contracts or story quests handed in
		id = "handin",
		tier = 2,
		minLevel = 3,
		slot = "social",
		objective = function(_level)
			return { type = "handin", n = 2 }
		end,
	},
	{
		-- duels and arena matches (PvP: only in the free slots, half the weight)
		id = "duels",
		tier = 2,
		minLevel = 10,
		slot = "social",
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

local LINES = { "warrior", "hunter", "sage", "guardian", "fortune" }

-- Owner 2026-12-15 (audit R01 powtarzalne, SPOJNE §2): a contract pays by its difficulty `tier` (1-3, ●○○ to ●●●;
-- default 2): TIER_EXP of the level's requirement (was a flat 0.09, S159) and TIER_MARKS Hunter's Marks (the
-- Huntmaster's shop lives past the 99th hunting contract); gold and essence stay flat.
local TIER_EXP = table.freeze({ 0.04, 0.06, 0.08 })
local TIER_MARKS = table.freeze({ 1, 1, 2 })
local DEFAULT_TIER = 2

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
		gold = 40 + level * 20,
		items = { { id = "essence_dust", n = 2 } },
		marks = TIER_MARKS[tier],
	}
end

-- S159: the set bonus. EXP = expToNext x (base + perDay x streak days, streak capped at STREAK_CAP); shards: `shards`
-- plus `streakShards` from `streakShardsFrom` days of the streak (account, once per UTC day); two blessings one rarity
-- above the old daily one (the three contract blessings of S11 became the bonus).
local BONUS = table.freeze({
	exp = 0.04,
	expPerDay = 0.01,
	shards = 2,
	streakShards = 1,
	streakShardsFrom = 5,
	marks = 3, -- owner 2026-12-15: Hunter's Marks of the chest (audit R01 powtarzalne)
})
local STREAK_CAP = 7

local function bonus(level: number, streak: number): Types.Reward
	local days = math.clamp(streak, 1, STREAK_CAP)
	local blessing = if level >= 35 then 4 elseif level >= 15 then 3 else 2
	return {
		exp = math.floor(Exp.expToNext(level) * (BONUS.exp + BONUS.expPerDay * days)),
		gold = 0,
		items = { { id = `blessing_{LINES[(level % #LINES) + 1]}_{blessing}`, n = 2 } },
		shards = BONUS.shards + (if days >= BONUS.streakShardsFrom then BONUS.streakShards else 0),
		marks = BONUS.marks,
	}
end

local PER_DAY = 4

-- S159: EXP of a full day (every contract and the bonus at `streak`) for the extras model; owner 2026-12-15: the
-- contracts at the average tier.
local function dayExp(level: number, streak: number): number
	return PER_DAY * reward(level).exp + bonus(level, streak).exp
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
	dayExp = dayExp,
	region = region,
	lvMin = lvMin,
	PER_DAY = PER_DAY,
	-- S159: the groups every day draws one contract from first (in this order); the rest come from any group
	-- audit "Jaskinie" P6: "cave" = the daily cave contract (one a day from its level)
	SLOTS = table.freeze({ "combat", "gather", "cave" }),
	caveFor = caveFor,
	REROLLS = 1, -- free rerolls of one open contract per character and day
	STREAK_CAP = STREAK_CAP,
	-- owner 2026-12-15 (one series for the account, Logic/DayStreak): the days of the series that give a cosmetic reward
	-- (Data/Achievements streak7..streak60, counter dayStreak); the board shows them under the chest
	STREAK_MILESTONES = table.freeze({ 7, 14, 30, 60 }),
	BONUS = BONUS,
	SHARD_MIN_LEVEL = 10, -- the set bonus pays shards only from this character level (throwaway characters)
})
