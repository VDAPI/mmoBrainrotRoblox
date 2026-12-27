--!strict
-- Backpack panel (DESIGN §23): slot grid sized by the backpack, gold, used/total slots, sort button,
-- category filter and an action bar for the selected slot (works for mouse and touch). S29: one component
-- embedded in the character window (middle column / "Backpack" tab) and in the companion backpack window
-- next to services ("inventory").
-- S121: the capacity is Logic/Inventory.capacityOf (backpack + Merchant's Pockets from the `passes` branch); items
-- above it (overflow) get extra slots with a red frame and can only be taken out.
-- Owner 2026-11-10 (UI plan: "niektóre rzeczy zasłaniają inne"): the rows come from Logic/GearLayout.backpack: the
-- header, the overflow / pockets line under it in Small 17 (it was scaled text over the gold), the filters, the slot
-- grid and the action bar in the footer.
-- Review 2026-11-10: on touch the slots are 56 px wherever the panel stands (the companion window next to a service
-- kept 64 and showed one full row on a phone), and the sort and action buttons are 44 high (UI-ZASADY: touch targets
-- of 44, ButtonHeightSmall only on PC); GearLayout.backpack gives the header and the action bar their touch heights.
-- Adoption stage (UI package D after C, 2026-11-10): the panel registers its action bar with ItemTooltip.avoid, so a
-- touch tooltip of the selected item no longer covers "Załóż" / "Użyj" in either home. The bar stays the panel's own
-- (not Components/Window's Footer): the character window shows the same panel in a column, and on an 844x390 phone
-- under the 58-px top bar a window footer would take the second slot row.
-- Audit 2026-12-15 (przedmioty-plecak P1-P5, przedmioty-sortowanie, owner the same day): pages of 42 (7 x 6) with stone
-- page tabs on the left (Logic/BackpackPages; only with more than one page; a filter shows its items from every page),
-- the last row closed by padlocks of the next backpack (a click says where to get it); the action bar: the main
-- action on the left (green), Split and the padlock, the bin alone at the right edge; the loot log as a 📜 in the
-- header; the purse (gold as a number, "▶" opens the other currencies in the hint line); "Porządki ▼" next to "Sortuj"
-- while a merchant or the deposit is open; shop audit 2026-12-15 (P4): on touch, with items marked on a trader's Sell
-- tab, the bar starts with the sale (the coin, the total, "Sprzedaj (n)"); "Sortuj" waits for the end of a trade; the four filters stay ("Mikstury"
-- only potions and the like, scrolls, stones and the rod under "Materiały i inne").
-- R02 (hud.sloty): each slot shows the "new" ✽ and the "better than worn" ▲ (ItemSlot reads UI/SlotMarks on "inv:*"
-- slots); the grid keeps Theme.RarityFrame.Ring of padding so the state ring outside a slot is never cut by the
-- scrolling grid.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local BackpackPages = require(ReplicatedStorage.Shared.Logic.BackpackPages)
local Button = require(script.Parent.Parent.Components.Button)
local Contracts = require(ReplicatedStorage.Shared.Logic.Contracts)
local CurrencyIcon = require(script.Parent.Parent.Components.CurrencyIcon)
local Device = require(script.Parent.Parent.Device)
local DragDrop = require(script.Parent.Parent.DragDrop)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local ItemValue = require(ReplicatedStorage.Shared.Logic.ItemValue)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GearLayout = require(ReplicatedStorage.Shared.Logic.GearLayout)
local Inventory = require(ReplicatedStorage.Shared.Logic.Inventory)
local ItemSlot = require(script.Parent.Parent.Components.ItemSlot)
local ItemTooltip = require(script.Parent.Parent.Components.ItemTooltip)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local Net = require(ReplicatedStorage.Shared.Net)
local Products = require(ReplicatedStorage.Shared.Data.Products)
local SlotMarks = require(script.Parent.Parent.SlotMarks)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Tabs = require(script.Parent.Parent.Components.Tabs)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local TouchPad = require(script.Parent.Parent.Components.TouchPad)
local Toast = require(script.Parent.Parent.Components.Toast)
local Tooltip = require(script.Parent.Parent.Components.Tooltip)
local Types = require(ReplicatedStorage.Shared.Types)
local Wood = require(script.Parent.Parent.Wood)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Actions = {
	Equip: (index: number) -> (),
	Use: (index: number) -> (),
	Split: (index: number) -> (),
	Destroy: (index: number) -> (),
	Lock: (index: number) -> (), -- S20: toggle the padlock
	LootLog: () -> (), -- S20: open the loot log
	-- audit 2026-12-15 (ItemController): the item menu, "Porządki" and the open deposit
	Menu: ((slotId: string, at: Vector2?) -> ())?,
	Tidy: (() -> ())?,
	Deposit: ((index: number) -> ())?,
}

export type Props = {
	Actions: Actions,
	SlotSize: number?, -- default 58, 50 on touch (GearLayout.BACKPACK)
	ButtonWidth: number?, -- action bar button width, default 120
}

local SLOT = GearLayout.BACKPACK.slot
local TOUCH_SLOT = GearLayout.BACKPACK.touchSlot
local GAP = GearLayout.BACKPACK.gap
-- The panel's rows are anchored to its top and bottom, so GearLayout's rects at any height give their offsets.
local NOMINAL = { w = 500, h = 640 }
local BUTTON_WIDTH = 120
local NUMERALS = { "I", "II", "III", "IV", "V", "VI", "VII", "VIII" }
-- R02: the grid's padding: room for the state ring outside the first column and row (Theme.RarityFrame.Ring)
local GRID_PAD = math.max(GearLayout.BACKPACK.padLeft, Theme.RarityFrame.Ring)

-- Owner 2026-12-15: "Mikstury" are only what one drinks or eats; scrolls, stones and the rod go with the materials.
local FILTERS: { [string]: { [string]: boolean }? } = {
	all = nil,
	equipment = { equipment = true, backpack = true },
	materials = { material = true, scroll = true, stone = true, tool = true },
	consumables = { consumable = true },
}

-- A small glyph button (the loot log, the padlock, the bin) with its hover line. R02b (owner: no colour emoji): `art`
-- is a hudicons picture over the plain glyph, which shows only while the picture is not loaded.
local function glyphButton(
	scope: Scope,
	props: {
		glyph: Fusion.UsedAs<string>,
		art: string?,
		tip: Fusion.UsedAs<string>,
		height: Fusion.UsedAs<number>,
		variant: string?,
		visible: Fusion.UsedAs<boolean>?,
		order: number?,
		onClick: () -> (),
		name: string,
	}
): Instance
	local artShown = ArtIcon.Shown(scope, props.art)
	local button = Button(scope, {
		Name = props.name,
		LayoutOrder = props.order,
		Text = scope:Computed(function(use): string
			return if use(artShown) then "" else use(props.glyph)
		end),
		Variant = (props.variant or "secondary") :: any,
		TextSize = Theme.TextSize.Body,
		Visible = props.visible,
		Size = scope:Computed(function(use): UDim2
			local h = use(props.height)
			return UDim2.fromOffset(h, h)
		end),
		OnClick = props.onClick,
	})
	Tooltip.attach(scope, button :: GuiObject, props.tip)
	if props.art then
		local picture = ArtIcon.Image(scope, {
			Key = props.art,
			Size = UDim2.fromScale(0.72, 0.72),
			Position = UDim2.fromScale(0.5, 0.5),
			AnchorPoint = Vector2.new(0.5, 0.5),
		})
		picture.Parent = button
	end
	return button
end

local function BackpackPanel(scope: Scope, props: Props): Fusion.Child
	local actions = props.Actions
	local touch = scope:Computed(function(use): boolean
		return use(Device.Touch) == true
	end)
	local slotSize = scope:Computed(function(use): number
		return props.SlotSize or (if use(touch) then TOUCH_SLOT else SLOT)
	end)
	local buttonWidth = props.ButtonWidth or BUTTON_WIDTH
	-- the sort and action buttons: a touch target on touch
	local buttonHeight = scope:Computed(function(use): number
		return if use(touch) then Theme.Size.MinTouch else Theme.Size.ButtonHeightSmall
	end)
	local inventory = State.Value({ "character", "inventory" })
	local backpack = State.Value({ "character", "equipment", "backpack" })
	local gold = State.Value({ "character", "gold" })
	local trade = State.Value({ "trade" })
	local filter = scope:Value("all")
	local page = scope:Value(1)
	local purseOpen = scope:Value(false)
	local sorting = false

	local pockets = State.Value({ "passes", "pockets" })
	local capacity = scope:Computed(function(use): number
		local item = use(backpack)
		return Inventory.capacityOf(if item then item.id else nil, use(pockets) == true)
	end)
	-- S121: slots drawn = the capacity, or more while items sit above it (overflow)
	local shown = scope:Computed(function(use): number
		return math.max(use(capacity), Inventory.lastIndex(use(inventory) or {}))
	end)
	local overflow = scope:Computed(function(use): boolean
		return use(shown) > use(capacity)
	end)
	local pageCount = scope:Computed(function(use): number
		return BackpackPages.count(use(shown))
	end)
	local paged = scope:Computed(function(use): boolean
		return use(pageCount) > 1
	end)
	-- the page shown (a smaller backpack or a sort may take the last page away)
	local current = scope:Computed(function(use): number
		return math.clamp(use(page), 1, use(pageCount))
	end)
	-- the overflow / pockets line and the opened purse take their own row under the header (GearLayout.backpack)
	local hinted = scope:Computed(function(use): boolean
		return use(overflow) or use(pockets) == true or use(purseOpen)
	end)
	local rects = scope:Computed(function(use): GearLayout.Backpack
		return GearLayout.backpack(NOMINAL, use(slotSize), use(hinted), use(touch), use(paged))
	end)
	local used = scope:Computed(function(use): number
		return Inventory.used(use(inventory) or {})
	end)
	-- audit 2026-12-15: the next backpack for gold (the padlocks of the last row), nil at the biggest
	local nextBackpack = scope:Computed(function(use): Items.ItemDef?
		local item = use(backpack)
		local def = if item then Items.get(item.id) else nil
		return BackpackPages.nextBackpack(if def and def.capacity then def.capacity else Inventory.capacityOf(nil))
	end)
	local selectedIndex = scope:Computed(function(use): number?
		local selected = use(DragDrop.Selected)
		local index = selected and string.match(selected, "^inv:(%d+)$")
		return if index then tonumber(index) else nil
	end)
	local selectedItem = scope:Computed(function(use): Types.ItemInstance?
		local index = use(selectedIndex)
		local inv = use(inventory)
		return if index and inv then inv[tostring(index)] else nil
	end)
	-- R02: a tapped / selected item is seen (UI/SlotMarks)
	scope:Observer(selectedItem):onChange(function()
		local i = Fusion.peek(selectedItem)
		SlotMarks.seen(if i then i.uid else nil)
	end)
	-- UI review 2: closing the backpack clears the stars, so a star is always an item from after the last look
	table.insert(scope, SlotMarks.seenAll)

	-- S134f: a slot listens to its own key only (a diff of slot "17" does not touch slot "5"); a sort or a
	-- snapshot replaces the whole inventory and refreshes every slot once.
	local function slotItem(_s: Scope, index: number): Fusion.Value<any>
		return State.Value({ "character", "inventory", tostring(index) })
	end

	-- A padlock cell of the next backpack (audit 2026-12-15): the row closes with it; a click says where to get it.
	local function lockCell(s: Scope, order: number): Instance
		return s:New("TextButton")({
			Name = "NextBackpack",
			LayoutOrder = order,
			AutoButtonColor = false,
			BackgroundColor3 = Theme.Paper.Surface,
			BackgroundTransparency = 0.6,
			Text = "",
			Visible = s:Computed(function(use): boolean
				return use(filter) == "all" and use(current) == use(pageCount) and not use(overflow)
			end),
			[OnEvent("Activated")] = function()
				local def = Fusion.peek(nextBackpack)
				if not def then
					return
				end
				local worn = Fusion.peek(backpack)
				local wornDef = if worn then Items.get(worn.id) else nil
				local base = if wornDef and wornDef.capacity then wornDef.capacity else Inventory.capacityOf(nil)
				Sounds.play("click")
				Toast.push(Text.now("backpack.next", { n = (def.capacity or 0) - base, level = def.level }), "info")
			end,
			[Children] = {
				s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				s:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Color = Theme.Paper.Rule,
					Thickness = Theme.Stroke.Thin,
					Transparency = 0.3,
				}),
				ArtIcon(s, {
					Key = UiArt.hud("lock"),
					Glyph = "■",
					GlyphColor = Theme.Paper.TextMuted,
					Transparency = 0.45,
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 0.5),
					Size = UDim2.fromScale(0.5, 0.5),
					Label = { FontFace = Theme.Fonts.Body, TextSize = Theme.TextSize.Body },
				}),
			},
		})
	end

	-- Slots are rebuilt only when the capacity (or the overflow) changes, the next backpack, or the slot size with the
	-- input device; contents, the page and the filter update reactively.
	local grid = scope:Computed(function(use, s: Scope): { Instance }
		local count = use(shown)
		local cap = use(capacity)
		local size = use(slotSize)
		local nextDef = use(nextBackpack)
		local list = {}
		for index = 1, count do
			local item = slotItem(s, index)
			local onPage = BackpackPages.pageOf(index)
			local slot = ItemSlot(s, {
				SlotId = `inv:{index}`,
				Item = item,
				Size = size,
				LayoutOrder = index,
				Visible = s:Computed(function(use2): boolean
					local categories = FILTERS[use2(filter)]
					if not categories then
						return use2(current) == onPage
					end
					local i = use2(item)
					local def = i and Items.get(i.id)
					return def ~= nil and categories[def.category] == true
				end),
			})
			if index > cap then
				-- S121: an overflow slot: a red frame over the slot (input goes through to the slot)
				s:New("Frame")({
					Name = "Overflow",
					Size = UDim2.fromScale(1, 1),
					BackgroundTransparency = 1,
					Active = false,
					ZIndex = 5,
					Parent = slot,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						s:New("UIStroke")({
							ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
							Color = Theme.Paper.Danger,
							Thickness = Theme.Stroke.Normal,
						}),
					},
				})
			end
			table.insert(list, slot)
		end
		if nextDef then
			for i = 1, BackpackPages.locks(count) do
				table.insert(list, lockCell(s, count + i))
			end
		end
		return list
	end)

	-- Stone page tabs (audit 2026-12-15, P3): "I" over "18/42"; only with more than one page and no filter. While an
	-- item is dragged, pointing at a tab opens its page (the item goes on there).
	local pageTabs = scope:Computed(function(use, s: Scope): { Instance }
		local n = use(pageCount)
		local out = {}
		for p = 1, n do
			local hovered = s:Value(false)
			local selected = s:Computed(function(use2): boolean
				return use2(current) == p
			end)
			table.insert(
				out,
				s:New("TextButton")({
					Name = `Page{p}`,
					LayoutOrder = p,
					Size = s:Computed(function(use2): UDim2
						return UDim2.new(
							1,
							0,
							0,
							if use2(touch) then GearLayout.TOUCH else GearLayout.BACKPACK.pageTabH
						)
					end),
					AutoButtonColor = false,
					BackgroundColor3 = s:Computed(function(use2): Color3
						return Wood.stoneFace(use2(selected), use2(hovered))
					end),
					Text = "",
					[OnEvent("MouseEnter")] = function()
						hovered:set(true)
						if Fusion.peek(DragDrop.Dragging) ~= nil then
							page:set(p)
						end
					end,
					[OnEvent("MouseLeave")] = function()
						hovered:set(false)
					end,
					[OnEvent("Activated")] = function()
						if Fusion.peek(current) ~= p then
							Sounds.play("click")
							page:set(p)
						end
					end,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						s:New("UIStroke")({
							ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
							Thickness = s:Computed(function(use2): number
								return if use2(selected) then Theme.Stroke.Normal else Theme.Stroke.Thin
							end),
							Color = s:Computed(function(use2): Color3
								return if use2(selected) then Theme.Brass.Bright else Theme.Stone.Edge
							end),
						}),
						Wood.stoneLight(s),
						Wood.bevel(s),
						s:New("UIListLayout")({
							SortOrder = Enum.SortOrder.LayoutOrder,
							HorizontalAlignment = Enum.HorizontalAlignment.Center,
							VerticalAlignment = Enum.VerticalAlignment.Center,
						}),
						s:New("TextLabel")({
							Name = "Numeral",
							LayoutOrder = 1,
							Size = UDim2.new(1, 0, 0, 20),
							BackgroundTransparency = 1,
							Text = NUMERALS[p] or tostring(p),
							FontFace = Theme.Fonts.Display,
							TextSize = Theme.TextSize.Body,
							TextColor3 = s:Computed(function(use2): Color3
								return if use2(selected) then Theme.Stone.Text else Theme.Stone.TextMuted
							end),
						}),
						s:New("TextLabel")({
							Name = "Used",
							LayoutOrder = 2,
							Size = UDim2.new(1, 0, 0, 16),
							BackgroundTransparency = 1,
							Text = s:Computed(function(use2): string
								local total = use2(shown)
								local first, last = BackpackPages.range(p, total)
								return `{BackpackPages.used(use2(inventory) or {}, p, total)}/{last - first + 1}`
							end),
							FontFace = Theme.Fonts.Body,
							TextSize = Theme.TextSize.Caption,
							TextColor3 = Theme.Stone.TextMuted,
						}),
					},
				})
			)
		end
		return out
	end)

	local selectedDef = scope:Computed(function(use): Items.ItemDef?
		local item = use(selectedItem)
		return if item then Items.get(item.id) else nil
	end)
	local depositOpen = scope:Computed(function(use): boolean
		return use(DragDrop.Service) == "deposit" and actions.Deposit ~= nil
	end)

	-- Shop audit 2026-12-15 (P4): the marked items' count and total (DragDrop.Marked: "inv:N" -> uid)
	local marked = scope:Computed(function(use): { n: number, gold: number }
		local inv = use(inventory) or {}
		local n, total = 0, 0
		for slotId, uid in use(DragDrop.Marked) do
			local item = inv[string.sub(slotId, 5)]
			if item and item.uid == uid then
				n += 1
				total += ItemValue.sellPrice(item)
			end
		end
		return { n = n, gold = total }
	end)
	local sellText = scope:Computed(function(use): string
		return Text.get(use, "shop.sellMarked", { n = use(marked).n })
	end)
	local sellBar = scope:New("Frame")({
		Name = "Sell",
		LayoutOrder = 0,
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(0, use(buttonHeight))
		end),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return use(touch) and use(marked).n > 0
		end),
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 6),
			}),
			CurrencyIcon(scope, { Currency = "gold", Size = UDim2.fromOffset(20, 20), LayoutOrder = 1 }),
			scope:New("TextLabel")({
				LayoutOrder = 2,
				Size = UDim2.fromScale(0, 1),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return Format.number(use(marked).gold)
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Heading,
			}),
			Button(scope, {
				LayoutOrder = 3,
				Text = sellText,
				Variant = "primary",
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(buttonWidth, use(buttonHeight))
				end),
				TextSize = Theme.TextSize.Small,
				OnClick = function()
					local sell = DragDrop.SellMarked
					if sell then
						sell()
					end
				end,
			}),
		},
	})

	local function actionButton(
		order: number,
		key: string,
		visible: Fusion.UsedAs<boolean>,
		onClick: (index: number) -> (),
		variant: string?
	)
		return Button(scope, {
			LayoutOrder = order,
			Text = Text.T(scope, key),
			Variant = (variant or "secondary") :: any,
			Size = scope:Computed(function(use): UDim2
				return UDim2.fromOffset(buttonWidth, use(buttonHeight))
			end),
			TextSize = Theme.TextSize.Small,
			Visible = visible,
			OnClick = function()
				local index = Fusion.peek(selectedIndex)
				if index then
					onClick(index)
				end
			end,
		})
	end

	-- The main action of the selected item: what a double click does (to the deposit while it is open).
	local mainKind = scope:Computed(function(use): string?
		local def = use(selectedDef)
		if not def then
			return nil
		end
		if use(depositOpen) then
			return "deposit"
		elseif def.slot then
			return "equip"
		elseif def.use and def.use.kind == "rod" then
			return "rod"
		elseif def.use and def.use.kind ~= "none" then
			return "use"
		end
		return nil
	end)
	local function isMain(kind: string): Fusion.Computed<boolean>
		return scope:Computed(function(use): boolean
			return use(mainKind) == kind
		end)
	end

	-- Actions for the selected slot (audit 2026-12-15, P2): the main action on the left, Split and the padlock, the bin
	-- alone at the right edge. Without a selection a short line says where the menu is.
	-- The list scrolls sideways when the panel is narrower than its buttons (touch, character window); on touch the bar
	-- is one button high and its thin scroll bar lies over the buttons' lower edge (GearLayout.backpack).
	-- UI package C's ItemTooltip.avoid (adoption stage, 2026-11-10): the touch tooltip keeps off the bar
	local binWidth = scope:Computed(function(use): number
		return use(buttonHeight) + Theme.Padding.Small
	end)
	local actionBar = scope:New("Frame")({
		Name = "Actions",
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromScale(0, 1),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, 0, 0, NOMINAL.h - use(rects).actions.top)
		end),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("ScrollingFrame")({
				Name = "Main",
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, -use(binWidth), 1, 0)
				end),
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.X,
				ScrollingDirection = Enum.ScrollingDirection.X,
				ScrollBarThickness = 4,
				ScrollBarImageColor3 = Theme.Brass.Frame,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, Theme.Padding.Small),
					}),
					sellBar,
					actionButton(1, "inventory.action.deposit", isMain("deposit"), function(index: number)
						local deposit = actions.Deposit
						if deposit then
							deposit(index)
						end
					end, "primary"),
					actionButton(1, "inventory.action.equip", isMain("equip"), actions.Equip, "primary"),
					actionButton(1, "inventory.action.use", isMain("use"), actions.Use, "primary"),
					-- owner 2026-12-10 ("nie mogę założyć wędki"): the rod says what it does
					actionButton(1, "inventory.action.holdRod", isMain("rod"), actions.Use, "primary"),
					actionButton(
						2,
						"inventory.action.split",
						scope:Computed(function(use): boolean
							local item = use(selectedItem)
							return item ~= nil and item.n > 1
						end),
						actions.Split
					),
					-- Padlock (S20; audit 2026-12-15: every item, stacks too): protects from selling, dismantling,
					-- destroying and trading. Lit while the item is locked.
					glyphButton(scope, {
						name = "Lock",
						order = 3,
						glyph = "■",
						art = UiArt.hudIcon("st_locked"),
						variant = scope:Computed(function(use): string
							local item = use(selectedItem)
							return if item and item.locked then "primary" else "secondary"
						end) :: any,
						tip = scope:Computed(function(use): string
							local item = use(selectedItem)
							return Text.get(use, if item and item.locked then "item.unlock" else "item.lock")
						end),
						height = buttonHeight,
						visible = scope:Computed(function(use): boolean
							return use(selectedItem) ~= nil
						end),
						onClick = function()
							local index = Fusion.peek(selectedIndex)
							if index then
								actions.Lock(index)
							end
						end,
					}),
					scope:New("TextLabel")({
						Name = "Hint",
						LayoutOrder = 4,
						Size = scope:Computed(function(use): UDim2
							return UDim2.fromOffset(0, use(buttonHeight))
						end),
						AutomaticSize = Enum.AutomaticSize.X,
						BackgroundTransparency = 1,
						Visible = scope:Computed(function(use): boolean
							return use(selectedItem) == nil
						end),
						Text = scope:Computed(function(use): string
							return Text.get(
								use,
								if use(touch) then "inventory.menuHint.touch" else "inventory.menuHint"
							)
						end),
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.TextMuted,
					}),
				},
			}),
			-- the bin, apart at the right edge
			glyphButton(scope, {
				name = "Destroy",
				glyph = "×",
				art = UiArt.hudIcon("trash"),
				variant = "danger",
				tip = Text.T(scope, "inventory.action.destroy"),
				height = buttonHeight,
				visible = scope:Computed(function(use): boolean
					return use(selectedItem) ~= nil
				end),
				onClick = function()
					local index = Fusion.peek(selectedIndex)
					if index then
						actions.Destroy(index)
					end
				end,
			}),
		},
	})
	local bin = actionBar:FindFirstChild("Destroy") :: GuiObject
	bin.AnchorPoint = Vector2.new(1, 0)
	bin.Position = UDim2.fromScale(1, 0)
	ItemTooltip.avoid(scope, actionBar :: GuiObject)

	-- The purse (P5): the other currencies, in the hint line while open.
	local shards = State.Value({ "account", "dragonShards" })
	local arena = State.Value({ "character", "arena" })
	local contract = State.Value({ "character", "quests", "contract" })
	local function purseChip(currency: string, order: number, amount: Fusion.Computed<number>): { Instance }
		return {
			CurrencyIcon(scope, {
				Currency = currency :: any,
				LayoutOrder = 2 * order - 1,
				Size = UDim2.fromOffset(16, 16),
			}),
			scope:New("TextLabel")({
				LayoutOrder = 2 * order,
				Size = UDim2.fromOffset(0, GearLayout.BACKPACK.hint),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return Format.number(use(amount))
				end),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Text,
			}),
		}
	end
	local purse = scope:New("Frame")({
		Name = "Purse",
		Position = scope:Computed(function(use): UDim2
			local hint = use(rects).hint
			return UDim2.fromOffset(0, if hint then hint.top else 0)
		end),
		Size = UDim2.new(0.6, 0, 0, GearLayout.BACKPACK.hint),
		BackgroundTransparency = 1,
		Visible = purseOpen,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				SortOrder = Enum.SortOrder.LayoutOrder,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				Padding = UDim.new(0, 4),
			}),
			purseChip(
				"dragon",
				1,
				scope:Computed(function(use): number
					return tonumber(use(shards)) or 0
				end)
			) :: any,
			purseChip(
				"token",
				2,
				scope:Computed(function(use): number
					local a = use(arena)
					return if type(a) == "table" then tonumber(a.tokens) or 0 else 0
				end)
			) :: any,
			purseChip(
				"huntmarks",
				3,
				scope:Computed(function(use): number
					return Contracts.stateOf({ contract = use(contract) }).marks
				end)
			) :: any,
		},
	})
	Tooltip.attach(scope, purse :: GuiObject, Text.T(scope, "inventory.purse"))

	-- The header's right group: the slots, the loot log, "Porządki ▼" (a service open) and "Sortuj".
	local right = scope:New("Frame")({
		Name = "Right",
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromScale(1, 0),
		Size = UDim2.fromScale(0.7, 1),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Right,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
			-- S121: under the count, the Merchant's Pockets line or the overflow warning; audit 2026-12-15: amber from 90%
			scope:New("TextLabel")({
				Name = "Slots",
				LayoutOrder = 1,
				Size = UDim2.fromScale(0, 1),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return Text.get(use, "inventory.slots", { used = use(used), capacity = use(capacity) })
				end),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Body,
				TextColor3 = scope:Computed(function(use): Color3
					local n, cap = use(used), use(capacity)
					if n >= cap then
						return Theme.Paper.Danger
					end
					return if n >= cap * 0.9 then Theme.Paper.Warning else Theme.Paper.Text
				end),
			}),
			glyphButton(scope, {
				name = "LootLog",
				order = 2,
				glyph = "≡",
				art = UiArt.hudIcon("scroll"),
				tip = Text.T(scope, "lootlog.title"),
				height = scope:Computed(function(use): number
					local header = use(rects).header
					return header.bottom - header.top
				end),
				onClick = function()
					actions.LootLog()
				end,
			}),
			Button(scope, {
				Name = "Tidy",
				LayoutOrder = 3,
				Size = UDim2.new(0, 124, 1, 0),
				Text = Text.T(scope, "tidy.button"),
				TextSize = Theme.TextSize.Small,
				Visible = scope:Computed(function(use): boolean
					local service = use(DragDrop.Service)
					return actions.Tidy ~= nil and (service == "shop" or service == "deposit")
				end),
				OnClick = function()
					local tidy = actions.Tidy
					if tidy then
						tidy()
					end
				end,
			}),
			Button(scope, {
				Name = "Sort",
				LayoutOrder = 4,
				Size = UDim2.new(0, 96, 1, 0), -- the header's height: 40, or 44 on touch
				Text = Text.T(scope, "inventory.sort"),
				TextSize = Theme.TextSize.Small,
				-- audit 2026-12-15: not during a trade (the server refuses it too)
				Disabled = scope:Computed(function(use): boolean
					return use(trade) ~= nil
				end),
				OnClick = function()
					if sorting or Fusion.peek(trade) ~= nil then
						return
					end
					sorting = true
					DragDrop.Clear()
					task.spawn(function()
						local ok, err = Net.Invoke("SortInventory")
						sorting = false
						if not ok then
							Toast.push(Text.now(err or "error.internal"), "error")
						end
					end)
				end,
			}),
		},
	})

	return {
		-- Header: the purse (gold, "▶" for the rest), slots, loot log, tidy, sort
		scope:New("Frame")({
			Name = "Header",
			Size = scope:Computed(function(use): UDim2
				local header = use(rects).header
				return UDim2.new(1, 0, 0, header.bottom - header.top)
			end),
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("Frame")({
					Name = "Gold",
					Size = UDim2.fromScale(0.3, 1),
					BackgroundTransparency = 1,
					[Children] = {
						scope:New("UIListLayout")({
							FillDirection = Enum.FillDirection.Horizontal,
							VerticalAlignment = Enum.VerticalAlignment.Center,
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, 4),
						}),
						-- S35: gold coin from the item atlases (the ◉ glyph before the upload).
						CurrencyIcon(scope, {
							Currency = "gold",
							LayoutOrder = 1,
							Size = UDim2.fromOffset(20, 20),
						}),
						scope:New("TextLabel")({
							Name = "Amount",
							LayoutOrder = 2,
							Size = UDim2.fromScale(0, 1),
							AutomaticSize = Enum.AutomaticSize.X,
							BackgroundTransparency = 1,
							Text = scope:Computed(function(use): string
								return Format.number(use(gold) or 0)
							end),
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Body,
							TextColor3 = Theme.Paper.Heading,
						}),
						scope:New("TextButton")({
							Name = "PurseToggle",
							LayoutOrder = 3,
							Size = scope:Computed(function(use): UDim2
								return UDim2.fromOffset(
									if use(touch) then TouchPad.side(use) else 28,
									if use(touch) then TouchPad.side(use) else 28
								)
							end),
							BackgroundTransparency = 1,
							Text = scope:Computed(function(use): string
								return if use(purseOpen) then "▼" else "▶"
							end),
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Body,
							TextColor3 = Theme.Paper.Label,
							[OnEvent("Activated")] = function()
								Sounds.play("click")
								purseOpen:set(not Fusion.peek(purseOpen))
							end,
						}),
					},
				}),
				right,
			},
		}),
		purse,
		-- owner 2026-11-10 (UI plan): the overflow / pockets line under the header in Small 17, never scaled text over the
		-- gold (GearLayout.backpack's hint)
		scope:New("TextLabel")({
			Name = "SlotsHint",
			AnchorPoint = Vector2.new(1, 0),
			Position = scope:Computed(function(use): UDim2
				local hint = use(rects).hint
				return UDim2.new(1, 0, 0, if hint then hint.top else 0)
			end),
			Size = UDim2.new(0.6, 0, 0, GearLayout.BACKPACK.hint),
			BackgroundTransparency = 1,
			Visible = scope:Computed(function(use): boolean
				return use(overflow) or use(pockets) == true
			end),
			Text = scope:Computed(function(use): string
				if use(overflow) then
					return Text.get(use, "backpack.overflow")
				end
				return Text.get(use, "backpack.pockets", { n = Products.POCKETS_SLOTS })
			end),
			FontFace = Theme.Fonts.Body,
			TextSize = Theme.TextSize.Small,
			TextTruncate = Enum.TextTruncate.AtEnd,
			TextColor3 = scope:Computed(function(use): Color3
				return if use(overflow) then Theme.Paper.Danger else Theme.Paper.TextMuted
			end),
			TextXAlignment = Enum.TextXAlignment.Right,
		}),
		Tabs(scope, {
			Position = scope:Computed(function(use): UDim2
				return UDim2.fromOffset(0, use(rects).tabs.top)
			end),
			Selected = filter,
			Tabs = {
				{ id = "all", label = Text.T(scope, "inventory.filter.all") },
				{ id = "equipment", label = Text.T(scope, "inventory.filter.equipment") },
				{ id = "materials", label = Text.T(scope, "inventory.filter.materials") },
				{ id = "consumables", label = Text.T(scope, "inventory.filter.consumables") },
			},
		}),
		scope:New("ScrollingFrame")({
			Name = "Pages",
			Position = scope:Computed(function(use): UDim2
				local pages = use(rects).pages
				return UDim2.fromOffset(0, if pages then pages.top else 0)
			end),
			Size = scope:Computed(function(use): UDim2
				local r = use(rects)
				local pages = r.pages
				return UDim2.new(
					0,
					GearLayout.BACKPACK.pageTab,
					1,
					-((if pages then pages.top else 0) + NOMINAL.h - (if pages then pages.bottom else 0))
				)
			end),
			Visible = scope:Computed(function(use): boolean
				return use(paged) and use(filter) == "all"
			end),
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			ScrollingDirection = Enum.ScrollingDirection.Y,
			ScrollBarThickness = 0,
			[Children] = {
				scope:New("UIListLayout")({
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, GAP),
				}),
				scope:New("UIPadding")({
					PaddingTop = UDim.new(0, 4),
					PaddingLeft = UDim.new(0, Theme.Stroke.Normal),
					PaddingRight = UDim.new(0, Theme.Stroke.Normal),
				}),
				pageTabs :: any,
			},
		}),
		scope:New("ScrollingFrame")({
			Name = "Grid",
			Position = scope:Computed(function(use): UDim2
				local grid = use(rects).grid
				return UDim2.fromOffset(grid.left, grid.top)
			end),
			Size = scope:Computed(function(use): UDim2
				local r = use(rects)
				return UDim2.new(1, -r.grid.left, 1, -(r.grid.top + NOMINAL.h - r.grid.bottom))
			end),
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			ScrollingDirection = Enum.ScrollingDirection.Y,
			ScrollBarThickness = 6,
			ScrollBarImageColor3 = Theme.Brass.Frame,
			[Children] = {
				scope:New("UIGridLayout")({
					CellSize = scope:Computed(function(use): UDim2
						local size = use(slotSize)
						return UDim2.fromOffset(size, size)
					end),
					CellPadding = UDim2.fromOffset(GAP, GAP),
					SortOrder = Enum.SortOrder.LayoutOrder,
					FillDirectionMaxCells = BackpackPages.COLUMNS,
					HorizontalAlignment = Enum.HorizontalAlignment.Center, -- the seven columns in the panel's middle
				}),
				scope:New("UIPadding")({
					PaddingTop = UDim.new(0, GRID_PAD),
					PaddingLeft = UDim.new(0, GRID_PAD),
					PaddingRight = scope:Computed(function(use): UDim
						return UDim.new(
							0,
							if use(touch) then GearLayout.BACKPACK.padRight else GearLayout.BACKPACK.pcPadRight
						)
					end),
					PaddingBottom = UDim.new(0, GRID_PAD),
				}),
				grid :: any,
			},
		}),
		actionBar,
	}
end

return BackpackPanel
