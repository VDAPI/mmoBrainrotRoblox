--!strict
-- walka-A (audit walka-cel P1, walka-autoatak P1; owner 2026-12-15): one bright ring on the ground under the selected
-- target. Owner 2026-12-31 ("a red ring under the feet of the enemy we have in focus"; it was gold or a dashed steel one,
-- never red): red under every enemy, still while it is only selected, brighter and pulsing while the character attacks
-- it. A friendly player keeps the dashed steel ring. It is not taken for a monster's attack on the ground: that is a
-- filled area with an orange rim (Config.Telegraph.cue), this a thin line at the body that walks with it. The rank stays
-- a ★ on the plate and in the target frame; the group size is the plate's "×N".
-- Cost: one ring and DASHES boxes, created once and moved to the new target; the pulse is an engine tween (no code per
-- frame); a target change sets the adornee and the sizes once.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Theme = require(script.Parent.Parent.UI.Theme)

local TargetRingController = {
	Name = "TargetRingController",
	Deps = { "TargetController" },
}

local DASHES = 12
local RING_WIDTH = 0.4 -- studs
local ENEMY = Color3.fromHex("#FF2A2A")
local RING_HEIGHT = 0.12
local GAP = 1.2 -- studs between the body's edge and the ring
local SOLID_ALPHA = 0
local IDLE_ALPHA = 0.25 -- an enemy only selected
local PULSE_ALPHA = 0.45
local PULSE_TIME = 0.45 -- s, one way
local DASH_ALPHA = 0.4

local scope = Fusion.scoped(Fusion)
local TargetController: any
local folder: Folder
local ring: CylinderHandleAdornment
local dashes: { BoxHandleAdornment } = {}
local pulse: Tween? = nil
local watched: { RBXScriptConnection } = {}

local function rootOf(model: Model?): BasePart?
	if not model then
		return nil
	end
	local root = model:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function alive(model: Model): boolean
	if model.Parent == nil or model:GetAttribute("Dead") == true then
		return false
	end
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	return humanoid == nil or humanoid.Health > 0 or model:GetAttribute("MonsterId") ~= nil
end

local function detach(adornment: any)
	adornment.Visible = false
	adornment.Adornee = nil
end

local function hide()
	detach(ring)
	for _, dash in dashes do
		detach(dash)
	end
	local running = pulse
	if running then
		running:Cancel()
		pulse = nil
	end
end

local function refresh()
	local model = Fusion.peek(TargetController.Target)
	local root = rootOf(model)
	if not model or not root or not alive(model) then
		hide()
		return
	end
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	local radius = math.max(root.Size.X, root.Size.Z) / 2 + GAP
	local drop = root.Size.Y / 2 + (if humanoid then humanoid.HipHeight else 0) - 0.15
	local enemy = TargetController.IsEnemy(model)
	local engaged = enemy and Fusion.peek(TargetController.Engaged) == true
	ring.Adornee = root
	ring.Radius = radius
	ring.InnerRadius = radius - RING_WIDTH
	ring.CFrame = CFrame.new(0, -drop, 0) * CFrame.Angles(math.rad(90), 0, 0)
	ring.Visible = enemy
	-- dashes: every other twelfth of the circle
	local arc = 2 * math.pi * radius / DASHES
	for i, dash in dashes do
		local angle = (i - 1) / DASHES * 2 * math.pi
		dash.Adornee = root
		dash.Size = Vector3.new(arc * 0.55, RING_HEIGHT, RING_WIDTH)
		dash.CFrame = CFrame.new(0, -drop, 0)
			* CFrame.Angles(0, angle, 0)
			* CFrame.new(0, 0, -(radius - RING_WIDTH / 2))
		dash.Visible = not enemy
	end
	if engaged and not pulse then
		ring.Transparency = SOLID_ALPHA
		local tween = TweenService:Create(
			ring,
			TweenInfo.new(PULSE_TIME, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true),
			{ Transparency = PULSE_ALPHA }
		)
		tween:Play()
		pulse = tween
	elseif not engaged and pulse then
		(pulse :: Tween):Cancel()
		pulse = nil
	end
	if not engaged then
		ring.Transparency = IDLE_ALPHA
	end
end

-- Follows the selected model's death and removal (the ring goes away with it).
local function watch(model: Model?)
	for _, connection in watched do
		connection:Disconnect()
	end
	table.clear(watched)
	if not model then
		return
	end
	table.insert(watched, model:GetAttributeChangedSignal("Dead"):Connect(refresh))
	table.insert(watched, model.AncestryChanged:Connect(refresh))
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	if humanoid and model:GetAttribute("MonsterId") == nil then
		table.insert(watched, humanoid.Died:Connect(refresh))
	end
end

function TargetRingController.Init(registry)
	TargetController = registry.Get("TargetController")
	folder = Instance.new("Folder")
	folder.Name = "Vaelthorn_TargetRing"
	folder.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	ring = Instance.new("CylinderHandleAdornment")
	ring.Name = "Ring"
	ring.Height = RING_HEIGHT
	ring.Color3 = ENEMY
	ring.Transparency = SOLID_ALPHA
	ring.AlwaysOnTop = false
	ring.ZIndex = 1
	ring.Visible = false
	ring.Parent = folder
	for i = 1, DASHES do
		local dash = Instance.new("BoxHandleAdornment")
		dash.Name = `Dash{i}`
		dash.Color3 = Theme.Iron.Text
		dash.Transparency = DASH_ALPHA
		dash.AlwaysOnTop = false
		dash.ZIndex = 1
		dash.Visible = false
		dash.Parent = folder
		table.insert(dashes, dash)
	end
end

function TargetRingController.Start()
	scope:Observer(TargetController.Target):onChange(function()
		watch(Fusion.peek(TargetController.Target))
		refresh()
	end)
	scope:Observer(TargetController.Engaged):onChange(refresh)
	watch(Fusion.peek(TargetController.Target))
	refresh()
end

return TargetRingController
