--!strict
-- Gathering and fishing on the client (DESIGN §12): prompts on nodes tagged "GatherNode" ("Mine" / "Pick" /
-- "Fish" [E], hidden while the node is depleted), a placeholder pickaxe swinging while mining (state
-- `gather`) and the fishing minigame (state `fishing` + FishingBite event). Also owns the stone destination picker
-- window.
-- Owner 2026-12-10: fishing needs the rod in the hand (the backpack's "Use", FishingService); with it a spot's prompt
-- says "Zarzuć" and casts at the water in front of the player, and a click / tap on the water near a spot casts right
-- there (ClickMoveController.Claim, before click to move). An attack target puts the rod away (StowRod). The rod, the
-- line, the bobber and the poses of every character: Controllers/FishingLookController, AnimationController.

local CollectionService = game:GetService("CollectionService")
local Workspace = game:GetService("Workspace")
local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Fish = require(ReplicatedStorage.Shared.Data.Fish)
local FishingGame = require(script.Parent.Parent.UI.Screens.FishingGame)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GatherNodes = require(ReplicatedStorage.Shared.Data.GatherNodes)
local ItemText = require(script.Parent.Parent.UI.ItemText)
local Keybinds = require(script.Parent.Parent.UI.Keybinds)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.UI.NetCall)
local Sounds = require(script.Parent.Parent.UI.Sounds)
local State = require(script.Parent.Parent.UI.State)
local StonePicker = require(script.Parent.Parent.UI.Screens.StonePicker)
local Text = require(script.Parent.Parent.UI.Text)
local Toast = require(script.Parent.Parent.UI.Components.Toast)

local GatherController = {
	Name = "GatherController",
	Deps = { "UIController", "WindowManager", "ClickMoveController", "TargetController" },
}

local TAG = "GatherNode"
local FISH_ACTION = "VaelthornFishingPress"

local scope = Fusion.scoped(Fusion)
local WindowManager: any

local fishingPhase = scope:Value(nil :: string?)
local fishingParams = scope:Value(nil :: FishingGame.Params?)
local fishingRound = scope:Value(0)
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

-- Pickaxe placeholder --------------------------------------------------------------------------------

local swingToken = 0

local function startSwing(category: string)
	swingToken += 1
	local token = swingToken
	local character = Players.LocalPlayer.Character
	local hand = character
		and (character:FindFirstChild("RightHand") or character:FindFirstChild("Right Arm")) :: BasePart?
	if not hand then
		return
	end
	local tool: Part? = nil
	local weld: Weld? = nil
	if category == "ore" then
		local p = Instance.new("Part")
		p.Name = "VaelthornPickaxe"
		p.Size = Vector3.new(0.3, 2.6, 0.3)
		p.Color = Color3.fromHex("#8A6B4A")
		p.CanCollide = false
		p.Massless = true
		local head = Instance.new("Part")
		head.Size = Vector3.new(2, 0.35, 0.35)
		head.Color = Color3.fromHex("#8E8E93")
		head.CanCollide = false
		head.Massless = true
		local headWeld = Instance.new("Weld")
		headWeld.Part0 = p
		headWeld.Part1 = head
		headWeld.C0 = CFrame.new(0, 1.2, 0)
		headWeld.Parent = head
		head.Parent = p
		local w = Instance.new("Weld")
		w.Part0 = hand
		w.Part1 = p
		w.C0 = CFrame.new(0, -0.4, -0.6) * CFrame.Angles(math.rad(-90), 0, 0)
		w.Parent = p
		p.Parent = character
		tool, weld = p, w
	end
	task.spawn(function()
		local up = true
		while swingToken == token do
			if weld then
				local angle = if up then -40 else 30
				TweenService:Create(weld, TweenInfo.new(0.25, Enum.EasingStyle.Quad), {
					C0 = CFrame.new(0, -0.4, -0.6) * CFrame.Angles(math.rad(-90 + angle), 0, 0),
				}):Play()
				if not up then
					Sounds.play("hit")
				end
			end
			up = not up
			task.wait(0.28)
		end
		if tool then
			tool:Destroy()
		end
	end)
end

local function stopSwing()
	swingToken += 1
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
		prompt.Enabled = model:GetAttribute("Available") ~= false
	end
	refresh()
	model:GetAttributeChangedSignal("Available"):Connect(refresh)
	scope:Observer(Text.Lang):onChange(refresh)
	if kind.category == "fishing" then
		prompt.PromptShown:Connect(refresh) -- the rod may have come out since
	end
	prompt.Parent = anchor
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
	Toast.push(Text.now("fish.recast"), "info", 3)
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
			Sounds.play("levelUp")
			-- owner 2026-12-15: a find (Data/Fish finds) says so; a chest find has no item of its own
			if result.fish then
				local n = tonumber(result.n) or 1
				local name = ItemText.name(result.fish) .. (if n > 1 then ` ×{n}` else "")
				Toast.push(Text.now(if result.find then "fish.found" else "fish.caught", { name = name }), "success", 4)
			end
			if result.chest then
				Toast.push(Text.now("fish.chest", { gold = result.gold or 0 }), "success", 5)
			end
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

	WindowManager.Register({
		id = "stonepicker",
		titleKey = "window.stonepicker.title",
		size = Vector2.new(520, 460),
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

	-- Mining / picking animation follows state `gather`.
	scope:Observer(State.Value({ "gather" })):onChange(function()
		local gather = State.Get({ "gather" })
		if type(gather) == "table" then
			startSwing(gather.category or "herb")
		else
			stopSwing()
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
		Sounds.play("levelUp")
		fishingParams:set(params)
		fishingPhase:set("bite")
		fishingRound:set(Fusion.peek(fishingRound) + 1)
		bindPress(true)
	end)
end

return GatherController
