--!strict
-- Open world S2 (docs/zespol/swiat/PLAN.md §2 "Szybka podróż", owner 2026-12-15): the outposts' wagons (Data/Outposts).
--
-- API for the map thread ("Ulepsz mapę świata i minimapę": the wagon window and the map icons):
--   Data         Data/Outposts.list (id, map, nameKey, npc, spot, wagon, land, quest, from), PRICE, FADE_SECONDS,
--                WAGON_RANGE; the wagoners Data/Npcs OUTPOST_NPCS (+ the city's stablemaster)
--   Rules        Logic/Wagon: unlocked(outpost, character.quests) (open = its quest handed in: no state of its own, per
--                character), price(from, to), check(from, to, quests, gold) -> (ok, errorKey?, price),
--                offers(from, quests, gold) -> every other outpost with { id, map, nameKey, price, open, ok, err },
--                atNpc(npcId) (the outpost of the NPC the player talks to)
--   Remote       Net.Invoke("WagonRide", toOutpostId) -> (ok, errorKey?): the server finds the outpost the player
--                stands at (within Data/Npcs INTERACT_RANGE of its wagoner or WAGON_RANGE of its wagon), checks it
--                (Logic/Wagon.check: both ends open, enough gold), refuses in combat, in a PvP lock, into a monster area
--                above the level (Logic/StonePlaces.lockAt) or while the target map is still building, then runs the
--                fade as a travel channel (TravelService.Ride: the `travel` state {endsAt, duration, label =
--                "wagon.channel"}; moving, a hit, death or a ranked match cancels it), and at its end takes the fare and
--                teleports (TravelService.TeleportToMap: the loading screen, the map, mounts as other travel) onto the
--                destination's `land`, facing its wagoner. No party rule: like the stones, every member rides alone.
--   Client today UI/Screens/WagonWindow (a VendorShop list, opened by the NPC service "wagon") and the 3 s fade
--                (WagonController, keyed on the `travel` state's label); the map thread may replace both.
-- World: a covered wagon with a horse (World/QuestWagon) at every outpost's `wagon` spot, in Workspace.World.Wagons, with
-- the attribute OutpostId (map icons may find it there); the city stable has none (its building is the station).
-- R05: where the outpost set (Data/WorldModels world_outpost_set_01) is imported its wagon with two horses stands on
-- the same spot, so the procedural wagon gives way to an invisible marker of the same name (one wagon per outpost).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)
local Log = require(Shared.Util.Log)
local Maps = require(Shared.Data.Maps)
local Net = require(Shared.Net)
local Outposts = require(Shared.Data.Outposts)
local QuestWagon = require(script.Parent.Parent.World.QuestWagon)
local ServerMode = require(script.Parent.Parent.Arena.ServerMode)
local StonePlaces = require(Shared.Logic.StonePlaces)
local TownModels = require(Shared.Util.TownModels)
local Wagon = require(Shared.Logic.Wagon)
local WorldModels = require(Shared.Logic.WorldModels)

local log = Log.new("WagonService")

local WagonService = {
	Name = "WagonService",
	Deps = {
		"PlayerStateService",
		"NpcService",
		"TravelService",
		"WorldService",
		"ResourceService",
		"PvpService",
	},
}

local LABEL = "wagon.channel"
local TOLERANCE = 4 -- lag, as NpcService

local PlayerStateService: any
local NpcService: any
local TravelService: any
local WorldService: any
local ResourceService: any
local PvpService: any

local function rootOf(player: Player): BasePart?
	local model = player.Character
	return model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
end

-- The outpost whose wagoner or wagon the player stands at, or nil.
local function standingAt(player: Player): Outposts.Outpost?
	local root = rootOf(player)
	for _, outpost in Outposts.list do
		if NpcService.Near(player, outpost.npc) then
			return outpost
		end
		local spot = outpost.wagon
		local map = Maps.get(outpost.map)
		if spot and map and root then
			local dx = root.Position.X - (map.offset.x + spot.x)
			local dz = root.Position.Z - (map.offset.z + spot.z)
			if math.sqrt(dx * dx + dz * dz) <= Outposts.WAGON_RANGE + TOLERANCE then
				return outpost
			end
		end
	end
	return nil
end

-- Where a ride ends: the destination's `land`, a free spot facing its wagoner.
local function landing(to: Outposts.Outpost): CFrame
	local map = Maps.get(to.map) :: Maps.MapDef
	local look = Vector3.new(map.offset.x + to.spot.x, 0, map.offset.z + to.spot.z)
	return (WorldService.SafeSpotFacing(to.map, to.land.x, to.land.z, look))
end

-- What stops a ride besides Logic/Wagon.check (combat, PvP, the destination's level, a map still building), or nil.
local function refusal(player: Player, to: Outposts.Outpost, level: number): string?
	if ResourceService.IsDead(player) then
		return "error.wrongPhase"
	end
	if ResourceService.InCombat(player) then
		return "wagon.error.combat"
	end
	if PvpService.InCombatLock(player) then
		return "wagon.error.pvp"
	end
	local lock = StonePlaces.lockAt(to.map, to.land.x, to.land.z)
	if lock and level < lock then
		return "portal.areaLocked"
	end
	if not WorldService.IsBuilt(to.map) or WorldService.IsBuildingAt(to.map, to.land.x, to.land.z) then
		return "portal.closed"
	end
	return nil
end

local function ride(player: Player, toId: string): (boolean, string?)
	local char = PlayerStateService.GetCharacter(player)
	local to = Outposts.byId[toId]
	if not char or not to then
		return false, "error.badRequest"
	end
	local from = standingAt(player)
	if not from then
		return false, "npc.error.tooFar"
	end
	local ok, err = Wagon.check(from.id, to.id, char.quests, char.gold or 0)
	if not ok then
		return false, err
	end
	local refused = refusal(player, to, char.level or 1)
	if refused then
		return false, refused
	end
	local fromId = from.id
	return TravelService.Ride(player, Outposts.FADE_SECONDS, LABEL, function()
		-- the fade took a while: everything again (gold spent meanwhile, a fight begun, a quest reset by an admin)
		local now = PlayerStateService.GetCharacter(player)
		if not now then
			return
		end
		local still, why, fare = Wagon.check(fromId, to.id, now.quests, now.gold or 0)
		local late = if still then refusal(player, to, now.level or 1) else why
		if late then
			Net.Fire(player, "Toast", late, nil, "warning")
			return
		end
		local balance = PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
			return math.max(0, gold - fare)
		end)
		Analytics.gold(player, -fare, balance, "wagon")
		TravelService.TeleportToMap(player, to.map, landing(to))
		Net.Fire(player, "Toast", "wagon.arrived", { place = `@{to.nameKey}`, gold = fare }, "success")
		log:info("%s rode %s -> %s for %d gold", player.Name, fromId, to.id, fare)
	end)
end

local OUTPOST_SET = "world_outpost_set_01"

-- The wagon props of the prototype, each once its map is built (maps built in the background wait, as NpcService).
local function buildWagons()
	local folder = Instance.new("Folder")
	folder.Name = "Wagons"
	folder.Parent = Workspace:WaitForChild("World")
	for _, outpost in Outposts.list do
		local spot = outpost.wagon
		if not spot then
			continue
		end
		task.spawn(function()
			if
				WorldService.IsBuildingAt(outpost.map, spot.x, spot.z)
				and not WorldService.WaitBuiltAt(outpost.map, spot.x, spot.z, 900)
			then
				log:warn("map %s not built, placing the wagon of %s anyway", outpost.map, outpost.id)
			end
			local floor = WorldService.FloorAt(outpost.map, spot.x, spot.z)
			local at = CFrame.new(floor) * CFrame.Angles(0, math.rad(spot.rot), 0)
			if TownModels.present(OUTPOST_SET) and WorldModels.outpostWagon(outpost.id) then
				-- R05: the outpost set's wagon with its horses stands here (World/WorldModelWriter): only a marker
				local mark = Instance.new("Part")
				mark.Name = `OutpostWagon_{outpost.id}`
				mark.Size = Vector3.new(1, 1, 1)
				mark.Transparency = 1
				mark.Anchored = true
				mark.CanCollide = false
				mark.CanQuery = false
				mark.CanTouch = false
				mark.CFrame = at
				mark:SetAttribute("OutpostId", outpost.id)
				mark.Parent = folder
				return
			end
			local wagon = QuestWagon.new(folder, at, `OutpostWagon_{outpost.id}`)
			wagon.model:SetAttribute("OutpostId", outpost.id)
		end)
	end
end

function WagonService.Init(registry: any)
	PlayerStateService = registry.Get("PlayerStateService")
	NpcService = registry.Get("NpcService")
	TravelService = registry.Get("TravelService")
	WorldService = registry.Get("WorldService")
	ResourceService = registry.Get("ResourceService")
	PvpService = registry.Get("PvpService")
end

function WagonService.Start()
	Net.Handle("WagonRide", ride)
	if ServerMode.isWorld() then
		buildWagons()
	end
end

return WagonService
