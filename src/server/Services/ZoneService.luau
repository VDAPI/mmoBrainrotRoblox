--!strict
-- Map and PvP zone of every playing character (ARCHITECTURE §8, DESIGN §3.3).
-- Zones are invisible parts tagged "ZoneVolume" (CollectionService) with attributes:
--   MapId (string), PvpZone ("green" | "yellow" | "red"), NameKey (string, optional; defaults to the map name)
-- The smallest volume containing the player wins (a cave inside a meadow). Outside every volume the map's
-- own zone from Data/Maps applies. WorldBuilder creates the volumes; S08 will generate them from data.
--
-- Result: model attributes MapId / PvpZone, state branch `zone` (the client shows the banner), and the
-- ZoneChanged signal.
-- S129: during the Blood Moon the yellow zones of the open regions are red (Logic/BloodMoon.forcedZone, switched by
-- BloodMoonService through SetBloodMoon); green stays green, caves and dungeons are unchanged.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local BloodMoon = require(Shared.Logic.BloodMoon)
local Config = require(Shared.Config)
local Maps = require(Shared.Data.Maps)
local Signal = require(ReplicatedStorage.Packages.Signal)
local Types = require(Shared.Types)
local UseBlocks = require(Shared.Logic.UseBlocks)
local WorldLayout = require(Shared.Data.WorldLayout)
local WorldRegions = require(Shared.Logic.WorldRegions)
local UseGuards = require(script.Parent.Parent.UseGuards)

local ZoneService = {
	Name = "ZoneService",
	Deps = { "PlayerStateService", "CharacterService" },
	-- (player, newZone: ZoneState, oldZone: ZoneState?)
	ZoneChanged = Signal.new(),
}

export type ZoneState = Types.ZoneState

local TAG = "ZoneVolume"
local VALID: { [string]: boolean } = { green = true, yellow = true, red = true }

local PlayerStateService: any
local CharacterService: any

local volumes: { BasePart } = {}
local current: { [Player]: ZoneState } = {}
local forcedActive = false -- S129: the Blood Moon overlay

local function volumeSize(part: BasePart): number
	return part.Size.X * part.Size.Y * part.Size.Z
end

local function addVolume(instance: Instance)
	if instance:IsA("BasePart") and not table.find(volumes, instance) then
		table.insert(volumes, instance)
		table.sort(volumes, function(a, b)
			return volumeSize(a) < volumeSize(b)
		end)
	end
end

local function removeVolume(instance: Instance)
	local index = table.find(volumes, instance :: any)
	if index then
		table.remove(volumes, index)
	end
end

local function contains(part: BasePart, position: Vector3): boolean
	local localPos = part.CFrame:PointToObjectSpace(position)
	local half = part.Size / 2
	return math.abs(localPos.X) <= half.X and math.abs(localPos.Y) <= half.Y and math.abs(localPos.Z) <= half.Z
end

-- Open world S1 (Data/WorldLayout): in the continuous world the map comes from the position (Logic/WorldRegions,
-- RegionWatcherService), not from the zone volumes: a volume of another open map is skipped (the square volumes of
-- the Meadows and Duskwood touch the city; without this the zone would switch maps at the volume's edge, ahead of
-- the watcher's hysteresis, or keep the Meadows' zone back in the city). Off: every volume counts, as before.
local function skipVolume(volumeMap: string, map: string): boolean
	return WorldLayout.proto and volumeMap ~= map and WorldLayout.isOpen(volumeMap) and WorldLayout.isOpen(map)
end

-- Zone at a world position on `map`: the smallest volume containing the point, else the map's own zone.
local function zoneOn(position: Vector3, map: string): ZoneState
	for _, part in volumes do
		if contains(part, position) then
			local mapId = part:GetAttribute("MapId")
			local pvp = part:GetAttribute("PvpZone")
			if type(mapId) == "string" and type(pvp) == "string" and VALID[pvp] and not skipVolume(mapId, map) then
				local map = Maps.get(mapId)
				local nameKey = part:GetAttribute("NameKey")
				return {
					map = mapId,
					pvp = BloodMoon.forcedZone(mapId, pvp :: Types.PvpZone, forcedActive),
					nameKey = if type(nameKey) == "string" then nameKey elseif map then map.nameKey else "map.unknown",
				}
			end
		end
	end
	local def = Maps.get(map)
	return {
		map = map,
		pvp = BloodMoon.forcedZone(map, if def then def.zone else "green", forcedActive),
		nameKey = if def then def.nameKey else "map.unknown",
	}
end

-- Zone at a world position. `fallbackMap` is used when no volume contains the point. In the open world a bare
-- position (a monster's, a hit's) on an open map first finds its map (Logic/WorldRegions; `fallbackMap` breaks ties).
function ZoneService.ZoneAt(position: Vector3, fallbackMap: string): ZoneState
	local map = fallbackMap
	if WorldLayout.proto and WorldLayout.isOpen(map) then
		map = WorldRegions.mapAt(position.X, position.Z, map)
	end
	return zoneOn(position, map)
end

function ZoneService.GetZone(player: Player): ZoneState?
	return current[player]
end

-- PvP zone of the player ("green" while not playing).
function ZoneService.GetPvpZone(player: Player): Types.PvpZone
	local zone = current[player]
	return if zone then zone.pvp else "green"
end

-- S129: switches the Blood Moon overlay and re-evaluates every playing character at once (the pvp change fires
-- ZoneChanged: PvpService updates the nameplate and drops the toggle countdown).
function ZoneService.SetBloodMoon(active: boolean)
	if forcedActive == active then
		return
	end
	forcedActive = active
	for _, player in Players:GetPlayers() do
		if PlayerStateService.GetPhase(player) == "playing" then
			ZoneService.Update(player)
		end
	end
end

-- S122: the biome of the map the player stands on (nil while loading): Logic/UseBlocks city / underground / dungeon.
local function biomeOf(player: Player): string?
	local zone = current[player]
	local map = zone and Maps.get(zone.map)
	return if map then map.biome else nil
end

local function same(a: ZoneState?, b: ZoneState): boolean
	return a ~= nil and a.map == b.map and a.pvp == b.pvp and a.nameKey == b.nameKey
end

-- Re-evaluates one player now.
function ZoneService.Update(player: Player)
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	local model = player.Character
	local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not character or not model or not root then
		return
	end
	-- the character's own map (RegionWatcherService keeps it in the open world), never a guess from the position
	local zone = zoneOn(root.Position, character.location.map)
	local old = current[player]
	if same(old, zone) then
		return
	end
	current[player] = zone
	model:SetAttribute("MapId", zone.map)
	model:SetAttribute("PvpZone", zone.pvp)
	if zone.map ~= character.location.map then
		PlayerStateService.Set(player, { "character", "location", "map" }, zone.map)
	end
	PlayerStateService.Set(player, { "zone" }, zone)
	ZoneService.ZoneChanged:Fire(player, zone, old)
end

function ZoneService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
end

function ZoneService.Start()
	-- S122 Logic/UseBlocks: the map checks (DungeonService has no ZoneService dependency, so the owner of zones
	-- registers the boss dungeon map as a second check of "dungeon")
	UseGuards.register("dungeon", function(player: Player): boolean
		return biomeOf(player) == "dungeon"
	end, "ZoneService")
	UseGuards.register("city", function(player: Player): boolean
		return biomeOf(player) == "city"
	end, "ZoneService")
	UseGuards.register("underground", function(player: Player): boolean
		local biome = biomeOf(player)
		return biome ~= nil and UseBlocks.UNDERGROUND[biome] == true
	end, "ZoneService")
	UseGuards.register("redZone", function(player: Player): boolean
		return ZoneService.GetPvpZone(player) == "red"
	end, "ZoneService")
	for _, instance in CollectionService:GetTagged(TAG) do
		addVolume(instance)
	end
	CollectionService:GetInstanceAddedSignal(TAG):Connect(addVolume)
	CollectionService:GetInstanceRemovedSignal(TAG):Connect(removeVolume)

	CharacterService.ModelSpawned:Connect(function(player: Player, model: Model)
		-- Re-apply attributes on the fresh model even when the zone did not change.
		current[player] = nil
		if model.Parent then
			ZoneService.Update(player)
		end
	end)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		current[player] = nil
		if PlayerStateService.HasState(player) then
			PlayerStateService.Set(player, { "zone" }, nil)
		end
	end)

	task.spawn(function()
		while true do
			task.wait(Config.ZoneCheckInterval)
			for _, player in Players:GetPlayers() do
				if PlayerStateService.GetPhase(player) == "playing" then
					ZoneService.Update(player)
				end
			end
		end
	end)

	Players.PlayerRemoving:Connect(function(player)
		current[player] = nil
	end)
end

return ZoneService
