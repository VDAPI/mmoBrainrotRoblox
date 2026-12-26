--!strict
-- perf/budowa: how hard the background build works and in which order (Logic/BuildPace, Config.WorldBuild), and the
-- walls round the ground that is not there yet (Logic/BuiltEdge, World/BuildGuard).

local fs = require("@lune/fs")

local Test = require("./Test")
local describe, it, expect = Test.describe, Test.it, Test.expect

local BuildPace = require("../src/shared/Logic/BuildPace")
local BuiltEdge = require("../src/shared/Logic/BuiltEdge")
local Config = require("../src/shared/Config")
local Lands = require("../src/shared/Data/Lands")
local Maps = require("../src/shared/Data/Maps")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldWays = require("../src/shared/Data/WorldWays")

local BUILD = Config.WorldBuild
local LATE: { string } = {}
local STANDING: { string } = {}
for _, id in WorldLayout.PROTO_OPEN do
	local map = assert(Maps.get(id))
	table.insert(if map.buildLate then LATE else STANDING, id)
end

local function rectOf(id: string): BuildPace.Rect
	local at, map = Maps.origin(id) :: any, assert(Maps.get(id))
	local hx, hz = map.size.x / 2, map.size.z / 2
	return { x1 = at.x - hx, z1 = at.z - hz, x2 = at.x + hx, z2 = at.z + hz }
end

describe("the build's pace", function()
	it("works hard for nobody, softly for players, harder for one who waits", function()
		expect(BuildPace.mode(0, false, false)).toBe("empty")
		expect(BuildPace.mode(3, false, false)).toBe("play")
		expect(BuildPace.mode(3, false, true)).toBe("wanted")
		expect(BuildPace.mode(1, true, false)).toBe("wanted")
		-- the first player of a fresh server, still at the loading screen: nobody's game to slow down
		expect(BuildPace.mode(0, true, false)).toBe("empty")
		local s = BUILD.slice
		expect(s.play < s.wanted and s.wanted < s.empty and s.empty < s.startup).toBe(true)
	end)

	it("pays a long run back in idle frames, up to a limit", function()
		expect(BuildPace.rest(0.0059, 0.005, 10)).toBe(1)
		expect(BuildPace.rest(0.012, 0.005, 10)).toBe(2)
		expect(BuildPace.rest(2, 0.005, 10)).toBe(10)
		expect(BuildPace.rest(0.005, 0.005, 0)).toBe(1)
	end)

	it("forecasts load and time", function()
		-- 60 s of work, 5 ms a frame, 15 ms of the game's own: 20 ms frames, a quarter of the time worked
		local load, seconds = BuildPace.forecast(60, 0.005, 0.015, 1 / 60)
		expect(load).toBeNear(0.25, 1e-9)
		expect(seconds).toBeNear(240, 1e-6)
		-- a light game: never more often than the server's beat
		load = BuildPace.forecast(60, 0.005, 0.002, 1 / 60)
		expect(load).toBeNear(0.3, 1e-9)
	end)

	it("takes the map waited for, then the nearest to a player, then the nearest to the city", function()
		local rects = {}
		for _, id in LATE do
			rects[id] = rectOf(id)
		end
		local home = { x = 0, z = 0 }
		local order = {}
		local left = table.clone(LATE)
		while #left > 0 do
			local id = assert(BuildPace.next(left, rects, {}, {}, home))
			table.insert(order, id)
			table.remove(left, table.find(left, id))
		end
		expect(order).toEqual({ "duskwood", "ashen", "coast", "frostpeak" })
		expect(BuildPace.next(LATE, rects, {}, { { x = -200, z = 1900 } }, home)).toBe("coast")
		-- a player in a cave of the Frost Peaks comes before the near one, a waiting character before both
		local far = { { x = -200, z = 1900 } }
		expect(BuildPace.next(LATE, rects, {}, far, home, { frostpeak = true })).toBe("frostpeak")
		expect(BuildPace.next(LATE, rects, { ashen = 1 }, far, home, { frostpeak = true })).toBe("ashen")
		expect(BuildPace.next(LATE, rects, { frostpeak = 1 }, { { x = -200, z = 1900 } }, home)).toBe("frostpeak")
		expect(BuildPace.next({}, rects, {}, {}, home)).toBeNil()
	end)
end)

describe("ground still being built", function()
	-- whether the straight way a -> b crosses one of the axis-aligned segments
	local function crosses(segments: { { number } }, ax: number, az: number, bx: number, bz: number): boolean
		for _, s in segments do
			local onX = s[1] == s[3]
			local from, to, at = if onX then ax else az, if onX then bx else bz, if onX then s[1] else s[2]
			if (from - at) * (to - at) <= 0 and from ~= to then
				local t = (at - from) / (to - from)
				local u = if onX then az + (bz - az) * t else ax + (bx - ax) * t
				local lo, hi = if onX then s[2] else s[1], if onX then s[4] else s[3]
				if u >= math.min(lo, hi) and u <= math.max(lo, hi) then
					return true
				end
			end
		end
		return false
	end
	local function inside(id: string, x: number, z: number): boolean
		return BuildPace.distance({ x = x, z = z }, rectOf(id)) == 0
	end

	local standing = BuiltEdge.standing(STANDING)
	local coming: { [string]: { { number } } } = {}
	for _, id in LATE do
		coming[id] = BuiltEdge.coming(id)
	end

	it("no walked way leaves the first ground, none enters a map not built", function()
		for _, way in WorldWays do
			local within, without, met = false, false, false
			for i, p in way.pts do
				local q = way.pts[i + 1]
				local at = { x = p[1], z = p[2] }
				local far = math.min(BuildPace.distance(at, rectOf("city")), BuildPace.distance(at, rectOf("meadows")))
				within, without = within or far == 0, without or far > 128
				met = met or (q ~= nil and crosses(standing, p[1], p[2], q[1], q[2]))
			end
			if within and without then
				expect({ way.id, met }).toEqual({ way.id, true })
			end
			-- (the ring stands a margin outside the map's square: anywhere along the way)
			for _, id in LATE do
				within, without, met = false, false, false
				for i, p in way.pts do
					local q = way.pts[i + 1]
					within = within or inside(id, p[1], p[2])
					without = without or BuildPace.distance({ x = p[1], z = p[2] }, rectOf(id)) > 128
					met = met or (q ~= nil and crosses(coming[id], p[1], p[2], q[1], q[2]))
				end
				if within and without then
					expect({ way.id, id, met }).toEqual({ way.id, id, true })
				end
			end
		end
	end)

	it("the city and the Meadows stay one walkable ground", function()
		expect(crosses(standing, 500, 0, 700, 0)).toBe(false)
		expect(crosses(standing, 0, 0, 500, 500)).toBe(false)
	end)

	it("a closed ring of a few walls each, on the standing side of the edge", function()
		for id, segments in coming do
			expect({ id, #segments >= 4 and #segments <= 24 }).toEqual({ id, true })
			-- from the map's middle every direction meets its ring
			local at = Maps.origin(id) :: any
			for k = 0, 31 do
				local a = k * math.pi / 16 + 0.01
				expect(crosses(segments, at.x, at.z, at.x + math.cos(a) * 4000, at.z + math.sin(a) * 4000)).toBe(true)
			end
		end
		expect(#standing <= 40).toBe(true)
	end)

	it("two late maps share a few columns at most, and the later map's part comes out the same alone", function()
		local columns = 0
		for i, a in LATE do
			for j, b in LATE do
				if i ~= j and a < b then
					local T = assert(RegionTerrain.get(b))
					local at = Maps.origin(b) :: any
					for _, r in BuiltEdge.shared(a, b) do
						columns += (r.x2 - r.x1) * (r.z2 - r.z1) / 16
						-- the shared part of the block written alone = the same columns of the whole block
						local ny = 40
						local block = T.voxels(r.bx, r.bz, 16, 16, -24, ny, nil)
						local x0, z0 = r.x1 - at.x, r.z1 - at.z
						local nx, nz = (r.x2 - r.x1) // 4, (r.z2 - r.z1) // 4
						local alone = T.voxels(x0, z0, nx, nz, -24, ny, nil)
						local di, dk = (x0 - r.bx) // 4, (z0 - r.bz) // 4
						local differ = 0
						for x = 1, nx do
							for y = 1, ny do
								for z = 1, nz do
									if
										alone.materials[x][y][z] ~= block.materials[x + di][y][z + dk]
										or alone.occupancy[x][y][z] ~= block.occupancy[x + di][y][z + dk]
									then
										differ += 1
									end
								end
							end
						end
						expect({ a, b, differ }).toEqual({ a, b, 0 })
					end
				end
			end
		end
		expect(columns > 0 and columns < 100).toBe(true)
		expect(#Lands.active() > 0).toBe(true)
	end)

	it("the server stands and drops the walls at the right moments", function()
		local builder = fs.readFile("src/server/World/WorldBuilder.luau")
		local function at(text: string): number
			return (string.find(builder, text, 1, true)) or error(`missing in WorldBuilder: {text}`)
		end
		expect(
			at("BuildGuard.raise(root, standing, WorldBuilder.late, pace)") < at("function WorldBuilder.buildLate()")
		).toBe(true)
		expect(at("writeLand(table.remove(homeLands, index)") < at("BuildGuard.open(BuildGuard.STANDING)")).toBe(true)
		expect(at("if buildMap(map, root, true, pace) then\n			local w") < at("BuildGuard.open(id)")).toBe(true)
		local watcher = fs.readFile("src/server/Services/RegionWatcherService.luau")
		expect(string.find(watcher, "WorldService.ByUnbuilt(", 1, true) ~= nil).toBe(true)
	end)
end)
