--!strict
-- 2026-12-08 (owner: "mapa jest nadal kwadratowa na podglądzie M"): the map windows drop painted pictures of a map's
-- old shape (Logic/UiArt.paintedFrame) and draw a relief of the land as it is built (Logic/MapRelief).
local Maps = require("../src/shared/Data/Maps")
local MapRelief = require("../src/shared/Logic/MapRelief")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local Registry = require("../src/shared/Data/UiArt")
local T = require("./Test")
local UiArt = require("../src/shared/Logic/UiArt")

local REGIONS = { "meadows", "duskwood", "ashen", "frostpeak" }
local SIZE = 32

local function pixel(pixels: buffer, size: number, i: number, j: number): (number, number, number, number)
	local o = (j * size + i) * 4
	return buffer.readu8(pixels, o),
		buffer.readu8(pixels, o + 1),
		buffer.readu8(pixels, o + 2),
		buffer.readu8(pixels, o + 3)
end

T.describe("Painted maps of an old shape (2026-12-08)", function()
	T.it("drops the pictures of the reshaped regions and keeps every other one", function()
		-- R06 (plan B): the city grew from 800 studs to 1200; its painted map waits for a new picture (the map window
		-- draws the plan's sketch, Logic/TownSketch)
		local reshaped = table.clone(REGIONS)
		table.insert(reshaped, "city")
		for _, id in reshaped do
			T.expect(UiArt.mapFrame(id) ~= nil).toBe(true) -- the old picture is still in the registry
			T.expect(UiArt.paintedFrame(id)).toBe(nil)
		end
		for id, frame in Registry.MAP_FRAMES do
			if not table.find(reshaped, id) then
				T.expect(UiArt.paintedFrame(id)).toBe(frame)
			end
		end
	end)

	T.it("takes a picture framed by the map as it is, within the slack", function()
		local map = assert(Maps.get("meadows"))
		local side = math.max(map.size.x, map.size.z)
		local fits = { x0 = -side / 2 + 10, z0 = -side / 2, size = side - 20 }
		local slack = side * UiArt.FRAME_SLACK
		local function judged(frame: UiArt.Frame): boolean
			return math.abs(frame.size - side) <= slack
				and math.abs(frame.x0 + frame.size / 2) <= slack
				and math.abs(frame.z0 + frame.size / 2) <= slack
		end
		T.expect(judged(fits)).toBe(true)
		T.expect(judged({ x0 = -800, z0 = -800, size = 1600 })).toBe(false)
	end)
end)

T.describe("Relief of the land (2026-12-08)", function()
	T.it("reads the Meadows and the shaped regions, nothing else", function()
		for _, id in REGIONS do
			T.expect(MapRelief.has(id)).toBe(true)
		end
		for _, id in { "city", "meadows_cave", "dungeon_meadows", "arena_pit", "nowhere" } do
			T.expect(MapRelief.has(id)).toBe(false)
		end
	end)

	T.it("covers the square of the map's sketch, centred", function()
		for _, id in REGIONS do
			local map = assert(Maps.get(id))
			local x0, z0, side = MapRelief.frame(id)
			T.expect(side).toBe(math.max(map.size.x, map.size.z))
			T.expect(x0).toBe(-side / 2)
			T.expect(z0).toBe(-side / 2)
		end
	end)

	T.it("renders every pixel opaque, the same picture in slices as at once", function()
		local whole = assert(MapRelief.render("duskwood", SIZE))
		local job = assert(MapRelief.new("duskwood", SIZE))
		local slices = 0
		while not MapRelief.step(job, -1) do -- a deadline already past: one look's worth of work per call
			slices += 1
			T.expect(MapRelief.progress(job) < 1).toBe(true)
		end
		T.expect(slices > 10).toBe(true)
		T.expect(MapRelief.progress(job)).toBe(1)
		T.expect(buffer.tostring(job.pixels) == buffer.tostring(whole)).toBe(true)
		for j = 0, SIZE - 1 do
			for i = 0, SIZE - 1 do
				local _, _, _, a = pixel(whole, SIZE, i, j)
				T.expect(a).toBe(255)
			end
		end
	end)

	T.it("paints water blue and dims the mountains past the free edge", function()
		local size = 128
		local pixels = assert(MapRelief.render("meadows", size))
		local x0, z0, side = MapRelief.frame("meadows")
		local function at(x: number, z: number): (number, number, number)
			local i = math.floor((x - x0) / side * size)
			local j = math.floor((z - z0) / side * size)
			local r, g, b = pixel(pixels, size, i, j)
			return r, g, b
		end
		-- the Toad Pond's deepest lobe
		T.expect(MapTerrain.water("meadows", -480, 530) ~= nil).toBe(true)
		local r, g, b = at(-480, 530)
		T.expect(b > r and b > g).toBe(true)
		-- a corner of the square lies in the mountains past the edge: darker than the open land at the centre
		local function luma(x: number, z: number): number
			local cr, cg, cb = at(x, z)
			return 0.3 * cr + 0.59 * cg + 0.11 * cb
		end
		local corner, centre = 0, 0
		for k = 0, 4 do
			corner += luma(x0 + 20 + k * 8, z0 + 20)
			centre += luma(-100 + k * 40, 170) -- (2026-12-23: north of it lies the Crows' Field, bare dark soil)
		end
		T.expect(corner < centre * 0.8).toBe(true)
	end)
end)
