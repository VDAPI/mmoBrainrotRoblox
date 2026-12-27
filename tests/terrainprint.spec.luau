--!strict
-- 2026-12-24 (perf/teren): a checksum of the ground of every map, to the last bit: the material and the occupancy of every
-- cell of a few of the writers' blocks, and the height, the record and the material of columns off the grid. The terrain
-- modules answer from lists of what is near, from remembered noise and from the rows of the block before (the server's
-- start); this says that none of it moves a voxel. The numbers come from the code before those short cuts.
-- A change that SHOULD move the ground: run `lune run tests/run.luau terrainprint` and copy the printed numbers of the
-- changed maps into PRINTS. The whole maps, not only samples: `lune run tools/terrain_perf.luau hash` in both checkouts.

local serde = require("@lune/serde")

local CaveShapes = require("../src/shared/Data/CaveShapes")
local CaveTerrain = require("../src/shared/Logic/CaveTerrain")
local FillerTerrain = require("../src/shared/Logic/FillerTerrain")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Lands = require("../src/shared/Data/Lands")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local PassGap = require("../src/shared/Logic/PassGap")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local Test = require("./Test")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local WorldFiller = require("../src/shared/Logic/WorldFiller")

local describe, it, expect = Test.describe, Test.it, Test.expect

local BLOCK, N, BOTTOM, LAYERS = 64, 16, -24, 24
local COLUMNS = 150

local PRINTS: { [string]: string } = {
	ashen = "c487b7458fda2a4e", -- 2026-12-27: sand on the cut slip faces of the dunes; 2026-12-26: the basilisks' lair on a wider level round (r 97 -> 103) for its v02 model
	ashen_cave = "8cbcf78dcef3ad4b",
	ashen_lair = "33b1572d9126496d",
	ashen_mine = "ad8349670255a682",
	city = "2f71a414a37e5780", -- 2026-12-27: Katedralna joined, the even road round the arena, the Four Paths' ways; 2026-12-25: the plaza's ways; the postern's path to the larger Meadows
	banditlands = "cc5377ddcce838dd", -- 2026-12-25 (laki-wyglad): meadow tones for the bare blotches, beds of stone, a steeper canyon wall
	coast = "cc7e69053493b97a",
	dungeon_ashen = "a24a5c427875ab34",
	dungeon_duskwood = "7d943f2e7ff690d4",
	dungeon_frostpeak = "63ff7a00a9dd2f5c",
	dungeon_meadows = "7f92b0b032e7aec8",
	duskwood = "282100ef62aa475f", -- 2026-12-25: the roads from Wolf Gorge and the smugglers' tunnel
	duskwood_barrow = "9e291007707bc29d",
	duskwood_cave = "e868d262418d5097",
	duskwood_den = "4e196c4fb1f701c6",
	filler = "4334d33ac3384a0b", -- 2026-12-25: open to Szronowa Dzicz west of the Frost Peaks
	foothills = "ae9f99a06b579ac6", -- 2026-12-25 (laki-wyglad): meadow tones, beds of stone on the rim
	frostpeak = "133afbb339684330", -- 2026-12-25: the west edge open onto rimewilds, the yeti's spur road gone
	frostpeak_cave = "561cd2a0a1a7f68e",
	frostpeak_grotto = "220d180c0493bf17",
	frostpeak_hold = "0983cca2cce65f8a",
	meadows = "d693fe0f495aa6e6", -- 2026-12-25: the bigger Meadows (larger grounds, the Bears' Dell, the alder brook)
	meadows_burrow = "6fcacf96ae508bcc",
	meadows_cave = "9801427377c7a88f",
	meadows_hideout = "ca1085294af7de9e",
	millvale = "e35c2e8a728daf8e", -- 2026-12-26: the ground of the Crows' Field v03 (Data/Lands/CrowGround)
	["pass popielne_schody 2"] = "2f3f9974102c4476",
	["pass spalony_brod 1"] = "67c8e54844a78d53",
	["pass szlak_olbrzymow 4"] = "394428a0b2209aff",
	["pass wiszacy_most 3"] = "6de9353f4691df5b",
	emberlands = "76ba95f8097ce583", -- 2026-12-25: Kraina Żaru, the Ashen Wastes' land
	oldwood = "7b5f7d086cc55f70", -- 2026-12-25: Stary Bór, the Duskwood's first land
	rimewilds = "5911484499c4b620", -- 2026-12-25: Szronowa Dzicz, the Frost Peaks' land
	sheepdowns = "f814760783dabfba", -- 2026-12-25 (laki-wyglad): meadow tones, beds of stone, three gullies in the west rim, the south-east corner rounded
}

local function describeValue(value: any): string
	if type(value) == "table" then
		local keys: { string } = {}
		for k in value do
			table.insert(keys, k)
		end
		table.sort(keys)
		local parts: { string } = {}
		for _, k in keys do
			table.insert(parts, `{k}={describeValue(value[k])}`)
		end
		return `\{{table.concat(parts, ",")}\}`
	elseif type(value) == "number" then
		return string.format("%.17g", value)
	end
	return tostring(value)
end

local function short(rows: { string }): string
	return string.sub(serde.hash("sha256", table.concat(rows, "\n")), 1, 16)
end

-- A map's writer, its corner blocks and its columns
type Ground = {
	voxels: any,
	sample: ((x: number, z: number) -> any)?,
	paint: ((x: number, z: number, h: number, slope: number, info: any) -> string)?,
	hx: number,
	hz: number,
	cx: number?,
	cz: number?,
}

local grounds: { [string]: Ground } = {
	city = {
		voxels = TownTerrain.voxels,
		sample = TownTerrain.heightAt,
		hx = 600,
		hz = 600,
	},
	meadows = {
		voxels = MeadowsTerrain.voxels,
		sample = MeadowsTerrain.sample,
		paint = MeadowsTerrain.materialAt,
		hx = MeadowsTerrain.HALF,
		hz = MeadowsTerrain.HALF,
	},
	filler = { voxels = FillerTerrain.get().voxels, hx = 2400, hz = 2400 },
}
for _, id in { "duskwood", "ashen", "frostpeak", "coast" } do
	local T = assert(RegionTerrain.get(id))
	grounds[id] = { voxels = T.voxels, sample = T.sample, paint = T.materialAt, hx = T.HALF, hz = T.HALF }
end
for _, land in Lands.active() do
	local L = assert(LandTerrain.get(land.id))
	grounds[land.id] = { voxels = L.voxels, sample = L.sample, paint = L.materialAt, hx = L.hx, hz = L.hz }
end
for i, gap in PassGap.all() do
	local r = gap.rect
	grounds[`pass {gap.pass.id} {i}`] = {
		voxels = gap.voxels,
		hx = (r.x1 - r.x0) / 2,
		hz = (r.z1 - r.z0) / 2,
		cx = (r.x0 + r.x1) / 2,
		cz = (r.z0 + r.z1) / 2,
	}
end
for id in CaveShapes.byMap do
	local C = assert(CaveTerrain.get(id))
	grounds[id] = { voxels = C.voxels, sample = C.column, hx = C.HALF, hz = C.HALF }
end

-- the south-west corners of the blocks: two in a row along z (the second one reuses rows of the first) by the middle, one
-- halfway out and one on the map's edge
local function blocksOf(g: Ground): { { number } }
	local function snap(v: number): number
		return math.floor(v / 4) * 4
	end
	local cx, cz = g.cx or 0, g.cz or 0
	return {
		{ snap(cx - g.hx * 0.1), snap(cz - g.hz * 0.2) },
		{ snap(cx - g.hx * 0.1), snap(cz - g.hz * 0.2) + BLOCK },
		{ snap(cx + g.hx * 0.45), snap(cz - g.hz * 0.55) },
		{ snap(cx - g.hx) - 16, snap(cz + g.hz * 0.3) },
	}
end

local function rowsOf(g: Ground, palette: { [string]: any }?): { string }
	local rows: { string } = {}
	for _, at in blocksOf(g) do
		local v = g.voxels(at[1], at[2], N, N, BOTTOM, LAYERS, palette)
		for i = 1, N do
			for y = 1, LAYERS do
				local cells = v.occupancy[i][y]
				local occ: { string } = table.create(N)
				for k = 1, N do
					occ[k] = string.format("%.17g", cells[k])
				end
				table.insert(rows, table.concat(v.materials[i][y], ",") .. table.concat(occ, ","))
			end
		end
	end
	return rows
end

local function printOf(g: Ground): string
	local rows = rowsOf(g)
	local sample = g.sample
	if sample then
		local s = 4711
		local function rnd(): number
			s = (s * 16807) % 2147483647
			return s / 2147483647
		end
		for _ = 1, COLUMNS do
			local x, z = (rnd() * 2.2 - 1.1) * g.hx, (rnd() * 2.2 - 1.1) * g.hz
			local h, info = (sample :: any)(x, z)
			local row = `{describeValue(h)} {describeValue(info)}`
			if g.paint then
				row ..= g.paint(x, z, h, rnd() * 1.4, info)
			end
			table.insert(rows, row)
		end
	end
	return short(rows)
end

local ids: { string } = {}
for id in grounds do
	table.insert(ids, id)
end
table.sort(ids)

describe("The ground's checksums (terrainprint)", function()
	for _, id in ids do
		it(`{id}: every voxel and column as pinned`, function()
			local got = printOf(grounds[id])
			if got ~= PRINTS[id] then
				print(`	["{id}"] = "{got}",`)
			end
			expect(got).toBe(PRINTS[id])
		end)
	end

	it("no pinned number without its map", function()
		for id in PRINTS do
			expect(grounds[id] ~= nil).toBe(true)
		end
	end)

	it("a palette changes the names only", function()
		-- the server's writers hand Enum.Material by name (World/TerrainWriter); here every name stands for itself
		local same = setmetatable({}, {
			__index = function(_, name)
				return name
			end,
		}) :: any
		for _, id in { "city", "meadows", "ashen", "foothills", "filler", "ashen_cave" } do
			expect(short(rowsOf(grounds[id], same))).toBe(short(rowsOf(grounds[id])))
		end
	end)

	it("the filler's blocks answer as classify does", function()
		local filler = FillerTerrain.get()
		local x1, z1, x2, z2 = WorldFiller.bounds()
		x1, z1 = math.floor(x1 / BLOCK) * BLOCK, math.floor(z1 / BLOCK) * BLOCK
		local wrong, filled = 0, 0
		for bx = x1, x2 - 1, BLOCK do
			for bz = z1, z2 - 1, BLOCK do
				local fills = filler.fillsIn(bx, bz, bx + BLOCK, bz + BLOCK)
				for _, at in { { 2, 2 }, { 62, 2 }, { 2, 62 }, { 62, 62 }, { 30, 34 } } do
					local x, z = bx + at[1], bz + at[2]
					local want = filler.classify(x, z) == "filler"
					filled += if want then 1 else 0
					if (fills ~= nil and fills(x, z)) ~= want then
						wrong += 1
					end
				end
			end
		end
		expect(wrong).toBe(0)
		expect(filled > 100).toBe(true)
	end)

	it("fbm is the sum of its valueNoise octaves, to the last bit", function()
		local s = 99
		local function rnd(): number
			s = (s * 16807) % 2147483647
			return s / 2147483647
		end
		for n = 1, 2000 do
			local x, z = (rnd() - 0.5) * 3000, (rnd() - 0.5) * 3000
			local scale, seed, octaves = ({ 9, 40, 170 })[n % 3 + 1], n % 7, n % 4 + 1
			local total, amp, norm, f = 0, 1, 0, 1 / scale
			for i = 1, octaves do
				total += amp * TerrainLayers.valueNoise(x * f + i * 17.3, z * f - i * 9.1, seed + i * 13)
				norm += amp
				amp *= 0.5
				f *= 2
			end
			expect(TerrainLayers.fbm(x, z, scale, seed, octaves)).toBe(total / norm)
		end
	end)
end)
