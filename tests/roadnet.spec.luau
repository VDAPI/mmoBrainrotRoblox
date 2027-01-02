--!strict
-- 2026-12-25 (owner: "Go to should walk along the paths"): the world's roads as one graph (Logic/RoadNet) and the walks
-- over it between the places the game sends players to.

local Areas = require("../src/shared/Data/Areas")
local Lands = require("../src/shared/Data/Lands")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local Maps = require("../src/shared/Data/Maps")
local Npcs = require("../src/shared/Data/Npcs")
local Portals = require("../src/shared/Data/Portals")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local RoadNet = require("../src/shared/Logic/RoadNet")
local Town = require("../src/shared/Data/Town")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

type Place = { id: string, region: string, x: number, z: number }

-- NPCs, cave mouths and gates, the middle of every hunting ground: world studs.
local function places(): { Place }
	local list: { Place } = {}
	local function add(id: string, map: string, x: number, z: number)
		local at = Maps.origin(map)
		if at and WorldLayout.isOpen(map) then
			local land = Lands.at(x + at.x, z + at.z)
			table.insert(list, { id = id, region = if land then land.id else map, x = x + at.x, z = z + at.z })
		end
	end
	for _, npc in Npcs.list do
		add(npc.id, npc.map, npc.position.x, npc.position.z)
	end
	for _, portal in Portals.list do
		add(portal.id, portal.map, portal.x, portal.z)
	end
	local function middle(area: any): (number, number)
		local r = area.rect
		local mark = area.landmark
		return if mark then mark.x else (r[1] + r[3]) / 2, if mark then mark.z else (r[2] + r[4]) / 2
	end
	for _, id in WorldLayout.PROTO_OPEN do
		local def = Areas.byMap[id]
		for _, area in (if def then def.areas else {}) :: { any } do
			local x, z = middle(area)
			add(area.id, id, x, z)
		end
	end
	for _, land in Lands.list do
		for _, area in RoadNet.landData(land.id).areas.areas do
			local x, z = middle(area)
			table.insert(list, { id = area.id, region = land.id, x = x + land.x, z = z + land.z })
		end
	end
	return list
end

local function length(from: Place, route: { RoadNet.Point }): number
	local total, x, z = 0, from.x, from.z
	for _, p in route do
		total += math.sqrt((p.x - x) ^ 2 + (p.z - z) ^ 2)
		x, z = p.x, p.z
	end
	return total
end

local function noPause() end

describe("RoadNet", function()
	it("is one net: every road, street and pass hangs together", function()
		local net = RoadNet.get()
		local seen = { [1] = true }
		local queue = { 1 }
		local at = 1
		while queue[at] do
			for _, e in net.links[queue[at]] do
				local edge = net.edges[e]
				for _, node in { edge.a, edge.b } do
					if not seen[node] then
						seen[node] = true
						table.insert(queue, node)
					end
				end
			end
			at += 1
		end
		expect(#queue).toBe(#net.xs)
	end)

	it("inside a map a walk exists between all places and is a sensible length", function()
		local list = places()
		expect(#list > 100).toBe(true)
		local bad = {}
		local count, long = 0, 0
		for i, a in list do
			for j, b in list do
				local straight = math.sqrt((a.x - b.x) ^ 2 + (a.z - b.z) ^ 2)
				if a.region ~= b.region or straight < 30 or j <= i then
					continue
				end
				local route = RoadNet.route(a.x, a.z, b.x, b.z, { pause = noPause })
				if not route then
					table.insert(bad, `{a.id} > {b.id}: no way`)
					continue
				end
				count += 1
				local last = route[#route]
				if last.x ~= b.x or last.z ~= b.z then
					table.insert(bad, `{a.id} > {b.id}: ends elsewhere`)
				end
				if length(a, route) > straight * 2.5 then
					long += 1
				end
			end
		end
		expect(bad).toEqual({})
		-- (the rest: a pond, a cliff or a river between them)
		expect(long / count < 0.03).toBe(true)
	end)

	it("from one region to another there is always a way", function()
		local list = places()
		local bad = {}
		for i, a in list do
			local b = list[(i * 37) % #list + 1]
			if a ~= b and not RoadNet.route(a.x, a.z, b.x, b.z) then
				table.insert(bad, `{a.id} > {b.id}`)
			end
		end
		expect(bad).toEqual({})
	end)

	it("a shortcut stands on dry ground", function()
		local wet = {}
		local list = places()
		local shortcuts = 0
		for i, a in list do
			for j, b in list do
				if a.region ~= b.region or a.region == "city" or j <= i or Lands.get(a.region) then
					continue
				end
				if (a.x - b.x) ^ 2 + (a.z - b.z) ^ 2 > RoadNet.SHORTCUT ^ 2 then
					continue
				end
				local route, direct = RoadNet.route(a.x, a.z, b.x, b.z, { pause = noPause })
				if route and direct then
					shortcuts += 1
					local at = assert(Maps.origin(a.region))
					for k = 1, #route - 1 do
						local p = route[k]
						-- (a bend may be a bridge or a ford of a road)
						if MapTerrain.water(a.region, p.x - at.x, p.z - at.z) and not RoadNet.onRoad(p.x, p.z) then
							table.insert(wet, `{a.id} > {b.id} at {p.x}, {p.z}`)
						end
					end
				end
			end
		end
		expect(shortcuts > 5).toBe(true)
		expect(wet).toEqual({})
	end)

	it("keeps to the streets round the river and to the road in the Meadows", function()
		local net = RoadNet.get()
		-- from the start in the city to the goblin camp's road: all but the two ends is road
		local route, direct = RoadNet.route(0, 150, 2300, -700)
		assert(route, "route")
		expect(direct).toBe(false)
		local nodes = 0
		for i = 2, #route - 2 do
			for n = 1, #net.xs do
				if math.abs(net.xs[n] - route[i].x) < 0.01 and math.abs(net.zs[n] - route[i].z) < 0.01 then
					nodes += 1
					break
				end
			end
		end
		expect(nodes).toBe(#route - 3)
	end)

	-- 2026-12-25: the Founder's Monument stands where the ways of the Rynek cross
	it("goes round the fountain of the Rynek, not through it", function()
		local fx, fz = Town.city.fountain[1], Town.city.fountain[2]
		local walks = {
			{ 70, 56, 320, 57 },
			{ 320, 57, 70, 56 },
			{ 196, -80, 200, 170 },
			{ 130, 56, 234, 40 },
			{ 128, -2, 280, 56 },
			{ 110, 56, 157, 160 },
		}
		for i, w in walks do
			local route = assert(RoadNet.route(w[1], w[2], w[3], w[4]), "route")
			local x, z, near = w[1], w[2], math.huge
			for _, p in route do
				for k = 0, 40 do
					local px, pz = x + (p.x - x) * k / 40, z + (p.z - z) * k / 40
					near = math.min(near, math.sqrt((px - fx) ^ 2 + (pz - fz) ^ 2))
				end
				x, z = p.x, p.z
			end
			expect({ i, near >= 20 }).toEqual({ i, true })
		end
	end)

	it("bug 224: a shortcut goes round a land's closed edge, not over its mountains", function()
		-- two sides of the tongue of mountains in Skraj Ostepow (Duskwood), walled off all round
		local at = Maps.origin("duskwood") :: any
		local rim = (RegionTerrain.get("duskwood") :: any).rim
		local way = RoadNet.route(at.x - 159, at.z + 480, at.x - 289, at.z + 579, { pause = function() end }) :: any
		expect(way ~= nil).toBe(true)
		local x, z = at.x - 159, at.z + 480
		for _, point in way do
			local steps = math.ceil(math.sqrt((point.x - x) ^ 2 + (point.z - z) ^ 2) / 4)
			for i = 1, steps do
				local px, pz = x + (point.x - x) * i / steps - at.x, z + (point.z - z) * i / steps - at.z
				expect(rim.signed(px, pz) <= rim.config.wall - 2).toBe(true)
			end
			x, z = point.x, point.z
		end
	end)

	it("a closed way is not walked", function()
		local route = RoadNet.route(0, 0, -400, -1900, {
			skip = function()
				return math.huge
			end,
			key = "closed",
		})
		expect(route).toBeNil()
	end)

	it("a goal among stronger monsters is still walked to the short way (2026-12-28)", function()
		-- the Marsh Toads beside the fisherman: along the shore, not 2400 studs of road
		local walk = assert(RoadNet.route(1102, 428, 1258, 620, { level = 5, pause = function() end }))
		local length, x, z = 0, 1102, 428
		for _, p in walk do
			length += math.sqrt((p.x - x) ^ 2 + (p.z - z) ^ 2)
			x, z = p.x, p.z
		end
		expect(length < 1000).toBe(true)
	end)

	it("a road far longer than the way across the meadow is not taken (2026-12-31)", function()
		-- Mira's post to the old tower: 640 studs across the slope, 1224 by the roads
		local MapRoute = require("../src/shared/Logic/MapRoute")
		local route = assert(
			MapRoute.route(
				{ map = "meadows", x = -690, z = -36 },
				{ map = "meadows", x = -150, z = -380 },
				nil,
				7,
				noPause
			)
		)
		expect(MapRoute.length(route) < 800).toBe(true)
	end)

	it("monsters above the character's level make the path the better way", function()
		-- the same pairs: never more shortcuts for a novice than for a veteran
		local list = places()
		local novice, veteran = 0, 0
		for i, a in list do
			for j, b in list do
				if a.region ~= "meadows" or b.region ~= "meadows" or j <= i then
					continue
				end
				local _, low = RoadNet.route(a.x, a.z, b.x, b.z, { pause = noPause, level = 1 })
				local _, high = RoadNet.route(a.x, a.z, b.x, b.z, { pause = noPause, level = 100 })
				novice += if low then 1 else 0
				veteran += if high then 1 else 0
			end
		end
		expect(novice < veteran).toBe(true)
	end)
end)

return nil
