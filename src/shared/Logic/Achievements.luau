--!strict
-- Kronika Czynów (powroty/kronika 2026-12-15; data in Data/Achievements). Pure: the counters (statistics of the
-- character and totals of the account), which game event moves which counter (COUNTER_EVENTS, one source:
-- QuestEvents and the kill / level signals the server maps onto the same kinds), the feats of a finished fight
-- (featsOf), when a deed is done, Glory and its milestones, and the catch-up of old progress from the save (backfill:
-- every load, idempotent like Logic/StoryProgress). AchievementService only feeds the events in and writes the results.
--
-- Save (no migration, AccountSchema templates + reconcile):
--   account.ach   = { c = { [counter] = n }, s = { [counter] = { [id] = true } }, done = { [deedId | glory_<n>] =
--                   os.time } }: the account's counters AND the account totals of every character counter (a
--                   character counter's total has the same name: counter names are unique), the deeds and Glory
--                   milestones earned. Old S151 fields (`paid`, S151 ids in `done`) stay and are read by nothing.
--   character.ach = { c, s }: the character's own counters (the statistics book, Logic/StatsBook); `done` / `track` /
--                   `paidHere` of S151 stay in old saves, read only by Logic/Titles (old character titles).
--                   S151c: `b` / `bd` = the bestiary's kills and drops seen (Logic/Bestiary)

local AchData = require("../Data/Achievements")
local Areas = require("../Data/Areas")
local BestiaryData = require("../Data/Bestiary")
local Bestiary = require("./Bestiary")
local BossFeats = require("./BossFeats")
local Bosses = require("../Data/Bosses")
local Cosmetics = require("../Data/Cosmetics")
local Fish = require("../Data/Fish")
local Maps = require("../Data/Maps")
local Quests = require("../Data/Quests")
local Schedule = require("./Schedule")
local Seasons = require("../Data/Seasons")
local WorldBossData = require("../Data/WorldBoss")

type AchDef = AchData.AchDef

-- lochy-R01: "<boss>_<feat>" for a boss with that feat in Data/Bosses.feats
local function isBossFeat(feat: string): boolean
	local id, name = string.match(feat, "^(%w+)_(%w+)$")
	local def = if id then Bosses.byId[id] else nil
	local feats = if def then (def :: any).feats else nil
	return feats ~= nil and name ~= nil and feats[name] ~= nil
end

export type Branch = {
	c: { [string]: number },
	s: { [string]: { [string]: boolean } },
	done: { [string]: number },
	b: { [string]: number }?, -- S151c: character branch only, the bestiary kills (Logic/Bestiary)
	bd: { [string]: { [string]: boolean } }?, -- S151c: character branch only, the bestiary drops seen
	bv: { [string]: { [string]: number } }?, -- powroty/bestiariusz: the bestiary's named variants slain
	rec: { [string]: any }?, -- powroty/bestiariusz: the statistics book's records (Logic/Records)
}
export type State = { acc: Branch, chr: Branch }
-- `only` = "account": the entry changes the account total alone (the catch-up of the other characters)
export type Entry = { counter: string, mode: string, value: number, key: string?, only: string? }
-- `chr` / `acc`: which branch changed (the server writes those leaves)
export type Applied = { newly: { string }, changed: boolean, chr: boolean, acc: boolean }

-- One finished fight seen by one participant (FightLogService.End, QuestEvents "fight"). `party` = the participants
-- of his party (himself included), `everyone` = every participant, `partyDeaths` = deaths in his party,
-- `deadOthers` = the other party members who died at least once, `share` = his share of his party's damage (0..1),
-- `place` / `of` = his place in the world boss contribution, `at` = os.time of the end.
export type Fight = {
	kind: string, -- "boss" | "elite2" | "invasion" | "worldboss"
	key: string, -- boss: the dungeon region; others: the fight's own key
	outcome: string, -- "win" | "fail" | "wipe"
	time: number,
	party: number,
	everyone: number,
	partyDeaths: number,
	deadOthers: number,
	deaths: number,
	taken: number,
	dmg: number,
	dodged: number,
	aimed: number,
	share: number,
	place: number?,
	of: number?,
	at: number,
}

local Achievements = {}

local FEATS = AchData.FEATS

-- Groups of the `all` goals ---------------------------------------------------------------------------------------------

local UNDERGROUND: { [string]: boolean } = { cave = true, crypt = true }

-- A map the player can travel to and that is marked visited (TravelService.MarkVisited): no dungeon, no server-mode map
-- (the arena pit), nothing hidden.
local function travelMap(map: Maps.MapDef): boolean
	return map.biome ~= "dungeon" and map.serverModes == nil and map.hidden ~= true
end

local groups: { [string]: { [string]: boolean } }? = nil
local groupSizes: { [string]: number } = {}

-- regions: the open-air maps (the city and the region maps); world: every travel map; caves: the caves and crypts;
-- lairs: the Elite II hideouts (Data/Areas lairs); dungeonBosses: Data/Bosses.list (no world boss); fish: every fish
-- species of every spot (Data/Fish); bestiaryRegions: the regions of the bestiary (Data/Bestiary.REGIONS).
local function buildGroups(): { [string]: { [string]: boolean } }
	local built: { [string]: { [string]: boolean } } = {
		regions = {},
		world = {},
		caves = {},
		lairs = {},
		dungeonBosses = {},
		fish = {},
		bestiaryRegions = {},
	}
	for id, map in Maps.byId do
		if travelMap(map) then
			built.world[id] = true
			if UNDERGROUND[map.biome] then
				built.caves[id] = true
			else
				built.regions[id] = true
			end
		end
	end
	for _, data in Areas.byMap do
		for _, lair in (data.lairs or {}) :: { any } do
			built.lairs[lair.id] = true
		end
	end
	for _, boss in Bosses.list do
		built.dungeonBosses[boss.id] = true
	end
	for _, spot in Fish.spots do
		for _, fish in spot.fish do
			built.fish[fish.id] = true
		end
	end
	for _, region in BestiaryData.REGIONS do
		built.bestiaryRegions[region] = true
	end
	for name, members in built do
		local n = 0
		for _ in members do
			n += 1
		end
		groupSizes[name] = n
	end
	return built
end

local function groupsOf(): { [string]: { [string]: boolean } }
	local g = groups
	if g ~= nil then
		return g
	end
	local built = buildGroups()
	groups = built
	return built
end

-- The ids of a group (a set; nil for an unknown group).
function Achievements.group(name: string): { [string]: boolean }?
	return groupsOf()[name]
end

function Achievements.groupSize(name: string): number
	groupsOf()
	return groupSizes[name] or 0
end

-- State -------------------------------------------------------------------------------------------------------------

local function number(value: any): number
	if type(value) ~= "number" or value ~= value or value < 0 then
		return 0
	end
	if value == math.huge then
		return 0
	end
	return value
end

-- Repairs a branch in place (garbage -> empty tables, negative / NaN numbers -> 0) or makes a new one.
local function branchOf(raw: any): Branch
	local b: any = if type(raw) == "table" then raw else {}
	for _, field in { "c", "s", "done" } do
		if type(b[field]) ~= "table" then
			b[field] = {}
		end
	end
	for counter, value in b.c do
		if type(value) ~= "number" or number(value) ~= value then
			b.c[counter] = number(value)
		end
	end
	for counter, set in b.s do
		if type(set) ~= "table" then
			b.s[counter] = {}
		end
	end
	return b :: Branch
end

-- The state of an account and its character. The branches are the save's own tables (repaired in place and attached
-- when missing), so the server writes into them and replicates the changed paths.
function Achievements.state(account: any, character: any): State
	local acc = branchOf(if type(account) == "table" then account.ach else nil)
	if type(account) == "table" then
		account.ach = acc
	end
	local chr = branchOf(if type(character) == "table" then character.ach else nil)
	Bestiary.repair(chr)
	if type(character) == "table" then
		character.ach = chr
	end
	return { acc = acc, chr = chr }
end

-- Where a counter's statistics live ("account" | "character"; the statistics book).
function Achievements.scopeOf(counter: string): string
	local def = AchData.COUNTERS[counter]
	return if def then def.scope else "character"
end

local function modeOf(counter: string): string
	local def = AchData.COUNTERS[counter]
	return if def then def.mode else "add"
end

-- Progress ----------------------------------------------------------------------------------------------------------

local function setSize(set: { [string]: boolean }?): number
	local n = 0
	local members: { [string]: boolean } = set or {}
	for _, v in members do
		if v == true then
			n += 1
		end
	end
	return n
end

local function valueIn(b: Branch, counter: string): number
	if modeOf(counter) == "set" then
		return setSize(b.s[counter])
	end
	return number(b.c[counter])
end

-- The goal of a deed: the number of ids of its group for `all` (grows with the data), 1 for `key`.
function Achievements.goalOf(def: AchDef): number
	if def.all then
		return Achievements.groupSize(def.all)
	elseif def.key then
		return 1
	end
	return def.goal
end

-- The statistics book (Logic/StatsBook): a counter's value where its statistics live (a character counter: this
-- character's own).
function Achievements.counterValue(st: State, counter: string): number
	return valueIn(if Achievements.scopeOf(counter) == "account" then st.acc else st.chr, counter)
end

-- The whole account's value of a counter (every character together; level and story: the best character).
function Achievements.totalValue(st: State, counter: string): number
	return valueIn(st.acc, counter)
end

-- (value, goal) of a deed: always the account total.
function Achievements.progress(st: State, def: AchDef): (number, number)
	local goal = Achievements.goalOf(def)
	local set = st.acc.s[def.counter]
	if def.key then
		return if set and set[def.key] == true then 1 else 0, goal
	elseif def.all then
		local members: { [string]: boolean } = Achievements.group(def.all) or {}
		local n = 0
		for id in members do
			if set and set[id] == true then
				n += 1
			end
		end
		return n, goal
	end
	return valueIn(st.acc, def.counter), goal
end

function Achievements.isMet(st: State, def: AchDef): boolean
	local value, goal = Achievements.progress(st, def)
	return goal > 0 and value >= goal
end

function Achievements.isDone(st: State, def: AchDef): boolean
	return st.acc.done[def.id] ~= nil
end

-- The deeds of each counter in goal order (goalOf: `all` goals come from the data), built once.
local ordered: { [string]: { AchDef } } = {}
local function orderedFor(counter: string): { AchDef }
	local cached = ordered[counter]
	if cached then
		return cached
	end
	local defs: { AchDef } = table.clone(AchData.byCounter[counter] or {})
	table.sort(defs, function(a: AchDef, b: AchDef): boolean
		local ga, gb = Achievements.goalOf(a), Achievements.goalOf(b)
		if ga ~= gb then
			return ga < gb
		end
		return a.id < b.id
	end)
	ordered[counter] = defs
	return defs
end

-- Deeds of `counter` met in `st` and not done yet, in goal order.
function Achievements.pending(st: State, counter: string): { string }
	local out: { string } = {}
	for _, def in orderedFor(counter) do
		if not Achievements.isDone(st, def) and Achievements.isMet(st, def) then
			table.insert(out, def.id)
		end
	end
	return out
end

-- Every deed met and not done (after a catch-up, a new deed over an old counter, an admin reset).
function Achievements.allPending(st: State): { string }
	local out: { string } = {}
	for _, def in AchData.list do
		if not Achievements.isDone(st, def) and Achievements.isMet(st, def) then
			table.insert(out, def.id)
		end
	end
	return out
end

-- Changes one branch's counter; whether it changed.
local function change(b: Branch, counter: string, mode: string, value: number, key: string?): boolean
	if mode == "set" then
		if type(key) ~= "string" or key == "" then
			return false
		end
		local set = b.s[counter]
		if not set then
			set = {}
			b.s[counter] = set
		end
		if set[key] == true then
			return false
		end
		set[key] = true
		b.c[counter] = setSize(set)
		return true
	end
	local v = math.floor(number(value))
	local old = number(b.c[counter])
	local new = if mode == "max" then math.max(old, v) else old + v
	if new == old then
		return false
	end
	b.c[counter] = new
	return true
end

-- Changes one counter: "add" (+value), "max" (the higher one), "set" (adds `key` to the set; the count goes to c).
-- A character counter changes on the character and in the account total (`only` "account": the total alone).
-- Returns the deeds of the counter that are met and not done (done is written by the server together with the
-- reward) and which branches changed. Unknown counters and bad values change nothing.
function Achievements.apply(
	st: State,
	counter: string,
	mode: string,
	value: number,
	key: string?,
	only: string?
): Applied
	if AchData.COUNTERS[counter] == nil then
		return { newly = {}, changed = false, chr = false, acc = false }
	end
	local chrChanged = false
	if Achievements.scopeOf(counter) == "character" and only ~= "account" then
		chrChanged = change(st.chr, counter, mode, value, key)
	end
	local accChanged = change(st.acc, counter, mode, value, key)
	return {
		newly = if accChanged then Achievements.pending(st, counter) else {},
		changed = chrChanged or accChanged,
		chr = chrChanged,
		acc = accChanged,
	}
end

-- Glory -----------------------------------------------------------------------------------------------------------------

-- The Glory of the account: the points of every deed done.
function Achievements.glory(st: State): number
	local total = 0
	for _, def in AchData.list do
		if st.acc.done[def.id] ~= nil then
			total += def.points
		end
	end
	return total
end

-- The Glory of every deed together (the most there is).
function Achievements.gloryMax(): number
	local total = 0
	for _, def in AchData.list do
		total += def.points
	end
	return total
end

-- The milestones reached and not yet given, in order.
function Achievements.milestonesDue(st: State): { AchData.Milestone }
	local glory = Achievements.glory(st)
	local out: { AchData.Milestone } = {}
	for _, m in AchData.GLORY do
		if glory >= m.glory and st.acc.done[m.id] == nil then
			table.insert(out, m)
		end
	end
	return out
end

-- The next milestone above the account's Glory (nil after the last one).
function Achievements.nextMilestone(st: State): AchData.Milestone?
	local glory = Achievements.glory(st)
	for _, m in AchData.GLORY do
		if m.glory > glory then
			return m
		end
	end
	return nil
end

-- Marks a deed (or a milestone id) done (the server does it together with the reward; tests).
function Achievements.markDone(st: State, id: string, at: number)
	st.acc.done[id] = at
end

-- Feats ---------------------------------------------------------------------------------------------------------------

local function bossOfRegion(region: string): string?
	for _, boss in Bosses.list do
		if boss.region == region then
			return boss.id
		end
	end
	return nil
end

-- The hour of `t` in Polish time (the world boss's zone, EU summer time).
function Achievements.localHour(t: number): number
	local offset = Schedule.utcOffset(t, WorldBossData.schedule.tz)
	return math.floor(((t + offset * 3600) % 86400) / 3600)
end

local function num(value: any): number
	return number(value)
end

-- The feat keys (Data/Achievements FEATS, the deeds' `key` in the counter "feats") one participant proved in a
-- finished fight. Only a win proves anything; everything comes from the server's own fight meter.
function Achievements.featsOf(f: { [string]: any }): { string }
	local out: { string } = {}
	if f.outcome ~= "win" then
		return out
	end
	local kind = f.kind
	local time = num(f.time)
	local party = num(f.party)
	local everyone = num(f.everyone)
	local partyDeaths = num(f.partyDeaths)
	local deaths = num(f.deaths)
	local dmg = num(f.dmg)
	if kind == "boss" then
		local boss = if type(f.key) == "string" then bossOfRegion(f.key) else nil
		if boss then
			if partyDeaths == 0 then
				table.insert(out, `flawless_{boss}`)
			end
			local limit = FEATS.swift[boss]
			if limit and time > 0 and time < limit then
				table.insert(out, `swift_{boss}`)
			end
			if FEATS.solo[boss] and everyone == 1 then
				table.insert(out, `solo_{boss}`)
			end
			local hour = Achievements.localHour(num(f.at))
			if hour >= FEATS.nightFrom and hour < FEATS.nightTo then
				table.insert(out, "night")
			end
		end
		if party >= AchData.FULL_PARTY then
			if partyDeaths == 0 then
				table.insert(out, "five_flawless")
			end
			if num(f.share) >= FEATS.carryShare then
				table.insert(out, "carry")
			end
		end
	end
	if kind == "boss" or kind == "worldboss" then
		local aimed = num(f.aimed)
		if aimed >= FEATS.danceMin and num(f.dodged) >= aimed then
			table.insert(out, "dance")
		end
		if deaths >= FEATS.phoenixDeaths then
			table.insert(out, "phoenix")
		end
		if party >= FEATS.lastStandParty and deaths == 0 and num(f.deadOthers) >= party - 1 then
			table.insert(out, "laststand")
		end
		if dmg > 0 and num(f.taken) == 0 then
			table.insert(out, "untouched")
		end
	end
	if kind == "worldboss" then
		if deaths == 0 and dmg > 0 then
			table.insert(out, "wb_flawless")
		end
		if f.place == 1 and num(f.of) >= FEATS.wbTopMin then
			table.insert(out, "wb_top")
		end
	elseif kind == "elite2" then
		if everyone == 1 then
			table.insert(out, "e2_solo")
		end
		if time > 0 and time < FEATS.e2Swift then
			table.insert(out, "e2_swift")
		end
		if time > 0 and time < FEATS.e2Flash then
			table.insert(out, "e2_flash")
		end
	elseif kind == "invasion" then
		if partyDeaths == 0 and dmg > 0 then
			table.insert(out, "inv_flawless")
		end
	end
	return out
end

-- The threshold a feat's text shows ({n}): seconds as minutes for swift_<boss>, a share in %, a count.
function Achievements.featArg(def: AchDef): number?
	local key = def.key
	if not key then
		return nil
	end
	local boss = string.match(key, "^swift_(.+)$")
	if boss then
		local limit = FEATS.swift[boss]
		return if limit then math.floor(limit / 60) else nil
	end
	if key == "e2_swift" then
		return FEATS.e2Swift
	elseif key == "e2_flash" then
		return FEATS.e2Flash
	elseif key == "dance" then
		return FEATS.danceMin
	elseif key == "carry" then
		return math.floor(FEATS.carryShare * 100 + 0.5)
	elseif key == "phoenix" then
		return FEATS.phoenixDeaths
	elseif key == "laststand" then
		return FEATS.lastStandParty
	elseif key == "wb_top" then
		return FEATS.wbTopMin
	elseif key == "five_flawless" then
		return AchData.FULL_PARTY
	end
	return nil
end

-- Events -> counters --------------------------------------------------------------------------------------------------

local function add(counter: string, n: number?): Entry
	return { counter = counter, mode = "add", value = n or 1 }
end

local function max(counter: string, n: number): Entry
	return { counter = counter, mode = "max", value = n }
end

local function member(counter: string, key: string): Entry
	return { counter = counter, mode = "set", value = 1, key = key }
end

-- A whole positive count from event data (1 when missing, 0 for garbage).
local function count(value: any, default: number?): number
	if value == nil then
		return default or 1
	end
	if type(value) ~= "number" or value ~= value or value <= 0 or value == math.huge then
		return 0
	end
	return math.floor(value)
end

local function amount(counter: string, value: any): { Entry }
	local n = count(value)
	return if n > 0 then { add(counter, n) } else {}
end

local function worldBossId(): string
	local first = Bosses.world[1]
	return if first then first.id else "hrimvald"
end

-- A cosmetic earned in the game (earnedCosmetics): it has an obtain, and that obtain is not a Robux source (the VIP
-- cosmetic of the month, a starter pack). S152: a season pass cosmetic counts on the free track only (the premium
-- track is bought).
function Achievements.earnedInGame(def: Cosmetics.Def?): boolean
	local obtain = def and def.obtain
	if obtain == nil or obtain.vipMonth ~= nil or obtain.pack ~= nil then
		return false
	end
	return obtain.season == nil or Seasons.trackOf((def :: Cosmetics.Def).id) == "free"
end

-- QuestEvents kinds (and the kill / level signals, mapped onto "kill" / "level" by the server) -> counter changes.
-- Every new source of progress: a kind here and one QuestEvents.fire line in the service that knows the fact.
local COUNTER_EVENTS: { [string]: (data: { [string]: any }) -> { Entry } } = {
	kill = function(data)
		local out = { add("kills") }
		if data.variant == "elite" then
			table.insert(out, add("eliteKills"))
		elseif data.variant == "elite2" then
			table.insert(out, add("elite2Kills"))
			-- S134i: an Elite II of a hideout (the spawner's lair id)
			if type(data.lair) == "string" and data.lair ~= "" then
				table.insert(out, member("lairs", data.lair))
			end
		end
		return out
	end,
	boss = function(data)
		local out: { Entry } = { add("bossKills") }
		if type(data.bossId) == "string" and data.bossId ~= "" then
			table.insert(out, member("bosses", data.bossId))
		end
		if type(data.party) == "number" and data.party >= AchData.FULL_PARTY then
			table.insert(out, add("fullParty"))
		end
		-- audit lochy 2026-12-15: the mastery feats of the fight (Logic/BossFeats); lochy-R01: + "<boss>_<feat>" of
		-- Data/Bosses.feats (DungeonService)
		if type(data.feats) == "table" then
			for _, feat in data.feats do
				if type(feat) == "string" and (table.find(BossFeats.ids, feat) or isBossFeat(feat)) then
					table.insert(out, member("bossFeats", feat))
				end
			end
		end
		return out
	end,
	worldboss = function(data)
		local id = if type(data.bossId) == "string" and data.bossId ~= "" then data.bossId else worldBossId()
		return { add("worldBoss"), member("bosses", id) }
	end,
	-- powroty/kronika: a finished fight (FightLogService.End): the feats it proved and the wins without a death
	fight = function(data)
		local out: { Entry } = {}
		for _, key in Achievements.featsOf(data) do
			table.insert(out, member("feats", key))
		end
		if data.outcome == "win" then
			if data.kind == "boss" and num(data.partyDeaths) == 0 then
				table.insert(out, add("flawlessBoss"))
			elseif data.kind == "elite2" and num(data.deaths) == 0 then
				table.insert(out, add("flawlessElite"))
			end
		end
		return out
	end,
	event = function(data)
		return if data.kind == "invasion" and data.success == true then { add("invasions") } else {}
	end,
	bloodmoon = function(data)
		return if type(data.id) == "string" and data.id ~= "" then { member("bloodMoon", data.id) } else {}
	end,
	-- duels and (S126) ranked arena matches (ArenaService adds arena = true)
	duel = function(data)
		if data.won ~= true then
			return {}
		end
		return { add(if data.arena == true then "arenaWins" else "duelsWon") }
	end,
	pvpkill = function(_data)
		return { add("pvpKills") }
	end,
	-- owner 2026-12-09 (the statistics book): every death of the character (DeathService); a fall into the void is the
	-- secret `void`
	death = function(data)
		local out = { add("deaths") }
		if data.source == FEATS.voidSource then
			table.insert(out, member("feats", "void"))
		end
		return out
	end,
	upgrade = function(data)
		local to = if type(data.to) == "number" then data.to else 0
		local out: { Entry } = {}
		if to >= 7 then
			table.insert(out, add("upgraded7"))
		end
		if to >= 9 then
			table.insert(out, add("upgraded9"))
		end
		return out
	end,
	craft = function(data)
		return amount("crafted", data.n)
	end,
	dismantle = function(data)
		return amount("dismantled", data.n)
	end,
	reroll = function(_data)
		return { add("rerolled") }
	end,
	brew = function(data)
		return amount("brewed", data.n)
	end,
	gather = function(data)
		return amount("gathered", data.n)
	end,
	fish = function(data)
		local out = { add("fish") }
		local id = data.fishId
		if type(id) == "string" and groupsOf().fish[id] then
			table.insert(out, member("fishKinds", id))
			if id == FEATS.goldfin then
				table.insert(out, member("feats", "goldfin"))
			end
		end
		return out
	end,
	-- alchemia: kociol (2026-12-15): a recipe of the Cauldron of Experiments found (ExperimentService)
	discover = function(data)
		return if type(data.id) == "string" and data.id ~= "" then { member("discoveries", data.id) } else {}
	end,
	trade = function(_data)
		return { add("trades") }
	end,
	mail = function(_data)
		return { add("mailSent") }
	end,
	visit = function(data)
		local id = data.mapId
		if type(id) ~= "string" then
			return {}
		end
		local g = groupsOf()
		local out: { Entry } = {}
		if g.world[id] then
			table.insert(out, member("maps", id))
		end
		if g.caves[id] then
			table.insert(out, member("caves", id))
		end
		return out
	end,
	level = function(data)
		local level = count(data.level, 0)
		return if level > 0 then { max("level", level) } else {}
	end,
	quest = function(data)
		if data.kind == "main" then
			local index = count(data.index, 0)
			return if index > 0 then { max("mainDone", index) } else {}
		elseif data.kind == "side" then
			return { add("sideDone") }
		elseif data.kind == "contract" then
			return amount("contracts", data.n)
		end
		return {}
	end,
	dodge = function(data)
		return amount("dodged", data.n)
	end,
	-- owner 2026-12-15: the account's series of days counted (Logic/DayStreak; `best` = its longest series)
	streak = function(data)
		local best = count(data.best, 0)
		return if best > 0 then { max("dayStreak", best) } else {}
	end,
	social = function(data)
		local out: { Entry } = {}
		if type(data.friends) == "number" then
			local n = count(data.friends, 0)
			if n > 0 then
				table.insert(out, max("friends", n))
			end
		end
		if data.guild == true then
			table.insert(out, max("guild", 1))
		end
		return out
	end,
	cosmetic = function(data)
		local def = if type(data.id) == "string" then Cosmetics.get(data.id) else nil
		return if Achievements.earnedInGame(def) then { add("earnedCosmetics") } else {}
	end,
	-- S151c: the drops of a kill (LootService, DungeonService, WorldBossService) only feed the bestiary
	-- (AchievementService, Logic/Bestiary.addDrops): no counter
	drop = function(_data)
		return {}
	end,
	-- S151c: a bestiary region became complete (AchievementService after a tier, never through QuestEvents)
	bestiary = function(data)
		return if type(data.region) == "string" and data.region ~= ""
			then { member("bestiaryRegions", data.region) }
			else {}
	end,
}
Achievements.COUNTER_EVENTS = table.freeze(COUNTER_EVENTS)

-- The counter changes of one event (nothing for an unknown kind).
function Achievements.entriesFor(kind: string, data: { [string]: any }?): { Entry }
	local fn = COUNTER_EVENTS[kind]
	if not fn then
		return {}
	end
	return fn(if type(data) == "table" then data else {})
end

-- Old progress --------------------------------------------------------------------------------------------------------

local function tableOf(value: any): { [any]: any }
	return if type(value) == "table" then value else {}
end

local function trueCount(value: any): number
	local n = 0
	for _, v in tableOf(value) do
		if v == true then
			n += 1
		end
	end
	return n
end

-- Dungeon bosses a character has surely defeated: the story quest with that boss objective handed in, or the boss quest
-- boss_<id> (S98) handed in. bossRuns (today only) and bossPity (kills without loot) prove nothing for good.
local function bossesOf(character: any, out: { [string]: boolean })
	local quests = tableOf(character.quests)
	local mainDone = number(quests.mainDone)
	local sideDone = tableOf(tableOf(quests.side).done)
	for _, boss in Bosses.list do
		if sideDone[`boss_{boss.id}`] == true then
			out[boss.id] = true
		end
	end
	for index, quest in Quests.Main.list do
		if index > mainDone then
			break
		end
		for _, objective in quest.objectives do
			if objective.type == "boss" and objective.boss then
				out[objective.boss] = true
			end
		end
	end
end

-- What one character's save proves of the character counters (as `max` / `set` entries, applied like events, so a
-- second run changes nothing). What the save does not keep (kills, crafting, gathering, dodges, Elite II, hideouts,
-- …) counts from S151 on in character.ach.
local function proofOf(chr: { [any]: any }): { Entry }
	local out: { Entry } = {}
	local level = math.floor(number(chr.level))
	if level > 0 then
		table.insert(out, max("level", level))
	end
	local quests = tableOf(chr.quests)
	local mainDone = math.floor(number(quests.mainDone))
	if mainDone > 0 then
		table.insert(out, max("mainDone", mainDone))
	end
	local side = trueCount(tableOf(quests.side).done)
	if side > 0 then
		table.insert(out, max("sideDone", side))
	end
	local contract = tableOf(quests.contract)
	local contracts = math.floor(number(contract.done)) + #tableOf(contract.extra)
	if contracts > 0 then
		table.insert(out, max("contracts", contracts))
	end
	local pvp = tableOf(chr.pvp)
	if number(pvp.kills) > 0 then
		table.insert(out, max("pvpKills", math.floor(number(pvp.kills))))
	end
	if number(pvp.duelsWon) > 0 then
		table.insert(out, max("duelsWon", math.floor(number(pvp.duelsWon))))
	end
	-- the arena keeps the current and the last season only: a lower bound
	local arena = tableOf(chr.arena)
	local last = tableOf(arena.last)
	local arenaWins = math.max(number(arena.wins) + number(arena.wins3), number(last.wins) + number(last.wins3))
	if arenaWins > 0 then
		table.insert(out, max("arenaWins", math.floor(arenaWins)))
	end
	local g = groupsOf()
	local mapIds: { string } = {}
	for id, v in tableOf(chr.visitedMaps) do
		if v == true and type(id) == "string" then
			table.insert(mapIds, id)
		end
	end
	table.sort(mapIds)
	for _, id in mapIds do
		if g.world[id] then
			table.insert(out, member("maps", id))
		end
		if g.caves[id] then
			table.insert(out, member("caves", id))
		end
	end
	-- S151c: the complete bestiary regions of the character
	for _, region in Bestiary.completeRegions(chr.ach) do
		table.insert(out, member("bestiaryRegions", region))
	end
	-- alchemia: kociol (2026-12-15): the pages of the Book of Alchemy found so far
	local foundIds: { string } = {}
	for id in tableOf(tableOf(chr.cauldron).found) do
		if type(id) == "string" then
			table.insert(foundIds, id)
		end
	end
	table.sort(foundIds)
	for _, id in foundIds do
		table.insert(out, member("discoveries", id))
	end
	return out
end

-- The account totals of every character counter over `characters` (`only` "account" entries): an "add" counter the
-- sum, a "max" one the best, a "set" one the union, each character counted by the higher of its own counter and what
-- its save proves.
local function totalsOf(characters: { any }): { Entry }
	local sums: { [string]: number } = {}
	local sets: { [string]: { [string]: boolean } } = {}
	for _, chr in characters do
		local own = tableOf(tableOf(chr.ach).c)
		local ownSets = tableOf(tableOf(chr.ach).s)
		local proved: { [string]: number } = {}
		local provedSets: { [string]: { [string]: boolean } } = {}
		for _, e in proofOf(chr) do
			if e.mode == "set" and e.key then
				local set = provedSets[e.counter] or {}
				set[e.key] = true
				provedSets[e.counter] = set
			else
				proved[e.counter] = math.max(proved[e.counter] or 0, e.value)
			end
		end
		for counter, def in AchData.COUNTERS do
			if def.scope ~= "character" then
				continue
			end
			if def.mode == "set" then
				local union = sets[counter] or {}
				for id, v in tableOf(ownSets[counter]) do
					if v == true and type(id) == "string" then
						union[id] = true
					end
				end
				local provedSet: { [string]: boolean } = provedSets[counter] or {}
				for id in provedSet do
					union[id] = true
				end
				sets[counter] = union
			else
				local value = math.max(math.floor(number(own[counter])), proved[counter] or 0)
				if def.mode == "max" then
					sums[counter] = math.max(sums[counter] or 0, value)
				else
					sums[counter] = (sums[counter] or 0) + value
				end
			end
		end
	end
	local out: { Entry } = {}
	local names: { string } = {}
	for counter in AchData.COUNTERS do
		table.insert(names, counter)
	end
	table.sort(names)
	for _, counter in names do
		if (sums[counter] or 0) > 0 then
			table.insert(out, { counter = counter, mode = "max", value = sums[counter], only = "account" })
		end
		local ids: { string } = {}
		local union: { [string]: boolean } = sets[counter] or {}
		for id in union do
			table.insert(ids, id)
		end
		table.sort(ids)
		for _, id in ids do
			table.insert(out, { counter = counter, mode = "set", value = 1, key = id, only = "account" })
		end
	end
	return out
end

-- What the save proves: the character's own counters (proofOf), the account totals over every character of the
-- account (totalsOf) and the account counters (bosses, world boss, friends, guild, earned cosmetics).
function Achievements.backfill(account: any, character: any): { Entry }
	local acc = tableOf(account)
	local chr = tableOf(character)
	local out: { Entry } = proofOf(chr)
	local characters: { any } = {}
	if type(character) == "table" then
		table.insert(characters, chr)
	end
	local keys: { string } = {}
	for key, other in tableOf(acc.characters) do
		if type(other) == "table" and other ~= chr then
			table.insert(keys, tostring(key))
		end
	end
	table.sort(keys)
	for _, key in keys do
		local other = tableOf(acc.characters)[key] or tableOf(acc.characters)[tonumber(key) :: any]
		if type(other) == "table" then
			table.insert(characters, other)
		end
	end
	for _, e in totalsOf(characters) do
		table.insert(out, e)
	end
	local bosses: { [string]: boolean } = {}
	local guild = false
	for _, c in characters do
		bossesOf(c, bosses)
		if type(c.guildId) == "string" and c.guildId ~= "" then
			guild = true
		end
	end
	local bossIds: { string } = {}
	for id in bosses do
		table.insert(bossIds, id)
	end
	table.sort(bossIds)
	for _, id in bossIds do
		table.insert(out, member("bosses", id))
	end
	if #bossIds > 0 then
		table.insert(out, max("bossKills", #bossIds))
	end
	-- owner 2026-12-15: the account's longest series of days (Logic/DayStreak, whoever counted the day)
	local series = tableOf(acc.dayStreak)
	local best = math.floor(math.max(number(series.best), number(series.count)))
	if best > 0 then
		table.insert(out, max("dayStreak", best))
	end
	local worldBoss = tableOf(acc.worldBoss)
	if type(worldBoss.last) == "string" and worldBoss.last ~= "" then
		table.insert(out, max("worldBoss", 1))
	end
	local friends = 0
	for _ in tableOf(tableOf(acc.social).friends) do
		friends += 1
	end
	if friends > 0 then
		table.insert(out, max("friends", friends))
	end
	if guild then
		table.insert(out, max("guild", 1))
	end
	local earned = 0
	for _, owned in { tableOf(acc.cosmetics).owned, tableOf(acc.pets).owned } do
		for id, v in tableOf(owned) do
			local def = if v == true and type(id) == "string" then Cosmetics.get(id) else nil
			if Achievements.earnedInGame(def) then
				earned += 1
			end
		end
	end
	if earned > 0 then
		table.insert(out, max("earnedCosmetics", earned))
	end
	return out
end

-- Applies a list of entries; the deeds met and not done afterwards (every one, not only of these counters).
function Achievements.applyAll(st: State, entries: { Entry }): { string }
	for _, e in entries do
		Achievements.apply(st, e.counter, e.mode, e.value, e.key, e.only)
	end
	return Achievements.allPending(st)
end

return Achievements
