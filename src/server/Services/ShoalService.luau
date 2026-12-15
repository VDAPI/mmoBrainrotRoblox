--!strict
-- Shoals (owner 2026-12-15, round lowienie-R01 variant B): every Fish.SHOAL_EVERY_MIN..MAX minutes one fishing spot
-- standing on this server (GatherService.FishingNodes) gets a shoal for Fish.SHOAL_MINUTES: the server is told
-- (AnnounceService), every player gets the runtime branch `shoal` (map marker, minimap), and FishingService makes the
-- spot bite faster, doubles its finds and may give its water's legendary fish (Logic/Angler.roll). The whole spot id
-- counts (the region's spot), not only one node. The schedule lives in memory (a restart starts over).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Fish = require(Shared.Data.Fish)
local Log = require(Shared.Util.Log)
local Maps = require(Shared.Data.Maps)
local Rng = require(Shared.Logic.Rng)

local log = Log.new("ShoalService")

local ShoalService = {
	Name = "ShoalService",
	Deps = { "PlayerStateService", "GatherService", "AnnounceService" },
}

type Shoal = { spot: string, map: string, x: number, z: number, endsAt: number }

local PlayerStateService: any
local GatherService: any
local AnnounceService: any

local rng = Rng.new()
local current: Shoal? = nil

local function publish(player: Player?)
	local targets = if player then { player } else Players:GetPlayers()
	for _, p in targets do
		if PlayerStateService.HasState(p) then
			PlayerStateService.Set(p, { "shoal" }, if current then table.clone(current) else nil)
		end
	end
end

function ShoalService.IsActive(spot: string): boolean
	return current ~= nil and current.spot == spot and Workspace:GetServerTimeNow() < current.endsAt
end

-- Starts a shoal now (admin, or the schedule); `spot` = a spot id standing on this server, nil = a random one.
function ShoalService.Begin(spot: string?): boolean
	local nodes = GatherService.FishingNodes()
	local pool = {}
	for _, node in nodes do
		if node.map and node.x and node.z and (spot == nil or node.kind.spot == spot) then
			table.insert(pool, node)
		end
	end
	if #pool == 0 then
		return false
	end
	local node = rng:pick(pool)
	current = {
		spot = node.kind.spot,
		map = node.map,
		x = node.x,
		z = node.z,
		endsAt = Workspace:GetServerTimeNow() + Fish.SHOAL_MINUTES * 60,
	}
	local map = Maps.get(node.map)
	AnnounceService.Server("fish.shoal.start", {
		place = "@" .. node.kind.nameKey,
		map = if map then "@" .. map.nameKey else node.map,
		minutes = Fish.SHOAL_MINUTES,
	})
	log:info("shoal at %s (%s)", node.kind.spot, node.map)
	publish(nil)
	local this = current
	task.delay(Fish.SHOAL_MINUTES * 60, function()
		if current == this then
			current = nil
			publish(nil)
		end
	end)
	return true
end

function ShoalService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	GatherService = registry.Get("GatherService")
	AnnounceService = registry.Get("AnnounceService")
end

function ShoalService.Start()
	PlayerStateService.Ready:Connect(function(player: Player)
		publish(player)
	end)
	task.spawn(function()
		while true do
			task.wait(rng:float(Fish.SHOAL_EVERY_MIN, Fish.SHOAL_EVERY_MAX) * 60)
			if current == nil then
				ShoalService.Begin(nil)
			end
		end
	end)
end

return ShoalService
