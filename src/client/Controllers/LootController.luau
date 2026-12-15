--!strict
-- Loot bags in the world (DESIGN §5.5), visible only to their owner: the drop of Vfx/LootModel (owner 2026-12-08: the
-- weapon itself, a leather pouch or an iron-bound chest, a halo, rune ring and sparks in the best item's rarity colour)
-- with the item's icon and name above it. Pick up with F (prompt), E, or a click. Legendary drops add an
-- orange pillar of light, a sound and a screen flash, mythic ones a taller red pillar with embers and a red
-- flash (S30). S155b: the first valuable drop of a new character (the bag's `first`, TutorialService) gets the same
-- pillar in its rarity's colour, a toast and, picked up, the reveal with its own title.
-- UI plan package B (owner 2026-11-10: "too much text, things covering each other, nothing folds"; owner questions 1
-- and UI 10): picking such an item up shows one of UI/Notify's cards (the title and the item; the PC corner, a phone's
-- M zone) and the reveal opens from its 'Szczegóły', never by itself. The card names that item, so it gets no
-- "+1 <name>" toast (one home, UI-ZASADY §1; seams 2026-11-11); the rest of the bag keeps its toasts. The pickup then
-- goes on to the better-item card (LootComfortController, through LootController.OnPicked) with the carded item, which
-- that card passes over: the reveal has its own "Załóż".
-- Audit przedmioty-lup 2026-12-15 (owner): one F / E / tap / click gathers every bag the player may take in range
-- (PickupLootNear; the prompt says "Zbierz (3)" over several, never the key: the prompt draws it); a bag is the
-- dropper's for Config.Loot.reserved s (plate tag "twój"), then anyone near may take it ("wolny"; the server sends it to
-- the players near it then); its last Config.Loot.blink s it counts down and blinks; near bags share the best one's
-- plate with the count of all their items; a pickup shows one loot line (Components/LootLine) and adds to the
-- session's summary (UI/LootSession).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local ItemIcon = require(script.Parent.Parent.UI.Components.ItemIcon)
local ItemText = require(script.Parent.Parent.UI.ItemText)
local Keybinds = require(script.Parent.Parent.UI.Keybinds)
local Library = require(script.Parent.Parent.Vfx.Library)
local LegendReveal = require(script.Parent.Parent.UI.Screens.LegendReveal)
local LootBags = require(ReplicatedStorage.Shared.Logic.LootBags)
local LootLine = require(script.Parent.Parent.UI.Components.LootLine)
local LootLook = require(ReplicatedStorage.Shared.Logic.LootLook)
local LootModel = require(script.Parent.Parent.Vfx.LootModel)
local Net = require(ReplicatedStorage.Shared.Net)
local LootSession = require(script.Parent.Parent.UI.LootSession)
local Notify = require(script.Parent.Parent.UI.Notify)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local Rng = require(ReplicatedStorage.Shared.Logic.Rng)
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
	gui: BillboardGui,
	plate: Frame,
	tag: TextLabel, -- "twój" / "wolny" / the countdown
	badge: TextLabel, -- the items of the near bags under this plate
	prompt: ProximityPrompt,
	rule: LootBags.BagRule,
	expiresAt: number, -- os.clock()
	best: number, -- best rarity (the shared plate's leader)
	position: Vector3, -- the server's point (pickup range)
	items: { ItemInstance },
	scope: any, -- the name plate's icon (a Fusion scope)
	iconDef: any, -- Fusion Values of the icon
	iconElement: any,
	built: LootModel.Built,
	ground: CFrame,
	color: Color3,
	rare: boolean,
	born: number,
	entering: boolean,
	landed: boolean,
	moved: boolean,
	low: boolean,
	phase: number,
}

local ItemController: any
local SfxController: any
local folder: Folder
local bags: { [string]: BagView } = {}
local busy = false
local firstUids: { [string]: boolean } = {} -- S155b: items of a first-drop bag (the reveal on pickup)
local pickedListeners: { (items: { ItemInstance }, carded: ItemInstance?) -> () } = {}

local PILLAR_HEIGHT = 60

-- Whether an item gets the pillar / reveal (S30: the rarity's `reveal`, equipment only: a legendary blessing
-- from a boss is not a legendary item drop).
local function revealable(item: ItemInstance): boolean
	local def = Items.get(item.id)
	return def ~= nil and def.category == "equipment" and Rarities.get(item.rarity).reveal
end

-- The bag's leading item (Logic/LootLook: the highest rarity, equipment and weapons first among equals): its name,
-- icon, colour and look.
local function bestOf(items: { ItemInstance }): ItemInstance?
	return LootLook.best(items)
end

local function labelText(items: { ItemInstance }): string
	local best = bestOf(items)
	if not best then
		return ""
	end
	local name = ItemText.name(best.id, best.up, best.el)
	if best.n > 1 then
		name ..= ` ×{best.n}`
	end
	return name
end

-- One press gathers every bag the player may take in range (the server picks them).
local function pickup()
	if busy then
		return
	end
	busy = true
	task.spawn(function()
		local ok, err = Net.Invoke("PickupLootNear")
		busy = false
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

-- Owner 2026-12-07 ("dynamiczne"): a new drop comes in (Vfx/LootModel's entry: a pouch or a chest falls and bounces,
-- a blade falls tip first and quivers in the ground, a focus rises), rings the ground in its rarity colour as it lands
-- (Heroic and better throw up stars too); a focus then floats and turns, the rune ring turns, the halo breathes. On low
-- quality it just lies there.
local ENTRY = { drop = 0.5, stab = 0.3, rise = 0.6, height = 3.5, wobble = 0.4, ring = 2.6 }
local clock = 0

local function easeOutBounce(t: number): number
	local n, d = 7.5625, 2.75
	if t < 1 / d then
		return n * t * t
	elseif t < 2 / d then
		t -= 1.5 / d
		return n * t * t + 0.75
	elseif t < 2.5 / d then
		t -= 2.25 / d
		return n * t * t + 0.9375
	end
	t -= 2.625 / d
	return n * t * t + 0.984375
end

-- The look's offset from its rest `age` seconds after it appeared (nil: at rest, the entry is over).
local function entryOffset(entry: LootModel.Entry, age: number): CFrame?
	if entry == "drop" then
		if age >= ENTRY.drop then
			return nil
		end
		return CFrame.new(0, ENTRY.height * (1 - easeOutBounce(age / ENTRY.drop)), 0)
	elseif entry == "stab" then
		if age < ENTRY.stab then
			local p = age / ENTRY.stab
			return CFrame.new(0, ENTRY.height * (1 - p * p), 0)
		end
		local after = age - ENTRY.stab
		if after >= ENTRY.wobble then
			return nil
		end
		-- the hilt quivers after the blade bit into the ground
		return CFrame.Angles(0.07 * math.sin(after * 38) * math.exp(-after * 7), 0, 0)
	end
	if age >= ENTRY.rise then
		return nil
	end
	local p = 1 - (1 - age / ENTRY.rise) ^ 3
	return CFrame.new(0, -1.4 * (1 - p), 0)
end

local function landing(view: BagView)
	local at = view.ground.Position
	Library.ringWave(at + Vector3.new(0, 0.1, 0), ENTRY.ring, view.color, { seconds = 0.45 })
	if view.rare then
		Library.sparks(at + Vector3.new(0, 1, 0), view.color, {
			key = "star",
			count = 10,
			speed = { 3, 8 },
			life = { 0.5, 1 },
			gravity = -2,
		})
	end
end

-- Every frame: the entries, the floating foci, the rune rings.
local function animate(dt: number)
	clock += dt
	for _, view: BagView in bags do
		local built = view.built
		local age = clock - view.born
		local offset: CFrame? = nil
		if view.entering then
			offset = entryOffset(built.entry, age)
			local landAt = if built.entry == "stab" then ENTRY.stab elseif built.entry == "rise" then 0 else 0.3
			if not view.landed and age >= landAt then
				view.landed = true
				landing(view)
			end
			if not offset then
				view.entering = false
			end
		end
		if built.spin and not view.low then
			local float = CFrame.new(0, math.sin(clock * 1.6 + view.phase) * 0.12, 0)
				* CFrame.Angles(0, clock * 0.8 + view.phase, 0)
			built.look:PivotTo(built.rest * (offset or CFrame.identity) * float)
		elseif offset then
			built.look:PivotTo(built.rest * offset)
		elseif view.moved then
			built.look:PivotTo(built.rest)
		end
		view.moved = offset ~= nil
		local ring, ringRest = built.ring, built.ringRest
		if ring and ringRest then
			ring.CFrame = ringRest * CFrame.Angles(0, (clock * 0.35 + view.phase) % (math.pi * 2), 0)
		end
	end
end

-- The ground under a drop: terrain and collidable parts a little above or below the server's point (never a player, a
-- monster, a pet or another drop).
local groundParams = RaycastParams.new()
groundParams.FilterType = Enum.RaycastFilterType.Exclude
groundParams.RespectCanCollide = true
groundParams.IgnoreWater = false
local function groundAt(position: Vector3): Vector3
	local skip: { Instance } = { folder }
	for _, name in { "Monsters", "VaelthornPets" } do
		local found = Workspace:FindFirstChild(name)
		if found then
			table.insert(skip, found)
		end
	end
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(skip, player.Character)
		end
	end
	groundParams.FilterDescendantsInstances = skip
	local hit = Workspace:Raycast(position + Vector3.new(0, 3, 0), Vector3.new(0, -9, 0), groundParams)
	return if hit then hit.Position else position
end

-- The name on a dark plate framed in the best item's rarity colour (W28; thicker from Unique), with the item's icon,
-- the ownership tag or the countdown, and the count of the items of the near bags under it.
type Plate = { frame: Frame, label: TextLabel, tag: TextLabel, badge: TextLabel, def: any, element: any }

local function namePlate(scope: any, gui: BillboardGui, items: { ItemInstance }, color: Color3): Plate
	local best = LootLook.best(items)
	local plate = Instance.new("Frame")
	plate.Name = "Plate"
	plate.AnchorPoint = Vector2.new(0.5, 0.5)
	plate.Position = UDim2.fromScale(0.5, 0.5)
	plate.Size = UDim2.fromOffset(0, 30)
	plate.AutomaticSize = Enum.AutomaticSize.X
	plate.BackgroundColor3 = Theme.Iron.Surface
	plate.BackgroundTransparency = 0.3
	plate.Parent = gui
	local corner = Instance.new("UICorner")
	corner.CornerRadius = Theme.Corner.Small
	corner.Parent = plate
	local padding = Instance.new("UIPadding")
	padding.PaddingLeft = UDim.new(0, 4)
	padding.PaddingRight = UDim.new(0, 9)
	padding.Parent = plate
	local layout = Instance.new("UIListLayout")
	layout.FillDirection = Enum.FillDirection.Horizontal
	layout.VerticalAlignment = Enum.VerticalAlignment.Center
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Padding = UDim.new(0, 6)
	layout.Parent = plate
	local edge = Instance.new("UIStroke")
	edge.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	edge.Color = color
	edge.Thickness = if best and best.rarity >= Rarities.UNIQUE then 2.5 else 1.5
	edge.Transparency = if best and best.rarity >= Rarities.UNIQUE then 0 else 0.4
	edge.Parent = plate
	local def = scope:Value(if best then Items.get(best.id) else nil)
	local element = scope:Value(if best then best.el else nil)
	local icon = ItemIcon(scope, {
		Def = def,
		Element = element,
		Size = UDim2.fromOffset(24, 24),
		LayoutOrder = 1,
		Name = "Icon",
	})
	icon.Parent = plate
	local label = Instance.new("TextLabel")
	label.Name = "Name"
	label.LayoutOrder = 2
	label.Size = UDim2.fromOffset(0, 26)
	label.AutomaticSize = Enum.AutomaticSize.X
	label.BackgroundTransparency = 1
	label.FontFace = Theme.Fonts.BodyBold
	label.TextSize = 18
	label.TextColor3 = color
	label.TextStrokeTransparency = 0.3
	label.Text = labelText(items)
	label.Parent = plate
	local tag = Instance.new("TextLabel")
	tag.Name = "Tag"
	tag.LayoutOrder = 3
	tag.Size = UDim2.fromOffset(0, 26)
	tag.AutomaticSize = Enum.AutomaticSize.X
	tag.BackgroundTransparency = 1
	tag.FontFace = Theme.Fonts.BodyMedium
	tag.TextSize = Theme.TextSize.Caption
	tag.TextColor3 = Theme.Iron.TextMuted
	tag.Text = ""
	tag.Visible = false
	tag.Parent = plate
	local badge = Instance.new("TextLabel")
	badge.Name = "Count"
	badge.LayoutOrder = 4
	badge.Size = UDim2.fromOffset(0, 22)
	badge.AutomaticSize = Enum.AutomaticSize.X
	badge.BackgroundColor3 = Theme.Iron.Sunken
	badge.BackgroundTransparency = 0.1
	badge.FontFace = Theme.Fonts.BodyBold
	badge.TextSize = Theme.TextSize.Caption
	badge.TextColor3 = Theme.Iron.Text
	badge.Text = ""
	badge.Visible = false
	badge.Parent = plate
	local badgeCorner = Instance.new("UICorner")
	badgeCorner.CornerRadius = UDim.new(1, 0)
	badgeCorner.Parent = badge
	local badgePad = Instance.new("UIPadding")
	badgePad.PaddingLeft = UDim.new(0, 6)
	badgePad.PaddingRight = UDim.new(0, 6)
	badgePad.Parent = badge
	return { frame = plate, label = label, tag = tag, badge = badge, def = def, element = element }
end

local function spawnBag(data: { [string]: any })
	if bags[data.id] then
		return
	end
	local items = data.items :: { ItemInstance }
	local look = LootLook.of(items)
	local best = bestOf(items)
	local color = if best then ItemText.rarityColor(best.rarity) else Theme.Iron.Heading
	local position = data.position :: Vector3
	local low = State.Get({ "account", "settings", "quality" }) == "low"
	local seed = Rng.seedOf(tostring(data.id))
	local yaw = (seed % 3600) / 3600 * math.pi * 2
	local ground = CFrame.new(groundAt(position)) * CFrame.Angles(0, yaw, 0)
	local built = LootModel.build(look, ground, color, seed, low)
	local model = built.model
	model.Name = `Loot_{data.id}`
	local root = built.root

	local light = Instance.new("PointLight")
	light.Color = color
	light.Range = if best and Rarities.get(best.rarity).valuable then 14 else 8
	light.Brightness = if best and best.rarity > Rarities.COMMON then 1.6 else 0.8
	light.Parent = root

	local scope = Fusion.scoped(Fusion)
	local gui = Instance.new("BillboardGui")
	gui.Name = "Label"
	gui.Size = UDim2.fromOffset(340, 34)
	gui.StudsOffsetWorldSpace = Vector3.new(0, root.Size.Y / 2 + 0.9, 0)
	gui.AlwaysOnTop = true
	gui.MaxDistance = 45
	gui.LightInfluence = 0
	gui.Adornee = root
	gui.Parent = model
	local plate = namePlate(scope, gui, items, color)

	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText = Text.now("loot.pickup")
	prompt.ObjectText = ""
	Keybinds.bindPrompt(prompt, "pickup")
	prompt.MaxActivationDistance = Config.LootPickupRange
	prompt.RequiresLineOfSight = false
	prompt.HoldDuration = 0
	prompt.Parent = root
	prompt.Triggered:Connect(pickup)

	local click = Instance.new("ClickDetector")
	click.MaxActivationDistance = Config.LootPickupRange + 2
	click.Parent = root
	click.MouseClick:Connect(pickup)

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
	-- a bag someone else dropped (free now, audit przedmioty-lup) comes without the sound and the flash
	local mine = tonumber(data.owner) == nil or tonumber(data.owner) == Players.LocalPlayer.UserId
	if mine and not (shine or data.legendary) then
		-- S111: a new bag (Heroic or better: the rare sound)
		SfxController.Ui(if best and best.rarity >= Rarities.HEROIC then "ui.loot.rare" else "ui.loot")
	end
	if shine or data.legendary then
		local rarity =
			Rarities.get(if shine then shine.rarity elseif data.mythic then Rarities.MYTHIC else Rarities.LEGENDARY)
		pillar(model, ground.Position, rarity)
		if mine then
			-- S111: ui.loot.legendary, the old placeholder while it has no sound
			if not SfxController.Ui("ui.loot.legendary") then
				Sounds.play("levelUp")
			end
			flashScreen(rarity.id >= Rarities.MYTHIC)
		end
	end

	-- the halo breathes
	local halo = built.halo
	if halo and not low then
		TweenService:Create(
			halo,
			TweenInfo.new(1.6, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true),
			{ ImageTransparency = math.min(1, built.haloBase + 0.25) }
		):Play()
	end

	model.Parent = folder
	local now = os.clock()
	local view: BagView = {
		id = data.id,
		model = model,
		label = plate.label,
		gui = gui,
		plate = plate.frame,
		tag = plate.tag,
		badge = plate.badge,
		prompt = prompt,
		rule = {
			owner = tonumber(data.owner) or Players.LocalPlayer.UserId,
			personal = data.personal == true,
			reservedUntil = now + (tonumber(data.reservedIn) or 0),
		},
		expiresAt = now + (tonumber(data.expiresIn) or Config.LootLifetime),
		best = if best then best.rarity else Rarities.COMMON,
		position = position,
		items = items,
		scope = scope,
		iconDef = plate.def,
		iconElement = plate.element,
		built = built,
		ground = ground,
		color = color,
		rare = best ~= nil and best.rarity >= Rarities.HEROIC,
		born = clock,
		entering = not low,
		landed = low,
		moved = false,
		low = low,
		phase = (seed % 628) / 100,
	}
	bags[data.id] = view
	if view.entering then
		-- the first frame already shows the look at its entry's start
		local offset = entryOffset(built.entry, 0)
		if offset then
			built.look:PivotTo(built.rest * offset)
			view.moved = true
		end
	end
end

local function removeBag(id: string)
	local view = bags[id]
	if view then
		bags[id] = nil
		view.model:Destroy()
		Fusion.doCleanup(view.scope)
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
	-- The card names its item: the loot line leaves it out (one home); the rest is one line (audit przedmioty-lup P2).
	local carded: ItemInstance? = reveal or firstPick
	local rest: { ItemInstance } = {}
	for _, item in items do
		if item ~= carded then
			table.insert(rest, item)
		end
	end
	LootLine.push(rest)
	LootSession.addItems(items)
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

-- The bags within pickup range (all of them may be taken: the client only gets bags the player may take, and its own
-- reserved ones).
local function inRange(): number
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return 0
	end
	local n = 0
	for _, view in bags do
		if (view.position - root.Position).Magnitude <= Config.LootPickupRange then
			n += 1
		end
	end
	return n
end

-- A few times a second: near bags share one plate, the tags and countdowns, the blink of the last seconds and the
-- prompt's "Zbierz (n)".
local PLATE_TICK = 0.25
local plateClock = 0
local function updatePlates(dt: number)
	plateClock += dt
	if plateClock < PLATE_TICK then
		return
	end
	plateClock = 0
	local now = os.clock()
	local me = Players.LocalPlayer.UserId
	local list: { LootBags.PlateBag } = {}
	for id, view in bags do
		table.insert(list, {
			id = id,
			x = view.position.X,
			z = view.position.Z,
			rarity = view.best,
			born = view.born,
			items = #view.items,
		})
	end
	local leaderOf, counts = LootBags.plates(list, Config.Loot.cluster)
	local near = inRange()
	local action = if near > 1 then Text.now("loot.gather", { n = near }) else Text.now("loot.pickup")
	for id, view in bags do
		local leads = leaderOf[id] == id
		view.gui.Enabled = leads
		if leads then
			local count = counts[id] or #view.items
			view.badge.Visible = count > 1
			if count > 1 then
				view.badge.Text = Text.now("loot.count", { n = count })
			end
			local left = view.expiresAt - now
			local tag = LootBags.tag(view.rule, me, now, view.expiresAt, Config.Loot.blink)
			if left <= Config.Loot.blink then
				view.tag.Visible = true
				view.tag.Text = Text.now("loot.seconds", { n = math.max(0, math.ceil(left)) })
				-- the last seconds: the plate blinks and fades
				local pulse = 0.5 + 0.5 * math.sin(now * 6)
				view.plate.BackgroundTransparency = 0.3 + 0.4 * pulse
				view.label.TextTransparency = 0.45 * pulse
			else
				view.tag.Visible = tag ~= nil
				if tag then
					view.tag.Text = Text.now(`loot.tag.{tag}`)
				end
			end
		end
		if view.prompt.ActionText ~= action then
			view.prompt.ActionText = action
		end
	end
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
			local best = LootLook.best(items)
			view.best = if best then best.rarity else Rarities.COMMON
			view.iconDef:set(if best then Items.get(best.id) else nil)
			view.iconElement:set(if best then best.el else nil)
		end
	end)
	Net.On("LootPicked", onPicked)
	-- the session's gold: kills (CombatFx "reward", drawn by CombatFxController) and the hidden items' price
	Net.On("LootGold", function(gold: number)
		LootSession.addGold(tonumber(gold) or 0)
	end)
	Net.On("CombatFx", function(batch: any)
		if type(batch) ~= "table" then
			return
		end
		for _, fx in batch do
			if type(fx) == "table" and fx.k == "reward" then
				LootSession.addGold(tonumber(fx.gold) or 0)
			end
		end
	end)
	RunService.RenderStepped:Connect(function(dt: number)
		animate(dt)
		updatePlates(dt)
	end)

	UserInputService.InputBegan:Connect(function(input, processed)
		if not processed and Keybinds.is(input.KeyCode, "interact") and inRange() > 0 then
			pickup()
		end
	end)

	-- Leaving the world hides the bags (the server forgets them after Config.LootLifetime) and ends the session's
	-- summary.
	local playing = false
	State.Changed:Connect(function()
		local now = State.Get({ "session", "phase" }) == "playing"
		if not now then
			for id in bags do
				removeBag(id)
			end
			if playing then
				LootSession.reset()
			end
		end
		playing = now
	end)
end

return LootController
