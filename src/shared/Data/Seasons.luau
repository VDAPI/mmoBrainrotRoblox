--!strict
-- Season pass (S152, docs/DESIGN.md §21b): seasons of `weeks` weeks from a Monday 00:00 UTC, points for ordinary play
-- (POINTS per source, the server calls SeasonService.Add), `tiers` tiers of TIER_POINTS each, a free track (every
-- account) and a premium track (bought once per season for Dragon Shards; the price lives with the shop's products,
-- never here: tests/paywall.spec "12."). Rewards are looks and the allowed comfort only (tests/paywall.spec "11."):
-- cosmetics with obtain.season, bound Stones of Return and Cloak of Luring time. Rules in Logic/Season; this module
-- holds the data and the pace numbers only (no Roblox API).
-- A new season = a new SEASONS entry with its own cosmetics (owner's decision); no entry after the last one = "the next
-- season soon".

local Time = require("../Logic/Time")

export type RewardKind = "cosmetic" | "item" | "lure"
-- cosmetic: `id` in Data/Cosmetics (obtain.season = the season id); item: `n` of item `id` (only stone_return, bound);
-- lure: `seconds` of Cloak of Luring time on the account (like the lure_1h shop entry).
export type Reward = { kind: RewardKind, id: string?, n: number?, seconds: number? }
export type Track = "free" | "premium"
export type SeasonDef = {
	id: string,
	nameKey: string,
	start: number, -- Monday 00:00 UTC (seconds)
	weeks: number,
	tiers: number,
	rewards: { free: { [number]: Reward }, premium: { [number]: Reward } },
	star: string?, -- powroty 2026-12-15: the cosmetic of STARS.reward season stars (both tracks, given at once)
}

local WEEK = 7 * 86400

local function cosmetic(id: string): Reward
	return { kind = "cosmetic", id = id }
end

local function item(id: string, n: number): Reward
	return { kind = "item", id = id, n = n }
end

local function lure(seconds: number): Reward
	return { kind = "lure", seconds = seconds }
end

local function monday(year: number, month: number, day: number): number
	return Time.fromCivil(year, month, day) * 86400
end

-- powroty/przepustka 2026-12-15 ("Przepustka 2.0", docs/zespol/powroty/wdrozenie/przepustka.md): 50 tiers, a reward
-- on every tier of both tracks, the Cloak of Luring only on the free track (it speeds up play, so never for shards),
-- the premium fillers are bound Stones of Return x5. Season 1 keeps every reward on the tier it had (claimed stays
-- claimed: tiers 1..40 and the even free tiers are unchanged but for the premium Cloak, now Stones x5); new rewards go
-- on the odd free tiers and on tiers 41..50. `star` = the cosmetic of STARS.reward stars after the last tier.
local function track(
	tiers: number,
	looks: { [number]: string },
	filler: (tier: number, nth: number) -> Reward
): { [number]: Reward }
	local out: { [number]: Reward } = {}
	local nth = 0
	for tier = 1, tiers do
		local look = looks[tier]
		if look then
			out[tier] = cosmetic(look)
		else
			nth += 1
			out[tier] = filler(tier, nth)
		end
	end
	return out
end

-- Season 1 "Season of Frost": cold blues, silver and navy.
-- The even free tiers of the first pass (S152, free rewards every 2 tiers up to 40): Stones x3 and one hour of the
-- Cloak in turn between its looks; they keep their reward.
local S1_FREE_EVEN: { [number]: Reward } = {}
do
	local looks = { [6] = true, [12] = true, [20] = true, [30] = true, [40] = true }
	local filler = 0
	for tier = 2, 40, 2 do
		if not looks[tier] then
			filler += 1
			S1_FREE_EVEN[tier] = if filler % 2 == 1 then item("stone_return", 3) else lure(3600)
		end
	end
end
local S1_FREE = track(50, {
	[6] = "emote_s1_breath",
	[12] = "dye_s1_glacier",
	[15] = "dye_s1_icicle",
	[20] = "frame_s1_rime",
	[25] = "frame_s1_icicle",
	[30] = "levelup_s1_hoarfrost",
	[35] = "levelup_s1_snowfall",
	[40] = "title_s1_veteran",
	[45] = "pet_s1_snowpup",
	[50] = "aura_s1_frostmist",
}, function(tier: number, nth: number): Reward
	local kept = S1_FREE_EVEN[tier]
	if kept then
		return kept
	end
	return if nth % 2 == 1 then item("stone_return", 3) else lure(1800)
end)
local S1_PREMIUM = track(50, {
	[1] = "frame_s1_hoarfrost",
	[5] = "emote_s1_brushfrost",
	[11] = "dye_s1_midnight",
	[14] = "trail_s1_snowdrift",
	[17] = "title_s1_frostwarden",
	[20] = "outfit_s1_frostwarden",
	[23] = "weapon_s1_rime",
	[27] = "mountskin_s1_frost",
	[31] = "pet_s1_snowfox",
	[35] = "levelup_s1_aurora",
	[40] = "aura_s1_winterheart",
	[42] = "dye_s1_aurora",
	[44] = "trail_s1_aurora",
	[46] = "title_s1_icebound",
	[48] = "weapon_s1_glacier",
	[50] = "pet_s1_icewolf",
}, function(): Reward
	return item("stone_return", 5)
end)

-- Season 2 "Wolf Night": dusk violet, moon silver and night navy.
local S2_FREE = track(50, {
	[5] = "emote_s2_howl",
	[10] = "frame_s2_fang",
	[15] = "dye_s2_dusk",
	[20] = "title_s2_tracker",
	[25] = "levelup_s2_moonglow",
	[30] = "outfit_s2_tracker",
	[35] = "trail_s2_pawprints",
	[40] = "pet_s2_wolfpup",
	[42] = "dye_s2_silverfur",
	[45] = "title_s2_veteran",
	[48] = "frame_s2_howl",
	[50] = "aura_s2_duskmist",
}, function(_tier: number, nth: number): Reward
	return if nth % 2 == 1 then item("stone_return", 3) else lure(1800)
end)
local S2_PREMIUM = track(50, {
	[1] = "frame_s2_moon",
	[3] = "dye_s2_bloodmoon",
	[5] = "emote_s2_wolfbow",
	[7] = "dye_s2_mist",
	[9] = "title_s2_moonhunter",
	[10] = "frame_s2_silver",
	[12] = "levelup_s2_moonfire",
	[14] = "frame_s2_stars",
	[15] = "dye_s2_navy",
	[17] = "levelup_s2_howl",
	[19] = "frame_s2_fireflies",
	[20] = "title_s2_nightwarden",
	[21] = "outfit_s2_wolfnight",
	[23] = "dye_s2_frostfur",
	[25] = "weapon_s2_iceedge",
	[27] = "frame_s2_crescent",
	[28] = "dye_s2_shadow",
	[30] = "levelup_s2_moonrise",
	[32] = "title_s2_packleader",
	[33] = "pet_s2_nightowl",
	[35] = "dye_s2_eclipse",
	[36] = "frame_s2_shadow",
	[38] = "frame_s2_wolfking",
	[40] = "levelup_s2_aurora",
	[42] = "outfit_s2_alpha",
	[44] = "trail_s2_aurora",
	[45] = "title_s2_alpha",
	[47] = "dye_s2_starlight",
	[49] = "aura_s2_nightheart",
	[50] = "pet_s2_duskwolf",
}, function(): Reward
	return item("stone_return", 5)
end)

local SEASONS: { SeasonDef } = {
	{
		id = "s1",
		nameKey = "season.s1.name",
		start = monday(2026, 11, 2),
		weeks = 12, -- powroty 2026-12-15: 8 -> 12 (ends Monday 25 January 2027), a fair run for the players of the launch
		tiers = 50,
		rewards = { free = S1_FREE, premium = S1_PREMIUM },
		star = "aura_s1_starfrost",
	},
	{
		id = "s2",
		nameKey = "season.s2.name",
		start = monday(2027, 1, 25), -- the Monday season 1 ends: no day without a season
		weeks = 8,
		tiers = 50,
		rewards = { free = S2_FREE, premium = S2_PREMIUM },
		star = "aura_s2_starnight",
	},
}

-- Points per source (Logic/Season.add; the server's SeasonService.Add). kill / elite / elite2 = a credited monster of
-- that variant; boss = a won dungeon boss; worldBoss = a rewarded world boss fight; quest / side / contract = a story,
-- side or hunting contract hand-in; daily / weekly = a collected daily or weekly contract (the boss contract too);
-- worldEvent / bloodMoon = a rewarded participation; arena = a played arena match; deed = a deed of the Chronicle of
-- Deeds (the account's achievements, SeasonService.Deed; listed only while DEED_ACTIVE); firstWin = the first win of
-- the UTC day (FIRST_WIN sources, given by Logic/Season.add on top); challenge = a weekly challenge done (CHALLENGES,
-- given by Logic/Season.add on top).
local POINTS: { [string]: number } = {
	kill = 2,
	elite = 10,
	elite2 = 40,
	boss = 150,
	worldBoss = 200,
	quest = 60,
	side = 40,
	contract = 40,
	daily = 60, -- S159: 4 contracts a day (was 80 for 3: the same 240 a full day)
	weekly = 250,
	worldEvent = 120,
	bloodMoon = 150,
	arena = 20,
	deed = 50,
	firstWin = 150,
	challenge = 300,
}

-- The sources the daily monster limit counts (LIMITS.killPerDay; an Elite II is not limited).
local KILL_SOURCES: { [string]: boolean } = { kill = true, elite = true }
-- The sources whose first event of a UTC day also gives POINTS.firstWin (a won fight: a dungeon boss, a world boss, a
-- world event, the Blood Moon, an arena win).
local FIRST_WIN: { [string]: boolean } =
	{ boss = true, worldBoss = true, worldEvent = true, bloodMoon = true, arenaWin = true }
-- Events that count for challenges and the first win but give no points of their own (ArenaService: a won match).
local EVENTS: { [string]: boolean } = { arenaWin = true }

-- Weekly challenges (powroty 2026-12-15): 7 a week (Logic/Season.challenges: a rotation of this pool by the week of the
-- season), each POINTS.challenge once done; they never expire before the season ends. `sources` = the events that
-- count (n each), `goal` = how many.
export type Challenge = { id: string, sources: { string }, goal: number }
local CHALLENGES: { Challenge } = {
	{ id = "hunt", sources = { "kill", "elite" }, goal = 150 },
	{ id = "dailies", sources = { "daily" }, goal = 8 },
	{ id = "elites", sources = { "elite", "elite2" }, goal = 6 },
	{ id = "quests", sources = { "quest", "side", "contract" }, goal = 3 },
	{ id = "bosses", sources = { "boss", "worldBoss" }, goal = 2 },
	{ id = "events", sources = { "worldEvent", "bloodMoon" }, goal = 2 },
	{ id = "weekly", sources = { "weekly" }, goal = 1 },
	{ id = "hunt2", sources = { "kill", "elite" }, goal = 300 },
	{ id = "dailies2", sources = { "daily" }, goal = 12 },
	{ id = "elite2", sources = { "elite2" }, goal = 3 },
	{ id = "quests2", sources = { "quest", "side", "contract", "weekly" }, goal = 5 },
	{ id = "wins", sources = { "boss", "worldBoss", "worldEvent", "bloodMoon", "arenaWin" }, goal = 3 },
}

local byId: { [string]: SeasonDef } = {}
for _, def in SEASONS do
	assert(byId[def.id] == nil, `Data/Seasons: duplicate season {def.id}`)
	byId[def.id] = def
end

-- cosmetic id -> the track whose reward it is (a cosmetic is on one track of one season; a star cosmetic is "free":
-- every account earns it by play)
local trackOfCosmetic: { [string]: Track } = {}
local function indexTrack(rewards: { [number]: Reward }, track: Track)
	for _, reward in rewards do
		if reward.kind == "cosmetic" and reward.id then
			assert(trackOfCosmetic[reward.id] == nil, `Data/Seasons: cosmetic {reward.id} on two tracks`)
			trackOfCosmetic[reward.id] = track
		end
	end
end
for _, def in SEASONS do
	indexTrack(def.rewards.free, "free")
	indexTrack(def.rewards.premium, "premium")
	if def.star then
		indexTrack({ cosmetic(def.star) }, "free")
	end
end

local challengeById: { [string]: Challenge } = {}
for _, c in CHALLENGES do
	assert(challengeById[c.id] == nil, `Data/Seasons: duplicate challenge {c.id}`)
	for _, source in c.sources do
		assert(POINTS[source] ~= nil or EVENTS[source], `Data/Seasons: challenge {c.id} counts unknown {source}`)
	end
	challengeById[c.id] = c
end

local function endsAt(def: SeasonDef): number
	return def.start + def.weeks * WEEK
end

return table.freeze({
	SEASONS = SEASONS,
	POINTS = table.freeze(POINTS),
	KILL_SOURCES = table.freeze(KILL_SOURCES),
	FIRST_WIN = table.freeze(FIRST_WIN),
	EVENTS = table.freeze(EVENTS),
	CHALLENGES = CHALLENGES,
	CHALLENGES_PER_WEEK = 7,
	-- deed: the Chronicle of Deeds gives points (SeasonService.Deed, AchievementService.DeedEarned for a deed earned in
	-- play, never the quiet catch-up) and the window lists the source; on since the Chronicle (powroty/kronika merge)
	DEED_ACTIVE = true,
	TIER_POINTS = 1000, -- every tier the same
	-- killPerDay: points of kill + elite a UTC day; weekCap: the points an account may hold at the end of week w of
	-- the season are weekCap x w (a week missed is caught up later); dayGoal: "today" in the window (1 h of play)
	LIMITS = table.freeze({ killPerDay = 300, weekCap = 7000, dayGoal = 1000 }),
	-- powroty 2026-12-15: points over the growing cap and after the last tier are season stars, `points` each; `reward`
	-- stars give the season's `star` cosmetic. Looks only.
	STARS = table.freeze({ points = 2000, reward = 10 }),
	-- below behind x tiers x (elapsed / length) tiers every source gives x mul (rounded down) up to that line
	CATCHUP = table.freeze({ mul = 1.5, behind = 0.6 }),
	GRACE_DAYS = 14, -- after the end: the rewards are still claimed in the window, then they come by mail once
	WEEK = WEEK,
	list = SEASONS,
	get = function(id: string): SeasonDef?
		return byId[id]
	end,
	endsAt = endsAt,
	challenge = function(id: string): Challenge?
		return challengeById[id]
	end,
	-- The track of a season cosmetic ("free" | "premium"), nil when no season gives it.
	trackOf = function(cosmeticId: string): Track?
		return trackOfCosmetic[cosmeticId]
	end,
	-- The running season at `now` (start <= now < end), or nil.
	at = function(now: number): SeasonDef?
		for _, def in SEASONS do
			if now >= def.start and now < endsAt(def) then
				return def
			end
		end
		return nil
	end,
	-- The first season starting after `now`, or nil.
	next = function(now: number): SeasonDef?
		local best: SeasonDef? = nil
		for _, def in SEASONS do
			if def.start > now and (best == nil or def.start < (best :: SeasonDef).start) then
				best = def
			end
		end
		return best
	end,
	-- The last season that ended at or before `now`, or nil.
	lastEnded = function(now: number): SeasonDef?
		local best: SeasonDef? = nil
		for _, def in SEASONS do
			if endsAt(def) <= now and (best == nil or endsAt(def) > endsAt(best :: SeasonDef)) then
				best = def
			end
		end
		return best
	end,
})
