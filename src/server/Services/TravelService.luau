--!strict
-- Teleport stones (DESIGN §13). Stone of Return: 5 s channel, interrupted by damage or moving, then a
-- teleport to the capital (the stone is consumed only on success). Stone of Travel (the old Map Stone): any visited
-- map (picker on the client, remote UseMapStone). The channel replicates as state branch `travel` = { endsAt, duration, label }.
-- S22: the Map Stone to a region map lands at a monster area's `arrive` point (Data/Areas; the lowest area). Owner
-- 2026-12-17 (the one world is the only layout): no portal leads between the regions or out of the city's gates (they
-- are walked), so the portals left (cave mouths, cave and chamber exits) land at their own arrival.
-- S126: guards (AddGuard; ArenaService: a fighter of a ranked match) refuse the stone channels (and the VIP free
-- return) and portals; teleports of the server (TeleportToMap) never ask them.
-- S160k: the Portal Master's everlasting stones (`use.keep`, Data/PortalShop) work like their stones and are never
-- used up.
-- Owner 2026-11-01 (DESIGN §13a, Logic/TeleportStone): an everlasting stone rests 30 minutes after a teleport (`cd`,
-- refused before the channel); the Everlasting Map and Dungeon Stone are set for good on their first use (`at`).
-- Owner 2026-12-09 ("not to a map, but to a concrete place on it", Logic/StonePlaces): the Map Stone goes to a place on
-- the map (UseMapStone's third argument, a place id): a monster area, a cave mouth, a person, a building of the
-- capital, a cave's entrance. The Everlasting one keeps the place with the map (`pl`), or the very spot its owner stands
-- on when setting it ("here": measured here, kept in `sp`, never sent by the client).
-- Owner 2026-12-15 (audit R01 teleporty P2): four stones (Return, Travel and their everlasting copies); a boss dungeon's
-- entrance is the place StonePlaces.DUNGEON of its cave, landing where the dungeon stones landed.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local AreaAdvice = require(Shared.Logic.AreaAdvice)
local Areas = require(Shared.Data.Areas)
local CaveRooms = require(Shared.Logic.CaveRooms)
local Config = require(Shared.Config)
local Items = require(Shared.Data.Items)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local Maps = require(Shared.Data.Maps)
local Mounts = require(Shared.Logic.Mounts)
local Net = require(Shared.Net)
local Portals = require(Shared.Data.Portals)
local Placement = require(script.Parent.Parent.Placement)
local StonePlaces = require(Shared.Logic.StonePlaces)
local TeleportStone = require(Shared.Logic.TeleportStone)
local TownPlaces = require(Shared.Logic.TownPlaces)
local Types = require(Shared.Types)

local TravelService = {
	Name = "TravelService",
	Deps = {
		"PlayerStateService",
		"InventoryService",
		"ResourceService",
		"CharacterService",
		"DeathService",
		"WorldService",
		"MountService", -- S96: a teleport to a cave or a dungeon dismounts
		"PvpService", -- audit 2026-12-15: no rope back out of a PvP fight
	},
}

local CHANNEL_SECONDS = 5
local MOVE_LIMIT = 2.5

local PlayerStateService: any
local InventoryService: any
local ResourceService: any
local CharacterService: any
local DeathService: any
local WorldService: any
local MountService: any
local PvpService: any

-- S126: a guard returns an error key to refuse a player's own travel.
export type Guard = (player: Player) -> string?
local guards: { Guard } = {}

local function guarded(player: Player): string?
	for _, guard in guards do
		local refused = guard(player)
		if refused then
			return refused
		end
	end
	return nil
end

local tokens: { [Player]: number } = {}
-- Only a running channel can be interrupted: `tokens` outlives the channel (it only counts), so without
-- this every hit after the first teleport showed "Teleport interrupted" in fights.
local channeling: { [Player]: boolean } = {}

local function interrupt(player: Player, notify: boolean)
	if channeling[player] then
		channeling[player] = nil
		tokens[player] = (tokens[player] or 0) + 1
		if PlayerStateService.HasState(player) then
			PlayerStateService.Set(player, { "travel" }, nil)
		end
		if notify then
			Net.Fire(player, "Toast", "teleport.interrupted", nil, "warning")
		end
	end
end

-- Moves the character to a map (respawn point unless `at` is given) behind the client's loading screen:
-- MapTransition(mapId) shows it, the target area is streamed in, then MapTransition(nil) hides it. Yields.
function TravelService.TeleportToMap(player: Player, mapId: string, at: CFrame?)
	local model = player.Character
	if not model or DeathService.IsDead(player) then
		return -- the dead leave by their own choice (DeathService)
	end
	local target = at or DeathService.SpawnCFrame(mapId, nil)
	-- S96: riding goes on to maps where it is allowed (the mount is welded and moves along); elsewhere a quiet
	-- dismount (a message behind the loading screen would be lost)
	MountService.Interrupt(player)
	if MountService.IsRiding(player) and not Mounts.allowedAt(mapId, nil) then
		MountService.Dismount(player, "travel")
	end
	Net.Fire(player, "MapTransition", mapId)
	-- 2026-12-26: whoever sends a player onto ground that is still being built: the loading screen stays up until it
	-- stands; if it takes too long, the player stays where they are
	local def = Maps.get(mapId)
	if def then
		local x, z = target.Position.X - def.offset.x, target.Position.Z - def.offset.z
		if WorldService.IsBuildingAt(mapId, x, z) and not WorldService.WaitBuiltAt(mapId, x, z, 60, true) then
			Net.Fire(player, "MapTransition", nil)
			return
		end
	end
	task.wait(0.4)
	pcall(function()
		player:RequestStreamAroundAsync(target.Position, 8)
	end)
	model = player.Character
	if not model or player.Parent == nil then
		return
	end
	if DeathService.IsDead(player) then
		-- Studio check 2026-12-27: killed on the way: the death screen has the word, not the loading screen
		Net.Fire(player, "MapTransition", nil)
		return
	end
	-- Anchored while moving (the client, network owner, cannot snap the character back, S18) and until the
	-- client has the ground under it (Placement).
	local moved = model
	TravelService.ArriveOnMap(player, mapId, function()
		Placement.hold(player, moved, target)
	end)
	task.delay(0.3, function()
		if player.Parent then
			Net.Fire(player, "MapTransition", nil)
		end
	end)
end

-- Open world S1 (Data/WorldLayout): the bookkeeping of arriving on a map, one place for a teleport (TeleportToMap,
-- whose `place` moves the character between setting the map and the visit) and a walk across the continuous world
-- (RegionWatcherService: no move, no loading screen, no streaming hold). The character's map is what ~60 readers
-- go by (the client's environment, music, minimap, quest texts, party frames...); the first visit fires the
-- achievements' "visit". The zone (PvP rules, the banner, quest "reach", mounts, companions) follows from
-- ZoneService: its poll after a teleport, its Update right away after a walk (RegionWatcherService).
function TravelService.ArriveOnMap(player: Player, mapId: string, place: (() -> ())?)
	PlayerStateService.Set(player, { "character", "location", "map" }, mapId)
	if place then
		place()
	end
	TravelService.MarkVisited(player, mapId)
end

-- Portals (S08; caves and boss chambers): walk up and press E; the client warns before red zones and maps above
-- your level.
local PORTAL_RANGE = Portals.SERVER_RANGE -- W28: measured from the field, the prompt's part
local portalBusy: { [Player]: boolean } = {}

-- Arrival on a region map with monster areas (S22): the picked area (or the lowest one; the Map Stone, the admin's
-- /arrive). Returns nil without areas on that map; an error key for an unknown or locked area.
function TravelService.AreaArrival(player: Player, mapId: string, areaId: string?): (CFrame?, string?)
	local data = Areas.byMap[mapId]
	if not data then
		return nil, nil
	end
	local area: Areas.Area? = nil
	if areaId then
		for _, candidate in data.areas do
			if candidate.id == areaId then
				area = candidate
			end
		end
		if not area then
			return nil, "error.badRequest"
		end
	else
		area = AreaAdvice.default(mapId)
	end
	local chosen = area :: Areas.Area
	local char = PlayerStateService.GetCharacter(player)
	if areaId and (not char or AreaAdvice.locked(chosen, char.level)) then
		return nil, "portal.areaLocked"
	end
	local arrive = chosen.arrive
	if not arrive then
		return nil, nil
	end
	return WorldService.GroundCFrame(mapId, arrive.x, arrive.z), nil
end

local function usePortal(player: Player, portalId: string): (boolean, string?)
	local portal = WorldService.GetPortal(portalId)
	if not portal or not PlayerStateService.GetCharacter(player) then
		return false, "error.badRequest"
	end
	if ResourceService.IsDead(player) or portalBusy[player] then
		return false, "error.wrongPhase"
	end
	local refused = guarded(player)
	if refused then
		return false, refused
	end
	local model = player.Character
	local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root or (root.Position - portal.position).Magnitude > PORTAL_RANGE then
		return false, "npc.error.tooFar"
	end
	local closed = WorldService.Closed(portal.target)
	if closed then
		return false, closed
	end
	local arrive = portal.arrive
	local at: CFrame? = nil
	interrupt(player, false)
	if arrive then
		at = WorldService.GroundCFrame(portal.target, arrive.x, arrive.z)
	end
	portalBusy[player] = true
	task.spawn(function()
		TravelService.TeleportToMap(player, portal.target, at)
		portalBusy[player] = nil
	end)
	return true, nil
end

-- Audit "Jaskinie" P4 (owner 2026-12-15): the rope in the deepest room of a cave (Logic/CaveRooms.shortcut) takes
-- the player back to the cave's respawn point by the entrance (one way), not in the middle of a PvP fight.
local function useCaveShortcut(player: Player): (boolean, string?)
	local char = PlayerStateService.GetCharacter(player)
	local mapId = if char then char.location.map else nil
	local cave = if mapId then Areas.caves.get(mapId) else nil
	local spot = if cave then CaveRooms.shortcut(cave) else nil
	local map = if mapId then Maps.get(mapId) else nil
	if not cave or not spot or not map then
		return false, "error.badRequest"
	end
	if ResourceService.IsDead(player) or portalBusy[player] then
		return false, "error.wrongPhase"
	end
	local refused = guarded(player)
	if refused then
		return false, refused
	end
	local model = player.Character
	local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return false, "error.wrongPhase"
	end
	local dx = root.Position.X - map.offset.x - spot.x
	local dz = root.Position.Z - map.offset.z - spot.z
	if math.sqrt(dx * dx + dz * dz) > CaveRooms.SHORTCUT_RANGE + 2 then
		return false, "npc.error.tooFar"
	end
	if PvpService.InPvpCombat(player) then
		return false, "caveshortcut.combat"
	end
	interrupt(player, false)
	portalBusy[player] = true
	task.spawn(function()
		TravelService.TeleportToMap(player, cave.id)
		portalBusy[player] = nil
	end)
	return true, nil
end

-- S126: adds a travel guard (the first refusal wins).
function TravelService.AddGuard(guard: Guard)
	table.insert(guards, guard)
end

function TravelService.MarkVisited(player: Player, mapId: string)
	local map = Maps.get(mapId)
	-- S127: a server-mode map (arena_pit) is never a travel target, so it is never "visited"
	if not map or map.biome == "dungeon" or map.serverModes ~= nil then
		return
	end
	local char = PlayerStateService.GetCharacter(player)
	if char and not (char.visitedMaps or {})[mapId] then
		PlayerStateService.Set(player, { "character", "visitedMaps", mapId }, true)
		QuestEvents.fire(player, "visit", { mapId = mapId }) -- S151: the first visit (achievements)
	end
end

-- 5 s channel (open world S2: `seconds` for the wagon's fade); on success consumes one `itemId` and runs `arrive`.
-- `itemId` nil (S121, the VIP free return): nothing is consumed; every other rule is the stone's.
local function channel(
	player: Player,
	itemId: string?,
	label: string,
	arrive: () -> (),
	seconds: number?
): (boolean, string?)
	local duration = seconds or CHANNEL_SECONDS
	if ResourceService.IsDead(player) then
		return false, "error.wrongPhase"
	end
	local refused = guarded(player)
	if refused then
		return false, refused
	end
	local model = player.Character
	local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return false, "error.wrongPhase"
	end
	local token = (tokens[player] or 0) + 1
	tokens[player] = token
	channeling[player] = true
	local start = root.Position
	PlayerStateService.Set(player, { "travel" }, {
		endsAt = Workspace:GetServerTimeNow() + duration,
		duration = duration,
		label = label,
	})
	Net.Fire(player, "Toast", label, nil, "info")
	task.spawn(function()
		local finish = os.clock() + duration
		while os.clock() < finish do
			task.wait(0.1)
			if tokens[player] ~= token then
				return
			end
			local current = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
			if not current or (current.Position - start).Magnitude > MOVE_LIMIT or ResourceService.IsDead(player) then
				interrupt(player, true)
				return
			end
		end
		if tokens[player] ~= token then
			return
		end
		tokens[player] = token + 1
		channeling[player] = nil
		PlayerStateService.Set(player, { "travel" }, nil)
		-- S126: a ranked match may have started during the channel
		local late = guarded(player)
		if late then
			Net.Fire(player, "Toast", late, nil, "warning")
			return
		end
		-- The stone may have moved; consume one by id.
		if itemId ~= nil and InventoryService.Remove(player, itemId, 1) < 1 then
			return
		end
		arrive()
	end)
	return true, nil
end

-- Open world S2 (WagonService): a ride's channel of `seconds` (the wagon's fade, Data/Outposts.FADE_SECONDS) with the
-- stones' rules: refused while dead or by a travel guard (a ranked match), cancelled by moving, a hit or death (the
-- client's fade follows the `travel` state); `arrive` runs only when it ends well. Nothing is consumed here.
function TravelService.Ride(player: Player, seconds: number, label: string, arrive: () -> ()): (boolean, string?)
	return channel(player, nil, label, arrive, seconds)
end

-- S121 (DESIGN-17 §2): the VIP free return to the city: the Stone of Return's channel without a stone (same
-- interruptions: damage, moving, death; TeleportToMap dismounts). `onArrive` runs only after a successful return.
function TravelService.FreeRecall(player: Player, onArrive: () -> ()): (boolean, string?)
	return channel(player, nil, "vip.recall.channel", function()
		TravelService.TeleportToMap(player, Config.StartingMap)
		Net.Fire(player, "Toast", "teleport.done", nil, "success")
		onArrive()
	end)
end

-- Owner 2026-11-01: an everlasting stone rests 30 minutes after a teleport, each stone its own, also over a logout
-- (os.time, as the Elixir of Wholeness). The client says the minutes left before it asks (ItemController); this is
-- the server's word for a stale client.
local function restRefusal(item: Types.ItemInstance): string?
	return if TeleportStone.restLeft(item, os.time()) > 0 then "teleport.cooldownShort" else nil
end

-- The kept stone `uid` starts its rest after the teleport (it may have moved during the channel).
local function startRest(player: Player, uid: string?)
	local index = uid and InventoryService.IndexOf(player, uid)
	local item = index and InventoryService.Get(player, index)
	if index and item then
		InventoryService.SetSlot(player, index, TeleportStone.rested(item, os.time()))
	end
end

-- Owner 2026-12-09 (Logic/StonePlaces): where the stone puts a player who picked `place` on `mapId`. A monster area:
-- its arrival on a road (as the portals, S22); a cave mouth: in front of it, facing it (as the cave's exit); a person
-- or a building of the capital: a checked free spot facing them; a cave's entrance: the map's spawn (nil).
local function placeLanding(mapId: string, place: StonePlaces.Place): CFrame?
	local map = Maps.get(mapId)
	if not map or place.kind == "entry" then
		return nil
	end
	local origin = Vector3.new(map.offset.x, map.offset.y, map.offset.z)
	if place.kind == "dungeon" then
		-- in front of the entrance, as the dungeon stones put players (the cave's own floor, no ground search)
		return CFrame.new(origin + Vector3.new(place.x, (place.y or 0) + 4, place.z))
	end
	if place.kind == "area" or place.kind == "cave" then
		local at = WorldService.GroundCFrame(mapId, place.x, place.z)
		local lookX, lookZ = place.lookX, place.lookZ
		if lookX and lookZ then
			local p = at.Position
			return CFrame.lookAt(p, Vector3.new(origin.X + lookX, p.Y, origin.Z + lookZ))
		end
		return at
	end
	local x, z, lookX, lookZ = place.x, place.z, place.lookX, place.lookZ
	if place.kind == "town" then
		-- Logic/TownPlaces: a free point off every building and stall, as /town tp
		local free = TownPlaces.resolve(place.ref)
		if free then
			x, z, lookX, lookZ = free.x, free.z, free.lookX, free.lookZ
		end
	end
	local look = Vector3.new(origin.X + (lookX or x), 0, origin.Z + (lookZ or z))
	return (WorldService.SafeSpotFacing(mapId, x, z, look))
end

-- The own spot of an Everlasting Map Stone: right there while a character still fits on that floor, else the nearest
-- free spot around it (WorldService.SafeSpot); facing the way its owner faced.
local function spotLanding(mapId: string, spot: StonePlaces.Spot): CFrame
	local map = Maps.get(mapId) :: Maps.MapDef
	local feet = Vector3.new(map.offset.x + spot.x, map.offset.y + spot.y, map.offset.z + spot.z)
	local turn = CFrame.Angles(0, math.rad(spot.r), 0)
	local floor = WorldService.FloorUnder(mapId, feet + Vector3.new(0, 3, 0), 8)
	if floor and math.abs(floor.Y - feet.Y) <= 2.5 and WorldService.CanStand(mapId, floor) then
		return CFrame.new(floor + Vector3.new(0, 4, 0)) * turn
	end
	local at = WorldService.SafeSpot(mapId, spot.x, spot.z)
	return CFrame.new(at.Position) * turn
end

-- The spot the player stands on, for an Everlasting Map Stone set "here": the floor under the character (terrain or
-- the map's own geometry, also under a jump or a mount), dry and with room for a character, outside a monster area
-- still closed to the character's level. Or why not.
local function spotHere(player: Player, mapId: string, level: number): (StonePlaces.Spot?, string?)
	local map = Maps.get(mapId)
	local model = player.Character
	local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
	local humanoid = model and model:FindFirstChildOfClass("Humanoid")
	if not map or not root then
		return nil, "error.wrongPhase"
	end
	if humanoid and humanoid:GetState() == Enum.HumanoidStateType.Swimming then
		return nil, "teleport.spotBad"
	end
	if not WorldService.IsInsideMap(mapId, root.Position) then
		return nil, "teleport.spotBad"
	end
	local floor = WorldService.FloorUnder(mapId, root.Position, 20)
	if not floor or not WorldService.CanStand(mapId, floor) then
		return nil, "teleport.spotBad"
	end
	local x, z = floor.X - map.offset.x, floor.Z - map.offset.z
	local lock = StonePlaces.lockAt(mapId, x, z)
	if lock and level < lock then
		return nil, "portal.areaLocked"
	end
	local look = root.CFrame.LookVector
	return StonePlaces.spot(x, floor.Y - map.offset.y, z, StonePlaces.yawOf(look.X, look.Z)), nil
end

-- The checks of a Map Stone trip to `placeId` on `mapId` (HERE: the own `spot`) and where it lands, or an error key.
-- No place (nil): the map's own arrival, as before the places (the lowest area, or the map's spawn). `kept`: an
-- everlasting stone set for good, which goes to its place without the visit (it was checked when it was set; owner
-- 2026-12-15: the old dungeon stones, now set to a dungeon's entrance, never asked for one; a stone from the deposit).
local function mapTrip(
	player: Player,
	mapId: string,
	placeId: string?,
	spot: StonePlaces.Spot?,
	kept: boolean?
): ((() -> CFrame?)?, string?)
	local map = Maps.get(mapId)
	local char = PlayerStateService.GetCharacter(player)
	if not map or not char then
		return nil, "error.badRequest"
	end
	if not TeleportStone.isMapPlace(mapId, if kept then { [mapId] = true } else char.visitedMaps) then
		return nil, "teleport.notVisited"
	end
	local closed = WorldService.Closed(mapId)
	if closed then
		return nil, closed
	end
	local level = char.level or 1
	local x: number?, z: number? = nil, nil
	local landing: () -> CFrame?
	if placeId == nil then
		if char.location.map == mapId and mapId ~= Config.StartingMap then
			return nil, "teleport.sameMap"
		end
		-- S22: the lowest area's arrival
		local at, err = TravelService.AreaArrival(player, mapId, nil)
		if err then
			return nil, err
		end
		landing = function(): CFrame?
			return at
		end
	elseif placeId == StonePlaces.HERE then
		if not StonePlaces.isSpot(spot) then
			return nil, "error.badRequest"
		end
		local own = spot :: StonePlaces.Spot
		local lock = StonePlaces.lockAt(mapId, own.x, own.z)
		if lock and level < lock then
			return nil, "portal.areaLocked"
		end
		x, z = own.x, own.z
		landing = function(): CFrame?
			return spotLanding(mapId, own)
		end
	else
		local place = StonePlaces.get(mapId, placeId)
		local refused = StonePlaces.refusal(mapId, placeId, level)
		if refused or not place then
			return nil, refused or "error.badRequest"
		end
		x, z = place.x, place.z
		landing = function(): CFrame?
			return placeLanding(mapId, place)
		end
	end
	-- 2026-12-22: a place on a land of the map (the Mill Village's wagoner) waits for the land's ground
	if x and z and WorldService.IsBuildingAt(mapId, x, z) then
		return nil, "portal.building"
	end
	-- a place the player already stands at is no trip
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if x and z and root and char.location.map == mapId then
		local dx, dz = root.Position.X - (map.offset.x + x), root.Position.Z - (map.offset.z + z)
		if math.sqrt(dx * dx + dz * dz) < StonePlaces.NEAR then
			return nil, "teleport.alreadyHere"
		end
	end
	return landing, nil
end

local function toMap(
	player: Player,
	itemId: string?,
	mapId: string,
	placeId: string?,
	keptUid: string?,
	spot: StonePlaces.Spot?
): (boolean, string?)
	local landing, err = mapTrip(player, mapId, placeId, spot, keptUid ~= nil)
	local map = Maps.get(mapId)
	if err or not landing or not map then
		return false, err or "error.badRequest"
	end
	local land = landing :: () -> CFrame?
	local where = StonePlaces.fullName(mapId, placeId, spot) or { key = map.nameKey }
	return channel(player, itemId, "teleport.channelMap", function()
		startRest(player, keptUid)
		TravelService.TeleportToMap(player, mapId, land())
		Net.Fire(player, "Toast", "teleport.arrived", { map = where }, "success")
	end)
end

-- The item a channel uses up: nil for an everlasting stone (S160k).
local function spent(def: any, itemId: string): string?
	return if def and def.use and def.use.keep == true then nil else itemId
end

local function useStone(player: Player, _index: number, item: Types.ItemInstance): (boolean, string?)
	local def = Items.get(item.id)
	local target = def and def.use and def.use.target
	local itemId = spent(def, item.id)
	local keptUid = if itemId == nil then item.uid else nil
	if keptUid then
		local refused = restRefusal(item)
		if refused then
			return false, refused
		end
	end
	if target == "city" then
		return channel(player, itemId, "teleport.channel", function()
			startRest(player, keptUid)
			TravelService.TeleportToMap(player, Config.StartingMap)
			Net.Fire(player, "Toast", "teleport.done", nil, "success")
		end)
	elseif target == "map" and keptUid and item.at and TeleportStone.isSet(item, def) then
		return toMap(player, nil, item.at, item.pl, keptUid, item.sp)
	elseif target == "map" then
		-- Needs a destination (an unset stone, a stone still without its place): the client opens the picker and
		-- calls UseMapStone.
		return false, "teleport.pick"
	end
	return false, "teleport.soon"
end

-- (inventory index, map id, place id?) for the Stone of Travel. The place (Logic/StonePlaces) is an id of a place on
-- that map (a boss dungeon's entrance too), or "here" (the Everlasting one only: the spot the player stands on).
local function useMapStone(player: Player, index: number, target: string, placeId: string?): (boolean, string?)
	local item = InventoryService.Get(player, index)
	local def = item and Items.get(item.id)
	local kind = def and def.use and def.use.target
	if not item or not def or def.use == nil or def.use.kind ~= "teleport" then
		return false, "error.badRequest"
	end
	local itemId = spent(def, item.id)
	local keptUid = if itemId == nil then item.uid else nil
	if keptUid then
		local refused = restRefusal(item)
		if refused then
			return false, refused
		end
	end
	if kind ~= "map" then
		return false, "error.badRequest"
	end
	if keptUid and item.at and TeleportStone.isSet(item, def) then
		-- set for good: always its own place, whatever a stale picker sent
		return toMap(player, nil, item.at, item.pl, keptUid, item.sp)
	elseif keptUid then
		-- Owner 2026-11-01: the first choice sets the Everlasting Map or Dungeon Stone for good, on this character's
		-- copy (the picker asked first). Owner 2026-12-09: the Map Stone with its place on the map (a stone set to a map
		-- before picks its place there once). It travels right away; set where the player stands, it does not.
		local char = PlayerStateService.GetCharacter(player)
		local refused = if char
			then TeleportStone.setRefusal(item, def, target, char.visitedMaps)
			else "error.badRequest"
		if refused or not char then
			return false, refused
		end
		local copy = table.clone(item)
		if type(placeId) ~= "string" then
			return false, "teleport.pick"
		end
		local spot: StonePlaces.Spot? = nil
		local stay = false
		if placeId == StonePlaces.HERE then
			if char.location.map ~= target then
				return false, "error.badRequest"
			end
			if ResourceService.IsDead(player) then
				return false, "error.wrongPhase"
			end
			local measured, err = spotHere(player, target, char.level or 1)
			if err or not measured then
				return false, err or "teleport.spotBad"
			end
			spot = measured
			stay = true
		else
			-- the trip's own checks first, so a refused place never sets the stone; a place where the player already
			-- stands sets it without a trip
			local _, err = mapTrip(player, target, placeId, nil)
			if err == "teleport.alreadyHere" then
				stay = true
			elseif err then
				return false, err
			end
		end
		copy.at, copy.pl, copy.sp = target, placeId, spot
		InventoryService.SetSlot(player, index, copy)
		local where = StonePlaces.fullName(target, placeId, spot) or { key = "teleport.place.here" }
		Net.Fire(player, "Toast", "teleport.attuned", { map = where }, "success")
		if stay then
			-- set here, nothing to travel: the stone does not rest (the laptop's check 2026-11-02: set in the capital it
			-- travelled and rested)
			return true, nil
		end
		return toMap(player, nil, target, placeId, keptUid, spot)
	end
	return toMap(player, itemId, target, placeId)
end

function TravelService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	InventoryService = registry.Get("InventoryService")
	ResourceService = registry.Get("ResourceService")
	CharacterService = registry.Get("CharacterService")
	DeathService = registry.Get("DeathService")
	WorldService = registry.Get("WorldService")
	MountService = registry.Get("MountService")
	PvpService = registry.Get("PvpService")
	InventoryService.UseHandlers.teleport = useStone
end

function TravelService.Start()
	Net.Handle("UseMapStone", useMapStone)
	Net.Handle("UsePortal", usePortal)
	Net.Handle("UseCaveShortcut", useCaveShortcut) -- audit 2026-12-15
	CharacterService.CharacterEntered:Connect(function(player: Player, char: Types.CharacterData)
		TravelService.MarkVisited(player, char.location.map)
	end)
	ResourceService.Damaged:Connect(function(player: Player, amount: number)
		if amount > 0 then
			interrupt(player, true)
		end
	end)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		interrupt(player, false)
	end)
	Players.PlayerRemoving:Connect(function(player)
		portalBusy[player] = nil
		tokens[player] = nil
		channeling[player] = nil
	end)
end

return TravelService
