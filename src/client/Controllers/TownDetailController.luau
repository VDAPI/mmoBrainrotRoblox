--!strict
-- Building detail on the client (S21 city, docs/miasto/MIASTO.md §5; S26 also the Whispering Meadows, S45 every
-- region of Logic/WorldGen, whose buildings, camps, bridges and trees come from their generators). The server builds only the "shell" level of every
-- Build; this controller runs the same pure generator (TownGen.all with TownTerrain.heightAt for the city,
-- MeadowsGen.all for the Meadows; identical lists on every machine) and builds the "detail" level of the Builds within
-- Config.TownDetailRadius of the camera and the "fine" level within Config.TownFineRadius (per "World detail"
-- setting). A building enters when (distance - its reach) < radius and leaves at radius + hysteresis; the
-- nearest go first and at most Config.TownDetailPartsPerFrame parts are created per frame, within BUILD_SECONDS
-- (2026-12-24: a kit model costs time but no parts, so the part budget alone let them all through in one frame).
-- Everything lives in
-- Workspace.Vaelthorn_TownDetail (local only, no collisions, not clickable). Leaving the map drops the models
-- and the generated list (it is rebuilt in a fraction of a second on the next visit).
-- Night perf pass (open world prototype only): a generation is pure Luau in one frame (Studio walk: up to ~2 s for
-- Duskwood when the seam came within WorldPos.NEAR; the city ~1 s, each other region 0.4-0.6 s). With the prototype on,
-- the first MapTransition (the join screen is up) generates every open map's list and warms the terrain functions
-- the other controllers read first (Logic/MapTerrain: town, Meadows, region heights), so a walk never generates. The
-- open maps keep their lists (as before); a set out of sight is cleared once, not on every tick. Prototype off: as before.
-- 2026-12-23 (miasto-plynnosc): the city's small kit slots (Data/Kit.NEAR) are a level of their own, "near", within
-- Config.TownNearRadius. miasto R24: the fields outside the walls (Logic/FarmBuild) have a "far" level, their plain look
-- within Config.TownFarRadius while their detail does not stand: the detail drops it once built, and stays past its
-- radius until it is back, so a field is never drawn twice nor missing. The arena's statues stand here within the detail radius (Util/TownModels.statueSpots).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local BlueprintBuild = require(ReplicatedStorage.Shared.Util.BlueprintBuild)
local CaveModels = require(ReplicatedStorage.Shared.Util.CaveModels)
local Config = require(ReplicatedStorage.Shared.Config)
local FrameProbe = require(script.Parent.Parent.Util.FrameProbe)
local GraphicsLevel = require(ReplicatedStorage.Shared.Logic.GraphicsLevel)
local KitAssets = require(ReplicatedStorage.Shared.Util.KitAssets)
local MapTerrain = require(ReplicatedStorage.Shared.Logic.MapTerrain)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Net = require(ReplicatedStorage.Shared.Net)
local State = require(script.Parent.Parent.UI.State)
local Town = require(ReplicatedStorage.Shared.Data.Town)
local TownGen = require(ReplicatedStorage.Shared.Logic.TownGen)
local TownModels = require(ReplicatedStorage.Shared.Util.TownModels)
local WorldLayout = require(ReplicatedStorage.Shared.Data.WorldLayout)
local WorldPos = require(script.Parent.Parent.UI.WorldPos)
local TownTerrain = require(ReplicatedStorage.Shared.Logic.TownTerrain)
local WorldGen = require(ReplicatedStorage.Shared.Logic.WorldGen)

local TownDetailController = {
	Name = "TownDetailController",
}

local TICK = 0.25
local BUILD_SECONDS = 0.004 -- a frame's building time while the player sees the world (always at least one Build)
local BUILD_SECONDS_COVERED = 0.030 -- ...while a loading screen covers it

-- Maps with generated Builds and their generators (the same lists the server layouts build the shell from): the
-- city, and every region of the Logic/WorldGen registry (S45: the Meadows, Duskwood, ...).
local GENERATORS: { [string]: () -> { any } } = {
	city = function()
		-- 2026-12-16: without the buildings a present whole Blender model replaces (as on the server)
		return TownModels.skip(TownGen.all(Town.city, TownTerrain.heightAt)) :: any
	end,
}
for _, mapId in WorldGen.maps() do
	local gen = WorldGen.get(mapId)
	if gen then
		GENERATORS[mapId] = function()
			-- R05: without the Builds a present open-world model (or a cave's models) stands for (as on the server)
			return CaveModels.skip(mapId, TownModels.skipWorld(mapId, gen.all())) :: any
		end
	end
end

type Level = "detail" | "near" | "fine" | "far"
local LEVELS: { Level } = { "detail", "near", "fine", "far" }

type Entry = {
	build: BlueprintBuild.Build?,
	make: ((parent: Instance) -> Model?)?, -- instead of `build`: one model of the detail level (a statue)
	x: number, -- map-relative centre
	z: number,
	reach: number,
	counts: { detail: number, near: number, fine: number, far: number },
	want: { detail: boolean, near: boolean, fine: boolean, far: boolean },
	models: { detail: Model?, near: Model?, fine: Model?, far: Model? },
}

-- One prepared map: its Builds (map-relative), origin and asset kit. Open world S1 (UI/WorldPos.Near): every map near
-- the seam keeps its own set, so walking across a way keeps the buildings of the map left behind while near; with the
-- prototype off there is one set, the current map's, dropped when the map changes (as before).
type Set = {
	map: string,
	entries: { Entry },
	origin: Vector3,
	kit: KitAssets.Resolver?, -- W02: the asset kit of the map
	dropSlot: (slot: any, foot: Vector3) -> boolean,
	idle: boolean, -- no models and nothing queued (clearSet ran, tick has not shown it since)
}

type Job = { entry: Entry, level: Level, distance: number, set: Set }

local folder: Folder
local sets: { [string]: Set } = {}
local queue: { Job } = {}
local stats = { builds = 0, detail = 0, near = 0, fine = 0, far = 0, lastMs = 0, prepareMs = 0 }
local builtQuality: any = nil -- W29: the graphics level the current detail was built at

-- "World detail" (settings.decor), capped by the graphics level (W29: low quality builds at "low").
local function setting(): string
	return GraphicsLevel.detail(
		State.Get({ "account", "settings", "quality" }),
		State.Get({ "account", "settings", "decor" })
	)
end

-- W29: the filler trees and undergrowth (kit slots of the detail level) this graphics level leaves out.
local function dropSlotFor(origin: Vector3): (slot: any, foot: Vector3) -> boolean
	return function(slot: any, foot: Vector3): boolean
		local quality = State.Get({ "account", "settings", "quality" })
		return not GraphicsLevel.keepSlot(quality, slot.key, slot.lod, foot.X - origin.X, foot.Z - origin.Z)
	end
end

-- Generates a map's Builds once per visit (same list as the server) and counts their parts per level.
local function prepare(mapId: string)
	local generate = GENERATORS[mapId]
	if sets[mapId] or not generate then
		return
	end
	local probe = FrameProbe.start()
	local started = os.clock()
	local map = Maps.get(mapId)
	local origin = if map then Vector3.new(map.offset.x, map.offset.y, map.offset.z) else Vector3.zero
	local kit = KitAssets.resolver(mapId)
	local list: { Entry } = {}
	for _, build in generate() do
		local counts = { detail = 0, near = 0, fine = 0, far = 0 }
		for _, piece in build.bp.pieces do
			local lod = piece.lod
			if lod == "detail" or lod == "fine" or lod == "far" then
				counts[lod] += 1
			end
		end
		-- miasto R11: a kit slot on the client's levels with no detail piece of its own (a green, a guard post)
		local slots = 0
		for _, slot in build.bp.kits do
			if slot.lod == "near" then
				counts.near += 1
			end
			if slot.lod ~= "shell" then
				slots += 1
			end
		end
		if counts.detail + counts.fine + counts.far + #build.bp.lights + slots > 0 then
			table.insert(list, {
				build = build :: any,
				x = build.at.x,
				z = build.at.z,
				reach = TownGen.radius(build :: any),
				counts = counts,
				want = { detail = false, near = false, fine = false, far = false },
				models = {},
			})
		end
	end
	if mapId == "city" and kit then
		for _, spot in TownModels.statueSpots(origin) do
			table.insert(list, {
				make = spot.make,
				x = spot.x,
				z = spot.z,
				reach = 0,
				counts = { detail = 1, near = 0, fine = 0, far = 0 },
				want = { detail = false, near = false, fine = false, far = false },
				models = {},
			})
		end
	end
	sets[mapId] =
		{ map = mapId, entries = list, origin = origin, kit = kit, dropSlot = dropSlotFor(origin), idle = true }
	stats.prepareMs = (os.clock() - started) * 1000
	FrameProbe.stop("TownDetail.prepare", probe)
end

-- Open world: every open map's list and first terrain reads, once, under the join screen (see the top). Yields.
local warmed = false
local function warmOpenWorld()
	if warmed then
		return
	end
	warmed = true
	for _, id in WorldLayout.PROTO_OPEN do
		-- 2026-12-24: a frame's rest before each map (night test: "Script timeout" when all of them ran in one go)
		task.wait()
		prepare(id)
		local probe = FrameProbe.start()
		MapTerrain.height(id, 0, 0)
		FrameProbe.stop("TownDetail.warmTerrain", probe)
	end
end

local function drop(entry: Entry, level: Level)
	local model = entry.models[level]
	if model then
		model:Destroy()
		entry.models[level] = nil
		stats[level] -= entry.counts[level]
		if level == "detail" then
			stats.builds -= 1
		end
	end
end

-- Drops the models of one set; `release` also forgets its generated list. Open world S1: the open maps keep their
-- lists (no new generation hitch on every walk back across the seam; models only go).
local function clearSet(set: Set, release: boolean)
	set.idle = true
	for _, entry in set.entries do
		for _, level: Level in LEVELS do
			drop(entry, level)
		end
		entry.want = { detail = false, near = false, fine = false, far = false }
	end
	for i = #queue, 1, -1 do
		if queue[i].set == set then
			table.remove(queue, i)
		end
	end
	if release and not WorldLayout.isOpen(set.map) then
		sets[set.map] = nil
	end
end

local function clearAll(release: boolean)
	for _, set in sets do
		clearSet(set, release)
	end
	table.clear(queue)
	if release then
		table.clear(sets)
	end
end

local function focusPoint(): Vector3?
	local camera = Workspace.CurrentCamera
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if root then
		return root.Position
	end
	return if camera then camera.Focus.Position else nil
end

-- The maps whose detail should exist: the current one, then the open maps near the seam (UI/WorldPos.Near).
local function shownMaps(mapId: string): { string }
	local list = {}
	if GENERATORS[mapId] then
		table.insert(list, mapId)
	end
	for _, id in WorldPos.get().near do
		if id ~= mapId and GENERATORS[id] then
			table.insert(list, id)
		end
	end
	return list
end

-- Decides what should exist around the focus point; removes what left the radius, queues what entered.
local function tick()
	local mapId = State.Get({ "character", "location", "map" })
	local shown: { string } = if type(mapId) == "string" then shownMaps(mapId) else {}
	for id, set in sets do
		-- an open map's kept list out of sight: cleared once (nothing to drop until it is shown again)
		if not table.find(shown, id) and not set.idle then
			clearSet(set, true)
		end
	end
	if #shown == 0 then
		return
	end
	for _, id in shown do
		if not sets[id] then
			prepare(id) -- one generation per tick at most when several are missing
			break
		end
	end
	-- W29: a new graphics level changes which filler trees and undergrowth exist: build the detail again
	local quality = State.Get({ "account", "settings", "quality" })
	if quality ~= builtQuality then
		builtQuality = quality
		clearAll(false)
	end
	local focus = focusPoint()
	if not focus then
		return
	end
	local level = setting()
	local radius = {
		detail = (Config.TownDetailRadius :: any)[level] :: number,
		near = (Config.TownNearRadius :: any)[level] :: number,
		fine = (Config.TownFineRadius :: any)[level] :: number,
		far = Config.TownFarRadius,
	}
	table.clear(queue)
	for _, id in shown do
		local set = sets[id]
		if not set then
			continue
		end
		set.idle = false
		local fx, fz = focus.X - set.origin.X, focus.Z - set.origin.Z
		for _, entry in set.entries do
			local distance = math.sqrt((entry.x - fx) ^ 2 + (entry.z - fz) ^ 2) - entry.reach
			for _, lod: Level in LEVELS do
				local key: string = lod
				if entry.counts[lod] == 0 and lod ~= "detail" then
					continue
				end
				local r = radius[lod]
				local built = entry.models[lod] ~= nil
				local want = if built then distance <= r + Config.TownDetailHysteresis else distance < r
				if key == "far" then
					want = want and not entry.want.detail
				end
				entry.want[lod] = want
				if built and not want then
					-- a field's levels take turns: this one goes when the other stands (buildSome)
					local other: string? = if entry.counts.far == 0
						then nil
						elseif key == "far" then "detail"
						elseif key == "detail" then "far"
						else nil
					local waits = other ~= nil
						and (entry.models :: any)[other] == nil
						and (if other == "detail" then entry.want.detail else distance < radius.far)
					if not waits then
						drop(entry, lod)
					end
				elseif want and not built then
					table.insert(queue, { entry = entry, level = lod, distance = distance, set = set })
				end
			end
		end
	end
	table.sort(queue, function(a, b)
		return a.distance < b.distance
	end)
end

-- True while the join screen or a travel screen hides the world (ScreenController, WorldController).
local function covered(): boolean
	local player = Players.LocalPlayer
	return player:GetAttribute("VaelInTransit") == true or player:GetAttribute("VaelUiReady") ~= true
end

-- Builds queued levels, nearest first, up to the per-frame part and time budgets (always at least one Build).
local function buildSome()
	if #queue == 0 then
		return
	end
	local started = os.clock()
	local limit = if covered() then BUILD_SECONDS_COVERED else BUILD_SECONDS
	local budget = Config.TownDetailPartsPerFrame
	local spent = 0
	local done = 0
	local built = 0
	for _, job in queue do
		local entry, lod = job.entry, job.level
		done += 1
		if not entry.want[lod] or entry.models[lod] then
			continue
		end
		local cost = entry.counts[lod]
		if built > 0 and (spent + cost > budget or os.clock() - started > limit) then
			done -= 1
			break
		end
		local set = job.set
		local build, make = entry.build, entry.make
		local model: Model? = nil
		if build then
			local kit = if lod == "far" then nil else set.kit -- the plain look, whatever stands in the kit
			model =
				BlueprintBuild.build(build, set.origin, { [lod] = true } :: any, folder, nil, kit, set.dropSlot).model
		elseif make then
			model = make(folder)
		end
		-- miasto-plynnosc: a level with nothing to show (every slot left out at this graphics level) holds an empty
		-- model, or it would be built again on every tick
		entry.models[lod] = model or Instance.new("Model")
		stats[lod] += entry.counts[lod]
		if lod == "detail" then
			stats.builds += 1
		end
		if lod == "far" then
			drop(entry, "detail")
		elseif lod == "detail" then
			drop(entry, "far")
		end
		spent += cost
		built += 1
	end
	queue = table.move(queue, done + 1, #queue, 1, {})
	stats.lastMs = (os.clock() - started) * 1000
end

-- Buildings with detail, detail parts, fine parts, last build step (ms), generation time (ms) for /perf.
function TownDetailController.Stats(): (number, number, number, number, number)
	return stats.builds, stats.detail + stats.near + stats.far, stats.fine, stats.lastMs, stats.prepareMs
end

function TownDetailController.Init()
	folder = Instance.new("Folder")
	folder.Name = "Vaelthorn_TownDetail"
	folder.Parent = Workspace
end

function TownDetailController.Start()
	-- Generate the list under the loading screen when travelling to a map with generated Builds.
	-- Open world: then every open map's list (warmOpenWorld, once).
	Net.On("MapTransition", function(mapId: string?)
		if mapId and (GENERATORS[mapId] or not warmed) then
			-- 2026-12-24: the join screen stays until the lists stand (ScreenController reads it): each one is a frame of
			-- up to a few seconds, which froze the game right after the screen went when the server was the quicker one
			local first = not warmed
			if first then
				Players.LocalPlayer:SetAttribute("VaelWarming", true)
			end
			task.defer(function()
				if GENERATORS[mapId] then
					for id, set in sets do
						if id ~= mapId then
							clearSet(set, true)
						end
					end
					prepare(mapId)
				end
				local ok, err = pcall(function()
					warmOpenWorld()
				end)
				if not ok then
					warn(`[TownDetailController] {err}`)
				end
				if first then
					Players.LocalPlayer:SetAttribute("VaelWarming", nil)
				end
			end)
		end
	end)
	-- W02: /kit switched the asset kit: rebuild the detail with (or without) its models
	Workspace:GetAttributeChangedSignal("Kit"):Connect(function()
		KitAssets.Reset()
		clearAll(true)
	end)

	local accumulator = TICK
	RunService.Heartbeat:Connect(function(dt: number)
		accumulator += dt
		if accumulator >= TICK then
			accumulator = 0
			local probe = FrameProbe.start()
			local ok, err = pcall(function()
				tick()
			end)
			if not ok then
				warn(`[TownDetailController] {err}`)
			end
			FrameProbe.stop("TownDetail.tick", probe)
		end
		local probe = FrameProbe.start()
		local ok, err = pcall(function()
			buildSome()
		end)
		FrameProbe.stop("TownDetail.build", probe)
		if not ok then
			warn(`[TownDetailController] {err}`)
			table.clear(queue)
		end
	end)
end

return TownDetailController
