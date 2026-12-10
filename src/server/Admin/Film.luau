--!strict
-- Admin /film (promo recordings, 2026-12-10), the server half; required from Admin/World. `/film <shot|set> [delay]`
-- tells the client's FilmController to play Data/FilmShots while the owner records the screen in Roblox Player. The
-- controller asks back for every shot ("prep": the held hour, the character teleported to the stand facing the shot,
-- the shot's mount, the shot's monsters) and at the end ("end": the monsters go, the clock runs again). The camera,
-- the hidden interface, walking, attacking and casting are the client's.

local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")

local Shared = game:GetService("ReplicatedStorage").Shared

local Config = require(Shared.Config)
local FilmShots = require(Shared.Data.FilmShots)
local Maps = require(Shared.Data.Maps)
local Monsters = require(Shared.Data.Monsters)
local Net = require(Shared.Net)

local Context = require(script.Parent.Context)

local reply = Context.reply

local Film = {}

-- Seconds between the end of the teleport and mounting (the character is held still until it has ground).
local RIDE_AFTER = 0.5

-- Monsters spawned for the last prepared shot of each player (removed at the next shot, at the end, on leaving).
local spawned: { [Player]: { any } } = {}

local function clearMonsters(player: Player)
	local list = spawned[player]
	spawned[player] = nil
	if not list then
		return
	end
	local MonsterService = Context.services.MonsterService
	for _, monster in list do
		if monster:IsAlive() then
			MonsterService.Despawn(monster)
		end
	end
end

local function holdHour(hour: number?)
	if hour then
		Workspace:SetAttribute("DayHold", hour % 24)
		Workspace:SetAttribute("DayOffset", nil)
	end
end

-- /film <shot|set> [delay]: the client plays it after `delay` seconds (black screen meanwhile).
function Film.Start(player: Player, id: string, delayText: string?): (boolean, string?)
	local character = Context.services.PlayerStateService.GetCharacter(player)
	if not character then
		reply(player, "admin.needCharacter")
		return false, "admin.needCharacter"
	end
	local ids = FilmShots.resolve(id, character.class)
	if not ids then
		reply(player, "admin.film.unknown", { id = id })
		return false, "admin.film.unknown"
	end
	local delay = math.clamp(math.floor(tonumber(delayText) or FilmShots.DEFAULT_DELAY), 0, FilmShots.MAX_DELAY)
	reply(player, "admin.film.start", {
		id = id,
		shots = #ids,
		seconds = math.ceil(FilmShots.length(ids)),
		delay = delay,
	})
	Net.Fire(player, "AdminClient", "film", { ids = ids, delay = delay })
	return true, nil
end

-- One shot's world: the hour, the teleport, the mount and the monsters. Returns after the teleport (FilmController
-- keeps the screen black until then).
function Film.Prep(player: Player, shotId: string?): (boolean, string?)
	local shot = if shotId then FilmShots.get(shotId) else nil
	if not shot then
		reply(player, "admin.film.unknown", { id = shotId or "" })
		return false, "admin.film.unknown"
	end
	local services = Context.services
	local WorldService = services.WorldService
	local MountService = services.MountService
	local MonsterService = services.MonsterService
	local PlayerStateService = services.PlayerStateService
	local character = PlayerStateService.GetCharacter(player)
	local model = player.Character
	if not character or not model then
		reply(player, "admin.needCharacter")
		return false, "admin.needCharacter"
	end
	-- a `here` shot stays on the character's map; the others go to theirs
	local mapId: string = if shot.here then character.location.map else shot.map or ""
	local map = Maps.get(mapId)
	if not map or not WorldService.IsBuilt(mapId) then
		reply(player, "admin.maps.notBuilt", { map = mapId })
		return false, "admin.maps.notBuilt"
	end
	clearMonsters(player)
	holdHour(shot.hour)
	if not shot.here or shot.ride then
		MountService.Interrupt(player)
		MountService.Dismount(player, "admin")
	end

	-- the stand in map-local coordinates (`here`: where the character stands now)
	local standX: number, standZ: number
	local at: CFrame
	if shot.here or not shot.stand then
		at = model:GetPivot()
		standX, standZ = at.Position.X - map.offset.x, at.Position.Z - map.offset.z
	else
		standX, standZ = shot.stand.x, shot.stand.z
		if shot.face then
			local look = Vector3.new(map.offset.x + shot.face.x, 0, map.offset.z + shot.face.z)
			at = (WorldService.SafeSpotFacing(mapId, standX, standZ, look))
		else
			at = (WorldService.SafeSpot(mapId, standX, standZ))
		end
		services.TravelService.TeleportToMap(player, mapId, at)
		if player.Parent == nil then
			return false, "admin.needCharacter"
		end
	end

	local ride = shot.ride
	if ride then
		local mounts = character.mounts
		if mounts and mounts.owned[ride] then
			PlayerStateService.Set(player, { "character", "mounts", "active" }, ride)
			task.wait(RIDE_AFTER)
			MountService.Ride(player, true)
		else
			reply(player, "admin.film.noMount", { id = ride })
		end
	end

	local list = {}
	local spawns: { FilmShots.Spawn } = shot.spawns or {}
	for _, s in spawns do
		if Monsters.get(s.monster) then
			local spot: CFrame = (WorldService.SafeSpot(mapId, standX + s.dx, standZ + s.dz))
			local facing = Vector3.new(at.Position.X, spot.Position.Y, at.Position.Z)
			local level = math.clamp(s.level, 1, Config.MaxLevel)
			local monster = MonsterService.SpawnAt(s.monster, "normal", level, CFrame.lookAt(spot.Position, facing))
			if monster then
				table.insert(list, monster)
			end
		end
	end
	if #list > 0 then
		spawned[player] = list
	end
	return true, nil
end

-- After the last shot (or /film stop): the shot's monsters go and the clock runs again.
function Film.Finish(player: Player)
	clearMonsters(player)
	Workspace:SetAttribute("DayHold", nil)
	Workspace:SetAttribute("DayOffset", nil)
end

function Film.Stop(player: Player)
	Net.Fire(player, "AdminClient", "film", "stop")
	Film.Finish(player)
	reply(player, "admin.film.stop")
end

function Film.List(player: Player)
	local sets, shots = FilmShots.names()
	reply(player, "admin.film.list", { sets = table.concat(sets, ", "), shots = table.concat(shots, ", ") })
end

Players.PlayerRemoving:Connect(function(player)
	clearMonsters(player)
end)

return Film
