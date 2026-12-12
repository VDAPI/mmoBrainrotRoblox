--!strict
-- Owner 2026-12-12: the cosmetic effects that live on every client (Util/CosmeticLook builds them on the server):
--   * a trail (its hosts tagged CosmeticLook.RUN_TAG) emits only while its character runs: the root's flat speed over
--     Data/CosmeticStyles.RUN_SPEED ("only while running", never a bar behind a standing figure);
--   * a weapon effect's glowing copies and light (CosmeticLook.GLOW_TAG) flicker, breathe, beat or shift colour
--     (CosmeticLook.pulseGlow), each weapon on its own phase.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local CosmeticLook = require(ReplicatedStorage.Shared.Util.CosmeticLook)
local CosmeticStyles = require(ReplicatedStorage.Shared.Data.CosmeticStyles)

local CosmeticFxController = {
	Name = "CosmeticFxController",
	Deps = {},
}

local CHECK = 0.1 -- seconds between the running checks

-- The root of the character a host part is welded to.
local function rootOf(part: Instance): BasePart?
	local model = part:FindFirstAncestorOfClass("Model")
	local root = model and model:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function setRunning(part: Instance, on: boolean)
	for _, child in part:GetChildren() do
		if child:IsA("ParticleEmitter") and child.Enabled ~= on then
			child.Enabled = on
		end
	end
end

function CosmeticFxController.Init(_registry) end

function CosmeticFxController.Start()
	local phase: { [Instance]: number } = setmetatable({}, { __mode = "k" }) :: any
	local rng = Random.new()
	local clock = 0
	local untilCheck = 0
	RunService.RenderStepped:Connect(function(dt: number)
		clock += dt
		for _, item in CollectionService:GetTagged(CosmeticLook.GLOW_TAG) do
			-- the copies and the light of one weapon share a phase (the weapon's main part)
			local key = item.Parent or item
			local p = phase[key]
			if not p then
				p = rng:NextNumber(0, 10)
				phase[key] = p
			end
			CosmeticLook.pulseGlow(item, clock + p)
		end
		untilCheck -= dt
		if untilCheck > 0 then
			return
		end
		untilCheck = CHECK
		for _, part in CollectionService:GetTagged(CosmeticLook.RUN_TAG) do
			local root = rootOf(part)
			local v = if root then root.AssemblyLinearVelocity else Vector3.zero
			setRunning(part, Vector3.new(v.X, 0, v.Z).Magnitude > CosmeticStyles.RUN_SPEED)
		end
	end)
end

return CosmeticFxController
