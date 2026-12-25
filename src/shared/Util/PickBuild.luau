--!strict
-- Owner 2026-12-15 (audit R01 zbieranie P3): the pickaxe held while mining (Services/GatherService builds it on the
-- character, so every client sees it, and takes it away when the gather ends). No pickaxe model is in the repo, so it
-- is built from parts in the look of the game's weapons (Util/RodBuild): a dark ash handle with a leather-wrapped grip
-- and an iron ferrule, an iron eye, a pick that curves back towards the hand and ends in a polished steel point, and a
-- flat chisel on the other side, with a brass wedge in the eye. It is welded to the RightHand at the palm the weapons
-- use (Util/WeaponBuild) and points out of the fist like a sword (hand -Z), so the arm's pose swings it
-- (Logic/GatherPose); the point faces the way the blow goes (hand -Y).
-- Frame of the pickaxe (its main part, the grip): +Y along the handle away from the hand, -Z the pick's side.

local ArmFrames = require("./ArmFrames")

local PickBuild = {}

PickBuild.NAME = "VaelthornPickaxe"
PickBuild.TIP = "VaelthornPickTip" -- attachment at the pick's point (chips fly from there)

local GRIP = 0.95 -- the leather grip (main part), centred where the hand holds
local BUTT = 0.42 -- from the hand to the handle's end
local HEAD = 2.75 -- from the hand to the middle of the head
local HANDLE_WIDTH = 0.2

local WOOD = "#5B3B24"
local LEATHER = "#3A2418"
local IRON = "#5E6168"
local IRON_LIGHT = "#7D8189"
local STEEL = "#C9CED6"
local BRASS = "#B08A3A"

local function weldTo(root: BasePart, p: BasePart, at: CFrame)
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = false
	p.Massless = true
	p.CastShadow = false
	p.CFrame = root.CFrame * at
	local weld = Instance.new("Weld")
	weld.Part0 = root
	weld.Part1 = p
	weld.C0 = at
	weld.Parent = p
	p.Parent = root
end

local function piece(
	root: BasePart,
	name: string,
	shape: Enum.PartType,
	size: Vector3,
	at: CFrame,
	color: string,
	material: Enum.Material
): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Shape = shape
	p.Size = size
	p.Color = Color3.fromHex(color)
	p.Material = material
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	weldTo(root, p, at)
	return p
end

-- A cylinder along the handle (Roblox cylinders run along X) centred `y` studs from the hand.
local function along(y: number): CFrame
	return CFrame.new(0, y, 0) * CFrame.Angles(0, 0, math.rad(90))
end

-- A chain of blocks from `from` along the head, each tilted a little more towards the handle (the curve of a pick):
-- `side` -1 = the pick (-Z), 1 = the chisel (+Z); `segments` = { length, width (X), height, tilt in degrees,
-- colour, material }. Returns the end point of the chain.
type Segment = { len: number, w: number, h: number, tilt: number, color: string, material: Enum.Material }
local function chain(root: BasePart, name: string, from: Vector3, side: number, segments: { Segment }): Vector3
	local cursor = from
	for i, s in segments do
		local a = math.rad(s.tilt)
		local dir = Vector3.new(0, -math.sin(a), side * math.cos(a))
		local centre = cursor + dir * (s.len / 2)
		local at = CFrame.lookAt(centre, centre + dir)
		piece(root, `{name}{i}`, Enum.PartType.Block, Vector3.new(s.w, s.h, s.len), at, s.color, s.material)
		cursor += dir * s.len * 0.92 -- a slight overlap so the joins never gap
	end
	return cursor
end

-- Builds the pickaxe into `model` (an R15 or R6 character) and returns its main part, or nil without a right hand.
-- An old one is replaced.
function PickBuild.attach(model: Model): BasePart?
	local hand = model:FindFirstChild("RightHand") or model:FindFirstChild("Right Arm")
	if not hand or not hand:IsA("BasePart") then
		return nil
	end
	PickBuild.remove(model)
	local root = Instance.new("Part")
	root.Name = PickBuild.NAME
	root.Size = Vector3.new(0.26, GRIP, 0.26)
	root.Color = Color3.fromHex(LEATHER)
	root.Material = Enum.Material.Fabric
	root.CanCollide = false
	root.CanTouch = false
	root.CanQuery = false
	root.Massless = true
	root.CastShadow = false
	-- the palm of Util/WeaponBuild (Util/ArmFrames), the handle out of the fist along hand -Z
	local palm = CFrame.new(ArmFrames.palm(hand)) * CFrame.Angles(math.rad(-90), 0, 0)
	root.CFrame = hand.CFrame * palm

	-- the handle: from the butt (a rounded knob) to the head
	local handleLength = HEAD + BUTT
	piece(
		root,
		"Handle",
		Enum.PartType.Cylinder,
		Vector3.new(handleLength, HANDLE_WIDTH, HANDLE_WIDTH),
		along((HEAD - BUTT) / 2),
		WOOD,
		Enum.Material.Wood
	)
	piece(
		root,
		"Knob",
		Enum.PartType.Ball,
		Vector3.new(0.28, 0.28, 0.28),
		CFrame.new(0, -BUTT, 0),
		WOOD,
		Enum.Material.Wood
	)
	-- leather wraps at both ends of the grip, and a second grip half-way for the left hand
	for _, y in { -GRIP / 2, GRIP / 2 } do
		piece(
			root,
			"Wrap",
			Enum.PartType.Cylinder,
			Vector3.new(0.1, 0.29, 0.29),
			along(y),
			LEATHER,
			Enum.Material.Fabric
		)
	end
	piece(
		root,
		"Grip2",
		Enum.PartType.Cylinder,
		Vector3.new(0.5, 0.25, 0.25),
		along(HEAD * 0.42),
		LEATHER,
		Enum.Material.Fabric
	)
	-- the iron ferrule under the head
	piece(
		root,
		"Ferrule",
		Enum.PartType.Cylinder,
		Vector3.new(0.34, 0.27, 0.27),
		along(HEAD - 0.42),
		IRON_LIGHT,
		Enum.Material.Metal
	)

	-- the head: the eye around the handle, the pick (-Z) and the chisel (+Z)
	local eye = Vector3.new(0, HEAD, 0)
	piece(root, "Eye", Enum.PartType.Block, Vector3.new(0.34, 0.5, 0.46), CFrame.new(eye), IRON, Enum.Material.Metal)
	piece(
		root,
		"Wedge",
		Enum.PartType.Block,
		Vector3.new(0.12, 0.08, 0.3),
		CFrame.new(eye + Vector3.new(0, 0.27, 0)),
		BRASS,
		Enum.Material.Metal
	)
	for _, x in { -0.18, 0.18 } do
		piece(
			root,
			"Rivet",
			Enum.PartType.Ball,
			Vector3.new(0.09, 0.09, 0.09),
			CFrame.new(eye + Vector3.new(x, 0.08, 0)),
			BRASS,
			Enum.Material.Metal
		)
	end
	local tip = chain(root, "Pick", eye + Vector3.new(0, 0.02, -0.2), -1, {
		{ len = 0.45, w = 0.26, h = 0.3, tilt = 4, color = IRON, material = Enum.Material.Metal },
		{ len = 0.42, w = 0.22, h = 0.25, tilt = 12, color = IRON, material = Enum.Material.Metal },
		{ len = 0.36, w = 0.17, h = 0.19, tilt = 21, color = IRON_LIGHT, material = Enum.Material.Metal },
		{ len = 0.28, w = 0.11, h = 0.12, tilt = 31, color = STEEL, material = Enum.Material.Metal },
		{ len = 0.16, w = 0.06, h = 0.06, tilt = 40, color = STEEL, material = Enum.Material.Metal },
	})
	chain(root, "Chisel", eye + Vector3.new(0, 0.02, 0.2), 1, {
		{ len = 0.38, w = 0.26, h = 0.28, tilt = 4, color = IRON, material = Enum.Material.Metal },
		{ len = 0.3, w = 0.3, h = 0.18, tilt = 12, color = IRON_LIGHT, material = Enum.Material.Metal },
		{ len = 0.14, w = 0.34, h = 0.08, tilt = 18, color = STEEL, material = Enum.Material.Metal },
	})
	local point = Instance.new("Attachment")
	point.Name = PickBuild.TIP
	point.Position = tip
	point.Parent = root

	local weld = Instance.new("Weld")
	weld.Name = "PickWeld"
	weld.Part0 = hand
	weld.Part1 = root
	weld.C0 = palm
	weld.Parent = root
	root.Parent = model
	return root
end

-- Takes the pickaxe off `model` (nothing without one).
function PickBuild.remove(model: Model)
	local old = model:FindFirstChild(PickBuild.NAME)
	if old then
		old:Destroy()
	end
end

return PickBuild
