--!strict
-- Owner 2026-12-07 ("animations are boring"): the capes, tabards, stoles and cords of the Blender class kits swing with
-- the character: out backwards when running, up when falling, sideways when strafing, a slow wave when standing.
-- The kit welds such a piece with a Weld tagged "VaelthornCloth" (Util/AvatarBuild.placeKit: attributes Hinge,
-- Side, Amp); this moves its C0 around the hinge, locally on every client, for the nearest characters only
-- (Config.Cloth radius / budget). Looks only.

local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ClothSway = require(ReplicatedStorage.Shared.Logic.ClothSway)
local Config = require(ReplicatedStorage.Shared.Config)

local ClothController = {
	Name = "ClothController",
}

local TAG = "VaelthornCloth"

type Piece = {
	weld: Weld,
	base: CFrame,
	hinge: Vector3,
	side: string,
	amp: number,
	phase: number,
	pitch: number,
	roll: number,
}

local pieces: { [Weld]: Piece } = {}

local function add(item: Instance)
	if not item:IsA("Weld") or pieces[item] then
		return
	end
	local hinge = item:GetAttribute("Hinge")
	local amp = item:GetAttribute("Amp")
	pieces[item] = {
		weld = item,
		base = item.C0,
		hinge = if typeof(hinge) == "Vector3" then hinge else Vector3.zero,
		side = (item:GetAttribute("Side") :: string?) or "back",
		amp = if type(amp) == "number" then amp else 1,
		phase = math.random() * math.pi * 2,
		pitch = 0,
		roll = 0,
	}
end

local function rootOf(weld: Weld): BasePart?
	local part0 = weld.Part0
	local model = part0 and part0:FindFirstAncestorOfClass("Model")
	local root = model and model:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

function ClothController.Start()
	for _, item in CollectionService:GetTagged(TAG) do
		add(item)
	end
	CollectionService:GetInstanceAddedSignal(TAG):Connect(add)
	CollectionService:GetInstanceRemovedSignal(TAG):Connect(function(item)
		pieces[item :: Weld] = nil
	end)
	local clock = 0
	RunService.RenderStepped:Connect(function(dt)
		clock += dt
		local camera = Workspace.CurrentCamera
		if not camera or next(pieces) == nil then
			return
		end
		local eye = camera.CFrame.Position
		local roots: { [BasePart]: { forward: number, right: number, up: number }? } = {}
		local count = 0
		for weld, piece in pieces do
			if not weld.Parent or not weld.Part0 then
				continue
			end
			local root = rootOf(weld)
			if not root then
				continue
			end
			local motion = roots[root]
			if motion == nil then
				if (root.Position - eye).Magnitude > Config.Cloth.radius or count >= Config.Cloth.budget then
					continue
				end
				count += 1
				local v = root.CFrame:VectorToObjectSpace(root.AssemblyLinearVelocity)
				motion = { forward = -v.Z, right = v.X, up = v.Y }
				roots[root] = motion
			end
			local m = motion :: { forward: number, right: number, up: number }
			local pitch, roll = ClothSway.target(piece.side, piece.amp, m.forward, m.right, m.up, clock, piece.phase)
			piece.pitch = ClothSway.step(piece.pitch, pitch, dt)
			piece.roll = ClothSway.step(piece.roll, roll, dt)
			weld.C0 = CFrame.new(piece.hinge)
				* CFrame.Angles(piece.pitch, 0, piece.roll)
				* CFrame.new(-piece.hinge)
				* piece.base
		end
	end)
end

return ClothController
