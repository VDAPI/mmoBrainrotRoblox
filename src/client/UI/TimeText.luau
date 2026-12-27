--!strict
-- The time left in one style everywhere: "4 d 9 h", under a day "9 h 20 min", never "0 d 9 h" (UI review 2026-12-27).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Text = require(script.Parent.Text)
local Time = require(ReplicatedStorage.Shared.Logic.Time)

local TimeText = {}

function TimeText.left(use: Fusion.Use, seconds: number): string
	local d, h, m = Time.split(seconds)
	if d > 0 then
		return Text.get(use, "arena.time.dh", { d = d, h = h })
	end
	return Text.get(use, "arena.time.hm", { h = h, m = m })
end

return TimeText
