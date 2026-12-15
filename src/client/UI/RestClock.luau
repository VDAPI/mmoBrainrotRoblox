--!strict
-- Owner 2026-12-15 (audit R01 teleporty P3): one ticking clock for the rest shown on item slots (an everlasting
-- teleport stone's `cd`, Logic/TeleportStone). Roblox server time (TravelService writes os.time on the server), one
-- loop for every slot; a slot reads `Now` only while its item rests, so idle slots never recompute.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Fusion = require(ReplicatedStorage.Packages.Fusion)

-- Seconds between ticks: the darkening shrinks by 1/360 of the slot each tick of a 30-min rest.
local TICK = 5

local scope = Fusion.scoped(Fusion)

local RestClock = {
	Now = scope:Value(Workspace:GetServerTimeNow()),
}

task.spawn(function()
	while true do
		task.wait(TICK)
		RestClock.Now:set(Workspace:GetServerTimeNow())
	end
end)

return RestClock
