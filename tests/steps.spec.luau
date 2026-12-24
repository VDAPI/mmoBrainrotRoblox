--!strict
-- perf/budowa: the world build's pure work in short steps (Logic/Steps): the generators, the walls, the contours and the
-- terrain blocks come out the same whether they run in one go or stop at every pause with other work in between.

local Test = require("./Test")
local describe, it, expect = Test.describe, Test.it, Test.expect

local Steps = require("../src/shared/Logic/Steps")
local FillerTerrain = require("../src/shared/Logic/FillerTerrain")
local LandGen = require("../src/shared/Logic/LandGen")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local Rng = require("../src/shared/Logic/Rng")
local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local WorldGen = require("../src/shared/Logic/WorldGen")

-- Everything in a value as one string (tables by sorted keys; numbers whole).
local function print_(value: any, out: { string }, seen: { [any]: boolean })
	if type(value) == "table" then
		if seen[value] then
			table.insert(out, "@")
			return
		end
		seen[value] = true
		local keys = {}
		for k in value do
			table.insert(keys, k)
		end
		table.sort(keys, function(a, b)
			return if type(a) == type(b) then a < b else type(a) < type(b)
		end)
		for _, k in keys do
			table.insert(out, `{k}=`)
			print_(value[k], out, seen)
		end
		seen[value] = nil
	elseif type(value) == "number" then
		table.insert(out, string.format("%.17g;", value))
	elseif type(value) ~= "function" then
		table.insert(out, `{value};`)
	end
end
local function mark(value: any): number
	local out: { string } = {}
	print_(value, out, {})
	return Rng.seedOf(table.concat(out))
end

-- Runs `fn` with a stop at every pause and `between` in each `every`-th stop; returns its result and the stops.
local function stepped(fn: () -> any, between: (() -> ())?, every: number?): (any, number)
	local quantum = Steps.QUANTUM
	Steps.QUANTUM = 0
	local stops = 0
	local result = Steps.run(fn, function()
		stops += 1
		if between and stops % (every or 1) == 0 then
			between()
		end
	end)
	Steps.QUANTUM = quantum
	return result, stops
end

describe("work in steps", function()
	it("returns the result, gives the turn back at pauses, does nothing outside a run", function()
		Steps.pause()
		expect(Steps.stepping()).toBe(false)
		local result, stops = stepped(function()
			local sum = 0
			for i = 1, 10 do
				Steps.pause()
				sum += i
			end
			return sum
		end)
		expect({ result, stops }).toEqual({ 55, 10 })
		expect(Steps.run(function()
			return 7
		end)).toBe(7)
	end)

	it("passes an error on with its place", function()
		local ok, err = pcall(stepped, function()
			Steps.pause()
			error("broken step")
		end)
		expect(ok).toBe(false)
		expect(string.find(tostring(err), "broken step", 1, true) ~= nil).toBe(true)
		expect(Steps.stepping()).toBe(false)
	end)

	it("lets a second caller finish a job half done, once", function()
		local runs = 0
		local cache: { number }? = nil
		local job = Steps.job(function(): { number }
			runs += 1
			local out = {}
			for i = 1, 20 do
				Steps.pause()
				table.insert(out, i)
			end
			cache = out
			return out
		end)
		local function get(): { number }
			return cache or job()
		end
		local seen: { number }? = nil
		local result = stepped(get, function()
			seen = seen or get() -- a service asks while the build is on its way through it
		end, 5)
		expect(runs).toBe(1)
		expect(result == seen).toBe(true)
		expect(#result).toBe(20)
	end)

	it("a thread the run starts goes on without stopping", function()
		local job = Steps.job(function()
			for _ = 1, 5 do
				Steps.pause()
			end
			return 4
		end)
		local result, stops = stepped(function()
			Steps.pause()
			local got = 0
			coroutine.resume(coroutine.create(function()
				Steps.pause()
				got = job()
			end))
			return got
		end)
		expect({ result, stops }).toEqual({ 4, 1 })
	end)

	it("a job inside a job steps through both", function()
		local inner = Steps.job(function()
			for _ = 1, 5 do
				Steps.pause()
			end
			return 2
		end)
		local outer = Steps.job(function()
			Steps.pause()
			return inner() + 1
		end)
		local result, stops = stepped(outer)
		expect({ result, stops }).toEqual({ 3, 7 - 1 })
	end)
end)

-- The cached generators keep their first answer, so the stepped run and the plain one each need a fresh load: the marks
-- of the plain runs of the cached ones are taken from the uncached parts under them.
describe("the world's work in steps", function()
	local function same(name: string, fn: () -> any, between: (() -> ())?, every: number?)
		it(`{name} is the same in steps`, function()
			local plain = mark(fn())
			local result, stops = stepped(fn, between, every)
			expect({ name, mark(result) }).toEqual({ name, plain })
			expect(stops > 10).toBe(true)
		end)
	end
	local duskwood = assert(RegionTerrain.get("duskwood"))
	local ashen = assert(RegionTerrain.get("ashen"))
	-- what the services ask while a block or a wall is half worked out
	local n = 0
	local function others()
		n += 1
		local x, z = (n * 137) % 900 - 450, (n * 211) % 900 - 450
		duskwood.height(x, z)
		ashen.height(z, x)
		MeadowsTerrain.height(x, z)
		TownTerrain.heightAt(x, z)
	end
	same("the city's generator", function()
		return TownGen.all(Town.city, TownTerrain.heightAt)
	end, others, 50)
	same("Duskwood's walls", function()
		return (duskwood.rim :: any).walls()
	end, others, 50)
	same("Ashen's contours", function()
		local rim = ashen.rim :: any
		rim.forget()
		return { rim.contour(50, 16), rim.contour(140, 16) }
	end, others, 50)
	same("a block of Duskwood", function()
		return duskwood.voxels(-64, 0, 16, 16, -24, 30, nil)
	end, others, 1)
	same("a block of the city", function()
		return TownTerrain.voxels(-600, -600, 16, 16, -16, 24, nil)
	end, others, 1)
	same("the filler's walls", function()
		return FillerTerrain.get().walls()
	end, others, 500)

	it("a service's question in the middle leaves one set of Builds", function()
		for _, id in { "coast", "meadows_cave" } do
			local gen = WorldGen.get(id) :: any
			local asked: any = nil
			local result = stepped(gen.all, function()
				asked = asked or gen.all()
			end, 300)
			expect({ id, result == gen.all(), asked == nil or asked == result }).toEqual({ id, true, true })
		end
		local land = stepped(function()
			return LandGen.get("sheepdowns")
		end)
		expect(land == LandGen.get("sheepdowns")).toBe(true)
	end)
end)
