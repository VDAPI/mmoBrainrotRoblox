--!strict
-- 2026-12-17: the open world's landmark models (Data/WorldModels, Logic/WorldModels; tools/kit/world_models.py):
-- every one on its map (or past its edge as a backdrop), off the regions' roads and places and off every walked way's
-- floor, the gates across a way keeping their passage, the generators keeping their spots clear.
-- R05: the outposts' set (one per region outpost, its pieces each on their own; one wagon per outpost, the wagoner's
-- spot free), the Witch's Hut, the Whispering Circle and the Ice Watch (standing for generated Builds and sites).
-- R06: the field watchtower at the three field watch sites (its own checks: tests/fieldwatch.spec).
-- R08: the five monster camps at their hunting grounds: standing for the generators' camps, the camp group in the
-- open plaza, the way in from the gate to a road, the roaming groups' avoid circles over their walls.
-- 2026-12-24: the dressing of the seats (role "dressing"): its pieces have their own checks, stricter and piece by piece, in
-- tests/worldmodels_dressing.spec; here they are among `everything` (ids, walked ways), not among the places.
-- R12: the giants' statues on Szlak Olbrzymów's top, the burnt ruins, the misty crossroads (their own block below).

local fs = require("@lune/fs")

local Areas = require("../src/shared/Data/Areas")
local AshenPatrol = require("../src/shared/Logic/AshenPatrol")
local CoastGen = require("../src/shared/Logic/CoastGen")
local Kit = require("../src/shared/Logic/WorldGen/Kit")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Lands = require("../src/shared/Data/Lands")
local Maps = require("../src/shared/Data/Maps")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local Npcs = require("../src/shared/Data/Npcs")
local Outposts = require("../src/shared/Data/Outposts")
local DrawnGround = require("./DrawnGround")
local ModelFloor = require("./ModelFloor")
local PREPARED = require("./fixtures/preparedModels")
local SpawnerPlan = require("../src/shared/Logic/SpawnerPlan")
local Spawns = require("../src/shared/Data/Spawns")
local Terrain = require("../src/shared/Data/Terrain")
local WanderingMerchant = require("../src/shared/Data/WanderingMerchant")
local WorldGen = require("../src/shared/Logic/WorldGen")
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local Test = require("./Test")
local TunnelWay = require("../src/shared/Logic/TunnelWay")
local WorldFiller = require("../src/shared/Logic/WorldFiller")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldModels = require("../src/shared/Logic/WorldModels")
local WorldModelsData = require("../src/shared/Data/WorldModels")
local WorldRegions = require("../src/shared/Logic/WorldRegions")
local WorldWays = require("../src/shared/Data/WorldWays")

local describe, it, expect = Test.describe, Test.it, Test.expect

-- Every piece that stands, and the places alone (without the pieces dressing them: tests/worldmodels_dressing.spec).
local everything = WorldModels.active(true)
local active = {}
for _, entry in everything do
	if entry.placement.role ~= "dressing" then
		table.insert(active, entry)
	end
end

-- The placements wired before the owner rated them (tests/fixtures/preparedModels, by id; an accepted one stays there),
-- on one map or on all, one role or any, `clearing`: those the generators of their map keep off: they come and go one by
-- one, so the counts below are of the earlier models plus these.
local function prepared(mapId: string?, role: string?, clearing: boolean?): number
	local n = 0
	for _, p in WorldModelsData.placements do
		-- 2026-12-23: a crooked place (the Crows' Field) has several clearings
		local counts = if not clearing
			then 1
			elseif p.land then 0
			elseif p.clears then #p.clears
			elseif p.clear then 1
			else 0
		if PREPARED[p.id] and (mapId == nil or p.map == mapId) and (role == nil or p.role == role) then
			n += counts
		end
	end
	return n
end

local function wayOf(id: string): WorldWays.Way
	for _, way in WorldWays do
		if way.id == id then
			return way
		end
	end
	error(`no way {id}`)
end

local function lineDist(pts: { { number } }, x: number, z: number): number
	local best = math.huge
	for i = 1, #pts - 1 do
		local a, b = pts[i], pts[i + 1]
		best = math.min(best, (TerrainLayers.segDist(a[1], a[2], b[1], b[2], x, z)))
	end
	return best
end

local function flatDist(points: { number }, x: number, z: number): number
	local best = math.huge
	for i = 1, #points - 3, 2 do
		local d = TerrainLayers.segDist(points[i], points[i + 1], points[i + 2], points[i + 3], x, z)
		best = math.min(best, d)
	end
	return best
end

-- A placement's footprint, worked out once: every distance below asks for it again and again.
local footprints: { [any]: any } = {}
local function footprint(entry: any): { any }
	local known = footprints[entry]
	if not known then
		known = WorldModels.footprint(entry.geo, entry.place)
		footprints[entry] = known
	end
	return known
end

-- The box { x1, z1, x2, z2 } round a list of world points, worked out once for each list (footprints, outlines): most of
-- what is measured lies far from it, so the distances below look at the points only of what its box brings near.
local boxes: { [{ { number } }]: { number } } = {}
local function boxOf(pts: { { number } }): { number }
	local box = boxes[pts]
	if not box then
		box = { math.huge, math.huge, -math.huge, -math.huge }
		for _, p in pts do
			box[1], box[2] = math.min(box[1], p[1]), math.min(box[2], p[2])
			box[3], box[4] = math.max(box[3], p[1]), math.max(box[4], p[2])
		end
		boxes[pts] = box
	end
	return box
end

-- How far (x, z) lies out of the box round `pts` at least (0 in it): no point of theirs is nearer.
local function boxDist(pts: { { number } }, x: number, z: number): number
	return TerrainLayers.rectDist(boxOf(pts), x, z) - 1e-6
end

-- World points round a placement: its collision outline (edges sampled every 2 studs) and its pads' outer circles.
-- (`walls`: without the walked floors of its `deck`: a bridge the way runs over).
local function outline(entry: any, padsToo: boolean, walls: boolean?): { { number } }
	local out: { { number } } = {}
	local deck = walls and entry.placement.deck
	for _, piece in footprint(entry) do
		if deck and piece.z[2] <= deck then
			continue
		end
		local pts = piece.pts
		for i = 1, #pts do
			local a, b = pts[i], pts[i % #pts + 1]
			local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
			local n = math.max(1, math.ceil(len / 2))
			for k = 0, n - 1 do
				table.insert(out, { a[1] + (b[1] - a[1]) * k / n, a[2] + (b[2] - a[2]) * k / n })
			end
		end
	end
	if padsToo then
		for _, pad in entry.placement.pads do
			for k = 0, 23 do
				local a = k * math.pi / 12
				local x, z =
					WorldModels.point(entry.place, pad.x + math.cos(a) * pad.rOut, pad.y + math.sin(a) * pad.rOut)
				table.insert(out, { x, z })
			end
		end
	end
	return out
end

-- Whether two placements' outlines (their pads too) keep more than `gap` studs apart. The other's points lie in
-- squares of `gap`: only those round a point can be that near.
local function apart(entry: any, other: any, gap: number): boolean
	local squares: { [string]: { { number } } } = {}
	for _, b in outline(other, true) do
		local key = `{b[1] // gap} {b[2] // gap}`
		squares[key] = squares[key] or {}
		table.insert(squares[key], b)
	end
	for _, a in outline(entry, true) do
		for i = -1, 1 do
			for j = -1, 1 do
				for _, b in squares[`{a[1] // gap + i} {a[2] // gap + j}`] or {} do
					if math.sqrt((a[1] - b[1]) ^ 2 + (a[2] - b[2]) ^ 2) <= gap then
						return false
					end
				end
			end
		end
	end
	return true
end

-- Is (x, z) inside the polygon `pts`?
local function inside(pts: { { number } }, x: number, z: number): boolean
	if boxDist(pts, x, z) > 0 then
		return false
	end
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

-- `outline(entry, false)`, worked out once.
local outlines: { [any]: { { number } } } = {}
local function walls(entry: any): { { number } }
	local known = outlines[entry]
	if not known then
		known = outline(entry, false)
		outlines[entry] = known
	end
	return known
end

-- Does a world point keep `gap` studs off the placement's collision (outside every piece, `gap` from its outline)?
-- R12: the pieces of a placement's walked floors (top at most its `deck` over the base) are stood on, not walls.
local function offCollision(entry: any, x: number, z: number, gap: number): boolean
	local deck = entry.placement.deck
	for _, piece in footprint(entry) do
		if deck and piece.z[2] <= deck then
			continue
		end
		if inside(piece.pts, x, z) then
			return false
		end
		if deck then
			local pts = piece.pts
			for i = 1, #pts do
				local a, b = pts[i], pts[i % #pts + 1]
				if TerrainLayers.segDist(a[1], a[2], b[1], b[2], x, z) < gap then
					return false
				end
			end
		end
	end
	if deck then
		return true
	end
	local around = walls(entry)
	if boxDist(around, x, z) >= gap then
		return true
	end
	for _, pt in around do
		if math.sqrt((pt[1] - x) ^ 2 + (pt[2] - z) ^ 2) < gap then
			return false
		end
	end
	return true
end

-- A region's road as a world polyline.
local function roadLine(road: any, ox: number, oz: number): { { number } }
	local pts: { { number } } = {}
	for i = 1, #road.points - 1, 2 do
		table.insert(pts, { road.points[i] + ox, road.points[i + 1] + oz })
	end
	return pts
end

-- The camp of a placement as its ground sees it (2026-12-25: a ground may have several, Data/Areas/Absorbed).
local function campOf(entry: any): WorldModels.Camp?
	for _, camp in WorldModels.camps(entry.placement.camp.area) do
		if camp.entry.placement.id == entry.placement.id then
			return camp
		end
	end
	return nil
end

local function squareOf(mapId: string): (number, number, number)
	local offset = assert(WorldLayout.offset(mapId, true), mapId)
	local map = assert(Maps.get(mapId), mapId)
	return offset.x, offset.z, map.size.x / 2
end

describe("World models: placements", function()
	it("are forty-seven (and the prepared), each with its generated model, none with the open world off", function()
		-- seven of R03/R04, R05: four outposts' sets (six pieces each) and three landmarks, R06: the three field
		-- watchtowers (11, 10 and 8 pieces), R08: the five monster camps, R09: three more camps and the fisher's haven,
		-- the Dragon Temple; Wybrzeże Mgieł: Port Mgieł's outpost and its two files (the harbour, the town); R10: the
		-- smugglers' wreck, the crab cove, the trappers' camp, the wyvern crags; R11: the cape's lighthouse, the mammoth
		-- graveyard, the desert tombs, the lava forge; R12: the giants' statues, the burnt ruins, the misty crossroads;
		-- R13: the old quarry, the cave cliff, the meadow farm, the merchants' waystation; the wagons of the Fisher's
		-- Haven and the Mill Village; 2026-12-25: and of the four settlements on the larger regions' lands
		-- 2026-12-24: and the dressing of seventeen of them, one placement a place (54 pieces; 2026-12-25: the farm, the Heart Tree, the
		-- ruins, the lighthouse, the forge, the hollow, the goblin camp and the wreck have their own; 2026-12-26: the bat cliffs, the trolls' village and the dead oasis too)
		expect(#WorldModelsData.placements).toBe(47 + 4 + 17 + prepared())
		-- 2026-12-26: over the six pieces of four outposts and three single wagons lies what their land wears (`look`)
		expect(#everything - #active).toBe(54)
		expect(#active).toBe(10 + 5 * 6 + 4 * 6 + 3 + 11 + 10 + 8 + 5 + 4 + 1 + 2 + 4 + 4 + 3 + 4 + 2 + 4 + prepared())
		-- 2026-12-23: every model waiting for its rating is in the fixture, its file not among those to import
		local wired: { [string]: boolean } = {}
		for _, p in WorldModelsData.placements do
			wired[p.id] = true
			if p.prepared then
				local waits = not fs.isFile(`art/zespol/swiat/do_importu/{p.model}.glb`)
				expect(`{p.id} {PREPARED[p.id] ~= nil} {waits}`).toBe(`{p.id} true true`)
			end
		end
		for id in PREPARED do
			expect(`{id} {wired[id] == true}`).toBe(`{id} true`)
		end
		expect(#WorldModels.active(false)).toBe(0)
		local seen: { [string]: boolean } = {}
		local ids: { [string]: boolean } = {}
		for _, p in WorldModelsData.placements do
			-- (a set stands in many places: the outposts, the field watches and the dressing of the seats)
			if p.role ~= "outpost" and p.role ~= "watch" and p.role ~= "dressing" then
				expect(seen[p.model]).toBeNil()
				seen[p.model] = true
			end
		end
		for _, entry in everything do
			local p = entry.placement
			expect(ids[p.id]).toBeNil()
			ids[p.id] = true
			local geo = WorldModelsData.geo[p.model]
			expect(entry.geo.model).toBe(p.model)
			-- a Kit.world name (tools/studio/sort_imports files `world_<what>_NN` into Assets.Kit.world)
			expect(string.match(p.model, "^world_[%l_]+_%d%d$") ~= nil).toBe(true)
			-- one Import 3D file: under the MeshPart budget, the marker cube (0 .. 1 over the origin) inside the box
			-- R08: a monster camp (~31 000 triangles) is over it as a whole, each of its meshes under it (R09: the
			-- fisher's haven too, merged by material the same way)
			-- 2026-12-23: Hrimvald's barrow, the world boss's place 500 across (the owner's 100 at 44 900 triangles; its
			-- largest mesh 11 300)
			if geo.meshMax then
				local most = if p.id == "hrimvald_barrow" then 45000 else 32000
				expect(geo.tris <= most and (geo.meshMax or math.huge) <= 20000).toBe(true)
			else
				expect(geo.tris <= 20000).toBe(true)
			end
			for i = 1, 3 do
				expect(geo.box.min[i] <= 0 and geo.box.max[i] >= (if i == 3 then 1 else 0)).toBe(true)
			end
			expect(next(geo.colors) ~= nil).toBe(true)
		end
	end)

	it(
		"stand on their own map: landmarks well inside its square, backdrops past every square near their map",
		function()
			for _, entry in active do
				local p, place = entry.placement, entry.place
				if p.role == "watch" then
					-- R06: on its field watch site's map, on its land (or the city's square)
					expect(WorldRegions.mapAt(place.x, place.z, "city")).toBe(p.map)
					local land = Lands.at(place.x, place.z)
					expect(if land then land.id else nil).toBe(p.land)
					continue
				end
				if p.role == "hall" then
					-- 2026-12-23: in the middle of its tunnel's hall, on its floor, on one of the way's two maps
					local t = assert(TunnelWay.get(assert(p.tunnel, p.id)), p.id)
					expect(p.map == t.way.from or p.map == t.way.to).toBe(true)
					local found = false
					for _, hall in t.halls do
						if hall.model == p.model then
							found = true
							expect(math.abs(place.x - hall.x) < 0.5 and math.abs(place.z - hall.z) < 0.5).toBe(true)
							expect(p.ground.y).toBe(hall.y)
						end
					end
					expect(found).toBe(true)
					expect(#p.pads + #(p.holes or {}) == 0 and p.clear == nil).toBe(true)
					continue
				end
				if (p.role == "landmark" or p.role == "camp") and p.land then
					-- 2026-12-23: a landmark on a land (the mill village): well inside the land's own ground; 2026-12-25: and
					-- a camp (the bandits' over Zbójecki Kanion)
					local land = assert(Lands.at(place.x, place.z), p.id)
					expect(land.id).toBe(p.land)
					expect(land.map).toBe(p.map)
					for _, pt in outline(entry, true) do
						expect(math.abs(pt[1] - land.x) < land.hx - 100).toBe(true)
						expect(math.abs(pt[2] - land.z) < land.hz - 100).toBe(true)
					end
					continue
				end
				local cx, cz, half = squareOf(p.map)
				local dx, dz = math.abs(place.x - cx), math.abs(place.z - cz)
				if p.role == "landmark" or p.role == "camp" then
					local reach = 0
					for _, pt in outline(entry, true) do
						reach = math.max(reach, math.abs(pt[1] - cx), math.abs(pt[2] - cz))
					end
					-- clear of the square's rim (its mountains take the outer ~200 studs); R13: the cave cliff is the
					-- rim's own cliff at the Wolf Den's mouth (its back in the edge's rock, Data/Terrain/duskwood)
					local rim = p.id == "cave_cliff" or (PREPARED[p.id] ~= nil and PREPARED[p.id].rim == true)
					-- 2026-12-23: Hrimvald's barrow stands in the foot of the eastern mountains, its king's back towards the
					-- edge (the rim's outline runs round it, Data/Terrain/frostpeak): the last boulders of its hill lie behind the
					-- free edge's wall, at the ring's end (992)
					local margin = if p.id == "hrimvald_barrow" then -210 elseif rim then 100 else 200
					expect(`{p.id} {reach < half - margin}`).toBe(`{p.id} true`)
				elseif p.role == "outpost" then
					-- R05: by the region's west entry, inside its square, on its outpost's map; 2026-12-22: or on the
					-- land of the map it names (the Mill Village), well inside it
					local land = Lands.at(place.x, place.z)
					expect(if land then land.id else nil).toBe(p.land)
					if land then
						expect(land.map).toBe(p.map)
						dx, dz =
							math.abs(place.x - land.x) - land.hx + half, math.abs(place.z - land.z) - land.hz + half
					end
					expect(dx < half - 100 and dz < half - 100).toBe(true)
					expect(Outposts.byId[assert(p.outpost, "p.outpost missing")].map).toBe(p.map)
				elseif p.role == "backdrop" then
					expect(dx > half or dz > half).toBe(true)
					expect(math.max(dx, dz) < half + 1200).toBe(true)
					-- in the filler mountains or past the world's edge: nobody walks there
					local class = WorldFiller.classify(place.x, place.z, true)
					expect(class == "filler" or class == "void").toBe(true)
					expect(p.persistent).toBe(true)
					expect(#entry.geo.collide).toBe(0)
				else
					local way = wayOf(assert(p.way).id)
					expect(p.map == way.from or p.map == way.to).toBe(true)
				end
			end
		end
	)

	it("keep off the regions' roads, places, NPC spots and the spots monsters must not take", function()
		for _, entry in active do
			local p = entry.placement
			if p.role ~= "landmark" and p.role ~= "camp" then
				continue
			end
			local data: any = Areas.byMap[p.map]
			local ox, oz = squareOf(p.map)
			if p.land then
				-- 2026-12-23: a landmark on a land: the land's own roads, sites and places
				local land = assert(Lands.at(entry.place.x, entry.place.z), p.id)
				data, ox, oz = LandTerrain.data(land.id).areas, land.x, land.z
			end
			-- R05: the sites a model stands for (their avoid circles too) and the NPC places inside it
			local own: { [string]: boolean } = {}
			for _, name in p.sites or {} do
				own[name] = true
			end
			if p.id == "hrimvald_barrow" then
				own.offeringAltars = true -- 2026-12-23: they stay, on the edge of its northern way in, a fire bowl beside them
			end
			local sites = (data.sites or {}) :: { [string]: any }
			-- 2026-12-23: the circles round a place's own solid things (the Crows' Field's `keep`)
			local ownKeep = {}
			for _, k in WorldModels.keepOff(p.id) do
				local origin = assert(WorldLayout.offset(p.map), p.map) -- (map-relative; here the land's)
				table.insert(ownKeep, { x = k.x + origin.x - ox, z = k.z + origin.z - oz, r = k.r })
			end
			local function ownCircle(c: any): boolean
				for _, k in ownKeep do
					if math.abs(k.x - c.x) < 0.01 and math.abs(k.z - c.z) < 0.01 then
						return true
					end
				end
				-- R08: a camp's own circle over its walls (the orcs' camp: its middle); R12: a landmark's too (the misty
				-- crossroads' bowl round its totem)
				if math.abs(c.x - (entry.place.x - ox)) < 1 and math.abs(c.z - (entry.place.z - oz)) < 1 then
					return true
				end
				for name in own do
					local site = assert(sites[name], name)
					if math.abs(site.x - c.x) < 1 and math.abs(site.z - c.z) < 1 then
						return true
					end
				end
				-- 2026-12-23: Hrimvald's barrow stands wall to wall with its neighbours (the owner's place for it): the
				-- circles of the Ice Watch, the Giants' Hold, the respawn point and the altars reach its outer stones
				if p.id == "hrimvald_barrow" then
					for _, n in { { 640, 596 }, { 262, 150 }, { 690, 44 }, { 618, 104 } } do
						if c.x == n[1] and c.z == n[2] then
							return true
						end
					end
				end
				-- 2026-12-24: the wyrms' lair leans on the Wyrm Spire's horn (the owner's rated place): the back of the ledge
				-- under the skull stands in the horn's foot, inside the summit's circle
				if string.match(p.id, "^wyrm_lair") and c.x == sites.summit.x and c.z == sites.summit.z then
					return true
				end
				-- R09: the circle round an NPC place inside it (the fisher's haven: the fisher and the angler)
				for _, name in p.spots or {} do
					local spot = (data.npcSpots :: any)[name]
					if spot and math.abs(spot.x - c.x) < 1 and math.abs(spot.z - c.z) < 1 then
						return true
					end
				end
				return false
			end
			for _, pt in outline(entry, true) do
				local x, z = pt[1] - ox, pt[2] - oz
				for i, road in data.roads do
					-- R11: a road through the model on its own walk (the lava forge's bridge; the R11 block walks it);
					-- R12: the burnt ruins' gate, the misty crossroads' two roads (the R12 block walks them)
					local through = i == p.throughRoad or table.find(p.throughRoads or {}, i) ~= nil
					expect(through or flatDist(road.points, x, z) > road.width / 2 + 2).toBe(true)
				end
				for _, c in data.avoid do
					expect(ownCircle(c) or math.sqrt((c.x - x) ^ 2 + (c.z - z) ^ 2) > c.r).toBe(true)
				end
				for name, site in sites do
					expect(own[name] or math.sqrt((site.x - x) ^ 2 + (site.z - z) ^ 2) > 30).toBe(true)
				end
				for name, spot in (data.npcSpots or {}) :: { [string]: any } do
					local inner = table.find(p.spots or {}, name) ~= nil
					expect(inner or math.sqrt((spot.x - x) ^ 2 + (spot.z - z) ^ 2) > 20).toBe(true)
				end
			end
			for _, name in p.spots or {} do
				local spot = assert((data.npcSpots :: any)[name], name)
				expect(offCollision(entry, spot.x + ox, spot.z + oz, 2)).toBe(true)
			end
		end
	end)

	it("never put collision or a raised pad on a walked way's floor (a gate only round its passage)", function()
		for _, entry in everything do
			local p = entry.placement
			local own = p.way and p.way.id
			if p.role == "hall" then
				continue -- the walked line runs through it: tests/world_halls.spec
			end
			local points = outline(entry, false, true)
			for _, way in WorldWays do
				local keep = way.half
				if way.id == own then
					if p.gate then
						continue -- its passage: the next test
					end
					keep = p.walk or way.half
				elseif p.gate and not own and lineDist(way.pts, entry.place.x, entry.place.z) < p.gate.width / 2 then
					continue -- R05: an outpost's gate on the way's last stretch: its passage, the next test
				elseif p.wall and lineDist(way.pts, entry.place.x, entry.place.z) < 45 then
					continue -- R06: a field watch's wall closes the way's floor beside its gate (tests/fieldwatch.spec)
				end
				for _, pt in points do
					expect(lineDist(way.pts, pt[1], pt[2]) >= keep - 0.01).toBe(true)
				end
				-- a pad that raises the ground (a knoll, a bank) keeps off the floor too; levelling pads may reach it
				for _, pad in p.pads do
					if pad.h > 0.5 then
						for k = 0, 23 do
							local a = k * math.pi / 12
							local x, z = WorldModels.point(
								entry.place,
								pad.x + math.cos(a) * pad.rOut,
								pad.y + math.sin(a) * pad.rOut
							)
							expect(lineDist(way.pts, x, z) >= keep - 0.01).toBe(true)
						end
					end
				end
			end
			if p.role == "backdrop" then
				-- far from every way: the volcano's and the spire's feet stand in the mountains
				for _, way in WorldWays do
					expect(lineDist(way.pts, entry.place.x, entry.place.z) > 450).toBe(true)
				end
			end
		end
	end)

	it("keep a gate's passage open: the way runs through it, wide and high enough", function()
		local gates = 0
		for _, entry in active do
			local p, place = entry.placement, entry.place
			local gate = p.gate
			if not gate or p.role == "watch" then
				continue -- R06: the field watch's gates on the fields' roads: tests/fieldwatch.spec
			end
			gates += 1
			if not p.way then
				-- R05: a gate on a region's road or a way it does not belong to (the outposts, the Ice Watch): the
				-- nearest line runs through the passage (`approach` studs either side, or its end before the gate)
				local ox, oz = squareOf(p.map)
				local lines: { { { number } } } = {}
				for _, way in WorldWays do
					table.insert(lines, way.pts)
				end
				for _, road in Areas.byMap[p.map].roads do
					table.insert(lines, roadLine(road, ox, oz))
				end
				local best, bestLine = math.huge, nil
				for _, pts in lines do
					local d = lineDist(pts, place.x, place.z)
					if d < best then
						best, bestLine = d, pts
					end
				end
				local r = math.rad(place.rot)
				local function across(x: number, z: number): number
					return -((x - place.x) * math.cos(r) - (z - place.z) * math.sin(r))
				end
				local approach = gate.approach or 30
				local pts = assert(bestLine, "bestLine missing")
				local checked = 0
				local nearest, nx, nz = math.huge, 0, 0
				for i = 1, #pts - 1 do
					local a, b = pts[i], pts[i + 1]
					local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
					for k = 0, math.ceil(len) do
						local t = math.min(k / math.max(len, 1e-6), 1)
						local x, z = a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t
						local d = math.sqrt((x - place.x) ^ 2 + (z - place.z) ^ 2)
						if d < nearest then
							nearest, nx, nz = d, x, z
						end
						if d <= approach then
							checked += 1
							expect(math.abs(across(x, z)) < gate.width / 2 - 2).toBe(true)
						end
					end
				end
				expect(math.abs(across(nx, nz)) < gate.width / 2 - 2).toBe(true)
				expect(nearest < (if approach > 0 then 4 else 20)).toBe(true)
				expect(approach == 0 or checked >= approach).toBe(true)
			end
			local ax = if p.way and p.way.anchor then p.way.anchor[1] else 0
			-- no collision piece lower than the gate's height reaches into the strip |x| < width / 2 (Blender x
			-- across the way; the anchor is the way's centre)
			-- R05: a gate without a way keeps its passage through its own depth (16 studs before its origin to 14 behind:
			-- the Ice Watch's courtyard and keep lie further in)
			local function inDepth(lo: number, hi: number): boolean
				return p.way ~= nil or (hi > -16 and lo < 14)
			end
			for _, c in entry.geo.collide do
				-- R12: the walked floors under the passage (the giants' bridge deck and stair: `deck`)
				if p.deck and math.max(c.z[1], c.z[2]) <= p.deck then
					continue
				end
				local ylo, yhi =
					if c.kind == "cyl" then c.c[2] - c.r else math.min(c.y[1], c.y[2]),
					if c.kind == "cyl" then c.c[2] + c.r else math.max(c.y[1], c.y[2])
				if not inDepth(ylo, yhi) then
					continue
				end
				if c.kind == "cyl" then
					if c.z[1] < gate.height then
						expect(math.abs(c.c[1] - ax) - c.r >= gate.width / 2).toBe(true)
					end
				else
					local low = if c.kind == "ramp" then c.base else math.min(c.z[1], c.z[2])
					if low < gate.height then
						local yaw = math.rad(c.yaw or 0)
						local cx, cy = (c.x[1] + c.x[2]) / 2, (c.y[1] + c.y[2]) / 2
						local lo, hi = math.huge, -math.huge
						for _, corner in
							{ { c.x[1], c.y[1] }, { c.x[2], c.y[1] }, { c.x[2], c.y[2] }, { c.x[1], c.y[2] } }
						do
							local ux, uy = corner[1] - cx, corner[2] - cy
							local x = cx + ux * math.cos(yaw) - uy * math.sin(yaw) - ax
							lo, hi = math.min(lo, x), math.max(hi, x)
						end
						-- wholly on one side of the passage
						expect(lo >= gate.width / 2 - 0.01 or hi <= -gate.width / 2 + 0.01).toBe(true)
					end
				end
			end
			if not p.way then
				continue
			end
			-- the way itself runs through: 30 studs either side of the gate it stays inside the passage
			local way = wayOf(assert(p.way).id)
			local s = assert(place.s, "place.s missing")
			local line = TerrainLayers.line(way.pts)
			for d = -30, 30, 5 do
				local x, z = TerrainLayers.pointAt(line, s + d)
				local r = math.rad(place.rot)
				local bx = -((x - place.x) * math.cos(r) - (z - place.z) * math.sin(r)) - ax
				expect(math.abs(bx) < gate.width / 2 - 2).toBe(true)
			end
		end
		expect(gates).toBe(2 + 5 + 1 + 1) -- R12: the giants' statues on Szlak Olbrzymów
	end)

	it("let players walk the ford: the burnt bridge beside it, its timbers' placeholders replaced", function()
		for _, entry in active do
			local p = entry.placement
			if p.id ~= "burnt_ford" then
				continue
			end
			expect(assert(p.way).river).toBe(true)
			expect((p.walk or 0) >= wayOf("spalony_brod").half).toBe(true)
			expect(p.replaces ~= nil).toBe(true)
			-- the ford line (the model's stones, x 14..34) runs along the way at the river
			local x, z = WorldModels.artPoint(entry.place, 24, 0)
			expect(lineDist(wayOf("spalony_brod").pts, x, z) < 6).toBe(true)
		end
	end)

	it("turn the windmill's sails about the hub and give the generators the landmarks' clearings", function()
		local geo = WorldModelsData.geo.world_windmill_01
		local spin = assert(geo.spin, "geo.spin missing")[1]
		local sails = 0
		for name in geo.colors do
			if string.sub(name, 1, #spin.prefix) == spin.prefix then
				sails += 1
			end
		end
		expect(sails >= 2).toBe(true)
		-- the windmill, R05: the Whispering Circle and the outpost's six pieces, R08: the bandits' and goblins' camps,
		-- R09: the fisher's haven, R13: the old quarry, the meadow farm, the merchants' waystation, the haven's wagon
		-- (2026-12-24: the Whispering Circle v02 in five, four of them along its avenue down to the road)
		-- (2026-12-25: the circle, the Wolves' Lair and the Crows' Field moved to Mill Vale: that land's clearings)
		expect(#WorldModels.clearings("meadows", true)).toBe(1 + 6 + 1 + 1 + 3 + 1 + prepared("meadows", nil, true))
		local onLand = 0
		for _, entry in active do
			local p = entry.placement
			if p.land == "millvale" then
				onLand += if p.clears then #p.clears elseif p.clear then 1 else 0
			end
		end
		expect(#WorldModels.landClearings("millvale")).toBe(onLand)
		expect(onLand > 5 + 1).toBe(true)
		-- the Heart of the Forest, R05: the Witch's Hut and the outpost's six pieces, R08: the trolls' and cultists',
		-- R09: the haunted ruins, R12: the misty crossroads, R13: the cave cliff
		-- (2026-12-24: the hut's mud island in eight circles, the crossroads' bowl and yard in four; its v02 in sixteen:
		-- the yard's watchers, the heap, the throne, the wreck, the old trail; 2026-12-26: the trolls' village in two, the
		-- ring of tusks round its Elite's bank the second; the witches' island in ten with v03's willows)
		expect(#WorldModels.clearings("duskwood", true)).toBe(
			1 + 10 + 6 + 3 + 1 + 16 + 1 + prepared("duskwood", nil, true)
		)
		expect(#WorldModels.clearings("meadows", false)).toBe(0)
	end)
end)

describe("World models: R05 outposts and landmarks", function()
	local byOutpost: { [string]: { any } } = {}
	for _, entry in active do
		local p = entry.placement
		if p.role == "outpost" then
			local id = assert(p.outpost, "p.outpost missing")
			byOutpost[id] = byOutpost[id] or {}
			table.insert(byOutpost[id], entry)
		end
	end

	local WAGON_ONLY: { [string]: boolean } = {
		fisher_haven = true,
		mill_village = true,
		canyon_hamlet = true,
		lumber_hamlet = true,
		ember_caravanserai = true,
		hunters_camp = true,
	}

	it("give every outpost with a wagon one set and one wagon, on Data/Outposts' wagon spot", function()
		local count = 0
		for _, outpost in Outposts.list do
			local entries = byOutpost[outpost.id]
			local spot = outpost.wagon
			if not spot then
				expect(entries).toBeNil() -- the city's stable is its own station
				continue
			end
			count += 1
			local pieces: { [string]: number } = {}
			for _, entry in assert(entries, outpost.id) do
				local piece = assert(entry.placement.piece, "entry.placement.piece missing")
				pieces[piece] = (pieces[piece] or 0) + 1
				expect(entry.placement.map).toBe(outpost.map)
				-- a piece's own meshes are in the set's colours (its prefix names some)
				local prefix = assert(entry.geo.piece, "entry.geo.piece missing")
				local named = false
				for name in entry.geo.colors do
					named = named or string.sub(name, 1, #prefix) == prefix
				end
				expect(named).toBe(true)
			end
			-- all six pieces; the Fisher's Haven's own model has the stop's roof, board and signpost, the Mill Village
			-- and the settlements on the lands have buildings of their own: only the wagon
			local want = if WAGON_ONLY[outpost.id] then 0 else 1
			for _, name in { "brama", "stajnia", "tablica", "ognisko", "drogowskaz" } do
				expect(`{outpost.id} {name} {pieces[name] or 0}`).toBe(`{outpost.id} {name} {want}`)
			end
			expect(`{outpost.id} woz {pieces.woz}`).toBe(`{outpost.id} woz 1`)
			-- one wagon: the set's, where the outpost (and WagonService's marker) keeps it
			local x, z, rot = WorldModels.outpostWagon(outpost.id)
			expect(math.abs(assert(x, "x missing") - spot.x) < 0.2 and math.abs(assert(z, "z missing") - spot.z) < 0.2).toBe(
				true
			)
			local turn = (assert(rot, "rot missing") - spot.rot) % 360
			expect(math.min(turn, 360 - turn) < 0.2).toBe(true)
		end
		expect(count).toBe(11)
	end)

	-- 2026-12-26 (v03): world_outpost_lands_01, Data/WorldModels `looks`
	it("dress each land's pieces in its own look only, on the very ground of the piece and after it", function()
		local lookOf = { frostpeak = "mroz", ashen = "piach", coast = "morze", duskwood = "las" }
		local at: { [string]: number } = {}
		for i, entry in active do
			at[entry.placement.id] = i
		end
		local worn: { [string]: number } = {}
		for i, entry in active do
			local p = entry.placement
			if p.role ~= "outpost" then
				continue
			end
			local look = lookOf[p.map]
			expect(`{p.id} {p.look or look}`).toBe(`{p.id} {look}`)
			if not p.over then
				-- the set's own roofs in the land's colour
				if look and p.piece == "stajnia" then
					local want = WorldModelsData.looks[look].colors.dach or "#4B5A69"
					expect(`{p.id} {entry.geo.colors.posterunek_stajnia_dach}`).toBe(`{p.id} {want}`)
				end
				continue
			end
			local main = active[assert(at[p.over], p.over)]
			worn[look] = (worn[look] or 0) + 1
			expect(p.piece).toBe(`{look}_{main.placement.piece}`)
			expect(entry.geo.piece).toBe(`kraina_{look}_{main.placement.piece}_`)
			expect(at[p.over] < i).toBe(true)
			expect({ entry.place.x, entry.place.z, entry.place.rot }).toEqual({
				main.place.x,
				main.place.z,
				main.place.rot,
			})
			expect(p.ground).toEqual(main.placement.ground)
			expect(#p.pads == 0 and p.clear == nil and p.gate == nil).toBe(true)
			-- nothing of it stands in the gate's passage
			if main.placement.piece == "brama" then
				for _, c in entry.geo.collide do
					local x = if c.kind == "cyl"
						then math.abs(c.c[1]) - c.r
						else math.min(math.abs(c.x[1]), math.abs(c.x[2]))
					expect(x > 9.2).toBe(true)
				end
			end
		end
		expect(worn).toEqual({ mroz = 7, piach = 7, morze = 6, las = 7 })
	end)

	it("keep the wagoner, the landing, the respawn points, the merchant's stop and every NPC off the pieces", function()
		for _, outpost in Outposts.list do
			local entries = byOutpost[outpost.id]
			if not entries then
				continue
			end
			local ox, oz = squareOf(outpost.map)
			local points: { { number } } = {
				{ outpost.spot.x, outpost.spot.z, 2 },
				{ outpost.land.x, outpost.land.z, 3 },
			}
			local map = assert(Maps.get(outpost.map))
			table.insert(points, { map.spawn.x, map.spawn.z, 6 })
			local terrain = (Terrain.byMap :: any)[outpost.map]
			for _, r in (terrain and terrain.respawns or {}) :: { any } do
				table.insert(points, { r.x, r.z, 6 })
			end
			for _, stop in WanderingMerchant.spots do
				if stop.map == outpost.map then
					table.insert(points, { stop.x, stop.z, 4 })
				end
			end
			for _, npc in Npcs.list do
				if npc.map == outpost.map and npc.position then
					table.insert(points, { npc.position.x, npc.position.z, 2 })
				end
			end
			for _, entry in entries do
				for _, pt in points do
					local ok = offCollision(entry, pt[1] + ox, pt[2] + oz, pt[3])
					expect(`{entry.placement.id} {pt[1]},{pt[2]} {ok}`).toBe(
						`{entry.placement.id} {pt[1]},{pt[2]} true`
					)
				end
			end
		end
	end)

	it("keep the pieces besides the gate off the region's roads, the gate's posts beside its road", function()
		for _, entry in active do
			local p = entry.placement
			if p.role ~= "outpost" or p.piece == "brama" then
				continue
			end
			local ox, oz = squareOf(p.map)
			local roads = Areas.byMap[p.map].roads
			-- 2026-12-22: on a land of the map (the Mill Village): the land's own roads
			local land = if p.land then assert(Lands.get(p.land), p.land) else nil
			if land then
				ox, oz = land.x, land.z
				roads = LandTerrain.data(land.id).areas.roads
			end
			for _, pt in outline(entry, false) do
				for _, road in roads do
					expect(flatDist(road.points, pt[1] - ox, pt[2] - oz) > road.width / 2 + 1).toBe(true)
				end
			end
		end
	end)

	it(
		"block no generated Build of their maps (homes, camps, lairs, gathering scenes) but those they stand for",
		function()
			local maps: { [string]: { any } } = {}
			for _, entry in active do
				local p = entry.placement
				if p.role == "outpost" or p.sites then
					maps[p.map] = maps[p.map] or {}
					table.insert(maps[p.map], entry)
				end
			end
			for mapId, entries in maps do
				local ox, oz = squareOf(mapId)
				local builds = WorldGen.get(mapId).all()
				local names: { [string]: boolean } = {}
				for _, b in builds do
					names[b.name] = true
				end
				-- every Build a model stands for exists (a renamed generator Build would stay under the model)
				for name in
					WorldModels.replacedBuilds(mapId, function()
						return true
					end)
				do
					expect(`{mapId} {name} {names[name] == true}`).toBe(`{mapId} {name} true`)
				end
				local replaced = WorldModels.replacedBuilds(mapId, function()
					return true
				end)
				for _, b in builds do
					if replaced[b.name] then
						continue
					end
					-- R08: a tile of trees or lily pads (one Build per cell, at the cell's middle): none of its own
					-- pieces (the trees: the generators' clearings round the models; lily pads float, no collision)
					local points: { { number } } = { { b.at.x, b.at.z } }
					if b.tag == "trees" or b.tag == "pool" then
						points = {}
						if b.tag == "trees" then
							for _, piece in b.bp.pieces do
								local x, _, z = Kit.worldOf(b, piece.p[1], piece.p[2], piece.p[3])
								table.insert(points, { x, z })
							end
						end
					end
					for _, entry in entries do
						local hit = false
						local near: { { number } } = {} -- (inside a piece is inside the box round them all)
						for _, pt in points do
							if boxDist(walls(entry), pt[1] + ox, pt[2] + oz) <= 0 then
								table.insert(near, pt)
							end
						end
						for _, piece in footprint(entry) do
							for _, pt in near do
								-- (rock hanging over a Build does not touch it: the Moss Cave's veil, 16 high, under
								-- the arch of the bears' ravine)
								hit = hit or (piece.z[1] < 17 and inside(piece.pts, pt[1] + ox, pt[2] + oz))
							end
						end
						expect(`{entry.placement.id} {b.name} {hit}`).toBe(`{entry.placement.id} {b.name} false`)
					end
				end
			end
		end
	)

	it(
		"stand the three landmarks on their places: the hut over the marsh, the circle on the ridge, the watch's gate",
		function()
			local byId: { [string]: any } = {}
			for _, entry in active do
				byId[entry.placement.id] = entry
			end
			local hut = assert(byId.witch_hut, "byId.witch_hut missing")
			expect(hut.placement.map).toBe("duskwood")
			expect(hut.placement.ground.y ~= nil).toBe(true) -- on the marsh's water level, on stilts
			local circle = assert(byId.whisper_circle, "byId.whisper_circle missing")
			expect(circle.placement.map).toBe("meadows")
			local watch = assert(byId.ice_watch, "byId.ice_watch missing")
			expect(watch.placement.map).toBe("frostpeak")
			-- the sites they stand for are within their reach
			for _, entry in { hut, circle, watch } do
				local ox, oz = squareOf(entry.placement.map)
				local sites = Areas.byMap[entry.placement.map].sites :: any
				for _, name in entry.placement.sites do
					local site = assert(sites[name], name)
					local d = math.sqrt((site.x + ox - entry.place.x) ^ 2 + (site.z + oz - entry.place.z) ^ 2)
					expect(`{name} {d < 80}`).toBe(`{name} true`)
				end
			end
			-- the smoke of the hut's chimney is a client effect (TownFxController "smoke", tinted)
			local fx = assert(hut.geo.fx, "hut.geo.fx missing")
			local smoke = false
			for _, f in fx do
				smoke = smoke or (f.kind == "smoke" and f.color ~= nil)
			end
			expect(smoke).toBe(true)
		end
	)
end)

describe("World models: R08 monster camps", function()
	-- the camp groups standing in a camp's plaza (Ashen's packs at their home: Logic/AshenGen/Grounds; R10: the crags'
	-- five packs over four homes, two at the first, as the warcamp's; R11: the Golem Fields' five packs likewise at the
	-- lava forge)
	-- R12: the Burnt Ruins' four packs over three homes likewise at the burnt ruins
	local CAMP_HOME: { [string]: number } = { orc_camp = 2, wyvern_crags = 2, lava_forge = 2, burnt_ruins = 2 }
	for id, p in PREPARED do
		CAMP_HOME[id] = p.home or 1
	end
	local camps: { any } = {}
	for _, entry in active do
		if entry.placement.role == "camp" then
			table.insert(camps, entry)
		end
	end

	-- What a monster or a player cannot walk through: a collision piece rising over 3 studs from under 7 (a floor, a
	-- boardwalk or a step is walked on, a roof or a hut on stilts walked under; an enlarged boardwalk: its `deck`).
	local known: { [any]: { { { number } } } } = {}
	local function obstacles(entry: any): { { { number } } }
		if known[entry] then
			return known[entry]
		end
		local out = {}
		known[entry] = out
		for _, piece in footprint(entry) do
			if piece.z[2] > math.max(3, entry.placement.deck or 0) and piece.z[1] < 7 then
				table.insert(out, piece.pts)
			end
		end
		return out
	end

	-- The least distance from a world point to the obstacles of every camp (0 inside one).
	local function clearance(x: number, z: number, only: any?): number
		local best = math.huge
		for _, entry in camps do
			if only and entry ~= only then
				continue
			end
			for _, pts in obstacles(entry) do
				if boxDist(pts, x, z) >= best then
					continue -- (no nearer than what is known)
				end
				if inside(pts, x, z) then
					return 0
				end
				for i = 1, #pts do
					local a, b = pts[i], pts[i % #pts + 1]
					best = math.min(best, (TerrainLayers.segDist(a[1], a[2], b[1], b[2], x, z)))
				end
			end
		end
		return best
	end

	-- Every point of the straight walk from a to b (world) keeps `gap` studs off the camps' obstacles.
	local function walkClear(a: { number }, b: { number }, gap: number): boolean
		local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
		for k = 0, math.ceil(len) do
			local t = k / math.max(1, math.ceil(len))
			if clearance(a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t) < gap then
				return false
			end
		end
		return true
	end

	local function world(entry: any, bx: number, by: number): { number }
		local x, z = WorldModels.point(entry.place, bx, by)
		return { x, z }
	end

	it("stand the camps (nineteen, the prepared) at their grounds, each for its generator's camp", function()
		-- R08: five, R09: the haunted ruins, the dead oasis, the harpies' rocks, R10: the smugglers' wreck, the crab
		-- cove, the wyvern crags, R11: the mammoth graveyard, the desert tombs, the lava forge, R12: the burnt ruins,
		-- R13: the old quarry, the cave cliff; 2026-12-23: the dragon temple and the ice watch (landmarks before)
		expect(#camps).toBe(17 + 2 + prepared(nil, "camp"))
		local areas: { [string]: boolean } = {}
		for _, entry in camps do
			local p = entry.placement
			local camp = assert(p.camp, p.id)
			-- 2026-12-25: one main seat a ground, any other in a place the ground took in (Data/Areas/Absorbed); the
			-- basilisks' lair by the old road, whose own ground moved east, is a second seat of the Crags
			local square = assert(WorldLayout.offset(p.map))
			local absorbed = p.id == "basilisk_lair"
				or Areas.seatAt(p.map, entry.place.x - square.x, entry.place.z - square.z) ~= nil
			if not absorbed then
				expect(areas[camp.area]).toBeNil()
				areas[camp.area] = true
			end
			local area: any = nil
			for _, a in Areas.byMap[p.map].areas do
				if a.id == camp.area then
					area = a
				end
			end
			assert(area, camp.area)
			expect(table.find(area.kinds, camp.kind) ~= nil).toBe(true)
			local ox, oz = squareOf(p.map)
			local r = area.rect
			local x, z = entry.place.x - ox, entry.place.z - oz
			expect(x > r[1] and x < r[3] and z > r[2] and z < r[4]).toBe(true)
			-- R09: the harpies' rocks stand for no generated camp (the spires' forest and the Queen's nest stay round
			-- them; their own site, Data/Areas frostpeak harpyRocks)
			-- R10: nor do the wyvern crags (they stand where a terrain spire stood, Data/Terrain ashen; their own site,
			-- Data/Areas ashen wyvernCrags)
			local ready = PREPARED[p.id]
			local free = p.id == "harpy_rocks" or p.id == "wyvern_crags" or (ready ~= nil and ready.replaces == false)
			-- 2026-12-25: nor does a camp on a land (its generator draws none: Logic/LandGenCanyon)
			free = free or p.land ~= nil
			expect((#(p.replacesBuilds or {}) > 0 or free) and #(p.sites or {}) > 0).toBe(true)
			expect(campOf(entry) ~= nil).toBe(true)
			if not absorbed then
				expect(WorldModels.camp(camp.area).entry.placement.id).toBe(p.id)
			end
			-- the ground under the walls: a flat site (the trolls' village stands over the swamp's water on stilts;
			-- 2026-12-23: the later models' ground is judged as the server draws it, in the next spec)
			if not p.ground.y and not ready then
				local lo, hi = math.huge, -math.huge
				for _, pts in obstacles(entry) do
					for _, pt in pts do
						-- R13: the cave cliff's rock stands in the edge's cliff behind its face (the arc y = -0.0055 x^2,
						-- Blender): only its feet before the face stand on the courtyard's flat
						if p.id == "cave_cliff" then
							local bx, by = WorldModels.toLocal(entry.place, pt[1], pt[2])
							if by > -0.0055 * bx * bx - 4 then
								continue
							end
						end
						-- R13: and the old quarry's rim in the ground round its pit (Data/Terrain/meadows quarry `rim`):
						-- only its floor's and its terraces' feet on the pit's floor
						if p.id == "old_quarry" and MeadowsTerrain.quarryRadius(pt[1] - ox, pt[2] - oz) > 0.9 then
							continue
						end
						local h = assert(MapTerrain.height(p.map, pt[1] - ox, pt[2] - oz))
						lo, hi = math.min(lo, h), math.max(hi, h)
					end
				end
				expect(`{p.id} {hi - lo < 4}`).toBe(`{p.id} true`)
			end
		end
	end)

	-- What is wrong with a camp's ground as the server draws it (tests/DrawnGround: pads, own relief and holes in it),
	-- nil: nothing. A foot that stands on the ground hangs at most 1.5 over it
	-- (2026-12-23: in the art's size, so times the model's scale: a toads' root corner over the pond's bed, 1.43 there); the
	-- ground rises at most 4 over the base
	-- round the walls inside `flat` studs of the middle (past them the rock may stand in a slope; the model's own mounds
	-- are the art's); the walk plaza, gate, door stays within 1 of the base.
	local function groundFault(entry: any, flat: number, place: any?): string?
		local p, at = entry.placement, place or entry.place
		local ox, oz = squareOf(p.map)
		local base, ground = DrawnGround.of(entry, ox, oz, at)
		local relief = entry.geo.relief
		for _, piece in WorldModels.footprint(entry.geo, at) do
			if piece.z[2] <= 3 or piece.z[1] >= 7 then
				continue
			end
			for _, pt in piece.pts do
				local bx, by = WorldModels.toLocal(at, pt[1], pt[2])
				local h = ground(bx, by)
				if piece.z[1] <= 1 and h < piece.z[1] - 1.5 * (at.scale or 1) then
					return string.format("hangs %.1f over the ground at (%.0f, %.0f)", piece.z[1] - h, bx, by)
				end
				local own = relief and WorldModels.reliefHeight(relief, bx, by)
				if h > 4 and not own and bx * bx + by * by < flat * flat then
					return string.format("the ground %.1f over the base %.1f at (%.0f, %.0f)", h, base, bx, by)
				end
			end
		end
		local line = { p.camp.plaza[1], p.camp.gate, p.camp.door }
		for i = 1, 2 do
			for k = 0, 20 do
				local t = k / 20
				local h = ground(
					line[i][1] + (line[i + 1][1] - line[i][1]) * t,
					line[i][2] + (line[i + 1][2] - line[i][2]) * t
				)
				-- (`bowl`: the plaza lies that deep under the base, the way in goes down to it and never over the base)
				if h > 1 or h < -math.max(1, (PREPARED[p.id].bowl or 0) + 0.3) then
					return string.format("the walk in %.1f off the base", h)
				end
			end
		end
		return nil
	end

	it("stand on the ground as it is drawn, and the check catches a camp on a wrong place (2026-12-23)", function()
		for _, entry in camps do
			local ready = PREPARED[entry.placement.id]
			if ready then
				local fault = groundFault(entry, ready.flat or math.huge)
				expect(`{entry.placement.id}: {fault or "stands"}`).toBe(`{entry.placement.id}: stands`)
			end
			-- the same camp 40 studs off, in the slope beside its place, or without its pads (`bad`)
			if ready and ready.bad then
				local place = table.clone(entry.place)
				place.x += ready.bad[1]
				place.z += ready.bad[2]
				local other = table.clone(entry)
				if ready.bad[1] == 0 and ready.bad[2] == 0 then
					other.placement = table.clone(entry.placement)
					other.placement.pads = {}
				end
				local fault = groundFault(other, ready.flat or math.huge, place)
				expect(`{entry.placement.id} {fault ~= nil}`).toBe(`{entry.placement.id} true`)
			end
		end
	end)

	it("keep the plazas open and the walk from the plaza through the gate out before it", function()
		for _, entry in camps do
			local camp = entry.placement.camp
			for _, q in camp.plaza do
				local c = world(entry, q[1], q[2])
				for k = 0, 15 do
					local a = k * math.pi / 8
					for _, d in { 0, q[3] / 2, q[3] } do
						local ok = clearance(c[1] + math.cos(a) * d, c[2] + math.sin(a) * d) >= 1
						expect(`{entry.placement.id} plaza {ok}`).toBe(`{entry.placement.id} plaza true`)
					end
				end
			end
			local plaza = world(entry, camp.plaza[1][1], camp.plaza[1][2])
			local gate = world(entry, camp.gate[1], camp.gate[2])
			local door = world(entry, camp.door[1], camp.door[2])
			-- (2026-12-23: the ruins' plaza lies in the courtyard's west half: straight in through their narrow gate, then
			-- to it)
			local bend = plaza
			if entry.placement.id == "haunted_ruins" then
				local x, z = WorldModels.artPoint(entry.place, 0, -36)
				bend = { x, z }
			end
			expect(`{entry.placement.id} across {walkClear(plaza, bend, 1.5)}`).toBe(`{entry.placement.id} across true`)
			expect(`{entry.placement.id} in {walkClear(bend, gate, 1.5)}`).toBe(`{entry.placement.id} in true`)
			expect(`{entry.placement.id} out {walkClear(gate, door, 1.5)}`).toBe(`{entry.placement.id} out true`)
			-- the door is outside the walls: further from the middle than every obstacle the walk passed
			expect(clearance(door[1], door[2]) >= 3).toBe(true)
		end
	end)

	-- The record whose roads and kept-off places lie round a camp: its map's, or its land's (2026-12-25)
	local function groundOf(p: any): any
		local area = assert(Areas.areaById(p.camp.area), p.camp.area)
		return Areas.groundOf(Areas.byMap[p.map], area)
	end

	it("reach a road from the door before the gate (the trolls' village: the causeway from the north)", function()
		for _, entry in camps do
			local p = entry.placement
			local ox, oz = squareOf(p.map)
			local door = world(entry, p.camp.door[1], p.camp.door[2])
			if p.id == "troll_village" then
				-- the swamp has no road: the causeway of logs from the islands to the north ends at the boardwalk
				local Swamp = require("../src/shared/Logic/DuskwoodGen/Swamp") :: any
				local found = false
				for _, c in Swamp.CAUSEWAYS do
					for _, e in { { c[1], c[2], c[3], c[4] }, { c[3], c[4], c[1], c[2] } } do
						if math.sqrt((e[1] + ox - door[1]) ^ 2 + (e[2] + oz - door[2]) ^ 2) < 6 then
							found = true
							-- its deck keeps off the huts
							expect(walkClear({ e[1] + ox, e[2] + oz }, { e[3] + ox, e[4] + oz }, 2)).toBe(true)
						end
					end
				end
				expect(found).toBe(true)
				continue
			end
			-- the nearest point of the region's roads, walked to over walkable ground off every camp's walls
			local best, target = math.huge, { 0, 0 }
			for _, road in groundOf(p).roads do
				local pts = roadLine(road, ox, oz)
				for i = 1, #pts - 1 do
					local a, b = pts[i], pts[i + 1]
					local d, t = TerrainLayers.segDist(a[1], a[2], b[1], b[2], door[1], door[2])
					if d < best then
						best = d
						target = { a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t }
					end
				end
			end
			local way = PREPARED[p.id] and PREPARED[p.id].way
			if way then
				target = { way[1] + ox, way[2] + oz }
				best = math.sqrt((target[1] - door[1]) ^ 2 + (target[2] - door[2]) ^ 2)
			end
			expect(`{p.id} {best < 130}`).toBe(`{p.id} true`)
			-- a flood over a 4-stud grid (the warcamp's ramp down the plateau's edge is narrow) from the door to the
			-- road's nearest point
			local G, M = 4, 60
			local x0, z0 = math.min(door[1], target[1]) - M, math.min(door[2], target[2]) - M
			local w = math.ceil((math.max(door[1], target[1]) + M - x0) / G)
			local h = math.ceil((math.max(door[2], target[2]) + M - z0) / G)
			local function walk(i: number, j: number): boolean
				local x, z = x0 + i * G, z0 + j * G
				return MapTerrain.walkable(p.map, x - ox, z - oz, 2) and clearance(x, z) >= 1.5
			end
			local si, sj = math.floor((door[1] - x0) / G + 0.5), math.floor((door[2] - z0) / G + 0.5)
			local ti, tj = math.floor((target[1] - x0) / G + 0.5), math.floor((target[2] - z0) / G + 0.5)
			local seen: { [number]: boolean } = { [sj * (w + 1) + si] = true }
			local queue = { { si, sj } }
			local reached = false
			local head = 1
			while head <= #queue and not reached do
				local node = queue[head]
				head += 1
				for _, step in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
					local i, j = node[1] + step[1], node[2] + step[2]
					local k = j * (w + 1) + i
					if i >= 0 and j >= 0 and i <= w and j <= h and not seen[k] then
						seen[k] = true
						if math.abs(i - ti) <= 1 and math.abs(j - tj) <= 1 then
							reached = true
						elseif walk(i, j) then
							table.insert(queue, { i, j })
						end
					end
				end
			end
			expect(`{p.id} {reached}`).toBe(`{p.id} true`)
		end
	end)

	it("keep the camp group in the plaza and every other group off the walls", function()
		for _, entry in camps do
			local p = entry.placement
			local camp = assert(campOf(entry))
			local plaza = camp.plazas[1]
			local home = 0
			for _, e in SpawnerPlan.map(p.map, Spawns.byMap[p.map] or {}) do
				local x, z = e.origin.x - e.offset.x, e.origin.z - e.offset.z
				local d = math.sqrt((x - plaza[1]) ^ 2 + (z - plaza[2]) ^ 2)
				local fixed = e.data.post or e.data.lair ~= nil or e.data.variant ~= "normal"
				local homeHere = e.patrol and e.patrol.home and e.patrol.home.theme == "camp"
				if e.area and e.area.id == camp.area and (e.data.post or homeHere) and d < plaza[3] then
					home += 1
					-- its members stand inside the plaza (a pack's formation: AshenPatrol.PACK_RADIUS)
					local spread = if homeHere then AshenPatrol.PACK_RADIUS else e.data.radius
					expect(`{p.id} {d + spread <= plaza[3] + 0.01}`).toBe(`{p.id} true`)
					local lead = if homeHere then e.patrol.home.kind else e.data.kind
					expect(lead).toBe(camp.kind)
				elseif fixed then
					expect(`{e.data.id} {clearance(e.origin.x, e.origin.z, entry) >= 3}`).toBe(`{e.data.id} true`)
				end
			end
			-- one camp group (the warcamp: its home's two packs, as the drum yard's before it; CAMP_HOME)
			-- (2026-12-23: Ashen has more home packs than homes, the first homes are planned for two; the server gives a
			-- pack an empty home or a roaming group's place, MonsterService.packOrigin)
			local most = if p.map == "ashen" then 2 else CAMP_HOME[p.id] or 1
			expect(`{p.id} {home >= (if p.map == "ashen" then 1 else most) and home <= most}`).toBe(`{p.id} true`)
			-- the groups that roll a fresh spot (and the packs' loops) keep out of the area's avoid circles: those
			-- cover every wall of the camp with room to spare (AshenGen/Grounds.walkOk: 6 studs)
			local ox, oz = squareOf(p.map)
			for _, pts in obstacles(entry) do
				for _, pt in pts do
					local covered = false
					for _, c in groundOf(p).avoid do
						covered = covered or math.sqrt((pt[1] - ox - c.x) ^ 2 + (pt[2] - oz - c.z) ^ 2) < c.r - 6
					end
					expect(`{p.id} {covered}`).toBe(`{p.id} true`)
				end
			end
		end
	end)

	it(
		"stand clear of the other models, their quest places and props in the yard off the walls and the plaza",
		function()
			for _, entry in camps do
				for _, other in active do
					if other == entry then
						continue
					end
					-- 2026-12-23: the second file of the same art at the same origin (the giants' keep) is the camp itself
					if other.place.x == entry.place.x and other.place.z == entry.place.z then
						continue
					end
					local near = math.sqrt((other.place.x - entry.place.x) ^ 2 + (other.place.z - entry.place.z) ^ 2)
					if near > 400 then
						continue
					end
					for _, pt in outline(other, true) do
						expect(clearance(pt[1], pt[2], entry) > 10).toBe(true)
					end
				end
			end
			-- the quest anchors inside the camps and the generator's props they use (the goblins' totem, the cultists'
			-- cages) stand on open ground beside the plaza
			local byId: { [string]: any } = {}
			for _, entry in camps do
				byId[entry.placement.id] = entry
			end
			local checks = {
				{ "goblin_camp", "meadows", { "totem_goblin" }, { "GoblinTotem" } },
				{ "cult_village", "duskwood", { "dw_cage_1", "dw_cage_2" }, { "CultCage_1", "CultCage_2" } },
				{ "troll_village", "duskwood", { "dw_troll_hoard" }, {} },
			}
			for _, check in checks do
				local entry = assert(byId[check[1]], check[1])
				local ox, oz = squareOf(check[2])
				local camp = assert(campOf(entry))
				local plaza = camp.plazas[1]
				for _, id in check[3] do
					local a = assert(Areas.anchorById(id), id)
					expect(`{id} {clearance(a.x + ox, a.z + oz, entry) >= 2}`).toBe(`{id} true`)
					-- inside the camp: nearer its middle than its walls reach
					-- (50 studs of the art: an enlarged camp's walls stand further out)
					local reach = 50 * (entry.place.scale or 1)
					expect(math.sqrt((a.x + ox - entry.place.x) ^ 2 + (a.z + oz - entry.place.z) ^ 2) < reach).toBe(
						true
					)
				end
				for _, name in check[4] do
					local found = false
					for _, b in WorldGen.get(check[2]).all() do
						if b.name == name then
							found = true
							expect(`{name} {clearance(b.at.x + ox, b.at.z + oz, entry) >= 3}`).toBe(`{name} true`)
							local d = math.sqrt((b.at.x - plaza[1]) ^ 2 + (b.at.z - plaza[2]) ^ 2)
							expect(`{name} {d > plaza[3] + 2.5}`).toBe(`{name} true`)
						end
					end
					expect(`{name} {found}`).toBe(`{name} true`)
				end
			end
		end
	)
end)

describe("World models: R09 hunting grounds and the fisher's haven", function()
	local byId: { [string]: any } = {}
	for _, entry in active do
		byId[entry.placement.id] = entry
	end

	local function world(entry: any, bx: number, by: number): { number }
		local x, z = WorldModels.point(entry.place, bx, by)
		return { x, z }
	end

	-- The least distance from a world point to a placement's collision pieces rising over 3 studs from under 7 (0
	-- inside one).
	local function clearance(entry: any, x: number, z: number): number
		local best = math.huge
		for _, piece in footprint(entry) do
			if piece.z[2] > 3 and piece.z[1] < 7 then
				if inside(piece.pts, x, z) then
					return 0
				end
				local pts = piece.pts
				for i = 1, #pts do
					local a, b = pts[i], pts[i % #pts + 1]
					best = math.min(best, (TerrainLayers.segDist(a[1], a[2], b[1], b[2], x, z)))
				end
			end
		end
		return best
	end

	local function walkClear(entry: any, path: { { number } }, gap: number): boolean
		for i = 1, #path - 1 do
			local a, b = world(entry, path[i][1], path[i][2]), world(entry, path[i + 1][1], path[i + 1][2])
			local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
			for k = 0, math.ceil(len) do
				local t = k / math.max(1, math.ceil(len))
				if clearance(entry, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t) < gap then
					return false
				end
			end
		end
		return true
	end

	it("stand the three camps at their grounds and the haven on Toad Pond, standing for their places", function()
		local want = {
			haunted_ruins = { "duskwood", "camp", "duskwood_ruins" },
			dead_oasis = { "ashen", "camp", "ashen_flats" },
			harpy_rocks = { "frostpeak", "camp", "frostpeak_harpyrocks" },
			fisher_haven = { "meadows", "landmark", nil },
		}
		for id, w in want do
			local entry = assert(byId[id], id)
			local p = entry.placement
			expect(p.map).toBe(w[1])
			expect(p.role).toBe(w[2])
			if w[3] then
				expect(assert(p.camp).area).toBe(w[3])
			end
			-- the sites they stand for lie inside them
			local ox, oz = squareOf(p.map)
			for _, name in p.sites do
				local site = assert((Areas.byMap[p.map].sites :: any)[name], name)
				local d = math.sqrt((site.x + ox - entry.place.x) ^ 2 + (site.z + oz - entry.place.z) ^ 2)
				expect(`{id} {name} {d < 60 * (entry.place.scale or 1)}`).toBe(`{id} {name} true`)
			end
		end
		-- one procedural spire gave way to the rocks: no terrain spire stands in their footprint
		local rocks = byId.harpy_rocks
		local ox, oz = squareOf("frostpeak")
		for _, s in (Terrain.byMap :: any).frostpeak.spires do
			local bx, by = WorldModels.toLocal(rocks.place, s.x + ox, s.z + oz)
			local box = rocks.geo.box
			local outside = bx < box.min[1] - s.r
				or bx > box.max[1] + s.r
				or by < box.min[2] - s.r
				or by > box.max[2] + s.r
			expect(`{s.x},{s.z} {outside}`).toBe(`{s.x},{s.z} true`)
		end
	end)

	it("cut the terrain under the crypt's stairs and the oasis's basin (holes)", function()
		-- the pure rule the writer cuts by (World/WorldModelWriter.writeHole)
		local ellipse = { x = 0, y = 6, rx = 26, ry = 19, depth = 2.5, edge = 0.25 }
		expect(WorldModels.holeDepth(ellipse, 0, 6)).toBe(2.5)
		expect(WorldModels.holeDepth(ellipse, 26 * 0.7, 6)).toBe(2.5)
		local rim = WorldModels.holeDepth(ellipse, 26 * 0.9, 6)
		expect(rim > 0 and rim < 2.5).toBe(true)
		expect(WorldModels.holeDepth(ellipse, 26, 6)).toBe(0)
		expect(WorldModels.holeDepth(ellipse, 0, 6 + 19.5)).toBe(0)
		local rect = { x = 42, y = 33, rx = 5, ry = 8, depth = 5, rect = true }
		expect(WorldModels.holeDepth(rect, 46.9, 40.9)).toBe(5)
		expect(WorldModels.holeDepth(rect, 47.1, 33)).toBe(0)
		-- the ruins: the stairs' wedge and the landing inside the cut, its floor under the landing
		local ruins = byId.haunted_ruins
		local hole = assert(ruins.placement.holes)[1]
		local stairs = 0
		for _, c in ruins.geo.collide do
			if c.kind == "ramp" then
				stairs += 1
				for _, x in c.x do
					-- from a stud into the wedge (its first stud lies on the ground) to its end
					local top, foot = math.min(c.y[1], c.y[2]), math.max(c.y[1], c.y[2])
					expect(WorldModels.holeDepth(hole, x, top + 1.1) > 0).toBe(true)
					expect(WorldModels.holeDepth(hole, x, foot) > 0).toBe(true)
					-- the ground before the first step stays: a ditch there cut the stairs off (2026-12-23 audit)
					expect(WorldModels.holeDepth(hole, x, top)).toBe(0)
				end
				expect(-hole.depth < c.base).toBe(true)
				-- a walkable flight: under 1 in 2
				local run = math.abs(c.y[2] - c.y[1])
				expect(math.abs(c.z[2] - c.z[1]) / run < 0.5).toBe(true)
			end
		end
		expect(stairs).toBe(1)
		-- the oasis: the hole is WPISY's ellipse round the basin's middle, as deep as the basin's floor
		local oasis = byId.dead_oasis
		local basin = assert(oasis.placement.holes)[1]
		local s = oasis.place.scale or 1 -- (2026-12-23: enlarged; WPISY's numbers are the art's)
		for key, v in { x = 0, y = 6, rx = 26, ry = 19 } do
			expect(`{key} {math.abs((basin :: any)[key] - v * s) < 1e-6}`).toBe(`{key} true`)
		end
		expect(basin.depth >= 2.4 * s and basin.depth < 3 * s).toBe(true)
		-- no collision in the basin (the dried pond is walked over its cut terrain)
		for _, piece in footprint(oasis) do
			for _, pt in piece.pts do
				local bx, by = WorldModels.toLocal(oasis.place, pt[1], pt[2])
				expect(WorldModels.holeDepth(basin, bx, by) < 1).toBe(true)
			end
		end
	end)

	it("join the ramps' tops to the plateaus without a gap (harpies, wyverns)", function()
		-- 2026-12-23 audit: between the last wedge and the plateau's columns players fell through the visible rock into
		-- a pit with no way out. Every stud round the ramp's end holds a body up.
		local function topAt(geo: any, bx: number, by: number): number
			local best = 0
			for _, c in geo.collide do
				if c.kind == "cyl" then
					if (bx - c.c[1]) ^ 2 + (by - c.c[2]) ^ 2 <= c.r ^ 2 then
						best = math.max(best, c.z[2])
					end
				elseif c.kind == "box" or c.kind == "ramp" then
					local cx, cy = (c.x[1] + c.x[2]) / 2, (c.y[1] + c.y[2]) / 2
					local yaw = math.rad(c.yaw or 0)
					local dx, dy = bx - cx, by - cy
					local u = dx * math.cos(yaw) + dy * math.sin(yaw)
					local v = dy * math.cos(yaw) - dx * math.sin(yaw)
					local hx, hy = (c.x[2] - c.x[1]) / 2, (c.y[2] - c.y[1]) / 2
					if math.abs(u) <= math.abs(hx) and math.abs(v) <= math.abs(hy) then
						local t = (v + hy) / (2 * hy)
						local top = if c.kind == "ramp" then c.z[1] + (c.z[2] - c.z[1]) * t else c.z[2]
						best = math.max(best, top)
					end
				end
			end
			return best
		end
		for id, q in { harpy_rocks = { 21, 14, 14.6 }, wyvern_crags = { -23, 14, 16 } } do
			local geo = byId[id].geo
			local s = byId[id].place.scale or 1 -- (the points are the art's)
			-- towards the plateau (its middle at x 0) and either side along its edge
			for along = 0, 6 do
				for side = -4, 2 do
					local bx = q[1] - math.sign(q[1]) * along
					local top = topAt(geo, bx * s, (q[2] + side) * s)
					expect(`{id} {bx} {side} {top > q[3] * s - 2.2}`).toBe(`{id} {bx} {side} true`)
				end
			end
		end
	end)

	it("let players climb the harpies' ramp from the plaza to the plateau", function()
		local rocks = byId.harpy_rocks
		local s = rocks.place.scale or 1 -- (the heights below are the art's)
		local ramps = {}
		for _, c in rocks.geo.collide do
			if c.kind == "ramp" then
				table.insert(ramps, c)
			end
		end
		expect(#ramps).toBe(6)
		local plateau = 0
		for _, c in rocks.geo.collide do
			if
				c.kind == "box"
				and math.abs((c.x[1] + c.x[2]) / 2) < 10 * s
				and math.abs((c.y[1] + c.y[2]) / 2 - 8 * s) < 4 * s
			then
				plateau = math.max(plateau, c.z[2])
			end
		end
		expect(plateau > 13.5 * s and plateau < 15.5 * s).toBe(true)
		local lo, hi = math.huge, -math.huge
		for _, c in ramps do
			local run = math.abs(c.y[2] - c.y[1])
			local rise = math.abs(c.z[2] - c.z[1])
			expect(rise / run < 0.35).toBe(true) -- WPISY: at most about 1 in 7, gentle for every walker
			expect(c.x[2] - c.x[1] >= 6).toBe(true)
			lo, hi = math.min(lo, c.z[1], c.z[2]), math.max(hi, c.z[1], c.z[2])
			-- along its middle nothing higher than its surface stands over it (the rock's columns keep off)
			local cx, cy = (c.x[1] + c.x[2]) / 2, (c.y[1] + c.y[2]) / 2
			local yaw = math.rad(c.yaw or 0)
			for k = 0, 10 do
				local t = k / 10
				local ly = c.y[1] + (c.y[2] - c.y[1]) * t
				local top = c.z[1] + (c.z[2] - c.z[1]) * t
				local bx = cx - (ly - cy) * math.sin(yaw)
				local by = cy + (ly - cy) * math.cos(yaw)
				for _, o in rocks.geo.collide do
					if o.kind == "box" and not o.yaw then
						local over = bx > o.x[1] and bx < o.x[2] and by > o.y[1] and by < o.y[2]
						expect(over and o.z[2] > top + 0.6 and o.z[1] < top + 5).toBe(false)
					end
				end
			end
		end
		expect(lo).toBe(0)
		expect(math.abs(hi - 14.6 * s) < 0.2 * s).toBe(true)
	end)

	it("keep the camp groups in the open plazas and every group out of the haven", function()
		-- the plazas: the ruins' courtyard (2026-12-23: its west half, the Elite has the east one), the oasis's south
		-- field, the rocks' plaza A (WPISY; its west side)
		for id, q in { haunted_ruins = { -26, -24 }, dead_oasis = { 6, -36 }, harpy_rocks = { -7.5, -37.4 } } do
			local entry = byId[id]
			local camp = assert(campOf(entry), id)
			local x, z = WorldModels.artPoint(entry.place, q[1], q[2])
			local ox, oz = squareOf(entry.placement.map)
			expect(math.abs(camp.plazas[1][1] + ox - x) < 0.01 and math.abs(camp.plazas[1][2] + oz - z) < 0.01).toBe(
				true
			)
		end
		local haven = byId.fisher_haven
		local box = haven.geo.box
		for _, e in SpawnerPlan.map("meadows", Spawns.byMap.meadows or {}) do
			local bx, by = WorldModels.toLocal(haven.place, e.origin.x, e.origin.z)
			local inHaven = bx > box.min[1] - 8 and bx < box.max[1] + 8 and by > box.min[2] - 8 and by < box.max[2] + 8
			expect(`{e.data.id} {inHaven}`).toBe(`{e.data.id} false`)
		end
	end)

	it("open the haven to its road: from the road's end by the wagon stop to the jetty's root", function()
		local haven = byId.fisher_haven
		local ox, oz = squareOf("meadows")
		local road = Areas.byMap.meadows.roads[#Areas.byMap.meadows.roads]
		local n = #road.points
		local stop = world(haven, 26, -80)
		expect(math.sqrt((road.points[n - 1] + ox - stop[1]) ^ 2 + (road.points[n] + oz - stop[2]) ^ 2) < 1).toBe(true)
		expect(walkClear(haven, { { 26, -80 }, { 26, -46 }, { 14, -34 }, { 2, -26 }, { 0, -8 }, { 0, 28 } }, 1.5)).toBe(
			true
		)
		-- the fisher on the porch, the angler at the jetty's root: off the collision, on its levelled land
		for _, name in { "fisher", "angler" } do
			local spot = (Areas.byMap.meadows.npcSpots :: any)[name]
			expect(clearance(haven, spot.x + ox, spot.z + oz) >= 2).toBe(true)
		end
		-- the net quest's place on the shore, off the cottage
		local net = assert(Areas.anchorById("net_shore"))
		expect(clearance(haven, net.x + ox, net.z + oz) >= 2).toBe(true)
	end)

	it("stop the wagon beside the end of the haven's road, off its floor, the way from it to the bay free", function()
		local haven = byId.fisher_haven
		local outpost = assert(Outposts.byId.fisher_haven, "fisher_haven")
		local ox, oz = squareOf("meadows")
		local road = Areas.byMap.meadows.roads[#Areas.byMap.meadows.roads]
		local n = #road.points
		local ex, ez = road.points[n - 1], road.points[n]
		for _, p in { outpost.spot, outpost.land, outpost.wagon } :: { any } do
			expect(math.sqrt((p.x - ex) ^ 2 + (p.z - ez) ^ 2) < 20).toBe(true)
			-- off the haven's own collision
			expect(clearance(haven, p.x + ox, p.z + oz) >= 4).toBe(true)
		end
		expect(flatDist(road.points, outpost.spot.x, outpost.spot.z) > road.width / 2).toBe(true)
		-- the player lands on the way the road's test walks into the haven, clear of the wagon's collision
		for _, entry in active do
			if entry.placement.outpost == "fisher_haven" then
				local path =
					{ { ex + ox, ez + oz }, { outpost.land.x + ox, outpost.land.z + oz }, world(haven, 26, -46) }
				for i = 1, #path - 1 do
					for k = 0, 10 do
						local t = k / 10
						local x = path[i][1] + (path[i + 1][1] - path[i][1]) * t
						local z = path[i][2] + (path[i + 1][2] - path[i][2]) * t
						expect(offCollision(entry, x, z, 3)).toBe(true)
					end
				end
			end
		end
	end)

	it("give the jetty its four fishing spots on the deck over the water", function()
		local haven = byId.fisher_haven
		local spots = WorldModels.fishingSpots("meadows")
		expect(#spots).toBe(4)
		local ox, oz = squareOf("meadows")
		local nodes = 0
		local MeadowsGen = require("../src/shared/Logic/MeadowsGen") :: any
		for _, s in spots do
			expect(s.kind).toBe("fishing_meadows")
			-- over the pond's water, at the deck's height (3 over the water level)
			local level = assert(MapTerrain.water("meadows", s.x, s.z))
			expect(level > (MapTerrain.height("meadows", s.x, s.z) or 0)).toBe(true)
			expect(math.abs(s.y - (level + 3)) < 0.01).toBe(true)
			-- on a deck's slab (a box whose top is the deck)
			local onDeck = false
			for _, c in haven.geo.collide do
				if c.kind == "box" and c.z[2] == 3 then
					local bx, by = WorldModels.toLocal(haven.place, s.x + ox, s.z + oz)
					onDeck = onDeck
						or (bx > c.x[1] + 0.5 and bx < c.x[2] - 0.5 and by > c.y[1] + 0.5 and by < c.y[2] - 0.5)
				end
			end
			expect(onDeck).toBe(true)
			-- the buoys float off the decks
			for _, b in require("../src/shared/Logic/FishingSpots").buoys(s.x, s.z, s.face) do
				local bx, by = WorldModels.toLocal(haven.place, b[1] + ox, b[2] + oz)
				for _, c in haven.geo.collide do
					if c.kind == "box" and not c.yaw then
						local over = bx > c.x[1] - 0.5 and bx < c.x[2] + 0.5 and by > c.y[1] - 0.5 and by < c.y[2] + 0.5
						expect(over).toBe(false)
					end
				end
			end
			for _, node in MeadowsGen.nodes() do
				if node.kind == s.kind and node.x == s.x and node.z == s.z then
					nodes += 1
				end
			end
		end
		expect(nodes).toBe(4)
	end)

	it("keep clear of every other model and its pads", function()
		for _, id in { "haunted_ruins", "dead_oasis", "harpy_rocks", "fisher_haven" } do
			local entry = byId[id]
			for _, other in active do
				if other == entry or other.placement.map ~= entry.placement.map then
					continue
				end
				if id == "fisher_haven" and other.placement.outpost == "fisher_haven" then
					continue -- its own wagon by its road's end (the wagon stop's test above)
				end
				expect(`{id} {other.placement.id} {apart(entry, other, 10)}`).toBe(`{id} {other.placement.id} true`)
			end
		end
		-- the quests' places moved with them: the caravan's chest in the oasis's caravan rest, the third dry well
		-- by its well
		local oasis = byId.dead_oasis
		local ox, oz = squareOf("ashen")
		local chest = assert(Areas.anchorById("caravan_chest"))
		expect(clearance(oasis, chest.x + ox, chest.z + oz) >= 2).toBe(true)
		local well = assert(Areas.anchorById("ash_well_3"))
		local w = { WorldModels.artPoint(oasis.place, 31, 3) }
		local d = math.sqrt((well.x + ox - w[1]) ^ 2 + (well.z + oz - w[2]) ^ 2)
		expect(d > 3.3 and d < 9).toBe(true)
	end)
end)

describe("World models: the Ruins of the Dragon Temple", function()
	local temple: any = nil
	for _, entry in active do
		if entry.placement.id == "dragon_temple" then
			temple = entry
		end
	end
	local ox, oz = squareOf("frostpeak")

	-- The least distance from a world point standing on `ground` (0: the snow, 9: the floor) to the temple's collision
	-- pieces rising over it from under `top` (0 inside one).
	local function clearance(x: number, z: number, ground: number, top: number): number
		local best = math.huge
		for _, piece in footprint(temple) do
			if piece.z[2] > ground + 0.5 and piece.z[1] < top then
				if inside(piece.pts, x, z) then
					return 0
				end
				local pts = piece.pts
				for i = 1, #pts do
					local a, b = pts[i], pts[i % #pts + 1]
					best = math.min(best, (TerrainLayers.segDist(a[1], a[2], b[1], b[2], x, z)))
				end
			end
		end
		return best
	end

	it("stands for the generated sanctuary on the second terrace, its stairs towards the main road", function()
		expect(temple ~= nil).toBe(true)
		local p = temple.placement
		expect(p.map).toBe("frostpeak")
		expect(p.role).toBe("camp") -- 2026-12-23: the dragonspawn's seat
		expect(table.find(p.replacesBuilds, "sanctuary") ~= nil).toBe(true)
		local site = (Areas.byMap.frostpeak.sites :: any).sanctuary
		local bx, by = WorldModels.toLocal(temple.place, site.x + ox, site.z + oz)
		local box = temple.geo.box
		expect(bx > box.min[1] and bx < box.max[1] and by > box.min[2] and by < box.max[2]).toBe(true)
		-- the path's end (Blender y -64) nearer the main road than the back wall, the road ahead of it
		local road = Areas.byMap.frostpeak.roads[1]
		local fx, fz = WorldModels.artPoint(temple.place, 0, -64)
		local bx2, bz2 = WorldModels.artPoint(temple.place, 0, 36)
		local front = flatDist(road.points, fx - ox, fz - oz)
		expect(front < flatDist(road.points, bx2 - ox, bz2 - oz)).toBe(true)
		expect(front < 90).toBe(true)
		-- no monster group stands on the platform or the stairs
		local map = assert(Maps.get("frostpeak"))
		for _, s in require("../src/shared/Logic/AreaSpawns").region(Areas.byMap.frostpeak, map.size) do
			local gx, gy = WorldModels.toLocal(temple.place, s.position.x + ox, s.position.z + oz)
			local onIt = gx > box.min[1] - 8 and gx < box.max[1] + 8 and gy > box.min[2] - 8 and gy < box.max[2] + 8
			expect(onIt).toBe(false)
		end
	end)

	it("lets players climb the stairs onto the floor and keeps the dais reachable", function()
		local s = temple.place.scale or 1 -- (2026-12-23: enlarged; the numbers below are the art's)
		local floor, flight = 0, nil
		for _, c in temple.geo.collide do
			if c.kind == "box" and c.x[1] <= -30 * s and c.x[2] >= 30 * s then
				floor = c.z[2]
			elseif c.kind == "ramp" and c.x[1] <= -10 * s and c.x[2] >= 10 * s then
				flight = c
			end
		end
		expect(floor).toBe(9 * s)
		local f = assert(flight, "the stairs' flight")
		expect(f.z[1]).toBe(0)
		expect(f.z[2]).toBe(floor)
		expect(math.abs(f.z[2] - f.z[1]) / math.abs(f.y[2] - f.y[1]) <= 0.5).toBe(true)
		-- the aisle from the stairs' top to the dais's first step keeps its 6 studs free over the floor
		for y = -16, 6, 1 do
			local x, z = WorldModels.artPoint(temple.place, 0, y)
			expect(clearance(x, z, 9 * s, 9 * s + 6) >= 3 * s).toBe(true)
		end
	end)

	it("keeps the colossus's quest place before the stairs, between the baskets of cold fire", function()
		local anchor = assert(Areas.anchorById("temple_colossus"))
		local bx, by = WorldModels.artLocal(temple.place, anchor.x + ox, anchor.z + oz)
		expect(math.abs(bx) < 8 and by < -34.75 and by > -42).toBe(true)
		expect(clearance(anchor.x + ox, anchor.z + oz, 0, 8) >= 2).toBe(true)
	end)

	it("keeps clear of every other model and its pads", function()
		for _, other in active do
			if other == temple or other.placement.map ~= "frostpeak" then
				continue
			end
			expect(`{other.placement.id} {apart(temple, other, 10)}`).toBe(`{other.placement.id} true`)
		end
	end)
end)

describe("World models: R10 (the smugglers' wreck, the crab cove, the trappers' camp, the wyvern crags)", function()
	local byId: { [string]: any } = {}
	for _, entry in active do
		byId[entry.placement.id] = entry
	end
	local IDS = { "smuggler_wreck", "crab_cove", "trapper_camp", "wyvern_crags" }

	it("stand at their sites, the coast's two for the generator's placeholders", function()
		for _, w in
			{
				{ "smuggler_wreck", "coast", "camp", "coast_wreck" },
				{ "crab_cove", "coast", "camp", "coast_crabcove" },
				{ "trapper_camp", "frostpeak", "landmark" },
				{ "wyvern_crags", "ashen", "camp", "ashen_crags" },
			}
		do
			local entry = assert(byId[w[1]], w[1])
			local p = entry.placement
			expect(p.map).toBe(w[2])
			expect(p.role).toBe(w[3])
			if w[4] then
				expect(assert(p.camp).area).toBe(w[4])
			end
			local ox, oz = squareOf(p.map)
			for i, name in p.sites do
				local site = assert((Areas.byMap[p.map].sites :: any)[name], name)
				local d = math.sqrt((site.x + ox - entry.place.x) ^ 2 + (site.z + oz - entry.place.z) ^ 2)
				if i == 1 then
					expect(`{w[1]} {name} {d < 1}`).toBe(`{w[1]} {name} true`)
				else
					-- a further site only carries an avoid circle for a corner of the model: it lies inside the model's box
					local bx, by = WorldModels.toLocal(entry.place, site.x + ox, site.z + oz)
					local box = entry.geo.box
					local inside = bx >= box.min[1] and bx <= box.max[1] and by >= box.min[2] and by <= box.max[2]
					expect(`{w[1]} {name} {inside}`).toBe(`{w[1]} {name} true`)
				end
			end
		end
		expect(table.find(byId.smuggler_wreck.placement.replacesBuilds, "smugglerWreck") ~= nil).toBe(true)
		expect(table.find(byId.crab_cove.placement.replacesBuilds, "crabCove") ~= nil).toBe(true)
		-- the crags stand where a terrain spire stood (Data/Terrain ashen: its entry kept, flat, for the others' seeds)
		local crags = byId.wyvern_crags
		local ox, oz = squareOf("ashen")
		for _, s in (Terrain.byMap :: any).ashen.spires do
			if s.r > 0 then
				local bx, by = WorldModels.toLocal(crags.place, s.x + ox, s.z + oz)
				local box = crags.geo.box
				local inBox = bx > box.min[1] + s.r
					and bx < box.max[1] - s.r
					and by > box.min[2] + s.r
					and by < box.max[2] - s.r
				expect(`{s.x},{s.z} {inBox}`).toBe(`{s.x},{s.z} false`)
			end
		end
	end)

	it("keep the camp groups' plazas at WPISY's open ground", function()
		-- the wreck's beach before the bow, the sand by the cove's west burrow, the crags' foot plaza
		for id, q in { smuggler_wreck = { 46, -35 }, crab_cove = { -28.7, -27.4 }, wyvern_crags = { 29, -40.5 } } do
			local entry = byId[id]
			local camp = assert(campOf(entry), id)
			local x, z = WorldModels.artPoint(entry.place, q[1], q[2])
			local ox, oz = squareOf(entry.placement.map)
			expect(math.abs(camp.plazas[1][1] + ox - x) < 0.01 and math.abs(camp.plazas[1][2] + oz - z) < 0.01).toBe(
				true
			)
		end
	end)

	it("give the trappers' camp its four stools by the ice holes (WPISY A..D)", function()
		local camp = byId.trapper_camp
		local spots = WorldModels.fishingSpots("frostpeak")
		expect(#spots).toBe(4)
		local ox, oz = squareOf("frostpeak")
		local holes = { { -22, 16 }, { 2, 25 }, { 22, 14 }, { 38, 30 } }
		for i, s in spots do
			expect(s.kind).toBe("fishing_frostpeak")
			expect(s.y).toBe(22) -- on the ice (Data/Terrain/frostpeak ICE_Y)
			local hole = assert(s.hole, "s.hole missing")
			expect(hole.r).toBe(1.3)
			local bx, by = WorldModels.toLocal(camp.place, hole.x + ox, hole.z + oz)
			expect(math.abs(bx - holes[i][1]) < 0.3 and math.abs(by - holes[i][2]) < 0.3).toBe(true)
			-- no collision over the stool or the hole
			for _, pt in { { s.x, s.z }, { hole.x, hole.z } } do
				expect(offCollision(camp, pt[1] + ox, pt[2] + oz, 0.5)).toBe(true)
			end
		end
	end)

	it("keep clear of every other model and its pads", function()
		for _, id in IDS do
			local entry = byId[id]
			for _, other in active do
				if other == entry or other.placement.map ~= entry.placement.map then
					continue
				end
				expect(`{id} {other.placement.id} {apart(entry, other, 10)}`).toBe(`{id} {other.placement.id} true`)
			end
		end
	end)
end)

describe(
	"World models: R11 (the cape's lighthouse, the mammoth graveyard, the desert tombs, the lava forge)",
	function()
		local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
		local byId: { [string]: any } = {}
		for _, entry in active do
			byId[entry.placement.id] = entry
		end
		local IDS = { "cape_lighthouse", "mammoth_graveyard", "desert_tombs", "lava_forge" }

		-- The least distance from a world point to the placement's collision rising over 3 studs from under 7 (0 inside).
		local function wallGap(entry: any, x: number, z: number): number
			local best = math.huge
			for _, piece in footprint(entry) do
				if piece.z[2] > 3 and piece.z[1] < 7 then
					if inside(piece.pts, x, z) then
						return 0
					end
					local pts = piece.pts
					for i = 1, #pts do
						local a, b = pts[i], pts[i % #pts + 1]
						best = math.min(best, (TerrainLayers.segDist(a[1], a[2], b[1], b[2], x, z)))
					end
				end
			end
			return best
		end

		it("stand at their sites for the generators' builds there", function()
			for _, w in
				{
					{ "cape_lighthouse", "coast", "landmark", nil, "Lighthouse" },
					{ "mammoth_graveyard", "frostpeak", "camp", "frostpeak_pass", "mammothGraveyard" },
					{ "desert_tombs", "ashen", "camp", "ashen_tombs", nil }, -- (2026-12-25: on a land, no generated build)
					{ "lava_forge", "ashen", "camp", "ashen_golemfields", "Bridge_1_stone" },
				} :: { { any } }
			do
				local entry = assert(byId[w[1]], w[1])
				local p = entry.placement
				expect(p.map).toBe(w[2])
				expect(p.role).toBe(w[3])
				if w[4] then
					expect(assert(p.camp).area).toBe(w[4])
				end
				if w[5] then
					expect(table.find(p.replacesBuilds, w[5]) ~= nil).toBe(true)
				end
				local ox, oz = squareOf(p.map)
				for _, name in p.sites do
					local site = assert((Areas.byMap[p.map].sites :: any)[name], name)
					local d = math.sqrt((site.x + ox - entry.place.x) ^ 2 + (site.z + oz - entry.place.z) ^ 2)
					expect(`{w[1]} {name} {d < 1}`).toBe(`{w[1]} {name} true`)
				end
			end
			-- the graveyard stands for the tusk arch over the road too
			expect(table.find(byId.mammoth_graveyard.placement.replacesBuilds, "TuskArch") ~= nil).toBe(true)
		end)

		it("keep the camp groups' plazas at WPISY's open ground", function()
			-- the graveyard's snow between the great skull's tusks (2026-12-23, twice the size: the field inside the gate,
			-- -5, -30, holds a circle of 8 at most), the tombs' forecourt, the forge's courtyard
			for id, q in { mammoth_graveyard = { 0.4, -10.6 }, desert_tombs = { 0, 0 }, lava_forge = { -2, -14 } } do
				local entry = byId[id]
				local camp = assert(campOf(entry), id)
				local x, z = WorldModels.artPoint(entry.place, q[1], q[2])
				local ox, oz = squareOf(entry.placement.map)
				expect(math.abs(camp.plazas[1][1] + ox - x) < 0.01 and math.abs(camp.plazas[1][2] + oz - z) < 0.01).toBe(
					true
				)
			end
		end)

		it("give the lighthouse's jetty head its two deep-water spots over the sea", function()
			local lighthouse = byId.cape_lighthouse
			local ox, oz = squareOf("coast")
			local T = RegionTerrain.get("coast")
			local mine = 0
			for _, s in WorldModels.fishingSpots("coast") do
				if s.id == "cape_lighthouse" then
					mine += 1
					expect(s.kind).toBe("fishing_coast_deep")
					expect(T.isWater(s.x, s.z)).toBe(true)
					local bx, by = WorldModels.toLocal(lighthouse.place, s.x + ox, s.z + oz)
					expect(bx > 66 and bx < 71 and math.abs(by) < 2).toBe(true)
					-- on the deck, nothing over it
					for _, piece in footprint(lighthouse) do
						if inside(piece.pts, s.x + ox, s.z + oz) then
							expect(piece.z[2] <= lighthouse.placement.fishing.deck + 0.5).toBe(true)
						end
					end
				end
			end
			expect(mine).toBe(2)
		end)

		it("keep the graveyard's carver by the road outside its rim, the tusk quest's place by its gate", function()
			local entry = byId.mammoth_graveyard
			local ox, oz = squareOf("frostpeak")
			local gunnar = assert((Areas.byMap.frostpeak.npcSpots :: any).bonecarver, "bonecarver spot missing")
			local near = math.huge
			for _, pt in outline(entry, true) do
				near = math.min(near, math.sqrt((pt[1] - ox - gunnar.x) ^ 2 + (pt[2] - oz - gunnar.z) ^ 2))
			end
			expect(near > 20).toBe(true)
			-- the gate faces the tundra road east: Gunnar stands between them
			local gx, gz = WorldModels.artPoint(entry.place, 0, -50)
			expect(gx - ox < gunnar.x).toBe(true)
			expect(math.abs(gz - oz - gunnar.z) < 4).toBe(true)
			local anchor = assert(Areas.anchorById("fp_tusk_arch"))
			expect(offCollision(entry, anchor.x + ox, anchor.z + oz, 2)).toBe(true)
			expect(math.sqrt((anchor.x + ox - gx) ^ 2 + (anchor.z + oz - gz) ^ 2) < 20).toBe(true)
		end)

		it(
			"run the road to the ruins over the forge's bridge, off its walls, and keep the Fire Vein open under it",
			function()
				local entry = byId.lava_forge
				local p = entry.placement
				expect(p.throughRoad).toBe(9)
				local ox, oz = squareOf("ashen")
				local T = RegionTerrain.get("ashen")
				local scale = entry.place.scale or 1 -- (2026-12-23: enlarged; the numbers below are the art's)
				-- the road's one crossing of the lava is at the bridge's middle (Blender (0, 18))
				local crossings = 0
				for _, c in T.crossings() do
					if c.road == p.throughRoad then
						crossings += 1
						local bx, by = WorldModels.toLocal(entry.place, c.x + ox, c.z + oz)
						expect(math.abs(bx) < 3 and math.abs(by - 18 * scale) < 3).toBe(true)
					end
				end
				expect(crossings).toBe(1)
				-- every stud of the road inside the model keeps a stud off its walls
				local pts = roadLine(Areas.byMap.ashen.roads[p.throughRoad], ox, oz)
				local box = entry.geo.box
				local walked = 0
				for i = 1, #pts - 1 do
					local a, b = pts[i], pts[i + 1]
					local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
					for k = 0, math.ceil(len) do
						local t = k / math.ceil(len)
						local x, z = a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t
						local bx, by = WorldModels.toLocal(entry.place, x, z)
						if bx > box.min[1] and bx < box.max[1] and by > box.min[2] and by < box.max[2] then
							walked += 1
							expect(`{math.floor(bx)},{math.floor(by)} {wallGap(entry, x, z) >= 1}`).toBe(
								`{math.floor(bx)},{math.floor(by)} true`
							)
						end
					end
				end
				expect(walked > 150).toBe(true)
				-- the lower Fire Vein through the channel: lava on the map, the model's hole open over it
				local hole = assert(p.holes)[1]
				local found = false
				for i, river in assert((Terrain.byMap :: any).ashen.lava).rivers do
					if river.id ~= "fireVeinLow" then
						continue
					end
					found = true
					local line = T.lavaLine(i)
					local s = 0
					while s <= line.length do
						local x, z = TerrainLayers.pointAt(line, s)
						local bx, by = WorldModels.toLocal(entry.place, x + ox, z + oz)
						if bx > -60 * scale and bx < 56 * scale then
							expect(T.lava(x, z) ~= nil).toBe(true)
							expect(`{math.floor(bx)},{math.floor(by)} {WorldModels.holeDepth(hole, bx, by) > 0}`).toBe(
								`{math.floor(bx)},{math.floor(by)} true`
							)
						end
						s += 4
					end
				end
				expect(found).toBe(true)
			end
		)

		it("keep clear of every other model and its pads", function()
			for _, id in IDS do
				local entry = byId[id]
				for _, other in active do
					if other == entry or other.placement.map ~= entry.placement.map then
						continue
					end
					expect(`{id} {other.placement.id} {apart(entry, other, 10)}`).toBe(`{id} {other.placement.id} true`)
				end
			end
		end)
	end
)

describe("World models: R12 (the giants' statues, the burnt ruins, the misty crossroads)", function()
	local PassTerrain = require("../src/shared/Logic/PassTerrain")
	local Passes = require("../src/shared/Data/Terrain/Passes")
	local WayDangers = require("../src/shared/Data/WayDangers")
	local byId: { [string]: any } = {}
	for _, entry in active do
		byId[entry.placement.id] = entry
	end
	local IDS = { "giant_statues", "burnt_ruins", "misty_crossroads" }

	-- The least distance from a world point to the placement's collision rising over 3 studs from under 7 and over its
	-- walked floors (`deck`) (0 inside).
	local function wallGap(entry: any, x: number, z: number): number
		local best = math.huge
		local deck = entry.placement.deck or -math.huge
		for _, piece in footprint(entry) do
			if piece.z[2] > 3 and piece.z[1] < 7 and piece.z[2] > deck then
				if inside(piece.pts, x, z) then
					return 0
				end
				local pts = piece.pts
				for i = 1, #pts do
					local a, b = pts[i], pts[i % #pts + 1]
					best = math.min(best, (TerrainLayers.segDist(a[1], a[2], b[1], b[2], x, z)))
				end
			end
		end
		return best
	end

	-- Every stud of a region's road inside the model's bowl or walls (Blender radius `r`), as world points with their
	-- Blender points.
	local function roadInside(entry: any, road: any, r: number): { { number } }
		local ox, oz = squareOf(entry.placement.map)
		local pts = roadLine(road, ox, oz)
		local out = {}
		for i = 1, #pts - 1 do
			local a, b = pts[i], pts[i + 1]
			local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
			for k = 0, math.ceil(len) do
				local t = k / math.ceil(len)
				local x, z = a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t
				local bx, by = WorldModels.toLocal(entry.place, x, z)
				if math.sqrt(bx * bx + by * by) < r then
					table.insert(out, { x, z, bx, by })
				end
			end
		end
		return out
	end

	it("stand for the generators' builds and places there", function()
		for _, w in
			{
				{ "giant_statues", "frostpeak", "pass", {} },
				{ "burnt_ruins", "ashen", "camp", { "ruinsGate", "ruinsSquare", "BurntHouse_1", "BurntHouse_4" } },
				{ "misty_crossroads", "duskwood", "landmark", { "wayShrine", "CrookedSign" } },
			}
		do
			local entry = assert(byId[w[1]], w[1])
			local p = entry.placement
			expect(p.map).toBe(w[2])
			expect(p.role).toBe(w[3])
			local present: { [string]: boolean } = {}
			for _, b in WorldGen.get(p.map).all() do
				present[b.name] = true
			end
			for _, name in w[4] do
				expect(`{w[1]} {name} {table.find(p.replacesBuilds, name) ~= nil}`).toBe(`{w[1]} {name} true`)
			end
			for _, name in p.replacesBuilds or {} do
				expect(`{w[1]} {name} {present[name] == true}`).toBe(`{w[1]} {name} true`)
			end
		end
		-- the gallows went with its site (nothing shaped like a gallows), the signpost's place is the totem's
		expect((Areas.byMap.duskwood.sites :: any).gallows).toBeNil()
		for _, b in WorldGen.get("duskwood").all() do
			expect(b.name ~= "gallows").toBe(true)
		end
		-- the burnt ruins' square and gate: the model's origin and its bridge's foot
		local ruins = byId.burnt_ruins
		local sites = Areas.byMap.ashen.sites :: any
		local ox, oz = squareOf("ashen")
		expect(
			math.abs(sites.ruinsSquare.x + ox - ruins.place.x) < 1
				and math.abs(sites.ruinsSquare.z + oz - ruins.place.z) < 1
		).toBe(true)
		local gx, gy = WorldModels.artLocal(ruins.place, sites.ruinsGate.x + ox, sites.ruinsGate.z + oz)
		expect(math.abs(gx) < 3 and math.abs(gy + 66) < 3).toBe(true)
	end)

	it(
		"stand the giants on the pass's top: the summit level with its floor, the hut past it, the giant on the plaza",
		function()
			local entry = byId.giant_statues
			local way = wayOf("szlak_olbrzymow")
			local pass = assert(PassTerrain.get("szlak_olbrzymow"))
			local shape = Passes.szlak_olbrzymow
			-- point 11 on the line 10 -> 12: the giants stand straight along the way, the road between them
			local a, b, c = way.pts[10], way.pts[11], way.pts[12]
			expect(math.abs((b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1])) < 1).toBe(true)
			expect(math.abs(entry.place.x - b[1]) < 0.01 and math.abs(entry.place.z - b[2]) < 0.01).toBe(true)
			local s11 = pass.at({ 11, 0 })
			-- the floor level with the plate's top (80) from the cleft to past the hut, the hollow as wide as the plate
			local scale = entry.place.scale or 1 -- (2026-12-23: enlarged; the numbers below are the art's)
			for y = -48, 74, 2 do
				expect(math.abs(pass.floorAt(s11 + y * scale) - 80) < 0.01).toBe(true)
			end
			for y = -36, 66, 2 do
				expect(pass.halfAt(s11 + y * scale) >= 65 * scale).toBe(true)
			end
			-- the stair's foot at point 10 within a stud of the model's lowest step (-8.4)
			expect(math.abs(pass.floorAt(s11 - 70 * scale) - (80 - 8.4 * scale)) < 1.2).toBe(true)
			-- the pass's own cairns and the hut keep off the model: none on its plate, the hut past it
			local box = entry.geo.box
			local hut = 0
			for _, prop in pass.props() do
				for _, pt in { prop.a, prop.b } do
					local bx, by = WorldModels.toLocal(entry.place, pt[1], pt[3])
					if prop.kind == "stone" then
						expect(bx < box.min[1] or bx > box.max[1] or by < box.min[2] or by > box.max[2]).toBe(true)
					elseif prop.kind == "log" or prop.kind == "roof" or prop.kind == "chimney" then
						hut += 1
						expect(by > 64 * scale).toBe(true)
						expect(offCollision(entry, pt[1], pt[3], 2)).toBe(true)
					end
				end
			end
			expect(hut > 0).toBe(true)
			expect(shape.hut ~= nil).toBe(true)
			-- the frost giant Elite and the yetis on the summit plaza, off the statues
			local guards = 0
			for _, g in WayDangers.ways.szlak_olbrzymow.guards do
				if g.at[1] == 11 then
					guards += 1
					local x, z, dx, dz = TerrainLayers.pointAt(pass.line, pass.at(g.at))
					x, z = x - dz * g.off, z + dx * g.off
					local bx, by = WorldModels.artLocal(entry.place, x, z)
					expect(by > 21 and by < 64 and math.abs(bx) < 28).toBe(true)
					expect(offCollision(entry, x, z, 4)).toBe(true)
				end
			end
			expect(guards).toBe(2)
			-- the stair's flight and the cleft open in the terrain under the model's own
			local holes = assert(entry.placement.holes, "entry.placement.holes missing")
			expect(WorldModels.holeDepth(holes[1], 0, -60 * scale) >= 8.6 * scale).toBe(true)
			expect(WorldModels.holeDepth(holes[2], 0, -43 * scale) >= 16.5 * scale).toBe(true)
			-- the cleft's way out: its floor climbs to the ground at one end, never steeper than about 55 degrees
			local last = WorldModels.holeDepth(holes[2], 0, -43 * scale)
			for x = 1, 18 do
				local depth = WorldModels.holeDepth(holes[2], x * scale, -43 * scale)
				expect(last - depth < 1.5 * scale).toBe(true)
				last = depth
			end
			expect(last).toBe(0)
			-- the hut's door: 5 clear under its lintel (the only short beam over the ground)
			for _, prop in pass.props() do
				local long = math.sqrt((prop.a[1] - prop.b[1]) ^ 2 + (prop.a[3] - prop.b[3]) ^ 2)
				if prop.kind == "log" and long < 3.1 then
					local ground = pass.floorAt(pass.at({ 11, 0 }) + 72 * scale)
					expect(prop.a[2] - (prop.h or prop.w) / 2 - ground > 5.2).toBe(true)
				end
			end
		end
	)

	it("run the road to the burnt ruins through their gate to the market, off the walls; the moat open", function()
		local entry = byId.burnt_ruins
		local p = entry.placement
		expect(p.throughRoad).toBe(9)
		local road = Areas.byMap.ashen.roads[p.throughRoad]
		local s = entry.place.scale or 1 -- (2026-12-23: enlarged; the numbers below are the art's)
		local walked = 0
		for _, pt in roadInside(entry, road, 90 * s) do
			walked += 1
			expect(`{math.floor(pt[3])},{math.floor(pt[4])} {wallGap(entry, pt[1], pt[2]) >= 1.5}`).toBe(
				`{math.floor(pt[3])},{math.floor(pt[4])} true`
			)
			-- through the gate's passage (x -4.4 .. 5)
			if math.abs(pt[4] / s + 50) < 5 then
				expect(pt[3] / s > -4 and pt[3] / s < 4.5).toBe(true)
			end
		end
		expect(walked > 60).toBe(true)
		-- the road ends at the market's kerb
		local n = #road.points
		local ox, oz = squareOf("ashen")
		local _, ey = WorldModels.artLocal(entry.place, road.points[n - 1] + ox, road.points[n] + oz)
		expect(math.abs(ey + 23) < 1).toBe(true)
		-- the dry fountain's quest place on the market, off the rim, the bell and the stalls
		local anchor = assert(Areas.anchorById("ash_dry_fountain"))
		expect(offCollision(entry, anchor.x + ox, anchor.z + oz, 2)).toBe(true)
		expect(math.sqrt((anchor.x + ox - entry.place.x) ^ 2 + (anchor.z + oz - entry.place.z) ^ 2) < 12 * s).toBe(true)
		-- the moat: its straight part and its round ends open in the terrain
		local holes = assert(p.holes, "p.holes missing")
		for _, x in { -60, -30, 0, 30, 60 } do
			local deepest = 0
			for _, h in holes do
				deepest = math.max(deepest, WorldModels.holeDepth(h, x * s, -58 * s))
			end
			expect(deepest >= 3.5).toBe(true)
		end
		-- the generator's houses left round the walls keep off them
		for _, b in WorldGen.get("ashen").all() do
			if string.sub(b.name, 1, 11) == "BurntHouse_" and table.find(p.replacesBuilds, b.name) == nil then
				expect(`{b.name} {wallGap(entry, b.at.x + ox, b.at.z + oz) > 12}`).toBe(`{b.name} true`)
			end
		end
	end)

	it("meet the crossroads' roads at the totem and keep them, Jorund and the warden off its walls", function()
		local entry = byId.misty_crossroads
		local p = entry.placement
		local roads = Areas.byMap.duskwood.roads
		expect(table.concat(assert(p.throughRoads, "p.throughRoads missing"), ",")).toBe("1,4")
		for _, i in assert(p.throughRoads, "p.throughRoads missing") do
			local walked = 0
			local nearest = math.huge
			for _, pt in roadInside(entry, roads[i], 68) do
				walked += 1
				local r = math.sqrt(pt[3] ^ 2 + pt[4] ^ 2)
				nearest = math.min(nearest, r)
				-- round the signpost's island at the junction
				if r > 7 then
					expect(`{i} {math.floor(pt[3])},{math.floor(pt[4])} {wallGap(entry, pt[1], pt[2]) >= 1}`).toBe(
						`{i} {math.floor(pt[3])},{math.floor(pt[4])} true`
					)
				end
			end
			expect(walked > 60).toBe(true)
			expect(nearest < 1).toBe(true)
		end
		-- the way shrine's site on the stone ring's terrace, the quest's place with it; Jorund between the hearth and
		-- the stones, the warden under the shelter (clear of the main road)
		local ox, oz = squareOf("duskwood")
		local site = (Areas.byMap.duskwood.sites :: any).wayShrine
		local bx, by = WorldModels.toLocal(entry.place, site.x + ox, site.z + oz)
		expect(math.abs(bx - 34) < 1 and math.abs(by - 30) < 1).toBe(true)
		local spots = Areas.byMap.duskwood.npcSpots :: any
		local jx, jy = WorldModels.toLocal(entry.place, spots.jorund.x + ox, spots.jorund.z + oz)
		local d = math.sqrt((jx - 34) ^ 2 + (jy - 30) ^ 2)
		expect(d > 4 and d < 9).toBe(true)
		local wx, wy = WorldModels.toLocal(entry.place, spots.warden.x + ox, spots.warden.z + oz)
		expect(math.abs(wx + 32) < 2 and wy > -20 and wy < -12).toBe(true)
		for _, name in { "jorund", "warden" } do
			expect(`{name} {wallGap(entry, spots[name].x + ox, spots[name].z + oz) >= 2}`).toBe(`{name} true`)
		end
		-- the area's arrival off the bowl's walls
		for _, area in Areas.byMap.duskwood.areas do
			if area.id == "duskwood_cultvillage" then -- (2026-12-25: the crossroads joined it)
				local a = assert(area.arrive, "area.arrive missing")
				expect(offCollision(entry, a.x + ox, a.z + oz, 3)).toBe(true)
			end
		end
	end)

	it("keep clear of every other model and its pads", function()
		for _, id in IDS do
			local entry = byId[id]
			for _, other in active do
				if other == entry or other.placement.map ~= entry.placement.map then
					continue
				end
				expect(`{id} {other.placement.id} {apart(entry, other, 10)}`).toBe(`{id} {other.placement.id} true`)
			end
		end
	end)
end)

describe("World models: R13 (the old quarry, the cave cliff, the meadow farm, the merchants' waystation)", function()
	local MeadowsShape = require("../src/shared/Data/Terrain/meadows")
	local CaveTunnels = require("../src/shared/Data/CaveTunnels")
	local QuarryShape = MeadowsShape.quarry
	local byId: { [string]: any } = {}
	for _, entry in active do
		byId[entry.placement.id] = entry
	end
	local IDS = { "old_quarry", "cave_cliff", "meadow_farm", "merchant_waystation" }

	-- The least distance from a world point to the placement's collision rising over 3 studs from under 7 (0 inside).
	local function wallGap(entry: any, x: number, z: number): number
		local best = math.huge
		for _, piece in footprint(entry) do
			if piece.z[2] > 3 and piece.z[1] < 7 then
				if inside(piece.pts, x, z) then
					return 0
				end
				local pts = piece.pts
				for i = 1, #pts do
					local a, b = pts[i], pts[i % #pts + 1]
					best = math.min(best, (TerrainLayers.segDist(a[1], a[2], b[1], b[2], x, z)))
				end
			end
		end
		return best
	end

	it(
		"cut the old quarry's pit to its model: one floor under it, the rim's ground at its edge, the ramp down",
		function()
			local entry = assert(byId.old_quarry, "old_quarry")
			local ox, oz = squareOf("meadows")
			local place = entry.place
			-- the model's floor ellipse round Blender (0, 8) (70 x 64): the terrain at the floor's level under all of it
			for k = 0, 23 do
				local a = k * math.pi / 12
				for _, f in { 0, 0.5, 0.95 } do
					local x, z = WorldModels.point(place, math.cos(a) * 70 * f, 8 + math.sin(a) * 64 * f)
					local h = MeadowsTerrain.height(x - ox, z - oz)
					expect(`{k} {f} {math.abs(h + 12.5) < 0.05}`).toBe(`{k} {f} true`)
				end
			end
			-- the ground just outside the horseshoe's back as high as its rim (Blender 48.5 over the floor), its open mouth
			-- level with the floor
			local back = MeadowsTerrain.height(QuarryShape.x + QuarryShape.rx * 1.02, QuarryShape.z)
			expect(back > 33 and back < 40).toBe(true)
			local mouth = MeadowsTerrain.height(QuarryShape.x - QuarryShape.rx * 1.1, QuarryShape.z)
			expect(math.abs(mouth + 12.5) < 0.3).toBe(true)
			-- the ramp from the bandit road ends at the camp's door on the floor
			local ramp = MeadowsShape.ramps[2].pts
			local last = ramp[#ramp]
			local dx, dz = WorldModels.point(place, entry.placement.camp.door[1], entry.placement.camp.door[2])
			expect(math.sqrt((last[1] + ox - dx) ^ 2 + (last[2] + oz - dz) ^ 2) < 4).toBe(true)
			expect(last[3]).toBe(-12.5)
			-- no other ramp goes down into the pit (the old pit's two round its terraces are gone)
			for i, r in MeadowsShape.ramps do
				for _, p in r.pts do
					local e = MeadowsTerrain.quarryRadius(p[1], p[2])
					expect(`{i} {e >= 1.15 or i == 2}`).toBe(`{i} true`)
				end
			end
		end
	)

	it(
		"keep the kobolds' tunnels in the quarry: the first before the adit, the others before its lowest face",
		function()
			local entry = assert(byId.old_quarry, "old_quarry")
			local ox, oz = squareOf("meadows")
			for _, id in { "tunnel_1", "tunnel_2", "tunnel_3" } do
				local a = assert(Areas.anchorById(id), id)
				expect(`{id} {wallGap(entry, a.x + ox, a.z + oz) >= 1}`).toBe(`{id} true`)
				expect(math.abs(MeadowsTerrain.height(a.x, a.z) + 12.5) < 0.05).toBe(true)
				local bx, by = WorldModels.toLocal(entry.place, a.x + ox, a.z + oz)
				-- before the face of the first terrace (35 x 29 round Blender (0, 8)), on its north side
				expect(`{id} {(bx / 35) ^ 2 + ((by - 8) / 29) ^ 2 < 1 and by > 25}`).toBe(`{id} true`)
			end
			-- the first right before the adit's boarded portal (its face at Blender (4.9, 36.7))
			local a1 = assert(Areas.anchorById("tunnel_1"), "tunnel_1")
			local bx, by = WorldModels.toLocal(entry.place, a1.x + ox, a1.z + oz)
			expect(math.sqrt((bx - 4.9) ^ 2 + (by - 36.7) ^ 2) < 8).toBe(true)
		end
	)

	it("make the quarry's seven ladders and the scaffold's three climbable", function()
		local trusses = 0
		for _, c in WorldModelsData.geo.world_old_quarry_01.collide do
			if c.kind == "truss" then
				trusses += 1
				-- a TrussPart: 2 studs a side, a whole number of 2-stud segments high
				expect(math.abs(c.x[2] - c.x[1] - 2) < 0.01 and math.abs(c.y[2] - c.y[1] - 2) < 0.01).toBe(true)
				local h = (c.z[2] - c.z[1]) / 2
				expect(math.abs(h - math.floor(h + 0.5)) < 0.01).toBe(true)
			end
		end
		expect(trusses).toBe(7 + 3) -- (v03: one tall scaffold of three lifts)
	end)

	it("open the cave cliff's mouth onto the den's passage, its courtyard flat before it", function()
		local entry = assert(byId.cave_cliff, "cave_cliff")
		local ox, oz = squareOf("duskwood")
		-- on the Wolf Den's cave entry, turned as it is (the passage runs into the model's +Y)
		local cave = Areas.byMap.duskwood.caves[1]
		expect(cave.cave).toBe("duskwood_den")
		expect(math.abs(entry.place.x - ox - cave.x) < 0.01 and math.abs(entry.place.z - oz - cave.z) < 0.01).toBe(true)
		expect(entry.place.rot).toBe(cave.rot)
		expect(CaveTunnels.duskwood_duskwood_den ~= nil).toBe(true)
		-- the mouth's opening (x +-10, 19.5 high, 12 deep to the passage) holds no collision
		for _, c in entry.geo.collide do
			if c.kind == "cyl" then
				local clear = math.abs(c.c[1]) - c.r >= 10 or c.c[2] - c.r > 14 or c.c[2] + c.r < -1 or c.z[1] >= 19.5
				expect(clear).toBe(true)
			else
				local x0, x1 = math.min(c.x[1], c.x[2]), math.max(c.x[1], c.x[2])
				local y0, y1 = math.min(c.y[1], c.y[2]), math.max(c.y[1], c.y[2])
				local low = if c.kind == "ramp" then c.base else math.min(c.z[1], c.z[2])
				local clear = x1 <= -10 or x0 >= 10 or y0 > 14 or y1 < -1 or low >= 19.5
				expect(`{x0},{y0} {clear}`).toBe(`{x0},{y0} true`)
			end
		end
		-- the black curtain at the passage's end is not in the model (the walk-in passage goes on behind it)
		for name in entry.geo.colors do
			expect(string.find(name, "mrok", 1, true)).toBeNil()
		end
		-- the courtyard flat at the mouth's level: the plaza and the way out to the door
		local base = assert(MapTerrain.height("duskwood", cave.x, cave.z), "mouth")
		for _, p in { { 0, -10 }, { 0, -40 }, { -16, -40 }, { 16, -40 }, { 0, -62 }, { 0, -80 } } do
			local x, z = WorldModels.point(entry.place, p[1], p[2])
			local h = assert(MapTerrain.height("duskwood", x - ox, z - oz), "courtyard")
			-- (the den's road down its middle keeps its own profile: within half a stud)
			expect(`{p[1]},{p[2]} {math.abs(h - base) < 0.5}`).toBe(`{p[1]},{p[2]} true`)
		end
	end)

	it("bring the den's road into the courtyard clear of the rock, the stumps and the palisade", function()
		local entry = assert(byId.cave_cliff, "cave_cliff")
		local ox, oz = squareOf("duskwood")
		local road = Areas.byMap.duskwood.roads[assert(entry.placement.throughRoad, "throughRoad")]
		local pts = roadLine(road, ox, oz)
		local last = pts[#pts]
		local bx, by = WorldModels.toLocal(entry.place, last[1], last[2])
		expect(math.abs(bx) < 4 and by < -20 and by > -40).toBe(true)
		local walked = 0
		for i = 1, #pts - 1 do
			local a, b = pts[i], pts[i + 1]
			local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
			for k = 0, math.ceil(len) do
				local t = k / math.max(1, math.ceil(len))
				local x, z = a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t
				local _, ly = WorldModels.toLocal(entry.place, x, z)
				if ly > -80 then
					walked += 1
					local at = `{math.floor(x)},{math.floor(z)}`
					expect(`{at} {wallGap(entry, x, z) >= road.width / 2}`).toBe(`{at} true`)
				end
			end
		end
		expect(walked > 40).toBe(true)
	end)

	it(
		"give Bartosz his yard and the plot's corners at the meadow farm's garden, the farm's circle round it",
		function()
			local entry = assert(byId.meadow_farm, "meadow_farm")
			local ox, oz = squareOf("meadows")
			-- the garden's fence (Blender x -51..-31, y -20..18): each corner anchor by its post, none inside a piece
			for i, corner in { { -51, 18 }, { -51, -20 }, { -31, -20 }, { -31, 18 } } do
				local a = assert(Areas.anchorById(`fence_{i}`), "fence")
				local bx, by = WorldModels.toLocal(entry.place, a.x + ox, a.z + oz)
				expect(`fence_{i} {math.sqrt((bx - corner[1]) ^ 2 + (by - corner[2]) ^ 2) < 2.5}`).toBe(
					`fence_{i} true`
				)
				expect(`fence_{i} {offCollision(entry, a.x + ox, a.z + oz, 0.5)}`).toBe(`fence_{i} true`)
			end
			-- the farmer in the open yard (x -14..10, y -16..14), well off the walls
			local spot = (Areas.byMap.meadows.npcSpots :: any).farmer
			local fx, fy = WorldModels.toLocal(entry.place, spot.x + ox, spot.z + oz)
			expect(fx > -14 and fx < 10 and fy > -16 and fy < 14).toBe(true)
			expect(wallGap(entry, spot.x + ox, spot.z + oz) >= 4).toBe(true)
			-- his mailbox beside him (Data/Mailboxes: 6, 4 studs aside) on open ground
			expect(offCollision(entry, spot.x + 6 + ox, spot.z + 4 + oz, 1.5)).toBe(true)
			-- the farm's avoid circle over the whole model (its fields and orchard)
			local farm = (Areas.byMap.meadows.sites :: any).farm
			local covered = false
			for _, c in Areas.byMap.meadows.avoid do
				covered = covered or (c.x == farm.x and c.z == farm.z and c.r >= 80)
			end
			expect(covered).toBe(true)
		end
	)

	it("put the respawn point by the waystation's campfire and its kerb off the merchant road", function()
		local entry = assert(byId.merchant_waystation, "merchant_waystation")
		local ox, oz = squareOf("meadows")
		-- the respawn point (World/Layouts/meadows spawnPoint, on its flat in Data/Terrain/meadows)
		local r = { x = 120, z = 300 }
		expect(offCollision(entry, r.x + ox, r.z + oz, 6)).toBe(true)
		local bx, by = WorldModels.toLocal(entry.place, r.x + ox, r.z + oz)
		-- on the open yard (x -35..20, y -40..14)
		expect(bx > -35 and bx < 20 and by > -40 and by < 14).toBe(true)
		-- the wandering merchant's stop on the yard, its wagon (7 studs behind him) clear of the fire and the benches
		for _, stop in WanderingMerchant.spots do
			if stop.id == "meadowsTrail" then
				local f = math.rad(stop.facing)
				expect(offCollision(entry, stop.x + ox, stop.z + oz, 4)).toBe(true)
				local wx, wz = stop.x + math.sin(f) * 7, stop.z + math.cos(f) * 7
				expect(offCollision(entry, wx + ox, wz + oz, 7)).toBe(true)
			end
		end
		-- the merchant road (the first) runs along the kerb: its middle 55-66 studs before the yard's middle
		local road = Areas.byMap.meadows.roads[1]
		local d = flatDist(road.points, entry.place.x - ox, entry.place.z - oz)
		expect(d > 55 and d < 66).toBe(true)
	end)

	it("keep clear of every other model and its pads", function()
		for _, id in IDS do
			local entry = byId[id]
			for _, other in active do
				if other == entry or other.placement.map ~= entry.placement.map then
					continue
				end
				expect(`{id} {other.placement.id} {apart(entry, other, 10)}`).toBe(`{id} {other.placement.id} true`)
			end
		end
	end)
end)

-- 2026-12-23: the placement audit (tools/world_audit.luau)
describe("the ground under the world's models", function()
	it("is drawn at a pad's height and a hole's floor", function()
		local pad = { x = 0, y = 0, rIn = 10, rOut = 20, h = 3, material = "Sand" } :: any
		expect(WorldModels.padFill(pad, 0, 5, 40) + TerrainLayers.LIFT).toBe(8)
		expect(WorldModels.padFill(pad, 10, 5, 40) + TerrainLayers.LIFT).toBe(8)
		expect(WorldModels.padFill(pad, 20, 5, 40)).toBe(40)
		local hole = { x = 0, y = 0, rx = 10, ry = 10, depth = 6, rect = true, edge = 1 } :: any
		expect(WorldModels.holeFill(hole, 0, 0, 5) :: number + TerrainLayers.LIFT).toBe(-1)
		expect(WorldModels.holeFill(hole, 30, 0, 5)).toBe(nil)
	end)

	it("the field tower's deck leaves room over its stairs' top", function()
		-- the deck's box (top 26) one stud thick: a body 5 tall passes under it on the third flight
		local found = false
		for _, piece in assert(WorldModelsData.geo.world_field_tower_01.pieces, "the tower's pieces") do
			for _, c in (piece :: any).collide do
				if c.kind == "box" and c.z[2] == 26 and c.x[2] - c.x[1] > 8 then
					found = true
					expect(c.z[2] - c.z[1] <= 1).toBe(true)
				end
			end
		end
		expect(found).toBe(true)
	end)

	it("the wyvern crags' columns leave no hollow a body falls into and cannot jump out of", function()
		-- the highest solid over a cell of the collision's 3-stud grid
		local function top(x: number, y: number): number
			local high = 0
			for _, c in WorldModelsData.geo.world_wyvern_crags_01.collide do
				if c.kind == "box" and not c.yaw and x > c.x[1] and x < c.x[2] and y > c.y[1] and y < c.y[2] then
					high = math.max(high, c.z[2])
				end
			end
			return high
		end
		for _, at in { { -10.5, -7.5 }, { 25.5, 4.5 } } do
			local out = math.huge
			for _, d in { { 3, 0 }, { -3, 0 }, { 0, 3 }, { 0, -3 } } do
				out = math.min(out, top(at[1] + d[1], at[2] + d[2]))
			end
			-- a jump is 6.5 in the audit (tools/world_audit.luau), 7.2 at the very most
			expect(`{at[1]}, {at[2]}: {out - top(at[1], at[2]) <= 6}`).toBe(`{at[1]}, {at[2]}: true`)
		end
	end)

	it("the deep fishing place by the smugglers' wreck stands clear of its hull", function()
		local wreck
		for _, entry in active do
			if entry.placement.id == "smuggler_wreck" then
				wreck = entry
			end
		end
		local ox, oz = squareOf("coast")
		local near = 0
		for _, spot in CoastGen.fishingSpots() do
			expect(offCollision(wreck, spot.x + ox, spot.z + oz, 2)).toBe(true)
			local d = math.sqrt((spot.x + ox - wreck.place.x) ^ 2 + (spot.z + oz - wreck.place.z) ^ 2)
			near += if d < 90 then 1 else 0
		end
		expect(near > 0).toBe(true)
	end)
end)

describe("the ladders of the world's models", function()
	-- Is a body 1.8 wide standing at the Blender point (x, y) clear of the pieces between the heights z0 and z1?
	local function clear(collide: { any }, x: number, y: number, z0: number, z1: number): boolean
		for _, c in collide do
			if c.kind == "truss" then
				continue
			end
			local lo = c.base or c.z[1]
			local hi = math.max(c.z[1], c.z[2])
			if hi <= z0 or lo >= z1 then
				continue
			end
			if c.kind == "cyl" then
				if math.sqrt((x - c.c[1]) ^ 2 + (y - c.c[2]) ^ 2) < c.r + 0.9 then
					return false
				end
				continue
			end
			local a = math.rad(c.yaw or 0)
			local dx, dy = x - (c.x[1] + c.x[2]) / 2, y - (c.y[1] + c.y[2]) / 2
			local u, v = dx * math.cos(a) + dy * math.sin(a), dy * math.cos(a) - dx * math.sin(a)
			local du = math.max(0, math.abs(u) - math.abs(c.x[2] - c.x[1]) / 2)
			local dv = math.max(0, math.abs(v) - math.abs(c.y[2] - c.y[1]) / 2)
			if math.sqrt(du ^ 2 + dv ^ 2) < 0.9 then
				return false
			end
		end
		return true
	end

	-- model (piece), the ground at the ladder's foot, the point its climber steps onto and that floor's height
	local LADDERS = {
		{ "world_bandit_camp_01", nil, 0.3, { -44.7, -23 }, 14.15 },
		{ "world_bandit_camp_01", nil, 0.3, { 19.4, -15.2 }, 5.2 }, -- the fighting platform by the gate
		{ "world_goblin_camp_01", nil, 0.3, { -28, -33 }, 14.36 },
		{ "world_goblin_camp_01", nil, 0.3, { 30, -36 }, 11.05 },
		{ "world_smuggler_wreck_01", nil, 9, { -46.5, 15 }, 24 },
		{ "world_smuggler_wreck_01", nil, 24, { -56.7, 4.3 }, 30 },
		{ "world_smuggler_wreck_01", nil, 0.3, { -1.47, -3.65 }, 7.59 }, -- v02: up the stern's side, up the bow's
		{ "world_smuggler_wreck_01", nil, 1.26, { 23.4, -17.63 }, 10.2 },
		{ "world_trapper_camp_01", nil, 2, { -53, -10.9 }, 14.3 },
		{ "world_outpost_set_01", "brama", 0, { -13.9, 7.2 }, 17.4 },
		{ "world_orc_camp_01", nil, 0.3, { -42.2, -26.0 }, 11.95 },
		{ "world_orc_camp_01", nil, 0.3, { 42.2, -26.0 }, 11.95 },
		{ "world_orc_camp_01", nil, 0.3, { -42.2, 26.0 }, 11.95 },
		{ "world_orc_camp_01", nil, 0.3, { 42.2, 26.0 }, 11.95 },
		{ "world_fisher_haven_01", nil, 0, { -5.9, 6 }, 3 },
		{ "world_fisher_haven_01", nil, 0, { 7.5, 15.7 }, 3 },
		{ "world_fisher_haven_01", nil, 0, { -13.9, 31.5 }, 3 },
		{ "world_crab_cove_01", nil, 0, { 20.9, 4 }, 3 },
	} :: { { any } }

	it("take a climber from the ground onto the floor they lead to, with room for the body all the way", function()
		local count: { [string]: number } = {}
		for i, l in LADDERS do
			local geo = WorldModelsData.geo[l[1]] :: any
			local collide = if l[2] then geo.pieces[l[2]].collide else geo.collide
			local foot, to, floor = l[3], l[4], l[5]
			count[l[1]] = (count[l[1]] or 0) + 1
			-- the ladder nearest to that floor
			local truss, near = nil :: any, math.huge
			for _, c in collide do
				if c.kind == "truss" then
					local d = math.sqrt(((c.x[1] + c.x[2]) / 2 - to[1]) ^ 2 + ((c.y[1] + c.y[2]) / 2 - to[2]) ^ 2)
					if d < near then
						truss, near = c, d
					end
				end
			end
			local name = `{l[1]} {i}`
			assert(truss, name)
			expect(`{name} within a step {near < 4.4}`).toBe(`{name} within a step true`)
			local sections = (truss.z[2] - truss.z[1]) / 2
			expect(math.abs(sections - math.floor(sections + 0.5)) < 0.01).toBe(true)
			local top = truss.z[2]
			expect(`{name} foot {truss.z[1] <= foot + 0.01}`).toBe(`{name} foot true`)
			-- its top level with the floor or up to a barrel's rim over it (a jump back is 7)
			expect(`{name} top {top >= floor - 0.1 and top <= floor + 3}`).toBe(`{name} top true`)
			local x, y = (truss.x[1] + truss.x[2]) / 2, (truss.y[1] + truss.y[2]) / 2
			local a = math.rad(truss.yaw or 0)
			local side = false
			for k = 0, 3 do
				local b = a + k * math.pi / 2
				side = side or clear(collide, x + math.cos(b) * 1.95, y + math.sin(b) * 1.95, foot + 0.3, top + 5)
			end
			expect(`{name} a free side {side}`).toBe(`{name} a free side true`)
			expect(`{name} top free {clear(collide, x, y, top + 0.05, top + 5)}`).toBe(`{name} top free true`)
			-- the floor under the climber's feet, and room over it
			local stands = false
			for _, c in collide do
				if c.kind == "box" and math.abs(c.z[2] - floor) < 0.05 then
					stands = stands or not clear({ c }, to[1], to[2], floor - 0.1, floor)
				end
			end
			expect(`{name} floor {stands}`).toBe(`{name} floor true`)
			expect(`{name} room {clear(collide, to[1], to[2], floor + 0.05, floor + 5)}`).toBe(`{name} room true`)
		end
		for model, n in count do
			local all = 0
			local geo = WorldModelsData.geo[model] :: any
			for _, c in geo.collide do
				all += if c.kind == "truss" then 1 else 0
			end
			for _, piece in geo.pieces or {} do
				for _, c in piece.collide do
					all += if c.kind == "truss" then 1 else 0
				end
			end
			expect(`{model} {all}`).toBe(`{model} {n}`)
		end
	end)
end)

-- 2026-12-24 (v03): the hollow trunk, the ways under the roots, the stair and the gallery round the tree
describe("the Heart Tree", function()
	-- the path from point to point, walked along its middle and `side` studs either side of it
	local function walked(points: { { number } }, from: number, side: number): string
		local geo = WorldModelsData.geo.world_heart_tree_01 :: any
		local ends = {}
		for _, off in { 0, -side, side } do
			local line = {}
			for i, p in points do
				local a, b = points[math.max(i - 1, 1)], points[math.min(i + 1, #points)]
				local dx, dy = b[1] - a[1], b[2] - a[2]
				local d = math.sqrt(dx * dx + dy * dy)
				line[i] = { p[1] - dy / d * off, p[2] + dx / d * off }
			end
			local z, why = ModelFloor.walk(geo, line, from, 2.2)
			table.insert(ends, if z then string.format("%.0f", z) else why)
		end
		return table.concat(ends, " | ")
	end
	local function arc(from: number, to: number, r: number): { { number } }
		local out = {}
		for i = 0, 40 do
			local a = math.rad(from + (to - from) * i / 40)
			-- (the trunk's axis at the gallery's height)
			out[i + 1] = { 3.82 + math.cos(a) * r, 2.01 + math.sin(a) * r }
		end
		return out
	end

	it("is walked through: in at the north door, round the heart, out at the south gate", function()
		expect(walked({ { 0, -60 }, { 0, -20 }, { -6, -10 }, { -12, 2 }, { -6, 14 }, { 0, 22 }, { 0, 60 } }, 0, 1.5)).toBe(
			"0 | 0 | 0"
		)
		expect(walked({ { 0, -60 }, { 0, -20 }, { 6, -10 }, { 12, 2 }, { 6, 14 }, { 0, 22 }, { 0, 60 } }, 0, 1.5)).toBe(
			"0 | 0 | 0"
		)
	end)

	it("lets a player under every great root", function()
		-- each way round a root: from one side, under the arch, out on the other
		for name, line in
			{
				west = { { 40, 32 }, { 30, 41 }, { 25, 38.5 }, { 18, 38.5 } },
				southEast = { { -43, 30 }, { -47, 21 }, { -50, 12 } },
				east = { { -51, 10 }, { -51, 1 }, { -50, -8 } },
				northEast = { { -48, -17 }, { -43, -26 }, { -38, -34 } },
			}
		do
			expect(`{name}: {walked(line, 0, 1.5)}`).toBe(`{name}: 0 | 0 | 0`)
		end
	end)

	it("is climbed: the whole stair, then the gallery round to the balcony over the south gate", function()
		local stairs = WorldModelsData.geo.world_heart_tree_01.collide :: { any }
		local line = {}
		for _, c in stairs do -- (the stair's slopes, in their order: ramps 5.6 .. 5.8 wide)
			if c.kind == "ramp" and math.abs((c.x[2] - c.x[1]) - 5.7) < 0.15 then
				table.insert(line, { (c.x[1] + c.x[2]) / 2, (c.y[1] + c.y[2]) / 2 })
			end
		end
		expect(#line >= 9).toBe(true)
		local first, second = line[1], line[2]
		table.insert(line, 1, { first[1] * 1.6 - second[1] * 0.6, first[2] * 1.6 - second[2] * 0.6 })
		for _, p in arc(-58, -280, 21.5) do
			table.insert(line, p)
		end
		expect(walked(line, 0, 1.8)).toBe("28 | 28 | 28")
	end)
end)

-- 2026-12-23: the ground drawn along a model's own ground mesh (Geo.relief)
describe("the relief of a model's own ground", function()
	it("is drawn between the grid's points a little under the mesh, and nowhere the mesh has a gap", function()
		local relief: WorldModels.Relief = {
			x = -4,
			y = 0,
			step = 4,
			nx = 3,
			z = { 0, 2, 4, 0, 2, 4, false, 6, 8 },
		}
		local under = WorldModels.RELIEF_UNDER
		expect(WorldModels.reliefHeight(relief, -4, 0)).toBeNear(0 - under, 1e-9)
		expect(WorldModels.reliefHeight(relief, 1, 2)).toBeNear(2.5 - under, 1e-9)
		expect(WorldModels.reliefHeight(relief, 2, 6)).toBeNear(5 - under, 1e-9)
		-- a gap at one of the four corners, and past the grid's edges
		expect(WorldModels.reliefHeight(relief, -2, 6)).toBeNil()
		expect(WorldModels.reliefHeight(relief, -4.1, 1)).toBeNil()
		expect(WorldModels.reliefHeight(relief, 0, 8.1)).toBeNil()
	end)

	it("has whole rows and stays near the base's ground (the server redraws 32 under to 112 over it)", function()
		for _, entry in active do
			local relief = entry.geo.relief
			if relief then
				expect(#relief.z % relief.nx).toBe(0)
				for _, z in relief.z do
					expect(z == false or (type(z) == "number" and z > -20 and z < 60)).toBe(true)
				end
			end
		end
	end)
end)
