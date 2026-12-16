--!strict
-- Sounds of our own character that no other controller plays (audit R01 P2, 2026-12-15): the death bell when the
-- state branch `death` appears (Hud/DeathScreen), the mount's summon when riding starts (character.mounts.riding)
-- and its hoofbeats while riding: one per Config.Sfx.hoof.stride studs travelled, a clop on hard ground and a soft
-- step elsewhere (Logic/SfxRules.hoofKey on the material under the rider). Keys in Data/Sfx; a key without a file
-- borrows one (Sfx.FALLBACK). Others' mounts stay silent (their riding is not replicated here).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local SfxRules = require(ReplicatedStorage.Shared.Logic.SfxRules)
local State = require(script.Parent.Parent.UI.State)

local PlayerSfxController = {
	Name = "PlayerSfxController",
	Deps = { "SfxController" },
}

local HOOF = Config.Sfx.hoof
local scope = Fusion.scoped(Fusion)
local SfxController: any

local player = Players.LocalPlayer
local riding = false
local nextStep = 0
local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Exclude
params.IgnoreWater = false

local function rootOf(): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

-- Name of the material under the rider (nil: nothing within the probe).
local function groundUnder(root: BasePart): string?
	local character = player.Character
	params.FilterDescendantsInstances = if character then { character } else {}
	local hit = Workspace:Raycast(root.Position, Vector3.new(0, -HOOF.probe, 0), params)
	return if hit then hit.Material.Name else nil
end

local function step()
	if not riding then
		return
	end
	local root = rootOf()
	if not root then
		return
	end
	local velocity = root.AssemblyLinearVelocity
	local interval = SfxRules.hoofInterval(Vector3.new(velocity.X, 0, velocity.Z).Magnitude, HOOF)
	local now = os.clock()
	if not interval or now < nextStep then
		return
	end
	nextStep = now + interval
	local key = SfxRules.hoofKey(groundUnder(root))
	if key then
		SfxController.Play(key, root.Position - Vector3.new(0, 3, 0), "own")
	end
end

function PlayerSfxController.Init(registry: any)
	SfxController = registry.Get("SfxController")
end

function PlayerSfxController.Start()
	local death = State.Value({ "death" })
	local wasDead = State.Get({ "death" }) ~= nil
	scope:Observer(death):onChange(function()
		local dead = State.Get({ "death" }) ~= nil
		if dead and not wasDead then
			SfxController.Ui("ui.death")
		end
		wasDead = dead
	end)

	riding = State.Get({ "character", "mounts", "riding" }) == true
	scope:Observer(State.Value({ "character", "mounts", "riding" })):onChange(function()
		local now = State.Get({ "character", "mounts", "riding" }) == true
		if now and not riding then
			local root = rootOf()
			if root then
				SfxController.Play("mount.summon", root.Position, "own")
			end
			nextStep = os.clock() + 0.4
		end
		riding = now
	end)
	RunService.Heartbeat:Connect(step)
end

return PlayerSfxController
