--!strict
-- Gathering and fishing on the client (DESIGN §12): prompts on nodes tagged "GatherNode" ("Mine" / "Pick" /
-- "Fish" [E]) and the fishing minigame (state `fishing` + FishingBite event). Also owns the stone destination picker
-- window.
-- Owner 2026-12-15 (audit R01 zbieranie): P1 a node this player gathered (state `gatherSpent`, Logic/GatherSpot)
-- looks spent only here (Data/GatherLooks.spent: the vein mined out, the plant cut), its prompt is off and a
-- "Back in 0:42" label hangs over it until it grows back; a successful gather sends a piece of the ore / a sprig into
-- our hands (GatherLookController.Haul). P2 every ore and herb glints in its colour now and then
-- (Data/GatherLooks.glint) and the nearest one in reach gets a warm outline (`near`). The motion, the pickaxe and the
-- effects of gathering: Controllers/GatherLookController.
-- Owner 2026-12-10: fishing needs the rod in the hand (the backpack's "Use", FishingService); with it a spot's prompt
-- says "Zarzuć" and casts at the water in front of the player, and a click / tap on the water near a spot casts right
-- there (ClickMoveController.Claim, before click to move). An attack target puts the rod away (StowRod). The rod, the
-- line, the bobber and the poses of every character: Controllers/FishingLookController, AnimationController.

local CollectionService = game:GetService("CollectionService")
local Workspace = game:GetService("Workspace")
local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fish = require(ReplicatedStorage.Shared.Data.Fish)
local CatchCard = require(script.Parent.Parent.UI.Screens.CatchCard)
local FishingGame = require(script.Parent.Parent.UI.Screens.FishingGame)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GatherLooks = require(ReplicatedStorage.Shared.Data.GatherLooks)
local GatherNodes = require(ReplicatedStorage.Shared.Data.GatherNodes)
local GatherSpot = require(ReplicatedStorage.Shared.Logic.GatherSpot)
local Keybinds = require(script.Parent.Parent.UI.Keybinds)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.UI.NetCall)
local Sounds = require(script.Parent.Parent.UI.Sounds)
local State = require(script.Parent.Parent.UI.State)
local StonePicker = require(script.Parent.Parent.UI.Screens.StonePicker)
local Streamed = require(script.Parent.Parent.Util.Streamed)
local Text = require(script.Parent.Parent.UI.Text)
local Textures = require(script.Parent.Parent.Vfx.Textures)
local Theme = require(script.Parent.Parent.UI.Theme)
local Toast = require(script.Parent.Parent.UI.Components.Toast)

local GatherController = {
	Name = "GatherController",
	Deps = { "UIController", "WindowManager", "ClickMoveController", "TargetController", "GatherLookController" },
}

local TAG = "GatherNode"
local FISH_ACTION = "VaelthornFishingPress"

local scope = Fusion.scoped(Fusion)
local WindowManager: any
local GatherLookController: any

local fishingPhase = scope:Value(nil :: string?)
local fishingParams = scope:Value(nil :: FishingGame.Params?)
local fishingRound = scope:Value(0)
-- owner 2026-12-16 (lowienie-R02): the catch card after a catch (UI/Screens/CatchCard)
local catchCard = scope:Value(nil :: CatchCard.Catch?)
local catchShown = scope:Value(0)
local currentSession: string? = nil
-- audit P5 (2026-12-15): the last cast (spot uid + aim) and until when Space / A casts it again after a catch
local lastCast: { uid: string, aim: Vector3?, untilAt: number }? = nil
local RECAST_SECONDS = 8
local RECAST_ACTION = "VaelthornFishingRecast"
local pressSignal: { press: (() -> ())? } = {}

local stoneIndex = scope:Value(nil :: number?)
local stoneSets = scope:Value(false)
-- owner 2026-12-09 (Logic/StonePlaces): the map whose places the picker shows, and the map of a Map Stone set to a map
-- before the places came (only its places)
local stoneShown = scope:Value(nil :: string?)
local stoneMap = scope:Value(nil :: string?)
-- owner 2026-12-09: the place whose details and button are folded out (names only at first)
local stoneOpen = scope:Value(nil :: string?)

local function toastError(err: string?)
	NetCall.fail(err)
end

-- Personal nodes and their look (owner 2026-12-15, P1 / P2) ------------------------------------------------------

type Node = { model: Model, kind: GatherNodes.NodeKind, spot: string, prompt: ProximityPrompt? }
-- the ore and herb nodes streamed in on this client, by model and by spot
local nodeOf: { [Model]: Node } = {}
local bySpot: { [string]: Node } = {}
-- what a spent look changed on each piece (to put it back)
type Saved = { color: Color3, transparency: number, material: Enum.Material }
local saved: { [BasePart]: Saved } = setmetatable({} :: any, { __mode = "k" })
local shownSpent: { [Model]: boolean? } = {}
local spentSeen: { [string]: number }? = nil -- the spots of the last state (nil before the first)

local function spentUntil(spot: string): number?
	local list = State.Get({ "gatherSpent" })
	local untilTime = if type(list) == "table" then list[spot] else nil
	if type(untilTime) == "number" and untilTime > Workspace:GetServerTimeNow() then
		return untilTime
	end
	return nil
end

local function rockLook(kind: GatherNodes.NodeKind): (Color3, Enum.Material)
	local look = GatherLooks.get(kind.id)
	if look and look.kind == "ore" then
		local ok, material = pcall(function()
			return (Enum.Material :: any)[look.ore.rock.material]
		end)
		return Color3.fromHex(look.ore.rock.color), if ok and material then material else Enum.Material.Slate
	end
	return Color3.fromHex(kind.look.color), Enum.Material.Slate
end

local function timerLabel(node: Node): BillboardGui?
	local anchor = node.model.PrimaryPart
	if not anchor then
		return nil
	end
	local old = anchor:FindFirstChild("VaelthornGatherTimer")
	if old and old:IsA("BillboardGui") then
		return old
	end
	local cfg = GatherLooks.spent
	local gui = Instance.new("BillboardGui")
	gui.Name = "VaelthornGatherTimer"
	gui.Adornee = anchor
	gui.Size = UDim2.fromOffset(130, 30)
	gui.StudsOffsetWorldSpace = Vector3.new(0, cfg.timerHeight, 0)
	gui.MaxDistance = cfg.timerDistance
	gui.LightInfluence = 0
	local label = Instance.new("TextLabel")
	label.Name = "Label"
	label.AnchorPoint = Vector2.new(0.5, 0.5)
	label.Position = UDim2.fromScale(0.5, 0.5)
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundColor3 = Theme.Iron.Surface
	label.BackgroundTransparency = 0.2
	label.TextColor3 = Theme.Iron.Text
	label.FontFace = Theme.Fonts.BodyBold
	label.TextSize = Theme.TextSize.Small
	label.Parent = gui
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.5, 0)
	corner.Parent = label
	local stroke = Instance.new("UIStroke")
	stroke.Color = Theme.Iron.Border
	stroke.Thickness = 1.5
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	stroke.Parent = label
	gui.Parent = anchor
	return gui
end

-- Shows the node spent (true) or whole (false) for this player.
local function showSpent(node: Node, spentNow: boolean)
	local model = node.model
	if (shownSpent[model] == true) == spentNow then
		return
	end
	shownSpent[model] = if spentNow then true else nil
	local cfg = GatherLooks.spent
	local rockColor, rockMaterial = rockLook(node.kind)
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") then
			local look = GatherSpot.spentLook(item.Name)
			if not look then
				continue
			end
			if spentNow then
				saved[item] = saved[item]
					or { color = item.Color, transparency = item.Transparency, material = item.Material }
				local base = saved[item]
				if look == "ore" then
					item.Color = rockColor:Lerp(Color3.new(0, 0, 0), 1 - cfg.oreShade)
					item.Material = rockMaterial
				elseif look == "rock" then
					item.Color = base.color:Lerp(Color3.new(0, 0, 0), 1 - cfg.rockShade)
				elseif look == "hide" then
					item.Transparency = 1
				elseif look == "wilt" then
					item.Color = Color3.fromHex(cfg.wiltColor)
				end
			else
				local base = saved[item]
				if base then
					item.Color = base.color
					item.Transparency = base.transparency
					item.Material = base.material
				end
			end
		elseif item:IsA("Light") or (item:IsA("ParticleEmitter") and item.Name == "VaelthornGlint") then
			(item :: any).Enabled = not spentNow
		end
	end
	if node.prompt then
		node.prompt.Enabled = not spentNow and model:GetAttribute("Available") ~= false
	end
	if spentNow then
		timerLabel(node)
	else
		local anchor = model.PrimaryPart
		local gui = anchor and anchor:FindFirstChild("VaelthornGatherTimer")
		if gui then
			gui:Destroy()
		end
	end
end

local function refreshSpent(node: Node)
	showSpent(node, spentUntil(node.spot) ~= nil)
end

-- The glint of an ore or herb (P2): a few soft stars of its accent colour around its main part.
local function addGlint(node: Node)
	local anchor = node.model.PrimaryPart
	if not anchor or anchor:FindFirstChild("VaelthornGlint") then
		return
	end
	local cfg = GatherLooks.glint
	local e = Instance.new("ParticleEmitter")
	e.Name = "VaelthornGlint"
	e.Rate = cfg.rate
	e.Lifetime = NumberRange.new(cfg.life[1], cfg.life[2])
	e.Speed = NumberRange.new(cfg.lift / cfg.life[2], cfg.lift / cfg.life[1])
	e.EmissionDirection = Enum.NormalId.Top
	e.SpreadAngle = Vector2.new(25, 25)
	e.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0),
		NumberSequenceKeypoint.new(0.35, cfg.size),
		NumberSequenceKeypoint.new(1, 0),
	})
	e.Rotation = NumberRange.new(0, 90)
	e.RotSpeed = NumberRange.new(-40, 40)
	e.Color = ColorSequence.new(Color3.fromHex(node.kind.look.accent))
	-- from the main part's surface (the big rock, the stem)
	e.Shape = Enum.ParticleEmitterShape.Box
	e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface
	e.LightEmission = 1
	e.LightInfluence = 0
	if not Textures.particle(e, "star", 1) then
		Textures.plainParticle(e)
	end
	e.Enabled = not shownSpent[node.model]
	e.Parent = anchor
end

-- The warm outline of the nearest node in reach (P2), off while gathering.
local outline: Highlight? = nil
local function outlineOf(): Highlight
	if outline and outline.Parent then
		return outline
	end
	local cfg = GatherLooks.near
	local h = Instance.new("Highlight")
	h.Name = "VaelthornGatherNear"
	h.FillColor = Color3.fromHex(cfg.color)
	h.OutlineColor = Color3.fromHex(cfg.color)
	h.FillTransparency = cfg.fill
	h.OutlineTransparency = cfg.outline
	h.DepthMode = Enum.HighlightDepthMode.Occluded
	h.Enabled = false
	h.Parent = Workspace
	outline = h
	return h
end

local function updateOutline()
	local h = outlineOf()
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") or State.Get({ "gather" }) ~= nil then
		h.Enabled = false
		return
	end
	local reach = GatherNodes.RANGE + GatherLooks.near.reach
	local best: Model? = nil
	local bestDistance = reach
	for model, node in nodeOf do
		local anchor = model.PrimaryPart
		if anchor and not shownSpent[model] and model:GetAttribute("Available") ~= false then
			local d = ((anchor.Position - root.Position) * Vector3.new(1, 0, 1)).Magnitude
			if d <= bestDistance and node.kind.category ~= "fishing" then
				best, bestDistance = model, d
			end
		end
	end
	h.Adornee = best
	h.Enabled = best ~= nil
end

-- Timers over spent nodes, nodes growing back, the outline.
local function tick()
	local now = Workspace:GetServerTimeNow()
	for model in shownSpent do
		local node = nodeOf[model]
		if not node then
			shownSpent[model] = nil
			continue
		end
		local untilTime = spentUntil(node.spot)
		if not untilTime then
			showSpent(node, false)
			continue
		end
		local anchor = model.PrimaryPart
		local gui = anchor and anchor:FindFirstChild("VaelthornGatherTimer")
		local label = gui and gui:FindFirstChild("Label")
		if label and label:IsA("TextLabel") then
			label.Text = Text.now("gather.back", { t = GatherSpot.clock(GatherSpot.left(untilTime, now)) })
		end
	end
	updateOutline()
end

-- The state `gatherSpent` changed: new spots go spent (our gather there just succeeded: the haul), gone ones whole.
local function onSpent()
	local list = State.Get({ "gatherSpent" })
	local current: { [string]: number } = if type(list) == "table" then list else {}
	local before = spentSeen
	for spot, node in bySpot do
		refreshSpent(node)
		if before and current[spot] ~= nil and before[spot] ~= current[spot] then
			GatherLookController.Haul(node.model, node.kind)
		end
	end
	spentSeen = table.clone(current)
end

-- The rod and the cast (owner 2026-12-10) ------------------------------------------------------------------------

local function rodOut(): boolean
	local character = Players.LocalPlayer.Character
	return character ~= nil and character:GetAttribute("RodOut") == true
end

local function rootPart(): BasePart?
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function waterParams(): RaycastParams
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { Workspace.Terrain }
	params.IgnoreWater = false
	return params
end

-- The water surface straight under a point (terrain water), or nil.
local function waterAt(x: number, z: number, y: number): Vector3?
	local hit = Workspace:Raycast(Vector3.new(x, y + 12, z), Vector3.new(0, -40, 0), waterParams())
	return if hit and hit.Material == Enum.Material.Water then hit.Position else nil
end

-- The pond of a fishing spot's model (the buoys' middle) or its pivot.
local function pondOf(model: Model): Vector3
	local pond = model:GetAttribute("Pond")
	return if typeof(pond) == "Vector3" and pond ~= Vector3.zero then pond else model:GetPivot().Position
end

-- Water in front of the player (towards the pond when they face away), the nearer the middle distance the better.
local function aimAhead(model: Model): Vector3?
	local root = rootPart()
	if not root then
		return nil
	end
	local flat = Vector3.new(1, 0, 1)
	local look = root.CFrame.LookVector * flat
	local toPond = (pondOf(model) - root.Position) * flat
	if toPond.Magnitude > 1 and (look.Magnitude < 0.1 or look.Unit:Dot(toPond.Unit) < 0.3) then
		look = toPond
	end
	if look.Magnitude < 0.1 then
		return nil
	end
	look = look.Unit
	for _, d in { 12, 10, 14, 8, 16, 6, 18 } do
		local p = root.Position + look * d
		local hit = waterAt(p.X, p.Z, root.Position.Y)
		if hit then
			return hit
		end
	end
	return nil
end

-- owner 2026-12-10: without the rod in the hand the server takes it from the backpack first
local function startFishing(uid: string, aim: Vector3?)
	lastCast = { uid = uid, aim = aim, untilAt = 0 }
	ContextActionService:UnbindAction(RECAST_ACTION)
	task.spawn(function()
		local ok, err, sessionId = Net.Invoke("StartFishing", uid, aim)
		if ok then
			currentSession = sessionId
			Sounds.play("click")
		else
			toastError(err)
		end
	end)
end

-- A click / tap on the water while the rod is in the hand: cast there at the nearest spot (true = the click is taken).
local function castAtClick(screenPosition: Vector2): boolean
	if not rodOut() then
		return false
	end
	local camera = Workspace.CurrentCamera
	local root = rootPart()
	if not camera or not root then
		return false
	end
	local ray = camera:ViewportPointToRay(screenPosition.X, screenPosition.Y)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { Players.LocalPlayer.Character :: any }
	params.IgnoreWater = false
	local hit = Workspace:Raycast(ray.Origin, ray.Direction * 500, params)
	if not hit or hit.Material ~= Enum.Material.Water then
		return false
	end
	if State.Get({ "fishing" }) ~= nil then
		-- audit P5: a click on the water during the minigame counts as its press
		if Fusion.peek(fishingPhase) == "bite" and pressSignal.press then
			pressSignal.press()
		end
		return true
	end
	local flat = Vector3.new(1, 0, 1)
	-- owner 2026-12-15: the rod in the hand sets the range (Data/Rods, FishingService attribute RodRange)
	local character = Players.LocalPlayer.Character
	local range = character and character:GetAttribute("RodRange")
	if
		((hit.Position - root.Position) * flat).Magnitude > (if type(range) == "number" then range else Fish.CAST_RANGE)
	then
		Toast.push(Text.now("fish.tooFar"), "warning")
		return true
	end
	local best: Model? = nil
	local bestDistance = Fish.POND_RANGE
	for _, instance in CollectionService:GetTagged(TAG) do
		local kindId = instance:GetAttribute("Kind")
		local kind = if type(kindId) == "string" then GatherNodes.get(kindId) else nil
		if instance:IsA("Model") and kind and kind.category == "fishing" then
			local d = ((pondOf(instance) - hit.Position) * flat).Magnitude
			if d <= bestDistance then
				best, bestDistance = instance, d
			end
		end
	end
	local uid = best and best:GetAttribute("Uid")
	if type(uid) ~= "string" then
		Toast.push(Text.now("fish.noSpot"), "warning")
		return true
	end
	startFishing(uid, hit.Position)
	return true
end

-- Prompts ----------------------------------------------------------------------------------------

local function decorate(model: Instance)
	if not model:IsA("Model") then
		return
	end
	local kindId = model:GetAttribute("Kind")
	local kind = if type(kindId) == "string" then GatherNodes.get(kindId) else nil
	local anchor = model.PrimaryPart or model:FindFirstChildWhichIsA("BasePart")
	if not kind or not anchor or anchor:FindFirstChild("VaelthornGather") then
		return
	end
	local node: Node? = nil
	local spot = model:GetAttribute("Spot")
	if kind.category ~= "fishing" and type(spot) == "string" then
		node = { model = model, kind = kind, spot = spot }
	end
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "VaelthornGather"
	Keybinds.bindPrompt(prompt, "interact")
	prompt.HoldDuration = 0
	prompt.RequiresLineOfSight = false
	prompt.MaxActivationDistance = GatherNodes.RANGE + (if kind.category == "fishing" then 12 else 0)
	local function refresh()
		local action = `gather.action.{kind.category}`
		if kind.category == "fishing" then
			action = "gather.action.cast"
		end
		prompt.ActionText = Text.now(action)
		prompt.ObjectText = Text.now(kind.nameKey)
		if kind.category == "fishing" then
			-- audit P7: the spot's level on its sign
			prompt.ObjectText = Text.now("fish.spotLevel", { name = prompt.ObjectText, level = kind.level })
		end
		prompt.Enabled = model:GetAttribute("Available") ~= false and not shownSpent[model]
	end
	refresh()
	local available = model:GetAttributeChangedSignal("Available"):Connect(refresh)
	local unwatchLang = scope:Observer(Text.Lang):onChange(refresh)
	if kind.category == "fishing" then
		prompt.PromptShown:Connect(refresh) -- the rod may have come out since
	end
	prompt.Parent = anchor
	if node then
		node.prompt = prompt
		nodeOf[model] = node
		bySpot[node.spot] = node
		addGlint(node)
		refreshSpent(node)
	end
	-- 2026-12-25: whole again and without our prompt and glint, so that the same node is set up anew when it streams in
	-- again (it kept the prompt and was never looked after again)
	Streamed.untilGone(model, { available }, function()
		unwatchLang()
		if node and nodeOf[model] == node then
			showSpent(node, false)
			nodeOf[model] = nil
			if bySpot[node.spot] == node then
				bySpot[node.spot] = nil
			end
		end
		prompt:Destroy()
		local glint = anchor:FindFirstChild("VaelthornGlint")
		if glint then
			glint:Destroy()
		end
	end)
	prompt.Triggered:Connect(function()
		local uid = model:GetAttribute("Uid")
		if type(uid) ~= "string" then
			return
		end
		if kind.category == "fishing" then
			if State.Get({ "fishing" }) == nil then
				startFishing(uid, aimAhead(model :: Model))
			end
			return
		end
		task.spawn(function()
			local ok, err = Net.Invoke("StartGather", uid)
			if not ok then
				toastError(err)
			end
		end)
	end)
end

-- Fishing ----------------------------------------------------------------------------------------

local function bindPress(enabled: boolean)
	if enabled then
		ContextActionService:BindActionAtPriority(FISH_ACTION, function(_, inputState)
			if inputState == Enum.UserInputState.Begin and pressSignal.press then
				pressSignal.press()
			end
			return Enum.ContextActionResult.Sink
		end, false, Enum.ContextActionPriority.High.Value, Enum.KeyCode.Space, Enum.KeyCode.ButtonA)
	else
		ContextActionService:UnbindAction(FISH_ACTION)
	end
end

-- audit P5: after a catch Space / A casts at the same spot again for a few seconds (touch: a tap on the water).
local function offerRecast()
	local cast = lastCast
	if not cast then
		return
	end
	cast.untilAt = os.clock() + RECAST_SECONDS
	ContextActionService:BindActionAtPriority(RECAST_ACTION, function(_, inputState)
		if inputState ~= Enum.UserInputState.Begin then
			return Enum.ContextActionResult.Pass
		end
		local now = lastCast
		ContextActionService:UnbindAction(RECAST_ACTION)
		if now and os.clock() <= now.untilAt and rodOut() and State.Get({ "fishing" }) == nil then
			startFishing(now.uid, now.aim)
			return Enum.ContextActionResult.Sink
		end
		return Enum.ContextActionResult.Pass
	end, false, Enum.ContextActionPriority.High.Value, Enum.KeyCode.Space, Enum.KeyCode.ButtonA)
	task.delay(RECAST_SECONDS, function()
		if lastCast == cast and os.clock() >= cast.untilAt then
			ContextActionService:UnbindAction(RECAST_ACTION)
		end
	end)
end

local function onFinish(hits: number)
	local sessionId = currentSession
	bindPress(false)
	if not sessionId then
		return
	end
	currentSession = nil
	task.spawn(function()
		local ok, err, result = Net.Invoke("FishingResult", sessionId, hits)
		if ok and result then
			Sounds.play("fishCatch")
			-- owner 2026-12-16 (lowienie-R02): the catch card instead of the toasts
			catchCard:set(result)
			catchShown:set(Fusion.peek(catchShown) + 1)
			offerRecast()
		else
			toastError(err)
		end
	end)
end

local function onCancel()
	bindPress(false)
	currentSession = nil
	Net.Send("CancelFishing")
end

-- The Stone of Travel's picker (owner 2026-12-15: the only stone that picks; a boss dungeon is a place of its cave).
function GatherController.OpenStonePicker(index: number, sets: boolean?, map: string?)
	stoneIndex:set(index)
	stoneSets:set(sets == true)
	stoneShown:set(nil)
	stoneMap:set(map)
	stoneOpen:set(nil)
	WindowManager.Open("stonepicker")
end

function GatherController.Init(registry)
	WindowManager = registry.Get("WindowManager")
	GatherLookController = registry.Get("GatherLookController")
	registry.Get("ClickMoveController").Claim(castAtClick)
	-- an attack target puts the rod away (the weapon comes back)
	local TargetController = registry.Get("TargetController")
	scope:Observer(TargetController.Target):onChange(function()
		if Fusion.peek(TargetController.Target) ~= nil and rodOut() then
			Net.Send("StowRod")
		end
	end)
	local UIController = registry.Get("UIController")
	FishingGame(scope, {
		Phase = fishingPhase,
		Params = fishingParams,
		Round = fishingRound,
		OnFinish = onFinish,
		OnCancel = onCancel,
		PressSignal = pressSignal,
	}).Parent =
		UIController.GetLayer("Windows")
	CatchCard.new(scope, { Card = catchCard, Shown = catchShown }).Parent = UIController.GetLayer("Windows")

	WindowManager.Register({
		id = "stonepicker",
		titleKey = "window.stonepicker.title",
		size = WindowManager.Size("S"), -- HUD R02: was 520 x 460
		build = function(s)
			return StonePicker(s, {
				Index = stoneIndex,
				Sets = stoneSets,
				Shown = stoneShown,
				Map = stoneMap,
				Open = stoneOpen,
				ShowModal = function(spec: any)
					WindowManager.ShowModal(spec)
				end,
				Close = function()
					WindowManager.Close("stonepicker")
				end,
			})
		end,
	})
end

function GatherController.Start()
	for _, instance in CollectionService:GetTagged(TAG) do
		task.spawn(decorate, instance)
	end
	CollectionService:GetInstanceAddedSignal(TAG):Connect(function(instance)
		task.defer(decorate, instance)
	end)

	-- 2026-12-15 (P1): this player's spent nodes; a timer loop for their labels, regrowth and the outline (P2)
	scope:Observer(State.Value({ "gatherSpent" })):onChange(onSpent)
	if State.HasSnapshot() then
		onSpent()
	end
	task.spawn(function()
		while true do
			task.wait(0.25)
			tick()
		end
	end)

	-- Fishing state: waiting (bobber) -> bite (minigame) -> cleared.
	scope:Observer(State.Value({ "fishing" })):onChange(function()
		local fishing = State.Get({ "fishing" })
		if type(fishing) ~= "table" then
			fishingPhase:set(nil)
			bindPress(false)
			return
		end
		currentSession = fishing.sessionId
		if fishing.phase == "waiting" then
			fishingPhase:set("waiting")
		end
	end)

	Net.On("FishingBite", function(sessionId: string, params: FishingGame.Params)
		if sessionId ~= currentSession then
			return
		end
		Sounds.play("fishBite")
		fishingParams:set(params)
		fishingPhase:set("bite")
		fishingRound:set(Fusion.peek(fishingRound) + 1)
		bindPress(true)
	end)
end

return GatherController
