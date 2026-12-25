--!strict
-- 2026-12-25: a weak computer died at 95 % of the loading screen ("Script timeout: exhausted allowed execution time",
-- all modules loaded in one go). Util/Pace gives frames away while Util/Loader loads; the Starts stay in one frame,
-- the module with `Last` after them; ReplicatedFirst/Gate/Stall says when the start has failed.

local fs = require("@lune/fs")
local luau = require("@lune/luau")

local DepSort = require("../src/shared/Logic/DepSort")
local Stall = require("../src/first/Gate/Stall")
local T = require("./Test")

-- The modules that end the longest chains of requires (measured with every module's own cost): each pauses at its end.
local MODULES = {
	"Data/Cosmetics",
	"Data/CosmeticStyles",
	"Data/Maps",
	"Data/QuadStyles",
	"Data/Quests/Side",
	"Data/Spawns/init",
	"Logic/DuskwoodGen/Cliffs",
	"Logic/NpcMotion",
	"Logic/PassDangers",
	"Logic/RigidLimbs",
	"Logic/WindowFrame",
}

-- A Roblox script's world with a clock of its own: work moves it, task.wait counts the frame.
local function world()
	local w = { now = 0, waits = 0, trace = {} :: { string } }
	local env: { [string]: any } = {
		os = {
			clock = function(): number
				return w.now
			end,
		},
		task = {
			wait = function(): number
				w.waits += 1
				w.now += 0.016
				table.insert(w.trace, "-")
				return 0.016
			end,
			spawn = function(fn: () -> ())
				fn()
			end,
		},
	}
	local function load(path: string, required: (any) -> any): any
		local own = table.clone(env)
		own.require = required
		local chunk = luau.load(fs.readFile(path), { debugName = path, environment = own, injectGlobals = true })
		return (chunk :: any)()
	end
	local pace = load("src/shared/Util/Pace.luau", require :: any)
	local quiet = function() end
	local log = {
		new = function(): any
			return { debug = quiet, info = quiet, error = quiet, warn = quiet }
		end,
	}
	local loader = load("src/shared/Util/Loader.luau", function(id: any): any
		if type(id) == "table" then
			w.now += id.cost
			if not id.module then
				error("broken")
			end
			return id.module
		elseif string.find(id, "DepSort", 1, true) then
			return DepSort
		elseif string.find(id, "Pace", 1, true) then
			return pace
		end
		return log
	end)
	return w, loader, pace
end

type Fake = { cost: number, init: number?, start: number?, last: boolean?, broken: boolean? }

local function folder(w: any, list: { [string]: Fake }): any
	local children = {}
	for name, fake in list do
		local module = {
			Name = name,
			Last = fake.last,
			Init = function()
				w.now += fake.init or 0
			end,
			Start = function()
				w.now += fake.start or 0
				table.insert(w.trace, name)
			end,
		}
		table.insert(children, {
			Name = name,
			cost = fake.cost,
			module = if fake.broken then nil else module,
			IsA = function(): boolean
				return true
			end,
		})
	end
	table.sort(children, function(a, b)
		return a.Name < b.Name
	end)
	return {
		GetChildren = function(): any
			return children
		end,
	}
end

T.describe("Loader and Pace: a start in slices", function()
	T.it("pauses between the modules and the Inits, and tells of every pause", function()
		local w, loader, pace = world()
		local told = 0
		pace.onPause = function(count: number)
			told = count
		end
		local list: { [string]: Fake } = {}
		for i = 1, 10 do
			list[`M{i}`] = { cost = 0.06, init = 0.06 }
		end
		local _, failures = loader.load(folder(w, list), "Test")
		T.expect(failures).toBe(0)
		T.expect(w.waits >= 19).toBe(true)
		T.expect(told).toBe(w.waits)
	end)

	T.it("a fast machine loses one frame only, before the Starts", function()
		local w, loader = world()
		loader.load(folder(w, { A = { cost = 0.001 }, B = { cost = 0.001 } }), "Test")
		T.expect(table.concat(w.trace, " ")).toBe("- A B")
	end)

	T.it("starts in one frame, `Last` at the end; a frame passes only when the Starts take seconds", function()
		local w, loader = world()
		loader.load(
			folder(w, { A = { cost = 0, last = true }, B = { cost = 0, start = 0.5 }, C = { cost = 0, start = 0.5 } }),
			"Test"
		)
		T.expect(table.concat(w.trace, " ")).toBe("- B C A")
		w, loader = world()
		loader.load(
			folder(w, { A = { cost = 0, last = true }, B = { cost = 0, start = 3 }, C = { cost = 0, start = 0.5 } }),
			"Test"
		)
		T.expect(table.concat(w.trace, " ")).toBe("- B - C A")
	end)

	T.it("counts a broken module and starts the others", function()
		local w, loader = world()
		local _, failures = loader.load(folder(w, { A = { cost = 0, broken = true }, B = { cost = 0 } }), "Test")
		T.expect(failures).toBe(1)
		T.expect(table.concat(w.trace, " ")).toBe("- B")
	end)

	T.it("the modules of the longest chains pause, and the state comes in last", function()
		for _, name in MODULES do
			local source = fs.readFile(`src/shared/{name}.luau`)
			T.expect(string.find(source, "\nPace.tick()\n", 1, true) ~= nil).toBe(true)
		end
		local state = fs.readFile("src/client/Controllers/StateController.luau")
		T.expect(string.find(state, "\tLast = true,", 1, true) ~= nil).toBe(true)
	end)
end)

T.describe("Stall: when the loading screen offers to join again", function()
	-- seconds until it says so, with these attributes from the start
	local function after(step: any, done: any, failed: any): number
		local s = Stall.new()
		for i = 1, 5000 do
			if Stall.step(s, 0.1, step, done, failed) then
				return math.floor(i / 10 + 0.5)
			end
		end
		return -1
	end

	T.it("waits longer for the game to arrive and for a slow server than for a dead client", function()
		T.expect(after(3, nil, nil)).toBe(Stall.LIMITS.start)
		T.expect(after(nil, nil, nil)).toBe(Stall.LIMITS.first)
		T.expect(after(9, true, nil)).toBe(Stall.LIMITS.server)
		T.expect(after(9, true, true)).toBe(Stall.LIMITS.failed)
	end)

	T.it("a slow start that still moves, and one long frozen frame, are not a failure", function()
		local s = Stall.new()
		for i = 1, 300 do
			T.expect(Stall.step(s, 20, i, nil, nil)).toBe(false)
		end
		T.expect(Stall.step(s, 90, 300, nil, nil)).toBe(false)
	end)

	T.it("the client sets the attributes it reads", function()
		local source = fs.readFile("src/client/init.client.luau")
		for _, name in { Stall.STEP, Stall.DONE, Stall.FAILED } do
			T.expect(string.find(source, `"{name}"`, 1, true) ~= nil).toBe(true)
		end
	end)
end)
