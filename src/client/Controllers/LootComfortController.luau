--!strict
-- Loot comfort on the client (S20, DESIGN §5.9):
--   * "Better item!": when picked-up equipment beats what the character wears (Logic/ItemScore) a small card
--     with both names and an "Equip" button shows for 8 s (option "betterItem"). Not for the item the legendary or
--     first-drop card names (seams 2026-11-11): its reveal has "Equip", and this card, waiting behind that one, would
--     name it again and offer "Equip" for an item already worn. The pickup comes from LootController.OnPicked, after
--     that card, with the item it names;
--   * the loot log window (last 50 items from character.lootLog), opened from the backpack.
-- UI plan package B (owner 2026-11-10: "too much text, things covering each other, nothing folds"; owner question 1):
-- the card is one of UI/Notify's cards: the PC corner's card slot (a tablet: under the toasts, a phone: one line of
-- its M zone with "Equip"), one card at a time; in combat it waits up to 30 s, then drops (the loot log keeps it).
-- HUD R02 komunikaty P5 (owner question 10 accepted: loot to the WHISPER volume): the picked items no longer toast in
-- the band (LootController lost its "+N <name>" toasts); on PC they stand in the loot chronicle, quiet right-aligned
-- lines over the card slot (Logic/TopBand.lootFeed: FEED.lines lines, the newest at the bottom, in the rarity's
-- colour, the same item again adds to its ×N, each line FEED.seconds), never over the item the legendary card names.
-- A touch screen's corner holds its buttons: there one short toast names the best item ("+2 Skóra wilka +3").

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Button = require(script.Parent.Parent.UI.Components.Button)
local Device = require(script.Parent.Parent.UI.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudSlots = require(script.Parent.Parent.UI.HudSlots)
local ItemScore = require(ReplicatedStorage.Shared.Logic.ItemScore)
local ItemSlot = require(script.Parent.Parent.UI.Components.ItemSlot)
local ItemText = require(script.Parent.Parent.UI.ItemText)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local LootLog = require(script.Parent.Parent.UI.Screens.LootLog)
local Notify = require(script.Parent.Parent.UI.Notify)
local Scale = require(script.Parent.Parent.UI.Scale)
local Sounds = require(script.Parent.Parent.UI.Sounds)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)
local Toast = require(script.Parent.Parent.UI.Components.Toast)
local TopBand = require(ReplicatedStorage.Shared.Logic.TopBand)
local Types = require(ReplicatedStorage.Shared.Types)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local LootComfortController = {
	Name = "LootComfortController",
	Deps = { "WindowManager", "UIController", "ItemController", "LootController" },
}

local CARD_SECONDS = 8

local WindowManager: any
local ItemController: any
local card: Notify.Handle? = nil

-- Item in the slot the candidate would replace (rings: the weaker one; S68: shared with the tooltip and /tooltip).
local function replaced(def: Items.ItemDef, ctx: ItemScore.Context): Types.ItemInstance?
	return ItemScore.replaced(def, State.Get({ "character", "equipment" }) or {}, ctx)
end

local function inventoryIndex(uid: string): number?
	for key, item in State.Get({ "character", "inventory" }) or {} do
		if item.uid == uid then
			return tonumber(key)
		end
	end
	return nil
end

local function closeCard()
	if card then
		card.close()
		card = nil
	end
end

local function showCard(item: Types.ItemInstance, current: Types.ItemInstance?)
	closeCard()
	local instead = if current
		then Text.now("better.instead", { item = ItemText.name(current.id, current.up, current.el) })
		else Text.now("better.instead", { item = Text.now("better.empty") })
	local name = ItemText.name(item.id, item.up, item.el)
	local function equip()
		local index = inventoryIndex(item.uid)
		if index then
			ItemController.Equip(index, nil)
		end
	end
	card = Notify.card({
		class = "betterItem",
		title = Text.now("better.title"),
		line = name,
		note = instead, -- a phone's sheet (its card is one line)
		accent = ItemText.rarityName(item.rarity, "iron"),
		seconds = CARD_SECONDS,
		action = { text = Text.now("better.equip"), run = equip },
		-- PC and a tablet: the item's slot, both names and "Equip" (the tooltip of the slot shows the details)
		build = function(scope: Scope, live: Notify.Live): Instance
			return scope:New("Frame")({
				Name = "BetterItem",
				Size = UDim2.fromScale(1, 1),
				BackgroundColor3 = Theme.Iron.Surface,
				BackgroundTransparency = 0.05,
				Active = true,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
					scope:New("UIStroke")({ Color = Theme.Brass.Bright, Thickness = 2 }),
					ItemSlot(scope, {
						Surface = "iron",
						SlotId = `view:better:{item.uid}`,
						Item = item,
						Size = 64,
						Position = UDim2.fromOffset(12, 16),
					}),
					scope:New("TextLabel")({
						Position = UDim2.fromOffset(86, 8),
						Size = UDim2.new(1, -(96 + Theme.Size.MinTouch), 0, 24),
						BackgroundTransparency = 1,
						Text = Text.T(scope, "better.title"),
						FontFace = Theme.Fonts.Display,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.Brass.Bright,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
					scope:New("TextLabel")({
						Position = UDim2.fromOffset(86, 32),
						Size = UDim2.new(1, -(96 + Theme.Size.MinTouch), 0, 20),
						BackgroundTransparency = 1,
						Text = name,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = ItemText.rarityName(item.rarity, "iron"),
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					scope:New("TextLabel")({
						Position = UDim2.fromOffset(86, 52),
						Size = UDim2.new(1, -196, 0, 34),
						BackgroundTransparency = 1,
						Text = instead,
						TextWrapped = true,
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Iron.TextMuted,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
					Button(scope, {
						Surface = "iron", -- S135: on a dark HUD / overlay surface
						AnchorPoint = Vector2.new(1, 1),
						Position = UDim2.new(1, -10, 1, -6),
						Size = UDim2.fromOffset(96, Theme.Size.MinTouch),
						Variant = "primary",
						Text = Text.T(scope, "better.equip"),
						TextSize = Theme.TextSize.Small,
						OnClick = function()
							live.close()
							equip()
						end,
					}),
					Button(scope, {
						Name = "Close",
						Surface = "iron",
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.fromScale(1, 0),
						Size = UDim2.fromOffset(Theme.Size.MinTouch, Theme.Size.MinTouch),
						Variant = "ghost",
						Text = "×",
						OnClick = live.close,
					}),
				},
			})
		end,
	})
end

-- HUD R02 P5: the loot chronicle ---------------------------------------------------------------------------------

type Line = { key: string, n: number, name: string, color: Color3, rarity: number, ends: number, label: TextLabel? }
local feed: Frame? = nil
local lines: { Line } = {}
local FADE = TweenInfo.new(0.25)

-- The chronicle's frame in the HUD's layer at TopBand.lootFeed (placed again each time it gets a line); nil without
-- the layer or a place (a tablet, a phone).
local function feedFrame(): Frame?
	local layer = HudSlots.layer()
	local k = Scale.get()
	if not layer or k <= 0 then
		return nil
	end
	local w, h = layer.AbsoluteSize.X / k, layer.AbsoluteSize.Y / k
	local r = TopBand.lootFeed("pc", w, h)
	if not r then
		return nil
	end
	local frame = feed
	if not frame or frame.Parent ~= layer then
		if frame then
			frame:Destroy()
		end
		local made = Instance.new("Frame")
		made.Name = "LootFeed"
		made.BackgroundTransparency = 1
		made.AnchorPoint = Vector2.new(1, 1)
		made.Active = false
		local list = Instance.new("UIListLayout")
		list.SortOrder = Enum.SortOrder.LayoutOrder
		list.HorizontalAlignment = Enum.HorizontalAlignment.Right
		list.VerticalAlignment = Enum.VerticalAlignment.Bottom
		list.Padding = UDim.new(0, 2)
		list.Parent = made
		made.Parent = layer
		frame = made
		feed = made
	end
	local f = frame :: Frame
	f.Size = UDim2.fromOffset(r.right - r.left, r.bottom - r.top)
	f.Position = UDim2.new(1, -(w - r.right), 1, -(h - r.bottom))
	return f
end

local function lineText(line: Line): string
	return Text.now("loot.picked", { n = line.n, name = line.name })
end

-- A line's label: its text in the rarity's colour on a faint dark pill (as wide as the text), outlined for snow.
local function makeLabel(line: Line, parent: Frame, order: number): TextLabel
	local label = Instance.new("TextLabel")
	label.Name = "Line"
	label.LayoutOrder = order
	label.AutomaticSize = Enum.AutomaticSize.X
	label.Size = UDim2.fromOffset(0, TopBand.FEED.line - 2)
	label.BackgroundColor3 = Theme.Iron.Sunken
	label.BackgroundTransparency = 0.35
	label.FontFace = Theme.Fonts.BodyBold
	label.TextSize = Theme.TextSize.Tiny
	label.TextColor3 = line.color
	label.TextStrokeColor3 = Theme.Shade
	label.TextStrokeTransparency = 0.5
	label.Text = lineText(line)
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(1, 0)
	corner.Parent = label
	local pad = Instance.new("UIPadding")
	pad.PaddingLeft = UDim.new(0, 8)
	pad.PaddingRight = UDim.new(0, 8)
	pad.Parent = label
	label.Parent = parent
	return label
end

local function dropLine(line: Line)
	local label = line.label
	line.label = nil
	if label then
		TweenService
			:Create(label, FADE, { TextTransparency = 1, BackgroundTransparency = 1, TextStrokeTransparency = 1 })
			:Play()
		task.delay(FADE.Time + 0.05, function()
			label:Destroy()
		end)
	end
end

-- Takes a line off at its end (a merge moves its end on: it waits again).
local function expire(line: Line)
	task.delay(math.max(0, line.ends - os.clock()) + 0.05, function()
		local i = table.find(lines, line)
		if not i then
			return
		end
		if os.clock() < line.ends then
			expire(line)
			return
		end
		table.remove(lines, i)
		dropLine(line)
	end)
end

local order = 0
local function addLine(item: Types.ItemInstance)
	local frame = feedFrame()
	if not frame then
		return
	end
	local key = `{item.id}|{item.rarity}|{item.up}|{item.el or ""}`
	local now = os.clock()
	for _, line in lines do
		if line.key == key and line.label then
			line.n += item.n
			line.ends = now + TopBand.FEED.seconds
			local label = line.label :: TextLabel
			label.Text = lineText(line)
			return
		end
	end
	order += 1
	local line: Line = {
		key = key,
		n = item.n,
		name = ItemText.name(item.id, item.up, item.el),
		color = ItemText.rarityName(item.rarity, "iron"),
		rarity = item.rarity,
		ends = now + TopBand.FEED.seconds,
	}
	line.label = makeLabel(line, frame, order)
	table.insert(lines, line)
	while #lines > TopBand.FEED.lines do
		dropLine(table.remove(lines, 1) :: Line)
	end
	expire(line)
end

-- The pickup's items besides the carded one: the chronicle on PC, one short toast on a touch screen.
local function chronicle(items: { Types.ItemInstance }, carded: Types.ItemInstance?)
	local rest: { Types.ItemInstance } = {}
	for _, item in items do
		if type(item) == "table" and type(item.id) == "string" then
			if item ~= carded then
				table.insert(rest, item)
			end
		end
	end
	if #rest == 0 then
		return
	end
	if not Fusion.peek(Device.Touch) and feedFrame() ~= nil then
		for _, item in rest do
			addLine(item)
		end
		return
	end
	local best = rest[1]
	for _, item in rest do
		if item.rarity > best.rarity then
			best = item
		end
	end
	local name = Text.now("loot.picked", { n = best.n, name = ItemText.name(best.id, best.up, best.el) })
	local text = if #rest > 1 then Text.now("loot.bagItems", { name = name, more = #rest - 1 }) else name
	Toast.push(`<font color="#{ItemText.rarityName(best.rarity, "iron"):ToHex()}">{text}</font>`, "info", 2.5)
end

-- `carded`: the item the legendary or first-drop card names (LootController.OnPicked), passed over.
local function onPicked(items: { Types.ItemInstance }, carded: Types.ItemInstance?)
	if type(items) ~= "table" then
		return
	end
	chronicle(items, carded)
	if State.Get({ "account", "settings", "betterItem" }) == false then
		return
	end
	local classId = State.Get({ "character", "class" })
	local level = State.Get({ "character", "level" }) or 1
	if type(classId) ~= "string" then
		return
	end
	-- S67: the score follows the class and the main path's item weights (S138: the leading direction and the equipped
	-- weapon's pool, ItemScore.contextFor)
	local ctx = ItemScore.contextFor(State.Get({ "character" }))
	local best: Types.ItemInstance? = nil
	local bestCurrent: Types.ItemInstance? = nil
	local bestGain = 0
	for _, item in items do
		local def = if type(item) == "table" and item ~= carded then Items.get(item.id) else nil
		if def and def.slot then
			local current = replaced(def, ctx)
			if ItemScore.isUpgrade(item, current, ctx, level) then
				local gain = ItemScore.score(item, ctx) - (if current then ItemScore.score(current, ctx) else 0)
				if gain > bestGain then
					best, bestCurrent, bestGain = item, current, gain
				end
			end
		end
	end
	if best then
		Sounds.play("open")
		showCard(best, bestCurrent)
	end
end

function LootComfortController.Init(registry)
	WindowManager = registry.Get("WindowManager")
	ItemController = registry.Get("ItemController")
	WindowManager.Register({
		id = "lootlog",
		titleKey = "lootlog.title",
		size = WindowManager.Size("S"), -- HUD R02: was 520 x 560
		build = function(scope: Scope)
			return LootLog(scope)
		end,
	})
	registry.Get("LootController").OnPicked(onPicked)
end

function LootComfortController.Start()
	Players.LocalPlayer.CharacterRemoving:Connect(closeCard)
end

return LootComfortController
