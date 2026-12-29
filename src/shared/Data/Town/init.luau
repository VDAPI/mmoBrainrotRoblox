--!strict
-- Starting city plan (S21): generated layout data plus small lookups. See Town/Types and docs/miasto/MIASTO.md.

local ModelFrame = require("../Logic/ModelFrame")
local Types = require("@self/Types")

export type City = Types.City
export type Lot = Types.Lot
export type Special = Types.Special
export type Spot = Types.Spot
export type TownModel = Types.TownModel
export type TownModelGeo = Types.TownModelGeo
export type ModelStatueKind = Types.ModelStatueKind
export type TownModelFame = Types.TownModelFame
export type TownBridgeModel = Types.TownBridgeModel

local city: Types.City = require("@self/city")
-- miasto R13 (2026-12-22): the street furniture, placed on the finished plan by tools/town_furniture.luau
city.furniture = require("@self/furniture") :: { Types.Furniture }
local extra: { [string]: Types.Spot } = require("@self/npcExtra")
local fame = require("@self/fame")
local placements: { Types.TownModelPlace } = require("@self/models")
local GEO: { [string]: Types.TownModelGeo } = {
	-- generated mixed collide lists (ModelBox | ModelRamp | ModelCyl): cast, luau-lsp cannot infer the union
	city_greatforge_01 = require("@self/Models/city_greatforge_01") :: any,
	city_barracks_01 = require("@self/Models/city_barracks_01") :: any,
	city_arena_01 = require("@self/Models/city_arena_01") :: any,
	city_champions_01 = require("@self/Models/city_champions_01") :: any,
	-- 2026-12-16 (round miasto-R03)
	city_tavern_01 = require("@self/Models/city_tavern_01") :: any,
	city_alchemy_01 = require("@self/Models/city_alchemy_01") :: any,
	city_archery_01 = require("@self/Models/city_archery_01") :: any,
	city_magespire_01 = require("@self/Models/city_magespire_01") :: any,
	city_sanctuary_01 = require("@self/Models/city_sanctuary_01") :: any,
	city_infirmary_01 = require("@self/Models/city_infirmary_01") :: any,
	city_wartable_01 = require("@self/Models/city_wartable_01") :: any,
	city_magecircle_01 = require("@self/Models/city_magecircle_01") :: any,
	-- 2026-12-16 (round miasto-R04)
	city_pathsquare_01 = require("@self/Models/city_pathsquare_01") :: any,
	city_huntboard_01 = require("@self/Models/city_huntboard_01") :: any,
	city_waystones_01 = require("@self/Models/city_waystones_01") :: any,
	-- 2026-12-16 (round miasto-R05): geometry only, the new layout places them (Town/models)
	city_clothhall_01 = require("@self/Models/city_clothhall_01") :: any,
	city_cathedral_01 = require("@self/Models/city_cathedral_01") :: any,
	city_guildhall_01 = require("@self/Models/city_guildhall_01") :: any,
	-- 2026-12-17 (round miasto-R07): geometry only, the plan (docs/miasto/tools/plan.py) places them
	city_townhall_01 = require("@self/Models/city_townhall_01") :: any,
	city_stable_01 = require("@self/Models/city_stable_01") :: any,
	city_pawnshop_01 = require("@self/Models/city_pawnshop_01") :: any,
	-- 2026-12-17 (round miasto-R08): the watermill (miasto.mlyn vA4), Hanna's mill on the river
	city_watermill_01 = require("@self/Models/city_watermill_01") :: any,
	-- 2026-12-17 (round miasto-R09): the Founder's Monument (miasto.pomnik vA2), the fountain in the middle of the Rynek
	city_monument_01 = require("@self/Models/city_monument_01") :: any,
	-- 2026-12-22 (round miasto-R12): the guardhouse (miasto.wartownia v3) and the granary (miasto.spichlerz v3)
	city_guardhouse_01 = require("@self/Models/city_guardhouse_01") :: any,
	city_granary_01 = require("@self/Models/city_granary_01") :: any,
	-- 2026-12-22 (round miasto-R14): the Hourglass Scriptorium (miasto.skryptorium v3), the Courtyard of Banners
	-- (miasto.choragwie v2) and the Well of Mist (miasto.kapliczka v3)
	city_scriptorium_01 = require("@self/Models/city_scriptorium_01") :: any,
	city_guildbanners_01 = require("@self/Models/city_guildbanners_01") :: any,
	city_oblivionshrine_01 = require("@self/Models/city_oblivionshrine_01") :: any,
	-- 2026-12-22 (round miasto-R15): the Wagon Station (miasto.stacja-wozow v3) beside the Stable under the Horseshoe
	city_wagonstation_01 = require("@self/Models/city_wagonstation_01") :: any,
	-- 2026-12-22 (round miasto-R16): the Trial Yard (miasto.plac-proby v5) before the Courtyard of the Iron Oath
	city_trainingyard_01 = require("@self/Models/city_trainingyard_01") :: any,
}

-- 2026-12-25 (owner fell into the Cathedral's terrace): the seen floors that had no solid of their own
-- (tools/kit/town_floors.py), for the buildings and the bridges alike
local floors: { [string]: { any } } = require("@self/floors") :: any
local bridgeModels: { [string]: Types.TownBridgeModel } = require("@self/BridgeModels")
local floored: { [any]: boolean } = {} -- two bridges share one model's data
local function addFloors(name: string, collide: { any })
	if not floored[collide] then
		floored[collide] = true
		for _, box in (floors[name] or {}) :: { any } do
			table.insert(collide, box)
		end
	end
end
-- 2026-12-29: flights whose steps the navmesh does not join, so the automatic walks went round and hung on the terrace's
-- bank (Blender units, as `collide`): the upper flight of the Cathedral of Dawn's front stairs, and the last 2.5 studs of
-- its terrace's side rails (a gap over a step too high to climb, which the navmesh took for a way in)
local walkways: { [string]: { any } } = {
	city_cathedral_01 = {
		{ kind = "ramp", x = { -7, 7 }, y = { -36.6, -24.6 }, z = { 4.5, 9.5 }, base = 4.5 },
		{ kind = "box", x = { -31.5, -30.5 }, y = { -25, -22.5 }, z = { 7.25, 10.1 } },
		{ kind = "box", x = { 30.5, 31.5 }, y = { -25, -22.5 }, z = { 7.25, 10.1 } },
	},
}
for name, geo in GEO do
	addFloors(name, geo.collide)
	for _, piece in (walkways[name] or {}) :: { any } do
		table.insert(geo.collide, piece)
	end
end
for _, bridge in bridgeModels do
	addFloors(bridge.model, bridge.collide)
end

-- 2026-12-16: the whole Blender buildings (Town/models): the plan's plots, gardens, streets, terraces and cliffs in
-- their way go, the generator's building moves onto the site (the fallback without the model), the NPCs of the
-- building take their spots in the model (Blender points turned into the map, Logic/ModelFrame).
local models: { Types.TownModel } = {}
local function without(list: { any }, ids: { string }?): { any }
	if not ids then
		return list
	end
	local drop: { [string]: boolean } = {}
	for _, id in ids do
		drop[id] = true
	end
	local out = {}
	for _, item in list do
		if not drop[item.id] then
			table.insert(out, item)
		end
	end
	return out
end
for _, place in placements do
	local geo = GEO[place.model]
	assert(geo, `Town/models: no geometry for {place.model}`)
	local model: Types.TownModel = table.clone(place) :: any
	model.geo = geo
	table.insert(models, model)
	local clear = place.clear
	city.lots = without(city.lots, clear.lots)
	city.gardens = without(city.gardens, clear.gardens)
	city.streets = without(city.streets, clear.streets)
	city.squares = without(city.squares, clear.squares)
	city.retaining = without(city.retaining, clear.retaining)
	city.terrain.plateaus = without(city.terrain.plateaus, clear.plateaus)
	city.terrain.ramps = without(city.terrain.ramps, clear.ramps)
	-- the ramp lanterns on its ground (of a removed ramp; tools/town_lamps.luau places the posts anew)
	local g = geo.grid
	local lamps = {}
	for _, lamp in city.lamps do
		local bx, by = ModelFrame.toLocal(place, lamp.x, lamp.z)
		local inGrid = bx >= g.x0 - g.step
			and bx <= g.x0 + g.nx * g.step
			and by >= g.y0 - g.step
			and by <= g.y0 + g.ny * g.step
		if not (inGrid and lamp.kind == "rampLantern") then
			table.insert(lamps, lamp)
		end
	end
	city.lamps = lamps
	for _, street in (place.streets or {}) :: { Types.Street } do
		table.insert(city.streets, street)
	end
	if place.cemetery then
		city.cemetery = place.cemetery
	end
	local moveArena = place.arena
	if moveArena then
		-- the Ristalle's sand, its way out and the duel spots move together (Data/Arena reads them after this)
		local old = city.arena
		local dx, dz = moveArena.x - old.x, moveArena.z - old.z
		local moved = table.clone(old)
		moved.x, moved.z = moveArena.x, moveArena.z
		moved.exit = moveArena.exit or { old.exit[1] + dx, old.exit[2] + dz }
		moved.duel = {
			{ old.duel[1][1] + dx, old.duel[1][2] + dz },
			{ old.duel[2][1] + dx, old.duel[2][2] + dz },
		}
		city.arena = moved
	end
	local site = place.special
	for i, special in city.specials do
		local away = place.move and place.move[special.id]
		if away then
			local moved = table.clone(special)
			moved.x, moved.z, moved.rot = away.x, away.z, away.rot
			city.specials[i] = moved
		elseif site and special.id == place.id then
			local moved = table.clone(special)
			moved.x, moved.z, moved.w, moved.d = site.x, site.z, site.w, site.d
			moved.rot = place.rot
			city.specials[i] = moved
		end
	end
	-- 2026-12-16 (Studio, plan B): a placement may move a model's NPC (`npcs`: the cathedral's two stood behind the
	-- pillars)
	local spots = table.clone(geo.npcs)
	for id, spot in (place.npcs or {}) :: { [string]: any } do
		spots[id] = if spot == false then nil else spot
	end
	for id, spot in spots do
		local x, z = ModelFrame.point(place, spot.p[1], spot.p[2])
		-- a hand-placed spot (Town/npcExtra: the innkeeper) stays hand-placed, now in the model
		local list = if extra[id] then extra else city.npcs
		local old = list[id]
		list[id] = {
			x = math.floor(x * 10 + 0.5) / 10,
			z = math.floor(z * 10 + 0.5) / 10,
			facing = ModelFrame.facing(place, spot.p[1], spot.p[2], spot.look[1], spot.look[2]),
			at = place.id,
			noSign = if place.noSign then true elseif old then old.noSign else nil,
			floor = math.floor((place.y + (spot.p[3] or 0)) * 10 + 0.5) / 10,
		}
	end
end

local specialsById: { [string]: Types.Special } = {}
for _, special in city.specials do
	specialsById[special.id] = special
end

local Town = {}

Town.city = city
-- S124: the Hall of Fame by the town hall (hand-placed next to the generated plan, Town/fame)
Town.fame = fame
-- 2026-12-16: the whole Blender buildings (Town/models + their generated geometry), in plan order
Town.models = models
-- R06 (2026-12-16): the Blender models of the plan's bridges by bridge id (Util/TownModels.placeBridges)
Town.bridgeModels = require("@self/BridgeModels") :: { [string]: Types.TownBridgeModel }

-- R07 (2026-12-17): the generated geometry of a Blender model by its name (Town/Models), placed or not (tests, tools)
function Town.geo(name: string): Types.TownModelGeo?
	return GEO[name]
end

-- every model name with geometry (sorted)
function Town.geoNames(): { string }
	local out = {}
	for name in GEO do
		table.insert(out, name)
	end
	table.sort(out)
	return out
end

function Town.model(id: string): Types.TownModel?
	for _, model in models do
		if model.id == id then
			return model
		end
	end
	return nil
end

function Town.special(id: string): Types.Special?
	return specialsById[id]
end

-- NPC spot by NPC id (Data/Npcs ids), or nil when the NPC does not stand in the city. S27: the generated plan
-- first, then the hand-placed spots (Town/npcExtra).
function Town.npcSpot(id: string): Types.Spot?
	return city.npcs[id] or extra[id]
end

-- Every NPC spot (plan and hand-placed), for tests and tools.
function Town.allNpcSpots(): { [string]: Types.Spot }
	local out = table.clone(city.npcs)
	for id, spot in extra do
		out[id] = spot
	end
	return out
end

function Town.gate(target: string): Types.Gate?
	for _, gate in city.gates do
		if gate.target == target then
			return gate
		end
	end
	return nil
end

return Town
