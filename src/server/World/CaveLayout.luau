--!strict
-- Layout steps of a cave or boss chamber on the cave engine (S48; Data/CaveShapes + Logic/CaveTerrain + the dressing
-- of Logic/CaveDress through Logic/WorldGen), shared by World/Layouts/CaveTemplate (every cave), the boss caves'
-- layouts and World/Layouts/DungeonArena:
--   * terrain (World/CaveTerrainWriter) instead of the old rock block, carved rooms and painted floor,
--   * ctx.height = the floor (props, nodes, portals and signs stand on it), ctx.rayFrom over it,
--   * the "shell" level of every dressing Build in <Cave>/<tag> folders, the dressing's ore veins (Build.node),
--   * jaskinie-R01: the cave's Blender models in Cave/models (Util/CaveModels), when their packs are in the place,
--   * the sketch: the floor outline (rectangles `floor`) and the dressing's shapes,
--   * World/BuildStats[<id>] and "[Cave:<id>] shell: … builds, … parts" / "parts=… ms=…",
--   * S102: the cave's quest anchors (Data/Areas/Caves `questAnchors`, cave-relative, on the floor).
-- Portals, the exit, signs, zones and respawn points stay with the caller.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Build = require(script.Parent.Build)
local BuildClock = require(script.Parent.BuildClock)
local BuildStats = require(script.Parent.BuildStats)
local CaveTerrainWriter = require(script.Parent.CaveTerrainWriter)

local Shared = ReplicatedStorage.Shared
local BlueprintBuild = require(Shared.Util.BlueprintBuild)
local Areas = require(Shared.Data.Areas)
local Caves = require(Shared.Data.Areas.Caves)
local CaveModels = require(Shared.Util.CaveModels)
local CavePlan = require(Shared.Logic.CavePlan)
local CaveRooms = require(Shared.Logic.CaveRooms)
local CaveTerrain = require(Shared.Logic.CaveTerrain)
local KitAssets = require(Shared.Util.KitAssets)
local Log = require(Shared.Util.Log)
local WorldGen = require(Shared.Logic.WorldGen)

local CaveLayout = {}

local CollectionService = game:GetService("CollectionService")

-- Audit "Jaskinie" P4 (owner 2026-12-15): the rope back in the deepest room (Logic/CaveRooms.shortcut): a knotted rope
-- from the floor into the dark of the ceiling with a coil at its foot and a small warm light. Tag "CaveShortcut"
-- (attribute Cave): the client puts its prompt on it, TravelService.useCaveShortcut checks the distance.
local ROPE = Color3.fromHex("#5E4830")
local function shortcutRope(ctx: Build.Context, cave: Areas.Cave)
	local spot = CaveRooms.shortcut(cave)
	if not spot then
		return
	end
	local model = Instance.new("Model")
	model.Name = "CaveShortcut"
	local floor = Build.ground(ctx, spot.x, spot.z)
	local function part(name: string, size: Vector3, cframe: CFrame, shape: Enum.PartType?): Part
		local p = Instance.new("Part")
		p.Name = name
		p.Anchored = true
		p.CanCollide = false
		p.CanTouch = false
		p.CastShadow = false
		p.Material = Enum.Material.Fabric
		p.Color = ROPE
		p.Shape = shape or Enum.PartType.Block
		p.Size = size
		p.CFrame = cframe
		p.Parent = model
		ctx.parts += 1
		return p
	end
	-- 2026-12-24: a slack rope with a knot every few studs (one straight rod read as a bare stick; so did a sway under half a stud)
	-- (up into the ceiling: at 40 studs its end hung in the air of the higher rooms)
	local cavern = CaveTerrain.get(cave.id)
	local column = cavern and cavern.column(spot.x, spot.z)
	local height = if column and column.open then column.ceiling - column.floor + 3 else 40
	local pieces = math.clamp(math.round(height / 3.5), 6, 18)
	local function bend(k: number): Vector3
		local y = height * k / pieces
		return floor + Vector3.new(math.sin(k * 0.55) * 1.5, y, (math.cos(k * 0.4) - 1) * 0.8)
	end
	local rope: Part? = nil
	for k = 1, pieces do
		local a, b = bend(k - 1), bend(k)
		local piece = part(
			"Rope",
			Vector3.new((b - a).Magnitude + 0.1, 0.45, 0.45),
			CFrame.lookAt((a + b) / 2, b) * CFrame.Angles(0, math.rad(90), 0),
			Enum.PartType.Cylinder
		)
		piece.CanQuery = true
		part("Knot", Vector3.new(0.9, 0.9, 0.9), CFrame.new(b), Enum.PartType.Ball)
		rope = rope or piece
	end
	part(
		"Coil",
		Vector3.new(0.6, 3, 3),
		CFrame.new(floor + Vector3.new(0, 0.3, 0)) * CFrame.Angles(0, 0, math.rad(90)),
		Enum.PartType.Cylinder
	)
	local light = Instance.new("PointLight")
	light.Color = Color3.fromHex("#FFC98A")
	light.Range = 10
	light.Brightness = 0.8
	light.Parent = rope
	model.PrimaryPart = rope
	model:SetAttribute("Cave", cave.id)
	CollectionService:AddTag(model, "CaveShortcut")
	model.Parent = ctx.folder
end

-- Whether a map builds on the cave engine.
function CaveLayout.has(mapId: string): boolean
	return CaveTerrain.has(mapId)
end

function CaveLayout.build(ctx: Build.Context)
	local started = BuildClock.now()
	local mapId = ctx.map.id
	local log = Log.new(`Cave:{mapId}`)
	local T = assert(CaveTerrain.get(mapId), `no cave shape for {mapId}`)
	local pace = ctx.pace or function() end

	local blocks, terrainSeconds, writing = CaveTerrainWriter.write(mapId, ctx.origin, { pace = ctx.pace })
	ctx.height = function(x: number, z: number): number
		return T.floor(x, z) or 0
	end
	ctx.wet = function(x: number, z: number): boolean
		return T.liquid(x, z) ~= nil
	end
	ctx.rayFrom = 6
	pace()

	-- Shells of the dressing, grouped by tag.
	local t0 = BuildClock.now()
	local root = Instance.new("Folder")
	root.Name = "Cave"
	root.Parent = ctx.folder
	local folders: { [string]: Folder } = {}
	local shell, lights, count = 0, 0, 0
	local gen = WorldGen.get(mapId)
	local kit = KitAssets.resolver(mapId) -- W21: asset kit models (the throne, the mushrooms)
	if gen then
		-- jaskinie-R01: without the Builds the cave's Blender models stand for (as on the client)
		for _, build in CaveModels.skip(mapId, gen.all()) do
			local folder = folders[build.tag]
			if not folder then
				local created = Instance.new("Folder")
				created.Name = build.tag
				created.Parent = root
				folders[build.tag] = created
				folder = created
			end
			local result = BlueprintBuild.build(build :: any, ctx.origin, { shell = true }, folder :: Folder, nil, kit)
			shell += result.parts
			lights += #build.bp.lights
			count += 1
			pace()
		end
		for _, node in gen.nodes() do
			Build.node(ctx, node.kind, node.x, node.z)
		end
		for _, shape in gen.sketch() do
			table.insert(ctx.sketch.shapes, shape :: any)
		end
	end
	if CaveModels.on(mapId) then
		local models = Instance.new("Folder")
		models.Name = "models"
		models.Parent = root
		shell += CaveModels.place(mapId, ctx.origin, models, false, pace)
	end
	-- S102: quest anchors of the cave (story objectives of S104-S105), on the floor like the nodes
	local cave = Caves.get(mapId)
	local anchors: { Areas.QuestAnchor } = if cave then CavePlan.anchors(cave) else {} -- S134h: scaled
	for _, a in anchors do
		Build.questAnchor(ctx, a.id, a.x, a.z, a.y)
	end
	if cave then
		shortcutRope(ctx, cave)
	end
	ctx.parts += shell
	local shellSeconds = BuildClock.now() - t0
	log:info("shell: %d builds, %d parts in %.2f s", count, shell, shellSeconds)

	-- The floor outline on the map sketch (under the dressing's shapes).
	for i, rect in T.outline(8) do
		table.insert(
			ctx.sketch.shapes,
			i,
			{ t = "rect", x = rect.x, z = rect.z, w = rect.w, h = rect.d, c = "floor" } :: any
		)
	end

	local stats = BuildStats[mapId] or {} :: any
	stats.parts = ctx.parts
	stats.terrainMs = terrainSeconds * 1000
	stats.writeMs = writing * 1000
	stats.blocks = blocks
	stats.shellMs = shellSeconds * 1000
	stats.builds = count
	stats.nodes = if gen then #gen.nodes() else 0
	stats.lights = lights
	stats.ms = (BuildClock.now() - started) * 1000
	BuildStats[mapId] = stats
	log:info("parts=%d ms=%d (terrain %d ms, shell %d ms)", ctx.parts, stats.ms, stats.terrainMs, stats.shellMs)
end

return CaveLayout
