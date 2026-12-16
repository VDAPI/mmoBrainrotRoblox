--!strict
-- Leaderboard definitions (S124, DESIGN-17 §5). Kinds: `ordered` = OrderedDataStore, permanent (level); `sorted` =
-- MemoryStore SortedMap with a TTL, periodic (week, event, season); `list` = one DataStore key with a short list (Hall
-- of Fame, statues). Later sessions add boards here: S125 exp_week / guild (with the weekly brackets, rewards and EXP
-- sources), S126 arena_<season>_<bracket> (S128 arena3_...), S129
-- bloodmoon. Board ids are stable: they name the stores (Config.Leaderboard prefixes), so class ids are lower case.
-- Scores come from Logic/Leaderboard.SCORERS (the character only, never the account: tests/paywall.spec).

local Classes = require("./Classes")
local Config = require("../Config")

export type Kind = "ordered" | "sorted" | "list"
export type Filter = "class" | "region" | "arenaBracket" -- S126: the arena brackets (Data/Arena.BRACKETS)
-- S125: "guild" = a guild score; S126 arena rating; powroty/rankingi 2026-12-15: "points" = Diligence Points x WEEK_SCALE
export type Format = "level" | "int" | "date" | "guild" | "rating" | "points"
export type ListMode = "first" | "latest"

export type BoardDef = {
	id: string, -- base id; with `parts` the instance id is id .. "_" .. part values joined by "_" (Logic/Leaderboard.instanceId)
	kind: Kind,
	nameKey: string,
	-- what an entry key names: "<userId>_<slot>", "g_<guildId>" (S125) or "<userId>_w" (an account, the week)
	scope: "character" | "guild" | "account",
	score: string?, -- snapshot scorer in Logic/Leaderboard.SCORERS ("level"); nil = fed by a service (Submit / Add)
	class: string?, -- Data/Classes id: only characters of this class
	parts: { string }?, -- instance parts resolved by Logic/Leaderboard.PARTS ("week", "season"; S126 "arenaBracket")
	ttl: number?, -- sorted: seconds an entry lives
	max: number?, -- list: entries kept
	mode: ListMode?, -- list: keep the first `max` forever / keep the latest `max`
	format: Format, -- how the Rankings window and the town board show the score
	hidden: boolean?, -- not offered by the Rankings window (internal shards, payout bookkeeping)
}

export type TabDef = { id: string, nameKey: string, boards: { string }, filter: Filter?, order: number }
export type PanelDef = { id: string, titleKey: string, kind: "top" | "lists", boards: { string }, n: number }
export type PlinthDef = { board: string, index: number, captionKey: string }
export type Town = { panels: { PanelDef }, plinths: { PlinthDef } }

local HOF_SIZE = 10 -- the first ten characters of each class at the top level (DESIGN-17 §5)

-- powroty/rankingi 2026-12-15 (owner accepted the audit): the weekly ranking scores "Diligence Points". 1 point = 1
-- minute of typical EXP gain on the level the EXP was earned at (EXP before every EXP bonus / WEEK_RATE[level]), so
-- level 20 and level 90 really have equal chances. Counted from WEEK_POINTS.minLevel, at most WEEK_POINTS.dayCap a UTC
-- day (the EXP itself is never capped), per ACCOUNT (a new character on a slot cannot reset the week). Stored as a
-- whole number x WEEK_SCALE (tenths). One MemoryStore SortedMap per week (week_<week>), light entries { s, m }.
-- Week = Logic/Time.weekNumber (Monday 00:00 UTC, S98).
local WEEK_SCALE = 10

local WEEK_POINTS = {
	dayCap = 360, -- points a UTC day (6 h of typical play); above it the ranking stands still
	minLevel = 10, -- below this level nothing counts (fresh characters do not farm the week)
}

-- BEGIN GENERATED (lune run tools/week_rate.luau)
local WEEK_RATE: { number } = {
	94,
	119,
	120,
	117,
	144,
	189,
	207,
	239,
	263,
	332,
	368,
	370,
	395,
	439,
	487,
	546,
	580,
	576,
	617,
	1339,
	1440,
	1512,
	1584,
	1532,
	1620,
	1691,
	1736,
	1807,
	1882,
	1974,
	2052,
	2128,
	2204,
	2283,
	2381,
	2458,
	2390,
	2462,
	2508,
	2604,
	2709,
	2790,
	2867,
	2720,
	2631,
	2703,
	2774,
	2846,
	2916,
	3011,
	3088,
	3160,
	3229,
	3306,
	3407,
	3481,
	3564,
	3636,
	3714,
	3813,
	3897,
	3971,
	4049,
	4133,
	4233,
	4321,
	4406,
	4489,
	4569,
	4674,
	4761,
	4602,
	4679,
	4762,
	4860,
	4937,
	5024,
	5100,
	5178,
	5287,
	5371,
	5453,
	5530,
	5618,
	5722,
	5800,
	5890,
	5964,
	6046,
	6150,
	6240,
	6334,
	6416,
	6507,
	6615,
	6699,
	6790,
	6876,
	6964,
}
-- END GENERATED

-- Rewards. Places 1..3: Dragon Shards and the timed title (Data/Titles req.kind "timed"); places band.from..band.to:
-- band.shards; the top `topPct` % of the accounts with points: the timed title `topTitle` ("Czołówka") for titleDays.
-- Gameplay rewards, never sold (tests/paywall.spec). 300/200/100 + 7 x 40 = 880 shards a week.
local WEEK_REWARDS = {
	shards = { 300, 200, 100 },
	title = "weekly_diligent",
	titleDays = 7, -- counted from the start of the next week (Logic/Leaderboard.payoutPlan)
	band = { from = 4, to = 10, shards = 40 },
	topPct = 10,
	topTitle = "weekly_top",
}

-- Goals every player can reach (claimed at once in the Rankings window, game rewards only, never shards):
-- I gold = goldPerLevel x level and `potions` x the login reward's potion count; II `essence` x the login reward's
-- essence of the level; III one item for the class of rarity `chest` (Unique), bound to the character.
export type WeekTier = { points: number, goldPerLevel: number?, potions: number?, essence: number?, chest: number? }
local WEEK_TIERS: { WeekTier } = {
	{ points = 120, goldPerLevel = 50, potions = 1 },
	{ points = 300, essence = 2 },
	{ points = 600, chest = 2 },
}

-- EXP sources that count for the week (LevelService.GiveExp `source`). An allowlist: anything else (admin commands,
-- Auto Hunt, kills of monsters pulled by the Cloak of Luring = "lure", unknown sources) never reaches a ranking
-- (DESIGN-17 §0.2). Adding a source is a deliberate change with a test.
local WEEK_SOURCES: { [string]: boolean } = {
	monster = true,
	boss = true,
	quest = true,
	contract = true,
	worldEvent = true,
}

local list: { BoardDef } = {}

local function ordered(id: string, class: string?)
	table.insert(
		list,
		{
			id = id,
			kind = "ordered",
			nameKey = `leaderboard.board.{id}`,
			scope = "character",
			score = "level",
			class = class,
			format = "level",
		} :: BoardDef
	)
end

local function hof(class: string)
	local id = `hof_{string.lower(class)}`
	table.insert(
		list,
		{
			id = id,
			kind = "list",
			nameKey = `leaderboard.board.{id}`,
			scope = "character",
			class = class,
			max = HOF_SIZE,
			mode = "first",
			format = "date",
		} :: BoardDef
	)
end

ordered("level", nil)
local levelBoards = { "level" }
local hofBoards = {}
for _, class in Classes.order do
	ordered(`level_{string.lower(class)}`, class)
	table.insert(levelBoards, `level_{string.lower(class)}`)
end
for _, class in Classes.order do
	hof(class)
	table.insert(hofBoards, `hof_{string.lower(class)}`)
end

-- powroty/rankingi 2026-12-15: the weekly Diligence Points of an account (entry key "<userId>_w"), fed by
-- LeaderboardService from the account's state (Logic/WeekPoints); instance id week_<week> (Logic/Leaderboard.weekMapName).
-- Entries expire Config.Leaderboard.weekKeep s after the week ends (the payout runs minutes after it).
table.insert(
	list,
	{
		id = "week",
		kind = "sorted",
		nameKey = "leaderboard.board.week",
		scope = "account",
		parts = { "week" },
		ttl = Config.Leaderboard.weekTtl,
		format = "points",
	} :: BoardDef
)
-- powroty/rankingi 2026-12-15: guilds by the week (no more sum of levels that saturates at 1000): the sum of the
-- Config.Leaderboard.guildTop best members' Diligence Points this week; entry key "g_<guildId>", value
-- { s, m, p = { [userId] = points } } (Logic/Leaderboard.mergeGuildWeek); instance id guild_week_<week>.
table.insert(
	list,
	{
		id = "guild_week",
		kind = "sorted",
		nameKey = "leaderboard.board.guild_week",
		scope = "guild",
		parts = { "week" },
		ttl = Config.Leaderboard.weekTtl,
		format = "guild",
	} :: BoardDef
)

-- S126 (DESIGN-17 §6): the ranked arena, one board per season and arena bracket ("arena_202611_40_59"), score =
-- the 1v1 rating, fed by ArenaService through Submit (no scorer). Ordered (no TTL): S128 reads closed seasons.
table.insert(
	list,
	{
		id = "arena",
		kind = "ordered",
		nameKey = "leaderboard.board.arena",
		scope = "character",
		parts = { "season", "arenaBracket" },
		format = "rating",
	} :: BoardDef
)
-- S128 (DESIGN-17 §6): the 3v3 arena, the same shape ("arena3_202611_40_59"), score = the 3v3 rating (rating3).
table.insert(
	list,
	{
		id = "arena3",
		kind = "ordered",
		nameKey = "leaderboard.board.arena3",
		scope = "character",
		parts = { "season", "arenaBracket" },
		format = "rating",
	} :: BoardDef
)

local byId: { [string]: BoardDef } = {}
for _, def in list do
	assert(byId[def.id] == nil, `Data/Leaderboards: duplicate board {def.id}`)
	byId[def.id] = def
end

-- powroty/rankingi 2026-12-15: 5 tabs instead of 7. The week first (the window opens on it); the 1v1 and 3v3 arena
-- in one tab (filter "arenaBracket", a mode switch in the window); "Fame" = the Hall of Fame and the winners of the
-- last weeks. "Time played" left the rankings (it rewarded standing AFK).
local tabs: { TabDef } = {
	{ id = "week", nameKey = "leaderboard.tab.week", boards = { "week" }, order = 1 },
	{ id = "level", nameKey = "leaderboard.tab.level", boards = levelBoards, filter = "class", order = 2 },
	{ id = "guild", nameKey = "leaderboard.tab.guild", boards = { "guild_week" }, order = 3 },
	-- S126: this season's arena board of an arena bracket; 2026-12-15 arena_ranking_wdr (audit P3): one tab for both
	-- modes, the window switches "1 na 1 | 3 na 3" between its boards (Logic/Leaderboard.boardFor `board`)
	{
		id = "arena",
		nameKey = "leaderboard.tab.arena",
		boards = { "arena", "arena3" },
		filter = "arenaBracket",
		order = 4,
	},
	{ id = "hof", nameKey = "leaderboard.tab.hof", boards = hofBoards, filter = "class", order = 5 },
}

local plinths: { PlinthDef } = {}
for _, class in Classes.order do
	table.insert(plinths, { board = `hof_{string.lower(class)}`, index = 1, captionKey = "town.fame.plinth" })
end

-- The Hall of Fame by the town hall (Data/Town/fame): the board's panels and the statue plinths in the order of
-- Town.fame.plinths. S128 / S130 append arena and tournament panels and plinths.
local TOWN: Town = {
	panels = {
		{ id = "top", titleKey = "town.fame.top", kind = "top", boards = { "level" }, n = Config.Leaderboard.townTop },
		{ id = "hof", titleKey = "town.fame.hof", kind = "lists", boards = table.clone(hofBoards), n = HOF_SIZE },
		-- powroty/rankingi 2026-12-15: the winners of the last paid week under the highest levels; "@lastWeek" is a
		-- pseudo board LeaderboardService answers from the payout record (points in `s`)
		{ id = "week", titleKey = "town.fame.week", kind = "top", boards = { "@lastWeek" }, n = 3 },
	},
	plinths = plinths,
}

local function deepFreeze(value: any): any
	if type(value) == "table" and not table.isfrozen(value) then
		for _, v in value do
			deepFreeze(v)
		end
		table.freeze(value)
	end
	return value
end

local Leaderboards = {
	list = list,
	byId = byId,
	tabs = tabs,
	TOWN = TOWN,
	HOF_SIZE = HOF_SIZE,
	WEEK_SCALE = WEEK_SCALE,
	WEEK_POINTS = WEEK_POINTS,
	WEEK_RATE = WEEK_RATE,
	WEEK_REWARDS = WEEK_REWARDS,
	WEEK_TIERS = WEEK_TIERS,
	WEEK_SOURCES = WEEK_SOURCES,
	get = function(id: string): BoardDef?
		return byId[id]
	end,
}

deepFreeze(Leaderboards)

return Leaderboards
