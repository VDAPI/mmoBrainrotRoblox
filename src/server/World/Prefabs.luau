--!strict
-- Placeholder props built from Parts (S08). Every prefab takes the build context and a map-relative
-- position on the ground and returns a Model, so real assets can replace them one by one later
-- (buildMode = "asset"). Decorations are anchored, not queryable and small ones cast no shadow.

local CollectionService = game:GetService("CollectionService")
local Workspace = game:GetService("Workspace")

local Areas = require(game:GetService("ReplicatedStorage").Shared.Data.Areas)
<<<<<<< HEAD
local BossGates = require(game:GetService("ReplicatedStorage").Shared.Data.BossGates)
=======
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
local ArchFit = require(game:GetService("ReplicatedStorage").Shared.Logic.ArchFit)
local BlueprintBuild = require(game:GetService("ReplicatedStorage").Shared.Util.BlueprintBuild)
local CaveMouth = require(game:GetService("ReplicatedStorage").Shared.Data.CaveMouth)
local CaveTunnel = require(game:GetService("ReplicatedStorage").Shared.Logic.CaveTunnel)
local Portals = require(game:GetService("ReplicatedStorage").Shared.Data.Portals)
local SignSpots = require(game:GetService("ReplicatedStorage").Shared.Logic.SignSpots)
local VfxTextures = require(game:GetService("ReplicatedStorage").Shared.Data.VfxTextures)
local Build = require(script.Parent.Build)
local KitAssets = require(game:GetService("ReplicatedStorage").Shared.Util.KitAssets)

local Prefabs = {}

type Context = Build.Context

local function hex(value: string): Color3
	return Color3.fromHex(value)
end

-- Creates an anchored part in `model`. `props` may set any Part property.
local function part(ctx: Context, model: Instance, props: { [string]: any }): Part
	local p = Instance.new("Part")
	p.Anchored = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.CanQuery = false
	p.CanTouch = false -- S20: decorations never fire touch events
	for key, value in props do
		(p :: any)[key] = value
	end
	if p.Size.Magnitude < 6 then
		p.CastShadow = false
	end
	p.Parent = model
	ctx.parts += 1
	return p
end

local function wedge(ctx: Context, model: Instance, props: { [string]: any }): WedgePart
	local p = Instance.new("WedgePart")
	p.Anchored = true
	p.CanQuery = false
	for key, value in props do
		(p :: any)[key] = value
	end
	p.Parent = model
	ctx.parts += 1
	return p
end

local function newModel(ctx: Context, name: string, parent: Instance?): Model
	local model = Instance.new("Model")
	model.Name = name
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	model.Parent = parent or ctx.decor
	return model
end

local function light(parentPart: BasePart, color: string, range: number, brightness: number)
	local l = Instance.new("PointLight")
	l.Color = hex(color)
	l.Range = range
	l.Brightness = brightness
	l.Shadows = false
	l.Parent = parentPart
end

-- Base CFrame on the ground at x/z, rotated by `rot` degrees.
local function baseAt(ctx: Context, x: number, z: number, rot: number?): CFrame
	return CFrame.new(Build.ground(ctx, x, z)) * CFrame.Angles(0, math.rad(rot or 0), 0)
end

-- Nature -----------------------------------------------------------------------------------------

export type TreeKind = "oak" | "pine" | "birch" | "dead" | "dark" | "willow"

function Prefabs.tree(ctx: Context, x: number, z: number, kind: TreeKind?, scale: number?): Model
	local k = kind or "oak"
	local s = (scale or 1) * ctx.rng:float(0.8, 1.25)
	local base = baseAt(ctx, x, z, ctx.rng:float(0, 360))
	local model = newModel(ctx, `Tree_{k}`)
	table.insert(ctx.trees, { x, z })
	local trunkColor = if k == "birch" then "#D8D2C2" elseif k == "dead" or k == "dark" then "#3A3028" else "#5A4632"
	local height = (if k == "pine" then 14 elseif k == "dead" then 12 else 10) * s
	part(ctx, model, {
		Name = "Trunk",
		Size = Vector3.new(1.8 * s, height, 1.8 * s),
		CFrame = base * CFrame.new(0, height / 2, 0),
		Color = hex(trunkColor),
		Material = Enum.Material.Wood,
		CanQuery = true,
	})
	if k == "pine" then
		for i = 0, 2 do
			local w = (10 - i * 2.8) * s
			part(ctx, model, {
				Name = "Needles",
				Shape = Enum.PartType.Ball,
				Size = Vector3.new(w, w * 0.8, w),
				CFrame = base * CFrame.new(0, height * (0.45 + i * 0.22), 0),
				Color = hex("#2F4F2A"),
				Material = Enum.Material.Grass,
			})
		end
	elseif k == "dead" then
		for i = 1, 3 do
			part(ctx, model, {
				Name = "Branch",
				Size = Vector3.new(0.7 * s, 5 * s, 0.7 * s),
				CFrame = base * CFrame.new(0, height * (0.55 + i * 0.12), 0) * CFrame.Angles(0, i * 2.1, math.rad(50)),
				Color = hex("#3A3028"),
				Material = Enum.Material.Wood,
			})
		end
	else
		local crown = if k == "birch"
			then "#8FAF4A"
			elseif k == "dark" then "#26331F"
			elseif k == "willow" then "#5F7D3A"
			else "#3F6B2E"
		local size = (if k == "dark" then 15 else 12) * s
		part(ctx, model, {
			Name = "Crown",
			Shape = Enum.PartType.Ball,
			Size = Vector3.new(size, size * 0.85, size),
			CFrame = base * CFrame.new(0, height + size * 0.25, 0),
			Color = hex(crown),
			Material = Enum.Material.Grass,
		})
		part(ctx, model, {
			Name = "Crown2",
			Shape = Enum.PartType.Ball,
			Size = Vector3.new(size * 0.7, size * 0.6, size * 0.7),
			CFrame = base * CFrame.new(size * 0.3, height + size * 0.05, size * 0.15),
			Color = hex(crown),
			Material = Enum.Material.Grass,
		})
	end
	return model
end

-- W31 (Studio: a decor stone sat on a painted portal's pillar): how far a rock of `scale` reaches from its point
-- (stones up to 7 x 6 studs x 1.4, two of them 2.5 apart), and whether that reaches a portal's arch on this map
-- (Data/Portals.ARCH.model, its real footprint, as a circle round the portal); such rocks are not built.
local function rockReach(scale: number): number
	return scale * 1.4 * (5 + 4.7)
end

local function rockNearPortal(ctx: Context, x: number, z: number, scale: number): boolean
	local m = Portals.ARCH.model
	local keep = math.sqrt((m.w / 2) ^ 2 + (m.d / 2) ^ 2) + rockReach(scale)
	for _, p in Portals.onMap(ctx.map.id) do
		if (x - p.x) ^ 2 + (z - p.z) ^ 2 < keep * keep then
			return true
		end
	end
	return false
end

function Prefabs.rock(ctx: Context, x: number, z: number, scale: number?, color: string?): Model
	local s = (scale or 1) * ctx.rng:float(0.7, 1.4)
	local base = baseAt(ctx, x, z, ctx.rng:float(0, 360))
	local model = newModel(ctx, "Rock")
	if rockNearPortal(ctx, x, z, scale or 1) then
		model.Parent = nil
		return model
	end
	for i = 1, ctx.rng:int(1, 3) do
		local size = Vector3.new(ctx.rng:float(3, 7), ctx.rng:float(2, 5), ctx.rng:float(3, 6)) * s
		part(ctx, model, {
			Name = "Stone",
			Size = size,
			CFrame = base
				* CFrame.new((i - 1) * 2.5 * s, size.Y * 0.35, (i % 2) * 2 * s)
				* CFrame.Angles(ctx.rng:float(-0.3, 0.3), ctx.rng:float(0, 6), ctx.rng:float(-0.3, 0.3)),
			Color = hex(color or "#6B6660"),
			Material = Enum.Material.Slate,
			CanQuery = true,
		})
	end
	return model
end

function Prefabs.bush(ctx: Context, x: number, z: number, color: string?): Model
	local base = baseAt(ctx, x, z)
	local model = newModel(ctx, "Bush")
	local s = ctx.rng:float(0.7, 1.3)
	part(ctx, model, {
		Name = "Leaves",
		Shape = Enum.PartType.Ball,
		Size = Vector3.new(4, 3, 4) * s,
		CFrame = base * CFrame.new(0, 1 * s, 0),
		Color = hex(color or "#4A7A35"),
		Material = Enum.Material.Grass,
		CanCollide = false,
	})
	return model
end

-- Buildings --------------------------------------------------------------------------------------

export type HouseOptions = {
	w: number?,
	d: number?,
	h: number?,
	wall: string?,
	roof: string?,
	rot: number?,
	name: string?,
}

function Prefabs.tower(ctx: Context, x: number, z: number, radius: number?, height: number?, color: string?): Model
	local r, h = radius or 6, height or 28
	local base = baseAt(ctx, x, z)
	local model = newModel(ctx, "Tower", ctx.folder)
	part(ctx, model, {
		Name = "Body",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(h, r * 2, r * 2),
		CFrame = base * CFrame.new(0, h / 2, 0) * CFrame.Angles(0, 0, math.rad(90)),
		Color = hex(color or "#8A8278"),
		Material = Enum.Material.Cobblestone,
		CanQuery = true,
	})
	part(ctx, model, {
		Name = "Top",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(3, r * 2 + 3, r * 2 + 3),
		CFrame = base * CFrame.new(0, h + 1.5, 0) * CFrame.Angles(0, 0, math.rad(90)),
		Color = hex("#6E675C"),
		Material = Enum.Material.Cobblestone,
	})
	Build.rect(ctx, x, z, r * 2, r * 2, "building")
	return model
end

function Prefabs.tent(ctx: Context, x: number, z: number, color: string?, rot: number?): Model
	local base = baseAt(ctx, x, z, rot or ctx.rng:float(0, 360))
	local model = newModel(ctx, "Tent", ctx.folder)
	for _, side in { -1, 1 } do
		wedge(ctx, model, {
			Name = "Cloth",
			Size = Vector3.new(10, 7, 5),
			CFrame = base * CFrame.new(0, 3.5, side * 2.5) * CFrame.Angles(0, if side > 0 then math.pi else 0, 0),
			Color = hex(color or "#8A6B4A"),
			Material = Enum.Material.Fabric,
			CanQuery = true,
		})
	end
	Build.rect(ctx, x, z, 10, 10, "building")
	return model
end

function Prefabs.ruins(ctx: Context, x: number, z: number, color: string?): Model
	local base = baseAt(ctx, x, z, ctx.rng:float(0, 360))
	local model = newModel(ctx, "Ruins", ctx.folder)
	local c = hex(color or "#7A7468")
	for i = 1, 5 do
		local h = ctx.rng:float(3, 14)
		part(ctx, model, {
			Name = "Pillar",
			Size = Vector3.new(3, h, 3),
			CFrame = base
				* CFrame.new(math.cos(i * 1.25) * 12, h / 2, math.sin(i * 1.25) * 12)
				* CFrame.Angles(ctx.rng:float(-0.1, 0.1), 0, ctx.rng:float(-0.12, 0.12)),
			Color = c,
			Material = Enum.Material.Cobblestone,
			CanQuery = true,
		})
	end
	part(ctx, model, {
		Name = "BrokenWall",
		Size = Vector3.new(16, 6, 2.5),
		CFrame = base * CFrame.new(0, 3, -12),
		Color = c,
		Material = Enum.Material.Cobblestone,
		CanQuery = true,
	})
	Build.rect(ctx, x, z, 26, 26, "ruins")
	return model
end

function Prefabs.palisade(ctx: Context, ax: number, az: number, bx: number, bz: number): Model
	local model = newModel(ctx, "Palisade", ctx.folder)
	local dx, dz = bx - ax, bz - az
	local length = math.sqrt(dx * dx + dz * dz)
	local n = math.floor(length / 2.2)
	for i = 0, n do
		local t = i / math.max(1, n)
		local px, pz = ax + dx * t, az + dz * t
		local h = 9 + (i % 3)
		part(ctx, model, {
			Name = "Log",
			Shape = Enum.PartType.Cylinder,
			Size = Vector3.new(h, 2, 2),
			CFrame = CFrame.new(Build.ground(ctx, px, pz) + Vector3.new(0, h / 2 - 0.5, 0))
				* CFrame.Angles(0, 0, math.rad(90)),
			Color = hex("#5A4632"),
			Material = Enum.Material.Wood,
			CanQuery = true,
		})
	end
	table.insert(ctx.sketch.shapes, { t = "line", p = { ax, az, bx, bz }, w = 2, c = "wall" })
	return model
end

function Prefabs.bridge(ctx: Context, x: number, z: number, length: number, rot: number?): Model
	local base = CFrame.new(Build.at(ctx, x, 0.6, z)) * CFrame.Angles(0, math.rad(rot or 0), 0)
	local model = newModel(ctx, "Bridge", ctx.folder)
	part(ctx, model, {
		Name = "Deck",
		Size = Vector3.new(length, 1, 10),
		CFrame = base,
		Color = hex("#7A5A3E"),
		Material = Enum.Material.WoodPlanks,
		CanQuery = true,
	})
	for _, side in { -1, 1 } do
		part(ctx, model, {
			Name = "Rail",
			Size = Vector3.new(length, 0.6, 0.6),
			CFrame = base * CFrame.new(0, 3, side * 4.7),
			Color = hex("#5A4632"),
			Material = Enum.Material.Wood,
		})
	end
	return model
end

function Prefabs.jetty(ctx: Context, x: number, z: number, rot: number?): Model
	local base = CFrame.new(Build.at(ctx, x, 0.4, z)) * CFrame.Angles(0, math.rad(rot or 0), 0)
	local model = newModel(ctx, "Jetty", ctx.folder)
	part(ctx, model, {
		Name = "Deck",
		Size = Vector3.new(5, 0.8, 18),
		CFrame = base,
		Color = hex("#8A6B4A"),
		Material = Enum.Material.WoodPlanks,
		CanQuery = true,
	})
	return model
end

-- Studio review 2026-10-21 (Moss Cave: "the torches are flat yellow Neon balls"): a torch like the generators' (CaveDress
-- Kit.torch, WorldGen Kit.fire): a stick, an iron cup and a bed of coals tagged "fire" (BlueprintBuild.FX_TAG, Fx
-- "fire", FxColor: TownFxController lets flames rise from it), its light on a "Light" holder tagged "fire" too (the
-- flicker and the light budget, RegionLightController). Was a Neon ball with the old Fire effect.
Prefabs.TORCH_FIRE = "#FF8A3A" -- WorldGen Kit.FIRE

local function fxTag(target: BasePart, fx: string, color: string?)
	target:SetAttribute("Fx", fx)
	target:SetAttribute("Build", "Torch")
	if color then
		target:SetAttribute("FxColor", hex(color))
	end
	CollectionService:AddTag(target, BlueprintBuild.FX_TAG)
end

function Prefabs.torch(ctx: Context, x: number, z: number, color: string?): Model
	local base = baseAt(ctx, x, z)
	local model = newModel(ctx, "Torch")
	local flameColor = color or Prefabs.TORCH_FIRE
	part(ctx, model, {
		Name = "Stick",
		Size = Vector3.new(0.5, 5, 0.5),
		CFrame = base * CFrame.new(0, 2.5, 0),
		Color = hex("#5A4632"),
		Material = Enum.Material.Wood,
	})
	part(ctx, model, {
		Name = "Cup",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.8, 1.2, 1.2),
		CFrame = base * CFrame.new(0, 5.1, 0) * CFrame.Angles(0, 0, math.rad(90)),
		Color = hex("#4A4E56"),
		Material = Enum.Material.CorrodedMetal,
		CanCollide = false,
	})
	local coals = part(ctx, model, {
		Name = "Flame",
		Size = Vector3.new(0.8, 0.32, 0.8),
		CFrame = base * CFrame.new(0, 5.6, 0),
		Color = hex(flameColor),
		Material = Enum.Material.Neon,
		CanCollide = false,
	})
	fxTag(coals, "fire", flameColor)
	local holder = part(ctx, model, {
		Name = "Light",
		Size = Vector3.new(0.2, 0.2, 0.2),
		CFrame = base * CFrame.new(0, 6.4, 0),
		Transparency = 1,
		CanCollide = false,
	})
	light(holder, flameColor, 22, 1.6)
	fxTag(holder, "fire", nil)
	return model
end

function Prefabs.campfire(ctx: Context, x: number, z: number): Model
	local base = baseAt(ctx, x, z)
	local model = newModel(ctx, "Campfire")
	for i = 1, 3 do
		part(ctx, model, {
			Name = "Log",
			Size = Vector3.new(4, 0.8, 0.8),
			CFrame = base * CFrame.new(0, 0.4, 0) * CFrame.Angles(0, i * 1.05, 0),
			Color = hex("#4A3828"),
			Material = Enum.Material.Wood,
		})
	end
	local core = part(ctx, model, {
		Name = "Embers",
		Size = Vector3.new(1.5, 0.5, 1.5),
		CFrame = base * CFrame.new(0, 0.7, 0),
		Color = hex("#FF6A1A"),
		Material = Enum.Material.Neon,
		CanCollide = false,
	})
	light(core, "#FF8A3A", 24, 1.5)
	local fire = Instance.new("Fire")
	fire.Size = 4
	fire.Parent = core
	return model
end

function Prefabs.crystal(ctx: Context, x: number, z: number, color: string, scale: number?): Model
	local s = (scale or 1) * ctx.rng:float(0.7, 1.3)
	local base = baseAt(ctx, x, z, ctx.rng:float(0, 360))
	local model = newModel(ctx, "Crystal")
	for i = 1, 3 do
		local h = ctx.rng:float(3, 7) * s
		local p = part(ctx, model, {
			Name = "Shard",
			Size = Vector3.new(1.4 * s, h, 1.4 * s),
			CFrame = base
				* CFrame.new(i - 2, h / 2 - 0.5, (i % 2) - 0.5)
				* CFrame.Angles(ctx.rng:float(-0.4, 0.4), 0, ctx.rng:float(-0.4, 0.4)),
			Color = hex(color),
			Material = Enum.Material.Neon,
			Transparency = 0.15,
		})
		if i == 2 then
			light(p, color, 20, 1)
		end
	end
	return model
end

function Prefabs.column(ctx: Context, x: number, z: number, height: number, color: string?): Model
	local base = baseAt(ctx, x, z)
	local model = newModel(ctx, "Column", ctx.folder)
	part(ctx, model, {
		Name = "Shaft",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(height, 4, 4),
		CFrame = base * CFrame.new(0, height / 2, 0) * CFrame.Angles(0, 0, math.rad(90)),
		Color = hex(color or "#6E6878"),
		Material = Enum.Material.Cobblestone,
		CanQuery = true,
	})
	return model
end

function Prefabs.tombstone(ctx: Context, x: number, z: number): Model
	local base = baseAt(ctx, x, z, ctx.rng:float(-15, 15))
	local model = newModel(ctx, "Tombstone")
	part(ctx, model, {
		Name = "Stone",
		Size = Vector3.new(2.6, 3.6, 0.8),
		CFrame = base * CFrame.new(0, 1.6, 0) * CFrame.Angles(ctx.rng:float(-0.15, 0.15), 0, ctx.rng:float(-0.1, 0.1)),
		Color = hex("#5E5A64"),
		Material = Enum.Material.Slate,
	})
	return model
end

function Prefabs.flag(ctx: Context, x: number, z: number, color: string): Model
	local base = baseAt(ctx, x, z)
	local model = newModel(ctx, "Flag")
	part(ctx, model, {
		Name = "Pole",
		Size = Vector3.new(0.5, 16, 0.5),
		CFrame = base * CFrame.new(0, 8, 0),
		Color = hex("#C9A45C"),
		Material = Enum.Material.Metal,
	})
	local cloth = part(ctx, model, {
		Name = "Cloth",
		Size = Vector3.new(5, 3.2, 0.2),
		CFrame = base * CFrame.new(2.7, 14, 0),
		Color = hex(color),
		Material = Enum.Material.Fabric,
	})
	cloth.CanCollide = false
	return model
end

-- Portals and gates -------------------------------------------------------------------------------

-- W30 (owner: "the portals still look broken"): the look of a portal in its field (Data/Portals.LOOK). The field was
-- a flat purple slab whose square corners stood in the round arch of the painted model and in the gatehouse's corner
-- stones, with sparkles flying up out of the arch; now it is the invisible trigger, and in it stand the veil (an
-- ellipse over 90% of the field), the brighter core in front of it, a slowly turning swirl behind the core (the
-- swirl texture, in the plane of the field) and sparkles from the core that never leave the field.
local function ellipse(
	ctx: Context,
	model: Model,
	field: BasePart,
	name: string,
	w: number,
	h: number,
	z: number,
	spec: { t: number, color: string }
): Part
	local disc = part(ctx, model, {
		Name = name,
		Size = Vector3.new(w, h, Portals.LOOK.thick),
		CFrame = field.CFrame * CFrame.new(0, 0, z),
		Color = hex(spec.color),
		Material = Enum.Material.Neon,
		Transparency = spec.t,
		CanCollide = false,
		CastShadow = false,
	})
	local mesh = Instance.new("SpecialMesh")
	mesh.MeshType = Enum.MeshType.Sphere -- scaled to the part: a flat ellipse
	mesh.Parent = disc
	return disc
end

local function portalLook(ctx: Context, model: Model, field: BasePart, palette: Portals.Palette?)
	local LOOK = Portals.LOOK
	local look = Portals.look(field.Size.X, field.Size.Y)
	-- W31: the deep violet on the Frost Peaks' snow and ice (the light purple was lost on them)
	local colors = palette or Portals.palette(ctx.map.id)
	field.Transparency = 1
	ellipse(ctx, model, field, "Veil", look.veil.w, look.veil.h, 0, colors.veil)
	local core = ellipse(ctx, model, field, "Core", look.core.w, look.core.h, -LOOK.gap, colors.core)
	-- sparkles drift from the core in every direction, slowly enough to stay in the field
	local sp = LOOK.sparkle
	local sparkles = Instance.new("ParticleEmitter")
	sparkles.Name = "Sparkles"
	sparkles.Color = ColorSequence.new(hex("#D8CCFF"))
	sparkles.Size = NumberSequence.new(sp.size, 0)
	sparkles.Speed = NumberRange.new(sp.speed[1], sp.speed[2])
	sparkles.Lifetime = NumberRange.new(sp.life[1], sp.life[2])
	sparkles.SpreadAngle = Vector2.new(180, 180)
	sparkles.Acceleration = Vector3.zero
	sparkles.Rate = sp.rate
	sparkles.LightEmission = 1
	sparkles.Parent = core
	-- the swirl: one big particle at a time on an attachment in the middle, in the plane of the field (it faces along
	-- its tiny velocity through the field), turning; its own rate (one at a time on every graphics level)
	local swirlId = VfxTextures.idOf("swirl")
	if swirlId and swirlId ~= "" then
		local sw = LOOK.swirl
		local at = Instance.new("Attachment")
		at.Name = "SwirlAt"
		at.Position = Vector3.new(0, 0, LOOK.gap)
		at.Parent = field
		local swirl = Instance.new("ParticleEmitter")
		swirl.Name = "Swirl"
		swirl.Texture = swirlId
		swirl.Color = ColorSequence.new(hex(colors.swirl))
		swirl.LightEmission = 1
		swirl.LightInfluence = 0
		swirl.Orientation = Enum.ParticleOrientation.VelocityPerpendicular
		swirl.EmissionDirection = Enum.NormalId.Front
		swirl.SpreadAngle = Vector2.zero
		swirl.Speed = NumberRange.new(0.001)
		swirl.Size = NumberSequence.new(look.swirl)
		swirl.Lifetime = NumberRange.new(sw.life)
		swirl.Rate = sw.rate
		swirl.Rotation = NumberRange.new(0, 360)
		swirl.RotSpeed = NumberRange.new(sw.spin[1], sw.spin[2])
		swirl.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.3, 0.35),
			NumberSequenceKeypoint.new(0.7, 0.35),
			NumberSequenceKeypoint.new(1, 1),
		})
		swirl.LockedToPart = true
		swirl:SetAttribute("OwnRate", true) -- SettingsController leaves its rate alone
		swirl.Parent = at
	end
end

-- Turns `model` into a portal with `field` as its clickable part (S21: shared by the portal arches and the
-- city gates): sparkles, PrimaryPart, the PortalId / TargetMap / ArriveX / ArriveZ attributes read by
-- WorldBuilder.collect, the "Portal" tag (WorldController adds the prompt) and the map icon at x/z.
function Prefabs.makePortal(
	ctx: Context,
	model: Model,
	field: BasePart,
	id: string,
	target: string,
	x: number,
	z: number,
	arrive: { x: number, z: number }?,
	labelHeight: number?
)
	portalLook(ctx, model, field)
	-- W31: how far over the field's centre the zone label stands (WorldController; over the arch, not in its crown)
	if labelHeight then
		model:SetAttribute("LabelHeight", labelHeight)
	end
	-- Atomic: WorldController.decoratePortal needs the PrimaryPart when the tag arrives on the client.
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	model.PrimaryPart = field
	model:SetAttribute("PortalId", id)
	model:SetAttribute("TargetMap", target)
	if arrive then
		model:SetAttribute("ArriveX", arrive.x)
		model:SetAttribute("ArriveZ", arrive.z)
	end
	CollectionService:AddTag(model, "Portal")
	Build.icon(ctx, "portal", x, z, target)
end

-- Portal arch (tag "Portal", attributes PortalId, TargetMap, ArriveX/ArriveZ = arrival point on the
-- target map, map-relative; defaults to the target map's spawn).
-- W12: the painted portal models (Assets.Kit): the arcane one in the city, the stone archway everywhere else; their
-- height in studs and turn (degrees) on the arch.
local PORTAL_MODEL = "common_portal_01"
local PORTAL_MODEL_WILD = "common_portal_02"
local PORTAL_TURN = 0
-- 2026-12-08: the Blender signpost (tools/kit/build_props.py): a board between two posts under a small roof, the same
-- from both sides, 8.46 studs tall as built; the names stay on the unseen board in its middle
local SIGN_MODEL = "common_signpost_01"
local SIGN_MODEL_HEIGHT = 8.46
local SIGN_POST_X = 3.75

-- Box of `model`'s parts in the frame `base` (min and max corners), or nil without parts.
local function boxIn(model: Model, base: CFrame): (Vector3?, Vector3?)
	local lo, hi = Vector3.one * math.huge, -Vector3.one * math.huge
	local any = false
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") then
			local cf, half = base:ToObjectSpace(item.CFrame), item.Size / 2
			for _, sx in { -1, 1 } do
				for _, sy in { -1, 1 } do
					for _, sz in { -1, 1 } do
						local p = cf * Vector3.new(sx * half.X, sy * half.Y, sz * half.Z)
						lo, hi = lo:Min(p), hi:Max(p)
						any = true
					end
				end
			end
		end
	end
	if not any then
		return nil, nil
	end
	return lo, hi
end

-- Owner 2026-11-10: the field in a painted model's arch, measured with rays once per server and model name
-- (measureOpening): the field and the opening's sides at half its height in the portal's frame (every portal places
-- the model the same way in its own frame) and whether the model stands turned round (its arch was at its back), or
-- false when the rays found no opening at either end.
type Measured = { field: ArchFit.Field, sides: { number }, round: boolean }
local measured: { [string]: Measured | false } = {}

local function measureOpening(arch: Model, base: CFrame, lo: Vector3, hi: Vector3): (ArchFit.Field?, { number }?)
	local answering: { BasePart } = {}
	for _, item in arch:GetDescendants() do
		if item:IsA("BasePart") and not item.CanQuery then
			item.CanQuery = true
			table.insert(answering, item)
		end
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { arch }
	local grid = ArchFit.grid({ lo.X, lo.Y, lo.Z }, { hi.X, hi.Y, hi.Z })
	local ahead = base:VectorToWorldSpace(Vector3.new(0, 0, grid.reach))
	local blocked: { boolean } = table.create(grid.cols * grid.rows, false)
	for row = 1, grid.rows do
		local y = grid.y0 + (row - 1) * grid.step
		for col = 1, grid.cols do
			local x = grid.x0 + (col - 1) * grid.step
			if Workspace:Raycast(base * Vector3.new(x, y, grid.from), ahead, params) then
				blocked[(row - 1) * grid.cols + col] = true
			end
		end
	end
	local field: ArchFit.Field?, sides: { number }? = nil, nil
	local opening = ArchFit.opening(grid, blocked)
	if opening then
		local row = opening.rows[math.max(1, math.floor(#opening.rows / 2))]
		local sum, count = 0, 0
		for _, x in { row.left - grid.step / 2, row.right + grid.step / 2 } do
			local front = Workspace:Raycast(base * Vector3.new(x, row.y, grid.from), ahead, params)
			local back = Workspace:Raycast(base * Vector3.new(x, row.y, grid.from + grid.reach), -ahead, params)
			if front and back then
				local z0 = base:PointToObjectSpace(front.Position).Z
				local z1 = base:PointToObjectSpace(back.Position).Z
				if z1 > z0 then
					sum += (z0 + z1) / 2
					count += 1
				end
			end
		end
		if count > 0 then
			field = ArchFit.inOpening(opening, sum / count)
			sides = { row.left, row.right }
		end
	end
	for _, item in answering do
		item.CanQuery = false
	end
	if field and sides then
		return field, sides
	end
	return nil, nil
end

-- W28 (owner: the purple field stood outside the portal's frame): the painted model is turned so that it stands
-- across the portal like the field (its thin side along the frame's z) and the field is fitted into its opening:
-- centred on the model, never wider or taller than the opening's share of it. The field, the pillars, the lintel and
-- the model share the portal's one frame `base`. W31 regression fix: the model keeps its size (Logic/ArchFit; it was
-- scaled into a 16 x 18 x 6 box, a third of its size with its base slab 16 deep). Owner 2026-10-31: `modelId` (its
-- Assets.Kit name) puts the field into that model's own opening (Data/Portals.MODEL_OPENING). Owner 2026-11-10 (the
-- shrine common_portal_02 turned sideways, the field between its stele and its arch): a model with an entry turns
-- only when the entry says so, moves forward until its back is inside the arch's footprint, and one whose entry says
-- `scan` gets the field its rays find in its arch (measureOpening, once per model; turned round when the arch is at
-- its back; the entry's shares when the rays find none). Returns how far the model's top stands over the field's centre (nil: no parts, the field left as it was)
-- and, for a model with an entry, the sides of its opening across the portal (the unseen pillars stand there).
local function fitModel(arch: Model, base: CFrame, field: BasePart, modelId: string): (number?, { number }?)
	local placedLo, placedHi = boxIn(arch, base)
	if not placedLo or not placedHi then
		return nil, nil
	end
	local lo: Vector3, hi: Vector3 = placedLo, placedHi
	local fit = ArchFit.fit({ lo.X, lo.Y, lo.Z }, { hi.X, hi.Y, hi.Z }, modelId)
	local f = fit.field
	local entry = Portals.MODEL_OPENING[modelId]
	-- turns the model `degrees` about its pivot, measures it again (the pivot need not be the box's middle), moves a
	-- model with an entry forward (Logic/ArchFit.shift) and takes the data's field for that place
	local function stand(degrees: number): boolean
		if degrees ~= 0 then
			arch:PivotTo(arch:GetPivot() * CFrame.Angles(0, math.rad(degrees), 0))
		end
		local turnedLo, turnedHi = boxIn(arch, base)
		if not turnedLo or not turnedHi then
			return false
		end
		lo, hi = turnedLo, turnedHi
		local shift = if entry then ArchFit.shift({ hi.X, hi.Y, hi.Z }) else 0
		if shift ~= 0 then
			arch:PivotTo(CFrame.new(base:VectorToWorldSpace(Vector3.new(0, 0, shift))) * arch:GetPivot())
			lo, hi = turnedLo + Vector3.new(0, 0, shift), turnedHi + Vector3.new(0, 0, shift)
		end
		f = ArchFit.field({ lo.X, lo.Y, lo.Z }, { hi.X, hi.Y, hi.Z }, modelId)
		return true
	end
	if (fit.turn or entry) and not stand(if fit.turn then 90 else 0) then
		return nil, nil
	end
	if fit.scale ~= 1 then
		arch:ScaleTo(arch:GetScale() * fit.scale)
	end
	local sides: { number }? = nil
	if entry then
		sides = { f.x - f.w / 2, f.x + f.w / 2 }
	end
	if entry and entry.scan then
		local known: Measured | false | nil = measured[modelId]
		if known == nil then
			local found, foundSides = measureOpening(arch, base, lo, hi)
			local round = false
			if not found then
				-- no arch at the model's front: turned round, the rays try its back (and it stands as made again
				-- when they find nothing there either)
				if not stand(180) then
					return nil, nil
				end
				found, foundSides = measureOpening(arch, base, lo, hi)
				round = found ~= nil
				if not found and not stand(180) then
					return nil, nil
				end
			end
			local result: Measured | false = false
			if found and foundSides then
				result = { field = found, sides = foundSides, round = round }
			end
			known = result
			measured[modelId] = result
			if found and foundSides then
				print(
					string.format(
						"[Prefabs] %s: the rays found its arch at its %s, the opening %.2f..%.2f across, the field %.2f x %.2f at %.2f, %.2f, %.2f",
						modelId,
						if round then "back (turned round)" else "front",
						foundSides[1],
						foundSides[2],
						found.w,
						found.h,
						found.x,
						found.y,
						found.z
					)
				)
			else
				warn(
					`[Prefabs] {modelId}: the rays found no opening in its arch; the field from Data/Portals.MODEL_OPENING`
				)
			end
		elseif known and known.round and not stand(180) then
			return nil, nil
		end
		if known then
			f, sides = known.field, known.sides
		end
	end
	field.Size = Vector3.new(f.w, f.h, Portals.ARCH.field.d)
	field.CFrame = base * CFrame.new(f.x, f.y, f.z)
	return hi.Y - f.y, sides
end

-- 2026-12-08 (walk-in caves, Logic/CaveTunnel): `at` stands the arch at a map-relative height `y` (the floor of a
-- cave's hall under the rock) and puts its map icon at `icon` (the cave's mouth) instead of under the arch.
function Prefabs.portal(
	ctx: Context,
	id: string,
	target: string,
	x: number,
	z: number,
	rot: number?,
	arrive: { x: number, z: number }?,
	at: { y: number, icon: { number }? }?
): Model
	if ctx.rayFrom > 20 and not at then
		-- Outdoors: flat ground under the portal (S19); caves are carved flat already.
		Build.flatten(ctx, x, z, 14)
	end
	local base = if at
		then CFrame.new(Build.at(ctx, x, at.y, z)) * CFrame.Angles(0, math.rad(rot or 0), 0)
		else baseAt(ctx, x, z, rot)
	local model = newModel(ctx, `Portal_{id}`, ctx.folder)
	local stone = hex("#5E5A64")
	local arch = Portals.ARCH
	for _, side in { -1, 1 } do
		part(ctx, model, {
			Name = "Pillar",
			Size = Vector3.new(2.5, 15, 2.5),
			CFrame = base * CFrame.new(side * arch.pillarX, 7.5, 0),
			Color = stone,
			Material = Enum.Material.Slate,
			CanQuery = true,
		})
	end
	part(ctx, model, {
		Name = "Lintel",
		Size = Vector3.new(15, 2.5, 3),
		CFrame = base * CFrame.new(0, 16, 0),
		Color = stone,
		Material = Enum.Material.Slate,
	})
	local field = part(ctx, model, {
		Name = "Field",
		Size = Vector3.new(arch.field.w, arch.field.h, arch.field.d),
		CFrame = base * CFrame.new(0, arch.field.y, 0),
		Color = hex("#7A5CFF"),
		Material = Enum.Material.Neon,
		Transparency = 0.35,
		CanCollide = false,
	})
	field.CanQuery = true
	light(field, "#8A6CFF", 20, 1.2)
	-- W31: the zone label 2.5 studs over the arch's top; owner 2026-10-31: over the painted model's own top, so it
	-- does not rise with a field moved up into the model's opening (fitModel)
	local labelHeight = arch.height - arch.field.y + 2.5
	-- W12: the owner's painted portal (Assets.Kit common_portal_01) over the stone arch: the pillars and the lintel keep
	-- their collision unseen, the field stays as the travel trigger, fainter inside the model's opening
	local modelId = if ctx.map.id == "city" then PORTAL_MODEL else PORTAL_MODEL_WILD
	local template: Model?, height = nil, 0
	if KitAssets.enabled() then
		template, height = KitAssets.model(modelId)
	end
	if template and height > 0 then
		local painted = template:Clone()
		painted.Name = "PortalModel"
		painted:ScaleTo(arch.height / height)
		painted:PivotTo(base * CFrame.Angles(0, math.rad(PORTAL_TURN), 0))
		painted.Parent = model
		local top, sides = fitModel(painted, base, field, modelId)
		if top then
			labelHeight = top + 2.5
		end
		local fieldZ = base:PointToObjectSpace(field.Position).Z
		for _, item in model:GetChildren() do
			if item:IsA("BasePart") and (item.Name == "Pillar" or item.Name == "Lintel") then
				item.Transparency = 1
				if sides then
					-- owner 2026-11-10: the unseen stone stands in the painted arch, at the field's depth: the pillars
					-- at its opening's sides, the lintel over the field (a shrine's slab behind it stays free to walk)
					local at = base:PointToObjectSpace(item.Position)
					local across = if item.Name == "Lintel"
						then (sides[1] + sides[2]) / 2
						elseif at.X < 0 then sides[1] - item.Size.X / 2
						else sides[2] + item.Size.X / 2
					item.CFrame = base * CFrame.new(across, at.Y, fieldZ)
				end
			end
		end
	end
	local icon = if at and at.icon then at.icon else { x, z }
	Prefabs.makePortal(ctx, model, field, id, target, icon[1], icon[2], arrive, labelHeight)
	return model
end

-- Portal arch from Data/Portals (S25: one source of truth with the route between maps and the world map).
function Prefabs.portalFrom(ctx: Context, id: string): Model?
	local portal = Portals.get(id)
	if not portal or portal.map ~= ctx.map.id then
		warn(`[Prefabs] no portal {id} on {ctx.map.id} in Data/Portals`)
		return nil
	end
	return Prefabs.portal(ctx, portal.id, portal.target, portal.x, portal.z, portal.rot, portal.arrive)
end

-- Signpost (S19): a post with a board; clients write the localized name and levels on it (tag "Signpost",
-- attributes NameKey, LvMin, LvMax).
function Prefabs.signpost(
	ctx: Context,
	x: number,
	z: number,
	rot: number?,
	nameKey: string,
	lvMin: number?,
	lvMax: number?
): Model
	local base = baseAt(ctx, x, z, rot)
	local model = newModel(ctx, "Signpost", ctx.folder)
	local post = part(ctx, model, {
		Name = "Post",
		Size = Vector3.new(0.6, 7, 0.6),
		CFrame = base * CFrame.new(0, 3.5, 0),
		Color = hex("#5A4632"),
		Material = Enum.Material.Wood,
	})
	local board = part(ctx, model, {
		Name = "Board",
		Size = Vector3.new(7, 2.6, 0.3),
		CFrame = base * CFrame.new(0, 6, -0.4),
		Color = hex("#8A6B4A"),
		Material = Enum.Material.Wood,
	})
	model.PrimaryPart = board
	local template: Model?, height = nil, 0
	if KitAssets.enabled() then
		template, height = KitAssets.model(SIGN_MODEL)
	end
	if template and height > 0 then
		-- the painted signpost over the parts: the board goes unseen into the model's planks (the names on its faces
		-- sit just in front of them), the post becomes the left of two unseen posts under the model's
		local painted = template:Clone()
		painted.Name = "SignModel"
		painted:ScaleTo(SIGN_MODEL_HEIGHT / height)
		painted:PivotTo(base)
		painted.Parent = model
		board.Transparency = 1
		board.CFrame = base * CFrame.new(0, 6, 0)
		post.Transparency = 1
		post.Size = Vector3.new(0.5, 7, 0.5)
		post.CFrame = base * CFrame.new(-SIGN_POST_X, 3.5, 0)
		local right = post:Clone()
		right.CFrame = base * CFrame.new(SIGN_POST_X, 3.5, 0)
		right.Parent = model
		ctx.parts += 1
	end
	model:SetAttribute("NameKey", nameKey)
	if lvMin and lvMax then
		model:SetAttribute("LvMin", lvMin)
		model:SetAttribute("LvMax", lvMax)
	end
	CollectionService:AddTag(model, "Signpost")
	return model
end

-- W28: turns boards drawn by the town generator (pieces tagged like the Ristalle's "arenaSign") into signposts that
-- SignController writes on: each part becomes the "Board" of its own "Signpost" model with the NameKey attribute.
function Prefabs.signBoards(boards: { BasePart }?, nameKey: string)
	if not boards then
		return
	end
	for _, board in boards do
		local model = Instance.new("Model")
		model.Name = "Signpost"
		model:SetAttribute("NameKey", nameKey)
		model.Parent = board.Parent
		board.Name = "Board"
		board.Parent = model
		model.PrimaryPart = board
		CollectionService:AddTag(model, "Signpost")
	end
end

-- Cave mouth (S19): a rock arch around a dark opening with torches and a sign. The opening looks towards
-- `rot` (0 = -Z). The portal into the cave stands in the opening (placed by the caller).
function Prefabs.caveMouth(
	ctx: Context,
	x: number,
	z: number,
	rot: number,
	nameKey: string,
	lvMin: number,
	lvMax: number,
	rockColor: string?,
	open: boolean? -- 2026-12-08: a walk-in cave's mouth (Logic/CaveTunnel): no back slab and no dark hole
): Model
	Build.flatten(ctx, x, z, 26)
	local base = baseAt(ctx, x, z, rot)
	local model = newModel(ctx, "CaveMouth", ctx.folder)
	local rock = hex(rockColor or "#5A5650")
	-- W28: the hole, the boulders and the lintel round the portal's arch (Data/Portals.ARCH, 14.5 x 18; the boulders
	-- stood in its pillars, the lintel 1 stud into its top). Studio review 2026-10-21 ("smooth boxes"): leaning
	-- slabs of Rock in three shades round the hole (Data/CaveMouth, tests/cavemouth.spec), Rock boulders.
	local shades =
		{ [-1] = rock:Lerp(Color3.new(0, 0, 0), 0.12), [0] = rock, [1] = rock:Lerp(Color3.new(1, 1, 1), 0.08) }
	for _, slab in CaveMouth.SLABS do
		if open and slab.name == "Back" then
			continue
		end
		local r = slab.r
		part(ctx, model, {
			Name = slab.name,
			Size = Vector3.new(slab.size[1], slab.size[2], slab.size[3]),
			CFrame = base
				* CFrame.new(slab.p[1], slab.p[2], slab.p[3])
				* CFrame.Angles(math.rad(r[1]), math.rad(r[2]), math.rad(r[3])),
			Color = shades[slab.shade] or rock,
			Material = Enum.Material.Rock,
			CanQuery = slab.name ~= "Lintel",
		})
	end
	local hole = CaveMouth.HOLE
	if not open then
		part(ctx, model, {
			Name = "Hole",
			Size = Vector3.new(hole.size[1], hole.size[2], hole.size[3]),
			CFrame = base * CFrame.new(hole.p[1], hole.p[2], hole.p[3]),
			-- W31 (Studio: a hole read brown under warm light): black Neon, which no light tints
			Color = Color3.new(0, 0, 0),
			Material = Enum.Material.Neon,
			CastShadow = false,
		})
	end
	-- Arch: two pillars of stacked boulders
	local B = CaveMouth.BOULDERS
	for _, side in { -1, 1 } do
		for i = 0, 2 do
			part(ctx, model, {
				Name = "Boulder",
				Shape = Enum.PartType.Ball,
				Size = Vector3.one * (B.size - i),
				CFrame = base * CFrame.new(side * (B.x + i * B.step), B.y0 + i * B.rise, B.z),
				Color = if i == 1 then shades[-1] else rock,
				Material = Enum.Material.Rock,
				CanQuery = true,
			})
		end
	end
	-- Rocks around the mouth (W31, Studio: a 9.6-stud stone sat on the painted pillar; Data/CaveMouth.ROCKS, clear of
	-- the arch's real footprint)
	for _, offset in CaveMouth.ROCKS.at do
		local p = base * CFrame.new(offset[1], 0, offset[2])
		Prefabs.rock(ctx, p.Position.X - ctx.origin.X, p.Position.Z - ctx.origin.Z, CaveMouth.ROCKS.scale, rockColor)
	end
	-- Torches and the sign in front (W31: the torches clear of the painted arch)
	for _, side in { -1, 1 } do
		local p = base * CFrame.new(side * CaveMouth.TORCHES.x, 0, CaveMouth.TORCHES.z)
		Prefabs.torch(ctx, p.Position.X - ctx.origin.X, p.Position.Z - ctx.origin.Z)
	end
	local sign = SignSpots.caveSign({ x = x, z = z, rot = rot })
	Prefabs.signpost(ctx, sign.x, sign.z, sign.rot, nameKey, lvMin, lvMax)
	Build.icon(ctx, "cave", x, z)
	return model
end

-- Small props (S20) -----------------------------------------------------------------------------------

function Prefabs.barrel(ctx: Context, x: number, z: number): Model
	local base = baseAt(ctx, x, z, ctx.rng:float(0, 360))
	local model = newModel(ctx, "Barrel")
	part(ctx, model, {
		Name = "Body",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(3, 2.4, 2.4),
		CFrame = base * CFrame.new(0, 1.5, 0) * CFrame.Angles(0, 0, math.rad(90)),
		Color = hex("#7A5A3A"),
		Material = Enum.Material.Wood,
	})
	return model
end

function Prefabs.crate(ctx: Context, x: number, z: number): Model
	local s = ctx.rng:float(1.8, 2.6)
	local base = baseAt(ctx, x, z, ctx.rng:float(0, 360))
	local model = newModel(ctx, "Crate")
	part(ctx, model, {
		Name = "Box",
		Size = Vector3.new(s, s, s),
		CFrame = base * CFrame.new(0, s / 2, 0),
		Color = hex("#9A7A4A"),
		Material = Enum.Material.WoodPlanks,
	})
	return model
end

function Prefabs.wagon(ctx: Context, x: number, z: number, rot: number?): Model
	local base = baseAt(ctx, x, z, rot or ctx.rng:float(0, 360))
	local model = newModel(ctx, "Wagon")
	part(ctx, model, {
		Name = "Bed",
		Size = Vector3.new(5, 1.4, 9),
		CFrame = base * CFrame.new(0, 2.4, 0) * CFrame.Angles(0, 0, math.rad(8)),
		Color = hex("#6B4A2B"),
		Material = Enum.Material.WoodPlanks,
		CanQuery = true,
	})
	for _, wheel in { { -2.8, -3 }, { 2.8, -3 }, { -2.8, 3 } } do
		part(ctx, model, {
			Name = "Wheel",
			Shape = Enum.PartType.Cylinder,
			Size = Vector3.new(0.5, 3, 3),
			CFrame = base * CFrame.new(wheel[1], 1.5, wheel[2]),
			Color = hex("#3A2E24"),
			Material = Enum.Material.Wood,
		})
	end
	return model
end

-- Landmark of a monster area (S20, DESIGN §3.6): camp, ruins, watchtower, stone circle, wagon wreck,
-- nest, mine shaft or graveyard.
function Prefabs.landmark(ctx: Context, kind: string, x: number, z: number, color: string?)
	if kind == "camp" then
		Prefabs.tent(ctx, x - 8, z - 4, color or "#6B4A2B")
		Prefabs.tent(ctx, x + 8, z - 6, color or "#6B4A2B")
		Prefabs.campfire(ctx, x, z + 4)
		Prefabs.barrel(ctx, x + 12, z + 6)
		Prefabs.crate(ctx, x - 12, z + 7)
	elseif kind == "ruins" then
		Prefabs.ruins(ctx, x, z, color)
	elseif kind == "watchtower" then
		Prefabs.tower(ctx, x, z, 5, 22, color or "#6A5A48")
		Prefabs.crate(ctx, x + 7, z + 2)
	elseif kind == "stonecircle" then
		for i = 1, 7 do
			local angle = i * math.pi * 2 / 7
			Prefabs.column(ctx, x + math.cos(angle) * 10, z + math.sin(angle) * 10, 7 + (i % 3) * 2, color or "#8A8478")
		end
	elseif kind == "wagon" then
		Prefabs.wagon(ctx, x, z)
		Prefabs.barrel(ctx, x + 5, z + 6)
		Prefabs.crate(ctx, x - 5, z + 7)
	elseif kind == "nest" then
		for i = 1, 9 do
			local angle = i * math.pi * 2 / 9
			Prefabs.rock(ctx, x + math.cos(angle) * 6, z + math.sin(angle) * 6, 0.7, color or "#6B5A40")
		end
		Prefabs.bush(ctx, x, z, "#5A4A30")
	elseif kind == "mineshaft" then
		Prefabs.column(ctx, x - 5, z, 9, "#6B4A2B")
		Prefabs.column(ctx, x + 5, z, 9, "#6B4A2B")
		local base = baseAt(ctx, x, z)
		local model = newModel(ctx, "MineShaft")
		part(ctx, model, {
			Name = "Beam",
			Size = Vector3.new(12, 1.2, 1.2),
			CFrame = base * CFrame.new(0, 9, 0),
			Color = hex("#6B4A2B"),
			Material = Enum.Material.Wood,
		})
		part(ctx, model, {
			Name = "Hole",
			Size = Vector3.new(8, 8, 0.4),
			CFrame = base * CFrame.new(0, 4, 0.6),
			Color = hex("#0A0A0C"),
			Material = Enum.Material.SmoothPlastic,
		})
		Prefabs.wagon(ctx, x + 10, z + 8, 90)
	elseif kind == "graveyard" then
		for i = 0, 7 do
			Prefabs.tombstone(ctx, x - 12 + (i % 4) * 8, z - 4 + math.floor(i / 4) * 8)
		end
	end
	Build.icon(ctx, "landmark", x, z, kind)
end

-- Landmark kind for an area without one: from its main monster kind.
local LANDMARK_BY_KIND: { [string]: string } = {
	rabbit = "stonecircle",
	wolf = "nest",
	lynx = "nest",
	swampToad = "wagon",
	boar = "nest",
	carrionCrow = "stonecircle",
	bandit = "camp",
	koboldMiner = "mineshaft",
	goblinScout = "camp",
	brownBear = "nest",
	werewolf = "nest",
	blackBear = "nest",
	forestWraith = "graveyard",
	ghoul = "graveyard",
	rotEnt = "stonecircle",
	darkCultist = "stonecircle",
	bogSerpent = "wagon",
	swampTroll = "camp",
	marshWitch = "stonecircle",
	bloodBat = "ruins",
	salamander = "nest",
	wasteHyena = "wagon",
	ashOrc = "camp",
	ashVulture = "nest",
	fireGolem = "ruins",
	fireImp = "ruins",
	desertScorpion = "wagon",
	desertMummy = "graveyard",
	wyvern = "nest",
	basilisk = "ruins",
	iceWolf = "nest",
	snowLeopard = "nest",
	yeti = "camp",
	peakHarpy = "nest",
	frostGiant = "ruins",
	iceElemental = "stonecircle",
	iceMammoth = "camp",
	dragonspawn = "ruins",
	frozenKnight = "watchtower",
	frostWyrm = "ruins",
}

-- Signposts where roads enter monster areas and a landmark in every area without one (S20, DESIGN §3.6–§3.7). The
-- road lanterns come from each map's generator (S45 the regions; 2026-12-08 the Meadows too, MeadowsGen/Dressing:
-- owner, "brzydkie lampy na mapach", about the bare post with a glowing cube that stood here).
function Prefabs.areaFeatures(ctx: Context, data: Areas.MapAreas, color: string?)
	local clear = Build.clearOf(data, 4)
	-- the signs where the roads enter the areas (Logic/SignSpots: one source with tests/signspots.spec)
	for _, sign in SignSpots.areaSigns(data, ctx.wet) do
		Prefabs.signpost(ctx, sign.x, sign.z, sign.rot, sign.nameKey, sign.lv[1], sign.lv[2])
	end
	for _, area in data.areas do
		local r = area.rect
		if not area.landmark then
			local cx, cz = (r[1] + r[3]) / 2, (r[2] + r[4]) / 2
			for attempt = 0, 30 do
				local angle = attempt * 2.4
				local distance = attempt * 8
				local x, z = cx + math.cos(angle) * distance, cz + math.sin(angle) * distance
				if x > r[1] + 20 and x < r[3] - 20 and z > r[2] + 20 and z < r[4] - 20 and clear(x, z) then
					Prefabs.landmark(ctx, LANDMARK_BY_KIND[area.kinds[1]] or "stonecircle", x, z, color)
					break
				end
			end
		end
	end
end

-- Cave mouth, sign and portal for every cave entrance of a region map (S19, Data/Areas). S45: with
-- `options.mouth = false` the generic rock arch is left out (the map's generator dresses the mouth); the portal,
-- the sign and the map icon stay.
-- 2026-12-08 (owner: walk into a cave, the portal in a hall inside): a mouth with a passage (Logic/CaveTunnel,
-- carved by Build.tunnel) stands its portal in the hall at the passage's end; the mouth keeps the sign and the icons.
function Prefabs.caveEntrances(ctx: Context, data: Areas.MapAreas, rockColor: string?, options: { mouth: boolean? }?)
	for _, entrance in data.caves do
		local cave = Areas.caves.get(entrance.cave)
		if not cave then
			continue
		end
		local id = `{ctx.map.id}_{entrance.cave}`
		local tunnel = CaveTunnel.get(id)
		if options and options.mouth == false then
			local sign = SignSpots.caveSign(entrance)
			Prefabs.signpost(ctx, sign.x, sign.z, sign.rot, cave.nameKey, cave.levels[1], cave.levels[2])
			Build.icon(ctx, "cave", entrance.x, entrance.z)
		else
			Prefabs.caveMouth(
				ctx,
				entrance.x,
				entrance.z,
				entrance.rot,
				cave.nameKey,
				cave.levels[1],
				cave.levels[2],
				rockColor,
				tunnel ~= nil
			)
		end
		if tunnel then
			local p = tunnel.portal
			Prefabs.portal(ctx, id, entrance.cave, p.x, p.z, p.rot, nil, {
				y = Build.groundY(ctx, entrance.x, entrance.z) + p.y,
				icon = { entrance.x, entrance.z },
			})
		else
			Prefabs.portal(ctx, id, entrance.cave, entrance.x, entrance.z, entrance.rot)
		end
	end
end

-- Dungeon gate of a region from Data/Portals (S25).
function Prefabs.dungeonGateFrom(ctx: Context, region: string): Model?
	local gate = Portals.get(`dungeon_{region}`)
	if not gate or gate.map ~= ctx.map.id then
		warn(`[Prefabs] no dungeon gate for {region} on {ctx.map.id} in Data/Portals`)
		return nil
	end
	return Prefabs.dungeonGate(ctx, region, gate.x, gate.z, gate.rot)
end

-- Boss dungeon entrance (S09 handles entering; tag "DungeonEntrance", attribute DungeonRegion).
-- W31 (Studio review: a flat red slab standing free in a V of black horns 2-4 studs off it): upright horns 0.2 studs off
-- the door's sides with pointed caps, a basalt lintel and threshold, the door a sealed double door of deep red light
-- that breathes (client "glow", Controllers/TownFxController) with iron bands, a seam and a ring of glowing runes.
-- The door stays the "E" prompt's part (PrimaryPart, DungeonController / DungeonService.gatePosition). W31 (Studio:
-- the horns black on black in the dark caves, the sill half buried in the Moss Cave's floor): ember rims and runes on
<<<<<<< HEAD
-- the horns with a dim light each, the door on a sill just over the voxel floor (Data/Portals.GATE.rim, .sill,
-- .gateBase).
-- Owner 2026-12-13 ("bardziej wow, dopierdol"): every gate in its boss's theme (Data/BossGates): the stone, the portal's
-- colours, the runes, a crest over the lintel (a goblin war camp's tusks, stakes and shield; a crypt's pointed arch
-- and rose window; an obsidian crown of spikes with lava; a frost dragon's brow, horns and fangs) and two obelisks
-- with braziers beside it. Fires, lights, particles, the floor's rune circle, the sounds and the dread are the
-- client's (Controllers/BossGateController); attributes GateTheme / GateBoss, attachments "GateFire" in the bowls.
=======
-- the horns with a dim light each, the door on a sill just over the voxel floor (Data/Portals.GATE.sill, .rim,
-- .gateBase).
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
local GATE_STONE = "#2A2428"
local GATE_RUNE = "#FFB27A"

-- W31 (Studio 2026-10-22: rays cast for the floor missed it or hit something else): the gate stands on the cave's floor
-- from data, the sill's top just over the voxel floor (Data/Portals.gateBase).
local function seatedBase(ctx: Context, x: number, z: number, rot: number?): CFrame
	local y = Portals.gateBase(Build.groundY(ctx, x, z))
	return CFrame.new(Build.at(ctx, x, y, z)) * CFrame.Angles(0, math.rad(rot or 0), 0)
end

<<<<<<< HEAD
type GateLook = { color: string, material: string }

local function material(name: string): Enum.Material
	local ok, value = pcall(function()
		return (Enum.Material :: any)[name]
	end)
	return if ok and value then value else Enum.Material.Slate
end

-- A decoration piece of a boss gate in the gate's frame `base` (x across, y up, z: negative towards the player).
local function gatePiece(
	ctx: Context,
	model: Model,
	name: string,
	size: Vector3,
	cf: CFrame,
	look: GateLook,
	extra: { [string]: any }?
): Part
	local props: { [string]: any } = {
		Name = name,
		Size = size,
		CFrame = cf,
		Color = hex(look.color),
		Material = material(look.material),
		CanCollide = false,
	}
	if extra then
		for k, v in extra do
			props[k] = v
		end
	end
	return part(ctx, model, props)
end

-- A glowing piece (runes, lava, eyes, flames).
local function gateGlow(
	ctx: Context,
	model: Model,
	name: string,
	size: Vector3,
	cf: CFrame,
	color: string,
	t: number?
): Part
	return gatePiece(ctx, model, name, size, cf, { color = color, material = "Neon" }, {
		Transparency = t or 0,
		CastShadow = false,
	})
end

-- A segment from `a` to `b` (gate frame) of thickness `w` (x) and `d` (y), its length along z; `diamond` turns it 45
-- degrees round its own length (a sharp edge to the front).
local function segment(a: Vector3, b: Vector3, diamond: boolean?): (CFrame, number)
	local length = (b - a).Magnitude
	local mid = (a + b) / 2
	local up = if math.abs((b - a).Unit.Y) > 0.98 then Vector3.zAxis else Vector3.yAxis
	local cf = CFrame.lookAt(mid, b, up)
	if diamond then
		cf *= CFrame.Angles(0, 0, math.rad(45))
	end
	return cf, length
end

-- A curved horn / tusk: `bends` (degrees from straight up, positive = away from the centre on side `side`) with
-- `lengths`, thickness from `thick[1]` to `thick[2]`, `back` studs towards z per segment.
local function hornChain(
	ctx: Context,
	model: Model,
	base: CFrame,
	name: string,
	from: Vector3,
	side: number,
	bends: { number },
	lengths: { number },
	thick: { number },
	back: number,
	look: GateLook
)
	local p = from
	local n = #bends
	for k = 1, n do
		local th = math.rad(bends[k])
		local q = p + Vector3.new(side * math.sin(th) * lengths[k], math.cos(th) * lengths[k], back)
		local cf, length = segment(p, q, true)
		local t = thick[1] + (thick[2] - thick[1]) * ((k - 1) / math.max(1, n - 1))
		gatePiece(ctx, model, name, Vector3.new(t, t, length + t * 0.6), base * cf, look)
		p = q
	end
end

-- An obelisk with a brazier beside the gate (side -1 / 1): plinth, shaft, cap and bowl with a "GateFire" attachment.
local function gateObelisk(ctx: Context, model: Model, base: CFrame, floor: number, side: number, gate: any)
	local O = BossGates.GATE.obelisk
	local x, z = side * O.x, O.z
	local stone, trim, metal = gate.stone, gate.trim, gate.metal
	gatePiece(
		ctx,
		model,
		"ObeliskPlinth",
		Vector3.new(O.base, 3.4, O.base),
		base * CFrame.new(x, floor - 0.6, z),
		stone,
		{ CanCollide = true }
	)
	local shaftLook = if gate.theme == "frost" or gate.theme == "warcamp" then trim else stone
	local shaft = gatePiece(
		ctx,
		model,
		"ObeliskShaft",
		Vector3.new(O.w, O.h, O.w),
		base * CFrame.new(x, floor + 1.1 + O.h / 2, z) * CFrame.Angles(0, math.rad(45), 0),
		shaftLook,
		{ CanCollide = true }
	)
	if gate.theme == "frost" then
		shaft.Transparency = 0.15
	end
	local top = floor + 1.1 + O.h
	gatePiece(
		ctx,
		model,
		"ObeliskCap",
		Vector3.new(O.base - 0.4, 0.6, O.base - 0.4),
		base * CFrame.new(x, top + 0.3, z),
		stone
	)
	local bowl = gatePiece(
		ctx,
		model,
		"ObeliskBowl",
		Vector3.new(0.9, O.bowl, O.bowl),
		base * CFrame.new(x, top + 1.05, z) * CFrame.Angles(0, 0, math.rad(90)),
		metal
	)
	bowl.Shape = Enum.PartType.Cylinder
	-- the embers in the bowl (the fire itself is the client's)
	local coals = gateGlow(
		ctx,
		model,
		"ObeliskCoals",
		Vector3.new(0.2, O.bowl - 0.5, O.bowl - 0.5),
		bowl.CFrame * CFrame.new(0.4, 0, 0),
		gate.fire,
		0.1
	)
	coals.Shape = Enum.PartType.Cylinder
	local fire = Instance.new("Attachment")
	fire.Name = "GateFire"
	fire.CFrame = bowl.CFrame:ToObjectSpace(base * CFrame.new(x, top + 1.8, z))
	fire.Parent = bowl
	-- a glowing stripe of the theme's runes up the shaft's front
	local front = z - O.w * 0.71 - 0.04
	gateGlow(
		ctx,
		model,
		"ObeliskRune",
		Vector3.new(0.22, O.h * 0.6, 0.08),
		base * CFrame.new(x, floor + 1.1 + O.h * 0.55, front),
		gate.rune,
		0.2
	)
	if gate.theme == "warcamp" then
		-- bone horns on the totem's cap, a tattered war banner with the green claw
		for _, s in { -1, 1 } do
			hornChain(
				ctx,
				model,
				base,
				"TotemHorn",
				Vector3.new(x + s * 0.9, top + 0.4, z),
				s,
				{ 55, 25, -5 },
				{ 1.4, 1.2, 1 },
				{ 0.55, 0.25 },
				0,
				{ color = "#E6DCC2", material = "Marble" }
			)
		end
		local cloth = { color = "#6E4A1E", material = "Fabric" }
		local by = floor + 1.1 + O.h * 0.58
		gatePiece(ctx, model, "WarBanner", Vector3.new(1.7, 4.2, 0.1), base * CFrame.new(x, by, front - 0.12), cloth)
		for _, s in { -1, 1 } do
			gatePiece(
				ctx,
				model,
				"WarBannerTail",
				Vector3.new(0.85, 1.1, 0.1),
				base * CFrame.new(x + s * 0.42, by - 2.6, front - 0.12) * CFrame.Angles(0, 0, math.rad(s * 18)),
				cloth
			)
		end
		for k = -1, 1 do
			gateGlow(
				ctx,
				model,
				"WarBannerClaw",
				Vector3.new(0.18, 2.4, 0.04),
				base * CFrame.new(x + k * 0.42, by + 0.2, front - 0.2) * CFrame.Angles(0, 0, math.rad(-18)),
				gate.rune,
				0.1
			)
		end
	elseif gate.theme == "crypt" then
		-- four small pinnacles round the bowl
		for _, c in { { -1, -1 }, { -1, 1 }, { 1, -1 }, { 1, 1 } } do
			gatePiece(
				ctx,
				model,
				"ObeliskPinnacle",
				Vector3.new(0.4, 1.6, 0.4),
				base * CFrame.new(x + c[1] * 1.05, top + 1.1, z + c[2] * 1.05) * CFrame.Angles(0, math.rad(45), 0),
				trim
			)
		end
	elseif gate.theme == "inferno" then
		-- obsidian spikes out of the cap's corners
		for _, c in { { -1, -1 }, { -1, 1 }, { 1, -1 }, { 1, 1 } } do
			local a = Vector3.new(x + c[1] * 1, top + 0.6, z + c[2] * 1)
			local cf, length = segment(a, a + Vector3.new(c[1] * 0.9, 2.2, c[2] * 0.9), true)
			gatePiece(ctx, model, "ObeliskSpike", Vector3.new(0.45, 0.45, length), base * cf, trim)
		end
	elseif gate.theme == "frost" then
		-- ice shards round the plinth
		for k = 0, 4 do
			local a = k * 72 + 20
			local r = 1.9
			local foot = Vector3.new(x + math.cos(math.rad(a)) * r, floor + 0.2, z + math.sin(math.rad(a)) * r)
			local cf, length = segment(
				foot,
				foot + Vector3.new(math.cos(math.rad(a)) * 0.8, 2.2 + (k % 2) * 1.1, math.sin(math.rad(a)) * 0.8),
				true
			)
			gatePiece(
				ctx,
				model,
				"ObeliskShard",
				Vector3.new(0.6, 0.6, length),
				base * cf,
				trim,
				{ Transparency = 0.12 }
			)
		end
	end
end

-- The crest over the lintel (the boss's theme). `top` = the lintel's top (gate frame y), `floor` = the floor's y.
local function gateCrest(ctx: Context, model: Model, base: CFrame, gate: any, top: number, floor: number)
	local G = Portals.GATE
	local L = G.lintel
	local stone, trim, metal = gate.stone, gate.trim, gate.metal
	local outer = G.hornX + G.horn / 2
	if gate.theme == "warcamp" then
		-- a palisade of sharpened stakes behind, two great bone tusks, the war shield with the green claw, iron spikes
		for k = -3, 3 do
			local h = 5 + (3 - math.abs(k)) * 0.9 + (k % 2) * 0.5
			local x = k * 2.1
			gatePiece(ctx, model, "Stake", Vector3.new(1.1, h, 1.1), base * CFrame.new(x, top + h / 2 - 0.4, 1.0), trim)
			gatePiece(
				ctx,
				model,
				"StakeTip",
				Vector3.new(0.78, 0.78, 1.1),
				base * CFrame.new(x, top + h - 0.4, 1.0) * CFrame.Angles(0, 0, math.rad(45)),
				trim
			)
		end
		local bone = { color = "#E6DCC2", material = "Marble" }
		for _, s in { -1, 1 } do
			hornChain(
				ctx,
				model,
				base,
				"Tusk",
				Vector3.new(s * G.hornX, top - 0.2, -0.3),
				s,
				{ 20, -8, -38, -68 },
				{ 3, 2.8, 2.6, 2.2 },
				{ 1.3, 0.45 },
				-0.15,
				bone
			)
			-- iron spikes out of the horns' outer sides
			for k = 0, 2 do
				gatePiece(
					ctx,
					model,
					"HornSpike",
					Vector3.new(2.4, 0.38, 0.38),
					base
						* CFrame.new(s * (outer + 0.9), floor + 4.5 + k * 4.2, -0.4)
						* CFrame.Angles(0, 0, math.rad(s * 22)),
					metal
				)
			end
		end
		local sy = top + 4.4
		local shield = gatePiece(
			ctx,
			model,
			"WarShield",
			Vector3.new(0.5, 6.2, 6.2),
			base * CFrame.new(0, sy, -0.4) * CFrame.Angles(0, math.rad(90), 0),
			trim
		)
		shield.Shape = Enum.PartType.Cylinder
		local rim = gatePiece(
			ctx,
			model,
			"WarShieldRim",
			Vector3.new(0.4, 6.9, 6.9),
			base * CFrame.new(0, sy, -0.1) * CFrame.Angles(0, math.rad(90), 0),
			metal
		)
		rim.Shape = Enum.PartType.Cylinder
		local boss =
			gatePiece(ctx, model, "WarShieldBoss", Vector3.new(1.3, 1.3, 1.3), base * CFrame.new(0, sy, -0.75), metal)
		boss.Shape = Enum.PartType.Ball
		for k = -1, 1 do
			gateGlow(
				ctx,
				model,
				"WarClaw",
				Vector3.new(0.34, 4.2 - math.abs(k) * 0.6, 0.06),
				base * CFrame.new(k * 1.35, sy + 0.1, -0.7) * CFrame.Angles(0, 0, math.rad(-20)),
				gate.rune,
				0.05
			)
		end
	elseif gate.theme == "crypt" then
		-- a pointed arch over the lintel (behind the row of skulls), its dark tympanum, a rose window of five petals,
		-- pinnacles on the horns, candles on the sill's corners
		local apex = top + 10.5
		local half = 5.6
		local dark = { color = "#16131C", material = "Slate" }
		for _, s in { -1, 1 } do
			local a, b = Vector3.new(s * half, top - 0.2, 0.9), Vector3.new(0, apex, 0.9)
			local cf, length = segment(a, b)
			gatePiece(ctx, model, "CryptArch", Vector3.new(1.4, 1.6, length + 1.2), base * cf, trim)
			local w = wedge(ctx, model, {
				Name = "CryptTympanum",
				Size = Vector3.new(0.4, apex - top, half),
				CFrame = base
					* CFrame.new(s * half / 2, top + (apex - top) / 2, 1.5)
					* CFrame.Angles(0, math.rad(-s * 90), 0),
				Color = hex(dark.color),
				Material = material(dark.material),
				CanCollide = false,
			})
			w.CastShadow = false
			-- the pinnacle on the horn: three shrinking diamonds and a spirit flame
			for k = 0, 2 do
				local size = 1.6 - k * 0.45
				gatePiece(
					ctx,
					model,
					"CryptPinnacle",
					Vector3.new(size, 1.9, size),
					base * CFrame.new(s * G.hornX, G.height + 0.95 + k * 1.9, 0) * CFrame.Angles(0, math.rad(45), 0),
					trim
				)
			end
			local orb = gateGlow(
				ctx,
				model,
				"CryptSpirit",
				Vector3.new(0.7, 0.7, 0.7),
				base * CFrame.new(s * G.hornX, G.height + 6.3, 0),
				gate.rune,
				0.1
			)
			orb.Shape = Enum.PartType.Ball
			-- candles on the sill's front corner
			for k = 0, 2 do
				local h = 0.8 + ((k * 7) % 3) * 0.3
				local cx = s * (G.sill.w / 2 - 0.5 - k * 0.45)
				local cz = G.sill.z - G.sill.d / 2 + 0.45 + (k % 2) * 0.3
				local sillTop = G.sill.y + G.sill.h / 2
				local candle = gatePiece(
					ctx,
					model,
					"Candle",
					Vector3.new(h, 0.32, 0.32),
					base * CFrame.new(cx, sillTop + h / 2, cz) * CFrame.Angles(0, 0, math.rad(90)),
					{ color = "#E8E0CC", material = "SmoothPlastic" }
				)
				candle.Shape = Enum.PartType.Cylinder
				local flame = gateGlow(
					ctx,
					model,
					"CandleFlame",
					Vector3.new(0.18, 0.34, 0.18),
					base * CFrame.new(cx, sillTop + h + 0.2, cz),
					"#FFC46E",
					0.05
				)
				flame.Shape = Enum.PartType.Ball
			end
		end
		local wy = top + 3.9
		local rim = gatePiece(
			ctx,
			model,
			"RoseRim",
			Vector3.new(0.5, 4.4, 4.4),
			base * CFrame.new(0, wy, 0.35) * CFrame.Angles(0, math.rad(90), 0),
			metal
		)
		rim.Shape = Enum.PartType.Cylinder
		local glass = gateGlow(
			ctx,
			model,
			"RoseGlass",
			Vector3.new(0.12, 3.7, 3.7),
			base * CFrame.new(0, wy, 0.05) * CFrame.Angles(0, math.rad(90), 0),
			gate.core.color,
			0.15
		)
		glass.Shape = Enum.PartType.Cylinder
		for k = 0, 4 do
			local a = math.rad(90 + k * 72)
			gatePiece(
				ctx,
				model,
				"RoseSpoke",
				Vector3.new(0.3, 1.8, 0.3),
				base
					* CFrame.new(math.cos(a) * 0.9, wy + math.sin(a) * 0.9, -0.05)
					* CFrame.Angles(0, 0, a - math.pi / 2),
				trim
			)
		end
		local eye =
			gatePiece(ctx, model, "RoseHeart", Vector3.new(0.8, 0.8, 0.8), base * CFrame.new(0, wy, -0.1), metal)
		eye.Shape = Enum.PartType.Ball
	elseif gate.theme == "inferno" then
		-- a crown of obsidian spikes with lava cores, a molten seam and drips under the lintel, cracks of lava down the
		-- horns' sides and a lava trough before the sill
		local origin = Vector3.new(0, top - 1, 0)
		for k = -4, 4 do
			local th = math.rad(k * 17)
			local length = 7.2 - math.abs(k) * 0.55 + (if k % 2 == 0 then 1.4 else 0)
			local dir = Vector3.new(math.sin(th), math.cos(th), 0)
			local a = origin + dir * 1.2
			local b = a + dir * length
			local cf, len = segment(a, b, true)
			gatePiece(ctx, model, "CrownSpike", Vector3.new(1.05, 1.05, len), base * cf, trim)
			local tipCf, tipLen = segment(b - dir * 0.3, b + dir * 1.6, true)
			gatePiece(ctx, model, "CrownTip", Vector3.new(0.55, 0.55, tipLen), base * tipCf, trim)
			local coreCf, coreLen =
				segment(a + dir * 0.6 + Vector3.new(0, 0, -0.62), b - dir * 0.8 + Vector3.new(0, 0, -0.62))
			gateGlow(ctx, model, "CrownLava", Vector3.new(0.16, 0.06, coreLen), base * coreCf, "#FF8A1A", 0.05)
		end
		gateGlow(
			ctx,
			model,
			"LavaSeam",
			Vector3.new(L.w - 1.2, 0.2, 0.1),
			base * CFrame.new(0, L.y - L.h / 2 + 0.1, -L.d / 2 - 0.06),
			"#FF7A1A",
			0
		)
		for k = -2, 2 do
			local h = 0.7 + ((k + 2) % 2) * 0.5
			gateGlow(
				ctx,
				model,
				"LavaDrip",
				Vector3.new(0.3, h, 0.3),
				base * CFrame.new(k * 1.8, L.y - L.h / 2 - h / 2, -L.d / 2 + 0.25 - 0.32),
				"#FFA040",
				0.05
			)
		end
		for _, s in { -1, 1 } do
			for k = 0, 3 do
				gateGlow(
					ctx,
					model,
					"LavaCrack",
					Vector3.new(0.08, 3.4, 0.22),
					base
						* CFrame.new(s * (outer + 0.04), floor + 2.6 + k * 3.2, -0.6 + (k % 2) * 1.0)
						* CFrame.Angles(math.rad((k % 2 * 2 - 1) * 24), 0, 0),
					"#FF7A1A",
					0.05
				)
			end
		end
		local sillFront = G.sill.z - G.sill.d / 2
		local tz = sillFront - 0.7
		gateGlow(
			ctx,
			model,
			"LavaTrough",
			Vector3.new(9, 0.12, 1),
			base * CFrame.new(0, floor + 0.08, tz),
			"#FF6A10",
			0
		)
		for _, dz in { -0.62, 0.62 } do
			gatePiece(
				ctx,
				model,
				"TroughRim",
				Vector3.new(9.8, 0.35, 0.25),
				base * CFrame.new(0, floor + 0.12, tz + dz),
				stone
			)
		end
	elseif gate.theme == "frost" then
		-- the frost dragon's brow over the lintel: the skull, the angry ridges, the glowing eyes, the great horns
		-- sweeping back, a row of ice fangs hanging over the door and ice crystals at the horns' feet
		local bone = { color = "#DCE6EE", material = "Marble" }
		gatePiece(ctx, model, "DragonSkull", Vector3.new(9.4, 3, 3.6), base * CFrame.new(0, top + 1.5, 0.4), stone)
		local brow = wedge(ctx, model, {
			Name = "DragonBrow",
			Size = Vector3.new(6.4, 1.8, 3.2),
			CFrame = base * CFrame.new(0, top + 3.9, 0.6),
			Color = hex(stone.color),
			Material = material(stone.material),
			CanCollide = false,
		})
		brow.CastShadow = false
		for _, s in { -1, 1 } do
			gatePiece(
				ctx,
				model,
				"DragonRidge",
				Vector3.new(3.8, 0.9, 1.3),
				base * CFrame.new(s * 2.4, top + 2.7, -1.25) * CFrame.Angles(0, 0, math.rad(-s * 14)),
				stone
			)
			gateGlow(
				ctx,
				model,
				"DragonEye",
				Vector3.new(1.1, 0.42, 0.12),
				base * CFrame.new(s * 2.3, top + 1.85, -1.85) * CFrame.Angles(0, 0, math.rad(-s * 12)),
				gate.rune,
				0
			)
			hornChain(
				ctx,
				model,
				base,
				"DragonHorn",
				Vector3.new(s * 4.2, top + 2.6, 0.6),
				s,
				{ 30, 52, 74, 96, 116 },
				{ 3.2, 3, 2.7, 2.3, 1.9 },
				{ 1.5, 0.45 },
				0.45,
				bone
			)
			-- ice crystals at the horn's foot
			for k = 0, 4 do
				local a = math.rad(k * 61 + 15)
				local foot = Vector3.new(s * (outer + 0.9 + math.cos(a) * 0.6), floor - 0.2, -0.6 + math.sin(a) * 0.9)
				local tip = foot + Vector3.new(s * (0.6 + (k % 2) * 0.5), 2.6 + ((k * 5) % 3) * 1.1, math.sin(a) * 0.4)
				local cf, length = segment(foot, tip, true)
				local w = 0.9 + (k % 3) * 0.3
				gatePiece(ctx, model, "IceCrystal", Vector3.new(w, w, length), base * cf, trim, { Transparency = 0.12 })
			end
		end
		-- the fangs: the canines at the ends are the longest
		for k = -3, 3 do
			local length = if math.abs(k) == 3 then 3 else 1.4 + (k % 2) * 0.5
			local x = k * 1.38
			local a = Vector3.new(x, L.y - L.h / 2 + 0.1, -L.d / 2 - 0.45)
			local cf, len = segment(a, a - Vector3.new(0, length, 0), true)
			gatePiece(ctx, model, "IceFang", Vector3.new(0.6, 0.6, len), base * cf, trim, { Transparency = 0.08 })
		end
	end
end

=======
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
function Prefabs.dungeonGate(ctx: Context, region: string, x: number, z: number, rot: number?): Model
	local base = seatedBase(ctx, x, z, rot)
	local model = newModel(ctx, `Dungeon_{region}`, ctx.folder)
	local G = Portals.GATE
	local door = G.door
<<<<<<< HEAD
	-- 2026-12-13: the boss's theme (Data/BossGates); an unknown region keeps the old basalt and crimson
	local gate = BossGates.get(region)
	local stoneColor = if gate then gate.stone.color else GATE_STONE
	local stoneMaterial = if gate then material(gate.stone.material) else Enum.Material.Basalt
	local runeColor = if gate then gate.rune else GATE_RUNE
=======
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
	-- the horns from three studs under the ground to just over the lintel, their caps sloping up towards the door, the
	-- gate `height` tall in all (the frames of the boss caves hang their teeth and skulls over it)
	local top = G.lintel.y + G.lintel.h / 2
	for _, side in { -1, 1 } do
		part(ctx, model, {
			Name = "Horn",
			Size = Vector3.new(G.horn, top + 3, G.horn),
			CFrame = base * CFrame.new(side * Portals.GATE.hornX, (top - 3) / 2, 0),
<<<<<<< HEAD
			Color = hex(stoneColor),
			Material = stoneMaterial,
=======
			Color = hex(GATE_STONE),
			Material = Enum.Material.Basalt,
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
			CanQuery = true,
		})
		wedge(ctx, model, {
			Name = "HornTip",
			Size = Vector3.new(G.horn, G.height - top, G.horn),
			CFrame = base
				* CFrame.new(side * G.hornX, (top + G.height) / 2, 0)
				* CFrame.Angles(0, math.rad(-side * 90), 0),
<<<<<<< HEAD
			Color = hex(stoneColor),
			Material = stoneMaterial,
=======
			Color = hex(GATE_STONE),
			Material = Enum.Material.Basalt,
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
			CanCollide = false,
		})
		-- the ember rim down the horn's outer front edge and three runes up its face, a dim light from the rim
		local rim = Portals.GATE.rim
		local front = -G.horn / 2 - rim.d / 2
		local glow = part(ctx, model, {
			Name = "HornRim",
			Size = Vector3.new(rim.w, top - 0.6, rim.d),
			CFrame = base * CFrame.new(side * (G.hornX + G.horn / 2 - rim.w / 2), top / 2 + 0.2, front),
<<<<<<< HEAD
			Color = hex(runeColor),
=======
			Color = hex(GATE_RUNE),
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
			Material = Enum.Material.Neon,
			Transparency = rim.t,
			CanCollide = false,
		})
<<<<<<< HEAD
		light(glow, runeColor, rim.light, rim.brightness)
=======
		light(glow, GATE_RUNE, rim.light, rim.brightness)
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
		for k = 0, 2 do
			part(ctx, model, {
				Name = "HornRune",
				Size = Vector3.new(0.45, 1, rim.d),
				CFrame = base
					* CFrame.new(side * G.hornX, 4 + k * 4, front)
					* CFrame.Angles(0, 0, math.rad((k % 2 * 2 - 1) * 18)),
<<<<<<< HEAD
				Color = hex(runeColor),
=======
				Color = hex(GATE_RUNE),
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
				Material = Enum.Material.Neon,
				Transparency = rim.t,
				CanCollide = false,
			})
		end
	end
	local L = Portals.GATE.lintel
	part(ctx, model, {
		Name = "Lintel",
		Size = Vector3.new(L.w, L.h, L.d),
		CFrame = base * CFrame.new(0, L.y, 0),
<<<<<<< HEAD
		Color = hex(stoneColor),
		Material = stoneMaterial,
=======
		Color = hex(GATE_STONE),
		Material = Enum.Material.Basalt,
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
	})
	part(ctx, model, {
		Name = "Threshold",
		Size = Vector3.new(Portals.GATE.sill.w, G.sill.h, G.sill.d),
		CFrame = base * CFrame.new(0, G.sill.y, G.sill.z),
<<<<<<< HEAD
		Color = hex(stoneColor),
		Material = stoneMaterial,
	})
	local doorColor = if gate then gate.core.color else "#B8322A"
=======
		Color = hex(GATE_STONE),
		Material = Enum.Material.Basalt,
	})
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
	local slab = part(ctx, model, {
		Name = "Door",
		Size = Vector3.new(Portals.GATE.door.w, door.h, door.d),
		CFrame = base * CFrame.new(0, door.y, 0),
<<<<<<< HEAD
		Color = hex(doorColor),
=======
		Color = hex("#B8322A"),
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
		Material = Enum.Material.Neon,
		Transparency = 0.1,
		CanCollide = true,
	})
	slab.CanQuery = true
<<<<<<< HEAD
	light(slab, if gate then gate.light else "#D64A3E", 26, 1.6)
=======
	light(slab, "#D64A3E", 26, 1.6)
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
	-- the door breathes on the client (W31)
	slab:SetAttribute("Fx", "glow")
	CollectionService:AddTag(slab, "TownFx")
	-- owner 2026-11-01 ("the old broken look of the teleport" at the boss attempt: a flat red slab with bands and a ring of
	-- runes): the door stays the invisible trigger and wall, in it the look of every portal in the boss's crimson, on a
	-- dark back so the swirl reads
	part(ctx, model, {
		Name = "DoorBack",
		Size = Vector3.new(door.w, door.h, 0.2),
		CFrame = base * CFrame.new(0, door.y, door.d / 2 + 0.1),
		Color = hex("#120A0A"),
		Material = Enum.Material.Basalt,
		CanCollide = false,
	})
<<<<<<< HEAD
	portalLook(ctx, model, slab, if gate then BossGates.palette(region) else Portals.LOOK.gate)
	if gate then
		local sparkles = slab:FindFirstChild("Sparkles", true)
		if sparkles and sparkles:IsA("ParticleEmitter") then
			sparkles.Color = ColorSequence.new(hex(gate.sparkle))
		end
		-- the floor in the gate's frame: the sill's top less its rise over the voxel floor
		local floor = G.sill.y + G.sill.h / 2 - G.rise
		for _, side in { -1, 1 } do
			gateObelisk(ctx, model, base, floor, side, gate)
		end
		gateCrest(ctx, model, base, gate, top, floor)
		model:SetAttribute("GateTheme", gate.theme)
		model:SetAttribute("GateBoss", gate.boss)
	end
=======
	portalLook(ctx, model, slab, Portals.LOOK.gate)
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
	model.PrimaryPart = slab
	model:SetAttribute("DungeonRegion", region)
	CollectionService:AddTag(model, "DungeonEntrance")
	Build.icon(ctx, "dungeon", x, z, region)
	return model
end

return Prefabs
