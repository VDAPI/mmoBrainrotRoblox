--!strict
-- Loot bags in the world (DESIGN §5.5), visible only to their owner: a small bag glowing in the colour of the
-- best item inside with its name above it. Pick up with F (prompt), E, or a click. Legendary drops add an
-- orange pillar of light, a sound and a screen flash, mythic ones a taller red pillar with embers and a red
-- flash (S30). S155b: the first valuable drop of a new character (the bag's `first`, TutorialService) gets the same
-- pillar in its rarity's colour, a toast and, picked up, the reveal with its own title.
-- UI plan package B (owner 2026-11-10: "too much text, things covering each other, nothing folds"; owner questions 1
-- and UI 10): picking such an item up shows one of UI/Notify's cards (the title and the item; the PC corner, a phone's
-- M zone) and the reveal opens from its 'Szczegóły', never by itself. The card names that item, so it gets no
-- "+1 <name>" toast (one home, UI-ZASADY §1; seams 2026-11-11); the rest of the bag keeps its toasts. The pickup then
-- goes on to the better-item card (LootComfortController, through LootController.OnPicked) with the carded item, which
-- that card passes over: the reveal has its own "Załóż".

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local ItemText = require(script.Parent.Parent.UI.ItemText)
local Keybinds = require(script.Parent.Parent.UI.Keybinds)
local Library = require(script.Parent.Parent.Vfx.Library)
local LegendReveal = require(script.Parent.Parent.UI.Screens.LegendReveal)
local Net = require(ReplicatedStorage.Shared.Net)
local Notify = require(script.Parent.Parent.UI.Notify)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local Sounds = require(script.Parent.Parent.UI.Sounds)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)
local Toast = require(script.Parent.Parent.UI.Components.Toast)
local Types = require(ReplicatedStorage.Shared.Types)

type ItemInstance = Types.ItemInstance

local LootController = {
	Name = "LootController",
	Deps = { "UIController", "ItemController", "SfxController" },
}

type BagView = {
	id: string,
	model: Model,
	label: TextLabel,
	position: Vector3,
	items: { ItemInstance },
}

local ItemController: any
local SfxController: any
local folder: Folder
local bags: { [string]: BagView } = {}
local busy: { [string]: boolean } = {}
local firstUids: { [string]: boolean } = {} -- S155b: items of a first-drop bag (the reveal on pickup)
local pickedListeners: { (items: { ItemInstance }, carded: ItemInstance?) -> () } = {}

local PILLAR_HEIGHT = 60

-- Whether an item gets the pillar / reveal (S30: the rarity's `reveal`, equipment only: a legendary blessing
-- from a boss is not a legendary item drop).
local function revealable(item: ItemInstance): boolean
	local def = Items.get(item.id)
	return def ~= nil and def.category == "equipment" and Rarities.get(item.rarity).reveal
end

local function bestOf(items: { ItemInstance }): ItemInstance?
	local best: ItemInstance? = nil
	for _, item in items do
		if best == nil or item.rarity > best.rarity then
			best = item
		end
	end
	return best
end

local function labelText(items: { ItemInstance }): string
	local best = bestOf(items)
	if not best then
		return ""
	end
	local name = ItemText.name(best.id, best.up, best.el)
	if best.n > 1 then
		name ..= ` x{best.n}`
	end
	if #items > 1 then
		return Text.now("loot.bagItems", { name = name, more = #items - 1 })
	end
	return name
end

local function pickup(id: string)
	if busy[id] then
		return
	end
	busy[id] = true
	task.spawn(function()
		local ok, err = Net.Invoke("PickupLoot", id)
		busy[id] = nil
		if not ok and err then
			Sounds.play("error")
			Toast.push(Text.now(err), if err == "loot.partial" then "warning" else "error")
		end
	end)
end

local function flashScreen(mythic: boolean)
	Notify.flash(
		if mythic then Color3.fromHex("#FF6A5E") else Color3.fromHex("#FFE7A0"),
		if mythic then 0.15 else 0.25,
		if mythic then 1.3 else 0.7
	)
end

-- Pillar of light over a bag with a legendary (orange) or mythic (red: wider, faster pulse, more sparks and a
-- second spiralling ring of embers) item.
local function pillar(model: Model, at: Vector3, rarity: Rarities.RarityDef)
	local mythic = rarity.id >= Rarities.MYTHIC
	local width = if mythic then 3 else 2.2
	local colors = rarity.frame.gradient or { rarity.color, rarity.color }
	local beam = Instance.new("Part")
	beam.Name = "LegendPillar"
	beam.Anchored = true
	beam.CanCollide = false
	beam.CanQuery = false
	beam.CanTouch = false
	beam.CastShadow = false
	beam.Material = Enum.Material.Neon
	beam.Color = rarity.color
	beam.Transparency = 0.35
	beam.Shape = Enum.PartType.Cylinder
	local height = if mythic then PILLAR_HEIGHT * 1.4 else PILLAR_HEIGHT
	beam.Size = Vector3.new(height, width, width)
	beam.CFrame = CFrame.new(at + Vector3.new(0, height / 2, 0)) * CFrame.Angles(0, 0, math.rad(90))
	beam.Parent = model
	TweenService:Create(
		beam,
		TweenInfo.new(if mythic then 0.7 else 1.2, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true),
		{ Transparency = 0.6, Size = Vector3.new(height, width * 1.4, width * 1.4) }
	):Play()
	local sparks = Instance.new("ParticleEmitter")
	sparks.Color = ColorSequence.new(colors[1], colors[2])
	sparks.LightEmission = 1
	sparks.Rate = if mythic then 60 else 25
	sparks.Lifetime = NumberRange.new(1.5, 2.5)
	sparks.Speed = NumberRange.new(4, 10)
	sparks.SpreadAngle = Vector2.new(25, 25)
	sparks.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.5), NumberSequenceKeypoint.new(1, 0) })
	sparks.EmissionDirection = Enum.NormalId.Right -- cylinder axis is X
	sparks.Parent = beam
	if mythic then
		local embers = Instance.new("ParticleEmitter")
		embers.Color = ColorSequence.new(colors[2], colors[1])
		embers.LightEmission = 1
		embers.Rate = 30
		embers.Lifetime = NumberRange.new(0.8, 1.4)
		embers.Speed = NumberRange.new(6, 9)
		embers.SpreadAngle = Vector2.new(180, 180)
		embers.RotSpeed = NumberRange.new(-180, 180)
		embers.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.9), NumberSequenceKeypoint.new(1, 0) })
		embers.Parent = beam
		local light = Instance.new("PointLight")
		light.Color = rarity.color
		light.Range = 24
		light.Brightness = 4
		light.Parent = beam
	end
end

-- Owner 2026-12-07 ("dynamiczne"): a new bag drops in from above with a bounce, rings the ground in its rarity colour
-- as it lands (Heroic and better throw up stars too) and its knot then bobs and turns; on low quality it just lies there.
local DROP = { height = 3.5, seconds = 0.45, land = 0.3, ring = 2.6, bob = 0.25, bobSeconds = 1.2 }
local function dropIn(bag: BasePart, knot: BasePart, position: Vector3, color: Color3, rare: boolean)
	if State.Get({ "account", "settings", "quality" }) == "low" then
		return
	end
	local bagAt, knotAt, size = bag.CFrame, knot.CFrame, bag.Size
	local lift = CFrame.new(0, DROP.height, 0)
	bag.CFrame = lift * bagAt
	knot.CFrame = lift * knotAt
	bag.Size = size * 0.4
	local fall = TweenInfo.new(DROP.seconds, Enum.EasingStyle.Bounce, Enum.EasingDirection.Out)
	TweenService:Create(bag, fall, { CFrame = bagAt, Size = size }):Play()
	TweenService:Create(knot, fall, { CFrame = knotAt }):Play()
	task.delay(DROP.land, function()
		if not bag.Parent then
			return
		end
		Library.ringWave(position + Vector3.new(0, 0.1, 0), DROP.ring, color, { seconds = 0.45 })
		if rare then
			Library.sparks(position + Vector3.new(0, 1, 0), color, {
				key = "star",
				count = 10,
				speed = { 3, 8 },
				life = { 0.5, 1 },
				gravity = -2,
			})
		end
	end)
	task.delay(DROP.seconds, function()
		if knot.Parent then
			local bob = TweenInfo.new(DROP.bobSeconds, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true)
			TweenService
				:Create(knot, bob, { CFrame = knotAt * CFrame.new(0, DROP.bob, 0) * CFrame.Angles(0, math.pi / 2, 0) })
				:Play()
		end
	end)
end

local function spawnBag(data: { [string]: any })
	if bags[data.id] then
		return
	end
	local items = data.items :: { ItemInstance }
	local best = bestOf(items)
	local color = if best then ItemText.rarityColor(best.rarity) else Theme.Iron.Heading
	local position = data.position :: Vector3

	local model = Instance.new("Model")
	model.Name = `Loot_{data.id}`

	local bag = Instance.new("Part")
	bag.Name = "Bag"
	bag.Shape = Enum.PartType.Ball
	bag.Size = Vector3.new(1.8, 1.8, 1.8)
	bag.Anchored = true
	bag.CanCollide = false
	bag.Color = Color3.fromHex("#8A6B4A")
	bag.Material = Enum.Material.Fabric
	bag.CFrame = CFrame.new(position + Vector3.new(0, 0.9, 0))
	bag.Parent = model
	model.PrimaryPart = bag

	local knot = Instance.new("Part")
	knot.Name = "Knot"
	knot.Size = Vector3.new(0.6, 0.5, 0.6)
	knot.Anchored = true
	knot.CanCollide = false
	knot.Color = color
	knot.Material = Enum.Material.Neon
	knot.CFrame = bag.CFrame * CFrame.new(0, 1, 0)
	knot.Parent = model

	local light = Instance.new("PointLight")
	light.Color = color
	light.Range = if best and Rarities.get(best.rarity).valuable then 14 else 8
	light.Brightness = 2
	light.Parent = bag

	local gui = Instance.new("BillboardGui")
	gui.Name = "Label"
	gui.Size = UDim2.fromOffset(260, 30)
	gui.StudsOffsetWorldSpace = Vector3.new(0, 2.6, 0)
	gui.AlwaysOnTop = true
	gui.MaxDistance = 45
	gui.LightInfluence = 0
	gui.Adornee = bag
	gui.Parent = model
	-- W28: the name on a dark plate framed in the best item's rarity colour (thicker from Unique)
	local label = Instance.new("TextLabel")
	label.AnchorPoint = Vector2.new(0.5, 0.5)
	label.Position = UDim2.fromScale(0.5, 0.5)
	label.Size = UDim2.fromOffset(0, 26)
	label.AutomaticSize = Enum.AutomaticSize.X
	label.BackgroundColor3 = Theme.Iron.Surface
	label.BackgroundTransparency = 0.35
	label.FontFace = Theme.Fonts.BodyBold
	label.TextSize = 18
	label.TextColor3 = color
	label.TextStrokeTransparency = 0.3
	label.Text = labelText(items)
	label.Parent = gui
	local corner = Instance.new("UICorner")
	corner.CornerRadius = Theme.Corner.Small
	corner.Parent = label
	local padding = Instance.new("UIPadding")
	padding.PaddingLeft = UDim.new(0, 8)
	padding.PaddingRight = UDim.new(0, 8)
	padding.Parent = label
	local edge = Instance.new("UIStroke")
	edge.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	edge.Color = color
	edge.Thickness = if best and best.rarity >= Rarities.UNIQUE then 2.5 else 1.5
	edge.Transparency = if best and best.rarity >= Rarities.UNIQUE then 0 else 0.4
	edge.Parent = label

	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText = Text.now("loot.pickup")
	prompt.ObjectText = ""
	Keybinds.bindPrompt(prompt, "pickup")
	prompt.MaxActivationDistance = Config.LootPickupRange
	prompt.RequiresLineOfSight = false
	prompt.HoldDuration = 0
	prompt.Parent = bag
	prompt.Triggered:Connect(function()
		pickup(data.id)
	end)

	local click = Instance.new("ClickDetector")
	click.MaxActivationDistance = Config.LootPickupRange + 2
	click.Parent = bag
	click.MouseClick:Connect(function()
		pickup(data.id)
	end)

	-- Pillar for the best revealable item (the server's `legendary` / `mythic` flags are the fallback).
	local shine: ItemInstance? = nil
	for _, item in items do
		if revealable(item) and (shine == nil or item.rarity > shine.rarity) then
			shine = item
		end
	end
	-- S155b: the first valuable drop shines like a legendary one, in its own colour
	local first = data.first == true and best ~= nil
	if first and best then
		for _, item in items do
			firstUids[item.uid] = true
		end
		shine = shine or best
		Toast.push(Text.now("loot.firstDrop"), "success", 6)
	end
	if not (shine or data.legendary) then
		-- S111: a new bag (Heroic or better: the rare sound)
		SfxController.Ui(if best and best.rarity >= Rarities.HEROIC then "ui.loot.rare" else "ui.loot")
	end
	if shine or data.legendary then
		local rarity =
			Rarities.get(if shine then shine.rarity elseif data.mythic then Rarities.MYTHIC else Rarities.LEGENDARY)
		pillar(model, position, rarity)
		-- S111: ui.loot.legendary, the old placeholder while it has no sound
		if not SfxController.Ui("ui.loot.legendary") then
			Sounds.play("levelUp")
		end
		flashScreen(rarity.id >= Rarities.MYTHIC)
	end

	model.Parent = folder
	bags[data.id] = { id = data.id, model = model, label = label, position = position, items = items }
	dropIn(bag, knot, position, color, best ~= nil and best.rarity >= Rarities.HEROIC)
end

local function removeBag(id: string)
	local view = bags[id]
	if view then
		bags[id] = nil
		view.model:Destroy()
		for _, item in view.items do
			firstUids[item.uid] = nil -- picked (LootPicked came first) or expired
		end
	end
end

local function openReveal(item: ItemInstance, titleKey: string?)
	local function equip()
		for key, owned in State.Get({ "character", "inventory" }) or {} do
			if owned.uid == item.uid then
				ItemController.Equip(tonumber(key) :: number, nil)
				return
			end
		end
	end
	local title, line, accent = LegendReveal.summary(item, titleKey)
	Notify.card({
		class = "legendary",
		title = title,
		line = line,
		accent = accent,
		details = function()
			Notify.details(function(s: Fusion.Scope<typeof(Fusion)>, close: () -> (), sheet: boolean): Instance
				return LegendReveal.view(s, {
					Item = item,
					TitleKey = titleKey,
					OnEquip = equip,
					Close = close,
					Sheet = sheet,
				})
			end, nil, LegendReveal.backdrop(item))
		end,
	})
end

local function onPicked(items: { ItemInstance })
	-- Reveal the best legendary / mythic equipment piece of the pickup (S155b: or the first valuable drop).
	local reveal: ItemInstance? = nil
	local firstPick: ItemInstance? = nil
	for _, item in items do
		if revealable(item) and (reveal == nil or item.rarity > reveal.rarity) then
			reveal = item
		end
		if firstUids[item.uid] then
			firstUids[item.uid] = nil
			firstPick = item
		end
	end
	-- The card names its item: no "+1 <name>" toast for it in the same second (one home). The others: up to 4.
	local carded: ItemInstance? = reveal or firstPick
	local shown = 0
	for _, item in items do
		if shown < 4 and item ~= carded then
			shown += 1
			Toast.push(
				`<font color="#{ItemText.rarityName(item.rarity, "iron"):ToHex()}">{Text.now("loot.picked", {
					n = item.n,
					name = ItemText.name(item.id, item.up, item.el),
				})}</font>`,
				"info",
				2.5
			)
		end
	end
	if reveal then
		openReveal(reveal)
	elseif firstPick then
		openReveal(firstPick, "reveal.titleFirst")
	end
	-- then the listeners (the better-item card) with the item the card names, which they pass over
	for _, fn in pickedListeners do
		task.spawn(fn, items, carded)
	end
end

-- Nearest bag within pickup range (E key).
local function nearestBag(): string?
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return nil
	end
	local best: string? = nil
	local bestDistance = Config.LootPickupRange
	for id, view in bags do
		local distance = (view.position - root.Position).Magnitude
		if distance <= bestDistance then
			best = id
			bestDistance = distance
		end
	end
	return best
end

-- Seams 2026-11-11: `fn(items, carded)` runs for every pickup after this controller has shown its toasts and its card;
-- `carded` is the item the legendary or first-drop card names (nil without one). Listen here, not to LootPicked: two
-- handlers of one remote run in no set order, and the better-item card has to know which item the card names.
function LootController.OnPicked(fn: (items: { ItemInstance }, carded: ItemInstance?) -> ())
	table.insert(pickedListeners, fn)
end

function LootController.Init(registry)
	SfxController = registry.Get("SfxController")
	ItemController = registry.Get("ItemController")
	folder = Instance.new("Folder")
	folder.Name = "Vaelthorn_Loot"
	folder.Parent = Workspace
end

function LootController.Start()
	Net.On("LootSpawn", spawnBag)
	Net.On("LootRemove", removeBag)
	Net.On("LootUpdate", function(id: string, items: { ItemInstance })
		local view = bags[id]
		if view then
			view.items = items
			view.label.Text = labelText(items)
		end
	end)
	Net.On("LootPicked", onPicked)

	UserInputService.InputBegan:Connect(function(input, processed)
		if not processed and Keybinds.is(input.KeyCode, "interact") then
			local id = nearestBag()
			if id then
				pickup(id)
			end
		end
	end)

	-- Leaving the world hides the bags (the server forgets them after Config.LootLifetime).
	State.Changed:Connect(function()
		if State.Get({ "session", "phase" }) ~= "playing" then
			for id in bags do
				removeBag(id)
			end
		end
	end)
end

return LootController
