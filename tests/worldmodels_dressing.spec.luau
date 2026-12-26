--!strict
-- 2026-12-24: the dressing of the monsters' seats (role "dressing", Data/WorldModels/Dressing): a few pieces of the seats'
-- two sets on the rims of other models' bare plazas and Elites' places. The one role besides the outposts and the field
-- watches whose set stands in many places, so every single piece answers for itself here: on level ground, outside the
-- free circles, off the ways in, the roads, the walked ways, the quest places, the NPCs and the monsters' groups, clear of
-- its host's walls, of the other models and of everything the generators build.

local Areas = require("../src/shared/Data/Areas")
local DrawnGround = require("./DrawnGround")
local Dressing = require("../src/shared/Data/WorldModels/Dressing")
local Kit = require("../src/shared/Logic/WorldGen/Kit")
local LandGen = require("../src/shared/Logic/LandGen")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Lands = require("../src/shared/Data/Lands")
local Maps = require("../src/shared/Data/Maps")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local Npcs = require("../src/shared/Data/Npcs")
local SpawnerPlan = require("../src/shared/Logic/SpawnerPlan")
local Spawns = require("../src/shared/Data/Spawns")
local Terrain = require("../src/shared/Data/Terrain")
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local Test = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local WanderingMerchant = require("../src/shared/Data/WanderingMerchant")
local WorldGen = require("../src/shared/Logic/WorldGen")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldModels = require("../src/shared/Logic/WorldModels")
local WorldModelsData = require("../src/shared/Data/WorldModels")
local WorldWays = require("../src/shared/Data/WorldWays")

local describe, it, expect = Test.describe, Test.it, Test.expect

-- The studs between a piece and a free circle (art/zespol/swiat/ozdoby-siedzib/WPISY.md).
local OUT = 2
-- The half width kept open on the straight walks in to a place's plaza and Elite.
local WALK = 7
-- The pieces that burn or glow over a whole plaza: at most two of them round one.
local FIRES = { zarnik = true, zarzewie = true, palenisko = true, misa = true }
-- Another model reaching this far from its middle at most (the largest places: 200).
local FAR = 260
-- Every piece standing (pinned: a phone pays for each). 2026-12-26: 60 -> 57, the trolls' village (v03) dresses its own
-- Elite's place. 57 -> 54, so does the dead oasis (v02).
local PIECES = 54

type Host = { entry: any, pieces: { any }, ox: number, oz: number }

local hosts: { [string]: Host } = {}
local everything = WorldModels.active(true)
local placed: { [string]: any } = {}
for _, p in WorldModelsData.placements do
	placed[p.id] = p
end
for _, entry in everything do
	local p = entry.placement
	if not p.dresses then
		local offset = WorldLayout.offset(p.map, true) or { x = 0, z = 0 } -- (the city: the world's middle)
		-- (a set's own placement, the field watch: its gate, which stands at the placement itself)
		local id = if p.piece == "brama" then string.gsub(p.id, "_brama$", "") else p.id
		hosts[id] = { entry = entry, pieces = {}, ox = offset.x, oz = offset.z }
	end
end
for _, entry in everything do
	local host = entry.placement.dresses
	if host then
		table.insert(assert(hosts[host], host).pieces, entry)
	end
end

local function dist(ax: number, az: number, bx: number, bz: number): number
	return math.sqrt((ax - bx) ^ 2 + (az - bz) ^ 2)
end

local function inside(pts: { { number } }, x: number, z: number): boolean
	local c = false
	local j = #pts
	for i = 1, #pts do
		local a, b = pts[i], pts[j]
		if (a[2] > z) ~= (b[2] > z) and x < (b[1] - a[1]) * (z - a[2]) / (b[2] - a[2]) + a[1] then
			c = not c
		end
		j = i
	end
	return c
end

-- A polygon's edges, a point at most every stud.
local function edges(pts: { { number } }): { { number } }
	local out = {}
	for i = 1, #pts do
		local a, b = pts[i], pts[i % #pts + 1]
		local n = math.max(1, math.ceil(dist(a[1], a[2], b[1], b[2])))
		for k = 0, n - 1 do
			table.insert(out, { a[1] + (b[1] - a[1]) * k / n, a[2] + (b[2] - a[2]) * k / n })
		end
	end
	return out
end

local function meet(a: { { number } }, b: { { number } }): boolean
	for _, pt in edges(a) do
		if inside(b, pt[1], pt[2]) then
			return true
		end
	end
	for _, pt in edges(b) do
		if inside(a, pt[1], pt[2]) then
			return true
		end
	end
	return false
end

-- A piece's own box in its frame (its geometry's `box` is the whole set's).
local function sizeOf(entry: any): any
	local p = entry.placement
	return assert(WorldModelsData.geo[p.model].pieces, p.id)[p.piece].size
end

-- A piece's box from above (its whole mesh, not its collision alone) in the world.
local function plan(entry: any): { { number } }
	local size = sizeOf(entry)
	local lo, hi = size.min, size.max
	local out = {}
	for _, c in { { lo[1], lo[2] }, { hi[1], lo[2] }, { hi[1], hi[2] }, { lo[1], hi[2] } } do
		local x, z = WorldModels.point(entry.place, c[1], c[2])
		table.insert(out, { x, z })
	end
	return out
end

-- The furthest a piece's mesh reaches from its origin.
local function reach(entry: any): number
	local size = sizeOf(entry)
	local lo, hi = size.min, size.max
	return math.sqrt(math.max(-lo[1], hi[1]) ^ 2 + math.max(-lo[2], hi[2]) ^ 2)
end

-- The least distance from a piece's box to a world point (0 inside it).
local function off(entry: any, x: number, z: number): number
	local pts = plan(entry)
	if inside(pts, x, z) then
		return 0
	end
	local best = math.huge
	for i = 1, #pts do
		local a, b = pts[i], pts[i % #pts + 1]
		best = math.min(best, (TerrainLayers.segDist(a[1], a[2], b[1], b[2], x, z)))
	end
	return best
end

-- The least distance from a piece's box to a world segment (sampled every stud of the box's edges).
local function offLine(entry: any, a: { number }, b: { number }): number
	local best = math.huge
	for _, pt in edges(plan(entry)) do
		best = math.min(best, (TerrainLayers.segDist(a[1], a[2], b[1], b[2], pt[1], pt[2])))
	end
	return best
end

-- The free circles of a place in the world: { x, z, r }.
local function circles(host: Host): { { number } }
	local out = {}
	local camp = host.entry.placement.camp
	local function add(x: number, y: number, r: number)
		local wx, wz = WorldModels.point(host.entry.place, x, y)
		table.insert(out, { wx, wz, r })
	end
	if camp then
		for _, q in camp.plaza do
			add(q[1], q[2], q[3])
		end
		if camp.elite then
			add(camp.elite.x, camp.elite.y, camp.elite.r)
		end
		if camp.upper then
			add(camp.upper[1], camp.upper[2], camp.upper[3])
		end
	end
	return out
end

-- Every fault of one kind over all the pieces, in one line each.
local function each(fault: (host: Host, entry: any) -> string?): { string }
	local out = {}
	for _, d in Dressing do
		local host = hosts[d.place]
		for _, entry in host.pieces do
			local f = fault(host, entry)
			if f then
				table.insert(out, `{entry.placement.id}: {f}`)
			end
		end
	end
	return out
end

-- The solid boxes of a model over the ground at a place (what a piece must not stand in): not its walked floors.
local function solids(entry: any, over: number): { any }
	local out = {}
	for _, piece in WorldModels.footprint(entry.geo, entry.place) do
		if piece.z[2] > over then
			table.insert(out, piece)
		end
	end
	return out
end

describe("World models: the dressing of the monsters' seats", function()
	it("is a few different pieces a place, small, streamed, without a gate, a scale, pads or a clearing", function()
		local wired, total = 0, 0
		local places: { [string]: boolean } = {}
		for _, p in WorldModelsData.placements do
			if p.role ~= "dressing" then
				expect({ p.id, p.dresses }).toEqual({ p.id, nil })
				continue
			end
			wired += 1
			local host = assert(hosts[assert(p.dresses, p.id)], p.id)
			local q = placed[p.dresses]
			expect({ p.id, q.dresses, places[q.id] }).toEqual({ `dressing_{q.id}`, nil, nil })
			places[q.id] = true
			expect({ p.map, p.land }).toEqual({ q.map, q.land })
			expect({ p.id, p.gateless, p.persistent, p.scale, p.at, p.gate, p.clear, #p.pads }).toEqual({
				p.id,
				true,
				false,
				nil,
				nil,
				nil,
				nil,
				0,
			})
			expect(p.model == "world_seat_set_wild_01" or p.model == "world_seat_set_frost_01").toBe(true)
			-- three to five pieces, no two of a kind, at most two fires
			local pieces = assert(p.pieces, p.id)
			local seen: { [string]: boolean } = {}
			local fires = 0
			for _, item in pieces do
				expect({ p.id, item.piece, seen[item.piece] }).toEqual({ p.id, item.piece, nil })
				seen[item.piece] = true
				expect(assert(WorldModelsData.geo[p.model].pieces)[item.piece] ~= nil).toBe(true)
				fires += if FIRES[item.piece] then 1 else 0
			end
			expect({ p.id, #pieces >= 3 and #pieces <= 5, fires <= 2 }).toEqual({ p.id, true, true })
			expect({ p.id, #host.pieces }).toEqual({ p.id, #pieces })
			total += #pieces
			for _, entry in host.pieces do
				expect(entry.placement.clear).toBeNil()
				expect(entry.place.scale or 1).toBe(1)
				-- a phone's budget: a piece is a prop, not a building
				expect({ entry.placement.id, reach(entry) < 14, #entry.geo.collide <= 13, #entry.geo.lights <= 2 }).toEqual({
					entry.placement.id,
					true,
					true,
					true,
				})
			end
		end
		expect({ wired, total }).toEqual({ #Dressing, PIECES })
	end)

	it("moves and turns with its place, in world studs of the place's frame", function()
		for _, d in Dressing do
			local place = hosts[d.place].entry.place
			for i, item in d.pieces do
				local entry = hosts[d.place].pieces[i]
				local r = math.sqrt(item.at[1] ^ 2 + item.at[2] ^ 2)
				expect(dist(entry.place.x, entry.place.z, place.x, place.z)).toBeNear(r, 1e-6)
				local x, y = WorldModels.toLocal(place, entry.place.x, entry.place.z)
				expect(x).toBeNear(item.at[1], 1e-6)
				expect(y).toBeNear(item.at[2], 1e-6)
				expect((entry.place.rot - place.rot - item.yaw) % 360).toBeNear(0, 1e-6)
			end
		end
	end)

	it("leaves the free circles free, two studs and the piece's whole reach outside them", function()
		expect(each(function(host, entry)
			for i, c in circles(host) do
				local d = dist(entry.place.x, entry.place.z, c[1], c[2])
				if d < c[3] + reach(entry) + OUT - 0.1 then
					return `circle {i}: {d - c[3] - reach(entry)}`
				end
			end
			return nil
		end)).toEqual({})
	end)

	it("leaves the ways in open: door, gate, plaza and on to the Elite", function()
		local walks, elites = 0, 0
		expect(each(function(host, entry)
			local camp = host.entry.placement.camp
			if not camp then
				return nil
			end
			local function at(q: any): { number }
				local x, z = WorldModels.point(host.entry.place, q[1], q[2])
				return { x, z }
			end
			local plaza, gate, door = at(camp.plaza[1]), at(camp.gate), at(camp.door)
			walks += 1
			if offLine(entry, door, gate) < WALK or offLine(entry, gate, plaza) < WALK then
				return "in the way in"
			end
			if camp.elite then
				-- the straight walk to the Elite the walls leave open: from the plaza, the gate or the door
				local goal = at({ camp.elite.x, camp.elite.y })
				local walls = solids(host.entry, math.max(3, host.entry.placement.deck or 0))
				for _, from in { plaza, gate, door } do
					local clear = true
					local n = math.ceil(dist(from[1], from[2], goal[1], goal[2]))
					for k = 0, n do
						local x, z = from[1] + (goal[1] - from[1]) * k / n, from[2] + (goal[2] - from[2]) * k / n
						for _, wall in walls do
							clear = clear and (wall.z[1] >= 7 or not inside(wall.pts, x, z))
						end
					end
					if clear then
						elites += 1
						if offLine(entry, from, goal) < WALK - 1 then
							return "in the way to the Elite"
						end
						break
					end
				end
			end
			return nil
		end)).toEqual({})
		-- (the floors only show that the walks were checked; 2026-12-25: 63 pieces stand, not 88)
		expect({ walks > 45, elites > 30 }).toEqual({ true, true })
	end)

	it("keeps off the roads and the walked ways", function()
		expect(each(function(host, entry)
			local p = entry.placement
			local own: any = Areas.byMap[p.map] -- (none for the city: its roads are walked ways or its plan's)
			local lists: { any } = { { if own then own.roads else {}, host.ox, host.oz } }
			for _, land in Lands.list do
				if land.map == p.map then
					table.insert(lists, { LandTerrain.data(land.id).areas.roads, land.x, land.z })
				end
			end
			for _, list in lists do
				for i, road in list[1] do
					local pts = road.points
					for k = 1, #pts - 3, 2 do
						local a = { pts[k] + list[2], pts[k + 1] + list[3] }
						local b = { pts[k + 2] + list[2], pts[k + 3] + list[3] }
						if offLine(entry, a, b) < road.width / 2 + 2 then
							return `on road {i}`
						end
					end
				end
			end
			for i, road in if p.map == "city" then Town.city.outside.roads else {} do
				for k = 1, #road.pts - 1 do
					if offLine(entry, road.pts[k], road.pts[k + 1]) < road.w / 2 + 2 then
						return `on the city's road {i}`
					end
				end
			end
			for _, way in WorldWays do
				for k = 1, #way.pts - 1 do
					if offLine(entry, way.pts[k], way.pts[k + 1]) < way.half + 2 then
						return `on {way.id}`
					end
				end
			end
			return nil
		end)).toEqual({})
	end)

	it("keeps off the quest places, the NPCs, the arrivals and the monsters' groups outside the circles", function()
		local plans: { [string]: { any } } = {}
		expect(each(function(host, entry)
			local p = entry.placement
			local ox, oz = host.ox, host.oz
			local fault: string? = nil
			local function keep(what: string, x: number, z: number, gap: number)
				if not fault and off(entry, x, z) < gap then
					fault = `{what} {math.round(off(entry, x, z))}`
				end
			end
			local lists: { any } = { { Areas.byMap[p.map] or {}, ox, oz } }
			for _, land in Lands.list do
				if land.map == p.map then
					table.insert(lists, { LandTerrain.data(land.id).areas, land.x, land.z })
				end
			end
			for _, list in lists do
				local data, dx, dz = list[1], list[2], list[3]
				for name, spot in data.npcSpots or {} do
					keep(name, spot.x + dx, spot.z + dz, 6)
				end
				for _, a in data.questAnchors or {} do
					keep(a.id, a.x + dx, a.z + dz, 6)
				end
				for _, a in data.areas or {} do
					if a.arrival then
						keep(`{a.id} arrival`, a.arrival.x + dx, a.arrival.z + dz, 8)
					end
					if a.foe then
						keep(`{a.id} foe`, a.foe.x + dx, a.foe.z + dz, 16)
					end
				end
			end
			for _, npc in Npcs.list do
				if npc.map == p.map and npc.position then
					keep(npc.id, npc.position.x + ox, npc.position.z + oz, 6)
				end
			end
			for _, stop in WanderingMerchant.spots do
				if stop.map == p.map then
					keep("the merchant's stop", stop.x + ox, stop.z + oz, 6)
				end
			end
			local spawn = assert(Maps.get(p.map)).spawn
			keep("the spawn", spawn.x + ox, spawn.z + oz, 8)
			local terrain = (Terrain.byMap :: any)[p.map]
			for _, r in (terrain and terrain.respawns or {}) :: { any } do
				keep("a respawn", r.x + ox, r.z + oz, 8)
			end
			plans[p.map] = plans[p.map] or SpawnerPlan.map(p.map, Spawns.byMap[p.map] or {})
			for _, group in plans[p.map] do
				local x, z = group.origin.x, group.origin.z
				local home = false -- its members stand in the circle, which the circles' check keeps free
				for _, c in circles(host) do
					home = home or dist(x, z, c[1], c[2]) < c[3]
				end
				if not home then
					keep(group.data.id, x, z, group.data.radius)
				end
			end
			return fault
		end)).toEqual({})
	end)

	it("stands on its place's drawn ground: level under the whole piece, dry, neither hanging nor buried", function()
		-- what is wrong with the ground under a piece at a place
		local function fault(host: Host, entry: any, dx: number, dz: number): string?
			local p, place = host.entry.placement, host.entry.place
			local base, ground = DrawnGround.of(host.entry, host.ox, host.oz)
			local lo, hi = math.huge, -math.huge
			local box = sizeOf(entry)
			for i = 0, 6 do
				for j = 0, 6 do
					local x, z = WorldModels.point(
						entry.place,
						box.min[1] + (box.max[1] - box.min[1]) * i / 6,
						box.min[2] + (box.max[2] - box.min[2]) * j / 6
					)
					x, z = x + dx, z + dz
					local bx, by = WorldModels.toLocal(place, x, z)
					local h = ground(bx, by)
					lo, hi = math.min(lo, h), math.max(hi, h)
					local water = MapTerrain.water(p.map, x - host.ox, z - host.oz)
					if water and water > h + base + 0.05 then
						return "in the water"
					end
				end
			end
			-- its feet reach 0.5 to 1 under its origin, which stands on the lowest of its corners' and middle's ground
			return if hi - lo > 1.6 then string.format("a slope of %.1f under it", hi - lo) else nil
		end
		expect(each(function(host, entry)
			return fault(host, entry, 0, 0)
		end)).toEqual({})
	end)

	it("stands clear of its place's walls, the other models and the other pieces", function()
		expect(each(function(host, entry)
			local box = plan(entry)
			local _, ground = DrawnGround.of(host.entry, host.ox, host.oz)
			local bx, by = WorldModels.toLocal(host.entry.place, entry.place.x, entry.place.z)
			local h = ground(bx, by)
			for _, wall in solids(host.entry, h + 1.3) do
				if wall.z[1] < h + sizeOf(entry).max[3] and meet(box, wall.pts) then
					return string.format("in its place's collision (%.0f to %.0f)", wall.z[1], wall.z[2])
				end
			end
			for _, other in everything do
				if other == entry or other == host.entry then
					continue
				end
				if dist(other.place.x, other.place.z, entry.place.x, entry.place.z) > FAR then
					continue
				end
				if other.placement.dresses then
					if meet(box, plan(other)) then
						return `in {other.placement.id}`
					end
				else
					for _, wall in solids(other, 1.3) do
						if meet(box, wall.pts) then
							return `in {other.placement.id}`
						end
					end
				end
			end
			return nil
		end)).toEqual({})
	end)

	it("stands in nothing the generators build: no tree, rock or prop of theirs grows through a piece", function()
		-- the solid pieces of every Build of a map's square and of its lands, at their world points
		local solid: { [string]: { any } } = {}
		local function add(list: { any }, builds: { any }, ox: number, oz: number, replaced: { [string]: boolean })
			for _, b in builds do
				if replaced[b.name] then
					continue
				end
				for _, piece in b.bp.pieces do
					local x, _, z = Kit.worldOf(b, piece.p[1], piece.p[2], piece.p[3])
					table.insert(list, { x + ox, z + oz, b.name })
				end
			end
		end
		local function always(): boolean
			return true
		end
		expect(each(function(host, entry)
			local map = entry.placement.map
			if not solid[map] then
				solid[map] = {}
				add(
					solid[map],
					(
							if map == "city"
								then TownGen.Outside.all(Town.city, TownTerrain.heightAt)
								else WorldGen.get(map).all()
						) :: any,
					host.ox,
					host.oz,
					WorldModels.replacedBuilds(map, always)
				)
				for _, land in Lands.list do
					local gen = if land.map == map then LandGen.get(land.id) else nil
					if gen then
						local replaced = WorldModels.replacedBuilds(map, always, land.id)
						add(solid[map], gen.builds :: any, land.x, land.z, replaced)
					end
				end
			end
			local far = reach(entry) + 1
			local box = plan(entry)
			for _, pt in solid[map] do
				if
					math.abs(pt[1] - entry.place.x) < far
					and math.abs(pt[2] - entry.place.z) < far
					and inside(box, pt[1], pt[2])
				then
					return `{pt[3]} in it`
				end
			end
			return nil
		end)).toEqual({})
	end)
end)
