--!strict
-- The world boss (S149, DESIGN §15.6): pure rules WorldBossService (and S149b's HUD, map and wiki) run. Every server
-- computes the same occurrences from the UTC clock (Util/Clock.now passed in, never os.time): S149c a start at each
-- local `times` of the day in the `tz` zone (Europe/Warsaw with the EU summer time; audit R01 P7: a `weekend` time only
-- on Saturday and Sunday), id "wbYYYYMMDDHH" of the UTC
-- start (the same on every server, the key of the one reward per account), warnings `warn` s before, the boss leaves `timeLimit` s after the start, the marker
-- lingers `linger` s. An occurrence whose fight window meets a wall-clock event that blocks world events (the Blood
-- Moon with its quiet time, Logic/Schedule.blocking) is skipped. The reward: Logic/Contribution with
-- Data/WorldBoss.share, level >= the boss's minLevel, once per account and occurrence (account.worldBoss.last).

local Bosses = require("../Data/Bosses")
local Contribution = require("./Contribution")
local Data = require("../Data/WorldBoss")
local Exp = require("./Exp")
local ItemRoll = require("./ItemRoll")
local Loot = require("./Loot")
local LootTables = require("../Data/LootTables")
local MonsterStats = require("./MonsterStats")
local Rarities = require("../Data/Rarities")
local Rng = require("./Rng")
local Schedule = require("./Schedule")
local ScheduledEvents = require("../Data/ScheduledEvents")
local Time = require("./Time")

local DAY = 86400
local FORCED = "wbforce"

export type Spot = Data.Spot
export type Occurrence = { id: string, startsAt: number, endsAt: number }
export type Phase = "warn" | "active" | "gone"
export type Reason = string -- "level" | "share" | "claimed"
export type Reward = { exp: number, gold: number }
export type Material = { id: string, n: number }

-- The live part of the state branch (WorldBossService): "slain" / "left" after the end while the marker lingers.
export type Live = {
	phase: "warn" | "active" | "slain" | "left",
	hp: number, -- 0..1
	bossPhase: number,
	channel: { id: string, endsAt: number, need: number, done: number }?,
	crowd: number?, -- audit R01 P2: the living players in the fighters' circle
}
-- audit lochy R01 P2: `place` of `of` (the participants with points, by points), `f` = the contribution factor now
-- (Logic/WorldBoss.factor), `need` = the way to the reward threshold (0..1, 1 = reached)
export type Mine = {
	points: number,
	pct: number,
	ok: boolean,
	reason: Reason?,
	place: number?,
	of: number?,
	f: number?,
	need: number?,
}
-- What every client sees in the state branch `worldBoss` during an occurrence (times in Util/Clock seconds, x / z
-- map-relative); `mine` is the player's own contribution (WorldBossService adds it per player).
export type Public = {
	id: string,
	boss: string,
	nameKey: string,
	map: string,
	x: number,
	z: number,
	r: number,
	phase: "warn" | "active" | "slain" | "left",
	startsAt: number,
	endsAt: number,
	hp: number,
	bossPhase: number,
	level: number,
	minLevel: number,
	channel: { id: string, endsAt: number, need: number, done: number }?,
	crowd: number, -- audit R01 P2: the living players in the fighters' circle now
	-- audit R01 P1: the characters of the reward's level on the best other world server, set only while "Join the
	-- fight" would move the player to more of them (Logic/WorldBossGather.worth; WorldBossService adds it)
	gather: number?,
	mine: Mine?,
}
-- The branch outside an occurrence: the next start ("next at 14:00").
export type Idle = { next: { id: string, startsAt: number } }

local WorldBoss = {}

WorldBoss.Data = Data

-- The world boss of Data/WorldBoss (Data/Bosses, world = true).
function WorldBoss.def(): Bosses.BossDef
	local def = Bosses.byId[Data.boss]
	assert(def and def.world == true, `WorldBoss: {Data.boss} is no world boss`)
	return def
end

-- The arena (the first spot; one today).
function WorldBoss.spot(): Spot
	return Data.spots[1]
end

-- The lowest level that gets the reward (the boss's minLevel).
function WorldBoss.minLevel(): number
	return WorldBoss.def().minLevel or WorldBoss.def().level
end

-- Schedule (B) ----------------------------------------------------------------------------------------------

local function occurrenceOf(startsAt: number): Occurrence
	local hour = math.floor((startsAt % DAY) / 3600)
	return {
		id = `wb{Schedule.dateKey(startsAt)}{string.format("%02d", hour)}`,
		startsAt = startsAt,
		endsAt = startsAt + WorldBoss.def().timeLimit,
	}
end

-- S149c: the hours the schedule's zone is ahead of UTC at `t` (EU rule, Logic/Schedule.utcOffset).
function WorldBoss.utcOffset(t: number): number
	return Schedule.utcOffset(t, Data.schedule.tz)
end

-- Whether local day `day` (a UTC day number) is a Saturday or a Sunday (Logic/Schedule.weekday: ISO, 6 and 7).
function WorldBoss.isWeekend(day: number): boolean
	return Schedule.weekday(day * DAY) >= 6
end

-- Every start on local day `day` (the zone's calendar day with the UTC day number `day`), ascending, in UTC seconds.
-- Audit R01 P7: a `weekend` time only on Saturday and Sunday.
function WorldBoss.startsOn(day: number): { number }
	local out: { number } = {}
	local weekend = WorldBoss.isWeekend(day)
	for _, hm in Data.schedule.times do
		if hm.weekend == true and not weekend then
			continue
		end
		local naive = day * DAY + hm.h * 3600 + hm.m * 60
		-- the offset near that instant (no start falls near the 01:00 UTC switch)
		local start = naive - WorldBoss.utcOffset(naive - Data.schedule.tz.std * 3600) * 3600
		table.insert(out, start)
	end
	return out
end

-- S149c: the local start times of every day as text ("18:00, 22:00"), the map card and the wiki; audit R01 P7: with
-- `weekend` true the times of Saturday and Sunday only ("10:00", "" when none).
function WorldBoss.timesText(weekend: boolean?): string
	local parts: { string } = {}
	for _, hm in Data.schedule.times do
		if (hm.weekend == true) == (weekend == true) then
			table.insert(parts, string.format("%02d:%02d", hm.h, hm.m))
		end
	end
	return table.concat(parts, ", ")
end

-- The name key of the wall-clock event that blocks `occ` (its fight window meets the quiet window of an event with
-- blocksWorldEvents, Logic/Schedule.blocking), or nil.
function WorldBoss.blocked(occ: Occurrence): string?
	local hit = Schedule.blocking(ScheduledEvents.list, occ.startsAt, occ.endsAt)
	if not hit then
		return nil
	end
	local def = ScheduledEvents.get(hit.key)
	return if def then def.nameKey else hit.key
end

-- Every occurrence starting in [from, to), blocked ones left out, ascending (/sched, tests).
function WorldBoss.list(from: number, to: number): { Occurrence }
	local out: { Occurrence } = {}
	for day = Time.dayNumber(from) - 1, Time.dayNumber(to) + 1 do
		for _, start in WorldBoss.startsOn(day) do
			if start >= from and start < to then
				local occ = occurrenceOf(start)
				if not WorldBoss.blocked(occ) then
					table.insert(out, occ)
				end
			end
		end
	end
	return out
end

-- The occurrence `t` belongs to: from the first warning (startsAt - warn[1]) to the end of the marker (endsAt +
-- linger); nil between them.
function WorldBoss.occurrenceAt(t: number): Occurrence?
	local s = Data.schedule
	local before = s.warn[1] or 0
	local after = WorldBoss.def().timeLimit + s.linger
	for _, occ in WorldBoss.list(t - after - 1, t + before + 1) do
		if t >= occ.startsAt - before and t <= occ.endsAt + s.linger then
			return occ
		end
	end
	return nil
end

-- The nearest start after `t` (the HUD's "next at 14:00").
function WorldBoss.next(t: number): { id: string, startsAt: number }
	local from = t
	while true do
		local list = WorldBoss.list(from, from + DAY)
		for _, occ in list do
			if occ.startsAt > t then
				return { id = occ.id, startsAt = occ.startsAt }
			end
		end
		from += DAY
	end
end

-- The phase of `occ` at `now`: before the start "warn", until the end "active", then "gone".
function WorldBoss.phase(occ: Occurrence, now: number): Phase
	if now < occ.startsAt then
		return "warn"
	elseif now < occ.endsAt then
		return "active"
	end
	return "gone"
end

-- An admin occurrence (/worldboss start): id "wbforce<n>", starting at `startsAt`; never counts as a real one.
function WorldBoss.forced(n: number, startsAt: number): Occurrence
	return { id = `{FORCED}{n}`, startsAt = startsAt, endsAt = startsAt + WorldBoss.def().timeLimit }
end

function WorldBoss.isForced(id: string): boolean
	return string.sub(id, 1, #FORCED) == FORCED
end

-- Contribution and reward (D) -------------------------------------------------------------------------------

-- The HP equivalent of the threshold (S149: 3 normal monsters' HP of the boss level, the lower of the two); audit lochy
-- R01 P4: none any more, share.min alone decides (math.huge for Logic/Contribution).
function WorldBoss.hpEquivalent(): number
	return math.huge
end

-- Audit lochy R01 P2: the points still missing to the reward threshold as the way done, 0..1 (1 = reached; nothing
-- counted yet = 0).
function WorldBoss.thresholdProgress(points: number, total: number): number
	local need = Contribution.threshold(total, WorldBoss.hpEquivalent(), Data.share)
	if points <= 0 or need == math.huge then
		return 0
	end
	if need <= 0 then
		return 1
	end
	return math.clamp(points / need, 0, 1)
end

-- Audit lochy R01 P3: the share of his HP the boss stands with for `n` fighters (Data/WorldBoss.crowdHp: a straight
-- line through (at, mul) and (full, 1), never under floor nor over 1).
function WorldBoss.hpScale(n: number): number
	local c = Data.crowdHp
	local slope = (1 - c.mul) / (c.full - c.at)
	return math.clamp(c.mul + (math.max(0, n) - c.at) * slope, c.floor, 1)
end

-- Audit lochy R01 P2: + the boss's blows taken as his target (`taken`, share.takenMul).
function WorldBoss.points(c: Contribution.Contribution): number
	return Contribution.points(c, Data.share) + (c.taken or 0) * Data.share.takenMul
end

-- Whether the character gets the reward of occurrence `occId`: level >= minLevel ("level"), the account not rewarded
-- for this occurrence yet ("claimed"; an admin occurrence never claims nor is claimed) and enough points ("share").
function WorldBoss.canReward(
	account: { worldBoss: { last: string }? }?,
	charLevel: number,
	points: number,
	total: number,
	occId: string
): (boolean, Reason?)
	if charLevel < WorldBoss.minLevel() then
		return false, "level"
	end
	local last = if account and account.worldBoss then account.worldBoss.last else ""
	if not WorldBoss.isForced(occId) and last == occId then
		return false, "claimed"
	end
	if not Contribution.eligible(points, total, WorldBoss.hpEquivalent(), Data.share) then
		return false, "share"
	end
	return true, nil
end

-- Audit lochy R01 P3: the share of the EXP and gold when the boss left in phase `phase` (reward.failByPhase).
function WorldBoss.failMul(phase: number?): number
	local list = Data.reward.failByPhase
	local p = math.clamp(math.floor(phase or 1), 1, #list)
	return list[p]
end

-- Audit lochy R01 P4: the EXP and gold multiplier of contribution factor `f` (reward.expFactor: x0.5 .. x1; nil = 1).
function WorldBoss.expMul(f: number?): number
	local k = Data.reward.expFactor
	return math.clamp(f or k.hi, k.lo, k.hi)
end

-- EXP and gold of a character (from its own level, like S101); the boss left (`success` false): audit lochy R01 P3 the
-- share of the phase reached (`phase`, WorldBoss.failMul); P4: times the factor's multiplier (`f`, WorldBoss.expMul).
function WorldBoss.reward(charLevel: number, success: boolean?, phase: number?, f: number?): Reward
	local r = Data.reward
	local mul = (if success == false then WorldBoss.failMul(phase) else 1) * WorldBoss.expMul(f)
	local level = math.clamp(math.floor(charLevel), 1, 100)
	local exp = r.expKills * Exp.monsterExp(level, "normal") * mul
	local gold = r.goldKills * MonsterStats.gold(level, "normal", 0.5) * mul
	return { exp = math.floor(exp + 0.5), gold = math.floor(gold + 0.5) }
end

-- The item level of the reward: a drop level of the character's level clamped to [minLevel, boss level].
function WorldBoss.itemLevel(charLevel: number, rng: Rng.Rng): number
	return ItemRoll.dropLevel(math.clamp(charLevel, WorldBoss.minLevel(), WorldBoss.def().level), rng)
end

-- S149c: the contribution factor of a winner: s = points / (total / fighters), f = clamp(lo + slope x s, lo, hi)
-- (reward.factor: 0.5 .. 2, 1 for an even share). `fighters` = the participants with points; nothing counted = 1.
function WorldBoss.factor(points: number, total: number, fighters: number): number
	local k = Data.reward.factor
	if total <= 0 or fighters <= 0 then
		return 1
	end
	local s = math.max(0, points) / (total / fighters)
	return math.clamp(k.lo + k.slope * s, k.lo, k.hi)
end

-- S149c: the item's rarity weights for factor `f`: the Legendary and Mythic weights times f.
function WorldBoss.rarityWeights(f: number?): { [number]: number }
	local mul = f or 1
	local out: { [number]: number } = {}
	for rarity, w in Data.reward.rarity :: { [number]: number } do
		out[rarity] = if rarity >= Rarities.LEGENDARY then w * mul else w
	end
	return out
end

-- S149c: the chance of a named item for factor `f` after `dry` rewarded fights without one: chance x f + step x dry,
-- certain from pityAt dry fights on.
function WorldBoss.namedChance(f: number, dry: number): number
	local n = Data.reward.named
	if dry >= n.pityAt then
		return 1
	end
	return math.clamp(n.chance * f + n.step * math.max(0, dry), 0, 1)
end

-- Audit R01 (problem 9, "five never win"): the share of his HP the boss heals over `dt` s after his circle stood
-- empty for `emptyFor` s (Data/WorldBoss.emptyHeal), 0 before.
function WorldBoss.emptyHeal(emptyFor: number, dt: number): number
	local e = Data.emptyHeal
	if emptyFor < e.after or dt <= 0 then
		return 0
	end
	return e.rate * dt
end

-- S149c: the named items a class may get (reward.named.byClass; {} for an unknown class).
function WorldBoss.namedOf(classId: string?): { string }
	-- owner 2026-12-11: the named Mythic chest armours are crafted, never dropped (Loot.droppableNamed)
	return Loot.droppableNamed((classId and Data.reward.named.byClass[classId]) or {}, Rarities.MYTHIC)
end

-- Audit R01: the named items of the class the character has not got yet (`got` = character.worldBossGot), or all of
-- them once it has every one ("no duplicate while the other one is missing").
function WorldBoss.namedLeft(classId: string?, got: { string }?): { string }
	local list = WorldBoss.namedOf(classId)
	local have: { [string]: boolean } = {}
	for _, id in (got or {}) :: { string } do
		have[id] = true
	end
	local left: { string } = {}
	for _, id in list do
		if not have[id] then
			table.insert(left, id)
		end
	end
	return if #left > 0 then left else list
end

-- S149c: the named item roll: (item id or nil, the new dry count). Uses the rng twice at most. Audit R01: picked among
-- the ones not got yet (`got`, WorldBoss.namedLeft).
function WorldBoss.rollNamed(
	classId: string?,
	f: number,
	dry: number,
	rng: Rng.Rng,
	got: { string }?
): (string?, number)
	local list = WorldBoss.namedLeft(classId, got)
	if #list == 0 then
		return nil, dry
	end
	if rng:next() < WorldBoss.namedChance(f, dry) then
		return rng:pick(list), 0
	end
	return nil, dry + 1
end

-- Audit lochy R01 P5: the required level of the named items (reward.named.level, their definitions' level:
-- tests/worldboss.spec).
function WorldBoss.namedLevel(): number
	return Data.reward.named.level
end

-- Audit lochy R01 P5 (owner 2026-12-15): what a character of `charLevel` gets for a named item roll `namedId`: the item,
-- or under the items' level the seal (reward.named.seal) turned into one of its class's items from that level.
function WorldBoss.namedDrop(namedId: string, charLevel: number): (string, boolean)
	if charLevel < WorldBoss.namedLevel() then
		return Data.reward.named.seal, true
	end
	return namedId, false
end

-- Audit R01: character.worldBossGot with `id` added (once; a copy).
function WorldBoss.withGot(got: { string }?, id: string): { string }
	local out: { string } = {}
	for _, have in (got or {}) :: { string } do
		if have == id then
			return table.clone(got :: { string })
		end
		table.insert(out, have)
	end
	table.insert(out, id)
	return out
end

-- Audit R01 P2: the colour step of the circle's crowd: "low" up to Data.crowdLow, "near" under players[1] (~10), "ok"
-- from it.
function WorldBoss.crowdLevel(n: number): "low" | "near" | "ok"
	if n >= Data.players[1] then
		return "ok"
	elseif n > Data.crowdLow then
		return "near"
	end
	return "low"
end

-- The one item: the drop level, then the rarity (reward.rarity, S149c: Legendary and Mythic times the factor `f`),
-- then the base (a boss slot: Loot.pickItem with classBias; a Mythic always one the class can wear, Loot.pickUsable,
-- as at the dungeon bosses). nil when no item exists for the level.
function WorldBoss.rollItem(charLevel: number, classId: string?, rng: Rng.Rng, f: number?): Loot.ItemDrop?
	local r = Data.reward
	local ilvl = WorldBoss.itemLevel(charLevel, rng)
	local rarity = rng:weighted(WorldBoss.rarityWeights(f))
	local defId = if rarity == Rarities.MYTHIC
		then Loot.pickUsable(LootTables.bossSlots, ilvl, classId, rng)
		else Loot.pickItem(LootTables.bossSlots, ilvl, r.classBias, classId, rng)
	if not defId then
		return nil
	end
	return Loot.keepDroppable(
		{ defId = defId, ilvl = ilvl, rarity = rarity, forClass = classId },
		LootTables.bossSlots,
		classId,
		rng
	)
end

-- The materials of the reward (reward.materials: chance, then min..max).
function WorldBoss.rollMaterials(rng: Rng.Rng): { Material }
	local out: { Material } = {}
	for _, drop in Data.reward.materials do
		if rng:chance(drop.chance) then
			table.insert(out, { id = drop.id, n = rng:int(drop.min, drop.max) })
		end
	end
	return out
end

-- Arena and client state (C) -------------------------------------------------------------------------------

local function flatDistance(spot: Spot, x: number, z: number): number
	return math.sqrt((x - spot.x) ^ 2 + (z - spot.z) ^ 2)
end

-- Whether a map-relative point is in the fighters' circle (r + fighterReach).
function WorldBoss.inArena(spot: Spot, x: number, z: number): boolean
	return flatDistance(spot, x, z) <= spot.r + Data.fighterReach
end

-- kurhan R07: the middle of the barrow's vestibule, map-relative (Data/WorldBoss.antechamber: r + d from the spot's
-- centre towards the main entrance).
function WorldBoss.antechamberAt(spot: Spot): (number, number)
	local a = Data.antechamber
	local out = spot.r + a.d
	return spot.x + a.dirX * out, spot.z + a.dirZ * out
end

-- S156: whether a map-relative point is in the barrow's vestibule (Data/WorldBoss.antechamber, in front of the opening).
function WorldBoss.inAntechamber(spot: Spot, x: number, z: number): boolean
	local cx, cz = WorldBoss.antechamberAt(spot)
	return math.sqrt((x - cx) ^ 2 + (z - cz) ^ 2) <= Data.antechamber.r
end

-- S149 (C5): whether PvP is off at a map-relative point: pvpSafe, the boss alive and the point in the circle. S156: the
-- vestibule always. Audit lochy R01 P8: `bossAlive` is true also for the linger after the kill (WorldBossService).
function WorldBoss.pvpSafe(spot: Spot, x: number, z: number, bossAlive: boolean): boolean
	if Data.pvpSafe ~= true then
		return false
	end
	return (bossAlive and WorldBoss.inArena(spot, x, z)) or WorldBoss.inAntechamber(spot, x, z)
end

-- Audit lochy R01 P2: the place of everyone with points (1 = the most; ties by key order of a stable sort on points)
-- and how many have points.
function WorldBoss.places<K>(per: { [K]: number }): ({ [K]: number }, number)
	local list: { { key: K, points: number } } = {}
	for key, points in per do
		if points > 0 then
			table.insert(list, { key = key, points = points })
		end
	end
	table.sort(list, function(a, b): boolean
		return a.points > b.points
	end)
	local out: { [K]: number } = {}
	for i, row in list do
		out[row.key] = i
	end
	return out, #list
end

-- The player's own line: points, share of all (0..1), whether the reward is due and why not; audit lochy R01 P2: the
-- place among `fighters` (with points), the factor and the way to the threshold.
function WorldBoss.mineOf(
	points: number,
	total: number,
	ok: boolean,
	reason: Reason?,
	place: number?,
	fighters: number?
): Mine
	local n = fighters or 0
	return {
		points = math.floor(points),
		pct = if total > 0 then math.floor(points / total * 1000 + 0.5) / 1000 else 0,
		ok = ok,
		reason = reason,
		place = if points > 0 then place else nil,
		of = if n > 0 then n else nil,
		f = if points > 0 and n > 0 then math.floor(WorldBoss.factor(points, total, n) * 10 + 0.5) / 10 else nil,
		need = math.floor(WorldBoss.thresholdProgress(points, total) * 100 + 0.5) / 100,
	}
end

-- The public branch of an occurrence (without `mine`).
function WorldBoss.publicOf(occ: Occurrence, live: Live): Public
	local def = WorldBoss.def()
	local spot = WorldBoss.spot()
	return {
		id = occ.id,
		boss = def.id,
		nameKey = def.nameKey,
		map = Data.map,
		x = spot.x,
		z = spot.z,
		r = spot.r,
		phase = live.phase,
		startsAt = occ.startsAt,
		endsAt = occ.endsAt,
		hp = math.clamp(math.floor(live.hp * 100 + 0.5) / 100, 0, 1),
		bossPhase = live.bossPhase,
		level = def.level,
		minLevel = WorldBoss.minLevel(),
		channel = live.channel,
		crowd = math.max(0, math.floor(live.crowd or 0)),
		gather = nil,
		mine = nil,
	}
end

-- The branch outside an occurrence.
function WorldBoss.idleOf(now: number): Idle
	return { next = WorldBoss.next(now) }
end

-- The view (S149b): the map marker, the map card, the HUD panel and the safe-zone note, all from the branch the client
-- holds (`worldBoss`: a Public, an Idle or nil before the first send) -------------------------------------------------

export type MarkerState = "idle" | "warn" | "active" | "slain" | "left"
-- The marker of the world map and the minimap: always at the spot of the boss's map. `at` = Util/Clock seconds of the
-- next start (idle, warn) or of the leave (active); `hp` 0..1 while active.
export type Marker = {
	state: MarkerState,
	map: string,
	x: number,
	z: number,
	r: number,
	at: number?,
	hp: number?,
}

local PHASES: { [string]: MarkerState } = { warn = "warn", active = "active", slain = "slain", left = "left" }

local function isPublic(branch: any): boolean
	return type(branch) == "table" and type(branch.phase) == "string" and PHASES[branch.phase] ~= nil
end

-- The marker of the branch at `now` (Clock seconds): the occurrence's phase, else "idle" with the next start (the
-- branch's `next`, else computed from `now` before the first send).
function WorldBoss.markerOf(branch: any, now: number): Marker
	local spot = WorldBoss.spot()
	local marker: Marker = { state = "idle", map = Data.map, x = spot.x, z = spot.z, r = spot.r, at = nil, hp = nil }
	if isPublic(branch) then
		marker.state = PHASES[branch.phase]
		if marker.state == "warn" then
			marker.at = tonumber(branch.startsAt)
		elseif marker.state == "active" then
			marker.at = tonumber(branch.endsAt)
			marker.hp = math.clamp(tonumber(branch.hp) or 1, 0, 1)
		end
		return marker
	end
	local nextStart = if type(branch) == "table" and type(branch.next) == "table"
		then tonumber(branch.next.startsAt)
		else nil
	marker.at = nextStart or WorldBoss.next(now).startsAt
	return marker
end

-- Whether the marker draws the boss (warning, fight, the linger after it) rather than the quiet barrow.
function WorldBoss.markerLive(marker: Marker): boolean
	return marker.state ~= "idle"
end

export type CardState = "sleeps" | "wakes" | "fights" | "slain" | "left"
export type CardAttack = { id: string, nameKey: string, kind: string } -- kind "avoid" | <mechanic>
-- audit lochy R01 P7: a threat besides the blows (Data/WorldBoss.threats): an icon and three words, details under (i)
export type CardThreat = { id: string, icon: string, art: string, nameKey: string, shortKey: string, infoKey: string }
-- The map card (WorldMap/CreatureCards.worldBoss): the boss, the place, the state with its time, who it is for, the
-- blows worth knowing and the loot (no percentages: the rarities of the one item and the material ids).
export type Card = {
	boss: string,
	nameKey: string,
	placeKey: string,
	map: string,
	x: number,
	z: number,
	level: number,
	minLevel: number,
	players: { number },
	state: CardState,
	at: number?, -- sleeps / wakes: the start; fights: the leave
	hp: number?, -- fights: 0..1
	belowLevel: boolean, -- the viewer is under minLevel
	claimed: boolean, -- the viewer's account has this occurrence's reward already
	attacks: { CardAttack },
	rarities: { number }, -- of the one item, ascending
	materials: { string },
	-- audit R01 P4: his own items the viewer's class may get (Data/WorldBoss.reward.named), the viewer's luck (rewarded
	-- fights without one, certain at `pityAt`) and whether "Join the fight" leads to a fuller server now
	named: { string },
	luck: number,
	pityAt: number,
	gather: number?,
	threats: { CardThreat },
	sealed: boolean, -- audit lochy R01 P5: the viewer is under the items' level (gets the seal)
	namedLevel: number,
}

local CARD_STATES: { [MarkerState]: CardState } =
	{ idle = "sleeps", warn = "wakes", active = "fights", slain = "slain", left = "left" }

function WorldBoss.cardOf(branch: any, viewer: { level: number, now: number, class: string?, pity: number? }): Card
	local def = WorldBoss.def()
	local spot = WorldBoss.spot()
	local marker = WorldBoss.markerOf(branch, viewer.now)
	local attacks: { CardAttack } = {}
	for _, attack in def.attacks do
		local kind = if attack.mechanic then attack.mechanic elseif attack.avoid then "avoid" else nil
		if kind then
			table.insert(attacks, { id = attack.id, nameKey = `boss.{def.id}.attack.{attack.id}`, kind = kind })
		end
	end
	local rarities: { number } = {}
	for rarity, weight in Data.reward.rarity :: { [number]: number } do
		if weight > 0 then
			table.insert(rarities, rarity)
		end
	end
	table.sort(rarities)
	local materials: { string } = {}
	for _, drop in Data.reward.materials do
		table.insert(materials, drop.id)
	end
	local mine = if isPublic(branch) and type(branch.mine) == "table" then branch.mine else nil
	return {
		boss = def.id,
		nameKey = def.nameKey,
		placeKey = spot.nameKey,
		map = Data.map,
		x = spot.x,
		z = spot.z,
		level = def.level,
		minLevel = WorldBoss.minLevel(),
		players = { Data.players[1], Data.players[2] },
		state = CARD_STATES[marker.state],
		at = marker.at,
		hp = marker.hp,
		belowLevel = viewer.level < WorldBoss.minLevel(),
		claimed = mine ~= nil and mine.reason == "claimed",
		attacks = attacks,
		rarities = rarities,
		materials = materials,
		named = WorldBoss.namedOf(viewer.class),
		luck = math.clamp(math.floor(tonumber(viewer.pity) or 0), 0, Data.reward.named.pityAt),
		pityAt = Data.reward.named.pityAt,
		gather = if isPublic(branch) and viewer.level >= WorldBoss.minLevel() then tonumber(branch.gather) else nil,
		threats = WorldBoss.threats(),
		sealed = viewer.level < WorldBoss.namedLevel(),
		namedLevel = WorldBoss.namedLevel(),
	}
end

-- Audit lochy R01 P7: the threats of the card (Data/WorldBoss.threats) with their text keys.
function WorldBoss.threats(): { CardThreat }
	local out: { CardThreat } = {}
	for _, t in Data.threats do
		local key = `worldboss.threat.{t.id}`
		table.insert(out, {
			id = t.id,
			icon = t.icon,
			art = t.art,
			nameKey = `{key}.name`,
			shortKey = `{key}.short`,
			infoKey = `{key}.info`,
		})
	end
	return out
end

-- Audit lochy R01 P1: whether a map-relative point is near enough to the boss for the top boss bar (the dungeon's,
-- state `boss`, set by WorldBossService): the fighters' circle + barReach.
function WorldBoss.barNear(spot: Spot, x: number, z: number): boolean
	return flatDistance(spot, x, z) <= spot.r + Data.fighterReach + Data.barReach
end

-- How the HUD panel shows the branch for a player on `mapId`: "full" on the boss's map from the warning to the end of
-- the marker, "line" (one line: the countdown, then "fights, mm:ss left", with the barrow's name; a tap opens the map at
-- it) on any other map from the first warning to the end of the fight (S149c: the fight too), nil otherwise.
function WorldBoss.panelOf(branch: any, mapId: string?, level: number?): ("full" | "line")?
	if not isPublic(branch) then
		return nil
	end
	if mapId == branch.map then
		return "full"
	end
	-- UI plan phase 2 (owner 2026-10-31, too much on one screen): the line on other maps only from the reward's level
	-- (a character under minLevel sees the panel on the boss's map only)
	if level ~= nil and level < WorldBoss.minLevel() then
		return nil
	end
	return if branch.phase == "warn" or branch.phase == "active" then "line" else nil
end

-- S149c: the text key and the seconds of the compact HUD line: before the start the countdown, during the fight the
-- time left; nil after it.
function WorldBoss.lineOf(branch: any, now: number): (string?, number?)
	if not isPublic(branch) then
		return nil, nil
	end
	if branch.phase == "warn" then
		return "hud.worldboss.line", math.max(0, (tonumber(branch.startsAt) or now) - now)
	elseif branch.phase == "active" then
		return "hud.worldboss.lineActive", math.max(0, (tonumber(branch.endsAt) or now) - now)
	end
	return nil, nil
end

-- S149b (A4): the note of the zone banner at a map-relative point: "worldboss.safeZone" in the fighters' circle of a
-- living boss when PvP is off there (Data/WorldBoss.pvpSafe, S149 C5), else nil.
function WorldBoss.zoneNote(branch: any, mapId: string?, x: number, z: number): string?
	-- S156: the vestibule is safe at every hour
	if mapId == Data.map and WorldBoss.inAntechamber(WorldBoss.spot(), x, z) then
		return "worldboss.safeZone"
	end
	-- audit lochy R01 P8: also while the marker lingers after the kill
	if not isPublic(branch) or (branch.phase ~= "active" and branch.phase ~= "slain") or mapId ~= Data.map then
		return nil
	end
	if not WorldBoss.pvpSafe(WorldBoss.spot(), x, z, true) then
		return nil
	end
	return "worldboss.safeZone"
end

return WorldBoss
