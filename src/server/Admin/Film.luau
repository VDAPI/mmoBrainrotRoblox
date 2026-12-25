--!strict
-- Admin /film (promo recordings, 2026-12-10), the server half; required from Admin/World. `/film <shot|set> [delay]`
-- tells the client's FilmController to play Data/FilmShots while the owner records the screen in Roblox Player. The
-- controller asks back for every shot ("prep": the held hour, the character teleported to the stand facing the shot,
-- the shot's mount, the shot's monsters) and at the end ("end": the monsters go, the clock runs again). The camera,
-- the hidden interface, walking, attacking and casting are the client's. `/film crew` makes the server's other players
-- fight the nearest boss beside the leader (the party boss fight recorded in Studio with test players). `/film actors`
-- (PROMO-AKTORZY 2026-12-15) gives the owner recording alone server-driven stand-ins for them (Admin/FilmActors).
-- `/film <number>` | r | next (2026-12-25) plays a whole scene on one command (Data/FilmScenes, Admin/FilmStage).

local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")

local Shared = game:GetService("ReplicatedStorage").Shared

local Config = require(Shared.Config)
local FilmScenes = require(Shared.Data.FilmScenes)
local FilmShots = require(Shared.Data.FilmShots)
local Maps = require(Shared.Data.Maps)
local Monsters = require(Shared.Data.Monsters)
local Net = require(Shared.Net)

local Context = require(script.Parent.Context)
local FilmActors = require(script.Parent.FilmActors)
local FilmStage = require(script.Parent.FilmStage)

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
function Film.Start(player: Player, id: string, delayText: string?, more: string?): (boolean, string?)
	local scene, sceneErr = FilmStage.Start(player, id, { delayText, more } :: { any })
	if scene ~= nil then
		return scene, sceneErr
	end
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
	if FilmStage.Finish(player) then
		return
	end
	Workspace:SetAttribute("DayHold", nil)
	Workspace:SetAttribute("DayOffset", nil)
end

function Film.Stop(player: Player)
	Net.Fire(player, "AdminClient", "film", "stop")
	Film.Finish(player)
	FilmActors.Clear(player) -- PROMO-AKTORZY: /film stop takes the actors away too
	reply(player, "admin.film.stop")
end

-- /film crew [stop]: every player of the server with a character (Studio's test players) joins the leader's party,
-- lands round the leader and fights the nearest boss by itself (FilmController crew mode, Data/FilmShots.crew), the
-- leader too while the camera runs. God mode and no cooldowns for the crew until /film crew stop.
local crews: { [Player]: { Player } } = {}

-- The body (EntityService.Body) of the living boss nearest `at` within FilmShots.CREW_BOSS_NEAR, if any.
local function nearestBoss(at: Vector3): any
	return (FilmActors.nearestBoss(at))
end

-- The leader keeps its own /god and /nocd (it may have set them before); the others get theirs back off.
local function crewOff(member: Player, leader: Player)
	local services = Context.services
	if member.Parent then
		Net.Fire(member, "AdminClient", "film", "crewStop")
	end
	if member.Parent and member ~= leader then
		services.ResourceService.SetGod(member, false)
		services.SkillService.SetNoCooldowns(member, false)
		services.SkillService.SetInfiniteResources(member, false)
	end
end

function Film.Crew(player: Player, arg: string?): (boolean, string?)
	local list: { Player } = crews[player] or {}
	crews[player] = nil
	for _, member in list do
		crewOff(member, player)
	end
	if arg == "stop" then
		reply(player, "admin.film.crewStop", { n = #list })
		return true, nil
	end
	local services = Context.services
	local PlayerStateService = services.PlayerStateService
	local PartyService = services.PartyService
	local character = PlayerStateService.GetCharacter(player)
	local model = player.Character
	local mapId = character and character.location.map
	local map = mapId and Maps.get(mapId)
	if not character or not model or not mapId or not map then
		reply(player, "admin.needCharacter")
		return false, "admin.needCharacter"
	end
	local at = model:GetPivot().Position
	local boss = nearestBoss(at)
	local others = {}
	for _, other in Players:GetPlayers() do
		if other ~= player and other.Character and PlayerStateService.GetCharacter(other) then
			table.insert(others, other)
		end
	end
	local members = { player }
	for i, other in others do
		if not PartyService.SameParty(player, other) and not PartyService.Get(other) then
			PartyService.AddMember(player, other)
		end
		-- 2026-12-11: near a boss the crew lands round it at its role's distance (not under it beside the leader)
		local angle = 2 * math.pi * i / #others
		local centre, distance = at, FilmShots.CREW_TELEPORT
		local otherChar = PlayerStateService.GetCharacter(other)
		local role = otherChar and FilmShots.crew[otherChar.class]
		if boss then
			centre, distance = boss.at, boss.radius + (if role then role.radius else FilmShots.CREW_TELEPORT)
		end
		local x = centre.X - map.offset.x + math.cos(angle) * distance
		local z = centre.Z - map.offset.z + math.sin(angle) * distance
		local spot: CFrame = (services.WorldService.SafeSpot(mapId, x, z))
		task.spawn(services.TravelService.TeleportToMap, other, mapId, spot)
		table.insert(members, other)
	end
	for i, member in members do
		services.ResourceService.SetGod(member, true)
		services.SkillService.SetNoCooldowns(member, true)
		services.SkillService.SetInfiniteResources(member, true)
		Net.Fire(
			member,
			"AdminClient",
			"film",
			{ crew = { slot = i, of = #members, seconds = FilmShots.CREW_SECONDS } }
		)
	end
	crews[player] = members
	reply(player, "admin.film.crew", { n = #others })
	return true, nil
end

-- /film actors [n | line | stop] (Admin/FilmActors).
function Film.Actors(player: Player, arg: string?): (boolean, string?)
	return FilmActors.Command(player, arg)
end

function Film.List(player: Player)
	local sets, shots = FilmShots.names()
	for _, scene in FilmScenes.list do
		reply(player, "admin.film.listScene", { n = scene.n, name = `@film.scene.{scene.n}` })
	end
	reply(player, "admin.film.list", { sets = table.concat(sets, ", "), shots = table.concat(shots, ", ") })
end

Players.PlayerRemoving:Connect(function(player)
	clearMonsters(player)
	FilmStage.Leaving(player)
	local list: { Player } = crews[player] or {}
	crews[player] = nil
	for _, member in list do
		if member ~= player then
			crewOff(member, player)
		end
	end
end)

return Film
