--!strict
-- Client bootstrap: wait for remotes, then load every module in Controllers/ (Init -> Start). The player's attributes
-- (names in ReplicatedFirst/Gate/Stall) tell the loading screen how it goes: it offers to join again when this script
-- dies or a part of it fails and the game never opens.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Net = require(Shared.Net)
local Loader = require(Shared.Util.Loader)
local Pace = require(Shared.Util.Pace)

local player = Players.LocalPlayer
player:SetAttribute("VaelLoadStep", 0)
Pace.onPause = function(count: number)
	player:SetAttribute("VaelLoadStep", count)
end

Net.initClient()
local ok, result, failures = pcall(Loader.load, script:WaitForChild("Controllers"), "Client")
Pace.onPause = nil
if not ok or (failures :: number) > 0 then
	player:SetAttribute("VaelLoadFailed", true)
end
player:SetAttribute("VaelLoadDone", true)
if not ok then
	error(result, 0)
end
