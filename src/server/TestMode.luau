--!strict
-- The server's test mode (/testmode, Studio only; Logic/TestMode). A module, not a service, like Analytics. While it
-- is on: DataService saves the profiles as they were when it went on and says there is no DataStore access, so mail,
-- guilds, names, auctions and rankings run in memory; nobody gets credit for a kill, EXP or boss rewards; thorns,
-- ripostes and the like are off; nothing goes to analytics. It stays on until Play stops.

local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = game:GetService("ReplicatedStorage").Shared

local Log = require(Shared.Util.Log)
local Logic = require(Shared.Logic.TestMode)

local log = Log.new("TestMode")

local REMIND = 60

local TestMode = Logic.new(function()
	return RunService:IsStudio()
end)

TestMode.onEnabled(function()
	Workspace:SetAttribute("TestMode", true)
	task.spawn(function()
		while true do
			log:warn("TEST MODE IS ON: nothing is saved, no EXP, no loot, no thorns. Stop Play to end it.")
			task.wait(REMIND)
		end
	end)
end)

return TestMode
