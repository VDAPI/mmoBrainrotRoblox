--!strict
-- Where everything that grows stays low, so no monster and no mount is hidden (owner 2026-12-25, Data/LowCover): inside the
-- hunting grounds of Data/Areas and of the lands (Data/Lands), in the monsters' camps (Data/WorldModels), in the Elite II
-- hideouts, round the guards of the walked passes, where the wild herds roam (Data/WildRoutes) and in the films' places (`hunted`), and along the roads (`at` = hunted or by a road). The generators of the
-- undergrowth (MeadowsGen/Nature, WorldGen/Flora), the crops (FarmBuild) and the client's small decorations
-- (Controllers/DecorController) ask it per plant: plain arithmetic over a short list per map, no terrain, no rays.
-- Coordinates are relative to the map, or to the land when the id is a land's. All of it comes from the data: a moved
-- hunting ground, camp or road takes its low cover along. Pure.

local AreaTypes = require("../Data/Areas/Types")
local Areas = require("../Data/Areas")
local Data = require("../Data/LowCover")
local LandTerrain = require("./LandTerrain")
local Lands = require("../Data/Lands")
local ModelFrame = require("./ModelFrame")
local PassDangers = require("./PassDangers")
local WildRoutes = require("../Data/WildRoutes")
local Wilds = require("../Data/Wilds")
local WorldLayout = require("../Data/WorldLayout")
local WorldModels = require("./WorldModels")

local LowCover = {}

type Zones = {
	rects: { { number } }, -- x1, z1, x2, z2
	circles: { { number } }, -- x, z, r
	strips: { { number } }, -- ax, az, bx, bz, reach
	roads: { { number } },
}

-- The low places of one square: its areas, hideouts, roads and the camps standing on or near it (`offset` its origin in
-- the world, nil: no camps).
function LowCover.zones(
	def: AreaTypes.MapAreas?,
	offset: { x: number, z: number }?,
	places: { rects: { { number } }, circles: { { number } }, strips: { { number } } }?
): Zones
	local out: Zones = { rects = {}, circles = {}, strips = {}, roads = {} }
	local m = Data.AREA
	if def then
		for _, area in def.areas do
			local r = area.rect
			table.insert(out.rects, { r[1] - m, r[2] - m, r[3] + m, r[4] + m })
		end
		local lairs: { AreaTypes.Lair } = def.lairs or {}
		for _, lair in lairs do
			table.insert(out.circles, { lair.x, lair.z, lair.r + m })
		end
		for _, road in def.roads do
			local p = road.points
			for i = 1, #p - 3, 2 do
				table.insert(out.roads, { p[i], p[i + 1], p[i + 2], p[i + 3], road.width / 2 + Data.ROAD })
			end
		end
	end
	if places then
		for _, r in places.rects do
			table.insert(out.rects, r)
		end
		for _, c in places.circles do
			table.insert(out.circles, c)
		end
		for _, s in places.strips do
			table.insert(out.strips, s)
		end
	end
	if offset then
		for _, entry in WorldModels.active(true) do
			local p = entry.placement
			local camp = p.camp
			if not camp then
				continue
			end
			local function circle(bx: number, by: number, r: number)
				local x, z = ModelFrame.point(entry.place, bx, by)
				table.insert(out.circles, { x - offset.x, z - offset.z, r + m })
			end
			if p.clear then
				circle(0, 0, p.clear)
			end
			for _, c in p.clears or ({} :: { { number } }) do
				circle(c[1], c[2], c[3])
			end
			for _, c in camp.plaza do
				circle(c[1], c[2], c[3])
			end
			local elite = camp.elite
			if elite then
				circle(elite.x, elite.y, elite.r)
			end
			circle(camp.gate[1], camp.gate[2], 0)
			circle(camp.door[1], camp.door[2], 0)
		end
	end
	return out
end

local function onStrip(list: { { number } }, x: number, z: number): boolean
	for _, s in list do
		local ax, az, bx, bz, reach = s[1], s[2], s[3], s[4], s[5]
		if
			x < math.min(ax, bx) - reach
			or x > math.max(ax, bx) + reach
			or z < math.min(az, bz) - reach
			or z > math.max(az, bz) + reach
		then
			continue
		end
		local dx, dz = bx - ax, bz - az
		local t = math.clamp(((x - ax) * dx + (z - az) * dz) / math.max(dx * dx + dz * dz, 1e-6), 0, 1)
		local ex, ez = x - ax - dx * t, z - az - dz * t
		if ex * ex + ez * ez <= reach * reach then
			return true
		end
	end
	return false
end

function LowCover.inHunted(zones: Zones, x: number, z: number): boolean
	for _, r in zones.rects do
		if x >= r[1] and x <= r[3] and z >= r[2] and z <= r[4] then
			return true
		end
	end
	for _, c in zones.circles do
		local dx, dz = x - c[1], z - c[2]
		if dx * dx + dz * dz <= c[3] * c[3] then
			return true
		end
	end
	return onStrip(zones.strips, x, z)
end

function LowCover.inZones(zones: Zones, x: number, z: number): boolean
	return LowCover.inHunted(zones, x, z) or onStrip(zones.roads, x, z)
end

-- The circles the wild herds roam in: a map's (map-relative), or those of the land `land` (land-relative).
local function herds(mapId: string, land: Lands.Land?): { { number } }
	local out: { { number } } = {}
	local origin = WorldLayout.offset(mapId)
	local dx = if land and origin then origin.x - land.x else 0
	local dz = if land and origin then origin.z - land.z else 0
	for _, g in Wilds.grounds do
		if g.map ~= mapId or (land and g.land ~= land.id) then
			continue
		end
		local routes: { { points: { { number } } } } = (WildRoutes :: any)[g.id] or {}
		for _, herd in routes do
			local x, z, r = 0, 0, 0
			for _, p in herd.points do
				x += p[1] / #herd.points
				z += p[2] / #herd.points
			end
			for _, p in herd.points do
				r = math.max(r, math.sqrt((p[1] - x) ^ 2 + (p[2] - z) ^ 2))
			end
			table.insert(out, { x + dx, z + dz, r + Wilds.spacing * 2 })
		end
	end
	return out
end

local cache: { [string]: Zones } = {}

local function zonesOf(id: string): Zones
	local cached = cache[id]
	if cached then
		return cached
	end
	local land = Lands.get(id)
	local def: AreaTypes.MapAreas? = Areas.byMap[id]
	local offset: { x: number, z: number }? = if def then WorldLayout.offset(id) else nil
	if land then
		local data = LandTerrain.data(id)
		def = if data then data.areas else nil
		offset = { x = land.x, z = land.z }
	end
	local zones = LowCover.zones(def, offset, Data.PLACES[id])
	if def and not land then
		for _, s in PassDangers.spawners(id, true) do
			table.insert(zones.circles, { s.position.x, s.position.z, s.radius + Data.AREA })
		end
	end
	if def then
		for _, c in herds(if land then land.map else id, land) do
			table.insert(zones.circles, c)
		end
	end
	cache[id] = zones
	return zones
end

-- Whether monsters stand, walk or are filmed at (x, z) of the map or land `id`.
function LowCover.hunted(id: string, x: number, z: number): boolean
	return LowCover.inHunted(zonesOf(id), x, z)
end

-- Whether what grows at (x, z) of the map or land `id` must be low.
function LowCover.at(id: string, x: number, z: number): boolean
	return LowCover.inZones(zonesOf(id), x, z)
end

-- The trunks a tall plant may stand by: `trees` the big trees (their trunks collide). The answer for a plant drawn at
-- (x, z): its place by the nearest free trunk within Data.HUG, each trunk once; nil when there is none.
export type Hug = (x: number, z: number) -> (number?, number?)
function LowCover.trunks(): ((x: number, z: number) -> (), Hug)
	local CELL = 16
	local grid: { [number]: { { x: number, z: number, used: boolean } } } = {}
	local function key(gx: number, gz: number): number
		return gx * 4096 + gz
	end
	local function add(x: number, z: number)
		local k = key(math.floor(x / CELL), math.floor(z / CELL))
		local list = grid[k]
		if not list then
			list = {}
			grid[k] = list
		end
		table.insert(list, { x = x, z = z, used = false })
	end
	local function hug(x: number, z: number): (number?, number?)
		local best, bestD = nil, Data.HUG
		local cx, cz = math.floor(x / CELL), math.floor(z / CELL)
		for gx = cx - 1, cx + 1 do
			for gz = cz - 1, cz + 1 do
				for _, t in grid[key(gx, gz)] or ({} :: { { x: number, z: number, used: boolean } }) do
					local d = math.sqrt((t.x - x) ^ 2 + (t.z - z) ^ 2)
					if d < bestD and not t.used then
						best, bestD = t, d
					end
				end
			end
		end
		if not best then
			return nil, nil
		end
		best.used = true
		local k = Data.HUG_AT / math.max(bestD, 0.01)
		return best.x + (x - best.x) * k, best.z + (z - best.z) * k
	end
	return add, hug
end

-- Leaves out the tall plants of `builds` (a map's, after Logic/KitSeat.prune took a tree off a cliff) whose trunk is gone.
-- `trees`: the big trees that stand. Returns how many went.
function LowCover.dropLoose(id: string, builds: { any }, trees: { any }): number
	local CELL = 8
	local grid: { [number]: { any } } = {}
	for _, t in trees do
		local k = math.floor(t.x / CELL) * 4096 + math.floor(t.z / CELL)
		local list = grid[k]
		if not list then
			list = {}
			grid[k] = list
		end
		table.insert(list, t)
	end
	local function byTrunk(x: number, z: number): boolean
		local gx, gz = math.floor(x / CELL), math.floor(z / CELL)
		for i = gx - 1, gx + 1 do
			for k = gz - 1, gz + 1 do
				for _, t in grid[i * 4096 + k] or ({} :: { any }) do
					if (t.x - x) ^ 2 + (t.z - z) ^ 2 <= (Data.HUG_AT + 1) ^ 2 then
						return true
					end
				end
			end
		end
		return false
	end
	local gone = 0
	for _, b in builds do
		if b.tag ~= "trees" or b.at.rot ~= 0 then
			continue
		end
		for i = #b.bp.kits, 1, -1 do
			local slot = b.bp.kits[i]
			local kind = string.match(slot.key, "^under:(.+)$")
			if not kind or slot.high or not Data.KINDS[kind] then
				continue
			end
			local x, z = b.at.x + slot.p[1], b.at.z + slot.p[3]
			if LowCover.at(id, x, z) and not byTrunk(x, z) then
				b.bp:dropKit(i)
				gone += 1
			end
		end
	end
	return gone
end

-- How the undergrowth `kind` stands in low cover (nil: it is low already).
function LowCover.kind(kind: string): Data.Low?
	return Data.KINDS[kind]
end

-- Presses the kit slot drawn last into its low look: the slot (its model, Util/KitAssets) and the generator's own pieces,
-- both about the slot's foot.
function LowCover.press(bp: any, low: Data.Low)
	local index = #bp.kits
	local slot = bp.kits[index]
	if not slot then
		return
	end
	slot.s *= low.s
	slot.high = low.high
	local up = low.s * low.high
	local foot = slot.p
	for i = #bp.pieces, 1, -1 do
		local piece = bp.pieces[i]
		if piece.k ~= index then
			break
		end
		local p, size, r = piece.p, piece.size, piece.r
		piece.p = {
			foot[1] + (p[1] - foot[1]) * low.s,
			foot[2] + (p[2] - foot[2]) * up,
			foot[3] + (p[3] - foot[3]) * low.s,
		}
		-- a piece standing upright keeps its width; a leaning one shrinks evenly
		local side = if math.abs(r[5]) > 0.999 then low.s else up
		piece.size = { size[1] * side, size[2] * up, size[3] * side }
	end
end

export type Decor = { height: number, lift: number, width: number, blades: number? }

-- A small decoration (DecorController template: `height` of the part, `lift` of its middle) in its low look, nil when it is
-- low already. A thin stalk (`stalk`: reeds, ears) becomes a clump of short blades, a clump gets shorter blades, anything
-- else shrinks towards the ground.
function LowCover.decor(height: number, lift: number, width: number, blades: number?, stalk: boolean): Decor?
	local top = if blades then height else lift + height / 2
	if top <= Data.DECOR then
		return nil
	end
	if blades or stalk then
		return {
			height = 0.7,
			lift = 0.35,
			width = if blades then width else math.max(width, 0.24),
			blades = blades or 3,
		}
	end
	local k = Data.DECOR * 0.85 / top
	return { height = height * k, lift = lift * k, width = width * math.sqrt(k), blades = nil }
end

return LowCover
