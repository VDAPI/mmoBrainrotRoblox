--!strict
-- The pages of numbers of the statistics book (owner 2026-12-09: "pokazywać ma statystyki ogólne"): the groups of
-- Logic/StatsBook.page under stone headings like the reference's section bars, each a grid of cards (the label, the
-- number large, "/ N" where there is a whole to count against, "whole account" under a number the account shares);
-- the combat page ends with the players by class (beaten by me, killed me). The cards fill whole columns
-- (Logic/WorldLayout.gridCells). Stats.heading is the bestiary's map heading too.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Context = require(script.Parent.Context)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Scale = require(script.Parent.Parent.Parent.Scale)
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
-- the class table's columns: the class, beaten by me, killed me
local COLUMN_X = { 0, 0.5, 0.75 }
local COLUMN_W = { 0.5, 0.25, 0.25 }

export type HeadingProps = {
	Order: number,
	Title: Fusion.UsedAs<string>,
	Right: Fusion.UsedAs<string>?, -- e.g. "3/9" at the right end
	Open: Fusion.Value<boolean>?, -- given: a click folds / unfolds (the arrow shows which)
}

-- A stone heading bar (a map of the bestiary, a group of numbers).
function Stats.heading(scope: Scope, props: HeadingProps): Instance
	local hovered = scope:Value(false)
	local open = props.Open
	return scope:New("TextButton")({
		Name = "Heading",
		LayoutOrder = props.Order,
		Size = UDim2.new(1, 0, 0, B.heading),
		AutoButtonColor = false,
		Active = open ~= nil,
		Text = "",
		BackgroundColor3 = scope:Computed(function(use): Color3
			return Wood.stoneFace(false, open ~= nil and use(hovered))
		end),
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[OnEvent("Activated")] = function()
			if open then
				Sounds.play("click")
				open:set(not Fusion.peek(open))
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
			scope:New("TextLabel")({
				Name = "Title",
				Size = UDim2.new(1, -(if open then 96 else 72), 1, 0),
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
				Position = UDim2.new(1, if open then -24 else 0, 0, 0),
				Size = UDim2.new(0, 70, 1, 0),
				BackgroundTransparency = 1,
				Text = props.Right or "",
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Stone.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Right,
			}),
			if open
				then scope:New("TextLabel")({
					Name = "Arrow",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.fromScale(1, 0),
					Size = UDim2.new(0, 18, 1, 0),
					BackgroundTransparency = 1,
					Text = scope:Computed(function(use): string
						return if use(open) then "˄" else "˅"
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Stone.Text,
				}) :: any
				else nil,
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

local function numberText(card: StatsBook.Card): string
	local value = Format.number(card.value)
	return if card.max then `{value} / {Format.number(card.max)}` else value
end

-- One number: the label on top, the value large, "whole account" under it where the account shares it.
local function card(s: Scope, order: number, live: Fusion.Computed<StatsBook.Card?>, phone: boolean): Instance
	return s:New("Frame")({
		Name = "Card",
		LayoutOrder = order,
		BackgroundColor3 = Theme.Paper.Raised,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Paper.Border,
			}),
			s:New("UIPadding")({
				PaddingTop = UDim.new(0, 6),
				PaddingBottom = UDim.new(0, 6),
				PaddingLeft = UDim.new(0, B.cardPad),
				PaddingRight = UDim.new(0, B.cardPad),
			}),
			s:New("TextLabel")({
				Name = "Label",
				Size = UDim2.new(1, 0, 0, Theme.TextSize.Small + 2),
				BackgroundTransparency = 1,
				Text = s:Computed(function(use): string
					local c = use(live)
					return if c then Text.get(use, c.key) else ""
				end),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Label,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			s:New("TextLabel")({
				Name = "Value",
				Position = UDim2.fromOffset(0, Theme.TextSize.Small + 2),
				Size = UDim2.new(1, 0, 0, if phone then Theme.TextSize.Large + 4 else Theme.TextSize.Title + 2),
				BackgroundTransparency = 1,
				Text = s:Computed(function(use): string
					local c = use(live)
					return if c then numberText(c) else ""
				end),
				FontFace = Theme.Fonts.Display,
				TextSize = if phone then Theme.TextSize.Large else Theme.TextSize.Title,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			s:New("TextLabel")({
				Name = "Account",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromScale(0, 1),
				Size = UDim2.new(1, 0, 0, Theme.TextSize.Caption + 2),
				BackgroundTransparency = 1,
				Visible = s:Computed(function(use): boolean
					local c = use(live)
					return c ~= nil and c.account == true
				end),
				Text = s:Computed(function(use): string
					return TextCase.upper(Text.get(use, "stats.account"))
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
		},
	})
end

-- The players by class: a header row and one row per class (beaten by me, killed me).
local function classTable(s: Scope, order: number, page: Fusion.Computed<StatsBook.Page>): Instance
	local rows: { Instance } = {}
	local function row(i: number, cells: { Fusion.UsedAs<string> }, header: boolean)
		local labels: { Instance } = {}
		for c, value in cells do
			table.insert(
				labels,
				s:New("TextLabel")({
					Name = `Cell{c}`,
					Position = UDim2.fromScale(COLUMN_X[c], 0),
					Size = UDim2.fromScale(COLUMN_W[c], 1),
					BackgroundTransparency = 1,
					Text = value,
					FontFace = if header then Theme.Fonts.BodyBold else Theme.Fonts.BodyMedium,
					TextSize = if header then Theme.TextSize.Caption else Theme.TextSize.Body,
					TextColor3 = if header then Theme.Paper.Label else Theme.Paper.Text,
					TextXAlignment = if c == 1 then Enum.TextXAlignment.Left else Enum.TextXAlignment.Right,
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
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder }),
			rows :: any,
		},
	})
end

-- The page of the chosen tab (empty on the bestiary, which has its own view).
function Stats.page(scope: Scope, ctx: Context.Ctx, device: WorldLayout.Device): Instance
	local phone = device == "phone"
	local cardSize = if phone then B.cardPhone else B.card
	local measured = scope:Value(Vector2.zero)
	local cellWidth = Stats.cellWidth(scope, measured, cardSize.w)
	local page = scope:Computed(function(use): StatsBook.Page
		use(ctx.tick)
		return StatsBook.page(use(ctx.tab), use(ctx.st), State.Get({ "character" }))
	end)
	-- the tab builds the page's shape; the numbers follow `page`
	local content = scope:Computed(function(use, s: Scope): { Instance }
		use(ctx.tab)
		local out: { Instance } = {}
		local first = Fusion.peek(page)
		for gi, group in first.groups do
			table.insert(out, Stats.heading(s, { Order = gi * 2 - 1, Title = Text.T(s, group.key) }))
			local cards: { Instance } = {}
			for ci in group.cards do
				local live = s:Computed(function(use2): StatsBook.Card?
					local g = use2(page).groups[gi]
					return if g then g.cards[ci] else nil
				end)
				table.insert(cards, card(s, ci, live, phone))
			end
			table.insert(out, Stats.grid(s, gi * 2, cellWidth, cardSize.h, cards))
		end
		if first.classes then
			local n = #first.groups * 2
			table.insert(out, Stats.heading(s, { Order = n + 1, Title = Text.T(s, "stats.group.classes") }))
			table.insert(out, classTable(s, n + 2, page))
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
