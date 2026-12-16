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
-- Audit lochy-R01 (owner 2026-12-15): a dungeon boss's reward is a closed chest (the bag's `chest`): no pillar, sound or
-- rarity colour until its owner holds E for a second (the lid shakes, a slit of light in the best item's rarity colour
-- grows), then it bursts open (lid wide, glow, the pillar for a Legendary / Mythic) and the reveal of a Legendary /
-- Mythic shows by itself for 3 s (its card stays in the corner). The prompt says a closed chest goes by mail. P5: a
-- Mythic has its own sound (ui.loot.mythic) and a gold pillar with a white core and violet sparks, a gold flash; no red.
-- start-R02 (wow P4): the first valuable drop's card has its
-- "Załóż" too and its reveal opens by itself, once per character.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local LOOT = Config.Loot
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local ItemIcon = require(script.Parent.Parent.UI.Components.ItemIcon)
local ItemText = require(script.Parent.Parent.UI.ItemText)
local Keybinds = require(script.Parent.Parent.UI.Keybinds)
local MonsterBox = require(script.Parent.Parent.Util.MonsterBox)
local Library = require(script.Parent.Parent.Vfx.Library)
local LegendReveal = require(script.Parent.Parent.UI.Screens.LegendReveal)
local LootLook = require(ReplicatedStorage.Shared.Logic.LootLook)
local LootModel = require(script.Parent.Parent.Vfx.LootModel)
local Net = require(ReplicatedStorage.Shared.Net)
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
	chest: boolean, -- audit lochy-R01: a closed boss chest
	opening: boolean, -- its prompt was held to the end (the open scene plays on removal)
	slit: BasePart?, -- the light at the lid's seam while the prompt is held
	holdAt: number, -- when the hold began (the shake grows)
	fly: Vector3?, -- walka-B: the flight's start in the rest's frame (out of the monster's body), nil = the usual entry
}

local ItemController: any
local SfxController: any
local folder: Folder
local bags: { [string]: BagView } = {}
local busy: { [string]: boolean } = {}
local firstUids: { [string]: boolean } = {} -- S155b: items of a first-drop bag (the reveal on pickup)
local chestUids: { [string]: boolean } = {} -- audit lochy-R01: items of a boss chest (the reveal opens by itself)
local pickedListeners: { (items: { ItemInstance }, carded: ItemInstance?) -> () } = {}

local PILLAR_HEIGHT = 60
-- Audit lochy-R01: the boss chest's hold, its closed colour, the open scene's life and the self-closing reveal.
local CHEST_HOLD = 1
local CHEST_ACCENT = Color3.fromHex("#C9A45C")
local CHEST_OPEN_SECONDS = 7
local CHEST_REVEAL_SECONDS = 3
-- P5 / WSPOLNE 8: the Mythic pillar is gold with a white core and violet sparks, its flash gold (no red anywhere).
local MYTHIC_GOLD = Color3.fromHex("#FFD36A")
local MYTHIC_WHITE = Color3.fromHex("#FFF8E6")
local MYTHIC_VIOLET = Color3.fromHex("#B98CFF")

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
		name ..= ` x{best.n}`
	end
	if #items > 1 then
		return Text.now("loot.bagItems", { name = name, more = #items - 1 })
	end
	return name
end

local stopHold: (view: BagView) -> ()

local function pickup(id: string)
	if busy[id] then
		return
	end
	busy[id] = true
	task.spawn(function()
		local ok, err = Net.Invoke("PickupLoot", id)
		busy[id] = nil
		local view = bags[id]
		if not ok and view and view.chest then
			view.opening = false -- audit lochy-R01: still closed (too far): the slit goes out
			stopHold(view)
		end
		if not ok and err then
			Sounds.play("error")
			Toast.push(Text.now(err), if err == "loot.partial" then "warning" else "error")
		end
	end)
end

local function flashScreen(mythic: boolean)
	Notify.flash(
		if mythic then MYTHIC_GOLD else Color3.fromHex("#FFE7A0"),
		if mythic then 0.15 else 0.25,
		if mythic then 1.3 else 0.7
	)
end

-- The fanfare of a Legendary / Mythic (P5: the Mythic's own bell and choir while it has a sound, else the Legendary's,
-- else the old placeholder).
local function revealSound(mythic: boolean)
	if mythic and SfxController.Ui("ui.loot.mythic") then
		return
	end
	if not SfxController.Ui("ui.loot.legendary") then
		Sounds.play("levelUp")
	end
end

-- Pillar of light over a bag with a legendary (orange) or mythic (audit lochy-R01 P5: gold with a white core, violet
-- sparks and a second spiralling ring of violet and white embers; wider, faster pulse) item.
local function pillar(model: Model, at: Vector3, rarity: Rarities.RarityDef)
	local mythic = rarity.id >= Rarities.MYTHIC
	local width = if mythic then 3 else 2.2
	local colors = if mythic
		then { MYTHIC_GOLD, MYTHIC_VIOLET }
		else rarity.frame.gradient or { rarity.color, rarity.color }
	local tone = if mythic then MYTHIC_GOLD else rarity.color
	local beam = Instance.new("Part")
	beam.Name = "LegendPillar"
	beam.Anchored = true
	beam.CanCollide = false
	beam.CanQuery = false
	beam.CanTouch = false
	beam.CastShadow = false
	beam.Material = Enum.Material.Neon
	beam.Color = tone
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
		local core = beam:Clone()
		core.Name = "Core"
		core:ClearAllChildren()
		core.Color = MYTHIC_WHITE
		core.Transparency = 0.1
		core.Size = Vector3.new(height, width * 0.35, width * 0.35)
		core.Parent = model
		local embers = Instance.new("ParticleEmitter")
		embers.Color = ColorSequence.new(MYTHIC_VIOLET, MYTHIC_WHITE)
		embers.LightEmission = 1
		embers.Rate = 30
		embers.Lifetime = NumberRange.new(0.8, 1.4)
		embers.Speed = NumberRange.new(6, 9)
		embers.SpreadAngle = Vector2.new(180, 180)
		embers.RotSpeed = NumberRange.new(-180, 180)
		embers.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.9), NumberSequenceKeypoint.new(1, 0) })
		embers.Parent = beam
		local light = Instance.new("PointLight")
		light.Color = MYTHIC_GOLD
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

-- Audit lochy-R01: the colour a boss chest's light takes from its best item (a Mythic's gold, never its red).
local function chestColor(items: { ItemInstance }): Color3
	local best = LootLook.best(items)
	if not best then
		return CHEST_ACCENT
	end
	return if best.rarity >= Rarities.MYTHIC then MYTHIC_GOLD else ItemText.rarityColor(best.rarity)
end

-- Holding the chest's prompt: a slit of light at the lid's seam grows in the rarity's colour, the lid shakes (animate).
local function startHold(view: BagView)
	stopHold(view)
	local color = chestColor(view.items)
	local slit = Instance.new("Part")
	slit.Name = "Slit"
	slit.Anchored = true
	slit.CanCollide = false
	slit.CanQuery = false
	slit.CanTouch = false
	slit.CastShadow = false
	slit.Material = Enum.Material.Neon
	slit.Color = color
	slit.Transparency = 1
	slit.Size = Vector3.new(2.1, 0.08, 1.4)
	slit.CFrame = view.ground * CFrame.new(0, math.max(0.6, view.built.top * 0.62), 0)
	slit.Parent = view.model
	local light = Instance.new("PointLight")
	light.Color = color
	light.Range = 10
	light.Brightness = 0
	light.Parent = slit
	local info = TweenInfo.new(CHEST_HOLD, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
	TweenService:Create(slit, info, { Transparency = 0.05, Size = Vector3.new(2.2, 0.16, 1.5) }):Play()
	TweenService:Create(light, info, { Brightness = 4 }):Play()
	view.slit = slit
	view.holdAt = clock
	SfxController.Ui("ui.loot")
end

stopHold = function(view: BagView)
	if view.slit then
		view.slit:Destroy()
		view.slit = nil
		view.built.look:PivotTo(view.built.rest)
	end
end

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
		local fly = view.fly
		if view.entering and fly then
			-- walka-B: out of the body along an arc to its spot, then the landing ring
			local p = math.clamp(age / LOOT.flySeconds, 0, 1)
			if p >= 1 then
				view.fly = nil
				view.entering = false
				view.landed = true
				landing(view)
			else
				local eased = 1 - (1 - p) * (1 - p)
				offset = CFrame.new(fly * (1 - eased) + Vector3.new(0, LOOT.arc * 4 * p * (1 - p), 0))
			end
		elseif view.entering then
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
		-- audit lochy-R01: a held chest's lid shakes harder as the hold goes on
		if view.slit and not view.low then
			local k = math.min(1, (clock - view.holdAt) / CHEST_HOLD)
			built.look:PivotTo(
				built.rest * CFrame.Angles(0.03 * k * math.sin(clock * 55), 0, 0.03 * k * math.cos(clock * 47))
			)
			view.moved = true
		end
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

-- walka-B (audit walka-reakcje P2): where a drop at the server's point `position` lies, and the chest it flies out of
-- (nil: no dead monster there, it lands on the point as before). The spot is past the body's edge towards our
-- character, at most Loot.maxShift studs away; drops of one moment near one point fan out.
local recent: { { at: Vector3, time: number, count: number } } = {}
local function landingSpot(position: Vector3): (Vector3, Vector3?)
	local monsters = Workspace:FindFirstChild("Monsters")
	local body: Model? = nil
	local nearest = LOOT.fanNear * 2
	if monsters then
		for _, child in monsters:GetChildren() do
			if child:IsA("Model") then
				-- a dead one first (the drop may come a moment before its Dead attribute)
				local d = (child:GetPivot().Position - position).Magnitude
					- (if child:GetAttribute("Dead") == true then 1 else 0)
				if d < nearest then
					body, nearest = child, d
				end
			end
		end
	end
	if not body then
		return position, nil
	end
	local box, size = MonsterBox.of(body)
	local radius = math.clamp(math.max(size.X, size.Z) / 2, 0.8, Config.LootPickupRange / 2)
	local chest = box.Position + Vector3.new(0, size.Y * 0.2, 0)
	-- the fan: the n-th drop of this moment near this point turns +a, -a, +2a, -2a ...
	local now = clock
	local index = 0
	for i = #recent, 1, -1 do
		local entry = recent[i]
		if now - entry.time > LOOT.fanWindow then
			table.remove(recent, i)
		elseif (entry.at - position).Magnitude <= LOOT.fanNear then
			entry.count += 1
			entry.time = now
			index = entry.count
		end
	end
	if index == 0 then
		table.insert(recent, { at = position, time = now, count = 0 })
	end
	local character = Players.LocalPlayer.Character
	local towards = if character then character:GetPivot().Position - position else Vector3.zero
	local flat = Vector3.new(towards.X, 0, towards.Z)
	local dir = if flat.Magnitude > 0.1 then flat.Unit else Vector3.new(0, 0, 1)
	local step = math.ceil(index / 2) * (if index % 2 == 1 then 1 else -1)
	dir = CFrame.Angles(0, math.rad(LOOT.fan * step), 0):VectorToWorldSpace(dir)
	-- never farther than Loot.maxShift from the server's point: the prompt (range of the look) stays in the server's
	-- pickup range + tolerance
	return position + dir * math.min(radius + LOOT.gap, LOOT.maxShift), chest
end

-- The name on a dark plate framed in the best item's rarity colour (W28; thicker from Unique), with the item's icon.
-- Audit lochy-R01: `chestText` names a closed boss chest instead (no icon, nothing about the items).
local function namePlate(
	scope: any,
	gui: BillboardGui,
	items: { ItemInstance },
	color: Color3,
	chestText: string?
): (TextLabel, any, any)
	local best = if chestText then nil else LootLook.best(items)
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
	label.Text = chestText or labelText(items)
	label.Parent = plate
	if chestText then
		(icon :: GuiObject).Visible = false
	end
	return label, def, element
end

local function spawnBag(data: { [string]: any })
	if bags[data.id] then
		return
	end
	local items = data.items :: { ItemInstance }
	local chest = data.chest == true
	local look = if chest then LootLook.chest(items, false) else LootLook.of(items)
	local best = bestOf(items)
	local color = if chest then CHEST_ACCENT elseif best then ItemText.rarityColor(best.rarity) else Theme.Iron.Heading
	local position = data.position :: Vector3
	local low = State.Get({ "account", "settings", "quality" }) == "low"
	local seed = Rng.seedOf(tostring(data.id))
	local yaw = (seed % 3600) / 3600 * math.pi * 2
	-- walka-B: the drop lands just past the dead body's edge towards us (fanned with drops of the same moment), and
	-- flies there out of its chest
	local spot, bodyAt = landingSpot(position)
	local ground = CFrame.new(groundAt(spot)) * CFrame.Angles(0, yaw, 0)
	local built = LootModel.build(look, ground, color, seed, low)
	local model = built.model
	model.Name = `Loot_{data.id}`
	local root = built.root

	local light = Instance.new("PointLight")
	light.Color = color
	light.Range = if not chest and best and Rarities.get(best.rarity).valuable then 14 else 8
	light.Brightness = if chest or (best and best.rarity > Rarities.COMMON) then 1.6 else 0.8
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
	local label, iconDef, iconElement =
		namePlate(scope, gui, items, color, if chest then Text.now("loot.chest.name") else nil)

	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText = Text.now(if chest then "loot.chest.open" else "loot.pickup")
	-- audit lochy-R01 (P3): the chest says what happens to it when left closed
	prompt.ObjectText = if chest then Text.now("loot.chest.mailHint") else ""
	Keybinds.bindPrompt(prompt, if chest then "interact" else "pickup")
	prompt.MaxActivationDistance = Config.LootPickupRange
	prompt.RequiresLineOfSight = false
	prompt.HoldDuration = if chest then CHEST_HOLD else 0
	prompt.Parent = root
	prompt.Triggered:Connect(function()
		local view = bags[data.id]
		if view and view.chest then
			view.opening = true
		end
		pickup(data.id)
	end)
	if chest then
		prompt.PromptButtonHoldBegan:Connect(function()
			local view = bags[data.id]
			if view then
				startHold(view)
			end
		end)
		prompt.PromptButtonHoldEnded:Connect(function()
			local view = bags[data.id]
			if view and not view.opening then
				stopHold(view)
			end
		end)
	else
		local click = Instance.new("ClickDetector")
		click.MaxActivationDistance = Config.LootPickupRange + 2
		click.Parent = root
		click.MouseClick:Connect(function()
			pickup(data.id)
		end)
	end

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
	if chest then
		-- audit lochy-R01: a closed chest tells nothing (its scene plays when opened)
		shine = nil
		for _, item in items do
			chestUids[item.uid] = true
		end
		SfxController.Ui("ui.loot.rare")
	elseif not (shine or data.legendary) then
		-- S111: a new bag (Heroic or better: the rare sound)
		SfxController.Ui(if best and best.rarity >= Rarities.HEROIC then "ui.loot.rare" else "ui.loot")
	end
	if not chest and (shine or data.legendary) then
		local rarity =
			Rarities.get(if shine then shine.rarity elseif data.mythic then Rarities.MYTHIC else Rarities.LEGENDARY)
		pillar(model, ground.Position, rarity)
		-- S111: ui.loot.legendary, the old placeholder while it has no sound (P5: a Mythic its own)
		revealSound(rarity.id >= Rarities.MYTHIC)
		flashScreen(rarity.id >= Rarities.MYTHIC)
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
	local view: BagView = {
		id = data.id,
		model = model,
		label = label,
		position = position,
		items = items,
		scope = scope,
		iconDef = iconDef,
		iconElement = iconElement,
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
		chest = chest,
		opening = false,
		slit = nil,
		holdAt = 0,
	}
	bags[data.id] = view
	if view.entering and bodyAt then
		view.fly = built.rest:PointToObjectSpace(bodyAt)
	end
	if view.entering then
		-- the first frame already shows the look at its entry's start
		local offset = entryOffset(built.entry, 0)
		if offset then
			built.look:PivotTo(built.rest * offset)
			view.moved = true
		end
	end
end

-- Audit lochy-R01 (P1, P5): the opened chest: the lid thrown wide over the best item's glow, a ring and sparks, the
-- item's name rising over it, and for a Legendary / Mythic the pillar, its fanfare and the flash. Gone after a while.
local function openScene(view: BagView)
	local items = view.items
	local best = LootLook.best(items)
	local color = chestColor(items)
	local seed = Rng.seedOf(view.id)
	local built = LootModel.build(LootLook.chest(items, true), view.ground, color, seed, view.low)
	local model = built.model
	model.Name = `LootOpen_{view.id}`
	local at = view.ground.Position
	local light = Instance.new("PointLight")
	light.Color = color
	light.Range = 16
	light.Brightness = 3
	light.Parent = built.root
	local scope = Fusion.scoped(Fusion)
	if best then
		local gui = Instance.new("BillboardGui")
		gui.Name = "Label"
		gui.Size = UDim2.fromOffset(340, 34)
		gui.StudsOffsetWorldSpace = Vector3.new(0, built.top + 0.6, 0)
		gui.AlwaysOnTop = true
		gui.MaxDistance = 60
		gui.LightInfluence = 0
		gui.Adornee = built.root
		gui.Parent = model
		namePlate(scope, gui, { best }, ItemText.rarityColor(best.rarity))
		if not view.low then
			TweenService:Create(
				gui,
				TweenInfo.new(1.2, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
				{ StudsOffsetWorldSpace = Vector3.new(0, built.top + 3.2, 0) }
			):Play()
		end
	end
	model.Parent = folder
	Library.ringWave(at + Vector3.new(0, 0.1, 0), 4, color, { seconds = 0.6 })
	if not view.low then
		Library.sparks(at + Vector3.new(0, 1.2, 0), color, {
			key = "star",
			count = 24,
			speed = { 4, 10 },
			life = { 0.6, 1.2 },
			gravity = -2,
		})
	end
	if best and revealable(best) then
		local rarity = Rarities.get(best.rarity)
		pillar(model, at, rarity)
		revealSound(rarity.id >= Rarities.MYTHIC)
		flashScreen(rarity.id >= Rarities.MYTHIC)
	else
		SfxController.Ui(if best and best.rarity >= Rarities.HEROIC then "ui.loot.rare" else "ui.loot")
	end
	task.delay(CHEST_OPEN_SECONDS, function()
		model:Destroy()
		Fusion.doCleanup(scope)
	end)
end

local function removeBag(id: string)
	local view = bags[id]
	if view then
		bags[id] = nil
		if view.chest and view.opening then
			openScene(view)
		end
		view.model:Destroy()
		Fusion.doCleanup(view.scope)
		for _, item in view.items do
			firstUids[item.uid] = nil -- picked (LootPicked came first) or expired
			chestUids[item.uid] = nil
		end
	end
end

-- `auto` (audit lochy-R01, owner's answer to UI 10 for a boss chest): the reveal opens by itself for
-- CHEST_REVEAL_SECONDS; the card stays in the corner to open it again. `first` (start-R02, audit "pierwsza godzina"
-- wow P4, owner 2026-12-15): the first valuable drop's card carries "Załóż" right away and its reveal opens by itself
-- (once per character, the drop itself is once: an exception to UI 10).
local function openReveal(item: ItemInstance, titleKey: string?, auto: boolean?, first: boolean?)
	local function equip()
		for key, owned in State.Get({ "character", "inventory" }) or {} do
			if owned.uid == item.uid then
				ItemController.Equip(tonumber(key) :: number, nil)
				return
			end
		end
	end
	local title, line, accent = LegendReveal.summary(item, titleKey)
	local function details(seconds: number?)
		Notify.details(function(s: Fusion.Scope<typeof(Fusion)>, close: () -> (), sheet: boolean): Instance
			return LegendReveal.view(s, {
				Item = item,
				TitleKey = titleKey,
				OnEquip = equip,
				Close = close,
				Sheet = sheet,
			})
		end, seconds, LegendReveal.backdrop(item))
	end
	Notify.card({
		class = "legendary",
		title = title,
		line = line,
		accent = accent,
		details = function()
			details(nil)
		end,
		action = if first then { text = Text.now("better.equip"), run = equip } else nil,
	})
	if auto then
		details(CHEST_REVEAL_SECONDS)
	elseif first then
		details(nil)
	end
end

local function onPicked(items: { ItemInstance })
	-- Reveal the best legendary / mythic equipment piece of the pickup (S155b: or the first valuable drop).
	local reveal: ItemInstance? = nil
	local firstPick: ItemInstance? = nil
	local fromChest = false
	for _, item in items do
		if revealable(item) and (reveal == nil or item.rarity > reveal.rarity) then
			reveal = item
		end
		if chestUids[item.uid] then
			chestUids[item.uid] = nil
			fromChest = true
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
		openReveal(reveal, nil, fromChest)
	elseif firstPick then
		openReveal(firstPick, "reveal.titleFirst", false, true)
	end
	-- then the listeners (the better-item card) with the item the card names, which they pass over
	for _, fn in pickedListeners do
		task.spawn(fn, items, carded)
	end
end

-- The bags within pickup range, nearest first, at most Config.Loot.gatherMax (E key; walka-B: all of them at once).
local function bagsInRange(): { string }
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return {}
	end
	local found: { { id: string, distance: number } } = {}
	for id, view in bags do
		local distance = (view.position - root.Position).Magnitude
		-- a boss chest opens only by holding its prompt (audit lochy-R01)
		if distance <= Config.LootPickupRange and not view.chest then
			table.insert(found, { id = id, distance = distance })
		end
	end
	table.sort(found, function(a, b)
		return a.distance < b.distance
	end)
	local ids = {}
	for i = 1, math.min(#found, LOOT.gatherMax) do
		table.insert(ids, found[i].id)
	end
	return ids
end

-- Seams 2026-11-11: `fn(items, carded)` runs for every pickup after this controller has shown its toasts and its card;
-- `carded` is the item the legendary or first-drop card names (nil without one). Listen here, not to LootPicked: two
-- handlers of one remote run in no set order, and the better-item card has to know which item the card names.
-- start-R02 (audit P3): the bag of the first valuable drop now on the ground (the tutorial's "loot" step points the
-- golden guide at it), nil when there is none.
function LootController.FirstBag(): Model?
	for _, view in bags do
		for _, item in view.items do
			if firstUids[item.uid] then
				return view.model
			end
		end
	end
	return nil
end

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
			view.iconDef:set(if best then Items.get(best.id) else nil)
			view.iconElement:set(if best then best.el else nil)
		end
	end)
	Net.On("LootPicked", onPicked)
	RunService.RenderStepped:Connect(animate)

	UserInputService.InputBegan:Connect(function(input, processed)
		if not processed and Keybinds.is(input.KeyCode, "interact") then
			-- walka-B (audit walka-reakcje P7): E picks every drop in range, the nearest first
			for _, id in bagsInRange() do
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
