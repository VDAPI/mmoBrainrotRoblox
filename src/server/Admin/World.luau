--!strict
-- Admin commands: world (S23). Metadata (arguments, usage) in Shared.Data.AdminCommands; AdminService runs
-- them for the chat and the dev panel. Required from AdminService.Init, after Context has the services.

local Shared = game:GetService("ReplicatedStorage").Shared

local AreaProfiles = require(Shared.Data.AreaProfiles)
local AreaRates = require(Shared.Logic.AreaRates)
local Areas = require(Shared.Data.Areas)
local Bosses = require(Shared.Data.Bosses)
local Clock = require(Shared.Util.Clock)
local Config = require(Shared.Config)
local DayCycle = require(Shared.Logic.DayCycle)
local FightSim = require(Shared.Logic.FightSim)
local Maps = require(Shared.Data.Maps)
local Monsters = require(Shared.Data.Monsters)
local Net = require(Shared.Net)
local Npcs = require(Shared.Data.Npcs)
local Schedule = require(Shared.Logic.Schedule)
local ScheduledEvents = require(Shared.Data.ScheduledEvents)
local Time = require(Shared.Logic.Time)
local Tourney = require(Shared.Logic.Tourney)
local Town = require(Shared.Data.Town)
local TownGen = require(Shared.Logic.TownGen)
local TownPlaces = require(Shared.Logic.TownPlaces)
local TownTerrain = require(Shared.Logic.TownTerrain)
local WorldBoss = require(Shared.Logic.WorldBoss)

local Context = require(script.Parent.Context)
local Film = require(script.Parent.Film)
local FilmStage = require(script.Parent.FilmStage)

local reply = Context.reply
local withCharacter = Context.withCharacter

local PlayerStateService = Context.services.PlayerStateService
local MonsterService = Context.services.MonsterService
local LootService = Context.services.LootService
local NpcService = Context.services.NpcService
local AlchemyService = Context.services.AlchemyService
local BlessingService = Context.services.BlessingService
local GatherService = Context.services.GatherService
local FishingService = Context.services.FishingService
local WorldService = Context.services.WorldService
local TravelService = Context.services.TravelService
local AdminService = Context.services.AdminService
local MapMarkService = Context.services.MapMarkService
local WorldEventService = Context.services.WorldEventService
local LeaderboardService = Context.services.LeaderboardService
local BloodMoonService = Context.services.BloodMoonService
local TourneyService = Context.services.TourneyService
local WorldBossService = Context.services.WorldBossService

local commands: { [string]: (player: Player, args: { string }) -> ...any } = {}

-- City Builds with their part counts per level, generated on the first /town info (same list as the layout).
local townBuilds: { { name: string, tag: string, x: number, z: number, shell: number, detail: number, fine: number } }? =
	nil

local function cityBuilds()
	if not townBuilds then
		local list = {}
		for _, build in TownGen.all(Town.city, TownTerrain.heightAt) do
			local counts = { shell = 0, detail = 0, fine = 0 }
			for _, piece in build.bp.pieces do
				counts[piece.lod] += 1
			end
			table.insert(list, {
				name = build.name,
				tag = build.tag or "?",
				x = build.at.x,
				z = build.at.z,
				shell = counts.shell,
				detail = counts.detail,
				fine = counts.fine,
			})
		end
		townBuilds = list
	end
	return townBuilds :: any
end

-- S29: standing CFrame for a map-relative point, checked by WorldService.SafeSpot (ground under the feet,
-- nothing in the body or over the head), facing `look` (map-relative x, z) when given.
local function safeAt(mapId: string, x: number, z: number, lookX: number?, lookZ: number?): CFrame
	local map = Maps.get(mapId)
	if map and lookX and lookZ then
		return (WorldService.SafeSpotFacing(mapId, x, z, Vector3.new(map.offset.x + lookX, 0, map.offset.z + lookZ)))
	end
	return (WorldService.SafeSpot(mapId, x, z))
end

-- City place or city NPC (Logic/TownPlaces: a free point off every building) as a standing CFrame, or nil.
local function cityPlace(id: string): CFrame?
	local spot = TownPlaces.resolve(id)
	if not spot then
		return nil
	end
	return safeAt("city", spot.x, spot.z, spot.lookX, spot.lookZ)
end

-- Teleports to an area's arrival point (the same place a portal brings you to), honouring the level lock.
local function travelArea(player: Player, mapId: string, areaId: string): (boolean, string?)
	local closed = WorldService.Closed(mapId)
	if closed or not PlayerStateService.GetCharacter(player) then
		return false, closed or "error.badRequest"
	end
	local at, err = TravelService.AreaArrival(player, mapId, areaId)
	if err then
		return false, err
	end
	if not at then
		return false, "error.badRequest"
	end
	task.spawn(TravelService.TeleportToMap, player, mapId, at)
	return true, nil
end

commands.tp = function(player, args)
	local mapId = args[1]
	if mapId == "cave" and args[2] then
		-- /tp cave <id>: in front of the cave mouth on its region map (S19).
		local cave = Areas.caves.get(args[2])
		local arrival = Areas.arrivalOf(args[2])
		if not cave or not arrival or not WorldService.IsBuilt(cave.region) then
			reply(player, "admin.usage.tp")
			return
		end
		withCharacter(player, function()
			task.spawn(TravelService.TeleportToMap, player, cave.region, safeAt(cave.region, arrival.x, arrival.z))
			reply(player, "admin.tp.map", { map = cave.region })
		end)
		return
	end
	if mapId == "boss" and args[2] then
		-- /tp boss <id>: in front of that boss's dungeon gate.
		local def = Bosses.get(args[2])
		local cave = nil
		for _, map in Maps.byId do
			-- S149: a world boss has no gate (its region is another boss's map)
			if def and not def.world and map.dungeonRegion == def.region and map.dungeonEntrance then
				cave = map
			end
		end
		if not cave or not cave.dungeonEntrance or not WorldService.IsBuilt(cave.id) then
			reply(player, "admin.usage.tp")
			return
		end
		local e = cave.dungeonEntrance
		withCharacter(player, function()
			task.spawn(TravelService.TeleportToMap, player, cave.id, safeAt(cave.id, e.x - 22, e.z, e.x, e.z))
			reply(player, "admin.tp.map", { map = cave.id })
		end)
		return
	end
	if mapId and Maps.get(mapId) then
		if not WorldService.IsBuilt(mapId) then
			reply(player, "admin.maps.notBuilt", { map = mapId })
			return
		end
		withCharacter(player, function()
			local px, pz = tonumber(args[2]), tonumber(args[3])
			local at = if px and pz then safeAt(mapId, px, pz) else nil
			task.spawn(TravelService.TeleportToMap, player, mapId, at)
			reply(player, "admin.tp.map", { map = mapId })
		end)
		return
	end
	local x, y, z = tonumber(args[1]), tonumber(args[2]), tonumber(args[3])
	if x == nil or y == nil or z == nil then
		reply(player, "admin.usage.tp")
		return
	end
	withCharacter(player, function()
		local model = player.Character
		if model then
			model:PivotTo(CFrame.new(x :: number, y :: number, z :: number))
			reply(player, "admin.tp.ok", { x = x, y = y, z = z })
		end
	end)
end

commands.npc = function(player, args)
	local id = args[1]
	if not id then
		local names = {}
		for _, def in Npcs.list do
			if not def.decoration then
				table.insert(names, def.id)
			end
		end
		reply(player, "admin.npc.list", { list = table.concat(names, ", ") })
		return
	end
	local position = NpcService.Position(id)
	local def = Npcs.get(id)
	withCharacter(player, function()
		local model = player.Character
		if model and position and def then
			-- S27: NPCs on other maps (the Meadows) go through the map change (zone, location, loading screen).
			-- S29: a checked free spot in front of the NPC (in the city off every building, Logic/TownPlaces).
			local at = if def.map == "city" then cityPlace(id) else nil
			if not at then
				local map = Maps.get(def.map)
				local ox, oz = if map then map.offset.x else 0, if map then map.offset.z else 0
				local a = math.rad(def.facing)
				local lx, lz = position.X - ox, position.Z - oz
				at = safeAt(def.map, lx - math.sin(a) * 5, lz - math.cos(a) * 5, lx, lz)
			end
			task.spawn(TravelService.TeleportToMap, player, def.map, at)
			reply(player, "admin.npc.tp", { npc = "@" .. def.nameKey })
		else
			reply(player, "admin.usage.npc")
		end
	end)
end

commands.time = function(player, args)
	local text = args[1]
	local seconds = text and tonumber((string.gsub(text, "^%+", "")))
	if not seconds then
		reply(player, "admin.usage.time")
		return
	end
	Clock.shift(seconds)
	AlchemyService.CheckAll()
	BlessingService.CheckAll()
	reply(player, "admin.time.ok", { seconds = seconds, offset = Clock.offset() })
end

commands.nodes = function(player, args)
	if args[1] == "count" then
		-- Gathering nodes per kind on the current map (S19).
		local character = PlayerStateService.GetCharacter(player)
		local mapId = character and character.location.map or ""
		local counts: { [string]: number } = {}
		for _, placement in WorldService.GetNodePlacements() do
			if placement.map == mapId then
				counts[placement.kind] = (counts[placement.kind] or 0) + 1
			end
		end
		local parts = {}
		for kind, n in counts do
			table.insert(parts, `{kind} {n}`)
		end
		table.sort(parts)
		reply(player, "admin.nodes.count", { map = mapId, list = table.concat(parts, ", ") })
		return
	end
	if args[1] ~= "respawn" then
		reply(player, "admin.usage.nodes")
		return
	end
	reply(player, "admin.nodes.ok", { n = GatherService.RespawnAll() })
end

commands.fish = function(player, args)
	-- owner 2026-12-15: /fish shoal starts a shoal on a random fishing spot of this server
	if args[1] == "shoal" then
		local ok = Context.services.ShoalService.Begin(nil)
		reply(player, if ok then "admin.fish.shoal" else "admin.fish.noShoal")
		return
	end
	if args[1] ~= "auto" then
		reply(player, "admin.usage.fish")
		return
	end
	local enabled = not FishingService.IsAuto(player)
	FishingService.SetAuto(player, enabled)
	reply(player, if enabled then "admin.fish.on" else "admin.fish.off")
end

commands.maps = function(player)
	local ids = {}
	for id in Maps.byId do
		table.insert(ids, id)
	end
	table.sort(ids)
	local parts = {}
	for _, id in ids do
		local def = Maps.get(id)
		-- S127: maps of reserved servers (arena_pit) are marked; /arenanet pit previews them
		local name = if def and def.serverModes then `{id} (arena)` else id
		table.insert(parts, if WorldService.IsBuilt(id) then `{name} ✓` else name)
	end
	reply(player, "admin.maps.list", { list = table.concat(parts, ", ") })
end

commands.rebuild = function(player, args)
	local mapId = args[1]
	if not mapId or not Maps.get(mapId) then
		reply(player, "admin.usage.rebuild")
		return
	end
	local started = os.clock()
	if WorldService.Rebuild(mapId) then
		reply(player, "admin.rebuild.ok", { map = mapId, seconds = math.floor((os.clock() - started) * 10) / 10 })
	else
		reply(player, "admin.maps.notBuilt", { map = mapId })
	end
end

-- W02: /kit on|off|auto: the asset kit (Util/KitAssets, Workspace attribute "Kit"; auto = Config.Kit) and a rebuild
-- of the map the caller is on (the clients rebuild their detail on the attribute change).
commands.kit = function(player, args)
	local mode = args[1]
	if mode ~= "on" and mode ~= "off" and mode ~= "auto" then
		reply(player, "admin.usage.kit")
		return
	end
	workspace:SetAttribute("Kit", if mode == "auto" then nil else mode == "on")
	local character = PlayerStateService.GetCharacter(player)
	local mapId = character and character.location.map or ""
	local started = os.clock()
	if Maps.get(mapId) and WorldService.Rebuild(mapId) then
		reply(player, "admin.rebuild.ok", { map = mapId, seconds = math.floor((os.clock() - started) * 10) / 10 })
	else
		reply(player, "admin.maps.notBuilt", { map = mapId })
	end
end

commands.nearby = function(player, args)
	local radius = math.clamp(tonumber(args[1]) or 150, 10, 2000)
	local model = player.Character
	local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return
	end
	local lines = {}
	for i, s in MonsterService.SpawnersNear(root.Position, radius) do
		if i > 12 then
			break
		end
		table.insert(lines, `{s.id} ({s.monster} {s.variant}) {s.alive}/{s.count} · {s.distance}`)
	end
	if #lines == 0 then
		reply(player, "admin.nearby.none")
	else
		reply(player, "admin.nearby.list", { list = table.concat(lines, "; ") })
	end
end

commands.area = function(player)
	local character = PlayerStateService.GetCharacter(player)
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local map = character and Maps.get(character.location.map)
	if not root or not map then
		reply(player, "admin.needCharacter")
		return
	end
	local x, z = root.Position.X - map.offset.x, root.Position.Z - map.offset.z
	local area = Areas.areaAt(map.id, x, z)
	if not area then
		reply(player, "admin.area.none", { map = map.id, x = math.floor(x), z = math.floor(z) })
		return
	end
	reply(player, "admin.area.info", {
		id = area.id,
		min = area.lv[1],
		max = area.lv[2],
		kinds = table.concat(area.kinds, ", "),
		groups = area.groups,
	})
end

-- S33: the profile line of an area ("⚡ exp · EXP ×1 · items ×0.6 · gold ×0.7 · rare ×1" or "none").
local function profileLine(area: Areas.Area): string
	local p = AreaProfiles.ofArea(area.id)
	if not p then
		return "—"
	end
	return `{p.icon} {p.id} · EXP ×{p.expMul} · items ×{p.itemChanceMul} · gold ×{p.goldMul} · rare ×{p.topTierMul}`
		.. ` · HP ×{p.hpMul} · atk ×{p.atkMul} · respawn {p.respawn.min}-{p.respawn.max} s`
end

local function round(x: number): number
	return math.floor(x + 0.5)
end

-- /areainfo: the area you stand in, its profile, living monsters and your EXP/h and gold/h there (Logic/AreaRates).
commands.areainfo = function(player)
	local character = PlayerStateService.GetCharacter(player)
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local map = character and Maps.get(character.location.map)
	if not character or not root or not map then
		reply(player, "admin.needCharacter")
		return
	end
	local x, z = root.Position.X - map.offset.x, root.Position.Z - map.offset.z
	local area = Areas.areaAt(map.id, x, z)
	if not area then
		reply(player, "admin.area.none", { map = map.id, x = math.floor(x), z = math.floor(z) })
		return
	end
	local alive, groups = 0, {}
	for _, monster in MonsterService.All() do
		if monster.model:GetAttribute("AreaId") == area.id and monster:IsAlive() then
			alive += 1
			groups[monster.model:GetAttribute("GroupId") or ""] = true
		end
	end
	local nGroups = 0
	for _ in groups do
		nGroups += 1
	end
	reply(player, "admin.areainfo.info", { id = area.id, profile = profileLine(area), alive = alive, groups = nGroups })
	local rates = AreaRates.forArea(Context.simPlayer(player, character), area, FightSim.SKILL_DPS)
	if rates then
		reply(player, "admin.areainfo.rates", {
			level = rates.level,
			exp = round(rates.expPerHour),
			gold = round(rates.goldPerHour),
			coin = round(rates.coinGoldPerHour),
			drop = round(rates.dropGoldPerHour),
			items = string.format("%.1f", rates.itemsPerHour),
			top = string.format("%.1f", rates.topPerHour),
			kill = string.format("%.0f", rates.secondsPerKill),
		})
	end
end

-- /areasim <areaId> [minutes]: your character grinding there (model: kills, EXP, gold; loot rolled kill by kill).
commands.areasim = function(player, args)
	local area = Areas.areaById(args[1] or "")
	local minutes = math.clamp(tonumber(args[2]) or 60, 1, 600)
	if not area then
		reply(player, "admin.usage.areasim")
		return
	end
	withCharacter(player, function()
		local character = PlayerStateService.GetCharacter(player)
		local rates = AreaRates.forArea(Context.simPlayer(player, character), area, FightSim.SKILL_DPS)
		local kind = Monsters.get(area.kinds[1])
		if not rates or not kind then
			return
		end
		local hours = minutes / 60
		local kills = math.max(1, round(rates.killsPerHour * hours))
		local counts, items = LootService.Simulate(kind.id, "normal", rates.level, kills, character.class, area.id)
		reply(player, "admin.areasim.result", {
			id = area.id,
			profile = profileLine(area),
			minutes = minutes,
			kills = kills,
			exp = round(rates.expPerHour * hours),
			coin = round(rates.coinGoldPerHour * hours),
			drop = round(rates.dropGoldPerHour * hours),
			items = items,
			c1 = counts[1],
			c2 = counts[2],
			c3 = counts[3],
		})
	end)
end

commands.decor = function(player, args)
	local level = args[1]
	if level ~= "low" and level ~= "mid" and level ~= "high" then
		reply(player, "admin.usage.decor")
		return
	end
	PlayerStateService.Set(player, { "account", "settings", "decor" }, level)
	reply(player, "admin.decor.ok", { level = level })
end

commands.mapcache = function(player, args)
	if args[1] ~= "clear" then
		reply(player, "admin.usage.mapcache")
		return
	end
	Net.Fire(player, "AdminClient", "mapcache")
	reply(player, "admin.mapcache.ok")
end

commands.town = function(player, args)
	local action = args[1]
	if action == "lod" then
		local level = args[2]
		if level ~= "low" and level ~= "mid" and level ~= "high" then
			reply(player, "admin.usage.town")
			return
		end
		PlayerStateService.Set(player, { "account", "settings", "decor" }, level)
		reply(player, "admin.decor.ok", { level = level })
	elseif action == "tp" then
		if not WorldService.IsBuilt("city") then
			reply(player, "admin.maps.notBuilt", { map = "city" })
			return
		end
		local at = cityPlace(args[2] or "")
		if not at then
			local names = {}
			for _, place in TownPlaces.list() do
				table.insert(names, place.id)
			end
			reply(player, "admin.town.places", { list = table.concat(names, ", ") })
			return
		end
		withCharacter(player, function()
			task.spawn(TravelService.TeleportToMap, player, "city", at)
			reply(player, "admin.tp.map", { map = "city" })
		end)
	elseif action == "info" then
		local character = PlayerStateService.GetCharacter(player)
		local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
		local map = Maps.get("city")
		if not root or not map or not character or character.location.map ~= "city" then
			reply(player, "admin.town.notInCity")
			return
		end
		local x, z = root.Position.X - map.offset.x, root.Position.Z - map.offset.z
		local best, bestDistance = nil, math.huge
		for _, build in cityBuilds() do
			local d = math.sqrt((build.x - x) ^ 2 + (build.z - z) ^ 2)
			if d < bestDistance then
				best, bestDistance = build, d
			end
		end
		local params = RaycastParams.new()
		params.FilterType = Enum.RaycastFilterType.Include
		params.FilterDescendantsInstances = { workspace.Terrain }
		local hit = workspace:Raycast(root.Position + Vector3.new(0, 4, 0), Vector3.new(0, -60, 0), params)
		reply(player, "admin.town.info", {
			x = math.floor(x),
			z = math.floor(z),
			height = string.format("%.1f", TownTerrain.heightAt(x, z)),
			material = if hit then hit.Material.Name else "-",
			open = tostring(TownTerrain.isOpen(x, z)),
			name = if best then best.name else "-",
			tag = if best then best.tag else "-",
			distance = math.floor(bestDistance),
			shell = if best then best.shell else 0,
			detail = if best then best.detail else 0,
			fine = if best then best.fine else 0,
		})
		Net.Fire(player, "AdminClient", "town")
	else
		reply(player, "admin.usage.town")
	end
end

-- /daytime <hour> [hold] | auto: the clock of the maps with day and night (client WorldController.TimeOfDay through
-- Logic/DayCycle.shown). <hour> shifts the running clock ("DayOffset"); with `hold` the day stays at that hour
-- ("DayHold", 2026-12-09: for Studio reviews, which held Lighting.ClockTime from a script while the light and the sky
-- followed the cycle into the night); auto clears both.
commands.daytime = function(player, args)
	local text = args[1]
	if text == "auto" then
		workspace:SetAttribute("DayOffset", nil)
		workspace:SetAttribute("DayHold", nil)
		reply(player, "admin.daytime.auto")
		return
	end
	local hour = tonumber(text)
	local mode = args[2]
	if not hour or hour < 0 or hour > 24 or (mode ~= nil and mode ~= "hold") then
		reply(player, "admin.usage.daytime")
		return
	end
	if mode == "hold" then
		workspace:SetAttribute("DayHold", hour % 24)
		workspace:SetAttribute("DayOffset", nil)
		reply(player, "admin.daytime.hold", { hour = hour })
		return
	end
	local offset = DayCycle.offsetFor(workspace:GetServerTimeNow(), hour % 24, Config.DayLength, Config.DayNightShare)
	workspace:SetAttribute("DayHold", nil)
	workspace:SetAttribute("DayOffset", offset)
	reply(player, "admin.daytime.ok", { hour = hour })
end

-- /film <scene number> | r | next | <shot|set> [delay] | list | stop | crew [stop] | actors [n|line|stop] (promo recordings, 2026-12-10; Admin/Film, Data/FilmShots, client
-- FilmController): the camera plays ready shots by itself. "prep <shot>" and "end" are FilmController's own steps.
commands.film = function(player, args)
	local what = args[1]
	if what == "list" then
		Film.List(player)
		return
	elseif what == "stop" then
		Film.Stop(player)
		return
	elseif what == "crew" then
		return Film.Crew(player, args[2])
	elseif what == "actors" then
		return Film.Actors(player, args[2]) -- PROMO-AKTORZY: server-driven stand-ins for other players
	elseif what == "prep" then
		return Film.Prep(player, args[2])
	elseif what == "set" then
		return FilmStage.Set(player, args[2]) -- a film scene's own steps (client Film/Stage)
	elseif what == "go" then
		return FilmStage.Go(player, args[2], args[3], args[4])
	elseif what == "end" then
		Film.Finish(player)
		return
	end
	return Film.Start(player, what, args[2], args[3])
end

commands.portalpick = function(player, args)
	local mapId = args[1]
	if not mapId or not Areas.byMap[mapId] then
		reply(player, "admin.usage.portalpick")
		return
	end
	Net.Fire(player, "AdminClient", "portalpick", mapId)
end

commands.arrive = function(player, args)
	local mapId, areaId = args[1], args[2]
	if not mapId or not areaId then
		reply(player, "admin.usage.arrive")
		return
	end
	if not PlayerStateService.GetCharacter(player) then
		reply(player, "admin.needCharacter")
		return false, "admin.needCharacter"
	end
	local ok, err = travelArea(player, mapId, areaId)
	reply(player, if ok then "admin.tp.map" else (err or "admin.usage.arrive"), { map = mapId })
	-- The area picker of /portalpick reads the failure (S22).
	return ok, err
end

-- S23: teleport to another player / bring them here (same map: in place; another map: through the loading
-- screen).
local function moveTo(who: Player, target: Player): boolean
	local targetChar = PlayerStateService.GetCharacter(target)
	local root = target.Character and target.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not targetChar or not root or not PlayerStateService.GetCharacter(who) then
		return false
	end
	local at = root.CFrame * CFrame.new(3, 0, 3)
	task.spawn(TravelService.TeleportToMap, who, targetChar.location.map, at)
	return true
end

-- S25: guide target for the caller (an NPC id, a map id, "x z" on the current map, or "clear"); the client
-- draws the path and the HUD bar like after "Guide" on the world map.
commands.nav = function(player, args)
	local target = args[1] or ""
	local spec: { [string]: any }? = nil
	if target == "clear" or target == "off" then
		spec = { kind = "clear" }
	elseif Npcs.get(target) then
		spec = { kind = "npc", id = target }
	elseif Maps.get(target) then
		spec = { kind = "map", id = target }
	else
		local x, z = tonumber(target), tonumber(args[2])
		if x and z and x == x and z == z then
			spec = { kind = "point", x = x, z = z }
		end
	end
	if not spec then
		reply(player, "admin.usage.nav")
		return false, "admin.nav.bad"
	end
	Net.Fire(player, "AdminClient", "nav", spec)
	reply(player, "admin.nav.ok", { target = if spec.kind == "point" then `{args[1]} {args[2]}` else target })
	return true
end

commands.navdebug = function(player)
	Net.Fire(player, "AdminClient", "navdebug")
	reply(player, "admin.navdebug.ok")
end

-- S25: own map marks of the caller's character.
commands.marks = function(player, args)
	withCharacter(player, function()
		if args[1] == "clear" then
			reply(player, "admin.marks.cleared", { n = MapMarkService.Clear(player) })
			return
		end
		local marks = MapMarkService.List(player)
		reply(player, "admin.marks.count", { n = #marks, max = Config.Nav.maxMarks })
		for i, mark in marks do
			reply(player, "admin.marks.line", { i = i, icon = mark.icon, map = mark.map, x = mark.x, z = mark.z })
		end
	end)
end

commands["goto"] = function(player, args)
	local target = AdminService.FindPlayer(args[1] or "")
	if not target or target == player or not moveTo(player, target) then
		reply(player, "admin.player.none")
		return false, "admin.player.none"
	end
	reply(player, "admin.goto.ok", { name = target.Name })
	return true
end

commands.bring = function(player, args)
	local target = AdminService.FindPlayer(args[1] or "")
	if not target or target == player or not moveTo(target, player) then
		reply(player, "admin.player.none")
		return false, "admin.player.none"
	end
	reply(player, "admin.bring.ok", { name = target.Name })
	return true
end

-- S101: world events. /event info | start [kind] [area] | warn [kind] [area] | stop | next <minutes>
local EVENT_KINDS = { invasion = true, champion = true, random = true }

-- S125: the weekly EXP ranking.
commands.rankweek = function(player, args)
	local action, value = args[1], tonumber(args[2])
	if action == "info" then
		reply(player, "admin.rank.week", LeaderboardService.WeekInfo(player) :: any)
	elseif action == "flush" then
		withCharacter(player, function()
			reply(player, if LeaderboardService.WeekFlush(player) then "admin.rank.flushed" else "admin.rank.excluded")
		end)
	elseif action == "pay" then
		local status, n, week, early =
			LeaderboardService.WeekPay(if value and value > 0 then math.floor(value) else nil)
		if status == "paid" then
			reply(player, "admin.rank.paying", { week = week, n = n })
			if early then
				reply(player, "admin.rank.early", { week = week })
			end
		elseif status == "done" then
			reply(player, "admin.rank.paid", { week = week })
		elseif status == "busy" then
			reply(player, "admin.rank.busy", { week = week })
		elseif status == "early" then
			reply(player, "admin.rank.earlyLive", { week = week })
		else
			reply(player, "admin.rank.failed", { week = week })
		end
	elseif action == "reset" then
		local ok, week = LeaderboardService.WeekReset()
		reply(player, if ok then "admin.rank.reset" else "admin.rank.liveOnly", { week = week })
	elseif action == "add" then
		local n = math.floor(value or 0)
		if n <= 0 then
			reply(player, "admin.usage.rankweek")
			return
		end
		withCharacter(player, function()
			reply(player, if LeaderboardService.WeekAdd(player, n) then "admin.rank.added" else "admin.rank.excluded", {
				n = n,
			})
		end)
	else
		reply(player, "admin.usage.rankweek")
	end
end

commands.event = function(player, args)
	local action = args[1]
	if action == "info" or action == nil then
		local info = WorldEventService.Info()
		if not info.active then
			local parts = {}
			for map, n in info.counts or {} do
				table.insert(parts, `{map} {n}`)
			end
			table.sort(parts)
			reply(player, "admin.event.none", {
				time = Time.format(info.nextIn or 0),
				counts = if #parts > 0 then table.concat(parts, ", ") else "-",
			})
			return true
		end
		local area = Areas.areaById(info.area or "")
		reply(player, "admin.event.info", {
			kind = `@event.{info.kind}.name`,
			phase = info.phase,
			area = if area then "@" .. area.nameKey else info.area,
			level = info.level,
			progress = info.progress,
			time = Time.format(info.timeLeft or 0),
			n = info.participants,
		})
		for _, row in info.top or {} do
			reply(
				player,
				"admin.event.row",
				{ name = row.name, points = row.points, ok = if row.ok then "✓" else "×" }
			)
		end
		return true
	elseif action == "start" or action == "warn" then
		local kind: string? = nil
		local areaId: string? = nil
		if args[2] and EVENT_KINDS[args[2]] then
			kind, areaId = args[2], args[3]
		else
			areaId = args[2]
		end
		local ok, err, errArgs =
			WorldEventService.Force(if kind == "random" then nil else kind, areaId, action == "warn", player)
		if not ok then
			reply(player, err or "admin.event.busy", errArgs)
			return false, err
		end
		local info = WorldEventService.Info()
		local area = Areas.areaById(info.area or "")
		reply(player, "admin.event.started", {
			kind = `@event.{info.kind}.name`,
			area = if area then "@" .. area.nameKey else info.area,
		})
		return true
	elseif action == "stop" then
		if not WorldEventService.Stop() then
			reply(
				player,
				"admin.event.none",
				{ time = Time.format(WorldEventService.Info().nextIn or 0), counts = "-" }
			)
			return false
		end
		reply(player, "admin.event.stopped")
		return true
	elseif action == "next" then
		local minutes = tonumber(args[2])
		if not minutes or minutes ~= minutes or minutes < 1 or minutes > 180 then
			reply(player, "admin.usage.event")
			return false, "admin.usage.event"
		end
		WorldEventService.SetNext(math.floor(minutes * 60))
		reply(player, "admin.event.next", { time = Time.format(minutes * 60) })
		return true
	end
	reply(player, "admin.usage.event")
	return false, "admin.usage.event"
end

-- S129: /bloodmoon info | start [minutes] | stop | settle | points <n> (this server only)
commands.bloodmoon = function(player, args)
	local action = args[1] or "info"
	local n = tonumber(args[2])
	if action == "info" then
		local info = BloodMoonService.Info()
		if info.phase == "none" then
			reply(player, "admin.bloodmoon.none", { time = Time.format(info.nextIn or 0), id = info.nextId or "-" })
			return true
		end
		reply(player, "admin.bloodmoon.info", {
			id = info.id or "-",
			phase = info.phase,
			time = Time.format(info.timeLeft),
			mode = if info.global == nil
				then "-"
				elseif info.global then "@admin.bloodmoon.global"
				else "@admin.bloodmoon.local",
			n = info.characters,
		})
		for _, row in info.top do
			local map = Maps.get(row.region)
			reply(
				player,
				"admin.bloodmoon.row",
				{ name = row.name, points = row.points, region = if map then "@" .. map.nameKey else row.region }
			)
		end
		return true
	elseif action == "start" then
		local minutes = math.clamp(math.floor(n or 30), 1, 120)
		local ok, result = BloodMoonService.Force(minutes)
		if not ok then
			reply(player, result or "admin.bloodmoon.busy")
			return false, result
		end
		reply(player, "admin.bloodmoon.started", { min = minutes, id = result })
		return true
	elseif action == "stop" then
		if not BloodMoonService.Stop() then
			reply(player, "admin.bloodmoon.notActive")
			return false, "admin.bloodmoon.notActive"
		end
		reply(player, "admin.bloodmoon.stopped")
		return true
	elseif action == "settle" then
		local id, count = BloodMoonService.Settle(nil)
		if id == nil then
			reply(player, "admin.bloodmoon.notActive")
			return false, "admin.bloodmoon.notActive"
		end
		reply(player, "admin.bloodmoon.settled", { id = id, n = count })
		return true
	elseif action == "points" then
		local points = math.clamp(math.floor(n or 10), 1, 120)
		local region = BloodMoonService.AdminPoints(player, points)
		if not region then
			reply(player, "admin.bloodmoon.notActive")
			return false, "admin.bloodmoon.notActive"
		end
		local map = Maps.get(region)
		reply(player, "admin.bloodmoon.points", { n = points, region = if map then "@" .. map.nameKey else region })
		return true
	end
	reply(player, "admin.usage.bloodmoon")
	return false, "admin.usage.bloodmoon"
end

-- S130: the Champion's Tournament. /tourney info | open [s] | close | start | cancel | win <name>: open .. win run a
-- local test tournament on this server (never the real one, never the stores).
-- S131: the next occurrence of every slot of Data/ScheduledEvents (UTC) and what is forced on this server now.
commands.sched = function(player, _args)
	local now = Clock.now()
	for _, def in ScheduledEvents.list do
		local occ = Schedule.current(def, now) or Schedule.next(def, now)
		if occ then
			reply(player, "admin.sched.line", {
				event = `@{def.nameKey}`,
				at = `{Schedule.dateKey(occ.startsAt)} {Tourney.clockUtc(occ.startsAt)} UTC`,
				inMin = math.max(0, math.ceil((occ.startsAt - now) / 60)),
			})
		else
			reply(player, "admin.sched.off", { event = `@{def.nameKey}` })
		end
	end
	-- S149: the next world boss occurrences (every server at once, from the UTC clock)
	for _, occ in WorldBoss.list(now, now + 9 * 3600) do
		reply(player, "admin.sched.line", {
			event = `@{WorldBoss.def().nameKey}`,
			at = `{Schedule.dateKey(occ.startsAt)} {Tourney.clockUtc(occ.startsAt)} UTC`,
			inMin = math.max(0, math.ceil((occ.startsAt - now) / 60)),
		})
	end
	local moon = BloodMoonService.Forced()
	if moon then
		reply(player, "admin.sched.forced", { event = "@bloodmoon.name", id = moon.id })
	end
	local cup = TourneyService.Forced()
	if cup then
		reply(player, "admin.sched.forced", { event = "@tourney.title", id = cup.id })
	end
end

-- S149: /worldboss info | start [now] | stop | hp <pct> | phase <n> (this server only)
commands.worldboss = function(player, args)
	local action = args[1] or "info"
	if action == "info" then
		local info = WorldBossService.Info()
		reply(player, "admin.worldboss.next", { id = info.nextId, time = Time.format(info.nextIn) })
		if info.id then
			reply(player, "admin.worldboss.info", {
				id = info.id,
				state = info.state,
				hp = if info.hp then `{info.hp}%` else "-",
				phase = info.phase or "-",
				time = Time.format(info.timeLeft or 0),
				n = info.participants,
			})
			for _, row in info.top do
				reply(
					player,
					"admin.event.row",
					{ name = row.name, points = row.points, ok = if row.ok then "✓" else "×" }
				)
			end
		end
		return true
	elseif action == "start" then
		local ok, result = WorldBossService.Force(args[2] == "now")
		if not ok then
			reply(player, result or "admin.worldboss.busy")
			return false, result
		end
		reply(player, "admin.worldboss.started", { id = result })
		return true
	elseif action == "stop" then
		if not WorldBossService.Stop() then
			reply(player, "admin.worldboss.none")
			return false, "admin.worldboss.none"
		end
		reply(player, "admin.worldboss.stopped")
		return true
	elseif action == "hp" or action == "phase" then
		local n = tonumber(args[2])
		if not n or n ~= n then
			reply(player, "admin.usage.worldboss")
			return false, "admin.usage.worldboss"
		end
		local done = if action == "hp"
			then WorldBossService.SetHp(n)
			else WorldBossService.SetPhase(math.clamp(math.floor(n), 1, 3))
		if not done then
			reply(player, "admin.worldboss.none")
			return false, "admin.worldboss.none"
		end
		reply(player, "admin.worldboss.set", { what = action, n = n })
		return true
	end
	reply(player, "admin.usage.worldboss")
	return false, "admin.usage.worldboss"
end

commands.tourney = function(player, args)
	local action = args[1] or "info"
	if action == "info" then
		local info = TourneyService.AdminInfo()
		reply(player, "admin.tourney.info", {
			id = info.id,
			mode = info.mode,
			phase = info.phase,
			left = Time.format(info.left),
			counts = info.counts,
			lock = info.lock,
			servers = info.servers,
		})
		return true
	elseif action == "open" then
		local seconds = math.clamp(math.floor(tonumber(args[2]) or 120), 10, 3600)
		local ok, err = TourneyService.AdminOpen(seconds)
		if not ok then
			reply(player, err or "admin.tourney.busy")
			return false, err
		end
		reply(player, "admin.tourney.opened", { s = seconds })
		return true
	elseif action == "force" then
		-- S131: a real tournament on every server (the bus), `a` minutes from now
		local minutes = math.floor(tonumber(args[2]) or Config.Tourney.forceMinutes)
		local ok, result = TourneyService.AdminForce(minutes)
		if not ok then
			reply(player, result or "admin.tourney.busy")
			return false, result
		end
		reply(player, "admin.tourney.force", { min = minutes, id = result or "" })
		return true
	end
	if not TourneyService.HasTest() then
		reply(player, "admin.tourney.noTest")
		return false, "admin.tourney.noTest"
	end
	if action == "close" then
		local ok, n = TourneyService.AdminClose()
		if not ok then
			reply(player, "admin.tourney.noTest")
			return false, "admin.tourney.noTest"
		end
		reply(player, "admin.tourney.closed", { n = n })
		return true
	elseif action == "start" then
		local ok, n = TourneyService.AdminStart()
		if not ok then
			reply(player, "admin.tourney.noTest")
			return false, "admin.tourney.noTest"
		end
		reply(player, "admin.tourney.started", { n = n })
		return true
	elseif action == "cancel" then
		TourneyService.AdminCancel()
		reply(player, "admin.tourney.cancelled")
		return true
	elseif action == "win" then
		local target = AdminService.FindPlayer(args[2] or "")
		if not target then
			reply(player, "admin.player.none")
			return false, "admin.player.none"
		end
		local ok, err = TourneyService.AdminWin(target)
		if not ok then
			reply(player, err or "admin.tourney.noMatch")
			return false, err
		end
		reply(player, "admin.tourney.won", { name = target.Name })
		return true
	end
	reply(player, "admin.usage.tourney")
	return false, "admin.usage.tourney"
end

-- S134f: /finder list | clear: the party finder board of this server.
commands.finder = function(player, args)
	local finder = Context.services.PartyFinderService
	if args[1] == "list" then
		local lines = finder.List()
		reply(player, "admin.finder.list", { n = #lines, list = table.concat(lines, "; ") })
	elseif args[1] == "clear" then
		reply(player, "admin.finder.clear", { n = finder.Clear() })
	else
		reply(player, "admin.usage.finder")
	end
end

return commands
