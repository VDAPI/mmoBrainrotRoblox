--!strict
-- AUD-postac2 (audyt R01 postac-okno P8; owner 2026-12-15): "Rozdaj" on the level-up card leads to the points. It
-- calls StatsJump.request() before opening the backpack window; the window (CharacterWindow) unfolds its statistics
-- section and, in the phone's one scrolling column, scrolls to it. A request waits in `Pending` until a window takes it
-- (the window may be built after the call).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)

local scope = Fusion.scoped(Fusion)

local StatsJump = {}

-- A count that grows with every request (the window watches it) and whether one waits to be taken.
StatsJump.Requests = scope:Value(0)
StatsJump.Pending = false

function StatsJump.request()
	StatsJump.Pending = true
	StatsJump.Requests:set(Fusion.peek(StatsJump.Requests) + 1)
end

-- The window took the request (true when there was one).
function StatsJump.take(): boolean
	local was = StatsJump.Pending
	StatsJump.Pending = false
	return was
end

return StatsJump
