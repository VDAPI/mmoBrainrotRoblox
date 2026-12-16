--!strict
-- The statistics book's records and death history (powroty/bestiariusz 2026-12-15, audit docs/zespol/powroty/audyt/ksiega
-- "Rekordy", "Śmierci z historią"). Pure: AchievementService feeds the events in and writes the leaves this returns;
-- Logic/StatsBook reads them. Nothing here is a reward.
--
-- Save (no migration, AccountSchema template + reconcile), character.ach.rec:
--   streak     kills since the last death            best   the longest such streak
--   day        UTC day index of `today`              today  kills that day
--   hit        the strongest single blow dealt       hitMap the map it was dealt on
--   fast       { [bossId] = seconds }  the quickest won fight of each dungeon boss (from the boss's appearance)
--   fastParty  { [bossId] = n }        the winners present in that fight
--   deathsBy   { [monsterOrBossId] = n }  the deaths by each creature ("pvp" = by a player)
--   lastDeath  { map, at, by? }        the last death
--   lastElite2 the monster kind of the last Elite II slain

local Records = {}

export type Rec = {
	streak: number,
	best: number,
	day: number,
	today: number,
	hit: number,
	hitMap: string?,
	fast: { [string]: number },
	fastParty: { [string]: number },
	deathsBy: { [string]: number },
	lastDeath: { map: string, at: number, by: string? }?,
	lastElite2: string?,
}

-- The fields one event changed (to write as leaves).
export type Changed = { string }

local DAY = 86400

local function number(value: any): number
	if type(value) ~= "number" or value ~= value or value < 0 or value == math.huge then
		return 0
	end
	return math.floor(value)
end

-- The record table of a character achievement branch, repaired in place (created when missing).
function Records.of(branch: any): Rec
	if type(branch) ~= "table" then
		branch = {}
	end
	local rec = branch.rec
	if type(rec) ~= "table" then
		rec = {}
		branch.rec = rec
	end
	for _, field in { "streak", "best", "day", "today", "hit" } do
		rec[field] = number(rec[field])
	end
	for _, field in { "fast", "fastParty", "deathsBy" } do
		if type(rec[field]) ~= "table" then
			rec[field] = {}
		end
	end
	if rec.hitMap ~= nil and type(rec.hitMap) ~= "string" then
		rec.hitMap = nil
	end
	if rec.lastElite2 ~= nil and type(rec.lastElite2) ~= "string" then
		rec.lastElite2 = nil
	end
	local last = rec.lastDeath
	if last ~= nil and (type(last) ~= "table" or type(last.map) ~= "string" or type(last.at) ~= "number") then
		rec.lastDeath = nil
	end
	return rec :: Rec
end

function Records.dayOf(now: number): number
	return math.floor(now / DAY)
end

-- One kill of `monsterId` (variant "normal" | "elite" | "elite2") at `now`.
function Records.kill(rec: Rec, now: number, variant: string?, monsterId: string?): Changed
	local changed: Changed = { "streak" }
	rec.streak += 1
	if rec.streak > rec.best then
		rec.best = rec.streak
		table.insert(changed, "best")
	end
	local day = Records.dayOf(now)
	if rec.day ~= day then
		rec.day = day
		rec.today = 0
		table.insert(changed, "day")
	end
	rec.today += 1
	table.insert(changed, "today")
	if variant == "elite2" and type(monsterId) == "string" and rec.lastElite2 ~= monsterId then
		rec.lastElite2 = monsterId
		table.insert(changed, "lastElite2")
	end
	return changed
end

-- Kills today (0 when the stored day is another one).
function Records.today(rec: any, now: number): number
	if type(rec) ~= "table" or number(rec.day) ~= Records.dayOf(now) then
		return 0
	end
	return number(rec.today)
end

-- A death on `map` at `now`, by `by` (a monster kind or boss id, "pvp", or nil when unknown). The streak ends.
function Records.death(rec: Rec, map: string, now: number, by: string?): Changed
	rec.streak = 0
	rec.lastDeath = { map = map, at = math.floor(now), by = by }
	local changed: Changed = { "streak", "lastDeath" }
	if by then
		rec.deathsBy[by] = number(rec.deathsBy[by]) + 1
		table.insert(changed, "deathsBy")
	end
	return changed
end

-- A blow of `dealt` damage on `map`; true when it is the new strongest.
function Records.hit(rec: Rec, dealt: number, map: string?): boolean
	local value = number(dealt)
	if value <= rec.hit then
		return false
	end
	rec.hit = value
	rec.hitMap = map
	return true
end

-- A won dungeon boss fight of `seconds` with `party` winners; true when it is the quickest of that boss.
function Records.bossWin(rec: Rec, bossId: string, seconds: number, party: number?): boolean
	local s = number(seconds)
	if s <= 0 then
		return false
	end
	local old = number(rec.fast[bossId])
	if old > 0 and s >= old then
		return false
	end
	rec.fast[bossId] = s
	rec.fastParty[bossId] = math.max(1, number(party))
	return true
end

-- The creature that killed the character most often: (id, count) or nil ("pvp" left out: the players have their own
-- card).
function Records.topKiller(rec: any): (string?, number)
	local deaths = if type(rec) == "table" and type(rec.deathsBy) == "table" then rec.deathsBy else {}
	local best, n = nil :: string?, 0
	for id, value in deaths do
		local count = number(value)
		if id ~= "pvp" and (count > n or (count == n and best ~= nil and id < best)) then
			best, n = id, count
		end
	end
	return best, n
end

-- The quickest dungeon boss fight: (bossId, seconds, party) or nil.
function Records.fastest(rec: any): (string?, number, number)
	local fast = if type(rec) == "table" and type(rec.fast) == "table" then rec.fast else {}
	local parties = if type(rec) == "table" and type(rec.fastParty) == "table" then rec.fastParty else {}
	local best, seconds = nil :: string?, 0
	for id, value in fast do
		local s = number(value)
		if s > 0 and (best == nil or s < seconds or (s == seconds and id < (best :: string))) then
			best, seconds = id, s
		end
	end
	return best, seconds, if best then math.max(1, number(parties[best])) else 0
end

return Records
