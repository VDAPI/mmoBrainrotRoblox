--!strict
-- 2026-12-25 (owner: "the grass is too tall and hides the mount; in places it hides the monsters"): on the hunting
-- grounds, in the camps and along the roads what grows is low (Data/LowCover, Logic/LowCover).

local AreaTypes = require("../src/shared/Data/Areas/Types")
local Areas = require("../src/shared/Data/Areas")
local Data = require("../src/shared/Data/LowCover")
local FarmBuild = require("../src/shared/Logic/FarmBuild")
local Farmland = require("../src/shared/Logic/Farmland")
local FilmScenes = require("../src/shared/Data/FilmScenes")
local Kit = require("../src/shared/Data/Kit")
local LandGen = require("../src/shared/Logic/LandGen")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Lands = require("../src/shared/Data/Lands")
local LowCover = require("../src/shared/Logic/LowCover")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local Maps = require("../src/shared/Data/Maps")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")
local TunnelWay = require("../src/shared/Logic/TunnelWay")
local WildRoutes = require("../src/shared/Data/WildRoutes")
local Wilds = require("../src/shared/Data/Wilds")
local WorldGen = require("../src/shared/Logic/WorldGen")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldModels = require("../src/shared/Logic/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

local REGIONS = {}
for id in Areas.byMap do
	table.insert(REGIONS, id)
end
table.sort(REGIONS)

-- every Build of a map or a land, and its ground
local function builds(id: string): { any }
	if Lands.get(id) then
		return (assert(LandGen.get(id), id)).builds :: any
	end
	return (assert(WorldGen.get(id), id)).all() :: any
end

local function height(id: string, x: number, z: number): number
	local land = LandTerrain.get(id)
	return if land then land.height(x, z) else MapTerrain.height(id, x, z) or 0
end

local SQUARES = table.clone(REGIONS)
for _, land in Lands.list do
	table.insert(SQUARES, land.id)
end

local function world(b: any, p: { number }): (number, number)
	local r = math.rad(b.at.rot or 0)
	local c, s = math.cos(r), math.sin(r)
	return b.at.x + c * p[1] + s * p[3], b.at.z - s * p[1] + c * p[3]
end

describe("low cover (Logic/LowCover)", function()
	it("covers every hunting ground with its margin, every Elite's hideout, every road with its verge", function()
		for _, id in REGIONS do
			local def: AreaTypes.MapAreas = Areas.byMap[id]
			for _, area in def.areas do
				local r = area.rect
				for _, p in
					{
						{ (r[1] + r[3]) / 2, (r[2] + r[4]) / 2 },
						{ r[1] - Data.AREA + 1, r[2] },
						{ r[3], r[4] + Data.AREA - 1 },
					}
				do
					expect(`{area.id} {LowCover.hunted(id, p[1], p[2])}`).toBe(`{area.id} true`)
				end
			end
			for _, lair in (def.lairs or {}) :: { AreaTypes.Lair } do
				expect(`{lair.id} {LowCover.hunted(id, lair.x + lair.r, lair.z)}`).toBe(`{lair.id} true`)
			end
			for i, road in def.roads do
				local p = road.points
				for k = 1, #p - 3, 2 do
					local dx, dz = p[k + 2] - p[k], p[k + 3] - p[k + 1]
					local len = math.sqrt(dx * dx + dz * dz)
					local off = road.width / 2 + Data.ROAD - 0.5
					for _, side in { -1, 0, 1 } do
						local x = (p[k] + p[k + 2]) / 2 - dz / len * off * side
						local z = (p[k + 1] + p[k + 3]) / 2 + dx / len * off * side
						expect(`{id} road {i} {LowCover.at(id, x, z)}`).toBe(`{id} road {i} true`)
					end
				end
			end
		end
	end)

	it("covers every place monsters are spawned in, and every camp with its Elite", function()
		for _, id in REGIONS do
			-- (the groups of the tunnel ways stand under the ground, where nothing grows)
			local under: { [string]: boolean } = {}
			for _, s in TunnelWay.spawners(id) do
				under[s.id] = true
			end
			for _, s in Spawns.byMap[id] or {} do
				if under[s.id] then
					continue
				end
				expect(`{s.id} {LowCover.at(id, s.position.x, s.position.z)}`).toBe(`{s.id} true`)
			end
			for _, area in Areas.byMap[id].areas do
				local camp = WorldModels.camp(area.id)
				for _, q in if camp then camp.plazas else {} do
					expect(`{area.id} {LowCover.hunted(id, q[1] + q[3], q[2])}`).toBe(`{area.id} true`)
				end
			end
			for _, e in WorldModels.elites(id) do
				expect(`{e.placement} {LowCover.hunted(id, e.x, e.z)}`).toBe(`{e.placement} true`)
			end
		end
	end)

	it("covers the rest points of the wild herds, on their map and on their land", function()
		for _, g in Wilds.grounds do
			local origin = assert(WorldLayout.offset(g.map), g.map)
			local land = if g.land then assert(Lands.get(g.land), g.land) else nil
			for _, herd in (WildRoutes :: any)[g.id] or {} do
				for _, p in herd.points do
					expect(`{herd.id} {LowCover.hunted(g.map, p[1], p[2])}`).toBe(`{herd.id} true`)
					if land then
						local x, z = p[1] + origin.x - land.x, p[2] + origin.z - land.z
						expect(`{herd.id} land {LowCover.hunted(land.id, x, z)}`).toBe(`{herd.id} land true`)
					end
				end
			end
		end
	end)

	it("covers the films' places and leaves the rest of the world alone", function()
		for _, p in { { -520, -190 }, { 392, -40 }, { -800, 0 }, { -620, 7 }, { -450, 30 }, { -5, 514 }, { 130, 565 } } do
			expect(`{p[1]} {LowCover.hunted("meadows", p[1], p[2])}`).toBe(`{p[1]} true`)
		end
		-- (every place a film's monsters stand in on the open maps)
		for _, scene in FilmScenes.list do
			if scene.map and Areas.byMap[scene.map] then
				for _, pack in scene.packs or {} do
					expect(`{scene.id} {LowCover.at(scene.map, pack.at[1], pack.at[2])}`).toBe(`{scene.id} true`)
				end
			end
		end
		-- the fringe past the grounds, the city's square, an id that is no map
		expect(LowCover.at("meadows", -940, -900)).toBe(false)
		expect(LowCover.at("city", 0, 0)).toBe(false)
		expect(LowCover.at("nowhere", 0, 0)).toBe(false)
	end)

	it("follows the data: a ground added to a land, a moved one, a camp past a ground's edge", function()
		local area: any = { id = "x", rect = { 100, 100, 200, 200 } }
		local def: any = { areas = { area }, roads = {} }
		local zones = LowCover.zones(def)
		expect(LowCover.inHunted(zones, 90, 150)).toBe(true)
		expect(LowCover.inHunted(zones, 60, 150)).toBe(false)
		for _, land in Lands.list do
			local data = LandTerrain.data(land.id).areas
			for _, a in data.areas do
				local r = a.rect
				expect(LowCover.hunted(land.id, (r[1] + r[3]) / 2, (r[2] + r[4]) / 2)).toBe(true)
			end
			local p = data.roads[1].points
			expect(LowCover.at(land.id, p[3], p[4])).toBe(true)
			-- a land's camps count from the land's own middle
			local offset = assert(WorldLayout.offset(land.map), land.map)
			expect(offset.x ~= land.x or offset.z ~= land.z).toBe(true)
		end
	end)
end)

describe("what grows in low cover", function()
	it("is under the limit in every low look, whatever model and size the kit picks", function()
		for kind, low in Data.KINDS do
			local drawn = low.kind or kind
			local entry: any = Kit.slots[`under:{if drawn == "duskFern" then "fern" else drawn}`]
			if not entry or entry.fit ~= "height" then
				continue
			end
			for _, biome in { "grass", "forest", "desert", "snow" } do
				for _, v in entry[biome] or {} do
					local tall = entry.size * v.scale[2] * low.s * low.high
					expect(`{kind} {tall <= Data.UNDER}`).toBe(`{kind} true`)
					expect(`{kind} {tall >= 0.7}`).toBe(`{kind} true`) -- and still something to look at
				end
			end
		end
	end)

	it("hides nobody: no tall undergrowth on any map but by a big tree's trunk", function()
		for _, id in SQUARES do
			local trunks: { [number]: { { number } } } = {}
			local slots = {}
			local lows = 0
			for _, b in builds(id) do
				for _, slot in b.bp.kits do
					local x, z = world(b, slot.p)
					if string.sub(slot.key, 1, 5) == "tree:" then
						local k = math.floor(x / 8) * 4096 + math.floor(z / 8)
						trunks[k] = trunks[k] or {}
						table.insert(trunks[k], { x, z })
					elseif string.sub(slot.key, 1, 6) == "under:" and LowCover.at(id, x, z) then
						if slot.high then
							lows += 1
						elseif Data.KINDS[string.sub(slot.key, 7)] then
							table.insert(slots, { key = slot.key, x = x, z = z })
						end
					end
				end
			end
			local away = 0
			for _, s in slots do
				local near = false
				local gx, gz = math.floor(s.x / 8), math.floor(s.z / 8)
				for i = gx - 1, gx + 1 do
					for k = gz - 1, gz + 1 do
						for _, t in trunks[i * 4096 + k] or {} do
							near = near or (t[1] - s.x) ^ 2 + (t[2] - s.z) ^ 2 <= 16
						end
					end
				end
				away += if near then 0 else 1
			end
			expect(`{id} {away}`).toBe(`{id} 0`)
			-- the grounds did not go bald
			if id == "meadows" or id == "duskwood" then
				expect(`{id} {lows > 700}`).toBe(`{id} true`)
			end
		end
	end)

	it("presses the generator's own pieces too (the look without the kit)", function()
		for _, id in { "meadows", "duskwood", "ashen", "frostpeak" } do
			local tall = 0
			for _, b in builds(id) do
				for _, piece in b.bp.pieces do
					local slot = piece.k and b.bp.kits[piece.k]
					if slot and slot.high and string.sub(slot.key, 1, 6) == "under:" then
						local r, s = piece.r, piece.size
						local half = (math.abs(r[4]) * s[1] + math.abs(r[5]) * s[2] + math.abs(r[6]) * s[3]) / 2
						if piece.p[2] + half - slot.p[2] > Data.UNDER + 0.35 then
							tall += 1
						end
					end
				end
			end
			expect(`{id} {tall}`).toBe(`{id} 0`)
		end
	end)

	it("has no standing crop on a hunting ground: the generators' fields and the lands' strips", function()
		for _, id in SQUARES do
			local tall = 0
			for _, b in builds(id) do
				local field = string.sub(b.name, 1, 13) == "WitheredField"
					or string.sub(b.name, 1, 7) == "Furlong"
					or b.name == "CrowStubble"
				for _, piece in if field then b.bp.pieces else {} do
					-- lying pieces: the crops' slabs and rows (not a scarecrow's coat, a stook)
					if piece.m ~= "Grass" or piece.s ~= "box" or math.max(piece.size[1], piece.size[3]) < 5 then
						continue
					end
					local x, z = world(b, piece.p)
					if LowCover.hunted(id, x, z) then
						local top = b.at.y + piece.p[2] + piece.size[2] / 2 - height(id, x, z)
						tall += if top > Data.UNDER + 0.3 then 1 else 0
					end
				end
			end
			expect(`{id} {tall}`).toBe(`{id} 0`)
		end
	end)

	it("cuts only the strips that reach into a hunting ground, the city's fields stay", function()
		for _, id in { "city", "millvale", "sheepdowns", "foothills" } do
			for _, s in Farmland.strips(id, true) do
				local tall = Farmland.CROPS[s.crop].h > Data.UNDER
				local inside = LowCover.hunted(id, s.x, s.z)
				if not tall or id == "city" then
					expect(FarmBuild.pressed(id, s)).toBe(false)
				elseif inside then
					expect(FarmBuild.pressed(id, s)).toBe(true)
				end
			end
		end
		local strip: any = { x = -600, z = 100, ux = 1, uz = 0, l = 60, w = 12, crop = "rye", seed = 1, f = 1 }
		expect(FarmBuild.pressed("meadows", strip)).toBe(true)
		strip.crop = "green"
		expect(FarmBuild.pressed("meadows", strip)).toBe(false)
	end)

	-- (2026-12-26: v03 of the Crows' Field has no tall grain at all; its build_v03.py stops at a plant over 2.4 studs)
	it("has no tall grain in the Crows' Field's model; what a model leaves out are names it has", function()
		local seen = 0
		for _, entry in WorldModels.active(true) do
			for _, name in entry.placement.leave or {} do
				expect(`{name} {entry.geo.colors[name] ~= nil}`).toBe(`{name} true`)
			end
			if entry.placement.id == "crow_field_grain" then
				seen += 1
				for _, tall in { "klos", "oset", "zboze", "zboze2", "zdzblo", "zwiedle" } do
					expect({ tall, entry.geo.colors["lany_" .. tall] }).toEqual({ tall, nil })
				end
			end
		end
		expect(seen).toBe(1)
	end)

	it("lowers the client's small decorations over the limit and no others", function()
		-- reeds, cattails and ears: clumps of short blades
		for _, t in { { 3, 1.4, 0.2 }, { 3.6, 1.7, 0.25 }, { 1.8, 0.8, 0.3 } } do
			local low = assert(LowCover.decor(t[1], t[2], t[3], nil, true), "a stalk")
			expect(low.blades).toBe(3)
			expect(low.height <= Data.DECOR).toBe(true)
		end
		-- a tuft of tall blades keeps its blades
		local tuft = assert(LowCover.decor(1.3, 0.5, 0.3, 6, true), "tall grass")
		expect(tuft.blades).toBe(6)
		expect(tuft.height).toBe(0.7)
		-- a spike shrinks towards the ground
		local spike = assert(LowCover.decor(2.6, 1, 0.7, nil, false), "an ice spike")
		expect(spike.lift + spike.height / 2 <= Data.DECOR).toBe(true)
		expect(spike.blades).toBeNil()
		-- a pebble stays
		expect(LowCover.decor(0.5, 0.1, 1, nil, false)).toBeNil()
	end)

	it("is known on every open region (a new map brings its areas)", function()
		for _, id in REGIONS do
			expect(Maps.get(id) ~= nil and WorldLayout.offset(id) ~= nil).toBe(true)
		end
	end)
end)
