--!strict
-- Open world S1 prototype (docs/zespol/swiat/PLAN.md §6 S1, Data/WorldLayout, Data/WorldWays): the layout with the
-- prototype on, read through the explicit `on = true` APIs (Lune never sees the Workspace flag):
--   * no two map squares overlap; neighbouring open maps (facing each other with no third map between) touch, or a way
--     runs across the gap between them, or the border is shut on purpose (SHUT),
--   * every way starts at its city gate (or, from one region to the next, on its `from` region's land), ends on its
--     region's land and crosses no third map,
--   * the portals a way replaces are the only ones that go; with the prototype off Data/Portals is today's; a city
--     gate opens exactly when a way starts there (the gates WorldLayout.PROTO_GATES_CLOSED shuts keep the barrier),
--   * where the city meets a region along a way the ground of both sides meets (within SEAM studs) and the way's
--     floor is walkable (under MAX_SLOPE degrees).
-- The height checks run only for ways whose terrain exists on the branch; until then they pass with a "pending"
-- line in the output (see READY and GAP_HEIGHT: one line each to switch a way on).

local fs = require("@lune/fs")

local Areas = require("../src/shared/Data/Areas")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Lands = require("../src/shared/Data/Lands")
local Maps = require("../src/shared/Data/Maps")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local Portals = require("../src/shared/Data/Portals")
local PassGap = require("../src/shared/Logic/PassGap")
local Passes = require("../src/shared/Data/Terrain/Passes")
local Tunnels = require("../src/shared/Data/Terrain/Tunnels")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local Shapes = require("../src/shared/Data/Terrain")
local Test = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldPerf = require("../src/shared/Logic/WorldPerf")
local WorldWays = require("../src/shared/Data/WorldWays")

local describe, it, expect = Test.describe, Test.it, Test.expect

local GATE_REACH = 10 -- a way's first point stands this close to its gate (studs)
local FACING = 100 -- two squares face each other when their sides share at least this many studs
local NEIGHBOUR_GAP = 600 -- ... and are neighbours when no more than this many studs apart with no third map between

-- Neighbouring open maps with no way between them on purpose (S2): the border stays mountains (Logic/WorldFiller and
-- both maps' rims). A later stage cuts the way and removes the line.
local SHUT: { [string]: string } = {}

local function pairKey(a: string, b: string): string
	return if a < b then `{a}|{b}` else `{b}|{a}`
end
local SEAM = 2 -- the ground of both sides meets within this many studs where a way leaves one map for the other
local MAX_SLOPE = 35 -- degrees: the way's floor stays walkable
local STEP = 4 -- studs between the samples along a way (one terrain voxel)
local STRIDE = 8 -- the slope is measured over this many studs (two voxels: a bridge's landing is one short step)

type Square = { id: string, x1: number, z1: number, x2: number, z2: number }
type HeightFn = (x: number, z: number) -> number -- WORLD studs in, world y out

local function pending(what: string, why: string)
	print(`  [pending] {what}: {why}`)
end

-- Squares of every map under the prototype layout (world studs).
local function protoSquares(): { [string]: Square }
	local out: { [string]: Square } = {}
	for id, def in Maps.byId do
		local at = WorldLayout.offset(id, true) or { x = def.offset.x, z = def.offset.z }
		local hx, hz = def.size.x / 2, def.size.z / 2
		out[id] = { id = id, x1 = at.x - hx, z1 = at.z - hz, x2 = at.x + hx, z2 = at.z + hz }
	end
	return out
end

local squares = protoSquares()

local function protoOffset(mapId: string): { x: number, z: number }
	local def = assert(Maps.get(mapId), mapId)
	return WorldLayout.offset(mapId, true) or { x = def.offset.x, z = def.offset.z }
end

local function inSquare(s: Square, x: number, z: number, margin: number?): boolean
	local m = margin or 0
	return x > s.x1 + m and x < s.x2 - m and z > s.z1 + m and z < s.z2 - m
end

-- Gap between two squares along x and z (negative = they share that many studs on that axis).
local function gaps(a: Square, b: Square): (number, number)
	local gx = math.max(a.x1, b.x1) - math.min(a.x2, b.x2)
	local gz = math.max(a.z1, b.z1) - math.min(a.z2, b.z2)
	return gx, gz
end

-- Points every STEP studs along a polyline, with their distance from the start.
local function samples(pts: { { number } }, step: number?): { { number } }
	local out: { { number } } = { { pts[1][1], pts[1][2], 0 } }
	local d = 0
	local st = step or STEP
	for i = 2, #pts do
		local ax, az, bx, bz = pts[i - 1][1], pts[i - 1][2], pts[i][1], pts[i][2]
		local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
		local n = math.max(1, math.ceil(len / st))
		for k = 1, n do
			local t = k / n
			table.insert(out, { ax + (bx - ax) * t, az + (bz - az) * t, d + len * t })
		end
		d += len
	end
	return out
end

-- Shaped regions built for the open world (the passes' canyons through their rims), once each.
local openRegions: { [string]: RegionTerrain.Terrain } = {}
local function openRegion(mapId: string): RegionTerrain.Terrain?
	local cached = openRegions[mapId]
	if cached then
		return cached
	end
	local shape, areas = Shapes.byMap[mapId], Areas.byMap[mapId]
	if not shape or not areas then
		return nil
	end
	local region = RegionTerrain.new(shape, areas, { open = true })
	openRegions[mapId] = region
	return region
end

-- Playable land of a map at a map-relative point: the free edge of a shaped map (Logic/MapRim; a region as built for
-- the open world), else the square.
local function onLand(mapId: string, lx: number, lz: number): boolean
	if mapId == "meadows" then
		return MeadowsTerrain.rim.inside(lx, lz)
	end
	local region = openRegion(mapId)
	if region then
		return region.inside(lx, lz)
	end
	local def = assert(Maps.get(mapId), mapId)
	return math.abs(lx) < def.size.x / 2 and math.abs(lz) < def.size.z / 2
end

local function wayById(id: string): WorldWays.Way
	for _, way in WorldWays do
		if way.id == id then
			return way
		end
	end
	error(`no way {id} in Data/WorldWays`)
end

-- Why a way's terrain is not on this branch yet (nil = it is): a way from one region to the next is a stub until its
-- pass shape (Data/Terrain/Passes, Logic/PassTerrain: the canyons through both rims) exists; its land checks pend.
local function terrainPending(way: WorldWays.Way): string?
	-- S5: a tunnel way's rock and floor are its Data/Terrain/Tunnels shape (tests/tunnelway.spec)
	if way.tunnel and (Tunnels :: any)[way.id] ~= nil then
		return nil
	end
	if way.from ~= "city" and (Passes :: any)[way.id] == nil then
		return `no Data/Terrain/Passes entry for {way.id} on this branch yet (the passes' terrain)`
	end
	return nil
end

-- Height providers -------------------------------------------------------------------------------------------------

-- Floor of a map in world studs at its prototype offset: the ground, or the water's surface where the way crosses
-- water (the city's drawbridges over the moat, bridges and fords in the regions).
local function mapHeight(mapId: string): HeightFn?
	local at = protoOffset(mapId)
	if mapId == "city" then
		-- if the city's cut for a way reads WorldLayout.proto, give TownTerrain an explicit `on` and pass true here
		return function(x, z)
			return math.max(TownTerrain.heightAt(x - at.x, z - at.z), TownTerrain.WATER_LEVEL)
		end
	elseif mapId == "meadows" then
		return function(x, z)
			local lx, lz = x - at.x, z - at.z
			return math.max(MeadowsTerrain.height(lx, lz), MeadowsTerrain.water(lx, lz) or -math.huge)
		end
	end
	local region = RegionTerrain.get(mapId)
	if region then
		local height, water = region.height, region.water
		return function(x, z)
			local lx, lz = x - at.x, z - at.z
			return math.max(height(lx, lz), water(lx, lz) or -math.huge)
		end
	end
	return nil
end

-- A module's `heightAt(x, z)` (world studs) if the file exists on the branch; nil while it does not. A module that
-- exists without that function fails the test: adapt the line in GAP_HEIGHT to its real signature.
local function _optionalHeight(file: string, path: string): HeightFn?
	if not fs.isFile(file) then
		return nil
	end
	local module = (require :: any)(path)
	local fn = type(module) == "table" and module.heightAt
	assert(type(fn) == "function", `{file} exists but has no heightAt(x, z): plug its height into GAP_HEIGHT`)
	return fn
end

-- Ground between two maps' squares along a way (world studs). One line per way once its terrain exists.
local STRIPS = PassGap.all(true)
local function stripHeight(id: string): HeightFn?
	for _, gap in STRIPS do
		if gap.pass.id == id then
			return gap.height
		end
	end
	return nil
end
local GAP_HEIGHT: { [string]: HeightFn? } = {
	-- Wolf Gorge: the strip written between the city and Duskwood (Logic/PassGap, prototype layout)
	wilczy_wawoz = stripHeight("wilczy_wawoz"),
	-- S2: the strips between Duskwood and Ashen, Ashen and Frostpeak
	spalony_brod = stripHeight("spalony_brod"),
	popielne_schody = stripHeight("popielne_schody"),
}

-- Whether a way's terrain is built on this branch (nil = ready, a string = why the height checks are pending).
local READY: { [string]: () -> string? } = {
	city_meadows = function()
		-- the Meadows' cut canyon and the city's cutting are built only with the place's switch on (Lune: off); the
		-- seam with the switch forced on is checked in tests/worldseam.spec
		if not WorldLayout.proto then
			return "the cut canyon needs the prototype switch (covered by tests/worldseam.spec)"
		end
		-- the Meadows' west canyon must run out to the map's edge where the way enters (today it ends at the portal)
		local at = protoOffset("meadows")
		local s = squares.meadows
		for _, p in samples(wayById("city_meadows").pts) do
			if inSquare(s, p[1], p[2]) then
				local signed = MeadowsTerrain.rim.signed(p[1] - at.x, p[2] - at.z)
				if signed >= 0 then
					return `the Meadows' west canyon is still closed at the map's edge ({math.floor(signed)} studs into the rim at x {math.floor(
						p[1]
					)})`
				end
				return nil
			end
		end
		return "the way never enters the Meadows' square"
	end,
	wilczy_wawoz = function()
		if not GAP_HEIGHT.wilczy_wawoz then
			return "Logic/PassTerrain (Wolf Gorge) is not on this branch yet"
		end
		-- the city's height function lays the gorge over its ground only with the place's switch on (Lune: off);
		-- the joins with the switch forced on are checked in tests/passterrain.spec
		if not WorldLayout.proto then
			return "the city's gorge overlay needs the prototype switch (covered by tests/passterrain.spec)"
		end
		return nil
	end,
	-- S4: the ways into Mill Vale end on a land, not on the `to` map's square: tests/lands.spec checks the city's
	-- cutting against the land's ground at the seam and the floor's slope
	brama_wilcza = function()
		return "a way into a land (covered by tests/lands.spec)"
	end,
	brama_mlynska = function()
		return "a way into a land (covered by tests/lands.spec)"
	end,
	-- S2: the ways from one region to the next (the passes agent builds their ground)
	spalony_brod = function()
		local why = terrainPending(wayById("spalony_brod"))
		if why then
			return why
		end
		if not WorldLayout.proto then
			return "the regions' pass overlay needs the prototype switch (covered by tests/regionpass.spec)"
		end
		return nil
	end,
	-- S5: the tunnel ways run under the rims (the maps' height functions are the mountains over them): the floor, the
	-- cover, the roof and the seams at both mouths are checked by tests/tunnelway.spec
	sciezka_przemytnikow = function()
		return "a tunnel: floor, cover and seams in tests/tunnelway.spec"
	end,
	stara_sztolnia = function()
		return "a tunnel: floor, cover and seams in tests/tunnelway.spec"
	end,
	popielne_schody = function()
		local why = terrainPending(wayById("popielne_schody"))
		if why then
			return why
		end
		if not WorldLayout.proto then
			return "the regions' pass overlay needs the prototype switch (covered by tests/regionpass.spec)"
		end
		return nil
	end,
	-- S5: the mountain shortcuts (their ground: tests/przelecze_gorne.spec)
	wiszacy_most = function()
		if not WorldLayout.proto then
			return "the regions' pass overlay needs the prototype switch (covered by tests/przelecze_gorne.spec)"
		end
		return nil
	end,
	szlak_olbrzymow = function()
		if not WorldLayout.proto then
			return "the regions' pass overlay needs the prototype switch (covered by tests/przelecze_gorne.spec)"
		end
		return nil
	end,
}

-- Walks a way: for each sample the provider of the map whose square holds it (its two maps only), else the gap's.
-- Returns the first problem (a seam step or a slope too steep), or nil.
local function checkWay(pts: { { number } }, pieces: { { square: Square?, height: HeightFn } }, gap: HeightFn?): string?
	local function providerAt(x: number, z: number): (string, HeightFn?)
		for _, piece in pieces do
			local s = piece.square
			if s and inSquare(s, x, z, -0.5) then -- a point on a shared edge belongs to the first map
				return s.id, piece.height
			end
		end
		return "gap", gap
	end
	local list = samples(pts)
	local prevId, prevFn = providerAt(list[1][1], list[1][2])
	assert(prevFn, `no height at the way's start ({prevId})`)
	local hs = { prevFn(list[1][1], list[1][2]) }
	local back = 1 -- the sample about STRIDE studs behind
	for i = 2, #list do
		local p, q = list[i - 1], list[i]
		local id, fn = providerAt(q[1], q[2])
		if not fn then
			return `no height provider for {id} at ({math.floor(q[1])}, {math.floor(q[2])})`
		end
		if id ~= prevId then
			-- the seam: both sides at the same point between the two samples
			local mx, mz = (p[1] + q[1]) / 2, (p[2] + q[2]) / 2
			local a, b = (prevFn :: HeightFn)(mx, mz), fn(mx, mz)
			if math.abs(a - b) > SEAM then
				return string.format(
					"seam %s -> %s at (%d, %d): %.1f vs %.1f studs (more than %d apart)",
					prevId,
					id,
					mx,
					mz,
					a,
					b,
					SEAM
				)
			end
		end
		local h = fn(q[1], q[2])
		hs[i] = h
		while back + 1 < i and q[3] - list[back + 1][3] >= STRIDE do
			back += 1
		end
		local run = q[3] - list[back][3]
		local angle = math.deg(math.atan2(math.abs(h - hs[back]), run))
		if angle >= MAX_SLOPE then
			return string.format(
				"slope %.0f° at (%d, %d) in %s (%.1f -> %.1f over %.1f studs)",
				angle,
				q[1],
				q[2],
				id,
				hs[back],
				h,
				run
			)
		end
		prevId, prevFn = id, fn
	end
	return nil
end

-- Tests ------------------------------------------------------------------------------------------------------------

describe("Open world S1: squares", function()
	it("no two map squares overlap under the prototype (caves, dungeons and the arena included)", function()
		local ids = {}
		for id in squares do
			table.insert(ids, id)
		end
		table.sort(ids)
		for i = 1, #ids do
			for j = i + 1, #ids do
				local gx, gz = gaps(squares[ids[i]], squares[ids[j]])
				if gx < 0 and gz < 0 then
					error(`{ids[i]} and {ids[j]} overlap ({-gx} x {-gz} studs)`)
				end
			end
		end
	end)

	-- Two open maps are neighbours when their sides face each other (FACING studs shared), no more than NEIGHBOUR_GAP
	-- apart, with no third open map's square in the strip between them.
	local function neighbours(a: Square, b: Square): (boolean, number)
		local gx, gz = gaps(a, b)
		local facing = (gx >= 0 and -gz >= FACING) or (gz >= 0 and -gx >= FACING)
		local gap = math.max(gx, gz)
		if not facing or gap > NEIGHBOUR_GAP then
			return false, gap
		end
		-- the strip between them: the shared span on one axis, the gap on the other
		local strip: Square = {
			id = "strip",
			x1 = if gx >= 0 then math.min(a.x2, b.x2) else math.max(a.x1, b.x1),
			x2 = if gx >= 0 then math.max(a.x1, b.x1) else math.min(a.x2, b.x2),
			z1 = if gz >= 0 then math.min(a.z2, b.z2) else math.max(a.z1, b.z1),
			z2 = if gz >= 0 then math.max(a.z1, b.z1) else math.min(a.z2, b.z2),
		}
		for _, id in WorldLayout.PROTO_OPEN do
			local c = squares[id]
			if id ~= a.id and id ~= b.id then
				local cx, cz = gaps(c, strip)
				if cx < 0 and cz < 0 then
					return false, gap
				end
			end
		end
		return true, gap
	end

	it(
		"neighbouring open maps touch, or a way of theirs runs across the gap, or the border is shut on purpose",
		function()
			local open = WorldLayout.PROTO_OPEN
			local found: { [string]: boolean } = {}
			for i = 1, #open do
				for j = i + 1, #open do
					local a, b = squares[open[i]], squares[open[j]]
					local near, gap = neighbours(a, b)
					if near and gap > 0.5 then
						local bridged = false
						for _, way in WorldWays do
							local pair = (way.from == a.id and way.to == b.id) or (way.from == b.id and way.to == a.id)
							if pair then
								local inA, inB = false, false
								for _, p in samples(way.pts) do
									inA = inA or inSquare(a, p[1], p[2])
									inB = inB or inSquare(b, p[1], p[2])
								end
								bridged = bridged or (inA and inB)
							end
						end
						local key = pairKey(a.id, b.id)
						if SHUT[key] then
							found[key] = true
							if bridged then
								error(`{key} is listed as shut but a way joins them: drop the SHUT line`)
							end
						elseif not bridged then
							error(`{a.id} and {b.id} face each other across {gap} studs with no way between them`)
						end
					end
				end
			end
			-- every shut border is a real pair of neighbours
			for key in SHUT do
				expect({ key, found[key] == true }).toEqual({ key, true })
			end
			-- and every way joins two neighbouring open maps (S5: a tunnel may join two maps that meet only at a corner,
			-- under the rims and the filler mountains between them)
			for _, way in WorldWays do
				local a, b = squares[way.from], squares[way.to]
				expect({ way.id, WorldLayout.isOpen(way.from, true), WorldLayout.isOpen(way.to, true) }).toEqual({
					way.id,
					true,
					true,
				})
				if not way.tunnel then
					expect({ way.id, (neighbours(a, b)) }).toEqual({ way.id, true })
				end
			end
			-- the city and the Frost Peaks share a span of x, but the Duskwood square stands between them
			expect((neighbours(squares.city, squares.frostpeak))).toBe(false)
		end
	)

	it("all five maps stand in the one world, joined by the ways (S5: mountain shortcuts and tunnels too)", function()
		expect(#WorldLayout.PROTO_OPEN).toBe(5)
		for _, id in { "city", "meadows", "duskwood", "ashen", "frostpeak" } do
			expect({ id, WorldLayout.isOpen(id, true) }).toEqual({ id, true })
		end
		expect(#WorldWays).toBe(#WorldLayout.PROTO_WAYS) -- S5: and the mountain shortcuts and tunnels; S4: the lands
		-- S4: the ways into a land (Data/Lands) join the city to a map's land outside its square, not to another map
		local between = 0
		for _, way in WorldWays do
			if not way.land then
				between += 1
			end
		end
		-- the four main roads, the two mountain shortcuts and the two tunnels (S5)
		expect(between).toBe(8)
		-- every open map is reached from the city by the ways alone (no portal between open maps)
		local reached: { [string]: boolean } = { city = true }
		local grew = true
		while grew do
			grew = false
			for _, way in WorldWays do
				if reached[way.from] ~= reached[way.to] then
					reached[way.from], reached[way.to] = true, true
					grew = true
				end
			end
		end
		for _, id in WorldLayout.PROTO_OPEN do
			expect({ id, reached[id] == true }).toEqual({ id, true })
		end
	end)

	it("only the open maps move", function()
		for id in WorldLayout.PROTO_OFFSETS do
			expect({ id, WorldLayout.isOpen(id, true) }).toEqual({ id, true })
		end
		for id, def in Maps.byId do
			local at = WorldLayout.offset(id, true)
			if not WorldLayout.isOpen(id, true) then
				expect({ id, at }).toEqual({ id, nil })
			elseif not at then
				-- the city stays at its own offset
				expect({ id, def.offset.x, def.offset.z }).toEqual({ id, 0, 0 })
			end
		end
	end)
end)

describe("Open world S1: ways", function()
	it("Data/WorldWays and WorldLayout.PROTO_WAYS list the same ways", function()
		local ways: { [string]: WorldWays.Way } = {}
		for _, way in WorldWays do
			expect(ways[way.id]).toBeNil()
			ways[way.id] = way
		end
		expect(#WorldWays).toBe(#WorldLayout.PROTO_WAYS)
		for _, w in WorldLayout.PROTO_WAYS do
			local way = assert(ways[w.id], `Data/WorldWays has no {w.id}`)
			expect({ w.id, way.from, way.to }).toEqual({ w.id, w.from, w.to })
			expect(way.half > 0).toBe(true)
			expect(#way.blend).toBe(2)
			expect(way.blend[1] >= 0 and way.blend[1] < way.blend[2] and way.blend[2] <= 1).toBe(true)
		end
	end)

	it("every way starts at its city gate, or on its region's land", function()
		for _, w in WorldLayout.PROTO_WAYS do
			local way = wayById(w.id)
			if w.gate == "" then
				-- from one region to the next: no gate, the first point on the `from` map's land
				expect({ w.id, w.from ~= "city" }).toEqual({ w.id, true })
				local why = terrainPending(way)
				if why then
					pending(`{w.id} start`, why)
					continue
				end
				local first = way.pts[1]
				local at = protoOffset(w.from)
				if not inSquare(squares[w.from], first[1], first[2], way.half) then
					error(`{w.id} starts outside the {w.from} square`)
				end
				if not onLand(w.from, first[1] - at.x, first[2] - at.z) then
					error(`{w.id} starts off the {w.from} land (in its rim) at ({first[1]}, {first[2]})`)
				end
				continue
			end
			expect(w.from).toBe("city")
			local gate
			for _, g in Town.city.gates do
				if g.id == w.gate then
					gate = g
				end
			end
			assert(gate, `{w.id}: no city gate {w.gate}`)
			local at = protoOffset("city")
			local d = math.sqrt((way.pts[1][1] - (gate.x + at.x)) ^ 2 + (way.pts[1][2] - (gate.z + at.z)) ^ 2)
			if d > GATE_REACH then
				error(`{w.id} starts {math.floor(d)} studs from gate {w.gate}`)
			end
			-- the gate's portal is one the way replaces, and the gate is open under the prototype only
			expect({ w.id, WorldLayout.portalOff(gate.portal or "", true) }).toEqual({ w.id, true })
			expect(WorldLayout.gateOpen(w.gate, true)).toBe(true)
			expect(WorldLayout.gateOpen(w.gate, false)).toBe(false)
		end
	end)

	it("every way ends on the playable land of its region", function()
		for _, way in WorldWays do
			local why = terrainPending(way)
			if why then
				pending(`{way.id} end`, why)
				continue
			end
			local last = way.pts[#way.pts]
			if way.land then
				-- S4: a way into a land ends past the city's edge on the land's own ground (tests/lands.spec)
				local land = assert(Lands.get(way.land), `{way.id}: no land {way.land}`)
				expect({ way.id, land.map }).toEqual({ way.id, way.to })
				local L = assert(LandTerrain.get(way.land))
				if not L.T.inside(last[1] - land.x, last[2] - land.z) then
					error(`{way.id} ends off the {way.land} land at ({last[1]}, {last[2]})`)
				end
				continue
			end
			local s = squares[way.to]
			if not inSquare(s, last[1], last[2], way.half) then
				error(`{way.id} ends outside the {way.to} square`)
			end
			local at = protoOffset(way.to)
			if not onLand(way.to, last[1] - at.x, last[2] - at.z) then
				error(`{way.id} ends off the {way.to} land (in its rim) at ({last[1]}, {last[2]})`)
			end
		end
	end)

	it("no way crosses the square of a third map", function()
		for _, way in WorldWays do
			for _, p in samples(way.pts) do
				for id, s in squares do
					if id ~= way.from and id ~= way.to and inSquare(s, p[1], p[2], -way.half) then
						error(`{way.id} crosses {id} at ({math.floor(p[1])}, {math.floor(p[2])})`)
					end
				end
			end
		end
	end)
end)

describe("Open world S1: portals", function()
	-- Data/Portals as it was before the prototype (2026-12-16): the prototype being off must leave it so.
	local TODAY = {
		"ashen_ashen_cave",
		"ashen_ashen_lair",
		"ashen_ashen_mine",
		"ashen_cave_exit",
		"ashen_city",
		"ashen_duskwood",
		"ashen_frostpeak",
		"ashen_lair_exit",
		"ashen_mine_exit",
		"city_ashen",
		"city_duskwood",
		"city_frostpeak",
		"city_meadows",
		"dungeon_ashen",
		"dungeon_ashen_exit",
		"dungeon_duskwood",
		"dungeon_duskwood_exit",
		"dungeon_frostpeak",
		"dungeon_frostpeak_exit",
		"dungeon_meadows",
		"dungeon_meadows_exit",
		"duskwood_ashen",
		"duskwood_barrow_exit",
		"duskwood_cave_exit",
		"duskwood_city",
		"duskwood_den_exit",
		"duskwood_duskwood_barrow",
		"duskwood_duskwood_cave",
		"duskwood_duskwood_den",
		"duskwood_meadows",
		"frostpeak_ashen",
		"frostpeak_cave_exit",
		"frostpeak_city",
		"frostpeak_frostpeak_cave",
		"frostpeak_frostpeak_grotto",
		"frostpeak_frostpeak_hold",
		"frostpeak_grotto_exit",
		"frostpeak_hold_exit",
		"meadows_burrow_exit",
		"meadows_cave_exit",
		"meadows_city",
		"meadows_duskwood",
		"meadows_hideout_exit",
		"meadows_meadows_burrow",
		"meadows_meadows_cave",
		"meadows_meadows_hideout",
	}

	local function ids(list: { Portals.Portal }): { string }
		local out = {}
		for _, p in list do
			table.insert(out, p.id)
		end
		table.sort(out)
		return out
	end

	it("with the prototype off (Lune, live) Data/Portals is today's: same count, same ids", function()
		expect(WorldLayout.proto).toBe(false)
		expect(ids(Portals.list)).toEqual(TODAY)
		expect(#Portals.list).toBe(#TODAY)
		for _, id in TODAY do
			expect({ id, WorldLayout.portalOff(id) }).toEqual({ id, false })
			expect({ id, WorldLayout.portalOff(id, false) }).toEqual({ id, false })
		end
		for _, gate in Town.city.gates do
			expect({ gate.id, WorldLayout.gateOpen(gate.id) }).toEqual({ gate.id, false })
		end
		for id in Maps.byId do
			expect({ id, WorldLayout.offset(id) }).toEqual({ id, nil })
		end
	end)

	it("the prototype skips exactly the portals WorldLayout lists, and they exist today", function()
		local listed = 0
		for id in WorldLayout.PROTO_PORTALS_OFF do
			listed += 1
			if not Portals.get(id) then
				error(`WorldLayout.PROTO_PORTALS_OFF names {id}, which is no portal`)
			end
		end
		local kept: { Portals.Portal } = {}
		for _, p in Portals.list do
			if not WorldLayout.portalOff(p.id, true) then
				table.insert(kept, p)
			end
		end
		expect(#kept).toBe(#Portals.list - listed)
		-- every skipped portal joins two open maps (a walked way stands in for it), every kept one does not
		for _, p in Portals.list do
			local joinsOpen = WorldLayout.isOpen(p.map, true) and WorldLayout.isOpen(p.target, true)
			local off = WorldLayout.portalOff(p.id, true)
			if off and not joinsOpen then
				error(`{p.id} is skipped but does not join two open maps`)
			end
			if joinsOpen and not off then
				local walked = false
				for _, way in WorldWays do
					walked = walked
						or (way.from == p.map and way.to == p.target)
						or (way.from == p.target and way.to == p.map)
				end
				if walked then
					error(`{p.id} joins {p.map} and {p.target}, which a way joins, but is kept`)
				end
			end
		end
	end)

	it("a city gate opens under the prototype exactly when its portal is skipped and it is not shut", function()
		local closed = WorldLayout.PROTO_GATES_CLOSED :: { [string]: boolean }
		for _, gate in Town.city.gates do
			local off = gate.portal ~= nil and WorldLayout.portalOff(gate.portal, true)
			local open = off and not closed[gate.id]
			expect({ gate.id, WorldLayout.gateOpen(gate.id, true) }).toEqual({ gate.id, open })
		end
		-- a shut gate is a real gate whose portal goes (no way of its own yet): no field, the barrier stays
		local gates: { [string]: any } = {}
		for _, gate in Town.city.gates do
			gates[gate.id] = gate
		end
		for id in closed do
			local gate = assert(gates[id], `PROTO_GATES_CLOSED names {id}, which is no city gate`)
			expect({ id, WorldLayout.portalOff(gate.portal or "", true) }).toEqual({ id, true })
			expect({ id, WorldLayout.gateOpen(id, true) }).toEqual({ id, false })
			for _, way in WorldLayout.PROTO_WAYS do
				if way.gate == id then
					error(`{way.id} starts at the shut gate {id}: drop it from PROTO_GATES_CLOSED`)
				end
			end
		end
		-- S4: Brama Wilcza and Brama Młyńska open onto Mill Vale (Data/Lands)
		expect(closed.west).toBeNil()
		expect(closed.south).toBeNil()
		expect(WorldLayout.gateOpen("west", true)).toBe(true)
		expect(WorldLayout.gateOpen("south", true)).toBe(true)
		-- the barrier and the drawbridge follow gateOpen alone (Logic/TownGen)
		local structures = fs.readFile("src/shared/Logic/TownGen/Structures.luau")
		expect(string.find(structures, "if not WorldLayout.gateOpen(gate.id) then", 1, true) ~= nil).toBe(true)
		-- no route leads through a shut gate (its portal is skipped, Logic/MapRoute)
		local MapRoute = require("../src/shared/Logic/MapRoute")
		for id in closed do
			for _, map in WorldLayout.PROTO_OPEN do
				for _, other in WorldLayout.PROTO_OPEN do
					local exit = MapRoute.nextExit(map, other, nil, true)
					if exit and exit.id == gates[id].portal then
						error(`the route {map} -> {other} goes through the shut gate {id}`)
					end
				end
			end
		end
	end)
end)

describe("Open world S1: ground along the ways", function()
	it("the checker finds a seam step and a slope too steep (synthetic ground)", function()
		local a: Square = { id = "a", x1 = -100, z1 = -100, x2 = 0, z2 = 100 }
		local b: Square = { id = "b", x1 = 0, z1 = -100, x2 = 100, z2 = 100 }
		local pts = { { -80, 0 }, { 80, 0 } }
		local flat = function(_x: number, _z: number): number
			return 5
		end
		local raised = function(_x: number, _z: number): number
			return 9
		end
		local steep = function(x: number, _z: number): number
			return 5 + math.max(0, x - 40) -- 45° past x 40
		end
		expect(checkWay(pts, { { square = a, height = flat }, { square = b, height = flat } }, nil)).toBeNil()
		local seam = checkWay(pts, { { square = a, height = flat }, { square = b, height = raised } }, nil)
		expect(seam ~= nil and string.find(seam, "seam a -> b", 1, true) ~= nil).toBe(true)
		local slope = checkWay(pts, { { square = a, height = flat }, { square = b, height = steep } }, nil)
		expect(slope ~= nil and string.find(slope, "slope", 1, true) ~= nil).toBe(true)
		-- a way across a gap with no provider there is reported, a gap provider closes it
		local apart: Square = { id = "b", x1 = 20, z1 = -100, x2 = 100, z2 = 100 }
		local open = checkWay(pts, { { square = a, height = flat }, { square = apart, height = flat } }, nil)
		expect(open ~= nil and string.find(open, "no height provider for gap", 1, true) ~= nil).toBe(true)
		expect(checkWay(pts, { { square = a, height = flat }, { square = apart, height = flat } }, flat)).toBeNil()
	end)

	for _, w in WorldLayout.PROTO_WAYS do
		it(`{w.id}: the ground meets at the seams and the floor is walkable`, function()
			local why = READY[w.id] and READY[w.id]()
			if why == nil and not READY[w.id] then
				why = "no READY entry for this way in tests/openworld.spec.luau"
			end
			if why then
				pending(w.id, why)
				return
			end
			local way = wayById(w.id)
			local pieces = {}
			for _, mapId in { way.from, way.to } do
				local fn = mapHeight(mapId)
				assert(fn, `{w.id}: no height function for {mapId}`)
				table.insert(pieces, { square = squares[mapId], height = fn })
			end
			local problem = checkWay(way.pts, pieces, GAP_HEIGHT[w.id])
			if problem then
				error(`{w.id}: {problem}`)
			end
		end)
	end
end)

describe("Open world S1: measurement (Logic/WorldPerf)", function()
	it("takes nearest-rank percentiles", function()
		local sorted = { 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 }
		expect(WorldPerf.percentile(sorted, 0.5)).toBe(5)
		expect(WorldPerf.percentile(sorted, 0.95)).toBe(10)
		expect(WorldPerf.percentile(sorted, 0)).toBe(1)
		expect(WorldPerf.percentile({}, 0.5)).toBe(0)
	end)

	it("writes the startup line: times, slowest map first, memory tags", function()
		local line = WorldPerf.startupLine({
			proto = true,
			mode = "world",
			startup = 12.345,
			late = 20,
			ready = 35.5,
			terrain = 8.1,
			blocks = 900,
			longest = { seconds = 0.91, map = "city" },
			memory = 1234.4,
			tags = { { name = "TerrainVoxels", mb = 120.2 } },
			maps = {
				{ id = "city", seconds = 3.2, parts = 4500, terrain = 1.2, late = false },
				{ id = "duskwood", seconds = 9.5, parts = 7000, terrain = 4, late = true },
			},
		})
		expect(string.sub(line, 1, #WorldPerf.PREFIX)).toBe(WorldPerf.PREFIX)
		for _, want in
			{
				"proto=on",
				"startup 12.35 s",
				"background 20.00 s",
				"all built 35.50 s",
				"terrain 8.10 s in 900 blocks",
				"longest run 0.91 s (city)",
				"memory 1234 MB (TerrainVoxels 120)",
				"2 maps, 11500 parts",
				"duskwood* 9.50 s 7000 p (terrain 4.00 s), city 3.20 s 4500 p",
			}
		do
			expect({ want, string.find(line, want, 1, true) ~= nil }).toEqual({ want, true })
		end
	end)

	it("samples a walk: FPS percentiles, spikes with the position, memory and parts", function()
		local w = WorldPerf.newWalk()
		for i = 1, 100 do
			local dt = if i % 15 == 0 then 0.1 else 1 / 60 -- 6 spikes: the 95th frame time is one
			WorldPerf.frame(w, dt, i / 60, i, 5, -i)
		end
		WorldPerf.row(w, { t = 1, fps = 55, memory = 900, parts = 1000, instances = 5000, x = 0, z = 0 })
		WorldPerf.row(w, { t = 2, fps = 50, memory = 950, parts = 1500, instances = 6000, x = 30, z = 40 })
		expect(w.count).toBe(100)
		expect(w.spikeCount).toBe(6)
		expect(w.distance).toBeNear(50, 1e-6)
		local lines = WorldPerf.summary(w, true)
		local text = table.concat(lines, "\n")
		for _, want in
			{
				"walk proto=on",
				"100 frames",
				"50 studs walked",
				"FPS p50 60, p5 10",
				"spikes > 50 ms: 6",
				"memory 900..950 MB (last 950)",
				"parts streamed in 1000..1500 (last 1500)",
				"spike 100 ms at",
			}
		do
			expect({ want, string.find(text, want, 1, true) ~= nil }).toEqual({ want, true })
		end
		for _, line in lines do
			expect(string.sub(line, 1, #WorldPerf.PREFIX)).toBe(WorldPerf.PREFIX)
		end
	end)

	it("/walkperf is an admin command that reaches only the admin's client, and the startup line is logged", function()
		local AdminCommands = require("../src/shared/Data/AdminCommands")
		local pl = require("../src/shared/Data/Localization/pl")
		local en = require("../src/shared/Data/Localization/en")
		local def = assert(AdminCommands.get("walkperf"), "walkperf")
		expect(def.category).toBe("perf")
		expect(def.args[1].options).toEqual({ "start", "stop" })
		for _, key in { "admin.usage.walkperf", "admin.walkperf.start", "admin.walkperf.stop" } do
			expect(type((pl :: any)[key])).toBe("string")
			expect(type((en :: any)[key])).toBe("string")
		end
		local server = fs.readFile("src/server/Admin/Perf.luau")
		expect(string.find(server, 'Net.Fire(player, "AdminClient", "walkperf"', 1, true) ~= nil).toBe(true)
		local client = fs.readFile("src/client/Controllers/WalkPerfController.luau")
		expect(string.find(client, 'action ~= "walkperf"', 1, true) ~= nil).toBe(true)
		local builder = fs.readFile("src/server/World/WorldBuilder.luau")
		expect(string.find(builder, "print(WorldPerf.startupLine(", 1, true) ~= nil).toBe(true)
	end)
end)
