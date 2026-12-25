--!strict
--!nolint LocalUnused
--!nolint LocalShadow
local task = nil -- Disable usage of Roblox's task scheduler

--[[
	Outputs the current external time as a state object.
]]

local Package = script.Parent.Parent
local Types = require(Package.Types)
local External = require(Package.External)
-- Graph
local change = require(Package.Graph.change)
-- Utility
local nicknames = require(Package.Utility.nicknames)

type ExternalTime = Types.StateObject<number>

type Self = ExternalTime

local class = {}
class.type = "State"
class.kind = "ExternalTime"
class.timeliness = "lazy"
class.dependencySet = table.freeze {}
class._EXTREMELY_DANGEROUS_usedAsValue = External.lastUpdateStep()

local METATABLE = table.freeze {__index = class}

-- VAELTHORN PATCH (2026-12-25, docs/DECYZJE.md "lagi"): only the timers read since their last change are stepped
-- (Animation/Stopwatch calls `_read`). The readers of the others are out of date already and read the time itself (shared
-- below) when they wake. The original walked every timer of every spring and tween of the interface each frame.
-- tests/fusionpatch.spec.luau covers it.
local readTimers: {Self} = {}
local stepping: {Self} = {}

local function ExternalTime(
	scope: Types.Scope<unknown>
): ExternalTime
	local createdAt = os.clock()
	local self: Self = setmetatable(
		{
			createdAt = createdAt,
			dependentSet = {},
			lastChange = nil,
			scope = scope,
			validity = "invalid"
		}, 
		METATABLE
	) :: any
	local destroy = function()
		self.scope = nil -- (the next step drops it)
	end
	self.oldestTask = destroy
	nicknames[self.oldestTask] = "ExternalTime"
	table.insert(scope, destroy)
	return self
end

function class._read(
	self: Self
): ()
	local timer = self :: any
	if not timer._waiting then
		timer._waiting = true
		table.insert(readTimers, self)
	end
end

function class._evaluate(
	self: Self
): boolean
	-- While someone else could call `change()` on this object, it wouldn't be
	-- idiomatic. So, since the only idiomatic time this function runs is when
	-- the external update step runs, it's safe enough to assume that the result
	-- has always meaningfully changed. The worst that can happen is unexpected
	-- refreshing for people doing unorthodox shenanigans, which is an OK trade.
	return true
end

External.bindToUpdateStep(function(
	externalNow: number
): ()
	class._EXTREMELY_DANGEROUS_usedAsValue = External.lastUpdateStep()
	-- (what an error in the last step left unchanged goes first)
	local timers = table.move(readTimers, 1, #readTimers, #stepping + 1, stepping)
	stepping, readTimers = timers, {}
	for _, timer in timers do
		(timer :: any)._waiting = nil
	end
	-- (a timer read again while the others change waits for the next step)
	while #timers > 0 do
		local timer = table.remove(timers) :: Self
		if timer.scope ~= nil then
			change(timer)
		end
	end
end)

-- Do *not* freeze the class table, because it stores the shared value of all
-- external time objects, and is updated every frame because of that.
-- table.freeze(class)
return ExternalTime