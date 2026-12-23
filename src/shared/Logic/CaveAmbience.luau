--!strict
-- What a cave on the engine sounds like at a point (2026-12-23, owner: "niektóre pomieszczenia w jaskiniach miały
-- dziwne przejścia dźwięków"). Data/Ambience says what each room and the tunnels (the map's own mood, the cave's
-- "bed") sound like; this file joins them without edges:
--   * a room's loops come and go over the last studs round its wall (IN, OUT) instead of at one line, and an alcove
--     (a `niche` of Data/CaveShapes) belongs to its room,
--   * the bed never stops: under a room it goes on at UNDER of its volume, so no room starts from silence,
--   * the positional loops (Ambience.points) are authored in plan units and stand where the drawn cave has them
--     (CavePlan.scale, S134h), and a loop never plays both on the spot and all over the room (two copies of one
--     drum or heartbeat out of step). A loop only its own room has plays from the spot, reaching the whole room;
--     one that other rooms have too plays without a place.
-- `entrance`: how deep a point of a region map is in a cave's walk-in passage (Data/CaveTunnels), so that the cave is
-- heard before its portal. Pure.

local Ambience = require("../Data/Ambience")
local CavePlan = require("./CavePlan")
local CaveTerrain = require("./CaveTerrain")
local CaveTunnel = require("./CaveTunnel")
local MapTerrain = require("./MapTerrain")
local SoundMix = require("./SoundMix")

local CaveAmbience = {}

CaveAmbience.IN = 8 -- studs inside a room's wall where the room is whole
CaveAmbience.OUT = 18 -- studs past it where only the bed is left
CaveAmbience.UNDER = 0.5 -- the bed's volume in a room
CaveAmbience.ROCK = 0.3 -- a spot's loop heard from outside its room (through the rock)
CaveAmbience.ENTRANCE = 26 -- studs into a walk-in passage where the outdoors is gone
-- A loop that carries its room: full volume within NEAR of the room's radius, silent past FAR of it.
CaveAmbience.NEAR = 0.45
CaveAmbience.FAR = 2.4

type Ring = { room: number, x: number, z: number, r: number, hx: number?, hz: number?, rot: number }

export type Spot = {
	x: number, -- as drawn, map-relative
	z: number,
	y: number?,
	near: number,
	far: number,
	sound: Ambience.Sound,
	night: boolean?,
	room: number?, -- the room it is heard in (nil: out in a tunnel)
}

type Plan = { rings: { Ring }, spots: { Spot }, rooms: { { SoundMix.Part } }, bed: { SoundMix.Part } }

local plans: { [string]: Plan } = {}

-- Studs from the ring's wall (negative inside).
local function past(ring: Ring, x: number, z: number): number
	local dx, dz = x - ring.x, z - ring.z
	if ring.hx and ring.hz then
		local a = math.rad(ring.rot)
		local c, s = math.cos(a), math.sin(a)
		local ex = math.abs(dx * c - dz * s) - ring.hx
		local ez = math.abs(dx * s + dz * c) - ring.hz
		if ex <= 0 and ez <= 0 then
			return math.max(ex, ez)
		end
		return math.sqrt(math.max(ex, 0) ^ 2 + math.max(ez, 0) ^ 2)
	end
	return math.sqrt(dx * dx + dz * dz) - ring.r
end

-- The room whose wall is nearest and the studs past it.
local function nearest(rings: { Ring }, x: number, z: number): (number?, number)
	local best: number?, at = nil, math.huge
	for _, ring in rings do
		local d = past(ring, x, z)
		if d < at then
			best, at = ring.room, d
		end
	end
	return best, at
end

local function parts(mood: Ambience.Mood?, scale: number, skip: { [string]: boolean }?): { SoundMix.Part }
	local out: { SoundMix.Part } = {}
	local sounds: { Ambience.Sound } = if mood then mood.sounds.day else {}
	for _, sound in sounds do
		if sound.id ~= "" and #out < Ambience.MAX_LOOPS and not (skip and skip[sound.id]) then
			table.insert(out, { id = sound.id, volume = sound.volume * scale })
		end
	end
	return out
end

local function has(list: { SoundMix.Part }, id: string): boolean
	for _, part in list do
		if part.id == id then
			return true
		end
	end
	return false
end

local function planOf(mapId: string): Plan?
	local cached = plans[mapId]
	if cached then
		return cached
	end
	local cave = CaveTerrain.get(mapId)
	if not cave then
		return nil
	end
	local rings: { Ring } = {}
	local alcoves: { Ring } = {}
	for i, r in cave.rooms do
		local rect = r.plan == "rect"
		local ring: Ring = {
			room = i,
			x = r.x,
			z = r.z,
			r = r.r,
			hx = if rect then r.hx else nil,
			hz = if rect then r.hz else nil,
			rot = r.rot,
		}
		-- the niches come after the rooms Data/Ambience counts
		table.insert(if r.role == "niche" and not Ambience.roomMood(mapId, i) then alcoves else rings, ring)
	end
	local rooms = #rings
	for _, ring in alcoves do
		local home = nearest({ table.unpack(rings, 1, rooms) }, ring.x, ring.z)
		if home then
			ring.room = home
			table.insert(rings, ring)
		end
	end

	local bedMood = Ambience.moodOf(mapId, nil)
	local bed = parts(bedMood, 1)
	-- how many rooms (and the bed) play a sound without a place
	local uses: { [string]: number } = {}
	for _, part in bed do
		uses[part.id] = (uses[part.id] or 0) + 1
	end
	for i = 1, rooms do
		for _, part in parts(Ambience.roomMood(mapId, i), 1) do
			uses[part.id] = (uses[part.id] or 0) + 1
		end
	end

	local scale = CavePlan.scale(mapId)
	local spots: { Spot } = {}
	local carried: { [number]: { [string]: boolean } } = {}
	local list: { Ambience.Point } = Ambience.points[mapId] or {}
	for _, p in list do
		local id = p.sound.id
		if id == "" then
			continue
		end
		local x, z = CavePlan.point(mapId, p.x, p.z)
		local room, out = nearest(rings, x, z)
		if out > CaveAmbience.OUT then
			room = nil
		end
		local copies = 0
		for _, other in list do
			copies += if other.sound.id == id then 1 else 0
		end
		local spot: Spot = {
			x = x,
			z = z,
			y = p.y,
			near = p.radius * scale * 0.25,
			far = p.radius * scale,
			sound = p.sound,
			night = p.night,
			room = room,
		}
		if uses[id] then
			local own = room ~= nil and has(parts(Ambience.roomMood(mapId, room), 1), id)
			if not own or uses[id] > 1 or copies > 1 or not room then
				continue -- the rooms play it without a place
			end
			local r = cave.rooms[room].r
			spot.near = math.max(spot.near, r * CaveAmbience.NEAR)
			spot.far = math.max(spot.far, r * CaveAmbience.FAR)
			carried[room] = carried[room] or {}
			carried[room][id] = true
		end
		table.insert(spots, spot)
	end

	local roomParts: { { SoundMix.Part } } = {}
	for i = 1, rooms do
		local mood = Ambience.roomMood(mapId, i)
		local own = parts(mood, 1, carried[i])
		for _, part in parts(bedMood, if mood then CaveAmbience.UNDER else 1) do
			if not has(own, part.id) then
				table.insert(own, part)
			end
		end
		roomParts[i] = own
	end
	local plan: Plan = { rings = rings, spots = spots, rooms = roomParts, bed = bed }
	plans[mapId] = plan
	return plan
end

local function smooth(t: number): number
	local c = math.clamp(t, 0, 1)
	return c * c * (3 - 2 * c)
end

-- How much of each room is heard at (x, z), 0..1, together at most 1 (the rest is the bed's).
function CaveAmbience.weights(mapId: string, x: number, z: number): { [number]: number }
	local out: { [number]: number } = {}
	local plan = planOf(mapId)
	if not plan then
		return out
	end
	for _, ring in plan.rings do
		local w = smooth((CaveAmbience.OUT - past(ring, x, z)) / (CaveAmbience.OUT + CaveAmbience.IN))
		if w > 0 then
			out[ring.room] = math.max(out[ring.room] or 0, w)
		end
	end
	local sum = 0
	for _, w in out do
		sum += w
	end
	if sum > 1 then
		for room, w in out do
			out[room] = w / sum
		end
	end
	return out
end

-- The scenes heard under these weights (SoundMix.blend).
function CaveAmbience.scenes(mapId: string, weights: { [number]: number }): { SoundMix.Scene }
	local plan = planOf(mapId)
	if not plan then
		return {}
	end
	local out: { SoundMix.Scene } = {}
	local rest = 1
	for room, w in weights do
		table.insert(out, { weight = w, parts = plan.rooms[room] })
		rest -= w
	end
	table.insert(out, { weight = math.max(rest, 0), parts = plan.bed })
	return out
end

-- The positional loops of a cave, where the drawn cave has them.
function CaveAmbience.spots(mapId: string): { Spot }
	local plan = planOf(mapId)
	return if plan then plan.spots else {}
end

-- A spot's share of its volume under these weights: whole in its room, muffled by the rock elsewhere.
function CaveAmbience.gate(spot: Spot, weights: { [number]: number }): number
	if not spot.room then
		return 1
	end
	return CaveAmbience.ROCK + (1 - CaveAmbience.ROCK) * math.sqrt(weights[spot.room] or 0)
end

-- Every sound of a cave's rooms and tunnels (loaded on the way in).
function CaveAmbience.ids(mapId: string): { string }
	local out: { string } = {}
	local plan = planOf(mapId)
	if plan then
		local seen: { [string]: boolean } = {}
		for _, list in { plan.bed, table.unpack(plan.rooms) } :: { { SoundMix.Part } } do
			for _, part in list do
				if not seen[part.id] then
					seen[part.id] = true
					table.insert(out, part.id)
				end
			end
		end
	end
	return out
end

local boxes: { [CaveTunnel.Tunnel]: { number } } = {}

-- How deep a point of a region map (map-relative) is in a cave's walk-in passage: 0 at the mouth .. 1 past ENTRANCE
-- studs and in the hall with the portal, and which cave it leads to. Somebody on the rock above is outside.
function CaveAmbience.entrance(mapId: string, x: number, y: number, z: number): (number, string?)
	for _, t in CaveTunnel.onMap(mapId) do
		local box = boxes[t]
		if not box then
			box = CaveTunnel.bounds(t)
			boxes[t] = box
		end
		if x < box[1] or x > box[3] or z < box[2] or z > box[4] or not CaveTunnel.floorOf(t, x, z) then
			continue
		end
		local floor, roof = MapTerrain.tunnelFloor(mapId, x, z)
		if not floor or y > floor + (roof or t.h) + 4 then
			continue
		end
		local _, s = CaveTunnel.distance(t, x, z)
		return smooth(s / CaveAmbience.ENTRANCE), t.cave
	end
	return 0, nil
end

return CaveAmbience
