--!strict
-- 2026-12-15 pvp_pojedynek (audit pvp_strefy P4): the look of a duel in place (DuelService, Logic/DuelSpot), in the
-- "cool dusk" style (docs/wyglad/STYL.md: the warm light is the brightest thing in the frame, nothing else saturated).
-- On the ground: a dashed ring of lantern-amber Neon on the ring's edge, following the terrain, and twelve gold rune
-- marks just inside it; on the edge, square to the line between the fighters, a banner on an iron pole: navy cloth
-- with a gold edge and the gold rhomb of the herald, a lantern finial with a warm light. It rises from the ground when
-- the challenge is accepted, flares when the fight starts and fades away when the duel ends (then it is destroyed).
-- Nothing collides, nothing is queryable (clicks, camera and floor rays look through it), nothing fires touch events.

local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local DuelRing = {}

local AMBER = Color3.fromHex("#FFB35C") -- windows, lanterns (STYL: Neon)
local LIGHT = Color3.fromRGB(255, 186, 110)
local GOLD = Color3.fromHex("#C9A050") -- the herald's gold
local NAVY = Color3.fromHex("#1E2A44") -- banner cloth
local IRON = Color3.fromHex("#1E1E22") -- poles, fittings

local SEGMENTS = 36 -- the dashes of the edge
local DASH = 0.62 -- the share of each segment's arc that is drawn
local RUNES = 12
local EDGE_ALPHA = 0.2
local RUNE_ALPHA = 0.35
local FOLDER = "Vaelthorn_DuelRings"

-- `floorAt(dx, dz)` = the ground under the ring's centre + (dx, 0, dz) in world space.
export type FloorAt = (dx: number, dz: number) -> Vector3

local function folder(): Folder
	local existing = Workspace:FindFirstChild(FOLDER)
	if existing and existing:IsA("Folder") then
		return existing
	end
	local f = Instance.new("Folder")
	f.Name = FOLDER
	f.Parent = Workspace
	return f
end

local function part(model: Instance, props: { [string]: any }): Part
	local p = Instance.new("Part")
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	for key, value in props do
		(p :: any)[key] = value
	end
	p.Parent = model
	return p
end

-- The dashed edge: each dash a flat Neon strip from one ground point to the next, lifted a little over the ground.
local function edge(model: Model, radius: number, floorAt: FloorAt)
	for i = 0, SEGMENTS - 1 do
		local a0 = i / SEGMENTS * math.pi * 2
		local a1 = a0 + DASH / SEGMENTS * math.pi * 2
		local p0 = floorAt(math.cos(a0) * radius, math.sin(a0) * radius) + Vector3.new(0, 0.14, 0)
		local p1 = floorAt(math.cos(a1) * radius, math.sin(a1) * radius) + Vector3.new(0, 0.14, 0)
		local length = (p1 - p0).Magnitude
		if length > 0.1 then
			part(model, {
				Name = "RingEdge",
				Size = Vector3.new(0.7, 0.18, length),
				CFrame = CFrame.lookAt((p0 + p1) / 2, p1),
				Color = AMBER,
				Material = Enum.Material.Neon,
				Transparency = EDGE_ALPHA,
			})
		end
	end
end

-- The rune marks: a small gold rhomb and a short radial tick, every 30 degrees, 1.8 studs inside the edge.
local function runes(model: Model, radius: number, floorAt: FloorAt)
	for i = 0, RUNES - 1 do
		local a = (i + 0.5) / RUNES * math.pi * 2
		local r = radius - 1.8
		local at = floorAt(math.cos(a) * r, math.sin(a) * r) + Vector3.new(0, 0.12, 0)
		local out = Vector3.new(math.cos(a), 0, math.sin(a))
		local base = CFrame.lookAt(at, at + out)
		part(model, {
			Name = "RingRune",
			Size = Vector3.new(0.75, 0.16, 0.75),
			CFrame = base * CFrame.Angles(0, math.rad(45), 0),
			Color = GOLD,
			Material = Enum.Material.Neon,
			Transparency = RUNE_ALPHA,
		})
		part(model, {
			Name = "RingRune",
			Size = Vector3.new(0.22, 0.14, 1.3),
			CFrame = base * CFrame.new(0, 0, 1.2),
			Color = GOLD,
			Material = Enum.Material.Neon,
			Transparency = RUNE_ALPHA,
		})
	end
end

-- The banner: `at` is the ground on the edge, `face` the point it faces (the ring's centre).
local function banner(model: Model, at: Vector3, face: Vector3)
	local flatFace = Vector3.new(face.X, at.Y, face.Z)
	local base = if (flatFace - at).Magnitude > 0.1 then CFrame.lookAt(at, flatFace) else CFrame.new(at)
	part(model, {
		Name = "BannerFoot",
		Size = Vector3.new(1.3, 0.5, 1.3),
		CFrame = base * CFrame.new(0, 0.25, 0),
		Color = IRON,
		Material = Enum.Material.SmoothPlastic,
	})
	part(model, {
		Name = "BannerPole",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(10, 0.4, 0.4),
		CFrame = base * CFrame.new(0, 5.2, 0) * CFrame.Angles(0, 0, math.rad(90)),
		Color = IRON,
		Material = Enum.Material.SmoothPlastic,
	})
	part(model, {
		Name = "BannerBar",
		Size = Vector3.new(3.6, 0.3, 0.3),
		CFrame = base * CFrame.new(0, 9.4, -0.3),
		Color = IRON,
		Material = Enum.Material.SmoothPlastic,
	})
	-- the cloth hangs from the bar towards the ring (local -Z), the rhomb on both faces
	local cloth = base * CFrame.new(0, 7.1, -0.35)
	part(model, {
		Name = "BannerCloth",
		Size = Vector3.new(3.1, 4.4, 0.12),
		CFrame = cloth,
		Color = NAVY,
		Material = Enum.Material.Fabric,
	})
	part(model, {
		Name = "BannerHem",
		Size = Vector3.new(3.1, 0.32, 0.16),
		CFrame = cloth * CFrame.new(0, -2.25, 0),
		Color = GOLD,
		Material = Enum.Material.SmoothPlastic,
	})
	for _, side in { -1, 1 } do
		part(model, {
			Name = "BannerRhomb",
			Size = Vector3.new(1.25, 1.25, 0.06),
			CFrame = cloth * CFrame.new(0, 0.3, side * 0.09) * CFrame.Angles(0, 0, math.rad(45)),
			Color = GOLD,
			Material = Enum.Material.SmoothPlastic,
		})
	end
	local finial = part(model, {
		Name = "BannerLantern",
		Shape = Enum.PartType.Ball,
		Size = Vector3.new(0.8, 0.8, 0.8),
		CFrame = base * CFrame.new(0, 10.5, 0),
		Color = AMBER,
		Material = Enum.Material.Neon,
	})
	local light = Instance.new("PointLight")
	light.Color = LIGHT
	light.Range = 18
	light.Brightness = 1.6
	light.Shadows = false
	light.Parent = finial
end

local function tweenAll(model: Instance, seconds: number, target: (p: BasePart) -> number)
	local info = TweenInfo.new(seconds, Enum.EasingStyle.Sine, Enum.EasingDirection.Out)
	for _, child in model:GetDescendants() do
		if child:IsA("BasePart") then
			TweenService:Create(child, info, { Transparency = target(child) }):Play()
		end
	end
end

local function restAlpha(p: BasePart): number
	local a = p:GetAttribute("RestAlpha")
	return if type(a) == "number" then a else 0
end

-- Builds the ring of radius `radius` around `centre` (the ground) with its banner at `bannerAt` (the ground on the
-- edge); it fades in. Returns the model (in Workspace.Vaelthorn_DuelRings).
function DuelRing.build(name: string, centre: Vector3, radius: number, floorAt: FloorAt, bannerAt: Vector3): Model
	local model = Instance.new("Model")
	model.Name = name
	edge(model, radius, floorAt)
	runes(model, radius, floorAt)
	banner(model, bannerAt, centre)
	for _, child in model:GetDescendants() do
		if child:IsA("BasePart") then
			child:SetAttribute("RestAlpha", child.Transparency)
			child.Transparency = 1
		end
	end
	model.Parent = folder()
	tweenAll(model, 0.6, restAlpha)
	return model
end

-- The fight begins: the edge and the runes flare to full and settle back.
function DuelRing.flare(model: Model)
	for _, child in model:GetChildren() do
		if child:IsA("BasePart") and (child.Name == "RingEdge" or child.Name == "RingRune") then
			child.Transparency = 0
			TweenService:Create(child, TweenInfo.new(0.8, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
				Transparency = restAlpha(child),
			}):Play()
		end
	end
end

-- The duel ended: everything fades out over `seconds`, then the model is destroyed.
function DuelRing.fade(model: Model, seconds: number)
	tweenAll(model, seconds, function()
		return 1
	end)
	for _, child in model:GetDescendants() do
		if child:IsA("PointLight") then
			TweenService:Create(child, TweenInfo.new(seconds), { Brightness = 0 }):Play()
		end
	end
	task.delay(seconds + 0.1, function()
		model:Destroy()
	end)
end

return DuelRing
