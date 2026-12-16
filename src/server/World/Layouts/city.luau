--!strict
-- Vaelthorn, the starting city (S21, docs/miasto/MIASTO.md). Everything comes from the city plan (Data/Town)
-- and the pure generators:
--   * terrain: TownTerrainWriter (hills, terraces, ramps, the river and the moat, painted materials),
--   * buildings: the "shell" level of every TownGen Build (the client adds "detail" and "fine" near the camera,
--     TownDetailController), in Town/<tag> folders,
--   * the four gates are the only exits: their portal fields become Portal_<id> models (same attributes and tag
--     as Prefabs.portal); an invisible barrier in every gate passage keeps players inside the walls (open world S1
--     prototype: a gate opening onto a walked way has neither, Logic/TownGen/Structures, and its road runs through a
--     cutting to the square's edge, Logic/TownWays),
--   * zones (green map, yellow Ristalle), the spawn point on the market and the map sketch (TownSketch).
-- NPC positions come from the same plan (Data/Npcs, NpcService); the arena from Town.city.arena (DuelService).

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Build = require(script.Parent.Parent.Build)
local ChampionSquare = require(script.Parent.Parent.ChampionSquare)
local FameStatues = require(script.Parent.Parent.FameStatues)
local Prefabs = require(script.Parent.Parent.Prefabs)
local TownTerrainWriter = require(script.Parent.Parent.TownTerrainWriter)

local Shared = ReplicatedStorage.Shared
local BlueprintBuild = require(Shared.Util.BlueprintBuild)
local KitAssets = require(Shared.Util.KitAssets)
local Log = require(Shared.Util.Log)
local Town = require(Shared.Data.Town)
local TownGen = require(Shared.Logic.TownGen)
local TownGeom = require(Shared.Logic.TownGeom)
local TownModels = require(Shared.Util.TownModels)
local TownSigns = require(Shared.Logic.TownSigns)
local TownSketch = require(Shared.Logic.TownSketch)
local TownTerrain = require(Shared.Logic.TownTerrain)
local WorldLayout = require(Shared.Data.WorldLayout)
local WorldSeam = require(Shared.Logic.WorldSeam)

local log = Log.new("CityLayout")

-- Moves the portal field of a gatehouse into its own Portal_<id> model directly in the map folder, where
-- WorldBuilder.collect registers it. The rest of the gatehouse stays a normal (non-atomic) building model.
local function gatePortal(ctx: Build.Context, build: any, result: BlueprintBuild.Result)
	local gate = build.gate
	if gate and not gate.portal then
		return -- R06: the Rabbit Postern has no portal
	end
	if gate and WorldLayout.portalOff(gate.portal) then
		-- open world S1 prototype: the gate opens onto a walked way (Data/WorldLayout); the field goes
		local fields = result.tagged.portal
		for _, field in (fields or {}) :: { Instance } do
			field:Destroy()
		end
		return
	end
	local fields = result.tagged.portal
	local field = fields and fields[1]
	if not gate or not field then
		log:warn("gate %s has no portal field", build.name)
		return
	end
	local model = Instance.new("Model")
	model.Name = `Portal_{gate.portal}`
	field.Name = "Field"
	field.Parent = model
	model.Parent = ctx.folder
	Prefabs.makePortal(ctx, model, field, gate.portal, gate.target, gate.x, gate.z, nil)
end

-- S124: names and tags the writing surfaces of the Hall of Fame (Logic/TownGen/Props fameHall) for the leaderboard
-- board (Leaderboard/TownBoard on the server, FameBoardController on the client). No yield (WorldService.Init).
-- S128: the arena Hall of Fame the same way (tags "ArenaFameBoard" / "ArenaFamePlinth": ArenaService on the server,
-- ArenaFameController on the client; `Plinth` = the arena bracket index).
local function fameHall(result: BlueprintBuild.Result, boardTag: string, plinthTag: string, name: string)
	local boards = result.tagged[boardTag]
	local board = boards and boards[1]
	if board then
		board.Name = name .. "Board"
		CollectionService:AddTag(board, name .. "Board")
	else
		log:warn("the %s has no board surface", name)
	end
	local plaques: { BasePart } = result.tagged[plinthTag] or {}
	for i, plaque in plaques do
		plaque.Name = `{name}Plinth_{i}`
		plaque:SetAttribute("Plinth", i)
		CollectionService:AddTag(plaque, name .. "Plinth")
		FameStatues.place(plaque, name, i) -- owner 2026-12-12: the marble figure on the plinth
	end
end

return function(ctx: Build.Context)
	local city = Town.city
	local half = city.size / 2

	-- Terrain. Owner 2026-12-08 (live server: "Script timeout" in the startup build): the write and the shells pause a
	-- frame whenever the build's time slice is used (ctx.pace from WorldBuilder.build).
	local pace = ctx.pace or function() end
	local started = os.clock()
	local blocks = TownTerrainWriter.write(ctx.origin, half, false, ctx.pace)
	log:info("terrain: %d blocks in %.2f s", blocks, os.clock() - started)
	-- FIX 2026-10-14: props read the ground from the plan (as the buildings do), not by a ray. The voxels written a
	-- moment ago do not take rays yet in this frame, so the ray missed and the service signs and the spawn point
	-- stood at y = 0, under the market square (y = 4) and the upper town (12 / 20).
	ctx.height = TownTerrain.heightAt

	-- Building shells, grouped by tag (house, wall, tower, gate, special, ...).
	started = os.clock()
	local town = Instance.new("Folder")
	town.Name = "Town"
	town.Parent = ctx.folder
	local folders: { [string]: Folder } = {}
	local function folderFor(tag: string): Folder
		local folder = folders[tag]
		if not folder then
			local created = Instance.new("Folder")
			created.Name = tag
			created.Parent = town
			folders[tag] = created
			folder = created
		end
		return folder :: Folder
	end
	-- 2026-12-16: the generator's buildings that a whole Blender model replaces stay out (Util/TownModels)
	local builds = TownModels.skip(TownGen.all(city, TownTerrain.heightAt))
	pace()
	local parts = 0
	local kit = KitAssets.resolver(ctx.map.id) -- W12: asset kit models (trees, the mage tower)
	for _, build in builds do
		local result =
			BlueprintBuild.build(build :: any, ctx.origin, { shell = true }, folderFor(build.tag or "misc"), nil, kit)
		parts += result.parts
		if build.tag == "gate" then
			gatePortal(ctx, build, result)
		elseif build.tag == "fame" then
			fameHall(result, "fameBoard", "famePlinth", "Fame")
		elseif build.tag == "arenaFame" then
			fameHall(result, "arenaFameBoard", "arenaFamePlinth", "ArenaFame")
		elseif build.tag == "tourneyFame" then
			-- S130: the Champions of Vaelthorn (TourneyService / TourneyFameController)
			fameHall(result, "tourneyFameBoard", "tourneyFamePlinth", "TourneyFame")
		elseif build.tag == "special" then
			Prefabs.signBoards(result.tagged.arenaSign, "town.sign.arena") -- W28: the Ristalle's gate signs
		end
		pace()
	end
	ctx.parts += parts
	log:info("shell: %d builds, %d parts in %.2f s", #builds, parts, os.clock() - started)

	-- 2026-12-16: the whole Blender buildings (the forge, the barracks) with their collision and lights
	local placed = TownModels.place(ctx.origin, ctx.folder)
	for id in placed do
		log:info("town model %s placed", id)
	end
	-- R06 (2026-12-16): the Blender bridges in place of the generator's (left out above, Util/TownModels.skip)
	for id in TownModels.placeBridges(ctx.origin, ctx.folder) do
		log:info("town bridge %s placed", id)
	end
	-- 2026-12-16: the arena's and the tournament's Hall of Fame on the Champions' Square (its generated props stayed
	-- out above, Util/TownModels.skip)
	if placed.placCzempionow then
		ChampionSquare.build(ctx.origin, ctx.folder)
	end

	-- Zones: the whole map is green, the sand of the Ristalle yellow (duels; the stands stay green).
	Build.zone(ctx, "green", nil, -half, -half, half, half)
	local arena = city.arena
	Build.zone(
		ctx,
		"yellow",
		"zone.arena",
		arena.x - arena.half,
		arena.z - arena.half,
		arena.x + arena.half,
		arena.z + arena.half
	)

	-- Spawn on the market by the fountain, facing along the plan's `facing`.
	local spawn = city.spawn
	local fx, fz = TownGeom.front(spawn.facing)
	Build.spawnPoint(ctx, spawn.x, spawn.z, spawn.x + fx * 10, spawn.z + fz * 10)

	-- Service signs beside the NPCs (apothecary, forge, guild hall, ...), written by the client (SignController).
	for _, sign in TownSigns.list() do
		Prefabs.signpost(ctx, sign.x, sign.z, sign.rot, sign.key)
	end

	-- Invisible walls on the map edge; the terrain writer already continues the hills past it. Open world S1: open where
	-- a walked way leaves the square into the next map (Logic/WorldSeam; none when the prototype is off).
	Build.boundary(ctx, WorldSeam.edgeGaps("city"))

	-- Map sketch: fields, forest, water, gardens, squares, streets, buildings and walls (~910 shapes).
	for _, shape in TownSketch.shapes() do
		table.insert(ctx.sketch.shapes, shape :: any)
	end
end
