--!strict
-- Where the open world's landmark models stand (Data/WorldModels): each placement resolved to a world point, a turn
-- (the city convention of Logic/ModelFrame) and, for a model on a walked way, its position along the way. Also the
-- world footprint of a model's collision (tests: off the roads' floors, the gates' clearance) and the clearings the
-- region generators keep free round the models (Logic/PassTerrain.clearings, Logic/MeadowsGen/Nature).
-- R05: a set's placement (the outposts: gate, wagon, stable, board, signpost, campfire) expands into one placement per
-- piece, each with the piece's own geometry (`pieceGeo`) and its own ground under its footprint.
-- Pure; `on` nil = the one world (owner 2026-12-17; false = no placement, kept for the terrain generators' `on`).
-- Requires no terrain module (Logic/PassTerrain requires this one).

local Absorbed = require("../Data/Areas/Absorbed")
local Lands = require("../Data/Lands")
local ModelFrame = require("./ModelFrame")
local Passes = require("../Data/Terrain/Passes")
local TerrainLayers = require("./TerrainLayers")
local WorldLayout = require("../Data/WorldLayout")
local WorldModelsData = require("../Data/WorldModels")
local WorldWays = require("../Data/WorldWays")

local WorldModels = {}

export type Placement = WorldModelsData.Placement
export type Geo = WorldModelsData.Geo
export type Pad = WorldModelsData.Pad
export type Hole = WorldModelsData.Hole
export type Piece = WorldModelsData.Piece
export type Fx = WorldModelsData.Fx
export type Spin = WorldModelsData.Spin
export type Relief = WorldModelsData.Relief

-- A resolved placement: the world point of the model's Blender origin and its turn; on a way also the way position
-- `s` and the direction of travel there.
-- 2026-12-23 `scale`: how many times the art's size the model stands (nil: 1), only noted: ModelFrame's points are studs
-- of the placed model; a point read off the art goes through artPoint / artLocal.
export type Place = ModelFrame.Place & { scale: number?, s: number?, dx: number?, dz: number? }

local function use(on: boolean?): boolean
	return if on == nil then true else on
end

local lines: { [string]: TerrainLayers.Line } = {}
local function wayLine(id: string): TerrainLayers.Line?
	local cached = lines[id]
	if cached then
		return cached
	end
	for _, way in WorldWays do
		if way.id == id then
			local line = TerrainLayers.line(way.pts)
			lines[id] = line
			return line
		end
	end
	return nil
end

-- The way position of { segment, t } (as Data/Terrain/Passes), or of the crossing of the way's pass river.
function WorldModels.wayPosition(id: string, at: { number }?, river: boolean?): number?
	local line = wayLine(id)
	if not line then
		return nil
	end
	if river then
		local shape = Passes[id]
		local r = shape and shape.river
		if not r then
			return nil
		end
		local rl = TerrainLayers.line(r.pts)
		local best, cross = math.huge, 0
		for k = 0, 400 do
			local x, z = TerrainLayers.pointAt(rl, rl.length * k / 400)
			local d, s = TerrainLayers.nearest(line, x, z)
			if d < best then
				best, cross = d, s
			end
		end
		return cross
	end
	if not at then
		return nil
	end
	local n = #line.pts
	local i = math.clamp(math.floor(at[1]), 1, n - 1)
	return line.along[i] + (line.along[i + 1] - line.along[i]) * math.clamp(at[2], 0, 1)
end

-- The turn (city convention) whose front (Blender -Y) looks from (x, z) to (tx, tz).
local function facing(x: number, z: number, tx: number, tz: number): number
	local fx, fz = tx - x, tz - z
	local len = math.max(1e-6, math.sqrt(fx * fx + fz * fz))
	return math.deg(math.atan2(-fx / len, -fz / len)) % 360
end

-- 2026-12-23: a placement's `scale`. One rule: everything WorldModels.active gives (placement, place, geo) and everything
-- made of it here (footprint, camp, fishingSpots, clearings, ...) is in WORLD studs of the placed model, so nobody who
-- reads an entry multiplies anything. Only a number read off the art by hand (the tests' points) goes through
-- artPoint / artLocal. The records of Data/WorldModels themselves stay in the art's studs.
local function times(list: { number }, s: number): { number }
	local out = table.create(#list)
	for i, v in list do
		out[i] = v * s
	end
	return out
end

local LIGHT_RANGE = 60 -- a PointLight's largest range

local function scaledCollide(list: { any }, s: number): { any }
	local out = table.create(#list)
	for i, c in list do
		local copy = table.clone(c)
		for _, key in { "x", "y", "z", "c" } do
			copy[key] = if c[key] then times(c[key], s) else nil
		end
		copy.r = if c.r then c.r * s else nil
		copy.base = if c.base then c.base * s else nil
		out[i] = copy
	end
	return out
end

local function scaledPoints<T>(list: { T }, s: number): { T }
	local out = table.create(#list)
	for i, item in list do
		local copy: any = table.clone(item :: any)
		copy.p = times(copy.p, s)
		copy.range = if copy.range then math.min(LIGHT_RANGE, copy.range * s) else nil
		out[i] = copy
	end
	return out
end

local function scaledBox(box: { min: { number }, max: { number } }, s: number): { min: { number }, max: { number } }
	return { min = times(box.min, s), max = times(box.max, s) }
end

local geoCache: { [Geo]: { [number]: Geo } } = {}

-- The geometry `s` times the art's size (the art's own table at 1).
function WorldModels.scaledGeo(geo: Geo, s: number): Geo
	if s == 1 then
		return geo
	end
	local known = geoCache[geo] or {}
	geoCache[geo] = known
	if known[s] then
		return known[s]
	end
	local out = table.clone(geo)
	out.box = scaledBox(geo.box, s)
	out.collide = scaledCollide(geo.collide, s)
	out.lights = scaledPoints(geo.lights, s)
	out.fx = if geo.fx then scaledPoints(geo.fx, s) else nil
	out.spin = if geo.spin then scaledPoints(geo.spin, s) else nil
	out.origin = if geo.origin then times(geo.origin, s) else nil
	local relief = geo.relief
	if relief then
		local z = table.create(#relief.z)
		for i, h in relief.z do
			z[i] = if type(h) == "number" then h * s else h
		end
		out.relief = { x = relief.x * s, y = relief.y * s, step = relief.step * s, nx = relief.nx, z = z }
	end
	if geo.pieces then
		local pieces: { [string]: Piece } = {}
		for name, piece in geo.pieces do
			local copy = table.clone(piece)
			copy.origin = times(piece.origin, s)
			copy.size = scaledBox(piece.size, s)
			copy.collide = scaledCollide(piece.collide, s)
			copy.lights = scaledPoints(piece.lights, s)
			copy.fx = if piece.fx then scaledPoints(piece.fx, s) else nil
			pieces[name] = copy
		end
		out.pieces = pieces
	end
	out.scale = s
	known[s] = out
	return out
end

local fillCache: { [Placement]: Geo } = {}

-- The geometry a placement stands with: enlarged by its `scale`, its `fill` among the collision.
local function geoOf(p: Placement, art: Geo): Geo
	local s = p.scale or 1
	local geo = WorldModels.scaledGeo(art, s)
	local fill = p.fill
	if not fill then
		return geo
	end
	local cached = fillCache[p]
	if cached then
		return cached
	end
	local out = table.clone(geo)
	out.collide = table.clone(geo.collide)
	for _, c in scaledCollide(fill, s) do
		table.insert(out.collide, c)
	end
	fillCache[p] = out
	return out
end

local function opt(v: number?, s: number): number?
	return if v then v * s else nil
end

local placementCache: { [Placement]: Placement } = {}

-- The placement in world studs, its `scale` spent (nil; the place and the geometry keep it).
function WorldModels.scaledPlacement(p: Placement): Placement
	local s = p.scale or 1
	if s == 1 then
		return p
	end
	local cached = placementCache[p]
	if cached then
		return cached
	end
	local out = table.clone(p)
	out.scale = nil
	local ground = table.clone(p.ground)
	ground.sink = opt(ground.sink, s)
	if ground.samples then
		local samples = {}
		for i, q in ground.samples do
			samples[i] = times(q, s)
		end
		ground.samples = samples
	end
	out.ground = ground
	local pads: { Pad } = {}
	for i, pad in p.pads do
		local copy = table.clone(pad)
		copy.x, copy.y, copy.rIn, copy.rOut, copy.h = pad.x * s, pad.y * s, pad.rIn * s, pad.rOut * s, pad.h * s
		pads[i] = copy
	end
	out.pads = pads
	if p.holes then
		local holes: { Hole } = {}
		for i, hole in p.holes do
			local copy = table.clone(hole)
			copy.x, copy.y, copy.rx, copy.ry = hole.x * s, hole.y * s, hole.rx * s, hole.ry * s
			copy.depth, copy.bank, copy.top = hole.depth * s, opt(hole.bank, s), opt(hole.top, s)
			copy.water = opt(hole.water, s)
			holes[i] = copy
		end
		out.holes = holes
	end
	out.clear, out.walk, out.deck = opt(p.clear, s), opt(p.walk, s), opt(p.deck, s)
	local function circles(list: { { number } }?): { { number } }?
		if not list then
			return nil
		end
		local scaled = {}
		for i, c in list do
			scaled[i] = times(c, s)
		end
		return scaled
	end
	out.clears, out.keep, out.views = circles(p.clears), circles(p.keep), circles(p.views)
	if p.way then
		local way = table.clone(p.way)
		way.anchor = if way.anchor then times(way.anchor, s) else nil
		out.way = way
	end
	local gate = p.gate
	if gate then
		out.gate = { width = gate.width * s, height = gate.height * s, approach = opt(gate.approach, s) }
	end
	if p.pieces then
		local pieces: { WorldModelsData.SetPiece } = {}
		for i, item in p.pieces do
			local copy = table.clone(item)
			copy.at = times(item.at, s)
			copy.sink = opt(item.sink, s)
			pieces[i] = copy
		end
		out.pieces = pieces
	end
	local fishing = p.fishing
	if fishing then
		local spots = {}
		for i, spot in fishing.spots do
			spots[i] = times(spot, s)
		end
		out.fishing = { kind = fishing.kind, deck = fishing.deck * s, spots = spots, hole = opt(fishing.hole, s) }
	end
	local camp = p.camp
	if camp then
		local copy = table.clone(camp)
		copy.plaza = {}
		for i, q in camp.plaza do
			copy.plaza[i] = times(q, s)
		end
		copy.gate, copy.door = times(camp.gate, s), times(camp.door, s)
		copy.upper = if camp.upper then times(camp.upper, s) else nil
		local elite = camp.elite
		if elite then
			copy.elite =
				{ x = elite.x * s, y = elite.y * s, r = elite.r * s, variant = elite.variant, kind = elite.kind }
		end
		out.camp = copy
	end
	placementCache[p] = out
	return out
end

-- The world point (x, z) of the point (bx, by) read off the ART of a placed model (its own, unenlarged studs).
function WorldModels.artPoint(place: Place, bx: number, by: number): (number, number)
	local s = place.scale or 1
	return ModelFrame.point(place, bx * s, by * s)
end

-- The art's point (bx, by) of the world point (x, z).
function WorldModels.artLocal(place: Place, x: number, z: number): (number, number)
	local s = place.scale or 1
	local bx, by = ModelFrame.toLocal(place, x, z)
	return bx / s, by / s
end

-- The placement (as Data/WorldModels writes it) in the world, nil when the layout has no open world (or the placement names an unknown way/map).
function WorldModels.resolve(p: Placement, on: boolean?): Place?
	if not use(on) then
		return nil
	end
	local host = p.dresses
	if host then
		-- 2026-12-24: a place's dressing: in that place's frame, at the pieces' own size
		for _, other: Placement in WorldModelsData.placements :: any do
			if other.id == host and not other.dresses then
				local place = WorldModels.resolve(other, true)
				return if place then { x = place.x, z = place.z, y = 0, rot = place.rot } else nil
			end
		end
		return nil
	end
	local way = p.way
	if way then
		local line = wayLine(way.id)
		local s = WorldModels.wayPosition(way.id, way.at, way.river)
		if not line or not s then
			return nil
		end
		local x, z, dx, dz = TerrainLayers.pointAt(line, s)
		-- the model's +Y along the way: sin rot = dx, cos rot = dz (ModelFrame.point of (0, 1))
		local rot = math.deg(math.atan2(dx, dz)) % 360
		local place: Place = { x = x, z = z, y = 0, rot = rot, scale = p.scale, s = s, dx = dx, dz = dz }
		local anchor = way.anchor
		if anchor then
			-- move the origin so the Blender point `anchor` stands on the way point
			local ax, az = WorldModels.artPoint(place, anchor[1], anchor[2])
			place.x, place.z = x - (ax - x), z - (az - z)
		end
		return place
	end
	local x, z
	if p.at then
		local offset = WorldLayout.offset(p.map)
		if not offset then
			return nil
		end
		x, z = offset.x + p.at.x, offset.z + p.at.z
	elseif p.world then
		x, z = p.world.x, p.world.z
	else
		return nil
	end
	local target = p.faceTo
	local rot = if target then facing(x, z, target[1], target[2]) else (p.rot or 0)
	return { x = x, z = z, y = 0, rot = rot, scale = p.scale }
end

local pieceCache: { [string]: Geo } = {}

-- The geometry of one piece of a set's model (nil when the model has no such piece): the set's template, box and
-- colours, the piece's collision, lights and effects (in the piece's frame) and the meshes it keeps; `scale` times its size.
function WorldModels.pieceGeo(model: string, name: string, scale: number?): Geo?
	local key = `{model}/{name}/{scale or 1}`
	local cached = pieceCache[key]
	if cached then
		return cached
	end
	local art = WorldModelsData.geo[model]
	local geo = if art then WorldModels.scaledGeo(art, scale or 1) else nil
	local piece = geo and geo.pieces and geo.pieces[name]
	if not geo or not piece then
		return nil
	end
	local out: Geo = {
		model = geo.model,
		box = geo.box,
		tris = geo.tris,
		colors = geo.colors,
		transparent = geo.transparent,
		shadowless = geo.shadowless,
		collide = piece.collide,
		lights = piece.lights,
		fx = piece.fx,
		piece = piece.mesh,
		origin = piece.origin,
		yaw = piece.yaw,
		scale = geo.scale,
	}
	pieceCache[key] = out
	return out
end

-- 2026-12-26: a piece in the colours of its land (Data/WorldModels `looks`): of the meshes it keeps, those whose name ends
-- with one of the look's names.
local lookCache: { [string]: Geo } = {}
local function inLook(geo: Geo, look: string?): Geo
	local data = look and WorldModelsData.looks[look]
	local prefix = geo.piece
	if not data or not prefix or geo.model == data.model then
		return geo
	end
	local key = `{look}/{geo.model}/{prefix}/{geo.scale or 1}`
	local cached = lookCache[key]
	if cached then
		return cached
	end
	local out = table.clone(geo)
	local colors = {}
	for name, color in geo.colors do
		if string.sub(name, 1, #prefix) == prefix then
			colors[name] = data.colors[string.sub(name, #prefix + 1)] or color
		end
	end
	out.colors = colors
	lookCache[key] = out
	return out
end

-- The ground samples of a piece: its footprint's corners and middle (Blender, the piece's frame).
local function footprintSamples(piece: Piece): { { number } }
	local lo, hi = piece.size.min, piece.size.max
	return {
		{ (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2 },
		{ lo[1], lo[2] },
		{ hi[1], lo[2] },
		{ hi[1], hi[2] },
		{ lo[1], hi[2] },
	}
end

-- The pieces of a set's placement, each as its own placement with its place (the gate at the placement itself, unless
-- the placement is `gateless`).
local function expand(p: Placement, gate: Place, geo: Geo): { { placement: Placement, place: Place, geo: Geo } }
	local out = {}
	local pieces = geo.pieces
	if not pieces then
		return out
	end
	local list: { WorldModelsData.SetPiece } = {}
	if not p.gateless then
		table.insert(list, { piece = "brama", at = { 0, 0 }, yaw = 0 })
	end
	local extra: { WorldModelsData.SetPiece } = p.pieces or {}
	for _, item in extra do
		table.insert(list, item)
	end
	for _, item in list do
		local piece = pieces[item.piece]
		local pgeo = WorldModels.pieceGeo(p.model, item.piece, gate.scale)
		if not piece or not pgeo then
			continue
		end
		local x, z = ModelFrame.point(gate, item.at[1], item.at[2])
		local place: Place = { x = x, z = z, y = 0, rot = (gate.rot + item.yaw) % 360, scale = gate.scale }
		local lo, hi = piece.size.min, piece.size.max
		local reach = math.sqrt(math.max(lo[1] ^ 2, hi[1] ^ 2) + math.max(lo[2] ^ 2, hi[2] ^ 2))
		local isGate = item.piece == "brama"
		local placement: Placement = {
			id = `{p.id}_{item.piece}`,
			model = p.model,
			map = p.map,
			role = p.role,
			at = nil,
			ground = { samples = footprintSamples(piece), sink = item.sink or p.ground.sink },
			-- (a set's pads are in its gate's frame; of a stop with one piece only in that piece's)
			pads = if isGate or (p.gateless and #extra == 1) then p.pads else {},
			-- (a place's dressing keeps nothing off: it stands where the generators put nothing anyway)
			clear = if p.dresses then nil else math.ceil(reach) + 2,
			persistent = p.persistent,
			gate = if isGate then p.gate else nil,
			outpost = p.outpost,
			piece = item.piece,
			fieldWatch = p.fieldWatch,
			land = p.land,
			prepared = p.prepared,
			wall = item.wall,
			dresses = p.dresses,
		}
		table.insert(out, { placement = placement, place = place, geo = inLook(pgeo, p.look) })
		-- the land's own piece over it: the same frame, the same ground; nothing keeps off it but its own solids
		local look = p.look and WorldModelsData.looks[p.look]
		local over = look and WorldModels.pieceGeo(look.model, `{p.look}_{item.piece}`, gate.scale)
		if look and over then
			local worn = table.clone(placement)
			worn.id = `{p.id}_{p.look}_{item.piece}`
			worn.model = look.model
			worn.piece = `{p.look}_{item.piece}`
			worn.over = placement.id
			worn.pads, worn.clear, worn.gate, worn.wall = {}, nil, nil, nil
			table.insert(out, { placement = worn, place = place, geo = over })
		end
	end
	return out
end

-- 2026-12-24: the pieces dressing the place `id` (role "dressing"), as WorldModels.active gives them.
function WorldModels.dressing(id: string): { { placement: Placement, place: Place, geo: Geo } }
	local out = {}
	for _, entry in WorldModels.active(true) do
		if entry.placement.dresses == id then
			table.insert(out, entry)
		end
	end
	return out
end

-- Every placement under the layout (none with the prototype off), with its resolved place; a set's placement as its
-- pieces' placements. All of an entry is in world studs (an enlarged placement: scaledPlacement, scaledGeo).
function WorldModels.active(on: boolean?): { { placement: Placement, place: Place, geo: Geo } }
	local out = {}
	if not use(on) then
		return out
	end
	for _, data in WorldModelsData.placements do
		local place = WorldModels.resolve(data, true)
		local art = WorldModelsData.geo[data.model]
		if place and art then
			local p, geo = WorldModels.scaledPlacement(data), geoOf(data, art)
			if geo.pieces then
				for _, entry in expand(p, place, geo) do
					table.insert(out, entry)
				end
			else
				table.insert(out, { placement = p, place = place, geo = geo })
			end
		end
	end
	return out
end

-- R05: the outpost's wagon as its set places it (map-relative x, z and the city turn of its front: the horses), nil
-- when no set's placement has the outpost's wagon. Data/Outposts keeps the same spot (tests/worldmodels.spec).
function WorldModels.outpostWagon(outpostId: string): (number?, number?, number?)
	for _, entry in WorldModels.active(true) do
		local p = entry.placement
		if p.outpost == outpostId and p.piece == "woz" then
			local offset = WorldLayout.offset(p.map)
			if not offset then
				return nil, nil, nil
			end
			return entry.place.x - offset.x, entry.place.z - offset.z, entry.place.rot
		end
	end
	return nil, nil, nil
end

-- R05: the generator's Build names on `mapId` that the imported models stand for (`present(model)`: the model is in
-- the place); the server's shell and the client's detail leave them out. 2026-12-23: `landId` the Builds of that land of
-- the map (Logic/LandGen) instead of its square's: the two have names in common (a "WolfDen" each).
function WorldModels.replacedBuilds(mapId: string, present: (string) -> boolean, landId: string?): { [string]: boolean }
	local out: { [string]: boolean } = {}
	for _, p in WorldModelsData.placements do
		if p.map == mapId and p.land == landId and p.replacesBuilds and present(p.model) then
			for _, name in p.replacesBuilds do
				out[name] = true
			end
		end
	end
	return out
end

-- R06: the field watch site's model (Data/FieldWatch id), its pieces as WorldModels.active gives them (empty when no
-- placement stands for the site).
function WorldModels.fieldWatch(siteId: string): { { placement: Placement, place: Place, geo: Geo } }
	local out = {}
	for _, entry in WorldModels.active(true) do
		if entry.placement.fieldWatch == siteId then
			table.insert(out, entry)
		end
	end
	return out
end

-- 2026-12-23: an elite's place in a camp (Data/WorldModels camp.elite), map-relative: the middle of its free circle.
export type CampElite = {
	placement: string,
	area: string,
	kind: string,
	variant: "elite" | "elite2",
	x: number,
	z: number,
	r: number,
}

local eliteCache: { [string]: { CampElite } } = {}

-- The elites' places on `mapId`, in the placements' order.
function WorldModels.elites(mapId: string): { CampElite }
	local cached = eliteCache[mapId]
	if cached then
		return cached
	end
	local out: { CampElite } = {}
	local offset = WorldLayout.offset(mapId)
	for _, entry in WorldModels.active(true) do
		local p = entry.placement
		local camp = p.camp
		local elite = camp and camp.elite
		if offset and p.map == mapId and camp and elite then
			local x, z = ModelFrame.point(entry.place, elite.x, elite.y)
			table.insert(out, {
				placement = p.id,
				area = camp.area,
				kind = elite.kind or camp.kind,
				variant = elite.variant,
				x = x - offset.x,
				z = z - offset.z,
				r = elite.r,
			})
		end
	end
	eliteCache[mapId] = out
	return out
end

WorldModels.HIDEOUT_R = 26 -- a hideout's largest radius (Data/Areas/Types Lair)

-- The hideout record `lair` with the circle of the place `e` (WorldModels.hideout).
function WorldModels.hideoutIn(e: CampElite, lair: any): any
	local out = table.clone(lair)
	out.place = e.placement
	out.x, out.z = math.floor(e.x + 0.5), math.floor(e.z + 0.5)
	out.r = math.min(WorldModels.HIDEOUT_R, math.floor(e.r))
	return out
end

-- 2026-12-23: the Elite II hideout `lair` (a Data/Areas `lairs` record without x, z, r) standing in the place of the camp
-- `placementId` (its camp.elite, variant "elite2"): the record with that circle and `place` = the camp, for which
-- Logic/WorldGen/Lairs builds no dressing (the model is its dressing). `landId` (2026-12-25): the place stands on that
-- land of the map, the record comes back land-relative (Data/Lands/<land> `lairs`).
function WorldModels.hideout(mapId: string, placementId: string, lair: any, landId: string?): any
	for _, e in WorldModels.elites(mapId) do
		if e.placement == placementId and e.variant == "elite2" then
			local out = WorldModels.hideoutIn(e, lair)
			local land, offset = if landId then Lands.get(landId) else nil, WorldLayout.offset(mapId)
			if land and offset then
				out.x += offset.x - land.x
				out.z += offset.z - land.z
			end
			return out
		end
	end
	error(`no elite2 place in {placementId} on {mapId}`)
end

-- R08: a monster camp as its hunting ground sees it: the placement and, map-relative, its plazas { x, z, r } (the
-- camp group stands in the first), its gate and the point before the gate where the way in starts.
export type Camp = {
	entry: { placement: Placement, place: Place, geo: Geo },
	area: string,
	kind: string,
	plazas: { { number } },
	gate: { number },
	door: { number },
	upper: { x: number, y: number, z: number, r: number, kind: string }?, -- the second group's place on an upper floor (Camp.upper)
}

local campCache: { [string]: { Camp } } = {}

-- R08: the monster camps standing for the hunting ground `areaId` (Data/Areas id), in the placements' order. 2026-12-25:
-- more than one on a ground that took in a neighbour (Data/Areas/Absorbed): the first is its main seat, those in an
-- absorbed place come after it.
function WorldModels.camps(areaId: string): { Camp }
	local cached = campCache[areaId]
	if cached then
		return cached
	end
	local found: { Camp } = {}
	local seats: { Camp } = {}
	for _, entry in WorldModels.active(true) do
		local p = entry.placement
		local c = p.camp
		local offset = WorldLayout.offset(p.map)
		if c and c.area == areaId and offset then
			local function rel(bx: number, by: number): { number }
				local x, z = ModelFrame.point(entry.place, bx, by)
				return { x - offset.x, z - offset.z }
			end
			local plazas = {}
			for _, q in c.plaza do
				local pt = rel(q[1], q[2])
				table.insert(plazas, { pt[1], pt[2], q[3] })
			end
			local up = c.upper
			local level = p.ground.y
			local upper = nil
			if up and level then
				local pt = rel(up[1], up[2])
				upper = {
					x = pt[1],
					y = level - ((offset :: any).y or 0) + up[4],
					z = pt[2],
					r = up[3],
					kind = c.upperKind or c.kind,
				}
			end
			local first = plazas[1]
			table.insert(if Absorbed.at(p.map, first[1], first[2]) then seats else found, {
				entry = entry,
				area = c.area,
				kind = c.kind,
				plazas = plazas,
				gate = rel(c.gate[1], c.gate[2]),
				door = rel(c.door[1], c.door[2]),
				upper = upper,
			})
		end
	end
	for _, camp in seats do
		table.insert(found, camp)
	end
	campCache[areaId] = found
	return found
end

-- The main camp of a hunting ground, nil when none stands there.
function WorldModels.camp(areaId: string): Camp?
	return WorldModels.camps(areaId)[1]
end

-- R09: a model's own fishing spot (Data/WorldModels `fishing`), map-relative: where the angler stands (x, z) at the
-- deck's height y, the turn of its buoys (Logic/FishingSpots face: degrees, 0 = +Z) and the placement.
-- R10 `hole`: an ice hole's middle (map-relative x, z) and radius when the spot fishes through one (the buoys float in
-- it: Services/GatherService).
export type DeckSpot = {
	kind: string,
	x: number,
	z: number,
	y: number,
	face: number,
	id: string,
	model: string,
	hole: { x: number, z: number, r: number }?,
}

local deckCache: { [string]: { DeckSpot } } = {}

-- R09: the fishing spots on the models' decks standing on `mapId` (empty with the open world off).
function WorldModels.fishingSpots(mapId: string, on: boolean?): { DeckSpot }
	local key = `{mapId}:{use(on)}`
	local cached = deckCache[key]
	if cached then
		return cached
	end
	local out: { DeckSpot } = {}
	local offset = WorldLayout.offset(mapId)
	for _, entry in WorldModels.active(on) do
		local p = entry.placement
		local fishing = p.fishing
		local level = p.ground.y
		if not fishing or not offset or p.map ~= mapId or level == nil then
			continue
		end
		for _, s in fishing.spots do
			local x, z = ModelFrame.point(entry.place, s[1], s[2])
			local ax, az = ModelFrame.point(entry.place, s[1] + s[3], s[2] + s[4])
			table.insert(out, {
				kind = fishing.kind,
				x = x - offset.x,
				z = z - offset.z,
				y = level - ((offset :: any).y or 0) + fishing.deck,
				face = math.deg(math.atan2(ax - x, az - z)),
				id = p.id,
				model = p.model,
				hole = if fishing.hole then { x = ax - offset.x, z = az - offset.z, r = fishing.hole } else nil,
			})
		end
	end
	deckCache[key] = out
	return out
end

-- R09: the deck spot at the map point (x, z) (a node placed there by the generators), nil when none stands there.
function WorldModels.deckSpotAt(mapId: string, x: number, z: number): DeckSpot?
	for _, s in WorldModels.fishingSpots(mapId) do
		if math.abs(s.x - x) < 0.5 and math.abs(s.z - z) < 0.5 then
			return s
		end
	end
	return nil
end

-- R09: the clearings { x, z, r } (map-relative) of the monster camps (role "camp") standing on `mapId`'s square:
-- the generators' own homes of the hunting grounds (Logic/FrostpeakGen/Homes) keep off them.
local campClearCache: { [string]: { { number } } } = {}

-- The clearings of one placement, map-relative: the circle `clear` round its origin, or its `clears`.
local function clearingsOf(p: Placement, place: Place, offset: { x: number, z: number }): { { number } }
	if p.clears then
		local out = {}
		for _, c in p.clears do
			local x, z = ModelFrame.point(place, c[1], c[2])
			table.insert(out, { x - offset.x, z - offset.z, c[3] })
		end
		return out
	end
	return if p.clear then { { place.x - offset.x, place.z - offset.z, p.clear } } else {}
end

-- 2026-12-25: the circles { x, z, r } (map-relative) no generated tree of `mapId`'s square stands in: the views of its
-- models (their `views`).
function WorldModels.views(mapId: string): { { number } }
	local out: { { number } } = {}
	local offset = WorldLayout.offset(mapId)
	if not offset then
		return out
	end
	for _, entry in WorldModels.active() do
		local p = entry.placement
		if p.map == mapId and not p.land then
			for _, c in p.views or {} :: { { number } } do
				local x, z = ModelFrame.point(entry.place, c[1], c[2])
				table.insert(out, { x - offset.x, z - offset.z, c[3] })
			end
		end
	end
	return out
end

-- 2026-12-23: the circles { x, z, r } (map-relative) round the solid things of the placement `id` (its `keep`), for its
-- map's `avoid` list (Data/Areas).
function WorldModels.keepOff(id: string): { { x: number, z: number, r: number } }
	local out = {}
	for _, data: Placement in WorldModelsData.placements :: any do
		local place = if data.id == id then WorldModels.resolve(data, true) else nil
		local offset = WorldLayout.offset(data.map)
		if place and offset then
			local circles: { { number } } = WorldModels.scaledPlacement(data).keep or {}
			for _, c in circles do
				local x, z = ModelFrame.point(place, c[1], c[2])
				table.insert(out, { x = x - offset.x, z = z - offset.z, r = c[3] })
			end
		end
	end
	return out
end

function WorldModels.campClearings(mapId: string): { { number } }
	local cached = campClearCache[mapId]
	if cached then
		return cached
	end
	local keep: { { number } } = {}
	local offset = WorldLayout.offset(mapId)
	for _, entry in WorldModels.active() do
		local p = entry.placement
		if offset and p.role == "camp" and p.map == mapId and not p.land then
			for _, c in clearingsOf(p, entry.place, offset) do
				table.insert(keep, c)
			end
		end
	end
	campClearCache[mapId] = keep
	return keep
end

-- R09: how deep under the base the hole takes the ground at the Blender point (bx, by): its `depth` inside, easing
-- (smoothstep) to 0 over the outer `edge` part of its radius, 0 outside.
function WorldModels.holeDepth(hole: Hole, bx: number, by: number): number
	local dx, dy = (bx - hole.x) / hole.rx, (by - hole.y) / hole.ry
	local q = if hole.rect then math.max(math.abs(dx), math.abs(dy)) else math.sqrt(dx * dx + dy * dy)
	if q >= 1 then
		return 0
	end
	local bank = hole.bank
	if bank then
		return hole.depth * math.clamp((hole.x + hole.rx - bx) / bank, 0, 1)
	end
	local edge = hole.edge or 0
	if edge <= 0 or q <= 1 - edge then
		return hole.depth
	end
	local t = (1 - q) / edge
	return hole.depth * t * t * (3 - 2 * t)
end

-- 2026-12-23 (audit): how high a pad fills the column `r` studs from its middle, over a model at `base` (`old` the
-- column's fill before). Roblox draws the ground TerrainLayers.LIFT over a column's fill, so the pad fills LIFT under
-- the ground it stands for: before, every pad stood 2 studs too high and buried the floors, kerbs and steps on it.
function WorldModels.padFill(pad: Pad, r: number, base: number, old: number): number
	local target = base + pad.h - TerrainLayers.LIFT
	if pad.over and old > target then
		return old
	end
	return target + (old - target) * TerrainLayers.smoothstep((r - pad.rIn) / math.max(pad.rOut - pad.rIn, 1e-3))
end

-- 2026-12-24: a placement's pads as they are drawn: before the model's relief, then those `over` it.
function WorldModels.padsOf(p: Placement, over: boolean): { Pad }
	local out = {}
	for _, pad in p.pads do
		if (pad.over == true) == over then
			table.insert(out, pad)
		end
	end
	return out
end

-- The highest fill a hole leaves in the column at the Blender point (bx, by) (LIFT under its floor), nil outside it.
function WorldModels.holeFill(hole: Hole, bx: number, by: number, base: number): number?
	local depth = WorldModels.holeDepth(hole, bx, by)
	return if depth > 0 then base - depth - TerrainLayers.LIFT else nil
end

-- The height (Blender z) the ground is drawn at under the model's own ground mesh at the Blender point (bx, by): the
-- relief's grid between its four points, RELIEF_UNDER below the mesh (the art's grass shows, not the terrain's); nil
-- where the model has no ground of its own.
WorldModels.RELIEF_UNDER = 0.35
function WorldModels.reliefHeight(relief: Relief, bx: number, by: number): number?
	local fx, fy = (bx - relief.x) / relief.step, (by - relief.y) / relief.step
	local i, j = math.floor(fx), math.floor(fy)
	local nx = relief.nx
	if i < 0 or j < 0 or i > nx - 2 or (j + 2) * nx > #relief.z then
		return nil
	end
	local tx, ty = fx - i, fy - j
	local at = j * nx + i + 1
	local a, b, c, d = relief.z[at], relief.z[at + 1], relief.z[at + nx], relief.z[at + nx + 1]
	if type(a) ~= "number" or type(b) ~= "number" or type(c) ~= "number" or type(d) ~= "number" then
		return nil
	end
	return (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty - WorldModels.RELIEF_UNDER
end

-- The Blender point (bx, by) of the world point (x, z) of a placed model.
function WorldModels.toLocal(place: Place, x: number, z: number): (number, number)
	return ModelFrame.toLocal(place, x, z)
end

-- The world point (x, z) of the Blender point (bx, by) of a placed model.
function WorldModels.point(place: Place, bx: number, by: number): (number, number)
	return ModelFrame.point(place, bx, by)
end

-- The world outline (x, z points) of every collision piece of a placed model, with its height range over the base
-- (Blender z). Boxes and ramps: 4 corners (turned by their yaw about their centre), cylinders: 12 points round.
function WorldModels.footprint(geo: Geo, place: Place): { { pts: { { number } }, z: { number } } }
	local out = {}
	for _, c in geo.collide do
		local pts: { { number } } = {}
		local zr: { number }
		if c.kind == "cyl" then
			for k = 0, 11 do
				local a = k * math.pi / 6
				local x, z = ModelFrame.point(place, c.c[1] + math.cos(a) * c.r, c.c[2] + math.sin(a) * c.r)
				table.insert(pts, { x, z })
			end
			zr = { c.z[1], c.z[2] }
		else
			local x0, x1, y0, y1 = c.x[1], c.x[2], math.min(c.y[1], c.y[2]), math.max(c.y[1], c.y[2])
			local cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
			local yaw = math.rad(c.yaw or 0)
			local cs, sn = math.cos(yaw), math.sin(yaw)
			for _, corner in { { x0, y0 }, { x1, y0 }, { x1, y1 }, { x0, y1 } } do
				-- Blender yaw: counter-clockwise from above about the box's centre
				local ux, uy = corner[1] - cx, corner[2] - cy
				local bx, by = cx + ux * cs - uy * sn, cy + ux * sn + uy * cs
				local x, z = ModelFrame.point(place, bx, by)
				table.insert(pts, { x, z })
			end
			zr = if c.kind == "ramp"
				then { c.base, math.max(c.z[1], c.z[2]) }
				else { math.min(c.z[1], c.z[2]), math.max(c.z[1], c.z[2]) }
		end
		table.insert(out, { pts = pts, z = zr })
	end
	return out
end

-- Clearings { x, z, r } (map-relative) round the models standing on `mapId`'s square (not on its lands): the region
-- generators keep trees, rocks and props off them. Empty with the prototype off.
function WorldModels.clearings(mapId: string, on: boolean?): { { number } }
	local out: { { number } } = {}
	local offset = WorldLayout.offset(mapId)
	if not offset then
		return out
	end
	for _, entry in WorldModels.active(on) do
		local p = entry.placement
		-- R06: a model on a land (the field watch) stands outside its map's square: the land's own generator
		if p.map == mapId and not p.land then
			for _, c in clearingsOf(p, entry.place, offset) do
				table.insert(out, c)
			end
		end
	end
	return out
end

-- 2026-12-26: the circles { x, z, r } (map-relative) where the active models of `mapId`'s square raise the ground (their
-- `pads`): nothing that floats on the map's own water belongs there, it would lie buried.
function WorldModels.raised(mapId: string): { { number } }
	local out: { { number } } = {}
	local offset = WorldLayout.offset(mapId)
	if not offset then
		return out
	end
	for _, entry in WorldModels.active() do
		local p = entry.placement
		if p.map == mapId and not p.land then
			for _, pad in p.pads or {} :: { Pad } do
				local x, z = ModelFrame.point(entry.place, pad.x, pad.y)
				table.insert(out, { x - offset.x, z - offset.z, pad.rOut })
			end
		end
	end
	return out
end

-- 2026-12-25: the same of the models standing on a land (Data/Lands), relative to the land.
function WorldModels.landClearings(landId: string, on: boolean?): { { number } }
	local out: { { number } } = {}
	local origin = Lands.get(landId)
	if origin then
		for _, entry in WorldModels.active(on) do
			if entry.placement.land == landId then
				for _, c in clearingsOf(entry.placement, entry.place, origin) do
					table.insert(out, c)
				end
			end
		end
	end
	return out
end

-- 2026-12-25: `WorldModels.views` of the models on a land, land-relative.
function WorldModels.landViews(landId: string): { { number } }
	local out: { { number } } = {}
	local origin = Lands.get(landId)
	if origin then
		for _, entry in WorldModels.active() do
			if entry.placement.land == landId then
				for _, c in entry.placement.views or {} :: { { number } } do
					local x, z = ModelFrame.point(entry.place, c[1], c[2])
					table.insert(out, { x - origin.x, z - origin.z, c[3] })
				end
			end
		end
	end
	return out
end

return WorldModels
