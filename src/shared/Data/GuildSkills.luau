--!strict
-- Guild balance (DESIGN §19): founding requirements, member limit and the five guild skills (levels 1-5)
-- bought from the guild treasury. Effects per level add to derived stats of every member through the
-- "guild" modifier source; "members" raises the member limit instead.

export type SkillDef = {
	id: string,
	icon: string,
	nameKey: string,
	descKey: string, -- "{value}" = total effect at a level
	stat: string, -- derived stat id, or "members"
	perLevel: number,
	-- 2026-12-15 (audyt-spolecznosc P4): the step of every level from HIGH_FROM up (costs unchanged); nil = perLevel
	perLevelHigh: number?,
	costs: { number }, -- costs[n] = treasury gold to reach level n
	maxLevel: number?, -- 2026-12-10: below MAX_LEVEL (expansion stops at 45 members)
}

-- Owner 2026-12-10 (a tester: "gold should go into the guild, the guild must give good bonuses"): 5 -> 10 levels;
-- levels 6-10 are the long gold sink of a big guild (about 11 M gold per skill in total, the guild level gates them,
-- Data/GuildProgress.SKILL_UNLOCK).
local MAX_LEVEL = 10

-- 2026-12-15 (audyt-spolecznosc P4): levels from this one add `perLevelHigh` (levels 6-10 cost up to 200x level 1,
-- the same +2% felt like nothing).
local HIGH_FROM = 6

-- Shared cost curve; each skill scales it (EXP and luck are the strongest, so the most expensive).
local BASE_COSTS = { 20000, 50000, 120000, 250000, 500000, 900000, 1400000, 2000000, 2800000, 4000000 }

local function costs(multiplier: number): { number }
	local list = {}
	for i, cost in BASE_COSTS do
		list[i] = math.floor(cost * multiplier)
	end
	return list
end

local SKILLS: { SkillDef } = {
	{ id = "wisdom", icon = "☆", stat = "expBonus", perLevel = 2, perLevelHigh = 3, costs = costs(1.2) },
	{ id = "fortune", icon = "◉", stat = "goldBonus", perLevel = 3, perLevelHigh = 4, costs = costs(1) },
	-- 2026-12-15 (audyt-spolecznosc P7): ordinary potions restore +2% per level (was -4% potion prices: potions cost a
	-- sliver of the income, the discount changed nothing)
	{ id = "healer", icon = "♥", stat = "potionHeal", perLevel = 2, costs = costs(0.6) } :: any,
	{ id = "expansion", icon = "▲", stat = "members", perLevel = 5, costs = costs(0.8), maxLevel = 5 } :: any,
	{ id = "luck", icon = "☘", stat = "dropBonus", perLevel = 1, perLevelHigh = 2, costs = costs(1.2) },
} :: any

local byId: { [string]: SkillDef } = {}
for _, skill in SKILLS do
	skill.nameKey = `guild.skill.{skill.id}.name`
	skill.descKey = `guild.skill.{skill.id}.desc`
	byId[skill.id] = skill
end

-- 2026-12-10: guild feasts. The treasury pays cost + perMember x members for `hours` of a bonus for every member
-- (all servers); one feast of each kind at a time, the guild level opens it. The repeatable gold sink of a guild.
export type FeastDef = {
	id: string,
	icon: string,
	nameKey: string,
	descKey: string, -- "{value}" = the bonus
	stat: string, -- derived stat id
	value: number,
	hours: number,
	cost: number,
	perMember: number,
	guildLevel: number,
}

local FEASTS: { FeastDef } = {
	{
		id = "hunters",
		icon = "☆",
		stat = "expBonus",
		value = 10,
		hours = 2,
		cost = 30000,
		perMember = 3000,
		guildLevel = 3,
	},
	{
		id = "merchants",
		icon = "◉",
		stat = "goldBonus",
		value = 15,
		hours = 2,
		cost = 25000,
		perMember = 2500,
		guildLevel = 2,
	},
	{
		id = "fortune",
		icon = "☘",
		stat = "dropBonus",
		value = 5,
		hours = 2,
		cost = 40000,
		perMember = 4000,
		guildLevel = 5,
	},
} :: any

local feastById: { [string]: FeastDef } = {}
for _, feast in FEASTS do
	feast.nameKey = `guild.feast.{feast.id}.name`
	feast.descKey = `guild.feast.{feast.id}.desc`
	feastById[feast.id] = feast
end

local Rules = table.freeze({
	createCost = 50000, -- gold
	createLevel = 20,
	baseMembers = 20, -- + expansion (max 45)
	nameMin = 3,
	nameMax = 20,
	tagMin = 2,
	tagMax = 4,
	motdMax = 200,
	inviteSeconds = 60,
	maxDeposit = 1e9, -- per deposit call
})

return table.freeze({
	list = SKILLS,
	byId = byId,
	MAX_LEVEL = MAX_LEVEL,
	HIGH_FROM = HIGH_FROM,
	Rules = Rules,
	get = function(id: string): SkillDef?
		return byId[id]
	end,
	feasts = FEASTS,
	feastById = feastById,
})
