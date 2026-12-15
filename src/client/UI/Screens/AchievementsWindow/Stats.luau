--!strict
-- The pages of numbers of the statistics book (owner 2026-12-09: "pokazywać ma statystyki ogólne"): the groups of
-- Logic/StatsBook.page under stone headings like the reference's section bars, each a grid of cards. The cards fill
-- whole columns (Logic/WorldLayout.gridCells). Stats.heading is the bestiary's map heading too.
-- powroty/bestiariusz 2026-12-15 (owner accepted the audit, makieta2; "etykiety do lewej, liczby do prawej, równo, nic
-- się nie rozjeżdża"): every page opens with a band of 4 large numbers in a gold frame (StatsBook `hero`; 2 x 2 in a
-- narrow middle); a card is the label at the left of its top line, the number at the right edge of the card under it
-- (one right edge for every number of a column) and the context line at the left of its bottom line, each one line
-- that ends in "…" rather than running over. A group of zeros is one line; the duels and the players by class fold
-- (Data/Folds statsPvp / statsClasses, the account's choice) with their summary at the right of the heading; the class
-- table keeps its number columns a fixed width, right-aligned.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Context = require(script.Parent.Context)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Scale = require(script.Parent.Parent.Parent.Scale)
local Section = require(script.Parent.Parent.Parent.Components.Section)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local StatsBook = require(ReplicatedStorage.Shared.Logic.StatsBook)
local Text = require(script.Parent.Parent.Parent.Text)
local TextCase = require(ReplicatedStorage.Shared.Logic.TextCase)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Wood = require(script.Parent.Parent.Parent.Wood)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)

local Children, OnEvent, Out = Fusion.Children, Fusion.OnEvent, Fusion.Out

type Scope = Fusion.Scope<typeof(Fusion)>

local Stats = {}

local B = WorldLayout.STATS_BOOK
local CLASS_ROW = 34
-- the class table's number columns (fixed width, right-aligned: the numbers stand under each other)
local NUMBER_COLUMN = 120
local LINE = Theme.TextSize.Small + 2

export type HeadingProps = {
	Order: number,
	Title: Fusion.UsedAs<string>,
	Right: Fusion.UsedAs<string>?, -- e.g. "3/9" or a folded group's summary at the right end
	Open: Fusion.UsedAs<boolean>?, -- given with Toggle: a click folds / unfolds (the arrow shows which)
	Toggle: (() -> ())?,
}

-- A stone heading bar (a map of the bestiary, a group of numbers).
function Stats.heading(scope: Scope, props: HeadingProps): Instance
	local hovered = scope:Value(false)
	local open = props.Open
	local toggle = props.Toggle
	local foldable = open ~= nil and toggle ~= nil
	return scope:New("TextButton")({
		Name = "Heading",
		LayoutOrder = props.Order,
		Size = UDim2.new(1, 0, 0, B.heading),
		AutoButtonColor = false,
		Active = foldable,
		Text = "",
		BackgroundColor3 = scope:Computed(function(use): Color3
			return Wood.stoneFace(false, foldable and use(hovered))
		end),
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[OnEvent("Activated")] = function()
			if toggle then
				Sounds.play("click")
				toggle()
			end
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Stone.Edge,
			}),
			Wood.stoneLight(scope),
			Wood.bevel(scope),
			scope:New("UIPadding")({
				PaddingLeft = UDim.new(0, Theme.Padding.Medium),
				PaddingRight = UDim.new(0, Theme.Padding.Medium),
			}),
			if foldable
				then scope:New("TextLabel")({
					Name = "Arrow",
					Size = UDim2.new(0, 16, 1, 0),
					BackgroundTransparency = 1,
					Text = "▲",
					Rotation = scope:Computed(function(use): number
						return if use(open :: Fusion.UsedAs<boolean>) then 180 else 90
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Theme.Stone.TextMuted,
				}) :: any
				else nil,
			scope:New("TextLabel")({
				Name = "Title",
				Position = UDim2.fromOffset(if foldable then 22 else 0, 0),
				Size = UDim2.new(0.6, if foldable then -22 else 0, 1, 0),
				BackgroundTransparency = 1,
				Text = props.Title,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Stone.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			scope:New("TextLabel")({
				Name = "Right",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.new(0.4, -8, 1, 0),
				BackgroundTransparency = 1,
				Text = props.Right or "",
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Stone.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Right,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})
end

-- A grid of cells `cellWidth` wide (whole columns of the middle) and `height` tall.
function Stats.grid(
	scope: Scope,
	order: number,
	cellWidth: Fusion.UsedAs<number>,
	height: number,
	cells: { Instance },
	visible: Fusion.UsedAs<boolean>?
): Instance
	return scope:New("Frame")({
		Name = "Grid",
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		Visible = visible,
		[Children] = {
			scope:New("UIGridLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				CellPadding = UDim2.fromOffset(B.tileGap, B.tileGap),
				CellSize = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(use(cellWidth), height)
				end),
			}),
			cells :: any,
		},
	})
end

-- The middle's measured width -> the width of a cell of at least `cell` pixels (whole columns).
function Stats.cellWidth(scope: Scope, measured: Fusion.Value<Vector2>, cell: number): Fusion.Computed<number>
	return scope:Computed(function(use): number
		local width = Scale.toVirtual(use(measured)).X
		local _, w = WorldLayout.gridCells(width, cell)
		return w
	end)
end

-- A StatsBook line in the current language (its `keys` arguments translated first).
function Stats.lineText(use: Fusion.Use, line: StatsBook.Line?): string
	if not line then
		return ""
	end
	local args: { [string]: any } = table.clone(line.args or {})
	for name, key in (line.keys or {}) :: { [string]: string } do
		args[name] = Text.get(use, key)
	end
	return Text.get(use, line.key, args)
end

-- The value of a card as it shows ("41 h 12 min", "2:14", a name, "12 480", "3 / 9").
function Stats.valueText(use: Fusion.Use, card: StatsBook.Card): string
	local format = card.format
	if format == "hours" then
		local hours = card.value // 3600
		local minutes = (card.value % 3600) // 60
		return if hours > 0
			then Text.get(use, "stats.fmt.hours", { h = Format.number(hours), m = minutes })
			else Text.get(use, "stats.fmt.minutes", { m = minutes })
	elseif format == "clock" then
		if card.value <= 0 then
			return "—"
		end
		return string.format("%d:%02d", card.value // 60, card.value % 60)
	elseif format == "name" then
		return if card.name then Text.get(use, card.name) else "—"
	end
	local value = Format.number(card.value)
	return if card.max then `{value} / {Format.number(card.max)}` else value
end

-- The context line of a card ("1 in 26 kills"; "whole account" where the account shares the number).
local function subText(use: Fusion.Use, card: StatsBook.Card): string
	local sub = Stats.lineText(use, card.sub)
	if card.account then
		local account = Text.get(use, "stats.account")
		return if sub ~= "" then `{sub} · {account}` else account
	end
	return sub
end

-- One number: the label at the left of the top line, the value large at the right edge, the context line under it.
local function card(
	s: Scope,
	order: number,
	live: Fusion.Computed<StatsBook.Card?>,
	phone: boolean,
	hero: boolean
): Instance
	local valueSize = if phone then Theme.TextSize.Large else Theme.TextSize.Title
	local valueHeight = valueSize + 4
	return s:New("Frame")({
		Name = "Card",
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = if hero then 1 else 0,
		[Children] = {
			if hero then nil else s:New("UICorner")({ CornerRadius = Theme.Corner.Small }) :: any,
			if hero
				then nil
				else s:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Thickness = Theme.Stroke.Thin,
					Color = Theme.Paper.Border,
				}) :: any,
			s:New("UIPadding")({
				PaddingTop = UDim.new(0, 8),
				PaddingBottom = UDim.new(0, 8),
				PaddingLeft = UDim.new(0, B.cardPad),
				PaddingRight = UDim.new(0, B.cardPad),
			}),
			s:New("TextLabel")({
				Name = "Label",
				Size = UDim2.new(1, 0, 0, LINE),
				BackgroundTransparency = 1,
				Text = s:Computed(function(use): string
					local c = use(live)
					return if c then Text.get(use, c.key) else ""
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Label,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			s:New("TextLabel")({
				Name = "Value",
				Position = UDim2.fromOffset(0, LINE),
				Size = UDim2.new(1, 0, 0, valueHeight),
				BackgroundTransparency = 1,
				Text = s:Computed(function(use): string
					local c = use(live)
					return if c then Stats.valueText(use, c) else ""
				end),
				FontFace = Theme.Fonts.Display,
				TextSize = s:Computed(function(use): number
					local c = use(live)
					-- a name is a little smaller than a number, so a long one keeps its words
					return if c and c.format == "name" then Theme.TextSize.Large else valueSize
				end),
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Right,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			s:New("TextLabel")({
				Name = "Sub",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromScale(0, 1),
				Size = UDim2.new(1, 0, 0, LINE),
				BackgroundTransparency = 1,
				Text = s:Computed(function(use): string
					local c = use(live)
					return if c then subText(use, c) else ""
				end),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})
end

-- The band of 4 large numbers at the top of a page (a gold frame; 4 columns, 2 x 2 when the middle is narrow).
local function heroBand(
	s: Scope,
	order: number,
	page: Fusion.Computed<StatsBook.Page>,
	count: number,
	columns: Fusion.Computed<number>,
	phone: boolean
): Instance
	local height = if phone then B.heroPhone else B.hero
	local cells: { Instance } = {}
	for i = 1, count do
		local live = s:Computed(function(use): StatsBook.Card?
			return use(page).hero[i]
		end)
		local cell = card(s, i, live, phone, true)
		-- a thin rule between the columns
		s:New("Frame")({
			Name = "Rule",
			AnchorPoint = Vector2.new(1, 0.5),
			Position = UDim2.fromScale(0, 0.5),
			Size = UDim2.new(0, 1, 1, -16),
			BackgroundColor3 = Theme.Brass.Line,
			BackgroundTransparency = 0.5,
			BorderSizePixel = 0,
			Visible = s:Computed(function(use): boolean
				return (i - 1) % use(columns) ~= 0
			end),
			Parent = cell,
		})
		table.insert(cells, cell)
	end
	return s:New("Frame")({
		Name = "Hero",
		LayoutOrder = order,
		Size = s:Computed(function(use): UDim2
			local rows = math.ceil(count / use(columns))
			return UDim2.new(1, 0, 0, rows * height + 4)
		end),
		BackgroundColor3 = Theme.Paper.Sunken,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Normal,
				Color = Theme.Brass.Line,
			}),
			s:New("UIPadding")({ PaddingTop = UDim.new(0, 2), PaddingBottom = UDim.new(0, 2) }),
			s:New("UIGridLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				CellPadding = UDim2.new(),
				CellSize = s:Computed(function(use): UDim2
					return UDim2.new(1 / use(columns), 0, 0, height)
				end),
			}),
			cells :: any,
		},
	})
end

-- The players by class: a header row and one row per class (beaten by me, killed me; fixed number columns).
local function classTable(
	s: Scope,
	order: number,
	page: Fusion.Computed<StatsBook.Page>,
	visible: Fusion.UsedAs<boolean>
): Instance
	local rows: { Instance } = {}
	local function row(i: number, cells: { Fusion.UsedAs<string> }, header: boolean)
		local labels: { Instance } = {}
		for c, value in cells do
			local right = c > 1
			table.insert(
				labels,
				s:New("TextLabel")({
					Name = `Cell{c}`,
					AnchorPoint = Vector2.new(if right then 1 else 0, 0),
					Position = if c == 1
						then UDim2.new()
						elseif c == 2 then UDim2.new(1, -NUMBER_COLUMN, 0, 0)
						else UDim2.fromScale(1, 0),
					Size = if c == 1 then UDim2.new(1, -NUMBER_COLUMN * 2, 1, 0) else UDim2.new(0, NUMBER_COLUMN, 1, 0),
					BackgroundTransparency = 1,
					Text = value,
					FontFace = if header then Theme.Fonts.BodyBold else Theme.Fonts.BodyMedium,
					TextSize = if header then Theme.TextSize.Caption else Theme.TextSize.Body,
					TextColor3 = if header then Theme.Paper.Label else Theme.Paper.Text,
					TextXAlignment = if right then Enum.TextXAlignment.Right else Enum.TextXAlignment.Left,
					TextTruncate = Enum.TextTruncate.AtEnd,
				})
			)
		end
		table.insert(
			rows,
			s:New("Frame")({
				Name = `Row{i}`,
				LayoutOrder = i,
				Size = UDim2.new(1, 0, 0, if header then CLASS_ROW - 8 else CLASS_ROW),
				BackgroundColor3 = if i % 2 == 0 then Theme.Paper.Raised else Theme.Paper.Sunken,
				BackgroundTransparency = if header then 1 else 0,
				[Children] = {
					s:New("UIPadding")({
						PaddingLeft = UDim.new(0, Theme.Padding.Medium),
						PaddingRight = UDim.new(0, Theme.Padding.Medium),
					}),
					labels :: any,
				},
			})
		)
	end
	local function header(key: string): Fusion.Computed<string>
		return s:Computed(function(use): string
			return TextCase.upper(Text.get(use, key))
		end)
	end
	row(0, { header("stats.class"), header("stats.classKills"), header("stats.classDeaths") }, true)
	for i, classId in Classes.order do
		local def = Classes.get(classId)
		local function count(field: string): Fusion.Computed<string>
			return s:Computed(function(use): string
				local list: { StatsBook.ClassRow } = use(page).classes or {}
				for _, r in list do
					if r.class == classId then
						return Format.number((r :: any)[field])
					end
				end
				return "0"
			end)
		end
		row(i, {
			if def then Text.T(s, def.nameKey) else classId,
			count("kills"),
			count("deaths"),
		}, false)
	end
	return s:New("Frame")({
		Name = "Classes",
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		Visible = visible,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder }),
			rows :: any,
		},
	})
end

-- One muted line (a group of zeros).
local function emptyLine(s: Scope, order: number, visible: Fusion.UsedAs<boolean>): Instance
	return s:New("TextLabel")({
		Name = "Empty",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, LINE + 8),
		BackgroundTransparency = 1,
		Visible = visible,
		Text = Text.T(s, "stats.empty"),
		FontFace = Theme.Fonts.Body,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Paper.TextMuted,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
	})
end

-- The playtime now: the replicated value plus the time since it was last seen change (the server writes it into the
-- save without replicating every minute).
local function playtime(scope: Scope, ctx: Context.Ctx, minute: Fusion.Value<number>): Fusion.Computed<number>
	local seen = scope:Value(os.clock())
	local base = State.Value({ "character", "playtime" })
	scope:Observer(base):onChange(function()
		seen:set(os.clock())
	end)
	return scope:Computed(function(use): number
		use(ctx.tick)
		use(minute)
		local value = use(base)
		local start = use(seen)
		return (if type(value) == "number" then value else 0) + math.max(0, os.clock() - start)
	end)
end

-- The page of the chosen tab (hidden on the bestiary, which has its own view).
function Stats.page(scope: Scope, ctx: Context.Ctx, device: WorldLayout.Device): Instance
	local phone = device == "phone"
	local cardSize = if phone then B.cardPhone else B.card
	local measured = scope:Value(Vector2.zero)
	local cellWidth = Stats.cellWidth(scope, measured, cardSize.w)
	-- the clock of the playtime card (half a minute is enough)
	local minute = scope:Value(0)
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	task.spawn(function()
		while alive do
			task.wait(30)
			if alive then
				minute:set(Fusion.peek(minute) + 1)
			end
		end
	end)
	local played = playtime(scope, ctx, minute)
	local page = scope:Computed(function(use): StatsBook.Page
		use(ctx.tick)
		return StatsBook.page(
			use(ctx.tab),
			use(ctx.st),
			State.Get({ "character" }),
			{ now = os.time(), playtime = use(played) }
		)
	end)
	local heroColumns = scope:Computed(function(use): number
		local width = Scale.toVirtual(use(measured)).X - B.scroll
		return if width >= 4 * B.heroCell then 4 else 2
	end)
	-- the shape (rebuilt with the tab): the groups and whether each is empty
	local shape = scope:Computed(function(use): string
		local parts = { use(ctx.tab) }
		for _, group in use(page).groups do
			table.insert(parts, `{group.key}:{if group.empty then 1 else 0}`)
		end
		return table.concat(parts, ",")
	end)
	local content = scope:Computed(function(use, s: Scope): { Instance }
		use(shape)
		local out: { Instance } = {}
		local first = Fusion.peek(page)
		if #first.hero > 0 then
			table.insert(out, heroBand(s, 0, page, #first.hero, heroColumns, phone))
		end
		local order = 0
		for gi, group in first.groups do
			local open: Fusion.UsedAs<boolean> = true
			local toggle: (() -> ())? = nil
			if group.fold then
				local state, setOpen = Section.state(s, group.fold)
				open = state
				toggle = function()
					setOpen(not Fusion.peek(state))
				end
			end
			local summary = group.summary
			order += 1
			table.insert(
				out,
				Stats.heading(s, {
					Order = order,
					Title = Text.T(s, group.key),
					Right = if summary
						then s:Computed(function(use2): string
							local g = use2(page).groups[gi]
							return Stats.lineText(use2, if g then g.summary else summary)
						end)
						else nil,
					Open = if toggle then open else nil,
					Toggle = toggle,
				})
			)
			order += 1
			if group.empty then
				table.insert(out, emptyLine(s, order, open))
			else
				local cards: { Instance } = {}
				for ci in group.cards do
					local live = s:Computed(function(use2): StatsBook.Card?
						local g = use2(page).groups[gi]
						return if g then g.cards[ci] else nil
					end)
					table.insert(cards, card(s, ci, live, phone, false))
				end
				table.insert(out, Stats.grid(s, order, cellWidth, cardSize.h, cards, open))
			end
		end
		if first.classes then
			local state, setOpen = Section.state(s, StatsBook.FOLD_CLASSES)
			order += 1
			table.insert(
				out,
				Stats.heading(s, {
					Order = order,
					Title = Text.T(s, "stats.group.classes"),
					Right = s:Computed(function(use2): string
						return Stats.lineText(use2, use2(page).classesSummary)
					end),
					Open = state,
					Toggle = function()
						setOpen(not Fusion.peek(state))
					end,
				})
			)
			order += 1
			table.insert(out, classTable(s, order, page, state))
		end
		return out
	end)
	return scope:New("ScrollingFrame")({
		Name = "Stats",
		Size = UDim2.fromScale(1, 1),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Paper.Label,
		Visible = scope:Computed(function(use): boolean
			return use(ctx.tab) ~= StatsBook.BESTIARY
		end),
		[Out("AbsoluteSize")] = measured,
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, B.gap) }),
			-- the cards' and tiles' edges stay inside the scrolling frame (it clips what stands past its sides)
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, Theme.Stroke.Normal),
				PaddingBottom = UDim.new(0, Theme.Stroke.Normal),
				PaddingLeft = UDim.new(0, Theme.Stroke.Normal),
				PaddingRight = UDim.new(0, B.scroll - 6),
			}),
			content :: any,
		},
	})
end

return Stats
