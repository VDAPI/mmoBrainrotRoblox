--!strict
-- alchemia: kociol (2026-12-15): the Cauldron of Experiments in the world. A Part or Model named AlchemyCauldron in the
-- Workspace (the city's own model, once the apothecary has it) is used as it is; without one a stand-in is built from
-- parts at Data/Experiments.CAULDRON: a black iron pot on three legs over a ring of stones and logs, its liquid a flat
-- disc at the rim. miasto R22 (art/zespol/miasto/gospodarstwo v3): with the model city_alchemy_cauldron_01 imported the
-- alchemists' cauldron stands there instead (its shape: Logic/CauldronShape). Either way the cauldron gets the tag Cauldron.TAG and an invisible anchor part `CauldronFx` at the
-- liquid's middle, where the clients draw the bubbles, the fire, the coloured smoke and the flash of a discovery
-- (Controllers/CauldronController) from the attributes ExperimentService writes on the anchor.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local CauldronShape = require(ReplicatedStorage.Shared.Logic.CauldronShape)
local KitAssets = require(ReplicatedStorage.Shared.Util.KitAssets)

local Cauldron = {}

Cauldron.TAG = "AlchemyCauldron"
Cauldron.ANCHOR = "CauldronFx"
Cauldron.OWN_NAME = "AlchemyCauldron"

local IRON = Color3.fromRGB(38, 36, 40)
local IRON_RIM = Color3.fromRGB(58, 54, 56)
local STONE = Color3.fromRGB(92, 88, 84)
local WOOD = Color3.fromRGB(74, 52, 34)
local LIQUID = Color3.fromRGB(46, 96, 70)

local function part(parent: Instance, name: string, shape: Enum.PartType, size: Vector3, cframe: CFrame): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Shape = shape
	p.Size = size
	p.CFrame = cframe
	p.Anchored = true
	p.CanCollide = false
	p.CanTouch = false
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

-- Upright cylinder (Roblox cylinders lie along X).
local function upright(at: CFrame): CFrame
	return at * CFrame.Angles(0, 0, math.rad(90))
end

-- The city's model (nil before its import): the drawn meshes collide with nothing, unseen smooth pieces do.
local function cityModel(base: CFrame): Model?
	local template, height = KitAssets.model(CauldronShape.MODEL)
	if not template or height <= 0 then
		return nil
	end
	local model = template:Clone()
	model.Name = "AlchemyCauldronPrefab"
	model:ScaleTo(CauldronShape.HEIGHT / height)
	local p = CauldronShape.PIVOT
	-- the kit's half turn: the art's front is the model's local -Z
	model:PivotTo(base * CFrame.new(p[1], p[2], p[3]) * CFrame.Angles(0, math.pi, 0))
	for _, d in model:GetDescendants() do
		if
			d:IsA("BasePart")
			and string.sub(KitAssets.meshName(d), 1, #CauldronShape.LIQUID) == CauldronShape.LIQUID
		then
			d.Name = "Liquid" -- Cauldron.prepare anchors the effects to it, the clients colour it
		end
	end
	for _, c in CauldronShape.SOLIDS do
		local at = base * CFrame.new(c.x, c.y + c.h / 2, c.z) * CFrame.Angles(0, math.rad(c.rot), 0)
		local body = if c.r
			then part(model, "Barrier", Enum.PartType.Cylinder, Vector3.new(c.h, c.r * 2, c.r * 2), upright(at))
			else part(model, "Barrier", Enum.PartType.Block, Vector3.new(c.w or 1, c.h, c.d or 1), at)
		body.Transparency = 1
		body.CastShadow = false
		body.CanCollide = true
	end
	model:SetAttribute("FireDrop", CauldronShape.FIRE_DROP)
	return model
end

-- The stand-in model with its base centre on `floor` (a world point), turned by `facing` degrees.
function Cauldron.build(floor: Vector3, facing: number): Model
	local base = CFrame.new(floor) * CFrame.Angles(0, math.rad(facing), 0)
	local city = cityModel(base)
	if city then
		return city
	end
	local model = Instance.new("Model")
	model.Name = "AlchemyCauldronPrefab"
	-- the fire pit: a ring of stones, crossed logs
	for i = 0, 9 do
		local angle = i / 10 * math.pi * 2
		local stone = part(
			model,
			"Stone",
			Enum.PartType.Ball,
			Vector3.new(1.3, 1.3, 1.3),
			base * CFrame.new(math.cos(angle) * 3.6, 0.35, math.sin(angle) * 3.6)
		)
		stone.Color = STONE
		stone.Material = Enum.Material.Slate
		stone.CanCollide = true
	end
	for i = 0, 2 do
		local log = part(
			model,
			"Log",
			Enum.PartType.Cylinder,
			Vector3.new(4.2, 0.7, 0.7),
			base * CFrame.Angles(0, i / 3 * math.pi, 0) * CFrame.new(0, 0.45, 0)
		)
		log.Color = WOOD
		log.Material = Enum.Material.Wood
	end
	-- three legs and the pot
	for i = 0, 2 do
		local angle = i / 3 * math.pi * 2 + math.pi / 6
		local leg = part(
			model,
			"Leg",
			Enum.PartType.Cylinder,
			Vector3.new(2.4, 0.5, 0.5),
			upright(base * CFrame.new(math.cos(angle) * 1.9, 1.2, math.sin(angle) * 1.9))
		)
		leg.Color = IRON
		leg.Material = Enum.Material.Metal
	end
	local pot = part(model, "Pot", Enum.PartType.Ball, Vector3.new(5.4, 5.4, 5.4), base * CFrame.new(0, 3.4, 0))
	pot.Color = IRON
	pot.Material = Enum.Material.Metal
	pot.CanCollide = true
	local wall =
		part(model, "Wall", Enum.PartType.Cylinder, Vector3.new(2.6, 5.4, 5.4), upright(base * CFrame.new(0, 4.6, 0)))
	wall.Color = IRON
	wall.Material = Enum.Material.Metal
	wall.CanCollide = true
	local rim =
		part(model, "Rim", Enum.PartType.Cylinder, Vector3.new(0.4, 5.9, 5.9), upright(base * CFrame.new(0, 6, 0)))
	rim.Color = IRON_RIM
	rim.Material = Enum.Material.Metal
	local liquid = part(
		model,
		"Liquid",
		Enum.PartType.Cylinder,
		Vector3.new(0.2, 4.9, 4.9),
		upright(base * CFrame.new(0, 6.25, 0))
	)
	liquid.Color = LIQUID
	liquid.Material = Enum.Material.Neon
	liquid.Transparency = 0.15
	-- two handles
	for _, side in { -1, 1 } do
		local handle =
			part(model, "Handle", Enum.PartType.Block, Vector3.new(0.35, 1.2, 1.1), base * CFrame.new(side * 3, 5.4, 0))
		handle.Color = IRON_RIM
		handle.Material = Enum.Material.Metal
	end
	model.PrimaryPart = pot
	-- how far under the liquid the fire burns (the clients light it there; a model of the owner has none)
	model:SetAttribute("FireDrop", 5.7)
	return model
end

-- The owner's cauldron in the Workspace, if there is one.
function Cauldron.findOwn(): Instance?
	local found = Workspace:FindFirstChild(Cauldron.OWN_NAME, true)
	if found and (found:IsA("Model") or found:IsA("BasePart")) then
		return found
	end
	return nil
end

-- The top middle of a Part or Model (where the liquid is).
local function topOf(target: Instance): Vector3
	if target:IsA("BasePart") then
		return (target.CFrame * CFrame.new(0, target.Size.Y / 2, 0)).Position
	end
	local cf, size = (target :: Model):GetBoundingBox()
	return Vector3.new(cf.Position.X, cf.Position.Y + size.Y / 2, cf.Position.Z)
end

-- Tags the cauldron and adds its effect anchor (once). Returns the anchor.
function Cauldron.prepare(target: Instance): BasePart
	CollectionService:AddTag(target, Cauldron.TAG)
	local existing = target:FindFirstChild(Cauldron.ANCHOR)
	if existing and existing:IsA("BasePart") then
		return existing
	end
	local liquid = target:FindFirstChild("Liquid", true)
	local at = if liquid and liquid:IsA("BasePart") then liquid.Position else topOf(target) - Vector3.new(0, 0.4, 0)
	local anchor = Instance.new("Part")
	anchor.Name = Cauldron.ANCHOR
	anchor.Size = Vector3.new(0.4, 0.4, 0.4)
	anchor.Transparency = 1
	anchor.Anchored = true
	anchor.CanCollide = false
	anchor.CanQuery = false
	anchor.CanTouch = false
	anchor.CFrame = CFrame.new(at)
	anchor.Parent = target
	return anchor
end

return Cauldron
