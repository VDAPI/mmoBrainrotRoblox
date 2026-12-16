--!strict
-- walka-D (2026-12-15, owner accepted the combat audits walka-ai P5 and walka-telegrafy P1 / P3): short cues of a
-- monster fight, called by CombatFxController for its CombatFx events:
--   alert(model)       "!" over a monster that noticed a player by sight (1 s; "alert")
--   interrupt(model)   "Interrupted!" over a monster whose cast a stun broke ("teleCancel" with `ip`; the controller
--                      plays the glass sound and the stagger flinch)
--   slip()             "You slipped out!" over our character and a white streak behind it ("slip": we left a red circle
--                      before its blow; another word than "Dodge", the dodge stat; the controller plays the whoosh)
-- Cost: one BillboardGui per cue, destroyed after its second; no loop per frame (tweens only). At most MAX_ALERTS
-- "!" at once (a big pull shows the first ones).

local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")

local Clock = require(script.Parent.Clock)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)

local MonsterCue = {}

local ALERT_SECONDS = 1
local MAX_ALERTS = 6
local ALERT_COLOR = Color3.fromHex("#FFD24A")
local INTERRUPT_COLOR = Color3.fromHex("#FFE08A")
local WHITE = Color3.new(1, 1, 1)
local EDGE = Color3.fromHex("#0A0706")

local alerts = 0

local function rootOf(model: Model?): BasePart?
	local root = model and (model:FindFirstChild("HumanoidRootPart") or model.PrimaryPart)
	return if root and root:IsA("BasePart") then root else nil
end

local function guiParent(): Instance?
	local player = Players.LocalPlayer
	return player and player:FindFirstChildOfClass("PlayerGui")
end

-- A billboard over `root` with `text`, rising a little and fading over `seconds`.
local function float(
	root: BasePart,
	text: string,
	color: Color3,
	size: Vector2,
	up: number,
	seconds: number
): BillboardGui?
	local parent = guiParent()
	if not parent or text == "" then
		return nil
	end
	local gui = Instance.new("BillboardGui")
	gui.Name = "MonsterCue"
	gui.Adornee = root
	gui.AlwaysOnTop = true
	gui.LightInfluence = 0
	gui.MaxDistance = 120
	gui.ResetOnSpawn = false
	gui.Size = UDim2.fromOffset(size.X, size.Y)
	gui.StudsOffsetWorldSpace = Vector3.new(0, up, 0)
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, 1)
	label.FontFace = Theme.Fonts.Display
	label.TextScaled = true
	label.Text = text
	label.TextColor3 = color
	label.TextStrokeColor3 = EDGE
	label.TextStrokeTransparency = 0
	label.Parent = gui
	gui.Parent = parent
	local info = TweenInfo.new(seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
	TweenService:Create(gui, info, { StudsOffsetWorldSpace = Vector3.new(0, up + 1.2, 0) }):Play()
	TweenService:Create(label, info, { TextTransparency = 1, TextStrokeTransparency = 1 }):Play()
	Clock.after(seconds, function()
		gui:Destroy()
	end)
	return gui
end

-- Studs from the root to a little over the model's top.
local function topOf(model: Model, root: BasePart): number
	local box, size = model:GetBoundingBox()
	return box.Position.Y + size.Y / 2 + 1.5 - root.Position.Y
end

-- "!" over a monster that noticed a player.
function MonsterCue.alert(model: Model?)
	local root = rootOf(model)
	if not model or not root or alerts >= MAX_ALERTS then
		return
	end
	alerts += 1
	float(root, "!", ALERT_COLOR, Vector2.new(48, 64), topOf(model, root), ALERT_SECONDS)
	Clock.after(ALERT_SECONDS, function()
		alerts -= 1
	end)
end

-- "Interrupted!" over a monster whose cast a stun broke.
function MonsterCue.interrupt(model: Model?)
	local root = rootOf(model)
	if not model or not root then
		return
	end
	float(root, Text.now("combat.interrupt"), INTERRUPT_COLOR, Vector2.new(220, 52), topOf(model, root) + 1, 1.2)
end

-- "You slipped out!" over our character and a short white streak behind it.
function MonsterCue.slip()
	local character = Players.LocalPlayer and Players.LocalPlayer.Character
	local root = rootOf(character)
	if not root then
		return
	end
	float(root, Text.now("combat.slip"), WHITE, Vector2.new(240, 50), 3.2, 1.1)
	local top = Instance.new("Attachment")
	top.Position = Vector3.new(0, 1.2, 0)
	local bottom = Instance.new("Attachment")
	bottom.Position = Vector3.new(0, -1.6, 0)
	local trail = Instance.new("Trail")
	trail.Attachment0 = top
	trail.Attachment1 = bottom
	trail.Color = ColorSequence.new(WHITE)
	trail.Transparency = NumberSequence.new(0.35, 1)
	trail.Lifetime = 0.35
	trail.LightEmission = 0.6
	trail.FaceCamera = true
	top.Parent = root
	bottom.Parent = root
	trail.Parent = root
	Clock.after(0.7, function()
		trail:Destroy()
		top:Destroy()
		bottom:Destroy()
	end)
end

return MonsterCue
