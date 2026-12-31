--!strict
-- Q-zasadzki (2026-12-16): the looks of an escort with ambushes, server-built (seen by everyone):
--   * the covered wagon of an escort `wagon` (ReplicatedStorage.Assets.Npcs.quest_wagon replaces the procedural one when
--     the owner adds a model: its pivot at the bottom centre, its front towards -Z). It never collides and is never hit by
--     rays; CompanionService rolls it along the companion's trail (moveTo: a short linear tween per tick with a little
--     sway), the horse in front keeps upright when the wagon is overturned at an ambush (tip: the same model on its side,
--     with a cloud of dust)
--   * the health bar over the escorted body during a fight (newBar / setBar; a number, no words: one bar for every
--     language)
--   * the cover pieces of an ambush (bushes, sand mounds or boulders) and their burst when a foe jumps out (burst)

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local MountLook = require(ReplicatedStorage.Shared.Util.MountLook)

local QuestWagon = {}

local WOOD = Color3.fromHex("#6B4A2B")
local DARK = Color3.fromHex("#3A2A1A")
local CANVAS = Color3.fromHex("#D8CBA8")
local HALF_WIDTH = 2.6 -- the wagon tips over its left edge
QuestWagon.HORSE_AHEAD = 8.5 -- studs from the wagon's centre to the horse's
local OVERLAP = 1.25 -- a step's tween runs on past the next step's start: no halt between two steps
local TIP_ANGLE = math.rad(78)
local TIP_SECONDS = 0.55

export type Wagon = {
	model: Model,
	root: BasePart, -- the wagon (rotates when tipped)
	horse: BasePart?, -- the horse's root "HorseRoot" (always upright)
	at: CFrame, -- the upright ground pivot it stands on / rolls to
	tipped: boolean,
	sway: number,
	horseAt: CFrame?, -- where the horse stepped last
}

export type Bar = { gui: BillboardGui, fill: Frame, label: TextLabel }

local function rootPart(model: Model, name: string, cf: CFrame): BasePart
	local root = Instance.new("Part")
	root.Name = name
	root.Size = Vector3.new(1, 1, 1)
	root.Transparency = 1
	root.Anchored = true
	root.CanCollide = false
	root.CanQuery = false
	root.CanTouch = false
	root.CFrame = cf
	root.Parent = model
	return root
end

local function piece(
	model: Model,
	root: BasePart,
	name: string,
	size: Vector3,
	offset: CFrame,
	color: Color3,
	material: Enum.Material,
	shape: Enum.PartType?
): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Shape = shape or Enum.PartType.Block
	p.Size = size
	p.Color = color
	p.Material = material
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Anchored = false
	p.Massless = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = size.Magnitude > 4
	p.CFrame = root.CFrame * offset
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = root
	weld.Part1 = p
	weld.Parent = p
	p.Parent = model
	return p
end

-- The procedural covered wagon around `root` (its ground pivot) .
local function buildWagon(model: Model, root: BasePart)
	local Wood, Fabric = Enum.Material.WoodPlanks, Enum.Material.Fabric
	piece(model, root, "Bed", Vector3.new(5, 0.6, 9), CFrame.new(0, 2.3, 0), WOOD, Wood)
	piece(model, root, "SideL", Vector3.new(0.3, 1.2, 9), CFrame.new(-2.4, 3.1, 0), WOOD, Wood)
	piece(model, root, "SideR", Vector3.new(0.3, 1.2, 9), CFrame.new(2.4, 3.1, 0), WOOD, Wood)
	piece(model, root, "Back", Vector3.new(5, 1.2, 0.3), CFrame.new(0, 3.1, 4.4), WOOD, Wood)
	-- the canvas over the hoops: a half cylinder along the wagon (a cylinder's axis is X: turned to Z)
	piece(
		model,
		root,
		"Canvas",
		Vector3.new(7.6, 4.8, 4.8),
		CFrame.new(0, 3.9, 0.4) * CFrame.Angles(0, math.rad(90), 0),
		CANVAS,
		Fabric,
		Enum.PartType.Cylinder
	)
	for i, z in { -3.2, 0.4, 4 } do
		piece(
			model,
			root,
			`Hoop{i}`,
			Vector3.new(0.3, 5, 5),
			CFrame.new(0, 3.9, z) * CFrame.Angles(0, math.rad(90), 0),
			DARK,
			Enum.Material.Wood,
			Enum.PartType.Cylinder
		)
	end
	for i, p in
		{
			Vector3.new(-2.75, 1.4, -3),
			Vector3.new(2.75, 1.4, -3),
			Vector3.new(-2.75, 1.4, 3),
			Vector3.new(2.75, 1.4, 3),
		}
	do
		piece(
			model,
			root,
			`Wheel{i}`,
			Vector3.new(0.45, 2.8, 2.8),
			CFrame.new(p),
			DARK,
			Enum.Material.Wood,
			Enum.PartType.Cylinder
		)
	end
	piece(model, root, "Crate", Vector3.new(1.6, 1.6, 1.6), CFrame.new(-1.1, 3.4, 3.2), WOOD, Wood)
	piece(model, root, "Sack", Vector3.new(1.4, 1.1, 1.6), CFrame.new(1.2, 3.2, 3.3), CANVAS, Fabric)
	piece(model, root, "ShaftL", Vector3.new(0.2, 0.2, 5.4), CFrame.new(-1.3, 2.4, -7), WOOD, Enum.Material.Wood)
	piece(model, root, "ShaftR", Vector3.new(0.2, 0.2, 5.4), CFrame.new(1.3, 2.4, -7), WOOD, Enum.Material.Wood)
end

-- 2026-12-31 (owner: "the horse that pulls the wagon has funny animations"): it was a mule of blocks that slid along on
-- stiff legs. Now the game's own bay horse (Util/MountLook), welded to the horse's root; its legs and head move on the
-- clients (AnimationController.stepMounts) at the speed in the root's attribute `Speed`.
local function buildHorse(model: Model, root: BasePart)
	local horse, seat = MountLook.build("mount_horse", 1)
	if not horse or not seat or not horse.PrimaryPart then
		return
	end
	-- a rider's root 1 + hipHeight over the ground puts the hooves on it (Logic/Mounts.seat)
	horse:PivotTo(
		root.CFrame * CFrame.new(0, 1 + seat.hipHeight, 0) * CFrame.new(seat.offset[1], seat.offset[2], seat.offset[3])
	)
	local primary = horse.PrimaryPart
	if horse:GetAttribute("MountRig") == "static" then
		for _, part in horse:GetDescendants() do
			if part:IsA("BasePart") and part ~= primary then
				local hold = Instance.new("WeldConstraint")
				hold.Part0, hold.Part1 = primary, part
				hold.Parent = part
			end
		end
	end
	local weld = Instance.new("Weld")
	weld.Name = "HorseWeld"
	weld.Part0, weld.Part1 = root, primary
	weld.C0 = root.CFrame:ToObjectSpace(primary.CFrame)
	weld.Parent = horse
	horse.Parent = model
end

-- The owner's model (Assets.Npcs.quest_wagon): welded to the root at its pivot.
local function customWagon(model: Model, root: BasePart): boolean
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local npcAssets = assets and assets:FindFirstChild("Npcs")
	local custom = npcAssets and npcAssets:FindFirstChild("quest_wagon")
	if not custom or not custom:IsA("Model") then
		return false
	end
	local clone = custom:Clone()
	clone:PivotTo(root.CFrame)
	for _, part in clone:GetDescendants() do
		if part:IsA("BasePart") then
			part.Anchored = false
			part.Massless = true
			part.CanCollide = false
			part.CanQuery = false
			part.CanTouch = false
			local weld = Instance.new("WeldConstraint")
			weld.Part0 = root
			weld.Part1 = part
			weld.Parent = part
		end
	end
	clone.Parent = model
	return true
end

local function dustEmitter(parent: BasePart, color: Color3): ParticleEmitter
	local dust = Instance.new("ParticleEmitter")
	dust.Name = "Dust"
	dust.Color = ColorSequence.new(color)
	dust.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.35),
		NumberSequenceKeypoint.new(1, 1),
	})
	dust.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1.5), NumberSequenceKeypoint.new(1, 4.5) })
	dust.Lifetime = NumberRange.new(1, 1.8)
	dust.Speed = NumberRange.new(4, 9)
	dust.SpreadAngle = Vector2.new(80, 80)
	dust.Drag = 3
	dust.Rate = 0
	dust.EmissionDirection = Enum.NormalId.Top
	dust.Parent = parent
	return dust
end

-- A wagon standing upright on the ground pivot `at` (front -Z) under `parent`.
function QuestWagon.new(parent: Instance, at: CFrame, name: string?): Wagon
	local model = Instance.new("Model")
	model.Name = name or "QuestWagon"
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	local root = rootPart(model, "WagonRoot", at)
	local horse: BasePart? = nil
	if not customWagon(model, root) then
		local h = rootPart(model, "HorseRoot", at * CFrame.new(0, 0, -QuestWagon.HORSE_AHEAD))
		h:SetAttribute("Speed", 0)
		buildWagon(model, root)
		buildHorse(model, h)
		horse = h
	end
	dustEmitter(root, Color3.fromHex("#B8A37E"))
	model.PrimaryPart = root
	model.Parent = parent
	return { model = model, root = root, horse = horse, at = at, tipped = false, sway = 0 }
end

local function placed(wagon: Wagon, at: CFrame): CFrame
	if wagon.tipped then
		return at * CFrame.new(-HALF_WIDTH, 0, 0) * CFrame.Angles(0, 0, TIP_ANGLE) * CFrame.new(HALF_WIDTH, 0, 0)
	end
	return at
end

local function tween(part: BasePart, cf: CFrame, seconds: number, style: Enum.EasingStyle?)
	if seconds <= 0 then
		part.CFrame = cf
		return
	end
	TweenService:Create(part, TweenInfo.new(seconds, style or Enum.EasingStyle.Linear), { CFrame = cf }):Play()
end

-- The horse's speed for the clients' walk (half studs per second: no write for every small change).
local function setSpeed(horse: BasePart, speed: number)
	horse:SetAttribute("Speed", math.floor(math.min(speed, 24) * 2 + 0.5) / 2)
end

-- Rolls to the upright ground pivot `at` over `seconds` (a linear tween; `moving` adds a little side to side sway);
-- `horseAt` = where its horse steps to (nil = straight before the wagon).
function QuestWagon.moveTo(wagon: Wagon, at: CFrame, seconds: number, moving: boolean, horseAt: CFrame?)
	wagon.at = at
	local swayed = at
	if moving and not wagon.tipped then
		wagon.sway += 1
		swayed = at * CFrame.Angles(0, 0, math.rad(0.9) * math.sin(wagon.sway * 1.7))
	end
	tween(wagon.root, placed(wagon, swayed), seconds * OVERLAP)
	local horse = wagon.horse
	if horse then
		local to = horseAt or at * CFrame.new(0, 0, -QuestWagon.HORSE_AHEAD)
		local last = wagon.horseAt or to
		wagon.horseAt = to
		local speed = if moving and seconds > 0 then (to.Position - last.Position).Magnitude / seconds else 0
		setSpeed(horse, speed)
		tween(horse, to, seconds * OVERLAP)
	end
end

-- The horse stands (the wagon no longer rolls).
function QuestWagon.halt(wagon: Wagon)
	if wagon.horse then
		setSpeed(wagon.horse, 0)
	end
end

-- Puts it on `at` at once (it was far from there: a jump of the companion, a checkpoint).
function QuestWagon.snap(wagon: Wagon, at: CFrame)
	QuestWagon.moveTo(wagon, at, 0, false)
end

-- Overturned on its left side (`on`) or back on its wheels, with a cloud of dust.
function QuestWagon.tip(wagon: Wagon, on: boolean)
	if wagon.tipped == on then
		return
	end
	wagon.tipped = on
	QuestWagon.halt(wagon)
	tween(
		wagon.root,
		placed(wagon, wagon.at),
		TIP_SECONDS,
		if on then Enum.EasingStyle.Bounce else Enum.EasingStyle.Quad
	)
	local dust = wagon.root:FindFirstChild("Dust")
	if dust and dust:IsA("ParticleEmitter") then
		task.delay(if on then TIP_SECONDS * 0.6 else 0, function()
			if dust.Parent then
				dust:Emit(on and 40 or 18)
			end
		end)
	end
end

function QuestWagon.destroy(wagon: Wagon)
	wagon.model:Destroy()
end

-- Bar -------------------------------------------------------------------------------------------------------------------

-- A health bar `lift` studs over `adornee` (parented to it; gone with it).
function QuestWagon.newBar(adornee: BasePart, lift: number): Bar
	local gui = Instance.new("BillboardGui")
	gui.Name = "AmbushBar"
	gui.Adornee = adornee
	gui.Size = UDim2.fromOffset(150, 18)
	gui.StudsOffsetWorldSpace = Vector3.new(0, lift, 0)
	gui.AlwaysOnTop = true
	gui.MaxDistance = 140
	gui.LightInfluence = 0
	local back = Instance.new("Frame")
	back.Size = UDim2.fromScale(1, 1)
	back.BackgroundColor3 = Color3.fromHex("#1E1812")
	back.BackgroundTransparency = 0.2
	back.BorderSizePixel = 0
	back.Parent = gui
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0, 4)
	corner.Parent = back
	local stroke = Instance.new("UIStroke")
	stroke.Color = Color3.fromHex("#C9A45C")
	stroke.Thickness = 1.5
	stroke.Parent = back
	local fill = Instance.new("Frame")
	fill.Name = "Fill"
	fill.Position = UDim2.fromOffset(2, 2)
	fill.Size = UDim2.new(1, -4, 1, -4)
	fill.BackgroundColor3 = Color3.fromHex("#7FB04A")
	fill.BorderSizePixel = 0
	fill.Parent = back
	local fillCorner = Instance.new("UICorner")
	fillCorner.CornerRadius = UDim.new(0, 3)
	fillCorner.Parent = fill
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, 1)
	label.Font = Enum.Font.GothamBold
	label.TextScaled = true
	label.TextColor3 = Color3.new(1, 1, 1)
	label.TextStrokeTransparency = 0.4
	label.Text = "100%"
	label.ZIndex = 2
	label.Parent = back
	gui.Parent = adornee
	return { gui = gui, fill = fill, label = label }
end

-- Shows `percent` (0..100): the fill shrinks and turns from green through amber to red.
function QuestWagon.setBar(bar: Bar, percent: number)
	local share = math.clamp(percent / 100, 0, 1)
	bar.fill.Size = UDim2.new(share, -4, 1, -4)
	bar.fill.BackgroundColor3 = if share > 0.6
		then Color3.fromHex("#7FB04A")
		elseif share > 0.3 then Color3.fromHex("#D9A33A")
		else Color3.fromHex("#C4452F")
	bar.label.Text = `{math.floor(percent + 0.5)}%`
end

-- Cover -----------------------------------------------------------------------------------------------------------------

local COVER_LOOK = {
	bush = { color = Color3.fromHex("#4E6B2E"), material = Enum.Material.Grass, dust = Color3.fromHex("#6E8A3E") },
	sand = { color = Color3.fromHex("#C9A86A"), material = Enum.Material.Sand, dust = Color3.fromHex("#D8BE84") },
	rock = { color = Color3.fromHex("#77706A"), material = Enum.Material.Slate, dust = Color3.fromHex("#9A938A") },
}

-- One cover piece standing on the ground point `ground` (a few round shapes; never collides).
function QuestWagon.cover(parent: Instance, ground: Vector3, kind: string, seed: number): Model
	local look = (COVER_LOOK :: any)[kind] or COVER_LOOK.bush
	local model = Instance.new("Model")
	model.Name = "AmbushCover"
	local shapes: { { number } } = if kind == "sand"
		then { { 0, 0.4, 0, 7, 2.2, 5 }, { 1.6, 0.6, 1, 4, 2.4, 3.4 } }
		elseif kind == "rock" then { { 0, 1.4, 0, 4.4, 3.4, 3.8 }, { 1.8, 0.9, 1.2, 2.6, 2.2, 2.4 } }
		else { { 0, 1.6, 0, 4.2, 3.4, 4 }, { 1.6, 1.2, 0.8, 3, 2.6, 3 }, { -1.4, 1.1, -0.6, 3.2, 2.4, 2.8 } }
	local turn = CFrame.Angles(0, (seed * 1.37) % (math.pi * 2), 0)
	for i, s in shapes do
		local p = Instance.new("Part")
		p.Name = `Cover{i}`
		p.Shape = if kind == "rock" then Enum.PartType.Block else Enum.PartType.Ball
		p.Size = Vector3.new(s[4], s[5], s[6])
		p.Color = look.color
		p.Material = look.material
		p.Anchored = true
		p.CanCollide = false
		p.CanQuery = false
		p.CanTouch = false
		p.CFrame = CFrame.new(ground) * turn * CFrame.new(s[1], s[2], s[3])
		if kind == "rock" then
			p.CFrame *= CFrame.Angles(0.3 * i, 0.5 * i, 0.2)
		end
		p.Parent = model
	end
	local first = model:FindFirstChild("Cover1") :: BasePart
	dustEmitter(first, look.dust)
	model.PrimaryPart = first
	model.Parent = parent
	return model
end

-- A foe jumps out of a cover piece: it shakes and throws up leaves / sand / grit.
function QuestWagon.burst(cover: Model)
	local first = cover.PrimaryPart
	if not first then
		return
	end
	local dust = first:FindFirstChild("Dust")
	if dust and dust:IsA("ParticleEmitter") then
		dust:Emit(24)
	end
	for _, part in cover:GetChildren() do
		if part:IsA("BasePart") then
			local base = part.CFrame
			local shake = TweenService:Create(
				part,
				TweenInfo.new(0.08, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, 3, true),
				{ CFrame = base * CFrame.new(0.4, 0.3, 0) * CFrame.Angles(0, 0, math.rad(6)) }
			)
			shake:Play()
		end
	end
end

return QuestWagon
