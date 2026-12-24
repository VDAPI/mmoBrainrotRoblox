--!strict
-- The one world ("Gdzie jestem", docs/zespol/swiat/PLAN.md §4; Data/WorldLayout): character.location.map follows
-- the position in the continuous world. Every INTERVAL s each playing character on an open map (the city and the four
-- regions, Data/WorldLayout.PROTO_OPEN) gets its map from Logic/WorldRegions (the ways of Data/WorldWays with
-- hysteresis, the maps' squares, the nearest map past the world's edge); a change runs TravelService.ArriveOnMap (the
-- character's map, the first visit's achievements) without a teleport, a loading screen or a streaming hold, then
-- ZoneService.Update right away (PvP rules, the zone banner, quest "reach", mounts, companions, the arena queue:
-- ZoneService.ZoneChanged).
-- Monsters need nothing: their spawners wake by distance to players, not by map (MonsterService). The client reacts to
-- the state like after a teleport, without the screen (UI/WorldPos, WorldController, DecorController...).
-- Skipped: a dead character (the body stays where it fell), an anchored root (Placement: a teleport or a spawn is
-- moving the character; its map is already the target's) and SETTLE s after anybody else changed the map.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local Log = require(Shared.Util.Log)
local Net = require(Shared.Net)
local WorldLayout = require(Shared.Data.WorldLayout)
local WorldRegions = require(Shared.Logic.WorldRegions)

local log = Log.new("RegionWatcher")

local RegionWatcherService = {
	Name = "RegionWatcherService",
	Deps = {
		"PlayerStateService",
		"TravelService",
		"ZoneService",
		"ResourceService",
		"CharacterService",
		"WorldService",
	},
}

local INTERVAL = 0.3
local SETTLE = 1.0
-- 2026-12-24: a player this near (studs) a wall that closes a land still being built (World/BuildGuard) is told so,
-- again after TELL_AGAIN seconds.
local UNBUILT_REACH = 14
local TELL_AGAIN = 20

local PlayerStateService: any
local TravelService: any
local ZoneService: any
local ResourceService: any
local CharacterService: any
local WorldService: any

-- The map this service last saw (or set) per player, and when somebody else last changed it.
local seen: { [Player]: string } = {}
local settleUntil: { [Player]: number } = {}
local toldUntil: { [Player]: number } = {}

local function check(player: Player, now: number)
	if PlayerStateService.GetPhase(player) ~= "playing" then
		return
	end
	local char = PlayerStateService.GetCharacter(player)
	local model = player.Character
	local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not char or not root or root.Anchored then
		return
	end
	if now >= (toldUntil[player] or 0) and WorldService.ByUnbuilt(root.Position, UNBUILT_REACH) then
		toldUntil[player] = now + TELL_AGAIN
		Net.Fire(player, "Toast", "portal.closed", nil, "info")
	end
	local current = char.location.map
	if seen[player] ~= current then
		-- a teleport, a spawn or a zone volume moved the character: let the position settle first
		seen[player] = current
		settleUntil[player] = now + SETTLE
		return
	end
	if now < (settleUntil[player] or 0) or not WorldLayout.isOpen(current) or ResourceService.IsDead(player) then
		return
	end
	local p = root.Position
	local map = WorldRegions.mapAt(p.X, p.Z, current)
	if map == current then
		return
	end
	seen[player] = map
	TravelService.ArriveOnMap(player, map)
	ZoneService.Update(player)
	log:info("%s walked from %s to %s", player.Name, current, map)
end

function RegionWatcherService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	TravelService = registry.Get("TravelService")
	ZoneService = registry.Get("ZoneService")
	ResourceService = registry.Get("ResourceService")
	CharacterService = registry.Get("CharacterService")
	WorldService = registry.Get("WorldService")
end

function RegionWatcherService.Start()
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		seen[player] = nil
		settleUntil[player] = nil
		toldUntil[player] = nil
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		seen[player] = nil
		settleUntil[player] = nil
		toldUntil[player] = nil
	end)
	task.spawn(function()
		while true do
			task.wait(INTERVAL)
			local now = os.clock()
			for _, player in Players:GetPlayers() do
				local ok, err = pcall(function(): any
					check(player, now)
					return nil
				end)
				if not ok then
					log:warn("region check of %s failed: %s", player.Name, tostring(err))
				end
			end
		end
	end)
end

return RegionWatcherService
