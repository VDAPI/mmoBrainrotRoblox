--!strict
-- Owner 2026-12-10 ("niech trzeba założyć wędkę"): the fishing rod held in the right hand (Services/FishingService
-- builds it on the character when the player takes the rod out, so every client sees it). Parts only: a cork grip
-- (the main part, named NAME), a two-piece tapered shaft, a reel under the grip and a red tip ring, welded to the
-- RightHand at the palm the weapons use (Util/WeaponBuild) and pointing out of the fist like a sword (hand -Z), so the
-- arm's pose aims it (Logic/FishPose). The tip carries the attachment "VaelthornTip" (the line starts there,
-- Controllers/FishingLookController).

local ArmFrames = require("./ArmFrames")

local RodBuild = {}

RodBuild.NAME = "VaelthornRod"
RodBuild.TIP = "VaelthornTip"

local GRIP = 1.6 -- the cork grip's length (the main part, rod frame +Y from the butt)
local HOLD = 0.55 -- where the hand holds it, studs from the butt
local LOWER = 3.4 -- the shaft's thick lower piece
local UPPER = 3.0 -- the thin upper piece

local function piece(root: BasePart, name: string, size: Vector3, at: CFrame, color: string, material: Enum.Material)
	local p = Instance.new("Part")
	p.Name = name
	if name ~= "ReelFoot" then
		p.Shape = Enum.PartType.Cylinder -- along its X
	end
	p.Size = size
	p.Color = Color3.fromHex(color)
	p.Material = material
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
	return p
end

-- A cylinder along the rod (Roblox cylinders run along X) centred `y` studs over the grip's centre.
local function along(y: number): CFrame
	return CFrame.new(0, y, 0) * CFrame.Angles(0, 0, math.rad(90))
end

-- Builds the rod into `model` (an R15 or R6 character) and returns its main part, or nil without a right hand.
-- An old rod is replaced. Owner 2026-12-15: `accent` = the rod's colour (Data/Rods via its item icon) on the tip
-- and the ring, so the port's rods read apart until their own models come.
function RodBuild.attach(model: Model, accent: string?): BasePart?
	local hand = model:FindFirstChild("RightHand") or model:FindFirstChild("Right Arm")
	if not hand or not hand:IsA("BasePart") then
		return nil
	end
	local old = model:FindFirstChild(RodBuild.NAME)
	if old then
		old:Destroy()
	end
	local root = Instance.new("Part")
	root.Name = RodBuild.NAME
	root.Size = Vector3.new(0.26, GRIP, 0.26)
	root.Color = Color3.fromHex("#B08A5A")
	root.Material = Enum.Material.Fabric
	root.CanCollide = false
	root.CanTouch = false
	root.CanQuery = false
	root.Massless = true
	root.CastShadow = false
	-- the palm of Util/WeaponBuild (Util/ArmFrames), the rod out of the fist along hand -Z
	local palm = CFrame.new(ArmFrames.palm(hand)) * CFrame.Angles(math.rad(-90), 0, 0)
	local holdAt = CFrame.new(0, HOLD - GRIP / 2, 0)
	root.CFrame = hand.CFrame * palm * holdAt:Inverse()
	local half = GRIP / 2
	piece(root, "Shaft", Vector3.new(LOWER, 0.14, 0.14), along(half + LOWER / 2), "#5A3A22", Enum.Material.Wood)
	piece(
		root,
		"ShaftTip",
		Vector3.new(UPPER, 0.08, 0.08),
		along(half + LOWER + UPPER / 2),
		accent or "#7A5634",
		Enum.Material.Wood
	)
	piece(
		root,
		"Ring",
		Vector3.new(0.12, 0.18, 0.18),
		along(half + LOWER + UPPER - 0.06),
		if accent then accent else "#D64A3E",
		Enum.Material.SmoothPlastic
	)
	-- the reel hangs under the grip (rod frame -Z is down while the rod points forward)
	piece(
		root,
		"Reel",
		Vector3.new(0.24, 0.55, 0.55),
		CFrame.new(0, HOLD - half + 0.35, -0.36),
		"#8E8E93",
		Enum.Material.Metal
	)
	piece(
		root,
		"ReelFoot",
		Vector3.new(0.1, 0.4, 0.22),
		CFrame.new(0, HOLD - half + 0.35, -0.18),
		"#5C5C60",
		Enum.Material.Metal
	)
	local tip = Instance.new("Attachment")
	tip.Name = RodBuild.TIP
	tip.Position = Vector3.new(0, half + LOWER + UPPER, 0)
	tip.Parent = root
	local weld = Instance.new("Weld")
	weld.Name = "RodWeld"
	weld.Part0 = hand
	weld.Part1 = root
	weld.C0 = palm
	weld.C1 = holdAt
	weld.Parent = root
	root.Parent = model
	return root
end

return RodBuild
