--!strict
-- The Kronika tab of the book (powroty/kronika 2026-12-15; report audyt-powroty/osiagniecia §c): first on the left,
-- opened by default. Top to bottom: Glory with the bar to the next milestone and its reward (every milestone under
-- the (i)), the Config.Achievements.nearest deeds closest to done, the category chips and the chosen category's deeds.
-- A deed is one row: the rank's ◆, the name, the reward under it and a thin bar, the numbers in a fixed right column
-- (right-aligned, "12 430 / 25 000", or the date when done), the description, rank, Glory and series under the (i).
-- A secret not earned shows "???" and its rank only. Everything comes from Logic/AchievementView; the rows' shape is
-- built per category, their values follow the state (Context.tick), so an open book never rebuilds on every kill.
-- A focus with a deed id (AchievementController.Open) opens this tab on that deed's category.
-- The share of players with a deed is not shown: the game keeps no count across servers (wdrozenie/kronika.md).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AchData = require(ReplicatedStorage.Shared.Data.Achievements)
local AchievementView = require(ReplicatedStorage.Shared.Logic.AchievementView)
local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Bar = require(script.Parent.Parent.Parent.Components.Bar)
local Config = require(ReplicatedStorage.Shared.Config)
local Context = require(script.Parent.Context)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Parent.Components.InfoTip)
local LeadIcon = require(script.Parent.Parent.Parent.Components.LeadIcon)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local Stats = require(script.Parent.Stats)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>
type Row = AchievementView.Row

local Chronicle = {}

-- The tab's id (before Logic/StatsBook.TABS in the book's column).
Chronicle.TAB = "chronicle"
Chronicle.GLYPH = "◆"

local B = WorldLayout.STATS_BOOK
local ROW_H = 56 -- a deed row (a touch target on every device)
local NUM_W = 118 -- the fixed column of the numbers
local CHIP_H = 44
local TIP = 28 -- the (i) column

local function rankHex(rank: string): string
	return UiPalette.deedRank[rank] or UiPalette.deedRank.bronze
end

local function rewardText(use: Fusion.Use, row: Row): string
	local parts: { string } = {}
	for _, line in row.reward do
		local key = if line.kind == "title" then "ach.toast.title" else "ach.toast.cosmetic"
		table.insert(parts, Text.get(use, key, { name = Text.get(use, line.nameKey) }))
	end
	return table.concat(parts, " · ")
end

local function numbers(row: Row): string
	if row.done then
		return if row.doneAt then `✓ {os.date("%d.%m.%Y", row.doneAt)}` else "✓"
	end
	if row.hidden then
		return "?"
	end
	if row.goal <= 1 then
		return ""
	end
	return `{Format.number(math.min(row.value, row.goal))} / {Format.number(row.goal)}`
end

-- The text under a row's (i): the description, the rank and Glory, the series, the reward.
local function details(use: Fusion.Use, row: Row): string
	local lines: { string } = {}
	if row.hidden then
		table.insert(lines, Text.get(use, "ach.details.secret"))
	elseif row.descKey then
		table.insert(lines, Text.get(use, row.descKey, row.args :: any))
	end
	table.insert(
		lines,
		Text.get(use, "ach.details.rank", { rank = Text.get(use, `ach.rank.{row.rank}`), glory = row.points })
	)
	if #row.steps > 1 then
		local steps: { string } = {}
		for _, step in row.steps do
			table.insert(steps, `{if step.done then "✓ " else ""}{Format.number(step.goal)}`)
		end
		table.insert(lines, Text.get(use, "ach.details.series", { steps = table.concat(steps, " · ") }))
	end
	local reward = rewardText(use, row)
	if reward ~= "" then
		table.insert(lines, reward)
	end
	return table.concat(lines, "\n")
end

-- One deed row bound to a live row (nil hides it).
local function deedRow(s: Scope, order: number, live: Fusion.Computed<Row?>): Instance
	local function field<T>(fn: (Row) -> T, default: T): Fusion.Computed<T>
		return s:Computed(function(use): T
			local row = use(live)
			return if row then fn(row) else default
		end)
	end
	return s:New("Frame")({
		Name = "Deed",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, ROW_H),
		BackgroundColor3 = Theme.Paper.Raised,
		Visible = field(function(_row: Row): boolean
			return true
		end, false),
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Paper.Border,
			}),
			-- the trophy in the rank's colour (a silhouette)
			ArtIcon(s, {
				Name = "Rank",
				AnchorPoint = Vector2.new(0, 0.5),
				Position = UDim2.new(0, 8, 0.5, 0),
				Size = UDim2.fromOffset(24, 24),
				Key = UiArt.hud("menu_achievements"),
				Glyph = Chronicle.GLYPH,
				Label = { FontFace = Theme.Fonts.Display, TextSize = Theme.TextSize.Large },
				GlyphColor = field(function(row: Row): Color3
					return Theme.readable(rankHex(row.rank), "paper")
				end, Theme.Paper.TextMuted),
				Transparency = field(function(row: Row): number
					return if row.done then 0 else 0.35
				end, 0),
			}),
			s:New("TextLabel")({
				Name = "Name",
				Position = UDim2.fromOffset(40, 6),
				Size = UDim2.new(1, -(40 + NUM_W + TIP + 8), 0, Theme.TextSize.Body + 4),
				BackgroundTransparency = 1,
				Text = s:Computed(function(use): string
					local row = use(live)
					return if row then Text.get(use, row.nameKey) else ""
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = field(function(row: Row): Color3
					return if row.done then Theme.Paper.Heading else Theme.Paper.Text
				end, Theme.Paper.Text),
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			s:New("TextLabel")({
				Name = "Reward",
				Position = UDim2.fromOffset(40, 6 + Theme.TextSize.Body + 4),
				Size = UDim2.new(1, -(40 + NUM_W + TIP + 8), 0, Theme.TextSize.Small + 4),
				BackgroundTransparency = 1,
				Text = s:Computed(function(use): string
					local row = use(live)
					return if row then rewardText(use, row) else ""
				end),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			s:New("TextLabel")({
				Name = "Numbers",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -(TIP + 8), 0, 6),
				Size = UDim2.fromOffset(NUM_W, Theme.TextSize.Body + 4),
				BackgroundTransparency = 1,
				Text = field(numbers, ""),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Label,
				TextXAlignment = Enum.TextXAlignment.Right,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			Bar(s, {
				Name = "Progress",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.new(0, 40, 1, -6),
				Size = UDim2.new(1, -(40 + TIP + 16), 0, 4),
				Value = field(function(row: Row): number
					return row.pct
				end, 0),
				Max = 1,
				Color = field(function(row: Row): Color3
					return Theme.readable(rankHex(row.rank), "paper")
				end, Theme.Paper.TextMuted),
				Surface = "paper",
			}),
			InfoTip.new(s, {
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, -6, 0.5, 0),
				Surface = "paper",
				Title = s:Computed(function(use): string
					local row = use(live)
					return if row then Text.get(use, row.nameKey) else ""
				end),
				Text = s:Computed(function(use): string
					local row = use(live)
					return if row then details(use, row) else ""
				end),
			}),
		},
	})
end

-- Glory: the number, the deeds done, the bar from the last milestone to the next and its reward.
local function gloryCard(s: Scope, ctx: Context.Ctx, order: number): Instance
	local summary = s:Computed(function(use): AchievementView.Summary
		return AchievementView.summary(use(ctx.st))
	end)
	local nextText = s:Computed(function(use): string
		local sum = use(summary)
		local nextM = sum.next
		if not nextM then
			return Text.get(use, "ach.glory.allMilestones")
		end
		local names: { string } = {}
		for _, line in AchievementView.rewardLines(nextM.reward) do
			table.insert(names, Text.get(use, line.nameKey))
		end
		return Text.get(use, "ach.glory.next", { glory = nextM.glory, reward = table.concat(names, ", ") })
	end)
	local allText = s:Computed(function(use): string
		local lines: { string } = { Text.get(use, "ach.glory.info", { step = AchData.GLORY_STEP }) }
		for _, m in AchievementView.milestones(use(ctx.st)) do
			local names: { string } = {}
			for _, line in m.reward do
				table.insert(names, Text.get(use, line.nameKey))
			end
			table.insert(lines, `{if m.reached then "✓" else "□"} {m.glory}: {table.concat(names, ", ")}`)
		end
		return table.concat(lines, "\n")
	end)
	return s:New("Frame")({
		Name = "Glory",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, 92),
		BackgroundColor3 = Theme.Paper.Raised,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Paper.Border,
			}),
			s:New("UIPadding")({
				PaddingTop = UDim.new(0, 8),
				PaddingBottom = UDim.new(0, 8),
				PaddingLeft = UDim.new(0, B.cardPad),
				PaddingRight = UDim.new(0, B.cardPad),
			}),
			LeadIcon(
				s,
				s:New("TextLabel")({
					Name = "Glory",
					Size = UDim2.new(1, -(160 + TIP), 0, Theme.TextSize.Title + 4),
					BackgroundTransparency = 1,
					Text = s:Computed(function(use): string
						return Text.get(use, "ach.glory", { glory = Format.number(use(summary).glory) })
					end),
					FontFace = Theme.Fonts.Display,
					TextSize = Theme.TextSize.Title,
					TextColor3 = Theme.Paper.Heading,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextTruncate = Enum.TextTruncate.AtEnd,
				}),
				{ Key = UiArt.hudIcon("glory"), Glyph = "★" }
			),
			s:New("TextLabel")({
				Name = "Deeds",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -TIP, 0, 0),
				Size = UDim2.fromOffset(160, Theme.TextSize.Title + 4),
				BackgroundTransparency = 1,
				Text = s:Computed(function(use): string
					local sum = use(summary)
					return Text.get(use, "ach.deeds", { done = sum.done, total = sum.total })
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Label,
				TextXAlignment = Enum.TextXAlignment.Right,
			}),
			InfoTip.new(s, {
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Surface = "paper",
				Title = Text.T(s, "ach.glory.title"),
				Text = allText,
			}),
			Bar(s, {
				Name = "ToNext",
				Position = UDim2.fromOffset(0, Theme.TextSize.Title + 10),
				Size = UDim2.new(1, 0, 0, 8),
				Value = s:Computed(function(use): number
					local sum = use(summary)
					return sum.glory - sum.prev
				end),
				Max = s:Computed(function(use): number
					local sum = use(summary)
					return if sum.next then math.max(1, sum.next.glory - sum.prev) else 1
				end),
				Color = Theme.readable(UiPalette.deedRank.gold, "paper"),
				Surface = "paper",
			}),
			s:New("TextLabel")({
				Name = "Next",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromScale(0, 1),
				Size = UDim2.new(1, 0, 0, Theme.TextSize.Small + 4),
				BackgroundTransparency = 1,
				Text = nextText,
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})
end

-- The category chips (the picture, the name, done / total); the chosen one stands out. The glyphs are the fallback.
local CAT_GLYPH: { [string]: string } = {
	combat = "▲",
	bestiary = "◆",
	explore = "◎",
	craft = "■",
	journey = "»",
}
local CAT_ART: { [string]: string } = {
	combat = UiArt.hudIcon("attack"),
	bestiary = UiArt.hudIcon("bestiary"),
	explore = UiArt.hudIcon("map"),
	craft = UiArt.hudIcon("craft"),
	journey = UiArt.hudIcon("glory"),
}
local CAT_SIDE = 20

local function chips(s: Scope, ctx: Context.Ctx, cat: Fusion.Value<string>, order: number): Instance
	local list: { Instance } = {}
	for i, id in AchData.CATEGORIES do
		local selected = s:Computed(function(use): boolean
			return use(cat) == id
		end)
		table.insert(
			list,
			LeadIcon(
				s,
				s:New("TextButton")({
					Name = id,
					LayoutOrder = i,
					Size = UDim2.fromOffset(0, CHIP_H),
					AutomaticSize = Enum.AutomaticSize.X,
					AutoButtonColor = false,
					BackgroundColor3 = s:Computed(function(use): Color3
						return if use(selected) then Theme.Paper.Selected else Theme.Paper.Raised
					end),
					Text = s:Computed(function(use): string
						local sum = AchievementView.summary(use(ctx.st)).byCat[id] or { done = 0, total = 0 }
						return `{Text.get(use, `ach.cat.{id}`)}  {sum.done}/{sum.total}`
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextColor3 = s:Computed(function(use): Color3
						return if use(selected) then Theme.Paper.Heading else Theme.Paper.Text
					end),
					[OnEvent("Activated")] = function()
						Sounds.play("click")
						cat:set(id)
					end,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						s:New("UIStroke")({
							ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
							Thickness = Theme.Stroke.Thin,
							Color = s:Computed(function(use): Color3
								return if use(selected) then Theme.Brass.Bright else Theme.Paper.Border
							end),
						}),
						s:New("UIPadding")({
							PaddingLeft = UDim.new(0, Theme.Padding.Medium + CAT_SIDE + 4), -- the picture's room
							PaddingRight = UDim.new(0, Theme.Padding.Medium),
						}),
					},
				}),
				{ Key = CAT_ART[id], Glyph = CAT_GLYPH[id] or "◆", Side = CAT_SIDE }
			)
		)
	end
	return s:New("Frame")({
		Name = "Categories",
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			s:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				Wraps = true,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, B.tileGap),
			}),
			list :: any,
		},
	})
end

-- The tab's page (visible on the Kronika tab only).
function Chronicle.page(scope: Scope, ctx: Context.Ctx, _device: WorldLayout.Device): Instance
	local cat = scope:Value(AchData.CATEGORIES[1])
	local function focusDeed()
		local id = Fusion.peek(ctx.props.Focus)
		local def = if type(id) == "string" then AchData.get(id) else nil
		if def then
			ctx.tab:set(Chronicle.TAB)
			cat:set(def.cat)
		end
	end
	focusDeed()
	scope:Observer(ctx.props.Focus):onChange(focusDeed)

	local nearest = scope:Computed(function(use): { Row }
		return AchievementView.nearest(use(ctx.st), Config.Achievements.nearest)
	end)
	local nearestRows: { Instance } = {}
	for i = 1, Config.Achievements.nearest do
		table.insert(
			nearestRows,
			deedRow(
				scope,
				11 + i,
				scope:Computed(function(use): Row?
					return use(nearest)[i]
				end)
			)
		)
	end

	-- the category's rows: the shape per category, the values live
	local catRows = scope:Computed(function(use, s: Scope): { Instance }
		local id = use(cat)
		local count = #AchievementView.rows(Fusion.peek(ctx.st), id, "all")
		local rows = s:Computed(function(use2): { Row }
			return AchievementView.rows(use2(ctx.st), id, "all")
		end)
		local out: { Instance } = {}
		for i = 1, count do
			table.insert(
				out,
				deedRow(
					s,
					100 + i,
					s:Computed(function(use2): Row?
						return use2(rows)[i]
					end)
				)
			)
		end
		return out
	end)

	return scope:New("ScrollingFrame")({
		Name = "Chronicle",
		Size = UDim2.fromScale(1, 1),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Paper.Label,
		Visible = scope:Computed(function(use): boolean
			return use(ctx.tab) == Chronicle.TAB
		end),
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, B.gap) }),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, Theme.Stroke.Normal),
				PaddingBottom = UDim.new(0, Theme.Stroke.Normal),
				PaddingLeft = UDim.new(0, Theme.Stroke.Normal),
				PaddingRight = UDim.new(0, B.scroll - 6),
			}),
			gloryCard(scope, ctx, 1),
			Stats.heading(scope, {
				Order = 10,
				Title = Text.T(scope, "ach.nearest"),
			}),
			scope:New("TextLabel")({
				Name = "NoneNear",
				LayoutOrder = 11,
				Size = UDim2.new(1, 0, 0, Theme.TextSize.Body + 8),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return #use(nearest) == 0
				end),
				Text = Text.T(scope, "ach.nearest.none"),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			nearestRows :: any,
			Stats.heading(scope, { Order = 50, Title = Text.T(scope, "ach.categories") }),
			chips(scope, ctx, cat, 51),
			catRows :: any,
		},
	})
end

return Chronicle
