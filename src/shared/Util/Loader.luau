--!strict
-- Minimal service/controller loader (ARCHITECTURE §3).
-- Requires every ModuleScript in a folder, orders them by Deps, calls Init(registry) on all
-- (should not yield), then Start() on all (each in its own thread). Logs timings. Roblox kills a script that runs too
-- long without yielding, so the loading and the Inits pause every few modules (Util/Pace). The Starts run in one frame,
-- so no event falls between two of them; only when they alone take START_LIMIT does a frame pass, and a module with
-- `Last` (the one that lets the server's state in) starts after all the others.

local DepSort = require("../Logic/DepSort")
local Log = require("./Log")
local Pace = require("./Pace")

export type Registry = {
	Get: (name: string) -> any,
}

export type Module = {
	Name: string,
	Deps: { string }?,
	Init: ((registry: Registry) -> ())?,
	Start: (() -> ())?,
	Last: boolean?, -- starts after all the others
}

local START_LIMIT = 2 -- seconds of Starts without a pause

local Loader = {}

-- The registry and how many modules failed to load or initialize.
function Loader.load(folder: Instance, label: string): (Registry, number)
	local log = Log.new(label)
	local startedAt = os.clock()
	local failures = 0

	local modules: { Module } = {}
	for _, child in folder:GetChildren() do
		if child:IsA("ModuleScript") then
			local ok, result = pcall(require, child)
			Pace.tick()
			if not ok then
				failures += 1
				log:error("failed to require %s: %s", child.Name, tostring(result))
				continue
			end
			local module = result :: Module
			if type(module) ~= "table" or type(module.Name) ~= "string" then
				log:error("%s does not export a Name, skipped", child.Name)
				continue
			end
			table.insert(modules, module)
		end
	end

	local ordered = DepSort.sort(modules)
	local byName: { [string]: Module } = {}
	for _, module in ordered do
		byName[module.Name] = module
	end

	local registry: Registry = {
		Get = function(name: string): any
			local module = byName[name]
			assert(module, `{label}: unknown module '{name}'`)
			return module
		end,
	}

	for _, module in ordered do
		Pace.tick()
		local t0 = os.clock()
		if module.Init then
			local ok, err = pcall(module.Init :: any, registry)
			if not ok then
				failures += 1
				log:error("%s.Init failed: %s", module.Name, tostring(err))
			end
		end
		log:debug("init %-22s %.2f ms", module.Name, (os.clock() - t0) * 1000)
	end

	local function startOne(module: Module)
		local start = module.Start
		if start then
			task.spawn(function()
				local t0 = os.clock()
				local ok, err = pcall(start :: any)
				if not ok then
					log:error("%s.Start failed: %s", module.Name, tostring(err))
				else
					log:debug("start %-21s %.2f ms", module.Name, (os.clock() - t0) * 1000)
				end
			end)
		end
	end
	Pace.tick(0) -- the Starts begin in a fresh frame
	for _, module in ordered do
		if not module.Last then
			startOne(module)
			Pace.tick(START_LIMIT)
		end
	end
	for _, module in ordered do
		if module.Last then
			startOne(module)
		end
	end

	log:info("%d modules loaded in %.1f ms", #ordered, (os.clock() - startedAt) * 1000)
	return registry, failures
end

return Loader
