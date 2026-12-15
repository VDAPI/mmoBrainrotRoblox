--!strict
-- alchemia: kociol (2026-12-15): the Cauldron of Experiments on the client.
--   * The cauldron (tag AlchemyCauldron, its anchor part CauldronFx; server World/Cauldron) gets a "Warz [E]" prompt
--     (the interact key, a tap, close by) that opens the window (UI/Screens/CauldronWindow); walking away closes it.
--   * Its look lives here, for everyone around: a fire under it, a slow bubbling and steam over the liquid. When anyone
--     brews (the anchor's BrewSeq), the liquid takes the ingredients' colour, bubbles hard and throws a tall column of
--     coloured smoke for Data/Experiments.BREW_SECONDS, with the bubbling sound; the result (ResultSeq) is a flash and
--     a burst of stars in the potion's colour, or a grey murky puff.
--   * A brew of our own (BrewExperiment / BrewKnown) keeps its result back until the cauldron is done; a discovery
--     then plays the discovery sound and opens the book's page.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local CauldronState = require(script.Parent.Parent.UI.CauldronState)
local CauldronWindow = require(script.Parent.Parent.UI.Screens.CauldronWindow)
local Experiments = require(ReplicatedStorage.Shared.Data.Experiments)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemText = require(script.Parent.Parent.UI.ItemText)
local Keybinds = require(script.Parent.Parent.UI.Keybinds)
local NetCall = require(script.Parent.Parent.UI.NetCall)
local NpcWindow = require(script.Parent.Parent.UI.NpcWindow)
local Text = require(script.Parent.Parent.UI.Text)
local Textures = require(script.Parent.Parent.Vfx.Textures)
local Toast = require(script.Parent.Parent.UI.Components.Toast)

local CauldronController = {
	Name = "CauldronController",
	Deps = { "WindowManager", "SfxController" },
}

local TAG = "AlchemyCauldron"
local ANCHOR = "CauldronFx"
local WINDOW = "cauldron"
local CLOSE_SLACK = 4 -- studs past the cauldron's range before the window closes
local IDLE_LIQUID = Color3.fromRGB(46, 96, 70)
local BUBBLE_EVERY = 0.75 -- seconds between the bubbling sounds of a brew

local WindowManager: any
local SfxController: any

local scope = Fusion.scoped(Fusion)
local anchor: BasePart? = nil

-- Effects on the anchor -------------------------------------------------------------------------------------------

type Fx = {
	bubbles: ParticleEmitter,
	steam: ParticleEmitter,
	column: ParticleEmitter,
	burst: ParticleEmitter,
	puff: ParticleEmitter,
	light: PointLight,
	liquid: BasePart?,
}
local fx: Fx? = nil

local function emitter(parent: Instance, texture: string, props: { [string]: any }): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	for k, v in props do
		(e :: any)[k] = v
	end
	if not Textures.particle(e, texture) then
		Textures.plainParticle(e)
	end
	e.Parent = parent
	return e
end

local function seq(a: number, b: number): NumberSequence
	return NumberSequence.new({ NumberSequenceKeypoint.new(0, a), NumberSequenceKeypoint.new(1, b) })
end

local function buildFx(part: BasePart): Fx
	local fire = part.Parent and (part.Parent :: Instance):GetAttribute("FireDrop")
	if type(fire) == "number" then
		local hearth = Instance.new("Attachment")
		hearth.Name = "Hearth"
		hearth.Position = Vector3.new(0, -fire, 0)
		hearth.Parent = part
		emitter(hearth, "fire", {
			Rate = 14,
			Lifetime = NumberRange.new(0.6, 0.9),
			Speed = NumberRange.new(1, 2),
			SpreadAngle = Vector2.new(15, 15),
			Size = seq(1.6, 0.4),
			Transparency = seq(0.1, 1),
			Color = ColorSequence.new(Color3.fromRGB(255, 200, 110), Color3.fromRGB(255, 90, 30)),
			LightEmission = 1,
			Acceleration = Vector3.new(0, 2, 0),
		})
		local glow = Instance.new("PointLight")
		glow.Color = Color3.fromRGB(255, 140, 60)
		glow.Brightness = 1.6
		glow.Range = 14
		glow.Shadows = false
		glow.Parent = hearth
	end
	local bubbles = emitter(part, "poisonBubble", {
		Rate = 5,
		Lifetime = NumberRange.new(0.5, 0.9),
		Speed = NumberRange.new(0.5, 1.2),
		SpreadAngle = Vector2.new(70, 70),
		Size = seq(0.5, 0.15),
		Transparency = seq(0.1, 1),
		Color = ColorSequence.new(IDLE_LIQUID),
		LightEmission = 0.5,
		Acceleration = Vector3.new(0, 1, 0),
		Shape = Enum.ParticleEmitterShape.Disc,
		ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume,
	})
	-- the disc of bubbles as wide as the liquid
	local liquid = part.Parent and (part.Parent :: Instance):FindFirstChild("Liquid", true)
	local width = if liquid and liquid:IsA("BasePart") then math.max(liquid.Size.Y, liquid.Size.Z) * 0.8 else 3.5
	local disc = Instance.new("Part")
	disc.Name = "BubbleDisc"
	disc.Anchored = true
	disc.CanCollide = false
	disc.CanQuery = false
	disc.CanTouch = false
	disc.Transparency = 1
	disc.Size = Vector3.new(width, 0.1, width)
	disc.CFrame = part.CFrame
	disc.Parent = part
	bubbles.Parent = disc
	local steam = emitter(part, "smoke", {
		Rate = 1.5,
		Lifetime = NumberRange.new(2.5, 3.5),
		Speed = NumberRange.new(1, 1.6),
		SpreadAngle = Vector2.new(15, 15),
		Size = seq(2, 5),
		Transparency = seq(0.6, 1),
		Color = ColorSequence.new(Color3.fromRGB(200, 205, 200)),
		LightEmission = 0,
		Acceleration = Vector3.new(0, 0.6, 0),
	})
	local column = emitter(part, "smoke", {
		Rate = 0,
		Lifetime = NumberRange.new(3.5, 4.5),
		Speed = NumberRange.new(4, 6),
		SpreadAngle = Vector2.new(10, 10),
		Size = seq(3, 9),
		Transparency = seq(0.25, 1),
		LightEmission = 0.3,
		Acceleration = Vector3.new(0, 2, 0),
	})
	local burst = emitter(part, "star", {
		Rate = 0,
		Lifetime = NumberRange.new(0.8, 1.4),
		Speed = NumberRange.new(8, 14),
		SpreadAngle = Vector2.new(80, 80),
		Size = seq(1.2, 0),
		Transparency = seq(0, 1),
		LightEmission = 1,
		Acceleration = Vector3.new(0, -4, 0),
		Drag = 2,
	})
	local puff = emitter(part, "smoke", {
		Rate = 0,
		Lifetime = NumberRange.new(2, 3),
		Speed = NumberRange.new(2, 4),
		SpreadAngle = Vector2.new(60, 60),
		Size = seq(3, 7),
		Transparency = seq(0.2, 1),
		Color = ColorSequence.new(Color3.fromHex(Experiments.MURKY_COLOR), Color3.fromHex(Experiments.MURKY_COLOR2)),
		LightEmission = 0,
		Acceleration = Vector3.new(0, 1, 0),
	})
	local light = Instance.new("PointLight")
	light.Color = IDLE_LIQUID
	light.Brightness = 0.8
	light.Range = 10
	light.Shadows = false
	light.Parent = part
	return {
		bubbles = bubbles,
		steam = steam,
		column = column,
		burst = burst,
		puff = puff,
		light = light,
		liquid = if liquid and liquid:IsA("BasePart") then liquid else nil,
	}
end

local function tween(target: Instance, seconds: number, goal: { [string]: any })
	TweenService:Create(target, TweenInfo.new(seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), goal):Play()
end

local function setLiquid(f: Fx, color: Color3, seconds: number)
	f.bubbles.Color = ColorSequence.new(color)
	tween(f.light, seconds, { Color = color })
	if f.liquid then
		tween(f.liquid, seconds, { Color = color })
	end
end

local brewToken = 0

local function onBrew(part: BasePart)
	local f = fx
	if not f then
		return
	end
	brewToken += 1
	local token = brewToken
	local c1 = part:GetAttribute("BrewColor")
	local c2 = part:GetAttribute("BrewColor2")
	local color = if type(c1) == "string" then Color3.fromHex(c1) else IDLE_LIQUID
	local smoke = if type(c2) == "string" then Color3.fromHex(c2) else color
	setLiquid(f, color, 0.8)
	f.column.Color = ColorSequence.new(smoke, color)
	f.column.Rate = 14
	f.bubbles.Rate = 30
	f.steam.Rate = 0
	tween(f.light, 0.8, { Brightness = 2.4, Range = 16 })
	task.spawn(function()
		local endsAt = os.clock() + Experiments.BREW_SECONDS
		while os.clock() < endsAt and brewToken == token do
			if SfxController then
				SfxController.Play("hit.slime", part.Position, "other", nil, 0.7)
			end
			task.wait(BUBBLE_EVERY)
		end
	end)
end

local function onResult(part: BasePart)
	local f = fx
	if not f then
		return
	end
	local token = brewToken
	f.column.Rate = 0
	f.bubbles.Rate = 5
	f.steam.Rate = 1.5
	local result = part:GetAttribute("Result")
	local hex = part:GetAttribute("ResultColor")
	local color = if type(hex) == "string" then Color3.fromHex(hex) else IDLE_LIQUID
	if result == "found" then
		f.burst.Color = ColorSequence.new(Color3.new(1, 1, 1), color)
		f.burst:Emit(60)
		f.light.Color = color
		f.light.Brightness = 10
		f.light.Range = 26
		tween(f.light, 1.6, { Brightness = 0.8, Range = 10 })
		if SfxController then
			SfxController.Play("weapon.wand.hit", part.Position, "other")
		end
	else
		f.puff:Emit(25)
		tween(f.light, 1, { Brightness = 0.8, Range = 10 })
		if SfxController then
			SfxController.Play("hit.slime", part.Position, "other")
		end
	end
	task.delay(3, function()
		if brewToken == token then
			setLiquid(f, IDLE_LIQUID, 2)
		end
	end)
end

-- The prompt and the window -----------------------------------------------------------------------------------------

local function rootOf(): BasePart?
	local model = Players.LocalPlayer.Character
	local root = model and model:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function attach(target: Instance)
	local part = target:FindFirstChild(ANCHOR) or target:WaitForChild(ANCHOR, 30)
	if not part or not part:IsA("BasePart") or anchor == part then
		return
	end
	anchor = part
	fx = buildFx(part)
	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText = Text.now("cauldron.prompt")
	prompt.ObjectText = Text.now("cauldron.name")
	Keybinds.bindPrompt(prompt, "interact")
	prompt.MaxActivationDistance = Experiments.CAULDRON.range
	prompt.RequiresLineOfSight = false
	prompt.HoldDuration = 0
	prompt.Parent = part
	prompt.Triggered:Connect(function()
		WindowManager.Open(WINDOW)
	end)
	scope:Observer(Text.Lang):onChange(function()
		prompt.ActionText = Text.now("cauldron.prompt")
		prompt.ObjectText = Text.now("cauldron.name")
	end)
	part:GetAttributeChangedSignal("BrewSeq"):Connect(function()
		onBrew(part)
	end)
	part:GetAttributeChangedSignal("ResultSeq"):Connect(function()
		onResult(part)
	end)
end

local function reveal(result: CauldronState.Result)
	CauldronState.Brewing:set(nil)
	CauldronState.Result:set(result)
	local open = Fusion.peek(WindowManager.IsOpen(WINDOW))
	if result.found and result.id then
		local recipe = Experiments.get(result.id)
		SfxController.Ui(if result.page then "ui.achievement" else "ui.success")
		if result.page then
			CauldronState.Focus:set(result.id)
		end
		if not open and recipe then
			local key = if result.page then "cauldron.result.found" else "cauldron.result.again"
			Toast.push(Text.now(key, { name = ItemText.name(recipe.itemId) }), "success")
		end
	elseif not open then
		Toast.push(Text.now("cauldron.result.murky"), "info")
	end
end

-- Asks the server to brew the picked ingredients, or a found recipe from the book.
function CauldronController.Brew(ids: { string }?, known: string?)
	if Fusion.peek(CauldronState.Brewing) then
		return
	end
	task.spawn(function()
		local ok, payload
		if known then
			ok, payload = NetCall.invokeExtra("BrewKnown", known)
		elseif ids then
			ok, payload = NetCall.invokeExtra("BrewExperiment", ids)
		else
			return
		end
		if not ok or type(payload) ~= "table" then
			return
		end
		local seconds = if type(payload.seconds) == "number" then payload.seconds else Experiments.BREW_SECONDS
		CauldronState.Picked:set({})
		CauldronState.Result:set(nil)
		CauldronState.Brewing:set({ endsAt = os.clock() + seconds, seconds = seconds })
		local result: CauldronState.Result = {
			id = if type(payload.id) == "string" then payload.id else nil,
			found = payload.found == true,
			page = payload.page == true,
			first = payload.first == true,
		}
		task.delay(seconds, function()
			reveal(result)
		end)
	end)
end

function CauldronController.Init(registry)
	WindowManager = registry.Get("WindowManager")
	SfxController = registry.Get("SfxController")
	WindowManager.Register({
		id = "cauldron",
		titleKey = "window.cauldron.title",
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		build = function(s: any)
			return CauldronWindow(s, { Brew = CauldronController.Brew })
		end,
	})
end

function CauldronController.Start()
	for _, target in CollectionService:GetTagged(TAG) do
		task.spawn(attach, target)
	end
	CollectionService:GetInstanceAddedSignal(TAG):Connect(function(target: Instance)
		task.spawn(attach, target)
	end)
	-- walking away closes the window (and forgets a result shown in it)
	local untilCheck = 0
	RunService.Heartbeat:Connect(function(dt: number)
		untilCheck -= dt
		if untilCheck > 0 then
			return
		end
		untilCheck = 0.5
		local part, root = anchor, rootOf()
		if not part or not root or not Fusion.peek(WindowManager.IsOpen(WINDOW)) then
			return
		end
		local offset = root.Position - part.Position
		if Vector3.new(offset.X, 0, offset.Z).Magnitude > Experiments.CAULDRON.range + CLOSE_SLACK then
			WindowManager.Close(WINDOW)
			if not Fusion.peek(CauldronState.Brewing) then
				CauldronState.Result:set(nil)
			end
		end
	end)
end

return CauldronController
