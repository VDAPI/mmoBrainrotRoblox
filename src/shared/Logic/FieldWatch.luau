--!strict
-- The watch over the fields (Data/FieldWatch; docs/zespol/swiat/PLAN.md §14): the rules the server (FieldWatchService)
-- and the clients (FieldWatchController) share, pure, so both agree with nothing sent:
--   guards   every guard of every site: its NPC id (Data/Npcs builds the figures), its post or patrol
--   patrol   where a patrolling guard is at a time: one closed loop walked at RULES.patrolSpeed with a pause at each
--            point, its phase from the guard's id; the server time (Workspace:GetServerTimeNow) makes every client
--            see the same guard in the same place, the server reads the same answer when it needs the guard
--   belt     the farmland belt (every crop strip of Logic/Farmland, the city's and the lands', grown by a pad)
--   sleep    a site wakes for a player near its watch point and sleeps past sleepRadius
--   drive    whether the guards send a monster in the belt home (its leash return): never a boss, one going home or
--            dead, one whose home lies in the belt, or one a player is fighting (the fight and its kill stay theirs)

local FieldWatchData = require("../Data/FieldWatch")
local Farmland = require("./Farmland")
local Lands = require("../Data/Lands")
local WorldLayout = require("../Data/WorldLayout")

local FieldWatch = {}

export type Site = FieldWatchData.Site
export type Patrol = FieldWatchData.Patrol
type Point = FieldWatchData.Point

export type Guard = {
	id: string, -- Data/Npcs id
	site: string,
	kind: "post" | "patrol",
	x: number, -- world: the post, or the patrol's first point (where the server stands the figure)
	z: number,
	facing: number,
	patrol: Patrol?,
	phase: number, -- seconds the guard's loop is ahead of the others' (from its id)
}

FieldWatch.RULES = FieldWatchData.RULES
FieldWatch.SITES = FieldWatchData.SITES

-- The guards' Locale name (Data/Npcs nameKey) and their nameplate icon.
FieldWatch.NAME_KEY = "npc.fieldwatch.name"
-- Shouts of the alarm (fieldwatch.shout.1..N).
FieldWatch.SHOUTS = 4

local function hash(s: string): number
	local h = 5381
	for i = 1, #s do
		h = (h * 33 + string.byte(s, i)) % 2147483647
	end
	return h
end

-- A map's world offset (the city stands at the origin).
function FieldWatch.offset(mapId: string): (number, number)
	local o = (WorldLayout.PROTO_OFFSETS :: any)[mapId]
	if o then
		return o.x, o.z
	end
	return 0, 0
end

local function legs(patrol: Patrol): ({ number }, number)
	local out = {}
	local total = 0
	local pts = patrol.points
	for i = 1, #pts do
		local a, b = pts[i], pts[i % #pts + 1]
		local d = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
		out[i] = d
		total += d
	end
	return out, total
end

-- Seconds one round of the loop takes at `speed` (walks and pauses).
function FieldWatch.cycle(patrol: Patrol, speed: number): number
	local _, length = legs(patrol)
	local rest = 0
	for _, p in patrol.pauses do
		rest += p
	end
	return length / speed + rest
end

local guards: { Guard } = {}
local byId: { [string]: Guard } = {}
local bySite: { [string]: { Guard } } = {}
for _, site in FieldWatchData.SITES do
	local list: { Guard } = {}
	for i, post in site.posts do
		table.insert(list, {
			id = `watch_{site.id}_{i}`,
			site = site.id,
			kind = "post",
			x = post.x,
			z = post.z,
			facing = post.facing,
			phase = 0,
		})
	end
	for i, patrol in site.patrols do
		local id = `watch_{site.id}_p{i}`
		local first = patrol.points[1]
		local cycle = FieldWatch.cycle(patrol, FieldWatchData.RULES.patrolSpeed)
		table.insert(list, {
			id = id,
			site = site.id,
			kind = "patrol",
			x = first[1],
			z = first[2],
			facing = patrol.looks[1] or 0,
			patrol = patrol,
			phase = (hash(id) % 1000) / 1000 * cycle,
		})
	end
	bySite[site.id] = list
	for _, g in list do
		table.insert(guards, g)
		byId[g.id] = g
	end
end

-- Every guard of every site (posts first, per site in Data order).
function FieldWatch.guards(): { Guard }
	return guards
end

function FieldWatch.guard(id: string): Guard?
	return byId[id]
end

function FieldWatch.guardsOf(siteId: string): { Guard }
	return bySite[siteId] or {}
end

function FieldWatch.site(id: string): Site?
	for _, site in FieldWatchData.SITES do
		if site.id == id then
			return site
		end
	end
	return nil
end

-- The sites with a Map Stone place on `mapId`.
function FieldWatch.stoneSites(mapId: string): { Site }
	local out = {}
	for _, site in FieldWatchData.SITES do
		if site.map == mapId and site.stone then
			table.insert(out, site)
		end
	end
	return out
end

local function angleLerp(a: number, b: number, t: number): number
	local d = (b - a + 180) % 360 - 180
	return (a + d * t) % 360
end

-- Where a patrol stands `t` seconds into its loop (any t; it wraps): world x, z, the facing (degrees, Data/Npcs
-- convention) and whether it walks. At a pause it turns from the way it came to the point's look over the first second.
function FieldWatch.patrolAt(patrol: Patrol, speed: number, t: number): (number, number, number, boolean)
	local lengths = legs(patrol)
	local cycle = FieldWatch.cycle(patrol, speed)
	local pts = patrol.points
	local s = if cycle > 0 then t % cycle else 0
	for i = 1, #pts do
		local a, b = pts[i], pts[i % #pts + 1]
		local pause = patrol.pauses[i] or 0
		local inFacing = FieldWatch.heading(pts[(i - 2) % #pts + 1], a)
		local outFacing = FieldWatch.heading(a, b)
		if s < pause then
			local look = patrol.looks[i] or outFacing
			local turn = math.min(1, s)
			-- the last second of the pause it turns to the way on
			local back = math.clamp(s - (pause - 1), 0, 1)
			return a[1], a[2], angleLerp(angleLerp(inFacing, look, turn), outFacing, back), false
		end
		s -= pause
		local walk = lengths[i] / speed
		if s < walk then
			local k = if walk > 0 then s / walk else 1
			return a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k, outFacing, true
		end
		s -= walk
	end
	local first = pts[1]
	return first[1], first[2], patrol.looks[1] or 0, false
end

-- The facing (degrees, Data/Npcs convention: 0 north, 90 west) of the way from `a` to `b`.
function FieldWatch.heading(a: Point, b: Point): number
	local dx, dz = b[1] - a[1], b[2] - a[2]
	if dx == 0 and dz == 0 then
		return 0
	end
	return math.deg(math.atan2(-dx, -dz)) % 360
end

-- Where a guard stands at server time `now` (world x, z, facing, walking).
function FieldWatch.guardAt(g: Guard, now: number): (number, number, number, boolean)
	local patrol = g.patrol
	if not patrol then
		return g.x, g.z, g.facing, false
	end
	return FieldWatch.patrolAt(patrol, FieldWatchData.RULES.patrolSpeed, now + g.phase)
end

-- The farmland belt ---------------------------------------------------------------------------------------------

local CELL = 32
type WorldStrip = Farmland.Strip
local beltGrid: { [number]: { WorldStrip } }? = nil
local beltStrips: { WorldStrip } = {}

local function grid(): { [number]: { WorldStrip } }
	local g = beltGrid
	if g then
		return g
	end
	local built: { [number]: { WorldStrip } } = {}
	local pad = FieldWatchData.RULES.beltPad
	local function add(s: WorldStrip)
		table.insert(beltStrips, s)
		local r = math.sqrt(s.l * s.l + s.w * s.w) / 2 + pad
		for gx = math.floor((s.x - r) / CELL), math.floor((s.x + r) / CELL) do
			for gz = math.floor((s.z - r) / CELL), math.floor((s.z + r) / CELL) do
				local k = gx * 65536 + gz
				local list = built[k]
				if not list then
					list = {}
					built[k] = list
				end
				table.insert(list, s)
			end
		end
	end
	for _, s in Farmland.strips("city") do
		add(s)
	end
	for _, land in Lands.list do
		for _, s in Farmland.strips(land.id) do
			local w = table.clone(s)
			w.x += land.x
			w.z += land.z
			add(w)
		end
	end
	beltGrid = built
	return built
end

-- Every crop strip of the belt in world studs (the city's and the lands').
function FieldWatch.beltStrips(): { WorldStrip }
	grid()
	return beltStrips
end

-- Whether the world point lies in the farmland belt: on a crop strip grown by RULES.beltPad (or by `pad`).
function FieldWatch.inBelt(x: number, z: number, pad: number?): boolean
	local p = pad or FieldWatchData.RULES.beltPad
	local list = grid()[math.floor(x / CELL) * 65536 + math.floor(z / CELL)]
	if not list then
		return false
	end
	for _, s in list do
		if Farmland.onStrip(s, x, z, p) then
			return true
		end
	end
	return false
end

-- The nearest distance (flat studs, capped at `cap`) from the world point to a crop strip's edge (0 on a strip).
function FieldWatch.beltDistance(x: number, z: number, cap: number): number
	local best = cap
	for _, s in FieldWatch.beltStrips() do
		if math.abs(s.x - x) < cap + s.l and math.abs(s.z - z) < cap + s.l then
			local dx, dz = x - s.x, z - s.z
			local u = math.abs(dx * s.ux + dz * s.uz) - s.l / 2
			local v = math.abs(-dx * s.uz + dz * s.ux) - s.w / 2
			local d = math.sqrt(math.max(u, 0) ^ 2 + math.max(v, 0) ^ 2)
			if d < best then
				best = d
			end
		end
	end
	return best
end

-- Sleep -----------------------------------------------------------------------------------------------------------

-- Whether a site is awake with the nearest player `nearest` flat studs from its watch point (nil = no player).
function FieldWatch.awake(nearest: number?, wasAwake: boolean): boolean
	if nearest == nil then
		return false
	end
	local rules = FieldWatchData.RULES
	return nearest <= (if wasAwake then rules.sleepRadius else rules.wakeRadius)
end

-- Driving monsters out ----------------------------------------------------------------------------------------------

export type Intruder = {
	inBelt: boolean, -- the monster stands in the belt
	homeInBelt: boolean, -- its home (leash centre) lies in the belt: it lives there, leave it be
	guardDistance: number, -- flat studs to the nearest guard of an awake site
	sinceHit: number, -- seconds since a player last hit it
	boss: boolean,
	state: string, -- Monster state ("idle" | "chase" | "cast" | "return" | "dead")
}

-- Whether the guards send the monster home now.
function FieldWatch.drives(m: Intruder): boolean
	local rules = FieldWatchData.RULES
	if not m.inBelt or m.homeInBelt or m.boss then
		return false
	end
	if m.state == "return" or m.state == "dead" then
		return false
	end
	if m.guardDistance > rules.driveRange then
		return false
	end
	return m.sinceHit >= rules.playerGrace
end

-- Whether a site sounds the alarm at `now` (seconds) after its last at `last` (nil = never).
function FieldWatch.alarmDue(last: number?, now: number): boolean
	return last == nil or now - last >= FieldWatchData.RULES.alarmCooldown
end

-- The alarm's shout: the Locale key of the `n`th alarm of a site (they take turns).
function FieldWatch.shoutKey(n: number): string
	return `fieldwatch.shout.{(n - 1) % FieldWatch.SHOUTS + 1}`
end

-- Map-relative position of a world point on `mapId` (Data/Npcs keeps map-relative positions).
function FieldWatch.toMap(mapId: string, x: number, z: number): (number, number)
	local ox, oz = FieldWatch.offset(mapId)
	return x - ox, z - oz
end

return FieldWatch
