--!strict
-- Party finder board (S134f, DESIGN §17): "looking for a party for a boss / an Elite II / the Invasion / a hunting
-- ground" with a Join button, one board per server. A listing is never free text (moderation): the target, a level
-- band and the wanted classes. The band comes from the data (`bandFor`); the leader may only narrow it (`clampBand`),
-- never widen it below a boss's entry level. Pure: PartyFinderService (server) and the board (UI/Screens/PartyFinder)
-- call the same `canPost` / `canJoin`.
-- Audit 2026-12-15 (owner: "akceptuję wszystko"): the world boss is a kind while it runs; an Elite II target carries
-- its hideout's name; the board spans every server (`encode` / `decode` of a listing for the shared store, `visible`
-- puts this server's listings first); `quick` is the one-click target ("Looking for a party here"); `members` shows
-- the party's classes; `matches` decides the chat line of a new listing.

local BossScaling = require("./BossScaling")
local Areas = require("../Data/Areas")
local Bosses = require("../Data/Bosses")
local Classes = require("../Data/Classes")
local Config = require("../Config")
local LevelLock = require("./LevelLock")
local Maps = require("../Data/Maps")
local Spawns = require("../Data/Spawns")

local PartyFinder = {}

export type Kind = "boss" | "elite2" | "invasion" | "worldboss" | "ground"

-- Where "Guide" leads (map-relative, like NavTarget).
export type Place = { map: string, x: number, z: number }

export type Listing = {
	id: number,
	leaderId: number,
	leaderName: string,
	leaderClass: string,
	leaderLevel: number,
	kind: Kind,
	target: string,
	nameKey: string,
	level: number, -- the target's level (a boss, an Elite II, the event; a ground: its lowest level)
	minLevel: number,
	maxLevel: number,
	want: { string }, -- class ids; empty = any class
	size: number, -- the party now (1 = the leader alone)
	createdAt: number,
	expiresAt: number,
	at: Place?,
	members: { string }?, -- class ids of the party now, the leader first (audit 2026-12-15)
	manual: boolean?, -- the leader accepts each join (a request instead of a join)
	auto: boolean?, -- renews itself until the party is full
	far: boolean?, -- on another server ("Join" moves the player there)
}

-- A target the board offers (static ones from the data; the Invasion comes from the running event).
export type Target = { kind: Kind, id: string, nameKey: string, level: number, top: number, at: Place? }

-- What canPost needs about the server and the leader.
export type PostState = { listings: { Listing }, maxListings: number }
export type Poster = {
	id: number,
	level: number,
	inParty: boolean,
	isLeader: boolean,
	partySize: number,
	minLevel: number,
	maxLevel: number,
}
export type Joiner = { id: number, level: number, class: string, inParty: boolean }

local CFG = Config.PartyFinder

PartyFinder.KINDS = table.freeze({ "boss", "elite2", "invasion", "worldboss", "ground" } :: { Kind })
-- The kinds a leader picks in the form (the events are offered only while they run).
PartyFinder.STATIC = table.freeze({ "ground", "boss", "elite2" } :: { Kind })
-- The board's filter chips: the two events share one ("event").
PartyFinder.FILTERS = table.freeze({ "all", "boss", "elite2", "event", "ground" })

-- The filter chip of a kind.
function PartyFinder.group(kind: Kind): string
	return if kind == "invasion" or kind == "worldboss" then "event" else kind
end

local function clampLevel(level: number): number
	return math.clamp(math.floor(level), 1, Config.MaxLevel)
end

-- The level band of a target: boss = from the entry level (BossScaling.requiredLevel) to the
-- highest level its gate lets in (LevelLock.maxLevel: the range of the dungeon window); Elite II =
-- level - eliteBelow .. + eliteAbove; ground = lowest - groundBelow .. highest (`top`) + groundAbove; Invasion =
-- level +- invasionBand; world boss = its reward's lowest level (`level`) .. `top`.
function PartyFinder.bandFor(kind: Kind, level: number, top: number?): (number, number)
	local lo, hi
	if kind == "boss" then
		lo, hi = BossScaling.requiredLevel(level), LevelLock.maxLevel(level)
	elseif kind == "elite2" then
		lo, hi = level - CFG.eliteBelow, level + CFG.eliteAbove
	elseif kind == "ground" then
		lo, hi = level - CFG.groundBelow, (top or level) + CFG.groundAbove
	elseif kind == "worldboss" then
		lo, hi = level, top or Config.MaxLevel -- from the reward's lowest level up
	else
		lo, hi = level - CFG.invasionBand, level + CFG.invasionBand
	end
	return clampLevel(lo), clampLevel(hi)
end

-- The leader's wish narrowed into the base band (never wider; min <= max).
function PartyFinder.clampBand(baseMin: number, baseMax: number, wantMin: number?, wantMax: number?): (number, number)
	local lo = math.clamp(math.floor(wantMin or baseMin), baseMin, baseMax)
	local hi = math.clamp(math.floor(wantMax or baseMax), lo, baseMax)
	return lo, hi
end

-- Wanted classes: known class ids, each once, at most CFG.maxWant (nil = a bad list).
function PartyFinder.validWant(want: any): { string }?
	if type(want) ~= "table" then
		return nil
	end
	local out: { string } = {}
	local count = 0
	for _, id in want do
		count += 1
		if count > CFG.maxWant or type(id) ~= "string" or Classes.get(id) == nil or table.find(out, id) then
			return nil
		end
		table.insert(out, id)
	end
	return out
end

-- Static targets ---------------------------------------------------------------------------------------------

local catalog: { [string]: { Target } } = {}

local function build(kind: Kind): { Target }
	local list: { Target } = {}
	if kind == "boss" then
		for _, def in Bosses.list do
			local at: Place? = nil
			for _, map in Maps.byId do
				local e = map.dungeonEntrance
				if map.dungeonRegion == def.region and e then
					at = { map = map.id, x = e.x, z = e.z }
				end
			end
			table.insert(
				list,
				{ kind = kind, id = def.region, nameKey = def.nameKey, level = def.level, top = def.level, at = at }
			)
		end
	elseif kind == "ground" then
		for mapId, data in Areas.byMap do
			for _, area in data.areas do
				local spot = area.arrive or area.landmark
				local x = if spot then spot.x else (area.rect[1] + area.rect[3]) / 2
				local z = if spot then spot.z else (area.rect[2] + area.rect[4]) / 2
				table.insert(list, {
					kind = kind,
					id = `{mapId}:{area.id}`,
					nameKey = area.nameKey,
					level = area.lv[1],
					top = area.lv[2],
					at = { map = mapId, x = x, z = z },
				})
			end
		end
	elseif kind == "elite2" then
		for mapId, spawners in Spawns.byMap do
			local map = Maps.get(mapId)
			for _, spawner in spawners do
				if spawner.variant == "elite2" and map then
					-- audit 2026-12-15: the hideout's own name (two hideouts of one region looked the same)
					local lair = if spawner.lair then Areas.lairById(spawner.lair) else nil
					table.insert(list, {
						kind = kind,
						id = `{mapId}:{spawner.id}`,
						nameKey = if lair then lair.nameKey else map.nameKey,
						level = spawner.level.max,
						top = spawner.level.max,
						at = { map = mapId, x = spawner.position.x, z = spawner.position.z },
					})
				end
			end
		end
	end
	table.sort(list, function(a, b)
		if a.level ~= b.level then
			return a.level < b.level
		end
		return a.id < b.id
	end)
	return list
end

-- Targets of a kind sorted by level (the Invasion and the world boss have none here: they are the running events).
function PartyFinder.targets(kind: Kind): { Target }
	local list = catalog[kind]
	if not list then
		list = if kind == "invasion" or kind == "worldboss" then {} else build(kind)
		catalog[kind] = list
	end
	return list
end

function PartyFinder.target(kind: Kind, id: string): Target?
	for _, target in PartyFinder.targets(kind) do
		if target.id == id then
			return target
		end
	end
	return nil
end

-- The target of `kind` closest to the level (the board's default pick).
function PartyFinder.nearest(kind: Kind, level: number): Target?
	local best: Target? = nil
	local bestGap = math.huge
	for _, target in PartyFinder.targets(kind) do
		local lo, hi = PartyFinder.bandFor(kind, target.level, target.top)
		local gap = if level < lo then lo - level elseif level > hi then level - hi else 0
		if gap < bestGap then
			best, bestGap = target, gap
		end
	end
	return best
end

-- Rules ------------------------------------------------------------------------------------------------------

function PartyFinder.canPost(state: PostState, leader: Poster): (boolean, string?)
	if leader.inParty and not leader.isLeader then
		return false, "finder.error.notLeader"
	end
	if leader.partySize >= CFG.maxMembers then
		return false, "finder.error.full"
	end
	local others = 0
	for _, listing in state.listings do
		if listing.leaderId ~= leader.id then
			others += 1
		end
	end
	if others >= state.maxListings then
		return false, "finder.error.limit"
	end
	if leader.level < leader.minLevel or leader.level > leader.maxLevel then
		return false, "finder.error.level"
	end
	return true, nil
end

function PartyFinder.canJoin(listing: Listing, joiner: Joiner, now: number): (boolean, string?)
	if now >= listing.expiresAt then
		return false, "finder.error.expired"
	end
	if joiner.id == listing.leaderId then
		return false, "finder.error.own"
	end
	if joiner.inParty then
		return false, "finder.error.inParty"
	end
	if joiner.level < listing.minLevel or joiner.level > listing.maxLevel then
		return false, "finder.error.level"
	end
	if listing.size >= CFG.maxMembers then
		return false, "finder.error.full"
	end
	if #listing.want > 0 and not table.find(listing.want, joiner.class) then
		return false, "finder.error.class"
	end
	return true, nil
end

-- Puts `listing` on the board; the leader's older listing goes (one per leader).
function PartyFinder.post(listings: { Listing }, listing: Listing): { Listing }
	local out = {}
	for _, other in listings do
		if other.leaderId ~= listing.leaderId then
			table.insert(out, other)
		end
	end
	table.insert(out, listing)
	return out
end

-- What the viewer sees: no expired listings; this server's first (audit 2026-12-15), then the ones his level fits,
-- then the newest; at most `limit` (nil: all). The others stay (greyed out with canJoin's reason on the board).
function PartyFinder.visible(listings: { Listing }, viewerLevel: number, now: number, limit: number?): { Listing }
	local out = {}
	for _, listing in listings do
		if now < listing.expiresAt then
			table.insert(out, listing)
		end
	end
	local function fits(listing: Listing): boolean
		return viewerLevel >= listing.minLevel and viewerLevel <= listing.maxLevel
	end
	table.sort(out, function(a, b)
		local na, nb = a.far == true, b.far == true
		if na ~= nb then
			return nb
		end
		local fa, fb = fits(a), fits(b)
		if fa ~= fb then
			return fa
		end
		if a.createdAt ~= b.createdAt then
			return a.createdAt > b.createdAt
		end
		return a.id > b.id
	end)
	if limit then
		while #out > limit do
			table.remove(out)
		end
	end
	return out
end

-- Drops expired listings and those whose leader no longer leads a party that may be joined (`alive`).
function PartyFinder.prune(listings: { Listing }, now: number, alive: (listing: Listing) -> boolean): { Listing }
	local out = {}
	for _, listing in listings do
		if now < listing.expiresAt and listing.size < CFG.maxMembers and alive(listing) then
			table.insert(out, listing)
		end
	end
	return out
end

-- Audit 2026-12-15 ------------------------------------------------------------------------------------------

-- The running world boss (the state branch `worldBoss`, Logic/WorldBoss.Public) as a target while it warns or fights.
function PartyFinder.worldBossTarget(branch: any): Target?
	if type(branch) ~= "table" or type(branch.id) ~= "string" or type(branch.nameKey) ~= "string" then
		return nil
	end
	if branch.phase ~= "warn" and branch.phase ~= "active" then
		return nil
	end
	local minLevel = tonumber(branch.minLevel) or 1
	local at: Place? = nil
	if type(branch.map) == "string" and type(branch.x) == "number" and type(branch.z) == "number" then
		at = { map = branch.map, x = branch.x, z = branch.z }
	end
	return {
		kind = "worldboss",
		id = branch.id,
		nameKey = branch.nameKey,
		level = minLevel,
		top = Config.MaxLevel,
		at = at,
	}
end

-- The one-click target ("Looking for a party here"): the hunting ground the player stands in (`areaId` on `mapId`),
-- else the hideout or boss nearest the level whose band fits, else the nearest hunting ground.
function PartyFinder.quick(mapId: string?, areaId: string?, level: number): Target?
	if mapId and areaId then
		local here = PartyFinder.target("ground", `{mapId}:{areaId}`)
		if here then
			return here
		end
	end
	local boss = PartyFinder.nearest("boss", level)
	if boss then
		local lo, hi = PartyFinder.bandFor("boss", boss.level, boss.top)
		if level >= lo and level <= hi then
			return boss
		end
	end
	return PartyFinder.nearest("ground", level)
end

-- A kind's targets in groups by map (the form's list "by region"), each group in level order, the groups by their
-- lowest level.
function PartyFinder.byMap(kind: Kind): { { map: string, targets: { Target } } }
	local groups: { { map: string, targets: { Target } } } = {}
	local index: { [string]: number } = {}
	for _, target in PartyFinder.targets(kind) do
		local map = if target.at then target.at.map else ""
		local at = index[map]
		if not at then
			table.insert(groups, { map = map, targets = {} })
			at = #groups
			index[map] = at
		end
		table.insert(groups[at].targets, target)
	end
	return groups
end

-- Whether a new listing is worth the chat line for this viewer: not his own, he is solo, his level fits and his class
-- is wanted (or any is).
function PartyFinder.matches(listing: Listing, viewer: Joiner): boolean
	if viewer.inParty or viewer.id == listing.leaderId then
		return false
	end
	if viewer.level < listing.minLevel or viewer.level > listing.maxLevel then
		return false
	end
	return #listing.want == 0 or table.find(listing.want, viewer.class) ~= nil
end

-- The short text key of a greyed-out "Join" (the whole reason stays under (i)).
function PartyFinder.shortKey(reason: string?, listing: Listing, viewerLevel: number): string
	if reason == "finder.error.level" then
		return if viewerLevel < listing.minLevel then "finder.short.low" else "finder.short.high"
	elseif reason == "finder.error.full" then
		return "finder.short.full"
	elseif reason == "finder.error.class" then
		return "finder.short.class"
	elseif reason == "finder.error.own" then
		return "finder.short.own"
	elseif reason == "finder.error.inParty" then
		return "finder.short.inParty"
	end
	return "finder.join"
end

-- The shared store (every server) -------------------------------------------------------------------------------

local MAX_NAME = 40
local MAX_KEY = 80

local function str(value: any, max: number): string?
	return if type(value) == "string" and #value > 0 and #value <= max then value else nil
end

local function int(value: any): number?
	return if type(value) == "number" and value == value and math.abs(value) < 2 ^ 53 then math.floor(value) else nil
end

local function classList(value: any, max: number): { string }?
	if type(value) ~= "table" then
		return nil
	end
	local out: { string } = {}
	for i, id in value do
		if type(i) ~= "number" or i > max or type(id) ~= "string" or Classes.get(id) == nil then
			return nil
		end
		table.insert(out, id)
	end
	return out
end

-- A listing as stored for the other servers (short keys; the id is this server's own).
function PartyFinder.encode(listing: Listing): { [string]: any }
	local at = listing.at
	return {
		i = listing.id,
		u = listing.leaderId,
		n = listing.leaderName,
		c = listing.leaderClass,
		lv = listing.leaderLevel,
		k = listing.kind,
		t = listing.target,
		nk = listing.nameKey,
		l = listing.level,
		lo = listing.minLevel,
		hi = listing.maxLevel,
		w = listing.want,
		s = listing.size,
		m = listing.members or {},
		ca = listing.createdAt,
		ex = listing.expiresAt,
		at = if at then { at.map, at.x, at.z } :: { any } else nil,
		mn = listing.manual == true,
	}
end

-- A stored listing back (nil when anything is off); `far` is set, the id is the stored server's.
function PartyFinder.decode(raw: any): Listing?
	if type(raw) ~= "table" then
		return nil
	end
	local kind = raw.k
	if not table.find(PartyFinder.KINDS, kind) then
		return nil
	end
	local id, leaderId, leaderLevel, level = int(raw.i), int(raw.u), int(raw.lv), int(raw.l)
	local lo, hi, size, createdAt, expiresAt = int(raw.lo), int(raw.hi), int(raw.s), int(raw.ca), int(raw.ex)
	local name, class, target, nameKey =
		str(raw.n, MAX_NAME), str(raw.c, MAX_NAME), str(raw.t, MAX_KEY), str(raw.nk, MAX_KEY)
	local want, members = classList(raw.w, CFG.maxWant), classList(raw.m, CFG.maxMembers)
	if
		not (id and leaderId and leaderLevel and level and lo and hi and size and createdAt and expiresAt)
		or not (name and class and target and nameKey and want and members)
		or Classes.get(class) == nil
		or lo > hi
	then
		return nil
	end
	local at: Place? = nil
	local rawAt = raw.at
	if
		type(rawAt) == "table"
		and str(rawAt[1], MAX_KEY)
		and type(rawAt[2]) == "number"
		and type(rawAt[3]) == "number"
	then
		at = { map = rawAt[1], x = rawAt[2], z = rawAt[3] }
	end
	return {
		id = id,
		leaderId = leaderId,
		leaderName = name,
		leaderClass = class,
		leaderLevel = leaderLevel,
		kind = kind,
		target = target,
		nameKey = nameKey,
		level = level,
		minLevel = clampLevel(lo),
		maxLevel = clampLevel(hi),
		want = want,
		size = math.clamp(size, 1, CFG.maxMembers),
		members = members,
		createdAt = createdAt,
		expiresAt = expiresAt,
		at = at,
		manual = raw.mn == true,
		far = true,
	}
end

return PartyFinder
