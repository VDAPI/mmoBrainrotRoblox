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
-- R01 znaczniki (owner 2026-12-15, docs/zespol/questy/R01/znaczniki.md P4): the LED quest's target ("Prowadź",
-- QuestTrack.Target) gets the bobbing diamond with its distance in metres at EVERY level (not only up to
-- guideMaxLevel), in the quest gold (UiPalette.mark.story), with the screen-edge arrow while it is off screen; a target
-- on another map puts it over the way out (Logic/MapRoute). It rests while the player stands in the led quest's hunting
-- zone (UI/QuestZoneState) and once the target is reached. The trail on the ground stays the story guide's (up to
-- guideMaxLevel, after it only with the setting `questGuideFull`, StoryGuideController) or the player's own "Go to".

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GuidePointer = require(ReplicatedStorage.Shared.Logic.GuidePointer)
local HudSlots = require(script.Parent.Parent.UI.HudSlots)
local HuntSpot = require(ReplicatedStorage.Shared.Logic.HuntSpot)
local MapRoute = require(ReplicatedStorage.Shared.Logic.MapRoute)
local MapSketch = require(script.Parent.Parent.UI.MapSketch)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local PhoneHud = require(ReplicatedStorage.Shared.Logic.PhoneHud)
local PhoneLayout = require(script.Parent.Parent.UI.PhoneLayout)
local QuestTrack = require(script.Parent.Parent.UI.QuestTrack)
local QuestZone = require(ReplicatedStorage.Shared.Logic.QuestZone)
local QuestZoneState = require(script.Parent.Parent.UI.QuestZoneState)
local Scale = require(script.Parent.Parent.UI.Scale)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)

local GuidePointerController = {
	Name = "GuidePointerController",
	Deps = { "NavController", "CutsceneController" },
}

local NavController: any
local CutsceneController: any

-- What to point at: a map-relative place (an NPC follows its model when streamed) or a live model (a monster).
export type Spec = {
	map: string?,
	x: number?,
	z: number?,
	npc: string?,
	model: Model?,
	live: boolean?, -- a living monster of the led hunt (UI/QuestAim)
	via: { { x: number, z: number } }?, -- the way to walk there (a leading companion's)
}

local GOLD = Color3.fromHex("#FFB35C") -- the trail's warm lamp light (NavController)
local GLOW = Color3.fromHex("#FFE2B0")
local QUEST_GOLD = Theme.Mark.Story -- R01 znaczniki: the one quest gold (the diamond and its edge arrow)
local MARKER_HEIGHT = 7 -- studs over the target's ground
local EDGE, EDGE_PHONE = 64, 48 -- px of the screen-edge arrow (a phone has little room between its buttons)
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
	diamond.BackgroundColor3 = QUEST_GOLD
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
	-- viewport pixels = layer pixels (Camera:WorldToViewportPoint), also on a phone with a notch (IgnoreGuiInset alone
	-- starts the layer beside it)
	gui.ScreenInsets = Enum.ScreenInsets.None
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
	ring.Name = "Ring"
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
-- The HUD's right column (minimap, guide bar, tracker) on PC and a tablet: the arrow stays left of it.
local COLUMN = 318 -- virtual px
local function rightMargin(): number
	return if Fusion.peek(PhoneLayout.Compact) then EDGE_MARGIN else COLUMN * Fusion.peek(Scale.Value) + EDGE / 2
end

-- Studio check 2026-12-31: the HUD's elements as they stand now (also where the player moved them), in the pixels of the
-- arrow's layer: the arrow never stands on one (GuidePointer.clear). Measured a few times a second.
local BLOCKS_EVERY = 0.25
local EDGE_GAP = 6
local HOLDERS = 4 -- how deep empty frames are looked through
-- places of a phone that are lines or room for others, not something the arrow would hide
local PHONE_LOOSE = { stack = true, effects = true, targetEffects = true, castBar = true, lureUse = true }
local blocks: { GuidePointer.Block } = {}
local blocksAt = -math.huge

local function hudBlocks(now: number, gui: Instance, view: Vector2): { GuidePointer.Block }
	if now - blocksAt < BLOCKS_EVERY then
		return blocks
	end
	blocksAt = now
	blocks = {}
	local base = (gui :: ScreenGui).AbsolutePosition
	local cx, cy = view.X / 2, view.Y / 2
	local function add(left: number, top: number, w: number, h: number)
		local right, bottom = left + w, top + h
		if w <= 0 or h <= 0 or (left < cx and right > cx and top < cy and bottom > cy) then
			return
		end
		table.insert(blocks, { left = left, top = top, right = right, bottom = bottom })
	end
	-- an empty frame that only holds others (the party's rows with no party, the folded chat's room) hides nothing:
	-- what stands in it counts
	local function addItem(item: Instance, depth: number)
		if not item:IsA("GuiObject") or not item.Visible then
			return
		end
		if item.ClassName == "Frame" and item.BackgroundTransparency >= 1 and depth < HOLDERS then
			for _, part in item:GetChildren() do
				addItem(part, depth + 1)
			end
			return
		end
		local at, size = item.AbsolutePosition - base, item.AbsoluteSize
		add(at.X, at.Y, size.X, size.Y)
	end
	for _, item in Fusion.peek(HudSlots.Bound) do
		if item:IsDescendantOf(game) then
			addItem(item, 0)
		end
	end
	-- the places that are no element of the layout editor: the phone's buttons, the action bar
	local layer = HudSlots.layer()
	if not layer then
		return blocks
	end
	local k = Fusion.peek(Scale.Value)
	local origin = layer.AbsolutePosition - base
	local function addPlace(r: { left: number, top: number, right: number, bottom: number })
		add(origin.X + r.left * k, origin.Y + r.top * k, (r.right - r.left) * k, (r.bottom - r.top) * k)
	end
	if Fusion.peek(PhoneLayout.Compact) then
		local size = Fusion.peek(Scale.HudSize)
		for name, place in Fusion.peek(PhoneLayout.Places) do
			if not PHONE_LOOSE[name] then
				addPlace(PhoneHud.rect(place, size.X, size.Y))
			end
		end
	else
		addPlace(Fusion.peek(HudSlots.Zones).actionBar)
		for _, r in Fusion.peek(HudSlots.Corner) do
			addPlace(r)
		end
	end
	return blocks
end

local function edgeArrow(camera: Camera, at: Vector3, color: Color3?)
	local edge = ensureScreen()
	if not edge then
		return
	end
	local ring = edge:FindFirstChild("Ring") :: UIStroke?
	if ring then
		ring.Color = color or GOLD
	end
	local view = camera.ViewportSize
	local projected = camera:WorldToViewportPoint(at)
	local spot = GuidePointer.edge(projected.X, projected.Y, projected.Z, view.X, view.Y, EDGE_MARGIN, rightMargin())
	edge.Visible = not spot.onScreen
	if not spot.onScreen then
		local list = hudBlocks(os.clock(), edge.Parent :: Instance, view)
		local side = if Fusion.peek(PhoneLayout.Compact) then EDGE_PHONE else EDGE
		edge.Size = UDim2.fromOffset(side, side)
		local x, y = GuidePointer.clear(spot.x, spot.y, view.X / 2, view.Y / 2, side / 2 + EDGE_GAP, list)
		edge.Position = UDim2.fromOffset(x, y)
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

local rayParams = RaycastParams.new()
rayParams.FilterType = Enum.RaycastFilterType.Exclude

-- Ground height under (x, z): a ray down `length` studs from `topY`.
local function groundY(x: number, z: number, topY: number, length: number): number?
	local ignore: { Instance } = {}
	if folder then
		table.insert(ignore, folder)
	end
	if player.Character then
		table.insert(ignore, player.Character)
	end
	local monsters = Workspace:FindFirstChild("Monsters")
	if monsters then
		table.insert(ignore, monsters)
	end
	rayParams.FilterDescendantsInstances = ignore
	local hit = Workspace:Raycast(Vector3.new(x, topY, z), Vector3.new(0, -length, 0), rayParams)
	return if hit then hit.Position.Y else nil
end

-- R01 znaczniki: the world point of a map-relative quest target from here (an NPC's streamed model, else its data; a
-- target on another map: the way out on the route), with its reach radius; nil when there is none.
local function resolve(spec: Spec, from: Vector3): (Vector3?, number)
	local mapId = State.Get({ "character", "location", "map" })
	local here = Maps.get(if type(mapId) == "string" then mapId else "")
	if not here or not spec.map then
		return nil, 0
	end
	local offset = Vector3.new(here.offset.x, here.offset.y, here.offset.z)
	-- the way out from here: to another map, or to a land of this one behind the city (Mill Vale)
	local def = if spec.npc then Npcs.get(spec.npc) else nil
	local tx = if def then def.position.x else spec.x
	local tz = if def then def.position.z else spec.z
	if spec.map ~= here.id or (tx and tz) then
		local place = { map = here.id, x = from.X - offset.X, z = from.Z - offset.Z }
		local exit = MapRoute.wayOut(place, spec.map, tx, tz, MapSketch.isBuilt)
		if exit then
			local y = groundY(offset.X + exit.x, offset.Z + exit.z, from.Y + 80, 300) or from.Y
			return Vector3.new(offset.X + exit.x, y, offset.Z + exit.z), GuidePointer.REACH.place
		elseif spec.map ~= here.id then
			return nil, 0
		end
	end
	if spec.npc then
		local world = Workspace:FindFirstChild("World")
		local npcs = world and world:FindFirstChild("Npcs")
		local npcModel = npcs and npcs:FindFirstChild(spec.npc)
		if npcModel and npcModel:IsA("Model") then
			return npcModel:GetPivot().Position, GuidePointer.REACH.npc
		end
		if def and def.map == here.id then
			local x, z = offset.X + def.position.x, offset.Z + def.position.z
			return Vector3.new(x, groundY(x, z, from.Y + 80, 300) or from.Y, z), GuidePointer.REACH.npc
		end
	end
	if spec.x and spec.z then
		local x, z = offset.X + spec.x, offset.Z + spec.z
		return Vector3.new(x, groundY(x, z, from.Y + 80, 300) or from.Y, z), GuidePointer.REACH.place
	end
	return nil, 0
end

-- The quest diamond's target now: the tutorial's place while it leads, else the led quest's (shown in the tracker).
local function questSpec(): Spec?
	local tutorial = specs.tutorial
	if tutorial and not tutorial.model then
		return tutorial
	end
	if Fusion.peek(QuestTrack.Tracked) ~= true then
		return nil
	end
	local target = Fusion.peek(QuestTrack.Target)
	if not target or (target.x == nil and target.npc == nil) then
		return nil
	end
	return { map = target.map, x = target.x, z = target.z, npc = target.npc, live = target.live }
end

local RESOLVE_EVERY = 0.25 -- seconds between two resolutions of a place (raycasts); a streamed NPC follows every frame
local resolvedKey = ""
local resolvedAt = -math.huge
local resolvedGoal: Vector3? = nil
local resolvedReach = 0

-- The diamond over the led quest's target with its distance and the edge arrow; false when it does not show.
local function questDiamond(root: BasePart, camera: Camera, now: number): boolean
	local spec = questSpec()
	if not spec then
		return false
	end
	local map = State.Get({ "character", "location", "map" })
	local x, z = nil :: number?, nil :: number?
	local here = Maps.get(if type(map) == "string" then map else "")
	if here then
		x, z = root.Position.X - here.offset.x, root.Position.Z - here.offset.z
	end
	-- in the hunting zone the diamond rests (the minimap outlines the zone); 2026-12-29: once a monster of the hunt is near
	if QuestZone.inside(Fusion.peek(QuestZoneState.Zone), if type(map) == "string" then map else nil, x, z) then
		if not spec.live or not x or not z or not spec.x or not spec.z then
			return false
		elseif (spec.x - x) ^ 2 + (spec.z - z) ^ 2 < HuntSpot.REST ^ 2 then
			return false
		end
	end
	local key = `{spec.map}|{spec.npc}|{spec.x}|{spec.z}|{map}`
	if key ~= resolvedKey or spec.npc ~= nil or now - resolvedAt >= RESOLVE_EVERY then
		resolvedKey, resolvedAt = key, now
		resolvedGoal, resolvedReach = resolve(spec, root.Position)
	end
	local goal = resolvedGoal
	if not goal then
		return false
	end
	local distance = GuidePointer.flat(root.Position.X, root.Position.Z, goal.X, goal.Z)
	if GuidePointer.reached(distance, resolvedReach) then
		return false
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
	edgeArrow(camera, markerAt, QUEST_GOLD)
	return true
end

local function render()
	local root = rootPart()
	local camera = Workspace.CurrentCamera
	-- (nor over the death screen, whose layer it shone through)
	-- 2026-12-29: nor over a scene (the first flight over the city)
	if not root or not camera or State.Get({ "death" }) ~= nil or CutsceneController.IsPlaying() then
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
		edgeArrow(camera, markerAt, QUEST_GOLD)
		return
	end
	-- R01 znaczniki: the led quest's diamond at every level
	if questDiamond(root, camera, now) then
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
		return { map = spec.map, x = spec.x, z = spec.z, labelKey = "quest.tracker", via = spec.via }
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
	CutsceneController = registry.Get("CutsceneController")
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
