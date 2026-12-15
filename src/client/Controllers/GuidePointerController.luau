--!strict
-- The world guide (W28; maths in Logic/GuidePointer). The tutorial (TutorialController, Logic/Tutorial.guide) and the
-- story guide up to Config.Onboarding.guideMaxLevel (StoryGuideController, Logic/StoryGuide) say here where the player
-- should go; the highest source with a target wins (the tutorial over the story).
-- 2026-12-15 (audit R01 nawigacja P1, owner: one trail): a place or an NPC is no longer drawn here (the straight chevrons
-- through cliffs and the arrow over the head are gone): it is suggested to the one trail of NavController
-- (NavController.Suggest), which goes round the obstacles and shows only while the player has not picked a target of
-- their own. Drawn here: a live monster of the tutorial's hunt (a bobbing diamond with the distance over it, always on
-- top) and the arrow at the screen's edge while the trail's goal or that monster is off screen (behind the camera: at
-- the bottom). Everything is client-only and placed every frame from the character of now.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local GuidePointer = require(ReplicatedStorage.Shared.Logic.GuidePointer)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)

local GuidePointerController = {
	Name = "GuidePointerController",
	Deps = { "NavController" },
}

local NavController: any

-- What to point at: a map-relative place (an NPC follows its model when streamed) or a live model (a monster).
export type Spec = {
	map: string?,
	x: number?,
	z: number?,
	npc: string?,
	model: Model?,
}

local GOLD = Color3.fromHex("#FFB35C") -- the trail's warm lamp light (NavController)
local GLOW = Color3.fromHex("#FFE2B0")
local MARKER_HEIGHT = 7 -- studs over the target's ground
local EDGE = 64 -- px of the screen-edge arrow
local EDGE_MARGIN = 56 -- px from the screen's edge

local player = Players.LocalPlayer

-- The target of every source; the highest one with a target leads (`lead`).
local specs: { [string]: Spec } = {}

local folder: Folder? = nil
local markerPart: BasePart? = nil
local markerGui: BillboardGui? = nil
local distanceLabel: TextLabel? = nil
local screenGui: ScreenGui? = nil
local edgeFrame: Frame? = nil
local shown = false

local function newPart(name: string, size: Vector3, color: Color3, parent: Instance): BasePart
	local part = Instance.new("Part")
	part.Name = name
	part.Size = size
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Material = Enum.Material.Neon
	part.Color = color
	part.Transparency = 1
	part.Parent = parent
	return part
end

-- Builds (or rebuilds, when something removed it) the world parts and the screen arrow.
local function ensure(): Folder
	local existing = folder
	if existing and existing.Parent == Workspace and markerPart and markerPart.Parent == existing then
		return existing
	end
	if existing then
		existing:Destroy()
	end
	local root = Instance.new("Folder")
	root.Name = "VaelthornGuide"
	-- the marker over the target: an invisible anchor with an always-on-top billboard
	local anchor = newPart("Marker", Vector3.new(0.2, 0.2, 0.2), GOLD, root)
	local gui = Instance.new("BillboardGui")
	gui.Name = "GuideMarker"
	gui.AlwaysOnTop = true
	gui.LightInfluence = 0
	gui.MaxDistance = 100000
	gui.Size = UDim2.fromOffset(110, 92)
	gui.Adornee = anchor
	gui.Enabled = false
	local diamond = Instance.new("Frame")
	diamond.Name = "Diamond"
	diamond.AnchorPoint = Vector2.new(0.5, 0.5)
	diamond.Position = UDim2.new(0.5, 0, 0, 24)
	diamond.Size = UDim2.fromOffset(30, 30)
	diamond.Rotation = 45
	diamond.BackgroundColor3 = GOLD
	diamond.BorderSizePixel = 0
	diamond.Parent = gui
	local stroke = Instance.new("UIStroke")
	stroke.Color = Theme.Shade
	stroke.Thickness = 2.5
	stroke.Parent = diamond
	local inner = Instance.new("Frame")
	inner.AnchorPoint = Vector2.new(0.5, 0.5)
	inner.Position = UDim2.fromScale(0.5, 0.5)
	inner.Size = UDim2.fromScale(0.45, 0.45)
	inner.BackgroundColor3 = GLOW
	inner.BorderSizePixel = 0
	inner.Parent = diamond
	local label = Instance.new("TextLabel")
	label.Name = "Distance"
	label.AnchorPoint = Vector2.new(0.5, 1)
	label.Position = UDim2.fromScale(0.5, 1)
	label.Size = UDim2.new(1, 0, 0, 30)
	label.BackgroundTransparency = 1
	label.FontFace = Theme.Fonts.BodyBold
	label.TextSize = 22
	label.TextColor3 = GLOW
	label.TextStrokeColor3 = Theme.Shade
	label.TextStrokeTransparency = 0.1
	label.Text = ""
	label.Parent = gui
	gui.Parent = anchor
	markerPart, markerGui, distanceLabel = anchor, gui, label
	root.Parent = Workspace
	folder = root
	return root
end

local function ensureScreen(): Frame?
	local playerGui = player:FindFirstChildOfClass("PlayerGui")
	if not playerGui then
		return nil
	end
	local existing = edgeFrame
	if existing and screenGui and screenGui.Parent == playerGui then
		return existing
	end
	if screenGui then
		screenGui:Destroy()
	end
	local gui = Instance.new("ScreenGui")
	gui.Name = "VaelthornGuide"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true -- viewport pixels = layer pixels (Camera:WorldToViewportPoint)
	gui.DisplayOrder = 4
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	local frame = Instance.new("Frame")
	frame.Name = "EdgeArrow"
	frame.AnchorPoint = Vector2.new(0.5, 0.5)
	frame.Size = UDim2.fromOffset(EDGE, EDGE)
	frame.BackgroundColor3 = Theme.Shade
	frame.BackgroundTransparency = 0.35
	frame.Visible = false
	frame.Active = false
	frame.Parent = gui
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.5, 0)
	corner.Parent = frame
	local ring = Instance.new("UIStroke")
	ring.Color = GOLD
	ring.Thickness = 2
	ring.Parent = frame
	local glyph = Instance.new("TextLabel")
	glyph.Name = "Glyph"
	glyph.AnchorPoint = Vector2.new(0.5, 0.5)
	glyph.Position = UDim2.fromScale(0.5, 0.46)
	glyph.Size = UDim2.fromScale(0.8, 0.8)
	glyph.BackgroundTransparency = 1
	glyph.Text = "▲"
	glyph.TextScaled = true
	glyph.FontFace = Theme.Fonts.BodyBold
	glyph.TextColor3 = GLOW
	glyph.TextStrokeColor3 = Theme.Shade
	glyph.TextStrokeTransparency = 0.2
	glyph.Parent = frame
	gui.Parent = playerGui
	screenGui, edgeFrame = gui, frame
	return frame
end

local function hideAll()
	if not shown then
		return
	end
	shown = false
	if markerGui then
		markerGui.Enabled = false
	end
	if edgeFrame then
		edgeFrame.Visible = false
	end
end

local function rootPart(): BasePart?
	local character = player.Character
	local part = character and character:FindFirstChild("HumanoidRootPart")
	return if part and part:IsA("BasePart") then part else nil
end

-- The arrow at the screen's edge for a world point (hidden while the point is on screen).
local function edgeArrow(camera: Camera, at: Vector3)
	local edge = ensureScreen()
	if not edge then
		return
	end
	local view = camera.ViewportSize
	local projected = camera:WorldToViewportPoint(at)
	local spot = GuidePointer.edge(projected.X, projected.Y, projected.Z, view.X, view.Y, EDGE_MARGIN)
	edge.Visible = not spot.onScreen
	if not spot.onScreen then
		edge.Position = UDim2.fromOffset(spot.x, spot.y)
		edge.Rotation = spot.rotation
	end
end

-- The source that leads now (the highest with a target).
local PRIORITY: { [string]: number } = { tutorial = 2, story = 1 }
local function lead(): Spec?
	local best: Spec?, rank = nil, -1
	for source, spec in specs do
		local r = PRIORITY[source] or 2
		if r > rank then
			best, rank = spec, r
		end
	end
	return best
end

local function render()
	local root = rootPart()
	local camera = Workspace.CurrentCamera
	if not root or not camera then
		hideAll()
		return
	end
	local now = os.clock()
	local spec = lead()
	local model = spec and spec.model
	if model and model.Parent and model:GetAttribute("Dead") ~= true then
		-- the tutorial's hunt: the diamond with the distance over the monster
		local goal = model:GetPivot().Position
		local distance = GuidePointer.flat(root.Position.X, root.Position.Z, goal.X, goal.Z)
		if GuidePointer.reached(distance, GuidePointer.REACH.monster) then
			hideAll()
			return
		end
		ensure()
		shown = true
		local marker = markerPart :: BasePart
		local markerAt = goal + Vector3.new(0, MARKER_HEIGHT + GuidePointer.bob(now, 0.6, 1.8), 0)
		marker.CFrame = CFrame.new(markerAt)
		local gui = markerGui :: BillboardGui
		gui.Enabled = true
		local label = distanceLabel :: TextLabel
		local text = Text.now("guide.distance", { n = GuidePointer.meters(distance) })
		if label.Text ~= text then
			label.Text = text
		end
		edgeArrow(camera, markerAt)
		return
	end
	-- the trail's goal (NavController): only the arrow at the screen's edge
	local goal: Vector3? = NavController.Goal()
	if not goal then
		hideAll()
		return
	end
	local distance = GuidePointer.flat(root.Position.X, root.Position.Z, goal.X, goal.Z)
	if GuidePointer.reached(distance, GuidePointer.REACH.place) then
		hideAll()
		return
	end
	if markerGui then
		markerGui.Enabled = false
	end
	shown = true
	edgeArrow(camera, goal + Vector3.new(0, MARKER_HEIGHT, 0))
end

-- A place or an NPC as a trail target (NavController.Suggest), nil for a monster or nothing.
local function trailTarget(spec: Spec?): any
	if not spec or spec.model or not spec.map then
		return nil
	end
	local def = if spec.npc then Npcs.get(spec.npc) else nil
	if def then
		return {
			map = def.map,
			x = def.position.x,
			z = def.position.z,
			npc = def.id,
			kind = "npc",
			id = def.id,
			labelKey = def.nameKey,
		}
	end
	if spec.x and spec.z then
		return { map = spec.map, x = spec.x, z = spec.z, labelKey = "quest.tracker" }
	end
	return nil
end

-- Points the guide at `spec` for `source` (nil clears that source's target). Safe to call every tick. Owner
-- 2026-12-10 (the first hour): the highest source with a target leads (the tutorial over the story guide). A place or an
-- NPC goes to the trail (NavController.Suggest), a monster is drawn here.
function GuidePointerController.Set(source: string, spec: Spec?)
	specs[source] = spec :: any -- nil clears the source
	if NavController then
		NavController.Suggest(trailTarget(lead()))
	end
end

function GuidePointerController.Init(registry)
	NavController = registry.Get("NavController")
end

function GuidePointerController.Start()
	RunService.RenderStepped:Connect(function()
		local ok, err = pcall(render :: any)
		if not ok then
			warn("[Guide] " .. tostring(err))
			hideAll()
		end
	end)
end

return GuidePointerController
