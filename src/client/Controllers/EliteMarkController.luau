--!strict
-- The mark of an Elite on the ground (elites audit 2026-12-15, P1): a ring under its feet in the colour of its mark
-- (Elite gold ★, Elite II purple ★★, Data/UiPalette.plate) and its lasting aura (Data/StatusAuras eliteMark /
-- elite2Mark: gold sparks; a slow purple rune and motes), on any model: the generated looks and the real (Tripo) models
-- alike, since both hang on the monster's root. The nearest StatusAuras.eliteMax living Elites within
-- StatusAuras.eliteRadius of the camera (low quality: a third, the simple look). Looks only.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local State = require(script.Parent.Parent.UI.State)
local StatusAura = require(script.Parent.Parent.Vfx.StatusAura)
local StatusAuras = require(ReplicatedStorage.Shared.Data.StatusAuras)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)

local EliteMarkController = {
	Name = "EliteMarkController",
}

local RECHECK = 0.5
local SIMPLE_FROM = 80 -- studs from the camera past which the aura takes its simple look

local STYLE: { [string]: string } = { elite = "eliteMark", elite2 = "elite2Mark" }
local COLOR: { [string]: Color3 } = {
	elite = Color3.fromHex(UiPalette.plate.elite),
	elite2 = Color3.fromHex(UiPalette.plate.elite2),
}

type Mark = { stop: () -> (), ring: CylinderHandleAdornment, inner: CylinderHandleAdornment?, simple: boolean }

local folder: Folder
local marks: { [Model]: Mark } = {}

local function lowQuality(): boolean
	return State.Get({ "account", "settings", "quality" }) == "low"
end

local function ringOf(
	root: BasePart,
	model: Model,
	radius: number,
	width: number,
	color: Color3
): CylinderHandleAdornment
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	local drop = root.Size.Y / 2 + (if humanoid then humanoid.HipHeight else 0) - 0.1
	local ring = Instance.new("CylinderHandleAdornment")
	ring.Name = "EliteRing"
	ring.Adornee = root
	ring.Radius = radius
	ring.InnerRadius = math.max(0, radius - width)
	ring.Height = 0.1
	ring.Color3 = color
	ring.Transparency = 0.15
	ring.AlwaysOnTop = false
	ring.ZIndex = 2
	ring.CFrame = CFrame.new(0, -drop, 0) * CFrame.Angles(math.rad(90), 0, 0)
	ring.Parent = folder
	return ring
end

local function unmark(model: Model)
	local mark = marks[model]
	if mark then
		marks[model] = nil
		mark.stop()
		mark.ring:Destroy()
		if mark.inner then
			mark.inner:Destroy()
		end
	end
end

local function mark(model: Model, variant: string, root: BasePart, simple: boolean)
	local cfg = StatusAuras.eliteRing
	local color = COLOR[variant]
	-- the body's half-width: the real model when it is built (MonsterView's "Look"), else the root
	local half = math.max(root.Size.X, root.Size.Z) / 2
	local look = model:FindFirstChild("Look")
	if look and look:IsA("Model") then
		local ok, _, size = pcall(look.GetBoundingBox, look)
		if ok then
			half = math.max(half, math.min((size :: Vector3).X, (size :: Vector3).Z) / 2)
		end
	end
	local radius = half + cfg.gap
	local ring = ringOf(root, model, radius, cfg.width, color)
	-- an Elite II: a second, thinner ring inside (the two stars)
	local inner = if variant == "elite2"
		then ringOf(root, model, radius - cfg.width * 2, cfg.width * 0.5, color)
		else nil
	marks[model] = {
		stop = StatusAura.start(model, STYLE[variant], color, simple),
		ring = ring,
		inner = inner,
		simple = simple,
	}
end

local function refresh()
	local monsters = Workspace:FindFirstChild("Monsters")
	local camera = Workspace.CurrentCamera
	if not monsters or not camera then
		return
	end
	local eye = camera.CFrame.Position
	local low = lowQuality()
	local max = if low then math.max(1, math.floor(StatusAuras.eliteMax / 3)) else StatusAuras.eliteMax
	type Candidate = { model: Model, root: BasePart, variant: string, distance: number }
	local list: { Candidate } = {}
	for _, child in monsters:GetChildren() do
		local variant = child:GetAttribute("Variant")
		if
			child:IsA("Model")
			and type(variant) == "string"
			and STYLE[variant]
			and child:GetAttribute("Dead") ~= true
		then
			local root = child:FindFirstChild("HumanoidRootPart")
			if root and root:IsA("BasePart") then
				local distance = (root.Position - eye).Magnitude
				if distance <= StatusAuras.eliteRadius then
					table.insert(list, { model = child, root = root, variant = variant, distance = distance })
				end
			end
		end
	end
	table.sort(list, function(a, b)
		return a.distance < b.distance
	end)
	local keep: { [Model]: boolean } = {}
	for i, c in list do
		if i > max then
			break
		end
		keep[c.model] = true
		local simple = low or c.distance > SIMPLE_FROM
		local current = marks[c.model]
		if current and current.simple ~= simple then
			unmark(c.model)
		end
		if not marks[c.model] then
			mark(c.model, c.variant, c.root, simple)
		end
	end
	for model in marks do
		if not keep[model] then
			unmark(model)
		end
	end
end

function EliteMarkController.Init()
	folder = Instance.new("Folder")
	folder.Name = "Vaelthorn_EliteMarks"
	folder.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
end

function EliteMarkController.Start()
	local since = 0
	local clock = 0
	RunService.Heartbeat:Connect(function(dt: number)
		since += dt
		clock += dt
		if since >= RECHECK then
			since = 0
			refresh()
		end
		-- the rings breathe slowly
		local wave = 0.5 + 0.5 * math.sin(clock * math.pi * 2 * StatusAuras.eliteRing.pulse)
		for model, m in marks do
			if model.Parent == nil or model:GetAttribute("Dead") == true then
				unmark(model)
			else
				m.ring.Transparency = 0.1 + 0.25 * wave
				if m.inner then
					m.inner.Transparency = 0.35 - 0.25 * wave
				end
			end
		end
	end)
end

return EliteMarkController
