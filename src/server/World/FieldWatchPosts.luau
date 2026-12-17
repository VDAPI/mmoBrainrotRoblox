--!strict
-- The field watch's towers (Data/FieldWatch; docs/zespol/swiat/PLAN.md §14 "Straż pól") until the Blender watchtower
-- (`world_field_tower_01`: gate, viewpoint and the teleport stone) is imported and placed by World/WorldModelWriter as
-- a Data/WorldModels entry: a small timber placeholder per site (four posts, a platform, a pitched roof, a lantern at the
-- gate lit at night through TownFxController "lamp", the Map Stone's place marked by a grey standing stone). A site
-- whose model stands (imported and placed by Data/WorldModels) gets nothing here; any error leaves the site bare
-- without a word.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local BlueprintBuild = require(Shared.Util.BlueprintBuild)
local FieldWatch = require(Shared.Logic.FieldWatch)
local MapTerrain = require(Shared.Logic.MapTerrain)
local TownModels = require(Shared.Util.TownModels)
local WorldModels = require(Shared.Logic.WorldModels)

local FieldWatchPosts = {}

FieldWatchPosts.FOLDER = "FieldWatchPosts"

local WOOD = Color3.fromHex("#6B4E34")
local DARK = Color3.fromHex("#4A3626")
local ROOF = Color3.fromHex("#5A3E2A")
local STONE = Color3.fromHex("#8A8680")
local GLOW = Color3.fromHex("#FFC873")

local HALF = 4 -- half side of the tower's square (studs)
local DECK = 14 -- the platform's height over the foot

-- The ground under a world point: the terrain's top, else the map's plan height.
local function groundAt(mapId: string, x: number, z: number): number
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { Workspace.Terrain }
	params.IgnoreWater = true
	local hit = Workspace:Raycast(Vector3.new(x, 400, z), Vector3.new(0, -800, 0), params)
	if hit then
		return hit.Position.Y
	end
	local mx, mz = FieldWatch.toMap(mapId, x, z)
	return MapTerrain.height(mapId, mx, mz) or 0
end

local function part(
	parent: Instance,
	name: string,
	size: Vector3,
	cf: CFrame,
	color: Color3,
	material: Enum.Material
): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = material
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.CastShadow = size.Magnitude > 6
	p.CanTouch = false
	p.Parent = parent
	return p
end

local function placeholder(site: FieldWatch.Site, parent: Instance): Model
	local tower = site.tower
	local base = groundAt(site.map, tower.x, tower.z)
	-- the lowest corner keeps the posts in the ground on a slope
	for _, c in { { -HALF, -HALF }, { HALF, -HALF }, { -HALF, HALF }, { HALF, HALF } } do
		base = math.min(base, groundAt(site.map, tower.x + c[1], tower.z + c[2]))
	end
	local frame = CFrame.new(tower.x, base, tower.z) * CFrame.Angles(0, math.rad(tower.rot), 0)
	local model = Instance.new("Model")
	model.Name = `FieldWatch_{site.id}`
	model:SetAttribute("FieldWatch", site.id)
	for _, c in { { -1, -1 }, { 1, -1 }, { -1, 1 }, { 1, 1 } } do
		part(
			model,
			"Post",
			Vector3.new(1.2, DECK + 7, 1.2),
			frame * CFrame.new(c[1] * HALF, (DECK + 7) / 2 - 1, c[2] * HALF),
			WOOD,
			Enum.Material.Wood
		)
	end
	part(
		model,
		"Deck",
		Vector3.new(HALF * 2 + 2, 0.8, HALF * 2 + 2),
		frame * CFrame.new(0, DECK, 0),
		DARK,
		Enum.Material.WoodPlanks
	)
	for _, side in { { 0, -1, 0 }, { 0, 1, 0 }, { -1, 0, 90 }, { 1, 0, 90 } } do
		part(
			model,
			"Rail",
			Vector3.new(HALF * 2 + 2, 2.2, 0.4),
			frame
				* CFrame.new(side[1] * (HALF + 0.8), DECK + 1.5, side[2] * (HALF + 0.8))
				* CFrame.Angles(0, math.rad(side[3]), 0),
			WOOD,
			Enum.Material.WoodPlanks
		)
	end
	for _, side in { -1, 1 } do
		local roof = part(
			model,
			"Roof",
			Vector3.new(HALF * 2 + 3, 0.5, HALF + 2.6),
			frame
				* CFrame.new(0, DECK + 7.2, side * (HALF + 2.6) / 2 * 0.86)
				* CFrame.Angles(math.rad(-side * 32), 0, 0),
			ROOF,
			Enum.Material.WoodPlanks
		)
		roof.CanCollide = false
	end
	-- the ladder on the gate's side (the front looks along -Z of the frame)
	local ladder = part(
		model,
		"Ladder",
		Vector3.new(2.4, DECK, 0.3),
		frame * CFrame.new(0, DECK / 2, -HALF - 0.3),
		DARK,
		Enum.Material.Wood
	)
	ladder.CanCollide = false
	-- the lantern by the gate: glass lit at night (TownFxController "lamp"), its light through the light budget
	local glass = part(
		model,
		"Lamp",
		Vector3.new(0.8, 1.1, 0.8),
		frame * CFrame.new(HALF + 0.9, 7, -HALF),
		GLOW,
		Enum.Material.Neon
	)
	glass.CanCollide = false
	glass.CanQuery = false
	glass:SetAttribute("Fx", "lamp")
	local holder = part(model, "Light", Vector3.new(0.2, 0.2, 0.2), glass.CFrame, GLOW, Enum.Material.SmoothPlastic)
	holder.Transparency = 1
	holder.CanCollide = false
	holder.CanQuery = false
	holder:SetAttribute("Fx", "lamp")
	local light = Instance.new("PointLight")
	light.Color = GLOW
	light.Range = 18
	light.Brightness = 1.4
	light.Shadows = false
	light.Enabled = false
	light.Parent = holder
	CollectionService:AddTag(glass, BlueprintBuild.FX_TAG)
	CollectionService:AddTag(holder, BlueprintBuild.FX_TAG)
	-- the Map Stone's place: a standing stone where the stone puts players
	local stone = site.stone
	if stone then
		local y = groundAt(site.map, stone.x, stone.z)
		local look = CFrame.lookAt(Vector3.new(stone.x, y, stone.z), Vector3.new(stone.lookX, y, stone.lookZ))
		part(model, "Waystone", Vector3.new(1.6, 4.2, 1.1), look * CFrame.new(2.5, 1.6, 0), STONE, Enum.Material.Slate)
	end
	model.Parent = parent
	return model
end

-- Whether World/WorldModelWriter stands the site's Blender tower: the model imported and a Data/WorldModels placement
-- for this site (R06: `fieldWatch` = the site's id).
local function standsReal(site: FieldWatch.Site): boolean
	if not TownModels.present(site.model) then
		return false
	end
	for _, entry in WorldModels.fieldWatch(site.id) do
		if entry.placement.model == site.model then
			return true
		end
	end
	return false
end

-- Builds the placeholder of every site whose Blender tower is not imported (Workspace.World.FieldWatchPosts, rebuilt
-- from scratch). Returns how many stand.
function FieldWatchPosts.build(root: Instance): number
	local old = root:FindFirstChild(FieldWatchPosts.FOLDER)
	if old then
		old:Destroy()
	end
	local folder = Instance.new("Folder")
	folder.Name = FieldWatchPosts.FOLDER
	folder.Parent = root
	local count = 0
	for _, site in FieldWatch.SITES do
		local ok0, real = pcall(standsReal, site)
		if ok0 and real then
			continue
		end
		local ok = pcall(placeholder, site, folder)
		if ok then
			count += 1
		end
	end
	return count
end

return FieldWatchPosts
