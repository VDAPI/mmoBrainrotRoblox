--!strict
-- Auction window, "Browse" tab: a chip strip over the results (filters, "Dla mnie", the categories), the results
-- (icon, name in rarity colour, the main value and its change, level, time left, seller; the price, per piece for a
-- stack; "Buy" with a confirmation) and paging. Clicking a row loads the full item (bonuses) for its tooltip.
-- Owner 2026-11-10 (UI plan L10): "Szukaj" stays in sight, in the window's Footer with the pager (UI package D);
-- review 2026-11-11: the pager's line wraps (two lines of Small 17 in the row).
-- Auction v2 (2026-12-15, audit R01):
--   P1  the window opens with results ("Dla mnie": the character's class, up to its level, Market.Auction.forMeLevels
--       levels back); a row says whether the item is worth a look: the main value with ▲ / ▼ against the worn item
--       (Logic/AuctionRow), the level, a red frame for another class or a too high level.
--   P4  the 250-px filter column is gone (on a 667-px phone it left the names ~45 px): "Filtry ▼" opens the filters
--       above the results (rarity as coloured dots, class, level, name, order), armour and jewellery get slot chips;
--       every target is 44 px and every change searches at once (typed fields after a short pause).
--   P5  stacks show the price per piece and sort by it (server); materials and consumables sell in parts (the quantity
--       in the confirmation).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Auction = require(ReplicatedStorage.Shared.Logic.Auction)
local AuctionRow = require(ReplicatedStorage.Shared.Logic.AuctionRow)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Chevron = require(script.Parent.Parent.Parent.Components.Chevron)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GearLayout = require(ReplicatedStorage.Shared.Logic.GearLayout)
local ItemScore = require(ReplicatedStorage.Shared.Logic.ItemScore)
local ItemSlot = require(script.Parent.Parent.Parent.Components.ItemSlot)
local ItemText = require(script.Parent.Parent.Parent.ItemText)
local LeadIcon = require(script.Parent.Parent.Parent.Components.LeadIcon)
local Market = require(ReplicatedStorage.Shared.Data.Market)
local Net = require(ReplicatedStorage.Shared.Net)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local TextInput = require(script.Parent.Parent.Parent.Components.TextInput)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Parent.Components.Toast)
local ViewSize = require(script.Parent.Parent.Parent.ViewSize)
local Wood = require(script.Parent.Parent.Parent.Wood)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type Use = Fusion.Use

-- the view's size on PC (1080 x 700: under the window's tabs, above its footer) until it is measured
local AREA_PC = { w = 1036, h = 494 }
local TOUCH = GearLayout.TOUCH
local BAR_FADE = 56 -- the fade over the cut end of the top strip
local BAR_PAD = 8 -- the top strip's chips: narrower, so every category shows on PC
local ROW = 64
local PRICE_W = 130 -- the price column (the whole price over the price per piece)
local BUY_W = 100
local TYPE_PAUSE = 0.7 -- seconds after the last key in a typed filter before it searches

-- the Locale key of a slot group's name ("ring" -> the ring slot's name)
local function slotKey(slot: string): string
	return if slot == "ring" then "slot.ring1" else `slot.{slot}`
end

local function escape(text: string): string
	return (string.gsub(string.gsub(string.gsub(text, "&", "&amp;"), "<", "&lt;"), ">", "&gt;"))
end

local function colored(text: string, color: Color3): string
	return `<font color="#{color:ToHex()}">{text}</font>`
end

-- 61.7 -> "61,7" (the language's decimal mark) under 100, whole numbers above
local function unitText(use: Use, unit: number): string
	if unit >= 100 or unit == math.floor(unit) then
		return Format.number(unit)
	end
	return (string.gsub(string.format("%.1f", unit), "%.", Text.get(use, "format.decimal")))
end

local function Browse(scope: Scope, showModal: (spec: any) -> ()): { View: Instance, Footer: Fusion.Child }
	local category = scope:Value(nil :: string?)
	local slot = scope:Value(nil :: string?)
	local class = scope:Value(nil :: string?)
	local rarity = scope:Value(nil :: number?)
	local minLevel = scope:Value("")
	local maxLevel = scope:Value("")
	local nameText = scope:Value("")
	local descending = scope:Value(false)
	local forMe = scope:Value(true)
	local filtersOpen = scope:Value(false)
	local page = scope:Value(1)
	local result = scope:Value(nil :: any)
	local loading = scope:Value(false)
	local fullItems = scope:Value({} :: { [string]: any })
	local pending: number? = nil -- a page asked for while a search was running
	local alive = true -- the tab's scope still stands (a typed filter's pause may end after the tab closed)
	table.insert(scope, function()
		alive = false
	end)

	-- the filter as the server reads it; "Dla mnie" narrows the class and the levels to the character
	local function filter(): { [string]: any }
		local f: { [string]: any } = {
			category = Fusion.peek(category),
			slot = Fusion.peek(slot),
			class = Fusion.peek(class),
			rarity = Fusion.peek(rarity),
			minLevel = tonumber(Fusion.peek(minLevel)),
			maxLevel = tonumber(Fusion.peek(maxLevel)),
			text = Fusion.peek(nameText),
		}
		if Fusion.peek(forMe) then
			local level = State.Get({ "character", "level" }) or 1
			f.class = f.class or State.Get({ "character", "class" })
			f.maxLevel = math.min(f.maxLevel or level, level)
			f.minLevel = math.max(f.minLevel or 1, level - Market.Auction.forMeLevels + 1)
		end
		return f
	end

	local function run(targetPage: number)
		if not alive then
			return
		end
		if Fusion.peek(loading) then
			pending = targetPage
			return
		end
		loading:set(true)
		task.spawn(function()
			local ok, data = Net.Invoke("AuctionSearch", filter(), targetPage, Fusion.peek(descending))
			if not alive then
				return
			end
			loading:set(false)
			if ok then
				result:set(data)
				page:set(data.page)
			else
				Sounds.play("error")
				Toast.push(Text.now(data or "error.internal"), "error")
			end
			local again = pending
			pending = nil
			if again then
				run(again)
			end
		end)
	end

	-- typed fields search after a short pause (every key would be a request)
	local typed = 0
	local function later()
		typed += 1
		local mine = typed
		task.delay(TYPE_PAUSE, function()
			if mine == typed then
				run(1)
			end
		end)
	end
	for _, field in { minLevel, maxLevel, nameText } do
		scope:Observer(field):onChange(later)
	end

	local function loadDetails(id: string)
		if Fusion.peek(fullItems)[id] then
			return
		end
		task.spawn(function()
			local ok, item = Net.Invoke("AuctionDetails", id)
			if ok and type(item) == "table" then
				local copy = table.clone(Fusion.peek(fullItems))
				copy[id] = item
				fullItems:set(copy)
			end
		end)
	end

	local function bought(name: string, ok: boolean, err: string?): (boolean, string?)
		run(Fusion.peek(page))
		if not ok then
			return false, Text.now(err or "error.internal")
		end
		Sounds.play("buy")
		Toast.push(Text.now(err or "auction.bought", { item = name }), "success")
		return true, nil
	end

	local function confirmBuy(entry: any)
		local name = ItemText.name(entry.item.id, entry.item.up, entry.item.el)
		local n = entry.item.n or 1
		if not entry.part then
			showModal({
				Title = Text.now("auction.buy.title"),
				Message = Text.now("auction.buy.confirm", {
					item = if n > 1 then `{name} x{n}` else name,
					price = Format.number(entry.price),
				}),
				ConfirmText = Text.now("auction.buy"),
				CancelText = Text.now("common.cancel"),
				OnConfirm = function(): (boolean, string?)
					local ok, err = Net.Invoke("AuctionBuy", entry.id, entry.price)
					return bought(name, ok, err)
				end,
			})
			return
		end
		-- P5: part of the stack (the whole stack when the quantity is all of it)
		local qty = scope:Value(n)
		local function parse(text: string): number?
			local q = tonumber(text)
			return if q and q == math.floor(q) and q >= 1 and q <= n then q else nil
		end
		showModal({
			Title = Text.now("auction.buy.title"),
			Message = scope:Computed(function(use): string
				local q = use(qty)
				if q >= n then
					return Text.get(use, "auction.buy.confirm", {
						item = `{name} ×{n}`,
						price = Format.number(entry.price),
					})
				end
				return Text.get(use, "auction.buy.part", {
					n = q,
					max = n,
					price = Format.number(Auction.partPrice(entry.price, n, q)),
				})
			end),
			Input = {
				Initial = tostring(n),
				MaxLength = 5,
				Placeholder = Text.now("auction.buy.qty", { max = n }),
				OnChange = function(text: string)
					local q = parse(text)
					if q then
						qty:set(q)
					end
				end,
			},
			ConfirmText = Text.now("auction.buy"),
			CancelText = Text.now("common.cancel"),
			OnConfirm = function(text: string): (boolean, string?)
				local q = parse(text)
				if not q then
					return false, Text.now("auction.buy.qty", { max = n })
				end
				local ok, err
				if q >= n then
					ok, err = Net.Invoke("AuctionBuy", entry.id, entry.price)
				else
					ok, err = Net.Invoke("AuctionBuy", entry.id, entry.price, q, n)
				end
				return bought(name, ok, err)
			end,
		})
	end

	-- Chips ---------------------------------------------------------------------------------------
	-- A chip as wide as its label, touch high, in the tabs' look (amber stays for "Szukaj" alone).
	local function chip(
		s: Scope,
		order: number,
		label: Fusion.UsedAs<string>,
		selected: (use: Use) -> boolean,
		onClick: () -> (),
		pad: number? -- both sides together
	): Instance
		local size = s:Computed(function(use): UDim2
			local width = TextMeasure.width(use, use(label), Theme.Fonts.BodyBold, Theme.TextSize.Small)
			return UDim2.fromOffset(math.max(TOUCH, width + (pad or 32)), TOUCH)
		end)
		local on = s:Computed(selected)
		return s:New("TextButton")({
			Name = "Chip",
			LayoutOrder = order,
			Size = size,
			AutoButtonColor = true,
			BackgroundColor3 = s:Computed(function(use): Color3
				return if use(on) then Wood.Tokens.Raised else Wood.stoneFace(false, false)
			end),
			Text = label,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Small,
			TextColor3 = s:Computed(function(use): Color3
				return if use(on) then Wood.Tokens.Heading else Theme.Stone.TextMuted
			end),
			[Fusion.OnEvent("Activated")] = function()
				Sounds.play("click")
				onClick()
			end,
			[Children] = {
				s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				s:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Thickness = Theme.Stroke.Thin,
					Color = Theme.Stone.Edge,
				}),
				s:New("Frame")({
					Name = "Mark",
					Size = UDim2.new(1, 0, 0, 3),
					BackgroundColor3 = Wood.Tokens.Amber,
					BorderSizePixel = 0,
					Visible = on,
					[Children] = s:New("UICorner")({ CornerRadius = UDim.new(0, 2) }),
				}),
			},
		})
	end

	-- A row of chips scrolling sideways when it does not fit.
	local function strip(s: Scope, order: number, children: any, props: { [any]: any }?, gap: number?): Instance
		local frame: { [any]: any } = {
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, TOUCH + 6),
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.X,
			ScrollingDirection = Enum.ScrollingDirection.X,
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			ScrollBarThickness = 4,
			ScrollBarImageColor3 = Theme.Brass.Frame,
			[Children] = {
				s:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					VerticalAlignment = Enum.VerticalAlignment.Center,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, gap or 6),
				}),
				s:New("UIPadding")({ PaddingLeft = UDim.new(0, Theme.Stroke.Room) }),
				children,
			},
		}
		if props then
			for k, v in props do
				frame[k] = v
			end
		end
		return s:New("ScrollingFrame")(frame :: any)
	end

	-- a small label in front of a row of chips
	local function rowLabel(s: Scope, key: string): Instance
		return s:New("TextLabel")({
			LayoutOrder = 0,
			Size = s:Computed(function(use): UDim2
				local text = Text.get(use, key)
				local width = TextMeasure.width(use, text, Theme.Fonts.BodyMedium, Theme.TextSize.Small)
				return UDim2.fromOffset(width + 4, TOUCH)
			end),
			BackgroundTransparency = 1,
			Text = Text.T(s, key),
			FontFace = Theme.Fonts.BodyMedium,
			TextSize = Theme.TextSize.Small,
			TextColor3 = Theme.Paper.TextMuted,
		})
	end

	local function changed()
		run(1)
	end

	-- the top strip: "Filtry ▼" ("Filtry ▲" while open), "Dla mnie", the categories
	local filtersLabel = scope:Computed(function(use): string
		return Text.get(use, if use(filtersOpen) then "auction.filters.open" else "auction.filters")
	end)
	local barChips: { Instance } = {
		chip(scope, 1, filtersLabel, function(use)
			return use(filtersOpen)
		end, function()
			filtersOpen:set(not Fusion.peek(filtersOpen))
		end, BAR_PAD),
		-- a quiet box of its own before the categories, never a second amber chip among them
		chip(
			scope,
			2,
			scope:Computed(function(use): string
				return `{if use(forMe) then "▣" else "□"} {Text.get(use, "auction.forMe")}`
			end),
			function()
				return false
			end,
			function()
				forMe:set(not Fusion.peek(forMe))
				changed()
			end,
			BAR_PAD
		),
		scope:New("Frame")({
			Name = "Divider",
			LayoutOrder = 3,
			Size = UDim2.fromOffset(2, TOUCH - 14),
			BackgroundColor3 = Theme.Paper.Rule,
			BorderSizePixel = 0,
		}),
	}
	local allCategories: { { id: string?, nameKey: string } } = { { id = nil, nameKey = "auction.category.all" } }
	for _, c in Market.categories do
		table.insert(allCategories, { id = c.id, nameKey = c.nameKey })
	end
	for i, c in allCategories do
		table.insert(
			barChips,
			chip(scope, 3 + i, Text.T(scope, c.nameKey), function(use)
				return use(category) == c.id
			end, function()
				category:set(c.id)
				slot:set(nil)
				changed()
			end, BAR_PAD)
		)
	end

	-- the slot chips of armour and jewellery (helmet / armour / gloves / boots, ring / necklace / talisman)
	local slotStrip = scope:Computed(function(use, s: Scope): any
		local c = use(category)
		local entry = if c then Market.getCategory(c) else nil
		if not entry or not entry.slots or #entry.slots < 2 then
			return nil
		end
		local chips: { Instance } = {
			chip(s, 1, Text.T(s, "auction.filter.anyShort"), function(use2)
				return use2(slot) == nil
			end, function()
				slot:set(nil)
				changed()
			end),
		}
		for i, id in entry.slots do
			table.insert(
				chips,
				chip(s, i + 1, Text.T(s, slotKey(id)), function(use2)
					return use2(slot) == id
				end, function()
					slot:set(id)
					changed()
				end)
			)
		end
		return strip(s, 1, chips)
	end)

	-- rarity as coloured dots ("Dowolna" first)
	local function dot(s: Scope, order: number, id: number): Instance
		return s:New("TextButton")({
			LayoutOrder = order,
			Size = UDim2.fromOffset(TOUCH, TOUCH),
			AutoButtonColor = false,
			Text = "",
			BackgroundColor3 = Theme.Paper.Raised,
			BackgroundTransparency = 0.2,
			[Fusion.OnEvent("Activated")] = function()
				rarity:set(if Fusion.peek(rarity) == id then nil else id)
				changed()
			end,
			[Children] = {
				s:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
				s:New("UIStroke")({
					Thickness = 3,
					Color = Theme.Paper.Heading,
					Transparency = s:Computed(function(use): number
						return if use(rarity) == id then 0 else 1
					end),
				}),
				s:New("Frame")({
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 0.5),
					Size = UDim2.fromOffset(22, 22),
					BackgroundColor3 = ItemText.rarityColor(id),
					[Children] = s:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
				}),
			},
		})
	end
	local rarityChips: { Instance } = {
		rowLabel(scope, "auction.filter.rarity"),
		chip(scope, 1, Text.T(scope, "auction.filter.anyShort"), function(use)
			return use(rarity) == nil
		end, function()
			rarity:set(nil)
			changed()
		end),
	}
	for id in Rarities.list do
		table.insert(rarityChips, dot(scope, id + 1, id))
	end

	local classChips: { Instance } = {
		rowLabel(scope, "auction.filter.class"),
		chip(scope, 1, Text.T(scope, "auction.filter.anyShort"), function(use)
			return use(class) == nil
		end, function()
			class:set(nil)
			changed()
		end),
	}
	for i, id in Classes.order do
		local def = Classes.get(id)
		table.insert(
			classChips,
			chip(scope, i + 1, if def then Text.T(scope, def.nameKey) else id, function(use)
				return use(class) == id
			end, function()
				class:set(if Fusion.peek(class) == id then nil else id)
				changed()
			end)
		)
	end

	local sortLabel = scope:Computed(function(use): string
		return Text.get(use, if use(descending) then "auction.sort.desc" else "auction.sort.asc")
	end)
	local fieldsRow = scope:New("Frame")({
		LayoutOrder = 4,
		Size = UDim2.new(1, 0, 0, 52),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 6),
			}),
			scope:New("UIPadding")({ PaddingLeft = UDim.new(0, Theme.Stroke.Room) }),
			TextInput(scope, {
				LayoutOrder = 1,
				Size = UDim2.fromOffset(96, 46),
				Text = minLevel,
				MaxLength = 3,
				Placeholder = Text.T(scope, "auction.filter.minLevel"),
			}),
			TextInput(scope, {
				LayoutOrder = 2,
				Size = UDim2.fromOffset(96, 46),
				Text = maxLevel,
				MaxLength = 3,
				Placeholder = Text.T(scope, "auction.filter.maxLevel"),
			}),
			scope:New("Frame")({
				LayoutOrder = 3,
				Size = UDim2.fromOffset(160, 46),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Fill }),
					TextInput(scope, {
						Size = UDim2.new(1, 0, 0, 46),
						Text = nameText,
						MaxLength = 40,
						Placeholder = Text.T(scope, "auction.filter.name"),
						OnSubmit = function()
							typed += 1
							run(1)
						end,
					}),
				},
			}),
			chip(scope, 4, sortLabel, function()
				return false
			end, function()
				descending:set(not Fusion.peek(descending))
				changed()
			end),
		},
	})

	local filterPanel = scope:New("Frame")({
		LayoutOrder = 0,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return use(filtersOpen) or use(slotStrip) ~= nil
		end),
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
			slotStrip :: any,
			scope:New("Frame")({
				LayoutOrder = 2,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				Visible = filtersOpen,
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
					strip(scope, 2, rarityChips),
					strip(scope, 3, classChips),
					fieldsRow,
				},
			}),
		},
	})

	-- Layout ------------------------------------------------------------------------------------------
	local view = ViewSize.new(scope)
	local layout = scope:Computed(function(use): GearLayout.AuctionBrowse
		return GearLayout.auctionBrowse(use(view.size) or AREA_PC)
	end)
	local function place(pick: (GearLayout.AuctionBrowse) -> GearLayout.Rect): (any, any)
		return scope:Computed(function(use): UDim2
			local r = pick(use(layout))
			return UDim2.fromOffset(r.left, r.top)
		end),
			scope:Computed(function(use): UDim2
				local r = pick(use(layout))
				return UDim2.fromOffset(r.right - r.left, r.bottom - r.top)
			end)
	end
	local barAt, barSize = place(function(l)
		return l.bar
	end)
	local searchAt, searchSize = place(function(l)
		return l.search
	end)
	local resultsAt, resultsSize = place(function(l)
		return l.results
	end)
	local pagerAt, pagerSize = place(function(l)
		return l.pager
	end)

	local bar = strip(scope, 1, barChips, { Position = barAt, Size = barSize }, 4) :: ScrollingFrame
	-- a phone cuts the row: a fade with an arrow at its right end while there is more
	local moreChips = scope:Value(false)
	local function readBar()
		moreChips:set(bar.AbsoluteCanvasSize.X - bar.AbsoluteWindowSize.X - bar.CanvasPosition.X > 6)
	end
	for _, name in { "AbsoluteCanvasSize", "AbsoluteWindowSize", "CanvasPosition" } do
		table.insert(scope, bar:GetPropertyChangedSignal(name):Connect(readBar))
	end
	local barFade = scope:New("Frame")({
		Name = "BarFade",
		AnchorPoint = Vector2.new(1, 0),
		Position = scope:Computed(function(use): UDim2
			local r = use(layout).bar
			return UDim2.fromOffset(r.right, r.top)
		end),
		Size = UDim2.fromOffset(BAR_FADE, GearLayout.BROWSE.bar),
		BackgroundColor3 = Theme.Paper.Surface,
		BorderSizePixel = 0,
		Visible = moreChips,
		ZIndex = 4,
		[Children] = {
			scope:New("UIGradient")({
				Transparency = NumberSequence.new({
					NumberSequenceKeypoint.new(0, 1),
					NumberSequenceKeypoint.new(0.5, 0),
					NumberSequenceKeypoint.new(1, 0),
				}),
			}),
			Chevron(scope, {
				Name = "More",
				Open = false,
				Size = 20,
				Color = Theme.Accent.Top,
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, -2, 0.5, 0),
			}),
		},
	})

	-- pinned at the right end of the filter row
	local search = Button(scope, {
		Position = searchAt,
		Size = searchSize,
		Variant = "primary",
		Text = Text.T(scope, "auction.search"),
		Disabled = loading,
		OnClick = function()
			run(1)
		end,
	})

	-- Results ------------------------------------------------------------------------------------
	-- whether the player chose any filter ("Dla mnie" is on from the start, so it is not one)
	local function filtered(use: Use): boolean
		return use(category) ~= nil
			or use(slot) ~= nil
			or use(class) ~= nil
			or use(rarity) ~= nil
			or use(minLevel) ~= ""
			or use(maxLevel) ~= ""
			or use(nameText) ~= ""
	end
	-- one page: no arrows
	local paged = scope:Computed(function(use): boolean
		local data = use(result)
		return type(data) == "table" and data.pages > 1
	end)
	local rows = scope:Computed(function(use, s: Scope): { Instance }
		local data = use(result)
		local list = {}
		if type(data) ~= "table" then
			return list
		end
		if #data.results == 0 then
			table.insert(
				list,
				s:New("TextLabel")({
					LayoutOrder = 1,
					Size = UDim2.new(1, 0, 0, 60),
					BackgroundTransparency = 1,
					Text = Text.get(use, if filtered(use) then "auction.noResults" else "auction.none"),
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.TextMuted,
				})
			)
		end
		local now = Workspace:GetServerTimeNow()
		local character = State.Get({ "character" })
		local level = State.Get({ "character", "level" }) or 1
		local classId = State.Get({ "character", "class" }) or ""
		local equipment = State.Get({ "character", "equipment" })
		local context = ItemScore.contextFor(character)
		for i, entry in data.results do
			local item = s:Computed(function(use2): any
				return use2(fullItems)[entry.id] or entry.item
			end)
			local name = ItemText.get(use, entry.item.id, entry.item.up, entry.item.el)
			local n = entry.item.n or 1
			local wrongClass = not AuctionRow.fits(entry.classes, 1, classId, 1)
			local fits = AuctionRow.fits(entry.classes, entry.level, classId, level)
			-- the second line: main value and its change, level, other class, time left, seller
			local parts: { string } = {}
			local main = AuctionRow.mainValue(entry.item)
			if main then
				local text = Text.get(use, `auction.row.{main.kind}`, { v = Format.number(main.value) })
				local change = if type(equipment) == "table"
					then AuctionRow.change(entry.item, equipment, context)
					else nil
				if change and change > 0 then
					text ..= " " .. colored(`▲ +{Format.number(change)}`, Theme.Paper.Success)
				elseif change and change < 0 then
					text ..= " " .. colored(`▼ −{Format.number(-change)}`, Theme.Paper.Danger)
				end
				table.insert(parts, text)
			end
			local levelText = Text.get(use, "auction.filter.level") .. ` {entry.level}`
			table.insert(parts, if entry.level > level then colored(levelText, Theme.Paper.Danger) else levelText)
			if wrongClass then
				table.insert(parts, colored(Text.get(use, "auction.row.otherClass"), Theme.Paper.Danger))
			end
			table.insert(parts, Format.time(entry.expiresAt - now))
			table.insert(parts, escape(tostring(entry.seller)))
			table.insert(
				list,
				s:New("TextButton")({
					LayoutOrder = i,
					Size = UDim2.new(1, 0, 0, ROW),
					AutoButtonColor = false,
					Text = "",
					BackgroundColor3 = Theme.Paper.Raised,
					BackgroundTransparency = 0.3,
					[Fusion.OnEvent("Activated")] = function()
						loadDetails(entry.id)
					end,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						-- P1: a red frame when the character cannot use it (class or level)
						s:New("UIStroke")({
							ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
							Thickness = 2,
							Color = Theme.Paper.Danger,
							Enabled = not fits,
						}),
						ItemSlot(s, {
							SlotId = `view:auc:{entry.id}`,
							Item = item,
							Size = 52,
							Position = UDim2.fromOffset(6, 6),
						}),
						s:New("TextLabel")({
							Position = UDim2.fromOffset(68, 6),
							Size = UDim2.new(1, -(68 + PRICE_W + BUY_W + 24), 0, 26),
							BackgroundTransparency = 1,
							Text = if n > 1 then `{name} x{n}` else name,
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Body,
							TextColor3 = ItemText.rarityName(entry.item.rarity, "paper"),
							TextXAlignment = Enum.TextXAlignment.Left,
							TextTruncate = Enum.TextTruncate.AtEnd,
						}),
						s:New("TextLabel")({
							Position = UDim2.fromOffset(68, 34),
							Size = UDim2.new(1, -(68 + PRICE_W + BUY_W + 24), 0, 22),
							BackgroundTransparency = 1,
							RichText = true,
							Text = table.concat(parts, "  ·  "),
							FontFace = Theme.Fonts.Body,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.TextMuted,
							TextXAlignment = Enum.TextXAlignment.Left,
							TextTruncate = Enum.TextTruncate.AtEnd,
						}),
						LeadIcon(
							s,
							s:New("TextLabel")({
								AnchorPoint = Vector2.new(1, 0),
								Position = UDim2.new(1, -(BUY_W + 16), 0, if n > 1 then 6 else 17),
								Size = UDim2.fromOffset(PRICE_W, 28),
								BackgroundTransparency = 1,
								Text = Format.number(entry.price),
								FontFace = Theme.Fonts.BodyBold,
								TextSize = Theme.TextSize.Body,
								TextColor3 = Theme.Paper.Heading,
								TextXAlignment = Enum.TextXAlignment.Right,
							}),
							{ Currency = "gold" }
						),
						-- P5: the price of one piece under the price of the stack
						if n > 1
							then s:New("TextLabel")({
								AnchorPoint = Vector2.new(1, 0),
								Position = UDim2.new(1, -(BUY_W + 16), 0, 34),
								Size = UDim2.fromOffset(PRICE_W, 22),
								BackgroundTransparency = 1,
								Text = Text.get(use, "auction.unit", {
									price = unitText(use, Auction.unitPrice(entry.price, n)),
								}),
								FontFace = Theme.Fonts.BodyMedium,
								TextSize = Theme.TextSize.Small,
								TextColor3 = Theme.Paper.Link,
								TextXAlignment = Enum.TextXAlignment.Right,
							})
							else nil :: any,
						Button(s, {
							AnchorPoint = Vector2.new(1, 0.5),
							Position = UDim2.new(1, -8, 0.5, 0),
							Size = UDim2.fromOffset(BUY_W, TOUCH),
							Variant = "primary",
							TextSize = Theme.TextSize.Small,
							Text = Text.T(s, if entry.own then "auction.own" else "auction.buy"),
							Disabled = entry.own,
							OnClick = function()
								confirmBuy(entry)
							end,
						}),
					},
				})
			)
		end
		return list
	end)

	local root = scope:New("Frame")({
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			view.ruler,
			bar,
			barFade,
			search,
			scope:New("ScrollingFrame")({
				Position = resultsAt,
				Size = resultsSize,
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				ScrollBarThickness = 6,
				ScrollBarImageColor3 = Theme.Brass.Frame,
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 5) }),
					scope:New("UIPadding")({
						PaddingRight = UDim.new(0, 8),
						PaddingLeft = UDim.new(0, Theme.Stroke.Room),
						PaddingTop = UDim.new(0, Theme.Stroke.Room),
					}),
					filterPanel,
					rows :: any,
				},
			}),
		},
	})
	view.watch(root)
	-- P1: the window opens with results ("Dla mnie")
	task.defer(run, 1)
	return {
		View = root,
		-- the pager across the footer
		Footer = scope:New("Frame")({
			Name = "BrowseFooter",
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("Frame")({
					Name = "Pager",
					Position = pagerAt,
					Size = pagerSize,
					BackgroundTransparency = 1,
					[Children] = {
						-- the page buttons are as tall as the footer row (GearLayout.auctionBrowse's pager)
						Button(scope, {
							Size = UDim2.new(0, GearLayout.BROWSE.pageButton, 1, 0),
							Text = "◀",
							Visible = paged,
							Disabled = scope:Computed(function(use): boolean
								return use(page) <= 1
							end),
							OnClick = function()
								run(math.max(1, Fusion.peek(page) - 1))
							end,
						}),
						scope:New("TextLabel")({
							AnchorPoint = Vector2.new(0.5, 0),
							Position = UDim2.fromScale(0.5, 0),
							Size = UDim2.new(1, -2 * (GearLayout.BROWSE.pageButton + 10), 1, 0),
							BackgroundTransparency = 1,
							TextWrapped = true,
							Text = scope:Computed(function(use): string
								local data = use(result)
								if use(loading) then
									return Text.get(use, "auction.loading")
								end
								if type(data) ~= "table" then
									return Text.get(use, "auction.hint")
								end
								-- P2: a map held more offers than one read takes: "N+"
								return Text.get(
									use,
									if data.capped then "auction.page.more" else "auction.page",
									{ page = data.page, pages = data.pages, total = data.total }
								)
							end),
							FontFace = Theme.Fonts.BodyMedium,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.TextMuted,
						}),
						Button(scope, {
							AnchorPoint = Vector2.new(1, 0),
							Position = UDim2.fromScale(1, 0),
							Size = UDim2.new(0, GearLayout.BROWSE.pageButton, 1, 0),
							Text = "▶",
							Visible = paged,
							Disabled = scope:Computed(function(use): boolean
								local data = use(result)
								return type(data) ~= "table" or use(page) >= data.pages
							end),
							OnClick = function()
								local data = Fusion.peek(result)
								local pages = if type(data) == "table" then data.pages else 1
								run(math.min(pages, Fusion.peek(page) + 1))
							end,
						}),
					},
				}),
			},
		}),
	}
end

return Browse
