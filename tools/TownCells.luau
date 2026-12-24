--!strict
-- 2026-12-23 (miasto-plynnosc): what the city of Vaelthorn puts on a client around a point, with every Blender model
-- imported: base parts, model meshes, their triangles, shadow casters, invisible collision parts and lights. From the
-- same pure generators the game builds from (TownGen, Data/Town, Logic/KitPick, Logic/KitCollision, tools/PerfCells) and
-- the meshes measured in the accepted GLB files (tools/kit/town_model_costs.json, tools/kit/model_costs.py). Used by
-- tools/town_perf.luau (the table) and tests/townperf.spec.luau (the budgets).
--
-- Nothing here is measured in the game: triangles are the models' full detail (Roblox draws fewer far away), and the
-- library packs without a GLB in the repository (common_*, grass_*, a few old city_*) count as one mesh with no
-- triangles, listed in `unknown`.

local fs = require("@lune/fs")
local serde = require("@lune/serde")

local Config = require("../src/shared/Config")
local GraphicsLevel = require("../src/shared/Logic/GraphicsLevel")
local KitCollision = require("../src/shared/Logic/KitCollision")
local KitPick = require("../src/shared/Logic/KitPick")
local KitShadow = require("../src/shared/Logic/KitShadow")
local ModelFrame = require("../src/shared/Logic/ModelFrame")
local PerfCells = require("./PerfCells")
local Town = require("../src/shared/Data/Town")
local TownModels = require("../src/shared/Logic/TownModels")

local TownCells = {}

type Mesh = { any } -- name, triangles, longest side
type Cost = { h: number, w: number, meshes: { Mesh } }

local COSTS: { [string]: Cost } = serde.decode("json", fs.readFile("tools/kit/town_model_costs.json")) :: any

-- The eight points of the report, map studs (Data/Town).
local function modelAt(id: string): (number, number)
	for _, m in Town.models do
		if m.id == id then
			return m.x, m.z
		end
	end
	error(`no town model {id}`)
end
local city: any = Town.city
local squareX, squareZ = modelAt("plac")
TownCells.POINTS = {
	{ id = "start", name = "start gracza", x = city.spawn.x, z = city.spawn.z },
	{ id = "rynek", name = "środek Rynku", x = city.fountain[1], z = city.fountain[2] },
	{ id = "targ", name = "targ", x = 0, z = 0 },
	{ id = "plac", name = "Plac Czterech Ścieżek", x = squareX, z = squareZ },
	{ id = "cmentarz", name = "cmentarz", x = 0, z = 0 },
	{ id = "ogrody", name = "górne miasto, ogrody", x = 0, z = 0 },
	{ id = "brama", name = "brama wschodnia", x = city.gates[1].arrive[1], z = city.gates[1].arrive[2] },
	{ id = "zagroda", name = "zagroda", x = city.outside.farms[1].x, z = city.outside.farms[1].z },
} :: { { id: string, name: string, x: number, z: number } }

-- One thing of the city: where it stands, on which level it is built and what it costs.
export type Item = {
	what: string,
	x: number, -- its own point (the server's levels stream part by part)
	z: number,
	bx: number, -- its Build's centre and reach (the client's levels: TownDetailController)
	bz: number,
	reach: number,
	lod: string, -- shell / detail / near / fine / far, "always" = a model streamed to every player
	slot: string?, -- its kit slot's key (GraphicsLevel.keepSlot)
	parts: number, -- every BasePart, the invisible ones too
	meshes: number, -- the drawn meshes of its kit model
	tris: number,
	shadows: number,
	collide: number, -- colliding parts
	invisible: number,
	lights: number,
	unknown: number, -- 1 = a model without a measured GLB
	model: string?,
}

export type Sum = {
	parts: number,
	meshes: number,
	tris: number,
	shadows: number,
	collide: number,
	invisible: number,
	lights: number,
	unknown: number,
	kinds: number, -- different meshes (the same mesh many times draws in one batch)
}

local FIELDS = { "parts", "meshes", "tris", "shadows", "collide", "invisible", "lights", "unknown" }

local function hidden(name: string, prefixes: { string }): boolean
	for _, p in prefixes do
		if string.sub(name, 1, #p) == p then
			return true
		end
	end
	return false
end

-- (drawn meshes, triangles, shadow casters, markers, meshes that collide when the model does) of a model placed at `scale`. `kit` = a Data/Kit slot's model
-- (under Config.Kit.shadowMin none of it casts).
local function modelCost(
	name: string,
	scale: number,
	hide: { string },
	kit: boolean
): (number, number, number, number, number)
	local cost = COSTS[name]
	local meshes, tris, shadows, markers, solid = 0, 0, 0, 0, 0
	local small = kit and math.max(cost.h, cost.w) * scale < Config.Kit.shadowMin
	for _, m in cost.meshes do
		local mesh: string = m[1]
		if string.find(mesh, "__ref", 1, true) then
			markers += 1
			continue
		elseif hidden(mesh, hide) then
			continue
		end
		meshes += 1
		tris += m[2]
		if KitCollision.meshCollides(mesh) then
			solid += 1
		end
		local plain = string.find(mesh, "fuga", 1, true)
			or string.find(mesh, "mgla", 1, true)
			or string.find(mesh, "__Neon", 1, true)
		if not small and not plain and m[3] * scale >= KitShadow.MIN_SIDE and KitShadow.casts(mesh) then
			shadows += 1
		end
	end
	return meshes, tris, shadows, markers, solid
end

local function place(at: any, p: { number }): (number, number)
	local r = math.rad(at.rot or 0)
	local c, s = math.cos(r), math.sin(r)
	return at.x + p[1] * c + p[3] * s, at.z - p[1] * s + p[3] * c
end

local function empty(what: string, x: number, z: number, lod: string): Item
	return {
		what = what,
		x = x,
		z = z,
		bx = x,
		bz = z,
		reach = 0,
		lod = lod,
		parts = 0,
		meshes = 0,
		tris = 0,
		shadows = 0,
		collide = 0,
		invisible = 0,
		lights = 0,
		unknown = 0,
	}
end

-- The colliding parts of a whole model's `collide` list (Util/TownModels.collision).
local function collisions(what: string, frame: ModelFrame.Place, list: { any }, out: { Item })
	for _, c in list do
		local bx, by = 0, 0
		if c.kind == "cyl" then
			bx, by = c.c[1], c.c[2]
		elseif c.kind == "slab" then
			bx, by = (c.a[1] + c.b[1]) / 2, (c.y[1] + c.y[2]) / 2
		else
			bx, by = (c.x[1] + c.x[2]) / 2, (c.y[1] + c.y[2]) / 2
		end
		local x, z = ModelFrame.point(frame, bx, by)
		local item = empty(what, x, z, "shell")
		local n = 1
		if c.kind == "ramp" then
			n = (if c.z[2] - c.z[1] > 0.05 then 1 else 0) + (if c.z[1] - c.base > 0.05 then 1 else 0)
		end
		item.parts, item.collide, item.invisible = n, n, n
		table.insert(out, item)
	end
end

local function wholeModel(what: string, name: string, frame: ModelFrame.Place, hide: { string }, out: { Item })
	local cost = COSTS[name]
	local tall = cost.h >= Config.Kit.persistentSize
	local item = empty(what, frame.x, frame.z, if tall then "always" else "shell")
	item.reach = cost.w / 2
	item.model = name
	local meshes, tris, shadows, markers = modelCost(name, 1, hide, false)
	item.meshes, item.tris, item.shadows = meshes, tris, shadows
	item.parts, item.invisible = meshes + markers, markers
	table.insert(out, item)
end

-- A statue of a whole model (Util/TownModels.statueSpots): the client's, on the detail level.
local function statueModel(name: string, scale: number, x: number, z: number, out: { Item })
	local meshes, tris, shadows, markers = modelCost(name, scale, {}, true)
	local item = empty("posągi areny", x, z, "detail")
	item.model, item.meshes, item.tris, item.shadows = name, meshes, tris, shadows
	item.parts, item.invisible = meshes + markers, markers
	table.insert(out, item)
end

-- Everything of the city.
function TownCells.items(): { Item }
	local out: { Item } = {}
	for _, build in PerfCells.cityBuilds() do
		local bp = build.bp
		local whole = build.tag == "model" -- the lights of a whole Blender model
		local reach = if whole then 0 else PerfCells.reach(build)
		local what: string = build.tag or "misc"
		local function add(x: number, z: number, lod: string): Item
			local item = empty(what, x, z, lod)
			item.bx, item.bz, item.reach = build.at.x, build.at.z, reach
			table.insert(out, item)
			return item
		end
		local choices: { [number]: KitPick.Choice } = {}
		for i, slot in bp.kits do
			local x, z = place(build.at, slot.p)
			local choice = KitPick.pick(slot.key, "city", x, z, slot.s, slot.x, slot.room)
			if not choice then
				continue
			end
			choices[i] = choice
			local item = add(x, z, slot.lod)
			local name = choice.variant.model
			item.slot, item.model = slot.key, name
			local cost = COSTS[name]
			local solid = slot.lod == "shell" and KitCollision.modelCollides(slot.key)
			if cost then
				local native = if choice.fit == "width" then cost.w else cost.h
				local meshes, tris, shadows, markers, bodies =
					modelCost(name, if choice.variant.foot then 1 else choice.size / native, {}, true)
				markers = 0 -- Util/KitAssets drops the unseen marker cube of a city model
				item.meshes, item.tris, item.shadows = meshes, tris, shadows
				item.parts, item.invisible = meshes + markers, markers
				item.collide = if solid then bodies else 0
			else
				item.meshes, item.parts, item.unknown = 1, 1, 1
				item.shadows = if choice.size >= Config.Kit.shadowMin then 1 else 0
				item.collide = if solid then 1 else 0
			end
		end
		for _, piece in bp.pieces do
			local slot = piece.k and bp.kits[piece.k]
			local under = piece.k and choices[piece.k] ~= nil
			if piece.only ~= nil and (piece.only == "model") ~= (under == true) then
				continue
			end
			local solid = under and slot.lod == "shell" and KitCollision.modelCollides(slot.key)
			local anchor = under and piece.tag ~= nil and piece.tag ~= "barrier" and slot.fx == true
			local far = piece.lod == "far" -- miasto R24: the fields' plain look, held where their models are not
			if under and not far and not anchor and (solid or not (piece.col and piece.lod == "shell")) then
				continue
			end
			local x, z = place(build.at, piece.p)
			local item = add(x, z, piece.lod)
			local seen = (far or not under) and (piece.t or 0) < 1
			local collide = piece.col and not solid
			item.parts = 1
			item.collide = if collide then 1 else 0
			item.invisible = if seen then 0 else 1
			item.shadows = if seen
					and piece.shadow ~= false
					and (piece.t or 0) < 0.5
					and math.max(piece.size[1], piece.size[2], piece.size[3]) >= 2
				then 1
				else 0
		end
		for _, light in bp.lights do
			local x, z = place(build.at, light.p)
			local item = add(x, z, if whole then "shell" elseif light.tag == "portal" then "shell" else "detail")
			item.parts, item.invisible, item.lights = 1, 1, 1
		end
	end
	for _, model in Town.models do
		local geo: any = model.geo
		wholeModel("budynek", geo.lighter or geo.model, model, geo.hide, out)
		collisions("kolizje budynków", model, geo.collide, out)
		for _, spot in geo.statues or {} do
			local kind = geo.statueModels[spot.class]
			local x, z = ModelFrame.point(model, spot.p[1], spot.p[2])
			local figure = TownModels.smallStatue(kind, spot.height) or kind
			statueModel(figure.model, spot.height / kind.built, x, z, out)
		end
	end
	for _, bridge in city.bridges do
		local data = Town.bridgeModels[bridge.id]
		if data then
			local frame = ModelFrame.bridge(bridge)
			wholeModel("most", data.model, frame, {}, out)
			collisions("kolizje mostów", frame, data.collide :: any, out)
		end
	end
	return out
end

local function zero(): Sum
	return {
		parts = 0,
		meshes = 0,
		tris = 0,
		shadows = 0,
		collide = 0,
		invisible = 0,
		lights = 0,
		unknown = 0,
		kinds = 0,
	}
end

-- The sum of `items` that pass `keep`.
function TownCells.sum(items: { Item }, keep: ((item: Item) -> boolean)?): Sum
	local s = zero()
	local kinds: { [string]: boolean } = {}
	for _, item in items do
		if keep and not keep(item) then
			continue
		end
		for _, f in FIELDS do
			(s :: any)[f] += (item :: any)[f]
		end
		local model = item.model
		if model and not kinds[model] then
			kinds[model] = true
			s.kinds += if COSTS[model] then item.meshes else 1
		end
	end
	return s
end

local function radiusOf(lod: string, level: string): number
	local c: any = Config
	local key = if lod == "fine" then "TownFineRadius" elseif lod == "near" then "TownNearRadius" else "TownDetailRadius"
	return (c[key] or c.TownDetailRadius)[level]
end

-- Does a client at (x, z) hold the item at graphics level `quality` (default "World detail")?
function TownCells.held(item: Item, x: number, z: number, quality: string): boolean
	if item.lod == "always" then
		return true
	elseif item.lod == "shell" then
		return math.sqrt((item.x - x) ^ 2 + (item.z - z) ^ 2) - (if item.model then item.reach else 0)
			< PerfCells.STREAM_RADIUS
	end
	local d = math.sqrt((item.bx - x) ^ 2 + (item.bz - z) ^ 2) - item.reach
	if item.lod == "far" then
		return d < Config.TownFarRadius and d >= radiusOf("detail", GraphicsLevel.detail(quality, "mid"))
	end
	if d >= radiusOf(item.lod, GraphicsLevel.detail(quality, "mid")) then
		return false
	end
	return item.slot == nil or GraphicsLevel.keepSlot(quality, item.slot, item.lod, item.x, item.z)
end

function TownCells.at(items: { Item }, x: number, z: number, quality: string): Sum
	return TownCells.sum(items, function(item: Item): boolean
		return TownCells.held(item, x, z, quality)
	end)
end

-- The market's, the cemetery's and the formal gardens' points: the middle of what stands there.
local function middle(points: { { number } }): (number, number)
	local x, z = 0, 0
	for _, p in points do
		x += p[1]
		z += p[2]
	end
	return x / #points, z / #points
end
do
	local vines: { { number } } = {}
	local stalls: { { number } } = {}
	for _, build in PerfCells.cityBuilds() do
		if build.tag == "stall" then
			table.insert(stalls, { build.at.x, build.at.z })
		elseif string.sub(build.name, 1, 6) == "Vines_" then
			table.insert(vines, { build.at.x, build.at.z })
		end
	end
	for _, p in TownCells.POINTS do
		if p.id == "cmentarz" then
			p.x, p.z = middle(city.cemetery)
		elseif p.id == "targ" then
			p.x, p.z = middle(stalls)
		elseif p.id == "ogrody" then
			p.x, p.z = middle(vines)
		end
	end
end

return TownCells
